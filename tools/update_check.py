"""Checks for tools/update_engine.py (#39, the one-step engine update). No network, no real files.

    python tools/update_check.py --check      run every check (CI)

Everything happens in temporary folders: a made-up project for the backup rules, and a temporary "origin" git repo
with a clone for the update rules. update_engine.ROOT / BACKUPS / RELEASE_NOTES are pointed at the temp folders, and
the `setup_check.py --fix` step is stubbed so nothing is installed. The real my-notes/, settings.json, keys.env and
clips are never read.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_engine as UE  # noqa: E402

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

        # --- not a git install (no .git)
        plain = os.path.join(tmp, "plain")
        os.makedirs(plain)
        write(os.path.join(plain, "RELEASE_NOTES.md"), "## Unreleased\n- x\n\n## 1.4: Copper Wire\nbody\n")
        point_at(plain)
        st = UE.status(fetch=True)
        expect(st["git"] is False and st["fetch"]["ran"] is False, "zip: status without git, no fetch")
        expect(st["latest_note"] == "1.4: Copper Wire", "zip: latest_note skips Unreleased %r" % st["latest_note"])
        expect(len(st["notes"]) == 1 and st["notes"][0]["title"] == "Unreleased", "zip: notes = first section")
        res = UE.apply_git_update()
        expect(res["ok"] is False and res["backup"] is None and not os.path.exists(UE.BACKUPS),
               "zip: apply_git_update refuses on a non-git copy")
    finally:
        UE._run = real_run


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
        for fn in (check_release_notes, check_backup, check_backup_edges, check_git, check_zip_guide, check_origin_web):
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
