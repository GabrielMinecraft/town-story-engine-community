"""Picture check: does each beat STAGE what its line names? (house rule)

The vocabulary is bounce/core/picture_words.json. For every word of a beat's text that is in it, the beat must carry
one of the listed kinds of evidence (a set, a named prop, a held item, a verb, a face, a creature, a bus, a crowd).
Waivers: "not_shown": {"word": "why"} in the beat; every waiver is printed so the user sees it.

    problems, waivers, warnings = check_plan(plan_dict)
"""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
VOCAB = json.load(open(os.path.join(HERE, "..", "core", "picture_words.json"), encoding="utf8"))["entries"]
import sys  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "core"))
import propinfo  # noqa: E402
import become  # noqa: E402  (verbs become / unbecome: which looks are on screen)
RENDERABLE_HELD = set(propinfo.HAND)            # hand items the renderer builds (proplib + phone/camera)


def _evidence(b):
    ev = set()
    ev.add("set:" + b.get("set", ""))
    s = b.get("set") or ""                               # a night version is still that place: school_hall_night
    if s.endswith("_night") and s != "baseplate_night":  # satisfies "hallway" (idea from Taher640's fork)
        ev.add("set:" + s[:-6])
    for p in b.get("props", []):
        for nm in {p.get("name"), p.get("prop"), (p.get("prop") or "").split(":")[0] or None} - {None}:
            ev.add("prop:" + nm.lower())                 # "house_clock:mantel" also counts as prop:house_clock
            if p.get("prop") or p.get("kind") == "model" or p.get("model"):
                ev.add("model:" + nm.lower())
        if p.get("prop") in ("homework", "homework_desk"):
            ev.add("prop:homework")
        pth = p.get("path") or []                        # things falling out of the sky and landing
        if len(pth) >= 2 and len(pth[0]) > 4 and len(pth[-1]) > 4 and pth[0][4] - pth[-1][4] > 4:
            ev.update({"verb:drop", "verb:land", "prop:" + (p.get("name") or "").lower() + " falling"})
        if len(pth) >= 2:                                # a prop really in the air and travelling: it flies
            zs = [float(k[4]) if len(k) > 4 else 0.0 for k in pth]      # (a thrown ball, a paper plane; idea
            far = math.hypot(float(pth[-1][1]) - float(pth[0][1]), float(pth[-1][2]) - float(pth[0][2]))  # from
            if max(zs) - min(zs) > 0.6 or (far > 3.0 and max(zs) > 0.5):                   # Taher640's fork)
                ev.add("verb:fly")
    for d in b.get("do", []):
        v = d.get("do")
        ev.add("verb:" + str(v))
        if v == "hold":
            ev.add("held:" + d.get("item", "phone"))
            ev.add("held:" + str(d.get("item", "phone")).replace(":left", ""))   # "saucepan:left": in the left hand
            ev.add("held:" + str(d.get("item", "phone")).split(":")[0])   # "map_paper:v2:upside" = held:map_paper
            ev.add("held:*")
        if v == "selfie":
            ev.add("held:phone")
            if d.get("sink", 0.3):
                ev.add("verb:sink")
        if v == "photo":
            ev.add("held:" + d.get("item", "camera"))
        if d.get("face"):
            ev.add("face:" + d["face"])
        if v == "sit" and str(d.get("on", "")).startswith("swing"):
            ev.update({"verb:swing", "prop:swing"})
        if v == "sleep":
            ev.update({"verb:lie", "face:sleep"})
        if v in ("eat", "give") and d.get("item"):
            ev.add("held:" + d["item"])
            ev.add("held:" + str(d["item"]).split(":")[0])   # lib options, like a placed prop's ("map_paper:v2")
            ev.add("held:*")
        if v == "ride":
            ev.add("prop:bike")
        if v == "drive":                                 # moves/use.py drive: the car prop, everyone seated in it
            ev.update({"prop:car", "verb:sit"})
        if v == "grey" and float(d.get("to", 1)) > 0:    # the colour drains out of someone
            ev.add("grey")
        if v == "bug":                                   # cooties stages: 0-1 spots, 2 antennae, 3 wings
            st = float(d.get("to", 1))
            ev.update({"bug:spots"} | ({"bug:antennae"} if st >= 2 else set()) | ({"bug:wings"} if st >= 3 else set()))
        if v == "draw":
            ev.update({"held:" + d.get("item", "marker"), "held:*"})
        if v == "scoop":
            ev.update({"verb:carry", "held:*"})
        if v == "sneeze" and (d.get("blow") or d.get("launch")):   # blown through the air by the sneeze
            ev.update({"verb:fly", "verb:launch"})
        if v == "wear":
            ev.update({"worn:" + d.get("item", "fancy_hat"), "worn:*"})
        if v == "belly_slide":                           # the trip + slide (and off the pier)
            ev.update({"verb:fall", "verb:slide", "verb:trip"} | ({"fx:splash"} if d.get("plunge") else set()))
        if v == "shove":
            ev.add("verb:push")
        if v == "fling":                                 # thrown through the air (and landing)
            ev.update({"verb:fly", "verb:launch"} | (set() if d.get("land") == "none" else {"verb:land"}))
        if v == "stone" and float(d.get("to", 1)) > 0:   # turning to stone
            ev.add("stone")
        if v == "knock" and d.get("item", "wooden_spoon"):
            ev.update({"held:" + d.get("item", "wooden_spoon"), "held:*"})
        if v == "shave":                                 # hair kit: clippers in hand, the target ends up bald
            ev.update({"held:" + d.get("item", "clippers"), "held:*", "verb:bald", "hair:state"})
        if v == "hair":
            ev.add("hair:state")
        if v == "size" and float(d.get("to", 2.0)) >= 1.5:   # grown giant (verb size)
            ev.add("size:giant")
    for _n, items in (b.get("outfit") or {}).items():    # worn all beat (scarf, boots, skates; samjennings975-oss's fork)
        ev.update({"worn:" + str(it).split(":")[0] for it in items} | {"worn:*"})
    for _n, hs in (b.get("hair") or {}).items():         # hair kit state at the beat start
        if hs.get("hairs", 0):
            ev.add("hair:state")
        if hs.get("bald", 0):
            ev.update({"verb:bald", "hair:state"})
    if any("bald" in str(av) for nm, av in (b.get("_cast") or {}).items()   # a bald character (a recipe named "..._bald")
           if nm in set(b.get("place", {})) | {d.get("who") for d in b.get("do", [])}):
        ev.add("verb:bald")
    for fd in b.get("followers", []):                    # a crowd copying an action (pinching, whispering...)
        if fd.get("loop"):
            ev.add("verb:" + fd["loop"])
    for _n, st in (b.get("bugs") or {}).items():
        st = float(st)
        if st > 0:
            ev.update({"bug:spots"} | ({"bug:antennae"} if st >= 2 else set()) | ({"bug:wings"} if st >= 3 else set()))
    if b.get("flying"):
        ev.add("verb:fly")
    if b.get("signs"):
        ev.add("sign")
    if b.get("splashes"):
        ev.add("fx:splash")
    if b.get("gusts"):                                   # wind streaks + leaves
        ev.add("fx:gust")
    if any(float(v) > 0 for v in (b.get("stone") or {}).values()):
        ev.add("stone")
    if any(float(v) > 0 for v in (b.get("grey") or {}).values()) or b.get("world_grey") is not None:
        ev.add("grey")                                   # drained of colour (plan_story grey / world_grey)
    for tk in b.get("turkeys", []):
        style = str(tk.get("style", "turkey"))
        ev.add("creature:" + style)
        ev.add("creature:" + style.partition(":")[0])
        opts = style.split(":")[1:]
        if "cry" in opts:                                # the crying giant
            ev.update({"face:cry"})
        if "sleep" in opts:
            ev.update({"face:sleep"})
        pks = [v for _w, v in tk.get("pitch_keys", [])]
        if pks and pks[0] < -45 and abs(pks[-1]) < 10:  # lying on its back -> upright: it sat up (the hill sat up)
            ev.update({"verb:sit", "verb:stand"})
        elif any(abs(v) > 45 for v in pks):              # a creature toppling over (the giant trips)
            ev.update({"verb:fall", "verb:trip"})
        if tk.get("walk"):                               # a creature walking counts as walking (the Gatekeeper)
            ev.update({"verb:walk", "verb:run"} if tk.get("speed", 5.5) > 7 else {"verb:walk"})
        if style.partition(":")[0] in ("beetle", "ladybug", "firefly", "cootie", "queen"):  # (dog is not a bug)
            ev.add("creature:bug")
    for tt in ([b["tether"]] if isinstance(b.get("tether"), dict) else b.get("tether") or []):   # tethers (ropes)
        ev.update({"tether", "prop:rope"} | ({"tether:snap", "verb:snap"} if tt.get("snap") is not None else set()))
    if b.get("contacts"):                                # staged touches (a pose holding someone: a grab)
        ev.add("contact")
    if b.get("chain") or any(d.get("do") == "grab_ankle" for d in b.get("do", [])):
        ev.update({"chain", "verb:grab", "verb:grab_ankle", "verb:hold"})
        if isinstance(b.get("chain"), dict) and b["chain"].get("fall") is not None:   # the whole chain drops
            ev.update({"verb:fall", "verb:drop"})
    for tk in b.get("turkeys", []):                      # a creature dropping out of the sky (z keys going down)
        zk = [v for _w, v in tk.get("z_keys", [])]
        if len(zk) >= 2 and zk[0] - zk[-1] > 3:
            ev.update({"verb:fall", "verb:drop", "verb:land"})
    if b.get("bus") is not None or b.get("parked_bus"):
        ev.add("bus")
    ev |= set(b.get("_chars") or ())                     # "char:<look>": every character on screen, in the look
    #                                                      they wear (core/become.py: become carries into later beats)
    life = b.get("life", [0, 0])
    if not isinstance(life, (list, tuple)):              # "auto": a cleared crowd, not a guaranteed one
        life = [0, 0]
    if b.get("followers") or (life and sum(life) >= 6):
        ev.add("crowd")
    return ev


def _words(text):
    return [w for w in re.findall(r"[a-z][a-z'\-]*", text.lower())]


def check_beat(b):
    """-> (missing [(word, need)], waived [(word, why)], warnings [str])"""
    ev = _evidence(b)
    words = set(_words(b["text"]))
    waive = {k.lower(): v for k, v in (b.get("not_shown") or {}).items()}
    missing, waived, warn = [], [], []
    for e in VOCAB:
        hits = words
        if e.get("ignore_phrases"):                      # an entry can skip senses that aren't its thing: regexes,
            t_ = b["text"].lower()                       # e.g. "steps forward" is walking, not stairs (idea from
            for pat in e["ignore_phrases"]:              # Taher640's fork)
                t_ = re.sub(pat, " ", t_)
            hits = set(_words(t_))
        hit = next((w for w in e["words"] if w in hits), None)
        if hit is None:
            continue
        ok = any(all(part in ev for part in need.split("+")) for need in e["need"])
        if ok:
            continue
        key = next((w for w in e["words"] if w in waive), None)
        if key:
            waived.append((hit, waive[key]))
        else:
            missing.append((hit, " or ".join(e["need"])))
    for d in b.get("do", []):
        if d.get("do") == "hold" and propinfo.base(d.get("item", "phone")) not in RENDERABLE_HELD:   # "alarm_clock:7:40"
            warn.append("held item %r is not built in the renderer yet (only %s)" % (d.get("item"), sorted(RENDERABLE_HELD)))
    for p in b.get("props", []):
        if p.get("name") and not (p.get("prop") or p.get("kind") == "model" or p.get("model")):
            warn.append("prop %r is a plain box (looks like a placeholder)" % p["name"])
    return missing, waived, warn


def check_plan(plan):
    out = []
    try:
        starts = become.starts(plan)                     # who wears which look as each beat starts
    except ValueError:                                   # a bad become: plan_story reports it when check builds
        starts = None
    for i, b in enumerate(plan["beats"]):
        try:
            chars = become.on_screen(plan, i, start=starts[i]) if starts else set()
        except ValueError:
            chars = set()
        m, w, x = check_beat(dict(b, _cast=plan.get("cast", {}), _chars=chars))   # _cast: a bald avatar = "bald"
        out.append((i, m, w, x))
    return out


if __name__ == "__main__":
    import sys
    p = json.load(open(sys.argv[1], encoding="utf8"))
    bad = 0
    for i, m, w, x in check_plan(p):
        for word, need in m:
            bad += 1
            print("beat %2d PICTURE: line says %r but the beat stages none of: %s" % (i, word, need))
        for word, why in w:
            print("beat %2d waived %r: %s" % (i, word, why))
        for s in x:
            print("beat %2d warn: %s" % (i, s))
    print(bad, "picture problem(s)")
