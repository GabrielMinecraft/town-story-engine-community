"""The Assets page: which videos use each set, prop and creature, the model sets, assets(), the Assets pictures job
(previews, Redraw, Try a spec and its orbit sheet), New character, the 3D set viewer's models (#95), and their routes."""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from urllib.parse import parse_qs, urlparse

from dashsrv.common import BASES, ROOT, refresh_catalogues, tail, url_for
import dashboard              # what hasn't moved to tools/dashsrv/ yet (#104)
import asset_previews as AP
import kits as KT
import settings as ST


PREVIEW_LOG = os.path.join(AP.OUT, "log.txt")
_job = dict(proc=None)


_usage_cache = {}


def usage_index():
    """Which videos use each asset, from every plan.json (+ sfx.json for sounds). Cached until a plan changes.
    {kind: {name: [video, ...]}}; creatures are keyed by full spec and by base style."""
    files = sorted(glob.glob(os.path.join(BASES[0], "*", "plan.json")) + glob.glob(os.path.join(BASES[1], "*", "plan.json")))
    key = tuple((f, os.path.getmtime(f)) for f in files)
    if _usage_cache.get("key") == key:
        return _usage_cache["idx"]
    idx = {k: {} for k in ("sets", "characters", "props", "creatures", "poses", "faces", "sounds", "models",
                           "set_looks")}
    import setlooks

    def add(kind, name, video):
        if name and isinstance(name, str):
            lst = idx[kind].setdefault(name, [])
            if video not in lst:
                lst.append(video)
    for f in files:
        video = os.path.basename(os.path.dirname(f))
        try:
            plan = json.load(open(f, encoding="utf8"))
        except Exception:
            continue
        for avatar in (plan.get("cast") or {}).values():
            add("characters", avatar, video)
        for b in plan.get("beats", []):
            add("sets", b.get("set"), video)
            if b.get("set") and isinstance(b.get("set"), str):     # "set@look slug" ("@" = the set's own look)
                try:
                    add("set_looks", "%s@%s" % (b["set"], setlooks.slug(b["set"], b.get("look"))), video)
                except Exception:                                  # noqa: BLE001  (an odd look mustn't break Assets)
                    pass
            for p in b.get("props", []) or []:
                if isinstance(p, dict):
                    add("props", p.get("prop"), video)
                    if p.get("id"):
                        add("models", str(p["id"]), video)
            for tk in b.get("turkeys", []) or []:
                if isinstance(tk, dict):                 # no "style" = the plain turkey
                    add("creatures", tk.get("style") or "turkey", video)
                    add("creatures", str(tk.get("style") or "turkey").split(":")[0], video)
            for x in b.get("do", []) or []:
                if not isinstance(x, dict):
                    continue
                if x.get("do") == "pose":
                    add("poses", x.get("pose"), video)
                add("faces", x.get("face"), video)
                for k in ("item", "prop"):
                    add("props", x.get(k), video)
        sp = os.path.join(os.path.dirname(f), "sfx.json")
        if os.path.exists(sp):
            try:
                for ev in json.load(open(sp, encoding="utf8")):
                    if isinstance(ev, list) and len(ev) > 1:
                        add("sounds", ev[1], video)
            except Exception:
                pass
    _usage_cache.update(key=key, idx=idx)
    return idx


_model_cache = {}


def model_sets():
    """{model id: [set names]} from the set code: raw ids, name maps (M = {...}, M.update(...)), constants
    (BUSH = "..."), resolved per top-level function and attributed to the set it builds."""
    import setinfo
    files = [os.path.join(ROOT, "bounce", "render", f) for f in ("sets.py", "sets_school.py")]
    files += glob.glob(os.path.join(AP.SETLIB, "*.py"))
    key = tuple((f, os.path.getmtime(f)) for f in files)
    if _model_cache.get("key") == key:
        return _model_cache["idx"]
    ids = set(AP.model_ids())
    names = {}                                            # constant / map key -> [ids]
    for f in files:
        s = open(f, encoding="utf8").read()
        for m in re.finditer(r'\b([A-Za-z_]\w*)\s*=\s*\(?\s*"(\d{6,})"', s):          # BUSH = "123", key="123"
            names.setdefault(m.group(1), []).append(m.group(2))
        for m in re.finditer(r'\b([A-Za-z_]\w*)\s*=\s*\(((?:\s*"\d{6,}"\s*,?)+)\)', s):  # houses=("1", "2")
            names.setdefault(m.group(1), []).extend(re.findall(r'"(\d{6,})"', m.group(2)))
    sets = set(setinfo.SETS)
    idx = {}
    for f in files:
        s = open(f, encoding="utf8").read()
        base = os.path.splitext(os.path.basename(f))[0]
        blocks = re.split(r"^def ", s, flags=re.M)
        for blk in blocks[1:]:
            fn = blk.split("(", 1)[0].strip()
            owner = base if base in sets else fn.strip("_")
            owner = owner[:-4] if owner.endswith("_set") else owner
            if owner not in sets:
                continue
            found = set(re.findall(r'"(\d{6,})"', blk))
            for m in re.finditer(r'place\(\s*"([A-Za-z_]\w*)"', blk):
                found.update(names.get(m.group(1), []))
            for tok in set(re.findall(r"\b([A-Z][A-Z0-9_]{2,})\b", blk)):
                found.update(names.get(tok, []))
            for mid in found & ids:
                idx.setdefault(mid, [])
                if owner not in idx[mid]:
                    idx[mid].append(owner)
    _model_cache.update(key=key, idx=idx)
    return idx


def sound_used(idx, fname):
    """A sound file is used if its name, or its name without the _<n> variant number, was used."""
    base = re.sub(r"_\d+$", "", fname)
    out = []
    for n in (fname, base):
        for v in idx["sounds"].get(n, []):
            if v not in out:
                out.append(v)
    return out


def assets():
    refresh_catalogues()
    chars = []
    for n in AP.character_names():
        spec = os.path.join(ROOT, "avatars_classic", n + ".json")
        role, base = "", ""
        if os.path.exists(spec):
            try:
                s = json.load(open(spec, encoding="utf8"))
                role, base = s.get("role", ""), s.get("variant_of", "")
            except Exception:
                pass
        pics = [p for p in (AP.character_picture(n), AP.character_picture(n, "close")) if p]
        chars.append(dict(name=n, sub=role, variant_of=base, pics=[url_for(p) for p in pics],
                          own_faces=os.path.isdir(os.path.join(ROOT, "assets", "avatars_classic", n, "faces"))))
    # family: the base character's name for a base that has variants and for each of its variants
    bases = {c["variant_of"] for c in chars if c["variant_of"]}
    for c in chars:
        c["family"] = c["variant_of"] or (c["name"] if c["name"] in bases else "")
    models = []
    for mid in AP.model_ids():
        try:
            m = json.load(open(os.path.join(AP.MODELS, mid, "model.json"), encoding="utf8"))
        except Exception:
            m = {}
        size = " x ".join("%.0f" % v for v in m.get("size_studs", []))
        p = AP.model_picture(mid)
        models.append(dict(name=m.get("name", mid), id=mid, sub="%s studs" % size if size else "",
                           pics=[url_for(p)] if p else []))
    import setinfo
    sets = []
    lidx = usage_index()["set_looks"]
    for n in AP.set_names():
        info = setinfo.get(n)
        looks = [dict(label=lab, slug=s, look=lk, pics=[url_for(p) for p in AP.set_pictures(n, s)],
                      used=lidx.get("%s@%s" % (n, s), [])) for lab, lk, s in AP.set_looks(n)]
        sets.append(dict(name=n, sub=info.get("use", ""), look=info.get("look", ""), source=AP.set_source(n),
                         pics=looks[0]["pics"], looks=looks if len(looks) > 1 else []))
    import propinfo

    def studs(d):
        return " x ".join("%.1f" % v if v < 10 else "%.0f" % v for v in d) + " studs" if d else ""
    measured = AP.object_sizes(AP.PROPS_OUT)
    # creatures and props (#95): one card per builder; the other specs drawn up front (the variants stories have
    # used) are its quick picks ("variants"), and its option buttons reach every other combination
    def family_cards(kind, specs, pic_of):
        fams = {}
        for s in specs:
            fams.setdefault(s.split(":")[0], []).append(s)
        out = []
        for base, ss in fams.items():
            own = base if base in ss else ss[0]        # a builder only listed in variants (board:surf) shows its first
            vs = []
            for s in ss:
                p = pic_of(s)
                vs.append(dict(spec=s, pic=url_for(p) if p else ""))
            out.append((own, base, vs if len(vs) > 1 else []))
        return out
    props = []
    for n, base, vs in family_cards("props", AP.prop_names(), AP.prop_picture):
        info = propinfo.PROPS.get(n, {})
        size = info.get("size") or measured.get("prop:" + n)
        p = AP.prop_picture(n)
        props.append(dict(name=n, family=base, sub=studs(size) + (" · can be held" if info.get("hand") else ""),
                          pics=[url_for(p)] if p else [], opts=AP.option_groups("props", n), variants=vs))
    notes, measured = AP.creature_notes(), AP.object_sizes(AP.CREATURES_OUT)
    creatures = []
    for c, base, vs in family_cards("creatures", AP.CREATURES, AP.creature_picture):
        d = measured.get("creature:" + c)
        p = AP.creature_picture(c)
        creatures.append(dict(name=c, family=base, sub=("%.1f studs tall at scale 1. " % d[2] if d else "") +
                              notes.get(base, ""), pics=[url_for(p)] if p else [],
                              opts=AP.option_groups("creatures", c), variants=vs))
    # faces and poses live on the Moves page (moves_payload): they're used by name in plan.json. Assets only counts
    # the pose pictures still to draw, for its "Draw missing pictures" button (which draws them too)
    poses_missing = sum(1 for n in AP.pose_names() if not (AP.pose_picture(n) and os.path.exists(AP.pose_picture(n))))
    vids = KT.videos()

    def audio(files):
        # group by the word before the first "_"; a one-word sound (honk, flies) is its own group
        return [dict(name=os.path.splitext(os.path.basename(p))[0],
                     sub=os.path.splitext(os.path.basename(p))[0].split("_")[0], audio=url_for(p), pics=[])
                for p in files]
    sounds = audio(AP.sound_files())
    for n in AP.synth_sound_names():               # made by audio_tools/mix.py itself: no file in assets/sfx
        try:
            sounds.append(dict(name=n, sub="made by the mixer (no file)", audio=url_for(AP.synth_sound_file(n)), pics=[]))
        except Exception:                          # numpy missing, a recipe that fails: list it without a player
            sounds.append(dict(name=n, sub="made by the mixer (no file)", audio="", pics=[]))
    idx = usage_index()
    for kind, items in (("characters", chars), ("sets", sets), ("props", props), ("creatures", creatures)):
        for a in items:
            a["used"] = idx[kind].get(a["name"], [])
    # a creature / prop card counts every spec of its builder (creatures are indexed by style too; props by spec)
    prop_fam = {}
    for spec, users in idx["props"].items():
        prop_fam.setdefault(str(spec).split(":")[0], set()).update(users)
    for kind, items in (("props", props), ("creatures", creatures)):
        for a in items:
            fam = prop_fam.get(a["family"], set()) if kind == "props" else idx["creatures"].get(a["family"], [])
            a["used"] = sorted(set(a["used"]) | set(fam))
            for v in a["variants"]:
                v["used"] = idx[kind].get(v["spec"], [])
    for a in sounds:
        a["used"] = sound_used(idx, a["name"])
    try:                                           # in the background crowd? shared (crowd.py) or yours (Settings > Crowd)
        shared = dashboard.crowd_shared()
        mine = set(dashboard.crowd_payload(ST.load())[1].split(",")) - {""}
    except Exception:                              # noqa: BLE001  (a broken crowd list mustn't break the Assets page)
        shared, mine = set(), set()
    for a in chars:
        a["crowd"] = "shared" if a["name"] in shared else "mine" if a["name"] in mine else None
    ms = model_sets()
    for a in models:                     # used through the sets that place them, plus plan props with an "id"
        a["in_sets"] = ms.get(a["id"], [])
        used = list(idx["models"].get(a["id"], []))
        for s in a["in_sets"]:
            for v in idx["sets"].get(s, []):
                if v not in used:
                    used.append(v)
        a["used"] = used
    music = audio(AP.music_files())
    default = str(ST.load().get("music") or "library")
    picked = {}                                      # video -> (mode, track): mix.py's own rules
    for n, d, plan in vids:
        picked[n] = KT.music_of(n, d, plan, default)
    for a, p in zip(music, AP.music_files()):        # only assets/music is in the mixer's rotation
        a["sub"] = "in rotation (assets/music)" if os.path.dirname(p) == AP.MUSIC_DIRS[0] \
            else "parked, not used (assets/music2)"
        a["used"] = sorted(n for n, (_m, t) in picked.items() if t and os.path.normcase(t) == os.path.normcase(p))
    modes = [("library", "Your music folder: each video gets one track from assets/music, picked by its name"),
             ("upbeat", "Upbeat synth: an energetic track made for each video, to its length"),
             ("bed", "Soft synth: the quiet built-in marimba bed"),
             ("musicbox", "Music box: a creepy wind-up melody with echo"),
             ("off", "No music"), ("own", "The video's own audio/music file")]
    music = [dict(name=k, sub="Music modes (settings or plan.json \"music\")", mode=True, what=what, audio="", pics=[],
                  default=k == default, used=sorted(n for n, (m, _t) in picked.items() if m == k))
             for k, what in modes] + music
    kits = [dict(name=k["name"], sub=k["what"], pieces=k["pieces"], used=k["videos"], by=k["used"], pics=[])
            for k in KT.kits(vids)]
    return dict(characters=chars, models=models, sets=sets, props=props, creatures=creatures, sounds=sounds,
                music=music, kits=kits, poses_missing=poses_missing, pictures_size=AP.drawn_size())


def previews_status():
    p = _job["proc"]
    running = p is not None and p.poll() is None
    log = tail(PREVIEW_LOG, 40) if os.path.exists(PREVIEW_LOG) else ""
    return dict(running=running, log=log)


def redraw_args(kind, name):
    """asset_previews.py arguments that redraw one asset (a Redraw button), or with no name draw only that kind's
    missing pictures (Moves > Poses "Draw missing"); ValueError if the kind or name isn't a real asset. Models go by
    id, creatures by their spec (e.g. giant:grab)."""
    refresh_catalogues()
    known = dict(characters=AP.character_names, models=AP.model_ids, sets=AP.set_names, props=AP.prop_names,
                 creatures=lambda: AP.CREATURES, poses=AP.pose_names)
    if kind not in known:
        raise ValueError("pictures can't be redrawn for %s" % kind)
    if not name:
        return ["--only", kind]
    if kind == "sets" and "@" in name:          # one look of a set: maze_hall@overgrown-v2, maze_hall@default
        sn, s = name.split("@", 1)
        if sn not in AP.set_names() or s not in ["default"] + [x for _l, _k, x in AP.set_looks(sn) if x]:
            raise ValueError("no look %s for the set %s" % (s, sn))
        return ["--only", kind, "--names", name]
    if kind in ("creatures", "props"):           # any spec the builder takes (#95: option buttons, Try a spec)
        if "," in name:
            raise ValueError("one spec at a time")
        return ["--only", kind, "--names", AP.known_spec(kind, name)]
    if name not in known[kind]():
        raise ValueError("no %s called %s" % (kind.rstrip("s"), name))
    return ["--only", kind, "--names", name]


def spec_info(kind, spec):
    """Assets > a creature / prop in any combination of options, or Try a spec (#95): the spec as drawn (checked,
    in order, the listed spelling when it's one of those), its picture and size if drawn, its 8-view sheet if made.
    ValueError in plain words for a spec the builder doesn't take."""
    if kind not in ("creatures", "props"):
        raise ValueError("specs are for creatures and props")
    s = AP.known_spec(kind, spec)
    pre = "creature:" if kind == "creatures" else "prop:"
    pic = AP.creature_picture(s) if kind == "creatures" else AP.prop_picture(s)
    d = AP.object_sizes(AP.CREATURES_OUT if kind == "creatures" else AP.PROPS_OUT).get(pre + s)
    if kind == "props" and not d:
        import propinfo
        d = propinfo.PROPS.get(s, {}).get("size")
    orbit = AP.orbit_picture(kind, s)
    return dict(kind=kind, spec=s, full=pre + s, listed=s in AP.listed_specs(kind), pic=url_for(pic) if pic else "",
                size=" x ".join("%.1f" % v if v < 10 else "%.0f" % v for v in d) + " studs" if d else "",
                orbit=url_for(orbit) if orbit else "", opts=AP.option_groups(kind, s))


def start_orbit(kind, spec):
    """Try a spec > All around: bounce/tools/prop_orbit.py's 8-view sheet, in the pictures' job slot (one Blender
    job at a time, the same progress log)."""
    if previews_status()["running"]:
        return dict(previews_status(), error="Pictures are already being drawn; try again when that's done.")
    s = spec_info(kind, spec)["full"]
    f = open(PREVIEW_LOG, "w", encoding="utf8")
    f.write("All around: %s (8 views, one Blender run)\n" % s)
    f.flush()
    _job["proc"] = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "bounce", "tools", "prop_orbit.py"), s],
                                    cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    f.close()
    return previews_status()


def start_previews(kind=None, name=None):
    if previews_status()["running"]:
        return dict(previews_status(), error="Pictures are already being drawn; try again when that's done.")
    extra = redraw_args(kind, name) if kind or name else []
    os.makedirs(AP.OUT, exist_ok=True)
    f = open(PREVIEW_LOG, "w", encoding="utf8")
    _job["proc"] = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "tools", "asset_previews.py")] + extra,
                                    cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    f.close()
    return previews_status()


def clear_previews():
    """Assets > Delete pictures: every drawn picture (asset_previews.clear_pictures), never while some are drawn."""
    if previews_status()["running"]:
        return dict(error="Pictures are being drawn; try again when that's done.")
    n, freed = AP.clear_pictures()
    return dict(deleted=n, freed=freed)


# ---------------------------------------------------------------- new character (Assets > Characters > New character)
# Runs new_character.py with only checked arguments (a list, no shell), then draws that one character's pictures
# with the Redraw job above, so the page shows progress the same way.
CHAR_NAME = re.compile(r"^[a-z][a-z0-9_]{0,23}$")
CATALOG_ID = re.compile(r"^\d{1,20}$")
ROBLOX_USER = re.compile(r"^[A-Za-z0-9_]{3,20}$")
CHAR_HEIGHT = (0.9, 1.3)
_char_lock = threading.Lock()


def cast_names():
    """Characters new_character.py can start from or borrow from: a spec in avatars_classic/ (picks.json is not one)."""
    d = os.path.join(ROOT, "avatars_classic")
    return sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json") and f != "picks.json")


def character_taken(name):
    return (os.path.exists(os.path.join(ROOT, "avatars_classic", name + ".json"))
            or os.path.exists(os.path.join(ROOT, "assets", "avatars_classic", name)))


def character_form():
    """What the form needs: the cast to pick from, the skin names, the height range, and whether catalog ids work."""
    import new_character as NC
    heights, variants = {}, {}
    for n in cast_names():                           # the slider starts at the starting character's height
        try:
            spec = json.load(open(os.path.join(ROOT, "avatars_classic", n + ".json"), encoding="utf8"))
            heights[n] = float(spec.get("height") or 1.0)
            if spec.get("variant_of"):
                variants[n] = str(spec["variant_of"])
        except (OSError, ValueError, TypeError, AttributeError):
            heights[n] = 1.0
    return dict(cast=cast_names(), skins=NC.SKINS, height=list(CHAR_HEIGHT), heights=heights,
                variant_of=variants, roblox_key=bool(ST.key("ROBLOX_API_KEY")))


def variant_base(name):
    """The character a variant belongs to: a variant of a variant is a variant of its base (Assets groups by base)."""
    seen = set()
    while name not in seen:
        seen.add(name)
        try:
            up = json.load(open(os.path.join(ROOT, "avatars_classic", name + ".json"), encoding="utf8")).get("variant_of")
        except (OSError, ValueError, AttributeError):
            return name
        if not up:
            return name
        name = str(up)
    return name


def character_args(body):
    """new_character.py arguments from the form, every field checked; ValueError (plain words) if one is wrong."""
    import new_character as NC
    s = lambda k: str(body.get(k) or "").strip()
    name = s("name")
    if not CHAR_NAME.match(name):
        raise ValueError("The name must start with a small letter and use only small letters, numbers and _ "
                         "(up to 24), like coach_bob.")
    if character_taken(name):
        raise ValueError("There is already a character called %s. Pick another name." % name)
    has_key = bool(ST.key("ROBLOX_API_KEY"))
    need_key = "That needs a free ROBLOX_API_KEY in keys.env first (steps in CHARACTERS.md)."
    cast = set(cast_names())
    var = picked = s("variant_of")                   # another outfit/look of a character (new_character.py --variant-of)
    if var:
        if var not in cast:
            raise ValueError("There is no character called %s to make a variant of." % var)
        var = variant_base(var)                      # dad_rain's variant is dad's, but starts from dad_rain's look
    vargs = ["--variant-of", var] if var else []
    user = s("copy_user")
    if user:                                         # copying an account: new_character.py uses only the name with it
        if not (ROBLOX_USER.match(user) or CATALOG_ID.match(user)):
            raise ValueError("A Roblox username is 3 to 20 letters, numbers or _.")
        if not has_key:
            raise ValueError("Copying a Roblox user downloads their clothes. " + need_key)
        return [name, "--copy-user", user] + vargs

    def member(k, what):
        v = s(k)
        if v and v not in cast:
            raise ValueError("There is no character called %s to %s." % (v, what))
        return v
    args = [name, "--like", member("like", "start from") or picked or "ben"] + vargs
    role = " ".join("".join(c for c in s("role") if c.isprintable()).split())[:80]
    if role:
        args += ["--role", role]
    skin = s("skin")
    if skin:
        if skin.lower() not in NC.SKINS and not dashboard.HEX.match(skin):
            raise ValueError("The skin must be one of %s, or a colour like #E0AC86." % ", ".join(NC.SKINS))
        args += ["--skin", skin.lower() if skin.lower() in NC.SKINS else skin.upper()]
    if body.get("height") not in (None, ""):
        try:
            h = 0 if isinstance(body["height"], bool) else float(body["height"])
        except (TypeError, ValueError):
            h = 0
        if not CHAR_HEIGHT[0] <= h <= CHAR_HEIGHT[1]:
            raise ValueError("The height must be a number from %.1f to %.1f." % CHAR_HEIGHT)
        args += ["--height", "%.2f" % h]
    bald = bool(body.get("bald"))
    ids = []
    for part in ("shirt", "pants", "hair"):
        if bald and part == "hair":
            continue
        frm, raw = member(part + "_from", "take the %s from" % part), body.get(part) or ""
        got = [x.strip() for x in (raw if isinstance(raw, list) else str(raw).split(",")) if str(x).strip()]
        if frm and got:
            raise ValueError("For the %s, pick a cast member or a catalog id, not both." % part)
        if any(not CATALOG_ID.match(str(x)) for x in got):
            raise ValueError("A catalog id is only numbers: the number in the item's web address "
                             "(roblox.com/catalog/6456894334/...).")
        if len(got) > (5 if part == "hair" else 1):
            raise ValueError("Up to 5 hair ids." if part == "hair" else "Just one %s id." % part)
        if frm:
            args += ["--%s-from" % part, frm]
        for x in got:
            args += ["--" + part, str(x)]
        ids += got
    if ids and not has_key:
        raise ValueError("Catalog ids download clothes from Roblox. " + need_key)
    if bald:
        args.append("--bald")
    return args


def character_failure(out):
    """new_character.py's common failures in plain words (its own last lines go back too, for advanced users)."""
    t = out.lower()
    if "refused the api key" in t:
        return "Roblox refused the API key. Check it has the legacy-asset:manage permission and hasn't expired (CHARACTERS.md)."
    if "not bundled" in t or "roblox_api_key" in t:
        return "One of those Roblox items isn't bundled, and downloading it needs a ROBLOX_API_KEY in keys.env (CHARACTERS.md)."
    if "roblox install not found" in t or "needs roblox installed" in t:
        return "Making characters needs Roblox installed on this computer (free from roblox.com/download)."
    if "no roblox user" in t:
        return "There is no Roblox user with that name."
    if "could not send item" in t or "did not send item" in t or "no asset id" in t:
        return "Roblox couldn't send one of those catalog items. Check each id is the number in the item's web address."
    if any(w in t for w in ("urlopen error", "getaddrinfo", "timed out", "connection", "urlerror")):
        return "Couldn't reach Roblox. Check the internet connection and try again."
    return "The character couldn't be made."


def make_character(body):
    """POST /api/character: make it, then draw its pictures. {name, previews...} or {error, raw?}."""
    if previews_status()["running"]:
        return dict(error="Pictures are being drawn right now. Try again when that's done.")
    if not _char_lock.acquire(blocking=False):
        return dict(error="A character is already being made. Wait for it to finish.")
    try:
        args = character_args(body)
        name = args[0]
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        try:
            r = subprocess.run([sys.executable, "-u", os.path.join(ROOT, "new_character.py")] + args, cwd=ROOT, env=env,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
            out, ok = (r.stdout or "") + (r.stderr or ""), r.returncode == 0
        except subprocess.TimeoutExpired as e:
            so = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            out, ok = so + "\nStopped after 5 minutes.", False
        built = os.path.exists(os.path.join(ROOT, "assets", "avatars_classic", name, "avatar.json"))
        raw = "\n".join(out.strip().splitlines()[-12:])
        if not (ok and built):
            # the name was free before, so anything left with it is from this failed try
            spec = os.path.join(ROOT, "avatars_classic", name + ".json")
            if os.path.exists(spec):
                os.remove(spec)
            shutil.rmtree(os.path.join(ROOT, "assets", "avatars_classic", name), ignore_errors=True)
            return dict(error=character_failure(out) if out.strip() else "The character couldn't be made.", raw=raw)
        p = start_previews("characters", name)
        return dict(p, name=name, raw=raw)
    finally:
        _char_lock.release()


# ---------------------------------------------------------------- 3D sets (Assets > Sets > 3D, tools/set3d.js)
# bounce/tools/set_glb.py exports a set to bounce/out/previews/sets/<set>.glb + <set>_3d.json, on demand, one set at
# a time (a few seconds each); the page polls /api/set3d/<set> until it's ready.
_set3d = dict(name=None, errors={})
_set3d_lock = threading.Lock()


SET3D_RE = re.compile(r"^/api/set3d/([A-Za-z0-9_\-]+(?:@[a-z0-9_\-]+)?)$")


def set3d_key(key):
    """"maze_hall" or "maze_hall@overgrown-v2" (one of the looks its setlib json lists, #95) -> (set, slug, look);
    ValueError for an unknown set or look."""
    name, _, slug = key.partition("@")
    if name not in AP.set_names():
        raise ValueError("no such set")
    if slug in ("", "default"):
        return name, "", None
    for _lab, lk, s in AP.set_looks(name):
        if s == slug:
            return name, s, lk
    raise ValueError("no such look")


def set3d_status(key):
    """state: ready | stale (built, but a source changed since) | building | busy | failed | missing."""
    import set_glb
    name, slug, _lk = set3d_key(key)
    key = name + ("@" + slug if slug else "")
    glb, meta = set_glb.paths(AP.SETS_OUT, name, slug)
    with _set3d_lock:
        building, err = _set3d["name"] == key, _set3d["errors"].get(key)
    if building:
        return dict(state="building")
    if os.path.exists(glb) and os.path.exists(meta):
        try:
            m = json.load(open(meta, encoding="utf8"))
        except ValueError:
            m = None
        if m is not None:
            return dict(state="stale" if set_glb.stale(AP.SETS_OUT, name, slug) else "ready", url=url_for(glb),
                        meta=m, mb=round(os.path.getsize(glb) / 1e6, 1))
    return dict(state="failed", error=err) if err else dict(state="missing")


def start_set3d(key, force=False):
    import set_glb
    name, slug, lk = set3d_key(key)
    key = name + ("@" + slug if slug else "")
    s = set3d_status(key)
    if s["state"] == "building" or (s["state"] == "ready" and not force):
        return s
    with _set3d_lock:
        if _set3d["name"]:
            return dict(state="busy", other=_set3d["name"].replace("@", " in look "))
        _set3d["name"] = key
        _set3d["errors"].pop(key, None)

    def run():
        log = []
        try:
            bad = set_glb.export_sets(AP.SETS_OUT, [name], log=log.append, look=lk)
        except Exception as e:                  # Blender missing, a builder crash: report it, never kill the server
            bad, log = [name], log + [str(e)]
        with _set3d_lock:
            _set3d["name"] = None
            if bad:
                _set3d["errors"][key] = (" ".join(log[1:]) or "the export failed")[-600:]
    threading.Thread(target=run, daemon=True).start()
    return dict(state="building")


# ---------------------------------------------------------------- routes: assets

def get_set3d(h, key):                               # /api/set3d/<set> or /api/set3d/<set>@<look slug>
    refresh_catalogues()
    try:
        return h._json(set3d_status(key))
    except ValueError as e:
        return h._send(404, str(e))


def get_assets(h):
    return h._json(assets())


def get_spec(h):                                     # ?kind=creatures|props&spec=bunny:brown:lop (#95)
    q = parse_qs(urlparse(h.path).query)
    try:
        return h._json(spec_info(q.get("kind", [""])[0], q.get("spec", [""])[0]))
    except ValueError as e:
        return h._json(dict(error=str(e)))


def get_previews(h):
    return h._json(previews_status())


def get_character(h):                                # what the New character form can pick from
    return h._json(character_form())


def post_previews(h):                                # {} = draw what's missing; {kind} = that kind's missing ones;
    body = h._body()                                 # {kind, name} = redraw one asset
    if body is None:
        return
    try:
        return h._json(start_previews(body.get("kind"), body.get("name")))
    except ValueError as e:
        return h._json(dict(error=str(e)))


def post_orbit(h):                                   # {kind, spec}: the 8-view sheet (Assets > Try a spec, #95)
    body = h._body()
    if body is None:
        return
    try:
        return h._json(start_orbit(body.get("kind"), body.get("spec") or ""))
    except ValueError as e:
        return h._json(dict(error=str(e)))


def post_previews_clear(h):                          # delete every drawn picture (Assets > Delete pictures)
    return h._json(clear_previews())


def post_character(h):                               # make a character, then draw its pictures (like Redraw)
    body = h._body(8192)
    if body is None:
        return
    try:
        return h._json(make_character(body))
    except ValueError as e:
        return h._json(dict(error=str(e)))


def post_set3d(h, key):                              # {} = build if missing or out of date; {force: true} = rebuild
    body = h._body()
    if body is None:
        return
    refresh_catalogues()
    try:
        return h._json(start_set3d(key, bool(body.get("force"))))
    except ValueError as e:
        return h._send(404, str(e))


GET = [
    (SET3D_RE, get_set3d),
    ("/api/assets", get_assets),
    ("/api/spec", get_spec),
    ("/api/previews", get_previews),
    ("/api/character", get_character),
]
POST = [
    ("/api/previews", post_previews),
    ("/api/orbit", post_orbit),
    ("/api/previews/clear", post_previews_clear),
    ("/api/character", post_character),
    (SET3D_RE, post_set3d, "unquote"),               # (a look's "@" comes in as %40)
]
