"""Ideas backlog: video ideas worth keeping (the user's and the assistant's pitches), in my-notes/ideas.json.

    python make_video.py ideas                                       list (newest first, with possible repeats)
    python make_video.py ideas add "Title" "In this town, ... (the rule)" ["notes / loophole / hook"]
    python make_video.py ideas set <id> <new|maybe|next|used|dropped> [video_name]
    python make_video.py ideas ref <id> <url> ["title / what it does"]   a look-alike found online (cross-reference)

Save every pitch (the add command prints the new id, so refs can follow). Each idea is checked against the video
ledger (my-notes/video-ledger.md) and the other ideas, dropped ones included, for a similar rule ("maybe a repeat
of ..."). Ideas found already made online can be saved as "dropped" with their refs, so they aren't pitched again.
The dashboard's Ideas page shows and edits the same file.
"""
import datetime
import json
import os
import re
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "my-notes", "ideas.json")
LEDGER = os.path.join(ROOT, "my-notes", "video-ledger.md")
STATUSES = ("new", "maybe", "next", "used", "dropped")
_lock = threading.Lock()
STOP = set("""a an the in this town world and or but of to for on at by with from into your you yours his her their
they them he she it its is are was were be been being if then than so as that what when who whom which while until
someone somebody anyone everyone everything anything something nothing every each any one two three get gets got
turn turns turned into out up down over off can cant can't will would just only also too very more most last first
there here thing things do does did make makes made have has had our we us i me my mine
come comes came true forever lose loses lost whatever way you're youre it's let let's say says""".split())


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d")


def load():
    if os.path.exists(PATH):
        try:
            return json.load(open(PATH, encoding="utf8"))
        except ValueError:
            pass
    return []


def _save(ideas):
    tmp = PATH + ".tmp"
    json.dump(ideas, open(tmp, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    os.replace(tmp, PATH)


def words(text):
    out = set()
    for w in re.findall(r"[a-z']+", (text or "").lower()):
        w = w.strip("'")
        if w.endswith("'s"):
            w = w[:-2]
        if len(w) > 2 and w not in STOP:
            out.add(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out


def ledger_rows():
    rows = []
    if os.path.exists(LEDGER):
        for line in open(LEDGER, encoding="utf8", errors="replace"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 5 and re.match(r"^[A-Za-z0-9_\-]+$", c[1]) and c[1] != "name":
                rows.append(dict(name=c[1], hook=c[2]))
    return rows


def similar(idea, ideas=None, rows=None):
    """Videos / other ideas that share at least 2 key words with this idea's title + rule (a possible repeat)."""
    mine = words(idea.get("title", "") + " " + idea.get("rule", ""))
    out = []
    for r in rows if rows is not None else ledger_rows():
        hook = r["hook"].split(" - ")[0] + " " + " ".join(r["hook"].split(";")[:1])   # title + the rule clause
        shared = mine & words(hook)
        if len(shared) >= 2:
            out.append(dict(kind="video", name=r["name"], shared=sorted(shared)))
    for o in ideas or []:
        if o["id"] != idea.get("id"):
            shared = mine & words(o.get("title", "") + " " + o.get("rule", ""))
            if len(shared) >= 2:
                out.append(dict(kind="idea", id=o["id"], status=o.get("status", ""),
                                name="#%d %s" % (o["id"], o.get("title", "")), shared=sorted(shared)))
    return out


def add_ref(nid, url, title=""):
    """Attach a look-alike (e.g. a YouTube Short with a similar rule) to an idea. http(s) links only."""
    url = (url or "").strip()
    if not re.match(r"^https?://\S+$", url):
        raise ValueError("refs must be http(s) links")
    with _lock:
        ideas = load()
        for i in ideas:
            if i["id"] == nid:
                refs = i.setdefault("refs", [])
                if not any(r["url"] == url for r in refs):
                    refs.append(dict(url=url[:500], title=(title or "").strip()[:200]))
                i["updated"] = _now()
        _save(ideas)
        return ideas


def add(title, rule="", notes="", source="assistant"):
    with _lock:
        ideas = load()
        nid = max([i["id"] for i in ideas] + [0]) + 1
        ideas.append(dict(id=nid, title=title.strip()[:200], rule=rule.strip()[:600], notes=notes.strip()[:3000],
                          status="new", source=source, created=_now()))
        _save(ideas)
        return ideas


def update(nid, **fields):
    with _lock:
        ideas = load()
        for i in ideas:
            if i["id"] == nid:
                for k, v in fields.items():
                    if k == "status" and v not in STATUSES:
                        continue
                    if k in ("title", "rule", "notes", "status", "video"):
                        i[k] = (v or "").strip()[:3000]
                i["updated"] = _now()
        _save(ideas)
        return ideas


def delete(nid):
    with _lock:
        ideas = [i for i in load() if i["id"] != nid]
        _save(ideas)
        return ideas


def remove_ref(nid, url):
    with _lock:
        ideas = load()
        for i in ideas:
            if i["id"] == nid:
                i["refs"] = [r for r in i.get("refs", []) if r["url"] != url]
                i["updated"] = _now()
        _save(ideas)
        return ideas


def main(argv):
    if argv and argv[0] == "add":
        if len(argv) < 2:
            raise SystemExit('usage: make_video.py ideas add "Title" "In this town, ..." ["notes"]')
        ideas = add(argv[1], argv[2] if len(argv) > 2 else "", argv[3] if len(argv) > 3 else "")
        i = ideas[-1]
        print("added idea #%d %s" % (i["id"], i["title"]))
        for s in similar(i, ideas):
            print("  maybe a repeat of %s %s (shared: %s)" % (s["kind"], s["name"], ", ".join(s["shared"])))
        return
    if argv and argv[0] == "set":
        if len(argv) < 3 or argv[2] not in STATUSES:
            raise SystemExit("usage: make_video.py ideas set <id> <%s> [video_name]" % "|".join(STATUSES))
        update(int(argv[1]), status=argv[2], **({"video": argv[3]} if len(argv) > 3 else {}))
        print("idea #%s -> %s" % (argv[1], argv[2]))
        return
    if argv and argv[0] == "ref":
        if len(argv) < 3:
            raise SystemExit('usage: make_video.py ideas ref <id> <url> ["title"]')
        try:
            add_ref(int(argv[1]), argv[2], argv[3] if len(argv) > 3 else "")
        except ValueError as e:
            raise SystemExit(str(e))
        print("idea #%s: ref added" % argv[1])
        return
    ideas = load()
    rows = ledger_rows()
    if not ideas:
        print("no ideas saved yet")
    for i in sorted(ideas, key=lambda x: -x["id"]):
        print("#%d [%s] %s: %s" % (i["id"], i["status"], i["title"], i.get("rule", "")))
        for s in similar(i, ideas, rows):
            print("    maybe a repeat of %s %s (shared: %s)" % (s["kind"], s["name"], ", ".join(s["shared"])))
        for r in i.get("refs", []):
            print("    look-alike: %s %s" % (r["url"], r.get("title", "")))


if __name__ == "__main__":
    main(sys.argv[1:])
