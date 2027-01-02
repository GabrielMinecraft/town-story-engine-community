"""Shared settings: settings.json (your choices), keys.env (your private keys), and where Blender is.

settings.json and keys.env live next to this file. Both are optional: anything missing uses the defaults below.
keys.env is never uploaded anywhere by these tools and is listed in .gitignore.

    python settings.py level              show the user's experience level (beginner | advanced)
    python settings.py level advanced     change it (only that key is touched; the rest of settings.json is kept)
    python settings.py labs               the experimental features (Labs, #107): which are on, and why
    python settings.py labs on sparks     turn one on (or off); saved in settings.json "labs"

"level" sets how the assistant talks and works (CLAUDE.md "Who you are talking to"): beginner = plain words, no
jargon, the assistant does everything; advanced = short and technical, real commands/paths/errors shown, more
choices offered.
"""
import glob
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(ROOT, "settings.json")
KEYS = os.path.join(ROOT, "keys.env")

DEFAULTS = {
    # stability / style: ElevenLabs only, 0..1 (ypv6wbr4mt-a11y's fork); lower stability = livelier, style = more acted
    "voice": {"provider": "edge", "speed": 1.1, "pitch": 1.0, "clear": False,
              "edge_voice": "en-US-AndrewNeural", "kokoro_voice": "am_puck", "elevenlabs_voice": "TX3LPaxmHKxFdv7VOQHJ",
              "stability": 0.45, "style": 0.0},
    "blender": "",
    "render_jobs": 3,
    "level": "beginner",
    "theme": "auto",
    # Optional personal-file snapshot before an engine update. ZIP rollback copies are always made separately.
    "update_backup": True,
    # Golden Lantern: gamify = the dashboard's game layer (This week card, year banner, Studio trophies,
    # lanterns, plaque, celebrations); off hides it but progress is still counted. unlock_sound = a chime with a
    # new unlock, off by default and separate from the Studio's own Sound button.
    "gamify": True,
    "unlock_sound": False,
    # at the start of an assistant session, mention channel numbers that are due (once a day; the hook in
    # .claude/settings.json runs make_video.py progress --remind --for-assistant)
    "numbers_reminder": True,
    # where you post: youtube and/or tiktok, the main one first (records and hook averages use it). The Channel
    # page and Home's "Enter numbers" card ask for each one's numbers (tools/channel.py platforms()).
    "platforms": ["youtube"],
    # the final loudness pass (audio_tools/mix.py): standard (compressed, even) or dynamic (keeps whisper / shout
    # contrast); a video's plan.json "loudness" wins
    "loudness": "standard",
    # what the Upload panel suggests for a video with no saved text yet (tools/upload.py load()): title_pattern
    # ("{title} #shorts"; only {title}), a footer under the description, default YouTube tags (comma-separated, added
    # before the keywords from the hook), the hashtags at the end of the YouTube description (empty = the built-in
    # #inthistown #storytime ... set) and TikTok hashtags (space-separated, each starting with #)
    "upload": {"title_pattern": "", "footer": "", "tags": "", "hashtags": "", "tiktok_hashtags": ""},
    # your own characters added to the background crowd (bounce/moves/crowd.py EXTRAS), by avatars_classic name;
    # kept here so private characters never have to be committed to the shared list
    "crowd_extras": [],
}
LEVELS = ("beginner", "intermediate", "advanced")
# The stops a video makes at each level (#41): the one table the skills, the agents and the dashboard read, so they
# never disagree. Each stop is one of tools/review.py STAGES with a "when":
#   always   its own stop on every video
#   new      only when something new was built for it (new characters for the cast, new sets); else the assistant
#            records it as skipped (make_video.py review <name> --skip cast --why "nothing new")
#   sample   the voice as a 10-second sample to listen to, before anything is drawn (the assistant can't hear it, and
#            a bad voice found only in the final means drawing it all again)
#   passed   only when the reviewer doesn't pass it (90+): a pass is recorded as skipped, with the reviewer's score
# and "with": shown and approved together with another stop (one OK for both). The quality checks underneath
# (scriptcheck, the reviewer's 90+ gate, check to 0 problems, verify) are the same at every level: a level only
# chooses which decisions are the user's. The advanced quick path ("just make it") skips stops on request, the same way.
STOPS = {
    "beginner": [dict(stage="preprod", when="always", label="The script"),
                 dict(stage="voice", when="sample", label="A 10-second voice sample"),
                 dict(stage="cast", when="new", label="Cast and sets"),
                 dict(stage="sets", when="new", label="Sets", **{"with": "cast"}),
                 dict(stage="storyboard", when="passed", label="Storyboard"),
                 dict(stage="final", when="always", label="Final video")],
    "intermediate": [dict(stage="preprod", when="always", label="The script"),
                     dict(stage="voice", when="always", label="Voice"),
                     dict(stage="cast", when="new", label="Cast"),
                     dict(stage="sets", when="new", label="Sets"),
                     dict(stage="storyboard", when="always", label="Storyboard"),
                     dict(stage="final", when="always", label="Final video")],
    "advanced": [dict(stage="preprod", when="always", label="Pre-production"),
                 dict(stage="voice", when="always", label="Voice"),
                 dict(stage="cast", when="always", label="Cast"),
                 dict(stage="sets", when="always", label="Sets"),
                 dict(stage="storyboard", when="always", label="Storyboard"),
                 dict(stage="final", when="always", label="Final video")],
}
WHEN_WORDS = {"always": "every video", "new": "only when something new was built",
              "sample": "a 10-second sample, before anything is drawn",
              "passed": "only when the reviewer doesn't pass it (90+)"}
# a video started before levels chose the stops has every stop, as it always did
OLD_VIDEO_LEVEL = "advanced"
# what each level changes, in one line (Settings > How you work, and `settings.py stops`)
LEVEL_WORDS = {
    "beginner": "Plain words and defaults; the fewest stops (the script, a voice sample, the final), the reviewer "
                "checks the rest for you.",
    "intermediate": "Plain words, but you see the choices (voice, length, who plays whom); the main creative stops.",
    "advanced": "Short and technical: commands, files and plan.json; every stop and the full pre-production package "
                "(or the quick path on request).",
}
# the dashboard's looks (tools/themes.css has one block per theme; the Settings page picks one). "auto" isn't a
# block of its own: the page wears clean_light or studio_dark, following the computer's light/dark setting (AUTO)
THEMES = ("studio_dark", "block_party", "clean_light", "auto", "high_contrast", "high_contrast_light",
          "storyboard_paper", "golden_lantern", "neon_circuit", "silver_screen", "copper_wire")   # the last four are earned
                                                                              # (progress.py THEME_UNLOCKS)
AUTO = {"light": "clean_light", "dark": "studio_dark"}


def theme():
    t = load().get("theme", "auto")
    return t if t in THEMES else "auto"


def flag(name):
    """A true/false setting such as "gamify" or "unlock_sound" (true, "on", "yes", "1" count as on)."""
    v = load().get(name, DEFAULTS.get(name, False))
    return v if isinstance(v, bool) else str(v).strip().lower() in ("1", "true", "on", "yes")


def update_backup_enabled(cfg=None):
    """Only an explicit JSON false opts out of personal backups; missing or invalid values stay safe."""
    return (load() if cfg is None else cfg).get("update_backup", True) is not False


# Labs (#107): new features that can be turned on or off (Settings > Labs, or `python settings.py labs`), so one can be
# tried before it has proven itself on a real video. Saved in settings.json "labs": {key: true/false}; a feature with
# no saved choice uses its "default". A feature that's off hides its buttons and sections on the dashboard and its
# commands say so (off_text), but nothing it saved is ever deleted or changed. PROMOTING one is taking its row out of
# this list: lab() then says on for good, its 🧪 badge and its switch go, and a leftover "labs" entry is ignored.
#   name, what   the Settings row: its name and one line on what it does
#   default      on or off with no saved choice: off until the feature has been tried on a real video
#   seen         (optional) a function: True when this computer already has the feature's data. Then the default is
#                on, so an upgrade never hides what someone was already using (nothing is written: it's read each
#                time, until they choose)
#   kept         what's kept or still works while it's off (off_text says it)
LABS = {
    "story_rubrics": dict(name="Story and pitch rubrics v2",
                          what="Try the new hook-first script scorecard and story-focused idea pitch card for new or unscored cards.",
                          default=False, kept="Previously scored cards keep their rubric and answers; the score display fix always works."),
    "sparks": dict(name="Sparks and links",
                   what="The Ideas page's Sparks box for half-thoughts (pin, sort, merge, fold, pictures) and the "
                        "links between ideas (grew out of, riffs on, same rule family...).",
                   default=False, seen="_sparks_seen", kept="Your sparks, links and pictures are all kept."),
    "angles_apply": dict(name="angles --apply",
                         what="make_video.py angles <name> --apply: writes the turned camera angles into plan.json "
                              "(without --apply it only shows them, and that always works).",
                         default=False, kept="Without --apply it still shows what it would turn."),
    "nudge_apply": dict(name="nudge --apply",
                        what="make_video.py nudge <name> --apply: writes the people it steps off a camera's line into "
                             "plan.json (without --apply it only shows them, and that always works).",
                        default=False, kept="Without --apply it still shows who it would move."),
}
LABS_FORCE = {}          # {key: bool} set by the self-checks (tools/ideas.py --check): wins over everything


def _sparks_seen():
    """Sparks and links already in use here: a spark in my-notes/sparks.json, or an idea with a spark or a link in
    ideas.json. Read cheaply (only re-read when a file changes)."""
    out = False
    for name, test in (("sparks.json", lambda d: isinstance(d, list) and len(d) > 0),
                       ("ideas.json", lambda d: isinstance(d, list) and any(
                           isinstance(i, dict) and (i.get("links") or i.get("no_links") or i.get("sparks")
                                                    or i.get("spark") is not None) for i in d))):
        p = os.path.join(NOTES, name)
        try:
            st = os.stat(p)
        except OSError:
            continue
        k = (p, st.st_mtime_ns, st.st_size)
        if k not in _SEEN:
            try:
                with open(p, encoding="utf8") as f:
                    _SEEN[k] = bool(test(json.load(f)))
            except (OSError, ValueError):
                _SEEN[k] = False
        out = out or _SEEN[k]
    return out


_SEEN = {}


def lab_state(name, cfg=None):
    """(on, why) for one feature: why is "saved" (your choice), "default", "in use" (the default turned on because its
    data is already here) or "promoted" (not in LABS any more: always on)."""
    if name in LABS_FORCE:
        return bool(LABS_FORCE[name]), "saved"
    if name not in LABS:
        return True, "promoted"
    saved = (cfg if cfg is not None else load()).get("labs")
    v = saved.get(name) if isinstance(saved, dict) else None
    if isinstance(v, bool):
        return v, "saved"
    seen = LABS[name].get("seen")
    if not LABS[name]["default"] and seen and globals()[seen]():
        return True, "in use"
    return bool(LABS[name]["default"]), "default"


def lab(name):
    """Is this Labs feature on? (Always True once it's promoted out of LABS.)"""
    return lab_state(name)[0]


def labs(cfg=None):
    """Every Labs feature for Settings: [dict(key, name, what, on, why, default)], in LABS order."""
    cfg = cfg if cfg is not None else load()
    out = []
    for k, d in LABS.items():
        on, why = lab_state(k, cfg)
        out.append(dict(key=k, name=d["name"], what=d["what"], on=on, why=why, default=bool(d["default"])))
    return out


def off_text(name):
    """What a command says when its Labs feature is off: what's off and how to turn it on."""
    d = LABS.get(name, dict(name=name))
    return ("%s: turned off (an experimental feature, in Labs). %s Turn it on in the dashboard's Settings > Labs, "
            "or: python settings.py labs on %s" % (d["name"], d.get("kept") or "Nothing it saved is gone.", name))


def set_lab(name, on):
    """Save one Labs choice (only the "labs" key's entry for it changes)."""
    if name not in LABS:
        raise ValueError("no Labs feature called %r (%s)" % (name, ", ".join(LABS) or "none"))
    update({"labs": {name: bool(on)}})


def load():
    cfg = json.loads(json.dumps(DEFAULTS))
    if os.path.exists(SETTINGS):
        mine = json.load(open(SETTINGS, encoding="utf8"))
        for k, v in mine.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return cfg


def set_value(name, value):
    """Change one top-level key in settings.json, keeping everything else as it is."""
    mine = json.load(open(SETTINGS, encoding="utf8")) if os.path.exists(SETTINGS) else {}
    mine[name] = value
    tmp = SETTINGS + ".tmp"
    json.dump(mine, open(tmp, "w", encoding="utf8"), indent=2)
    os.replace(tmp, SETTINGS)


def update(changes):
    """Write only the given keys into settings.json (a dict value such as "voice" is merged one level deep), keeping
    every other key exactly as it is. Used by the dashboard's Settings page."""
    mine = json.load(open(SETTINGS, encoding="utf8")) if os.path.exists(SETTINGS) else {}
    for k, v in changes.items():
        if isinstance(v, dict):
            cur = mine.get(k) if isinstance(mine.get(k), dict) else {}
            cur.update(v)
            mine[k] = cur
        else:
            mine[k] = v
    tmp = SETTINGS + ".tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(mine, f, indent=2)
    os.replace(tmp, SETTINGS)


def level():
    lv = load().get("level", "beginner")
    return lv if lv in LEVELS else "beginner"


def stops(lv=None):
    """The stops at a level (default: the user's), in order: [dict(stage, when, label[, with])]."""
    return [dict(s) for s in STOPS[lv if lv in LEVELS else level()]]


def level_up():
    """#41: once a beginner has done every Getting started step, the assistant offers intermediate, once. Returns the
    line to say, or None (not a beginner, steps not all done yet, or already offered: settings.json
    "level_up_offered"). Never switches the level itself."""
    if level() != "beginner" or load().get("level_up_offered"):
        return None
    try:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import progress
        st = progress.compute(ROOT)["start"]
    except Exception:                            # no progress to read yet: nothing to offer
        return None
    if not st["steps"] or st["done"] < len(st["steps"]):
        return None
    return ("Getting started is all done. Offer the user the intermediate level once, in plain words: the same plain "
            "talk, but they see the choices (voice, length, who plays whom) and OK the voice and the storyboard "
            "themselves. Switch only if they say yes (python settings.py level intermediate), then run "
            "python settings.py level-up --offered either way.")


def stops_text(lv=None):
    lv = lv if lv in LEVELS else level()
    out = ["level: %s - %s" % (lv, LEVEL_WORDS[lv])]
    for s in STOPS[lv]:
        out.append("  %-10s %s%s" % (s["stage"], WHEN_WORDS[s["when"]],
                                     "; with %s (one OK for both)" % s["with"] if s.get("with") else ""))
    return "\n".join(out)


def key(name):
    """A key from the environment or from keys.env (lines like NAME=value). Never printed."""
    if os.environ.get(name):
        return os.environ[name].strip()
    if os.path.exists(KEYS):
        for line in open(KEYS, encoding="utf8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if k.strip() == name and v.strip().strip('"'):
                    return v.strip().strip('"')
    return None


NOTES = os.path.join(ROOT, "my-notes")
NOTE_TEMPLATES = os.path.join(NOTES, "templates")


def seed_notes():
    """Copy each blank starter in my-notes/templates/ into my-notes/ if it isn't there yet (the ledger, channel
    numbers, reviewer notes...). Those copies are the user's own and gitignored; an existing file is never touched.
    Returns the names it copied. Never raises: a missing or read-only folder just means nothing is copied."""
    made = []
    try:
        for name in sorted(os.listdir(NOTE_TEMPLATES)):
            src, dst = os.path.join(NOTE_TEMPLATES, name), os.path.join(NOTES, name)
            if name != "README.md" and os.path.isfile(src) and not os.path.exists(dst):
                shutil.copyfile(src, dst)
                made.append(name)
    except OSError:
        pass
    return made


def blender_exe(required=True):
    """Find Blender: settings.json "blender", the BLENDER env var, PATH, then the usual install folders."""
    cands = [load().get("blender") or "", os.environ.get("BLENDER", ""), shutil.which("blender") or ""]
    if sys.platform == "win32":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA", "")):
            cands += sorted(glob.glob(os.path.join(base, "Blender Foundation", "Blender*", "blender.exe")),
                            key=_ver, reverse=True)
        cands += sorted(glob.glob(os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "WindowsApps",
                                               "BlenderFoundation.Blender*", "Blender", "blender.exe")), reverse=True)
        cands += sorted(glob.glob(r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"))
    elif sys.platform == "darwin":
        cands += ["/Applications/Blender.app/Contents/MacOS/Blender",
                  os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")]
    else:
        cands += ["/usr/bin/blender", "/snap/bin/blender"]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    if required:
        sys.exit("Blender was not found. Install it free from https://www.blender.org/download/ "
                 "(or run: python setup_check.py) and try again.")
    return None


def _ver(path):
    import re
    m = re.search(r"Blender\s*([\d.]+)", path)
    return tuple(int(x) for x in m.group(1).split(".") if x) if m else (0,)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["level"] and len(args) == 1:
        print(level())
    elif args[:1] == ["level"] and len(args) == 2 and args[1] in LEVELS:
        set_value("level", args[1])
        print("level:", args[1])
    elif args[:1] == ["stops"] and len(args) <= 2 and (len(args) == 1 or args[1] in LEVELS):
        print(stops_text(args[1] if len(args) == 2 else None))
    elif args == ["level-up"]:                   # prints nothing unless intermediate is due to be offered
        t = level_up()
        if t:
            print(t)
    elif args == ["level-up", "--offered"]:
        set_value("level_up_offered", True)
        print("intermediate offered: not asked again")
    elif args == ["labs"]:                       # Labs (#107): every experimental feature, on or off, and why
        WHY = {"saved": "", "default": " (the default)", "in use": " (the default: you already have its data)"}
        for x in labs():
            print("  %-13s %-3s  %s%s\n                     %s" % (x["key"], "on" if x["on"] else "off", x["name"],
                                                                 WHY.get(x["why"], ""), x["what"]))
        if not LABS:
            print("no experimental features right now")
    elif len(args) == 3 and args[0] == "labs" and args[1] in ("on", "off"):
        try:
            set_lab(args[2], args[1] == "on")
        except ValueError as e:
            sys.exit(str(e))
        print("%s: %s" % (LABS[args[2]]["name"], args[1]))
    else:
        sys.exit("usage: python settings.py level [%s]\n       python settings.py stops [level]\n"
                 "       python settings.py level-up [--offered]\n       python settings.py labs [on|off <feature>]"
                 % "|".join(LEVELS))
