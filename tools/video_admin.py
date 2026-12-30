"""Start, duplicate, rename and delete videos (the dashboard's buttons for them, #35).

A video is its folder in bounce/clips/<name>/ and/or Project/<name>/ (pre-production docs, approvals given before
`make_video.py new`), plus its name in other files: the ledger row (my-notes/video-ledger.md: the name and output
cells), an idea's "video" link (my-notes/ideas.json), its channel numbers (my-notes/channel-stats.json), its planning
doc (scripts/<name>.md, hyphens or underscores), the records and weekly challenges in my-notes/progress.json, and the
"source" of its dubs (<other>/beats_<lang>.json).

- new: `make_video.py new <name> --text <script>`, then links the idea (its "video" field, status "used").
- duplicate: a new folder with the script, plan, staging and sound plans and the pre-production docs (and the
  planning doc), but no voice, frames, renders or review: a v2 to work on from the start.
- rename: every one of the above together. The folders move first (the step that fails on Windows when a file is
  open); if one can't move, the ones already moved go back and nothing else changes.
- delete: never deletes. The folders move into the bin, bounce/clips/.bin/<name>__<when>/ (clips/ and project/ inside,
  with bin.json saying what it was), and the other files keep the name, so Restore puts it all back as it was.
  Emptying the bin is the only real delete. `.bin` isn't a video name (no dots), so the video list skips it.

Every function takes the project root, so the tests can run on a copy. ValueError = a sentence for the user.
"""
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import safe_paths  # noqa: E402

# what a duplicate copies from the source folder: the words and the staging, never the voice or anything drawn
DUP_FILES = ("script.txt", "plan.json", "story.py", "amb.json", "sfx.json")
DUP_DIRS = ("preprod",)
BIN = ".bin"
STAMP = "%Y%m%d-%H%M%S"


def bases(root):
    return [os.path.join(root, "bounce", "clips"), os.path.join(root, "Project")]


def bin_dir(root):
    return os.path.join(root, "bounce", "clips", BIN)


def folders(root, name):
    """The video's folders that exist: [bounce/clips/<name>, Project/<name>] (either may be missing)."""
    return [os.path.join(b, name) for b in bases(root) if os.path.isdir(os.path.join(b, name))]


def _notes(root, *p):
    return os.path.join(root, "my-notes", *p)


def ledger_names(root):
    p = _notes(root, "video-ledger.md")
    out = set()
    if os.path.exists(p):
        for line in open(p, encoding="utf8", errors="replace"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 5 and c[1] != "name" and re.match(r"^[A-Za-z0-9_\-]+$", c[1]):
                out.add(c[1])
    return out


def plan_doc(root, name):
    for n in (name, name.replace("_", "-"), name.replace("-", "_")):
        p = os.path.join(root, "scripts", n + ".md")
        if os.path.exists(p):
            return p
    return None


def check_name(root, name, new=False):
    """A name a duplicated or renamed video can take: the same rule as make_video.py, and not used anywhere yet.
    new=True (starting a video): Project/<name>/ and scripts/<name>.md may be there already, since pre-production
    and the planning doc come before `make_video.py new`; only bounce/clips/<name>/ can't."""
    name = (name or "").strip()
    safe_paths.clip_dir(name, bases(root)[0])           # ValueError: not a plain lowercase name
    pre = new and os.path.isdir(os.path.join(bases(root)[1], name))
    if os.path.isdir(os.path.join(bases(root)[0], name)) or (folders(root, name) and not pre):
        raise ValueError("there's already a video called %s" % name)
    if name in ledger_names(root) and not pre:
        raise ValueError("%s is already a row in the ledger (my-notes/video-ledger.md), for a video that isn't on "
                         "disk (maybe in the bin)" % name)
    if plan_doc(root, name) and not new:
        raise ValueError("there's already a planning doc for %s (scripts/)" % name)
    if any(e.split("__")[0] == name for e in (os.listdir(bin_dir(root)) if os.path.isdir(bin_dir(root)) else [])):
        raise ValueError("a video called %s is in the bin (History page): restore it, or empty the bin first" % name)
    return name


def suggest_name(root, src):
    """<src>_v2 (or the next free _vN; a name that already ends in _vN counts on from there)."""
    m = re.match(r"^(.*?)_v(\d+)$", src)
    stem, n = (m.group(1), int(m.group(2)) + 1) if m else (src, 2)
    while True:
        cand = "%s_v%d" % (stem, n)
        try:
            return check_name(root, cand)
        except ValueError:
            n += 1
            if n > 99:
                return ""


def slug(title):
    """An idea's title as a video name: "I'm BOARD" -> im_board."""
    s = re.sub(r"[^a-z0-9]+", "_", re.sub(r"['’]", "", (title or "").lower())).strip("_")
    return s[:40].strip("_")


# ---------------------------------------------------------------- json files kept the way their modules write them

def _load_json(p, default):
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf8"))
        except ValueError:
            raise ValueError("%s isn't valid JSON, so the name in it can't be changed; fix it first"
                             % os.path.relpath(p))
    return default


def _save_json(p, data, indent):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
    os.replace(tmp, p)


def _write_text(p, text):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf8", newline="") as f:     # newline="": keep the file's own line endings
        f.write(text)
    os.replace(tmp, p)


# ---------------------------------------------------------------- what a video is made of (the delete dialog)

def contents(root, name):
    """What deleting would move to the bin: per folder its size and file count, and what matters in it."""
    out = []
    for d in folders(root, name):
        n, size = 0, 0
        for dp, _dns, fns in os.walk(d):
            for f in fns:
                n += 1
                try:
                    size += os.path.getsize(os.path.join(dp, f))
                except OSError:
                    pass
        has = [f for f in ("script.txt", "plan.json", "review.json", "out.mp4") if os.path.exists(os.path.join(d, f))]
        if glob.glob(os.path.join(d, "audio", "vo_raw.*")):
            has.append("voice")
        if os.path.isdir(os.path.join(d, "preprod")):
            has.append("preprod/")
        out.append(dict(folder=os.path.relpath(d, root).replace(os.sep, "/"), files=n, bytes=size, has=has))
    return out


def links(root, name):
    """The other files that mention the video by name (what a rename changes too)."""
    got = []
    if name in ledger_names(root):
        got.append("its ledger row")
    for i in _load_json(_notes(root, "ideas.json"), []):
        if i.get("video") == name:
            got.append("idea #%s" % i.get("id"))
    if name in _load_json(_notes(root, "channel-stats.json"), {}).get("videos", {}):
        got.append("its channel numbers")
    p = plan_doc(root, name)
    if p:
        got.append(os.path.relpath(p, root).replace(os.sep, "/"))
    if _dubs_of(root, name):
        got.append("%d dub(s)" % len(_dubs_of(root, name)))
    return got


def _dubs_of(root, name):
    out = []
    for b in bases(root):
        for p in glob.glob(os.path.join(b, "*", "beats_*.json")):
            try:
                if json.load(open(p, encoding="utf8")).get("source") == name:
                    out.append(p)
            except (OSError, ValueError):
                pass
    return out


# ---------------------------------------------------------------- new and duplicate

def new_video(root, name, script="", idea=None):
    """make_video.py new, like the command line. idea = an ideas.json id to link (its "video", status "used")."""
    name = check_name(root, name, new=True)
    script = re.sub(r"\s+", " ", script or "").strip()
    if len(script) > 20000:
        raise ValueError("the script is too long (20,000 characters at most)")
    cmd = [sys.executable, os.path.join(root, "make_video.py"), "new", name] + (["--text", script] if script else [])
    r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=120)
    if r.returncode != 0 or not os.path.isdir(os.path.join(bases(root)[0], name)):
        raise ValueError("make_video.py new failed: %s" % ((r.stderr or r.stdout).strip()[-400:] or r.returncode))
    linked = None
    if idea is not None:
        linked = _link_idea(root, idea, name)
    return dict(name=name, idea=linked, output=r.stdout.strip()[-1000:])


def idea_script(idea, still_plan=None):
    """The script a video made from an idea starts with: its first sentence (the pitch line "first"), else the
    still plan's beat text, else its rule. The rest (frame, danger, why, notes) stays on the idea, linked by name."""
    beat = (still_plan or {}).get("beats", [{}])[0] if still_plan else {}
    for t in (idea.get("first"), beat.get("text"), idea.get("rule")):
        if isinstance(t, str) and t.strip():
            return re.sub(r"\s+", " ", t).strip()
    return ""


def seed_plan(plan, still_plan):
    """plan.json (make_video.py new's skeleton) with beat 1 staged from the idea's still plan (#42): the still's
    cast and top-level fields, and its beat with the skeleton's own words (so it matches script.txt)."""
    out = dict(plan)
    for k, v in still_plan.items():
        if k not in ("beats",):
            out[k] = json.loads(json.dumps(v))
    beats = list(plan.get("beats") or [])
    sb = json.loads(json.dumps(still_plan["beats"][0]))
    if beats:
        sb["text"] = beats[0]["text"]
        beats[0] = sb
    elif sb.get("text"):
        beats = [sb]
    out["beats"] = beats
    return out


def make_from_idea(root, iid, name=None):
    """"Make this" on an idea (#42): make_video.py new with the name (default: the title as a name), the script seeded
    from the idea (idea_script()), plan.json's first beat from my-notes/idea_stills/<id>.plan.json when there is one,
    and the idea set to used <name>. Never overwrites: refuses a name a video already has (check_name), and an idea
    that already became a video. -> dict(name, idea, seeded, script, output)."""
    if isinstance(iid, bool) or not isinstance(iid, int):
        raise ValueError("which idea? (its number)")
    ideas = _load_json(_notes(root, "ideas.json"), [])
    idea = next((i for i in ideas if i.get("id") == iid), None)
    if idea is None:
        raise ValueError("no idea #%s" % iid)
    if idea.get("video"):
        raise ValueError("idea #%d is already the video %s" % (iid, idea["video"]))
    name = (name if name is not None else slug(idea.get("title", ""))).strip()
    if not name:
        raise ValueError("give the video a name (lowercase letters, digits, _ and -)")
    check_name(root, name, new=True)                     # ValueError: the name is taken (never overwrite)
    sp = _notes(root, "idea_stills", "%d.plan.json" % iid)
    still_plan = None
    if os.path.exists(sp):
        try:
            still_plan = json.load(open(sp, encoding="utf-8-sig"))
            if not (isinstance(still_plan, dict) and isinstance(still_plan.get("beats"), list)
                    and len(still_plan["beats"]) == 1 and isinstance(still_plan["beats"][0], dict)):
                still_plan = None
        except ValueError:
            still_plan = None                            # a broken still plan never stops the video starting
    script = idea_script(idea, still_plan)
    r = new_video(root, name, script, iid)
    seeded = False
    pp = os.path.join(bases(root)[0], name, "plan.json")
    if still_plan:
        plan = _load_json(pp, dict(cast={}, beats=[])) if os.path.exists(pp) else dict(cast={}, beats=[])
        _save_json(pp, seed_plan(plan, still_plan), 2)
        seeded = True
    return dict(r, seeded=seeded, script=script)


def _link_idea(root, iid, name):
    p = _notes(root, "ideas.json")
    ideas = _load_json(p, [])
    for i in ideas:
        if i.get("id") == iid:
            if i.get("video") and i["video"] != name:
                return None                          # already made as another video: leave that link alone
            i["video"] = name
            i["status"] = "used"
            i["updated"] = datetime.date.today().isoformat()
            _save_json(p, ideas, 1)
            return iid
    return None


def duplicate(root, src, dst):
    """A v2: the source's words, plan, staging and pre-production docs in a new folder, nothing drawn or spoken."""
    have = folders(root, src)
    if not have:
        raise ValueError("there's no video called %s" % src)
    dst = check_name(root, dst)
    if any(glob.glob(os.path.join(d, "beats_*.json")) for d in have):
        raise ValueError("%s is a dub; duplicate its source instead" % src)
    made = []
    try:
        for d in have:
            nd = os.path.join(os.path.dirname(d), dst)
            os.makedirs(nd)
            made.append(nd)
            if os.path.basename(os.path.dirname(d)) == "clips":
                os.makedirs(os.path.join(nd, "audio"))
            for f in DUP_FILES:
                if os.path.isfile(os.path.join(d, f)):
                    shutil.copy2(os.path.join(d, f), os.path.join(nd, f))
            for sub in DUP_DIRS:
                if os.path.isdir(os.path.join(d, sub)):
                    shutil.copytree(os.path.join(d, sub), os.path.join(nd, sub))
        doc = plan_doc(root, src)
        if doc:
            shutil.copy2(doc, os.path.join(os.path.dirname(doc), _doc_name(doc, src, dst)))
    except OSError as e:
        for nd in made:
            shutil.rmtree(nd, ignore_errors=True)
        raise ValueError("couldn't copy %s: %s" % (src, e))
    copied = sorted({f for d in made for f in os.listdir(d)})
    return dict(name=dst, copied=copied, doc=bool(doc))


def _doc_name(doc, old, new):
    """scripts/<old>.md as <new>.md, written with hyphens if the old one was (the script skill uses hyphens)."""
    base = os.path.splitext(os.path.basename(doc))[0]
    return (new.replace("_", "-") if base != old and "-" in base else new) + ".md"


# ---------------------------------------------------------------- rename

def rename(root, old, new):
    """Every place the name is, together; refused (nothing changed) if a folder can't move."""
    have = folders(root, old)
    if not have:
        raise ValueError("there's no video called %s" % old)
    new = check_name(root, new)
    # read everything first, so a bad file refuses the rename before anything moves
    lp = _notes(root, "video-ledger.md")
    ledger = open(lp, encoding="utf8", newline="").read() if os.path.exists(lp) else None
    ip, cp, pp = _notes(root, "ideas.json"), _notes(root, "channel-stats.json"), _notes(root, "progress.json")
    ideas, chan, prog = _load_json(ip, None), _load_json(cp, None), _load_json(pp, None)
    dubs = []
    for p in _dubs_of(root, old):
        dubs.append((p, json.load(open(p, encoding="utf8"))))
    moved = []
    for d in have:
        nd = os.path.join(os.path.dirname(d), new)
        try:
            os.rename(d, nd)
        except OSError as e:
            for a, b in reversed(moved):
                os.rename(b, a)
            raise ValueError("couldn't rename %s (%s). Close anything that has a file in it open (a player, an "
                             "editor, a render) and try again; nothing was changed."
                             % (os.path.relpath(d, root), e.strerror or e))
        moved.append((d, nd))
    done = ["folder%s" % ("s" if len(moved) > 1 else "")]
    if ledger is not None:
        text, n = _ledger_rename(ledger, old, new)
        if n:
            _write_text(lp, text)
            done.append("ledger row")
    if ideas:
        hit = [i for i in ideas if i.get("video") == old]
        for i in hit:
            i["video"] = new
        if hit:
            _save_json(ip, ideas, 1)
            done.append("idea #" + ", #".join(str(i.get("id")) for i in hit))
    if chan and old in chan.get("videos", {}):
        chan["videos"][new] = chan["videos"].pop(old)
        _save_json(cp, chan, 1)
        done.append("channel numbers")
    doc = plan_doc(root, old)
    if doc:
        os.rename(doc, os.path.join(os.path.dirname(doc), _doc_name(doc, old, new)))
        done.append("planning doc")
    if prog and _progress_rename(prog, old, new):
        _save_json(pp, prog, 1)
        done.append("records")
    for p, cfg in dubs:                              # in the dubs' own folders (<old>_<lang>), which keep their names
        cfg["source"] = new
        _save_json(p, cfg, 1)
    if dubs:
        done.append("%d dub%s" % (len(dubs), "" if len(dubs) == 1 else "s"))
    return dict(name=new, changed=done)


def _ledger_rename(text, old, new):
    """The ledger row's name cell, and the name in its output path (bounce/clips/<old>/out.mp4)."""
    out, n = [], 0
    for line in text.splitlines(True):
        cells = line.split("|")
        if len(cells) > 6 and cells[2].strip() == old:
            cells[2] = cells[2].replace(old, new)
            cells[5] = re.sub(r"(?<=/)%s(?=/)" % re.escape(old), new, cells[5])
            line, n = "|".join(cells), n + 1
        out.append(line)
    return "".join(out), n


def _progress_rename(prog, old, new):
    hit = False
    seen = prog.get("seen")
    if isinstance(seen, list):
        for k, s in enumerate(seen):
            m = re.match(r"^(record_[a-z]+)_(.+)$", s) if isinstance(s, str) else None
            if m and m.group(2) == old:
                seen[k], hit = "%s_%s" % (m.group(1), new), True
    for c in prog.get("challenges") or []:
        if isinstance(c, dict) and c.get("video") == old:
            c["video"], hit = new, True
    return hit


# ---------------------------------------------------------------- the bin

def delete(root, name):
    """Move the video's folders into the bin; the ledger, ideas and numbers keep its name for Restore."""
    have = folders(root, name)
    if not have:
        raise ValueError("there's no video called %s" % name)
    what = contents(root, name)
    slot = os.path.join(bin_dir(root), "%s__%s" % (name, time.strftime(STAMP)))
    while os.path.exists(slot):
        slot += "x"
    os.makedirs(slot)
    moved = []
    for d in have:
        to = os.path.join(slot, "clips" if os.path.basename(os.path.dirname(d)) == "clips" else "project")
        try:
            os.rename(d, to)                         # the bin is on the same drive: a move, not a copy
        except OSError as e:
            for a, b in reversed(moved):
                os.rename(b, a)
            shutil.rmtree(slot, ignore_errors=True)
            raise ValueError("couldn't move %s to the bin (%s). Close anything that has a file in it open and try "
                             "again; nothing was changed." % (os.path.relpath(d, root), e.strerror or e))
        moved.append((d, to))
    _save_json(os.path.join(slot, "bin.json"), dict(name=name, deleted=time.strftime("%Y-%m-%d %H:%M"),
                                                    folders=what), 1)
    return dict(name=name, bin=os.path.relpath(slot, root).replace(os.sep, "/"))


def bin_list(root):
    out = []
    b = bin_dir(root)
    if not os.path.isdir(b):
        return out
    for e in sorted(os.listdir(b), reverse=True):
        slot = os.path.join(b, e)
        if not os.path.isdir(slot):
            continue
        try:
            info = json.load(open(os.path.join(slot, "bin.json"), encoding="utf8"))
        except (OSError, ValueError):
            info = dict(name=e.split("__")[0], deleted="", folders=[])
        size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _d, fs in os.walk(slot) for f in fs)
        name = str(info.get("name") or "")
        out.append(dict(id=e, name=name, deleted=info.get("deleted", ""), bytes=size,
                        has=sorted({h for f in info.get("folders", []) for h in f.get("has", [])}),
                        taken=bool(folders(root, name))))
    return out


def _slot(root, sid):
    if not re.match(r"^[a-z0-9][a-z0-9_-]*__\d{8}-\d{6}x*$", sid or ""):
        raise ValueError("no such thing in the bin")
    p = os.path.join(bin_dir(root), sid)
    if not os.path.isdir(p):
        raise ValueError("no such thing in the bin")
    return p


def restore(root, sid):
    slot = _slot(root, sid)
    name = sid.split("__")[0]
    if folders(root, name):
        raise ValueError("there's a video called %s again; rename that one first" % name)
    back = []
    for sub, base in (("clips", bases(root)[0]), ("project", bases(root)[1])):
        if os.path.isdir(os.path.join(slot, sub)):
            os.makedirs(base, exist_ok=True)
            try:
                os.rename(os.path.join(slot, sub), os.path.join(base, name))
            except OSError as e:
                for a, b in reversed(back):
                    os.rename(b, a)
                raise ValueError("couldn't restore %s (%s)" % (name, e.strerror or e))
            back.append((os.path.join(slot, sub), os.path.join(base, name)))
    shutil.rmtree(slot, ignore_errors=True)
    return dict(name=name)


def empty_bin(root, sid=None):
    """Delete everything in the bin for good (or one entry of it). Returns the bytes freed."""
    slots = [_slot(root, sid)] if sid else [os.path.join(bin_dir(root), e) for e in os.listdir(bin_dir(root))] \
        if os.path.isdir(bin_dir(root)) else []
    freed, failed = 0, []

    def _unlock(fn, p, _exc):                        # read-only files (Windows won't delete them otherwise)
        os.chmod(p, 0o666)
        fn(p)
    how = dict(onexc=_unlock) if sys.version_info >= (3, 12) else dict(onerror=_unlock)
    for s in slots:
        size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _d, fs in os.walk(s) for f in fs)
        try:
            shutil.rmtree(s, **how) if os.path.isdir(s) else os.remove(s)
            freed += size
        except OSError as e:
            failed.append("%s (%s)" % (os.path.basename(s), e.strerror or e))
    return dict(freed=freed, failed=failed)
