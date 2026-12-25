"""Beat effects on the story side: checks the plan's "fx" entries and puts them on the Scene.

Weather (snow, rain: once per beat, or once at the plan's top level for every beat) and, per beat only, any number of
    {"type": "shake", "at": "w3", "until": "w4", "amount": "light" | "medium" | "big"}  camera shake (lens shift,
                                        camera/shots.py shake); "until" defaults to 0.35 s after "at"
    {"type": "flash", "at": "w3", "color": "#ffffff", "amount": ...}   one bright frame fading out (tools/post.py)
    {"type": "tint", "at", "until", "color": "#ff3b30", "amount": 0.25 | "light" ..., "fade": 0.15}   colour wash
    {"type": "vignette", "at", "until", "amount": 0.5 | "medium" ..., "color": "#000000", "fade": 0.15}  dark edges
    {"type": "debris", "at": "w5", "on": "leo" | "pos": [x, y, z], "kind": "blocks" | "wood" | "glass" | "stone" |
     "metal" | "#hex" | ["#hex", ...], "n": 14, "size": 1.0, "spread": 1.0, "up": 1.0, "stay": seconds, "sfx": name |
     false, "seed": 3}   chunky blocks burst out, tumble, bounce and settle on the floor (render/sets.py); "stay" =
                         how long they lie there before shrinking away (default: to the end of the beat)
    {"type": "crack", "at": "w5", "on": "leo" | "pos": [x, y] or [x, y, z], "size": 1.0, "stay": seconds, "sfx": name |
     false, "seed": 5}   the floor cracks: jagged dark cracks race out from the spot and stay (a landing, a stomp,
                         a giant's step, a heavy hit); size 1 = ~2.5 studs across
    {"type": "glitch", "at": "w5", "until": "w6", "amount": "light" | "medium" | "big", "shake": true, "sfx": name |
     false, "seed": 11}   the picture tears: bands of the frame slide sideways and the colours split (tools/post.py),
                         with a short camera shake and the ui_glitch sound; "until" defaults to 0.3 s after "at"
"at" / "until" are words ("w3", "w3+0.2") or seconds from the beat start; "until" defaults to the beat's end.

Weather details:

    fx.add(S, {"type": "snow", "amount": "light"}, abs0=<beat start in the video, seconds>)
    fx.add(S, "rain")                                     # scene scripts: a name is enough
    fx.from_plan(S, beat_fx, at, abs0)                    # plan_story: checks first, never raises; problems go
                                                          # to S.fx_problems (make_video check lists them)

plan.json (per beat, or once at the top of the plan for every beat):
    "fx": [{"type": "snow", "amount": "light"}]           amount: light (default) | medium
    "fx": [{"type": "rain", "amount": "medium", "at": "w3", "until": "w9", "ripples": true, "seed": 7}]
    "fx": []                                              this beat: no effect (when the plan has a default)

The pictures are made in render/fxlib.py (seeded, a pure function of the absolute story time, so beats rendered
separately match). Scene.bake writes the cast's head centres per frame ("heads") when a scene has such an effect,
so the renderer can keep faces clear. Ported 2026-12-21 from kimcm86's fork (branch claude/edge-tts-proxy).
"""
KINDS = ("snow", "rain")                     # weather: render/fxlib.py
AMOUNTS = ("light", "medium")
KEYS = ("type", "amount", "at", "until", "ripples", "ground", "seed")
BEAT_KINDS = ("shake", "flash", "tint", "vignette", "debris", "crack", "glitch")    # per beat, repeatable
ALL_KINDS = KINDS + BEAT_KINDS
BEAT_KEYS = {"shake": ("type", "at", "until", "amount"),
             "flash": ("type", "at", "color", "amount"),
             "tint": ("type", "at", "until", "color", "amount", "fade"),
             "vignette": ("type", "at", "until", "color", "amount", "fade"),
             "debris": ("type", "at", "on", "pos", "kind", "n", "size", "spread", "up", "stay", "sfx", "seed", "ground"),
             "crack": ("type", "at", "on", "pos", "size", "stay", "sfx", "seed"),
             "glitch": ("type", "at", "until", "amount", "shake", "sfx", "seed")}
SIZES = ("light", "medium", "big")
STRENGTH = {"shake": {"light": 0.5, "medium": 1.0, "big": 1.7},          # x the scream shake (camera/shots.py P)
            "flash": {"light": 0.4, "medium": 0.7, "big": 1.0},          # peak brightness of the first frame
            "tint": {"light": 0.15, "medium": 0.28, "big": 0.45},        # how much of the colour is mixed in
            "vignette": {"light": 0.35, "medium": 0.55, "big": 0.8},     # how dark the corners get
            "glitch": {"light": 0.35, "medium": 0.6, "big": 1.0}}        # how far the bands slide (tools/post.py)
DEBRIS = {"blocks": ("#e5484d", "#3b82f6", "#facc15", "#22c55e", "#f97316"),   # toy-block colours
          "wood": ("#9a6a3f", "#b98552", "#7a4e2b"), "glass": ("#bfe9ff", "#e6f7ff", "#9fd6f0"),
          "stone": ("#8d8d93", "#a7a7ad", "#6e6e74"), "metal": ("#b8bec7", "#8d949e", "#d6dbe1")}
DEBRIS_SFX = {"blocks": "bodyfall", "wood": "wood_knock", "glass": "glass_knock", "stone": "bodyfall",
              "metal": "metal"}
HEX = r"^#[0-9a-fA-F]{6}$"
# Auras (beat key "aura", render/aura.py; from sahilstha0007's fork, 2026-12-23): a glowing energy field around a
# person. A preset name or any "#rrggbb".
AURA = {"rage": "#ff3b2f", "calm": "#58b8ff", "gold": "#ffc94a", "dark": "#8b5cf6", "toxic": "#7dff5a",
        "ice": "#a8ecff"}
AURA_KEYS = ("color", "at", "until", "fade")


def aura_spec(spec, cast, at, dur):
    """Beat "aura" -> {name: {"color": "#rrggbb", "t0", "t1", "fade"}} (beat seconds) for the bake.
    spec: {"leo": "rage", "jax": {"color": "#58b8ff", "at": "w3", "until": "w6", "fade": 0.25}}; a plain colour =
    the whole beat, at full strength from the first frame (no fade-in at the cut). Raises ValueError (plain words)."""
    import re
    if not isinstance(spec, dict):
        raise ValueError('"aura" should look like {"leo": "rage"} (who: a colour), not %r' % (spec,))
    out = {}
    for name, v in spec.items():
        if name not in cast:
            raise ValueError('"aura": %s is not in this beat (place them, or take them out of "aura")' % name)
        d = dict(color=v) if isinstance(v, str) else dict(v or {})
        bad = [k for k in d if k not in AURA_KEYS]
        if bad:
            raise ValueError('"aura" %s: unknown key(s) %s (use %s)' % (name, bad, ", ".join(AURA_KEYS)))
        col = str(d.get("color", "dark")).strip()
        col = AURA.get(col.lower(), col)
        if not re.match(HEX, col):
            raise ValueError('"aura" %s: colour %r is not one of %s or a "#rrggbb"'
                             % (name, d.get("color"), ", ".join(AURA)))
        t0 = max(0.0, at(d["at"])) if "at" in d else 0.0
        t1 = min(dur, at(d["until"])) if "until" in d else dur + 1.0      # past the end: no fade-out at the cut
        if t1 <= t0 + 1e-6:
            raise ValueError('"aura" %s: "until" is not after "at": it would never show' % name)
        out[name] = dict(color=col.lower(), t0=round(t0, 4), t1=round(t1, 4), fade=float(d.get("fade", 0.25)))
    return out
SNAP = 0.07         # seconds: an "at" / "until" this close to the beat's start / end means the start / end (a start
                    # a frame after a cut would shrink the weather away and grow it back: no fade at cuts)
EXAMPLE = '"fx": [{"type": "snow", "amount": "light"}]'


def _beat_problems(kind, sp):
    """Problems with one shake / flash / tint / vignette / debris entry."""
    import re
    out = []
    for key in sp:
        if key not in BEAT_KEYS[kind]:
            out.append("fx %s: unknown key %r (have: %s)" % (kind, key, ", ".join(BEAT_KEYS[kind])))
    for key in ("at", "until"):
        if key in sp and (isinstance(sp[key], bool) or not isinstance(sp[key], (int, float, str))):
            out.append('fx %s: "%s" must be a word like "w3" or seconds (got %r)' % (kind, key, sp[key]))
    if "amount" in sp:
        a = sp["amount"]
        if kind in ("shake", "flash", "glitch"):
            if a not in SIZES:
                out.append("fx %s: \"amount\" must be one of %s (got %r)" % (kind, ", ".join(SIZES), a))
        elif not (a in SIZES or (isinstance(a, (int, float)) and not isinstance(a, bool) and 0 < a <= 1)):
            out.append("fx %s: \"amount\" must be %s or a number above 0 up to 1 (got %r)" % (kind, ", ".join(SIZES), a))
    if "color" in sp and not (isinstance(sp["color"], str) and re.match(HEX, sp["color"])):
        out.append('fx %s: "color" must look like "#ff3b30" (got %r)' % (kind, sp["color"]))
    for key in ("fade", "n", "size", "spread", "up", "stay", "seed", "ground"):
        if key in sp and (isinstance(sp[key], bool) or not isinstance(sp[key], (int, float))):
            out.append('fx %s: "%s" must be a number (got %r)' % (kind, key, sp[key]))
    if kind == "debris":
        if "on" not in sp and "pos" not in sp:
            out.append('fx debris needs "on": "<who>" or "pos": [x, y, z] (where it breaks)')
        if "pos" in sp and not (isinstance(sp["pos"], (list, tuple)) and len(sp["pos"]) in (2, 3)
                                and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in sp["pos"])):
            out.append('fx debris: "pos" must be [x, y] or [x, y, z] (got %r)' % (sp["pos"],))
        kd = sp.get("kind", "blocks")
        cols = kd if isinstance(kd, (list, tuple)) else [kd]
        if not cols or not all(isinstance(c, str) and (c in DEBRIS or re.match(HEX, c)) for c in cols) or \
                (isinstance(kd, (list, tuple)) and any(c in DEBRIS for c in cols)):
            out.append('fx debris: "kind" must be one of %s, a colour like "#8b5e3c" or a list of colours (got %r)'
                       % (", ".join(DEBRIS), kd))
        if "n" in sp and isinstance(sp["n"], (int, float)) and not 1 <= sp["n"] <= 60:
            out.append('fx debris: "n" must be 1-60 pieces (got %r)' % sp["n"])
        if "sfx" in sp and not (sp["sfx"] is False or isinstance(sp["sfx"], str)):
            out.append('fx debris: "sfx" must be a sound name or false (got %r)' % (sp["sfx"],))
    if kind == "glitch":
        if "shake" in sp and not isinstance(sp["shake"], bool):
            out.append('fx glitch: "shake" must be true or false (got %r)' % (sp["shake"],))
        if "sfx" in sp and not (sp["sfx"] is False or isinstance(sp["sfx"], str)):
            out.append('fx glitch: "sfx" must be a sound name or false (got %r)' % (sp["sfx"],))
    if kind == "crack":
        if "on" not in sp and "pos" not in sp:
            out.append('fx crack needs "on": "<who>" (the floor under them) or "pos": [x, y] (where the floor cracks)')
        if "pos" in sp and not (isinstance(sp["pos"], (list, tuple)) and len(sp["pos"]) in (2, 3)
                                and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in sp["pos"])):
            out.append('fx crack: "pos" must be [x, y] or [x, y, z] (z = the floor height; got %r)' % (sp["pos"],))
        if "size" in sp and isinstance(sp["size"], (int, float)) and not 0.2 <= sp["size"] <= 5:
            out.append('fx crack: "size" must be 0.2-5 (1 = about 2.5 studs across; got %r)' % sp["size"])
        if "sfx" in sp and not (sp["sfx"] is False or isinstance(sp["sfx"], str)):
            out.append('fx crack: "sfx" must be a sound name or false (got %r)' % (sp["sfx"],))
    return out


def problems(value, plan_level=False):
    """Plain-English problems with a plan's "fx" value ([] = fine). Does not look at times. plan_level: the plan's
    top-level "fx" (every beat), where only weather makes sense."""
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        return ['"fx" must be a list, like %s (got %r)' % (EXAMPLE, value)]
    out, seen = [], set()
    for k, sp in enumerate(value):
        if isinstance(sp, str):
            sp = {"type": sp}
        if not isinstance(sp, dict):
            out.append('fx entry %d must look like {"type": "snow", "amount": "light"} (got %r)' % (k + 1, sp))
            continue
        kind = sp.get("type")
        if "type" not in sp:
            out.append('fx entry %d has no "type" (have: %s)' % (k + 1, ", ".join(ALL_KINDS)))
            continue
        if not isinstance(kind, str) or kind not in ALL_KINDS:
            out.append("unknown fx type %r (have: %s)" % (kind, ", ".join(ALL_KINDS)))
            continue
        if kind in BEAT_KINDS:
            if plan_level:
                out.append("fx %s belongs on a beat, not at the plan's top level (only snow / rain go there)" % kind)
            else:
                out += _beat_problems(kind, sp)
            continue
        if kind in seen:
            out.append("fx %s is twice in the same beat: keep one" % kind)
        seen.add(kind)
        amount = sp.get("amount", "light")
        if not isinstance(amount, str) or amount not in AMOUNTS:
            out.append("fx %s: unknown amount %r (have: %s)" % (kind, amount, ", ".join(AMOUNTS)))
        for key in ("seed", "ground"):
            v = sp.get(key, 0)
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                out.append('fx %s: "%s" must be a number (got %r)' % (kind, key, v))
        if "seed" in sp and isinstance(sp["seed"], float) and sp["seed"] != int(sp["seed"]):
            out.append('fx %s: "seed" must be a whole number (got %r)' % (kind, sp["seed"]))
        if not isinstance(sp.get("ripples", True), bool):
            out.append('fx %s: "ripples" must be true or false (got %r)' % (kind, sp["ripples"]))
        for key in ("at", "until"):
            if key in sp and (isinstance(sp[key], bool) or not isinstance(sp[key], (int, float, str))):
                out.append('fx %s: "%s" must be a word like "w3" or seconds (got %r)' % (kind, key, sp[key]))
        for key in sp:
            if key not in KEYS:
                out.append("fx %s: unknown key %r (have: %s)" % (kind, key, ", ".join(KEYS)))
    return out


def add(S, spec, abs0=0.0, t0=0.0, t1=None):
    """Put one screen effect on the scene. t0 / t1: segment-local seconds (t1 None = to the end).
    Raises ValueError with a plain message when the entry is wrong."""
    if isinstance(spec, str):
        spec = {"type": spec}
    bad = problems([spec])
    kind = spec.get("type") if isinstance(spec, dict) else None
    if not bad and any(e.get("kind") == kind for e in S.effects):
        bad = ["fx %s is twice in the same beat: keep one" % kind]
    if not bad and t1 is not None and t1 <= t0 + 1e-6:
        bad = ['fx %s: "until" (%.2f s) is not after "at" (%.2f s): nothing would show' % (kind, t1, t0)]
    if bad:
        raise ValueError(bad[0])
    if t0 < SNAP:
        t0 = 0.0
    if t1 is not None and t1 > S.duration - SNAP:
        t1 = None
    kw = dict(amount=spec.get("amount", "light"), abs0=round(float(abs0), 5), seed=int(spec.get("seed", 7)),
              dur=None if t1 is None else t1 - t0, ground=float(spec.get("ground", 0.0)))
    if kind == "rain":
        kw["ripples"] = bool(spec.get("ripples", True))
    S.effect(t0, kind, **kw)


def _amount(kind, sp, default):
    a = sp.get("amount", default)
    return STRENGTH[kind][a] if isinstance(a, str) else float(a)


def add_beat(S, d, at, abs0=0.0):
    """One shake / flash / tint / vignette / debris entry (already checked) -> S. Raises ValueError (plain words)."""
    kind = d["type"]
    t0 = max(0.0, at(d["at"])) if "at" in d else 0.0
    if t0 >= S.duration:
        raise ValueError('fx %s: "at" (%.2f s) is after the beat ends (%.2f s)' % (kind, t0, S.duration))
    if kind == "shake":
        t1 = min(S.duration, at(d["until"]) if "until" in d else t0 + 0.35)
        if t1 <= t0 + 1e-6:
            raise ValueError('fx shake: "until" is not after "at": nothing would shake')
        S.fx_shakes = getattr(S, "fx_shakes", []) + [(t0, t1, _amount("shake", d, "medium"))]
        return
    if kind == "flash":
        S.effect(t0, "flash", color=d.get("color", "#ffffff"), peak=_amount("flash", d, "medium"), half=2.0, frames=8)
        return
    if kind == "glitch":            # idea from arnavbisht1115-cmyk's fork: the picture tears for a moment
        t1 = min(S.duration, at(d["until"]) if "until" in d else t0 + 0.3)
        if t1 <= t0 + 1e-6:
            raise ValueError('fx glitch: "until" is not after "at": nothing would glitch')
        k = _amount("glitch", d, "medium")
        S.effect(t0, "glitch", dur=round(t1 - t0, 4), strength=k, seed=int(d.get("seed", 11)))
        if d.get("shake", True):    # the camera takes the hit too: a short shake, smaller than a scream's
            S.fx_shakes = getattr(S, "fx_shakes", []) + [(t0, min(t1, t0 + 0.4), 0.6 * k)]
        snd = d.get("sfx", "ui_glitch")
        if snd:
            S.effect(t0, "sfx", name=snd, gain=0.45)
        return
    t1 = min(S.duration, at(d["until"])) if "until" in d else S.duration
    if kind in ("tint", "vignette"):
        if t1 <= t0 + 1e-6:
            raise ValueError('fx %s: "until" is not after "at": nothing would show' % kind)
        S.effect(t0, kind, dur=round(t1 - t0, 4) if "until" in d else None,    # None: to the cut, no fade out
                 fade=float(d.get("fade", 0.15)),
                 color=d.get("color", "#ff3b30" if kind == "tint" else "#000000"),
                 amount=_amount(kind, d, "medium"))
        return
    if kind == "crack":
        add_crack(S, t0, on=next((a for a in S.actors if a.name == d["on"]), d["on"]) if "on" in d else None,
                  pos=d.get("pos"), size=float(d.get("size", 1.0)), stay=d.get("stay"), seed=int(d.get("seed", 5)),
                  sfx=d.get("sfx", "crack"))
        return
    # debris
    if "on" in d:
        who = next((a for a in S.actors if a.name == d["on"]), None)
        if who is None:
            raise ValueError('fx debris: "on" %r is not in this beat (have: %s)'
                             % (d["on"], ", ".join(a.name for a in S.actors if not getattr(a, "extra", False))))
        b = who.bounds(t0, hair=0.0)
        pos = (b["head"][0], b["head"][1], (b["min"][2] + b["max"][2]) / 2)     # the middle of the body
    else:
        p = list(d["pos"])
        pos = (p[0], p[1], p[2] if len(p) > 2 else 1.0)
    kd = d.get("kind", "blocks")
    cols = list(kd) if isinstance(kd, (list, tuple)) else list(DEBRIS.get(kd, (kd,)))
    stay = d.get("stay")
    S.effect(t0, "debris", pos=tuple(round(v, 3) for v in pos), colors=cols, n=int(d.get("n", 14)),
             size=float(d.get("size", 1.0)), spread=float(d.get("spread", 1.0)), up=float(d.get("up", 1.0)),
             stay=None if stay is None else float(stay), seed=int(d.get("seed", 3)),
             ground=float(d.get("ground", 0.0)), until=round(S.duration - t0, 4))
    snd = d.get("sfx", DEBRIS_SFX.get(kd, "bodyfall") if isinstance(kd, str) else "bodyfall")
    if snd:
        S.effect(t0, "sfx", name=snd, gain=0.8)


def add_crack(S, t0, on=None, pos=None, size=1.0, stay=None, seed=5, sfx="crack"):
    """The floor cracks at t0 (render/sets.py _build_crack): jagged dark cracks race out from the spot in ~3 frames
    and stay to the end of the beat ("stay": seconds, then they fade). on: an Actor (the floor under their feet at
    t0) or a cast name; pos: [x, y] or [x, y, z] (z = the floor height, default 0). size 1 = ~2.5 studs across.
    Ground crack idea from sahilstha0007's fork (render/vfx.py), drawn here as real branching cracks."""
    if on is not None:
        if isinstance(on, str):
            raise ValueError('fx crack: "on" %r is not in this beat (have: %s)'
                             % (on, ", ".join(a.name for a in S.actors if not getattr(a, "extra", False))))
        x, y, z = on.value("root.x", t0), on.value("root.y", t0), 0.0
    else:
        p = list(pos)
        x, y, z = p[0], p[1], p[2] if len(p) > 2 else 0.0
    S.effect(t0, "crack", pos=(round(x, 3), round(y, 3), round(z, 3)), size=float(size), seed=int(seed),
             stay=None if stay is None else float(stay), until=round(S.duration - t0, 4))
    if sfx:
        S.effect(t0, "sfx", name=sfx, gain=0.75)


def apply_shakes(S, shots):
    """After the beat's shots exist: every queued shake goes on each camera that is live during it."""
    for t0, t1, k in getattr(S, "fx_shakes", []):
        cuts = sorted([(0.0, S.cam)] + list(S.cuts), key=lambda c: c[0])
        hi = shots.P["shake_x"][1]
        for j, (tc, cam) in enumerate(cuts):
            tn = cuts[j + 1][0] if j + 1 < len(cuts) else 1e9
            a, b = max(t0, tc), min(t1, tn)
            if b > a + 1e-6:
                shots.shake(cam, a, b, amp=hi * k, vamp=shots.P["shake_y"] * k, seed=int(t0 * 100) + 7)


def from_plan(S, value, at, abs0, plan_level=False):
    """plan_story: the beat's (or the plan's) "fx" value -> effects on S. Wrong entries are skipped and written to
    S.fx_problems (make_video.py check prints them with the beat's other problems). at: the beat's time reader.
    Shakes wait for the beat's cameras: call apply_shakes(S, shots) after the shots are made."""
    S.fx_problems = getattr(S, "fx_problems", [])
    bad = problems(value, plan_level)
    if bad:
        S.fx_problems += bad
        return
    for sp in value or []:
        d = {"type": sp} if isinstance(sp, str) else sp
        try:
            if d["type"] in BEAT_KINDS:
                add_beat(S, d, at, abs0)
            else:
                add(S, d, abs0=abs0, t0=at(d["at"]) if "at" in d else 0.0,
                    t1=at(d["until"]) if "until" in d else None)
        except ValueError as e:
            S.fx_problems.append(str(e))


def wanted(S):
    return any(e.get("kind") in KINDS for e in S.effects)
