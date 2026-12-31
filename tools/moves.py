"""The Moves reference (the dashboard's Moves page): everything a plan.json beat can ask for, with real examples.

Names come from the engine itself, so nothing goes stale:
    verbs       the `verb == "..."` branches in bounce/tools/plan_story.py (the "do" actions)
    poses       bounce/moves/act.py POSES (pictures: tools/asset_previews.py, shown and redrawn on Moves > Poses)
    loops       the kinds in act.loop()  ({"do": "loop", "kind": ...})
    faces       assets/generated/faces
The short descriptions below are written by hand. A verb found in the code but not described here still shows up
("no description yet"), and a description whose verb is gone from the code is dropped. Examples are the real
lines from the videos' plan.json files (the shortest typical one), so they always match what the engine accepts.
"""
import collections
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN_STORY = os.path.join(ROOT, "bounce", "tools", "plan_story.py")
ACT = os.path.join(ROOT, "bounce", "moves", "act.py")
PLANS = os.path.join(ROOT, "bounce", "clips", "*", "plan.json")

# group, what it does, its options. Times ("at", "until") are "wN" (the beat's N-th word), "wN+0.3", or seconds.
G_MOVE, G_FALL, G_REACT, G_SIT, G_ITEM, G_PAIR, G_FIGHT, G_CHANGE, G_SHOW = (
    "Moving", "Falling and getting up", "Faces, poses and gestures", "Sitting and lying", "Holding things",
    "With someone else", "Fighting", "Transformations", "Showing and hiding")
VERBS = {
    "walk": (G_MOVE, "Walks to a spot and stops.", '"to": [x, y]; "stop": false keeps walking'),
    "run": (G_MOVE, "Runs to a spot (keeps going unless told to stop).", '"to": [x, y]; "stop": true'),
    "scurry": (G_MOVE, "Quick little steps to a spot (small creatures, panicking kids).", '"to": [x, y]'),
    "carry": (G_MOVE, "Walks with a carrying gait.", '"to": [x, y]'),
    "jump": (G_MOVE, "A jump, optionally travelling.", '"dx", "dy" (studs), "height"'),
    "hop": (G_MOVE, "A small hop on the spot.", ""),
    "backwards": (G_MOVE, "Backs away.", '"dist" (default 5), "dur" (1.4 s)'),
    "turn": (G_MOVE, "Turns to face a direction.", '"yaw" (0 faces the camera +y)'),
    "fly": (G_MOVE, "Rises into the air (or comes down, with \"ease\": \"in\" as a fall).",
            '"h" studs (default 5), "dur", "ease": "out" | "in", "sound": false'),
    "land": (G_MOVE, "Comes back down to the floor after fly.", '"dur", "ease"'),
    "scoot": (G_MOVE, "A seated slide along a couch.", '"to": "couch_l" | "couch_m" | "couch_r" | [x, y], "dur", "face"'),
    "rock_race": (G_MOVE, "Sits in a rocking chair that rocks itself along to a spot.", '"to": [x, y], "dur", "face"'),
    "ride": (G_MOVE, "Pedals a bike to a spot.", '"to": [x, y], "until"'),
    "drive": (G_MOVE, "Drives an open-top car with up to 3 riders seated in it; no \"to\" = parked.",
              '"riders": [who, ...], "to": [x, y], "until", "name", "yaw"'),
    "fall": (G_FALL, "Falls flat on the floor; the impact lands at \"at\" (thud, low kick shot in auto coverage).",
             '"face", "direction": 1 | -1, "gain"'),
    "drop": (G_FALL, "Falls out of the sky; the impact lands at \"at\".", '"height" (default 8), "time" (0.7 s), "face"'),
    "fall_back": (G_FALL, "Falls over backwards.", ""),
    "slide": (G_FALL, "Slides along the floor after a fall.", '"dist" (6), "dur" (0.55)'),
    "get_up": (G_FALL, "Gets up off the floor.", ""),
    "help_up": (G_FALL, "Reaches down and helps someone up.", '"target": who'),
    "sink": (G_FALL, "Sinks into the floor (or comes up).", '"to" depth studs (0 = standing) or "by", "dur", "slam": true'),
    "pop": (G_FALL, "Pops out of the floor like a cork: fast rise, hop and dust.", '"dur"'),
    "belly_slide": (G_FALL, "Trips and slides on the belly, even off a pier into the sea.",
                    '"to", "dur", "backward", "prone", "ease", "stop", "get_up", "z", "plunge"'),
    "fling": (G_FALL, "Thrown along an arc, lands sitting.",
              '"to", "z", "height", "dur", "spin", "land", "from"'),
    "face": (G_REACT, "Changes the face.", '"face": a face name (see Faces)'),
    "pose": (G_REACT, "Strikes a pose; it relaxes after about 1.6 s.",
             '"pose" (see Poses) or {"rarm.swing": 88, ...}, "face", "keep": true holds it, "hold" seconds, '
             '"snap": true = already in it (a statue)'),
    "look": (G_REACT, "Turns the head.", '"turn" degrees, "nod" degrees'),
    "nod": (G_REACT, "Nods.", ""),
    "watch": (G_REACT, "Head and shoulders follow something as it moves (a pet, a ball, a person).",
              '"target": "creature:<id>" | "prop:<name>" | "actor:<name>", "until"'),
    "shock": (G_REACT, "A shocked jolt.", ""),
    "wave": (G_REACT, "Waves.", '"side": "r" | "l", "face"'),
    "point": (G_REACT, "Points at a spot.", '"xy": [x, y], "face"'),
    "beg": (G_REACT, "Hands clasped up in front, pleading.", '"face" (default teary)'),
    "clap": (G_REACT, "Claps, with a clap sound each time.", '"until"'),
    "stomp": (G_REACT, "An angry stomp: fists down, a leg slams with a thud and dust.",
              '"n", "up": true = frozen with the leg raised'),
    "shush": (G_REACT, "Finger at the lips, a puff and \"shh\" each time.", '"times": [...], "until", "big", "hand"'),
    "whisper": (G_REACT, "Gossips behind a cupped hand.", '"to": who, "until"'),
    "pinch": (G_REACT, "Pinches the nose shut: their own, or someone else's.", '"on": who, "until"'),
    "sneeze": (G_REACT, "A wind-up and a sneeze that can blow people away.",
               '"size", "windup", "blow", "up", "land": "stand" | "fall" | "sit", "z", "launch"'),
    "knock": (G_REACT, "Knocks on wood, with a knock sound per tap.", '"item" (wooden_spoon | null), "until" | "n"'),
    "loop": (G_REACT, "A repeated motion until \"until\" (see Loops).", '"kind", "until"'),
    "alive": (G_REACT, "Just breathing and idling (people with no actions already do this).", '"until"'),
    "sit": (G_SIT, "Sits down on a seat from the set, a prop, or the floor.",
            '"on": "chair2" | "bench1" | "bed" | "swing1" | "couch_m" | "floor" | [x, y, yaw, h], "until", "face", '
            '"already": true = seated before the beat'),
    "stand": (G_SIT, "Stands up from a seat.", '"face"'),
    "kneel": (G_SIT, "Goes down on one knee (or crouches to hide), back up at \"until\".", '"until", "depth" (0-1), "already": true'),
    "lie": (G_SIT, "Lies down.", '"on": "bed" or "x", "y", "z", "yaw", "face", "dur" (0.01 = already lying)'),
    "sleep": (G_SIT, "Lies down asleep (sleep face, slow breathing).", 'like lie'),
    "snore": (G_SIT, "A snore sound and floating Zzz letters.", '"times", "every", "gain", "pos" | "z" / "dx"'),
    "kick": (G_SIT, "Kicks in their sleep, lying on the back; with \"stand\": true, a standing soccer kick; "
             "with \"high\": true, a roundhouse kick at someone (Fighting: same keys as punch).",
             '"until", "big" (one huge kick), "amp"; "stand": true'),
    "tuck": (G_SIT, "Leans over a bed, tucks the quilt in, stands tall.", '"until", "face"'),
    "hold": (G_ITEM, "Holds an item in the hand.", '"item" (a propinfo hand item), "until", "arm": "down", "face"'),
    "wear": (G_ITEM, "A hat (or other item) on the head.", '"item", "until"'),
    "bald": (G_ITEM, "Hair, hats and glasses gone: a bare head (the face stays). Pair with hold clippers.", '"until"'),
    "eat": (G_ITEM, "Eats (pair it with hold of a cookie or pizza slice).", '"item", "until"'),
    "give": (G_ITEM, "Hands an item to someone.", '"to": who, "item", "until", "cheat"'),
    "throw": (G_ITEM, "Winds up and throws the held item; fly the item with a prop path.", '"item", "windup"'),
    "pour": (G_ITEM, "Tips a drink over someone's head.", '"on": who, "item" (soda), "until", "face"'),
    "draw": (G_ITEM, "Draws small circles with a marker, on someone or something.", '"on": who, "item", "until"'),
    "selfie": (G_ITEM, "Arm up, flash, click (and sinks a notch).", '"face", "flash", "sink"'),
    "photo": (G_ITEM, "Camera to the eye, flash; the target rises a notch.", '"target": who, "item", "lift", "flash", "face"'),
    "hug": (G_PAIR, "Both turn in and wrap their arms around each other.", '"to": who, "until", "face"'),
    "high_five": (G_PAIR, "Hands meet overhead with a slap.", '"to": who, "face"'),
    "pull": (G_PAIR, "Grabs someone's arms and tugs, leaning back.", '"on": who, "until", "face"'),
    "shove": (G_PAIR, "A two-handed shove.", '"target": who, "dist"'),
    "scoop": (G_PAIR, "Lifts someone up into their arms.", '"target": who, "face"'),
    "grab_ankle": (G_PAIR, "Hangs from someone's ankles (see the beat's \"chain\").",
                   '"of": who, "hand": "one", "until"'),
    "let_go": (G_PAIR, "Lets go of the ankle they were hanging from.", ""),
    "carried": (G_PAIR, "Carried along by others (with a lib prop \"trail\": [a, b] for furniture).", ""),
    "turkey": (G_CHANGE, "Poofs into the beat's turkey / creature with that \"id\" (the person hides).", '"id"'),
    "unturkey": (G_CHANGE, "Pops back from the turkey / creature with that \"id\".", '"id"'),
    "become": (G_CHANGE, "Turns into another character on the spot, in a puff of smoke: from that word on they're drawn "
               "as the other look (same spot, same pose) and stay that way in later beats until unbecome.",
               '"into": a cast role or a character name, "how": "poof" | "creep" (the new look climbs from the '
               'feet up), "dur" (creep, 1.2 s)'),
    "unbecome": (G_CHANGE, "Turns back into their own look (the cast's), with the same poof.",
                 '"how": "poof" | "creep", "dur"'),
    "grow": (G_CHANGE, "The belly swells.", '"to" girth 0-2 (1 = full, 2 = a beach ball), "dur", "sound", "react"'),
    "deflate": (G_CHANGE, "The belly goes back down.", '"to", "dur"'),
    "burst": (G_CHANGE, "POP: bursts and zig-zags away like a let-go balloon.", ""),
    "bug": (G_CHANGE, "Turns into a bug step by step.", '"to": 1 spots | 2 antennae | 3 wings, "dur"'),
    "cure": (G_CHANGE, "The bug spots, antennae and wings go, and they land.", ""),
    "stone": (G_CHANGE, "Gray stone creeps up from the feet.",
              '"to" 0-1 (0.3 = legs, 1 = a statue), "dur", "freeze", "ice": true (pale blue ice instead)'),
    "crack": (G_CHANGE, "A stuck face or statue cracks free.", '"face"'),
    "fade": (G_CHANGE, "Turns see-through, like a ghost (1 = gone).", '"to" 0-1 (default 0.75), "dur", "sfx"'),
    "unfade": (G_CHANGE, "Solid again, with a sparkle.", '"dur"'),
    "grey": (G_CHANGE, "The colour drains out of them.", '"to" 0-1 (default 1), "dur", "sfx"'),
    "color": (G_CHANGE, "Colour floods back, with a sparkle.", '"to" (default 0), "dur", "sfx"'),
    "buff": (G_CHANGE, "Muscles: grows into a muscly giant (body kit).", '"to" (1 = huge, 0 = normal), "dur", "sound", "dust"'),
    "thin": (G_CHANGE, "Goes skinny as a stick (body kit).", '"to" (-1 = a stick, 0 = normal), "dur", "sound"'),
    "pants_down": (G_CHANGE, "Shorts drop to the ankles, boxers on show.", ""),
    "pants_up": (G_CHANGE, "Shorts back up.", ""),
    "abs": (G_CHANGE, "A six-pack pops onto the torso.", '"to": 0 takes it off'),
    "balloons": (G_CHANGE, "Balloons stuffed under the shirt.", '"n" (1-8), "sound"'),
    "pop_balloons": (G_CHANGE, "The balloons under the shirt burst one by one.", '"to" (how many stay), "every"'),
    "rip": (G_CHANGE, "The shirt tears at the shoulders: a tear sound, a burst of scraps.", ""),
    "float_away": (G_MOVE, "Lifted off and carried away like a bag in the wind, tumbling.", '"to": [dx, dy], "h", "dur"'),
    "hide": (G_SHOW, "Hidden from \"at\" on.", ""),
    "show": (G_SHOW, "Hidden until \"at\", then there.", ""),
    "vanish": (G_SHOW, "Gone in a poof of sparkles.", ""),
    "appear": (G_SHOW, "Teleports in: flash, sparkles, a landing hop.", '"hop": false, "height", "flash"'),
    "sfx": ("Sound", "Plays a sound (no \"who\" needed).", '"name", "gain", "dur"'),
    "punch": (G_FIGHT, "A punch that lands at \"at\": steps in, whoosh, and the target reacts (hit = staggers, "
              "knock = skids back, block, dodge). Camera shake and an impact burst on a hit.",
              '"target": who, "kind": "jab" | "uppercut", "hand": "r" | "l", "result", "dist", "side", "guard", '
              '"shake": false, "smear": false, "crack": true, "dip": false'),
    "guard": (G_FIGHT, "Fists up at the chin, bouncing on the spot.", '"until", "style": "box" | "brawler"'),
    "dodge": (G_FIGHT, "Slips a hit that lands at \"at\".", '"side": "left" | "right" | "back"'),
    "block": (G_FIGHT, "Forearms crossed up in front of the face; the hit at \"at\" pushes them back a little.",
              '"until", "from": who | [x, y]'),
    "stagger": (G_FIGHT, "Rocked back by a hit at \"at\": head snaps back, one stumble step.",
                '"from": who | [x, y], "power", "face"'),
    "knockback": (G_FIGHT, "Knocked back hard at \"at\": a crouched skid with dust.", '"from": who | [x, y], "dist"'),
    "double_take": (G_REACT, "Glances, looks away, then whips back at \"at\" with a shock face and a little hop.",
                    '"target": who | [x, y]'),
    "skate": (G_MOVE, "Skates along a path of points on the ice, leaving skate marks (Winter kit).",
              '"path": [[x, y], ...], "until", "style": "pro" | "wobbly", "trail": false = no marks, "ease_in", '
              '"ease_out"'),
    "laugh": (G_REACT, "Shakes with laughter (Winter kit).", '"until", "big" (1.0; bigger = harder)'),
    "erase": (G_CHANGE, "The end of a limb is rubbed out from then on, with a scratch sound (Living drawings).",
              '"part": "Left Arm" (default) | "Right Arm" | "Left Leg" | "Right Leg"'),
    "flame": (G_CHANGE, "A flame on top of the head grows, shrinks or goes out (plan or beat \"flames\" to start with one).",
              '"to": 0 out | 0.15 a spark | 1 normal | 1.6 bright | 10+ higher than a house, "dur", "sfx"'),
    "flicker": (G_CHANGE, "The head flame dips and comes back.", '"low": 0.25 (of its size), "dur": 0.6'),
    "hat_off": (G_ITEM, "Hats and caps hidden from then on (a head flame then sits on the hair).", ""),
    "hat_on": (G_ITEM, "Hats and caps back on.", ""),
    "extra_arms": (G_CHANGE, "A second pair of arms below the first, and maybe the thing on the back they belong to.",
                   '"pose" [lsw, lra, rsw, rra] | "reach" [[x, y, z], [x, y, z]], "dur", "wrap" 0-1, "drain", '
                   '"rider", "show", "head" [turn, tilt, peek], "items" {"Left Arm": "phone"}'),
    "reappear": (G_SHOW, "Back after hide, quietly: a few sparkles, no flash or hop (appear is the big entrance).", ""),
    "upturned": (G_FALL, "Flung onto something and lying on the back, legs kicking up in the air (dizzy face).",
                 '"x", "y", "z" (what they landed on), "yaw" (180), "face"'),
    "boom": (G_FIGHT, "A shockwave ring and dust on the ground, with a thud (a landing, a slam, a stomp).",
             '"x", "y" (default: where they stand), "radius" (6), "sound": false, "sfx", "gain"'),
    "size": (G_CHANGE, "Grows giant or shrinks, about the feet; \"to\": 1 is normal size again.",
             '"to" (times normal size, default 2), "dur" (0.5), "sfx": false'),
    "fire": (G_CHANGE, "Fire kit: a flame in the right hand (held up to the side), or the whole body on fire.",
             '"state": "orange" | "blue" (hand) | "body" | "body_blue" | "off", "k" size (0.7 hand, 1 body), "dur", '
             '"pose" (a pose, or false = keep the arm down), "sfx": false'),
    "orb": (G_CHANGE, "Promise light: a glowing ball over the head; \"black\" is a dark churning one, \"burst\" a "
                      "shower of gold stars and it's gone.",
            '"state": "glow" | "black" | "off" | "burst", "k" size, "dur", "n" and "radius" (burst), "sfx": false'),
    "hair": (G_CHANGE, "Hair kit: single cartoon hairs boing up on top of the head, one at a time.",
             '"add" (1) or "to" (0-12), "dur", "sound": false'),
    "shave": (G_PAIR, "A buzz cut: clippers over the target's head, clumps of hair fly off, the target ends bald.",
              '"target": who, "until", "item" (clippers), "sound": false'),
    "sidestep": (G_MOVE, "One big step to a spot without turning (sideways, or a half step back).",
                 '"to": [x, y] or "x", "dur" (0.6)'),
    "swap": (G_PAIR, "A body swap: a flash and sparkles on both (swap their \"avatars\" in the next beat).",
             '"with": who'),
    "freeze": (G_CHANGE, "Time stops for them: no breath, drift or settle, colours kept (not stone).",
               '"until" (thaws then), "sound": false'),
    "unfreeze": (G_CHANGE, "Time runs again for someone frozen.", ""),
    "tremble": (G_REACT, "Shaking with fear.", '"until", "amp" (1.0), "face"'),
}
GROUP_ORDER = [G_MOVE, G_FALL, G_REACT, G_SIT, G_ITEM, G_PAIR, G_FIGHT, G_CHANGE, G_SHOW, "Sound",
               "Not described yet"]

LOOPS = {
    "scrub": "Arms scrubbing across the chest.", "headscrub": "Scrubbing over the head.",
    "swat": "Swatting at something with the back arm.", "tantrum": "A full tantrum: rolling torso, pumping arms, kicks.",
    "pinch": "Pinching the own nose shut, a strained jiggle.", "whisper": "Hand cupped at the mouth, head bobbing.",
    "whisper_l": "whisper, with the left hand.", "draw": "Small drawing circles with the right hand.",
    "knock": "Knocking taps.", "knuckles": "Cracking the knuckles.", "beg": "Pleading, hands clasped.",
    "clap": "Clapping.", "shush": "Shushing.", "shush_l": "shush, with the left hand.", "shiver": "Shivering.",
    "talk": "Explaining with both hands, open palms gesturing in turn.",
}

SHOTS = [
    ("at", "When the cut happens.", '"w3", "w3+0.2" or seconds'),
    ("on", "What to frame: a person, several, a prop, or a spot.", '"leo" | ["leo", "mia"] | "prop:<name>" | {"x", "y"}'),
    ("size", "How tight.", '"wide" | "medium" | "close" | "xclose"'),
    ("height", "Camera height (\"raised\" = a gentle 20 deg look down).",
     '"ground" | "chest" | "raised" | "high" | "top" | a number'),
    ("az", "The angle around the subject, in degrees (0 = from the front).", "number"),
    ("world_az", "Read \"az\" as a world direction instead of from the subject's facing.", "true"),
    ("follow", "Follow a walker.", "true or 0-1 (how much)"),
    ("move", "Camera move during the shot.", '"push" (default) | "pull" | "orbit" | "hold"'),
    ("amount", "How far the opening move goes (the measured camera has none unless you set it).",
     "default 0.25 (measured: 0)"),
    ("kick", "A low kick-in at that moment (falls).", '"wN"'),
    ("punch", "A quick punch-in at that moment (reactions).", '"wN", with "punch_amount" (0.13)'),
    ("crash", "A crash push: a fast, speeding-up push into the shock word (0.3 s); cut right after it.",
     '"wN", with "crash_amount" (1.1; measured 0.8)'),
    ("roll", "A slow dutch roll riding on the shot (the measured camera rolls about 1 shot in 3 by itself; "
             "0 = none).", "degrees, e.g. 3 or -4"),
    ("pose_at", "Frame the subject as it stands at that moment, not at the cut.", '"wN"'),
    ("over", "Over-the-shoulder: frame \"on\" past this person's shoulder.",
     '"over": who, "side": "right" | "left", "ots_size" 0.3-0.7, "ots_lateral" (0.9), "ots_height"'),
    ("track", "The camera travels with something that moves (a pet, a ball, a person), and can rise to someone's "
              "reaction at the end.",
     '"creature:<id>" | "prop:<name>" | "actor:<name>", with "az" (from where it faces, then held), "el", "distance", '
     '"lead" (0-0.25 s ahead), "lift", "fov", "reveal": {"at", "until", "who", "end_distance"}'),
    ("fov", "Lens angle in degrees: wide for giant-scale shots.", "a number (the usual lens is about 50)"),
    ("el", "Camera angle up or down in degrees, instead of a \"height\" (+ = above, looking down).", "a number"),
    ("aim", "On a lone prop: the point to aim at, in the prop's own space.", "[x, y, z]"),
    ("cam", "An exact camera; \"on\" still names what the checks look for in the frame.",
     '{"pos": [x, y, z], "look": [x, y, z], "fov": 50}'),
    ("drift", "Camera feel: how fast the shot keeps creeping in after its opening move.",
     "percent per frame, e.g. 0.35 (tools/plan_camfeel.py sets these four)"),
    ("orbit", "Camera feel: degrees the camera swings round during the opening move.", "degrees"),
    ("orbit_drift", "Camera feel: a slow sideways glide after the opening move.", "degrees per frame, e.g. 0.45"),
    ("pan", "Camera feel: degrees of pan during the opening move.", "degrees"),
    ("width", "How much of the frame a group spans.", "0.9 (default)"),
]
SHOT_EXAMPLES = {"over": {"at": "w3", "on": "mia", "over": "leo", "side": "right"},
                 "track": {"at": "w0", "track": "creature:pip", "az": 90, "distance": 4.5,
                           "reveal": {"at": "w4", "until": "w6", "who": "leo"}},
                 "cam": {"at": "w0", "on": "leo", "cam": {"pos": [0, -40, 6], "look": [0, 0, 8], "fov": 50}},
                 "drift": {"at": "w0", "on": "leo", "size": "medium", "move": "push", "drift": 0.35},
                 "orbit_drift": {"at": "w0", "on": "leo", "size": "medium", "move": "hold", "orbit_drift": 0.45}}

BEAT_KEYS = [
    ("text", "The beat's exact script words, in order.", ""),
    ("set", "Where it happens (render/sets.py, sets_school, setlib).", '"school_front"'),
    ("place", "Where everyone starts.", '{"leo": [x, y, yaw]}'),
    ("do", "The actions (see Verbs).", "[...]"),
    ("shots", "Cuts and framing (see Shots); leave out for automatic coverage.", "[...]"),
    ("life", "Extras: walkers and idle groups.",
     '[walkers, groups]; [0, 0] = nobody; "auto" = the set\'s usual crowd, minus any extra whose route would bump '
     'the cast or a creature'),
    ("seed", "The extras' random seed (default: the beat number): reshuffles who walks where without moving the beat.",
     "a number, e.g. 18"),
    ("quiet", "Keeps the beat's own extras when the plan's \"life_min\" (busy town) would add more.", "true"),
    ("look", "A lighting look for this beat.", '"hall_night"'),
    ("sfx", "Sounds at moments.", '[[name, when, gain(, seconds)]]'),
    ("music", "The music changes from this beat on, until another beat changes it: any plan \"music\" value; \"off\" "
              "= silence from here. A crossfade by default, \"fade\": 0 = a hard cut.",
     '"musicbox", or {"to": "upbeat", "at": "w3", "fade": 0, "from": 12.0}'),
    ("fx", "Weather (also once at the plan's top level), and per beat: camera shake, flash, colour tint, vignette, "
           "debris (chunky blocks that burst, bounce and settle).",
     '[{"type": "snow" | "rain", "amount": "light" | "medium", "at", "until"}, '
     '{"type": "shake" | "flash", "at", "until", "amount": "light" | "medium" | "big"}, '
     '{"type": "tint" | "vignette", "at", "until", "color", "amount", "fade"}, '
     '{"type": "debris", "at", "on": who | "pos", "kind": "blocks" | "wood" | "glass" | "stone" | "metal" | "#hex", '
     '"n", "size", "spread", "up", "stay", "sfx", "seed", "ground"}, '
     '{"type": "crack", "at", "on": who | "pos", "size", "stay", "sfx", "seed"} (cracks in the floor); '
     'rain also takes "ripples": true, "seed", "ground"'),
    ("lead", "The beat starts this long before its first word: action before the line.", "seconds, e.g. 1.5"),
    ("faces", "The face each person has at the start of the beat.", '{"mom": "sad_soft"}'),
    ("avatars", "Another avatar for this beat only (a transformation; the extras avoid it too).", '{"noah": "noah_rune"}'),
    ("outfit", "Clothes worn all beat: scarf, boots, skates (lifts the wearer onto the blades) or a woolly hat. Also "
               "at the plan's top level; the beat's wins.", '{"man": ["scarf:#c0392b", "skates"]}'),
    ("hair", "Hair kit state at the start of the beat (each beat starts fresh: carry it into every later beat).",
     '{"jax": {"hairs": 3, "bald": 1, "lie_color": "#7a4a0c"}}'),
    ("lying", "Already lying there on the back, breathing.", '{"mom": [x, y, z, yaw]} (z 2.5 = on a bed)'),
    ("elevated", "Stands this many studs up all beat (a 2nd-floor window, a balcony).", '{"theo": 11.25}'),
    ("aura", "A glowing energy field around someone; it can flare up and die down on words.",
     '{"leo": "rage" | "calm" | "gold" | "dark" | "toxic" | "ice" | "#hex"} or {"leo": {"color", "at", "until", '
     '"fade": 0.25}}'),
    ("fade_out", "The beat's last seconds sink to black (done on the finished frames).", "seconds, e.g. 0.9"),
    ("fade_in", "The beat comes up from black, optionally after a wait.", "seconds, or [wait, seconds], e.g. [0.4, 0.6]"),
    ("lightshow", "The set's own lamps: flicker, go off, or pulse red like an alarm.",
     '[{"kind": "flicker", "at", "until", "depth"}, {"kind": "off", "level": 0.2}, '
     '{"kind": "alarm", "pos": [[x, y, z], ...], "energy", "rate"}]'),
    ("lights", "Extra plain lamps this beat, to light a spot the set's own lamps don't reach (a palm on a dark wall).",
     '[{"pos": [x, y, z], "energy": 600, "color": "#ffd9a0", "radius": 1.0, "shadow": true, "at", "until"}]'),
    ("confetti", "Paper bits flutter down over an area.", '[{"at", "area": [x0, y0, x1, y1], "z", "n", "dur", "colors"}]'),
    ("fireworks", "Sky bursts with a rising streak before each (trail 0 = a burst ON something).",
     '[[x, y, z, at, colour ("red"), radius (9), trail (0.35)]]'),
    ("touch_ok", "Touching on purpose, so `check --through` lists it instead of calling it a problem.",
     '{"kai~nia": "they hug"}'),
    ("cam_floor", "Cameras may go below this height (a town far below the set's floor).", "a number, e.g. -84"),
    ("signs", "Floating signs, or screen signs drawn on the frame (\"screen\": nothing in the set can hide or crop them).",
     '[{"text", "over": who | "pos", "show", "hide", "color", "size", "yaw", "follow", '
     '"screen": true | "top" | "middle" | "bottom" | [u, v], "lift"}]'),
    ("props", "Props: from the library, or simple boxes.",
     '[{"prop": "cookie_jar", "on": "dining_table" | "pos", "yaw", "scale", "show", "hide", "path", "trail", "spin", "time"}]'),
    ("not_shown", "Waive a picture-check word on this beat (it's named but deliberately not shown).", '{"word": "why"}'),
    ("followers", "A line or crowd that follows a leader.", '[{"leader", "n", "cols", "gap", "row", "back"}]'),
    ("contacts", "Intended touching (holding hands), so the check doesn't call it a collision.", '[[a, b, from, to]]'),
    ("frames", "An invisible box to frame with \"prop:<name>\" (aerials).", '[{"name", "pos", "size"}]'),
    ("turkeys", "Creatures a person can turn into (with turkey / unturkey).", '[{"id", "kind", ...}]'),
    ("sparkles", "Sparkle bursts.", "[...]"), ("puffs", "Smoke puffs.", "[...]"), ("ripples", "Water ripples.", "[...]"),
    ("perch", "People standing up high.", '{who: z}'),
    ("in_fist", "Someone held in a giant's fist.", '{who: {"id", "from", "until"}}'),
    ("girth", "Belly size at the start of the beat.", '{who: 0-2}'),
    ("flying", "People already in the air at the start of the beat.", '{who: h}'),
    ("bugs", "Bug stage at the start of the beat.", '{who: 1-3}'),
    ("stone", "Stone level at the start of the beat.", '{who: 0-1}'),
    ("faded", "See-through at the start of the beat.", '{who: 0-1}'),
    ("grey", "Drained of colour at the start of the beat.", '{who: 0-1}'),
    ("world_grey", "The set, props, extras and sky drained of colour (the cast keep theirs).",
     '1 | [["w3", 0, 1.5]] (colour floods back) | [0, ["w5", 1, 2]] (drains)'),
    ("body", "Body kit state at the start of the beat.", '{who: {"buff": -1..1, "pants": 1, "abs": 1, "balloons": n}}'),
    ("gusts", "Wind gusts.", '[{"at", "pos", "dir", "dur", "width", "len", "n", "leaves", "toward"}]'),
    ("chain", "People hanging from each other's ankles.", '[top, ..., bottom] or {"order", "anchor", ...}'),
    ("swing", "Swings the beat's \"chain\" of people at moments.", '[{"at", "swing" (degrees), "dur" (0.8), "dir"}]'),
    ("tether", "A rope between two things that can snap.", '{"from", "to", "len", "snap", "thick"}'),
    ("parked_bus", "A parked school bus.", '{"pos", "yaw", "door", "honk", "leave"}'),
    ("bus", "A school bus passes behind (school_front).", '"w2"'),
    ("bus_dir", "Which way the passing \"bus\" drives.", "1 (default) | -1"),
    ("bus_y", "The passing bus's lane.", "-9.5 (default)"),
    ("bus_speed", "The passing bus's speed.", "studs per second, 42 (default)"),
    ("caption_y", "This beat's spoken captions move up or down, off a face or a sign.",
     "0.1-0.92 of the frame height (default 0.61); the watermark sits at about 0.77-0.8"),
    ("sun_az", "The sun comes from this direction this beat, so a shot against the sun keeps faces lit.", "degrees"),
    ("dof", "Background blur this beat.", "-1 = none, >0 = that f-stop (--dof wins)"),
    ("frozen", "Stopped in time all beat (verb unfreeze lets go).", '["mom"]'),
    ("mirror", "The bedroom mirrors are empty dark glass this beat (also plan-wide).", '"dark"'),
    ("flames", "Head flames this size at the start of the beat.", '{"grandma": 0.3}'),
    ("flames_all", "Everyone's head flame size this beat, instead of the plan's \"flames\".", "1.0"),
    ("splashes", "Water splashes.", "[[x, y, z, at, size]]"),
]
# the keys of one creature in a beat's "turkeys" list (plan_story.add_turkeys and _clock_rig)
CREATURE_KEYS = [
    ("id", "Its name: for turkey / unturkey, \"track\" shots, watch and \"on\" in shots.", '"pip"'),
    ("style", "What it is (see Creature styles below, and Assets > Creatures).", '"mouse" | "cat:orange:sit" | ...'),
    ("at", "Where it starts, or the person whose spot it takes.", '[x, y, yaw] | "leo"'),
    ("show", "Hidden until then.", '"w3"'), ("hide", "Gone from then on.", '"w9"'),
    ("walk", "Walks to spots at moments.", '[["w4", x, y], ...]'),
    ("speed", "Walking speed.", "studs a second (5.5)"),
    ("waddle", "How much it rocks side to side as it walks (0 = a giant's straight, heavy walk).", "1.0 (0-1)"),
    ("bob", "How much it bounces with each step.", "1.0 (0 = glides)"),
    ("pecks", "Pecks at the ground (turkeys, chickens, pigeons).", '["w12"]'),
    ("scale", "Size (x normal).", "1.0"),
    ("z", "Height it stands at.", "studs"),
    ("trail", "Glued to a person's path (the person who poofed into it).", '"leo"'),
    ("ahead", "With \"trail\": carried in the arms this far in front of them.", "studs"),
    ("touch", "Meant to touch that person (a bug landing on an arm), so it isn't a collision.", '"theo"'),
    ("solid", "Never hidden automatically as something blocking the lens (a big Queen).", "true"),
    ("shake", "Rattles and wobbles between cues.", '[["w2", "w6"]]'),
    ("z_keys", "Rises or sinks (out of the sand, a dive).", '[["w3", -9], ["w5", 0]]'),
    ("z_ease", "\"in\": falls from the sky, speeding up.", '"in"'),
    ("hover", "A buzzing bob for fliers.", "0.3"),
    ("scale_keys", "Shrinks or grows (x \"scale\").", '[["w9", 1], ["w11", 0.2]]'),
    ("pitch_keys", "Tips the whole creature about its feet (+ = forward): a giant sits up, or trips flat.",
     '[["w3", -85], ["w5", 0]]'),
    ("yaw_keys", "Turns it (overrides the walk heading while keyed).", '[["w2", 90], ["w3", 0]]'),
    ("fall_ease", "false: a big tip doesn't speed up like a topple.", "false"),
    ("talk", "Jaw or mouth flaps in these windows (fish, donkey, the drawings).", '[["w3", "w9"]]'),
    ("acts", "The donkey's cues: walk, run, plod, slide, crawl, slip, splat, stand, sit, rear, shake, hop, stomp, point, "
             "turn, look, face (moves/donkey_moves.py).", '[["w2", "walk", x, y], ...]'),
    ("hands_keys", "Clock Man: the face's hands spin clockwise to land on a time (+ extra turns).",
     '[["w3", "12:00"], ["w5", "7:40", 2]]'),
    ("dial_keys", "Clock Man: the dial colour.", '[["w3", "plain" | "red" | "white"]]'),
    ("eye_keys", "Clock Man: the eyes.", '[["w3", "amber" | "red" | "off"]]'),
    ("door_keys", "Clock Man: the belly door opens (degrees), with a creak.", '[["w3", 100]]'),
    ("pendulum_keys", "Clock Man: how far the pendulum swings.", '[["w3", 20], ["w8", 0]]'),
    ("kid_keys", "Clock Man: the kid inside shows or hides.", '[["w3", true]]'),
    ("pound", "Clock Man: the kid's fists pound on the glass, with knocks.", '[["w3", "w6"]]'),
    ("reach_keys", "Clock Man: the arm reaches out (0-1).", '[["w3", 1], ["w6", 0]]'),
    ("sfx", "false: no automatic Clock Man sounds.", "false"),
]
# creature styles that take keys of their own (the rest: Assets > Creatures)
CREATURE_STYLES = [
    ("fish", "A fish; its tail always wags, \"talk\" flaps its jaw. Scale 0.5-0.8 small, 3-4 a giant talking one.",
     '"fish[:blue|:pink|:gold][:crown]"'),
    ("donkey", "A donkey that acts from its \"acts\" list and talks in its \"talk\" windows; shots can be \"on\" its id.",
     '"donkey[:scarf][:snow]"'),
    ("doodle_dog", "A living drawing: mouth in the \"talk\" windows, legs while it travels.", '"doodle_dog[:pee]"'),
    ("stickman", "A living drawing.", '"stickman[:0..3|:roll]"'),
    ("dragon", "A living drawing.", '"dragon[:cry]"'),
    ("potato_cat", "A living drawing.", '"potato_cat[:scream]"'),
    ("pigeon:hat", "A pigeon in a little top hat.", '"pigeon:hat"'),
    ("clock_man", "Clock Man: takes the clock keys above (hands, dial, eyes, door, pendulum, kid, pound, reach).",
     '"clock_man[:reach][:red][:frozen][:kid][:grip][:arm][:open]"'),
]
TOP_KEYS = [
    ("cast", "Who's in it: role -> avatar.", '{"leo": "red"}'),
    ("beats", "The beats, in order.", "[...]"),
    ("fx", "Weather for every beat.", '[{"type": "snow"}]'),
    ("scales", "Bigger or smaller people.", '{"bea": 0.8}'),
    ("pits", "Holes in the floor.", "[...]"),
    ("captions", "How the spoken words show.", '"word" (default) | "group" | "caps_top" | "lower_mid"'),
    ("caption_color", "The spoken-word captions in this colour instead of white (also in settings.json).", '"#FFE600"'),
    ("highlights", "These spoken words in capitals, a size up, in colour.", '{"gold": [words], "red": [words]}'),
    ("grade", "The colour grade on the finished frames.", '"vivid" (default) | "rich" (darker, more saturated) | "none"'),
    ("music", "The music (also in settings.json).",
     '"library" (default) | "bed" | "upbeat" | "musicbox" | "off" | a track path'),
    ("music_db", "How far under the voice the music sits (also in settings.json).", '21 (default) | "off"'),
    ("loudness", "The final loudness pass: dynamic skips the compressor so whispers and shouts keep their contrast "
                 "(also in settings.json).", '"standard" (default) | "dynamic"'),
    ("watermark", "Channel name, small, low in the frame (also in settings.json; \"\" = off).", '"@mychannel"'),
    ("face_set", "Faces from assets/generated/faces_<name>/ first (a character's own faces folder still wins).",
     '"<name>"'),
    ("face_rest", "The face whenever no expression is keyed (actor or avatar name).", '{"red": "smug"}'),
    ("camera", "The measured camera: a steady dolly-in that never stops, a normal lens, a slow dutch roll on about "
               "1 shot in 3 (tuned on 1,448 shots of the most-viewed Shorts).", '"measured" | "classic" (default)'),
    ("anim_style", "Smooth timing: Roblox Studio timing instead of our snappy one.", '"smooth"'),
    ("walk_style", "Longer strides, arms swinging wider (with or without smooth timing).", '"big"'),
    ("group_sizes", "Busy town: standing extras in little groups chatting, not singles.", "[2, 3]"),
    ("life", "Extras for every beat that doesn't set its own.", '[walkers, groups] | "auto"'),
    ("life_min", "Busy town: at least this many extras in every beat (a beat's \"quiet\": true opts out).",
     "[walkers, groups]"),
    ("belly", "false: sinking doesn't grow a belly.", "false"),
    ("outfit", "Clothes worn in every beat (a beat's own outfit wins).", '{"man": ["scarf:#c0392b", "boots"]}'),
    ("stable_background", "Less flicker from frame to frame, for busy or detailed backgrounds.", "true"),
    ("hook", "The rule as a big banner at the top through the first beat.",
     '"NOBODY CAN LIE" or {"text", "until": "w6" | seconds, "color"}'),
    ("mirror", "The bedroom mirrors are empty dark glass in every beat.", '"dark"'),
    ("flames", "Everyone has a flame on top of the head, this size (verbs flame / flicker change it).", "1.0"),
]
# lighting looks (bounce/render/sets.py LOOKS): a beat's "look", or a set's own; the names come from the code
LOOK_WHAT = {
    "day": "Daylight: a warm sun, blue-violet shade, a little haze far out.",
    "night": "Moonlit: dark navy shade, bright colours, the background blurred.",
    "interior": "Pastel and bright, with soft light.",
    "hall": "School indoors: bright, even ceiling light and clean whites.",
    "hall_night": "School after hours: lights off, moonlight through the windows, exit signs.",
    "room": "A bedroom: a warm lamp plus daylight from the window.",
    "cozy": "The living room: warm tree lights and the fireplace.",
    "room_night": "Bedrooms at night: moonlight, with a lamp or a screen as the warm light.",
    "kitchen_night": "The kitchen at night: pendant lamps low, cool light from the window.",
    "cozy_night": "The living room at night: the tree and the fire carry the light.",
    "cabin": "Indoors by the fire at night.",
    "dawn": "Dawn: a pink sky low down, blue higher up, a soft peach sun.",
    "golden": "Golden hour: a low gold sun and long shadows under a sky that's still blue. Warm, not \"night is "
              "coming\".",
    "dusk": "Sunset: an orange-pink sky, a low warm sun, long shadows. Night is close.",
    "gold": "A warm gold glow over everything: a promise kept, a wish come true.",
    "storm": "A slate overcast sky, cold soft light, thick haze: storms, bad news, a scary turn.",
    "spring": "Spring: warm, saturated and a little brighter.",
    "winter": "A crisp snowy morning: a low sun, cold shadows, a pale sky.",
    "winter_dusk": "The snowy scenes at sunset.",
    "underwater": "The river bed: everything sinks into blue, soft light from above.",
    "sky_high": "Above the clouds: brighter, cooler blue, a white sun.",
    "aerial": "Daylight for high aerial shots: no haze, no blur.",
    "night_sky": "High over the town at midnight: navy sky with stars, cold moonlight from above.",
    "town_night": "The town's streets at midnight: stars and moonlight, the haze pushed far out.",
    "xmas_night": "A snowy Christmas Eve: deep blue sky, bright moon on the snow, warm lamps.",
    "forest": "A moonlit forest at night: warm firelight, a very dark teal haze.",
    "library": "A spooky grand library: dark and warm, glowing lanterns.",
    "fog": "Soft daylight where everything far away sinks into pale fog (the treetops).",
    "fogfloor": "Under the fog: dim blue-grey gloom and a thick close haze.",
    "tower": "Inside a stone tower: cool window light.",
    "neon": "A neon city at night: a blue-purple sky, coloured neon carries the light.",
    "neon_room": "Inside at night: a dim warm lamp, neon spilling through the window, faces still readable.",
    "purple_storm": "A storm-purple sky over the neon city.",
    "city_dusk": "A big city at golden hour: warm glass towers, everything bright and readable.",
    "academy_sunset": "The academy at golden hour: honey light, violet shadows, clear faces.",
    "cavern": "A cave: dark blue rock, coloured glow from the pipes, faces readable.",
    "black": "Pitch black: no sky and no fill light, only the set's own lamps.",
}

SETS_PY = os.path.join(ROOT, "bounce", "render", "sets.py")
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")


def look_names():
    """Every look in sets.py LOOKS, in the order they're written."""
    src = _read(SETS_PY)
    first = src[src.index("LOOKS = {"):]
    first = first[:first.index("\n}\n")]
    out = re.findall(r'(?m)^    "([a-z_]+)": dict\(', first)
    for n in re.findall(r'(?m)^LOOKS\["([a-z_]+)"\]\s*=', src):
        if n not in out:
            out.append(n)
    return out


def set_looks():
    """set name -> the look it gets when a beat sets none (sets.look_for, without Blender)."""
    import ast
    src = _read(SETS_PY)
    m = re.search(r"(?ms)^SET_LOOK = (\{.*?\})\n", src)
    fixed = ast.literal_eval(m.group(1)) if m else {}
    try:
        sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))
        import setinfo
        names = set(setinfo.SETS)
    except Exception:
        names = set()
    names |= set(fixed) | {os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(SETLIB, "*.json"))}
    out = {}
    for n in sorted(names):
        look = fixed.get(n)
        if look is None:
            look = "night" if n.endswith("night") else "day"
            jp = os.path.join(SETLIB, n + ".json")
            if os.path.exists(jp):
                try:
                    look = json.loads(_read(jp)).get("look", look)
                except ValueError:
                    pass
        out[n] = look if isinstance(look, str) else (look or {}).get("base", "day")
    return out


# ---------------------------------------------------------------- the drift check
# Where the engine reads plan.json, and the variable each file calls a beat / the plan / a shot / a creature in.
# A key read there that has no entry above is "undocumented": the Health page shows it, and
# `python tools/moves.py --check` fails. If a file renames its variable, update the pattern here.
_T = os.path.join(ROOT, "bounce", "tools")
READS = {
    "beat": [(os.path.join(_T, "plan_story.py"), "b"), (os.path.join(_T, "story_render.py"), "bt"),
             (os.path.join(_T, "clip_check.py"), r"beats\[i\]")],
    "plan": [(os.path.join(_T, "plan_story.py"), r"plan\.p"), (os.path.join(_T, "story_render.py"), "plan_cfg"),
             (os.path.join(_T, "story_render.py"), r"open\(_pp, encoding=\"utf8\"\)\)"),
             (os.path.join(ROOT, "audio_tools", "mix.py"), r"open\(p, encoding='utf-8-sig'\)\)")],
    "shot": [(os.path.join(_T, "plan_story.py"), "sh"), (os.path.join(ROOT, "bounce", "camera", "tracking.py"), "spec")],
    "creature": [(os.path.join(_T, "plan_story.py"), "tk")],
}


def _keys_read(path, var):
    src = _read(path)
    out = set()
    for pat in (r'\b%s\.get\(["\']([a-z_]+)["\']', r'\b%s\[["\']([a-z_]+)["\']\]', r'["\']([a-z_]+)["\'] in %s\b'):
        out |= set(re.findall(pat % var, src))
    for tup in re.findall(r'for \w+ in \(([^)]*)\) if \w+ in %s\b' % var, src):   # {k: sh[k] for k in ("fov", ...) if k in sh}
        out |= set(re.findall(r'"([a-z_]+)"', tup))
    return out


def code_keys(kind):
    out = set()
    for path, var in READS[kind]:
        if os.path.exists(path):
            out |= _keys_read(path, var)
    return sorted(k for k in out if not k.startswith("_"))      # "_wt": the engine's own working keys


FACES = os.path.join(ROOT, "assets", "generated", "faces")


def _folder_sig(d):
    """The pictures in a folder, by name and contents: two folders with the same signature are the same drawings."""
    import hashlib
    h = hashlib.sha1()
    for f in sorted(os.listdir(d)):
        if f.lower().endswith((".png", ".jpg")):
            h.update(f.encode("utf8"))
            with open(os.path.join(d, f), "rb") as fh:
                h.update(hashlib.sha1(fh.read()).digest())
    return h.hexdigest()


def _copied_from(name):
    """The face folder a character's recipe (avatars_classic/<name>.json "faces") copies into its own faces/, or None.
    build_avatar.py adds the ears' pink to the copies, so they never match the source byte for byte."""
    try:
        with open(os.path.join(ROOT, "avatars_classic", name + ".json"), encoding="utf-8-sig") as f:
            src = json.load(f).get("faces")
    except (OSError, ValueError):
        return None
    return os.path.normcase(os.path.normpath(os.path.join(ROOT, src))) if isinstance(src, str) else None


def face_styles():
    """The other drawings of the faces, each once: [dict(key, label, dir, set, character)]. set = the plan
    "face_set" name that picks it, character = the character whose own faces/ folder it is (either can be None).
    A character's own folder that holds the same pictures as the face set of that name (shadow) is one
    entry, not two."""
    out = [dict(key="set:" + os.path.basename(d)[6:], set=os.path.basename(d)[6:], character=None, dir=d)
           for d in sorted(glob.glob(FACES + "_*")) if os.path.isdir(d)]
    for d in sorted(glob.glob(os.path.join(ROOT, "assets", "avatars_classic", "*", "faces"))):
        c = os.path.basename(os.path.dirname(d))
        twin = next((s for s in out if _copied_from(c) == os.path.normcase(s["dir"])
                     or (s["set"] == c and _folder_sig(s["dir"]) == _folder_sig(d))), None)
        if twin:
            twin["character"] = c
        else:
            out.append(dict(key="char:" + c, set=None, character=c, dir=d))
    for s in out:
        s["label"] = ("%s's own faces (also the \"%s\" face set)" % (s["character"], s["set"]) if s["set"] and s["character"]
                      else "%s's own faces" % s["character"] if s["character"] else 'face set "%s"' % s["set"])
    return out


def _face_names(d):
    return {os.path.splitext(f)[0] for f in os.listdir(d) if f.lower().endswith((".png", ".jpg"))} if os.path.isdir(d) else set()


def undocumented():
    """What the engine reads (or offers) that this page doesn't describe: {"verbs": [...], "beat": [...], ...}."""
    def named(rows):
        return {r[0] for r in rows}

    def quoted(rows):                                 # "side", "ots_size", ... written inside another entry's options
        return {q for r in rows for q in re.findall(r'"([a-z_]+)"', r[2])}
    shots = named(SHOTS) | quoted(SHOTS) | {"track"}
    return dict(
        verbs=[v for v in code_verbs() if v not in VERBS],
        beat=[k for k in code_keys("beat") if k not in named(BEAT_KEYS)],
        plan=[k for k in code_keys("plan") if k not in named(TOP_KEYS)],
        shots=[k for k in code_keys("shot") if k not in shots],
        creature=[k for k in code_keys("creature") if k not in named(CREATURE_KEYS)],
        looks=[n for n in look_names() if n not in LOOK_WHAT],
        # a face only one style has: it works for that character / face set and nowhere else, and isn't listed
        faces=sorted("%s (%s)" % (n, s["label"]) for s in face_styles() for n in _face_names(s["dir"]) - _face_names(FACES)))


def _read(p):
    with open(p, encoding="utf8") as f:
        return f.read()


def code_verbs():
    """Verb names in plan_story's dispatch, in the order the code checks them."""
    out = []
    for m in re.finditer(r'(?m)^\s*(?:el)?if verb (?:==|in) (.+?):', _read(PLAN_STORY)):
        cond = m.group(1).split(" and ")[0]          # 'verb == "pose" and d.get("snap")': only "pose"
        for v in re.findall(r'"([a-z_]+)"', cond):
            if v not in out:
                out.append(v)
    return out


def loop_kinds():
    src = _read(ACT)
    body = src[src.index("def loop("):]
    out = []
    for m in re.finditer(r'kind (?:==|in) (\([^)]*\)|"[a-z_]+")', body):
        for v in re.findall(r'"([a-z_]+)"', m.group(1)):
            if v not in out:
                out.append(v)
    return out


def _example(lines):
    """A typical, short real line: the most common key set, then the shortest."""
    keys = collections.Counter(tuple(sorted(d)) for d, _ in lines)
    common = keys.most_common(1)[0][0]
    pick = [x for x in lines if tuple(sorted(x[0])) == common] or lines
    return min(pick, key=lambda x: len(json.dumps(x[0])))


def catalog(pose_names=(), face_names=()):
    uses = collections.defaultdict(list)            # verb -> [(action, (video, beat))]
    pose_use, face_use, loop_use, shot_use, beat_use = (collections.defaultdict(list) for _ in range(5))
    for p in sorted(glob.glob(PLANS)):
        name = os.path.basename(os.path.dirname(p))
        try:
            plan = json.loads(_read(p))
        except ValueError:
            continue
        for bi, b in enumerate(plan.get("beats", [])):
            for k in b:
                beat_use[k].append(({k: b[k]}, (name, bi)))
            for d in b.get("do", []):
                v = d.get("do")
                uses[v].append((d, (name, bi)))
                if v == "pose" and isinstance(d.get("pose"), str):
                    pose_use[d["pose"]].append((d, (name, bi)))
                if v == "loop":
                    loop_use[d.get("kind", "scrub")].append((d, (name, bi)))
                if d.get("face"):
                    face_use[d["face"]].append((d, (name, bi)))
            for s in b.get("shots", []):
                for k in s:
                    shot_use[k].append((s, (name, bi)))

    def used(lines):
        vids = collections.Counter(n for _, (n, _b) in lines)
        return dict(count=len(lines), videos=[n for n, _ in vids.most_common()])

    def ex(lines):
        if not lines:
            return None
        d, (n, bi) = _example(lines)
        return dict(json=d, video=n, beat=bi)

    verbs = []
    for v in code_verbs():
        g, what, opts = VERBS.get(v, ("Not described yet", "", ""))
        verbs.append(dict(name=v, group=g, what=what, opts=opts, example=ex(uses.get(v, [])), **used(uses.get(v, []))))
    verbs.sort(key=lambda x: (GROUP_ORDER.index(x["group"]) if x["group"] in GROUP_ORDER else 99,))
    poses = [dict(name=n, example=ex(pose_use.get(n, [])), **used(pose_use.get(n, []))) for n in pose_names]
    loops = [dict(name=k, what=LOOPS.get(k, ""), example=ex(loop_use.get(k, [])), **used(loop_use.get(k, [])))
             for k in loop_kinds()]
    faces = [dict(name=f, **used(face_use.get(f, []))) for f in face_names]
    def shot_ex(k, lines):
        """Every shot has at/on/size/height/az, so show a line where THIS option has a less usual value."""
        vals = collections.Counter(json.dumps(s[k]) for s, _ in lines)
        top = vals.most_common(1)[0][0] if vals else None
        rare = [x for x in lines if json.dumps(x[0][k]) != top]
        if k == "on":                                # framing several people or a prop is the interesting part
            rare = [x for x in lines if (isinstance(x[0][k], list) and len(x[0][k]) > 1)
                    or (isinstance(x[0][k], str) and x[0][k].startswith("prop:"))] or rare
        return ex(rare or lines)

    shots = []
    for k, what, opts in SHOTS:
        e = shot_ex(k, shot_use[k]) if shot_use.get(k) else None
        if e is None and k in SHOT_EXAMPLES:
            e = dict(json=SHOT_EXAMPLES[k], video=None, beat=None)
        shots.append(dict(name=k, what=what, opts=opts, example=e, **used(shot_use.get(k, []))))
    beat = [dict(name=k, what=what, opts=opts, **used(beat_use.get(k, []))) for k, what, opts in BEAT_KEYS]
    known = {k for k, _w, _o in BEAT_KEYS}
    beat += [dict(name=k, what="", opts="", **used(v)) for k, v in sorted(beat_use.items()) if k not in known]
    top_use = collections.defaultdict(list)
    look_use = collections.defaultdict(list)
    for p in sorted(glob.glob(PLANS)):
        name = os.path.basename(os.path.dirname(p))
        try:
            plan = json.loads(_read(p))
        except ValueError:
            continue
        for k in plan:
            top_use[k].append(({k: plan[k]}, (name, None)))
        for bi, b in enumerate(plan.get("beats", [])):
            if isinstance(b.get("look"), str):
                look_use[b["look"]].append(({"look": b["look"]}, (name, bi)))
    top = [dict(name=k, what=w, opts=o, **used(top_use.get(k, []))) for k, w, o in TOP_KEYS]
    creature_use = collections.defaultdict(list)
    for d, (n, bi) in beat_use.get("turkeys", []):
        for tk in d["turkeys"] if isinstance(d["turkeys"], list) else []:
            for k in tk:
                creature_use[k].append((tk, (n, bi)))
    creature = [dict(name=k, what=w, opts=o, **used(creature_use.get(k, []))) for k, w, o in CREATURE_KEYS]
    styles = [dict(name=k, what=w, opts=o) for k, w, o in CREATURE_STYLES]
    by_set = set_looks()
    looks = []
    for n in look_names():
        sets_ = sorted(s for s, lk in by_set.items() if lk == n)
        looks.append(dict(name=n, what=LOOK_WHAT.get(n, ""), sets=sets_,
                          opts=("Default on: " + ", ".join(sets_)) if sets_ else "No set uses it by default.",
                          example=dict(json={"look": n}, video=None, beat=None), **used(look_use.get(n, []))))
    return dict(verbs=verbs, groups=GROUP_ORDER, poses=poses, loops=loops, faces=faces, shots=shots, beat=beat, top=top,
                creature=creature, styles=styles, looks=looks, undocumented=undocumented(),
                timing='"at" / "until": "wN" = the start of the beat\'s N-th word (0-based), "wN+0.3" / "wN-0.2" '
                       'offsets, or seconds from the beat start.')


if __name__ == "__main__":
    # python tools/moves.py            counts, and anything the engine reads that this page doesn't describe
    # python tools/moves.py --check    the same, but exits 1 when something is undescribed (for scripts and CI)
    c = catalog()
    print(len(c["verbs"]), "verbs,", sum(1 for v in c["verbs"] if v["count"]), "used;",
          len(c["loops"]), "loops;", len(c["shots"]), "shot options;", len(c["beat"]), "beat keys;",
          len(c["top"]), "plan keys;", len(c["creature"]), "creature keys;", len(c["looks"]), "looks")
    gaps = c["undocumented"]
    for kind, names in gaps.items():
        for n in names:
            print("not described yet (%s): %s" % (kind, n))
    if not any(gaps.values()):
        print("Every verb, key and look the engine reads is described.")
    elif "--check" in sys.argv:
        sys.exit(1)
