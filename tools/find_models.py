"""Search Roblox's free model library and make one preview sheet. Nothing is kept: pick, then convert.

    python tools/find_models.py "small house" "mailbox" "car"      -> out/models/search_sheet.jpg + printed table
    python -m rbx.model <id>                                         keep a pick (-> assets/models/<id>/)

For each keyword it takes the top results, converts each with rbx.model (to measure it and draw it), and lists the
ones that are mostly real geometry (few boxed unions). The sheet shows each listed model labelled with its id, name
and size in studs. Afterwards every model the search downloaded is removed again from assets/models (models that
were already there stay), so only the ones you convert on purpose end up in the library.
"""
import json
import os
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from rbx import model  # noqa: E402

MODELS = os.path.join(ROOT, "assets", "models")


def get(url):
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())
    except Exception:
        return {}


def main():
    words = sys.argv[1:]
    if not words or any(w.startswith("-") for w in words):
        sys.exit(__doc__.strip())
    per = 6
    had = set(os.listdir(MODELS)) if os.path.isdir(MODELS) else set()
    kept = []
    try:
        for kw in words:
            d = get("https://apis.roblox.com/toolbox-service/v1/marketplace/10?limit=%d&keyword=%s" % (per + 4, urllib.parse.quote(kw)))
            n = 0
            for it in d.get("data", []):
                if n >= per:
                    break
                try:
                    out, meta = model.convert(it["id"])
                except Exception:
                    continue
                s = meta["stats"]
                real = s["parts"] + s["wedges"] + s["meshes"]
                w, dd, h = meta["size_studs"]
                if real < 4 or s["unions"] > real * 0.25 or max(w, dd) > 220 or h > 90:
                    continue
                kept.append((kw, meta))
                n += 1
        for kw, m in kept:
            s = m["stats"]
            print("%-16s %-16s %-26s %4.0f x %4.0f x %3.0f  parts %5d meshes %3d unions %3d" % (
                kw[:16], m["id"], str(m["name"])[:26].encode("ascii", "replace").decode(), *m["size_studs"],
                s["parts"] + s["wedges"], s["meshes"], s["unions"]))
        if not kept:
            return
        out = os.path.join(ROOT, "out", "models")
        os.makedirs(out, exist_ok=True)
        sheet = os.path.join(out, "search_sheet.jpg")
        png = os.path.join(out, "search_sheet.png")
        subprocess.run([sys.executable, os.path.join(ROOT, "bounce", "tools", "model_preview.py"), png] +
                       [str(m["id"]) for _, m in kept], check=True, capture_output=True)
        from PIL import Image
        Image.open(png).convert("RGB").save(sheet, quality=85)
        os.remove(png)
        print("wrote", sheet)
        print("keep a pick with:  python -m rbx.model <id>")
    finally:                                  # drop everything this search downloaded (keep what was already there)
        for name in set(os.listdir(MODELS)) - had if os.path.isdir(MODELS) else ():
            shutil.rmtree(os.path.join(MODELS, name), ignore_errors=True)


if __name__ == "__main__":
    main()
