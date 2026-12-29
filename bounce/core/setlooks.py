"""A set's looks as plain data, without Blender: the looks a set lists, a beat's look in one canonical form, and a
short name for it that goes into file names (set pictures, set geometry).

    import setlooks
    setlooks.listed("maze_hall")      [("Default", {"base": "night"}, ""), ("v2", {"base": "night", "v2": True}, "v2"), ...]
    setlooks.norm("maze_hall", {"v2": True, "base": "night"})   {"base": "night", "v2": True}
    setlooks.slug("maze_hall", {"v2": True, "base": "dusk"})    "dusk-v2"  ("" = the set's own look)
    setlooks.dressing({"base": "dusk", "v2": True, "exposure": 0.2})    {"v2": True}  (keys that can add set pieces)

A set lists its looks in render/setlib/<set>.json, in the order the Assets page shows them (the set's own look always
comes first, as "Default"):

    "looks": {"dusk": "dusk", "v2": {"v2": true}, "v2 night overgrown": {"base": "night", "v2": true, "overgrown": true}}

Each value is what a beat's "look" takes (render/sets.py look_for): a look name, or a dict of look keys with an
optional "base" look name. The names are labels for the buttons; file names come from slug(), so a video that uses the
same look under no name (a beat's own {"base": "night", "v2": true, "overgrown": true}) finds the same pictures.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(os.path.dirname(HERE), "render")
SETLIB = os.path.join(RENDER, "setlib")
_LIGHT = None


def _setinfo():
    import sys
    sys.path.insert(0, HERE)
    import setinfo
    return setinfo


def default_base(set_name):
    """The set's own look name (setinfo "look"; render/sets.py SET_LOOK for the built-in ones)."""
    return str(_setinfo().get(set_name).get("look") or ("night" if str(set_name).endswith("night") else "day"))


def norm(set_name, look):
    """A beat's look (None, a name, or a dict with an optional "base") as {"base": name, key: value...}."""
    base = default_base(set_name)
    if look is None or look == "" or look == {}:
        return {"base": base}
    if isinstance(look, str):
        return {"base": look}
    if not isinstance(look, dict):
        return {"base": base}
    out = {k: v for k, v in look.items() if k != "base" and v is not None}
    out["base"] = str(look.get("base") or base)
    return out


def light_keys():
    """Every key the looks in render/sets.py LOOKS set (exposure, sun, haze, lamps, night...): light and grade, not
    set pieces. Read from the source, since render/sets.py needs Blender."""
    global _LIGHT
    if _LIGHT is None:
        try:
            s = open(os.path.join(RENDER, "sets.py"), encoding="utf8").read()
            s = s[s.index("LOOKS = {"):s.index("def look_for")]
            _LIGHT = set(re.findall(r"(?<![\w.])(\w+)=", s)) | set(re.findall(r'"(\w+)":', s))
        except (OSError, ValueError):
            _LIGHT = set()
        _LIGHT |= {"name", "base", "stable_background"}
    return _LIGHT


def dressing(look):
    """The keys of a look dict that can add or change set pieces (v2, overgrown, claw_marks, neighbour_clock,
    jars_empty...): everything that isn't light or grade. {} for a name or None."""
    if not isinstance(look, dict):
        return {}
    lk = light_keys()
    return {k: look[k] for k in sorted(look) if k not in lk and look[k] is not None}


def _part(k, v):
    if v is True:
        p = k
    elif v is False:
        p = "no_" + k
    else:
        p = "%s_%s" % (k, v)
    return re.sub(r"[^a-z0-9_]+", "_", str(p).lower()).strip("_") or "x"


def slug(set_name, look):
    """A short file-name-safe name for a look: "" for the set's own look, else its base (when it isn't the set's
    own) and its keys, sorted, joined by "-": "dusk-v2", "claw_marks-overgrown-v2"."""
    n = norm(set_name, look)
    parts = [] if n["base"] == default_base(set_name) else [_part(n["base"], True)]
    parts += [_part(k, n[k]) for k in sorted(n) if k != "base"]
    return "-".join(parts)


def label(set_name, look):
    """The look's name in the set's "looks" list, else words for it: "dusk, v2, overgrown" ("Default" = its own)."""
    s = slug(set_name, look)
    for lab, _lk, x in listed(set_name):
        if x == s:
            return lab
    return s.replace("-", ", ").replace("_", " ")


def listed(set_name):
    """[(label, look, slug)] for the set: its own look first ("Default"), then every look its setlib json lists
    under "looks" (a broken entry is skipped; two entries with the same slug are shown once)."""
    out, seen = [("Default", {"base": default_base(set_name)}, "")], {""}
    p = os.path.join(SETLIB, str(set_name) + ".json")
    try:
        looks = json.load(open(p, encoding="utf8")).get("looks") or {}
    except (OSError, ValueError):
        looks = {}
    if not isinstance(looks, dict):
        return out
    for name, lk in looks.items():
        if not isinstance(lk, (str, dict)):
            continue
        s = slug(set_name, lk)
        if s in seen:
            continue
        seen.add(s)
        out.append((str(name), norm(set_name, lk), s))
    return out


def parse(text):
    """A look from the command line: JSON ({"v2": true}), a name ("dusk"), or names and keys joined by "+"
    ("v2+dusk", "night+overgrown+v2"): a known look name becomes the base, the rest become keys set to true."""
    text = (text or "").strip()
    if text.startswith("{"):
        return json.loads(text)
    words = [w for w in re.split(r"[+,\s]+", text) if w]
    names = _look_names()
    out = {}
    for w in words:
        if w in names and "base" not in out:
            out["base"] = w
        else:
            out[w] = True
    if list(out) == ["base"]:
        return out["base"]
    return out


def _look_names():
    try:
        s = open(os.path.join(RENDER, "sets.py"), encoding="utf8").read()
    except OSError:
        return set()
    return set(re.findall(r'^\s{4}"(\w+)": dict\(', s, re.M)) | set(re.findall(r'^LOOKS\["(\w+)"\]', s, re.M))


def beat_looks(plan):
    """{set: [look, ...]} for every distinct look a plan's beats use each set with (by slug, in beat order)."""
    out, seen = {}, set()
    for b in (plan or {}).get("beats", []) or []:
        sn = b.get("set")
        if not sn:
            continue
        lk = b.get("look")
        key = (sn, slug(sn, lk))
        if key in seen:
            continue
        seen.add(key)
        out.setdefault(sn, []).append(lk)
    return out
