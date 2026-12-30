"""Pictures of every character, model and set, for the dashboard's Assets page.

    python make_video.py previews                     render whatever is missing or out of date
    python make_video.py previews --only sets         just one kind: characters | models | sets | props | creatures | poses
    python make_video.py previews --force             render everything again
    python make_video.py previews --clear [--yes]     delete every drawn picture to free space (lists them without --yes)
    python tools/asset_previews.py --only sets --names school_front,bedroom    redraw just these (always redrawn;
                                                      models by id, creatures by spec, e.g. giant:grab; a set in
                                                      every look it lists, or one look: maze_hall@v2, maze_hall@default;
                                                      props and creatures: any spec the builder takes, e.g.
                                                      --only creatures --names bunny:brown:lop)
    python tools/asset_previews.py --check            CI: the creature / prop option tables (render/creatures.py
                                                      VARIANTS, render/proplib.py OPT_VARIANTS) match the builders

Where the pictures go (all ignored by git, safe to delete; they are rebuilt next time):
    characters  avatars_classic/previews/<name>_full.webp    (tools/avatar_previews.py; + <name>_close.webp)
    models      bounce/out/previews/models/<id>.webp         (bounce/tools/model_preview.py)
    sets        bounce/out/previews/sets/<set>_<view>.jpg    (bounce/tools/set_preview.py; views front/back/wide)
                and <set>_<view>__<look>.jpg for every other look the set lists in its setlib json "looks"
                (<look>: core/setlooks.py slug(), e.g. maze_hall_front__overgrown-v2.jpg)
    props       bounce/out/previews/props/prop__<name>.webp  (bounce/tools/object_preview.py; + sizes.json)
    creatures   bounce/out/previews/creatures/creature__<style>[__<variant>].webp   (same tool; CREATURES below)
    poses       bounce/out/previews/poses/<pose>_full.webp   (POSE_AVATAR in each pose of moves/act.py POSES)

Blender draws PNGs; each one is turned into a WebP (quality 90, transparency kept, ~92-97% smaller, no visible
difference) as soon as it's drawn, and the PNG is deleted. PNGs drawn before WebP (or by running a drawing tool on its
own) are converted the next time this runs. Lookups still accept a PNG that hasn't been converted yet.

Redrawn when the source is newer than the picture: a model's files, a saved set's .py/.json (+ render/maze_kit.py
for the maze sets), render/proplib.py
(props), render/creatures.py (creatures), moves/act.py (poses). Built-in sets (render/sets.py) are only drawn when
missing; use --force after changing them. Faces, sounds and music need no pictures (the dashboard shows them as is).
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "bounce")
OUT = os.path.join(B, "out", "previews")
MODELS_OUT = os.path.join(OUT, "models")
SETS_OUT = os.path.join(OUT, "sets")
CHAR_OUT = os.path.join(ROOT, "avatars_classic", "previews")
SETLIB = os.path.join(B, "render", "setlib")
MODELS = os.path.join(ROOT, "assets", "models")
SET_VIEWS = ("front", "back", "wide")
PROPS_OUT = os.path.join(OUT, "props")
CREATURES_OUT = os.path.join(OUT, "creatures")
POSES_OUT = os.path.join(OUT, "poses")
PROPLIB = os.path.join(B, "render", "proplib.py")
CREATURES_PY = os.path.join(B, "render", "creatures.py")
ACT_PY = os.path.join(B, "moves", "act.py")
POSE_AVATAR = "ben"
# creature specs to draw (style[:variant...], see the render/creatures.py docstring): the base look plus the
# variants stories have used
CREATURES = [
    "turkey", "pigeon",                     # drawn by render/sets_school.turkey(), not creatures.py (see TURKEY_NOTES)
    "beetle", "ladybug", "ladybug:sash", "firefly", "housefly", "cootie", "cootie:sleep", "queen", "queen:open",
    "dog", "goat", "parrot", "chicken", "chicken:brown:rooster", "chicken:black:angry", "mouse", "mouse:stand",
    "mouse:white:angry", "bunny", "bunny:brown:stand", "bunny:grey:lop:angry",
    "present", "present:blue:open", "egg", "egg:grandma", "egg:hat", "gatekeeper",
    "gatekeeper:reach", "gatekeeper:red", "gatekeeper:wide:red", "gatekeeper:brace:red", "gatekeeper:reach:red",
    "gatekeeper:v2", "gatekeeper:v2:red", "gatekeeper:v2:brace:red", "gatekeeper:v2:reach:red",   # hand_on_the_wall
    "clock_man", "clock_man:reach", "clock_man:reach:red",
    "clock_man:frozen", "clock_man:red:kid", "clock_man:grip:red:open", "clock_man:arm:red", "giant", "giant:grab", "giant:open", "giant:sleep", "giant:cry",
    "giant:old_year", "giant:old_year:pinch", "giant:old_year:carry:down", "giant:old_year:fist:empty", "giant:old_year:hand",
    "board:surf", "board:snow", "board:plank", "board:plank:mustache", "board:skate:cap", "board:keys",
    "present:holes", "moon_face:people", "moon_face:open", "moon_face:grin", "moon_face:pout:dim:level",
    # from the forks: the cat, the monster, the fish and winter kits, the living drawings, ypv6wbr4mt-a11y's five
    "cat", "cat:orange:sit", "cat:black:angry", "monster", "monster:red:reach", "fish", "fish:gold:crown",
    "donkey", "donkey:scarf:snow", "doodle_dog", "stickman", "dragon", "potato_cat", "pigeon:hat",
    "moss_bear", "paper_moth", "glass_tiger", "storm_jelly", "magnet_giant", "dog:shadow",
    "trex", "trex:open", "stego", "longneck", "ghost", "ghost:sad:cap:#2563eb", "snowman", "snowman:evil", "snowman:melt:nohat", "dog:talk",   # round 2
]
# prop specs drawn besides the plain builders (proplib.OPTS: name:variant:H:MM; the colour rule shows at 12:00 / 7:40)
PROP_VARIANTS = [
    "house_clock:12:00", "house_clock:7:40", "house_clock:cracked:7:40", "house_clock:mantel:11:59",
    "house_clock:pendulum:7:40", "alarm_clock:7:40", "microwave:12:00", "microwave:7:40", "wristwatch:7:40",
    "wristwatch:digital:7:40", "party_horn:out", "party_hat:pink:crooked", "armchair:rose",
    "map_paper:v2", "map_paper:v2:upside", "maze_slab:overgrown", "maze_slab:v2", "maze_slab:overgrown:v2",
    "maze_door:v2",                                                                    # hand_on_the_wall
]
# sounds and pictures shown as they are
SFX = os.path.join(ROOT, "assets", "sfx")
MUSIC_DIRS = [os.path.join(ROOT, "assets", "music"), os.path.join(ROOT, "assets", "music2")]
FACE_DIRS = [os.path.join(ROOT, "assets", "generated", "faces")]     # faces_classic left out on purpose
AUDIO_EXT = (".wav", ".mp3", ".ogg", ".flac", ".m4a")
sys.path.insert(0, os.path.join(B, "core"))
sys.path.insert(0, os.path.join(B, "moves"))
sys.path.insert(0, os.path.join(B, "tools"))


def _mtime(p):
    return os.path.getmtime(p) if os.path.exists(p) else 0.0


# ---------------------------------------------------------------- WebP

WEBP_QUALITY = 90
PIC_EXTS = (".webp", ".png")         # the picture of a stem: its WebP, else a PNG not converted yet


def picture(stem):
    """<stem>.webp, else <stem>.png, else None (stem: a full path without the extension)."""
    for ext in PIC_EXTS:
        if os.path.exists(stem + ext):
            return stem + ext
    return None


def remove_picture(stem):
    """Delete <stem>.webp and <stem>.png (before a redraw, so a failed one doesn't keep yesterday's picture)."""
    for ext in PIC_EXTS:
        try:
            os.remove(stem + ext)
        except FileNotFoundError:
            pass


def to_webp(png):
    """Turn one drawn PNG into <same name>.webp (keeping its date, so out-of-date checks still work) and delete the
    PNG. Returns the WebP's path, or the PNG's if it couldn't be converted (then it's tried again next time)."""
    from PIL import Image
    out = os.path.splitext(png)[0] + ".webp"
    tmp = out + ".tmp"
    try:
        with Image.open(png) as im:
            im.save(tmp, "WEBP", quality=WEBP_QUALITY, method=4)
        t = os.path.getmtime(png)
        os.utime(tmp, (t, t))
        os.replace(tmp, out)
        os.remove(png)
    except (OSError, ValueError):     # unreadable, or open in another program (Windows): leave the PNG
        if os.path.exists(tmp):
            os.remove(tmp)
        return png if os.path.exists(png) else out
    return out


def webp_folder(folder):
    """Convert every PNG in folder to WebP. Returns (how many, bytes saved)."""
    n = saved = 0
    for png in glob.glob(os.path.join(folder, "*.png")):
        before = os.path.getsize(png)
        out = to_webp(png)
        if out.endswith(".webp"):
            n += 1
            saved += before - os.path.getsize(out)
    return n, saved


def picture_folders():
    return [CHAR_OUT, MODELS_OUT, PROPS_OUT, CREATURES_OUT, POSES_OUT]


def convert_old_pictures(log=print):
    """The PNGs already drawn (before WebP, or by a drawing tool run on its own) -> WebP."""
    n = saved = 0
    for d in picture_folders():
        if os.path.isdir(d):
            a, b = webp_folder(d)
            n, saved = n + a, saved + b
    if n:
        log("converted %d PNG picture%s to WebP (%.1f MB freed)" % (n, "" if n == 1 else "s", saved / 1e6))
    return n


# ---------------------------------------------------------------- clearing them

def drawn_files():
    """Every file the Assets and Moves pictures are made of: the folders above, the set pictures and 3D exports, and
    the mixer's own sounds. All of it is made again (`previews`, or on demand when the dashboard needs it). Not here,
    on purpose: previews/beats (a cleaned-up video's key frames can't be made again) and previews/posters."""
    out = []
    for d in picture_folders() + [SETS_OUT, SYNTH_OUT]:
        if os.path.isdir(d):
            out += [e.path for e in os.scandir(d) if e.is_file()]
    return out


def drawn_size():
    return sum(os.path.getsize(p) for p in drawn_files() if os.path.exists(p))


def clear_pictures():
    """Delete drawn_files(). Returns (files deleted, bytes freed); a file another program has open is skipped."""
    n = freed = 0
    for p in drawn_files():
        try:
            size = os.path.getsize(p)
            os.remove(p)
        except OSError:
            continue
        n, freed = n + 1, freed + size
    return n, freed


def clear_cli(yes=False):
    files = drawn_files()
    print("%d drawn pictures and exports, %.1f MB (characters, models, sets, props, creatures, poses, mixer sounds)"
          % (len(files), sum(os.path.getsize(p) for p in files) / 1e6))
    if not yes:
        print("nothing deleted: add --yes to delete them (python make_video.py previews draws them again)")
        return
    n, freed = clear_pictures()
    print("deleted %d files, freed %.1f MB. Draw them again with: python make_video.py previews" % (n, freed / 1e6))


# ---------------------------------------------------------------- what exists

def character_names():
    return sorted(os.path.basename(os.path.dirname(p))
                  for p in glob.glob(os.path.join(ROOT, "assets", "avatars_classic", "*", "avatar.json")))


def character_picture(name, kind="full"):
    stems = ("%s_%s" % (name, kind), name) if kind == "full" else ("%s_%s" % (name, kind),)
    for s in stems:
        p = picture(os.path.join(CHAR_OUT, s))
        if p:
            return p
    return None


def model_ids():
    return sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(MODELS, "*", "model.json")))


def model_picture(mid):
    return picture(os.path.join(MODELS_OUT, mid))


def model_stale(mid):
    src = max(_mtime(f) for f in glob.glob(os.path.join(MODELS, mid, "*")))
    return _mtime(model_picture(mid) or "") < src


def set_names():
    import setinfo
    return sorted(setinfo.SETS)


def set_source(name):
    """'saved' (render/setlib/<name>.py) or 'built-in' (render/sets.py)."""
    return "saved" if os.path.exists(os.path.join(SETLIB, name + ".py")) else "built-in"


def _set_suffix(slug):
    """File name suffix of a set look's pictures: "" for the set's own look, "__<slug>" for the others."""
    return "__" + slug if slug else ""


def set_picture_paths(name, slug=""):
    return [os.path.join(SETS_OUT, "%s_%s%s.jpg" % (name, v, _set_suffix(slug))) for v in SET_VIEWS]


def set_pictures(name, slug=""):
    """The front / back / wide pictures of a set in one look (slug from core/setlooks.py; "" = its own look)."""
    return [p for p in set_picture_paths(name, slug) if os.path.exists(p)]


def set_looks(name):
    """[(label, look, slug)]: the set's own look, then the looks its setlib json lists (core/setlooks.py)."""
    import setlooks
    return setlooks.listed(name)


def _set_src_time(name):
    """When the set's own files last changed (saved sets: setlib .py/.json, and maze_kit.py for the maze sets); 0 for
    built-in sets, which are only drawn when missing (use --force after changing render/sets.py)."""
    if set_source(name) != "saved":
        return 0.0
    src = [os.path.join(SETLIB, name + ext) for ext in (".py", ".json")]
    if name.startswith("maze_"):
        src.append(os.path.join(B, "render", "maze_kit.py"))
    return max(_mtime(p) for p in src)


def set_stale(name, slug=""):
    oldest = min(_mtime(p) for p in set_picture_paths(name, slug))
    if not oldest:
        return True
    return oldest < _set_src_time(name)


def prop_names():
    """render/proplib.py BUILDERS names, read from the source (no Blender needed)."""
    import re
    s = open(PROPLIB, encoding="utf8").read()
    block = s[s.index("BUILDERS = "):]
    block = block[block.index("in (") + 4:block.index(").split()")]
    extra = [n for m in re.findall(r"BUILDERS\.update\(([^)]*)\)", s) for n in re.findall(r"(\w+)\s*=", m)]
    # BUILDERS.update({n_: globals()[n_] for n_ in ("fishing_rod fish ... ").split()}): the kits added in bulk
    for m in re.finditer(r"BUILDERS\.update\(\{\w+: globals\(\)\[\w+\] for \w+ in \((.*?)\)\.split\(\)", s, re.S):
        extra += " ".join(re.findall(r'"([^"]*)"', m.group(1))).split()
    return sorted(set(" ".join(re.findall(r'"([^"]*)"', block)).split()) | set(extra) | set(PROP_VARIANTS))


def _stem(outdir, spec):
    import object_preview
    return os.path.join(outdir, os.path.splitext(object_preview.file_name(spec))[0])


def _pic(outdir, spec):
    return picture(_stem(outdir, spec))


def prop_picture(name):
    return _pic(PROPS_OUT, "prop:" + name)


def creature_picture(spec):
    return _pic(CREATURES_OUT, "creature:" + spec)


def object_sizes(outdir):
    p = os.path.join(outdir, "sizes.json")
    return json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}


# ------------------------------------------------ any spec a builder takes (#95): render/creatures.py VARIANTS and
# render/proplib.py OPT_VARIANTS (option groups, see there), read from the source without Blender
TOKENS = {"#hex": re.compile(r"#[0-9a-fA-F]{6}$"), "sN": re.compile(r"s\d+$")}
TIME = re.compile(r"(?<!\d)\d{1,2}:\d{2}(?!\d)")
ORBIT_OUT = os.path.join(B, "out", "orbit")          # bounce/tools/prop_orbit.py's default folder
_VAR = {}


def _literal(path, name):
    import ast
    for node in ast.parse(open(path, encoding="utf8").read()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    return {}


def variants(kind):
    """{key: option groups} for "creatures" (VARIANTS) or "props" (OPT_VARIANTS), read again when the file changes."""
    path, name = (CREATURES_PY, "VARIANTS") if kind == "creatures" else (PROPLIB, "OPT_VARIANTS")
    m = _mtime(path)
    if kind not in _VAR or _VAR[kind][0] != m:
        _VAR[kind] = (m, _literal(path, name))
    return _VAR[kind][1]


def _token(w, g):
    return next((t for t in TOKENS if t in g and TOKENS[t].match(w)), None)


def spec_options(kind, spec):
    """(key, groups) of a spec's builder: the most specific key whose words the spec has ("giant:old_year:pinch" ->
    "giant:old_year"); a prop without options -> (name, []). ValueError for an unknown name."""
    words = [w for w in TIME.sub("", spec).split(":") if w]
    if not words:
        raise ValueError("type a %s's name" % kind.rstrip("s"))
    table, best = variants(kind), None
    for key in table:
        kw = key.split(":")
        if kw[0] == words[0] and set(kw[1:]) <= set(words[1:]) and (not best or len(kw) > len(best.split(":"))):
            best = key
    if best is not None:
        return best, table[best]
    if kind == "props" and words[0] in {n.split(":")[0] for n in prop_names()}:
        return words[0], []
    raise ValueError("no %s called %s" % (kind.rstrip("s"), words[0]))


def _says(groups):
    return ", ".join(" / ".join(w or "(none)" for w in g) for g in groups) or "no options"


def canon_spec(kind, spec):
    """A creature or prop spec, checked, in its builder's own order with the defaults left out: "bunny:lop:brown" ->
    "bunny:brown:lop", "bunny:white" -> "bunny". "creature:" / "prop:" in front is fine. ValueError, in plain
    words, for anything the builder doesn't take."""
    spec = str(spec).strip()
    for pre in ("creature:", "prop:"):
        if spec.startswith(pre):
            spec = spec[len(pre):]
    key, groups = spec_options(kind, spec)
    times = TIME.findall(spec) if kind == "props" else []
    if len(times) > 1:
        raise ValueError("one time at most (%s)" % ", ".join(times))
    if times and not any("H:MM" in g for g in groups):
        raise ValueError("%s doesn't take a time" % key)
    mode = key.split(":")[1:]
    opts = [w for w in TIME.sub("", spec).split(":")[1:] if w]
    for w in mode:
        opts.remove(w)
    shadow = kind == "creatures" and "shadow" in opts
    picked = [None] * len(groups)
    for w in opts:
        if shadow and w == "shadow":
            continue
        i = next((i for i, g in enumerate(groups) if (w and w in g) or _token(w, g)), None)
        if i is None:
            raise ValueError("%s doesn't take \"%s\" (it takes: %s)" % (key, w, _says(groups)))
        if picked[i] not in (None, w):
            raise ValueError("\"%s\" and \"%s\" are one choice: pick one" % (picked[i], w))
        picked[i] = w
    out = [key]
    for g, w in zip(groups, picked):
        if w is not None and not (len(g) > 1 and w == g[0]):
            out.append(w)
    return ":".join(out + times + (["shadow"] if shadow else []))


def listed_specs(kind):
    return list(CREATURES) if kind == "creatures" else prop_names()


def known_spec(kind, spec):
    """canon_spec(), but the spec as the drawn-up-front list writes it when it's one of those ("gatekeeper:red:v2"
    -> "gatekeeper:v2:red"), so its picture is found."""
    c = canon_spec(kind, spec)
    for s in listed_specs(kind):
        try:
            if canon_spec(kind, s) == c:
                return s
        except ValueError:
            pass
    return c


def option_groups(kind, spec):
    """For a card's option buttons: dict(key, groups = the word groups, picked = the word picked in each group
    (None = the default or off), extra = colours / a time / a seed / shadow, which have no buttons), or None for a
    builder without options."""
    try:
        key, groups = spec_options(kind, spec)
        c = canon_spec(kind, spec)
    except ValueError:
        return None
    words = [w for w in TIME.sub("", c).split(":")[len(key.split(":")):] if w]
    shown, picked, extra = [], [], [w for w in words if w == "shadow"] + TIME.findall(c)
    for g in groups:
        ws = [w for w in g if w not in TOKENS and w != "H:MM"]
        w = next((x for x in words if x in ws and x), None)
        tok = next((x for x in words if _token(x, g)), None)
        if tok:
            extra.append(tok)
        if len(ws) > 1 or (len(ws) == 1 and len(g) == 1):
            shown.append(ws)
            picked.append(w)
    return dict(key=key, groups=shown, picked=picked, extra=extra) if shown else None


def orbit_picture(kind, spec):
    """bounce/tools/prop_orbit.py's 8-view sheet of a spec, if drawn (bounce/out/orbit/, git-ignored)."""
    import object_preview
    p = os.path.join(ORBIT_OUT, object_preview.file_name(("creature:" if kind == "creatures" else "prop:") + spec)[:-4]
                     + ".jpg")
    return p if os.path.exists(p) else None


def check_variants():
    """CI (--check): every creature style and options builder has its option groups, every word is in its builder's
    source, every spec drawn up front reads, and the spec rules hold."""
    import ast
    bad = []
    styles = set()
    src = open(CREATURES_PY, encoding="utf8").read()
    for node in ast.parse(src).body:               # STYLES = (...) + doodles.STYLES; STYLES += (...)
        if isinstance(node, (ast.Assign, ast.AugAssign)):
            tg = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id == "STYLES" for t in tg):
                styles |= {n.value for n in ast.walk(node.value) if isinstance(n, ast.Constant)
                           and isinstance(n.value, str)}
    styles |= set(_literal(os.path.join(B, "render", "doodles.py"), "STYLES")) | {"turkey", "pigeon"}
    cv = variants("creatures")
    bad += ["creature style %s has no VARIANTS entry" % s for s in sorted(styles - {k.split(":")[0] for k in cv})]
    bad += ["VARIANTS %s: no such style" % k for k in cv if k.split(":")[0] not in styles]
    texts = {"creatures": src + "".join(open(os.path.join(B, "render", f), encoding="utf8").read()
                                         for f in ("doodles.py", "donkey.py", "sets_school.py")),
             "props": open(PROPLIB, encoding="utf8").read()}
    for kind in ("creatures", "props"):
        for key, groups in variants(kind).items():
            for w in [w for g in groups for w in g if w and w not in TOKENS and w != "H:MM"] + key.split(":")[1:]:
                if '"%s"' % w not in texts[kind] and not w.isdigit():
                    bad.append("%s %s: \"%s\" isn't in the builder's source" % (kind, key, w))
    opts = set()
    for node in ast.walk(ast.parse(texts["props"])):   # OPTS = {...}; OPTS.update({...}); OPTS.add("x")
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "OPTS" for t in node.targets):
            opts |= set(ast.literal_eval(node.value))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "OPTS" and node.func.attr in ("add", "update")):
            v = ast.literal_eval(node.args[0])
            opts |= {v} if isinstance(v, str) else set(v)
    bad += ["proplib OPTS builder %s has no OPT_VARIANTS entry" % n for n in sorted(opts - set(variants("props")))]
    bad += ["OPT_VARIANTS %s isn't an OPTS builder" % n for n in sorted(set(variants("props")) - opts)]
    for kind in ("creatures", "props"):
        for s in listed_specs(kind):
            try:
                canon_spec(kind, s)
            except ValueError as e:
                bad.append("drawn up front, but doesn't read: %s (%s)" % (s, e))
    cases = [("creatures", "bunny:lop:brown", "bunny:brown:lop"), ("creatures", "creature:bunny:white", "bunny"),
             ("creatures", "giant:pinch:old_year", "giant:old_year:pinch"), ("creatures", "dog:shadow:talk", "dog:talk:shadow"),
             ("creatures", "cat:#94745e:sit", "cat:#94745e:sit"), ("props", "house_clock:7:40:cracked", "house_clock:cracked:7:40"),
             ("props", "prop:maze_slab:v2:s12:overgrown", "maze_slab:overgrown:v2:s12"), ("props", "saucepan", "saucepan")]
    for kind, s, want in cases:
        try:
            got = canon_spec(kind, s)
        except ValueError as e:
            got = "error: %s" % e
        if got != want:
            bad.append("canon_spec(%s) = %s, not %s" % (s, got, want))
    if known_spec("creatures", "gatekeeper:red:v2") != "gatekeeper:v2:red":
        bad.append("known_spec doesn't find the listed gatekeeper:v2:red")
    for kind, s in (("creatures", "bunny:purple"), ("creatures", "bunny:brown:grey"), ("creatures", "unicorn"),
                    ("props", "saucepan:big"), ("props", "house_clock:1:00:2:00"), ("props", "fork:7:40")):
        try:
            canon_spec(kind, s)
            bad.append("canon_spec(%s) should be refused" % s)
        except ValueError:
            pass
    for b in bad:
        print("FAIL", b)
    print("variants: %d creature keys, %d prop builders%s" % (len(cv), len(variants("props")),
                                                               ", all good" if not bad else ""))
    return not bad


def creature_notes():
    """{style: first line of its description} from the render/creatures.py docstring."""
    import re
    s = open(CREATURES_PY, encoding="utf8").read()
    doc = s[s.index('"""') + 3:]
    doc = doc[:doc.index('"""')]
    out = {m.group(1): re.sub(r"\s+", " ", m.group(2)).strip()
           for m in re.finditer(r"^ {2}(\w+) {2,}(.+)$", doc, re.M)}
    return dict(TURKEY_NOTES, **DOODLE_NOTES, **out)


# the living drawings (render/doodles.py, samjennings975-oss's fork), not in the creatures.py docstring either
DOODLE_NOTES = {"doodle_dog": "a child's drawing of a dog come alive (:pee); mouth in its \"talk\" windows",
                "stickman": "a stick man drawing (:0..3 limbs left, :roll)", "dragon": "a drawn dragon (:cry)",
                "potato_cat": "a potato-shaped drawn cat (:scream)"}


# the default creature of a beat's "turkeys" (no "style"), built in render/sets_school.py, so not in that docstring
TURKEY_NOTES = {"turkey": "the blocky turkey a person turns into (cold_turkey); the default when a beat's "
                          "\"turkeys\" entry has no \"style\"",
                "pigeon": "a city pigeon: plump horizontal body, green/purple neck, barred wings, flat tail "
                          "(\"style\": \"pigeon\", scale ~0.35)"}


def pose_names():
    """Poses in moves/act.py POSES, without aliases (ta-da, tada, carry point at another pose)."""
    import act
    seen, out = set(), []
    for n, v in act.POSES.items():
        if id(v) not in seen:
            seen.add(id(v))
            out.append(n)
    return out


def pose_picture(name, kind="full"):
    """kind: full (the whole body) or close (the close-up)."""
    return picture(os.path.join(POSES_OUT, "%s_%s" % (name, kind)))


def _files(dirs, exts):
    out = []
    for d in dirs:
        if os.path.isdir(d):
            out += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(exts)]
    return out


def sound_files():
    return _files([SFX], AUDIO_EXT)


MIX_PY = os.path.join(ROOT, "audio_tools", "mix.py")
SYNTH_OUT = os.path.join(OUT, "sounds")


def _mix_defs():
    """audio_tools/mix.py up to where it starts mixing (it's a script): its imports, helpers and the SFX table."""
    s = open(MIX_PY, encoding="utf8").read()
    return s[:s.index("\nvo = load(")]


def synth_sound_names():
    """The sounds audio_tools/mix.py makes itself (its SFX table) that have no file in assets/sfx."""
    import re
    s = _mix_defs()
    names = re.findall(r"^\s{4}'([a-z_0-9]+)':", s[s.index("SFX = {"):], re.M)
    for m in re.findall(r"SFX\.update\(([^)]*)\)", s):
        names += re.findall(r"(\w+)=", m)
    have = {os.path.splitext(os.path.basename(p))[0].rsplit("_", 1)[0] if re.search(r"_\d+$", os.path.splitext(
        os.path.basename(p))[0]) else os.path.splitext(os.path.basename(p))[0] for p in sound_files()}
    m = re.search(r"^ALIAS = (\{.*?\})", open(MIX_PY, encoding="utf8").read(), re.M)   # thud -> hit_soft.wav, ...
    alias = __import__("ast").literal_eval(m.group(1)) if m else {}
    out = []
    for n in names:
        if n not in out and n not in have and alias.get(n, n) not in have:
            out.append(n)
    return out


def synth_sound_file(name):
    """bounce/out/previews/sounds/<name>.wav, made from mix.py's own recipe (again whenever mix.py changes)."""
    p = os.path.join(SYNTH_OUT, name + ".wav")
    if os.path.exists(p) and _mtime(p) >= _mtime(MIX_PY):
        return p
    import wave
    import numpy as np
    ns = {"__name__": "mix_defs"}
    exec(compile(_mix_defs(), MIX_PY, "exec"), ns)
    x = np.asarray(ns["SFX"][name](), dtype=np.float32)
    x = x / max(1e-6, float(np.abs(x).max())) * 0.8           # a steady listening level (the mixer sets the real one)
    os.makedirs(SYNTH_OUT, exist_ok=True)
    tmp = p + ".tmp"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(ns["SR"])
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    os.replace(tmp, p)
    return p


def music_files():
    return _files(MUSIC_DIRS, AUDIO_EXT)


def face_files():
    return _files(FACE_DIRS, (".png", ".jpg"))


# ---------------------------------------------------------------- rendering

PICK = None          # set of names from --names: draw only these, always (the dashboard's per-item Redraw button)


def _pick(items, key=lambda x: x):
    return [x for x in items if key(x) in PICK]


def render_characters(force, log):
    names = character_names() if force else [n for n in character_names() if not character_picture(n)]
    if PICK is not None:
        names = _pick(character_names())
    if not names:
        log("characters: all %d have pictures" % len(character_names()))
        return True
    log("characters: drawing %d (%s)" % (len(names), ", ".join(names)))
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "avatar_previews.py"), "--only", ",".join(names)],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode != 0:
        log("  FAILED: " + " | ".join((r.stdout + r.stderr).strip().splitlines()[-6:]))
        return False
    return True


def render_models(force, log):
    ids = model_ids() if force else [m for m in model_ids() if model_stale(m)]
    if PICK is not None:
        ids = _pick(model_ids())
    if not ids:
        log("models: all %d have pictures" % len(model_ids()))
        return True
    log("models: drawing %d" % len(ids))
    os.makedirs(MODELS_OUT, exist_ok=True)
    for mid in ids:                      # a forced redraw must not keep yesterday's picture on failure
        remove_picture(os.path.join(MODELS_OUT, mid))
    import set_preview                   # its _settings() finds Blender
    exe = set_preview._settings().blender_exe()
    # model_preview.py's Blender half: one 320x320 tile per id -> <dir>/<id>.png
    r = subprocess.run([exe, "-b", "--factory-startup", "-P", os.path.join(B, "tools", "model_preview.py"), "--",
                        MODELS_OUT] + ids, capture_output=True, text=True, encoding="utf8", errors="replace")
    webp_folder(MODELS_OUT)
    for ln in (r.stdout or "").splitlines():
        if ln.startswith("fail "):
            log("  " + ln)
    missing = [m for m in ids if not model_picture(m)]
    if missing:
        log("  no picture for: " + ", ".join(missing))
    return r.returncode == 0 and not missing


def render_sets(force, log):
    """Each set in its own look, then every other look its setlib json lists (one Blender run per set and look)."""
    jobs = [(n, lk, s) for n in set_names() for _lab, lk, s in set_looks(n)]
    if PICK is not None:
        jobs = [j for j in jobs if j[0] in PICK or "%s@%s" % (j[0], j[2] or "default") in PICK]
    elif not force:
        jobs = [j for j in jobs if set_stale(j[0], j[2])]
    if not jobs:
        log("sets: all %d have pictures, in every look they list" % len(set_names()))
        return True
    looks = sum(1 for j in jobs if j[2])
    log("sets: drawing %d%s" % (len(jobs) - looks, " and %d other look%s" % (looks, "" if looks == 1 else "s")
                                                    if looks else ""))
    import set_preview
    plain = [n for n, _lk, s in jobs if not s]
    ok = not plain or not set_preview.render_sets(SETS_OUT, plain, log=log)
    for n, lk, s in (j for j in jobs if j[2]):    # one Blender run per set and look (each set's look has its own base)
        log("%s in look %s:" % (n, s))
        ok = not set_preview.render_sets(SETS_OUT, [n], log=log, look=lk, suffix=_set_suffix(s)) and ok
    return ok


def draw_set_looks(pairs, log=print, force=False):
    """Draw (set, look) pictures that are missing or out of date, for any look (listed or not), e.g. the looks one
    video's beats use (tools/sets_sheet.py). Returns the pairs that failed."""
    import setlooks
    import set_preview
    bad = []
    for n, lk in pairs:
        s = setlooks.slug(n, lk)
        if not force and not set_stale(n, s):
            continue
        if set_preview.render_sets(SETS_OUT, [n], log=log, look=setlooks.norm(n, lk) if s else None,
                                   suffix=_set_suffix(s)):
            bad.append((n, lk))
    return bad


def _render_objects(kind, outdir, specs, src, force, log):
    stale = [s for s in specs if force or _mtime(_pic(outdir, s) or "") < _mtime(src)]
    if PICK is not None:                 # any spec the builder takes, not only the listed ones (#95)
        pre, stale = specs[0].split(":", 1)[0] + ":" if specs else "", []
        for n in sorted(PICK):
            try:
                s = pre + known_spec(kind, n)
            except ValueError:
                continue
            if s not in stale:
                stale.append(s)
    if not stale:
        log("%s: all %d have pictures" % (kind, len(specs)))
        return True
    log("%s: drawing %d" % (kind, len(stale)))
    import object_preview
    for s in stale:
        remove_picture(_stem(outdir, s))
    missing = object_preview.render(outdir, stale, log=log)
    webp_folder(outdir)
    if missing:
        log("  no picture for: " + ", ".join(s.split(":", 1)[1] for s in missing))
    return not missing


def render_props(force, log):
    return _render_objects("props", PROPS_OUT, ["prop:" + n for n in prop_names()], PROPLIB, force, log)


def render_creatures(force, log):
    return _render_objects("creatures", CREATURES_OUT, ["creature:" + c for c in CREATURES], CREATURES_PY, force, log)


def render_poses(force, log):
    names = [n for n in pose_names() if force or _mtime(pose_picture(n) or "") < _mtime(ACT_PY)]
    if PICK is not None:
        names = _pick(pose_names())
    if not names:
        log("poses: all %d have pictures" % len(pose_names()))
        return True
    log("poses: drawing %d (on %s)" % (len(names), POSE_AVATAR))
    import thumb
    os.makedirs(POSES_OUT, exist_ok=True)
    for n in names:
        for kind in ("full", "close"):
            remove_picture(os.path.join(POSES_OUT, "%s_%s" % (n, kind)))
    try:
        # yaw -35: a 3/4 view, so arms held forward read
        st, order = thumb.bake({n: dict(avatar=POSE_AVATAR, pose=n, face="smile", yaw=-35) for n in names})
        thumb.run_blender(dict(mode="previews", chars=st, joint_order=order, out=POSES_OUT, res=640, samples=16,
                               engine="cycles"))
    except SystemExit as e:
        log("  FAILED: %s" % e)
        webp_folder(POSES_OUT)
        return False
    webp_folder(POSES_OUT)
    missing = [n for n in names if not pose_picture(n)]
    if missing:
        log("  no picture for: " + ", ".join(missing))
    return not missing


KINDS = ("characters", "models", "sets", "props", "creatures", "poses")


def run(only=None, force=False, log=print, names=None):
    global PICK
    PICK = set(names) if names else None
    t0 = time.time()
    ok = True
    convert_old_pictures(log)
    for kind, fn in (("characters", render_characters), ("models", render_models), ("sets", render_sets),
                     ("props", render_props), ("creatures", render_creatures), ("poses", render_poses)):
        if only in (None, kind):
            ok = fn(force, log) and ok
    log("done in %d s%s" % (time.time() - t0, "" if ok else " (some failed, see above)"))
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", choices=KINDS)
    ap.add_argument("--force", action="store_true", help="redraw everything, not just missing/out-of-date pictures")
    ap.add_argument("--names", help="comma-separated: redraw only these (always), e.g. --only sets --names bedroom")
    ap.add_argument("--clear", action="store_true", help="delete every drawn picture instead (asks first: see --yes)")
    ap.add_argument("--yes", action="store_true", help="--clear: really delete")
    ap.add_argument("--check", action="store_true", help="check the creature / prop option tables (CI), draw nothing")
    a = ap.parse_args()
    if a.check:
        sys.exit(0 if check_variants() else 1)
    if a.clear:
        return clear_cli(a.yes)

    def log(msg):
        print(msg, flush=True)
    names = [n.strip() for n in a.names.split(",") if n.strip()] if a.names else None
    sys.exit(0 if run(a.only, a.force, log, names) else 1)


if __name__ == "__main__":
    main()
