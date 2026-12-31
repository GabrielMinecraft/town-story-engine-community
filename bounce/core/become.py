"""Turning one person into another character: plan verbs "become" / "unbecome" (idea #109, Odd One OUT).

    {"who": "grandma", "do": "become", "into": "dad", "at": "w3"}             a smoke poof: from w3 on she is drawn
                                                                              as dad's look, on her spot, in her pose
    {"who": "grandma", "do": "become", "into": "dad", "how": "creep", "dur": 1.5, "at": "w3"}
                                                                              the new look climbs from the feet up
    {"who": "grandma", "do": "unbecome", "at": "w9"}                          back to her own look (the same poof;
                                                                              "how": "creep" works here too)

"into" is a cast role of the plan (that role's look: "into": "dad" with "cast": {"dad": "red"} = red's look) or a
character's name (assets/avatars_classic/<name>). The person keeps their name: shots "on": "grandma" and later
verbs still mean her. The change carries into every later beat (she starts each one as dad) until an unbecome, or a
become back into her own look. A beat's "avatars" (that beat only) still wins for its own start.

No Blender here: plan_story builds the change (a stand-in body "<who>~<look>" that copies her every move, shown from
the word), tools/picture_check.py reads which characters are on screen ("char:<look>" evidence), and both share
starts() for what carries across the beats.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VERBS = ("become", "unbecome")
HOWS = ("poof", "creep")
CREEP_DUR = 1.2          # s: how long "creep" takes to climb from the feet to the head
CREEP_STEPS = (0.0, 0.45, 0.85)   # when (share of "dur") the legs, the body + arms and the head change; the same
#                                   as render/blender_render.py CREEP_AT
TWIN = "~"               # the stand-in body's name: "<who>~<look>"


def exists(look):
    """Is `look` a built character the renderer can draw?"""
    return bool(look) and re.match(r"^[a-z0-9_]+$", str(look)) is not None and any(
        os.path.isdir(os.path.join(ROOT, "assets", d, look)) for d in ("avatars_classic", "avatars"))


def look_of(plan, into):
    """"into" -> the character drawn: a cast role's look, else the name itself."""
    return (plan.get("cast") or {}).get(into, into)


def _order(v):
    """A rough time order for "at" without timings: "wN+x" ~ N + 2.6 x words, seconds ~ 2.6 words each."""
    if isinstance(v, (int, float)):
        return float(v) * 2.6
    m = re.match(r"w(\d+)\s*([+-]\s*[\d.]+)?$", str(v or "w0").strip())
    if not m:
        return 0.0
    return int(m.group(1)) + (float(m.group(2).replace(" ", "")) * 2.6 if m.group(2) else 0.0)


def changes(plan, b, i=0):
    """The beat's become / unbecome lines, in time order: [(do line, who, look)]. Raises ValueError in plain words."""
    out = []
    cast = plan.get("cast") or {}
    for d in b.get("do", []):
        if d.get("do") not in VERBS:
            continue
        who = d.get("who")
        if not isinstance(who, str):
            raise ValueError('beat %d %s: say "who" changes' % (i, d["do"]))
        how = d.get("how", "poof")
        if how not in HOWS:
            raise ValueError('beat %d %s %s: "how" is %s, not %r' % (i, d["do"], who, " or ".join(HOWS), how))
        if d["do"] == "unbecome":
            look = cast.get(who, who)
        elif not d.get("into"):
            raise ValueError('beat %d become %s: say "into" whom (a cast role or a character name)' % (i, who))
        else:
            look = look_of(plan, d["into"])
        if not exists(look):
            raise ValueError('beat %d %s %s: no character %r (assets/avatars_classic/%s): pick a cast role or a '
                             'built character' % (i, d["do"], who, look, look))
        out.append((d, who, look))
    return sorted(out, key=lambda x: _order(x[0].get("at", 0.0)))


def starts(plan):
    """The look each changed person carries into each beat: [{who: look}] per beat (only those not in their cast
    look). A beat's own "avatars" isn't in it (that's for that beat only; build_beat lets it win)."""
    cast = plan.get("cast") or {}
    state, out = {}, []
    for i, b in enumerate(plan.get("beats", [])):
        out.append(dict(state))
        for _d, who, look in changes(plan, b, i):
            if look == cast.get(who, who):
                state.pop(who, None)
            else:
                state[who] = look
    return out


def on_screen(plan, i, b=None, start=None):
    """Every character look in beat i: who is placed or acts, in the look they start in, plus each become's new
    look -> {"char:<look>", ...} (picture_check's evidence; a role name used as "into" counts too)."""
    b = plan["beats"][i] if b is None else b
    cast = plan.get("cast") or {}
    start = starts(plan)[i] if start is None else start
    who = set(b.get("place") or {}) | {d["who"] for d in b.get("do", []) if isinstance(d.get("who"), str)}
    ev = set()
    for n in who:
        ev.add("char:" + str((b.get("avatars") or {}).get(n, start.get(n, cast.get(n, n)))))
    for d, _who, look in changes(plan, b, i):
        ev.add("char:" + look)
        if d.get("into"):
            ev.add("char:" + str(d["into"]))
    return ev


def selftest():
    """No Blender: parses, carries into later beats, reverses, and the picture evidence sees the new look."""
    plan = {"cast": {"grandma": "grandma", "pop": "dad"}, "beats": [
        {"text": "a b c", "place": {"grandma": [0, 0, 0]},
         "do": [{"who": "grandma", "do": "become", "into": "pop", "at": "w1"}]},
        {"text": "d e f", "place": {"grandma": [0, 0, 0]}},
        {"text": "g h i", "do": [{"who": "grandma", "do": "unbecome", "at": "w1", "how": "creep"}]},
        {"text": "j k l", "place": {"grandma": [0, 0, 0]}}]}
    st = starts(plan)
    assert st == [{}, {"grandma": "dad"}, {"grandma": "dad"}, {}], st
    assert {"char:grandma", "char:dad", "char:pop"} <= on_screen(plan, 0), on_screen(plan, 0)
    assert on_screen(plan, 1) == {"char:dad"}, on_screen(plan, 1)
    assert on_screen(plan, 3) == {"char:grandma"}, on_screen(plan, 3)
    plan["beats"][1]["avatars"] = {"grandma": "mia"}           # "avatars" wins for its own beat only
    assert on_screen(plan, 1) == {"char:mia"} and starts(plan)[2] == {"grandma": "dad"}
    two = {"cast": {"g": "grandma"}, "beats": [{"text": "a b c d", "do": [
        {"who": "g", "do": "become", "into": "red", "at": "w3"}, {"who": "g", "do": "become", "into": "dad", "at": 0.2}]},
        {"text": "e"}]}
    assert starts(two)[1] == {"g": "red"}, "the later word wins, whatever the list order"
    for bad, why in (({"who": "g", "do": "become"}, "into"), ({"who": "g", "do": "become", "into": "nobody_x"}, "no "),
                     ({"who": "g", "do": "become", "into": "dad", "how": "melt"}, "how")):
        try:
            changes({"cast": {"g": "grandma"}}, {"do": [bad]})
            raise AssertionError("accepted %r" % bad)
        except ValueError as e:
            assert why in str(e), e
    print("become (starts, carry, back, picture evidence): ok")


if __name__ == "__main__":
    selftest()
