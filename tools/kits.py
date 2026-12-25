"""Kits (the dashboard's Assets > Kits): the bundles of verbs, keys, creatures, props, sets and looks that came in
together (most from other people's forks), and whether any video has tried each one yet.

A kit counts as tried when a video uses any of its pieces; the page lists which pieces, so a kit tried only through
one of its sets (a winter set without the donkey) is easy to tell apart from one used in full.

Also here, because it reads the same plan.json files: what each video uses (verbs, keys, creatures, props, sets,
looks, sounds, face set) and which music it gets (audio_tools/mix.py's rules, worked out without mixing).

    python tools/kits.py        each kit: tried or not, and by which videos
"""
import glob
import json
import os
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIPS = os.path.join(ROOT, "bounce", "clips")
MUSIC_EXT = (".mp3", ".wav", ".m4a", ".ogg", ".flac")

# name, what it's for, and its pieces: verbs, beat keys, plan keys, creature styles (the part before ":"), props,
# sets, looks and sounds. Keep these in step with STORY_PIPELINE.md when a kit grows.
KITS = [
    dict(name="Fight", what="Kid-safe cartoon fighting: every strike lands on its word.",
         verbs=["punch", "guard", "dodge", "block", "stagger", "knockback", "double_take"], beat=["aura"]),
    dict(name="Hair", what="Single cartoon hairs that boing up, buzz cuts and bald heads.",
         verbs=["hair", "shave", "bald"], beat=["hair"], props=["clippers"]),
    dict(name="Fire", what="A flame in the hand or the whole body on fire, fire pits, rings and fireballs.",
         verbs=["fire"], props=["fire_pit", "fire_pit_big", "fire_ring", "fire_ring_near", "fire_ring_close",
                                "fire_ring_blue", "fireball", "fireball_blue", "flame"]),
    dict(name="Promise lights", what="A glowing ball over the head that can go dark or burst into gold stars.",
         verbs=["orb"], props=["sky_lights", "promise_poster"], looks=["gold"]),
    dict(name="Money", what="Coins, cash, vaults and the sound of coins.",
         props=["coin", "coin_pile", "coin_cart", "cash", "money_pile", "gold_heap", "vault_door", "vault_lever",
                "ledger", "ledger_open"], sounds=["coins", "coin"]),
    dict(name="Busy town", what="More extras everywhere, standing in little chatting groups.",
         plan=["life_min", "group_sizes"]),
    dict(name="Smooth timing", what="Roblox Studio timing instead of the snappy one, and bigger walks.",
         plan=["anim_style", "walk_style"]),
    dict(name="Fish", what="Fish town: talking fish, fishing rods, the riverbank and the river bed.",
         creatures=["fish"], props=["fishing_rod", "fishing_rod_backwards", "fish", "fish_blue", "fish_pink"],
         sets=["river", "underwater"], looks=["underwater"]),
    dict(name="Living drawings", what="Drawings that come alive, the eraser, and a world made of paper.",
         creatures=["doodle_dog", "stickman", "dragon", "potato_cat"], verbs=["erase"],
         props=["sketchbook", "sketchpad", "dragon_drawing", "cat_drawing", "pencil", "pencil_stub", "eraser",
                "toon_school", "giant_pencil", "giant_eraser"], sets=["school_yard", "paper_world", "void_black"]),
    dict(name="Winter", what="The donkey, skating, scarves and boots, the frozen lake and the snowy village.",
         creatures=["donkey"], verbs=["skate", "laugh"], beat=["outfit"], plan=["outfit"],
         props=["boot", "boot_skate", "skate_blade", "ice_crack"],
         sets=["frozen_lake", "lake_shore", "snow_village", "cabin"], looks=["winter", "winter_dusk", "cabin"]),
]
PIECES = ("verbs", "beat", "plan", "creatures", "props", "sets", "looks", "sounds")


def _load(p):
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def plan_files():
    return sorted(glob.glob(os.path.join(CLIPS, "*", "plan.json")))


def features(plan, clip=None):
    """What one plan.json uses: {"verbs": set, "beat": set (beat keys), "plan": set (top-level keys), "creatures",
    "props", "sets", "looks", "sounds"}; sounds also come from the clip's sfx.json."""
    f = {k: set() for k in PIECES}
    f["plan"] |= set(plan)
    for b in plan.get("beats", []) or []:
        if not isinstance(b, dict):
            continue
        f["beat"] |= set(b)
        if b.get("set"):
            f["sets"].add(b["set"])
        if isinstance(b.get("look"), str):
            f["looks"].add(b["look"])
        for d in b.get("do", []) or []:
            if isinstance(d, dict):
                f["verbs"].add(d.get("do"))
                for k in ("item", "prop"):
                    if isinstance(d.get(k), str):
                        f["props"].add(d[k].split(":")[0])
                if d.get("do") == "sfx" and isinstance(d.get("name"), str):
                    f["sounds"].add(d["name"])
        for p in b.get("props", []) or []:
            if isinstance(p, dict) and isinstance(p.get("prop"), str):
                f["props"].add(p["prop"].split(":")[0])
        for tk in b.get("turkeys", []) or []:
            if isinstance(tk, dict):
                f["creatures"].add(str(tk.get("style") or "turkey").split(":")[0])
        for s in b.get("sfx", []) or []:
            if isinstance(s, list) and s and isinstance(s[0], str):
                f["sounds"].add(s[0])
    if clip:
        for ev in _load(os.path.join(clip, "sfx.json")) or []:
            if isinstance(ev, list) and len(ev) > 1 and isinstance(ev[1], str):
                f["sounds"].add(ev[1])
    return f


def videos():
    """[(video name, its folder, plan dict)] for every bounce/clips/<name>/plan.json that reads."""
    out = []
    for p in plan_files():
        plan = _load(p)
        if isinstance(plan, dict):
            out.append((os.path.basename(os.path.dirname(p)), os.path.dirname(p), plan))
    return out


def kits(vids=None):
    """Each kit with what tried it: [dict(name, what, pieces={kind: [names]}, videos=[...], used={video: [pieces]})]."""
    vids = videos() if vids is None else vids
    feats = [(n, features(plan, d)) for n, d, plan in vids]
    out = []
    for k in KITS:
        used = {}
        for n, f in feats:
            hit = sorted({x for kind in PIECES for x in k.get(kind, []) if x in f[kind]})
            if hit:
                used[n] = hit
        out.append(dict(name=k["name"], what=k["what"], pieces={kind: k[kind] for kind in PIECES if k.get(kind)},
                        videos=sorted(used), used=used))
    return out


def library_tracks():
    d = os.path.join(ROOT, "assets", "music")
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(MUSIC_EXT)) if os.path.isdir(d) else []


def music_of(name, clip, plan, default="library"):
    """(mode, track path or None) the way audio_tools/mix.py picks it: the clip's own audio/music.* first, then plan
    "music", then settings (default); "library" = a track from assets/music chosen by the clip's name."""
    own = sorted(glob.glob(os.path.join(clip, "audio", "music.*")))
    if own:
        return "own", own[0]
    want = str(plan.get("music") or default or "library").strip()
    low = want.lower()
    if low in ("bed", "off", "none", "musicbox", "upbeat"):
        return ("off" if low == "none" else low), None
    if low != "library":
        p = want if os.path.isabs(want) else os.path.join(ROOT, want)
        if os.path.exists(p):
            return "track", p
    shared = library_tracks()
    if shared:
        return "library", shared[zlib.crc32(name.encode("utf8")) % len(shared)]
    return "bed", None


if __name__ == "__main__":
    for k in kits():
        print("%-16s %s" % (k["name"], ("tried in " + ", ".join(k["videos"])) if k["videos"] else "not tried yet"))
    sys.exit(0)
