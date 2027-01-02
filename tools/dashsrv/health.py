"""The Health and Notes pages: the picture check against its baseline, the setup check (setup_check.py, run in the
background), the version line, the notes files (my-notes/: read, edit with a backup, add a staging trap), and their
routes."""
import glob
import json
import os
import re
import subprocess
import sys
import threading
import time

from dashsrv.common import ROOT, read_text
import asset_previews as AP
import moves as MV
import settings as ST


# ---------------------------------------------------------------- health (the Health page, and Home's red banner)
# The picture check (tools/checkall.py) reads plan.json only, so it runs live on every request (well under a
# second). setup_check.py starts Blender to read its version, so it runs in the background only when asked
# (POST /api/health/setup), in its look-only mode. The last result is kept in bounce/out/previews/health_setup.json,
# so it is still there after a restart.
HEALTH_SETUP = os.path.join(AP.OUT, "health_setup.json")
_setup = dict(running=False)
_setup_lock = threading.Lock()
_SETUP_LINE = re.compile(r"^\s*\[(OK|MISSING|OPTIONAL)\]\s+(.*)$")


def picture_health():
    """checkall's scan + diff against the baseline. status: ok | changed (fixes, new videos or waivers: accept them
    as the new baseline) | nobase | new (a problem that wasn't there before: a regression) | broken (a plan.json
    that can't be read)."""
    import checkall as CA
    state, broken = CA.scan()
    stamp = CA._vocab_stamp()
    out = dict(videos=len(state), beats=sum(v["beats"] for v in state.values()), vocab=stamp,
               totals={k: CA._count(state, k) for k in ("missing", "waived", "warn")},
               broken=[dict(name=n, error=e) for n, e in broken], baseline=None, changes={}, added=[], removed=[],
               new=0, fixed=0)
    base = None
    if os.path.exists(CA.BASELINE):
        try:
            base = json.load(open(CA.BASELINE, encoding="utf8"))
        except ValueError:
            base = None
    if base is not None:
        changes, added, removed = CA.diff(base.get("videos", {}), state)
        bv = base.get("vocab", {})
        out.update(baseline=dict(saved=os.path.getmtime(CA.BASELINE), entries=bv.get("entries", 0),
                                 vocab_changed=bv.get("sha") != stamp["sha"]),
                   changes=changes, removed=removed,
                   added=[dict(name=n, missing=len(state[n]["missing"]), waived=len(state[n]["waived"])) for n in added],
                   new=sum(len(c["new"]) for c in changes.values()), fixed=sum(len(c["fixed"]) for c in changes.values()))
    out["status"] = ("broken" if broken else "new" if out["new"] else "nobase" if base is None else
                     "changed" if out["changes"] or out["added"] or out["removed"] else "ok")
    return out


def save_picture_baseline():
    """checkall --save: the current state becomes 'the way things are'."""
    import checkall as CA
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        CA.cli(save=True)
    return picture_health()


def _parse_setup(text):
    """setup_check.py's '[OK] / [MISSING] / [OPTIONAL] <what>' lines, each with the '-> <fix>' line under it."""
    items = []
    for line in text.splitlines():
        m = _SETUP_LINE.match(line)
        if m:
            items.append(dict(level=m.group(1).lower(), text=m.group(2).strip(), fix=""))
        elif line.strip().startswith("-> ") and items:
            items[-1]["fix"] = line.strip()[3:]
    return items


def setup_health():
    with _setup_lock:
        running = _setup["running"]
    last = None
    if os.path.exists(HEALTH_SETUP):
        try:
            last = json.load(open(HEALTH_SETUP, encoding="utf8"))
        except ValueError:
            last = None
    return dict(running=running, last=last)


def start_setup_check():
    with _setup_lock:
        if _setup["running"]:
            return setup_health()
        _setup["running"] = True

    def run():
        t0 = time.time()
        try:
            p = subprocess.run([sys.executable, os.path.join(ROOT, "setup_check.py")], cwd=ROOT, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=300,
                               env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            text, code = (p.stdout or "") + (p.stderr or ""), p.returncode
        except Exception as e:                  # a timeout or a missing Python: report it, never kill the server
            text, code = "setup_check.py did not finish: %s" % e, -1
        items = _parse_setup(text)
        res = dict(at=time.time(), seconds=round(time.time() - t0, 1), code=code, items=items,
                   output=text[-2000:] if code and not any(i["level"] == "missing" for i in items) else "")
        try:
            os.makedirs(os.path.dirname(HEALTH_SETUP), exist_ok=True)
            tmp = HEALTH_SETUP + ".tmp"
            with open(tmp, "w", encoding="utf8") as f:
                json.dump(res, f, indent=1)
            os.replace(tmp, HEALTH_SETUP)
        finally:
            with _setup_lock:
                _setup["running"] = False
    threading.Thread(target=run, daemon=True).start()
    return setup_health()


# ---------------------------------------------------------------- notes (the Notes page): my-notes/*.md
# Shown as they are, with search on the page. The one thing the page writes is a new trap: a bullet appended to the
# end of a "## <section>" in staging-issues.md, in the file's own style ("- **Lead.** detail [video, video]",
# wrapped at 118 with a 2-space hanging indent) and its own line endings.
NOTES_DIR = os.path.join(ROOT, "my-notes")
NOTES = [("traps", "staging-issues.md", "Staging traps"), ("works", "what-works.md", "What works"),
         ("roadmap", "roadmap.md", "Roadmap")]
_notes_lock = threading.Lock()


def notes():
    out = []
    for key, fname, title in NOTES:
        p = os.path.join(NOTES_DIR, fname)
        text = read_text(p, 10 ** 6) if os.path.exists(p) else ""
        out.append(dict(key=key, file="my-notes/" + fname, title=title, text=text.replace("\r\n", "\n"),
                        mtime=os.path.getmtime(p) if os.path.exists(p) else None,
                        sections=re.findall(r"(?m)^## +(.+?)\s*$", text)))
    return dict(files=out)


_version = {}


def version_info():
    """The engine's version for the sidebar: the git commit and its date, how many commits the last-fetched
    upstream is ahead (never fetches: that's for the user to ask for), and the GitHub page for the help links.
    A zip install without git reads a VERSION file instead. Worked out once per server start."""
    if _version:
        return _version

    def git(*a):
        try:
            r = subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, text=True, timeout=5)
            return r.stdout.strip() if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            return ""
    commit = git("rev-parse", "--short", "HEAD")
    v = dict(commit=commit, date=git("log", "-1", "--format=%cs") if commit else "", behind=0, web="", version="")
    if commit:
        behind = git("rev-list", "--count", "HEAD..@{u}")
        v["behind"] = int(behind) if behind.isdigit() else 0
        url = git("remote", "get-url", "origin")
        m = re.match(r"^(?:https://github\.com/|git@github\.com:)([\w.\-]+/[\w.\-]+?)(?:\.git)?/?$", url)
        v["web"] = "https://github.com/" + m.group(1) if m else ""
    vf = os.path.join(ROOT, "VERSION")
    if os.path.exists(vf):
        v["version"] = read_text(vf, 200).strip().splitlines()[0][:40] if read_text(vf, 200).strip() else ""
    if not commit:                                   # a zip install: the help links, and the marker's tag or short sha
        v["web"] = v["web"] or "https://github.com/GabrielMinecraft/town-story-engine-community"
        if not v["version"]:
            try:
                with open(os.path.join(ROOT, ".engine-update.json"), encoding="utf8") as f:
                    marker = json.loads(f.read(4096))
            except (OSError, ValueError, TypeError):
                marker = None
            if isinstance(marker, dict):
                label = marker.get("tag") or marker.get("short_sha") or ""
                if isinstance(label, str) and label:
                    v["version"] = label[:40]
    _version.update(v)
    return _version


NOTE_BACKUPS = os.path.join(NOTES_DIR, ".backups")          # gitignored; the last BACKUPS_KEPT of each file
BACKUPS_KEPT = 5


def save_note(key, text, mtime):
    """The Notes page's Edit: write one notes file in its own line endings, after copying the old one to
    my-notes/.backups/<file>.<time>.md. mtime is the file's time when the page loaded it: if the file changed since
    (the assistant or a new reading wrote to it), nothing is written and the user is told to reload."""
    fname = next((f for k, f, _t in NOTES if k == key), None)
    if not fname:
        raise ValueError("no notes file called %r" % key)
    text = str(text).replace("\r\n", "\n")
    if len(text.encode("utf8")) > 10 ** 6:
        raise ValueError("that's over 1 MB; notes files are kept smaller than that")
    p = os.path.join(NOTES_DIR, fname)
    with _notes_lock:
        exists = os.path.exists(p)
        if exists and (mtime is None or abs(os.path.getmtime(p) - float(mtime)) > 1e-6):   # JSON keeps it exact
            raise ValueError("my-notes/%s changed since this page loaded it (the assistant or a new reading wrote to it). "
                             "Copy your edits, reload the page and try again." % fname)
        raw = ""
        if exists:
            with open(p, encoding="utf8", newline="") as f:
                raw = f.read()
            os.makedirs(NOTE_BACKUPS, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            with open(os.path.join(NOTE_BACKUPS, "%s.%s.md" % (fname[:-3], stamp)), "w", encoding="utf8", newline="") as f:
                f.write(raw)
            olds = sorted(glob.glob(os.path.join(NOTE_BACKUPS, fname[:-3] + ".*.md")))
            for old in olds[:-BACKUPS_KEPT]:
                os.remove(old)
        crlf = raw.count("\r\n")
        nl = "\r\n" if crlf and crlf > raw.count("\n") - crlf else "\n"
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf8", newline="") as f:
            f.write(text.rstrip("\n").replace("\n", nl) + nl)
        os.replace(tmp, p)
    return dict(notes(), saved=key)


def add_trap(section, lead, detail, videos):
    """Append '- **lead** detail [videos]' to the end of '## section' in staging-issues.md."""
    import textwrap
    lead, detail = " ".join(str(lead).split()), " ".join(str(detail).split())
    vids = [v for v in re.split(r"[\s,]+", str(videos)) if v]
    if not lead:
        raise ValueError("write what went wrong first")
    if any(not re.fullmatch(r"[A-Za-z0-9_\-]+", v) for v in vids):
        raise ValueError("video names are letters, numbers and _ only, separated by commas")
    if detail and lead[-1] not in ".:!?":
        lead += ":"
    entry = "- **%s**%s%s" % (lead.replace("**", ""), " " + detail if detail else "",
                              " [%s]" % ", ".join(vids) if vids else "")
    lines = textwrap.wrap(entry, width=118, subsequent_indent="  ", break_long_words=False, break_on_hyphens=False)
    p = os.path.join(NOTES_DIR, "staging-issues.md")
    with _notes_lock:
        with open(p, encoding="utf8", newline="") as f:
            raw = f.read()
        crlf = raw.count("\r\n")
        nl = "\r\n" if crlf > raw.count("\n") - crlf else "\n"  # whichever ending the file mostly uses
        rows = raw.replace("\r\n", "\n").split("\n")
        try:
            start = next(i for i, r in enumerate(rows) if re.fullmatch(r"## +%s\s*" % re.escape(section), r))
        except StopIteration:
            raise ValueError("no section called %r in staging-issues.md" % section)
        end = next((i for i in range(start + 1, len(rows)) if rows[i].startswith("#")), len(rows))
        last = end                                   # after the section's last non-blank line
        while last > start + 1 and not rows[last - 1].strip():
            last -= 1
        rows[last:last] = lines
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf8", newline="") as f:
            f.write(nl.join(rows))
        os.replace(tmp, p)
    return dict(notes(), added=entry)


def health():
    try:
        pic = picture_health()
    except Exception as e:                      # picture_words.json half-saved, etc.: show it on the page
        pic = dict(status="error", error="%s: %s" % (type(e).__name__, e))
    try:                                        # the Moves page vs the engine: every verb / key / look described?
        mv = dict(gaps=MV.undocumented())
    except Exception as e:
        mv = dict(error="%s: %s" % (type(e).__name__, e))
    return dict(picture=pic, setup=setup_health(), moves=mv)


# ---------------------------------------------------------------- routes: health and notes

def get_health(h):
    return h._json(health())


def get_notes(h):
    return h._json(notes())


def get_version(h):                                  # the sidebar's version line and help links
    return h._json(version_info())


def get_update(h):
    # local status only (no network). Use POST /api/update/check to fetch from GitHub.
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import update_engine as UE
    return h._json(dict(UE.status(fetch=False), backup_personal=ST.update_backup_enabled()))


def post_health_setup(h):                            # run setup_check.py (look only) in the background
    return h._json(start_setup_check())


def post_health_baseline(h):                         # checkall --save: accept today's picture check as the baseline
    return h._json(save_picture_baseline())


def _update_source(body):
    """Which zip to update from: 'main' (the default) or 'release'. Anything else is None (refused)."""
    src = body.get("source", "main") if isinstance(body, dict) else "main"
    if src is None or src == "":
        return "main"
    return src if src in ("main", "release") else None


_BAD_SOURCE = "Unknown update source (use 'main' or 'release')."


def post_update_check(h):
    body = h._body()
    if body is None:
        return
    src = _update_source(body)
    if src is None:
        return h._json(dict(ok=False, error=_BAD_SOURCE))
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import update_engine as UE
    return h._json(dict(UE.status(fetch=True, source=src), backup_personal=ST.update_backup_enabled()))


def post_update_apply(h):
    body = h._body()
    if body is None:
        return
    if not body.get("confirm"):
        return h._json(dict(ok=False, error="Confirmation required. Nothing was changed."))
    src = _update_source(body)
    if src is None:
        return h._json(dict(ok=False, error=_BAD_SOURCE))
    # Older dashboard clients never asked to skip a backup. New clients send the confirmed choice, which must
    # still match the saved preference; a stale tab must not silently skip a backup or change the user's choice.
    backup_personal = body.get("backup_personal", True)
    if not isinstance(backup_personal, bool):
        return h._json(dict(ok=False, error="backup_personal must be true or false."))
    if "backup_personal" in body and backup_personal != ST.update_backup_enabled():
        return h._json(dict(ok=False, error="Backup preference changed. Reload the dashboard and confirm again."))
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import update_engine as UE
    if not UE.git_available():
        # ZIP installs always keep the overwrite backup for rollback, even if the personal snapshot is disabled.
        try:
            res = UE.apply_zip_update(source=src, backup_personal=backup_personal)
        except Exception as e:                      # never let an update problem kill the server
            return h._json(dict(ok=False, updated=False, error="Zip update failed: %s" % e))
        return h._json(res)
    # Apply is explicit (confirm=true); the source is ignored for git.
    return h._json(UE.apply_git_update(backup_personal=backup_personal))


def post_notes_trap(h):                              # {section, lead, detail, videos}: a new staging trap
    body = h._body()
    if body is None:
        return
    try:
        return h._json(add_trap(str(body.get("section", "")), body.get("lead", ""),
                                body.get("detail", ""), body.get("videos", "")))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


def post_notes_save(h):                              # {key, text, mtime}: the Notes page's Edit
    body = h._body(limit=1100000)
    if body is None:
        return
    try:
        return h._json(save_note(str(body.get("key", "")), body.get("text", ""), body.get("mtime")))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


GET = [
    ("/api/health", get_health),
    ("/api/notes", get_notes),
    ("/api/version", get_version),
    ("/api/update", get_update),
]
POST = [
    ("/api/health/setup", post_health_setup),
    ("/api/health/baseline", post_health_baseline),
    ("/api/notes/trap", post_notes_trap),
    ("/api/notes/save", post_notes_save),
    ("/api/update/check", post_update_check),
    ("/api/update/apply", post_update_apply),
]
