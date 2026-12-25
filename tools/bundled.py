"""Write assets/bundled.json: the characters and sets the engine ships with.

    python tools/bundled.py            write it from what's here now (run before a release)
    python tools/bundled.py --check    say what's here that the list doesn't have (writes nothing)

Golden Lantern's first steps (tools/progress.py) use it to tell a user's own characters and sets ("First
character of your own", "First set of your own") from the bundled ones. Refresh it whenever characters or sets
are added to the engine itself, or they'll count as the next user's own.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "bundled.json")


def now():
    chars = sorted(os.path.basename(os.path.dirname(p))
                   for p in glob.glob(os.path.join(ROOT, "assets", "avatars_classic", "*", "avatar.json")))
    sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))
    import setinfo
    return dict(characters=chars, sets=sorted(setinfo.SETS))


def main():
    cur = now()
    if "--check" in sys.argv[1:]:
        try:
            old = json.load(open(OUT, encoding="utf8"))
        except (OSError, ValueError):
            print("no assets/bundled.json yet: run python tools/bundled.py")
            return 1
        extra = {k: sorted(set(cur[k]) - set(old.get(k) or [])) for k in cur}
        for k, v in extra.items():
            print("%s not in the list: %s" % (k, ", ".join(v) if v else "none"))
        return 0
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(cur, f, indent=1)
        f.write("\n")
    os.replace(tmp, OUT)
    print("wrote %s: %d characters, %d sets" % (os.path.relpath(OUT, ROOT), len(cur["characters"]), len(cur["sets"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
