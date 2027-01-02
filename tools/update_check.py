"""Checks for tools/update_engine.py (#39, the one-step engine update). No network, no real files.

    python tools/update_check.py --check      run every check (CI)

Everything happens in temporary folders: a made-up project for the backup rules, and a temporary "origin" git repo
with a clone for the update rules. update_engine.ROOT / BACKUPS / RELEASE_NOTES are pointed at the temp folders, and
the `setup_check.py --fix` step is stubbed so nothing is installed. Zip fetch/status paths are fully stubbed (no
sockets, no real HTTP). The real my-notes/, settings.json, keys.env and clips are never read.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import io
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import types
import urllib.request
import warnings
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import update_engine as UE  # noqa: E402
import settings as ST  # noqa: E402

BAD = []


def expect(cond, what):
    if not cond:
        BAD.append(what)
        print("FAIL", what)


def write(path, data=b"x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode("utf8"))


def point_at(root):
    UE.ROOT = root
    UE.BACKUPS = os.path.join(root, "bounce", "out", "update-backups")
    UE.RELEASE_NOTES = os.path.join(root, "RELEASE_NOTES.md")


# ------------------------------------------------------------------ release notes

def check_release_notes():
    p = UE._parse_release_notes
    s = p("# Notes\n\nintro\n\n## Unreleased\n- a\n- b\n\n## 1.4: Copper Wire\nShiny.\n\n## 1.3\nold\n")
    expect([x["title"] for x in s] == ["Unreleased", "1.4: Copper Wire", "1.3"], "notes: section titles %r" % s)
    expect(s[0]["body"] == "- a\n- b", "notes: Unreleased body %r" % s[0]["body"])
    expect(s[1]["body"] == "Shiny.", "notes: version body %r" % s[1]["body"])
    expect("intro" not in json.dumps(s), "notes: text before the first ## is dropped")
    c = p("## Unreleased\r\n- a\r\n\r\n## 1.4: Copper Wire\r\nbody\r\n")
    expect([x["title"] for x in c] == ["Unreleased", "1.4: Copper Wire"], "notes: CRLF titles %r" % c)
    expect(all("\r" not in x["body"] and "\r" not in x["title"] for x in c), "notes: CRLF leaves no \\r")
    expect(c[0]["body"] == "- a" and c[1]["body"] == "body", "notes: CRLF bodies %r" % c)
    expect(p("") == [], "notes: empty text gives no sections")
    expect(p("no headings here\n") == [], "notes: text without ## gives no sections")
    # the writer's template comment is not a release (it once showed up as a fake "1.4: Copper Wire")
    t = p("## Unreleased\n- a\n\n<!-- When a milestone ships, add a section like:\n## 1.4: Copper Wire\n- bullets\n-->\n")
    expect([x["title"] for x in t] == ["Unreleased"], "notes: commented-out section is not a release %r" % t)
    expect(t[0]["body"] == "- a", "notes: no comment leftovers in the body %r" % t[0]["body"])
    real = p(UE.release_notes_text())
    expect("<!--" not in json.dumps(real) and "-->" not in json.dumps(real),
           "notes: the real RELEASE_NOTES.md shows no comment leftovers")
    expect(bool(real) and real[0]["title"] == "Unreleased", "notes: the first real section is Unreleased")
    shipped = [x for x in real if x["title"] != "Unreleased"]
    expect("1.2: Golden Lantern" in [x["title"] for x in shipped], "notes: the 1.2: Golden Lantern section is there")
    expect(all(x["body"].strip() for x in shipped), "notes: every released section has a body")


# ------------------------------------------------------------------ backups

def check_backup(tmp):
    root = os.path.join(tmp, "proj")
    point_at(root)
    big = UE.CLIP_MAX_BYTES + 1
    files = {
        "settings.json": b'{"level": "beginner"}',
        "keys.env": b"SECRET=1",
        "my-notes/video-ledger.md": b"ledger",
        "my-notes/sub/deep.txt": b"deep",
        "my-notes/.backups/old.txt": b"old backup",
        "bounce/clips/vid/script.txt": b"hello",
        "bounce/clips/vid/plan.json": b"{}",
        "bounce/clips/vid/beats_1.json": b"{}",
        "bounce/clips/vid/whatever.md": b"md",
        "bounce/clips/vid/audio/voice.mp3": b"mp3",
        "bounce/clips/vid/audio/timings.json": b"{}",
        "bounce/clips/vid/preprod/doc.md": b"doc",
        "bounce/clips/vid/out.mp4": b"render",
        "bounce/clips/vid/frames/0001.png": b"png",
        "bounce/clips/vid/renders/r.png": b"png",
        "bounce/clips/vid/notes.txt": b"n" * big,          # over the size cap
        "bounce/clips/vid/audio/huge.wav": b"w" * big,     # over the size cap, inside audio/
        "bounce/clips/.bin/script.txt": b"bin",
        "Project/other/script.txt": b"legacy",
    }
    for rel, data in files.items():
        write(os.path.join(root, *rel.split("/")), data)
    before = {rel: open(os.path.join(root, *rel.split("/")), "rb").read() for rel in files}

    arcs = [arc for _fp, arc in UE.backup_files()]
    must = ["settings.json", "keys.env", "my-notes/video-ledger.md", "my-notes/sub/deep.txt",
            "bounce/clips/vid/script.txt", "bounce/clips/vid/plan.json", "bounce/clips/vid/beats_1.json",
            "bounce/clips/vid/whatever.md", "bounce/clips/vid/audio/voice.mp3",
            "bounce/clips/vid/audio/timings.json", "bounce/clips/vid/preprod/doc.md", "Project/other/script.txt"]
    never = ["my-notes/.backups/old.txt", "bounce/clips/vid/out.mp4", "bounce/clips/vid/frames/0001.png",
             "bounce/clips/vid/renders/r.png", "bounce/clips/vid/notes.txt", "bounce/clips/vid/audio/huge.wav",
             "bounce/clips/.bin/script.txt"]
    for m in must:
        expect(m in arcs, "backup: should include %s" % m)
    for n in never:
        expect(n not in arcs, "backup: should skip %s" % n)
    expect(len(arcs) == len(set(arcs)), "backup: no duplicate entries")
    expect(all("\\" not in a for a in arcs), "backup: arc names use /")

    r = UE.make_backup()
    expect(os.path.isfile(r["path"]) and r["path"].startswith(UE.BACKUPS), "backup: zip written under BACKUPS")
    expect(not os.path.exists(r["path"] + ".tmp"), "backup: no .tmp left behind")
    with zipfile.ZipFile(r["path"]) as z:
        names = set(z.namelist())
        expect("backup-manifest.json" in names, "backup: zip has backup-manifest.json")
        man = json.loads(z.read("backup-manifest.json"))
        expect(sorted(man["files"]) == sorted(arcs), "backup: manifest lists the files")
        expect(r["count"] == len(arcs), "backup: count %s vs %s" % (r["count"], len(arcs)))
        expect(z.read("keys.env") == b"SECRET=1", "backup: keys.env copied byte for byte")
        expect(z.read("bounce/clips/vid/script.txt") == b"hello", "backup: clip script copied")
    expect(set(names) - {"backup-manifest.json"} == set(arcs), "backup: zip holds exactly the listed files")
    r2 = UE.make_backup()
    expect(r2["path"] != r["path"] and os.path.isfile(r["path"]) and os.path.isfile(r2["path"]),
           "backup: two backups in the same second get different names")
    after = {rel: open(os.path.join(root, *rel.split("/")), "rb").read() for rel in files}
    expect(before == after, "backup: original files untouched")

    # empty project: still a valid zip with a manifest
    empty = os.path.join(tmp, "empty")
    os.makedirs(empty)
    point_at(empty)
    r3 = UE.make_backup()
    with zipfile.ZipFile(r3["path"]) as z3:
        expect(z3.namelist() == ["backup-manifest.json"] and r3["count"] == 0, "backup: empty project -> manifest only")


def check_backup_edges(tmp):
    # a file that can't be read is counted as skipped, not written: count == manifest == zip
    root = os.path.join(tmp, "edge1")
    point_at(root)
    write(os.path.join(root, "my-notes", "a.md"), b"a")
    real_files = UE.backup_files
    UE.backup_files = lambda skipped=None: real_files(skipped) + [(os.path.join(root, "nope.bin"), "my-notes/nope.bin")]
    try:
        r = UE.make_backup()
    finally:
        UE.backup_files = real_files
    with zipfile.ZipFile(r["path"]) as z:
        man = json.loads(z.read("backup-manifest.json"))
        expect(man["files"] == ["my-notes/a.md"] and r["count"] == 1, "backup: count only counts files written %r" % r["count"])
        expect(r["skipped"] == ["my-notes/nope.bin"] and man["skipped"] == r["skipped"], "backup: unreadable file reported %r" % r["skipped"])
        expect(set(z.namelist()) == {"my-notes/a.md", "backup-manifest.json"}, "backup: zip matches manifest")

    # my-notes that is a symlink/junction to elsewhere is still backed up, under its own name
    root = os.path.join(tmp, "edge2")
    elsewhere = os.path.join(tmp, "elsewhere_notes")
    outside = os.path.join(tmp, "outside_secret.txt")
    write(os.path.join(elsewhere, "ledger.md"), b"ledger")
    write(os.path.join(elsewhere, "sub", "deep.md"), b"deep")
    write(outside, b"not mine")
    os.makedirs(root)
    link = os.path.join(root, "my-notes")
    try:
        os.symlink(elsewhere, link, target_is_directory=True)
    except (OSError, NotImplementedError, AttributeError):
        print("skip: can't create a directory symlink here (no privilege), symlink backup case not run")
        return
    file_link = os.path.join(elsewhere, "leak.md")
    try:
        os.symlink(outside, file_link)
    except (OSError, NotImplementedError):
        file_link = None
    point_at(root)
    skipped = []
    pairs = UE.backup_files(skipped)
    arcs = sorted(arc for _fp, arc in pairs)
    want = ["my-notes/ledger.md", "my-notes/sub/deep.md"]
    expect(arcs == want, "backup: symlinked my-notes backed up by its own name %r" % arcs)
    expect(all("\\" not in a and not os.path.isabs(a) and ".." not in a.split("/") for a in arcs), "backup: arc names relative with /")
    if file_link:
        expect(skipped == ["my-notes/leak.md"], "backup: file linking outside my-notes is skipped and reported %r" % skipped)
        r = UE.make_backup()
        expect(r["skipped"] == ["my-notes/leak.md"] and r["count"] == 2, "backup: make_backup reports skipped %r" % r)
        with zipfile.ZipFile(r["path"]) as z:
            expect(b"not mine" not in b"".join(z.read(n) for n in z.namelist()), "backup: outside file content not in zip")


# ------------------------------------------------------------------ git update

def git(cwd, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM="1")
    r = subprocess.run(["git", "-C", cwd, "-c", "commit.gpgsign=false", *args], capture_output=True, text=True,
                       env=env)
    if r.returncode:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr))
    return r.stdout


def commit(cwd, rel, data, msg):
    write(os.path.join(cwd, *rel.split("/")), data)
    git(cwd, "add", "-A")
    git(cwd, "commit", "-q", "-m", msg)


def make_pair(tmp, name):
    """origin (bare) + a seed working copy that pushes to it + a clone to update. Returns (origin, seed, clone)."""
    origin = os.path.join(tmp, name + "-origin.git")
    seed = os.path.join(tmp, name + "-seed")
    clone = os.path.join(tmp, name + "-clone")
    os.makedirs(origin)
    git(origin, "init", "-q", "--bare", "-b", "main")
    os.makedirs(seed)
    git(seed, "init", "-q", "-b", "main")
    git(seed, "remote", "add", "origin", origin)
    commit(seed, "engine.py", "v1\n", "first")
    commit(seed, "RELEASE_NOTES.md", "## Unreleased\n- one\n", "notes")
    git(seed, "push", "-q", "-u", "origin", "main")
    subprocess.run(["git", "clone", "-q", origin, clone], check=True, capture_output=True)
    return origin, seed, clone


def check_git(tmp):
    for value in (None, "false", 0, [], {}, True):
        expect(ST.update_backup_enabled({"update_backup": value}) is True,
               "backup preference: invalid or true value stays safe %r" % (value,))
    expect(ST.update_backup_enabled({}) is True, "backup preference: missing defaults on")
    expect(ST.update_backup_enabled({"update_backup": False}) is False, "backup preference: explicit false opts out")
    fixes = []
    real_run = UE._run

    def fake_run(args, *a, **k):
        if any(str(x).endswith("setup_check.py") for x in args):
            fixes.append(list(args))
            return type("R", (), {"returncode": 0, "stdout": "fixed", "stderr": "", "ok": True})()
        return real_run(args, *a, **k)

    UE._run = fake_run
    try:
        # --- up to date: no backup, no pull
        _o, seed, clone = make_pair(tmp, "a")
        point_at(clone)
        write(os.path.join(clone, "settings.json"), "{}")
        st = UE.status(fetch=True)
        expect(st["git"] is True, "git: detected")
        expect(st["fetch"]["ran"] and st["fetch"]["ok"], "git: fetch from the temp origin ok %r" % st["fetch"])
        expect(st["branch"] == "main" and st["upstream"] == "origin/main", "git: branch/upstream %r %r" % (
            st["branch"], st["upstream"]))
        expect(st["behind"] == 0 and st["ahead"] == 0 and st["commits"] == [], "git: up to date counts")
        expect(st["can_pull"] is False, "git: nothing to pull -> can_pull False")
        expect(st["latest_note"] == "" and st["notes"] and st["notes"][0]["title"] == "Unreleased",
               "git: release notes picked up %r" % st["notes"])
        res = UE.apply_git_update()
        expect(res["ok"] and res["updated"] is False and res["backup"] is None, "git: up to date -> no update %r" % res)
        expect(not os.path.exists(UE.BACKUPS), "git: up to date makes no backup")
        expect(fixes == [], "git: up to date does not run setup_check")

        # --- behind by two commits
        commit(seed, "engine.py", "v2\n", "second change")
        commit(seed, "extra.py", "e\n", "third change")
        git(seed, "push", "-q", "origin", "main")
        st = UE.status(fetch=False)
        expect(st["behind"] == 0, "git: without fetch the clone cannot know yet")
        st = UE.status(fetch=True)
        expect(st["behind"] == 2 and st["ahead"] == 0, "git: behind 2 (%r)" % st["behind"])
        expect([c["subject"] for c in st["commits"]] == ["third change", "second change"],
               "git: commit list newest first %r" % st["commits"])
        expect(all(c["commit"] and len(c["date"]) == 10 for c in st["commits"]), "git: commits have hash and date")
        expect(st["can_pull"] is True and st["dirty_blocking"] == [], "git: behind and clean -> can_pull")

        # --- untracked files do not block; dirty tracked files do
        write(os.path.join(clone, "my-notes", "private.md"), "mine")
        write(os.path.join(clone, "untracked_new.txt"), "u")
        st = UE.status(fetch=False)
        expect(any(d["status"] == "??" for d in st["dirty"]) and st["dirty_blocking"] == [] and st["can_pull"],
               "git: untracked files do not block %r" % st["dirty"])
        write(os.path.join(clone, "engine.py"), "my local edit\n")
        st = UE.status(fetch=False)
        expect([d["path"] for d in st["dirty_blocking"]] == ["engine.py"] and st["can_pull"] is False,
               "git: dirty tracked file blocks %r" % st["dirty_blocking"])
        res = UE.apply_git_update()
        expect(res["ok"] is False and res["backup"] is None and res.get("dirty"), "git: dirty -> refused %r" % res)
        expect(open(os.path.join(clone, "engine.py")).read() == "my local edit\n", "git: dirty edit not overwritten")
        expect(not os.path.exists(UE.BACKUPS), "git: dirty -> no backup made")
        expect(fixes == [], "git: dirty -> setup_check not run")
        git(clone, "checkout", "--", "engine.py")

        # --- real update: backup first, ff-only pull, setup_check --fix
        order = []
        real_backup = UE.make_backup

        def spy_backup():
            order.append(("backup", git(clone, "rev-parse", "HEAD").strip()))
            return real_backup()

        UE.make_backup = spy_backup
        head_before = git(clone, "rev-parse", "HEAD").strip()
        try:
            res = UE.apply_git_update()
        finally:
            UE.make_backup = real_backup
        head_after = git(clone, "rev-parse", "HEAD").strip()
        expect(res["ok"] and res["updated"] is True, "git: update succeeds %r" % {k: res.get(k) for k in ("ok", "error", "detail")})
        expect(order == [("backup", head_before)], "git: backup taken before the pull (HEAD unchanged then)")
        expect(head_after == git(seed, "rev-parse", "HEAD").strip(), "git: clone fast-forwarded to origin")
        expect(open(os.path.join(clone, "engine.py")).read() == "v2\n", "git: new engine file content")
        expect(res["backup"] and os.path.isfile(res["backup"]["path"]), "git: backup zip exists")
        with zipfile.ZipFile(res["backup"]["path"]) as z:
            n = set(z.namelist())
            expect("settings.json" in n and "my-notes/private.md" in n, "git: backup holds personal files %s" % n)
            expect("engine.py" not in n and "untracked_new.txt" not in n, "git: backup holds no engine files")
        expect(os.path.exists(os.path.join(clone, "untracked_new.txt")), "git: untracked file survived the update")
        expect(open(os.path.join(clone, "my-notes", "private.md")).read() == "mine", "git: my-notes untouched")
        expect(len(fixes) == 1 and fixes[0][-1] == "--fix", "git: setup_check --fix ran once (stubbed)")
        expect(res["setup_fix"]["ok"] and res["status_after"]["behind"] == 0, "git: status_after is up to date")

        # --- cannot fast-forward (diverged): backup is kept, pull fails cleanly, nothing lost
        commit(seed, "engine.py", "v3\n", "upstream v3")
        git(seed, "push", "-q", "origin", "main")
        commit(clone, "engine.py", "local v3\n", "local commit")
        UE.status(fetch=True)
        fixes.clear()
        res = UE.apply_git_update()
        expect(res["ok"] is False and res["backup"] and os.path.isfile(res["backup"]["path"]),
               "git: diverged -> ok False with a backup %r" % res.get("error"))
        expect(open(os.path.join(clone, "engine.py")).read() == "local v3\n", "git: diverged keeps local commit")
        expect(fixes == [], "git: failed pull does not run setup_check")
        existing = sorted(os.listdir(UE.BACKUPS))
        res = UE.apply_git_update(backup_personal=False)
        expect(res["ok"] is False and res["backup"] is None and "skipped" in res["error"],
               "git: diverged without personal backup is reported accurately %r" % res)
        expect(sorted(os.listdir(UE.BACKUPS)) == existing and fixes == [], "git: opt-out keeps existing backups")

        # --- explicit opt-out: a successful fast-forward creates no personal ZIP, while default behavior above stays safe
        _o, skip_seed, skip_clone = make_pair(tmp, "skip-backup")
        point_at(skip_clone)
        write(os.path.join(skip_clone, "settings.json"), '{"update_backup": false}')
        write(os.path.join(skip_clone, "my-notes", "private.md"), "mine")
        commit(skip_seed, "engine.py", "v2\n", "upstream v2")
        git(skip_seed, "push", "-q", "origin", "main")
        UE.status(fetch=True)
        res = UE.apply_git_update(backup_personal=False)
        expect(res["ok"] and res["updated"] and res["backup"] is None, "git: opt-out update succeeds %r" % res)
        expect(not os.path.exists(UE.BACKUPS), "git: no personal ZIP or backup directory created")
        expect(open(os.path.join(skip_clone, "engine.py")).read() == "v2\n", "git: opt-out got new engine")
        expect(open(os.path.join(skip_clone, "my-notes", "private.md")).read() == "mine", "git: opt-out keeps notes")
        expect(len(fixes) == 1 and fixes[0][-1] == "--fix", "git: opt-out still runs setup_check --fix")
        fixes.clear()

        # --- no upstream
        lone = os.path.join(tmp, "lone")
        os.makedirs(lone)
        git(lone, "init", "-q", "-b", "main")
        commit(lone, "a.txt", "a", "a")
        point_at(lone)
        st = UE.status(fetch=False)
        expect(st["upstream"] == "" and st["error"] and st["can_pull"] is False, "git: no upstream explained")
        res = UE.apply_git_update()
        expect(res["ok"] is False and res["backup"] is None, "git: no upstream -> refused, no backup")

        # --- git incoming notes (local temp origin/clone only; git status must not use _http_get)
        real_http_get = UE._http_get

        def no_http(*args, **kwargs):
            raise AssertionError("git status must not call _http_get")

        UE._http_get = no_http
        try:
            commit(seed, "RELEASE_NOTES.md",
                   "## Unreleased\n- brand new upstream feature\n\n## 1.2: Golden Lantern\n- shipped thing\n",
                   "upstream notes")
            git(seed, "push", "-q", "origin", "main")
            point_at(clone)
            st = UE.status(fetch=True)
            expect(st["notes"] and st["notes"][0]["title"] == "Unreleased", "git incoming notes: Unreleased first %r" % st["notes"])
            expect("brand new upstream feature" in st["notes"][0]["body"], "git incoming notes: body has upstream change %r" % st["notes"])
            expect(st["latest_note"] == "1.2: Golden Lantern", "git incoming notes: latest_note %r" % st["latest_note"])
        finally:
            UE._http_get = real_http_get

        # --- a git worktree (.git is a FILE) is a git install: git path used, zip update refused
        wt = os.path.join(tmp, "a-worktree")
        git(clone, "worktree", "add", "-q", "-b", "wt-branch", wt)
        point_at(wt)
        expect(os.path.isfile(os.path.join(wt, ".git")) and UE.git_available() is True, "git worktree: detected as git")
        st = UE.status(fetch=False)
        expect(st["git"] is True and st["branch"] == "wt-branch" and st["commit"], "git worktree: status via git %r" % (
            {k: st[k] for k in ("git", "branch", "commit", "error")},))
        listing = sorted(os.listdir(UE.BACKUPS)) if os.path.isdir(UE.BACKUPS) else []
        UE._http_get = no_http
        try:
            res = UE.apply_zip_update("main")
        finally:
            UE._http_get = real_http_get
        expect(res["ok"] is False and res["backup"] is None
               and (sorted(os.listdir(UE.BACKUPS)) if os.path.isdir(UE.BACKUPS) else []) == listing,
               "git worktree: zip update refused, no new backup %r" % (res.get("error"),))
        res = UE.apply_git_update()
        expect(res["ok"] is False and res["backup"] is None, "git worktree: no upstream -> git update refused cleanly %r" % (res,))

        # --- not a git install (no .git)
        plain = os.path.join(tmp, "plain")
        os.makedirs(plain)
        write(os.path.join(plain, "RELEASE_NOTES.md"), "## Unreleased\n- x\n\n## 1.4: Copper Wire\nbody\n")
        point_at(plain)
        st = UE.status(fetch=False)
        expect(st["git"] is False, "zip: status without git")
        expect(st["fetch"]["ran"] is False, "zip: fetch=False makes no fetch")
        expect(st["latest_note"] == "1.4: Copper Wire", "zip: latest_note skips Unreleased %r" % st["latest_note"])
        expect(len(st["notes"]) == 1 and st["notes"][0]["title"] == "Unreleased", "zip: notes = first section")
        expect(st["can_pull"] is False, "zip: fetch=False never offers pull")
        res = UE.apply_git_update()
        expect(res["ok"] is False and res["backup"] is None and not os.path.exists(UE.BACKUPS),
               "zip: apply_git_update refuses on a non-git copy")
    finally:
        UE._run = real_run


# ------------------------------------------------------------------ zip status (offline, fully stubbed)

def check_zip_status(tmp):
    base = os.path.join(tmp, "zip_status")
    os.makedirs(base, exist_ok=True)
    saved = (UE.ROOT, UE.BACKUPS, UE.RELEASE_NOTES, UE._http_get, UE._run)
    real_create_connection = socket.create_connection
    real_socket_connect = socket.socket.connect
    had_origin_web = hasattr(UE, "_origin_web")
    real_origin_web = getattr(UE, "_origin_web", None)
    SHA_A = "a" * 40
    SHA_B = "b" * 40
    SHA_M = "c" * 40

    def cj(sha, date="2026-12-30T12:00:00Z", msg="subject line\nbody"):
        return {"sha": sha, "commit": {"committer": {"date": date}, "message": msg}}

    def make_folder(name, marker=None):
        folder = os.path.join(base, name)
        os.makedirs(folder, exist_ok=True)
        write(os.path.join(folder, "RELEASE_NOTES.md"), "## Unreleased\n- local old\n")
        if marker is not None:
            write(os.path.join(folder, ".engine-update.json"), json.dumps(marker))
        point_at(folder)
        return folder

    def expect_types(st, label):
        expected_17 = {
            "git", "root", "web", "branch", "commit", "date", "upstream", "behind", "ahead",
            "commits", "notes", "latest_note", "fetch", "can_pull", "dirty", "dirty_blocking", "error",
        }
        expect(set(st.keys()) == expected_17, label + ": exact 17 keys %r" % (sorted(st.keys()),))
        expect(isinstance(st["git"], bool), label + ": git bool")
        for key in ("root", "web", "branch", "commit", "date", "upstream", "latest_note", "error"):
            expect(isinstance(st[key], str), label + ": %s str" % key)
        for key in ("behind", "ahead"):
            expect(type(st[key]) is int, label + ": %s int" % key)
        for key in ("commits", "notes", "dirty", "dirty_blocking"):
            expect(isinstance(st[key], list), label + ": %s list" % key)
        expect(isinstance(st["can_pull"], bool), label + ": can_pull bool")
        expect(isinstance(st["fetch"], dict), label + ": fetch dict")
        expect(set(st["fetch"].keys()) == {"ran", "ok", "error"}, label + ": fetch keys %r" % (sorted(st["fetch"].keys()),))
        expect(isinstance(st["fetch"]["ran"], bool), label + ": fetch.ran bool")
        expect(isinstance(st["fetch"]["ok"], bool), label + ": fetch.ok bool")
        expect(isinstance(st["fetch"]["error"], str), label + ": fetch.error str")
        for item in st["commits"]:
            expect(set(item.keys()) == {"commit", "date", "subject"}, label + ": commit keys %r" % (sorted(item.keys()),))
            expect(all(isinstance(item[k], str) for k in ("commit", "date", "subject")), label + ": commit value types")
        for item in st["notes"]:
            expect(set(item.keys()) == {"title", "body"}, label + ": note keys %r" % (sorted(item.keys()),))

    def set_strict_network_block():
        def blocked_connect(*args, **kwargs):
            raise AssertionError("network forbidden in offline zip status tests")

        socket.create_connection = blocked_connect
        socket.socket.connect = blocked_connect

    calls = []
    routes = {}

    def fake_http(url, timeout=30, max_bytes=16777216):
        calls.append(url)
        if url not in routes:
            expect(False, "zip status: unstubbed URL %r" % (url,))
            raise RuntimeError("unstubbed test URL " + url)
        value = routes[url]
        if callable(value):
            result = value(url, timeout=timeout, max_bytes=max_bytes)
        else:
            result = value
        if isinstance(result, str):
            return result.encode("utf-8")
        return result

    def fake_run(*args, **kwargs):
        raise AssertionError("subprocess forbidden in zip status tests")

    set_strict_network_block()
    UE._http_get = fake_http
    UE._run = fake_run
    if had_origin_web:
        UE._origin_web = lambda: (_ for _ in ()).throw(AssertionError("_origin_web forbidden in zip status tests"))

    try:
        # (ix) pure URL validation and redirect handling (no sockets/HTTP)
        UE._validate_https_url("https://codeload.github.com/owner/repo/zip/x")
        UE._validate_https_url("https://github.com/a/b/archive/c.zip")
        for bad in (
            "http://github.com/a",
            "https://evil.example/a",
            "https://github.com:8443/a",
            "https://user:pw@github.com/a",
            "https://github.com./a",
            "ftp://github.com/a",
        ):
            try:
                UE._validate_https_url(bad)
                expect(False, "zip status: unsafe URL accepted %r" % (bad,))
            except RuntimeError:
                pass
            except Exception as e:
                expect(False, "zip status: unsafe URL wrong error %r %r" % (bad, e))

        req = urllib.request.Request("https://github.com/a/b/archive/x.zip", headers={"Authorization": "Bearer test", "User-Agent": "t"})
        handler = UE._SafeRedirectHandler()
        headers = http.client.HTTPMessage()
        new_req = handler.redirect_request(req, None, 302, "Found", headers, "https://codeload.github.com/a/b/zip/x")
        expect(new_req is not None, "zip status: redirect returned request")
        expect(new_req.get_header("Authorization") is None, "zip status: cross-host Authorization stripped")
        expect(new_req.get_header("User-agent") == "t" or new_req.get_header("User-Agent") == "t", "zip status: User-Agent preserved")
        for bad_target in ("https://evil.example/steal", "http://codeload.github.com/x"):
            try:
                handler.redirect_request(req, None, 302, "Found", headers, bad_target)
                expect(False, "zip status: bad redirect accepted %r" % (bad_target,))
            except Exception:
                pass

        # (i) fetch=False makes zero network/subprocess calls
        for marker in (None, {"sha": SHA_A, "short_sha": SHA_A[:7], "date": "2026-12-29", "source": "main", "ref": "main", "tag": ""}):
            for src in ("main", "release", "bogus"):
                calls[:] = []
                make_folder("nofetch_%s_%s" % (src, "m" if marker else "n"), marker=marker)
                st = UE.status(fetch=False, source=src)
                expect(calls == [], "zip status: fetch=False made HTTP calls %r" % (calls,))
                expect(st["git"] is False, "zip status: fetch=False git False")
                expect(st["fetch"]["ran"] is False, "zip status: fetch=False ran False")
                expect_types(st, "zip fetch=False %s" % src)
                if marker:
                    expect(st["commit"] == SHA_A[:7], "zip status: marker commit shown")
                    expect(st["date"] == "2026-12-29", "zip status: marker date shown")
                    expect(st["upstream"] == "main", "zip status: marker upstream shown")
                else:
                    expect(st["commit"] == "", "zip status: no marker commit empty")

        # (ii) main target, no marker
        calls[:] = []
        routes.clear()
        make_folder("main_no_marker")
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/main"] = json.dumps(cj(SHA_A, msg="newest change\nbody")).encode("utf-8")
        routes["https://raw.githubusercontent.com/GabrielMinecraft/town-story-engine-community/%s/RELEASE_NOTES.md" % SHA_A] = b"## Unreleased\n- new thing\n\n## 1.4: Copper Wire\n- body\n"
        st = UE.status(fetch=True, source="main")
        expect(st["fetch"] == {"ran": True, "ok": True, "error": ""}, "zip status ii: fetch %r" % (st["fetch"],))
        expect(st["upstream"] == "main", "zip status ii: upstream")
        expect(len(st["notes"]) == 2 and st["notes"][0]["title"] == "Unreleased", "zip status ii: notes %r" % (st["notes"],))
        expect("new thing" in st["notes"][0]["body"], "zip status ii: unreleased body")
        expect(st["latest_note"] == "1.4: Copper Wire", "zip status ii: latest note %r" % (st["latest_note"],))
        expect(st["behind"] == 1 and st["can_pull"] is True, "zip status ii: update offered")
        expect(st["commit"] == "", "zip status ii: commit remains local marker")
        expect(not any("/compare/" in u for u in calls), "zip status ii: compare not requested %r" % (calls,))
        expect(st["commits"] and set(st["commits"][0].keys()) == {"commit", "date", "subject"}, "zip status ii: commit keys")
        expect_types(st, "zip status ii")

        # (iii) marker matches target sha
        calls[:] = []
        routes.clear()
        make_folder("marker_match", marker={"sha": SHA_A, "short_sha": SHA_A[:7], "date": "2026-12-29", "source": "main", "ref": "main", "tag": ""})
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/main"] = json.dumps(cj(SHA_A)).encode("utf-8")
        routes["https://raw.githubusercontent.com/GabrielMinecraft/town-story-engine-community/%s/RELEASE_NOTES.md" % SHA_A] = b"## Unreleased\n- same\n"
        st = UE.status(fetch=True, source="main")
        expect(st["behind"] == 0 and st["can_pull"] is False and st["error"] == "", "zip status iii: up to date %r" % ({k: st[k] for k in ('behind', 'can_pull', 'error')},))
        expect(st["commit"] == SHA_A[:7], "zip status iii: marker sha shown")
        expect(not any("/compare/" in u for u in calls), "zip status iii: compare not requested %r" % (calls,))

        # (iv) marker differs, compare ahead
        calls[:] = []
        routes.clear()
        make_folder("marker_ahead", marker={"sha": SHA_M, "short_sha": SHA_M[:7], "date": "2026-12-20", "source": "main", "ref": "main", "tag": ""})
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/main"] = json.dumps(cj(SHA_A, msg="newest change")).encode("utf-8")
        routes["https://raw.githubusercontent.com/GabrielMinecraft/town-story-engine-community/%s/RELEASE_NOTES.md" % SHA_A] = b"## Unreleased\n- x\n"
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/compare/%s...%s" % (SHA_M, SHA_A)] = json.dumps({
            "status": "ahead", "ahead_by": 3, "behind_by": 0,
            "commits": [cj(SHA_B, msg="older of two"), cj(SHA_A, msg="newest change")],
        }).encode("utf-8")
        st = UE.status(fetch=True, source="main")
        expect(st["behind"] == 3 and st["can_pull"] is True and st["error"] == "", "zip status iv: ahead %r" % ({k: st[k] for k in ('behind', 'can_pull', 'error')},))
        expect(st["commits"] and st["commits"][0]["subject"] == "newest change", "zip status iv: newest first %r" % (st["commits"],))
        expect(all(set(c.keys()) == {"commit", "date", "subject"} for c in st["commits"]), "zip status iv: commit keys")

        # (v) release source, behind -> no downgrade
        calls[:] = []
        routes.clear()
        make_folder("release_behind", marker={"sha": SHA_M, "short_sha": SHA_M[:7], "date": "2026-12-20", "source": "release", "ref": "v1.0.0", "tag": "v1.0.0"})
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/releases/latest"] = b'{"tag_name": "v1.2.0"}'
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/v1.2.0"] = json.dumps(cj(SHA_B)).encode("utf-8")
        routes["https://raw.githubusercontent.com/GabrielMinecraft/town-story-engine-community/%s/RELEASE_NOTES.md" % SHA_B] = b"## 1.2: Golden Lantern\n- shipped\n"
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/compare/%s...%s" % (SHA_M, SHA_B)] = json.dumps({
            "status": "behind", "ahead_by": 0, "behind_by": 10, "commits": [],
        }).encode("utf-8")
        st = UE.status(fetch=True, source="release")
        expect(st["upstream"] == "v1.2.0", "zip status v: release upstream %r" % (st["upstream"],))
        expect(st["fetch"]["ok"] is True, "zip status v: fetch ok")
        expect(st["can_pull"] is False and st["behind"] == 0, "zip status v: no downgrade")
        expect("older than or has diverged" in st["error"], "zip status v: downgrade message %r" % (st["error"],))
        # bogus falls back to main
        calls[:] = []
        routes.clear()
        make_folder("bogus_source")
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/main"] = json.dumps(cj(SHA_A)).encode("utf-8")
        routes["https://raw.githubusercontent.com/GabrielMinecraft/town-story-engine-community/%s/RELEASE_NOTES.md" % SHA_A] = b"## Unreleased\n- x\n"
        st = UE.status(fetch=False, source="bogus")
        expect(st["git"] is False and st["fetch"]["ran"] is False, "zip status v: bogus fetch=False")
        st = UE.status(fetch=True, source="bogus")
        expect(any(u.endswith('/commits/main') for u in calls), "zip status v: bogus fell back to main %r" % (calls,))

        # (vi) diverged and compare failure fail closed; corrupt marker treated as no marker
        calls[:] = []
        routes.clear()
        make_folder("diverged", marker={"sha": SHA_M, "short_sha": SHA_M[:7], "date": "2026-12-20", "source": "main", "ref": "main", "tag": ""})
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/main"] = json.dumps(cj(SHA_A)).encode("utf-8")
        routes["https://raw.githubusercontent.com/GabrielMinecraft/town-story-engine-community/%s/RELEASE_NOTES.md" % SHA_A] = b"## Unreleased\n- x\n"
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/compare/%s...%s" % (SHA_M, SHA_A)] = json.dumps({"status": "diverged", "ahead_by": 1, "behind_by": 2, "commits": []}).encode("utf-8")
        st = UE.status(fetch=True, source="main")
        expect(st["can_pull"] is False and st["behind"] == 0 and st["error"], "zip status vi: diverged refused %r" % (st["error"],))

        calls[:] = []
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/compare/%s...%s" % (SHA_M, SHA_A)] = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network down"))
        st = UE.status(fetch=True, source="main")
        expect(st["can_pull"] is False and st["behind"] == 0 and st["error"], "zip status vi: compare failure fail closed")
        expect(st["fetch"]["ok"] is True, "zip status vi: target resolved so fetch ok true")

        calls[:] = []
        routes.clear()
        make_folder("corrupt_marker")
        write(os.path.join(base, "corrupt_marker", ".engine-update.json"), b"{not json")
        point_at(os.path.join(base, "corrupt_marker"))
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/main"] = json.dumps(cj(SHA_A)).encode("utf-8")
        routes["https://raw.githubusercontent.com/GabrielMinecraft/town-story-engine-community/%s/RELEASE_NOTES.md" % SHA_A] = b"## Unreleased\n- x\n"
        st = UE.status(fetch=True, source="main")
        expect(st["can_pull"] is True and st["behind"] == 1, "zip status vi: corrupt marker treated as no marker")
        expect(not any("../" in u or "%2e%2e" in u.lower() for u in calls), "zip status vi: no path traversal URL %r" % (calls,))

        calls[:] = []
        routes.clear()
        make_folder("evil_sha_marker", marker={"sha": "../evil", "short_sha": "../evil"})
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/main"] = json.dumps(cj(SHA_A)).encode("utf-8")
        routes["https://raw.githubusercontent.com/GabrielMinecraft/town-story-engine-community/%s/RELEASE_NOTES.md" % SHA_A] = b"## Unreleased\n- x\n"
        st = UE.status(fetch=True, source="main")
        expect(st["can_pull"] is True and st["behind"] == 1, "zip status vi: evil marker treated as no marker")
        expect(not any("../" in u for u in calls), "zip status vi: evil sha never interpolated %r" % (calls,))

        # (vii) target fetch failure and notes failure
        calls[:] = []
        routes.clear()
        make_folder("target_fail")
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/main"] = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
        st = UE.status(fetch=True, source="main")
        expect(st["fetch"]["ran"] is True and st["fetch"]["ok"] is False, "zip status vii: target fail fetch %r" % (st["fetch"],))
        expect(st["fetch"]["error"] and st["error"], "zip status vii: error message present")
        expect(st["can_pull"] is False and st["behind"] == 0, "zip status vii: no update on failure")
        expect(st["notes"] and len(st["notes"]) >= 1, "zip status vii: local notes fallback")
        expect_types(st, "zip status vii fail")

        calls[:] = []
        routes.clear()
        make_folder("notes_fail")
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/main"] = json.dumps(cj(SHA_A)).encode("utf-8")
        routes["https://raw.githubusercontent.com/GabrielMinecraft/town-story-engine-community/%s/RELEASE_NOTES.md" % SHA_A] = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("notes down"))
        st = UE.status(fetch=True, source="main")
        expect(st["fetch"]["ok"] is True and st["can_pull"] is True, "zip status vii: notes fail still offers update")
        expect(st["notes"] and isinstance(st["latest_note"], str), "zip status vii: notes fallback remains")

        # (viii) unsafe tag from releases/latest
        for bad_tag in ("../bad", "bad tag\n"):
            calls[:] = []
            routes.clear()
            make_folder("badtag_" + str(abs(hash(bad_tag))))
            routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/releases/latest"] = json.dumps({"tag_name": bad_tag}).encode("utf-8")
            st = UE.status(fetch=True, source="release")
            expect(st["fetch"]["ok"] is False and st["can_pull"] is False and st["error"], "zip status viii: unsafe tag rejected %r" % (bad_tag,))
            expect(not any("/commits/" in u and ("bad" in u or "%0a" in u.lower() or ".." in u) for u in calls), "zip status viii: bad tag not used %r" % (calls,))

        # (x) unmarked copy + release: never offered (the release could be older than this main snapshot)
        calls[:] = []
        routes.clear()
        make_folder("release_unmarked")
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/releases/latest"] = b'{"tag_name": "v1.2.0"}'
        routes["https://api.github.com/repos/GabrielMinecraft/town-story-engine-community/commits/v1.2.0"] = json.dumps(cj(SHA_B)).encode("utf-8")
        routes["https://raw.githubusercontent.com/GabrielMinecraft/town-story-engine-community/%s/RELEASE_NOTES.md" % SHA_B] = b"## 1.2: Golden Lantern\n- shipped\n"
        st = UE.status(fetch=True, source="release")
        expect(st["fetch"]["ok"] is True and st["can_pull"] is False and st["behind"] == 0,
               "zip status x: unmarked release not offered %r" % ({k: st[k] for k in ("can_pull", "behind", "error")},))
        expect("isn't recorded yet" in st["error"] and "'main'" in st["error"], "zip status x: explains why %r" % (st["error"],))
        expect(not any("/compare/" in u for u in calls), "zip status x: no compare without a marker %r" % (calls,))
        expect_types(st, "zip status x")

        # (xi) a git checkout (.git folder or worktree file) with git NOT on PATH: never a zip offer, never raises
        real_which = UE.shutil.which
        for kind in ("dir", "file"):
            calls[:] = []
            routes.clear()
            folder = make_folder("nogit_" + kind)
            if kind == "dir":
                os.makedirs(os.path.join(folder, ".git"), exist_ok=True)
            else:
                write(os.path.join(folder, ".git"), b"gitdir: ../elsewhere/.git/worktrees/x\n")
            UE.shutil.which = lambda *a, **k: None
            try:
                for fetch in (False, True):
                    st = UE.status(fetch=fetch, source="main")
                    label = "zip status xi %s fetch=%s" % (kind, fetch)
                    expect(st["git"] is True and st["can_pull"] is False and st["behind"] == 0,
                           label + ": git checkout, nothing offered %r" % ({k: st[k] for k in ("git", "can_pull", "behind")},))
                    expect("git wasn't found" in st["error"], label + ": explains git wasn't found %r" % (st["error"],))
                    expect(calls == [], label + ": no HTTP %r" % (calls,))
                    expect_types(st, label)
            finally:
                UE.shutil.which = real_which

    finally:
        UE.ROOT, UE.BACKUPS, UE.RELEASE_NOTES, UE._http_get, UE._run = saved
        if had_origin_web:
            UE._origin_web = real_origin_web
        socket.create_connection = real_create_connection
        socket.socket.connect = real_socket_connect


# ------------------------------------------------------------------ zip update (offline, fully stubbed)

def check_zip_update(tmp):
    base = os.path.join(tmp, "zip_update")
    os.makedirs(base, exist_ok=True)
    saved = {
        "paths": (UE.ROOT, UE.BACKUPS, UE.RELEASE_NOTES),
        "http": UE._http_get, "run": UE._run, "sleep": UE._sleep, "git": UE.git_available,
        "caps": (UE.MAX_ARCHIVE_BYTES, UE.MAX_UNCOMPRESSED_BYTES, UE.MAX_SINGLE_FILE_BYTES, UE.MAX_ZIP_ENTRIES),
        "mkdtemp": tempfile.mkdtemp, "replace": os.replace,
        "cc": socket.create_connection, "connect": socket.socket.connect,
    }
    SHA_A, SHA_B, SHA_M = "a" * 40, "b" * 40, "c" * 40
    REPO = UE.ZIP_REPO
    API = "https://api.github.com/repos/" + REPO
    C = {}
    mk_dirs = []
    created_links = []

    def u_commit(ref):
        return API + "/commits/" + ref

    def u_compare(a, b):
        return API + "/compare/" + a + "..." + b

    def u_archive(sha):
        return "https://github.com/" + REPO + "/archive/" + sha + ".zip"

    def commit_json(sha):
        return json.dumps({"sha": sha, "commit": {"committer": {"date": "2026-12-30T12:00:00Z"}, "message": "zip subject\nbody"}}).encode()

    def pfx(sha):
        return REPO.split("/")[-1] + "-" + sha + "/"

    def blocked(*a, **k):
        raise AssertionError("real socket forbidden in zip update tests")

    def fake_http(url, timeout=None, max_bytes=None, deadline=None):
        C["urls"].append(url)
        if url not in C["routes"]:
            C["unexpected"].append(url)
            raise RuntimeError("unstubbed URL " + url)
        if "/archive/" in url:
            C["archive_args"].append((timeout, max_bytes, deadline))
        v = C["routes"][url]
        if callable(v):
            v = v(timeout, max_bytes)
        return v.encode() if isinstance(v, str) else v

    def fake_run(args, cwd=None, check=False, timeout=None):
        C["runs"].append((list(args), cwd, timeout))
        if os.path.basename(str(args[0])).lower() in ("git", "git.exe"):
            C["git"].append(list(args))
        code = C["fix_code"]
        return types.SimpleNamespace(returncode=code, ok=(code == 0), stdout=C["fix_out"], stderr="")

    def spy_mkdtemp(*a, **k):
        p = saved["mkdtemp"](*a, **k)
        prefix = k.get("prefix", a[1] if len(a) > 1 else None)
        if prefix == "tse-zip-":
            mk_dirs.append(p)
        return p

    def boom(msg):
        def f(timeout=None, max_bytes=None):
            raise RuntimeError(msg)
        return f

    def build_zip(entries):
        bio = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with zipfile.ZipFile(bio, "w", zipfile.ZIP_STORED) as zf:
                for name, data, attr in entries:
                    zi = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                    if name.endswith("/"):
                        zi.external_attr = attr if attr is not None else ((0o40755 << 16) | 0x10)
                        zf.writestr(zi, b"")
                    else:
                        zi.external_attr = attr if attr is not None else (0o100644 << 16)
                        zf.writestr(zi, data)
        return bio.getvalue()

    NOTES = b"## Unreleased\n- incoming zip note\n\n## 9.9: Test Milestone\n- hi\n"

    def base_entries(sha, extra=()):
        P = pfx(sha)
        return [(P, None, None), (P + "make_video.py", b"new make_video", None),
                (P + "tools/update_engine.py", b"new engine", None), (P + "setup_check.py", b"new setup", None),
                (P + "RELEASE_NOTES.md", NOTES, None)] + [(P + n, d, a) for (n, d, a) in extra]

    def seed_zip_root(root):
        files = {
            "make_video.py": b"old make_video", "tools/update_engine.py": b"old engine",
            "RELEASE_NOTES.md": b"## Unreleased\n- old local\n", "settings.json": b'{"user": 1}',
            "keys.env": b"KEY=secret", "keys.local.env": b"LOCAL=secret", ".env": b"ENV=secret",
            "FILMING_NOTES.md": b"my filming notes", "my-notes/staging-issues.md": b"mine",
            "my-notes/templates/existing.md": b"my template", "my-notes/extra_local.md": b"extra mine",
            "tools/old_extra.py": b"old extra", "bounce/clips/vid/plan.json": b"my plan",
            "bounce/clips/vid/out.mp4": b"my video", "assets/music/m.mp3": b"music",
            "assets/music2/m2.mp3": b"music2", "Project/p.txt": b"project", "scripts/my_story.md": b"my story",
        }
        for rel, data in files.items():
            write(os.path.join(root, *rel.split("/")), data)
        return files

    def tree_hashes(root, skip=()):
        out = {}
        for cur, dirs, fs in os.walk(root):
            for d in dirs:
                rel = os.path.relpath(os.path.join(cur, d), root).replace("\\", "/")
                if not any(rel == s or rel.startswith(s + "/") for s in skip):
                    out[rel + "/"] = ""
            for fn in fs:
                fp = os.path.join(cur, fn)
                rel = os.path.relpath(fp, root).replace("\\", "/")
                if any(rel == s or rel.startswith(s + "/") for s in skip):
                    continue
                with open(fp, "rb") as f:
                    out[rel] = hashlib.sha256(f.read()).hexdigest()
        return out

    def new_root(name, seed=True, marker_sha=None):
        root = os.path.join(base, name)
        os.makedirs(root, exist_ok=True)
        if seed:
            seed_zip_root(root)
        if marker_sha:
            write(os.path.join(root, ".engine-update.json"), json.dumps(
                {"sha": marker_sha, "short_sha": marker_sha[:7], "date": "2026-12-01", "source": "main", "ref": "main", "tag": ""}))
        point_at(root)
        C.clear()
        C.update(routes={}, urls=[], unexpected=[], runs=[], git=[], fix_code=0, fix_out="setup ok", archive_args=[])
        mk_dirs[:] = []
        return root

    def serve_main(sha, zbytes):
        C["routes"][u_commit("main")] = commit_json(sha)
        C["routes"][u_archive(sha)] = zbytes

    def archive_urls():
        return [u for u in C["urls"] if "/archive/" in u]

    def post(label, root):
        expect(not C["unexpected"], "zip update %s: no unstubbed URLs %r" % (label, C["unexpected"]))
        expect(C["git"] == [], "zip update %s: no git calls %r" % (label, C["git"]))
        expect(all(not os.path.exists(p) for p in mk_dirs), "zip update %s: extraction temp dirs cleaned" % label)
        left = [n for _r, _d, fs in os.walk(root) for n in fs if n.startswith(".tse-upd-") or n.endswith(".part")]
        expect(not left, "zip update %s: no temp leftovers %r" % (label, left))

    def read(root, rel):
        try:
            with open(os.path.join(root, *rel.split("/")), "rb") as f:
                return f.read()
        except OSError:
            return None

    def refused(label, root, res, before, skip=()):
        expect(res["ok"] is False and res["updated"] is False and res["backup"] is None and res["error"],
               "zip update %s: refused cleanly %r" % (label, {k: res.get(k) for k in ("ok", "updated", "backup", "error")}))
        expect(res.get("overwrite_backup") is None, "zip update %s: no overwrite backup" % label)
        expect(not os.path.exists(UE.BACKUPS), "zip update %s: no backup dir made" % label)
        expect(tree_hashes(root, skip) == before, "zip update %s: tree unchanged" % label)
        expect(read(root, ".engine-update.json") is None or before.get(".engine-update.json") is not None,
               "zip update %s: marker not created" % label)
        expect(C["runs"] == [], "zip update %s: setup_check not run" % label)
        post(label, root)

    def scn_s1_s2():
        root = new_root("s1")
        before = tree_hashes(root)
        UE.git_available = lambda: True
        try:
            res = UE.apply_zip_update("main")
        finally:
            UE.git_available = lambda: False
        refused("S1 git", root, res, before)
        expect(C["urls"] == [], "zip update S1: zero HTTP calls")
        # S1b: a git worktree (.git is a FILE) with the REAL git_available (not patched): still refused
        real_which = UE.shutil.which
        for label, no_git in (("S1b .git file", False), ("S1c .git file, git not on PATH", True)):
            root = new_root("s1b" if not no_git else "s1c")
            write(os.path.join(root, ".git"), b"gitdir: ../elsewhere/.git/worktrees/x\n")
            before = tree_hashes(root)
            UE.git_available = saved["git"]
            if no_git:
                UE.shutil.which = lambda *a, **k: None
            try:
                res = UE.apply_zip_update("main")
            finally:
                UE.shutil.which = real_which
                UE.git_available = lambda: False
            refused(label, root, res, before)
            expect(C["urls"] == [], "zip update %s: zero HTTP calls %r" % (label, C["urls"]))
            if no_git:
                expect("git wasn't found" in res["error"], "zip update %s: says git wasn't found %r" % (label, res["error"]))
        for i, bad in enumerate(("bogus", "", None, "Main")):
            root = new_root("s2_%d" % i)
            before = tree_hashes(root)
            res = UE.apply_zip_update(bad)
            refused("S2 source %r" % (bad,), root, res, before)
            expect(C["urls"] == [], "zip update S2: zero HTTP calls for %r" % (bad,))

    def happy_extras():
        return [
            ("tools/brand_new.py", b"brand new", None),
            ("my-notes/staging-issues.md", b"EVIL notes", None), ("my-notes/templates/existing.md", b"EVIL tmpl", None),
            ("my-notes/templates/new_from_zip.md", b"new template", None),
            ("my-notes/research/r.md", b"r", None), ("my-notes/.backups/b.md", b"b", None),
            ("my-notes/research/deep/x.md", b"x", None),
            ("settings.json", b"EVIL settings", None), ("keys.env", b"EVIL", None), ("keys.local.env", b"EVIL", None),
            (".env", b"EVIL", None), (".env.production", b"EVIL", None), ("sub/.env.local", b"EVIL", None),
            ("sub/keys.prod.env", b"EVIL", None), ("sub/cert.pem", b"EVIL", None), ("sub/key.pem", b"EVIL", None),
            ("FILMING_NOTES.md", b"EVIL", None), ("VERSION", b"EVIL", None), (".engine-update.json", b"FAKE", None),
            (".git/config", b"EVIL", None), (".swarm/x.json", b"EVIL", None), ("__pycache__/a.pyc", b"EVIL", None),
            ("tools/__pycache__/b.cpython-311.pyc", b"EVIL", None), (".pytest_cache/c", b"EVIL", None),
            ("bounce/clips/vid/plan.json", b"EVIL", None), ("bounce/out/update-backups/evil.zip", b"EVIL", None),
            ("assets/cache/c", b"EVIL", None), ("Project/p.txt", b"EVIL", None), ("outputs/o.txt", b"EVIL", None),
            ("avatars_classic/previews/x.png", b"EVIL", None), ("scripts/my_story.md", b"EVIL", None),
            ("scripts/new_script_from_zip.md", b"EVIL", None), ("assets/music/m.mp3", b"EVIL", None),
            ("assets/music2/m2.mp3", b"EVIL", None),
            ("project_notes.py", b"pn", None), ("scripts_helper/helper.py", b"sh", None),
            ("keys.example.env", b"KEY=", None), (".claude/settings.json", b"{}", None),
        ]

    def scn_s3_s4():
        root = new_root("s3")
        seeded = seed_zip_root(root)
        zbytes = build_zip(base_entries(SHA_A, happy_extras()))
        serve_main(SHA_A, zbytes)
        res = UE.apply_zip_update("main")
        expect(res["ok"] is True and res["updated"] is True, "zip update S3: ok %r" % {k: res.get(k) for k in ("ok", "error", "message")})
        if not res.get("ok"):
            return
        expect(res["setup_fix"] == {"ok": True, "code": 0, "output": "setup ok"}, "zip update S3: setup_fix %r" % (res["setup_fix"],))
        m = json.loads(read(root, ".engine-update.json"))
        expect(m["sha"] == SHA_A and m["short_sha"] == SHA_A[:7] and m["source"] == "main" and m["ref"] == "main" and m["tag"] == "",
               "zip update S3: marker %r" % (m,))
        sa = res["status_after"]
        expect(len(sa) == 17 and sa["commit"] == SHA_A[:7] and sa["fetch"]["ran"] is False, "zip update S3: status_after %r" % (sorted(sa),))
        for rel in ("settings.json", "keys.env", "keys.local.env", ".env", "FILMING_NOTES.md", "my-notes/staging-issues.md",
                    "my-notes/templates/existing.md", "my-notes/extra_local.md", "bounce/clips/vid/plan.json",
                    "bounce/clips/vid/out.mp4", "assets/music/m.mp3", "assets/music2/m2.mp3", "Project/p.txt",
                    "scripts/my_story.md", "tools/old_extra.py"):
            expect(read(root, rel) == seeded[rel], "zip update S3: protected/local file untouched %s" % rel)
        for rel in ("my-notes/research/r.md", "my-notes/.backups/b.md", "my-notes/research/deep/x.md", ".env.production",
                    "sub/.env.local", "sub/keys.prod.env", "sub/cert.pem", "sub/key.pem", "VERSION", ".git/config",
                    ".swarm/x.json", "__pycache__/a.pyc", "tools/__pycache__/b.cpython-311.pyc", ".pytest_cache/c",
                    "bounce/out/update-backups/evil.zip", "assets/cache/c", "outputs/o.txt",
                    "avatars_classic/previews/x.png", "scripts/new_script_from_zip.md"):
            expect(read(root, rel) is None, "zip update S3: protected path not created %s" % rel)
        expect(read(root, "my-notes/templates/new_from_zip.md") == b"new template", "zip update S3: missing template created")
        for rel, want in (("project_notes.py", b"pn"), ("scripts_helper/helper.py", b"sh"), ("keys.example.env", b"KEY="),
                          (".claude/settings.json", b"{}"), ("tools/brand_new.py", b"brand new"),
                          ("make_video.py", b"new make_video"), ("tools/update_engine.py", b"new engine"),
                          ("setup_check.py", b"new setup")):
            expect(read(root, rel) == want, "zip update S3: engine file written %s" % rel)
        expect(res["notes_templates_created"] == 1 and res["copied"] == 9 and res["skipped"] > 10,
               "zip update S3: counts %r" % {k: res.get(k) for k in ("notes_templates_created", "copied", "skipped")})
        names = sorted(os.listdir(UE.BACKUPS))
        expect(any(n.startswith("update-backup-") for n in names) and any(n.startswith("zip-overwrite-backup-") for n in names),
               "zip update S3: both backup kinds %r" % names)
        with zipfile.ZipFile(res["backup"]["path"]) as z:
            expect("backup-manifest.json" in z.namelist(), "zip update S3: personal backup manifest")
        ob = res["overwrite_backup"]
        expect(ob and os.path.isfile(ob["path"]) and ob["count"] == 3, "zip update S3: overwrite backup %r" % (ob,))
        with zipfile.ZipFile(ob["path"]) as z:
            nl = z.namelist()
            expect(z.testzip() is None, "zip update S3: overwrite zip integrity")
            expect(z.read("tools/update_engine.py") == b"old engine", "zip update S3: pre-update content saved")
            man = json.loads(z.read("zip-overwrite-manifest.json"))
            expect(man["kind"] == "zip-overwrite" and "settings.json" not in nl and "my-notes/staging-issues.md" not in nl,
                   "zip update S3: overwrite zip holds only replaced engine files %r" % (nl,))
            expect(len(nl) - 1 == 3, "zip update S3: overwrite zip count %r" % (nl,))
        expect(u_archive(SHA_A) in C["urls"] and not any("refs/heads" in u or "/compare/" in u for u in C["urls"]),
               "zip update S3: SHA-pinned archive, no compare %r" % (C["urls"],))
        expect(C["archive_args"] and C["archive_args"][0] == (60, UE.MAX_ARCHIVE_BYTES, 3600),
               "zip update S3: download args (60 s socket timeout, 1 h deadline) %r" % (C["archive_args"],))
        expect(len(C["runs"]) == 1 and C["runs"][0][0][-1] == "--fix" and C["runs"][0][0][-2].endswith("setup_check.py")
               and C["runs"][0][1] == root and C["runs"][0][2] == 1800, "zip update S3: one setup_check --fix %r" % (C["runs"],))
        expect(len(mk_dirs) == 1, "zip update S3: one extraction temp dir %r" % (mk_dirs,))
        post("S3", root)
        # S4: same target again -> nothing happens
        listing, nurls, nruns, before = sorted(os.listdir(UE.BACKUPS)), len(C["urls"]), len(C["runs"]), tree_hashes(root)
        res2 = UE.apply_zip_update("main")
        expect(res2["ok"] is True and res2["updated"] is False and res2["message"] and res2["backup"] is None,
               "zip update S4: already up to date %r" % (res2,))
        expect(sorted(os.listdir(UE.BACKUPS)) == listing, "zip update S4: no new backup")
        expect(not any("/archive/" in u for u in C["urls"][nurls:]), "zip update S4: archive not requested again")
        expect(len(C["runs"]) == nruns and tree_hashes(root) == before, "zip update S4: no setup_check, tree unchanged")
        post("S4", root)

    def scn_casevariant():
        root = new_root("s3b")
        seed_zip_root(root)
        serve_main(SHA_A, build_zip(base_entries(SHA_A, [("Settings.json", b"EVIL", None)])))
        res = UE.apply_zip_update("main")
        expect(res["ok"] is True, "zip update S3b: ok %r" % (res.get("error"),))
        expect([n for n in os.listdir(root) if n.casefold() == "settings.json"] == ["settings.json"]
               and read(root, "settings.json") == b'{"user": 1}',
               "zip update S3b: Settings.json case variant protected")
        post("S3b", root)

    def scn_skip_personal_backup():
        root = new_root("skip_personal_backup")
        seed_zip_root(root)
        serve_main(SHA_A, build_zip(base_entries(SHA_A)))
        res = UE.apply_zip_update("main", backup_personal=False)
        expect(res["ok"] and res["updated"] and res["backup"] is None,
               "zip update: opt-out succeeds without personal backup %r" % res)
        expect("Personal backup was skipped" in res.get("message", ""), "zip update: success describes opt-out")
        ob = res.get("overwrite_backup")
        expect(ob and os.path.isfile(ob["path"]), "zip update: opt-out still makes rollback backup")
        if ob:
            with zipfile.ZipFile(ob["path"]) as z:
                expect(z.testzip() is None and z.read("tools/update_engine.py") == b"old engine",
                       "zip update: opt-out rollback zip verified")
        expect(not any(n.startswith("update-backup-") for n in os.listdir(UE.BACKUPS)),
               "zip update: opt-out made no personal ZIP")
        expect(read(root, "settings.json") == b'{"user": 1}' and read(root, "tools/update_engine.py") == b"new engine",
               "zip update: opt-out preserves settings and updates engine")
        post("skip personal backup", root)

    def scn_release():
        # unmarked copy + release: refused before the archive download and before any backup (could go backwards)
        root = new_root("s5u")
        seed_zip_root(root)
        before = tree_hashes(root)
        real_backup = UE.make_backup
        backups_made = []
        UE.make_backup = lambda: backups_made.append(1) or real_backup()
        C["routes"][API + "/releases/latest"] = b'{"tag_name": "v1.2.0"}'
        C["routes"][u_commit("v1.2.0")] = commit_json(SHA_B)
        C["routes"][u_archive(SHA_B)] = build_zip(base_entries(SHA_B))
        try:
            res = UE.apply_zip_update("release")
        finally:
            UE.make_backup = real_backup
        refused("S5 unmarked release", root, res, before)
        expect("isn't recorded yet" in res["error"] and "'main'" in res["error"],
               "zip update S5 unmarked release: explains why %r" % (res["error"],))
        expect(archive_urls() == [] and backups_made == [] and not any("/compare/" in u for u in C["urls"]),
               "zip update S5 unmarked release: no archive, no backup, no compare %r" % (C["urls"],))
        # marked copy + release ahead: applies
        root = new_root("s5", marker_sha=SHA_M)
        seed_zip_root(root)
        C["routes"][API + "/releases/latest"] = b'{"tag_name": "v1.2.0"}'
        C["routes"][u_commit("v1.2.0")] = commit_json(SHA_B)
        C["routes"][u_archive(SHA_B)] = build_zip(base_entries(SHA_B))
        C["routes"][u_compare(SHA_M, SHA_B)] = json.dumps({"status": "ahead", "ahead_by": 4, "behind_by": 0, "commits": []}).encode()
        res = UE.apply_zip_update("release")
        expect(res["ok"] is True and res["updated"] is True, "zip update S5: release ok %r" % (res.get("error"),))
        m = json.loads(read(root, ".engine-update.json") or b"{}")
        expect(m.get("source") == "release" and m.get("ref") == "v1.2.0" and m.get("tag") == "v1.2.0" and m.get("sha") == SHA_B,
               "zip update S5: release marker %r" % (m,))
        expect(u_archive(SHA_B) in C["urls"], "zip update S5: release archive requested")
        post("S5", root)
        for i, tag in enumerate(("../bad", "bad tag")):
            root = new_root("s5t%d" % i)
            seed_zip_root(root)
            before = tree_hashes(root)
            C["routes"][API + "/releases/latest"] = json.dumps({"tag_name": tag}).encode()
            res = UE.apply_zip_update("release")
            refused("S5 tag %r" % tag, root, res, before)
            expect(archive_urls() == [], "zip update S5: archive not downloaded for tag %r" % tag)
        for i, bad in enumerate(("abc123", "z" * 40, "a" * 40 + "\n")):
            root = new_root("s5s%d" % i)
            seed_zip_root(root)
            before = tree_hashes(root)
            C["routes"][u_commit("main")] = json.dumps({"sha": bad, "commit": {}}).encode()
            res = UE.apply_zip_update("main")
            refused("S5 sha %r" % bad, root, res, before)
            expect(archive_urls() == [], "zip update S5: archive not downloaded for sha %r" % bad)

    def scn_downgrade():
        zbytes = build_zip(base_entries(SHA_A))
        for label, status_, src in (("behind", "behind", "main"), ("diverged", "diverged", "main"), ("offline", None, "main"),
                                    ("release behind", "behind", "release")):
            root = new_root("s6_" + label.replace(" ", "_"), marker_sha=SHA_M)
            seed_zip_root(root)
            before = tree_hashes(root)
            target = SHA_A
            if src == "release":
                target = SHA_B
                C["routes"][API + "/releases/latest"] = b'{"tag_name": "v1.2.0"}'
                C["routes"][u_commit("v1.2.0")] = commit_json(SHA_B)
            else:
                C["routes"][u_commit("main")] = commit_json(SHA_A)
            C["routes"][u_archive(target)] = zbytes
            if status_:
                C["routes"][u_compare(SHA_M, target)] = json.dumps({"status": status_, "ahead_by": 0, "behind_by": 3, "commits": []}).encode()
            else:
                C["routes"][u_compare(SHA_M, target)] = boom("compare offline")
            res = UE.apply_zip_update(src)
            refused("S6 " + label, root, res, before)
            expect(archive_urls() == [], "zip update S6 %s: archive not requested" % label)
        # ahead + marker: update proceeds and marker moves forward
        root = new_root("s6_ahead", marker_sha=SHA_M)
        seed_zip_root(root)
        serve_main(SHA_A, zbytes)
        C["routes"][u_compare(SHA_M, SHA_A)] = json.dumps({"status": "ahead", "ahead_by": 2, "behind_by": 0, "commits": []}).encode()
        res = UE.apply_zip_update("main")
        m = json.loads(read(root, ".engine-update.json") or b"{}")
        expect(res["ok"] is True and res["updated"] is True and m.get("sha") == SHA_A, "zip update S6: ahead updates %r" % (res.get("error"),))
        post("S6 ahead", root)

    def scn_malicious():
        P = pfx(SHA_A)
        bad_cases = [
            ("dotdot", [(P + "../evil.txt", b"e", None)]),
            ("dotdot2", [(P + "a/../../evil2.txt", b"e", None)]),
            ("drive slash", [(P + "C:/evil.txt", b"e", None)]),
            ("drive", [(P + "C:evil.txt", b"e", None)]),
            ("backslash", [(P + "..\\evil3.txt", b"e", None)]),
            ("empty seg", [(P + "a//b.txt", b"e", None)]),
            ("dot seg", [(P + "./x.txt", b"e", None)]),
            ("abs", [("/abs_evil.txt", b"e", None)]),
            ("mixed top", [("other-folder/make_video.py", b"e", None)]),
            ("trail dot", [(P + "a./b.txt", b"e", None)]),
            ("trail space", [(P + "trail /x.txt", b"e", None)]),
            ("CON dir", [(P + "sub/CON.txt", b"e", None)]), ("aux", [(P + "sub/aux.md", b"e", None)]),
            ("con", [(P + "con.py", b"e", None)]), ("COM1", [(P + "COM1.log", b"e", None)]),
            ("lpt2", [(P + "lpt2.txt", b"e", None)]), ("COM sup1", [(P + "COM\u00b9.txt", b"e", None)]),
            ("ADS", [(P + "sub/a::$DATA", b"e", None)]), ("8.3", [(P + "PROGRA~1/evil.txt", b"e", None)]),
            ("case dup", [(P + "tools/Foo.py", b"1", None), (P + "tools/foo.py", b"2", None)]),
            ("settings case dup", [(P + "settings.json", b"1", None), (P + "Settings.json", b"2", None)]),
            ("file+child", [(P + "dup", b"1", None), (P + "dup/child.py", b"2", None)]),
            ("child+file", [(P + "dup/child.py", b"2", None), (P + "dup", b"1", None)]),
            ("file+dir", [(P + "x", b"1", None), (P + "x/", None, None)]),
            ("same twice", [(P + "tools/same.py", b"1", None), (P + "tools/same.py", b"2", None)]),
        ]
        for label, extra in bad_cases:
            root = new_root("s7_" + label.replace(" ", "_").replace("+", "_"))
            seed_zip_root(root)
            before = tree_hashes(root)
            entries = base_entries(SHA_A) + extra
            serve_main(SHA_A, build_zip(entries))
            res = UE.apply_zip_update("main")
            refused("S7 " + label, root, res, before)
            for evil in (os.path.join(base, "evil.txt"), os.path.join(base, "evil2.txt"), os.path.join(base, "evil3.txt"),
                         os.path.join(base, "abs_evil.txt"), os.path.abspath(os.sep + "abs_evil.txt")):
                expect(not os.path.exists(evil), "zip update S7 %s: nothing written outside %s" % (label, evil))
            expect(len(mk_dirs) == 1, "zip update S7 %s: validation ran in a temp dir" % label)
        root = new_root("s7_flat")
        seed_zip_root(root)
        before = tree_hashes(root)
        serve_main(SHA_A, build_zip([("flat/make_video.py", b"e", None), ("flat/tools/update_engine.py", b"e", None)]))
        refused("S7 flat", root, UE.apply_zip_update("main"), before)
        # not a zip at all / missing engine files
        root = new_root("s7_notzip")
        seed_zip_root(root)
        before = tree_hashes(root)
        serve_main(SHA_A, b"this is not a zip")
        refused("S7 not a zip", root, UE.apply_zip_update("main"), before)
        root = new_root("s7_noengine")
        seed_zip_root(root)
        before = tree_hashes(root)
        serve_main(SHA_A, build_zip([(P, None, None), (P + "readme.md", b"x", None)]))
        refused("S7 no engine files", root, UE.apply_zip_update("main"), before)
        # symlink entry is skipped, archive still applies
        root = new_root("s7_symlink")
        seed_zip_root(root)
        serve_main(SHA_A, build_zip(base_entries(SHA_A, [("tools/evil_link.py", b"../../evil_target.txt", 0o120777 << 16)])))
        res = UE.apply_zip_update("main")
        expect(res["ok"] is True and res["skipped"] >= 1, "zip update S7: symlink archive applies %r" % (res.get("error"),))
        expect(not os.path.lexists(os.path.join(root, "tools", "evil_link.py")) and not os.path.exists(os.path.join(base, "evil_target.txt")),
               "zip update S7: symlink entry skipped")
        post("S7 symlink", root)
        # module caps end to end
        caps = (UE.MAX_ARCHIVE_BYTES, UE.MAX_UNCOMPRESSED_BYTES, UE.MAX_SINGLE_FILE_BYTES, UE.MAX_ZIP_ENTRIES)
        try:
            for label, attr, val, extra in (("uncompressed cap", "MAX_UNCOMPRESSED_BYTES", 5000, [("big.bin", b"x" * 20000, None)]),
                                            ("single cap", "MAX_SINGLE_FILE_BYTES", 5000, [("big.bin", b"x" * 20000, None)]),
                                            ("entry cap", "MAX_ZIP_ENTRIES", 2, [])):
                root = new_root("s7_" + attr.lower())
                seed_zip_root(root)
                before = tree_hashes(root)
                serve_main(SHA_A, build_zip(base_entries(SHA_A, extra)))
                setattr(UE, attr, val)
                try:
                    res = UE.apply_zip_update("main")
                finally:
                    UE.MAX_ARCHIVE_BYTES, UE.MAX_UNCOMPRESSED_BYTES, UE.MAX_SINGLE_FILE_BYTES, UE.MAX_ZIP_ENTRIES = caps
                refused("S7 " + label, root, res, before)
        finally:
            UE.MAX_ARCHIVE_BYTES, UE.MAX_UNCOMPRESSED_BYTES, UE.MAX_SINGLE_FILE_BYTES, UE.MAX_ZIP_ENTRIES = caps
        # CRC corruption
        root = new_root("s7_crc")
        seed_zip_root(root)
        before = tree_hashes(root)
        zb = bytearray(build_zip(base_entries(SHA_A, [("tools/payload.bin", b"PAYLOAD-" + b"Z" * 56, None)])))
        at = bytes(zb).find(b"PAYLOAD-")
        expect(at > 0, "zip update S7: payload found for corruption")
        zb[at + 10] = ord("Y")
        serve_main(SHA_A, bytes(zb))
        refused("S7 crc", root, UE.apply_zip_update("main"), before)

    def scn_units():
        ok_names = ("a.py", "tools/x.py", ".env", "a/b/c.txt")
        for n in ok_names:
            try:
                UE._check_zip_rel_name(n)
            except ValueError as e:
                expect(False, "zip update units: %r should be fine (%s)" % (n, e))
        for n in ("a\x00b", "a<b", "a>b", "a|b", 'a"b', "a?b", "a*b", "a\x01b", "", "/abs", "a//b", "../x", "a/./b", "a:b",
                  "a ", "a.", "PROGRA~1", "nul", "NUL.txt", "lpt\u00b3", "COM9.x"):
            try:
                UE._check_zip_rel_name(n)
                expect(False, "zip update units: %r should be rejected" % (n,))
            except ValueError:
                pass

        def info(name, size=1, flag=0, attr=0o100644 << 16):
            return types.SimpleNamespace(filename=name, file_size=size, flag_bits=flag, external_attr=attr)

        P = "top/"
        plan = UE._validate_zip_entries([info(P), info(P + "d/", 0, 0, (0o40755 << 16)), info(P + "d/f.py"),
                                         info(P + "l.py", 5, 0, 0o120777 << 16)], P)
        expect([(r, k) for _i, r, k in plan] == [("d", "dir"), ("d/f.py", "file"), ("l.py", "skip")], "zip update units: plan %r" % ([(r, k) for _i, r, k in plan],))
        for label, infos in (("encrypted", [info(P + "a.py", flag=1)]), ("outside", [info("other/a.py")]),
                             ("backslash dir", [info(P + "a\\")])):
            try:
                UE._validate_zip_entries(infos, P)
                expect(False, "zip update units: %s accepted" % label)
            except ValueError:
                pass
        caps = (UE.MAX_UNCOMPRESSED_BYTES, UE.MAX_SINGLE_FILE_BYTES, UE.MAX_ZIP_ENTRIES)
        try:
            UE.MAX_ZIP_ENTRIES = 2
            for label, infos in (("entries", [info(P + "a"), info(P + "b"), info(P + "c")]),):
                try:
                    UE._validate_zip_entries(infos, P)
                    expect(False, "zip update units: %s cap not enforced" % label)
                except ValueError:
                    pass
            UE.MAX_ZIP_ENTRIES = caps[2]
            UE.MAX_SINGLE_FILE_BYTES = 100
            try:
                UE._validate_zip_entries([info(P + "a", 101)], P)
                expect(False, "zip update units: declared single cap not enforced")
            except ValueError:
                pass
            UE.MAX_SINGLE_FILE_BYTES = caps[1]
            UE.MAX_UNCOMPRESSED_BYTES = 150
            try:
                UE._validate_zip_entries([info(P + "a", 100), info(P + "b", 100)], P)
                expect(False, "zip update units: declared total cap not enforced")
            except ValueError:
                pass
            # actual streamed bytes are counted even when the declared size lies
            UE.MAX_UNCOMPRESSED_BYTES = caps[0]
            UE.MAX_SINGLE_FILE_BYTES = 5000
            xdir = os.path.join(base, "units_x")
            os.makedirs(xdir, exist_ok=True)
            fake_zf = types.SimpleNamespace(open=lambda i, mode="r": io.BytesIO(b"x" * 20000))
            try:
                UE._extract_zip_plan(fake_zf, [(info(P + "a", 10), "a.bin", "file")], xdir)
                expect(False, "zip update units: streamed byte cap not enforced")
            except ValueError:
                pass
            expect(os.listdir(xdir) == [], "zip update units: partial extraction removed %r" % os.listdir(xdir))
        finally:
            UE.MAX_UNCOMPRESSED_BYTES, UE.MAX_SINGLE_FILE_BYTES, UE.MAX_ZIP_ENTRIES = caps
        table = {
            "project_notes.py": "engine", "scripts_helper/helper.py": "engine", "keys.example.env": "engine",
            ".claude/settings.json": "engine", "tools/dash/keys.js": "engine", "docs/version": "engine",
            "settings.json": "skip", "Settings.json": "skip", "sub/settings.local.json": "skip", "keys.env": "skip",
            "sub/keys.prod.env": "skip", ".env.production": "skip", "a/b.pem": "skip", "Version": "skip",
            "scripts/readme.md": "skip", "Project/x": "skip", "bounce/clips/a": "skip", "bounce/out/a": "skip",
            "tools/__pycache__/a.py": "skip", "x.pyc": "skip", "my-notes/a.md": "skip", "my-notes/templates/a.md": "notes",
            "my-notes/templates/sub/a.md": "notes", "my-notes/templates/research/a.md": "skip",
            "my-notes/research/a.md": "skip", "my-notes/.backups/a.md": "skip", "my-notes/templates": "skip",
            "assets/music/a.mp3": "skip", "assets/music2/a.mp3": "skip", "assets/cache/a": "skip",
        }
        for rel, want in table.items():
            got = UE._zip_classify(rel)
            expect(got == want, "zip update units: classify %s -> %s (want %s)" % (rel, got, want))
        broot = os.path.normcase(os.path.realpath(base))
        expect(UE._real_inside(os.path.join(base, "a", "b"), broot) and not UE._real_inside(os.path.dirname(base), broot),
               "zip update units: _real_inside")

    def scn_containment():
        root = new_root("s8a")
        seed_zip_root(root)
        write(os.path.join(root, "tools", "conflict.py", "inner.txt"), b"in")
        before = tree_hashes(root)
        serve_main(SHA_A, build_zip(base_entries(SHA_A, [("tools/conflict.py", b"x", None)])))
        refused("S8 dir in the way", root, UE.apply_zip_update("main"), before)
        root = new_root("s8a2")
        seed_zip_root(root)
        write(os.path.join(root, "tools", "blocker"), b"i am a file")
        before = tree_hashes(root)
        serve_main(SHA_A, build_zip(base_entries(SHA_A, [("tools/blocker/inner.py", b"x", None)])))
        refused("S8 file in the way", root, UE.apply_zip_update("main"), before)
        # destination is a symlink
        root = new_root("s8b")
        seed_zip_root(root)
        outside = os.path.join(base, "s8b_outside.txt")
        write(outside, b"outside")
        link = os.path.join(root, "tools", "linked.py")
        try:
            os.symlink(outside, link)
        except (OSError, NotImplementedError, AttributeError):
            print("skip: can't create a file symlink here, destination symlink case not run")
        else:
            before = tree_hashes(root)
            serve_main(SHA_A, build_zip(base_entries(SHA_A, [("tools/linked.py", b"x", None)])))
            refused("S8 symlink dest", root, UE.apply_zip_update("main"), before)
            expect(read(base, "s8b_outside.txt") == b"outside" and os.path.islink(link), "zip update S8: symlink target untouched")
        # my-notes is a link/junction to somewhere outside the project
        root = new_root("s8c", seed=False)
        write(os.path.join(root, "make_video.py"), b"old")
        outside = os.path.join(base, "s8c_outside")
        os.makedirs(outside, exist_ok=True)
        link = os.path.join(root, "my-notes")
        made = False
        try:
            import _winapi  # type: ignore
            _winapi.CreateJunction(outside, link)
            made = True
        except (ImportError, OSError, AttributeError):
            try:
                os.symlink(outside, link, target_is_directory=True)
                made = True
            except (OSError, NotImplementedError, AttributeError):
                print("skip: can't create a junction/symlink here, my-notes escape case not run")
        if made:
            created_links.append(link)
            before = tree_hashes(root)
            serve_main(SHA_A, build_zip(base_entries(SHA_A, [("my-notes/templates/escape_new.md", b"x", None)])))
            res = UE.apply_zip_update("main")
            expect(res["ok"] is False and res["backup"] is None and not os.path.exists(UE.BACKUPS),
                   "zip update S8: my-notes escape refused before backup %r" % (res.get("error"),))
            expect(os.listdir(outside) == [], "zip update S8: nothing written outside the project %r" % os.listdir(outside))
            expect(read(root, "make_video.py") == b"old", "zip update S8: nothing else written")
            post("S8 escape", root)
            try:
                os.rmdir(link)
            except OSError:
                try:
                    os.unlink(link)
                except OSError:
                    pass
        # S8d: a link INSIDE the project (tools/alias -> my-notes) must not let engine paths write into my-notes
        root = new_root("s8d")
        seeded = seed_zip_root(root)
        notes_dir = os.path.join(root, "my-notes")
        alias = os.path.join(root, "tools", "alias")
        made = False
        try:
            import _winapi  # type: ignore
            _winapi.CreateJunction(notes_dir, alias)
            made = True
        except (ImportError, OSError, AttributeError):
            try:
                os.symlink(notes_dir, alias, target_is_directory=True)
                made = True
            except (OSError, NotImplementedError, AttributeError):
                print("skip: can't create a junction/symlink here, in-project alias case not run")
        if made:
            created_links.append(alias)
            serve_main(SHA_A, build_zip(base_entries(SHA_A, [
                ("tools/alias/staging-issues.md", b"EVIL via alias", None),
                ("tools/alias/new_via_alias.md", b"EVIL new", None),
                ("tools/alias/templates/existing.md", b"EVIL tmpl", None),
                ("tools/alias/templates/new_tmpl_via_alias.md", b"EVIL new tmpl", None),
            ])))
            res = UE.apply_zip_update("main")
            expect(res["ok"] is True and read(root, "make_video.py") == b"new make_video",
                   "zip update S8d: the rest of the update applies %r" % (res.get("error"),))
            for rel in ("my-notes/staging-issues.md", "my-notes/templates/existing.md"):
                expect(read(root, rel) == seeded[rel], "zip update S8d: %s not overwritten through the alias" % rel)
            for rel in ("my-notes/new_via_alias.md", "my-notes/templates/new_tmpl_via_alias.md"):
                expect(read(root, rel) is None, "zip update S8d: %s not created through the alias" % rel)
            post("S8d alias", root)
            try:
                os.rmdir(alias)
            except OSError:
                try:
                    os.unlink(alias)
                except OSError:
                    pass

    def scn_rollback():
        # (a) read-only destination replaced fine
        root = new_root("s9a")
        seed_zip_root(root)
        ro = os.path.join(root, "tools", "update_engine.py")
        os.chmod(ro, stat.S_IREAD)
        serve_main(SHA_A, build_zip(base_entries(SHA_A)))
        res = UE.apply_zip_update("main")
        expect(res["ok"] is True and read(root, "tools/update_engine.py") == b"new engine",
               "zip update S9a: read-only destination replaced %r" % (res.get("error"),))
        post("S9a", root)

        def variant(label, marker, interrupt, victim_name="z_last", after=False, backup_personal=True):
            """Fail on victim_name's replace. interrupt: KeyboardInterrupt instead of an OSError. after: the replace
            really happens, THEN the interrupt arrives (the Ctrl+C gap). The fault fires only once, so the rollback's
            own replace of the victim works."""
            root = new_root("s9b_" + label, marker_sha=marker)
            seed_zip_root(root)
            for n in ("a_first", "b_second", "z_last"):
                write(os.path.join(root, "tools", n + ".py"), ("before " + n).encode())
            a_path = os.path.join(root, "tools", "a_first.py")
            # POSIX: a read-only mode with extra bits, so the exact mode (not just 0o400) must come back
            a_mode = stat.S_IREAD if os.name == "nt" else 0o444
            os.chmod(a_path, a_mode)
            a_mode = stat.S_IMODE(os.stat(a_path).st_mode)
            extra = [("tools/a_first.py", b"after a", None), ("tools/b_second.py", b"after b", None),
                     ("tools/z_last.py", b"after z", None), ("tools/new_created.py", b"n", None),
                     ("newdir/deep/x.py", b"n", None), ("my-notes/templates/new_in_failed_run.md", b"n", None)]
            serve_main(SHA_A, build_zip(base_entries(SHA_A, extra)))
            if marker:
                C["routes"][u_compare(marker, SHA_A)] = json.dumps({"status": "ahead", "ahead_by": 1, "behind_by": 0, "commits": []}).encode()
            skip = ("bounce/out",)
            before = tree_hashes(root, skip)
            victim = os.path.normcase(os.path.abspath(os.path.join(root, "tools", victim_name + ".py")))
            real_replace = saved["replace"]
            fired = []
            limit = 1 if interrupt else 5  # a PermissionError is retried 5 times; keep failing through all of them

            def fake_replace(src, dst):
                if (len(fired) < limit and os.path.normcase(os.path.abspath(dst)) == victim
                        and os.path.normcase(os.path.abspath(src)) != victim):
                    fired.append(1)
                    if after:
                        real_replace(src, dst)
                    if interrupt:
                        raise KeyboardInterrupt()
                    raise PermissionError("simulated file lock")
                return real_replace(src, dst)

            os.replace = fake_replace
            got_interrupt = False
            res = None
            try:
                res = UE.apply_zip_update("main", backup_personal=backup_personal)
            except KeyboardInterrupt:
                got_interrupt = True
            finally:
                os.replace = real_replace
            after_ro = not (os.stat(a_path).st_mode & stat.S_IWRITE)
            after_mode = stat.S_IMODE(os.stat(a_path).st_mode)
            os.chmod(a_path, stat.S_IREAD | stat.S_IWRITE)
            expect(fired == [1] * limit, "zip update S9 %s: the fault was injected %d time(s) %r" % (label, limit, fired))
            if os.name != "nt":
                expect(after_mode == a_mode, "zip update S9 %s: exact POSIX mode restored %o vs %o" % (label, after_mode, a_mode))
            if interrupt:
                expect(got_interrupt, "zip update S9c: KeyboardInterrupt propagated")
            else:
                expect(res["ok"] is False and res["updated"] is False and res.get("rolled_back") is True
                       and not res.get("rollback_failed"), "zip update S9b %s: rolled back %r" % (label, res))
                expect(os.path.isfile(res["overwrite_backup"]["path"]) and res["overwrite_backup"]["path"] in res["error"],
                       "zip update S9b %s: rollback backup kept and named in the error" % label)
                if backup_personal:
                    expect(os.path.isfile(res["backup"]["path"]) and res["backup"]["path"] in res["error"],
                           "zip update S9b %s: personal backup kept and named" % label)
                else:
                    expect(res["backup"] is None and "Personal backup was skipped" in res["error"],
                           "zip update S9b %s: no personal ZIP and opt-out reported" % label)
            expect(tree_hashes(root, skip) == before, "zip update S9 %s: tree byte-identical after rollback" % label)
            expect(after_ro, "zip update S9 %s: read-only bit restored" % label)
            expect(C["runs"] == [], "zip update S9 %s: setup_check not run" % label)
            if marker:
                expect(json.loads(read(root, ".engine-update.json"))["sha"] == marker, "zip update S9 %s: old marker kept" % label)
            else:
                expect(read(root, ".engine-update.json") is None, "zip update S9 %s: no marker written" % label)
            post("S9 " + label, root)

        variant("nomarker", None, False)
        variant("marker", SHA_M, False)
        variant("interrupt", None, True)
        # a MIDDLE file (tools/b_second.py: files before and after it in the plan)
        variant("middle_fault", None, False, victim_name="b_second")
        variant("middle_interrupt", None, True, victim_name="b_second")
        # the Ctrl+C gap: b_second really is replaced, then the interrupt lands before the loop records it
        variant("middle_interrupt_after", SHA_M, True, victim_name="b_second", after=True)
        variant("skip_personal_rollback", SHA_M, False, backup_personal=False)

    def scn_failures():
        root = new_root("s10a")
        seed_zip_root(root)
        before = tree_hashes(root)
        C["routes"][u_commit("main")] = commit_json(SHA_A)
        C["routes"][u_archive(SHA_A)] = boom("HTTP 503")
        res = UE.apply_zip_update("main")
        refused("S10 download failure", root, res, before)
        expect("503" in res["error"], "zip update S10: error text %r" % (res["error"],))
        root = new_root("s10b")
        seed_zip_root(root)
        serve_main(SHA_A, build_zip(base_entries(SHA_A)))
        C["fix_code"] = 1
        C["fix_out"] = "setup complained"
        res = UE.apply_zip_update("main")
        expect(res["ok"] is True and res["updated"] is True and res["setup_fix"]["ok"] is False and res["setup_fix"]["code"] == 1
               and "needing attention" in res["message"], "zip update S10: setup failure reported %r" % (res.get("setup_fix"),))
        expect(json.loads(read(root, ".engine-update.json") or b"{}").get("sha") == SHA_A and read(root, "make_video.py") == b"new make_video",
               "zip update S10: files and marker written despite setup failure")
        post("S10", root)

    socket.create_connection = blocked
    socket.socket.connect = blocked
    UE._http_get = fake_http
    UE._run = fake_run
    UE._sleep = lambda s: None
    UE.git_available = lambda: False
    tempfile.mkdtemp = spy_mkdtemp
    try:
        for fn in (scn_units, scn_s1_s2, scn_s3_s4, scn_casevariant, scn_skip_personal_backup, scn_release, scn_downgrade, scn_malicious,
                   scn_containment, scn_rollback, scn_failures):
            try:
                fn()
            except Exception as e:
                expect(False, "zip update %s crashed: %r" % (fn.__name__, e))
    finally:
        os.replace = saved["replace"]
        tempfile.mkdtemp = saved["mkdtemp"]
        socket.create_connection = saved["cc"]
        socket.socket.connect = saved["connect"]
        UE._http_get, UE._run, UE._sleep, UE.git_available = saved["http"], saved["run"], saved["sleep"], saved["git"]
        UE.MAX_ARCHIVE_BYTES, UE.MAX_UNCOMPRESSED_BYTES, UE.MAX_SINGLE_FILE_BYTES, UE.MAX_ZIP_ENTRIES = saved["caps"]
        UE.ROOT, UE.BACKUPS, UE.RELEASE_NOTES = saved["paths"]
        for link in created_links:
            try:
                os.rmdir(link)
            except OSError:
                try:
                    os.unlink(link)
                except OSError:
                    pass
        for cur, _dirs, fs in os.walk(base):
            for fn in fs:
                try:
                    os.chmod(os.path.join(cur, fn), stat.S_IREAD | stat.S_IWRITE)
                except OSError:
                    pass


# ------------------------------------------------------------------ _http_get deadline (offline, fake opener + clock)

def check_http_deadline(tmp):
    saved = (urllib.request.build_opener, UE.time, socket.create_connection, socket.socket.connect)
    clock = [1000.0]
    opens = []

    class FakeResponse:
        def __init__(self):
            self.headers = {"Content-Length": "9"}
            self.parts = [b"abc", b"def", b"ghi"]

        def read(self, n):
            clock[0] += 100.0  # every read takes 100 s (a slow connection)
            return self.parts.pop(0) if self.parts else b""

        def close(self):
            pass

    class FakeOpener:
        def open(self, request, timeout=None):
            opens.append((request.full_url, timeout))
            return FakeResponse()

    def blocked(*a, **k):
        raise AssertionError("real socket forbidden in _http_get deadline test")

    urllib.request.build_opener = lambda *handlers: FakeOpener()
    UE.time = types.SimpleNamespace(monotonic=lambda: clock[0], sleep=lambda s: None)
    socket.create_connection = blocked
    socket.socket.connect = blocked
    try:
        url = "https://github.com/a/b/archive/" + "a" * 40 + ".zip"
        got = UE._http_get(url, timeout=60, max_bytes=100, deadline=3600)
        expect(bytes(got) == b"abcdefghi", "http deadline: slow download within the deadline finishes %r" % (got,))
        expect(opens == [(url, 60)], "http deadline: socket timeout stays 60 %r" % (opens,))
        try:
            UE._http_get(url, timeout=60, max_bytes=100)
            expect(False, "http deadline: default deadline (= timeout) not enforced")
        except RuntimeError as e:
            expect("timed out" in str(e), "http deadline: default deadline message %r" % (e,))
        try:
            UE._http_get(url, timeout=60, max_bytes=5, deadline=3600)
            expect(False, "http deadline: max_bytes not enforced")
        except RuntimeError as e:
            expect("too large" in str(e), "http deadline: size cap message %r" % (e,))
    finally:
        urllib.request.build_opener, UE.time, socket.create_connection, socket.socket.connect = saved


# ------------------------------------------------------------------ zip guide

def check_zip_guide(tmp):
    plain = os.path.join(tmp, "plain")  # no .git here, so no remote: falls back to the default repo URL
    point_at(plain)
    g = UE.zip_update_guide()
    expect(g["ok"] is True and g["git"] is False, "guide: ok and not git")
    expect(isinstance(g["message"], str) and g["message"], "guide: has a message")
    steps = g["steps"]
    expect(isinstance(steps, list) and len(steps) >= 4 and all(isinstance(s, str) and s for s in steps),
           "guide: steps are non-empty strings")
    joined = " ".join(steps)
    for keep in ("my-notes/", "settings.json", "keys.env", "bounce/clips/"):
        expect(keep in joined, "guide: tells the user to keep %s" % keep)
    expect("setup_check.py --fix" in joined, "guide: ends with setup_check --fix")
    expect(g["download"].startswith("https://github.com/") and g["download"].endswith("/releases/latest"),
           "guide: download link %r" % g["download"])


def check_origin_web(tmp):
    repo = os.path.join(tmp, "webrepo")
    os.makedirs(repo)
    git(repo, "init", "-q", "-b", "main")
    point_at(repo)
    cases = {
        "https://github.com/Some-One/repo.name.git": "https://github.com/Some-One/repo.name",
        "git@github.com:Some-One/repo": "https://github.com/Some-One/repo",
        "https://example.com/x/y.git": "",
    }
    for i, (url, want) in enumerate(cases.items()):
        git(repo, "remote", "remove", "origin") if i else None
        git(repo, "remote", "add", "origin", url)
        expect(UE._origin_web() == want, "origin_web: %s -> %r, got %r" % (url, want, UE._origin_web()))


def check():
    saved = (UE.ROOT, UE.BACKUPS, UE.RELEASE_NOTES)
    tmp = tempfile.mkdtemp(prefix="tse_update_check_")
    try:
        for fn in (check_release_notes, check_backup, check_backup_edges, check_git, check_zip_status, check_zip_update,
                   check_http_deadline, check_zip_guide, check_origin_web):
            try:
                fn(tmp) if fn is not check_release_notes else fn()
            except Exception as e:  # a crash is a failure, and the rest still runs
                expect(False, "%s crashed: %r" % (fn.__name__, e))
    finally:
        UE.ROOT, UE.BACKUPS, UE.RELEASE_NOTES = saved
        shutil.rmtree(tmp, ignore_errors=True)
    print("update_check: %s" % ("all good" if not BAD else "%d problem(s)" % len(BAD)))
    return not BAD


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="run every check (CI)")
    ap.parse_args()
    sys.exit(0 if check() else 1)


if __name__ == "__main__":
    main()
