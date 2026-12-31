"""Script harness: two independent logic judges + a mechanical check.

The script's author doesn't judge their own story. Two models in a clean context (Claude and Codex) read only the
script and the bible, with the prompt from `script_judge.md`, and return a report in JSON. This script checks the
reports in code: quotations that don't exist in the script invalidate the judge, empty tables invalidate the judge,
and any red finding fails the script.

Usage:
  python check_script.py judges <script> [--bible B] [--out FOLDER] [--language LANGUAGE]
      runs both judges and writes judge-claude.json and judge-codex.json to the output folder;
  python check_script.py check <script> [--bible B] [--out FOLDER]
      checks the reports and the script's content; exits with code 1 if it fails.
A judge whose CLI isn't installed is skipped (said so in the output); with neither installed, both stages fail.
Default output folder: outputs/<episode name>/.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT = HERE / "script_judge.md"
SCHEMA = HERE / "script_judge.schema.json"
JUDGES = ("claude", "codex")
TYPES = {"unexplained_surprise", "why_now", "dumb_character", "coincidence", "broken_rule", "motivation", "who_acts", "other"}


def normalize(text):
    """Compare quotations regardless of accents, case, emphasis asterisks, quote marks, or whitespace."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    text = re.sub(r"[*\"'“”‘’«»—–\-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def installed():
    """{judge: path to its CLI} for the judges whose CLI is on PATH. A missing one is skipped, not a failure."""
    found = {name: shutil.which(name) for name in JUDGES}
    return {name: path for name, path in found.items() if path}


def default_folder(script):
    return Path.cwd() / "outputs" / script.stem.removesuffix("-script").removesuffix("-pacing")


def build_request(script, bible, language=None):
    parts = [PROMPT.read_text(encoding="utf-8")]
    if language:
        parts.append(f"\n\nWrite the report's text fields in {language}. "
                     "Take the specified variety into account when evaluating lines written in that language.")
    if bible:
        parts.append(f"\n\n## BIBLE\n\n{Path(bible).read_text(encoding='utf-8')}")
    parts.append(f"\n\n## SCRIPT\n\n{script.read_text(encoding='utf-8')}")
    return "".join(parts)


def extract_json(text):
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("response has no JSON")
    try:
        value = json.loads(text[start:end + 1])
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid JSON: {error}") from error
    # `claude -p --output-format json` wraps the response; with --json-schema it comes in structured_output.
    if isinstance(value, dict) and "verdict" not in value:
        if isinstance(value.get("structured_output"), dict):
            return value["structured_output"]
        if isinstance(value.get("result"), str):
            return extract_json(value["result"])
    return value


def run_judges(script, bible, out, language=None):
    out.mkdir(parents=True, exist_ok=True)
    text = build_request(script, bible, language)
    commands = {
        # Clean context: no saved session and no tools; it only reads what's in the request.
        # --json-schema forces valid JSON (stray quotes in the text used to break the report).
        "claude": ["claude", "-p", "--model", os.environ.get("CLAUDE_JUDGE_MODEL", "claude-sonnet-5-5"), "--effort", "medium", "--no-session-persistence", "--tools", "", "--output-format", "json",
                   "--json-schema", SCHEMA.read_text(encoding="utf-8")],
        "codex": ["codex", "exec", "-m", os.environ.get("CODEX_JUDGE_MODEL", "gpt-6.2-sol"), "-c", 'model_reasoning_effort="medium"', "-s", "read-only",
                  "--ephemeral", "--skip-git-repo-check", "-o", str(out / "judge-codex.txt"), "-"],
    }

    found = installed()
    for name in commands:
        (out / f"judge-{name}.json").unlink(missing_ok=True)    # an old report would be checked against this script
        if name not in found:
            print(f"JUDGE {name}: '{name}' is not installed, skipped")
    if not found:
        print("NO JUDGE INSTALLED: install the claude or codex CLI")
        return False
    commands = {name: [found[name]] + cmd[1:] for name, cmd in commands.items() if name in found}

    def start(name):
        if name == "codex":
            (out / "judge-codex.txt").unlink(missing_ok=True)
        # Output goes to a file: a pipe full of Codex logs used to hang the process.
        log = (out / f"judge-{name}.log").open("w", encoding="utf-8")
        proc = subprocess.Popen(commands[name], stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
                                cwd=out, text=True, encoding="utf-8", errors="replace")
        proc.stdin.write(text)
        proc.stdin.close()
        return proc, log

    def response(name):
        file = out / ("judge-codex.txt" if name == "codex" else "judge-claude.log")
        return file.read_text(encoding="utf-8", errors="replace") if file.exists() else ""

    processes = {name: start(name) for name in commands}
    valid = True
    for name in commands:
        proc, log = processes[name]
        proc.wait()
        log.close()
        target = out / f"judge-{name}.json"
        try:
            report = extract_json(response(name))
        except ValueError:
            print(f"JUDGE {name}: invalid JSON, retrying once")
            proc, log = start(name)
            proc.wait()
            log.close()
            try:
                report = extract_json(response(name))
            except ValueError as error:
                print(f"JUDGE {name}: invalid response ({error}); see judge-{name}.log")
                valid = False
                continue
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        reds = sum(f.get("severity") == "red" for f in report.get("findings", []))
        print(f"JUDGE {name}: {report.get('verdict')} · {reds} red · {target}")

    return valid


def check_report(name, report, script_norm, bible_norm=""):
    """Return (errors that invalidate the judge, red findings).
    What a character knows may come from the bible; events and findings must quote the script."""
    errors = []

    def quotation(passage, where, allow_bible=False):
        if not isinstance(passage, str) or len(passage.strip()) < 12:
            errors.append(f"{where}: quotation missing or too short")
        elif normalize(passage) not in script_norm and not (allow_bible and normalize(passage) in bible_norm):
            errors.append(f"{where}: quotation not found in the script: \"{passage[:70]}\"")

    if not report.get("visible_facts"):
        errors.append("visible_facts table is empty")
    knowledge = report.get("knowledge") or []
    if len(knowledge) < 2:
        errors.append("knowledge table has fewer than 2 rows")
    for i, row in enumerate(knowledge):
        quotation(row.get("quote"), f"knowledge[{i}]", allow_bible=True)
    events = report.get("events") or []
    if not events:
        errors.append("events table is empty")
    for i, row in enumerate(events):
        quotation(row.get("quote"), f"events[{i}]")
    reds = []
    for i, finding in enumerate(report.get("findings") or []):
        quotation(finding.get("quote"), f"findings[{i}]")
        if finding.get("severity") not in {"red", "yellow"} or finding.get("type") not in TYPES:
            errors.append(f"findings[{i}]: invalid severity or type")
        if finding.get("severity") == "red":
            reds.append(finding)
    expected = "FAIL" if reds else "PASS"
    if report.get("verdict") != expected:
        errors.append(f"verdict {report.get('verdict')} doesn't match the findings (expected {expected})")
    no_reason = [e for e in events if e.get("ok") is False]
    if no_reason and not reds and not any(f.get("type") == "why_now" for f in report.get("findings") or []):
        errors.append("event marked ok=false with no matching finding")
    return errors, reds


def check(script, out, bible=None):
    text = script.read_text(encoding="utf-8-sig")
    script_norm = normalize(text)
    bible_norm = normalize(bible.read_text(encoding="utf-8-sig")) if bible else ""
    failed = not any(line.strip() and not line.lstrip().startswith("#") for line in text.splitlines())
    if failed:
        print("SCRIPT HAS NO CONTENT")
    found = installed()
    if not found:
        print("NO JUDGE INSTALLED: install the claude or codex CLI")
        failed = True
    for name in JUDGES:
        file = out / f"judge-{name}.json"
        if name not in found:
            print(f"JUDGE {name}: '{name}' is not installed, skipped")
            continue
        if not file.exists():
            print(f"JUDGE {name}: report missing ({file}). Run the judges subcommand.")
            failed = True
            continue
        errors, reds = check_report(name, json.loads(file.read_text(encoding="utf-8")), script_norm, bible_norm)
        for error in errors:
            print(f"JUDGE {name}: INVALID · {error}")
        for finding in reds:
            print(f"JUDGE {name}: 🔴 {finding['type']} · \"{finding['quote'][:80]}\"\n           {finding['problem']}")
        failed |= bool(errors or reds)
    print("SCRIPT FAILED" if failed else "SCRIPT PASSED")
    return not failed


def _self_test():
    text = normalize("In this town, the rain *only* falls on people who owe.")
    assert normalize("the rain only falls on people who owe") in text
    report = {"visible_facts": [{"fact": "x"}],
              "knowledge": [{"quote": "the rain only falls on people who owe"}, {"quote": "something made up here"}],
              "events": [{"quote": "the rain only falls on people who owe", "ok": True}],
              "findings": [], "verdict": "PASS"}
    errors, _ = check_report("t", report, text)
    assert len(errors) == 1 and "not found" in errors[0], errors


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")    # a Windows console (cp1252) can't print 🔴
    _self_test()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=("judges", "check"))
    p.add_argument("script", type=Path)
    p.add_argument("--bible", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--language", help="Language for the judges' written comments. Defaults to the script language.")
    args = p.parse_args()
    script = args.script.resolve()
    out = (args.out or default_folder(script)).resolve()
    if args.stage == "judges":
        sys.exit(0 if run_judges(script, args.bible, out, args.language) else 1)
    else:
        sys.exit(0 if check(script, out, args.bible) else 1)
