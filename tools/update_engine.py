"""One-step engine update (#39): show what's new, back up personal files, then update.

    python make_video.py update            show what's waiting and how to update
    python make_video.py update --yes      back up, then update (asks nothing more)
    python make_video.py update --check    only show what changed (no backup, no update)

Git install (the normal one): fetches the latest names from GitHub, shows the commits and release notes, backs up
your personal files, then runs `git pull --ff-only` and `python setup_check.py --fix` so anything new gets installed.
If the pull can't be fast-forwarded (you changed engine files), it stops and tells you what to do; nothing is lost.

Zip install (no git): shows the latest release notes and where to download it. It makes the backup and writes a small
"what to copy" guide, but it does not delete or overwrite your files for you: copy the new engine files over this
folder and keep my-notes/, settings.json, keys.env and bounce/clips/ (your videos).

Never runs without being asked. Never touches my-notes/, settings.json, keys.env, or your videos/characters/sets.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELEASE_NOTES = os.path.join(ROOT, "RELEASE_NOTES.md")
BACKUPS = os.path.join(ROOT, "bounce", "out", "update-backups")

# Personal/small project files worth backing up before an update (#38 minimal).
# These are COPIED, never moved or changed. Renders/frames are left out (big, rebuildable).
KEEP_TOP = ("settings.json", "keys.env")
KEEP_DIRS = ("my-notes",)
CLIP_SMALL = {
    "script.txt", "plan.json", "plan.prev.json", "review.json", "upload.json", "timings.json", "sfx.json",
    "notes.txt", "story.py", "make_plan.py", "worklog.jsonl", "voice.txt", "beats.json",
}
CLIP_SMALL_PREFIXES = ("beats_", "script_")
CLIP_DIRS = ("audio", "preprod")  # voice/timings and preprod docs (small)
CLIP_MAX_BYTES = 2 * 1024 * 1024  # skip any single "small" file bigger than this


def _run(args, cwd=ROOT, check=False, timeout=120):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout)
    except (OSError, subprocess.SubprocessError) as e:
        return type("R", (), {"returncode": 1, "stdout": "", "stderr": str(e), "ok": False})()
    r.ok = r.returncode == 0
    return r


def _git(*args, check=False, timeout=120):
    return _run(["git", "-C", ROOT, *args], cwd=ROOT, check=check, timeout=timeout)


def git_available():
    return os.path.isdir(os.path.join(ROOT, ".git")) and shutil.which("git") is not None


def _origin_web():
    url = _git("remote", "get-url", "origin").stdout.strip()
    m = re.match(r"^(?:https://github\.com/|git@github\.com:)([\w.\-]+/[\w.\-]+?)(?:\.git)?/?$", url)
    return "https://github.com/" + m.group(1) if m else ""


def _parse_release_notes(text):
    # Sections start with "## 1.4: Copper Wire" or "## Unreleased".
    sections = []
    cur = None
    # HTML comments (the "when a milestone ships" template) are notes to the writer, not release notes.
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    for line in text.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = {"title": m.group(1).strip(), "body": []}
            sections.append(cur)
            continue
        if cur is not None:
            cur["body"].append(line)
    for s in sections:
        s["body"] = "\n".join(s["body"]).strip()
    return sections


def release_notes_text():
    try:
        with open(RELEASE_NOTES, encoding="utf8") as f:
            return f.read()
    except OSError:
        return ""


def _version_from_notes():
    for s in _parse_release_notes(release_notes_text()):
        if s["title"].lower() != "unreleased":
            return s["title"]
    return ""


def status(fetch=False):
    """What's waiting. Network only when fetch=True and git is available."""
    info = {
        "git": git_available(),
        "root": ROOT,
        "web": _origin_web() if git_available() else "",
        "branch": "",
        "commit": "",
        "date": "",
        "upstream": "",
        "behind": 0,
        "ahead": 0,
        "commits": [],
        "notes": [],
        "latest_note": _version_from_notes(),
        "fetch": {"ran": False, "ok": False, "error": ""},
        "can_pull": False,
        "dirty": [],
        "dirty_blocking": [],
        "error": "",
    }
    if not info["git"]:
        info["notes"] = _parse_release_notes(release_notes_text())[:1]
        info["web"] = info["web"] or "https://github.com/GabrielMinecraft/town-story-engine-community"
        return info

    info["commit"] = _git("rev-parse", "--short", "HEAD").stdout.strip()
    info["date"] = _git("log", "-1", "--format=%cs").stdout.strip()
    info["branch"] = _git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    info["upstream"] = _git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}").stdout.strip()

    if fetch:
        info["fetch"]["ran"] = True
        r = _git("fetch", "--prune", "--tags", "origin", timeout=180)
        info["fetch"]["ok"] = r.ok
        if not r.ok:
            info["fetch"]["error"] = (r.stderr or r.stdout or "git fetch failed").strip()[-500:]

    st = _git("status", "--porcelain")
    dirty = []
    for line in st.stdout.replace("\r\n", "\n").split("\n"):
        if not line.strip():
            continue
        path = line[3:] if len(line) > 3 else line.strip()
        dirty.append({"status": line[:2], "path": path})
    info["dirty"] = dirty
    # ff-only pull is safe around untracked files but not conflicting tracked changes.
    blocking = [d for d in dirty if not d["status"].startswith("??")]
    info["dirty_blocking"] = blocking

    upstream = info["upstream"]
    if upstream:
        counts = _git("rev-list", "--left-right", "--count", "HEAD...@{u}").stdout.strip()
        m = re.match(r"(\d+)\s+(\d+)", counts)
        if m:
            info["ahead"] = int(m.group(1))
            info["behind"] = int(m.group(2))
        if info["behind"] > 0:
            log = _git("log", "--pretty=format:%h%x09%cs%x09%s", "HEAD..@{u}", "--max-count=50")
            commits = []
            for line in log.stdout.replace("\r\n", "\n").split("\n"):
                if not line.strip():
                    continue
                parts = line.split("\t", 2)
                commits.append({"commit": parts[0], "date": parts[1] if len(parts) > 1 else "", "subject": parts[2] if len(parts) > 2 else line})
            info["commits"] = commits
    else:
        info["error"] = "No upstream branch is set for this copy, so I can't tell what's new automatically."

    sections = _parse_release_notes(release_notes_text())
    if sections:
        picked = []
        for s in sections:
            picked.append(s)
            if s["title"].lower() != "unreleased" and len(picked) >= 2:
                break
            if len(picked) >= 3:
                break
        info["notes"] = picked

    info["can_pull"] = info["git"] and bool(upstream) and info["behind"] > 0 and not blocking
    return info


def _safe_rel(path, root):
    real = os.path.realpath(path)
    r = os.path.realpath(root)
    if real == r:
        return os.path.basename(real)
    if not real.startswith(r + os.sep):
        return None
    return os.path.relpath(real, r)


def _clip_small_files(clip_dir):
    out = []
    try:
        names = os.listdir(clip_dir)
    except OSError:
        return out
    for name in names:
        p = os.path.join(clip_dir, name)
        if os.path.isfile(p):
            low = name.lower()
            keep = low in CLIP_SMALL or any(low.startswith(x) for x in CLIP_SMALL_PREFIXES)
            if not keep and (low.endswith(".txt") or low.endswith(".md") or low.endswith(".json")):
                keep = True
            if keep:
                try:
                    if os.path.getsize(p) <= CLIP_MAX_BYTES:
                        out.append(p)
                except OSError:
                    pass
        elif os.path.isdir(p) and name in CLIP_DIRS:
            for root, _dirs, files in os.walk(p):
                for fn in files:
                    fp = os.path.join(root, fn)
                    try:
                        if os.path.getsize(fp) <= CLIP_MAX_BYTES:
                            out.append(fp)
                    except OSError:
                        pass
    return out


def backup_files(skipped=None):
    """List (abs_path, arc_name) pairs to back up. Copies only.

    A personal folder (my-notes) that is itself a symlink/junction to somewhere else is still backed up, under its
    normal name. Files inside it whose real path leaves that folder, and clip files that resolve outside the
    project, are left out; their names are appended to `skipped` when a list is given."""
    items = []
    for name in KEEP_TOP:
        p = os.path.join(ROOT, name)
        if os.path.isfile(p):
            items.append((p, name))
    for name in KEEP_DIRS:
        p = os.path.join(ROOT, name)
        if os.path.isdir(p):
            real_base = os.path.realpath(p)
            for root, _dirs, files in os.walk(p):
                relroot = os.path.relpath(root, ROOT).replace("\\", "/")
                if relroot.startswith("my-notes/.backups"):
                    continue
                for fn in files:
                    fp = os.path.join(root, fn)
                    arc = os.path.relpath(fp, ROOT).replace("\\", "/")
                    if _safe_rel(fp, real_base) is None:
                        if skipped is not None:
                            skipped.append(arc)
                        continue
                    items.append((fp, arc))
    for base in ("bounce/clips", "Project"):
        bdir = os.path.join(ROOT, base.replace("/", os.sep))
        if not os.path.isdir(bdir):
            continue
        for name in os.listdir(bdir):
            clip = os.path.join(bdir, name)
            if not os.path.isdir(clip) or name == ".bin":
                continue
            for fp in _clip_small_files(clip):
                rel = _safe_rel(fp, ROOT)
                if rel:
                    items.append((fp, rel.replace("\\", "/")))
                elif skipped is not None:
                    skipped.append(os.path.relpath(fp, ROOT).replace("\\", "/"))
    seen = set()
    uniq = []
    for fp, arc in items:
        key = os.path.normcase(os.path.realpath(fp))
        if key in seen:
            continue
        seen.add(key)
        uniq.append((fp, arc))
    return uniq


def make_backup():
    os.makedirs(BACKUPS, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(BACKUPS, "update-backup-%s.zip" % stamp)
    if os.path.exists(path):
        i = 2
        while True:
            cand = os.path.join(BACKUPS, "update-backup-%s-%d.zip" % (stamp, i))
            if not os.path.exists(cand):
                path = cand
                break
            i += 1
    skipped = []
    items = backup_files(skipped)
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as z:
        manifest = {"made": stamp, "root": ROOT, "files": []}
        for fp, arc in items:
            try:
                z.write(fp, arc)
                manifest["files"].append(arc)
            except OSError:
                skipped.append(arc)
        manifest["skipped"] = skipped
        z.writestr("backup-manifest.json", json.dumps(manifest, indent=2))
    os.replace(tmp, path)
    return {"path": path, "name": os.path.basename(path), "count": len(manifest["files"]), "skipped": skipped}


def apply_git_update():
    """Backup then ff-only pull. Assumes caller already confirmed."""
    if not git_available():
        return {"ok": False, "error": "This is not a git install.", "backup": None}
    st = status(fetch=False)
    if st["dirty_blocking"]:
        return {"ok": False, "error": "There are local changes to engine files. Update stopped so nothing is overwritten.", "backup": None, "dirty": st["dirty_blocking"]}
    if not st["upstream"]:
        return {"ok": False, "error": st["error"] or "No upstream branch is set.", "backup": None}
    if st["behind"] == 0:
        return {"ok": True, "updated": False, "message": "Already up to date.", "backup": None, "status": st}

    backup = make_backup()
    pull = _git("pull", "--ff-only", "--tags", "origin", timeout=300)
    out = (pull.stdout or "") + (("\n" + pull.stderr) if pull.stderr else "")
    if not pull.ok:
        return {"ok": False, "error": "git pull --ff-only did not work. Your backup is safe.", "detail": out.strip()[-2000:], "backup": backup}

    fix = _run([sys.executable, os.path.join(ROOT, "setup_check.py"), "--fix"], cwd=ROOT, timeout=1800)
    fix_out = ((fix.stdout or "") + ("\n" + fix.stderr if fix.stderr else "")).strip()
    return {
        "ok": True,
        "updated": True,
        "backup": backup,
        "pull": out.strip()[-2000:],
        "setup_fix": {"ok": fix.ok, "code": fix.returncode, "output": fix_out[-4000:]},
        "status_after": status(fetch=False),
    }


def zip_update_guide():
    web = _origin_web() or "https://github.com/GabrielMinecraft/town-story-engine-community"
    return {
        "ok": True,
        "git": False,
        "message": "This copy is not a git install, so the engine can't pull updates by itself.",
        "steps": [
            "Make a backup first (this command can do that).",
            "Download the newest release from GitHub.",
            "Copy the new engine files over this folder.",
            "Keep these as they are: my-notes/, settings.json, keys.env, and bounce/clips/ (your videos).",
            "Then run: python setup_check.py --fix",
        ],
        "download": web + "/releases/latest",
    }
