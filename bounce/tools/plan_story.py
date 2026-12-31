"""Automatic staging: plan.json (beats: line, place, marks, actions, optional shots) -> animated segments.

The render tools read a clip's plan.json with load_clip() and never run the folder's story.py; make_video.py still
writes this stub there (the dashboard looks for it; a clip without plan.json can have its own):

    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
    import plan_story
    FPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))

plan.json
{
  "cast": {"leo": "red", "mia": "mia"},                 role -> avatar (assets/avatars_classic/<avatar> preferred)
  "hook": "NOBODY CAN LIE",   optional: the rule as a big yellow banner near the top through the first beat, or
                              {"text", "until": seconds | "wN" (word N of the script), "color": "#hex"} (post.py)
  "beats": [
    {"text": "In this world, when you fall for someone, you literally fall.",   exact script words, in order
     "set": "school_front",                                                     render/sets.py, sets_school, setlib
     "place": {"leo": [-7, 0.5, -90], "mia": [9, -1.5, 90]},                    x, y, yaw (yaw 0 faces the camera +y)
     "do": [{"who": "leo", "do": "run", "to": [-0.5, 0.5], "at": "w0"},
            {"who": "leo", "do": "face", "face": "love", "at": "w5"},
            {"who": "leo", "do": "fall", "at": "w9"}],                          fall: the IMPACT lands at that word
     "shots": [{"at": "w0", "on": "leo", "size": "medium", "height": "chest", "az": 45, "follow": true}],  optional
                (over-the-shoulder: {"at": "w3", "on": "mia", "over": "leo", "side": "right"}; optional
                 "ots_size" 0.3-0.7, "ots_lateral" studs to the side (default 0.9), "ots_height")
     "life": [4, 2],            extras: walkers, idle groups (default from the set; [0, 0] = nobody; "auto" = the set's
                               default minus any extra whose route would bump the cast or a creature)
     "seed": 18,                optional: the extras' random seed (default: the beat number), to reshuffle who walks
                               where without moving the beat (ypv6wbr4mt-a11y's fork)
     "bus": "w2",               a school bus passes behind (school_front)
     "sfx": [["sparkle", "w5", 0.5]],   [name, when, gain] or [name, when, gain, seconds] (trims long sounds)
     "music": "musicbox",       #99: the music changes when this beat starts and stays changed until another beat
                                changes it: any plan-level "music" value (library, bed, upbeat, musicbox, off, a
                                track's path); "off" = silence from here. {"to": "upbeat", "at": "w3", "fade": 0,
                                "from": 12.0}: at = when in the beat (seconds or a word), fade = crossfade seconds
                                (default 0.6; 0 = a hard cut), from = start that far into the track (default: its start)
     "fx": [{"type": "snow", "amount": "light"}],   weather: snow | rain, amount light | medium, optional "at" /
                                "until"; also once at the plan's top level for every beat ([] = none). Per beat
                                also (any number): shake, flash, tint, vignette and debris ({"type": "debris", "at":
                                "w5", "on": "leo" | "pos", "kind": "wood"}: chunky blocks burst, bounce, settle);
                                keys and amounts in core/fx.py. Test: scenes/beatfxtest.py
     "signs": [{"text": "3 DAYS", "over": "leo", "show": "w2", "hide": "w6", "color": "#facc15", "size": 1.0}],
                                a 3D sign in the set ("over" a head or "pos": [x, y, z]; "yaw", "follow"); add
                                "screen": true | "top" | "middle" | "bottom" | [u, v] for a SCREEN sign drawn on the
                                finished frames by tools/post.py (never hidden or cropped; with "over" it rides above
                                that head on screen, "lift" studs higher, and waits while that person is out of shot;
                                overlapping ones stack, first listed wins; check skips them). Test:
                                scenes/screensigntest.py
     "look": "hall_night",      optional look override
     "caption_y": 0.86,         this beat's spoken captions sit 86 % down the frame instead of 61 %, off a face or a
                                sign (0.1-0.92; a caption goes by the beat it starts in; the watermark is at 0.77-0.8,
                                so 0.86+ or 0.7- clears it; samjennings975-oss's fork)
     "touch_ok": {"kai~nia": "they hug"},   contact on purpose: `make_video.py check --through` lists it, not a problem
     "lightshow": [{"kind": "flicker", "at": "w3", "until": "w8", "depth": 0.8}],   the set's lamps stutter; "off"
                                ("level": 0.2) dims them; "alarm" ("pos": [[x, y, z], ..], "energy", "rate") pulses
                                red lamps (render/lightshow.py; ypv6wbr4mt-a11y's fork)
     "lights": [{"pos": [-9, -8, 7], "energy": 600, "color": "#ffd9a0", "radius": 1.0, "shadow": true, "at": "w2",
                "until": "w9"}],   extra plain point lamps (only pos is needed; at / until = on only then): light a
                                spot the set's lamps miss, e.g. a palm on a night wall (a lightshow doesn't dim them)
     "confetti": [{"at": "w0", "area": [-6, -4, 6, 4], "z": 14, "n": 120, "dur": 3}],   paper bits flutter down
                                ("colors": ["#hex", ..]; ypv6wbr4mt-a11y's fork)
     "fade_out": 0.9, "fade_in": 0.6 | [0.4, 0.6]   the beat's last 0.9 s sinks to black / it comes up from black
                                (after a 0.4 s wait); done on the finished frames by story_render (ypv6wbr4mt-a11y)
     "faces": {"mom": "sad_soft"},  the face at the start of the beat
     "lying": {"mom": [x, y, z, yaw]},  already lying there on her back, breathing (z 2.5 = on a bed)
     "elevated": {"theo": 11.25},  stands this many studs up all beat (a 2nd-floor window, a balcony)
     "avatars": {"noah": "noah_rune"},  another avatar for this beat only (a transformation; extras avoid it too)
     "faded": {"mia": 0.75},    starts see-through (1 = gone); verbs "fade" {"to", "dur"} / "unfade" {"dur"}
     "grey": {"mom": 1},        starts drained of colour; verbs "grey" {"to", "dur"} / "color" {"to", "dur"}
     "aura": {"leo": "rage"},    a glowing energy field around them: rage calm gold dark toxic ice or "#hex"; or
                                {"color", "at", "until", "fade": 0.25} to flare up / die down on words
     "world_grey": 1}           the set, props, extras and sky drained of colour (the cast keep theirs unless "grey");
                                or keys [["w3", 0, 1.5]] = colour floods back from word 3 over 1.5 s (a list starts
                                grey; a leading number sets the start: [0, ["w5", 1, 2]] drains from word 5)
  ]
}

"at": "wN" = start of the beat's N-th word (0-based), "wN+0.3" / "wN-0.2" offsets, or seconds from the beat start.
Verbs: walk run scurry carry (to [x,y], "stop": false keeps walking), fall (face, direction), fall_back,
drop (height: falls out of the sky, impact at "at"), sink (to/by, slam), pop (out of the floor), slide (dist, after a fall), backwards (dist, dur), get_up,
help_up (target), jump (dx, dy, height), hop, pose (pose, face), look (turn, nod), nod, shock, wave (side, cycles: 2),
point (xy), face (face), turn (yaw), alive (until), hide, show, sfx (name, gain), hold (item), sit (on), stand,
kneel (until, depth 0-1, already: down on one knee before the beat starts),
appear (teleport in), vanish (gone), lie, sleep (on: bed), eat (item, until), ride (to, until), drive (riders, to,
until, name, yaw: an open-top car with the driver and up to 3 riders seated in it; no "to" = parked), give (to,
item), fade / unfade, grey / color. See STORY_PIPELINE "Using the set".
Sneeze kit: sneeze (size, windup, blow, up, land stand|fall|sit, z, launch), whisper (to, until), pinch (on,
until), beg, wear (item: a hat on the head, until). Followers can "loop": "pinch" / "whisper" / "beg".
Belly-slide kit: belly_slide (to, dur, backward, prone, ease, stop, get_up, z, plunge: trip + slide on the belly, off a
pier into the sea), shove (target, dist), loop kinds "beg" / "knuckles"; beat "splashes": [[x, y, z, at, size]].
Knock and fling kit: knock (until | n, item), fling (to, z, height, dur, spin, land, from); beat "perch": {name: z},
"in_fist": {name: {"id", "from", "until", "dz", "dx", "dy"} or a list of them}; creature "pitch_keys" / "yaw_keys" /
"z_ease" (see STORY_PIPELINE). Shots: "cam": {"pos", "look", "fov"} = an exact camera; "fov" / "el" / "side".
Shush kit: shush (times, until, big, hand: finger at the lips, a puff + "shh" per time; big = a blast), kick with
"stand": true (a standing soccer kick at "at").
Bedtime kit: kick (until, big: kicking legs while lying down, one huge kick at "big"), throw (item, windup: release
at "at"; fly the item with a prop path), tuck (lean over a bed, tuck in, stand up); creature "queen[:open][:sleep][:blanket]".
Wind and stone kit: stone (to 0..1, dur: gray from the feet up; beat "stone": {name: level}), crack (face: a stuck
face cracks free); beat "gusts": [{"at", "pos", "dir", "dur", "width", "len", "n", "leaves"}]; lib prop "spin":
[[t, revs/s]] (giant_fan blades).
Stomp and clap kit: stomp (n, up: fists down, a leg kicks up and slams down at "at" with a thud + dust; up = frozen with
the leg raised), clap (until: clapping, a clap sound per meet).
Chain and tether kit: grab_ankle (of, hand: "one", until: hang from someone's ankles), let_go, scoot (to: a seated slide
to couch_l / couch_m / couch_r), fly "ease": "in"; beat "chain": [top, ..., bottom] or {"order", "anchor", "swing",
"sway", "fall", "floor", "hands"}, "tether": {"from", "to", "len", "snap", "thick"} (a rope that snaps), gusts
"toward": creature id | [x, y, z] (+ "sputter"); plan top level "scales": {"bea": 0.8}. See STORY_PIPELINE.
Clock kit: lib prop "prop": "house_clock[:cracked|:mantel|:pendulum]" + "time": "7:40" (or the time
in the name, "house_clock:7:40"; also alarm_clock, microwave, wristwatch[:digital]): 12:00 glows red, 7:40 warm white,
other times plain; "hands_keys": [["w3", "12:00", 1], [t, "7:40", 2, dur]] spins the hands clockwise (+ extra turns,
ease-out) to land at t, the dial / digits switch on that frame, a click; "shake": ["w5"] a bong shudder.
Sleepover kit: snore (times, every, gain, pos | z/dx: a snore sound + floating Zzz letters), pour (on, item: tips
a drink over someone), pull (on, until: grabs someone's arms and tugs).
Body kit (ported from deividolivera219-tech's fork, 2026-12-22): buff / thin (to: 1 = a muscly giant, 0 = normal,
-1 = skinny as a stick; dur, sound, dust), pants_down / pants_up (shorts at the ankles, boxers on show), abs (to: a
six-pack), balloons (n: stuffed under the shirt), pop_balloons (to, every: they burst one by one), rip (the shirt
tears at the shoulders), float_away (to [dx, dy], h, dur: drifts off like a bag in the wind); beat "body":
{name: {"buff": -1, "pants": 1, "abs": 1, "balloons": 4}} = the start state.
Fight kit (moves/fight.py, adapted from sahilstha0007's fork, 2026-12-23; kid-safe cartoon fighting, every strike
LANDS at "at"): punch (target, kind: jab | uppercut, hand: r | l, result: hit | knock | block | dodge | none, dist,
side, guard: settle into a guard after, shake: false = no camera shake, smear: false = no motion arc on an uppercut /
kick, crack: true = the floor cracks under the target, dip: false = the music keeps playing through a big hit),
kick with "high": true (a roundhouse; same
target / result keys), guard (until, style: box | brawler: fists up, bouncing), dodge (side: left | right | back),
block (until, from), stagger (from: who | [x, y], power), knockback (from, dist: a crouched skid back with dust),
double_take (target: who | [x, y]: glance, look away, whip back at "at" with a shock face); loop kind "talk";
watch (target: "creature:<id>" | "prop:<name>" | "actor:<name>", until: head + shoulders follow it). A shot
{"track": same refs, "az", "el", "distance", "reveal": {"at", "until", "who"}} travels with it (camera/tracking.py,
from IpYosh's fork; STORY_PIPELINE "Tracking shots").
From samjennings975-oss's fork (2026-12-23): skate (path [[x, y], ...], until, style pro | wobbly, trail: skate
marks), laugh (until, big), erase (part: "Left Arm": the end of that limb is rubbed out); beat "outfit": {"man":
["scarf:#c0392b", "skates"]} (also plan-wide; scarf, boots, skates, hat), "lead": 1.5 (the beat starts that long
before its first word); creatures fish / donkey / doodle_dog / stickman / dragon / potato_cat take "talk": [["w3",
"w9"]] (jaw flaps), "donkey" takes "acts" (moves/donkey_moves.py) and shots can be "on" its id; "pigeon:hat".
Fork review round 2 (2026-12-25, STORY_PIPELINE): sidestep (to [x, y] | x, dur), swap (with), freeze (until,
sound) / unfreeze and beat "frozen": [names], tremble (until, amp, face), drop "feet": true, turn "dur" / "steps"
(+ "side": "r"), pose "dur", poses "bow" / "strain"; beat "sun_az", "dof", "bus_y" / "bus_speed"; shot "width", height
"raised"; followers "face_at" / "face_step"; plan / beat "mirror": "dark", plan "fps", beat "cut_ok" (check
--continuity), prop "clear": true (see-through: never blocks a shot).
Become (#109, core/become.py): become (into: a cast role or a character name, how: poof | creep, dur: a smoke poof,
or the new look climbing from the feet up; drawn as that character on the same spot from the word, and in every later
beat) / unbecome (back to the cast look, same "how"). A stand-in body "<who>~<look>" copies every move; the person
keeps their name for shots and verbs, and check judges the body that shows.
Actors with no actions in a beat stay alive (breathing). Shots: omitted -> automatic coverage (a cut every
<= 2.2 s, size/angle variety, follow on walkers, a low kick shot on every fall, a punch on reactions).
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim  # noqa: E402
import walk as W  # noqa: E402
import jump as J  # noqa: E402
import fall as FL  # noqa: E402
import sit as SI  # noqa: E402
import act as A  # noqa: E402
import shots as C  # noqa: E402
import tracking  # noqa: E402  (camera/tracking.py: "track" shots, verb "watch")
import shot_check  # noqa: E402  (auto shots: skip an angle check would fail)
import crowd  # noqa: E402
import setinfo  # noqa: E402
import propinfo  # noqa: E402
import use as U  # noqa: E402
import donkey_moves as DK  # noqa: E402
import extra_arms as XA  # noqa: E402
import style_smooth  # noqa: E402
import chain as CH  # noqa: E402
import fight as FT  # noqa: E402
import become as BC  # noqa: E402  (core/become.py: verbs become / unbecome, the look carried across beats)

F = anim.F30
FPS = 24
DEFAULT_FPS = 24


def plan_fps(p):
    """A plan's frame rate: env STORY_FPS, else plan.json "fps" (12-60, e.g. 30 or 60 for smoother motion: the
    animation is sampled in continuous time, so any rate works; renders take about rate/24 times as long), else 24."""
    v = os.environ.get("STORY_FPS") or (p or {}).get("fps") or DEFAULT_FPS
    try:
        v = int(v)
    except (TypeError, ValueError):
        raise SystemExit("plan \"fps\" must be a whole number (24, 30, 60), got %r" % (v,))
    if not 12 <= v <= 60:
        raise SystemExit("plan \"fps\" must be 12-60, got %d" % v)
    return v
AUTO = [("medium", "chest", 20), ("wide", "chest", -35), ("close", "chest", 10), ("medium", "high", 55),
        ("medium", "ground", -50), ("wide", "high", 120), ("close", "chest", -25)]
# verbs that make someone the one to watch: an automatic close-up shows them, not the first cast member (xuz24's fork)
ACTING = {"whisper", "shush", "point", "wave", "laugh", "beg", "nod", "shock", "pose", "double_take", "clap",
          "stomp", "pinch", "high_five", "hug", "give", "sneeze", "eat", "selfie", "photo"}


def _words(text):
    return [w for w in text.split() if w.strip()]


def _norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


class Plan:
    def __init__(self, clip):
        self.clip = clip
        self.p = json.load(open(os.path.join(clip, "plan.json"), encoding="utf8"))
        global FPS                                     # frames per second: env STORY_FPS, else plan "fps", else 24
        FPS = plan_fps(self.p)                         # (kietsmall161203-arch's fork); never the last clip's rate
        tp = os.path.join(clip, "timings.json")
        self.tm = json.load(open(tp)) if os.path.exists(tp) else None
        self._time_beats()

    def _time_beats(self):
        beats = self.p["beats"]
        if self.tm:
            words, times = self.tm["words"], self.tm["times"]
            dur = self.tm["duration"]
        else:                                    # no voice yet: 2.6 words per second placeholder timing
            words = [w for b in beats for w in _words(b["text"])]
            times = [[i / 2.6, (i + 1) / 2.6] for i in range(len(words))]
            dur = len(words) / 2.6 + 0.5
        k = 0
        for b in beats:
            bw = _words(b["text"])
            b["_wt"] = []
            for w in bw:
                # tolerate small mismatches: search forward a few words for the same word
                j = k
                while j < min(len(words), k + 4) and _norm(words[j]) != _norm(w):
                    j += 1
                if j >= len(words) or _norm(words[j]) != _norm(w):
                    j = min(k, len(words) - 1)
                b["_wt"].append(times[j][0])
                k = j + 1
        for i, b in enumerate(beats):
            # "lead": 1.5 = the beat starts this long before its first word (action before the line; samjennings975-oss's fork)
            t0 = 0.0 if i == 0 else b["_wt"][0] - b.get("lead", 0.0)
            t1 = beats[i + 1]["_wt"][0] - beats[i + 1].get("lead", 0.0) if i + 1 < len(beats) else dur
            b["_t0"], b["_t1"] = t0, t1
        self.duration = dur

    def segments(self):
        return [("b%02d" % i, b["_t0"], b["_t1"], b.get("set", "baseplate"), None) for i, b in enumerate(self.p["beats"])]


def frames_of(t0, t1):
    return int(round(t0 * FPS)), int(round(t1 * FPS))


MUSIC_FADE = 0.6                  # s: a beat "music" change's default crossfade (#99)
MUSIC_KEYS = ("to", "at", "fade", "from")


def music_change(i, v, at):
    """Beat "music" (#99) -> (t, "music", {to, fade, start}): the beat's music change, its time segment-local like
    any cue (`at`), checked here. music_changes() collects them for music.json; audio_tools/mix.py plays them."""
    if isinstance(v, str):
        v = {"to": v}
    if not isinstance(v, dict) or not isinstance(v.get("to"), str) or not v["to"].strip():
        raise ValueError('beat %d "music": a choice (library, bed, upbeat, musicbox, off or a track\'s path), or '
                         '{"to": ..., "at": ..., "fade": ..., "from": ...}' % i)
    bad = sorted(set(v) - set(MUSIC_KEYS))
    if bad:
        raise ValueError('beat %d "music": unknown key(s) %s (use %s)' % (i, ", ".join(bad), ", ".join(MUSIC_KEYS)))
    try:
        fade, start = float(v.get("fade", MUSIC_FADE)), float(v.get("from", 0.0))
    except (TypeError, ValueError):
        raise ValueError('beat %d "music": "fade" and "from" are seconds' % i)
    if fade < 0 or start < 0:
        raise ValueError('beat %d "music": "fade" and "from" can\'t be negative' % i)
    return at(v.get("at", 0)), "music", dict(to=v["to"].strip(), fade=fade, start=start)


def music_changes(clip):
    """#99: every beat "music" change of a clip as [[t, to, fade, start], ...] in whole-video seconds, read from
    plan.json and timings.json only (no beat is built), on the same frame-aligned times a built beat's effects use.
    story_render writes them to music.json at every mix, so a change needs only "Captions & mix again", not a
    render; check lists them."""
    plan = Plan(clip)
    out = []
    for i, b in enumerate(plan.p["beats"]):
        if b.get("music") is None:
            continue
        T0 = frames_of(b["_t0"], b["_t1"])[0] / FPS
        t, _, kw = music_change(i, b["music"], lambda v, b=b, T0=T0: _at(b, v, T0))
        out.append([round(T0 + t, 3), kw["to"], kw["fade"], kw["start"]])
    return sorted(out, key=lambda m: m[0])


def _at(b, v, T0):
    """'wN[+-x]' or seconds-from-beat-start -> segment-local seconds.
    The segment starts on a whole frame (T0) but the beat at its exact time (_t0), up to half a frame later: a cue
    within half a frame of the start snaps to 0, or "at": 0 faces / held items / poses missed frame 1 (it showed the
    default face, empty hands) and popped in on frame 2."""
    if isinstance(v, (int, float)):
        r = b["_t0"] - T0 + v
    else:
        m = re.match(r"w(\d+)\s*([+-]\s*[\d.]+)?$", str(v).strip())
        if not m:
            r = b["_t0"] - T0
        else:
            i = min(int(m.group(1)), len(b["_wt"]) - 1)
            off = float(m.group(2).replace(" ", "")) if m.group(2) else 0.0
            r = b["_wt"][i] - T0 + off
    return 0.0 if r < 0.5 / FPS else r


# ------------------------------------------------------------------ story helpers (segment-local times)

def fall_now(S, a, t, face=None, direction=1):
    """face: shown just before the trip (the fall then swaps to its own scream/shock face). None keeps the current
    face. (It used to default to "love", which flashed heart eyes for one frame on every plain fall.)"""
    t0 = t - 5 * F
    if face:
        a.face(t0 - F, face)
    W.release(a, t0 - F)
    FL.trip_fall(a, t0, direction=direction, scene=S)


def drop_from(a, s, e, h):
    @a.layer
    def fn(actor, t):
        if t <= s:
            return {"root.z": h}
        if t >= e:
            return {}
        u = (t - s) / (e - s)
        return {"root.z": h * (1 - u * u)}


def hop_in(a, s, e, h):
    """Only between s and e: starts h studs up and lands (teleport arrival)."""
    @a.layer
    def fn(actor, t):
        if t < s or t >= e:
            return {}
        u = (t - s) / (e - s)
        return {"root.z": h * (1 - u * u)}


def slide(a, s, dist, dur=0.45):
    @a.layer
    def fn(actor, t):
        if t <= s:
            return {}
        u = min(1.0, (t - s) / dur)
        d = dist * (1 - (1 - u) ** 3)
        yaw = math.radians(actor.value("root.yaw", t))
        return {"root.x": -math.sin(yaw) * d, "root.y": math.cos(yaw) * d}


def sidestep(a, s, x, y, dur=0.6):
    """One big step to (x, y) without turning (sideways, or a half step back): the near leg reaches out, the other
    closes, a small hop and lean. Real position keys (a later walk starts from the new spot). Mauuuu111's fork."""
    x0, y0 = a.value("root.x", s), a.value("root.y", s)
    yaw = math.radians(a.value("root.yaw", s))
    side = (x - x0) * math.cos(yaw) + (y - y0) * math.sin(yaw)     # the step along their side axis (yaw 0: +x)
    lead, other = ("rleg", "lleg") if side > 0 else ("lleg", "rleg")   # the leg on that side reaches out first
    lean = 5.0 if side > 0 else -5.0
    a.hold(s, ["root.x", "root.y"])
    a.ch["root.x"].key(s + dur, x, "smooth")
    a.ch["root.y"].key(s + dur, y, "smooth")

    @a.layer
    def fn(actor, t):
        if t <= s or t >= s + dur:
            return {}
        u = (t - s) / dur
        up = math.sin(math.pi * u)
        return {"root.z": 0.16 * abs(math.sin(2 * math.pi * u)),
                lead + ".raise": 30 * math.sin(math.pi * min(1.0, u / 0.8)),
                other + ".raise": 22 * math.sin(math.pi * max(0.0, (u - 0.2) / 0.8)),
                "arms.raise": 14 * up, "torso.roll": lean * math.sin(2 * math.pi * u)}


def backwards(a, s, e, dist):
    yaw = math.radians(a.value("root.yaw", s))
    x0, y0 = a.value("root.x", s), a.value("root.y", s)
    a.hold(s, ["root.x", "root.y"])
    a.ch["root.x"].key(e, x0 + math.sin(yaw) * dist, "linear")
    a.ch["root.y"].key(e, y0 - math.cos(yaw) * dist, "linear")

    @a.layer
    def fn(actor, t):
        if t < s or t > e:
            return {}
        k = math.sin(2 * math.pi * (t - s) / (10 * F))
        return {"lleg.swing": 26 * k, "rleg.swing": -26 * k, "larm.swing": -22 * k, "rarm.swing": 22 * k,
                "root.z": 0.05 * abs(k), "torso.pitch": -6}


def kneel(a, s, e=None, depth=1.0, dur=0.22):
    """One knee down from s (back up from e): one leg folds forward, one back (R6 legs have no knees) and the body
    drops until it rests ON the floor (root.ground), never through it. depth 0..1 = how far. From ypv6wbr4mt-a11y's
    fork (their no_hole flag isn't needed: our pits follow "sink", not how low the body is)."""
    lo = min(1.0, max(0.0, depth))

    @a.layer
    def fn(actor, t):
        u = max(0.0, min(1.0, (t - s) / dur))
        if e is not None and t > e:
            u = max(0.0, 1 - (t - e) / dur)
        if u <= 0:
            return {}
        u = 1 - (1 - u) ** 3
        return {"root.ground": 1.0, "lleg.swing": 80 * u * lo, "rleg.swing": -80 * u * lo, "torso.pitch": 6 * u}


def reach_down(a, t):
    W.release(a, t - F)
    A.pose(a, t, {"torso.pitch": 42, "head.nod": 18, "rarm.swing": 75, "larm.swing": 20, "rarm.raise": 6}, dur=2 * F)


def straighten(a, t, face=None):
    A.pose(a, t, {"torso.pitch": 0, "head.nod": 0, "rarm.swing": 0, "larm.swing": 0, "rarm.raise": 0}, dur=2 * F,
           face=face)


def bus_pass(S, t_mid, y=-9.5, speed=42.0, direction=1):
    span = 140.0
    ta, tb = t_mid - span / 2 / speed, t_mid + span / 2 / speed
    yaw = 0.0 if direction > 0 else 180.0
    S.props.append(dict(kind="bus", pos=(-direction * span / 2, y, 0.06), yaw=yaw,
                        path=[(ta, -direction * span / 2, y, yaw), (tb, direction * span / 2, y, yaw)]))
    S.effect(t_mid - 3.0, "sfx", name="bus_pass", gain=0.45)


# ------------------------------------------------------------------ creature props (turkey)

def _turkey_keys(start, legs, pecks, dur, speed=5.5, z0=0.0, waddle=1.0, bob=1.0):
    """Waddle keys: start (t, x, y, yaw); legs [(t, x, y)] walk to each point from t; pecks [t]. Body bobs and
    rocks while walking, a peck pitches the whole bird forward. Keys every 1/12 s. waddle / bob scale the
    side-to-side rock (8 deg) and the step bounce (0.18): "waddle": 0 = a giant's straight, heavy walk."""
    t0, x, y, yaw = start
    plan = []                         # (t_start, t_end, x0, y0, x1, y1)
    cx, cy, ct = x, y, t0
    for (t, x1, y1) in legs:
        ts = max(t, ct)
        d = math.hypot(x1 - cx, y1 - cy)
        plan.append((ts, ts + d / speed, cx, cy, x1, y1))
        cx, cy, ct = x1, y1, ts + d / speed
    keys = []
    n = int(dur * 12) + 1
    yw = yaw
    for i in range(n):
        t = i / 12.0
        px, py, z, rock, moving = x, y, 0.0, 0.0, False
        for (a, b_, x0, y0, x1, y1) in plan:
            if t >= b_:
                px, py = x1, y1
            elif t >= a:
                u = (t - a) / max(1e-6, b_ - a)
                px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                yw = math.degrees(math.atan2(-(x1 - x0), (y1 - y0)))
                z = 0.18 * bob * abs(math.sin((t - a) * 14))
                rock = 8 * waddle * math.sin((t - a) * 14)
                moving = True
                break
        pitch = 0.0
        for pk in pecks:
            if 0 <= t - pk < 0.35:
                pitch = -28 * math.sin(math.pi * (t - pk) / 0.35)
        if not moving and pitch == 0.0:
            z = 0.03 * math.sin(t * 5)
        keys.append((t, px, py, yw + rock, z + z0, pitch))
        x, y = px, py
    return keys


def _clock_angles(hhmm):
    """(hour, minute) hand angles, degrees clockwise from 12 as the viewer sees it (render/creatures.clock_angles)."""
    h, m = (int(v) for v in str(hhmm).split(":"))
    return ((h % 12) * 30 + m * 0.5, m * 6)


def _clock_rig(tk, at, dur):
    """2026-12-17: the Clock Man's rig keys on a turkey entry -> sets.prop "rig" channels.
      "hands_keys": [["w40", "12:00"], ["w44", "7:40", 0]]  the face hands turn CLOCKWISE to each time (3rd value:
                    extra full turns), eased; the dial plate switches on landing (12:00 red, 7:40 white, else plain)
      "dial_keys":  [["w3", "red"]]       face plate plain | red | white, switched on the cue
      "eye_keys":   [["w3", "red"]]       keyhole eyes amber | red | off
      "door_keys":  [["w5", 0], ["w6", 100]]  the belly door, degrees open (eased)
      "pendulum_keys": [["w1", 15], ["w9", 0]] swing amplitude in degrees (~1 swing/s); 0 = hangs still
      "kid_keys":   [["w9", false]]       Theo in the case shown / hidden
      "pound":      [["w2", "w4"]]        Theo's fists pound the glass (~3 Hz) between the cues
      "reach_keys": [["w1", 0], ["w2", 1]]  "clock_man:arm" only: slide out of the clock, 0 = hidden .. 1 = all out
    Returns {} for anything else."""
    style = str(tk.get("style", ""))
    if not style.startswith("clock_man"):
        return {}
    opts = style.split(":")[1:]
    rot, loc, show = {}, {}, {}
    if tk.get("hands_keys"):
        hour, mins = _clock_angles("7:40" if "frozen" in opts else "12:00")
        rk_h, rk_m = [[0.0, [0, -hour, 0]]], [[0.0, [0, -mins, 0]]]
        dial = []
        for k in tk["hands_keys"]:
            t, hh = at(k[0]), k[1]
            spins = k[2] if len(k) > 2 else 0
            th, tm = _clock_angles(hh)
            nh = hour + ((th - hour) % 360) + 360 * spins / 12.0     # the hour hand turns 1/12 as far per spin
            nm = mins + ((tm - mins) % 360) + 360 * spins
            if nm == mins and nh == hour:                             # same time: a hold (start of a drag)
                rk_h.append([t, [0, -hour, 0]])
                rk_m.append([t, [0, -mins, 0]])
                continue
            rk_h.append([t, [0, -nh, 0]])
            rk_m.append([t, [0, -nm, 0]])
            hour, mins = nh, nm
            dial.append([t, {"12:00": "red", "7:40": "white"}.get(hh, "plain")])
        rot["cm_hour"], rot["cm_min"] = rk_h, rk_m
        for t, st in dial:
            for nm_ in ("plain", "red", "white"):
                show.setdefault("dial_" + nm_, []).append([t, nm_ == st])
    for t, st in [(at(w), v) for w, v in tk.get("dial_keys", [])]:
        for nm_ in ("plain", "red", "white"):
            show.setdefault("dial_" + nm_, []).append([t, nm_ == st])
    for t, st in [(at(w), v) for w, v in tk.get("eye_keys", [])]:
        for nm_ in ("amber", "red", "off"):
            show.setdefault("eyes_" + nm_, []).append([t, nm_ == st])
    if tk.get("door_keys"):
        d0 = 100.0 if "open" in opts else 0.0
        rot["cm_door"] = [[0.0, [0, 0, -d0]]] + [[at(w), [0, 0, -float(v)]] for w, v in tk["door_keys"]]
    if tk.get("pendulum_keys"):
        ak = sorted((at(w), float(v)) for w, v in tk["pendulum_keys"])
        end = dur if ak[-1][1] > 0 else ak[-1][0] + 0.5
        sw = []
        for i in range(int(end * 24) + 1):
            t = i / 24.0
            a = ak[0][1] if t <= ak[0][0] else ak[-1][1]
            for (ta, va), (tb, vb) in zip(ak, ak[1:]):
                if ta <= t <= tb:
                    a = va + (vb - va) * (t - ta) / max(1e-6, tb - ta)
            sw.append([t, [0, a * math.sin(2 * math.pi * 1.0 * t), 0]])
        rot["cm_pendulum"] = sw
    for t, v in [(at(w), v) for w, v in tk.get("kid_keys", [])]:
        show.setdefault("kid", []).append([t, bool(v)])
    if tk.get("pound"):
        for side, sx in (("L", -1), ("R", 1)):
            ks = [[0.0, [125, sx * -10, 0]]]
            for wa, wb in tk["pound"]:
                ta, tb = at(wa), at(wb)
                t = ta
                while t <= tb:
                    ph = (t - ta) * 3.0 + (0.5 if sx > 0 else 0.0)        # the two fists alternate
                    ks.append([t, [125 - 14 * abs(math.sin(math.pi * ph)), sx * -10, 0]])
                    t += 1 / 24.0
                ks.append([tb + 0.1, [125, sx * -10, 0]])
            rot["cm_kid_arm_" + side] = ks
    if tk.get("reach_keys"):
        loc["cm_reach"] = [[at(w), [0, -4.8 * (1.0 - float(v)), 0]] for w, v in tk["reach_keys"]]
    out = {}
    if rot:
        out["rot"] = rot
    if loc:
        out["loc"] = loc
    if show:
        out["show"] = show
    return out


def _clock_rig_sfx(S, tk, at):
    """The Clock Man rig's automatic sounds ("sfx": false on the entry turns them off): the belly door creaks open,
    Theo's fists knock on the glass, the face hands ratchet (clock ticks) while dragged and clunk / bong on landing."""
    if not str(tk.get("style", "")).startswith("clock_man") or tk.get("sfx") is False:
        return
    dk = [(at(w), float(v)) for w, v in tk.get("door_keys", [])]
    for (ta, da), (tb, db) in zip(dk, dk[1:]):
        if db - da > 20:
            S.effect(ta, "sfx", name="creak", gain=0.6)
    for wa, wb in tk.get("pound", []):
        t, ta, tb = at(wa), at(wa), at(wb)
        while t <= tb:
            S.effect(t, "sfx", name="glass_knock", gain=0.55)
            t += 1 / 6.0                               # the two fists alternate at ~3 Hz each
    hk = [(at(k[0]), str(k[1])) for k in tk.get("hands_keys", [])]
    for (ta, ha), (tb, hb) in zip(hk, hk[1:]):
        if ha == hb:
            continue
        t = ta + 0.05
        while t < tb - 0.05:                           # a heavy ratchet while the hands are dragged round
            S.effect(t, "sfx", name="clock_tick", gain=0.5)
            t += 0.16
        S.effect(tb, "sfx", name="clock_bong" if hb in ("12:00", "0:00") else "metal_heavy", gain=0.6)


def add_turkeys(S, b, at, actors):
    """beat["turkeys"]: [{"id": "t1", "at": [x, y, yaw] or actor name, "show": "w3" (default 0), "hide": "w9",
    "walk": [["w4", x, y], ...], "pecks": ["w12"], "scale": 1.0, "waddle": 1.0, "bob": 1.0}] -> animated turkey
    props ("waddle": 0 = no side-to-side rock: a giant's walk).
    Verbs: {"who": "dad", "do": "turkey", "id": "t1", "at": "w5"} hides the person and pops the turkey in at their
    spot; {"who": "jax", "do": "unturkey", "id": "t1", "at": ...} pops the person back and removes the turkey."""
    out = {}
    for tk in b.get("turkeys", []):
        show = at(tk["show"]) if "show" in tk else 0.0
        if isinstance(tk.get("at"), str) and tk["at"] in actors:
            a = actors[tk["at"]]
            x, y, yaw = a.value("root.x", show), a.value("root.y", show), a.value("root.yaw", show)
        else:
            x, y, yaw = (tk.get("at") or [0, 0, 0])[:3]
        vis = [[0.0, show <= 0.0]]
        if show > 0:
            vis.append([show, True])
        if "hide" in tk:
            vis.append([at(tk["hide"]), False])
        if str(tk.get("style", "")).startswith("donkey"):         # its own acting: moves/donkey_moves.py (samjennings975-oss's fork)
            acts = [[at(c[0])] + list(c[1:]) for c in tk.get("acts", [])]
            keys, joints = DK.track((x, y, yaw), acts, [(at(p), at(q)) for p, q in tk.get("talk", [])], S.duration, FPS)
            sc = tk.get("scale", 0.9)
            S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=yaw, scale=sc, path=keys, vis=vis, style=tk["style"],
                                joints=joints, creature_id=tk["id"]))
            donkey_sounds(S, acts, keys)
            actors[tk["id"]] = DK.stand_in(S, tk["id"], keys, sc)     # shots can say "on": "<id>"
            out[tk["id"]] = (x, y)
            continue
        legs = [(at(w[0]), w[1], w[2]) for w in tk.get("walk", [])]
        keys = _turkey_keys((0.0, x, y, yaw), legs, [at(p) for p in tk.get("pecks", [])], S.duration,
                            speed=tk.get("speed", 5.5), z0=tk.get("z", 0.0),
                            waddle=float(tk.get("waddle", 1.0)), bob=float(tk.get("bob", 1.0)))
        if tk.get("trail") in actors:                # glued to an actor's path (e.g. the person who poofed)
            src = actors[tk["trail"]]
            ahead = tk.get("ahead", 0.0)             # carried in the arms: this far in front of the actor (+ "z")
            keys = [(t, src.value("root.x", t) - math.sin(math.radians(src.value("root.yaw", t))) * ahead,
                     src.value("root.y", t) + math.cos(math.radians(src.value("root.yaw", t))) * ahead,
                     src.value("root.yaw", t), z, pt)
                    for (t, _x, _y, _yw, z, pt) in keys]
        for sa, sb in tk.get("shake", []):           # "shake": [["w2", "w6"]] rattles / wobbles between the cues
            ta, tb = at(sa), at(sb)
            keys = [((t, x_, y_, yw + 13 * math.sin(t * 47), z + 0.18 * abs(math.sin(t * 23)), pt + 7 * math.sin(t * 39))
                     if ta <= t <= tb else (t, x_, y_, yw, z, pt)) for (t, x_, y_, yw, z, pt) in keys]
        # cooties creatures: "z_keys" [["w3", -9], ["w5", 0]] (rise out of the sand / dive), "hover": 0.3 (buzzing
        # bob for fliers), "scale_keys" [["w9", 1], ["w11", 0.2]] (shrink / grow, x the base scale)
        zk = [(at(w), v) for w, v in tk.get("z_keys", [])]
        sk = [(at(w), v) for w, v in tk.get("scale_keys", [])]
        hov = tk.get("hover", 0.0)
        # "pitch_keys" [["w3", -85], ["w5", 0]] tips the whole creature about its feet (deg; + = tips
        # FORWARD, toward where it faces; - = back): a giant lying behind a hill sits up, a giant trips flat.
        # "yaw_keys" [["w2", 90], ["w3", 0]] turns it (overrides the walk heading while keyed).
        pk_ = [(at(w), v) for w, v in tk.get("pitch_keys", [])]
        yk_ = [(at(w), v) for w, v in tk.get("yaw_keys", [])]
        if pk_ or yk_:
            def _lk(ks, t):
                if t <= ks[0][0]:
                    return ks[0][1]
                for (ta, va), (tb, vb) in zip(ks, ks[1:]):
                    if ta <= t <= tb:
                        u = (t - ta) / max(1e-6, tb - ta)
                        if abs(vb) > abs(va) and tk.get("fall_ease", True) and abs(vb) > 45:   # a topple accelerates
                            u = u * u
                        else:
                            u = u * u * (3 - 2 * u)
                        return va + (vb - va) * u
                return ks[-1][1]
            # Blender's +x rotation tips the top toward -y (backward for a creature facing +y), hence the minus
            keys = [(t, x_, y_, _lk(yk_, t) if yk_ else yw, z, pt - (_lk(pk_, t) if pk_ else 0.0)) + tuple(rest)
                    for (t, x_, y_, yw, z, pt, *rest) in keys]
        if zk or sk or hov:
            z_in = tk.get("z_ease") == "in"          # "z_ease": "in" = falls from the sky, accelerating

            def _lerp(ks, t, dflt):
                if not ks:
                    return dflt
                if t <= ks[0][0]:
                    return ks[0][1]
                for (ta, va), (tb, vb) in zip(ks, ks[1:]):
                    if ta <= t <= tb:
                        u = (t - ta) / max(1e-6, tb - ta)
                        u = u * u if (z_in and ks is zk and vb < va) else u * u * (3 - 2 * u)
                        return va + (vb - va) * u
                return ks[-1][1]
            base = tk.get("scale", 1.0)
            keys = [(t, x_, y_, yw, (_lerp(zk, t, z) if zk else z) + hov * math.sin(t * 2 * math.pi * 1.4), pt,
                     base * _lerp(sk, t, 1.0))
                    for (t, x_, y_, yw, z, pt) in keys]
        S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=yaw, scale=tk.get("scale", 1.0), path=keys,
                            vis=vis, style=tk.get("style", "turkey"), solid=bool(tk.get("solid")),
                            carrier=tk.get("trail") if tk.get("ahead") else tk.get("touch"),    # "solid": never auto-
                            rig=_clock_rig(tk, at, S.duration), creature_id=tk["id"],
                            **({"talk": [(at(p), at(q)) for p, q in tk["talk"]]} if tk.get("talk") else {})))   # jaw flaps
        _clock_rig_sfx(S, tk, at)
        # hidden (a big Queen); "touch": "theo" = it is MEANT to touch that person (a bedbug landing on the arm: no CLIP)
        out[tk["id"]] = (x, y)
        if not hasattr(S, "creature_keys"):
            S.creature_keys = {}
        S.creature_keys[tk["id"]] = (keys, str(tk.get("style", "turkey")), tk.get("scale", 1.0))
    return out


# render/creatures.py GIANT_FIST (that module needs bpy): the giant's right fist, x y z at scale 1, facing +y
# render/creatures.py clock_man "grip": the middle of the two closed claws (someone held at the door)
CLOCK_FIST = {"grip": (0.0, 1.93, 2.7)}
GIANT_FIST = {"grab": (2.3, 3.2, 4.4), "lift": (0.9, 3.1, 8.9),
              "up": (4.3, 1.6, 8.4), "yank": (3.4, -1.9, 9.2), "low": (3.9, 2.9, 2.7),
              "pinch": (2.15, 4.15, 3.95), "carry": (-1.55, 2.6, 4.72), "fist": (-1.6, 2.5, 4.85),   # giant:old_year
              "hand": (0.0, 0.0, 0.0)}           # giant:old_year:hand (the ceiling hand): its pinch is the origin


def _creature_at(keys, t):
    """Interpolated creature key (x, y, yaw, z, pitch, scale) at t (keys every 1/12 s)."""
    if t <= keys[0][0]:
        k = keys[0]
    elif t >= keys[-1][0]:
        k = keys[-1]
    else:
        i = min(len(keys) - 2, max(0, int(t * 12)))
        while i > 0 and keys[i][0] > t:
            i -= 1
        while i < len(keys) - 2 and keys[i + 1][0] < t:
            i += 1
        a_, b_ = keys[i], keys[i + 1]
        u = (t - a_[0]) / max(1e-6, b_[0] - a_[0])
        k = tuple(a_[j] + (b_[j] - a_[j]) * u if j < min(len(a_), len(b_)) else a_[j] for j in range(len(a_)))
    return (k[1], k[2], k[3], k[4] if len(k) > 4 else 0.0, k[5] if len(k) > 5 else 0.0, k[6] if len(k) > 6 else None)


def add_in_fist(S, b, at, actors):
    """2026-12-07: beat "in_fist": {"gma": {"id": "g", "until": "w9", "from": 0, "dz": -0.7}} keeps
    a person standing in a giant's fist while the giant walks, turns, sits up or topples (creatures.GIANT_FIST for
    the style's pose, x the scale, rotated with the creature's yaw and pitch). The person's place is ignored."""
    pairs = [(n, sp) for n, v in (b.get("in_fist") or {}).items()     # a list = several windows
             for sp in (v if isinstance(v, list) else [v])]               # (the pinch, then the palm)
    for name, spec in pairs:
        if name not in actors or spec.get("id") not in getattr(S, "creature_keys", {}):
            continue
        keys, style, sc0 = S.creature_keys[spec["id"]]
        opts = style.split(":")[1:]
        if style.startswith("clock_man"):            # the Clock Man's grip (both claws), else the giant's fist
            fx, fy, fz = CLOCK_FIST["grip"]
        else:
            fx, fy, fz = GIANT_FIST[next((o for o in opts if o in GIANT_FIST), "grab")]
        t0 = at(spec.get("from", 0.0))
        t1 = at(spec["until"]) if "until" in spec else S.duration + 1.0
        dz = spec.get("dz", -0.7)
        # "dx" / "dy" (studs, in the creature's yaw frame, not pitched or scaled): sit someone in a chair
        # hanging from a pinch instead of at the fingertips
        odx, ody = spec.get("dx", 0.0), spec.get("dy", 0.0)
        a = actors[name]

        def fn(actor, t, keys=keys, sc0=sc0, fx=fx, fy=fy, fz=fz, t0=t0, t1=t1, dz=dz, a=a, odx=odx, ody=ody):
            if t < t0 or t >= t1:
                return {}
            x, y, yaw, z, pitch, sc = _creature_at(keys, t)
            s_ = sc if sc else sc0
            p = math.radians(pitch)
            lx, ly, lz = fx * s_, fy * s_ * math.cos(p) - fz * s_ * math.sin(p), fy * s_ * math.sin(p) + fz * s_ * math.cos(p)
            lx, ly = lx + odx, ly + ody
            yr = math.radians(yaw)
            wx = x + lx * math.cos(yr) - ly * math.sin(yr)
            wy = y + lx * math.sin(yr) + ly * math.cos(yr)
            # against everything else on the actor (a "final" layer, like the chains): a fling or toss that ended
            # just before this window would otherwise be added on top of the fist position
            cur = actor.sample(t, final=False)
            return {"root.x": wx - cur["root.x"], "root.y": wy - cur["root.y"],
                    "root.z": z + lz + dz - cur["root.z"], "root.yaw": yaw - cur["root.yaw"]}
        fn.final = True
        a.layer(fn)


# ------------------------------------------------------------------ carried furniture + riders (pirates, 2026-12-05)

def _trail_keys(carriers, pr, z, dur, at):
    """Path for a lib prop with "trail": [actor, ...]: it sits "z" up over their midpoint (+ "dx"/"dy"), bobbing
    while they move. "until": "wN" leaves it where it is from then on. "follow_z": true = it also rises and falls
    with them (their final world height, chains and flights included)."""
    keys, last = [], None
    stop = at(pr["until"]) if "until" in pr else dur
    fz = bool(pr.get("follow_z"))
    for i in range(int(dur * 12) + 2):
        t = i / 12.0
        u = min(t, stop)
        if fz:
            ws = [a.world(u)["loc"] for a in carriers]
            x = sum(w[0] for w in ws) / len(ws) + pr.get("dx", 0.0)
            y = sum(w[1] for w in ws) / len(ws) + pr.get("dy", 0.0)
            zz = z + sum(w[2] for w in ws) / len(ws)
        else:
            x = sum(a.value("root.x", u) for a in carriers) / len(carriers) + pr.get("dx", 0.0)
            y = sum(a.value("root.y", u) for a in carriers) / len(carriers) + pr.get("dy", 0.0)
            zz = z
        moving = last is not None and math.hypot(x - last[0], y - last[1]) > 0.05
        bob = 0.22 * abs(math.sin(t * 11)) if (moving and not fz) else 0.0
        keys.append((t, x, y, float(pr.get("yaw", 0)), zz + pr.get("z", 0.0) + bob, 0.0))
        last = (x, y)
    return keys


def carried(S, a, d, at, dur):
    """{"who": "grandma", "do": "carried", "prop": "chair", "seat": 1.85, "until": "w6"}: sits on a library prop and
    goes wherever its path goes. "seat" = seat height above the prop's base. At "until" they drop off to the floor."""
    pr = next(p for p in S.props if p.get("kind") == "lib" and p.get("name") == d["prop"])
    pr["ridden"] = True                          # the rider sits inside its box: shot_check does not call that BLOCK
    path = pr.get("path") or [(0.0, pr["pos"][0], pr["pos"][1], pr.get("yaw", 0), pr["pos"][2], 0.0)]
    x0, y0 = a.value("root.x", 0.0), a.value("root.y", 0.0)
    t_off = at(d["until"]) if "until" in d else dur + 1.0
    side, fwd = d.get("dx", 0.0), d.get("dy", 0.0)

    def where(t):
        prev = path[0]
        for k in path:
            if k[0] >= t:
                u = 0.0 if k[0] == prev[0] else (t - prev[0]) / (k[0] - prev[0])
                return [prev[j] + (k[j] - prev[j]) * max(0.0, min(1.0, u)) for j in (1, 2, 4)]
            prev = k
        return [prev[1], prev[2], prev[4]]

    @a.layer
    def fn(actor, t):
        x, y, z = where(min(t, t_off))
        z += d.get("seat", 1.8) - 1.5
        out = {"root.x": x + side - x0, "root.y": y + fwd - y0}
        if t < t_off:
            out.update({"root.z": z, "lleg.swing": 86.0, "rleg.swing": 86.0})
        else:
            u = min(1.0, (t - t_off) / 0.35)
            out["root.z"] = z * (1 - u * u)
            out.update({"lleg.swing": 86.0 * (1 - u), "rleg.swing": 86.0 * (1 - u)})
        return out


def donkey_sounds(S, acts, keys):
    """(samjennings975-oss's fork) Hooves, the belly flop and flying snow for the donkey's cues."""
    def where(t):
        k = min(len(keys) - 1, max(0, int(round(t * FPS))))
        return keys[k][1], keys[k][2]
    for c in acts:
        t, w = c[0], c[1]
        x, y = where(t)
        surf = "step_" + setinfo.surface(S.set, x, y)
        if w in ("walk", "run", "plod"):
            v = c[4] if len(c) > 4 else dict(walk=5.0, run=13.0, plod=2.6)[w]
            T, gap = math.hypot(c[2] - x, c[3] - y) / v, dict(walk=1.7, run=2.0, plod=1.3)[w] / v
            q = 0.05
            while q < T and t + q < S.duration:
                S.effect(t + q, "sfx", name=surf, gain=0.3 if w == "run" else 0.2)
                if w == "run":
                    S.effect(t + q, "dust", pos=(*where(t + q), 0.0), n=4, spread=1.4, size=0.45)
                q += gap
        elif w == "slip":
            for j in range(int(c[2] / 0.13)):
                S.effect(t + j * 0.13, "sfx", name="step_tile", gain=0.35)
        elif w == "splat" and t > 0.05:
            S.effect(t + 0.12, "sfx", name="bodyfall", gain=1.0)
            S.effect(t + 0.12, "sfx", name="thud", gain=0.8)
            S.effect(t + 0.12, "dust", pos=(x, y, 0.0), n=10, spread=3.4)
            S.effect(t + 0.12, "impact", pos=(x, y, 0.05), style="ground", radius=2.6)
        elif w == "shake":
            for j in range(int(c[2] / 0.12)):
                S.effect(t + j * 0.12, "sfx", name="cloth", gain=0.45)
                S.effect(t + j * 0.12, "dust", pos=(x, y, 2.6), n=6, spread=3.4, size=0.42)
        elif w in ("stomp", "hop"):
            S.effect(t + 0.3, "sfx", name=surf, gain=0.8)


# ------------------------------------------------------------------ skating (samjennings975-oss's fork)

def _spline(pts, n=24):
    """Catmull-Rom through pts -> dense [(x, y)]."""
    q = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for k in range(n):
            u = k / n
            out.append(tuple(0.5 * (2 * b[i] + (c[i] - a[i]) * u + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * u * u
                                    + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * u ** 3) for i in (0, 1)))
    return out + [tuple(pts[-1])]


def skate(S, a, t0, t1, pts, style="pro", ease_in=False, ease_out=False, trail=True):
    """Glide along a smooth curve through pts (the first is where they stand). "pro": long pushes, leaning into the
    turns, arms easy. "wobbly": stiff, arms windmilling."""
    P_ = _spline([(a.value("root.x", t0), a.value("root.y", t0))] + [tuple(p) for p in pts])
    cum = [0.0]
    for (x0, y0), (x1, y1) in zip(P_, P_[1:]):
        cum.append(cum[-1] + math.hypot(x1 - x0, y1 - y0))

    def pos(t):
        u = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
        if ease_in and ease_out:
            u = u * u * (3 - 2 * u)
        elif ease_in:
            u = u ** 1.6
        elif ease_out:
            u = 1 - (1 - u) ** 1.7
        s = u * cum[-1]
        k = 0
        while k < len(cum) - 2 and cum[k + 1] < s:
            k += 1
        f = (s - cum[k]) / max(1e-6, cum[k + 1] - cum[k])
        return tuple(P_[k][i] + (P_[k + 1][i] - P_[k][i]) * f for i in (0, 1))

    def heading(t):
        (x0, y0), (x1, y1) = pos(max(t0, t - 0.06)), pos(min(t1, t + 0.06))
        return math.degrees(math.atan2(-(x1 - x0), y1 - y0)) if math.hypot(x1 - x0, y1 - y0) > 1e-3 else None
    if t0 > 0.02:                                    # stay put until the first push
        a.hold(max(0.0, t0 - 0.01), ["root.x", "root.y", "root.yaw"])
    yaw, n = a.value("root.yaw", t0), int((t1 - t0) * FPS)
    yaws, marks = [], []
    for i in range(n + 1):
        t = t0 + i / FPS
        h = heading(t)
        if h is not None:
            yaw += (h - yaw + 180) % 360 - 180
        x, y = pos(t)
        yaws.append(yaw)
        a.key(t, {"root.x": x, "root.y": y, "root.yaw": yaw}, "linear")
        if i % 3 == 0:
            marks.append((t, x, y))
    pro = style == "pro"

    @a.layer
    def fn(actor, t):
        if t < t0 or t > t1 + 0.4:
            return {}
        k = min(1.0, (t - t0) / 0.3 if t0 > 0.05 else 1.0, max(0.0, (t1 + 0.4 - t) / 0.4))
        i = min(n, max(0, int((t - t0) * FPS)))
        turn = (yaws[min(n, i + 3)] - yaws[max(0, i - 3)]) / max(1, min(n, i + 3) - max(0, i - 3)) * FPS    # deg/s
        q = t - t0
        if pro:
            s = math.sin(2 * math.pi * q / 1.5)
            l, r = max(0.0, s), max(0.0, -s)
            return {"torso.pitch": 13 * k, "head.nod": -9 * k, "torso.roll": max(-20, min(20, -0.2 * turn)) * k,
                    "lleg.swing": (12 - 40 * l) * k, "rleg.swing": (12 - 40 * r) * k, "lleg.raise": 15 * l * k, "rleg.raise": 15 * r * k,
                    "larm.swing": (-18 + 34 * r - 10 * l) * k, "rarm.swing": (-18 + 34 * l - 10 * r) * k,
                    "larm.raise": 24 * k, "rarm.raise": 24 * k}
        s, c = math.sin(2 * math.pi * 1.9 * q), math.cos(2 * math.pi * 1.4 * q)
        return {"torso.pitch": (4 + 9 * c) * k, "torso.roll": 8 * s * k, "larm.raise": (74 + 26 * s) * k, "rarm.raise": (74 - 26 * s) * k,
                "larm.swing": 22 * c * k, "rarm.swing": -22 * c * k, "lleg.swing": 14 * s * k, "rleg.swing": -14 * s * k,
                "lleg.raise": 7 * k, "rleg.raise": 7 * k}
    if trail:
        S.props.append(dict(kind="trail", pts=[[round(v, 3) for v in m] for m in marks]))
    q = t0 + 0.05
    while q < t1:
        S.effect(q, "sfx", name="whoosh", gain=0.12)
        q += 0.75


def laugh(S, a, t0, t1, big=1.0):
    """Shaking with laughter, standing or lying down."""
    @a.layer
    def fn(actor, t):
        if t < t0 or t > t1:
            return {}
        k = min(1.0, (t - t0) / 0.2, (t1 - t) / 0.2) * big
        h = abs(math.sin(2 * math.pi * 2.3 * (t - t0)))
        return {"root.z": 0.13 * k * h, "torso.pitch": -5 * k * h, "head.nod": -14 * k * h, "lleg.swing": 9 * k * h, "rleg.swing": 14 * k * (1 - h),
                "larm.swing": 12 * k * h, "rarm.swing": 12 * k * h}


# ------------------------------------------------------------------ follower crowds

def add_followers(S, b, at, actors, cast, seed):
    """beat["followers"]: [{"leader": "jax", "n": 30, "cols": 5, "gap": 2.0, "row": 2.2, "back": 3.0,
    "leave": "w12", "gait": "walk", "avatars": [...], "face": "sleep", "face_at": "w3", "face_step": 0.05}] ->
    extras in a block BEHIND the leader that walk where he walks (same start/end, each a beat later), stand idle when
    he stands, and with "leave" turn around one by one and walk away. "face" alone: their face all beat; with
    "face_at": they change to it on that cue, "face_step" s apart. Formation is built against the leader's heading
    over the beat."""
    import random
    for k, fd in enumerate(b.get("followers", [])):
        L = actors[fd["leader"]]
        dur = S.duration
        x0, y0 = L.value("root.x", 0.0), L.value("root.y", 0.0)
        x1, y1 = L.value("root.x", dur), L.value("root.y", dur)
        moving = math.hypot(x1 - x0, y1 - y0) > 1.0
        hd = math.radians(L.value("root.yaw", 0.0)) if not moving else math.atan2(-(x1 - x0), (y1 - y0))
        fx, fy = -math.sin(hd), math.cos(hd)           # leader forward
        rx, ry = fy, -fx                               # leader right
        n, cols = fd.get("n", 20), fd.get("cols", 5)
        gap, row, back = fd.get("gap", 2.0), fd.get("row", 2.3), fd.get("back", 3.2)
        rng = random.Random(seed * 31 + k)
        pool = fd.get("avatars") or [a for a in crowd.EXTRAS if a not in set(cast.values())]
        leave = at(fd["leave"]) if "leave" in fd else None
        for i in range(n):
            r, c = i // cols, i % cols
            off_r = (c - (cols - 1) / 2) * gap + rng.uniform(-0.35, 0.35)
            off_b = back + r * row + rng.uniform(-0.3, 0.3)
            sx = x0 - fx * off_b + rx * off_r
            sy = y0 - fy * off_b + ry * off_r
            yaw = math.degrees(math.atan2(-fx, fy))
            a = S.actor(crowd._name(S), avatar=rng.choice(pool), x=sx, y=sy, yaw=yaw)
            a.extra = True
            mood = rng.choice(("happy", "neutral", "joy", "smug"))
            if fd.get("face") and "face_at" in fd:      # everyone changes face on a cue, one by one ("face_step"
                a.face(0.0, mood)                       # s apart; kietsmall161203-arch's fork)
                a.face(at(fd["face_at"]) + i * float(fd.get("face_step", 0.0)), fd["face"])
            else:
                a.face(0.0, fd.get("face") or mood)
            if "appear" in fd:                          # pops in on a cue (one by one, front rows first)
                ta = at(fd["appear"]) + i * fd.get("appear_step", 0.03)
                a.visible = [(0.0, False), (ta, True)]
                if i % 6 == 0:
                    S.effect(ta, "sparkle", pos=(sx, sy, 5.0), n=1)
            if fd.get("loop"):                          # copy the leader's action (brushing teeth, waving...)
                A.loop(a, at(fd.get("loop_at", 0.0)) + rng.uniform(0, 0.2), leave if leave else dur, kind=fd["loop"])
            if moving:
                ex = x1 - fx * off_b + rx * off_r
                ey = y1 - fy * off_b + ry * off_r
                W.walk(a, 0.12 + 0.05 * r + rng.uniform(0, 0.12), ex, ey, scene=S, gait=fd.get("gait", "walk"),
                       stop_at_end=not fd.get("through", False))
            elif not fd.get("loop"):
                SI.hold(a, 0.0, leave if leave else dur, kind="alive")
            if leave is not None:                       # one by one: turn around and walk away
                tl = leave + (n - 1 - i) * fd.get("leave_step", 0.06) + rng.uniform(0, 0.1)
                ax, ay = a.value("root.x", tl), a.value("root.y", tl)
                W.walk(a, tl, ax - fx * 40 + rx * rng.uniform(-6, 6), ay - fy * 40 + ry * rng.uniform(-6, 6),
                       scene=S, stop_at_end=False)


# ------------------------------------------------------------------ sinking (heavy = sinks into the floor)

def _sink_layer(a):
    """Additive root.z layer driven by a.sink_keys [(t, depth, dur)] (depth in studs below the floor)."""
    if getattr(a, "_sink_on", False):
        return
    a._sink_on = True

    def depth_at(t):
        d = a.sink_start
        for (t0, depth, dur) in sorted(a.sink_keys):
            if t >= t0 + dur:
                d = depth
            elif t > t0:
                u = (t - t0) / dur
                e = 1 - (1 - u) ** 3 + 0.12 * math.sin(math.pi * u) * (1 if depth > d else -1)   # small overshoot
                d = d + (depth - d) * min(1.1, e)
                break
            else:
                break
        return d
    a.sink_depth_at = depth_at          # baked as "sink": the renderer's floor pit follows this, not root.z

    @a.layer
    def fn(actor, t):
        d = depth_at(t)
        return {"root.z": -d} if d else {}


# ------------------------------------------------------------------ cooties: bug stages + flying (2026-11-19)
# a.bug_keys [(t, stage, dur)] -> baked "bug" (0..3): 0-1 green spots climb the body (arm, torso, legs, head),
# 2 = antennae pop out, 3 = wings (flapping). Rendered by blender_render (_bug_kit).

CHEAT = 1.8      # hug / high five / draw: face a point this far toward the camera side (+y) of the partner, so
                 # both faces read on camera (stage "cheating out") instead of pure profiles


def _contact(S, a, b, t0, t1):
    """Intended body contact between a and b from t0 to t1 (hug, carry, high five): the collision check skips it."""
    if not hasattr(S, "contacts"):
        S.contacts = []
    S.contacts.append(((a.name, b.name), t0, t1))


def bug_to(a, t, stage, dur=0.6):
    if not hasattr(a, "bug_keys"):
        a.bug_keys = [(0.0, getattr(a, "bug_start", 0.0), 0.0)]
    a.bug_keys.append((t, max(0.0, min(3.0, stage)), dur))


# Hair kit (2026-12-23, from davidhagan3211-stack's fork): a.hair_keys {"hairs" | "hair_bald": [(t, value, dur)]} ->
# baked per frame. "hairs" = how many single curly cartoon hairs stand on top of the head (each springs up with a
# boing as the count passes it), "hair_bald" 0/1 = the avatar's own HAIR accessories are gone (shaved; the verb
# "bald" hides every head accessory instead). Rendered by blender_render (_hair_kit).
HAIR_WORDS = re.compile(r"hair|cut|bun|pony|braid|bang|fringe|mohawk|afro|curl|locs|wig|mullet|pigtail|dread", re.I)


def hair_accessories(avatar):
    """-> [(index, accessory)] of an avatar's hair (avatar.json accessory "hair": true, or a hair-like name)."""
    p = os.path.join(os.path.dirname(B), "assets", "avatars_classic", avatar, "avatar.json")
    if not os.path.exists(p):
        return []
    accs = json.load(open(p, encoding="utf8")).get("accessories", [])
    return [(i, ac) for i, ac in enumerate(accs) if ac.get("hair", bool(HAIR_WORDS.search(ac.get("name", ""))))]


def hair_color(avatar, default="#2a1d16"):
    """Average colour of the avatar's hair texture (tinted), or `default` for a bald avatar."""
    try:
        from PIL import Image
    except ImportError:
        return default
    for _i, ac in hair_accessories(avatar):
        tex = os.path.join(os.path.dirname(B), "assets", "avatars_classic", avatar, ac.get("texture") or "")
        if not ac.get("texture") or not os.path.exists(tex):
            continue
        im = Image.open(tex).convert("RGBA").resize((64, 64))
        px = [p for p in im.getdata() if p[3] > 200 and sum(p[:3]) > 30]
        if not px:
            continue
        tint = ac.get("tint") or [1, 1, 1]
        rgb = [min(255, int(sum(p[c] for p in px) / len(px) * tint[c])) for c in range(3)]
        return "#%02x%02x%02x" % tuple(rgb)
    return default


def hair_init(a, info=None):
    """Mark an actor for the hair kit (once) and set its colours: info {"color", "lie_color"}."""
    if not hasattr(a, "hair_info"):
        col = hair_color(a.avatar)
        a.hair_info = {"color": col, "lie_color": col if hair_accessories(a.avatar) else "#1c1410"}
        a.hair_keys = {}
    for k in ("color", "lie_color"):
        if info and info.get(k):
            a.hair_info[k] = info[k]


def hair_to(a, ch, t, v, dur=0.0):
    hair_init(a)
    a.hair_keys.setdefault(ch, [(0.0, getattr(a, ch + "_start", 0.0), 0.0)]).append((t, v, dur))


def hair_at(a, ch, t):
    return anim._key_interp(getattr(a, "hair_keys", {}).get(ch, []), t, getattr(a, ch + "_start", 0.0))


def _head_top(a, t):
    """World point at the top of the head (every avatar is drawn 5.2 studs tall), for sparkles and flying hair."""
    return a.value("root.x", t), a.value("root.y", t), 5.2 + a.value("root.z", t)


# 2026-12-12: a.stone_keys [(t, level, dur)] -> baked "stone" (0..1): gray stone creeps up the body
# from the feet (legs 0-0.4, torso + arms 0.4-0.75, head 0.75-1). Rendered by blender_render (_stone_kit).
def stone_to(a, t, level, dur=1.2):
    if not hasattr(a, "stone_keys"):
        a.stone_keys = [(0.0, getattr(a, "stone_start", 0.0), 0.0)]
    a.stone_keys.append((t, max(0.0, min(1.0, level)), dur))


# Fade and colour drain (rebuilt 2026-12-23 from Adria418's fork): a.fade_keys / a.grey_keys [(t, 0..1, dur)] ->
# baked "fade" (see-through: 1 = gone, 0.75 = a ghost) / "grey" (1 = all grey, 0.5 = washed out). blender_render.py.
SHADOW_FADE = 0.3          # the "shadow" avatar's see-through level from the start of every beat


def fade_to(a, t, level, dur=0.6):
    if not hasattr(a, "fade_keys"):
        a.fade_keys = [(0.0, 0.0, 0.0)]
    a.fade_keys.append((t, max(0.0, min(1.0, level)), dur))


def grey_to(a, t, level, dur=0.6):
    if not hasattr(a, "grey_keys"):
        a.grey_keys = [(0.0, 0.0, 0.0)]
    a.grey_keys.append((t, max(0.0, min(1.0, level)), dur))


def world_grey_keys(wg, at):
    """Beat "world_grey": 1 (or 0.5) = the set, props, extras and sky that grey all beat; or keys
    [["w3", 0, 1.5], ...] = [when, level, seconds] (colour floods back from word 3 over 1.5 s). A list starts grey (1)
    unless its first item is a number: [0, ["w5", 1, 2]] starts in colour and drains from word 5."""
    if isinstance(wg, (int, float)):
        return [(0.0, max(0.0, min(1.0, float(wg))), 0.0)]
    wg = list(wg)
    start = float(wg.pop(0)) if wg and isinstance(wg[0], (int, float)) else 1.0
    keys = [(0.0, max(0.0, min(1.0, start)), 0.0)]
    for k in wg:
        keys.append((at(k[0]), max(0.0, min(1.0, float(k[1]))), float(k[2]) if len(k) > 2 else 0.8))
    return keys


def freeze_from(a, t):
    """A full stone statue from t on: the idle drift / breathing layers stop (use.frozen_amount)."""
    if not hasattr(a, "frozen"):
        a.frozen = []
    if not any(f1 > 1e8 for _, f1 in a.frozen):
        a.frozen.append([t, 1e9])
        a.nospring(STONE_GROUPS, t, 1e9)             # no spring settle either: the body follows its (held) keys


STONE_GROUPS = ["torso", "head", "larm", "rarm", "lleg", "rleg"]


def unfreeze_at(a, t):
    """Cracked free (or the stone went back down) at t: ends the open frozen window (drift + springs resume)."""
    for w in getattr(a, "frozen", ()):
        if w[0] < t < w[1]:
            w[1] = t
    for c, wins in getattr(a, "_nospring", {}).items():
        a._nospring[c] = [(w0, t if (w1 > 1e8 and w0 < t) else w1) for (w0, w1) in wins]


def _fly_layer(a):
    """Additive root.z layer from a.fly_keys [(t, height, dur)]: eased take-off/landing, a buzz bob in the air."""
    if getattr(a, "_fly_on", False):
        return
    a._fly_on = True

    @a.layer
    def fn(actor, t):
        h = 0.0
        eas = getattr(actor, "fly_ease", {})
        for (t0, hh, dur) in sorted(actor.fly_keys):
            if t >= t0 + dur:
                h = hh
            elif t > t0:
                u = (t - t0) / dur
                h = h + (hh - h) * (u * u if eas.get((t0, hh)) == "in" else 1 - (1 - u) ** 3)
                break
            else:
                break
        if h <= 0.01:
            return {}
        return {"root.z": h + 0.25 * math.sin(t * 2 * math.pi * 1.6) * min(1.0, h / 1.5)}


def fly_to(a, t, h, dur=0.5, ease="out"):
    """ease "out" = eased take-off / landing (default); "in" = accelerating (dropping like a stone)."""
    if not hasattr(a, "fly_keys"):
        a.fly_keys = [(0.0, getattr(a, "fly_start", 0.0), 0.0)]
    a.fly_keys.append((t, h, dur))
    if ease == "in":
        if not hasattr(a, "fly_ease"):
            a.fly_ease = {}
        a.fly_ease[(t, h)] = "in"
    _fly_layer(a)


# ------------------------------------------------------------------ body kit (ported from deividolivera219-tech's fork)
# a.body_keys {"buff": [(t, value, dur)], "pants": [...], "abs": [...], "balloons": [...]} -> baked per actor (anim.py,
# springy ease). buff: 1 = giant and muscly, 0 = normal, -1 = skinny as a stick. pants 1 = shorts at the ankles.
# abs 1 = six-pack. balloons = how many balloons are stuffed under the shirt. Rendered by blender_render (_body_kit).
BODY_KEYS = ("buff", "pants", "abs", "balloons")


def body_to(a, t, key, val, dur=0.45):
    if not hasattr(a, "body_keys"):
        a.body_keys = {}
    a.body_keys.setdefault(key, [(0.0, getattr(a, "body_start", {}).get(key, 0.0), 0.0)])
    a.body_keys[key].append((t, float(val), dur))


def _body_at(a, key, t):
    v = getattr(a, "body_start", {}).get(key, 0.0)
    for (t0, val, dur) in sorted(getattr(a, "body_keys", {}).get(key, []), key=lambda kk: kk[0]):
        if t0 <= t:
            v = val
    return v


def float_away(a, t0, dur, h, dx, dy):
    """Additive root layer: lifted off the ground and carried away like a plastic bag in the wind (tumbling)."""
    @a.layer
    def fn(actor, t):
        if t <= t0:
            return {}
        u = min(1.0, (t - t0) / dur)
        e = 1 - (1 - u) ** 2
        tt = t - t0
        return {"root.z": h * e + 0.8 * math.sin(tt * 5.0) * e,
                "root.x": dx * u + 1.2 * math.sin(tt * 3.1) * e,
                "root.y": dy * u,
                "root.yaw": 45 * math.sin(tt * 4.0) * e,
                "torso.roll": 35 * math.sin(tt * 6.0) * e,
                "torso.pitch": 25 * math.sin(tt * 4.3 + 1) * e}


GIRTH_AT = 2.6     # sunk this deep (studs) = full belly (girth 1.0)
BELLY = True       # plan.json "belly": false -> sinking does not grow a belly (e.g. grounded = sinks, not heavy)


GIRTH_MAX = 2.0    # `grow` may go past a full belly (1.0): 1.0-2.0 = swollen round (2026-12-21)


def girth_to(a, t, g, dur=0.35, cap=1.0):
    """Belly size key. `sink` stays capped at 1.0 (a full belly); `grow` and a beat's "girth" pass cap=GIRTH_MAX."""
    if not hasattr(a, "girth_keys"):
        g0 = getattr(a, "girth_start", None)
        a.girth_keys = [(0.0, min(1.0, getattr(a, "sink_start", 0.0) / GIRTH_AT) if g0 is None else g0, 0.0)]
    a.girth_keys.append((t, max(0.0, min(cap, g)), dur))


def girth_at(a, t):
    """The belly size at t from a.girth_keys (same stepping as anim.bake)."""
    g = 0.0
    for (t0, val, dur) in sorted(getattr(a, "girth_keys", ())):
        if t >= t0 + dur:
            g = val
        elif t > t0:
            g = g + (val - g) * (t - t0) / dur
            break
        else:
            break
    return g


def sink_to(a, t, depth, dur=0.35):
    if not hasattr(a, "sink_keys"):
        a.sink_keys, a.sink_start = [], getattr(a, "sink_start", 0.0)
    a.sink_keys.append((t, depth, dur))
    _sink_layer(a)
    if BELLY:
        girth_to(a, t, depth / GIRTH_AT, dur)            # heavier = bigger belly (and back when lifted)


def hold_item(a, item, t0, t1):
    if not hasattr(a, "held"):
        a.held = []
    a.held.append([item, round(t0, 3), round(t1, 3)])


# ------------------------------------------------------------------ head flames (negro0935's fork)
FLAME_DEFAULT = [0.0]     # the size everyone starts at: plan "flames" (0 = none until a "flame" verb)


def flame_to(a, t, v, dur=0.4):
    """Head flame size: 0 out, ~0.15 a spark, 0.5 low, 1 normal, 1.6 bright, 10+ higher than a house."""
    if not hasattr(a, "flame_keys"):
        a.flame_keys = [(0.0, getattr(a, "flame_start", FLAME_DEFAULT[0]), 0.0)]
    a.flame_keys.append((t, max(0.0, float(v)), dur))


def flame_at(a, t):
    keys = getattr(a, "flame_keys", None)
    if not keys:
        return getattr(a, "flame_start", FLAME_DEFAULT[0])
    g = keys[0][1]
    for (t0, val, dur) in sorted(keys, key=lambda k: k[0]):
        if t0 + dur <= t:
            g = val
    return g


def wear_item(a, item, t0, t1):
    """A hat (any propinfo item) sits on the head from t0 to t1 and moves with it (blender_render._worn_item)."""
    if not hasattr(a, "worn"):
        a.worn = []
    a.worn.append([item, round(t0, 3), round(t1, 3)])


# ------------------------------------------------------------------ sneezes (2026-12-06)

def sneeze(S, a, t, d, at, dur):
    """{"who": "kai", "do": "sneeze", "at": "w4"}: the sneeze lands AT the word. Before it a wind-up ("ah... ah...":
    head back, chest up, arms lifting, two little hitches), then the snap forward with a white puff out of the face.
      "size": 1.0          puff size / power
      "windup": 0.42       seconds of "ah..." before the sneeze (0 = none)
      "face": "dizzy"      face after the sneeze ("pain" = eyes squeezed shut during it)
      "blow": 5            the recoil blows them backward this far (studs), feet off the floor, bent over
      "up": 1.2            height of that arc (default from blow)
      "land": "stand" | "fall" (lands on the back) | "sit" (lands sitting at height "z", e.g. in a pie)
      "launch": true       blown out of town: rockets backward and up into the sky, tumbling ("height", "dist")
    Returns the time the move is over (landing / gone)."""
    size = d.get("size", 1.0)
    tw = max(0.0, t - d.get("windup", 0.42))
    w = t - tw
    p0 = a.sample(t)                                 # keys + earlier layers (a second sneeze after a blow-back)
    x0, y0 = p0["root.x"], p0["root.y"]
    yaw = math.radians(p0["root.yaw"])
    fx, fy = -math.sin(yaw), math.cos(yaw)
    lift = getattr(a, "fly_start", 0.0)
    if d.get("twitch"):                              # "his nose twitched": the wind-up only, no ACHOO (yet)
        tw, w = t, d.get("windup", 0.5)
    if w > 0.12:                                     # "ah... ah...": head tips back, chest up, arms float up
        a.face(tw, d.get("windup_face", "talk"))
        A.pose(a, tw, {"torso.pitch": -11, "head.nod": -24, "arms.swing": (24, 24), "arms.raise": (16, 16),
                       "arms.twist": (0, 0)}, dur=max(2 * F, w * 0.5))
        for k in (0.5, 0.78):
            th = tw + w * k
            if th < tw + w - 3 * F:
                a.move(th, 1.5 * F, {"head.nod": -31}, ease="out")
                a.move(th + 1.5 * F, 2 * F, {"head.nod": -22})
    if d.get("twitch"):
        if d.get("settle", True) and tw + w + 0.5 < dur:
            A.pose(a, tw + w + 0.25, {"torso.pitch": 0, "head.nod": 0, "arms.swing": (0, 0), "arms.raise": (0, 0)},
                   dur=4 * F, face=d.get("face", "worried"), dip=False)
        S.effect(tw + 0.1, "sfx", name="ui_question", gain=0.4)
        return tw + w
    aim = d.get("aim", 0.0)                          # "aim": deg, + = to their left: sneeze aside (not into the lens)
    a.face(t - F, "pain")                            # ACHOO: eyes squeezed shut, the whole body snaps forward
    A.pose(a, t - F, {"torso.pitch": 30, "head.nod": 26, "head.turn": 0.6 * aim, "arms.swing": (-32, -32),
                      "arms.raise": (12, 12), "arms.twist": (0, 0)}, dur=1.5 * F, dip=False)
    if aim:
        ca, sa = math.cos(math.radians(aim)), math.sin(math.radians(aim))
        fx, fy = fx * ca - fy * sa, fx * sa + fy * ca
    hx, hy = x0 + fx * 1.2, y0 + fy * 1.2
    S.effect(t, "dust", pos=(hx, hy, 3.5 + lift), n=int(9 + 5 * size), spread=2.0 + 1.6 * size, dir=(fx, fy),
             cone=0.45, size=0.32 + 0.2 * size, dur=0.45 + 0.12 * size)
    S.effect(t + 0.05, "dust", pos=(x0 + fx * (1.6 + 1.0 * size), y0 + fy * (1.6 + 1.0 * size), 3.4 + lift),
             n=int(4 + 3 * size), spread=1.4 + 1.5 * size, dir=(fx, fy), cone=0.7, size=0.36 + 0.22 * size, dur=0.55)
    fx, fy = -math.sin(yaw), math.cos(yaw)           # the recoil still goes straight back
    S.effect(t, "impact", pos=(hx, hy, 4.2 + lift), n=7, radius=1.1 + 0.5 * size, frames=3)
    S.effect(t, "sfx", name="whoosh", gain=min(1.0, 0.5 + 0.3 * size))
    S.effect(t, "sfx", name="ui_pop", gain=0.55)
    after = d.get("face", "dizzy")
    if d.get("launch"):                              # blown out of town: up and away, tumbling backward
        fly = d.get("dur", 1.3)
        dist, hgt = d.get("dist", 26.0), d.get("height", 46.0)
        arc = d.get("arc", False)                    # "arc": true = up and back DOWN at dist (over a hill, behind it)

        @a.layer
        def fn(actor, tt):
            if tt <= t:
                return {}
            u = min(1.0, (tt - t) / fly)
            e = u if arc else 1 - (1 - u) ** 2
            z = hgt * 4 * u * (1 - u) if arc else hgt * u ** 1.3 + 2.5 * math.sin(math.pi * min(1, u * 3))
            return {"root.x": -fx * dist * e, "root.y": -fy * dist * e, "root.z": z,
                    "torso.pitch": -540.0 * u, "lleg.swing": 30 * math.sin(tt * 25), "rleg.swing": -30 * math.sin(tt * 25),
                    "larm.raise": 40 * u, "rarm.raise": 40 * u}
        a.face(t + 0.18, d.get("face", "scream"))
        S.effect(t + 0.02, "dust", pos=(x0, y0, 0.2), n=10, spread=2.6, size=0.6, dur=0.5)
        S.effect(t + 0.1, "sfx", name="whoosh", gain=0.9)
        if d.get("gone", True):
            a.show(min(dur, t + fly), False)
        return t + fly
    blow = d.get("blow", 0.0)
    if not blow:
        A.pose(a, t + 0.28, {"torso.pitch": 0, "head.nod": 0, "arms.swing": (0, 0), "arms.raise": (0, 0)},
               dur=4 * F, face=after, dip=False)
        return t + 0.45
    fl = d.get("blow_dur", 0.22 + 0.055 * blow)
    up = d.get("up", min(2.6, 0.3 + 0.2 * blow))
    land = d.get("land", "stand")
    zl = d.get("z", 0.0) if land == "sit" else 0.0

    @a.layer
    def fn(actor, tt):                               # recoil: shoved backward, bent over, feet trailing
        if tt <= t:
            return {}
        u = min(1.0, (tt - t) / fl)
        e = 1 - (1 - u) ** 2.2
        out = {"root.x": -fx * blow * e, "root.y": -fy * blow * e,
               "root.z": up * math.sin(math.pi * u) * (1 - u * 0.3) + zl * u * u}
        if u < 1:
            out.update({"lleg.swing": 34 * math.sin(math.pi * u), "rleg.swing": 22 * math.sin(math.pi * u)})
        elif land == "sit":
            out.update({"lleg.swing": 84.0, "rleg.swing": 84.0})
        return out
    tl = t + fl
    lx, ly = x0 - fx * blow, y0 - fy * blow
    S.effect(t + 0.1, "sfx", name="whoosh", gain=0.6)
    if land == "fall":
        FL.fall_back(a, tl - 0.12, scene=S)
        S.effect(tl + 0.1, "sfx", name="thud", gain=0.8)
        S.effect(tl + 0.1, "dust", pos=(lx, ly, 0.0), n=8, spread=2.0)
        a.face(tl, after)
    elif land == "sit":
        A.pose(a, tl - 2 * F, {"torso.pitch": -6, "head.nod": 0, "arms.swing": (40, 40), "arms.raise": (38, 38)},
               dur=3 * F, face=after, dip=False)
        S.effect(tl, "sfx", name="hit_soft", gain=0.9)
        S.effect(tl, "dust", pos=(lx, ly, zl + 0.4), n=12, spread=2.6, size=0.7, dur=0.6)
    else:
        A.pose(a, tl - 2 * F, {"torso.pitch": 0, "head.nod": 0, "arms.swing": (0, 0), "arms.raise": (0, 0)},
               dur=4 * F, face=after, dip=False)
        S.effect(tl, "sfx", name="hit_soft_light", gain=0.5)
        S.effect(tl, "dust", pos=(lx, ly, 0.0), n=6, spread=1.4)
    return tl


def fling(S, a, t, d, dur):
    """2026-12-07: thrown through the air along an arc, from wherever they are (also out of a giant's
    fist: works from a "flying" start height) to "to": [x, y] at height "z" (0 = the ground; 0.7 = sitting in the
    sandbox). "height": apex above the higher end (default 4), "dur" (default 0.9), "spin": somersault degrees
    (default 360), "land": "sit" | "fall" | "stand" | "none" (still in the air when the shot cuts), "face" in the air
    (scream), "after" (face on landing, dizzy). Returns the landing time."""
    p0 = a.sample(t)
    x0, y0 = p0["root.x"], p0["root.y"]
    h0 = getattr(a, "fly_start", 0.0)
    off_x = off_y = 0.0
    if d.get("from"):                                # absolute start [x, y, z] (out of a fist: "in_fist" until t)
        fx_, fy_, fz_ = d["from"]
        off_x, off_y = fx_ - a.value("root.x", t), fy_ - a.value("root.y", t)
        x0, y0, h0 = fx_, fy_, fz_
    tx, ty = d.get("to", [x0, y0])[:2]
    zl = d.get("z", 0.0)
    fl = d.get("dur", 0.9)
    apex = d.get("height", 4.0)
    spin = d.get("spin", 360.0)
    land = d.get("land", "sit")
    from_ = bool(d.get("from"))
    limp = bool(d.get("limp"))                       # "limp": true = no flailing (someone asleep)
    if h0 and not from_:
        fly_to(a, t + fl - 1e-3, 0.0, 1e-3)          # hand the height over to this layer
    sit_legs = land == "sit"

    @a.layer
    def fn(actor, tt):
        if tt <= t:
            return {}
        u = min(1.0, (tt - t) / fl)
        e = u * u * (3 - 2 * u) * 0.35 + u * 0.65
        out = {"root.x": off_x + (tx - x0) * e, "root.y": off_y + (ty - y0) * e}
        base = h0 + (zl - h0) * u
        z = base + apex * 4 * u * (1 - u)
        if from_:
            out["root.z"] = (z if u < 1 else zl) - a.value("root.z", tt)
        else:
            out["root.z"] = (z - h0) if u < 1 else zl    # the fly layer still adds h0 until the landing frame
        if u < 1 and limp:                           # tossed asleep: no flailing limbs
            out["torso.pitch"] = -spin * u
        elif u < 1:
            out.update({"torso.pitch": -spin * u, "lleg.swing": 35 * math.sin(tt * 22),
                        "rleg.swing": -35 * math.sin(tt * 22), "larm.raise": 60 * min(1, u * 4),
                        "rarm.raise": 60 * min(1, u * 4)})
        elif sit_legs:
            out.update({"lleg.swing": 84.0, "rleg.swing": 84.0})
        return out
    a.face(t + 0.05, d.get("face", "scream"))
    S.effect(t, "sfx", name="whoosh", gain=0.8)
    tl = t + fl
    if land == "none":
        return tl
    after = d.get("after", "dizzy")
    if land == "fall":
        FL.fall_back(a, tl - 0.12, scene=S)
        S.effect(tl + 0.1, "sfx", name="thud", gain=0.8)
        S.effect(tl + 0.1, "dust", pos=(tx, ty, zl), n=10, spread=2.4)
    elif land == "sit":
        A.pose(a, tl - 2 * F, {"torso.pitch": -6, "head.nod": 0, "arms.swing": (40, 40), "arms.raise": (38, 38)},
               dur=3 * F, face=after, dip=False)
        S.effect(tl, "sfx", name="hit_soft", gain=0.9)
        S.effect(tl, "dust", pos=(tx, ty, zl + 0.3), n=14, spread=2.8, size=0.7, dur=0.6)
    else:
        A.pose(a, tl - 2 * F, {"torso.pitch": 0, "head.nod": 0, "arms.swing": (0, 0), "arms.raise": (0, 0)},
               dur=4 * F, face=after, dip=False)
        S.effect(tl, "sfx", name="hit_soft_light", gain=0.5)
        S.effect(tl, "dust", pos=(tx, ty, zl), n=6, spread=1.4)
    a.face(tl, after)
    return tl


def burst(S, a, t, d):
    """2026-12-21: {"who", "do": "burst", "at", "debris": "crumbs" | "gravy" | "#hex",
    "to": [dx, dz(, dy)] (how far across, up (and along y) the flight ends, in studs; +x is screen-left, so the default
    [-26, 22] is up and off to screen-right), "dur": 1.6, "zig": 4.5 (zig-zag half-width), "turns": 6, "deflate": 0.5
    (belly at the end; null = leave it), "face": "scream", "spin": 540, "fx": true, "sfx": true}.

    The POP: a glowing ring + flying chunks + a pop and a squeal, a camera kick, then the person shoots off like a
    let-go balloon: a rising line with sharp left-right turns, the body spinning and the belly going down as the air
    runs out. They stay where the flight ends (off screen): cut away, or `hide` them. Start it already round
    ("girth") and, for a frame-1 hook, already off the ground ("flying")."""
    fl = float(d.get("dur", 1.6))
    to_ = list(d.get("to", [-26.0, 22.0])) + [0.0]
    dx, dz, dy = to_[0], to_[1], to_[2]                 # optional 3rd value: studs along y (out a back window)
    amp, turns = float(d.get("zig", 4.5)), float(d.get("turns", 6))
    spin = float(d.get("spin", 540.0))
    px, py = a.value("root.x", t), a.value("root.y", t)
    pz = a.value("root.z", t) + 3.0 * getattr(a, "scale", 1.0)
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L                              # sideways to the flight line (in the camera plane)

    def tri(v):                                           # triangle wave -1..1: straight legs, sharp turns
        v = v % 1.0
        return 4 * v - 1 if v < 0.5 else 3 - 4 * v

    @a.layer
    def fn(actor, tt):
        if tt <= t:
            return {}
        u = min(1.0, (tt - t) / fl)
        e = u * u * (3 - 2 * u) * 0.3 + u * 0.7           # leaves at once, no slow start
        w = amp * tri(u * turns * 0.5 + 0.25) * min(1.0, u * 6)
        out = {"root.x": dx * e + nx * w, "root.z": dz * e + nz * w}
        if dy:
            out["root.y"] = dy * e
        if u < 1:
            out.update({"torso.pitch": -spin * u, "lleg.swing": 30 * math.sin(tt * 24),
                        "rleg.swing": -30 * math.sin(tt * 24), "larm.raise": 70 * min(1, u * 5),
                        "rarm.raise": 70 * min(1, u * 5)})
        return out
    a.face(t + 0.02, d.get("face", "scream"))
    if d.get("deflate", 0.5) is not None:
        girth_to(a, t + 0.1, float(d.get("deflate", 0.5)), max(0.3, fl - 0.2), cap=GIRTH_MAX)
    if d.get("fx", True):
        S.effect(t, "burst", pos=(px, py, pz), debris=d.get("debris", "crumbs"), size=d.get("size", 1.0),
                 n=d.get("n", 30))
        S.effect(t, "impact", pos=(px, py + 0.6, pz), radius=3.2, n=9, frames=3)
    if d.get("sfx", True):                                # "sfx": false = a flight carried on from the last beat
        S.effect(t, "sfx", name="ui_pop", gain=1.0)
        S.effect(t, "sfx", name="punch_light", gain=0.7)
    S.effect(t + 0.05, "sfx", name="whoosh", gain=0.9 if d.get("sfx", True) else 0.5, dur=fl)
    return t + fl


def kick(S, a, t, t_end, big=None, amp=38.0):
    """2026-12-07: {"who": "leo", "do": "kick", "at", "until", "big": "w6", "amp"} on someone lying on
    their back (lie / sleep first): the legs kick up toward the ceiling, left and right in turn (0.28 s per kick), the
    body jiggling. "big" = one huge both-legs kick at that moment (the one that sends the quilt flying): a snap up to
    ~100 deg in 3 frames, held 4, back down; whoosh + cloth flap."""
    per = 0.28

    @a.layer
    def fn(actor, tt):
        out = {}
        if t <= tt <= t_end:
            ramp = min(1.0, (tt - t) / 0.12, (t_end - tt) / 0.12 if t_end > tt else 0.0)
            ph = 2 * math.pi * (tt - t) / per
            out = {"lleg.swing": amp * ramp * max(0.0, math.sin(ph)) ** 0.7,
                   "rleg.swing": amp * ramp * max(0.0, -math.sin(ph)) ** 0.7,
                   "torso.roll": 4.0 * ramp * math.sin(ph), "head.tilt": 3.0 * ramp * math.sin(ph + 0.6)}
        if big is not None and big - 3 * F <= tt <= big + 0.6:
            if tt < big:
                u = (tt - (big - 3 * F)) / (3 * F)
                k = u * u * (3 - 2 * u)
            elif tt < big + 4 * F:
                k = 1.0
            else:
                u = (tt - big - 4 * F) / (0.6 - 4 * F)
                k = 1.0 - u * u * (3 - 2 * u)
            out = {"lleg.swing": 102.0 * k, "rleg.swing": 96.0 * k, "torso.pitch": 8.0 * k,
                   "larm.raise": 40.0 * k, "rarm.raise": 40.0 * k, "head.nod": -10.0 * k}
        return out
    tt = t + per * 0.25
    while tt < t_end - 0.05:
        S.effect(tt, "sfx", name="hit_soft_light", gain=0.18)
        tt += per / 2
    if big is not None:
        S.effect(big - 2 * F, "sfx", name="whoosh", gain=0.9)
        S.effect(big, "sfx", name="hit_soft", gain=0.5)


def throw(S, a, t, d):
    """2026-12-07: {"who": "leo", "do": "throw", "at": release, "item": "pillow", "windup": 0.35, "face"}:
    the item in the right hand, the arm cocked back over the shoulder, then a hard overhand throw that releases at
    "at" (the item leaves the hand there: fly it with a prop "path" starting at "at", "show": "at") and follows
    through. Returns the release time."""
    w = d.get("windup", 0.35)
    if d.get("item"):
        hold_item(a, d["item"], max(0.0, t - w - 0.25), t)
    A.pose(a, t - w, {"rarm.swing": 172.0, "rarm.raise": -14.0, "rarm.twist": 0.0, "torso.twist": 16.0,
                      "torso.pitch": -8.0, "larm.swing": 40.0, "head.nod": -4.0}, dur=4 * F, face=d.get("face", "angry"),
           dip=False)
    A.pose(a, t - 2 * F, {"rarm.swing": 70.0, "rarm.raise": -2.0, "torso.twist": -14.0, "torso.pitch": 12.0,
                          "larm.swing": -10.0, "head.nod": 4.0}, dur=3 * F, dip=False)
    A.pose(a, t + 0.45, {"rarm.swing": 0.0, "rarm.raise": 0.0, "torso.twist": 0.0, "torso.pitch": 0.0,
                         "larm.swing": 0.0, "head.nod": 0.0}, dur=5 * F, dip=False)
    S.effect(t - F, "sfx", name="whoosh", gain=0.7)
    return t


def whisper(S, a, t, t_end, d, actors):
    """{"who": "pell", "do": "whisper", "to": "rosa", "until": "w8"}: hand cupped at the mouth, leaning toward the
    listener (cheated toward the camera so both faces read), head bobbing as she talks. "face": default "sus"."""
    tg = actors.get(d.get("to"))
    yaw = a.value("root.yaw", t)
    if tg is not None:
        tx, ty = tg.value("root.x", t), tg.value("root.y", t) + d.get("cheat", CHEAT + 1.2)
        W.face(a, t - 0.2, tx, ty, scene=S)
        yaw = math.degrees(math.atan2(-(tx - a.value("root.x", t)), ty - a.value("root.y", t)))
    a.face(t, d.get("face", "sus"))
    # the cupping hand goes on the side AWAY from the camera (+y): turned to her right (yaw > 0) her right hand
    # would cross in front of her face, so she uses the left one ("hand": "r" | "l" overrides)
    hand = d.get("hand") or ("l" if ((yaw + 180) % 360 - 180) > 5 else "r")
    A.loop(a, t, t_end, kind="whisper_l" if hand == "l" else "whisper")
    if t_end < S.duration - 0.2:
        A.pose(a, t_end, "neutral")


def pinch(S, a, t, t_end, d, actors):
    """{"who": "leo", "do": "pinch"}: pinch your own nose shut. {"do": "pinch", "on": "mom"}: reach out and pinch
    someone else's (stand ~2.8 apart: he turns to them, cheated toward the camera; their face goes "pain")."""
    tg = actors.get(d.get("on"))
    if tg is None or tg is a:
        a.face(t, d.get("face", "pain"))
        A.loop(a, t, t_end, kind="pinch")
        if t_end < S.duration - 0.2:
            A.pose(a, t_end, "neutral")
        return
    tx, ty = tg.value("root.x", t), tg.value("root.y", t)
    W.face(a, t - 0.25, tx, ty + CHEAT, scene=S)
    ax, ay = a.value("root.x", t), a.value("root.y", t)
    yaw = math.atan2(-(tx - ax), (ty + CHEAT - ay))            # the facing W.face turns him to
    rx, ry = math.cos(yaw), math.sin(yaw)                      # his right (the right shoulder is 1.5 that way)
    fx, fy = -math.sin(yaw), math.cos(yaw)
    nx, ny = tx + (ax - tx) * 0.5 / max(0.5, math.hypot(ax - tx, ay - ty)), ty + (ay - ty) * 0.5 / max(0.5, math.hypot(ax - tx, ay - ty))
    dx, dy = nx - (ax + rx * 1.5), ny - (ay + ry * 1.5)        # shoulder -> the target's nose (front of the head)
    side = dx * rx + dy * ry
    ahead = dx * fx + dy * fy
    tw = max(-40.0, min(70.0, -math.degrees(math.atan2(side, max(0.3, ahead)))))
    A.pose(a, t, {"rarm.swing": 114, "rarm.twist": tw, "rarm.raise": 0, "torso.pitch": 5},
           face=d.get("face", "angry"))
    if t_end < S.duration - 0.2:
        A.pose(a, t_end, "neutral")
    tg.face(t + 0.08, d.get("their_face", "pain"))
    _contact(S, a, tg, t - 0.3, t_end + 0.3)
    S.effect(t + 0.08, "sfx", name="ui_toggle", gain=0.5)


def shush(S, a, t, t_end, times, d):
    """2026-12-09: {"who": "leo", "do": "shush", "at": "w1", "until": "w5", "times": ["w1", "w2", "w3"],
    "face": "angry", "big": false, "hand": "r"|"l"}: one finger up at the lips, leaning in; on every time in "times"
    (default: just "at") a forward jab, a small white "shh" puff out of the mouth and a soft shh sound.
    "big": true = the loudest shush in history: a huge lean, a white blast cone out of the face, an impact ring."""
    p0 = a.sample(t)
    yaw = p0["root.yaw"]
    fx, fy = -math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    x0, y0 = p0["root.x"], p0["root.y"]
    lift = getattr(a, "fly_start", 0.0)
    hand = d.get("hand") or ("l" if ((yaw + 180) % 360 - 180) > 5 else "r")
    a.face(t, d.get("face", "angry"))
    kind = "shush_l" if hand == "l" else "shush"
    if d.get("big"):
        A.pose(a, t - 0.35, {"torso.pitch": -14, "head.nod": -16, "arms.swing": (30, 30), "arms.raise": (20, 20),
                             "arms.twist": (0, 0)}, dur=5 * F, dip=False)      # the huge breath in
        pose = dict(A.POSES[kind])
        pose.update({"torso.pitch": 24, "head.nod": 10})
        A.pose(a, t - F, pose, dur=1.5 * F, dip=False)
        for k, (dist, spread, n) in enumerate(((1.3, 3.2, 22), (3.2, 4.6, 14), (5.5, 6.0, 10))):
            S.effect(t + 0.06 * k, "dust", pos=(x0 + fx * dist, y0 + fy * dist, 3.6 + lift), n=n, spread=spread,
                     dir=(fx, fy), cone=0.6, size=0.45, dur=0.7)
        S.effect(t, "impact", pos=(x0 + fx * 1.4, y0 + fy * 1.4, 4.0 + lift), n=9, radius=2.4, frames=4)
        S.effect(t, "sfx", name="shh_big", gain=0.9)
        S.effect(t, "sfx", name="whoosh", gain=0.9)
        if t_end < S.duration - 0.2:
            A.pose(a, t_end, "neutral")
        return
    A.loop(a, t, t_end, kind=kind)
    for ts in times:
        S.effect(ts, "dust", pos=(x0 + fx * 1.2, y0 + fy * 1.2, 3.7 + lift), n=5, spread=1.1, dir=(fx, fy), cone=0.4,
                 size=0.22, dur=0.4)
        S.effect(ts, "sfx", name="shh", gain=d.get("gain", 0.35))
    if t_end < S.duration - 0.2:
        A.pose(a, t_end, "neutral")


def stomp(S, a, t, d, dur):
    """2026-12-13: {"who": "dad", "do": "stomp", "at": "w3", "n": 1, "face": "angry", "up": false}:
    an angry stomp. Fists balled down at the sides, one leg kicks up, then slams down AT "at" (thud, a dust ring
    at the foot, a ground impact, the body dips). "n": 2+ = a tantrum, legs alternating every 0.34 s.
    "up": true = stop at the top with the leg still raised (a statue frozen mid-stomp; pair with "stone")."""
    yaw = math.radians(a.value("root.yaw", t))
    fx, fy = -math.sin(yaw), math.cos(yaw)
    rx, ry = math.cos(yaw), math.sin(yaw)
    z0 = a.ch["root.z"].sample(t)
    A.pose(a, t - 0.32, "fists_down", dur=3 * F, face=d.get("face", "angry"), dip=False)
    n = max(1, int(d.get("n", 1)))
    for k in range(n):
        tk = t + 0.34 * k
        leg, s = ("rleg", 1.0) if k % 2 == 0 else ("lleg", -1.0)
        a.move(tk - 0.26, 4 * F, {leg + ".swing": 58.0, "torso.pitch": -6.0, "head.nod": -4.0,
                                  "root.z": z0 + 0.18}, ease="out")
        if d.get("up"):
            break
        a.move(tk - 2 * F, 2 * F, {leg + ".swing": -4.0, "torso.pitch": 14.0, "head.nod": 12.0, "root.z": z0 - 0.16},
               ease="in")
        a.move(tk + F, 4 * F, {leg + ".swing": 0.0, "torso.pitch": 6.0, "head.nod": 6.0, "root.z": z0}, ease="smooth")
        px, py = a.value("root.x", tk) + rx * 0.5 * s + fx * 0.4, a.value("root.y", tk) + ry * 0.5 * s + fy * 0.4
        S.effect(tk, "sfx", name="thud", gain=d.get("gain", 0.9))
        S.effect(tk, "dust", pos=(px, py, 0.0), n=8, spread=1.7, size=0.4, dur=0.45)
        S.effect(tk, "impact", pos=(px, py, 0.05), style="ground", radius=1.5)
    if not d.get("up") and not d.get("keep") and t + 0.34 * n + 0.5 < dur - 0.2:
        A.pose(a, t + 0.34 * (n - 1) + 0.55, "neutral", dur=4 * F)
        a.move(t + 0.34 * (n - 1) + 0.55, 4 * F, {"torso.pitch": 0.0, "head.nod": 0.0})


def clap(S, a, t, t_end, d):
    """2026-12-13: {"who": "leo", "do": "clap", "at", "until", "face": "happy"}: clapping in front of the
    chest (a good sport), a clap sound every time the hands meet (7 fr = ~4 claps a second)."""
    a.face(t, d.get("face", "happy"))
    A.loop(a, t, t_end, kind="clap")
    tc, k = t + 4 * F, 0
    snd = d.get("sound", "clap")                     # "sound": "metal" = two saucepans clanging (metal_0..4)
    while tc < t_end - 0.03:
        nm = "metal_%d" % (k % 5) if snd == "metal" else snd
        S.effect(tc, "sfx", name=nm, gain=d.get("gain", 0.45) * (1.0 if k % 2 == 0 else 0.85))
        tc += 7 * F
        k += 1
    if t_end < S.duration - 0.2:
        A.pose(a, t_end, "neutral")


def kick_ball(S, a, t, d):
    """2026-12-09: {"do": "kick", "stand": true, "at"}: a standing soccer kick, foot meets the ball AT "at"
    (fly the ball with a prop "path" starting there). Right leg cocks back, swings through high, arms out."""
    A.pose(a, t - 0.3, {"arms.swing": (35, -20), "arms.raise": (40, 40), "arms.twist": (0, 0), "torso.pitch": -4},
           dur=4 * F, face=d.get("face", "angry"), dip=False)
    a.move(t - 0.3, 4 * F, {"rleg.swing": -45.0}, ease="out")
    a.move(t - 2 * F, 2 * F, {"rleg.swing": 80.0, "torso.pitch": -12.0}, ease="in")
    a.move(t + 0.25, 5 * F, {"rleg.swing": 0.0, "torso.pitch": 0.0}, ease="smooth")
    A.pose(a, t + 0.45, "neutral", dur=4 * F)
    S.effect(t, "sfx", name="punch_light", gain=0.7)
    S.effect(t, "sfx", name="whoosh", gain=0.5)


def _depth_at(a, t):
    d = getattr(a, "sink_start", 0.0)
    for (t0, depth, dur) in sorted(getattr(a, "sink_keys", [])):
        if t0 <= t:
            d = depth
    return d


# ------------------------------------------------------------------ 2026-12-06: trips + belly slides, shoves
# The rule "cut in line and you trip to the back": a faceplant, then a long slide on the belly. Head-first = arms out
# like Superman; "backward" = dragged feet-first, clawing toward the front (the face stays toward the front).

PRONE = {"torso.pitch": 90.0, "torso.roll": 0.0, "torso.twist": 0.0, "head.nod": -62.0, "head.tilt": 0.0,
         "head.turn": 0.0, "arms.swing": (168.0, 172.0), "arms.raise": (-7.0, -5.0), "arms.twist": (0.0, 0.0),
         "legs.swing": (-16.0, -8.0), "legs.raise": (3.0, 3.0), "legs.twist": (0.0, 0.0)}
# arms kept close to the body: a slide passes a line of standing people ~4 studs off its axis without clipping.
# The head is lifted hard (nod -62) so the face looks ahead instead of into the floor: shoot it from in front, low.
DRAGGED = dict(PRONE, **{"arms.swing": (156.0, 162.0), "arms.raise": (-9.0, -6.0), "head.nod": -66.0})
SLIDE_EASE = {"out": lambda u: 1 - (1 - u) ** 2.2, "linear": lambda u: u, "inout": lambda u: u * u * (3 - 2 * u)}


def belly_slide(S, a, t, d, at, dur):
    """{"who": "dex", "do": "belly_slide", "at": "w8", "to": [x, y], "dur": 0.9}: trip (faceplant, IMPACT at "at")
    and slide on the belly until the FEET are at [x, y].
      "backward": true   dragged feet-first (keeps facing the way he faced, so the face stays toward the front of
                         the line); else he spins to face the slide and goes head-first, arms out like Superman
      "prone": true      already down at "at" (a later shot of the same slide): no trip, no spin
      "ease"             "out" = skids to a stop (default when tripping), "linear" = still flying through when the
                         shot cuts (default when prone), "inout"
      "stop": "w9"       the slide stops dead there; "get_up": "w10" pops back up
      "z": -3.45         slide on another surface height (the sea)
      "plunge": true     slides off the end into the air at [x, y], hangs there ("hang" s, looks down), drops into
                         the water ("water" z, default -3.5): a splash, and he is gone
      "face": "scream"   face while sliding
    Returns the time the slide (or the plunge) ends."""
    x0, y0 = a.value("root.x", t), a.value("root.y", t)
    x1, y1 = d["to"]
    dx, dy = x1 - x0, y1 - y0
    dist = max(0.01, math.hypot(dx, dy))
    ux, uy = dx / dist, dy / dist
    back = d.get("backward", False)
    head = math.degrees(math.atan2(-dx, dy))
    prone = d.get("prone", False)
    face = d.get("face", "scream")
    cur = a.value("root.yaw", t)
    yaw = head + 180.0 if back else head
    yaw = cur + ((yaw - cur + 180.0) % 360.0 - 180.0)
    fx, fy = -math.sin(math.radians(yaw)), math.cos(math.radians(yaw))   # the way the body points (feet -> head)
    rx, ry = fy, -fx
    pose = DRAGGED if back else PRONE
    if prone:
        a.key(max(0.0, t - 1e-3), {"root.yaw": yaw})
        a.key(t, {"root.yaw": yaw})
        a.set_pivot(t, 3.0)
        a.key(t, pose, "linear")
        FL.rigid(a, t, t + 0.3)
        a.face(t, face)
        t0 = t
    else:
        if abs(yaw - cur) > 5:                       # spun around to face the slide, then down
            a.move(t - 0.42, 0.14, {"root.yaw": yaw}, ease="out")
        W.release(a, t - 0.5)
        FL.trip_fall(a, t - 5 * F, direction=1, scene=S)
        a.face(t - 6 * F, face)
        a.face(t + 4 * F, face)
        a.move(t + 3 * F, 4 * F, {k: v for k, v in pose.items() if k.split(".")[0] in ("arms", "head")})
        S.effect(t, "sfx", name="thud", gain=0.8)
        t0 = t + 0.04
    if d.get("rule", not prone):                     # the rule firing: a sparkle over him as he goes down
        S.effect(t0 - 0.1, "sparkle", pos=(x0, y0, 4.2), n=3, area=1.0, size=0.8)
        S.effect(t0 - 0.1, "sfx", name="sparkle", gain=0.35)
    slide_dur = d.get("dur", max(0.35, dist / 24.0))
    ease = SLIDE_EASE[d.get("ease", "linear" if prone else "out")]
    t1 = t0 + slide_dur
    t_stop = at(d["stop"]) if "stop" in d else None
    zs = d.get("z", 0.0)
    plunge = d.get("plunge", False)
    water = d.get("water", -3.5)
    hang, drop = d.get("hang", 0.3), d.get("drop", 0.36)

    def off(tt):
        if tt <= t0:
            return 0.0, 0.0, 0.0
        te = min(tt, t_stop) if t_stop is not None else tt
        e = ease(min(1.0, (te - t0) / slide_dur))
        ox, oy, oz = dx * e, dy * e, 0.0
        if plunge and tt > t1 + hang:
            v = min(1.0, (tt - t1 - hang) / drop)
            ox, oy = ox + ux * 1.2 * v, oy + uy * 1.2 * v
            oz = (water - 1.4) * v * v
        return ox, oy, oz

    t_end = (t1 + hang + drop) if plunge else (t_stop if t_stop is not None else t1)

    @a.layer
    def fn(actor, tt):
        if tt <= t0:
            return {"root.z": zs} if (zs and prone) else {}
        ox, oy, oz = off(tt)
        out = {"root.x": ox, "root.y": oy}
        if zs or oz:
            out["root.z"] = zs + oz
        if tt < min(t_end, t1):                      # kicking feet, flapping hands while flying along
            k = math.sin(tt * 26.0)
            out.update({"lleg.swing": -12 * k, "rleg.swing": 12 * k, "larm.raise": -7 * k, "rarm.raise": 7 * k})
        return out

    S.effect(t0 + 0.02, "sfx", name="skid", gain=0.5)
    S.effect(t0, "sfx", name="whoosh", gain=0.45)
    tt = t0 + 0.08
    while tt < min(t_stop if t_stop is not None else t1, dur - 0.05):
        ox, oy, _ = off(tt)
        cx, cy = x0 + ox + fx * 2.4, y0 + oy + fy * 2.4          # the middle of the body
        if zs < -1:                                  # on the sea: white wake puffs on the water either side
            for s in (-1, 1):
                S.effect(tt, "dust", pos=(cx + rx * 1.8 * s, cy + ry * 1.8 * s, water + 0.05), n=3, spread=1.2,
                         size=0.5, dur=0.4)
        else:
            for s in (-1, 1):
                S.effect(tt, "dust", pos=(cx + rx * 1.7 * s, cy + ry * 1.7 * s, 0.0), n=3, spread=0.9, size=0.42, dur=0.3)
        tt += 0.17
    if t_stop is not None:                           # stopped dead: a sparkle where the body lies
        ox, oy, _ = off(t_stop)
        S.effect(t_stop, "sparkle", pos=(x0 + ox + fx * 2.4, y0 + oy + fy * 2.4, 2.2), n=5, area=1.4, size=0.8)
        S.effect(t_stop, "sfx", name="sparkle", gain=0.5)
        S.effect(t_stop, "sfx", name="hit_soft_light", gain=0.5)
        a.face(t_stop + 0.05, d.get("stop_face", "dizzy"))
    if plunge:
        a.face(t1 + 0.04, d.get("hang_face", "shock"))
        a.move(t1 + 0.02, 0.12, {"head.nod": 10.0}, ease="out")              # looks down at the water
        ex, ey, _ = off(t_end)
        cx, cy = x0 + ex + fx * 2.4, y0 + ey + fy * 2.4
        S.effect(t1 + hang - 0.05, "sfx", name="whoosh", gain=0.5)
        S.effect(t_end - 0.04, "splash", pos=(cx, cy, water), size=d.get("splash", 1.4), dur=0.9)
        S.effect(t_end - 0.04, "sfx", name="splash", gain=1.0)
        a.show(t_end + 0.03, False)
    if d.get("plant"):                               # lands face-first: the head drops into the floor / sand
        a.move(t_end, 2 * F, {"head.nod": 6.0}, ease="out")
        a.face(t_end, d.get("plant_face", "dizzy"))
    if "get_up" in d:
        FL.get_up(a, at(d["get_up"]), scene=S)
    return t_end


def shove(S, a, t, d, actors):
    """{"who": "gus", "do": "shove", "target": "grandma", "at": "w5"}: a two-handed shove that lands at "at". He turns
    to them and lunges with both arms out; they lurch "dist" studs away (arms flung up, "their_face" shock).
    "to": [x, y] (+ "via": [x, y], "fly": 0.4, "hop": 0.9) flings them along a curve to that spot instead, feet off
    the floor (shoved past him into the front of the line); he turns toward "to"."""
    tg = actors[d["target"]]
    tx, ty = tg.value("root.x", t), tg.value("root.y", t)
    ax, ay = a.value("root.x", t), a.value("root.y", t)
    if d.get("turn", True):
        fx_, fy_ = d.get("to", (tx, ty))
        W.face(a, t - 0.4, fx_, fy_, scene=S)
    A.pose(a, t - 0.14, "shove", face=d.get("face", "angry"), dip=False)
    A.pose(a, t + d.get("hold", 0.45), "neutral")
    if "to" in d:
        x1, y1 = d["to"]
        vx, vy = d.get("via", ((tx + x1) / 2, (ty + y1) / 2))
        fl, hop = d.get("fly", 0.4), d.get("hop", 0.9)
        tg.hold(t, ["root.x", "root.y"])
        for c in ("root.x", "root.y"):               # cancel any walk still heading somewhere after the shove
            tg.ch[c].keys = [k for k in tg.ch[c].keys if k[0] <= t + 1e-6]
        for k in range(1, 9):
            u = k / 8.0
            tg.ch["root.x"].key(t + fl * u, (1 - u) ** 2 * tx + 2 * (1 - u) * u * vx + u * u * x1, "linear")
            tg.ch["root.y"].key(t + fl * u, (1 - u) ** 2 * ty + 2 * (1 - u) * u * vy + u * u * y1, "linear")

        @tg.layer
        def _hop(actor, tt):
            if t < tt < t + fl:
                return {"root.z": hop * math.sin(math.pi * (tt - t) / fl)}
            return {}
        S.effect(t + fl, "dust", pos=(x1, y1, 0.0), n=6, spread=1.6, size=0.5)
        S.effect(t + fl, "sfx", name="hit_soft_light", gain=0.5)
    else:
        ux, uy = tx - ax, ty - ay
        L = max(0.01, math.hypot(ux, uy))
        ux, uy = ux / L, uy / L
        dist = d.get("dist", 1.6)
        tg.move(t, 0.18, {"root.x": tx + ux * dist, "root.y": ty + uy * dist}, ease="out")
    A.pose(tg, t, {"arms.swing": (58, 58), "arms.raise": (48, 48), "torso.pitch": -10, "head.nod": -14},
           face=d.get("their_face", "shock"), dip=False)
    if d.get("settle", True):
        A.pose(tg, t + 0.4, "neutral")
    _contact(S, a, tg, t - 0.35, t + 0.35)
    S.effect(t, "sfx", name="punch_light", gain=0.75)
    S.effect(t, "sfx", name="whoosh", gain=0.35)
    S.effect(t, "impact", pos=((ax + tx) / 2, (ay + ty) / 2, 3.6), n=6, radius=0.9, frames=2)


# ------------------------------------------------------------------ Fight kit (2026-12-23, moves/fight.py)
# Kid-safe cartoon fighting, adapted from sahilstha0007's fork. Every strike LANDS at "at".

def _xy_of(v, actors, t):
    """"from": a cast name (their spot at t) or [x, y]."""
    if isinstance(v, str):
        return actors[v].value("root.x", t), actors[v].value("root.y", t)
    return float(v[0]), float(v[1])


def _hit_from(a, d, actors, t):
    """Where a hit comes from: "from" (a cast name or [x, y]), else 2 studs in front of them."""
    if "from" in d:
        return _xy_of(d["from"], actors, t)
    fx, fy = FT.fwd(a, t)
    return a.value("root.x", t) + 2 * fx, a.value("root.y", t) + 2 * fy


def _smear(S, a, t, kind, side):
    """A bright motion arc along the swing (render/sets.py _build_smear), shown from 2 fr before the hit to 1 after.
    uppercut: from the shoulder, in the body's forward / up plane, the fist sweeping from low in front to up past the
    chin. high_kick: from the hip, a sweep from out at the side round to high in front."""
    s = 1 if side == "r" else -1
    fx_, fy_ = FT.fwd(a, t)
    rx, ry = fy_, -fx_                                       # own right (facing +y, the right hand is +x)
    x, y, z = a.value("root.x", t), a.value("root.y", t), a.value("root.z", t)
    if kind == "uppercut":
        pos = (x + rx * 1.5 * s, y + ry * 1.5 * s, z + 4.0)
        S.effect(t - 2 * F, "smear", pos=pos, u=(fx_, fy_, 0.0), v=(0.0, 0.0, 1.0), r=2.2, a0=-75.0, a1=62.0,
                 w=0.8, frames=4)
    else:
        c, sn = math.cos(math.radians(40)), math.sin(math.radians(40))
        pos = (x + rx * 0.5 * s, y + ry * 0.5 * s, z + 2.0)
        S.effect(t - 2 * F, "smear", pos=pos, u=(rx * s, ry * s, 0.0), v=(fx_ * c, fy_ * c, sn), r=2.4, a0=5.0,
                 a1=95.0, w=0.8, frames=4)


def _shake(S, t0, t1, amount):
    S.fx_shakes = getattr(S, "fx_shakes", []) + [(t0, min(S.duration, t1), amount)]


def strike(S, a, t, d, actors, kind):
    """punch / kick "high": {"who": "leo", "do": "punch", "target": "max", "at": "w5", "kind": "jab" | "uppercut",
    "hand": "r" | "l", "result": "hit" | "knock" | "block" | "dodge" | "none", "dist": 2.5 (knock), "side": "left"
    (dodge), "guard": "box" | "brawler" (settle back into a guard), "shake": true, "smear": true (uppercut / kick:
    a bright motion arc along the swing), "crack": false (true = the floor cracks under the target), "dip": true
    (an uppercut / kick / knock that lands drops the music out just before it)}. The attacker turns to the target,
    steps in so it connects, and the hit lands at "at"; the target turns to face them and reacts:
    hit = stagger back (pain face), knock = skids back "dist" studs, block = forearms up, dodge = slips it,
    none = no reaction (e.g. pair with a "fall" on them at the same time). A whoosh on every swing; a punch sound,
    an impact burst and a camera shake on a hit (bigger for an uppercut or a kick)."""
    tg = actors.get(d.get("target")) if d.get("target") else None
    heavy = kind in ("uppercut", "high_kick")
    res = d.get("result", "hit") if tg else "none"
    txy = None
    if tg:
        txy = (tg.value("root.x", t - 0.5), tg.value("root.y", t - 0.5))
        W.face(a, t - 0.5, txy[0], txy[1], scene=S)
        if d.get("turn_target", True):
            W.face(tg, t - 0.5, a.value("root.x", t - 0.5), a.value("root.y", t - 0.5), scene=S)
    if res == "block":
        FT.block(tg, t, t + d.get("hold", 0.45), from_xy=(a.value("root.x", t), a.value("root.y", t)))
    elif res == "dodge":
        FT.dodge(tg, t, d.get("side", "left"))
    if kind == "high_kick":
        FT.high_kick(a, t, d.get("leg", "r"), txy, d.get("guard"))
    else:
        FT.punch(a, t, d.get("hand", "r"), kind, txy, d.get("guard"))
    S.effect(t - 3 * F, "sfx", name="whoosh", gain=0.55 if heavy else 0.4)
    if heavy and d.get("smear", True):
        _smear(S, a, t, kind, d.get("leg" if kind == "high_kick" else "hand", "r"))
    if tg and d.get("crack") and d.get("result", "hit") not in ("dodge", "none"):
        import fx as FX                                      # "crack": true = the floor cracks under the target
        FX.add_crack(S, t, on=tg, size=1.3 if heavy else 1.0)
    if not tg:
        return
    _contact(S, a, tg, t - 0.3, t + (0.55 if kind == "high_kick" else 0.3))   # fist / foot meets (or misses) them
    if res in ("none", "dodge"):
        return
    ax, ay = a.value("root.x", t), a.value("root.y", t)
    tx, ty = tg.value("root.x", t), tg.value("root.y", t)
    hit_z = {"jab": 3.9, "uppercut": 4.3, "high_kick": 3.6}[kind]
    hit = (ax + (tx - ax) * 0.75, ay + (ty - ay) * 0.75, hit_z)    # at the target's front, face / chest height
    if res == "block":
        S.effect(t, "sfx", name="hit_soft", gain=0.7)
        S.effect(t, "impact", pos=hit, n=5, radius=1.0, frames=2)
        return
    big = heavy or res == "knock"                            # the music drops out just before the big ones
    S.effect(t, "sfx", name="punch" if big else "punch_light", gain=0.9 if heavy else 0.75,
             **({"dip": True} if big and d.get("dip", True) else {}))
    S.effect(t, "impact", pos=hit, n=8 if heavy else 6, radius=1.6 if heavy else 1.2, frames=3 if heavy else 2)
    if d.get("shake", True):
        _shake(S, t, t + (0.35 if heavy or res == "knock" else 0.2),
               1.0 if heavy or res == "knock" else 0.5)
    if res == "knock":
        _, trail = FT.knockback(tg, t, (ax, ay), d.get("dist", 2.5))
        S.effect(t + 0.04, "sfx", name="skid", gain=0.5)
        for tt, x, y in trail:
            S.effect(tt, "dust", pos=(x, y, 0.0), n=5, spread=1.2, size=0.4, dur=0.4)
    else:
        FT.stagger(tg, t, (ax, ay), 1.4 if heavy else 1.0, face=d.get("their_face", "pain"))


# ------------------------------------------------------------------ 2026-12-15: chains, tethers, breath

def _as_list(v):
    if not v:
        return []
    return v if isinstance(v, list) else [v]


def _lib_props(b):
    """The beat's library props as plain dicts (pos, yaw, scale, size) before the props loop adds them to S."""
    out = []
    for pr in b.get("props", []):
        if not pr.get("prop"):
            continue
        if pr.get("on"):
            px, py, pz = propinfo.place_on(b.get("set", "baseplate"), pr["on"], pr.get("x"), pr.get("y"))
        else:
            px, py, pz = (list(pr["pos"]) + [0.0])[:3]
        sc = pr.get("scale", 1.0)
        out.append(dict(kind="lib", prop=pr["prop"], name=pr.get("name", pr["prop"].split(":")[0]), pos=(px, py, pz),
                        yaw=pr.get("yaw", 0), scale=sc, size=tuple(v * sc for v in propinfo.size(pr["prop"]))))
    return out


DIRS = {"+x": (1.0, 0.0), "-x": (-1.0, 0.0), "+y": (0.0, 1.0), "-y": (0.0, -1.0)}


def _dir(v, dflt=(1.0, 0.0)):
    if v is None:
        return dflt
    if isinstance(v, str):
        return DIRS[v]
    L = math.hypot(v[0], v[1]) or 1.0
    return (v[0] / L, v[1] / L)


def add_chains(S, b, at, actors, dur):
    """Verb {"who": "leo", "do": "grab_ankle", "of": "bea", "at": "w3", "hand": "one", "reach": 0.3, "until"} and
    beat key "chain" (list top -> bottom, or {"order": [...], "anchor", "swing", "sway", "fall", "floor", "hands"}):
    see moves/chain.py Chain. {"who": "dad", "do": "let_go", "at": "w9"} = drops off (the people under him with him)."""
    spec = b.get("chain")
    opts = spec if isinstance(spec, dict) else {}
    order = list(opts.get("order", []) if isinstance(spec, dict) else (spec or []))
    lets = {d["who"]: at(d.get("at", 0.0)) for d in b.get("do", []) if d.get("do") == "let_go"}
    hands_opt = opts.get("hands", {})
    links = {}
    for d in b.get("do", []):
        if d.get("do") != "grab_ankle":
            continue
        one = d.get("hand", hands_opt.get(d["who"])) in ("one", 1, "1", "r", "right")
        links[d["who"]] = dict(of=d["of"], join=at(d.get("at", 0.0)), reach=d.get("reach", 0.3),
                               hands="one" if one else "two",
                               release=at(d["until"]) if "until" in d else lets.get(d["who"]))
    for k in range(1, len(order)):                   # listed in the chain, no grab verb: holding from the start
        nm = order[k]
        if nm not in links:
            links[nm] = dict(of=order[k - 1], join=0.0, reach=0.3, hands=hands_opt.get(nm, "two"),
                             release=lets.get(nm))
        elif links[nm]["of"] != order[k - 1]:
            raise ValueError("chain: %s grabs %s but the chain order puts %s above" % (nm, links[nm]["of"],
                                                                                        order[k - 1]))
    if not links:
        return
    if not order:                                   # grab verbs only: follow who-holds-whom from the top
        held = {}
        for nm, L in links.items():
            if L["of"] in held:
                raise ValueError("grab_ankle: %s and %s both hold %s (one per ankle pair)" % (held[L["of"]], nm, L["of"]))
            held[L["of"]] = nm
        tops = [L["of"] for L in links.values() if L["of"] not in links]
        chains = []
        for tp in dict.fromkeys(tops):
            o = [tp]
            while o[-1] in held:
                o.append(held[o[-1]])
            chains.append(o)
    else:
        chains = [order]
    anchors = []
    for an in _as_list(opts.get("anchor")):
        if isinstance(an, str):
            an = {"who": an}
        t1 = an.get("until", an.get("release"))
        anchors.append((an["who"], at(an.get("from", 0.0)), at(t1) if t1 is not None else dur + 1.0))
    sw = _as_list(opts.get("swing")) + _as_list(b.get("swing"))
    swings = [(at(s.get("at", 0.0)), float(s.get("swing", s.get("deg", 0.0))), s.get("dur", 0.8),
               _dir(s.get("dir"))) for s in sw]
    for o in chains:
        for nm in o:
            if nm not in actors:
                raise ValueError("chain: %r is not in this beat (place them)" % nm)
        CH.Chain(S, [actors[nm] for nm in o], {nm: links[nm] for nm in o[1:]}, anchors=anchors, swings=swings,
                 sway=opts.get("sway", 3.0), fall=at(opts["fall"]) if "fall" in opts else None,
                 floor=opts.get("floor", 0.0), rise=opts.get("rise", 0.45))
        for nm in o[1:]:
            L = links[nm]
            if L["join"] > 0.0:
                S.effect(L["join"], "sfx", name="hit_soft_light", gain=0.5)
            if L.get("release") is not None:
                S.effect(L["release"], "sfx", name="whoosh", gain=0.5)
        if "fall" in opts:
            S.effect(at(opts["fall"]), "sfx", name="whoosh", gain=0.8)


def add_tethers(S, b, at, actors):
    """Beat key "tether": {"from": "couch" | [x, y, z] | person, "to": "bea", "len": 4, "snap": "w9",
    "at": [x, y, z] (point on the prop in its own frame; default the front face near its +x end, low),
    "split": 0.55 (snap point, fraction from the prop), "color": "#d32f2f", "thick": 0.07, "handles": true}
    (or a list of them): a live rope from the prop to the person's waist; it pulls taut at "len" (their flight is
    held to that length until "snap"), then breaks into two flopping halves."""
    for tt in _as_list(b.get("tether")):
        a = actors[tt["to"]]
        src = tt.get("from")
        box = None
        if isinstance(src, list):
            A = tuple((list(src) + [0.5])[:3])
        elif src in actors:
            A = CH.waist_point(actors[src], actors[src].world(0.0))
        else:
            pr = next((p for p in S.props if p.get("kind") == "lib" and src in (p.get("name"), p.get("prop"))), None)
            if pr is None:
                raise ValueError("tether: no prop %r in this beat" % src)
            sx, sy, sz = pr["size"]
            lx, ly, lz = tt.get("at", (0.42 * sx, sy / 2 + 0.08, 0.35))
            yw = math.radians(pr.get("yaw", 0.0))
            px, py, pz = pr["pos"]
            A = (px + lx * math.cos(yw) - ly * math.sin(yw), py + lx * math.sin(yw) + ly * math.cos(yw), pz + lz)
            if abs(math.sin(yw)) > 0.7:
                sx, sy = sy, sx
            box = ((px - sx / 2, py - sy / 2, pz), (px + sx / 2, py + sy / 2, pz + sz))
        t_snap = at(tt["snap"]) if tt.get("snap") is not None else None
        # Sets track: "hand": "r" | "l" ties the rope to that fist instead of the waist (a cord to a
        # plug Dad holds; no length clamp), "show": "wN" = the rope appears then (before: not drawn)
        hand = tt.get("hand")
        r = CH.Tether(S, a, A, length=tt.get("len", 4.0), t_snap=t_snap, split=tt.get("split", 0.55),
                      prop_box=box, color=tt.get("color", "#d32f2f"), radius=tt.get("thick", 0.07),
                      handles=tt.get("handles", not hand), end=(hand + "hand") if hand else "waist",
                      t_show=at(tt["show"]) if tt.get("show") is not None else None)
        if t_snap is not None:
            S.effect(t_snap, "sfx", name=tt.get("snap_sfx", "crack"), gain=0.8)
            S.effect(t_snap, "sfx", name="whoosh", gain=0.4)
        if tt.get("twang", not hand):
            tw = r.first_taut(S.duration)
            if tw is not None and tw > 0.05:
                S.effect(tw, "sfx", name="boing", gain=0.45)


# ------------------------------------------------------------------ sets track (2026-12-17): the oven

def _oven_keys(S, pr, lp, at):
    """Keys of the `oven_front` lib prop (render/proplib.oven_front; drawn by sets._oven_parts):
      "display": "off" (default) | "12" (red, glowing) | "740" (warm white) or [[t, "12"|"740"|"off"], ...]
      "blink": [from, until(, half)]: the lit digits go off / on every `half` s (default 0.35) in that window
               (or a list of windows)
      "eyes": "wN" (on from then) or [[t, true | false], ...]: two red keyhole eyes in the door glass
      "door_keys": [[t, deg], ...]: the door on its bottom hinge, 0 shut -> -90 open (eased between keys)
      "press": ["w3", "w3+0.3", ...]: the clock buttons nudge in (a click each)
      "unplug": "wN": the plug in the wall socket and its cord loop vanish (Dad holds the "plug" prop from then)
      "sfx": false: no automatic sounds (button beeps, door open / bang, plug pop, the unplugged flicker buzz)."""
    snd = pr.get("sfx", True)

    def norm(v):                                     # "12" / "12:00" / "1200" -> "12", "7:40" -> "740"
        v = str(v).replace(":", "").strip()
        return "12" if v in ("12", "1200") else v
    disp = pr.get("display", "off")
    disp = [[0.0, norm(disp)]] if not isinstance(disp, list) else [[at(k[0]), norm(k[1])] for k in disp]
    disp = sorted(disp, key=lambda q: q[0])
    wins = pr.get("blink") or []
    wins = [wins] if wins and not isinstance(wins[0], list) else wins
    wins = [(at(w[0]), at(w[1]), float(w[2]) if len(w) > 2 else 0.35) for w in wins]

    def state(t):
        s = "off"
        for tk, v in disp:
            if t + 1e-6 >= tk:
                s = v
        for a, b, h in wins:
            if a - 1e-6 <= t < b and int((t - a + 1e-6) / h) % 2 == 1:
                return "off"
        return s
    times = {0.0} | {k[0] for k in disp}
    for a, b, h in wins:
        k = 0
        while a + k * h < b - 1e-6:
            times.add(a + k * h)
            k += 1
        times.add(b)
    parts = {}
    for name, v in (("d12", "12"), ("d740", "740")):
        ks, last = [], None
        for t in sorted(times):
            on = state(t) == v
            if on != last:
                ks.append([round(t, 4), on])
                last = on
        parts[name] = ks
    ey = pr.get("eyes")
    if ey is not None:
        parts["eyes"] = [[0.0, False], [at(ey), True]] if not isinstance(ey, list) else \
            [[0.0, False]] + [[at(k[0]), bool(k[1])] for k in ey]
    else:
        parts["eyes"] = [[0.0, False]]
    up = pr.get("unplug")
    parts["plugged"] = [[0.0, True]] + ([[at(up), False]] if up is not None else [])
    if up is not None and snd:
        S.effect(at(up), "sfx", name="ui_pop", gain=0.6)
        for tk, v in disp:                           # lights up again while unplugged: an electric flicker buzz
            if tk > at(up) and v != "off":
                S.effect(tk, "sfx", name="buzz", gain=0.6)
                break
    lp["parts"] = parts
    if pr.get("door_keys"):
        dk = sorted([[at(k[0]), float(k[1])] for k in pr["door_keys"]], key=lambda q: q[0])
        lp["door"] = dk
        for (ta, da), (tb, db) in zip(dk, dk[1:]):
            if snd and abs(db - da) > 20:
                S.effect(ta, "sfx", name="door_open" if db < da else "door_close", gain=0.5)
    if pr.get("press"):
        lp["press"] = sorted(at(t) for t in _as_list(pr["press"]))
        if snd:
            for t in lp["press"]:
                S.effect(t, "sfx", name="beep", gain=0.4)


MOUTHS = {"moon_face": (0.0, 17.6, 10.4)}          # creature mouth (studs at scale 1, creature frame) for breath


def _breath(S, gu, tg, at):
    """gusts entry with "toward": streaks converge on a point (a fan of narrow gusts, each ending there) plus snow
    flakes pulled along; "sputter" breaks it into short weakening puffs that stop. See the beat key docs."""
    tw = gu["toward"]
    if isinstance(tw, str):
        keys, style, sc0 = S.creature_keys[tw]
        x, y, yaw, z, _p, sc = _creature_at(keys, tg)
        sc = sc or sc0
        mx, my, mz = [v * sc for v in gu.get("mouth", MOUTHS.get(style.split(":")[0], (0.0, 1.0, 2.5)))]
        yr = math.radians(yaw)
        T = (x + mx * math.cos(yr) - my * math.sin(yr), y + mx * math.sin(yr) + my * math.cos(yr), z + mz)
    else:
        T = tuple((list(tw) + [3.0])[:3])
    if gu.get("pos") is not None and gu.get("dir") is None:
        p = gu["pos"]
        dx, dy = _dir((T[0] - p[0], T[1] - p[1]))
    else:
        dx, dy = _dir(gu.get("dir"), (0.0, -1.0))
    L, width, height = gu.get("len", 22.0), gu.get("width", 10.0), gu.get("height", 6.0)
    fan = max(1, int(gu.get("fan", 5)))
    spread = math.radians(gu.get("spread", 34.0))
    n_all, dur = gu.get("n", 30), gu.get("dur", 1.0)
    cz = T[2] + 3.0 - (0.5 + height) / 2

    def fanout(t0, d_, n_tot, flakes, lead=0.45):
        for i in range(fan):
            a = (-spread / 2 + spread * i / (fan - 1)) if fan > 1 else 0.0
            ux, uy = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
            S.effect(t0, "gust", pos=(T[0] - ux * L * lead, T[1] - uy * L * lead, cz), dir=(ux, uy), dur=d_,
                     width=max(1.4, width / fan), length=L, n=max(2, n_tot // fan), leaves=0, height=height)
        for j in range(flakes):                     # snowflakes sucked along toward the point
            a = -spread / 2 + spread * ((j * 0.618) % 1.0)
            ux, uy = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
            r = L * (0.25 + 0.6 * ((j * 0.383) % 1.0))
            zz = T[2] + (((j * 0.731) % 1.0) - 0.5) * height * 0.8
            S.effect(t0 + d_ * 0.6 * j / max(1, flakes), "dust", pos=(T[0] - ux * r, T[1] - uy * r, zz - 0.25), n=3,
                     spread=min(r * 0.8, 7.0), dir=(ux, uy), cone=0.2, size=0.16, dur=min(0.9, d_))

    sp = gu.get("sputter")
    if sp:
        sp = sp if isinstance(sp, dict) else {}
        k_n, gap, sd = sp.get("n", 4), sp.get("gap", 0.28), sp.get("dur", 0.18)
        t_ = tg
        for k in range(k_n):
            fade = 1.0 - k / (k_n + 0.5)
            fanout(t_, sd, int(n_all * fade), 0, lead=0.25)
            S.effect(t_ + sd, "dust", pos=T, n=4, spread=1.6 * fade + 0.6, dir=(-dx, -dy), cone=0.6,
                     size=0.35 * fade + 0.15, dur=0.35)
            if gu.get("sound", True):
                S.effect(t_, "sfx", name="whoosh", gain=gu.get("gain", 0.8) * fade)
            t_ += gap * (1 + 0.35 * k)
        return
    fanout(tg, dur, n_all, gu.get("flakes", 10))
    if gu.get("sound", True):
        S.effect(tg, "sfx", name="whoosh", gain=gu.get("gain", 0.9))


# ------------------------------------------------------------------ build one beat

def build_beat(plan, i):
    global BELLY
    BELLY = plan.p.get("belly", True)
    b = plan.p["beats"][i]
    f0, f1 = frames_of(b["_t0"], b["_t1"])
    T0 = f0 / FPS
    SMOOTH = plan.p.get("anim_style") == "smooth"     # plan.json "anim_style": "smooth" / "walk_style": "big"
    style_smooth.use_profile(SMOOTH, plan.p.get("walk_style") == "big")   # (moves/style_smooth.py; noahchowdhury963-hue)
    S = anim.Scene("beat_%02d" % i, duration=(f1 - f0) / FPS, set_name=b.get("set", "baseplate"))
    CAM = C.set_style(plan.p.get("camera"))           # plan.json "camera": "measured" (#2); else "classic"
    MEASURED = CAM == "measured"
    if b.get("look"):
        S.look = b["look"]
    S.face_set = plan.p.get("face_set")               # plan.json "face_set": "x" -> assets/generated/faces_x/ first
    S.face_rest = dict(plan.p.get("face_rest") or {})  # {"red": "smug"}: the face when no expression is keyed
    S.stable_background = bool(plan.p.get("stable_background"))   # plan.json: a steadier background (blender_render)
    S.pits = plan.p.get("pits", True)                # plan.json "pits": false
    cast = plan.p["cast"]
    who = set(b.get("place", {})) | {d["who"] for d in b.get("do", []) if "who" in d}
    who |= {d["of"] for d in b.get("do", []) if d.get("do") == "grab_ankle" and d.get("of")}   # whoever is hung from
    who |= {r for d in b.get("do", []) if d.get("do") == "drive" for r in d.get("riders", [])}  # seated in the car
    ch_ = b.get("chain")
    who |= set((ch_.get("order", []) if isinstance(ch_, dict) else ch_) or [])
    who |= {tt["to"] for tt in _as_list(b.get("tether")) if isinstance(tt.get("to"), str)}
    # the beat's leads: whoever a "do" line is about ("who") or aimed at ("target", "on", "of", "to", "with"). check's
    # CUT rule fails a shot that leaves one of them half out of the frame; a bystander in a group shot only warns
    S.leads = {d["who"] for d in b.get("do", []) if isinstance(d.get("who"), str)} | {
        d[k] for d in b.get("do", []) for k in ("target", "on", "of", "to", "with") if isinstance(d.get(k), str)}
    actors = {}
    carried = BC.starts(plan.p)[i]                      # become / unbecome: the look each person carries in
    bchanges = BC.changes(plan.p, b, i)                 # (checked here: a bad "into" stops the build in plain words)
    for k, name in enumerate(sorted(who)):
        x, y, yaw = (b.get("place", {}).get(name) or [-3.5 * (len(who) - 1) / 2 + 3.5 * k, 0.0, 0.0])[:3]
        actors[name] = S.actor(name, avatar=(b.get("avatars") or {}).get(name, carried.get(name, cast.get(name, name))),
                               x=x, y=y, yaw=yaw)       # beat "avatars": {"noah": "noah_rune"} = another look here
        if name in plan.p.get("scales", {}):            # plan.json "scales": {"bea": 0.8} (opt-in; drawn smaller)
            actors[name].scale = float(plan.p["scales"][name])
        if actors[name].avatar == "shadow":             # a living shadow is always a little see-through (a "fade"
            fade_to(actors[name], 0.0, SHADOW_FADE, 0.0)   # verb still changes it; render: casts no shadow itself)
        pl = b.get("place", {}).get(name) or []
        if len(pl) > 3 and pl[3]:                      # 4th value: already sunk this deep (studs)
            actors[name].sink_start = pl[3]
            actors[name].sink_keys = []
            _sink_layer(actors[name])
            if BELLY:
                girth_to(actors[name], 0.0, pl[3] / GIRTH_AT, 0.0)
    # starting states (2026-12-23, ideas from anthonyFalter's fork): "faces": {"mom": "sad_soft"} = the face at t=0;
    # "lying": {"mom": [x, y, z, yaw]} = already lying there (on her back, breathing; z 2.5 = on a bed);
    # "elevated": {"theo": 11.25} = stands this many studs up all beat (a 2nd-floor window, a balcony)
    for name, f_ in (b.get("faces") or {}).items():
        if name in actors:
            actors[name].face(0.0, f_)
    for name, lv in (b.get("lying") or {}).items():
        if name in actors:
            lx, ly, lz, lyaw = (list(lv) + [0.0, 0.0, 0.0, 0.0])[:4]
            U.lie(actors[name], 0.0, lx, ly, z=lz, yaw=lyaw, dur=0.01)
            U.sleep_layer(actors[name], 0.0, S.duration)
    for name, zh in (b.get("elevated") or {}).items():
        if name in actors:
            actors[name].layer(lambda _a, _t, _z=float(zh): {"root.z": _z})
    for name, st in (b.get("bugs") or {}).items():      # "bugs": {"lily": 2} = starts the beat at that bug stage
        if name in actors:
            actors[name].bug_start = float(st)
            bug_to(actors[name], 0.0, float(st), 0.0)
    for name, g in (b.get("girth") or {}).items():      # "girth": {"dad": 1.0} = starts the beat that round (0..2)
        if name in actors:
            actors[name].girth_start = max(0.0, min(GIRTH_MAX, float(g)))
            girth_to(actors[name], 0.0, float(g), 0.0, cap=GIRTH_MAX)
    FLAME_DEFAULT[0] = float(plan.p["flames"]) if plan.p.get("flames") is not None else 0.0
    if plan.p.get("flames") is not None:                # plan "flames": 1.0 = everyone has a head flame this size
        S.flames = float(b.get("flames_all", plan.p["flames"]))     # (beat "flames_all" overrides it for a beat)
        FLAME_DEFAULT[0] = S.flames
    for name, v in (b.get("flames") or {}).items():     # beat "flames": {"grandma": 0.3} = starts the beat that size
        if name in actors:
            actors[name].flame_start = float(v)
            flame_to(actors[name], 0.0, float(v), 0.0)
    for name, st in (b.get("stone") or {}).items():     # "stone": {"dad": 0.3} = starts the beat that gray (0..1)
        if name in actors:                              # "ice" = a full statue of ice (Adria418's fork)
            if st == "ice":
                actors[name].stone_ice, st = True, 1.0
            actors[name].stone_start = float(st)
            stone_to(actors[name], 0.0, float(st), 0.0)
            if float(st) >= 0.99:                        # starts the beat a full statue: no drift until a crack
                freeze_from(actors[name], 0.0)
    for name in (b.get("frozen") or []):                # "frozen": ["mom"] = stopped in time all beat (no breath or
        if name in actors:                              # drift; verb "unfreeze" lets go; ypv6wbr4mt-a11y's fork)
            freeze_from(actors[name], 0.0)
    for name, v in (b.get("faded") or {}).items():      # "faded": {"mia": 0.75} = starts the beat see-through
        if name in actors:
            fade_to(actors[name], 0.0, float(v), 0.0)
    for name, v in (b.get("grey") or {}).items():       # "grey": {"mom": 1} = starts the beat drained of colour
        if name in actors:
            grey_to(actors[name], 0.0, float(v), 0.0)
    for name, st in (b.get("body") or {}).items():      # "body": {"leo": {"buff": -1, "pants": 1}} = start state
        if name in actors:
            bad = [k for k in st if k not in BODY_KEYS]
            if bad:
                raise ValueError("beat %d \"body\" %s: unknown key(s) %s (use %s)" % (i, name, bad, ", ".join(BODY_KEYS)))
            actors[name].body_start = dict(st)
            for key, val in st.items():
                body_to(actors[name], 0.0, key, val, 0.0)
    for name, h in (b.get("flying") or {}).items():     # "flying": {"fogg": 5} = starts the beat in the air
        if name in actors:
            actors[name].fly_start = float(h)
            fly_to(actors[name], 0.0, float(h), 0.0)
    for name, h in (b.get("perch") or {}).items():      # "perch": {"leo": 5.15} = standing up on something that
        if name in actors:                              # high (a slide deck), steady (no flying bob)
            actors[name].layer(lambda actor, t, h=float(h): {"root.z": h})
    at = lambda v: _at(b, v, T0)  # noqa: E731
    if b.get("world_grey") is not None:                 # the set, props, extras and sky drained of colour
        S.world_grey = world_grey_keys(b["world_grey"], at)
    if b.get("aura"):                                   # "aura": {"leo": "rage"}: a glowing energy field (render/aura.py)
        import fx as FX
        S.aura = FX.aura_spec(b["aura"], actors, at, S.duration)
    if b.get("lightshow"):                              # lamps flicker / go off / red alarm (render/lightshow.py)
        S.lightshow = [dict(e, at=at(e.get("at", 0.0)), until=at(e["until"]) if "until" in e else S.duration)
                       for e in b["lightshow"]]
    if b.get("lights"):                                 # extra plain lamps: [{"pos": [x, y, z], "energy": 600,
        S.lights = [dict(e, **({"at": at(e["at"])} if "at" in e else {}),   # "color", "radius", "shadow", "at",
                         **({"until": at(e["until"])} if "until" in e else {}))   # "until"}] (render/blender_render.py)
                    for e in b["lights"]]
    if b.get("sun_az") is not None:                     # "sun_az": 134 = the sun comes from there this beat (deg;
        S.sun_az = float(b["sun_az"])                   # the look's own otherwise): a shot looking against the sun
    if b.get("dof") is not None:                        # keeps faces lit. "dof": -1 = no background blur this beat,
        S.dof = float(b["dof"])                         # >0 = that f-stop (kimcm86's fork)
    if b.get("mirror", plan.p.get("mirror")):           # "mirror": "dark" (beat, or the whole plan) = the bedrooms'
        S.mirror = str(b.get("mirror", plan.p.get("mirror")))   # mirror is empty dark glass (relaxdosevl1's fork)
    dur = S.duration
    for name, hs in (b.get("hair") or {}).items():   # hair kit state at the beat start: {"jax": {"hairs": 3,
        if name in actors:                              # "bald": 1, "lie_color": "#7a4a0c"}} (each beat is built
            hair_init(actors[name], hs)                 # fresh: carry it into every later beat)
            for ch, key in (("hairs", "hairs"), ("hair_bald", "bald")):
                if key in hs:
                    setattr(actors[name], ch + "_start", float(hs[key]))
                    hair_to(actors[name], ch, 0.0, float(hs[key]), 0.0)
    busy, falls, walkers, reactions, doers = set(), [], [], [], []
    becomes = []                                     # (t, who, look, how, dur): stand-in bodies after the shots
    for d in b.get("do", []):
        verb = d["do"]
        t = at(d.get("at", 0.0))
        if verb in ("sit", "lie", "sleep") and t < 0.05 and SMOOTH:
            t = -2.0                                 # smooth profile: already seated / down on frame 1 (no slow glide)
        if verb == "sfx":
            S.effect(t, "sfx", name=d["name"], gain=d.get("gain", 0.8), dur=d.get("dur"))
            continue
        if verb == "watch":                          # resolved before the shots, once creatures and props exist;
            continue                                 # a watcher stays "alive" (breathing) under the gaze
        a = actors[d["who"]]
        busy.add(d["who"])
        if verb == "extra_arms":                         # a second pair of arms (Mauuuu111's fork): core/extra_arms.py
            xa = XA.attach(a, sum(map(ord, d["who"])))
            if "pose" in d:                              # [lsw, lra, rsw, rra]: swing / raise of the lower arms, deg
                xa.key(t, d["pose"], d.get("dur", 0.2))
            if "reach" in d:                             # [[x, y, z] left hand, [x, y, z] right hand], torso space
                (l0, l1, l2), (r0, r1, r2) = XA.reach(-1, *d["reach"][0]), XA.reach(1, *d["reach"][1])
                xa.key(t, [l0, l1, r0, r1, l2, r2], d.get("dur", 0.2))
            if "wrap" in d:                              # 1 = the two arms close around the waist from behind
                xa.wrap.append((t if t > 0.01 else -5.0, float(d["wrap"]), d.get("dur", 0.5)))
            if d.get("drain"):                           # true = sleeves gone, grey from here on
                xa.drain = t
            if "rider" in d:                             # true = the thing on the back is there
                xa.rider.append((t if t > 0.01 else -1.0, d["rider"]))
            if "show" in d:                              # false = no second pair (yet)
                xa.shown.append((t if t > 0.01 else -0.5, d["show"]))
            if "head" in d:                              # the rider's head: [turn, tilt, peek over a shoulder -1..1]
                h = d["head"]
                xa.head.append((t if t > 0.01 else -0.9, h[0], h[1], h[2] if len(h) > 2 else 0.0))
            if "items" in d:                             # {"Left Arm": "phone"} held by the lower hands
                a.extra_arms_items = d["items"]
            continue
        if verb in ACTING:                           # who an automatic close-up should show (idea from xuz24's fork)
            doers.append((t, at(d["until"]) if "until" in d else t + 1.2, a))
        if verb in ("walk", "run", "scurry", "carry"):
            gait = "walk" if verb == "walk" else verb
            W.walk(a, t, d["to"][0], d["to"][1], scene=S, gait=gait, stop_at_end=d.get("stop", verb != "run"))
            walkers.append((t, a))
            if d.get("plow"):                        # sunk and moving: floor chunks and dust kick up along the path
                px, py = a.value("root.x", t), a.value("root.y", t)
                tt = t + 0.15
                while tt < dur - 0.1:
                    qx, qy = a.value("root.x", tt), a.value("root.y", tt)
                    if math.hypot(qx - px, qy - py) > 0.9:
                        S.effect(tt, "dust", pos=(qx, qy, 0.0), n=6, spread=1.6, size=0.5)
                        px, py = qx, qy
                    tt += 0.3
                S.effect(t + 0.1, "sfx", name="whoosh", gain=0.35)
        elif verb == "fall":
            fall_now(S, a, t, face=d.get("face"), direction=d.get("direction", 1))
            S.effect(t, "sfx", name="thud", gain=d.get("gain", 0.8))
            falls.append((t, a))
        elif verb == "drop":
            h = d.get("height", 8.0)
            drop_from(a, max(0.0, t - d.get("time", 0.7)), t, h)
            k = float(getattr(a, "scale", 1.0) or 1.0)
            if d.get("feet"):                        # "feet": true = lands standing up (torreslarry242-spec's fork)
                J.land(a, t, scene=S, heavy=1.3)     # the jumps' landing: crouch, spring up, dust at the feet
                S.effect(t, "sfx", name="hit_soft_light", gain=0.6)
                reactions.append((t, a))
            else:
                fall_now(S, a, t, face=d.get("face"))
                S.effect(t, "sfx", name="thud", gain=1.0)
                S.effect(t, "impact", pos=(a.value("root.x", t), a.value("root.y", t), 0.3),
                         **({"radius": 2.0 * k} if k != 1.0 else {}))
                falls.append((t, a))
        elif verb == "fall_back":
            FL.fall_back(a, t, scene=S)
            S.effect(t + 0.2, "sfx", name="thud", gain=0.8)
            falls.append((t + 0.2, a))
        elif verb == "slide":
            slide(a, t, d.get("dist", 6.0), d.get("dur", 0.55))
            S.effect(t + 0.1, "sfx", name="whoosh", gain=0.5)
        elif verb == "backwards":
            backwards(a, t, t + d.get("dur", 1.4), d.get("dist", 5.0))
        elif verb == "get_up":
            FL.get_up(a, t, scene=S)
        elif verb == "help_up":
            tg = actors[d["target"]]
            reach_down(a, t)
            FL.get_up(tg, t + 0.6, scene=S)
            straighten(a, t + 0.8)
            S.effect(t + 0.7, "sfx", name="boing", gain=0.4)
        elif verb == "jump":
            J.jump(a, t, dx=d.get("dx", 0.0), dy=d.get("dy", 0.0), height=d.get("height"), scene=S)
        elif verb == "hop":
            J.hop(a, t, scene=S)
        elif verb == "pose" and d.get("snap"):       # already in the pose (hard keys, no travel): a statue at t
            if d.get("face"):
                a.face(t, d["face"])
            a.key(t, A._full(d["pose"]))
        elif verb == "pose":                         # optional "dur" (s): a slow, smooth travel into the pose instead
            A.pose(a, t, d["pose"], dur=d.get("dur"), face=d.get("face"))   # of a snap (tfburgosamador-spec's fork)
            reactions.append((t, a))
        elif verb == "look":
            A.look(a, t, turn=d.get("turn", 0.0), nod=d.get("nod", 0.0))
        elif verb == "nod":
            A.nod(a, t)
        elif verb == "shock":
            A.shock(a, t)
            reactions.append((t, a))
        elif verb == "wave":
            A.wave(a, t, side=d.get("side", "r"), n=d.get("cycles", 2), face=d.get("face", "happy"))   # "cycles":
                                                                                    # waves (xuz24's fork)
        elif verb == "point":
            A.point(a, t, at_xy=tuple(d.get("xy", (0.0, 8.0))), face=d.get("face"))
        elif verb == "face":
            a.face(t, d["face"])
        elif verb == "turn" and (d.get("steps") or d.get("dur")):   # kimcm86's fork: a slow turn round
            cur = a.value("root.yaw", t)                 # {"yaw": 180, "dur": 0.6}: the body turns smoothly;
            dl = ((d.get("yaw", 0.0) - cur + 180) % 360) - 180   # + "steps": 4 = on small steps, head first;
            if abs(abs(dl) - 180) < 1 and d.get("side") == "r":  # "side": "r" turns a half circle rightwards
                dl = -180.0
            D_ = float(d.get("dur", 0.6))
            sg = 1 if dl > 0 else -1
            a.move(t, min(0.14, D_ / 2), {"head.turn": -sg * 30}, ease="smooth")     # the head leads
            a.move(t + 0.6 * D_, 0.4 * D_, {"head.turn": 0}, ease="smooth")
            n_ = int(d.get("steps") or 0)
            if n_ <= 0:
                a.move(t, D_, {"root.yaw": cur + dl}, ease="smooth")
            else:
                q_ = D_ / n_
                for k_ in range(n_):                     # each step: one leg lifts and swings, the body turns a bit
                    lg_ = "lleg" if (k_ % 2 == 0) == (dl > 0) else "rleg"
                    ts_ = t + k_ * q_
                    a.move(ts_, q_, {"root.yaw": cur + dl * (k_ + 1) / n_}, ease="linear")
                    a.move(ts_, 0.45 * q_, {lg_ + ".swing": 14, lg_ + ".raise": 6}, ease="out")
                    a.move(ts_ + 0.45 * q_, 0.5 * q_, {lg_ + ".swing": 0, lg_ + ".raise": 0}, ease="smooth")
            reactions.append((t, a))
        elif verb == "turn":
            W.turn(a, t, d.get("yaw", 0.0), scene=S)
        elif verb == "alive":
            SI.hold(a, t, at(d["until"]) if "until" in d else dur, kind="alive")
        elif verb == "turkey":                       # the person poofs into turkey `id` (its show time = t)
            a.show(t, False)
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 2.5), n=4, area=1.2)
            S.effect(t, "dust", pos=(a.value("root.x", t), a.value("root.y", t), 0.0), n=9, spread=2.2)
            S.effect(t, "sfx", name="ui_pop", gain=0.6)
            S.effect(t, "sfx", name="sparkle", gain=0.4)
            reactions.append((t, a))
        elif verb == "unturkey":                     # the person pops back (turkey `id` hides at t)
            a.visible = [(0.0, False), (t, True)]
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 2.5), n=5, area=1.5)
            S.effect(t, "sfx", name="sparkle", gain=0.6)
            reactions.append((t, a))
        elif verb in ("become", "unbecome"):         # turns into another character (core/become.py) and back:
            look = cast.get(d["who"], d["who"]) if verb == "unbecome" else BC.look_of(plan.p, d["into"])
            how = d.get("how", "poof")               # a stand-in body in that look takes over at t (_become_twins)
            D_ = max(0.2, float(d.get("dur", BC.CREEP_DUR))) if how == "creep" else 0.0
            px, py = a.value("root.x", t), a.value("root.y", t)
            top = a.bounds(max(0.0, t), final=False)["top"]
            if how == "creep":                       # it climbs from the feet: a twinkle at each step up (and a
                for u_, z_, snd in zip(BC.CREEP_STEPS, (0.7, 0.5 * top, 0.9 * top),   # puff over the part,
                                       (("sparkle", 0.5), ("sparkle", 0.35), ("ui_pop", 0.5))):   # _become_clouds)
                    tu = t + u_ * D_
                    S.effect(tu, "sparkle", pos=(a.value("root.x", tu), a.value("root.y", tu), z_), n=4, area=1.3)
                    S.effect(tu, "sfx", name=snd[0], gain=snd[1])
            else:                                    # poof: the smoke cloud (_become_clouds) hides the switch
                S.effect(t, "sparkle", pos=(px, py, 0.6 * top), n=6, area=1.8)
                S.effect(t, "sfx", name="ui_pop", gain=0.7)
                S.effect(t, "sfx", name="sparkle", gain=0.5)
            becomes.append((t, d["who"], look, how, D_))
            reactions.append((t, a))
        elif verb == "sink":                         # {"to": depth studs (0 = standing on the floor), "dur"}
            sink_to(a, t, d.get("to", _depth_at(a, t) + d.get("by", 0.3)), d.get("dur", 0.35))
            if d.get("slam"):                        # "slam": true = a hard drop: thud, dust ring, floor impact
                px, py = a.value("root.x", t), a.value("root.y", t)
                S.effect(t + 0.05, "sfx", name="thud", gain=0.9)
                S.effect(t + 0.05, "dust", pos=(px, py, 0.0), n=9, spread=2.0)
                S.effect(t + 0.05, "impact", pos=(px, py, 0.05), style="ground", radius=2.0)
                reactions.append((t, a))
            else:
                S.effect(t, "sfx", name="hit_soft_light", gain=0.4)
        elif verb in ("grow", "deflate"):            # {"to": girth 0..2, "dur"}: the belly swells (or goes down)
            g1 = float(d.get("to", 0.0 if verb == "deflate" else 1.0))    # without sinking. 1 = a full belly,
            gdur = d.get("dur", 0.35)                                   # 1-2 = swollen round like a beach ball
            g0 = girth_at(a, t)
            girth_to(a, t, g1, gdur, cap=GIRTH_MAX)
            if d.get("sound", True) and abs(g1 - g0) > 0.05:
                S.effect(t, "sfx", name="rise" if g1 > g0 else "whoosh", gain=0.35, dur=max(0.3, gdur + 0.2))
            if d.get("react", g1 > g0 + 0.25):
                reactions.append((t, a))
        elif verb == "burst":                        # the POP + a let-go-balloon zig-zag flight (see burst())
            burst(S, a, t, d)
            busy.add(d["who"])
            reactions.append((t, a))
        elif verb == "pop":                          # pop out of the floor like a cork: fast rise + hop + dust
            sink_to(a, t, 0.0, d.get("dur", 0.22))
            J.hop(a, t + d.get("dur", 0.22), scene=S)
            px, py = a.value("root.x", t), a.value("root.y", t)
            S.effect(t, "dust", pos=(px, py, 0.0), n=8, spread=1.8)
            S.effect(t, "sfx", name="boing", gain=0.6)
            S.effect(t + 0.1, "sparkle", pos=(px, py, 4.5), n=2, area=1.0)
            reactions.append((t, a))
        elif verb == "hold":                         # {"item": any propinfo.HAND item, "until", "arm": "down"}
            t_end = at(d["until"]) if "until" in d else dur
            item = d.get("item", "phone")
            hold_item(a, item, t, t_end)
            if item not in ("phone", "camera") and d.get("arm") != "down":   # classic Roblox tool hold
                A.pose(a, t, {"rarm.swing": 88, "rarm.raise": -4}, face=d.get("face"))
                if t_end < dur - 0.2:
                    A.pose(a, t_end, {"rarm.swing": 0, "rarm.raise": 0})
        elif verb == "selfie":                       # arm up, flash, click, sinks a notch
            A.pose(a, t - 0.25, {"rarm.swing": 150, "rarm.raise": -12, "head.nod": -12, "larm.swing": 0},
                   face=d.get("face", "smug"))
            hold_item(a, "phone", max(0.0, t - 0.45), t + 0.9)
            S.effect(t, "flash", color="#ffffff", half=1.5, peak=d.get("flash", 0.45), frames=5)
            S.effect(t, "sfx", name="ui_toggle", gain=0.6)
            if d.get("sink", 0.3):
                sink_to(a, t + 0.05, _depth_at(a, t) + d.get("sink", 0.3), 0.3)
                S.effect(t + 0.1, "sfx", name="hit_soft_light", gain=0.3)
            reactions.append((t, a))
        elif verb == "photo":                        # camera to the eye, flash; the target rises a notch
            A.pose(a, t - 0.3, {"rarm.swing": 95, "larm.swing": 95, "rarm.raise": 18, "larm.raise": 18,
                                "head.nod": 5}, face=d.get("face", "happy"))
            hold_item(a, d.get("item", "camera"), max(0.0, t - 0.5), t + 1.0)
            S.effect(t, "flash", color="#ffffff", half=2.0, peak=d.get("flash", 0.6), frames=6)
            S.effect(t, "sfx", name="ui_toggle", gain=0.7)
            if d.get("target") in actors:
                tg = actors[d["target"]]
                sink_to(tg, t + 0.08, max(0.0, _depth_at(tg, t) - d.get("lift", 0.4)), 0.35)
                S.effect(t + 0.1, "sparkle", pos=(tg.value("root.x", t), tg.value("root.y", t), 4.5), n=1)
                S.effect(t + 0.1, "sfx", name="rise", gain=0.4)
            reactions.append((t, a))
        elif verb == "loop":                         # repeated arm motion: scrub / stir / sharpen
            A.loop(a, t, at(d["until"]) if "until" in d else dur, kind=d.get("kind", "scrub"))
        elif verb == "knock":                        # {"item": "wooden_spoon" | None, "until", "n"}
            t_end = at(d["until"]) if "until" in d else min(dur, t + 0.25 * d.get("n", 3) + 0.15)
            if d.get("item", "wooden_spoon"):
                hold_item(a, d.get("item", "wooden_spoon"), t, t_end)
            A.loop(a, t, t_end, kind="knock")
            if d.get("face"):
                a.face(t, d["face"])
            tk_, i_ = t + 3 * A.F, 0                 # a wood knock on every forward tap (6 fr period)
            while tk_ < t_end - 0.05:
                S.effect(tk_, "sfx", name="wood_knock_%d" % (i_ % 5), gain=d.get("gain", 0.55))
                tk_ += 6 * A.F
                i_ += 1
            reactions.append((t, a))
        elif verb == "sit":                          # {"on": "chair2" | "bench1" | "bed" | "swing1" | "floor", "h"}
            on = d.get("on", "floor")
            if on == "floor":
                st_ = dict(h=0.0)
            elif isinstance(on, list):               # explicit seat [x, y, yaw, h]
                st_ = dict(x=on[0], y=on[1], yaw=on[2] if len(on) > 2 else 0.0, h=on[3] if len(on) > 3 else 1.5)
            else:                                    # "couch" / "couch_l|_m|_r": the beat's own prop, else SEATS
                st_ = CH.prop_seat(S.props + _lib_props(b), on) or propinfo.seat(b.get("set", "baseplate"), on, S.props)
            st_["box"] = False
            # "already": true = seated before the beat starts (a table scene cut into 30 beats
            # would otherwise sit down again on every cut); the sit-down plays out before frame 1
            done = SI.sit(a, -1.5 if d.get("already") else t, seat=st_, scene=S, face=d.get("face"))
            if isinstance(on, str) and on.startswith("swing"):
                done = U.hold_ropes(a, done)
            SI.sit_idle(a, done, at(d["until"]) if "until" in d else dur)
            reactions.append((t, a))
        elif verb == "skate":                        # {"path": [[x, y], ...], "until", "style": "pro" | "wobbly"} (samjennings975-oss's fork)
            skate(S, a, t, at(d["until"]) if "until" in d else dur + 0.1, d["path"], d.get("style", "pro"), d.get("ease_in", False),
                  d.get("ease_out", False), d.get("trail", True))
            walkers.append((t, a))
        elif verb == "laugh":                        # {"until", "big": 1.0}: shaking with laughter (samjennings975-oss's fork)
            laugh(S, a, t, at(d["until"]) if "until" in d else dur, d.get("big", 1.0))
        elif verb == "stand":
            SI.stand_up(a, t, face=d.get("face"))
        elif verb == "kneel":                        # {"until", "depth": 1.0, "already"}: down on one knee (ypv6wbr4mt-a11y)
            kneel(a, t - (1.0 if d.get("already") else 0.0), at(d["until"]) if "until" in d else None, d.get("depth", 1.0))
        elif verb in ("lie", "sleep"):              # {"x", "y", "z" (bed top 2.5), "yaw"} or {"on": "bed"}
            if d.get("on") == "bed":
                lx, ly, lz, lyaw = -8.6, -3.6, 2.6, 0.0
            else:
                lx, ly = d.get("x", a.value("root.x", t)), d.get("y", a.value("root.y", t))
                lz, lyaw = d.get("z", 0.0), d.get("yaw", 0.0)
            # "already": true = lying there before frame 1, like sit's "already" (a cue at 0 can't land
            # before frame 1, so "dur": 0.01 alone still showed them standing on the first frame)
            done = U.lie(a, -0.5 if d.get("already") else t, lx, ly, lz, lyaw,
                         face="sleep" if verb == "sleep" else d.get("face"),
                         dur=d.get("dur", 0.45))          # "dur": 0.01 = already lying there when the beat starts
            if verb == "sleep":
                U.sleep_layer(a, done, dur)
        elif verb == "eat":                          # pair with "hold" of a cookie / pizza_slice
            if d.get("item"):
                hold_item(a, d["item"], t, at(d["until"]) if "until" in d else dur)
            U.eat(a, t, at(d["until"]) if "until" in d else dur)
            reactions.append((t, a))
        elif verb == "rock_race":                    # {"to": [x, y], "dur": 2.0}: sits in a rocking chair that
            x0, y0 = a.value("root.x", t), a.value("root.y", t)  # rocks itself along to [x, y] (the maze, 2026-11-20)
            x1, y1 = d["to"]
            yaw = math.degrees(math.atan2(-(x1 - x0), (y1 - y0)))
            ride = d.get("dur", 2.0)
            done = SI.sit(a, t, seat=dict(x=x0, y=y0, yaw=yaw, h=1.6, box=False), scene=S, face=d.get("face"))
            cx, cy = a.value("root.x", done), a.value("root.y", done)
            a.move(done, ride, {"root.x": cx + (x1 - x0), "root.y": cy + (y1 - y0)}, ease="linear")
            n = max(2, int(ride / 0.2))
            for k in range(n):                       # rock back and forth while rolling
                a.move(done + k * ride / n, ride / n, {"torso.pitch": 10 if k % 2 else -8, "head.nod": 6 if k % 2 else -4},
                       ease="out")
            fy = math.radians(yaw)
            ox, oy = math.sin(fy) * 0.0, -math.cos(fy) * 0.0
            keys = [(0.0, x0, y0, yaw, 0.0, 0.0), (done, x0, y0, yaw, 0.0, 0.0)]
            for k in range(n + 1):
                tk = done + k * ride / n
                u = k / n
                keys.append((tk, x0 + (x1 - x0) * u + ox, y0 + (y1 - y0) * u + oy, yaw, 0.0, (9 if k % 2 else -9)))
            S.props.append(dict(kind="lib", prop="rocking_chair", name="rocking chair", said=True, pos=(x0, y0, 0.0),
                                yaw=yaw, scale=1.0, size=propinfo.size("rocking_chair"), path=keys))
            walkers.append((t, a))
        elif verb == "ride":                         # {"to": [x, y], "until": "w9"}: pedal a bike there
            U.ride(S, a, t, at(d["until"]) if "until" in d else dur, d["to"][0], d["to"][1])
            walkers.append((t, a))
        elif verb == "drive":                        # {"riders": ["mia"], "to": [x, y], "until": "w9", "name": "car"}
            to = d.get("to")                         # no "to": parked, with everyone seated in it
            riders = d.get("riders", [])
            U.drive(S, a, [actors[r] for r in riders], t, at(d["until"]) if "until" in d else dur,
                    to[0] if to else None, to[1] if to else None, name=d.get("name", "car"), yaw=d.get("yaw"))
            busy.update(riders)
            walkers.append((t, a))
        elif verb == "give":                         # {"to": "mia", "item": "cookie"}
            U.give(a, actors[d["to"]], t, d.get("item", "cookie"),
                   hold_to=at(d["until"]) if "until" in d else dur, cheat=d.get("cheat", 0.0))
            busy.add(d["to"])
            reactions.append((t, a))
        elif verb == "bug":                          # {"to": 1 spots | 2 antennae | 3 wings, "dur"}
            st_ = float(d.get("to", 1))
            bug_to(a, t, st_, d.get("dur", 0.9 if st_ <= 1 else 0.3))
            px, py = a.value("root.x", t), a.value("root.y", t)
            if st_ <= 1:
                S.effect(t, "sfx", name=d.get("sfx", "hit_soft_light"), gain=0.5)
            else:
                S.effect(t, "sfx", name="boing" if st_ < 3 else "whoosh", gain=0.6)
                S.effect(t, "sparkle", pos=(px, py, 5.2 if st_ < 3 else 3.5), n=2, area=0.8)
            reactions.append((t, a))
        elif verb == "stone":                        # gray stone creeps up from the feet
            st_ = max(0.0, min(1.0, float(d.get("to", 1.0))))   # {"to": 0..1 (0.3 = feet/legs, 1 = a statue), "dur"}
            stone_to(a, t, st_, d.get("dur", 1.2))
            if d.get("ice"):                         # "ice": true = pale blue ice, glassy, instead of stone
                a.stone_ice = True                   # (Adria418's fork), with frost bursting out and a freezing
                px_, py_ = a.value("root.x", t), a.value("root.y", t)       # sound (pearbearr's fork)
                S.effect(t + d.get("dur", 1.2) * 0.8, "frost", pos=(px_, py_, a.value("root.z", t)), h=5.0)
                if d.get("sound", True):
                    S.effect(t, "sfx", name="ice_freeze", gain=0.85)
            if st_ <= 0.0:                           # back to normal: a little burst of stone dust
                px, py = a.value("root.x", t), a.value("root.y", t)
                S.effect(t, "dust", pos=(px, py, 1.0), n=8, spread=1.8, size=0.45, dur=0.45)
            else:
                S.effect(t, "sfx", name=d.get("sfx", "crack"), gain=0.35)
            if d.get("freeze", st_ >= 0.99):         # a full statue stops breathing AND drifting
                SI.hold(a, t + d.get("dur", 1.2), dur, kind="dead")
                freeze_from(a, t + d.get("dur", 1.2))
            elif st_ < 0.99:
                unfreeze_at(a, t)
        elif verb == "fade":                         # {"to": 0.75, "dur": 0.8}: turns see-through (1 = gone)
            fade_to(a, t, float(d.get("to", 0.75)), d.get("dur", 0.8))
            S.effect(t, "sfx", name=d.get("sfx", "whoosh"), gain=0.35)
        elif verb == "unfade":                       # {"dur": 0.4}: solid again, with a sparkle
            fade_to(a, t, 0.0, d.get("dur", 0.4))
            px, py = a.value("root.x", t), a.value("root.y", t)
            S.effect(t + d.get("dur", 0.4), "sparkle", pos=(px, py, 3.0), n=4, area=1.4)
        elif verb == "grey":                         # {"to": 1, "dur": 0.8}: the colour drains out of them
            grey_to(a, t, float(d.get("to", 1.0)), d.get("dur", 0.8))
            S.effect(t, "sfx", name=d.get("sfx", "whoosh"), gain=0.3)
        elif verb == "color":                        # {"to": 0, "dur": 0.5}: colour floods back, with a sparkle
            grey_to(a, t, float(d.get("to", 0.0)), d.get("dur", 0.5))
            px, py = a.value("root.x", t), a.value("root.y", t)
            S.effect(t + 0.1, "sparkle", pos=(px, py, 3.0), n=6, area=1.6)
            S.effect(t, "sfx", name=d.get("sfx", "sparkle"), gain=0.5)
        elif verb == "flame":                        # {"to": size, "dur"}: the head flame grows / shrinks (negro0935)
            v = float(d.get("to", 1.0))
            before = flame_at(a, t)
            flame_to(a, t, v, d.get("dur", 0.25 if v > before * 2 + 1 else 0.6))
            px, py = a.value("root.x", t), a.value("root.y", t)
            if v <= 0.01:                            # out: a puff of smoke where it was
                S.effect(t + d.get("dur", 0.6), "dust", pos=(px, py, 5.6), n=5, size=0.4, spread=0.6, dur=0.9)
                S.effect(t, "sfx", name=d.get("sfx", "hit_soft_light"), gain=0.5)
            elif v > before * 2 + 1:                 # a big flare: whoosh and sparks
                S.effect(t, "sfx", name=d.get("sfx", "whoosh"), gain=0.8)
                S.effect(t, "sparkle", pos=(px, py, 6.5), n=4, area=1.5)
            reactions.append((t, a))
        elif verb == "flicker":                      # {"low": 0.25, "dur": 0.6}: the flame dips and comes back
            base = flame_at(a, t)
            dur_ = d.get("dur", 0.6)
            low = base * d.get("low", 0.25)
            flame_to(a, t, low, dur_ * 0.3)
            flame_to(a, t + dur_ * 0.45, base * 0.7, dur_ * 0.15)
            flame_to(a, t + dur_ * 0.6, low * 1.2, dur_ * 0.15)
            flame_to(a, t + dur_ * 0.75, base, dur_ * 0.25)
        elif verb in ("hat_off", "hat_on"):          # hides / shows hats and caps (a head flame sits on the hair)
            if not hasattr(a, "hat_keys"):
                a.hat_keys = [(0.0, 1)]
            a.hat_keys.append((t, 0 if verb == "hat_off" else 1))
            reactions.append((t, a))
        elif verb == "crack":                        # a stuck face cracks free (sparkle + crack)
            px, py = a.value("root.x", t), a.value("root.y", t)
            S.effect(t, "sparkle", pos=(px, py, 5.0), n=4, area=1.0, size=0.7)
            S.effect(t, "impact", pos=(px, py, 5.0), n=7, radius=1.3, frames=2)
            ice = getattr(a, "stone_ice", False)     # ice thaws: chunks burst off and melt (pearbearr's fork)
            S.effect(t, "sfx", name="ice_shatter" if ice else "crack", gain=d.get("gain", 0.9 if ice else 0.8))
            unfreeze_at(a, t)
            if getattr(a, "stone_keys", None):
                stone_to(a, t, 0.0, 0.12)
                if ice:
                    S.effect(t, "shatter", pos=(px, py, a.value("root.z", t)), h=5.0)
                else:
                    S.effect(t, "dust", pos=(px, py, 1.0), n=8, spread=1.8, size=0.45, dur=0.45)
            if d.get("face"):
                a.face(t + 0.04, d["face"])
            reactions.append((t, a))
        elif verb == "cure":                         # drawn cootie shot: spots/antennae/wings gone, lands
            bug_to(a, t, 0.0, 0.15)
            if getattr(a, "fly_keys", None):
                fly_to(a, t, 0.0, 0.45)
            px, py = a.value("root.x", t), a.value("root.y", t)
            S.effect(t, "sparkle", pos=(px, py, 3.0), n=6, area=1.6)
            S.effect(t, "sfx", name="sparkle", gain=0.7)
            reactions.append((t, a))
        elif verb == "hug":                          # {"to": "mom", "until"}: both turn in and wrap their arms
            tg = actors[d["to"]]
            busy.add(d["to"])
            t_end = at(d["until"]) if "until" in d else min(dur, t + 1.6)
            hug = {"arms.swing": (88, 88), "arms.raise": (-30, -30), "arms.twist": (0, 0), "head.tilt": 8}
            _contact(S, a, tg, t - 0.4, t_end + 0.4)
            for p_, q_ in ((a, tg), (tg, a)):
                W.face(p_, t - 0.2, q_.value("root.x", t), q_.value("root.y", t) + CHEAT, scene=S)
                A.pose(p_, t, hug, face=d.get("face", "happy"))
                if t_end < dur - 0.2:
                    A.pose(p_, t_end, "neutral")
            S.effect(t + 0.1, "sfx", name="hit_soft_light", gain=0.35)
            reactions.append((t, a))
        elif verb == "snore":                        # {"times": 2, "every": 1.1, "gain", "z" (head height), "dx" | "pos"}
            px, py = a.value("root.x", t), a.value("root.y", t)   # cartoon snore: the sound + Zzz out of the head
            for k_ in range(int(d.get("times", 1))):
                tk = t + k_ * d.get("every", 1.1)
                if tk >= dur - 0.2:
                    break
                S.effect(tk, "sfx", name="snore", gain=d.get("gain", 0.8))
                S.effect(tk + 0.15, "zzz", pos=tuple(d["pos"]) if "pos" in d else (px + d.get("dx", 0.6), py, d.get("z", 5.4)),
                         n=d.get("n", 3), size=d.get("size", 1.0))
            reactions.append((t, a))
        elif verb == "pour":                         # {"on": "milo", "item": "soda"}: tips a drink over someone's head
            item = d.get("item", "soda")
            t_end = at(d["until"]) if "until" in d else min(dur, t + 1.3)
            hold_item(a, item, max(0.0, t - 0.4), t_end)
            if d.get("on") in actors:
                tg = actors[d["on"]]
                busy.add(d["on"])
                tx, ty = tg.value("root.x", t), tg.value("root.y", t)
                _contact(S, a, tg, t - 0.5, t_end + 0.3)
                W.face(a, t - 0.4, tx, ty + CHEAT, scene=S)
                A.pose(a, t - 0.3, {"rarm.swing": 125, "rarm.raise": -15, "head.nod": 10}, face=d.get("face", "worried"))
                A.pose(a, t + 0.15, {"rarm.swing": 125, "rarm.raise": -15, "rarm.twist": 85})   # tip it over
                hz = 5.0 - _depth_at(tg, t)          # the top of their head (minus however deep they've sunk)
                for j in range(3):                   # fizzy drips onto the head
                    S.effect(t + 0.2 + 0.12 * j, "dust", pos=(tx, ty, hz + 1.2 - 0.5 * j), n=4, spread=0.6,
                             size=0.25, dur=0.3)
                S.effect(t + 0.2, "sfx", name="hit_soft_light", gain=0.5)
            if t_end < dur - 0.2:
                A.pose(a, t_end, "neutral")
            reactions.append((t, a))
        elif verb == "pull":                         # {"on": "milo", "until"}: grabs someone's arms and tugs, leaning back
            t_end = at(d["until"]) if "until" in d else min(dur, t + 1.6)
            if d.get("on") in actors:
                tg = actors[d["on"]]
                busy.add(d["on"])
                _contact(S, a, tg, t - 0.4, t_end + 0.4)
                W.face(a, t - 0.25, tg.value("root.x", t), tg.value("root.y", t) + CHEAT, scene=S)
            grab = {"arms.swing": (85, 85), "arms.raise": (-12, -12)}
            A.pose(a, t, grab, face=d.get("face", "pain"))
            k_, tk = 0, t + 0.15
            while tk < t_end - 0.1:                  # tug ... tug ... tug
                a.move(tk, 0.22, {"torso.pitch": -16 if k_ % 2 == 0 else -4}, ease="out")
                tk += 0.3
                k_ += 1
            a.move(t_end, 0.3, {"torso.pitch": 0}, ease="out")
            if t_end < dur - 0.2:
                A.pose(a, t_end, "neutral")
            reactions.append((t, a))
        elif verb == "high_five":                    # {"to": "red"}: hands meet overhead with a slap
            tg = actors[d["to"]]
            busy.add(d["to"])
            _contact(S, a, tg, t - 0.4, t + 0.6)
            for p_, q_, arm in ((a, tg, "rarm"), (tg, a, "larm")):
                W.face(p_, t - 0.25, q_.value("root.x", t), q_.value("root.y", t) + CHEAT, scene=S)
                A.pose(p_, t - 0.2, {arm + ".swing": 150, arm + ".raise": -18}, face=d.get("face", "happy"))
                A.pose(p_, t + 0.45, "neutral")
            mx = (a.value("root.x", t) + tg.value("root.x", t)) / 2
            my = (a.value("root.y", t) + tg.value("root.y", t)) / 2
            S.effect(t, "sfx", name="punch_light", gain=0.8)
            up = [h for (t0, h, _d) in sorted(getattr(a, "fly_keys", [])) if t0 <= t]   # slap between floaters
            S.effect(t, "sparkle", pos=(mx, my, 6.0 + (up[-1] if up else 0.0)), n=2, area=0.6)
            reactions.append((t, a))
        elif verb == "draw":                         # {"on": "lily" (optional), "until"}: marker circles
            t_end = at(d["until"]) if "until" in d else min(dur, t + 1.2)
            hold_item(a, d.get("item", "marker"), t, t_end)
            if d.get("on") in actors:
                tg = actors[d["on"]]
                W.face(a, t - 0.2, tg.value("root.x", t), tg.value("root.y", t) + CHEAT, scene=S)
                _contact(S, a, tg, t - 0.2, t_end + 0.3)
                busy.add(d["on"])
            A.loop(a, t, t_end, kind="draw")
            if t_end < dur - 0.2:
                A.pose(a, t_end, "neutral")
            S.effect(t + 0.1, "sfx", name="ui_pop", gain=0.3)
        elif verb == "scoop":                        # {"who": "dad", "target": "lily"}: lifts them into his arms
            tg = actors[d["target"]]
            busy.add(d["target"])
            A.lift(a, t, "hold_forward")
            _contact(S, a, tg, t - 0.2, dur)
            yaw = math.radians(a.value("root.yaw", t))
            fx, fy = -math.sin(yaw), math.cos(yaw)
            U.lie(tg, t + 0.1, a.value("root.x", t) + fx * 1.5, a.value("root.y", t) + fy * 1.5, 3.0,
                  a.value("root.yaw", t) + 90.0, face=d.get("face"))
            S.effect(t, "sfx", name="whoosh", gain=0.4)
            reactions.append((t, a))
        elif verb == "fly":                          # {"h": 5 (studs), "dur", "ease": "in" = accelerating (a fall)}
            fly_to(a, t, d.get("h", 5.0), d.get("dur", 0.6), d.get("ease", "out"))
            if d.get("sound", True):
                S.effect(t, "sfx", name="whoosh", gain=0.5)
        elif verb == "land":
            fly_to(a, t, 0.0, d.get("dur", 0.45), d.get("ease", "out"))
        elif verb in ("grab_ankle", "let_go"):       # applied after the loop (see add_chains())
            continue
        elif verb == "scoot":                        # seated slide along a couch (see chain.scoot)
            to = d["to"]
            st_ = CH.prop_seat(S.props + _lib_props(b), to) if isinstance(to, str) else dict(x=to[0], y=to[1])
            if st_ is None:
                st_ = propinfo.seat(b.get("set", "baseplate"), to, S.props)
            CH.scoot(S, a, t, st_["x"], st_["y"], d.get("dur"), d.get("face"))
        elif verb == "erase":                        # {"part": "Left Arm"}: the end of that limb is rubbed out
            a.erased = getattr(a, "erased", []) + [[d.get("part", "Left Arm"), round(t, 3)]]   # (samjennings975-oss's fork)
            S.effect(t, "sfx", name="ui_scratch", gain=0.8)
            reactions.append((t, a))
        elif verb == "hide":
            a.show(t, False)
        elif verb == "swap":                         # {"with": "mia"}: a body swap: a flash and sparkles on both
            other = actors[d["with"]]                # (mo10salih-ops's fork); swap "avatars" in the next beat
            for p in (a, other):
                S.effect(t, "sparkle", pos=(p.value("root.x", t), p.value("root.y", t), 2.5), n=8, area=1.8)
            S.effect(t, "flash", color="#f5e1ff", half=1.5, peak=0.35, frames=5)
            S.effect(t, "sfx", name="ui_pop", gain=0.6)
            S.effect(t, "sfx", name="sparkle", gain=0.5)
            busy.add(other.name)
            reactions.append((t, a))
            reactions.append((t, other))
        elif verb == "freeze":                       # time stops for them (no breath, no drift, no settle; not stone):
            freeze_from(a, t)                        # {"until": "w9"} thaws; "sound": false (ypv6wbr4mt-a11y's fork)
            if d.get("sound", True):
                S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 4.0), n=3, area=1.2)
                S.effect(t, "sfx", name="ding", gain=0.4)
            if "until" in d:
                unfreeze_at(a, at(d["until"]))
            reactions.append((t, a))
        elif verb == "unfreeze":                     # time runs again for them
            unfreeze_at(a, t)
        elif verb == "tremble":                      # {"until": "w9", "amp": 1.0, "face": "scared"}: shaking with fear
            t_end = at(d["until"]) if "until" in d else dur     # (pearbearr's fork; ~7 Hz: 11 Hz strobes at 24 fps)
            k_amp = float(d.get("amp", 1.0))
            if d.get("face"):
                a.face(t, d["face"])

            def _tremble(actor, tt, s=t, e=t_end, k=k_amp):
                if tt < s or tt > e:
                    return {}
                env = min(1.0, (tt - s) / 0.12, (e - tt) / 0.12)
                q = (math.sin(2 * math.pi * 7.3 * (tt - s)) + 0.45 * math.sin(2 * math.pi * 4.1 * (tt - s) + 1.3)) \
                    * k * max(0.0, env)
                return {"root.x": 0.05 * q, "lleg.swing": 4 * q, "rleg.swing": -4 * q, "torso.pitch": 1.4 * q,
                        "head.nod": 1.8 * q, "larm.raise": 2.5 * q, "rarm.raise": -2.5 * q}
            a.layer(_tremble)
            reactions.append((t, a))
        elif verb == "sidestep":                     # {"to": [x, y]} or {"x": 1.5}: one step there without turning
            if "to" in d:                            # (Mauuuu111's fork)
                tx, ty = float(d["to"][0]), float(d["to"][1])
            else:
                tx, ty = float(d["x"]), a.value("root.y", t)
            sidestep(a, t, tx, ty, float(d.get("dur", 0.6)))
            walkers.append((t, a))
        elif verb == "vanish":                       # gone forever: poof of sparkles and the person disappears
            a.show(t, False)
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 2.5), n=6, area=1.6)
            S.effect(t, "sfx", name="ui_pop", gain=0.5)
        # reappear / upturned / boom: from davidhagan3211-stack's fork
        elif verb == "reappear":                     # back after "hide", quietly: a few sparkles, no flash or hop
            a.show(t, True)                          # (appear is the big entrance)
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 2.5), n=5, area=1.5)
        elif verb == "upturned":                     # {"x", "y", "z", "yaw"}: flung onto something, on the back
            U.lie(a, t, d.get("x", a.value("root.x", t)), d.get("y", a.value("root.y", t)), d.get("z", 0.0),
                  d.get("yaw", 180.0), face=d.get("face", "dizzy"))   # ... legs kicking up in the air
            a.move(t + 0.45, 0.2, {"lleg.swing": 105.0, "rleg.swing": 75.0, "lleg.raise": 18.0, "rleg.raise": 18.0},
                   ease="smooth")
            busy.add(a.name)
        elif verb == "boom":                         # {"x", "y", "radius"}: a shockwave ring + dust on the ground
            px, py = d.get("x", a.value("root.x", t)), d.get("y", a.value("root.y", t))
            S.effect(t, "impact", pos=(px, py, 0.05), style="ground", radius=d.get("radius", 6.0))
            S.effect(t, "dust", pos=(px, py, 0.0), n=18, spread=6.0)
            if d.get("sound", True):
                S.effect(t, "sfx", name=d.get("sfx", "thud"), gain=d.get("gain", 0.8))
        elif verb == "appear":                       # teleports in: hidden until t, flash, sparkles, landing hop
            if len(a.visible) == 1 and a.visible[0] == (0.0, True) and t > 0.01:
                a.show(0.0, False)
            a.show(t, True)
            px, py = a.value("root.x", t), a.value("root.y", t)
            pz = getattr(a, "fly_start", 0.0)
            if not pz and d.get("hop", True):
                hop_in(a, t, t + 0.22, d.get("height", 1.8))
            S.effect(t, "flash", color="#bfe9ff", half=1.5, peak=d.get("flash", 0.3), frames=5)
            S.effect(t, "sparkle", pos=(px, py, 3.0 + pz), n=7, area=1.9, size=1.0)
            S.effect(t, "dust", pos=(px, py, pz), n=9, spread=2.4)
            S.effect(t, "sfx", name="ui_pop", gain=0.7)
            S.effect(t, "sfx", name="sparkle", gain=0.5)
            reactions.append((t, a))
        elif verb == "sneeze":                       # wind-up, snap, puff; "blow" / "launch" (see sneeze())
            sneeze(S, a, t, d, at, dur)
            reactions.append((t, a))
        elif verb == "fling":                        # thrown along an arc, lands sitting (see fling())
            d2 = dict(d)
            for k_ in ("dur",):
                if isinstance(d2.get(k_), str):
                    d2[k_] = at(d2[k_]) - t
            tl_ = fling(S, a, t, d2, dur)
            falls.append((min(tl_, dur - 0.05), a))
        elif verb == "whisper":                      # {"to": "rosa", "until": "w8"}: gossip behind a cupped hand
            whisper(S, a, t, at(d["until"]) if "until" in d else dur, d, actors)
            if d.get("to") in actors:
                busy.add(d["to"])
        elif verb == "pinch":                        # own nose, or {"on": "mom"}
            pinch(S, a, t, at(d["until"]) if "until" in d else dur, d, actors)
            if d.get("on") in actors:
                busy.add(d["on"])
            reactions.append((t, a))
        elif verb == "beg":                          # hands clasped up in front, pleading
            A.pose(a, t, "beg", face=d.get("face", "teary"))
            reactions.append((t, a))
        elif verb == "wear":                         # {"item": "fancy_hat", "until"}: a hat on the head
            wear_item(a, d.get("item", "fancy_hat"), t, at(d["until"]) if "until" in d else dur)
        elif verb == "bald":                         # {"until"}: every head accessory (hair, hats, glasses) hidden
            if not hasattr(a, "bare_head"):          # from "at" (IpYosh's fork); a "wear" hat still shows
                a.bare_head = []
            a.bare_head.append([round(t, 3), round(at(d["until"]) if "until" in d else dur, 3)])
        elif verb == "size":                         # {"to": 3.0 (x normal size), "dur" 0.5}: grow giant / shrink
            if not getattr(a, "size_keys", None):    # back ("to": 1), about the feet (noahchowdhury963-hue's fork)
                a.size_keys = [(0.0, 1.0, 0.0)]
            a.size_keys.append((t, float(d.get("to", 2.0)), d.get("dur", 0.5)))
            if d.get("sfx", True):
                S.effect(t, "sfx", name="ui_maximize", gain=0.6)
        elif verb == "fire":                         # fire kit {"state": orange | blue (a flame in the right hand) |
            st = d.get("state", "orange")            # body | body_blue (the whole body on fire) | off, "k" size 1,
            if not getattr(a, "fire_keys", None):    # "dur"} (noahchowdhury963-hue's fork)
                a.fire_keys = [(-5.0, "off", 0.0, 0.0)]
            prev = sorted(a.fire_keys, key=lambda q: q[0])[-1][1]
            hand = st in ("orange", "blue")          # a hand flame defaults to k 0.7 (bigger covers the face)
            a.fire_keys.append((t, st, float(d.get("k", 0.7 if hand else 1.0)), d.get("dur", 0.0 if st != prev else 0.6)))
            if hand and prev not in ("orange", "blue") and d.get("pose", True):
                pz = d.get("pose")                   # the flame sits in the right hand: hold it up, out to the side
                A.pose(a, t, pz if isinstance(pz, (str, dict)) else
                       {"rarm.swing": 80, "rarm.raise": 28, "rarm.twist": 15, "head.nod": 8})
                busy.add(d["who"])
            if d.get("sfx", True) and st != "off" and st != prev:
                S.effect(t, "sfx", name="whoosh" if st.startswith("body") else "ui_pop", gain=0.5)
        elif verb == "orb":                          # promise light {"state": glow | black | off | burst, "k", "dur",
            st = d.get("state", "glow")              # "n"}: a glowing ball over the head; black = a dark churning
            if not getattr(a, "orb_keys", None):     # one; burst = a shower of gold stars and it's gone
                a.orb_keys = [(-5.0, "off", 0.0, 0.0)]   # (noahchowdhury963-hue's fork)
            pos = (a.value("root.x", t), a.value("root.y", t), a.value("root.z", t) + 6.5 * a.size_at(t))
            if st == "burst":
                a.orb_keys.append((t, "off", 0.0, 0.0))
                S.effect(t, "burst", pos=pos, n=d.get("n", 46), radius=d.get("radius", 4.0),
                         dur=d.get("burst_dur", 1.1), size=d.get("size", 0.42))
                S.effect(t, "sfx", name="sparkle", gain=d.get("gain", 0.7))
                S.effect(t, "sfx", name="ui_maximize", gain=0.4)
            else:
                prev = sorted(a.orb_keys, key=lambda q: q[0])[-1][1]
                a.orb_keys.append((t, st, float(d.get("k", 1.0)), d.get("dur", 0.0 if st != prev else 0.5)))
                if d.get("sfx", True) and st == "glow" and prev != "glow":
                    S.effect(t, "sfx", name="sparkle", gain=0.55)
                    S.effect(t, "sfx", name="ui_pop", gain=0.5)
                    S.effect(t, "sparkle", pos=pos, n=3, area=0.8, size=0.6)
                elif d.get("sfx", True) and st == "black" and prev != "black":
                    S.effect(t, "sfx", name="sad", gain=0.6)
                    S.effect(t, "sfx", name="ui_glitch", gain=0.35)
        elif verb == "hair":                         # hair kit {"add": 1 | "to": n, "dur"}: single cartoon hairs
            hair_init(a, d)                          # boing up on top of the head (davidhagan3211-stack's fork)
            n = float(d["to"]) if "to" in d else hair_at(a, "hairs", t) + float(d.get("add", 1))
            hair_to(a, "hairs", t, max(0.0, min(12.0, n)), d.get("dur", 0.18))
            hx, hy, hz = _head_top(a, t)
            if d.get("sound", True):
                S.effect(t, "sfx", name="boing", gain=d.get("gain", 0.7))
            S.effect(t + 0.1, "sparkle", pos=(hx, hy, hz + 1.3), n=2, area=0.5, size=0.6)
        elif verb == "shave":                        # {"target": "jax", "until", "item": "clippers"}: a buzz cut:
            tg = actors[d["target"]]                 # clippers over the target's head, hair clumps fly off and land,
            busy.add(d["target"])                    # the target ends bald (davidhagan3211-stack's fork)
            t_end = at(d["until"]) if "until" in d else min(dur, t + 1.4)
            hold_item(a, d.get("item", "clippers"), t, t_end)
            W.face(a, t - 0.2, tg.value("root.x", t), tg.value("root.y", t) + CHEAT, scene=S)
            _contact(S, a, tg, t - 0.2, t_end + 0.3)
            A.loop(a, t, t_end, kind="shave")
            if t_end < dur - 0.2:
                A.pose(a, t_end, "neutral")
            hair_init(tg)
            hair_to(tg, "hair_bald", t + max(0.2, (t_end - t) * 0.6), 1.0, 0.0)
            hair_to(tg, "hairs", t + 0.1, 0.0, 0.0)
            if d.get("sound", True):
                S.effect(t, "sfx", name="clippers", gain=d.get("gain", 0.55), dur=t_end - t + 0.1)
            tt = t + 0.15
            while tt < t_end - 0.05:                 # clumps of the target's own hair colour
                hx, hy, hz = _head_top(tg, tt)
                S.effect(tt, "hair_burst", pos=(hx, hy, hz - 0.3), color=tg.hair_info["color"],
                         n=d.get("clumps", 7), floor=0.0)
                tt += 0.3
            reactions.append((t_end, tg))
        elif verb == "belly_slide":                  # trip + slide to the back of the line (see belly_slide())
            belly_slide(S, a, t, d, at, dur)
            falls.append((t, a))
        elif verb == "shove":                        # {"target": "grandma"}: two-handed shove
            shove(S, a, t, d, actors)
            busy.add(d["target"])
            reactions.append((t, a))
        elif verb == "punch":                        # Fight kit: {"target", "kind": jab|uppercut, "result"} (strike())
            strike(S, a, t, d, actors, d.get("kind", "jab"))
            if d.get("target") in actors:
                busy.add(d["target"])
            reactions.append((t, a))
        elif verb == "kick" and d.get("high"):      # Fight kit: a roundhouse kick landing at "at" (strike())
            strike(S, a, t, d, actors, "high_kick")
            if d.get("target") in actors:
                busy.add(d["target"])
            reactions.append((t, a))
        elif verb == "guard":                        # Fight kit: {"until", "style": box|brawler}: fists up, bouncing
            FT.guard(a, t, at(d["until"]) if "until" in d else dur, d.get("style", "box"))
        elif verb == "dodge":                        # Fight kit: {"side": left|right|back}: slips a hit landing at "at"
            FT.dodge(a, t, d.get("side", "left"))
            S.effect(t, "sfx", name="whoosh", gain=0.4)
        elif verb == "block":                        # Fight kit: {"until", "from"}: forearms up; the hit lands at "at"
            FT.block(a, t, at(d["until"]) if "until" in d else t + 0.45,
                     _xy_of(d["from"], actors, t) if "from" in d else None)
        elif verb == "stagger":                      # Fight kit: {"from": who | [x, y], "power": 1}: rocked back by a hit
            FT.stagger(a, t, _hit_from(a, d, actors, t), d.get("power", 1.0), face=d.get("face", "pain"))
            reactions.append((t, a))
        elif verb == "knockback":                    # Fight kit: {"from": who | [x, y], "dist": 2.5}: skids back
            _, trail = FT.knockback(a, t, _hit_from(a, d, actors, t), d.get("dist", 2.5))
            S.effect(t + 0.04, "sfx", name="skid", gain=0.5)
            for tt, x, y in trail:
                S.effect(tt, "dust", pos=(x, y, 0.0), n=5, spread=1.2, size=0.4, dur=0.4)
            reactions.append((t, a))
        elif verb == "double_take":                  # Fight kit: {"target": who | [x, y]}: glance, away, whip back at "at"
            FT.double_take(a, t, _xy_of(d["target"], actors, t))
            reactions.append((t, a))
        elif verb == "shush":                        # finger at the lips, a jab + puff per "times" (see shush())
            shush(S, a, t, at(d["until"]) if "until" in d else min(dur, t + 1.2),
                  [at(x) for x in d.get("times", [d.get("at", 0.0)])], d)
            reactions.append((t, a))
        elif verb == "stomp":                        # an angry stomp (see stomp())
            stomp(S, a, t, d, dur)
            reactions.append((t, a))
        elif verb == "clap":                         # clapping for the winner (see clap())
            clap(S, a, t, at(d["until"]) if "until" in d else min(dur, t + 1.2), d)
            reactions.append((t, a))
        elif verb == "kick" and d.get("stand"):      # a standing soccer kick (see kick_ball())
            kick_ball(S, a, t, d)
            reactions.append((t, a))
        elif verb == "kick":                         # kicking in his sleep (lying on the back, see kick())
            kick(S, a, t, at(d["until"]) if "until" in d else min(dur, t + 1.2),
                 at(d["big"]) if "big" in d else None, d.get("amp", 38.0))
            reactions.append((t, a))
        elif verb == "throw":                        # wind up, hurl the held item (its flight is a prop path)
            throw(S, a, t, d)
            reactions.append((t, a))
        elif verb == "tuck":                         # lean over a bed and tuck the quilt in, then stand tall
            reach_down(a, t)
            A.pose(a, t + 0.25, {"larm.swing": 70, "rarm.swing": 70, "torso.pitch": 38}, dur=2 * F)
            straighten(a, at(d["until"]) if "until" in d else min(dur - 0.1, t + 1.0), face=d.get("face", "happy"))
            S.effect(t + 0.2, "sfx", name="hit_soft_light", gain=0.3)
        elif verb == "carried":
            continue                                 # applied after the props exist (see carried())
        elif verb == "show":
            a.visible = [(0.0, False), (t, True)]
        elif verb in ("buff", "thin"):               # body kit: {"to": 1.0, "dur": 0.45}: muscles (1) / skinny (-1)
            v = d.get("to", 1.0 if verb == "buff" else -1.0)
            if d.get("sound", True):
                S.effect(t, "sfx", name="grow" if v > _body_at(a, "buff", t) else "deflate", gain=d.get("gain", 0.7))
            body_to(a, t, "buff", v, d.get("dur", 0.45))
            if v > 0.5 and d.get("dust", True):
                S.effect(t + 0.1, "dust", pos=(a.value("root.x", t), a.value("root.y", t), 0.0), n=8, spread=2.0,
                         size=0.6)
            reactions.append((t, a))
        elif verb == "pants_down":                   # body kit: shorts drop to the ankles, boxers on show
            body_to(a, t, "pants", 1.0, 0.0)
            S.effect(t, "sfx", name="fiiiu_down", gain=0.6)
        elif verb == "pants_up":
            body_to(a, t, "pants", 0.0, 0.0)
        elif verb == "abs":                          # body kit: a six-pack pops onto the torso ({"to": 0} = gone)
            body_to(a, t, "abs", d.get("to", 1.0), 0.0)
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t) + 0.8, 3.0), n=3, area=0.8)
            S.effect(t, "sfx", name="ding", gain=0.35)
        elif verb == "balloons":                     # body kit: {"n": 6} balloons stuffed under the shirt (max 8)
            body_to(a, t, "balloons", float(max(0, min(8, int(d.get("n", 6))))), 0.0)
            if d.get("sound", True):
                S.effect(t, "sfx", name="rise", gain=0.4)
        elif verb == "pop_balloons":                 # body kit: {"to": 0, "every": 0.17}: they burst one by one
            n0 = int(round(_body_at(a, "balloons", t)))
            n1 = int(d.get("to", 0))
            step = d.get("every", 0.17)
            for k in range(max(0, n0 - n1)):
                tk = t + k * step
                body_to(a, tk, "balloons", float(n0 - k - 1), 0.0)
                S.effect(tk, "sfx", name="balloon_pop", gain=1.0)
                S.effect(tk, "sparkle", pos=(a.value("root.x", tk), a.value("root.y", tk) + 0.8, 3.2), n=2,
                         area=1.0)
            reactions.append((t, a))
        elif verb == "rip":                          # body kit: the shirt tears at the shoulders, scraps burst out
            px, py = a.value("root.x", t), a.value("root.y", t)
            S.effect(t, "impact", pos=(px, py, 4.6))
            S.effect(t, "dust", pos=(px, py, 4.4), n=10, spread=2.6, size=0.5)
            S.effect(t, "sfx", name="rip", gain=0.9)
        elif verb == "float_away":                   # body kit: {"to": [dx, dy], "h": 14, "dur": 2.2}: off like a bag
            float_away(a, t, d.get("dur", 2.2), d.get("h", 14.0), *d.get("to", [12.0, -6.0]))
            S.effect(t, "sfx", name="fiiiu", gain=0.9)
            reactions.append((t, a))
        else:
            raise ValueError("unknown verb %r in beat %d" % (verb, i))
    for d in b.get("do", []):
        if d.get("do") == "turkey":                  # turkeys born from a person appear when the person vanishes
            for tk in b.get("turkeys", []):
                if tk["id"] == d.get("id"):
                    tk.setdefault("show", d.get("at", 0.0))
                    tk.setdefault("at", d["who"])
        if d.get("do") == "unturkey":
            for tk in b.get("turkeys", []):
                if tk["id"] == d.get("id"):
                    tk.setdefault("hide", d.get("at", 0.0))
    for name, a in actors.items():
        if name not in busy and name not in (b.get("lying") or {}):   # "lying": stays down (no standing idle)
            SI.hold(a, 0.0, dur, kind="alive")
        else:
            U.alive_layer(a, 0.0, dur)               # busy characters never freeze between actions
        if SMOOTH and name not in (b.get("lying") or {}):
            style_smooth.breathe(a, 0.0, dur)        # smooth profile: breathing + weight shift on everyone
    # held reaction poses relax back to rest after ~1.6 s unless something else moves the arms first
    UPPER = ("pose", "point", "wave", "shock", "selfie", "photo", "hold", "eat", "give", "sit", "lie", "sleep",
             "ride", "loop", "fall", "drop", "fall_back", "sneeze", "whisper", "pinch", "beg", "knock", "shush", "kick", "stomp", "clap", "pour", "pull", "shave")
    evs = [(at(d.get("at", 0.0)), d) for d in b.get("do", []) if d.get("do") in UPPER and "who" in d]
    for t_, d in evs:
        if d["do"] != "pose" or d.get("keep"):
            continue
        nxt = min([u for u, e in evs if e["who"] == d["who"] and u > t_ + 0.01] + [dur])
        tr = t_ + d.get("hold", 1.6)
        if tr < nxt - 0.3 and tr < dur - 0.4:
            A.pose(actors[d["who"]], tr, "neutral")
    # "outfit": {"man": ["scarf:#c0392b", "skates"]} (beat, or plan-wide) = worn all beat (proplib.outfit_parts:
    # scarf, boots, skates); skate blades lift their wearer off the ice (samjennings975-oss's fork)
    S.outfit = {k_: v_ for k_, v_ in {**plan.p.get("outfit", {}), **b.get("outfit", {})}.items() if k_ in actors}
    for k_, v_ in S.outfit.items():
        if "skates" in v_:
            actors[k_].layer(lambda a_, t_: {"root.z": 0.31 * max(0.0, math.cos(math.radians(a_._raw("torso.pitch", t_))))})
    add_turkeys(S, b, at, actors)
    add_in_fist(S, b, at, actors)
    add_followers(S, b, at, actors, cast, i)
    for (na, nb, c0, c1) in b.get("contacts", []):  # intended touching: [["kai", "red", "w8", "w12"]] (holding hands)
        _contact(S, actors[na], actors[nb], at(c0), at(c1) if c1 != "end" else dur)
    for fr in b.get("frames", []):                   # invisible framing box for "prop:<name>" shots (aerials):
        S.props.append(dict(kind="frame", name=fr["name"], pos=tuple(fr["pos"]), size=tuple(fr["size"]), yaw=0))
    for sg in b.get("signs", []):                    # floating sign: {"text": "3 DAYS", "over": "lily" | "pos": [x,y,z],
        show = at(sg.get("show", 0.0))               #   "show": "w0", "hide": "w5", "color": "#facc15", "size": 1.0,
        ride = None                                  #   "yaw": face a camera at that az, "follow": true (see below),
        #   "hearts": 2, "empty": 1 instead of "text" = a heart meter; "shake": ["w3", "w6"] = it trembles}
        if sg.get("screen"):                         # SCREEN sign: drawn on the finished frames (tools/post.py), so no
            vis = [[0.0, show <= 0.0]] + ([[show, True]] if show > 0 else [])      # set piece hides or crops it.
            if "hide" in sg:                         # "screen": true / "top" | "middle" | "bottom" | [u, v] (0..1);
                vis.append([at(sg["hide"]), False])  # with "over": who it rides just above their head on screen
            S.screen_signs.append(dict(text=sg["text"], show=show, vis=vis, color=sg.get("color", "#facc15"),
                                       size=sg.get("size", 1.0), at=sg["screen"], lift=sg.get("lift", 0.0),
                                       over=sg["over"] if sg.get("over") in actors else None))
            S.effect(show, "sfx", name=sg.get("sfx", "ding"), gain=0.5)
            continue
        if sg.get("over") in actors:                 # over the HEAD, where the body really is (layers + pivot: slides)
            o = actors[sg["over"]]
            hx, hy, _ = o.bounds(show)["head"]
            pos = (hx, hy, sg.get("z", 6.4))
            if sg.get("follow"):                     # rides over a moving person (a counter over a slide), so a
                t_end = min(dur, at(sg["hide"]) if "hide" in sg else dur)   # following camera never drives into it
                ride, tt = [], show
                while tt <= t_end + 1e-6:
                    hx, hy, _ = o.bounds(tt)["head"]
                    ride.append((round(tt, 4), round(hx, 3), round(hy, 3), pos[2]))
                    tt += 1.0 / 24
        else:
            pos = tuple((list(sg.get("pos", [0, 0, 6])) + [6.0])[:3])
        vis = [[0.0, show <= 0.0]] + ([[show, True]] if show > 0 else [])
        if "hide" in sg:
            vis.append([at(sg["hide"]), False])
        S.props.append(dict(kind="sign", text=sg.get("text", ""), pos=pos, vis=vis, show=show,
                            color=sg.get("color", "#facc15"), size=sg.get("size", 1.0), name="sign",
                            yaw=sg.get("yaw", 0.0), ride=ride,    # yaw: face that camera az
                            hearts=sg.get("hearts"), empty=sg.get("empty", 0),   # a heart meter (philmmmm-maker)
                            shake=[at(sg["shake"][0]), at(sg["shake"][1])] if sg.get("shake") else None))
        S.effect(show, "sfx", name=sg.get("sfx", "ding"), gain=0.5)
    for pr in b.get("props", []):
        if pr.get("prop"):                           # prop library: {"prop": "cookie_jar", "on": "dining_table", "x"}
            if pr.get("on"):
                px, py, pz = propinfo.place_on(b.get("set", "baseplate"), pr["on"], pr.get("x"), pr.get("y"))
            else:
                px, py, pz = (list(pr["pos"]) + [0.0])[:3]
            nm = pr.get("name", pr["prop"].split(":")[0])
            said = any(w and re.search(r"\b%s" % re.escape(w), b["text"].lower()) for w in nm.lower().split())
            lp = dict(kind="lib", prop=pr["prop"] + (":" + pr["time"] if pr.get("time") else ""),  # "time": "7:40"
                      name=nm, said=said, pos=(px, py, pz),
                      yaw=pr.get("yaw", 0), scale=pr.get("scale", 1.0),
                      size=tuple(v * pr.get("scale", 1.0) for v in propinfo.size(pr["prop"])))
            if pr.get("clear") or pr["prop"].split(":")[0] in propinfo.CLEAR:   # glass / bars: the shot check
                lp["clear"] = True                                            # looks through it
            if pr.get("path"):          # moving prop: [[t, x, y, yaw(, z, pitch, scale)], ...], t = seconds or "wN"
                lp["path"] = [tuple([at(k[0]) if isinstance(k[0], str) else at(k[0])] + [float(v) for v in k[1:]])
                              for k in pr["path"]]
                for k_ in range(len(lp["path"])):    # pad z with the prop's own height so 4-value keys keep it
                    if len(lp["path"][k_]) == 4:
                        lp["path"][k_] = lp["path"][k_] + (pz,)
            if pr.get("show") is not None or pr.get("hide") is not None:      # {"show": "w3", "hide": "w9"}
                sh = at(pr["show"]) if pr.get("show") is not None else 0.0
                lp["vis"] = [[0.0, sh <= 0.0]] + ([[sh, True]] if sh > 0 else [])
                if pr.get("hide") is not None:
                    lp["vis"].append([at(pr["hide"]), False])
            if pr.get("cover"):          # a quilt over someone in bed covers them on purpose (no BLOCK)
                lp["ridden"] = True
            if pr.get("spin"):           # spinning blades (giant_fan): [[t, revs/s], ...]
                lp["spin"] = [[at(k[0]), float(k[1])] for k in pr["spin"]]
            if pr.get("hands_keys"):     # clock hands [[t, "H:MM", extra_spins(, dur)]]: land at t
                lp["hands"] = [[at(k[0]), str(k[1])] + [float(v) for v in k[2:4]] for k in pr["hands_keys"]]
                for k in lp["hands"]:    # a click on landing, a whoosh for a fast spin (render/proplib.key_clock);
                    S.effect(k[0], "sfx", name="ui_toggle", gain=0.5)   # landing on 12:00 bongs (midnight) unless
                    if k[1] in ("12:00", "0:00") and not pr.get("shake"):     # a "shake" already bongs it
                        S.effect(k[0], "sfx", name="clock_bong", gain=0.7)
                    if len(k) > 2 and k[2] >= 1:
                        S.effect(max(0.0, k[0] - (k[3] if len(k) > 3 else 0.35 + 0.3 * k[2])), "sfx", name="whoosh",
                                 gain=0.35)
            if pr.get("shake") and not pr.get("path"):   # a bong shudder at each time ["w3", ...]
                yw = pr.get("yaw", 0)
                keys = [(0.0, px, py, yw, pz)]
                for t_ in sorted(at(s) for s in _as_list(pr["shake"])):
                    keys += [(t_ + j / 24.0, px + (0.14 if j % 2 else -0.14) * (1 - j / 10.0), py, yw,
                              pz + 0.06 * (1 - j / 10.0)) for j in range(10)] + [(t_ + 10 / 24.0, px, py, yw, pz)]
                    S.effect(t_, "sfx", name="clock_bong", gain=0.7)
                lp["path"] = sorted(keys, key=lambda q: q[0])
            if pr.get("trail"):          # carried along: follows an actor, or the middle of several
                lp["path"] = _trail_keys([actors[n] for n in pr["trail"]], pr, pz, dur, at)
                lp["pos"] = tuple(lp["path"][0][i_] for i_ in (1, 2, 4))
                if pr.get("follow_z"):   # heights from chains: recomputed after add_chains (see below)
                    lp["_trail_later"] = (list(pr["trail"]), pr, pz)
            if pr["prop"].split(":")[0] == "oven_front":   # sets track: display/blink/eyes/door
                _oven_keys(S, pr, lp, at)
            S.props.append(lp)
            continue
        # simple boxes: {"pos": [x, y, z_bottom], "size": [...], "color"}
        nm = pr.get("name")
        said = bool(nm) and any(re.search(r"\b%s" % re.escape(w), b["text"].lower()) for w in nm.lower().split())
        S.props.append(dict(kind="box", pos=tuple(pr["pos"]), size=tuple(pr["size"]), color=pr.get("color", "#a3a2a5"),
                            yaw=pr.get("yaw", 0), name=nm, said=said))
    for d in b.get("do", []):
        if d.get("do") == "carried":
            carried(S, actors[d["who"]], d, at, dur)
    # extras
    info = setinfo.get(S.set)
    life = b.get("life", plan.p.get("life"))           # [walkers, groups]; "auto" (beat or whole plan) = the
    auto_life = life == "auto"                         # default crowd, minus any extra whose route would cut
    if life is None or auto_life:                      # through the cast or a creature (crowd.clear_paths)
        life = [4 if info.get("lanes") else 0, 2 if info.get("lanes") and info.get("spots") else 0]
    lf = plan.p.get("life_min")                        # busy town (noahchowdhury963-hue's fork): plan "life_min":
    busy_town = bool(lf) and not b.get("quiet")         # [walkers, groups] at least, in every beat ("quiet": true
    if busy_town:                                       # in a beat keeps its own life)
        life = [max(life[0], lf[0]) if info.get("lanes") else life[0],
                max(life[1], lf[1]) if info.get("spots") else life[1]]
    first_extra = len(S.actors)
    if life[0] or life[1]:
        xs = [a.value("root.x", 0) for a in actors.values()] or [0]
        ys = [a.value("root.y", 0) for a in actors.values()] or [0]
        ko = (min(xs) - 8, min(ys) - 4, max(xs) + 8, max(ys) + 4)
        avoid = tuple(set(cast.values()) | set((b.get("avatars") or {}).values()) | set(carried.values())
                      | {lk for _d, _w, lk in bchanges})   # never like a story character (or who they become)
        near = []
        if busy_town:                                   # groups right behind the story too (seen in close shots)
            cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
            st = info.get("stage") or (-40, -40, 40, 40)
            for dx, dy, yw in ((-5.5, -10, 15), (5.5, -10.5, -15), (-15, -12, 35), (15, -12.5, -35)):
                x, y = cx + dx, cy + dy
                if st[0] - 6 <= x <= st[2] + 6 and st[1] - 2 <= y <= st[3]:
                    near.append((x, y, yw))
        if life[0]:
            crowd.walkers(S, 0.0, dur, n=life[0], seed=11 + b.get("seed", i), keep_out=ko, avoid=avoid)
        if life[1]:
            gs = plan.p.get("group_sizes")              # plan "group_sizes": [2, 3]: chatting groups, not singles
            crowd.groups(S, 0.0, dur, n=life[1], seed=61 + b.get("seed", i), avoid=avoid, sizes=tuple(gs) if gs else None,
                         keep_xy=list(zip(xs, ys)) if gs else (), near=near if gs else ())
        if auto_life:
            crowd.clear_paths(S, S.actors[first_extra:], dur)
    if b.get("bus") is not None:
        bus_pass(S, at(b["bus"]), y=float(b.get("bus_y", -9.5)), speed=float(b.get("bus_speed", 42.0)),
                 direction=b.get("bus_dir", 1))           # "bus_y" lane / "bus_speed" studs/s (wwrzky568t-boop)
    pb = b.get("parked_bus")                           # {"pos": [x, y], "yaw": 0, "door": true,
    if pb:                                             #   "leave": "wN" (drives off toward +x), "honk": "wN",
                                                       #   "sfx": false (no pull-away sound: a beat that only
                                                       #   continues the last beat's departure)}
        bx, by = pb["pos"][:2]
        byaw = pb.get("yaw", 0.0)
        bp = dict(kind="bus", pos=(bx, by, 0.06), yaw=byaw, door=bool(pb.get("door")), name="bus", said=True,
                  solid=True)
        if pb.get("leave") is not None:
            tl = at(pb["leave"])
            fx, fy = math.cos(math.radians(byaw)), math.sin(math.radians(byaw))
            keys = [(0.0, bx, by, byaw), (tl, bx, by, byaw)]
            for k in range(1, 13):                     # pulls away, accelerating
                u = k / 12.0
                d_ = 60.0 * u * u
                keys.append((tl + 2.4 * u, bx + fx * d_, by + fy * d_, byaw))
            bp["path"] = keys
            if pb.get("sfx", True):                    # the clip is a 6 s pass-by peaking at 3 s: start 2 s in, so
                S.effect(tl, "sfx", name="bus_pass", gain=0.4, skip=2.0)   # it's loud as the bus pulls off
        S.props.append(bp)
        if pb.get("honk") is not None:
            S.effect(at(pb["honk"]), "sfx", name="honk", gain=0.7)       # assets/sfx/honk.wav (BigSoundBank)
    for x, y, z, tt in b.get("puffs", []):             # big white bursts (snow, smoke): [x, y, z, at]
        S.effect(at(tt), "dust", pos=(x, y, z), n=12, spread=4.5, size=1.2, dur=0.7)
    for rp in b.get("ripples", []):                    # rings spreading over a clock face (someone
        x, y, z, tt = rp[:4]                           # pulled in): [x, y, z, at, radius=1.6, yaw=0 (faces +y),
        S.effect(at(tt), "ripple", pos=(x, y, z), radius=rp[4] if len(rp) > 4 else 1.6,     # color="#fff0e8"]
                 yaw=rp[5] if len(rp) > 5 else 0.0, color=rp[6] if len(rp) > 6 else "#fff0e8")
        S.effect(at(tt), "sfx", name="whoosh", gain=0.5)
    for x, y, z, tt in b.get("sparkles", []):          # twinkles (a blush, magic, a happy ending): [x, y, z, at]
        S.effect(at(tt), "sparkle", pos=(x, y, z), n=5, area=1.6, size=0.7)
        S.effect(at(tt), "sfx", name="sparkle", gain=0.4)
    for cf in b.get("confetti", []):                   # {"at", "area": [x0, y0, x1, y1], "z", "n", "dur", "colors"}
        S.effect(at(cf.get("at", 0.0)), "confetti", **{k: v for k, v in cf.items() if k != "at"})
    for fw in b.get("fireworks", []):                  # sky bursts [x, y, z, at, colour="red", radius=9,
        tf = at(fw[3])                                 # trail=0.35] (the burst time; a rising streak of `trail` s comes
        trail = fw[6] if len(fw) > 6 else 0.35         # before it; 0 = none: a burst ON something, the Old Year's fade)
        S.effect(tf, "firework", pos=(fw[0], fw[1], fw[2]), color=fw[4] if len(fw) > 4 else "red",
                 radius=fw[5] if len(fw) > 5 else 9.0, trail=trail)
        if trail > 0:
            S.effect(max(0.0, tf - trail), "sfx", name="whoosh", gain=0.25)
        S.effect(tf, "sfx", name="ui_pop", gain=0.7)
    for sp in b.get("splashes", []):                   # water splash: [x, y, z (the water surface), at, size]
        S.effect(at(sp[3]), "splash", pos=(sp[0], sp[1], sp[2]), size=sp[4] if len(sp) > 4 else 1.0, dur=0.85)
        S.effect(at(sp[3]), "sfx", name="splash", gain=0.9)
    for gu in b.get("gusts", []):                      # a gust of wind blowing through:
        tg = at(gu.get("at", 0.0))                     # {"at", "pos": [x, y, z], "dir": [dx, dy], "dur", "width",
        if gu.get("toward") is not None:               # breath pulled into a point / creature mouth
            _breath(S, gu, tg, at)
            continue
        S.effect(tg, "gust", pos=tuple(gu.get("pos", (0.0, 0.0, 3.0))),   # "len", "n", "leaves"}
                 dir=tuple(gu.get("dir", (-1.0, 0.0))), dur=gu.get("dur", 0.9), width=gu.get("width", 10.0),
                 length=gu.get("len", 22.0), n=gu.get("n", 26), leaves=gu.get("leaves", 14),
                 height=gu.get("height", 6.0))
        if gu.get("sound", True):
            S.effect(tg, "sfx", name="whoosh", gain=gu.get("gain", 0.9))
    for e in b.get("sfx", []):                     # [name, when, gain] or [name, when, gain, seconds]
        flags = str(e[4]).split() if len(e) > 4 and e[4] else []        # [..., seconds|None, "carry"]
        kw = {k: True for k in ("carry", "dip") if k in flags}           # "dip": the music cuts out just before it
        S.effect(at(e[1]), "sfx", name=e[0], gain=e[2], dur=e[3] if len(e) > 3 else None, **kw)   # rings on
        #                                              past a change of place (story_render cuts the rest there)
    fx_spec = b["fx"] if "fx" in b else plan.p.get("fx")     # beat effects (weather, shake, flash, tint, vignette,
    if fx_spec:                                              # debris): core/fx.py; shakes go on after the shots
        import fx as FX
        FX.from_plan(S, fx_spec, at, T0, plan_level="fx" not in b)
        for m in S.fx_problems:                            # make_video check lists these; a render says so
            print("beat %d fx problem (effect left out): %s" % (i, m), file=sys.stderr)
    # hanging chains (grab_ankle / "chain") and ropes ("tether"), after the props exist
    add_chains(S, b, at, actors, dur)
    add_tethers(S, b, at, actors)
    for lp in S.props:                                 # "trail" + "follow_z" props: now the chain layers exist
        if lp.get("_trail_later"):
            names, pr_, pz_ = lp.pop("_trail_later")
            lp["path"] = _trail_keys([actors[n] for n in names], pr_, pz_, dur, at)
            lp["pos"] = tuple(lp["path"][0][i_] for i_ in (1, 2, 4))
    for d in b.get("do", []):                         # watch: {"who", "target": "creature:<id>" | "prop:<name>" |
        if d.get("do") == "watch":                    # "actor:<name>", "at", "until"}: head + shoulders follow it
            try:
                sample, _ = tracking.target(S, d["target"], final=False)
                tracking.watch(actors[d["who"]], sample, at(d.get("at", 0.0)),
                               at(d["until"]) if "until" in d else dur)
            except (KeyError, ValueError) as e:
                raise ValueError("beat %d watch: %s" % (i, e))
    # shots
    group = list(actors.values())
    if b.get("shots"):
        amt0 = None if MEASURED else 0.25             # measured: no opening ease unless the shot sets "amount"
        for k_sh, sh in enumerate(b["shots"]):
            if sh.get("track"):                       # tracking shot: travels with a creature / prop / person
                try:
                    tc = at(sh.get("at", 0.0))
                    tracking.shot(S, sh, 0.0 if tc < 0.06 else tc, at, actors)
                except (KeyError, ValueError) as e:
                    raise ValueError("beat %d track shot: %s" % (i, e))
                continue
            on = sh.get("on")
            if isinstance(on, dict):                 # frame a spot (e.g. a turkey): invisible stand-in actor there
                px = S.actor("_spot%d" % len(S.actors), avatar="red", x=on["x"], y=on["y"], yaw=on.get("yaw", 0))
                px.visible = [(0.0, False)]
                px.extra = False
                SI.hold(px, 0.0, dur, kind="dead")
                subj = px
                # a spot is usually a small creature: frame it wide from chest height (never inside it)
                sh = dict(sh, size="medium" if sh.get("size") in ("close", None) else sh["size"],
                          height="chest" if sh.get("height") == "ground" else sh.get("height", "chest"))
            else:
                def _res(n):                          # "prop:<name>" frames a prop (pos + size) like an actor
                    if isinstance(n, str) and n.startswith("prop:"):
                        pn = n[5:].lower()
                        for pr in S.props:
                            if pn in ((pr.get("name") or "").lower(), (pr.get("prop") or "").lower()):
                                return dict(pos=pr["pos"], size=pr["size"], yaw=pr.get("yaw", 0))
                        raise ValueError("beat %d: shot on unknown prop %r" % (i, n))
                    return actors[n]
                subj = [_res(n) for n in on] if isinstance(on, list) else (_res(on) if on else group)
            t = at(sh.get("at", 0.0))
            t = 0.0 if t < 0.06 else t
            subj_list = subj if isinstance(subj, list) else [subj]
            others = [x for x in actors.values() if x not in subj_list]
            c = None
            base_az = sh.get("az", 0)
            if sh.get("over") in actors and not isinstance(subj, list):     # over-the-shoulder: "over": "<who>"
                c = C.ots(S, t, subj, actors[sh["over"]], side=sh.get("side", "right"),
                          size=sh.get("ots_size", 0.30), move=sh.get("move", "push"), amount=sh.get("amount", amt0),
                          lateral=sh.get("ots_lateral", 0.9), height=sh.get("ots_height"))
                others = []
            # "fov" (lens degrees), "el" (+ = above looking down, instead of a camera height) and "side"
            # pass straight to camera/shots.py: giant-scale shots need a wide lens looking steeply up
            lens = {k: sh[k] for k in ("fov", "el", "side", "aim", "width") if k in sh}   # "aim": [x, y, z] on a
            # lone prop; "width": how much of the frame a group spans (0.9 default; robloxclipsvx-sketch's fork)
            # camera feel (risstxx8-hue's fork): "drift" %/fr, "orbit" deg in the ease-out, "orbit_drift" deg/fr (a
            # slow sideways glide), "pan" deg; absent keys keep the move's defaults (tools/plan_camfeel.py sets them)
            lens.update({k: sh[k] for k in ("drift", "orbit", "orbit_drift", "pan") if k in sh})
            if isinstance(sh.get("cam"), dict):      # an exact camera {"pos": [x, y, z], "look": [x, y, z],
                cp, cl = sh["cam"]["pos"], sh["cam"]["look"]      # "fov": 50} (giant-scale shots); "on" = the subject
                ddx, ddy, ddz = cp[0] - cl[0], cp[1] - cl[1], cp[2] - cl[2]   # the checks look for in the frame
                dist_ = math.sqrt(ddx * ddx + ddy * ddy + ddz * ddz)
                v_ = dict(tx=cl[0], ty=cl[1], tz=cl[2], dist=dist_, az=math.degrees(math.atan2(-ddx, ddy)),
                          el=math.degrees(math.asin(ddz / dist_)), fov=sh["cam"].get("fov", 50.0), roll=0.0, sx=0.0,
                          sy=0.0)
                c = C._cut(S, t, v_, subj, "shot", sh.get("move", "hold"), sh.get("amount"), None, 0.0, None, None,
                           0.0, 0.0, None, None, sh.get("follow", False), None, None, None)
                if "cam_floor" in b:                 # beat "cam_floor": -84 = cameras may go below z 0
                    c.floor = b["cam_floor"]         # (night_aerial with the palm off: the town is at z -85)
            planned = None                            # who stood in line from the planned angle (check's ~ marks,
            for daz in ([] if c is not None else (0, 45, -45, 90, -90, 135, -135)):   # plan_nudge.py)
                c = C.shot(S, t, subj, size=sh.get("size", "medium"), height=sh.get("height", "chest"),
                           az=base_az + daz, move=sh.get("move", "push"), amount=sh.get("amount", amt0),
                           follow=sh.get("follow", False), pose_t=at(sh["pose_at"]) if "pose_at" in sh else None,
                           world_az=sh.get("world_az", False), **lens)   # auto-rotate until no cast member blocks
                if not others or not _blocked(S, t, others):
                    if daz and planned:
                        c.info["turned"] = dict(az=daz, hits=planned)
                    break
                if daz == 0:
                    ss = [x for x in subj_list if hasattr(x, "visible_at") and x.visible_at(t + 0.05)]
                    planned = [h for dt in (0.05, 0.5) for h in shot_check.line_hits(
                        c, t + dt, ss, others, getattr(S, "contacts", []))]
                S.cuts.pop()
                c = None
            if c is None:
                c = C.shot(S, t, subj, size=sh.get("size", "medium"), height=sh.get("height", "chest"),
                           az=base_az, move=sh.get("move", "push"), amount=sh.get("amount", amt0),
                           follow=sh.get("follow", False), world_az=sh.get("world_az", False), **lens)
            if "kick" in sh:
                C.kick(c, at(sh["kick"]))
            if "punch" in sh:
                C.punch(c, at(sh["punch"]), sh.get("punch_amount", 0.13))
            if "crash" in sh:                         # "crash": "wN" = a fast accelerating push from that word
                C.crash(c, at(sh["crash"]), sh.get("crash_amount"))   # (0.3 s; cut right after it)
            roll = _shot_roll(i, k_sh, sh, MEASURED)
            if roll:                                  # a slow dutch roll riding on the push
                C.dutch(c, t, roll, snap=False, rate=C.P.get("roll_rate"))
    else:
        _auto_shots(S, i, group, falls, walkers, reactions, dur, doers)
    if getattr(S, "fx_shakes", None):                  # "fx" shakes: on every camera live during each one
        import fx as FX
        FX.apply_shakes(S, C)
    if becomes:
        _become_twins(S, actors, becomes)
    return S


def _switch_frame(t):
    """The first frame (segment-local index) a change at t shows on: frame i is time i / FPS."""
    return max(0, int(math.ceil(t * FPS - 1e-6)))


def _become_clouds(S, bodies, t, how, dur):
    """The smoke that hides a become: effect "poof_cloud" (render/sets.py) sized to the bigger of the two looks
    (`bodies`: old, new) where they stand at the switch. "poof": one column over the whole body, hair and hats
    included, full on the switch frame and the one before, thinning out over the next six. "creep": a small one
    over just the part that changes at each step (legs; body and arms; head), full on that step's frame."""
    def box(tt):
        bs = [q.bounds(max(0.0, tt), final=False) for q in bodies]
        lo = [min(b_["min"][k] for b_ in bs) for k in range(3)]
        hi = [max(b_["max"][k] for b_ in bs) for k in range(3)]
        top = max(b_["top"] for b_ in bs)
        x, y = bodies[0].value("root.x", tt), bodies[0].value("root.y", tt)
        half = max(abs(v - c) for v, c in ((lo[0], x), (hi[0], x), (lo[1], y), (hi[1], y)))
        return x, y, max(0.0, lo[2]), top, half
    import zlib                                      # the puffs' own random layout (core/poof.py), seeded from the
    who = getattr(bodies[0], "become_of", None) or bodies[0].name   # beat, the person, the change and the step,
    seed = lambda k: zlib.crc32(("%s|%s|%d|%d" % (S.name, who, _switch_frame(t), k)).encode())   # so renders match
    if how != "creep":
        tp = _switch_frame(t) / FPS
        x, y, z0, top, half = box(tp)
        S.effect(max(0.0, tp - 6.0 / FPS), "poof_cloud", pos=(x, y), z0=z0 - 0.2, z1=top + 0.5, r=half + 0.4,
                 peak=tp, grow=4, fade=6, seed=seed(0))
        return
    def head_bottom(tt):                             # the lowest chin of the two looks
        out = []
        for q in bodies:
            bb = q.bounds(max(0.0, tt), final=False)
            k_ = (getattr(q, "scale", 1.0) or 1.0) if bb.get("scaled") else 1.0
            out.append(bb["head"][2] - q.parts["Head"][1][2] * k_)
        return min(out)
    for k, u in enumerate(BC.CREEP_STEPS):           # the parts blender_render's CREEP_AT swaps at each step
        tp = _switch_frame(t + u * dur) / FPS
        x, y, z0, top, half = box(tp)
        hb = head_bottom(tp)
        hip = z0 + 0.5 * (hb - z0)                   # R6: the legs are as long as the torso
        z_a, z_b, r = ((z0 - 0.1, hip + 0.15, 0.6 * half + 0.3), (hip - 0.1, hb + 0.2, half + 0.5),
                       (hb - 0.15, top + 0.35, 0.55 * half + 0.45))[k]
        S.effect(max(0.0, tp - 5.0 / FPS), "poof_cloud", pos=(x, y), z0=z_a, z1=z_b, r=r, peak=tp, grow=3, fade=5,
                 seed=seed(k + 1))


def _become_twins(S, actors, becomes):
    """Verbs become / unbecome (core/become.py) -> one stand-in body per new look: a copy of the person sharing every
    move (the same channels, layers, faces and held items), named "<who>~<look>", shown only while they wear that
    look; their own body shows the rest of the time, so there's never a pop before the word or two bodies at once.
    Shots on the person frame whichever body shows, and check judges it (BACK, TINY, CUT as a lead...). "creep"
    keeps the old body drawn (bake only, never in check) while blender_render swaps the parts from the feet up."""
    import copy
    by = {}
    for t, who, look, how, dur in sorted(becomes, key=lambda x: x[0]):
        by.setdefault(who, []).append((t, look, how, dur))
    for who, chs in by.items():
        a = actors[who]
        own = list(a.visible)                          # hide / vanish / appear on the person still count

        def _at(keys, t, first):
            cur = first
            for tt, v in keys:
                if tt <= t:
                    cur = v
            return cur
        segs = [(0.0, a.avatar)] + [(t, look) for t, look, _h, _d in chs]
        bodies = {a.avatar: a}
        for _t, look, _h, _d in chs:
            if look in bodies:
                continue
            tw = copy.copy(a)
            tw.name, tw.avatar, tw.become_of = who + BC.TWIN + look, look, who
            tw.parts = anim.parts_for(look)
            rs = float(anim.recipe(look).get("scale", 1.0))
            tw.scale = rs if abs(a.scale - a.recipe_scale) < 1e-9 else a.scale   # plan "scales" still wins
            tw.recipe_scale = rs
            tw.top_extra = float(((anim.recipe(look).get("head") or {}).get("ears") or {}).get("height", 0.0))
            tw.events, tw._sim = [], {}
            S.actors.append(tw)
            bodies[look] = tw
        times = sorted({0.0} | {tt for tt, _v in own} | {t for t, *_ in chs})
        for look, body in bodies.items():
            body.visible = [(tt, _at(own, tt, True) and _at(segs, tt, a.avatar) == look) for tt in times]
        prev = a.avatar
        for t, look, how, dur in chs:
            _become_clouds(S, (bodies[prev], bodies[look]), t, how, dur)
            if how == "creep" and look != prev:        # the old look stays drawn above the climbing line
                old = bodies[prev]
                old.creep_show = getattr(old, "creep_show", []) + [(t, t + dur)]
                S.become_creep = getattr(S, "become_creep", []) + [   # steps: the frame (0-based) each part
                    dict(new=bodies[look].name, old=old.name, t0=round(t, 4), dur=round(dur, 4),   # changes on,
                         steps=[_switch_frame(t + u * dur) for u in BC.CREEP_STEPS])]   # the puffs' peaks
            prev = look
        names = {q.name for q in bodies.values()}
        if who in S.leads:                             # what the beat keyed on the person's name: every body
            S.leads |= names
        for key in ("outfit", "aura"):
            m_ = getattr(S, key, None)
            if m_ and who in m_:
                for n_ in names:
                    m_.setdefault(n_, m_[who])
        S.contacts = getattr(S, "contacts", []) + [
            (tuple(n_ if q == who else q for q in pair), c0, c1) for (pair, c0, c1) in getattr(S, "contacts", [])
            if who in pair for n_ in names - {who}]
        for _t, cam in S.cuts:
            info = getattr(cam, "info", None) or {}
            if a in (info.get("subjects") or []):
                info["subjects"] = list(info["subjects"]) + [q for q in bodies.values() if q not in info["subjects"]]


def _shot_roll(i, k, sh, measured):
    """Degrees of slow dutch roll for shot k of beat i (0 = none). A shot's "roll" (degrees, 0 = none) wins;
    otherwise the measured camera rolls about 1 shot in 3 (C.P roll_every), 2-5 deg, the side alternating, picked
    from the beat and shot number so a re-render rolls the same way. Kicks, crashes and exact cameras don't roll."""
    if "roll" in sh:
        return float(sh["roll"] or 0)
    if not measured or "kick" in sh or "crash" in sh or isinstance(sh.get("cam"), dict):
        return 0.0
    h = (i * 2654435761 + k * 40503) & 0xFFFFFFFF
    if h % C.P.get("roll_every", 3):
        return 0.0
    lo, hi = C.P.get("roll_deg", (2.0, 5.0))
    deg = lo + (hi - lo) * ((h >> 8) % 1000) / 999.0
    return deg if (h >> 20) & 1 else -deg


def _blocked(S, t, others, samples=(0.05, 0.5)):
    """True when another character stands between the camera and the shot's target (start or 0.5 s in)."""
    for dt in samples:
        try:
            cam = S.camera_at(t + dt).sample(t + dt)
        except Exception:
            return False
        c, tg = cam["pos"], cam.get("target")
        if tg is None:
            continue
        d = [tg[k] - c[k] for k in range(3)]
        L2 = sum(v * v for v in d) or 1e-9
        for o in others:
            if not o.visible_at(t + dt):
                continue
            p = (o.value("root.x", t + dt), o.value("root.y", t + dt), 2.6 - getattr(o, "sink_start", 0.0))
            u = sum((p[k] - c[k]) * d[k] for k in range(3)) / L2
            if not 0.05 < u < 0.9:
                continue
            q = [c[k] + d[k] * u for k in range(3)]
            if sum((p[k] - q[k]) ** 2 for k in range(3)) ** 0.5 < 1.5:
                return True
    return False


def _actor_in(doers, c, end, group):
    """Who acts most in [c, end): talks, whispers, gestures or reacts (a `doers` entry, see ACTING). None if no one.
    So an automatic close-up shows them, not the first cast member. Idea from xuz24's fork."""
    best, most = None, 0.0
    for t0, t1, a in doers:
        overlap = min(t1, end) - max(t0, c)
        if overlap > most and a in group and a.visible_at(max(t0, c)):
            best, most = a, overlap
    return best


def _auto_shots(S, i, group, falls, walkers, reactions, dur, doers=()):
    """Coverage with a cut every <= 2.2 s. Hook beat (i == 0): punchy push + follow from frame 1.
    A one-person shot shows whoever is acting in it (see _actor_in), else the first cast member."""
    cuts = [0.0]
    for t, a in falls:                       # a low kick shot 0.35 s before every impact
        cuts.append(max(0.0, t - 0.35))
    for t, a in reactions:
        cuts.append(max(0.0, t - 0.05))
    cuts = sorted(set(round(c, 2) for c in cuts if c < dur - 0.4))
    filled = []
    for k, c in enumerate(cuts):
        nxt = cuts[k + 1] if k + 1 < len(cuts) else dur
        filled.append(c)
        while nxt - filled[-1] > 2.2:
            filled.append(filled[-1] + min(2.0, (nxt - filled[-1]) / 2))
    out = []
    for c in filled:
        if not out or c - out[-1] > 0.45:
            out.append(c)
    for k, c in enumerate(out):
        fall = next(((t, a) for t, a in falls if c <= t < c + 1.0), None)
        walker = next((a for t, a in walkers if t <= c + 0.3), None)
        if fall:
            sh = C.shot(S, c, fall[1], size="wide", height="ground", az=50 if k % 2 else -50, move="hold",
                        pose_t=fall[0] + 0.3)
            C.kick(sh, fall[0])
            continue
        size, height, az = AUTO[(i * 3 + k) % len(AUTO)]
        end = out[k + 1] if k + 1 < len(out) else dur
        subj = walker or (group if len(group) > 1 and size != "close"
                          else (_actor_in(doers, c, end, group) or (group[0] if group else None)))
        if subj is None:
            continue
        hook = i == 0 and k == 0
        # the first angle check won't fail (a person, prop or the set's wall in the way, a face turned away), then
        # one that is only clear (a profile beats a blocked face): shot_check.angle_search, shared with plan_angles.py
        def _try(daz, kinds):
            sh = C.shot(S, c, subj, size="medium" if hook else size, height=height, az=az + daz,
                        move="push", amount=0.45 if hook else 0.25, follow=bool(walker))
            if not shot_check.blocked(S, sh, c, end, kinds):
                return sh
            S.cuts.pop()
            return None
        sh, _daz = shot_check.angle_search(_try)
        if sh is None:                               # every angle blocked: the planned one, and check says so
            sh = C.shot(S, c, subj, size="medium" if hook else size, height=height, az=az,
                        move="push", amount=0.45 if hook else 0.25, follow=bool(walker))
        r = next((t for t, a in reactions if c <= t < c + 1.0), None)
        if r is not None:
            C.punch(sh, r, 0.13)


# ------------------------------------------------------------------ module interface for story_render / run.py

def load(clip):
    plan = Plan(clip)
    segs = plan.segments()

    def build(index=None):
        i = int(os.environ.get("SEG", "0")) if index is None else index
        return build_beat(plan, i)

    return FPS, segs, frames_of, build


def load_clip(clip):
    """-> namespace (FPS, SEGMENTS, frames_of, build) for a clip folder. A folder with plan.json is read here, so no
    code from the folder runs (its story.py stub is never executed; a clip folder someone sent you can't run
    anything: idea from fejelude's fork). Only a folder without plan.json runs its hand-written story.py."""
    from types import SimpleNamespace
    clip = os.path.abspath(clip)
    if os.path.exists(os.path.join(clip, "plan.json")):
        fps, segs, fo, build = load(clip)
        return SimpleNamespace(FPS=fps, SEGMENTS=segs, frames_of=fo, build=build)
    import importlib.util
    path = os.path.join(clip, "story.py")
    if not os.path.exists(path):
        raise SystemExit("%s has no plan.json (and no story.py)" % clip)
    spec = importlib.util.spec_from_file_location("story_" + os.path.basename(clip), path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
