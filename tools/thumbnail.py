"""Thumbnail maker: a clean frame of the video, zoomed onto the characters, + a big outlined title
-> <video folder>/thumbnail.jpg (1080x1920).

    python make_video.py thumbnail <name>                          saved settings, else the best frame + auto layout
    python make_video.py thumbnail <name> --auto                   pick the best frame again (ignores the saved time)
    python make_video.py thumbnail <name> --at 12.4 --text "Over the MOON"
    python make_video.py thumbnail <name> --pos middle --accent red --zoom 1      (--zoom 1 = no zoom)
    python make_video.py thumbnail <name> --text ""                no title, just the frame
    python make_video.py thumbnail <name> --sheet                  the 12 best frames as finished thumbnails, ranked
                                                                   (thumb_sheet.jpg)

Frame: from clean.mp4 (the graded frames before the spoken-word captions are burned in; story_render.py writes it
next to out.mp4). Videos rendered before clean.mp4 existed use out.mp4 and the caption word is painted out
(cv2.inpaint over the exact caption shape, redrawn from timings.json with post.py's layout).

Best frame (--auto, --sheet, or no saved time): every 0.25 s is scored from the render's bake data (segs/*/bake.json:
camera + every character's pose): the biggest face on screen, turned to the lens, with an expression (shock, scream,
angry, joy ... over neutral), plus other faces in the shot. The top few are then checked on the pixels (sharpness, no
white flash). Picks are kept 1.5 s apart so the sheet shows different moments.

Layout ("auto" pos / zoom): the title goes top when the main face is in the lower part of the frame, else bottom.
The frame is zoomed (up to 1.6x) and shifted so the main character's body + the other faces fill the space the title
leaves free. Colours get a small saturation / contrast push; a soft vignette sits under the title.

Title look: heavy rounded font (Fredoka Bold, else Montserrat 900), white, thick black outline and a drop shadow,
auto-sized to fill ~88% of the width in at most 3 lines. Words written in ALL CAPS in the title get the accent colour
("Over the MOON" -> MOON in yellow). The whole title is drawn upper case.

The settings used are saved in upload.json (thumb_t, thumb_text, thumb_pos, thumb_accent, thumb_zoom), so the dashboard
and a re-run without options make the same thumbnail again.
"""
import glob
import io
import json
import math
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "bounce")
FONTS = [(os.path.join(ROOT, "assets", "fonts", "Fredoka-var.ttf"), (700, 100)),
         (os.path.join(ROOT, "assets", "fonts", "Montserrat-900.ttf"), None),
         (os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf"), None)]
ACCENTS = {"yellow": (255, 214, 10), "red": (255, 59, 48), "green": (52, 211, 99), "cyan": (40, 200, 255),
           "pink": (255, 90, 190), "orange": (255, 149, 0), "white": (255, 255, 255)}
POS = {"top": 0.09, "middle": 0.34, "bottom": 0.68}      # top of the text block, as a share of the height
POSITIONS = ["auto"] + list(POS)
W, H = 1080, 1920
MAX_ZOOM = 1.6
# faces that sell a moment (assets/generated/faces); "neutral"/"talk"/"blank" score nothing
LOUD_FACES = ("shock", "scream", "terror", "angry", "furious", "joy", "laugh", "cry", "sob", "evil", "dizzy", "sneeze",
              "silly", "pain", "cry_laugh", "disgusted", "love")
QUIET_FACES = ("neutral", "talk", "blank", "", None)


def _font(size):
    for path, var in FONTS:
        if not os.path.exists(path):
            continue
        try:
            f = ImageFont.truetype(path, size)
            if isinstance(var, (list, tuple)):
                f.set_variation_by_axes(list(var))
            return f
        except Exception:
            continue
    return ImageFont.load_default()


def _upload(d):
    p = os.path.join(d, "upload.json")
    return json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}


def default_text(d, name):
    """The upload title without hashtags / separators, else the video name."""
    u = _upload(d)
    if "thumb_text" in u:
        return u["thumb_text"]
    t = u.get("title") or name.replace("_", " ").title()
    t = re.sub(r"#\w+", "", t).replace("|", " ")
    return re.sub(r"\s+", " ", t).strip()


# ------------------------------------------------------------------ frames

def _source(d):
    """-> (video path, clean?) : clean.mp4 when it belongs to the current out.mp4, else out.mp4."""
    out, clean = os.path.join(d, "out.mp4"), os.path.join(d, "clean.mp4")
    if not os.path.exists(out):
        raise RuntimeError("no out.mp4 yet: render the video first")
    if os.path.exists(clean) and os.path.getmtime(clean) >= os.path.getmtime(out) - 3600:
        return clean, True
    return out, False


def _duration(src):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def _raw(src, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % max(0.0, float(t)), "-i", src, "-frames:v", "1",
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError("ffmpeg could not grab that frame: " + r.stderr.decode(errors="replace").strip()[-300:])
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")


def _to_frame(im):
    if im.size != (W, H):
        im = im.resize((W, int(round(im.size[1] * W / im.size[0]))), Image.LANCZOS)
        if im.size[1] != H:                                  # not 9:16: centre-crop / pad to 1080x1920
            canvas = Image.new("RGB", (W, H))
            canvas.paste(im, (0, (H - im.size[1]) // 2))
            im = canvas
    return im


def _caption_at(d, t):
    """The spoken-word caption burned into out.mp4 at t (same rules as story_render.py), or None."""
    tp = os.path.join(d, "timings.json")
    if not os.path.exists(tp):
        return None
    tm = json.load(open(tp, encoding="utf8"))
    words, times = tm["words"], tm["times"]
    cp = os.path.join(d, "captions.json")
    if os.path.exists(cp):
        c = json.load(open(cp, encoding="utf8"))
        words, times = c["words"], c["times"]
    for k, w in enumerate(words):
        t0 = times[k][0]
        t1 = times[k + 1][0] if k + 1 < len(words) else tm["duration"]
        if t0 <= t < t1:
            return w.strip('".,!?;:¿¡').lower() or None
    return None


def _unburn(im, text):
    """Paint the burned-in caption `text` out of im (its native size)."""
    import cv2
    import numpy as np
    sys.path.insert(0, os.path.join(B, "tools"))
    import post
    items, _ = post._layout(Image.new("RGBA", im.size), text, "word")
    mask = Image.new("L", im.size, 0)
    dm = ImageDraw.Draw(mask)
    sw = 1
    for ln, x, y, font, track, sw in items:
        xs, _ = post._advances(font, ln, track)
        for ch, cx in zip(ln, xs):
            dm.text((x + cx, y), ch, font=font, anchor="ls", fill=255, stroke_width=sw, stroke_fill=255)
    m = np.array(mask)
    pad = int(sw * 2.5) + 3                                  # drop shadow (offset + blur) and video compression
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * pad + 1, 2 * pad + 1)))
    bgr = np.array(im)[:, :, ::-1].copy()
    out = cv2.inpaint(bgr, m, max(5, pad), cv2.INPAINT_TELEA)
    return Image.fromarray(out[:, :, ::-1].copy())


def grab(d, t):
    """The caption-free frame at t seconds as a 1080x1920 RGB image."""
    src, clean = _source(d)
    im = _raw(src, t)
    if not clean:
        cap = _caption_at(d, float(t))
        if cap:
            im = _unburn(im, cap)
    return _to_frame(im)


# ------------------------------------------------------------------ who is where (render bake data)

def _bakes(d):
    """[(first absolute frame, bake dict)] in segment order, or [] (no render data kept)."""
    out, f0 = [], 0
    paths = glob.glob(os.path.join(d, "segs", "*", "bake.json"))
    paths = [p for p in paths if os.path.basename(os.path.dirname(p)).isdigit()]
    for p in sorted(paths, key=lambda p: int(os.path.basename(os.path.dirname(p)))):
        try:
            b = json.load(open(p))
        except (OSError, ValueError):
            return []
        out.append((f0, b))
        f0 += len(b.get("frames") or [])
    return out


def _engine():
    for sub in ("core", "camera"):
        p = os.path.join(B, sub)
        if p not in sys.path:
            sys.path.insert(0, p)
    import anim
    import shots
    return anim, shots


def _people(bake, fr):
    """Characters in one baked frame -> [dict(name, box=(u0, v0, u1, v1), head=(u, v), head_h, ang, face, inside)]
    in frame shares (u left->right, v top->bottom)."""
    anim, shots = _engine()
    cam, scales, out = fr["cam"], bake.get("scales") or {}, []
    for name, st in (fr.get("actors") or {}).items():
        if not st.get("vis", True):
            continue
        pts, head = anim.body_points(st["joints"])
        yaw, (lx, ly, lz), sc = st["yaw"], st["loc"], scales.get(name, 1.0) or 1.0
        c, s = math.cos(yaw), math.sin(yaw)

        def world(q):
            return (lx + sc * (q[0] * c - q[1] * s), ly + sc * (q[0] * s + q[1] * c), lz + sc * q[2])

        hw = world(head)
        ph = shots.project(cam, hw)
        if ph[2] <= 0.5:
            continue
        top = shots.project(cam, (hw[0], hw[1], hw[2] + 1.2 * sc))        # head top + hair
        chin = shots.project(cam, (hw[0], hw[1], hw[2] - 0.6 * sc))
        pp = [shots.project(cam, world(q)) for q in pts] + [top]
        pp = [q for q in pp if q[2] > 0.3]
        us, vs = [q[0] for q in pp], [q[1] for q in pp]
        f = (-math.sin(yaw), math.cos(yaw))
        v = (cam["pos"][0] - hw[0], cam["pos"][1] - hw[1])
        n = math.hypot(*v) or 1.0
        ang = math.degrees(math.acos(max(-1.0, min(1.0, (f[0] * v[0] + f[1] * v[1]) / n))))
        out.append(dict(name=name, box=(min(us), min(vs), max(us), max(vs)), head=(ph[0], ph[1]),
                        head_h=abs(chin[1] - top[1]), ang=ang, face=st.get("face"), depth=ph[2],
                        inside=0.03 < ph[0] < 0.97 and 0.03 < ph[1] < 0.97))
    for p in out:                    # a face behind a nearer character's body doesn't count
        u, v = p["head"]
        for q in out:
            if q is p or q["depth"] > p["depth"] - 0.5:
                continue
            u0, v0, u1, v1 = q["box"]
            mu, mv = (u1 - u0) * 0.15, (v1 - v0) * 0.08
            if u0 + mu < u < u1 - mu and v0 + mv < v < v1 - mv:
                p["inside"] = False
                break
    return out


def _signs(bake, fr):
    """On-screen sign centres at this baked frame -> [(u, v)] (signs the title would clash with)."""
    _, shots = _engine()
    out, tl = [], fr.get("t", 0.0)
    for sg in bake.get("props") or []:
        if sg.get("kind") != "sign":
            continue
        on = True
        for tv, v in sorted(sg.get("vis") or [[0.0, True]], key=lambda q: q[0]):
            if tv <= tl + 1e-6:
                on = bool(v)
        if not on or tl < sg.get("show", 0.0):
            continue
        x, y, z = sg["pos"]
        for (tt, px, py, pz) in sg.get("ride") or ():
            if tt > tl:
                break
            x, y, z = px, py, pz
        u, v, dep = shots.project(fr["cam"], (x, y, z))
        if dep > 0.5 and 0 < u < 1 and 0 < v < 1:
            out.append((u, v))
    return out


def _frame_at(bakes, t):
    """-> (bake, frame dict, frames since the shot's cut) for absolute time t, or (None, None, 0)."""
    for i, (f0, b) in enumerate(bakes):
        n = len(b["frames"])
        k = int(round(t * b.get("fps", 24))) - f0
        if 0 <= k < n or (i == len(bakes) - 1 and k >= n):
            k = min(k, n - 1)
            j = k
            while j > 0 and b["frames"][j - 1].get("cut") == b["frames"][k].get("cut"):
                j -= 1
            return b, b["frames"][k], k - j
    return None, None, 0


def layout(d, t, bakes=None):
    """People on screen at t (see _people), [] when nothing is known."""
    bakes = _bakes(d) if bakes is None else bakes
    b, fr, _ = _frame_at(bakes, t)
    return _people(b, fr) if fr else []


def _main(people):
    vis = [p for p in people if p["inside"]]
    return max(vis, key=lambda p: p["head_h"]) if vis else None


def _score_layout(people):
    m = _main(people)
    if m is None:
        return 0.0, None
    s = 4.0 * min(m["head_h"], 0.16) / 0.16                 # a face 16% of the frame height = a close-up
    s += 2.0 if m["ang"] < 45 else 1.0 if m["ang"] < 75 else -2.0
    face = (m["face"] or "").lower()
    if face not in QUIET_FACES:
        s += 2.0 if face in LOUD_FACES else 1.0
    others = [p for p in people if p is not m and p["inside"] and p["head_h"] > 0.035 and p["ang"] < 75]
    s += 0.6 * min(2, len(others))
    if not 0.15 < m["head"][0] < 0.85:
        s -= 1.0
    return s, m


def _pixels(im):
    """-> (sharpness, mean brightness) of a frame."""
    import cv2
    import numpy as np
    g = np.array(im.convert("L").resize((270, 480)))
    return float(cv2.Laplacian(g, cv2.CV_64F).var()), float(g.mean())


def best_frames(d, n=12, gap=1.5, text="", pos="auto", zoom="auto"):
    """-> [dict(t, score, who, face)] best first, at least `gap` s apart. With a title `text`, frames where it would
    cover a face (after the auto crop) score lower."""
    src, _ = _source(d)
    dur = _duration(src)
    bakes = _bakes(d)
    cands = []
    t = 0.25
    while t < dur - 0.2:
        if bakes:
            b, fr, since_cut = _frame_at(bakes, t)
            if fr is not None and since_cut >= 2:            # not the first frames of a shot (camera still settling)
                people = _people(b, fr)
                s, m = _score_layout(people)
                if m is not None and (text or "").strip():
                    where = auto_pos(people, text) if pos == "auto" else pos
                    s -= title_hits(people, text, where, zoom)
                    tb = _title_box(text, where)
                    left, top, z = _crop(people, text, where, zoom)
                    if tb and any(tb[0] - 40 < (v * H - top) * z < tb[1] + 40 for _, v in _signs(b, fr)):
                        s -= 1.5                             # a sign in the scene behind the title
                if m is not None:
                    cands.append(dict(t=round(t, 2), score=s, who=m["name"], face=m["face"]))
        else:
            cands.append(dict(t=round(t, 2), score=0.0, who=None, face=None))
        t += 0.25
    if not bakes:                                            # no render data: every ~second, pixels decide
        cands = cands[::4]
    cands.sort(key=lambda c: -c["score"])
    pool = cands[:max(3 * n, 24)] if bakes else cands
    sharp = []
    for c in pool:
        c["sharp"], c["bright"] = _pixels(_raw(src, c["t"]))
        sharp.append(c["sharp"])
    med = sorted(sharp)[len(sharp) // 2] if sharp else 1.0
    for c in pool:
        c["score"] += max(-1.5, min(0.5, math.log2(max(c["sharp"], 1e-3) / max(med, 1e-3))))
        if c["bright"] > 235:                                # a white flash frame
            c["score"] -= 10
    pool.sort(key=lambda c: -c["score"])
    picked = []
    for c in pool:
        if all(abs(c["t"] - p["t"]) >= gap for p in picked):
            picked.append(c)
        if len(picked) >= n:
            break
    return picked


# ------------------------------------------------------------------ title

def _vignette(im, strength=0.45):
    mask = Image.new("L", (W // 8, H // 8), 0)
    ImageDraw.Draw(mask).ellipse((-W // 16, -H // 32, W // 8 + W // 16, H // 8 + H // 32), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(W // 40)).resize((W, H), Image.BILINEAR)
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    return Image.composite(im, Image.blend(im, dark, strength), mask)


def _layout_words(text, font):
    """Greedy wrap of the words at 88% width -> lines of [word, ...]."""
    maxw, lines, cur = W * 0.88, [], []
    space = font.getlength(" ")
    for w in text.split():
        trial = cur + [w]
        if cur and sum(font.getlength(x.upper()) for x in trial) + space * (len(trial) - 1) > maxw:
            lines.append(cur)
            cur = [w]
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def _fit(text):
    """Largest font (cap 260 px) that fits the title in <= 3 lines at 88% width."""
    for size in range(260, 60, -6):
        f = _font(size)
        lines = _layout_words(text, f)
        widest = max(sum(f.getlength(x.upper()) for x in ln) + f.getlength(" ") * (len(ln) - 1) for ln in lines)
        if len(lines) <= 3 and widest <= W * 0.88:
            return f, lines
    f = _font(60)
    return f, _layout_words(text, f)


def _title_box(text, pos):
    """-> (y0, y1) pixel rows the title covers, or None without a title."""
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return None
    font, lines = _fit(text)
    pitch = int(font.size * 1.02)
    y0 = int(POS[pos] * H)
    if pos == "bottom":
        y0 = min(y0, int(H * 0.94) - pitch * len(lines))
    return y0, y0 + pitch * len(lines) + int(font.size * 0.25)


def title(im, text, pos="top", accent="yellow"):
    """Draw the title onto im (RGB) and return it."""
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return im
    acc = ACCENTS.get(accent, ACCENTS["yellow"])
    font, lines = _fit(text)
    size = font.size
    pitch = int(size * 1.02)
    stroke = max(6, int(size * 0.11))
    space = font.getlength(" ")
    y0 = _title_box(text, pos)[0]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dl, ds = ImageDraw.Draw(layer), ImageDraw.Draw(shadow)
    for i, ln in enumerate(lines):
        words = [w.upper() for w in ln]
        lw = sum(font.getlength(w) for w in words) + space * (len(words) - 1)
        x, y = (W - lw) / 2, y0 + i * pitch + size        # baseline
        for raw, w in zip(ln, words):
            caps = len(re.sub(r"[^A-Za-z]", "", raw)) >= 2 and raw == raw.upper()
            col = acc if caps else (255, 255, 255)
            ds.text((x + stroke * 0.6, y + stroke * 1.1), w, font=font, anchor="ls", fill=(0, 0, 0, 150),
                    stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
            dl.text((x, y), w, font=font, anchor="ls", fill=col + (255,), stroke_width=stroke,
                    stroke_fill=(0, 0, 0, 255))
            x += font.getlength(w) + space
    out = im.convert("RGBA")
    out.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(stroke * 0.9)))
    out.alpha_composite(layer)
    return out.convert("RGB")


# ------------------------------------------------------------------ layout

def _faces(people):
    m = _main(people)
    return m, [p for p in people if p is not m and p["inside"] and p["head_h"] > 0.035]


def _crop(people, text, pos, zoom="auto"):
    """-> (left, top, z): the source window (W/z x H/z at left, top) that puts the main character's body + the other
    faces in the space the title leaves free."""
    m, others = _faces(people)
    if m is None or zoom in (1, 1.0, "1"):
        return 0.0, 0.0, 1.0
    boxes = [m["box"]] + [(p["head"][0] - p["head_h"] * 0.6, p["head"][1] - p["head_h"] * 0.6,
                           p["head"][0] + p["head_h"] * 0.6, p["head"][1] + p["head_h"] * 0.6) for p in others]
    u0 = max(0.0, min(b[0] for b in boxes)) * W
    v0 = max(0.0, min(b[1] for b in boxes)) * H
    u1 = min(1.0, max(b[2] for b in boxes)) * W
    v1 = min(1.0, max(b[3] for b in boxes)) * H
    tb = _title_box(text, pos) if pos != "middle" else None
    if tb is None:
        f0, f1 = 0.05 * H, 0.95 * H
    elif pos == "top":
        f0, f1 = tb[1] + 0.02 * H, 0.97 * H
    else:
        f0, f1 = 0.03 * H, tb[0] - 0.02 * H
    bw, bh = max(u1 - u0, 1.0), max(v1 - v0, 1.0)
    if zoom == "auto" or zoom is None:
        z = min((f1 - f0) * 0.9 / bh, W * 0.92 / bw, MAX_ZOOM)
    else:
        z = float(zoom)
    z = max(1.0, z)
    cw, ch = W / z, H / z
    cx, cy = (u0 + u1) / 2, (v0 + v1) / 2
    left = min(max(0.0, cx - (W / 2) / z), W - cw)
    top = min(max(0.0, cy - ((f0 + f1) / 2) / z), H - ch)
    return left, top, z


def title_hits(people, text, pos, zoom="auto"):
    """How badly the title covers faces after the crop: 3 for the main face, 1 per other face (0 = clear)."""
    tb = _title_box(text, pos)
    m, others = _faces(people)
    if tb is None or m is None:
        return 0.0
    left, top, z = _crop(people, text, pos, zoom)
    hits = 0.0
    for p, w in [(m, 3.0)] + [(o, 1.0) for o in others]:
        y = (p["head"][1] * H - top) * z
        r = p["head_h"] * H * z * 0.45
        if y + r > tb[0] and y - r < tb[1]:
            hits += w
    return hits


def auto_pos(people, text="x"):
    """Top or bottom, whichever covers fewer faces (ties: away from the main face)."""
    m = _main(people)
    if m is None:
        return "top"
    pref = ["bottom", "top"] if m["head"][1] < 0.4 else ["top", "bottom"]
    return min(pref, key=lambda p: title_hits(people, text, p))


def frame_up(im, people, text, pos, zoom="auto"):
    """Zoom/shift im so the main character's body + the other faces sit in the space the title leaves free."""
    left, top, z = _crop(people, text, pos, zoom)
    if z < 1.02 and abs(top) < 1 and abs(left) < 1:
        return im
    cw, ch = W / z, H / z
    out = im.crop((int(round(left)), int(round(top)), int(round(left + cw)), int(round(top + ch)))).resize(
        (W, H), Image.LANCZOS)
    if z > 1.05:
        out = out.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=3))
    return out


def _punch(im):
    return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.12)).enhance(1.06)


def compose(d, t, text, pos="auto", accent="yellow", zoom="auto", bakes=None):
    """The finished thumbnail image for frame t (nothing saved)."""
    people = layout(d, t, bakes)
    where = auto_pos(people, text) if pos == "auto" else pos
    im = _punch(frame_up(grab(d, t), people, text, where, zoom))
    return title(_vignette(im) if text.strip() else im, text, where, accent)


def make(d, name, t=None, text=None, pos=None, accent=None, zoom=None):
    """Make <d>/thumbnail.jpg and remember the settings in upload.json. t "auto" (or nothing saved yet) = the best
    frame. Returns the path."""
    u = _upload(d)
    text = default_text(d, name) if text is None else text
    pos = pos or u.get("thumb_pos", "auto")
    accent = accent or u.get("thumb_accent", "yellow")
    zoom = zoom if zoom is not None else u.get("thumb_zoom", "auto")
    if pos not in POSITIONS:
        raise ValueError("pos must be one of: " + ", ".join(POSITIONS))
    if accent not in ACCENTS:
        raise ValueError("accent must be one of: " + ", ".join(ACCENTS))
    if zoom != "auto":
        zoom = float(zoom)
        if not 1.0 <= zoom <= 3.0:
            raise ValueError("zoom must be between 1 and 3 (1 = no zoom), or auto")
    if t == "auto" or (t is None and "thumb_t" not in u):
        picks = best_frames(d, n=1, text=text, pos=pos, zoom=zoom)
        t = picks[0]["t"] if picks else 0.5
    t = float(u.get("thumb_t", 0.5)) if t is None else float(t)
    im = compose(d, t, text, pos, accent, zoom)
    dst = os.path.join(d, "thumbnail.jpg")
    im.save(dst, quality=92)
    u = _upload(d)
    u.update(thumb_t=round(t, 3), thumb_text=text, thumb_pos=pos, thumb_accent=accent, thumb_zoom=zoom)
    json.dump(u, open(os.path.join(d, "upload.json"), "w", encoding="utf8"), indent=1, ensure_ascii=False)
    return dst


def sheet(d, n=12, cols=4):
    """The n best frames as finished thumbnails (with the saved title / pos / accent / zoom), labelled with rank,
    time and who -> <d>/thumb_sheet.jpg. Returns (path, picks)."""
    u = _upload(d)
    text = default_text(d, os.path.basename(os.path.normpath(d)))
    pos, accent, zoom = u.get("thumb_pos", "auto"), u.get("thumb_accent", "yellow"), u.get("thumb_zoom", "auto")
    picks = best_frames(d, n=n, text=text, pos=pos, zoom=zoom)
    bakes = _bakes(d)
    tw, th = 270, 480
    rows = max(1, (len(picks) + cols - 1) // cols)
    canvas = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20))
    dr = ImageDraw.Draw(canvas)
    lab, small = _font(34), _font(24)
    for k, c in enumerate(picks):
        im = compose(d, c["t"], text, pos, accent, zoom, bakes).resize((tw, th), Image.LANCZOS)
        x, y = (k % cols) * tw, (k // cols) * th
        canvas.paste(im, (x, y))
        dr.text((x + 10, y + th - 80), "#%d  %.2fs" % (k + 1, c["t"]), font=lab, fill=(255, 255, 255),
                stroke_width=4, stroke_fill=(0, 0, 0))
        if c.get("who"):
            dr.text((x + 10, y + th - 38), "%s %s" % (c["who"], c.get("face") or ""), font=small,
                    fill=(255, 214, 10), stroke_width=3, stroke_fill=(0, 0, 0))
    dst = os.path.join(d, "thumb_sheet.jpg")
    canvas.save(dst, quality=88)
    return dst, picks


def picks(d, name, text=None, pos=None, accent=None, zoom=None, n=8):
    """The n best frames as small finished thumbnails (540x960) in <d>/thumb_picks/ for the dashboard to choose from.
    Settings default to the saved ones. -> [dict(t, score, who, face, path)] best first."""
    u = _upload(d)
    text = default_text(d, name) if text is None else text
    pos = pos or u.get("thumb_pos", "auto")
    accent = accent or u.get("thumb_accent", "yellow")
    zoom = zoom if zoom not in (None, "") else u.get("thumb_zoom", "auto")
    if zoom != "auto":
        zoom = float(zoom)
    out_dir = os.path.join(d, "thumb_picks")
    os.makedirs(out_dir, exist_ok=True)
    for f in glob.glob(os.path.join(out_dir, "*.jpg")):
        os.remove(f)
    best = best_frames(d, n=n, text=text, pos=pos, zoom=zoom)
    bakes = _bakes(d)
    for k, c in enumerate(best):
        p = os.path.join(out_dir, "%02d_%.2f.jpg" % (k + 1, c["t"]))
        compose(d, c["t"], text, pos, accent, zoom, bakes).resize((540, 960), Image.LANCZOS).save(p, quality=86)
        c["path"] = p
    return best


def cli(d, name, at=None, text=None, pos=None, accent=None, want_sheet=False, auto=False, zoom=None):
    try:
        if want_sheet:
            dst, picks = sheet(d)
            for k, c in enumerate(picks):
                print("#%-2d %6.2fs  score %.1f  %s %s" % (k + 1, c["t"], c["score"], c.get("who") or "",
                                                           c.get("face") or ""))
            print("candidate frames:", dst)
            print("use one:  python make_video.py thumbnail %s --at <time>" % name)
            return
        if _source(d)[1] is False:
            print("note: no clean.mp4 (rendered before it existed): the caption word is painted out of out.mp4")
        print("thumbnail:", make(d, name, "auto" if auto else at, text, pos, accent, zoom))
    except (RuntimeError, ValueError) as e:
        sys.exit(str(e))
