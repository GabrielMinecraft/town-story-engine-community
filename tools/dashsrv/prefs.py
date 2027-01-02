"""Settings and a video's own settings: the Settings page (voice, captions and their preview picture, the crowd, theme
locks, music, the look), Video settings (#34) and the music each part of a video plays (#99), the script editor, the
caption word times (#28), the script lab (#32), and their routes."""
import glob
import io
import json
import os
import re
import shutil
import sys
from urllib.parse import parse_qs, urlparse

from dashsrv.common import NAME_RE, ROOT, find, plan_doc, read_text, url_for, video_dir, video_names
from dashsrv import render, stage, tools_runs
import asset_previews as AP
import upload as UP
import scriptcheck as SCK
import scorecard as SC
import captime as CT
import channel as CH
import settings as ST


# ---------------------------------------------------------------- settings page (settings.json; never keys.env)

VOICE_FIELDS = ("provider", "speed", "pitch", "edge_voice", "kokoro_voice", "elevenlabs_voice", "stability", "style")
KEY_NAMES = (("ELEVENLABS_API_KEY", "ElevenLabs (the best voices)"), ("ROBLOX_API_KEY", "Roblox (catalog clothes and items)"))


def _make_voice():
    sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
    import make_voice
    return make_voice


CAPTION_MODES = ("word", "group", "caps_top", "lower_mid")        # settings / plan "captions" (story_render.py)
# settings "gpu_backend": what Blender's --gpu-backend accepts ("" = Blender's own choice; metal is macOS only)
GPU_BACKENDS = ("", "opengl", "vulkan") + (("metal",) if sys.platform == "darwin" else ())
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def getting_started():
    """Home's "Getting started" card: settings.json "getting_started" if set, else on except at advanced."""
    v = ST.load().get("getting_started")
    return v if isinstance(v, bool) else ST.level() != "advanced"      # beginner and intermediate (#41)


CROWD_PY = os.path.join(ROOT, "bounce", "moves", "crowd.py")


def crowd_shared():
    """crowd.py SHARED, read from the source (importing crowd pulls in the whole moves kit)."""
    import ast
    for node in ast.parse(open(CROWD_PY, encoding="utf8").read()).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "SHARED" for t in node.targets):
            return list(ast.literal_eval(node.value))
    return []


def is_character(name):
    """Same rule as crowd.is_character: both of a character's files exist (so a stray json like picks.json isn't one)."""
    return (bool(NAME_RE.match(name or "")) and os.path.exists(os.path.join(ROOT, "avatars_classic", name + ".json"))
            and os.path.exists(os.path.join(ROOT, "assets", "avatars_classic", name, "avatar.json")))


def crowd_payload(cfg):
    """Settings > Crowd: every character, whether it's in the shared crowd, and your own "crowd_extras" (only real
    characters outside the shared list, as crowd.py uses them)."""
    shared = crowd_shared()
    names = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "avatars_classic", "*.json")))
    chars = []
    for n in names:
        if is_character(n):
            p = AP.character_picture(n)
            chars.append(dict(name=n, shared=n in shared, pic=url_for(p) if p else ""))
    mine = cfg.get("crowd_extras") if isinstance(cfg.get("crowd_extras"), list) else []
    ok = {c["name"] for c in chars if not c["shared"]}
    return chars, ",".join(sorted({n for n in mine if n in ok}))


def theme_locks():
    """{theme: what's still needed} for the earned themes not earned yet (progress.py THEME_UNLOCKS). Empty with the
    Golden Lantern switch off: then every theme is open. The theme you're wearing stays yours even if it locks again
    (a ledger row edited back, say)."""
    if not ST.flag("gamify"):
        return {}
    try:
        import progress as PG
        themes = PG.compute()["themes"]
    except Exception:                            # noqa: BLE001  (a broken notes file mustn't lock the Settings page)
        return {}
    return {k: v["left"] for k, v in themes.items() if not v["earned"]}


def settings_payload():
    cfg, mv = ST.load(), _make_voice()
    crowd_chars, crowd_mine = crowd_payload(cfg)
    voice = cfg.get("voice") or {}
    vals = {k: voice.get(k) for k in VOICE_FIELDS}
    vals.update(blender=cfg.get("blender") or "", render_jobs=cfg.get("render_jobs", 3), level=ST.level(),
                theme=ST.theme(), music=str(cfg.get("music") or "library"), clear=bool(voice.get("clear")),
                captions=str(cfg.get("captions") or "word"), caption_color=str(cfg.get("caption_color") or ""),
                watermark=str(cfg.get("watermark") or ""), music_db=str(cfg.get("music_db", 21)),
                gpu_backend=str(cfg.get("gpu_backend") or ""),
                gamify=ST.flag("gamify"), unlock_sound=ST.flag("unlock_sound"), getting_started=getting_started(),
                numbers_reminder=ST.flag("numbers_reminder"), update_backup=ST.update_backup_enabled(cfg),
                platforms=",".join(CH.platforms(cfg)),
                loudness=str(cfg.get("loudness") or "standard"), crowd_extras=crowd_mine,
                upload=dict(UP.clean_defaults({}), **(cfg.get("upload") if isinstance(cfg.get("upload"), dict) else {})))
    return dict(values=vals, providers=list(mv.PROVIDERS), levels=list(ST.LEVELS), themes=list(ST.THEMES),
                theme_locks=theme_locks(), labs=ST.labs(cfg),
                caption_modes=list(CAPTION_MODES), gpu_backends=list(GPU_BACKENDS),
                music_tracks=music_tracks(), crowd=crowd_chars,
                cpus=os.cpu_count() or 4,
                voices={p: [v.split(" ", 1) if " " in v else [v, ""] for v in lst if not v.startswith("...")]
                        for p, lst in mv.SOME_VOICES.items()},
                kokoro_ready=mv.kokoro_ready(), blender_found=ST.blender_exe(required=False) or "",
                keys=[dict(name=n, label=lbl, set=bool(ST.key(n))) for n, lbl in KEY_NAMES])


VOICE_ID = re.compile(r"^[A-Za-z0-9_\-]{1,80}$")
MUSIC_MODES = ("library", "bed", "upbeat", "musicbox", "off")       # settings.json "music" (audio_tools/mix.py), else a track path
MUSIC_EXT = (".mp3", ".wav", ".m4a", ".ogg", ".flac")


def music_tracks():
    d = os.path.join(ROOT, "assets", "music")
    return sorted("assets/music/" + f for f in os.listdir(d) if f.lower().endswith(MUSIC_EXT)) if os.path.isdir(d) else []


PREVIEW_SETS = ("school_front", "park", "town_square", "bakery_street", "baseplate")    # the first with a picture


def caption_preview(mode, color="", mark=""):
    """A 540x960 JPEG of one frame with the captions drawn by the real code (bounce/tools/post.py), over a set's
    preview picture: what Settings > Captions shows for each style."""
    from PIL import Image
    sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))
    import post
    W, H = 540, 960
    bg = next((p for p in (os.path.join(AP.SETS_OUT, s + "_front.jpg") for s in PREVIEW_SETS) if os.path.exists(p)),
              None)
    if bg:
        im = Image.open(bg).convert("RGB")
        k = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * k), round(im.height * k)))
        x, y = (im.width - W) // 2, (im.height - H) // 2
        img = im.crop((x, y, x + W, y + H)).convert("RGBA")
    else:                                        # no set pictures yet: a plain sky over grass
        img = Image.new("RGBA", (W, H), (120, 180, 230, 255))
        img.paste((96, 170, 84, 255), (0, int(H * 0.62), W, H))
    if mark:
        post._draw_watermark(img, mark)
    if mode == "group":
        live = [[0.0, 3.0, "nobody saw it", "group", [("nobody", 0.0, None), ("saw", 0.4, None), ("it", 0.9, None)]]]
        t = 0.6                                  # "saw" is the word being said
    else:
        style = {"caps_top": "word_top", "lower_mid": "word_low"}.get(mode, "word")
        live = [[0.0, 3.0, "NOBODY" if mode == "caps_top" else "nobody", style]]
        t = 1.0                                  # after the pop-in
    post._draw_caps(img, live, t, 30, post._hex(color))
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=88)
    return buf.getvalue()


LOOK_KEYS = ("captions", "caption_color", "watermark", "music", "music_db", "loudness")


def clean_look(body):
    """The look and sound fields both Settings (settings.json, every video) and a video's Video settings (its
    plan.json) can set, checked the same way: {key: clean value} for the ones in body."""
    top = {}
    if "music" in body:
        m = str(body["music"]).strip()
        if m not in MUSIC_MODES:
            p = m if os.path.isabs(m) else os.path.join(ROOT, m)
            if not (m.lower().endswith(MUSIC_EXT) and os.path.isfile(p)):
                raise ValueError("music must be library, bed, upbeat, musicbox, off or a music file that exists")
        top["music"] = m
    if "loudness" in body:                      # the final loudness pass (audio_tools/mix.py)
        if body["loudness"] not in ("standard", "dynamic"):
            raise ValueError("loudness must be standard or dynamic")
        top["loudness"] = body["loudness"]
    if "captions" in body:
        if body["captions"] not in CAPTION_MODES:
            raise ValueError("captions must be word, group, caps_top or lower_mid")
        top["captions"] = body["captions"]
    if "caption_color" in body:                 # "" = white
        c = str(body["caption_color"]).strip()
        if c and not HEX.match(c):
            raise ValueError('the caption colour must look like "#FFE600"')
        top["caption_color"] = c.upper()
    if "watermark" in body:                     # "" = no watermark
        w = " ".join(str(body["watermark"]).split())
        if len(w) > 40:
            raise ValueError("the watermark can be 40 characters at most")
        top["watermark"] = w
    if "music_db" in body:                      # dB under the voice, or "off"
        m = str(body["music_db"]).strip().lower()
        if m != "off":
            try:
                n = int(float(m))
            except ValueError:
                raise ValueError('the music level is a number of dB, or "off"')
            if not 6 <= n <= 40:
                raise ValueError("the music level must be between 6 and 40 dB under the voice")
            m = n
        top["music_db"] = m
    return top


def save_settings(body):
    """Check every field the page sent, then write only those (settings.update keeps everything else)."""
    voice, top = {}, {}
    mv = _make_voice()
    if "provider" in body:
        if body["provider"] not in mv.PROVIDERS:
            raise ValueError("unknown voice provider")
        voice["provider"] = body["provider"]
    for k in ("speed", "pitch"):
        if k in body:
            try:
                x = round(float(body[k]), 3)
            except (TypeError, ValueError):
                raise ValueError("%s must be a number" % k)
            if not 0.5 <= x <= 2.0:
                raise ValueError("%s must be between 0.5 and 2" % k)
            voice[k] = x
    for k in ("stability", "style"):            # ElevenLabs only (ypv6wbr4mt-a11y's fork)
        if k in body:
            try:
                x = round(float(body[k]), 3)
            except (TypeError, ValueError):
                raise ValueError("%s must be a number" % k)
            if not 0.0 <= x <= 1.0:
                raise ValueError("%s must be between 0 and 1" % k)
            voice[k] = x
    for k in ("edge_voice", "kokoro_voice", "elevenlabs_voice"):
        if k in body:
            if not VOICE_ID.match(str(body[k])):
                raise ValueError("%s: a voice name is letters, numbers, - and _ only" % k.split("_")[0])
            voice[k] = str(body[k])
    if "render_jobs" in body:
        try:
            n = int(body["render_jobs"])
        except (TypeError, ValueError):
            raise ValueError("render jobs must be a whole number")
        if not 1 <= n <= 32:
            raise ValueError("render jobs must be between 1 and 32")
        top["render_jobs"] = n
    if "blender" in body:
        b = str(body["blender"]).strip().strip('"')
        if b and not os.path.isfile(b):
            raise ValueError("no Blender program at that path (leave it empty to find Blender automatically)")
        top["blender"] = b
    if "level" in body:
        if body["level"] not in ST.LEVELS:
            raise ValueError("unknown level")
        top["level"] = body["level"]
    top.update(clean_look(body))                # music, loudness, captions, caption colour, watermark, music level
    if "theme" in body:
        if body["theme"] not in ST.THEMES:
            raise ValueError("unknown theme")
        locked = theme_locks() if body["theme"] != ST.theme() else {}
        if body["theme"] in locked:
            raise ValueError("that theme isn't earned yet: " + locked[body["theme"]])
        top["theme"] = body["theme"]
    for k in ("gamify", "unlock_sound", "getting_started", "numbers_reminder", "update_backup"):
        if k in body:
            if not isinstance(body[k], bool):
                raise ValueError("%s must be true or false" % k)
            top[k] = body[k]
    if "labs" in body:                          # Labs (#107): {feature: true/false}, only features in settings.LABS
        lb = body["labs"]
        if not isinstance(lb, dict) or not lb:
            raise ValueError("labs must be {feature: true or false}")
        for k, v in lb.items():
            if k not in ST.LABS:
                raise ValueError("no Labs feature called %s" % k)
            if not isinstance(v, bool):
                raise ValueError("%s must be true or false" % k)
        top["labs"] = dict(lb)
    if "upload" in body:                        # the Upload panel's suggestions (tools/upload.py)
        top["upload"] = UP.clean_defaults(body["upload"])
    if "platforms" in body:                     # where you post: "youtube", "tiktok", "youtube,tiktok", ...
        p = [x.strip() for x in str(body["platforms"]).split(",") if x.strip()]
        if not p or any(x not in CH.PLATFORMS for x in p) or len(set(p)) != len(p):
            raise ValueError("platforms must be youtube, tiktok or both")
        top["platforms"] = p
    if "crowd_extras" in body:                  # your own characters in the background crowd (bounce/moves/crowd.py)
        c = body["crowd_extras"]
        c = c if isinstance(c, list) else [x for x in str(c).split(",")]
        c = sorted({str(x).strip() for x in c if str(x).strip()})
        shared = set(crowd_shared())
        bad = [n for n in c if n in shared or not is_character(n)]
        if bad:
            raise ValueError("not a character you can add to the crowd: " + ", ".join(bad[:5]))
        top["crowd_extras"] = c
    if "clear" in body:                         # voice "clear": the less-boom EQ (audio_tools/make_voice.py)
        voice["clear"] = bool(body["clear"]) and str(body["clear"]).lower() not in ("false", "0", "")
    if "gpu_backend" in body:
        g = str(body["gpu_backend"]).strip().lower()
        if g not in GPU_BACKENDS:
            raise ValueError("unknown GPU backend")
        top["gpu_backend"] = g
    if voice:
        top["voice"] = voice
    if top:
        ST.update(top)
    return settings_payload()


# ---------------------------------------------------------------- a video's own settings and script (#34)
# The video page's Video settings box writes the plan.json top-level fields the renderer reads before settings.json
# (bounce/tools/story_render.py, post.py, audio_tools/mix.py): the LOOK_KEYS (checked by clean_look, like Settings),
# "highlights" ({"gold": [...], "red": [...]}: those words in capitals) and "outfit" ({role: ["scarf:#c0392b",
# "boots"]}, worn the whole video; a beat's own "outfit" still adds to it). A field set to null goes back to the
# default. Saves go through _save_plan, so "Undo last save" (shared with the stage editor) can take one back.
OUTFIT_KINDS = ("scarf", "hat", "boots", "skates")       # bounce/render/proplib.py outfit_parts; scarf / hat take a colour
HL_WORD = re.compile(r"^[\w'\-]{1,30}$")


def _look_defaults():
    cfg = ST.load()
    return dict(captions=str(cfg.get("captions") or "word"), caption_color=str(cfg.get("caption_color") or ""),
                watermark=str(cfg.get("watermark") or ""), music=str(cfg.get("music") or "library"),
                music_db=str(cfg.get("music_db", 21)), loudness=str(cfg.get("loudness") or "standard"))


def plan_music(plan):
    """#99: the beats that change the music, [dict(beat, to, fade)] from plan.json's beat "music" keys."""
    out = []
    for i, b in enumerate(plan.get("beats") or []):
        m = b.get("music") if isinstance(b, dict) else None
        if isinstance(m, str):
            m = {"to": m}
        if isinstance(m, dict) and isinstance(m.get("to"), str):
            out.append(dict(beat=i, to=m["to"], fade=m.get("fade", 0.6)))
    return out


def music_sections(name, beats=None):
    """#99: what music plays from when, for the video page: [dict(t, label, beat, planned)]. From mix.json once the
    sound was mixed with the changes (exact times), else from plan.json at each changing beat's start (planned).
    [] when the music never changes."""
    p = find(name, "plan.json")
    try:
        plan = json.loads(read_text(p, 10 ** 7)) if p else {}
    except ValueError:
        plan = {}
    ch = plan_music(plan)
    if not ch:
        return []
    mj = find(name, "mix.json")
    try:
        mixed = json.load(open(mj, encoding="utf8")).get("music_changes") if mj else None
    except (OSError, ValueError, AttributeError):
        mixed = None
    starts = [b.get("t0") for b in ((beats or {}).get("beats") or [])]
    if mixed and len(mixed) >= 1:
        return [dict(t=t, label=lbl, beat=None, planned=False) for t, lbl in mixed]
    out = [dict(t=0.0, label="the video's music", beat=None, planned=True)]
    for c in ch:
        t = starts[c["beat"]] if c["beat"] < len(starts) and starts[c["beat"]] is not None else None
        if t is not None and t < 0.05:
            out[0] = dict(t=0.0, label=c["to"], beat=c["beat"], planned=True)
        else:
            out.append(dict(t=t, label=c["to"], beat=c["beat"], planned=True))
    return out


def video_settings(name):
    """The Video settings box: each field's value in plan.json (None = the default) and the default it falls back
    to, the highlights, the outfits by cast role, the script's words (to check highlights against) and the undo."""
    p = find(name, "plan.json")
    if not p:
        return None
    try:
        plan = json.loads(read_text(p, 10 ** 7))
    except ValueError:
        return dict(error="plan.json can't be read (a typo in it?)")
    hl = plan.get("highlights") if isinstance(plan.get("highlights"), dict) else {}
    outfit = plan.get("outfit") if isinstance(plan.get("outfit"), dict) else {}
    words = []
    tp = find(name, "timings.json")
    if tp:
        try:
            words = sorted({w.lower().strip('".,!?;:¿¡') for w in json.load(open(tp, encoding="utf8"))["words"]} - {""})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    own_music = sorted(os.path.basename(x) for x in glob.glob(os.path.join(os.path.dirname(p), "audio", "music.*")))
    return dict(values={k: plan.get(k) for k in LOOK_KEYS}, defaults=_look_defaults(), music_changes=plan_music(plan),
                highlights=dict(gold=list(hl.get("gold") or []), red=list(hl.get("red") or [])),
                outfit={r: list(outfit.get(r) or []) for r in (plan.get("cast") or {})},
                other_outfit=sorted(set(outfit) - set(plan.get("cast") or {})), words=words,
                tracks=music_tracks(), own_music=own_music, frames=render.frames_kept(name)[0],
                undo=stage._stage_undo_info(p))


def _clean_outfit(o, roles):
    if not isinstance(o, dict):
        raise ValueError("outfit must be {role: [things to wear]}")
    out = {}
    for role, items in o.items():
        if role not in roles:
            raise ValueError("%r isn't in this video's cast" % (role,))
        if not isinstance(items, list):
            raise ValueError("%s: a list of things to wear" % role)
        clean = []
        for it in items:
            kind, _, arg = str(it).strip().partition(":")
            if kind not in OUTFIT_KINDS:
                raise ValueError("%s: %r isn't something to wear (%s)" % (role, kind, ", ".join(OUTFIT_KINDS)))
            if arg and (kind not in ("scarf", "hat") or not HEX.match(arg)):
                raise ValueError('%s: only the scarf and hat take a colour, like "scarf:#C0392B"' % role)
            if any(c.partition(":")[0] == kind for c in clean):
                raise ValueError("%s wears two of %s" % (role, kind))
            clean.append(kind + (":" + arg.upper() if arg else ""))
        if {"boots", "skates"} <= {c.partition(":")[0] for c in clean}:
            raise ValueError("%s can't wear boots and skates at once" % role)
        if clean:
            out[role] = clean
    return out


def save_video_settings(name, body):
    """body: {"set": {key: value, or null for the default}} for the LOOK_KEYS, "highlights" and "outfit"; only
    what's in it changes. Returns video_settings plus "changed" and "next" (what to run to see it)."""
    want = body.get("set")
    if not isinstance(want, dict) or not want:
        raise ValueError("nothing to save")
    fields = LOOK_KEYS + ("highlights", "outfit")
    p = stage._plan(name)
    with stage._plan_lock:
        text = read_text(p, 10 ** 7)
        plan = json.loads(text)
        same = lambda v: json.dumps(v, sort_keys=True)   # noqa: E731
        before = {k: same(plan.get(k)) for k in fields}
        look = clean_look({k: v for k, v in want.items() if k in LOOK_KEYS and v is not None})
        for k in LOOK_KEYS:
            if k in want:
                if want[k] is None:
                    plan.pop(k, None)
                else:
                    plan[k] = look[k]
        if "highlights" in want:
            h = want["highlights"]
            if h is None:
                plan.pop("highlights", None)
            else:
                if not isinstance(h, dict) or set(h) - {"gold", "red"}:
                    raise ValueError('highlights must be {"gold": [...], "red": [...]}')
                clean = {}
                for style in ("gold", "red"):
                    ws = [str(w).strip().lower() for w in (h.get(style) or []) if str(w).strip()]
                    bad = [w for w in ws if not HL_WORD.match(w)]
                    if bad:
                        raise ValueError("a highlight is one word, not %r" % bad[0])
                    if ws:
                        clean[style] = list(dict.fromkeys(ws))[:40]
                both = set(clean.get("gold", [])) & set(clean.get("red", []))
                if both:
                    raise ValueError("%r can't be gold and red at once" % sorted(both)[0])
                if clean:
                    plan["highlights"] = clean
                else:
                    plan.pop("highlights", None)
        if "outfit" in want:
            o = want["outfit"]
            keep = {r: v for r, v in (plan.get("outfit") or {}).items() if r not in (plan.get("cast") or {})}
            clean = dict(keep, **_clean_outfit(o or {}, set(plan.get("cast") or {})))   # roles not in the cast stay
            if clean:
                plan["outfit"] = clean
            else:
                plan.pop("outfit", None)
        changed = [k for k in fields if same(plan.get(k)) != before[k]]
        if changed:
            stage._save_plan(p, plan, text, dict(what="settings", keys=changed))
    r = video_settings(name)
    r["changed"] = changed
    r["next"] = ("preview" if "outfit" in changed else "post") if changed else None
    return r


SCRIPT_MAX = 20000


def save_script(name, text, mtime):
    """Write a video's script.txt from the video page (the old one kept as script.prev.txt), then run scriptcheck on
    it. mtime is the file's time when the page loaded it: if it changed since, nothing is written (like save_note).
    Says whether a voice or a plan already exists, since both were made from the old words."""
    d = video_dir(name)
    if not d:
        raise ValueError("no such video")
    text = str(text or "").replace("\r\n", "\n").strip() + "\n"
    if len(text) > SCRIPT_MAX:
        raise ValueError("the script can be %d characters at most" % SCRIPT_MAX)
    if not text.strip():
        raise ValueError("the script is empty")
    p = find(name, "script.txt") or os.path.join(d, "script.txt")
    with stage._plan_lock:
        if os.path.exists(p):
            if mtime is None or abs(os.path.getmtime(p) - float(mtime)) > 1e-6:
                raise ValueError("script.txt changed since this page loaded it (the assistant or another tab?): "
                                 "reload the page to see it, then make your change again")
            if read_text(p) == text:
                return dict(saved=False, mtime=os.path.getmtime(p), scriptcheck=tools_runs.tool_result(name, "scriptcheck"))
            shutil.copy2(p, os.path.join(os.path.dirname(p), "script.prev.txt"))
        with open(p + ".tmp", "w", encoding="utf8", newline="\n") as f:
            f.write(text)
        os.replace(p + ".tmp", p)
    r = tools_runs.run_tool(name, "scriptcheck")
    return dict(saved=True, mtime=os.path.getmtime(p), scriptcheck=r, voice=bool(find(name, "timings.json")),
                plan=bool(find(name, "plan.json")))


def caption_times(name):
    """The caption word editor's data (#28, tools/captime.py): words, times, guessed, mtime, undo, plus the voice's
    URL and whether "Captions & mix again" (post) can run, or error."""
    tp, vo = find(name, "timings.json"), find(name, "audio/vo.wav")
    if name not in video_names() or not tp or not vo:
        return dict(error="this video has no voice with word times yet")
    if os.path.dirname(tp) != video_dir(name):
        return dict(error="this video's word times aren't in its own folder")
    try:
        r = CT.load(os.path.dirname(tp))
    except (OSError, ValueError) as e:
        return dict(error="timings.json doesn't read: %s" % e)
    info = render.build_steps_info(name)
    r.update(voice=url_for(vo), post=info["post"], post_why=info["post_why"])
    return r


def save_caption_times(name, body, undo=False):
    tp = find(name, "timings.json")
    if not tp or os.path.dirname(tp) != video_dir(name):
        raise ValueError("this video's word times aren't in its own folder")
    # A beat starts at its first word (plan_story.py _time_beats), so moving that word changes the beat's length:
    # the frames drawn no longer fit and post can't reuse them. post_before says whether it could before the save.
    before = render.build_steps_info(name)["post"]
    with stage._plan_lock:
        s = CT.undo(os.path.dirname(tp)) if undo else CT.save(os.path.dirname(tp), body.get("changes"), body.get("mtime"))
    r = caption_times(name)
    r.update(moved=s.get("moved", []), unguessed=s.get("unguessed", []), undone=undo, post_before=before)
    return r


def script_lab(body):
    """The script lab (#32): scriptcheck.check() on text that isn't saved anywhere, for the page to show as you type.
    body: text, target (seconds, or None = the video's "length:" line, else as long as it reads), video (optional:
    the video it was opened from; its voice's real word times count only while the text is still its script.txt).
    Writes nothing: no log, no work log. Also gives each sentence's start time and the windows the page marks."""
    text = str(body.get("text") or "").replace("\r\n", "\n")
    if len(text) > SCRIPT_MAX:
        raise ValueError("the script can be %d characters at most" % SCRIPT_MAX)
    target, timings, from_doc = body.get("target"), None, False
    if target is not None:
        try:
            target = float(target)
        except (TypeError, ValueError):
            raise ValueError("the length must be a number of seconds") from None
        if not 10 <= target <= 300:
            raise ValueError("the length must be between 10 and 300 seconds")
    video = body.get("video")
    if video and video in video_names():
        try:
            _where, saved, doc_target, tp = SCK.load(video)
        except (OSError, ValueError):
            saved, doc_target, tp = "", None, None
        if target is None and doc_target:
            target, from_doc = doc_target, True
        sp = find(video, "script.txt")              # the voice's times: only a voice made from these very words
        if tp and saved.strip() == text.strip() and (not sp or os.path.getmtime(tp) >= os.path.getmtime(sp)):
            timings = tp
    requested_version = body.get("rubric_version")
    doc = plan_doc(video) if video and video in video_names() else None
    version = (SC.load(doc)["version"] if doc else requested_version
               if type(requested_version) is int and requested_version in SC.RUBRICS else SC.default_version())
    res, info = SCK.check(text, target, timings, version)
    lines = [dict(level=lv, what=w, detail=d) for lv, w, d in res]
    ss = SCK.sentences(text)
    at, _real = SCK._clock(info["words"], timings)
    sents, n = [], 0
    for s in ss:
        c = len(SCK.words(s))
        sents.append(dict(text=s, words=c, at=round(at(n) if info["real_times"] else n / SCK.WPS, 1)))
        n += c
    goal = info["target"]
    return dict(lines=lines, info=info, from_doc=from_doc, budget=SCK.budget(goal), wps=SCK.WPS, sentences=sents,
                rubrics={v: SC.rubric(v) for v in SC.RUBRICS}, rubric_default_version=SC.default_version(), script_version=version,
                fails=sum(x["level"] == "FAIL" for x in lines), warns=sum(x["level"] == "WARN" for x in lines),
                looks=sum(x["level"] == "LOOK" for x in lines),
                limits=dict(first_max=SCK.FIRST_MAX, sent_max=SCK.SENT_MAX, sent_long=SCK.SENT_LONG,
                            danger_by=round(SCK.danger_by(goal, version), 1),
                            reveal=list(SCK.REVEAL_AIM), hook_secs=3))


# ---------------------------------------------------------------- routes: settings, script and captions

def get_captions(h, name):                           # #28: the caption word editor
    return h._json(caption_times(name))


def get_settings(h):
    return h._json(settings_payload())


def get_caption_preview(h):                          # ?mode=word|group|caps_top|lower_mid&color=%23FFE600&mark=...
    q = parse_qs(urlparse(h.path).query)
    mode, color = (q.get("mode") or ["word"])[0], (q.get("color") or [""])[0]
    mark = " ".join((q.get("mark") or [""])[0].split())[:40]
    if mode not in CAPTION_MODES or (color and not HEX.match(color)):
        return h._send(400, "bad caption preview")
    return h._send(200, caption_preview(mode, color, mark), "image/jpeg")


def post_settings(h):
    body = h._body()
    if body is None:
        return
    try:
        return h._json(save_settings(body))
    except ValueError as e:
        return h._json(dict(error=str(e)))


def post_scriptlab(h):                               # #32: the script lab's live check (writes nothing)
    body = h._body()
    if body is None:
        return
    try:
        return h._json(script_lab(body))
    except ValueError as e:
        return h._json(dict(error=str(e)))


def post_captions(h, name, undo):                    # #28: save or undo caption word times
    body = h._body()
    if body is None:
        return
    try:
        return h._json(save_caption_times(name, body, undo=bool(undo)))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


def post_video_settings(h, name, undo):              # #34: Video settings, and its Undo
    body = h._body()
    if body is None:
        return
    try:
        if undo:                                     # Video settings' Undo: the shared "Undo last save"
            stage.stage_undo(name, None)
            return h._json(video_settings(name))
        return h._json(save_video_settings(name, body))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


def post_script(h, name):                            # the script editor (no undo: /api/script/<v>/undo is no route)
    body = h._body()
    if body is None:
        return
    try:
        return h._json(save_script(name, body.get("text"), body.get("mtime")))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


GET = [
    ("^/api/captions/<name>$", get_captions),
    ("/api/settings", get_settings),
    ("/api/caption-preview", get_caption_preview),
]
POST = [
    ("/api/settings", post_settings),
    ("/api/scriptlab", post_scriptlab),
    ("^/api/captions/<video>(/undo)?$", post_captions),
    ("^/api/video-settings/<video>(/undo)?$", post_video_settings),
    ("^/api/script/<video>$", post_script),
]
