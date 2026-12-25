"""The pacing report's one-page sheet (tools/pacing.py): <clip>/pacing.jpg.

15 seconds a row. Each row: a thumbnail per shot (from clean.mp4, else out.mp4, at the shot's middle), then lanes:
  cuts      a line at every cut: white on a word, orange mid-word, grey in a pause; a red bar under a shot over 3 s
  voice     the words as blocks (silences show as the gaps)
  captions  each caption's time on screen (alternate shades)
  sound     a tick per sound effect (green when it lands with a cut), a purple triangle per music dip
Above: the summary and any warning; below: the flags.
"""
import os

from PIL import Image, ImageDraw, ImageFont

W, MARGIN, PX_S, ROW_S = 1600, 76, 100, 15
THUMB_H = 128
LANE = 16
BG, INK, DIM = (22, 24, 30), (235, 235, 240), (130, 134, 150)
CUT = {"on a word": (240, 240, 240), "mid-word": (255, 150, 40), "pause": (120, 124, 140), "start": (240, 240, 240)}
RED, GREEN, BLUE, PURPLE, WARN = (235, 70, 70), (90, 210, 120), (90, 160, 255), (190, 110, 255), (255, 190, 60)


def _font(px, bold=False):
    for name in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")):
        for d in (os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"), ""):
            try:
                return ImageFont.truetype(os.path.join(d, name) if d else name, px)
            except OSError:
                pass
    return ImageFont.load_default(size=px)


def _frames(video, times, fps, size):
    """{time: PIL image} for each time, read in one pass through the video (None for a time past its end)."""
    out = {t: None for t in times}
    if not video:
        return out
    import cv2
    cap = cv2.VideoCapture(video)
    vfps = cap.get(cv2.CAP_PROP_FPS) or fps
    want = {}
    for t in times:
        want.setdefault(int(round(t * vfps)), []).append(t)
    last = max(want) if want else -1
    k = 0
    while k <= last:
        if not cap.grab():
            break
        if k in want:
            ok, im = cap.retrieve()
            if ok:
                im = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
                im.thumbnail(size, Image.LANCZOS)
                for t in want[k]:
                    out[t] = im
        k += 1
    cap.release()
    return out


def draw(clip, r):
    """Draw the sheet for report r (tools/pacing.build) -> its path."""
    end = r["seconds"]
    rows = max(1, int((end - 1e-6) // ROW_S) + 1)
    row_h = THUMB_H + 10 + 4 * (LANE + 4) + 22
    f_title, f_txt, f_small = _font(26, True), _font(16), _font(13)
    flags = r["flags"]
    warn = r["changed_after_render"] or not r["rendered"]
    head = 118 + (24 if warn else 0)
    foot = 24 + 22 * (len(flags) + 1)
    img = Image.new("RGB", (W, head + rows * (row_h + 14) + foot), BG)
    dr = ImageDraw.Draw(img)

    s, h, c = r["shot_stats"], r["hook"], r["captions"]
    dr.text((MARGIN, 18), "Pacing: %s" % r["name"], font=f_title, fill=INK)
    dr.text((MARGIN, 56), "%.1f s, %d beats, %d shots (%.2f a second, median %.2f s)   first cut %s   "
                          "%d effects (%d with a cut)   %d captions (%s)"
            % (end, r["beats"], s["count"], s["per_s"], s["median"],
               "none" if h["first_cut"] is None else "%.2f s" % h["first_cut"], len(r["sound"]["sfx"]),
               r["sound"]["with_cut"], c["count"], c["mode"]), font=f_txt, fill=DIM)
    if r["changed_after_render"]:
        dr.text((MARGIN, 80), "Changed after the render (%s): this describes the plan, not the video on disk."
                % ", ".join(r["changed_after_render"]), font=f_txt, fill=WARN)
    elif not r["rendered"]:
        dr.text((MARGIN, 80), "Not rendered yet: this describes the plan.", font=f_txt, fill=WARN)
    x, y = MARGIN, 82 + (24 if warn else 0)                # the key
    for col, label in ((CUT["on a word"], "cut on a word"), (CUT["mid-word"], "cut mid-word"),
                       (CUT["pause"], "cut in a pause"), (RED, "shot over 3 s"), (BLUE, "voice"),
                       (GREEN, "sound with a cut"), (INK, "other sound"), (PURPLE, "music dip")):
        dr.rectangle([x, y + 3, x + 12, y + 15], fill=col)
        dr.text((x + 18, y), label, font=f_small, fill=DIM)
        x += 30 + int(dr.textlength(label, font=f_small))

    tw = int(THUMB_H * 9 / 16)
    mids = [round((x["t0"] + x["t1"]) / 2, 3) for x in r["shots"]]
    video = os.path.join(clip, r["video"]) if r.get("video") else None
    thumbs = _frames(video, mids, r["fps"], (tw, THUMB_H))
    X = lambda t: MARGIN + (t % ROW_S) * PX_S

    def spans(t0, t1):
        """(row, x0, x1) pieces of [t0, t1) split at the row ends."""
        while t0 < t1 - 1e-6:
            row = int(t0 // ROW_S)
            e = min(t1, (row + 1) * ROW_S)
            yield row, X(t0), MARGIN + (e - row * ROW_S) * PX_S
            t0 = e

    def top(row):
        return head + row * (row_h + 14)

    lane_y = lambda row, k: top(row) + THUMB_H + 10 + k * (LANE + 4)
    for row in range(rows):                                # lane labels and the time axis
        for k, name in enumerate(("cuts", "voice", "captions", "sound")):
            dr.text((8, lane_y(row, k) + 1), name, font=f_small, fill=DIM)
        y = lane_y(row, 4)
        for sec in range(ROW_S + 1):
            t = row * ROW_S + sec
            if t > end + 1e-6:
                break
            x = MARGIN + sec * PX_S
            dr.line([(x, y), (x, y + 5)], fill=DIM)
            dr.text((x + 2, y + 4), "%ds" % t, font=f_small, fill=DIM)

    for x_, mid in zip(r["shots"], mids):                 # thumbnails, clipped to the shot's width
        for row, x0, x1 in spans(x_["t0"], x_["t1"]):
            im = thumbs.get(mid)
            w = int(x1 - x0) - 1
            if w <= 0:
                continue
            if im is not None:
                tile = im.crop((max(0, (im.width - w) // 2), 0, max(0, (im.width - w) // 2) + min(w, im.width),
                                im.height))
                img.paste(tile, (int(x0) + 1 + max(0, (w - tile.width) // 2), top(row)))
            else:
                dr.rectangle([x0 + 1, top(row), x1 - 1, top(row) + THUMB_H], fill=(40, 42, 50))
            if x_["len"] > 3.05:
                dr.rectangle([x0 + 1, top(row) + THUMB_H + 2, x1 - 1, top(row) + THUMB_H + 7], fill=RED)
        row = int(x_["t0"] // ROW_S)                      # the cut itself, through the thumbnails and the cut lane
        x = X(x_["t0"])
        col = CUT[x_["lands"]]
        dr.line([(x, top(row)), (x, lane_y(row, 0) + LANE)], fill=col, width=2)
        dr.text((x + 3, lane_y(row, 0) + 1), "%.1f" % x_["len"], font=f_small, fill=col)

    for w0, w1 in r["words"]:
        for row, x0, x1 in spans(w0, w1):
            dr.rectangle([x0, lane_y(row, 1) + 3, max(x0 + 1, x1 - 1), lane_y(row, 1) + LANE - 3], fill=BLUE)
    for k, (c0, c1, _text) in enumerate(c["list"]):
        col = (200, 200, 210) if k % 2 else (150, 150, 165)
        for row, x0, x1 in spans(c0, c1):
            dr.rectangle([x0, lane_y(row, 2) + 2, max(x0 + 1, x1 - 1), lane_y(row, 2) + LANE - 2], fill=col)
    for sd in r["sound"]["sfx"]:
        row, x = int(sd["t"] // ROW_S), X(sd["t"])
        if row < rows:
            dr.line([(x, lane_y(row, 3) + 1), (x, lane_y(row, 3) + LANE - 1)], fill=GREEN if sd["with_cut"] else INK,
                    width=2)
    for t in r["sound"]["dips"]:
        row, x = int(t // ROW_S), X(t)
        if row < rows:
            y = lane_y(row, 3)
            dr.polygon([(x - 6, y), (x + 6, y), (x, y + LANE)], fill=PURPLE)

    y = head + rows * (row_h + 14) + 6
    dr.text((MARGIN, y), "Flags" if flags else "No flags: in the house style.", font=f_txt, fill=INK if flags else GREEN)
    for k, fl in enumerate(flags):
        dr.text((MARGIN + 14, y + 22 * (k + 1)), "- " + fl, font=f_txt, fill=WARN)

    out = os.path.join(clip, "pacing.jpg")
    img.save(out, quality=88)
    return out
