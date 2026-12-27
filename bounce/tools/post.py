"""After the Blender render: burn flashes + captions, contact sheets, MP4.

Caption look measured on the references (groceries f150, shower f60, at 540x960):
  title  white semibold (Builder Sans-like; we use Segoe UI Variable Semibold Display, tracked -3.5 %), black
         stroke 3 px, faint soft shadow; cap height 22.5 px (4.17 % of width), first baseline at 20 % of height,
         line pitch 39 px, wrapped at 72 % of width. Never animates.
  sub    speaker line "Name: two words": same style at 0.7x cap height, baseline 33.5 px under the title's last
         baseline (or at the single-line position when there is no title). Hard cuts.
  voice  spoken-word caption (slap video): bold grotesk (Arial Bold), white, pop-in 0.78 -> 1.0 in 3 frames
  scream same, red #e8303a
  big    large centre-low text (legacy)
Flash effects (S.effect(t, "flash", color="#ffffff", half=3, peak=1.0)): one full frame at t, then an exponential
fade with a half-life of `half` 30-fps frames (slap f278: 170 -> 157 -> 147 -> 131 ...).
Tint / vignette (plan "fx", core/fx.py: S.effect(t, "tint" | "vignette", dur, fade, color, amount)): a colour wash or
dark edges, faded in and out over `fade` s, under the flash, screen signs and captions.
"""
import glob
import json
import math
import os
import re
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WINF = os.environ.get("WINDIR", r"C:\Windows") + r"\Fonts"
TITLE_FONTS = [(os.path.join(WINF, "SegUIVar.ttf"), "Semibold Display"), (os.path.join(WINF, "seguisb.ttf"), None),
               (os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf"), None)]
VOICE_FONTS = [(os.path.join(WINF, "arialbd.ttf"), None)] + TITLE_FONTS
# sizes relative to frame width (W) / height (H), from the 540x960 measurements
STYLES = {
    "title": dict(fonts=TITLE_FONTS, cap=22.5 / 540, base=192.5 / 960, pitch=39 / 960, stroke=3 / 540,
                  track=-0.035, wrap=0.72, color=(255, 255, 255)),
    "sub": dict(fonts=TITLE_FONTS, cap=16.0 / 540, base=226.0 / 960, below=33.5 / 960, pitch=30 / 960,
                stroke=2.6 / 540, track=-0.03, wrap=0.8, color=(255, 255, 255)),
    "voice": dict(fonts=VOICE_FONTS, cap=30.0 / 540, base=228 / 960, pitch=50 / 960, stroke=2.5 / 540, track=0.0,
                  wrap=0.8, color=(255, 255, 255), pop=True),
    "scream": dict(fonts=VOICE_FONTS, cap=34.0 / 540, base=230 / 960, pitch=54 / 960, stroke=2.5 / 540,
                   track=0.0, wrap=0.8, color=(232, 48, 58), pop=True),
    "big": dict(fonts=TITLE_FONTS, cap=30.0 / 540, base=0.64, pitch=56 / 960, stroke=4 / 540, track=-0.02,
                wrap=0.85, color=(255, 255, 255)),
}
# "word": one spoken word at a time, lowercase, rounded heavy:
# Fredoka Bold, white, thick black stroke, soft drop shadow, pops in.
WORD_FONTS = [(os.path.join(ROOT, "assets", "fonts", "Fredoka-var.ttf"), (700, 100))] + TITLE_FONTS
STYLES["word"] = dict(fonts=WORD_FONTS, cap=34.0 / 540, base=0.61, pitch=56 / 960, stroke=5.0 / 540, track=0.0,
                      wrap=0.9, color=(255, 255, 255), pop=True)
# plan "highlights": {"gold": [words], "red": [words]}: those spoken words in capitals, a size up, in colour
# (story_render.py; idea from anthonyFalter's fork)
STYLES["word_gold"] = dict(STYLES["word"], cap=38.0 / 540, color=(250, 204, 21))
STYLES["word_red"] = dict(STYLES["word"], cap=38.0 / 540, color=(239, 68, 68))
# "group" (plan / settings "captions": "group"; from davidhagan3211-stack's fork): the spoken phrase 2-4 words at a
# time, same Fredoka look, popping in as a block; the word being said is yellow and a touch bigger
STYLES["group"] = dict(STYLES["word"], cap=32.0 / 540, wrap=0.86, hi=(255, 214, 10))
# from risstxx8-hue's fork (plan / settings "captions"):
# "caps_top": one word at a time in CAPS above the heads, heavy sans (baseline ~23 % from the top, measured on a
# popular "In this world" compilation). Clashes with a "title" caption, which sits there too.
TOP_FONTS = [(os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf"), None)] + TITLE_FONTS
STYLES["word_top"] = dict(fonts=TOP_FONTS, cap=26.0 / 540, base=0.235, pitch=44 / 960, stroke=3.6 / 540,
                          track=0.01, wrap=0.9, color=(255, 255, 255), pop=True)
# "lower_mid": one small lowercase word at a time, a little below the middle (baseline ~73 % down), thin outline
STYLES["word_low"] = dict(fonts=TOP_FONTS, cap=25.0 / 540, base=0.735, pitch=44 / 960, stroke=2.2 / 540,
                          track=0.0, wrap=0.9, color=(255, 255, 255), pop=True)
# plan "hook" (idea from Ricky-001-2's fork): the rule as a big bold banner near the top while the hook is said,
# Fredoka like the words, yellow by default, popping in. Up to three lines stay above the screen signs' safe box.
STYLES["hook"] = dict(fonts=WORD_FONTS, cap=40.0 / 540, base=0.12, pitch=0.058, stroke=6.0 / 540, track=0.0,
                      wrap=0.9, color=(250, 204, 21), pop=True)
for _k, _c in (("gold", (250, 204, 21)), ("red", (239, 68, 68))):       # plan "highlights" in these styles
    STYLES["word_top_" + _k] = dict(STYLES["word_top"], cap=29.0 / 540, color=_c)
    STYLES["word_low_" + _k] = dict(STYLES["word_low"], cap=28.0 / 540, color=_c)
# screen signs (plan "signs" with "screen"): the 3D sign's look flat on the frame, same fonts as render/sets_school.text
SIGN_FONTS = [(os.path.join(WINF, "ARLRDBD.TTF"), None), (os.path.join(WINF, "arialbd.ttf"), None),
              (os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf"), None)]
STYLES["sign"] = dict(fonts=SIGN_FONTS)
SIGN_CAP = 0.05                  # letter (capital H) height at "size" 1, fraction of the frame width (~54 px of 1080)
SIGN_AT = {"top": 0.34, "middle": 0.5, "bottom": 0.8}      # centre heights; captions sit at 0.2 (title) / 0.61 (word)
SIGN_SAFE = (0.04, 0.27, 0.96, 0.9)  # the box a sign stays inside (l, t, r, b): clear of the title caption on top
OFF_MARGIN = 0.02                    # a sign "over" someone hides while their head point is this far off the frame
_font_cache = {}


def _setvar(f, var):
    if isinstance(var, (list, tuple)):
        f.set_variation_by_axes(list(var))
    elif var:
        f.set_variation_by_name(var)


# A word the style's font can't draw (Vietnamese ơ, ư, ạ...: Fredoka and Montserrat have no such letters) is drawn
# in Baloo 2 ExtraBold instead, also rounded (OFL; kietsmall161203-arch's fork). Checked per letter with Pillow.
FALLBACK_FONT = (os.path.join(ROOT, "assets", "fonts", "Baloo2-var.ttf"), (800,))
_glyphs = {}


def _has_glyph(path, ch):
    """Whether the font at path draws ch (its mask differs from the missing-letter box)."""
    key = (path, ch)
    if key not in _glyphs:
        try:
            f = ImageFont.truetype(path, 40)
            blank = Image.Image()._new(f.getmask("\uffff")).tobytes()
            _glyphs[key] = Image.Image()._new(f.getmask(ch)).tobytes() != blank
        except Exception:
            _glyphs[key] = True                      # can't tell: keep the style's own font
    return _glyphs[key]


def _style_for(style, text):
    """style, or "<style>~alt" (FALLBACK_FONT first) when the style's first font lacks a letter in text."""
    fonts = STYLES[style]["fonts"]
    first = next((p for p, _ in fonts if os.path.exists(p)), None)
    if first is None or not os.path.exists(FALLBACK_FONT[0]):
        return style
    import unicodedata
    text = unicodedata.normalize("NFC", text)
    if all(c.isspace() or _has_glyph(first, c) for c in text):
        return style
    alt = style + "~alt"
    if alt not in STYLES:
        STYLES[alt] = dict(STYLES[style], fonts=[FALLBACK_FONT] + list(fonts))
    return alt


def _font(style, cap_px):
    """Font whose capital H is cap_px tall."""
    key = (style, cap_px, threading.get_ident())     # one per thread: captions() draws frames in parallel
    if key in _font_cache:
        return _font_cache[key]
    for path, var in STYLES[style]["fonts"]:
        if not os.path.exists(path):
            continue
        try:
            f = ImageFont.truetype(path, 100)
            _setvar(f, var)
            b = f.getbbox("H")
            size = max(6, int(round(100 * cap_px / (b[3] - b[1]))))
            f = ImageFont.truetype(path, size)
            _setvar(f, var)
            _font_cache[key] = f
            return f
        except Exception:
            continue
    raise RuntimeError("no caption font found")


def _advances(font, text, track_px):
    """x offset of every character (kerning from prefix lengths) plus tracking."""
    xs = []
    for i in range(len(text)):
        xs.append(font.getlength(text[:i]) + i * track_px)
    width = font.getlength(text) + max(0, len(text) - 1) * track_px
    return xs, width


def _wrap(font, text, track_px, max_w):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(" "), ""
        for w in words:
            t = (cur + " " + w).strip()
            if cur and _advances(font, t, track_px)[1] > max_w:
                lines.append(cur)
                cur = w
            else:
                cur = t
        lines.append(cur)
    return lines


def _layout(img, text, style, baseline_px=None, scale=1.0):
    """-> list of (line, x, baseline_y, font, track_px, stroke) and the last baseline. A line still wider than the
    style's wrap width (one long word, e.g. "unbelievable" or "SHHHHHHHH") shrinks to fit, so a caption never runs
    off the sides (idea from anthonyFalter's fork)."""
    W, H = img.size
    style = _style_for(style, text)                  # letters the font lacks: the fallback font (Baloo 2)
    st = STYLES[style]
    cap = st["cap"] * W * scale
    font = _font(style, round(cap * 4) / 4)
    track = st["track"] * font.size
    sw = max(1, int(round(st["stroke"] * W * scale)))
    max_w = st["wrap"] * W
    lines = _wrap(font, text, track, max_w)
    widest = max((_advances(font, ln, track)[1] + 2 * sw for ln in lines), default=0.0)
    if widest > max_w:
        k = max_w / widest
        cap = max(8.0, cap * k)
        font = _font(style, round(cap * 4) / 4)
        track = st["track"] * font.size
        sw = max(1, int(round(sw * k)))
        lines = _wrap(font, text, track, max_w)
    y = baseline_px if baseline_px is not None else st["base"] * H
    out = []
    for i, ln in enumerate(lines):
        w = _advances(font, ln, track)[1]
        out.append((ln, (W - w) / 2, y + i * st["pitch"] * H, font, track, sw))
    return out, out[-1][2] if out else y


def _render(img, items, color, shadow=True):
    W, H = img.size
    if shadow and items:
        # blur only the strip of the frame around the words, not the whole frame: same look, much less work
        # (samjennings975-oss's fork). The strip reaches a font height plus the blur past every baseline.
        pad = int(max(i[3].size for i in items) * 1.5 + 6 * max(i[5] for i in items)) + 4
        top = max(0, int(min(i[2] for i in items)) - pad)
        end = min(H, int(max(i[2] for i in items)) + pad)
        sh = Image.new("RGBA", (W, max(1, end - top)), (0, 0, 0, 0))
        d = ImageDraw.Draw(sh)
        for ln, x, y, font, track, sw in items:
            xs, _ = _advances(font, ln, track)
            for ch, cx in zip(ln, xs):
                d.text((x + cx + sw * 0.5, y - top + sw * 1.2), ch, font=font, anchor="ls", fill=(0, 0, 0, 110),
                       stroke_width=sw, stroke_fill=(0, 0, 0, 110))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(1.0, sw * 1.1))), (0, top))
    d = ImageDraw.Draw(img)
    for pass_ in ("stroke", "fill"):           # all strokes first so neighbouring letters' strokes never cover fills
        for ln, x, y, font, track, sw in items:
            xs, _ = _advances(font, ln, track)
            for ch, cx in zip(ln, xs):
                if pass_ == "stroke":
                    d.text((x + cx, y), ch, font=font, anchor="ls", fill=(0, 0, 0, 255), stroke_width=sw,
                           stroke_fill=(0, 0, 0, 255))
                else:
                    d.text((x + cx, y), ch, font=font, anchor="ls", fill=color + (255,))


SPOKEN = ("word", "word_top", "word_low", "group")    # the spoken-word captions: plan / settings "caption_color"


def _hex(c):
    """"#FFE600" -> (255, 230, 0); None / "" -> None."""
    c = str(c or "").strip().lstrip("#")
    if not c:
        return None
    if len(c) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in c):
        raise ValueError('"caption_color" must look like "#FFE600", not %r' % c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _spoken(style):
    """Is this a spoken-word caption (any "word*" style or a "group" phrase), not a title / sub / voice line?"""
    return style == "group" or style.startswith("word")


def caption_y_at(windows, t0):
    """The baseline (share of the frame height) a beat's "caption_y" gives a spoken caption that starts at t0, or
    None. windows: [[t0, t1, share], ...] from story_render (samjennings975-oss's fork)."""
    for a, b, y in windows or ():
        if a - 1e-6 <= t0 < b:
            return y
    return None


def _draw_caps(img, live, t, fps, color=None, windows=None):
    """live: [(t0, t1, text, style)] -> draws title(s) first, then subs under the last title line. color: the
    spoken-word captions' colour instead of white (plan / settings "caption_color"; idea from yashhhh200's fork);
    highlighted words keep their gold / red. windows: beat "caption_y" ([[t0, t1, share]]): the spoken captions of
    that stretch sit at that height instead of their style's (off a face or a sign)."""
    last_title_base = None
    order = {"title": 0, "big": 1, "voice": 2, "scream": 2, "sub": 3}
    for cap in sorted(live, key=lambda c: order.get(c[3], 9)):
        t0, t1, text, style = cap[:4]
        at = caption_y_at(windows, t0) if _spoken(style) else None
        if style == "group":
            _draw_group(img, cap, t, color, at)
            continue
        style = style if style in STYLES else "title"
        st = STYLES[style]
        scale = 1.0
        if st.get("pop"):
            k = (t - t0) * 30.0                    # 30-fps frames since the caption appeared
            if k < 3:
                u = min(1.0, max(0.0, k / 3.0))
                scale = 0.78 + 0.22 * (1 - (1 - u) ** 2)
        base = at * img.size[1] if at is not None else None
        if style == "sub" and last_title_base is not None:
            base = last_title_base + st["below"] * img.size[1]
        items, lb = _layout(img, text, style, base, scale)
        if style == "title":
            last_title_base = lb
        _render(img, items, color if (color and style in SPOKEN) else st["color"])


ABBREV = {"mr", "mrs", "ms", "dr", "st", "jr", "sr", "prof", "mt", "vs"}


def clause_end(word):
    """Does this spoken word end a clause (punctuation after it)? "Mr." / "Dr." don't."""
    w = word.strip()
    if w.rstrip(".").lower().strip("\"'“”") in ABBREV:
        return False
    return bool(re.search(r"[.!?;:,]['\"”]?$", w))


def group_captions(ws):
    """Word captions -> 2-4 word phrase captions. ws: [(text, t0, t1, said_end, stop, colour_style)], stop = the
    word ends a clause (punctuation). A phrase breaks at a clause end or a pause over 0.35 s; a long clause is cut
    into balanced chunks of at most 4 words / ~22 characters (5 -> 3+2, 9 -> 3+3+3), a one-word clause ("pop!")
    stays alone. -> [t0, t1, text, "group", [(word, its t0, colour_style), ...]] (davidhagan3211-stack's fork)."""
    clauses, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        if nxt is None or w[4] or nxt[1] - w[3] > 0.35:
            clauses.append(cur)
            cur = []
    out = []
    for c in clauses:
        n = max(1, -(-len(c) // 4))
        while True:
            sizes = [len(c) // n + (1 if k < len(c) % n else 0) for k in range(n)]
            parts, i = [], 0
            for z in sizes:
                parts.append(c[i:i + z])
                i += z
            if n >= len(c) or all(sum(len(w[0]) for w in g) + len(g) - 1 <= 22 for g in parts):
                break
            n += 1
        for g in parts:
            out.append([g[0][1], g[-1][2], " ".join(w[0] for w in g), "group", [(w[0], w[1], w[5]) for w in g]])
    return out


CAPTION_MODES = ("word", "group", "caps_top", "lower_mid")


def spoken_captions(clip, plan_cfg=None, fade_ends=()):
    """The spoken-word captions of a clip, as story_render burns them in (and tools/pacing.py measures them).

    Words and times come from <clip>/timings.json, or <clip>/captions.json when there is one (a dub: the staging keeps
    the source words, the captions show the spoken language). plan_cfg is plan.json (read from the clip when None):
    "highlights" ({"gold": [...], "red": [...]}: those words in capitals and that colour) and "captions" (else
    settings.json "captions", else "word"): "word" one at a time, lowercase | "group" 2-4 word phrases (the word being
    said in yellow; davidhagan3211-stack's fork) | "caps_top" in CAPS above the heads | "lower_mid" small and lower
    (both risstxx8-hue's fork). fade_ends: whole-video seconds where a beat's "fade_out" reaches black; no word hangs
    over the black. Raises ValueError for an unknown "captions" mode.
    -> (captions [[t0, t1, text, style, ...]], mode, words, times)"""
    if plan_cfg is None:
        pp = os.path.join(clip, "plan.json")
        plan_cfg = json.load(open(pp, encoding="utf8")) if os.path.exists(pp) else {}
    tm = json.load(open(os.path.join(clip, "timings.json")))
    words, times = tm["words"], tm["times"]
    cp = os.path.join(clip, "captions.json")
    if os.path.exists(cp):
        c = json.load(open(cp, encoding="utf8"))
        words, times = c["words"], c["times"]
    hl = plan_cfg.get("highlights") or {}
    hl = {w.lower().strip('".,!?;:¿¡'): style for style in ("gold", "red") for w in hl.get(style, [])}
    caps, ws = [], []
    for k, w in enumerate(words):
        t0 = times[k][0]
        nxt = times[k + 1][0] if k + 1 < len(words) else tm["duration"]
        # a pause of over half a second (a dramatic silence): the word clears 0.35 s after it's said, not at the next
        # word (idea from anthonyFalter's fork)
        t1 = min(nxt, times[k][1] + 0.35) if nxt - times[k][1] > 0.5 else nxt
        t1 = min([t1] + [e for e in fade_ends if e > t0])  # no word hangs over the black after a fade_out
        text = w.replace("—", " ").replace("–", " ").strip('".,!?;:¿¡ ').lower()
        if text:
            if text in hl:                             # plan "highlights": that word in capitals, gold or red
                caps.append([t0, t1, text.upper(), "word_" + hl[text]])
            else:
                caps.append([t0, t1, text, "word"])
            ws.append((caps[-1][2], t0, t1, times[k][1], clause_end(w), hl.get(text)))
    mode = plan_cfg.get("captions")
    if mode is None:
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        import settings
        mode = settings.load().get("captions", "word")
    if mode == "group":
        caps = group_captions(ws)
    elif mode in ("caps_top", "lower_mid"):
        tag = "word_top" if mode == "caps_top" else "word_low"
        caps = [[c0, c1, tx.upper() if mode == "caps_top" else tx, tag + st[4:]] for c0, c1, tx, st in caps]
    elif mode != "word":
        raise ValueError('plan.json / settings.json "captions" must be "word", "group", "caps_top" or "lower_mid", '
                         'not %r' % (mode,))
    return caps, mode, words, times


def _draw_hook(img, hook, t):
    """The plan's "hook" banner: dict(t0, t1, text, color). Pops in like a word (3 frames), cuts out."""
    k = (t - hook["t0"]) * 30.0
    scale = 0.78 + 0.22 * (1 - (1 - min(1.0, max(0.0, k / 3.0))) ** 2) if k < 3 else 1.0
    full, _ = _layout(img, hook["text"], "hook")              # line breaks of the full size: the pop never re-wraps
    items, _ = _layout(img, "\n".join(i[0] for i in full), "hook", None, scale)
    _render(img, items, _hex(hook.get("color")) or STYLES["hook"]["color"])


def _draw_group(img, cap, t, color=None, at=None):
    """A 2-4 word phrase centred at the word-caption height (or at `at`, a share of the frame height: beat
    "caption_y"), wrapped to at most two lines; the word being said in yellow and a touch bigger; a highlighted
    word (plan "highlights") keeps its gold / red when it isn't."""
    t0, t1, text, style, ws = cap[:5]
    st = STYLES["group"]
    W, H = img.size
    k = (t - t0) * 30.0
    scale = 0.8 + 0.2 * (1 - (1 - min(1.0, max(0.0, k / 3.0))) ** 2) if k < 3 else 1.0
    cur = 0
    for j, w in enumerate(ws):
        if w[1] <= t + 1e-6:
            cur = j
    cap_px = st["cap"] * W * scale
    font = _font("group", round(cap_px * 4) / 4)
    big = _font("group", round(cap_px * 1.12 * 4) / 4)
    sw = max(1, int(round(st["stroke"] * W * scale)))
    space = font.getlength(" ") + 1.5 * sw          # a word's outline eats into the gap
    fonts = [big if j == cur else font for j in range(len(ws))]
    widths = [f.getlength(w[0]) for w, f in zip(ws, fonts)]
    total = sum(widths) + space * (len(ws) - 1)
    if total > st["wrap"] * W * 2:                 # even two lines would be too wide: shrink the whole phrase
        k_ = st["wrap"] * W * 2 / total
        font = _font("group", round(cap_px * k_ * 4) / 4)
        big = _font("group", round(cap_px * 1.12 * k_ * 4) / 4)
        fonts = [big if j == cur else font for j in range(len(ws))]
        widths = [f.getlength(w[0]) for w, f in zip(ws, fonts)]
        space = font.getlength(" ") + 1.5 * sw          # a word's outline eats into the gap
    lines, row, rw = [], [], 0.0
    for j, wd in enumerate(widths):
        add = wd + (space if row else 0)
        if row and rw + add > st["wrap"] * W:
            lines.append((row, rw))
            row, rw = [], 0.0
            add = wd
        row.append(j)
        rw += add
    lines.append((row, rw))
    y0 = (st["base"] if at is None else at) * H - (len(lines) - 1) * st["pitch"] * H * scale / 2
    for li, (row, rw) in enumerate(lines):
        x = (W - rw) / 2
        y = y0 + li * st["pitch"] * H * scale
        for j in row:
            word, _, hl = ws[j]
            col = st["hi"] if j == cur else (STYLES["word_" + hl]["color"] if hl else (color or st["color"]))
            _render(img, [(word, x, y, fonts[j], 0.0, sw)], col)
            x += widths[j] + space


def _sign_up(sg, t):
    on = True
    for tv, v in sorted(sg.get("vis") or [[0.0, True]]):
        if t + 1e-6 >= tv:
            on = v
    return on and t + 1e-6 >= sg.get("show", 0.0) and t < sg.get("until", 1e9)


def _sign_pop(sg, t):
    """The 3D sign's pop-in (render/sets.py _sign): 0.2 -> 1.2 in 0.12 s, settles at 1.0 by 0.22 s."""
    k = t - sg.get("show", 0.0)
    keys = ((0.0, 0.2), (0.12, 1.2), (0.22, 1.0))
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if k < b:
            return va + (vb - va) * max(0.0, k - a) / (b - a)
    return 1.0


def _sign_anchor(sg, t):
    """(u, v, kind): where the sign goes. kind "head" = (u, v) is just above a head (the sign's bottom sits there),
    "off" = the person is out of shot (off the frame, behind the lens or hidden) and the sign waits (pinned to the
    frame edge it read as the line of whoever was on screen: fxdemo 2026-12-22), else the sign's centre."""
    tr = sg.get("track")
    if tr:
        now = None
        for row in tr:                                     # this frame's point
            if row[0] > t + 1e-6:
                break
            now = row
        if now is not None and (now[1] is None or not (-OFF_MARGIN <= now[1] <= 1 + OFF_MARGIN
                                                       and -OFF_MARGIN <= now[2] <= 1 + OFF_MARGIN)):
            return None, None, "off"
        best = None
        for row in tr:                                     # the latest on-screen point at or before t
            if row[0] > t + 1e-6:
                break
            if row[1] is not None:
                best = row
        if best is None:                                   # before the first point: the first one there is
            best = next((r for r in tr if r[1] is not None), None)
        if best is not None:
            return best[1], best[2], "head"
    at = sg.get("at", True)
    if isinstance(at, (list, tuple)) and len(at) == 2:
        return float(at[0]), float(at[1]), "centre"
    return 0.5, SIGN_AT.get(at if isinstance(at, str) else "top", SIGN_AT["top"]), "centre"


def _draw_signs(img, signs, t):
    """Lay the signs that are up out (a later one that would overlap an earlier one moves below it, or above when
    there is no room), then draw them."""
    W, H = img.size
    placed = []
    for sg in signs:
        if _sign_anchor(sg, t)[2] == "off":                # "over" someone out of shot: waits for them
            continue
        lay = _sign_layout(img, sg, t)
        cx, cy, pw, ph = lay["cx"], lay["cy"], lay["pw"], lay["ph"]
        gap = lay["cap"] * 0.4
        for _ in range(len(placed) + 1):
            hit = next((q for q in placed if abs(q[0] - cx) < (q[2] + pw) / 2 + gap
                        and abs(q[1] - cy) < (q[3] + ph) / 2 + gap), None)
            if hit is None:
                break
            down = hit[1] + (hit[3] + ph) / 2 + gap
            cy = down if down + ph / 2 <= SIGN_SAFE[3] * H else hit[1] - (hit[3] + ph) / 2 - gap
        lay["cy"] = cy
        placed.append((cx, cy, pw, ph))
        _paint_sign(img, sg, t, lay)


def _sign_layout(img, sg, t):
    """Size and place one sign at full size (the pop only scales the drawing): dict(cx, cy, pw, ph, cap, font)."""
    W, H = img.size
    size = float(sg.get("size", 1.0) or 1.0)
    text = str(sg["text"])
    cap = SIGN_CAP * W * size
    font = _font("sign", round(cap * 4) / 4)
    tw = font.getlength(text)
    l, top, r, bot = (SIGN_SAFE[0] * W, SIGN_SAFE[1] * H, SIGN_SAFE[2] * W, SIGN_SAFE[3] * H)
    pad_x, ph = cap * 0.95, cap * 2.25
    if tw + 2 * pad_x > (r - l):                           # too wide for the frame: shrink the letters to fit
        cap *= (r - l) / (tw + 2 * pad_x)
        font = _font("sign", round(cap * 4) / 4)
        tw, pad_x, ph = font.getlength(text), cap * 0.95, cap * 2.25
    pw = tw + 2 * pad_x
    u, v, kind = _sign_anchor(sg, t)
    cx, cy = u * W, v * H - (ph / 2 + cap * 0.35 if kind == "head" else 0.0)
    cx = min(max(cx, l + pw / 2), r - pw / 2)              # never off the frame or over the title caption
    cy = min(max(cy, top + ph / 2), bot - ph / 2)
    return dict(cx=cx, cy=cy, pw=pw, ph=ph, cap=cap, font=font, pad_x=pad_x, text=text)


def _paint_sign(img, sg, t, lay):
    sc = _sign_pop(sg, t)
    cx, cy, pw, ph, cap, font, pad_x, text = (lay[k] for k in ("cx", "cy", "pw", "ph", "cap", "font", "pad_x", "text"))
    rim = max(2, int(round(cap * 0.2)))
    m = int(rim * 3 + cap)                                 # draw on a tile, then scale it for the pop
    tile = Image.new("RGBA", (int(pw) + 2 * m, int(ph) + 2 * m), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    c = str(sg.get("color", "#facc15")).lstrip("#")
    col = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) if len(c) == 6 else (250, 204, 21)
    box = [m, m, m + pw, m + ph]
    rad = cap * 0.7
    sh = Image.new("RGBA", tile.size, (0, 0, 0, 0))        # soft drop shadow, so it reads on bright sets
    ImageDraw.Draw(sh).rounded_rectangle([box[0], box[1] + rim * 1.5, box[2], box[3] + rim * 1.5], rad + rim,
                                         fill=(0, 0, 0, 120))
    tile.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(1.0, rim * 1.6))))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle([box[0] - rim, box[1] - rim, box[2] + rim, box[3] + rim], rad + rim, fill=col + (255,))
    d.rounded_rectangle(box, rad, fill=(17, 24, 39, 240))
    hb = font.getbbox("H")
    base = m + ph / 2 + (hb[3] - hb[1]) / 2                # capital H centred: descenders hang like on the 3D sign
    d.text((m + pad_x, base), text, font=font, anchor="ls", fill=(255, 255, 255, 255))
    if abs(sc - 1.0) > 1e-3:
        nw, nh = max(1, int(tile.width * sc)), max(1, int(tile.height * sc))
        tile = tile.resize((nw, nh), Image.LANCZOS)
    img.alpha_composite(tile, (int(round(cx - tile.width / 2)), int(round(cy - tile.height / 2))))


_vig_cache = {}


def _env(e, t):
    """0..1: a tint / vignette's strength at t (fades in and out over e["fade"] s; 0 outside it)."""
    k, fade = t - e["t"], max(1e-3, e.get("fade", 0.15))
    dur = e.get("dur") if e.get("dur") is not None else 1e9        # no "until": on to the end, no fade out
    if k < 0 or k > dur:
        return 0.0
    return max(0.0, min(1.0, k / fade, (dur - k) / fade))


def _tone(img, effects, t):
    """Plan "fx" tint (a colour wash) and vignette (dark edges), on the RGBA frame. -> new image or the same."""
    live = [(e, _env(e, t)) for e in effects if e.get("kind") in ("tint", "vignette")]
    live = [(e, v) for e, v in live if v > 0.005]
    if not live:
        return img
    a = np.asarray(img).astype(np.float32)
    H, W = a.shape[:2]
    for e, v in live:
        c = e.get("color", "#000000").lstrip("#")
        col = np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
        k = float(e.get("amount", 0.3)) * v
        if e["kind"] == "tint":
            a[..., :3] = a[..., :3] * (1 - k) + col * k
        else:
            if (W, H) not in _vig_cache:                     # 0 in the middle -> 1 in the corners, soft
                yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
                r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
                _vig_cache[(W, H)] = (np.clip((r - 0.35) / 0.65, 0, 1) ** 1.6)[..., None]
            m = _vig_cache[(W, H)] * min(1.0, k * 1.25)
            a[..., :3] = a[..., :3] * (1 - m) + col * m
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def _glitch(img, live, t, fps):
    """Beat fx "glitch" (core/fx.py; idea from arnavbisht1115-cmyk's fork): bands of the frame slide sideways and
    the red channel splits off. Seeded by the effect and the frame, so a re-render draws the same tear."""
    a = np.asarray(img.convert("RGB")).copy()
    H, W = a.shape[:2]
    k = max(float(e.get("strength", 0.6)) for e in live)
    px = W / 540.0                                          # the numbers below are 540-wide pixels
    rng = np.random.default_rng([int(live[0].get("seed", 11)), int(round(t * fps))])
    for _ in range(3 + int(5 * k)):
        y0 = int(rng.integers(0, max(1, H - 4)))
        band = max(2, int(rng.integers(2, int(10 + 28 * k)) * px))
        dx = int(rng.integers(-int(6 + 20 * k), int(6 + 20 * k) + 1) * px)
        a[y0:y0 + band] = np.roll(a[y0:y0 + band], dx, axis=1)
    sh = max(1, int(round((1 + 3 * k) * px)))
    a[:, :, 0] = np.roll(a[:, :, 0], sh, axis=1)           # red one way, blue the other: the colour split
    a[:, :, 2] = np.roll(a[:, :, 2], -sh, axis=1)
    return Image.fromarray(a, "RGB").convert("RGBA")


def _flash_alpha(effects, t):
    a, col = 0.0, (255, 255, 255)
    for e in effects:
        if e.get("kind") != "flash":
            continue
        dt = (t - e["t"]) * 30.0
        if dt < -1e-6:
            continue
        v = e.get("peak", 1.0) * 0.5 ** (dt / max(0.1, e.get("half", 3.0)))
        if dt > e.get("frames", 30):
            v = 0.0
        if v > a:
            a, c = v, e.get("color", "#ffffff").lstrip("#")
            col = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return (a if a >= 0.02 else 0.0), col


def _burner(data):
    """burn(t, load) for the frame at time t: everything captions() draws, on the RGBA picture load() returns, or None
    when that frame needs nothing (load() is then never called). _burner itself is None when no frame ever needs
    anything. Used by captions() (frames on disk) and finish_frames() (frames in memory)."""
    caps = data.get("captions") or []
    flashes = [e for e in (data.get("effects") or []) if e.get("kind") == "flash"]
    tones = [e for e in (data.get("effects") or []) if e.get("kind") in ("tint", "vignette")]
    glitches = [e for e in (data.get("effects") or []) if e.get("kind") == "glitch"]
    signs = data.get("screen_signs") or []
    mark = data.get("watermark")
    hook = data.get("hook")
    if not caps and not flashes and not signs and not tones and not mark and not hook and not glitches:
        return None
    fps = data["fps"]
    cc = _hex(data.get("caption_color"))
    ywin = data.get("caption_y") or []

    def burn(t, load):
        live = [c for c in caps if c[0] <= t + 1e-6 < c[1]]
        up = [s for s in signs if _sign_up(s, t)]
        fa, fcol = _flash_alpha(flashes, t)
        toned = any(_env(e, t) > 0.005 for e in tones)
        hk = hook if hook and hook["t0"] <= t + 1e-6 < hook["t1"] else None
        gl = [e for e in glitches if e["t"] <= t + 1e-6 < e["t"] + e.get("dur", 0.3)]
        if not live and not up and fa <= 0 and not toned and not mark and not hk and not gl:
            return None
        img = load()
        if gl:                                             # the picture tears; signs and captions stay clean on top
            img = _glitch(img, gl, t, fps)
        if toned:
            img = _tone(img, tones, t)
        if fa > 0:
            img = Image.blend(img, Image.new("RGBA", img.size, fcol + (255,)), min(1.0, fa))
        if up:
            _draw_signs(img, up, t)
        if mark:
            _draw_watermark(img, mark)
        if hk:
            _draw_hook(img, hk, t)
        if live:
            _draw_caps(img, live, t, fps, cc, ywin)
        return img

    return burn


def captions(fdir, data):
    """Burn glitches, tints, flash effects, screen signs, the hook banner and captions into the rendered frames (in
    place), in that order: a caption is never covered by a sign."""
    burn = _burner(data)
    if burn is None:
        return
    fps = data["fps"]

    def one(f):
        t = (int(os.path.basename(f)[:-4]) - 1) / fps
        img = burn(t, lambda: Image.open(f).convert("RGBA"))
        if img is not None:
            img.convert("RGB").save(f, compress_level=1)     # a working file: quick to write matters more than small

    # frames are drawn side by side (samjennings975-oss's fork): same pixels, a few times faster
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as ex:
        list(ex.map(one, sorted(glob.glob(os.path.join(fdir, "*.png")))))


def _draw_watermark(img, text):
    """Channel name, small and see-through, low in the frame under the captions (settings / plan "watermark"; from
    noahchowdhury963-hue's fork)."""
    W, H = img.size
    font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf"), max(10, int(H * 0.032)))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    sw = max(1, round(H * 0.0025))
    x0, y0, x1, y1 = dr.textbbox((0, 0), text, font=font, stroke_width=sw)
    dr.text(((W - (x1 - x0)) / 2 - x0, H * 0.77 - y0), text, font=font, fill=(255, 255, 255, 153),
            stroke_width=sw, stroke_fill=(0, 0, 0, 115))
    img.alpha_composite(layer)


def _tile(im, n, fps, w):
    """Contact-sheet tile of frame n (a BGR picture): its number and time over the frame shrunk to w px wide."""
    h = int(im.shape[0] * w / im.shape[1])
    im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    bar = np.zeros((14, w, 3), np.uint8)
    cv2.putText(bar, "%d %.2fs" % (n, (n - 1) / fps), (2, 11), cv2.FONT_HERSHEY_PLAIN, 0.8, (80, 255, 255), 1)
    return np.vstack([bar, im])


def write_sheets(tiles, out, per, cols=6):
    """tiles (in frame order) -> sheet_01.jpg, sheet_02.jpg ... in out, `per` tiles on each."""
    for s in range(0, len(tiles), per):
        chunk = list(tiles[s:s + per])
        while len(chunk) % cols:
            chunk.append(np.zeros_like(chunk[0]))
        rows = [np.hstack(chunk[i:i + cols]) for i in range(0, len(chunk), cols)]
        cv2.imwrite(os.path.join(out, "sheet_%02d.jpg" % (s // per + 1)), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])


def sheet(fdir, out, fps, per=None, cols=6, w=180):
    files = sorted(glob.glob(os.path.join(fdir, "*.png")))
    write_sheets([_tile(cv2.imread(f), int(os.path.basename(f)[:-4]), fps, w) for f in files], out, per or fps, cols)


def _clean_encoder(mp4, size, fps):
    """ffmpeg reading raw RGB frames on stdin: clean.mp4, the same encode as from the PNGs."""
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-video_size",
                             "%dx%d" % size, "-framerate", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                             "-crf", "18", "-preset", "fast", mp4], stdin=subprocess.PIPE, stderr=subprocess.PIPE)


def finish_frames(pairs, fps, data=None, grade_preset=None, fade_u=None, clean_mp4=None, tile_w=None, jobs=None,
                  png_level=1):
    """One pass per frame for the whole story (story_render.py): read the rendered frame, colour grade it, fade it,
    give the caption-free picture to clean_mp4 (an ffmpeg that is fed in frame order), burn in the captions, write
    frames/NNNN.png and make the frame's contact-sheet tile. The same pixels as grade.grade_files, the fades,
    clean.mp4, captions() and sheet() one after the other, but a frame is read and written once instead of four
    times, and frames are drawn side by side (idea from limyuzhevic's Vic-engine, `finish_frames`).

    pairs [(src_png, dst_png, frame_number)]; data as for captions() (None = nothing to burn in); grade_preset a
    grade.py preset or None / "none"; fade_u {frame_number: brightness 0..1} for the beats that fade; clean_mp4 the
    path to write; tile_w the tile width (None = no tiles). Returns {frame_number: tile}."""
    from collections import deque
    from itertools import islice
    burn = _burner(data) if data else None
    P = G = None
    if grade_preset and grade_preset != "none":
        import grade as G
        P = G.PRESETS[grade_preset]
    fade_u = fade_u or {}

    def one(job):
        src, dst, n = job
        bgr = cv2.imread(src, cv2.IMREAD_COLOR)
        if bgr is None:
            raise RuntimeError("could not read frame %s" % src)
        if P is not None:                                  # as grade.py's _one: the graded frame is 8 bit again
            out = G.grade(bgr[..., ::-1].astype(np.float32) / 255, P)
            bgr = (out[..., ::-1] * 255 + 0.5).astype(np.uint8)
        u = fade_u.get(n)
        if u is not None:                                  # a beat's fade_in / fade_out, as it was done on the files
            faded = Image.fromarray(np.ascontiguousarray(bgr[..., ::-1])).point(lambda v: int(v * u + 0.5))
            bgr = np.ascontiguousarray(np.asarray(faded)[..., ::-1])
        rgb = np.ascontiguousarray(bgr[..., ::-1])
        raw = rgb.tobytes() if clean_mp4 else None         # the caption-free picture, for clean.mp4
        if burn is not None:
            img = burn((n - 1) / fps, lambda: Image.fromarray(rgb).convert("RGBA"))
            if img is not None:
                bgr = np.ascontiguousarray(np.asarray(img.convert("RGB"))[..., ::-1])
        cv2.imwrite(dst, bgr, [cv2.IMWRITE_PNG_COMPRESSION, png_level])
        return n, raw, (bgr.shape[1], bgr.shape[0]), (_tile(bgr, n, fps, tile_w) if tile_w else None)

    workers = jobs or max(1, (os.cpu_count() or 2) - 1)
    tiles, enc, q = {}, None, deque()
    try:
        with ThreadPoolExecutor(workers) as ex:
            todo = iter(pairs)                             # frames are handed on in order, and only a couple of
            for job in islice(todo, workers * 2):          # dozen are in memory at any time (a 1080x1920 frame is 6 MB)
                q.append(ex.submit(one, job))
            while q:
                n, raw, size, tile = q.popleft().result()
                job = next(todo, None)
                if job is not None:
                    q.append(ex.submit(one, job))
                tiles[n] = tile
                if clean_mp4:
                    if enc is None:
                        enc = _clean_encoder(clean_mp4, size, fps)
                    enc.stdin.write(raw)
        if enc is not None:
            enc.stdin.close()
            err = enc.stderr.read().decode("utf8", "replace")
            if enc.wait() != 0:
                raise RuntimeError("ffmpeg could not make clean.mp4: " + err.strip()[-400:])
    except BaseException as e:
        for f in q:
            f.cancel()
        if enc is not None and enc.poll() is None:
            enc.kill()
        if isinstance(e, BrokenPipeError) and enc is not None:
            raise RuntimeError("ffmpeg stopped while making clean.mp4: " + enc.stderr.read().decode("utf8", "replace")
                               .strip()[-400:]) from e
        raise
    return tiles


def encode(fdir, mp4, fps):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", os.path.join(fdir, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium", mp4], check=True)
