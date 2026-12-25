"""Every beat of a video as JSON: index, sentence, set, start/end seconds (the same segments `check` and the renderer
use), plus the frame rate.

    python tools/beat_info.py bounce/clips/<name>
        -> {"fps": 24, "beats": [{"i", "name", "t0", "t1", "set", "frames", "text"}]}   (frames = how many it renders)

Runs the clip's story.py (plan.json -> segments); needs timings.json (the voice) for real times.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "bounce")


def info(d):
    sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"),
                    os.path.join(B, "tools")]
    import plan_story
    m = plan_story.load_clip(d)                      # plan.json read directly: no code from the clip folder runs
    texts = []
    pp = os.path.join(d, "plan.json")
    if os.path.exists(pp):
        texts = [b.get("text", "") for b in json.load(open(pp, encoding="utf8")).get("beats", [])]
    beats = []
    for i, seg in enumerate(m.SEGMENTS):
        name, t0, t1, set_name = seg[:4]
        f0, f1 = m.frames_of(t0, t1)
        beats.append(dict(i=i, name=name, t0=round(float(t0), 3), t1=round(float(t1), 3), set=set_name,
                          frames=int(f1 - f0), text=texts[i] if i < len(texts) else ""))
    return dict(fps=m.FPS, beats=beats)


if __name__ == "__main__":
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):        # story code may print; keep stdout pure JSON
        out = info(os.path.abspath(sys.argv[1]))
    print(json.dumps(out))
