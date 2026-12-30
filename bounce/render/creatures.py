"""Bug creatures for the cooties story (2026-11-19): chunky Roblox-style bugs built from bevelled parts.

Styles (all face +y at yaw 0, base at z = 0, kid-sized so `scale` sets the size the same way turkeys do):
  beetle      a kid turned into a beetle: green shell, big cartoon eyes      ("beetle:#ef4444" adds a cap in that colour)
  ladybug     red shell with black dots                                       ("ladybug:sash" adds the mayor's sash)
  firefly     dark body, glowing yellow tail, flapping wings (fly it with "z")
  cat         a round cartoon cat; "cat:grey", "cat:tabby", "cat:#94745e", ":sit", ":stand", ":angry"; trots on a path
  cootie      the small cootie bug that spreads it (green, big eyes); scale 0.3-0.5 for swarms
  queen       the Cootie Queen: crowned, angry face, purple-spotted, big wings; use scale 3.5-4.5
              ("queen[:open][:sleep][:blanket]": gulping/yawning mouth, eyes shut, tucked under Leo's quilt;
              the Bedbug Queen is scale 2.0 indoors: ~8 tall, the size of a car)
  dog         a friendly brown dog with floppy ears and a red collar (scale 0.8); "dog:talk" = mouth wide open
              (swap it in and out to talk), "dog:#hex" = coat; "dog:lie", "dog:buff", "dog:plank"
  chicken     a chunky hen, kid-sized at scale 1 ("chicken[:white|brown|black][:angry][:rooster]"); 0.4-0.6 = farm size
  mouse       a round cartoon mouse on all fours ("mouse[:grey|brown|white][:angry][:stand]"); stand = up on its hind
              legs, kid-sized at scale 1; 0.15-0.25 = a real house mouse
  bunny       a round cartoon bunny sitting up, cotton tail ("bunny[:white|brown|grey|black][:angry][:stand][:lop]");
              stand = on its hind legs (a kid turned bunny), lop = floppy ears; 0.25-0.35 = a real rabbit
  gatekeeper  the maze's stone giant ("gatekeeper[:reach|:wide|:brace][:red][:v2]"; :v2 = built of maze-wall
              brick with glowing mortar, 2026-12-28); use scale 3.5-4.5
  monster     a person turned monster ("monster[:#hex][:down|up|reach|point][:amber|red|green|blue][:calm]"): hunched,
              huge shoulders, glowing slit eyes, tusks, horns; body a dark shade of #hex (the person's colour) with
              stripes in the real colour. ~7.6 tall, 7 wide at scale 1 (scale 1-1.3 next to kids)
  clock_man   the bedtime giant: a walking grandfather clock (a hollow belly behind a hinged glass door, a big
              clock-face hood, keyhole eyes, thin iron arms with clock-hand claws)
              ("clock_man[:reach|:grip][:red][:frozen][:open][:kid]": red = hunting, face glows red; frozen = 7:40,
              eyes out; open = belly door open; kid = Theo trapped inside); ~8.6 tall, scale <= 1.05 indoors.
              "clock_man:arm[:red][:grip]" = ONE arm along +y from the origin (a hand out of a clock).
              Rig keys (plan.json turkeys): hands_keys, door_keys, pendulum_keys, eye_keys, kid_keys, pound, reach_keys

  giant      the hungry giant ("giant[:grab|:lift][:open][:tape][:frozen][:sleep][:cry]"); about 9 tall at scale 1
             (sleep = eyes shut, calm brows; cry = eyes squeezed, sad brows, wailing mouth, streams of tears)
             "giant:old_year[:pinch|:carry|:fist][:down][:empty]" = the Old Year (see old_year()): robe,
             beard, "2026" sash, hourglass; ~9.3 tall at scale 1, used at ~14

  board      a person turned into a board ("board[:surf|snow|skate|keys|plank][:mustache][:cap][:flat][:sad]");
             upright surf/snow/plank ~3.2-3.6 tall, skate/keys lie low; worried face on the front (+y)
  present    a person turned into a wrapped present ("present[:red|blue|green|purple|pink|orange][:open][:hat][:holes]");
             holes = a real gift box with air holes, no face (a puppy box); "shake" rattles it
  moon_face  the Man in the Moon ("moon_face[:smug|open|grin|pout][:people][:level][:bright|:dim|:glow=t/v,..]"): a glowing
             pale-gold ball with craters and a big carved face on +y. 40 studs across at scale 1, base at z = 0 (centre
             at z + 20 x scale). Sky: scale 1, ~120 behind the action, z ~35 (centre ~55). Yard: scale 0.24 (~9.6 across).
             open = dark O mouth + puffed cheeks (breathing in); grin = wide toothy grin; pout = lip out, brows down.
             Glow = emission level: 2 normal, :bright 3 (a catch), :dim 1 (pout / yard); glow=0/2,2.7/3.2,3.3/2 keys it
             (t in seconds from the video start, level). people = 16 tiny blocky people stuck round the face's edge.
             The face looks ~16 deg down (for cameras below it); level = face on the equator (the yard moon).
             Use "solid": true (movers' hide box is kid-sized) and frame it with box subjects, never spot/close on it.
  From samjennings975-oss's fork:
  fish       a cartoon fish, "fish[:blue|:pink|:gold][:crown]"; scale 0.5-0.8 small, 3-4 for the giant talking one.
             It wags its tail all the time; the beat "turkeys" entry "talk": [["w3", "w9"]] flaps its jaw
  donkey     a talking donkey on joints ("donkey[:scarf][:snow]"); its beat "acts" say what it does
             (moves/donkey_moves.py), and shots can be "on" its id
  doodle_dog, stickman, dragon, potato_cat   living drawings (render/doodles.py: options, talk and move pivots)
  From ypv6wbr4mt-a11y's fork (their One Key aliens; static, no moving parts):
  moss_bear     a shaggy green moss bear with mushrooms, flowers and a tiny chef hat; ~7.4 tall
  paper_moth    a moth with folded letter-paper wings, stamps and airmail stripes; ~5.8 tall, ~9 wide
  glass_tiger   an icy, glowing glass tiger with burning eyes; ~6.5 long, ~4.5 tall
  storm_jelly   a thundercloud jellyfish: glowing dome, lightning, tentacles; ~8.5 tall (float it with "z" / "hover")
  magnet_giant  a steel giant with two red horseshoe magnets for fists; ~9 tall
  From the fork review round 2 (2026-12-25):
  trex          a green T. rex: big head, teeth, tiny arms ("trex:open" = jaw open); ~7.4 tall, scale 2-3 (negro0935)
  stego         a Stegosaurus: orange back plates, tail spikes, tiny head; ~4.6 tall, scale 2-3 (negro0935)
  longneck      a long-neck sauropod, ~10 tall and ~14 long; scale 2-4 for huge (negro0935; set dino_plain)
  ghost         a glowing white sheet ghost, kid-sized, floats ("hover"); "ghost:sad", "ghost:cap|beanie|bow:#hex"
                (negro0935)
  snowman       three snowballs, top hat, scarf, ~6.4 tall ("snowman[:evil][:melt][:nohat][:#scarf]"): evil = glowing
                red eyes, a jagged grin, reaching twig arms; melt = drips and a puddle (Ricky-001-2, negro0935)
  ":shadow" on ANY style ("moss_bear:shadow", "dog:shadow") = a pitch-black silhouette with glowing purple eye
  slits (every part built through proplib.Kit goes black, parts glowing >= 4 turn purple; textured parts keep
  their look).

Wing pivots are empties named "bugwing_L/R"; sets.prop() keyframes their flap along the prop's path.
Used through the turkey/creature system: plan beat "turkeys": [{"id": "q", "style": "queen", "scale": 4, ...}].
"""
import math
import random

import doodles
import proplib

STYLES = ("beetle", "ladybug", "firefly", "cootie", "queen", "dog", "gatekeeper", "clock_man", "giant", "present", "goat", "parrot",
          "chicken", "mouse", "bunny", "cat", "egg", "housefly", "board", "moon_face",
          "monster", "fish", "donkey") + doodles.STYLES       # fish, donkey, drawings: samjennings975-oss's fork
STYLES += ("moss_bear", "paper_moth", "glass_tiger", "storm_jelly", "magnet_giant")   # ypv6wbr4mt-a11y's fork
STYLES += ("trex", "stego", "longneck", "ghost", "snowman")      # fork review round 2: negro0935, Ricky-001-2

# Each style's options (#95): the Assets page's option buttons and tools/asset_previews.py's spec check read this
# from the source without Blender (ast.literal_eval), so keep it a plain literal and in step with build() below.
# A style, or a style and its mode words ("giant:old_year"), -> option groups. A group of one word is on/off; a
# longer group is pick one, its first word the default (left out of a spec; "" = none of them). "#hex" = any colour
# #rrggbb. ":shadow" (a black silhouette) goes with every style. turkey / pigeon are drawn by sets_school.turkey().
VARIANTS = {
    "turkey": [], "pigeon": [["hat"]],
    "beetle": [["#hex"]], "ladybug": [["sash"]], "firefly": [], "housefly": [],
    "cootie": [["sleep"], ["blanket"]], "queen": [["open"], ["sleep"], ["blanket"]],
    "dog": [["", "lie", "buff", "plank"], ["talk"], ["#hex"]], "goat": [], "parrot": [],
    "chicken": [["white", "brown", "black"], ["angry"], ["rooster"]],
    "mouse": [["grey", "brown", "white"], ["angry"], ["stand"]],
    "bunny": [["white", "brown", "grey", "black"], ["angry"], ["stand"], ["lop"]],
    "cat": [["orange", "grey", "black", "white", "tabby", "#hex"], ["", "sit", "stand"], ["angry"]],
    "present": [["red", "blue", "green", "purple", "pink", "orange"], ["open"], ["hat"], ["holes"]],
    "moon_face": [["smug", "open", "grin", "pout"], ["", "bright", "dim"], ["people"], ["level"]],
    "egg": [["hat"], ["grandma"], ["nostink"], ["#hex"]],
    "board": [["plank", "surf", "snow", "skate", "keys"], ["mustache"], ["cap"], ["flat"], ["sad"]],
    "gatekeeper": [["down", "reach", "wide", "brace"], ["red"], ["v2"]],
    "monster": [["down", "up", "reach", "point"], ["amber", "red", "green", "blue"], ["calm"], ["#hex"]],
    "clock_man": [["down", "reach", "grip"], ["red"], ["frozen"], ["open"], ["kid"]],
    "clock_man:arm": [["red"], ["grip"]],
    "giant": [["down", "grab", "lift", "up", "yank", "low"], ["open"], ["tape"], ["frozen"], ["joe"], ["sleep"],
              ["cry"]],
    "giant:old_year": [["", "pinch", "carry", "fist"], ["down"], ["empty"]], "giant:old_year:hand": [],
    "fish": [["orange", "blue", "pink", "gold"], ["crown"]], "donkey": [["scarf"], ["snow"]],
    "doodle_dog": [["pee"]], "stickman": [["0", "1", "2", "3"], ["roll"]], "dragon": [["cry"]],
    "potato_cat": [["scream"]],
    "moss_bear": [], "paper_moth": [], "glass_tiger": [], "storm_jelly": [], "magnet_giant": [],
    "trex": [["open"]], "stego": [], "longneck": [],
    "ghost": [["", "cap", "beanie", "bow"], ["sad"], ["#hex"]],
    "snowman": [["evil"], ["melt"], ["nohat"], ["#hex"]],
}

# hungry giant: where its right fist is (x, y, z at scale 1, creature facing +y)
GIANT_FIST = {"grab": (2.3, 3.2, 4.4), "lift": (0.9, 3.1, 8.9),
              "up": (4.3, 1.6, 8.4), "yank": (3.4, -1.9, 9.2), "low": (3.9, 2.9, 2.7),
              # the Old Year (giant:old_year): right pinch point, LEFT palm top (stand on it: in_fist "dz": 0), left fist
              "pinch": (2.15, 4.15, 3.95), "carry": (-1.55, 2.6, 4.72), "fist": (-1.6, 2.5, 4.85),
              "hand": (0.0, 0.0, 0.0)}           # giant:old_year:hand: the pinch point is its origin


def _eyes(k, x0, y, z, r=0.32, angry=False):
    if isinstance(k, ShadowKit):                        # a ":shadow" silhouette: just two glowing purple slits
        for sx in (-1, 1):
            k.box((r * 2, 0.2, r), (sx * x0, y + 0.1, z), SHADOW_EYE, rot=(0, sx * 18, 0), emit=9.0, bevel=0.03)
        return
    pz = z + r * 0.05 if angry else z - r * 0.15        # angry: pupils level (a stare), not looking down
    for sx in (-1, 1):
        k.sphere(r, (sx * x0, y, z), "#ffffff", scale=(1, 0.55, 1.15), rough=0.3)
        k.sphere(r * 0.48, (sx * x0 * 0.92, y + r * 0.42, pz), "#111111", scale=(1, 0.5, 1), rough=0.2)
        k.sphere(r * 0.14, (sx * x0 * 0.86, y + r * 0.62, pz + r * 0.15), "#ffffff", rough=0.2)  # catch-light
        if angry:
            # a V: the inner end (toward x = 0) low, the outer end high. Sunk into the top of the eye and a little in
            # front of it, so it reads as a heavy lid (a glare); +sx * angle lowered the OUTER end (a worried look)
            k.box((r * 2.3, 0.18, r * 0.7), (sx * x0, y + r * 0.3, z + r * 0.9), "#111111", rot=(0, -sx * 24, 0),
                  bevel=0.05)


def _legs(k, color, n=3, half_w=1.1, ys=(0.9, 0.0, -0.9), z=0.75, thick=0.22, reach=0.9):
    for sx in (-1, 1):
        for y in ys[:n]:
            k.box((reach, thick, thick), (sx * (half_w + reach / 2 - 0.1), y, z), color, rot=(0, sx * -20, 0), bevel=0.06)
            k.box((thick, thick, z + 0.1), (sx * (half_w + reach - 0.15), y, (z + 0.1) / 2), color, bevel=0.06)


def _antennae(k, x0, y, z, color, tip, length=1.1):
    for sx in (-1, 1):
        k.box((0.1, 0.1, length), (sx * x0, y + 0.25, z + length / 2), color, rot=(-25, sx * 20, 0), bevel=0.03)
        k.sphere(0.16, (sx * (x0 + 0.2), y + 0.55, z + length * 0.95), tip)


def _wings(k, x0, y, z, L, W, color="#dff6ff", emit=0.35, tilt=20):
    """Two wing pivots (bugwing_L / bugwing_R) at the back; each holds a translucent-looking pane + a vein."""
    import bpy
    for sx, nm in ((-1, "L"), (1, "R")):
        piv = bpy.data.objects.new("bugwing_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * x0, y, z)
        piv["side"] = sx
        w = k.sphere(1.0, (0, 0, 0), color, scale=(L / 2, W / 2, 0.05), emit=emit, rough=0.2)   # oval wing
        v = k.box((L * 0.85, 0.08, 0.07), (0, 0, 0), "#7dd3fc", bevel=0.02)                     # vein
        for o in (w, v):
            o.parent = piv
            o.location = (sx * L / 2, -W * 0.3, 0.0 if o is w else 0.05)
            o.rotation_euler = (0, 0, math.radians(sx * -tilt))


def beetle(k, cap=None, shell="#2fa84f", dots=None):
    dark = "#14532d" if not dots else "#111111"
    k.box((2.3, 3.0, 0.6), (0, -0.1, 0.75), "#1f2937", bevel=0.2)                          # belly
    k.sphere(1.45, (0, -0.25, 1.35), shell, scale=(0.95, 1.2, 0.62), rough=0.25)           # shell
    k.box((0.09, 3.2, 0.12), (0, -0.25, 2.25), dark, rot=(0, 0, 0), bevel=0.02)             # wing-case split
    if dots:
        for (x, y) in ((-0.7, 0.4), (0.7, 0.4), (-0.85, -0.7), (0.85, -0.7), (-0.4, -1.5), (0.4, -1.5), (0, 0.9)):
            k.sphere(0.28, (x, y - 0.25, 2.0 - 0.15 * abs(x)), "#111111", scale=(1, 1, 0.45), rough=0.3)
    k.box((1.5, 1.2, 1.15), (0, 1.7, 1.3), "#1f2937", bevel=0.3)                            # head
    _eyes(k, 0.42, 2.25, 1.55, r=0.3)
    k.box((0.5, 0.1, 0.12), (0, 2.32, 0.95), "#111111", bevel=0.03)                         # mouth
    _antennae(k, 0.35, 1.9, 1.85, "#111111", "#111111")
    _legs(k, "#111111", half_w=1.0, ys=(0.8, -0.1, -1.0), z=0.7)
    if cap:                                                                                 # the kid's cap
        k.box((1.3, 1.2, 0.45), (0, 1.65, 2.05), cap, bevel=0.15)
        k.box((1.2, 0.8, 0.12), (0, 2.4, 1.86), cap, bevel=0.04)


def ladybug(k, sash=False):
    beetle(k, shell="#e11d2e", dots=True)
    if sash:
        k.box((0.35, 0.12, 2.6), (0, 0.5, 1.75), "#facc15", rot=(55, 0, 90), bevel=0.04)


def firefly(k):
    k.box((1.3, 1.4, 1.1), (0, 0.4, 1.5), "#3f2a1d", bevel=0.3)                             # thorax
    k.box((1.15, 1.8, 1.0), (0, -1.1, 1.35), "#fde047", emit=3.0, bevel=0.35)               # glowing tail
    k.box((1.1, 1.0, 1.0), (0, 1.5, 1.6), "#1f2937", bevel=0.3)                             # head
    k.box((1.25, 0.5, 0.25), (0, 1.3, 2.15), "#ef4444", bevel=0.08)                         # red head shield
    _eyes(k, 0.32, 2.0, 1.65, r=0.26)
    _antennae(k, 0.25, 1.6, 2.0, "#111111", "#111111", length=1.0)
    _legs(k, "#111111", half_w=0.6, ys=(0.7, 0.2, -0.3), z=0.85, thick=0.16, reach=0.6)
    _wings(k, 0.35, 0.2, 2.1, 2.3, 1.3)


def housefly(k):
    """A cartoon housefly (2026-12-14): fuzzy dark body, big red eyes, clear flapping wings. ~2.6 long at
    scale 1, built like the firefly; use scale 0.15-0.25 for real flies buzzing round something (with "hover")."""
    body, eye = "#2a2d33", "#c0262d"
    k.sphere(0.75, (0, 0.35, 1.45), body, scale=(1.0, 1.0, 0.9), rough=0.95)               # thorax
    k.sphere(0.8, (0, -0.75, 1.3), "#3b3f47", scale=(0.95, 1.25, 0.8), rough=0.9)          # abdomen
    for i in range(3):
        k.box((1.3, 0.08, 0.06), (0, -0.45 - i * 0.4, 1.95 - i * 0.04), "#1a1c20", bevel=0.0)   # stripes
    k.sphere(0.5, (0, 1.2, 1.5), body, rough=0.9)                                          # head
    for sx in (-1, 1):
        k.sphere(0.36, (sx * 0.36, 1.35, 1.62), eye, scale=(1.0, 0.9, 1.1), rough=0.25)     # big compound eyes
        k.sphere(0.08, (sx * 0.3, 1.62, 1.78), "#ffffff", rough=0.2)                         # catch-light
    _legs(k, "#111111", half_w=0.55, ys=(0.6, 0.2, -0.2), z=0.85, thick=0.1, reach=0.6)
    _wings(k, 0.3, 0.1, 2.05, 2.0, 1.0, color="#eef6ff", emit=0.15, tilt=28)


def cootie(k, sleep=False, blanket=False):
    """The small cootie / bedbug. "cootie:blanket:sleep" = asleep under a little patchwork quilt."""
    if blanket:
        blue, lite = "#3f7be0", "#7aa8f0"
        k.sphere(1.0, (0, -0.35, 0.35), blue, scale=(1.55, 1.75, 1.35), rough=0.95)         # the quilt mound
        for (x, y) in ((-0.5, 0.1), (0.5, -0.6), (-0.3, -1.1)):
            k.box((0.5, 0.5, 0.1), (x, y, 0.35 + 1.35 * math.sqrt(max(0.0, 1 - (x / 1.55) ** 2 - ((y + 0.35) / 1.75) ** 2)) - 0.03),
                  lite, rough=0.95, bevel=0.02)
        k.sphere(1.0, (0, 1.05, 1.15), "#f8fafc", scale=(1.3, 0.3, 0.3), rough=0.9)          # turned-down edge
    else:
        k.sphere(1.0, (0, -0.1, 1.15), "#5fd13f", scale=(1.0, 1.2, 0.85), rough=0.4)        # round body
        for (x, y, z) in ((-0.55, -0.6, 1.7), (0.6, -0.2, 1.8), (0.0, -1.1, 1.3), (0.7, -0.9, 1.1)):
            k.sphere(0.22, (x, y, z), "#3c9a2a", scale=(1, 1, 0.5), rough=0.4)
    k.sphere(0.75, (0, 1.05, 1.4), "#7ee05a", rough=0.4)                                     # head
    if sleep:
        _sleep_eyes(k, 0.3, 1.62, 1.55, r=0.3)
    else:
        _eyes(k, 0.3, 1.62, 1.55, r=0.3)
    k.box((0.45, 0.1, 0.1), (0, 1.78, 1.05), "#14532d", bevel=0.03)
    _antennae(k, 0.3, 1.05, 2.0, "#14532d", "#a3e635", length=0.9)
    if not blanket:
        _legs(k, "#14532d", half_w=0.85, ys=(0.6, -0.1, -0.8), z=0.6, thick=0.17, reach=0.7)


def _sleep_eyes(k, x0, y, z, r=0.38):
    """Closed eyes: a dark lid crease per eye (a flat arc of three short bars), calm, no brows."""
    for sx in (-1, 1):
        k.sphere(r, (sx * x0, y - 0.12, z), "#4fbf35", scale=(1, 0.45, 0.8), rough=0.35)    # closed lid
        for dx, dz, a in ((-0.22, 0.04, 25), (0.0, -0.04, 0), (0.22, 0.04, -25)):
            k.box((0.26, 0.1, 0.08), (sx * x0 + dx, y + 0.06, z + dz), "#111111", rot=(0, a, 0), bevel=0.02)


def _queen_blanket(k):
    """2026-12-07: Leo's blue quilt thrown over the Queen: it drapes the abdomen, thorax and wings
    and hangs down the sides to the floor; only the head (and crown) sticks out the front. Patchwork squares."""
    blue, lite, trim = "#3f7be0", "#7aa8f0", "#f8fafc"
    cx, cy, cz, rx, ry, rz = 0.0, -0.9, 0.55, 2.35, 3.1, 2.25                                # one big soft mound
    k.sphere(1.0, (cx, cy, cz), blue, scale=(rx, ry, rz), rough=0.95)

    def top(x, y):
        return cz + rz * math.sqrt(max(0.0, 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2))
    for (x, y) in ((-1.0, 0.3), (1.0, 0.3), (0.0, -0.6), (-1.0, -1.5), (1.0, -1.5), (0.0, -2.4), (-1.5, -0.6),
                   (1.5, -0.6)):
        k.box((0.8, 0.8, 0.12), (x, y, top(x, y) - 0.03), lite, rough=0.95, bevel=0.03)        # patchwork squares
    k.sphere(1.0, (0, 1.05, 1.85), trim, scale=(2.0, 0.42, 0.42), rough=0.9)                   # turned-down edge


def queen(k, mouth_open=False, sleep=False, blanket=False):
    """The Cootie / Bedbug Queen. Options (2026-12-07): mouth_open (a wide gulping / yawning mouth with a
    pink tongue, mandibles spread), sleep (eyes shut, calm), blanket (draped in Leo's quilt, head out)."""
    body, spot, dark = "#4fbf35", "#7c3aed", "#14532d"
    if not blanket:
        k.sphere(1.3, (0, -1.4, 1.5), body, scale=(1.0, 1.35, 0.8), rough=0.35)             # abdomen
        k.box((2.1, 1.6, 1.6), (0, 0.4, 1.7), body, bevel=0.4)                               # thorax
        for (x, y, z) in ((-0.7, -1.2, 2.3), (0.75, -1.8, 2.1), (0.1, -2.5, 1.8), (-0.9, -2.2, 1.3), (0.9, -0.7, 2.2)):
            k.sphere(0.3, (x, y, z), spot, scale=(1, 1, 0.5), rough=0.3)
    else:
        _queen_blanket(k)
    k.box((2.0, 1.7, 1.7), (0, 1.75, 2.35), "#5fd13f", bevel=0.45)                           # big head
    if sleep:
        _sleep_eyes(k, 0.48, 2.6, 2.55)
    else:
        _eyes(k, 0.48, 2.6, 2.55, r=0.38, angry=not mouth_open)
    if mouth_open:
        k.box((1.15, 0.2, 0.75), (0, 2.62, 1.75), "#3b0a0a", bevel=0.18)                     # wide-open mouth
        k.box((0.7, 0.12, 0.28), (0, 2.68, 1.5), "#f472b6", bevel=0.08)                      # tongue
        for sx in (-1, 1):                                                                   # mandibles spread wide
            k.box((0.25, 0.8, 0.25), (sx * 0.8, 2.75, 1.55), dark, rot=(0, 0, sx * 55), bevel=0.08)
    else:
        if sleep:
            k.box((0.6, 0.12, 0.14), (0, 2.66, 1.9), "#111111", rot=(0, 0, 0), bevel=0.04)    # calm little mouth
        else:
            k.box((1.0, 0.12, 0.2), (0, 2.66, 1.85), "#111111", bevel=0.04)                  # frown
        for sx in (-1, 1):                                                                   # mandibles
            k.box((0.25, 0.8, 0.25), (sx * 0.45, 2.75, 1.55), dark, rot=(0, 0, sx * 25), bevel=0.08)
    gold = "#facc15"
    k.box((1.5, 1.2, 0.3), (0, 1.75, 3.35), gold, bevel=0.08)                                # crown band
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        k.cyl(0.22, 0.6, (x, 1.75 + (0.35 if i == 1 else 0.0), 3.75), gold, r2=0.02, sides=4, bevel=0.0)
        k.sphere(0.1, (x, 2.3, 3.4), ("#ef4444", "#3b82f6", "#ef4444")[i])
    _antennae(k, 0.55, 1.75, 3.3, dark, "#a3e635", length=1.3)
    if not blanket:                                                                          # under the quilt: no legs,
        _legs(k, dark, half_w=1.0, ys=(0.9, 0.0, -0.9), z=1.0, thick=0.3, reach=1.2)        # no wings poking through
        _wings(k, 0.6, -0.2, 2.6, 3.2, 1.8, color="#e9d5ff", emit=0.4, tilt=25)


def dog(k, coat="#c58a50", pose="", talk=False):
    """pose "" = standing; "lie" = flat out, tongue on the floor; "buff" = a bodybuilder dog; "plank" =
    the buff dog doing a plank (poses ported from deividolivera219-tech's fork, 2026-12-22). talk: standing
    with the mouth wide open and brows up, as if saying a word (Ricky-001-2's fork, 2026-12-25); swap it in and
    out with show / hide for a talking dog."""
    if pose == "lie":                       # flat on the floor, legs splayed, tongue out, eyes half shut (worn out)
        k.box((1.5, 2.7, 0.9), (0, 0, 0.5), coat, bevel=0.3)
        k.box((1.15, 1.1, 0.95), (0, 1.7, 0.55), coat, bevel=0.3)
        k.box((0.7, 0.7, 0.45), (0, 2.4, 0.4), "#e8c79c", bevel=0.18)
        k.sphere(0.16, (0, 2.78, 0.55), "#111111", rough=0.3)
        k.box((0.3, 0.5, 0.1), (0.15, 2.75, 0.12), "#f472b6", bevel=0.05)                       # tongue on the floor
        for sx in (-1, 1):
            k.box((0.3, 0.1, 0.08), (sx * 0.3, 2.22, 0.88), "#111111", bevel=0.02)              # droopy eyes
            k.box((0.3, 0.45, 0.7), (sx * 0.66, 1.5, 0.55), "#7c4a24", rot=(0, sx * -60, 0), bevel=0.1)
            k.box((0.38, 1.1, 0.34), (sx * 0.95, 1.2, 0.17), coat, rot=(0, 0, sx * -25), bevel=0.1)
            k.box((0.38, 1.1, 0.34), (sx * 0.95, -1.4, 0.17), coat, rot=(0, 0, sx * 25), bevel=0.1)
        k.box((0.22, 1.0, 0.2), (0, -1.75, 0.2), coat, bevel=0.08)
        k.box((1.2, 0.2, 0.25), (0, 1.15, 0.55), "#ef4444", bevel=0.06)
        return
    if pose in ("buff", "plank"):           # bodybuilder dog: huge chest and front legs, tiny head
        z = 1.0 if pose == "buff" else 0.0
        if pose == "buff":
            k.box((2.4, 2.4, 2.0), (0, 0.5, 2.2), coat, bevel=0.4)                               # chest
            k.box((1.6, 1.6, 1.4), (0, -1.0, 1.9), coat, bevel=0.35)
        else:
            k.box((2.3, 3.4, 1.3), (0, 0, 1.05), coat, bevel=0.35)                               # body flat out
        hz = 3.3 if pose == "buff" else 1.6
        hy = 1.8 if pose == "buff" else 2.15
        k.box((0.9, 0.9, 0.85), (0, hy, hz), coat, bevel=0.25)
        k.box((0.55, 0.5, 0.4), (0, hy + 0.6, hz - 0.15), "#e8c79c", bevel=0.14)
        k.sphere(0.12, (0, hy + 0.88, hz - 0.05), "#111111", rough=0.3)
        for sx in (-1, 1):
            k.box((0.18, 0.08, 0.08), (sx * 0.22, hy + 0.47, hz + 0.18), "#111111", rot=(0, -sx * 20, 0))   # angry brows (inner end low)
            k.sphere(0.1, (sx * 0.22, hy + 0.46, hz + 0.02), "#111111", rough=0.2)
            k.box((0.25, 0.35, 0.55), (sx * 0.5, hy - 0.1, hz + 0.1), "#7c4a24", bevel=0.08)
            if pose == "buff":
                k.box((0.85, 0.85, 1.6), (sx * 1.15, 1.0, 0.8), coat, bevel=0.25)               # big front legs
                k.box((0.6, 0.6, 1.2), (sx * 0.7, -1.2, 0.6), coat, bevel=0.15)
            else:
                k.box((0.7, 0.7, 1.0), (sx * 1.15, 1.2, 0.5), coat, bevel=0.2)                  # arms down
                k.box((0.45, 1.3, 0.4), (sx * 0.6, -2.1, 0.45), coat, bevel=0.12)              # legs back
        k.box((2.0 if pose == "buff" else 1.6, 0.25, 0.3), (0, hy - 0.45, hz - 0.35), "#ef4444", bevel=0.06)
        k.box((0.22, 0.9, 0.22), (0, -2.0 if pose == "buff" else -2.0, 2.4 if pose == "buff" else 1.5), coat,
              rot=(-40, 0, 0), bevel=0.08)
        return
    k.box((1.3, 2.6, 1.2), (0, 0, 1.55), coat, bevel=0.3)                                  # body
    k.box((1.15, 1.1, 1.05), (0, 1.55, 2.35), coat, bevel=0.3)                             # head
    if talk:                                       # mouth wide open, as if saying a word: the snout splits
        k.box((0.7, 0.7, 0.32), (0, 2.25, 2.27), "#e8c79c", bevel=0.12)                    # upper snout
        k.box((0.62, 0.62, 0.2), (0, 2.18, 1.72), "#e8c79c", rot=(18, 0, 0), bevel=0.08)   # dropped jaw
        k.box((0.5, 0.1, 0.36), (0, 2.5, 1.95), "#3b0a0a", bevel=0.04)                     # open mouth
        k.box((0.3, 0.2, 0.12), (0, 2.42, 1.84), "#f472b6", bevel=0.05)                    # tongue inside
        k.box((0.12, 0.3, 0.05), (0, 1.35, 2.92), "#3b2412", bevel=0.02)                   # raised brows
    else:
        k.box((0.7, 0.7, 0.5), (0, 2.25, 2.15), "#e8c79c", bevel=0.18)                     # snout
        k.box((0.4, 0.04, 0.12), (0, 2.6, 1.98), "#7f1d1d", bevel=0.03)                    # mouth
        k.box((0.3, 0.15, 0.32), (0, 2.5, 1.8), "#f472b6", bevel=0.08)                     # tongue
    k.sphere(0.16, (0, 2.62, 2.3), "#111111", rough=0.3)                                   # nose
    for sx in (-1, 1):
        k.sphere(0.13, (sx * 0.3, 2.1, 2.6), "#111111", rough=0.2)                         # eyes
        k.sphere(0.04, (sx * 0.27, 2.21, 2.65), "#ffffff", rough=0.2)
        k.box((0.3, 0.45, 0.7), (sx * 0.62, 1.4, 2.5), "#7c4a24", rot=(0, sx * -15, 0), bevel=0.1)   # floppy ears
        for y in (0.9, -0.9):
            k.box((0.38, 0.38, 1.0), (sx * 0.4, y, 0.5), coat, bevel=0.1)                  # legs
            k.box((0.42, 0.5, 0.18), (sx * 0.4, y + 0.08, 0.09), "#e8c79c", bevel=0.06)    # paws
    k.box((0.22, 0.9, 0.22), (0, -1.6, 2.2), coat, rot=(-40, 0, 0), bevel=0.08)            # tail
    k.box((1.2, 0.2, 0.25), (0, 1.0, 2.0), "#ef4444", bevel=0.06)                          # collar


def _gk_pose(piv, pose, sx):
    """The Gatekeeper's arm pivot rotation per pose (shared by both looks, so their poses match exactly)."""
    if pose == "reach":
        piv.rotation_euler = (math.radians(95), 0, math.radians(sx * 6))
    elif pose == "wide":
        piv.rotation_euler = (math.radians(20), math.radians(-sx * 95), 0)   # out from its own shoulder, a touch forward
    elif pose == "brace":                          # arms straight ahead, palms turned out onto the hall walls
        piv.rotation_euler = (math.radians(1.1), math.radians(sx * 85.4), math.radians(-sx * 90))
    else:
        piv.rotation_euler = (math.radians(6), math.radians(sx * 6), 0)


def gatekeeper(k, pose="down", red=False):
    """The maze's Gatekeeper (2026-11-20): a hunched stone giant, mossy, heavy brow, glowing eyes (cyan, or red when
    it hunts), a big nose (it sniffs) and arms so long the fists hang by its ankles. Kid-sized like the other
    creatures: about 7.3 tall at scale 1, so scale 3.5-4.5 makes it 26-33 studs (the maze walls are 36).
    pose: "down" (arms hanging), "reach" (both arms straight forward, hands open), "wide" (arms straight out from
    the shoulders, a touch forward: ~18 wide at scale 1, for open ground), "brace" (arms straight ahead, palms
    turned out: ~6.6 wide at scale 1, so at 3.2 its palms ride both walls of the 20-wide maze_hall; the hands reach
    ~8.5 ahead of the root, so keep the root that far plus a margin behind any slab it must not pass). Build variants
    and swap them with show/hide to change pose or eye colour. "gatekeeper:v2" = the 2026-12-28 redesign
    (gatekeeper_v2: built of maze-wall brick), same sizes and poses."""
    import bpy
    st, st2, moss = "#a2a6aa", "#b3b6b8", "#4f9a3f"
    eye = "#ff2a2a" if red else "#5ef2ff"
    dark = eye                                                         # cracks glow with the eyes (reads at night)
    for sx in (-1, 1):                                                                    # legs + feet
        k.box((1.2, 1.3, 2.4), (sx * 0.8, -0.1, 1.3), st, rough=0.9, bevel=0.12)
        k.box((1.5, 1.9, 0.6), (sx * 0.8, 0.15, 0.3), st2, rough=0.9, bevel=0.12)
        k.box((0.7, 0.12, 0.07), (sx * 0.8, 0.56, 1.6), dark, emit=2.5, rough=0.9, bevel=0.0)       # knee crack
    k.box((2.9, 1.5, 0.9), (0, -0.1, 2.9), st2, rough=0.9, bevel=0.15)                   # hips
    k.box((3.8, 2.1, 2.9), (0, 0.1, 4.7), st, rot=(10, 0, 0), rough=0.9, bevel=0.2)       # hunched torso
    k.box((1.6, 0.12, 0.08), (0.6, 1.2, 4.2), dark, rot=(10, 0, 20), emit=2.5, rough=0.9, bevel=0.0)    # cracks
    k.box((0.08, 0.12, 1.0), (-0.9, 1.2, 5.2), dark, rot=(10, 12, 0), emit=2.5, rough=0.9, bevel=0.0)
    for sx in (-1, 1):                                                                    # mossy shoulders
        k.box((1.5, 1.9, 0.5), (sx * 1.6, 0.0, 6.25), moss, rough=0.95, bevel=0.15)
    k.box((2.2, 2.0, 1.8), (0, 0.75, 6.8), st2, rough=0.9, bevel=0.2)                     # head
    k.box((2.4, 0.7, 0.55), (0, 1.75, 7.35), st, rough=0.9, bevel=0.12)                   # heavy brow
    for sx in (-1, 1):
        k.box((0.6, 0.12, 0.3), (sx * 0.5, 1.78, 6.95), eye, emit=9.0, rough=0.4, bevel=0.03)   # glowing eyes
    k.box((0.55, 0.7, 0.75), (0, 1.95, 6.55), st, rough=0.9, bevel=0.12)                  # big nose
    k.box((1.3, 0.12, 0.14), (0, 1.77, 6.0), "#2b2f36", rough=0.9, bevel=0.0)                  # stone mouth slit
    k.box((1.2, 1.4, 0.4), (0.2, 0.6, 7.85), moss, rough=0.95, bevel=0.12)                # moss on its head
    for sx, nm in ((-1, "L"), (1, "R")):                                                  # long arms on pivots
        piv = bpy.data.objects.new("gk_arm_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * 2.35, 0.2, 6.0)
        parts = [k.box((1.1, 1.1, 2.8), (0, 0, -1.4), st, rough=0.9, bevel=0.12),        # upper arm
                 k.box((1.2, 1.2, 2.6), (0, 0.05, -4.0), st2, rough=0.9, bevel=0.12),     # forearm
                 k.box((1.6, 1.4, 1.3), (0, 0.1, -5.9), st, rough=0.9, bevel=0.15),       # big hand
                 k.box((0.35, 0.4, 0.8), (-0.5, 0.55, -6.7), st2, rough=0.9, bevel=0.06),  # fingers
                 k.box((0.35, 0.4, 0.8), (0.0, 0.6, -6.75), st2, rough=0.9, bevel=0.06),
                 k.box((0.35, 0.4, 0.8), (0.5, 0.55, -6.7), st2, rough=0.9, bevel=0.06),
                 k.box((0.6, 0.12, 0.07), (0.1, 0.6, -2.6), dark, emit=2.5, rough=0.9, bevel=0.0)]    # elbow crack
        for o in parts:
            loc = o.location.copy()
            o.parent = piv
            o.location = loc
        _gk_pose(piv, pose, sx)


def gatekeeper_v2(k, pose="down", red=False):
    """"gatekeeper:v2": the maze's Gatekeeper redesigned 2026-12-28 as a living piece of the maze: a hunched giant built
    of the maze walls' brick, their pale cap stones for shoulders and brow, ivy hanging off it and a hedge on its
    head; its mortar seams glow with its eyes (cyan, or red when it hunts), eyes in a gap of missing bricks, a big
    brick nose (it sniffs) and arms so long the slab hands hang by its ankles. Kid-sized like the other
    creatures: about 7.3 tall at scale 1, so scale 3.5-4.5 makes it 26-33 studs (the maze walls are 36).
    pose: "down" (arms hanging), "reach" (both arms straight forward, hands open), "wide" (arms straight out from
    the shoulders, a touch forward: ~18 wide at scale 1, for open ground), "brace" (arms straight ahead, palms
    turned out: ~6.6 wide at scale 1, so at 3.2 its palms ride both walls of the 20-wide maze_hall; the hands reach
    ~8.5 ahead of the root, so keep the root that far plus a margin behind any slab it must not pass). Build variants and swap them with show/hide to change pose or eye colour."""
    import bpy
    # 2026-12-28 redesign (hand_on_the_wall, the user's pick "living maze wall"): it is BUILT FROM THE MAZE: the walls'
    # grey brick in courses, their pale cap ledge for shoulders and brow, ivy hanging off it, a hedge on its head. The
    # mortar seams between its bricks glow with its eyes (cyan, red when it hunts), so it never melts into the real
    # walls at night. Same sizes, arm pivots and poses as before (the tested staging holds).
    eye = "#ff2a2a" if red else "#5ef2ff"
    bricks = ("#8a8f94", "#9ca0a3", "#7d8287", "#949899")
    cap, ivy, ivy2, hole = "#c3c6c8", "#2f8f3a", "#46a842", "#14171b"
    rnd = random.Random(1987)

    def block(cx, cy, z0, W, D, H, course=0.72, gap=0.075, piv=None, rot=None):
        """A brick block: courses of bricks the full depth D, offset every other course, over a glowing core
        that shows through the mortar seams. z0 = its bottom. Returns its parts (parented to piv if given)."""
        out = [k.box((W - 0.14, D - 0.14, H - 0.3), (cx, cy, z0 + H / 2), eye, emit=1.6, rough=0.9, bevel=0.0)]
        n = max(1, round(H / course))
        ch = H / n
        nb = max(1, round(W / 1.25))
        bw = W / nb
        for i in range(n):
            zc = z0 + ch * (i + 0.5)
            edges = [-W / 2 + j * bw for j in range(nb + 1)]
            if i % 2 and nb > 1:                                         # running bond: shift by half a brick
                edges = [-W / 2] + [e + bw / 2 for e in edges[1:-1]] + [W / 2]
            for a, b in zip(edges, edges[1:]):
                out.append(k.box((b - a - gap, D, ch - gap), (cx + (a + b) / 2, cy, zc), rnd.choice(bricks),
                                 rough=0.92, bevel=0.06))
        if piv is not None:
            for o in out:
                loc = o.location.copy()
                o.parent = piv
                o.location = loc
        return out

    def vines(x0, x1, y, ztop, count, piv=None, side=False):
        """Ivy strands hanging from a ledge at ztop, along x (or along y when side)."""
        out = []
        for i in range(count):
            u, L = rnd.uniform(x0, x1), rnd.uniform(0.7, 1.9)
            yy = y + math.copysign(0.015 * i, y)             # each strand a step out: overlapping ones z-fought
            loc = (yy, u, ztop - L / 2) if side else (u, yy, ztop - L / 2)
            size = (0.14, 0.36, L) if side else (0.36, 0.14, L)
            out.append(k.box(size, loc, rnd.choice((ivy, ivy2)), rough=0.95, bevel=0.04))
            leaf = (loc[0], loc[1], ztop - L)
            out.append(k.box((0.3, 0.3, 0.3) if side else (0.5, 0.2, 0.3), leaf, ivy2, rough=0.95, bevel=0.06))
        if piv is not None:
            for o in out:
                loc = o.location.copy()
                o.parent = piv
                o.location = loc
        return out

    for sx in (-1, 1):                                                   # legs: brick pillars on wall footings
        block(sx * 0.8, -0.1, 0.55, 1.25, 1.35, 1.95)
        k.box((1.6, 2.0, 0.55), (sx * 0.8, 0.15, 0.28), "#7d8287", rough=0.92, bevel=0.1)
        k.box((1.2, 0.5, 0.25), (sx * 0.8, 1.0, 0.6), ivy2, rough=0.95, bevel=0.08)      # grass on the toes
    block(0, -0.1, 2.45, 2.9, 1.5, 0.9)                                  # hips
    hunch = _empty(k, "gk_torso", (0, 0.1, 3.25))                        # hunched torso: a wall section
    hunch.rotation_euler = (math.radians(10), 0, 0)
    block(0, 0, 0, 3.8, 2.1, 2.9, piv=hunch)
    ledge = [k.box((4.5, 2.6, 0.4), (0, 0, 3.08), cap, rough=0.85, bevel=0.08),       # the wall cap = shoulders
             k.box((1.66, 2.2, 0.35), (-1.39, 0.05, 3.45), ivy, rough=0.95, bevel=0.12),  # hedge clumps on it (a
             k.box((1.26, 2.0, 0.3), (1.59, -0.1, 3.42), ivy2, rough=0.95, bevel=0.12)]   # hair in from its ends)
    for o in ledge:
        loc = o.location.copy()
        o.parent = hunch
        o.location = loc
    vines(-1.9, -1.0, 1.36, 2.9, 2, piv=hunch)                           # ivy down its chest (the edges) and back
    vines(1.0, 1.9, 1.36, 2.9, 2, piv=hunch)
    vines(-1.8, 1.8, -1.36, 2.9, 3, piv=hunch)
    block(0, 0.75, 5.9, 2.2, 2.0, 1.8, course=0.6)                       # the head: a block of wall
    k.box((2.0, 0.16, 0.62), (0, 1.73, 6.98), hole, rough=0.95, bevel=0.0)             # a gap where bricks fell out
    for sx in (-1, 1):
        k.box((0.6, 0.12, 0.34), (sx * 0.5, 1.8, 6.98), eye, emit=9.0, rough=0.4, bevel=0.03)    # eyes in the gap
    k.box((2.6, 2.5, 0.38), (0, 0.85, 7.45), cap, rough=0.85, bevel=0.08)              # cap-stone brow
    k.box((2.3, 2.1, 0.55), (0, 0.75, 7.9), ivy, rough=0.95, bevel=0.15)               # a hedge on its head
    for (x, y) in ((-0.7, 0.3), (0.5, 1.1), (0.2, -0.1)):
        k.box((0.8, 0.8, 0.45), (x, y + 0.6, 8.25), ivy2, rough=0.95, bevel=0.15)
    for sx in (-1, 1):                                                   # ivy over the brow, at its corners
        vines(sx * 1.25, sx * 1.05, 2.08, 7.3, 1)
    k.box((0.6, 0.75, 0.75), (0, 1.98, 6.5), "#9ca0a3", rough=0.92, bevel=0.1)          # a big brick nose (it sniffs)
    k.box((1.3, 0.14, 0.18), (0, 1.77, 6.08), eye, emit=3.0, rough=0.9, bevel=0.0)      # a glowing mortar mouth
    for sx, nm in ((-1, "L"), (1, "R")):                                                  # long arms on pivots
        piv = bpy.data.objects.new("gk_arm_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * 2.35, 0.2, 6.0)
        block(0, 0, -2.8, 1.1, 1.1, 2.8, course=0.7, piv=piv)                            # upper arm
        block(0, 0.05, -5.3, 1.2, 1.2, 2.6, course=0.65, piv=piv)                        # forearm
        parts = [k.box((1.7, 1.5, 1.3), (0, 0.1, -5.9), "#8a8f94", rough=0.92, bevel=0.12),   # slab hand
                 k.box((1.8, 1.6, 0.25), (0, 0.1, -5.2), cap, rough=0.85, bevel=0.06),        # cap rim at the wrist
                 k.box((0.38, 0.42, 0.8), (-0.52, 0.55, -6.7), "#9ca0a3", rough=0.92, bevel=0.06),  # brick fingers
                 k.box((0.38, 0.42, 0.8), (0.0, 0.6, -6.75), "#7d8287", rough=0.92, bevel=0.06),
                 k.box((0.38, 0.42, 0.8), (0.52, 0.55, -6.7), "#9ca0a3", rough=0.92, bevel=0.06)]
        for o in parts:
            loc = o.location.copy()
            o.parent = piv
            o.location = loc
        vines(-0.4, 0.4, 0.6, -0.4, 2, piv=piv)                                           # ivy down the arm
        _gk_pose(piv, pose, sx)


def _clock_hand(k, hub, angle, length, width, color, y):
    """One clock hand on a face toward +y: angle in degrees clockwise from 12 as the viewer sees it."""
    a = math.radians(angle)
    dx, dz = -math.sin(a), math.cos(a)                     # facing +y, the viewer's right is -x
    k.box((width, 0.05, length), (hub[0] + dx * length * 0.42, y, hub[1] + dz * length * 0.42), color,
          rot=(0, -angle, 0), bevel=0.02)
    k.box((width * 1.9, 0.05, width * 1.9), (hub[0] + dx * length * 0.8, y, hub[1] + dz * length * 0.8), color,
          rot=(0, 45 - angle, 0), bevel=0.02)              # a diamond near the tip: reads as a clock hand


def _empty(k, name, loc, parent=None):
    import bpy
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent or k.root
    e.location = loc
    return e


def _adopt(objs, parent, offset=(0.0, 0.0, 0.0)):
    """Re-parent parts built in kit space to a pivot/group empty whose kit-space location is `offset`."""
    for o in objs:
        loc, rot = o.location.copy(), o.rotation_euler.copy()
        o.parent = parent
        o.location = (loc[0] - offset[0], loc[1] - offset[1], loc[2] - offset[2])
        o.rotation_euler = rot
    return objs


def _hide_tree(ob, hide):
    for c in ob.children:
        c.hide_render = hide
        _hide_tree(c, hide)


def _group(k, name, objs, on):
    """A switchable part group "cmg_<name>": plan.json shows/hides it over time (sets.prop rig "show" keys).
    `on` = visible when built (custom property "on", read by the per-frame visibility pass)."""
    g = _empty(k, "cmg_" + name, (0, 0, 0))
    g["on"] = bool(on)
    _adopt(objs, g)
    for o in objs:
        o.hide_render = not on
    return g


# the clock-hand angles a time shows (degrees clockwise from 12, as the viewer sees it): (hour, minute)
def clock_angles(hhmm):
    h, m = (int(v) for v in str(hhmm).split(":"))
    return ((h % 12) * 30 + m * 0.5, m * 6)


CM_HUB = (0.0, 6.25)                                       # the face's hub (x, z) at scale 1; the dial faces +y


def _cm_arm(k, parent, side, iron, brass, ink, grip=False):
    """One long iron arm hanging along -z from `parent` (the shoulder pivot): upper arm, brass gear elbow (an
    empty "cm_elbow_<side>"), forearm, wrist hub, three clock-hand claws (closed around something when grip)."""
    elb = _empty(k, "cm_elbow_" + side, (0, 0, -2.0), parent)
    up = [k.cyl(0.15, 2.0, (0, 0, -1.0), iron, sides=10, rough=0.5)]
    low = [k.cyl(0.32, 0.18, (0, 0, 0), brass, rot=(0, 90, 0), sides=16, rough=0.35)]          # elbow gear
    for j in range(8):                                                                           # gear teeth
        a = math.radians(j * 45)
        low.append(k.box((0.2, 0.12, 0.12), (0, math.cos(a) * 0.36, math.sin(a) * 0.36), brass,
                         rot=(math.degrees(a), 0, 0), bevel=0.0))
    low += [k.cyl(0.12, 1.9, (0, 0, -1.0), iron, sides=10, rough=0.5),                         # forearm
            k.sphere(0.24, (0, 0, -2.0), brass, rough=0.3)]                                     # wrist hub
    for fx, fy in ((-0.2, 0.1), (0.0, 0.18), (0.2, 0.1)):                                       # clock-hand claws
        if grip:                                         # curled in: tips meet under the hub, like a closed hand
            low.append(k.box((0.07, 0.05, 0.6), (fx * 0.6, fy + 0.18, -2.36), ink, rot=(-35, fx * 60, 0), bevel=0.0))
            low.append(k.box((0.15, 0.05, 0.15), (fx * 0.3, fy + 0.42, -2.6), brass, rot=(0, 45, 0), bevel=0.0))
        else:
            low.append(k.box((0.07, 0.05, 0.75), (fx, fy, -2.45), ink, rot=(0, fx * -40, 0), bevel=0.0))
            low.append(k.box((0.17, 0.05, 0.17), (fx * 1.3, fy, -2.82), brass, rot=(0, 45, 0), bevel=0.0))
    _adopt(up, parent)
    _adopt(low, elb)
    return elb


def _cm_kid(k, parent):
    """Theo trapped in the case: a small blocky kid in his colours (green hoodie, jeans, long dark
    hair, brown skin) with a screaming face, fists up at the glass. Arm pivots "cm_kid_arm_L/R" (the plan's
    "pound" keys swing them). Built at kit scale inside the cavity; about 2.2 tall."""
    hood, jeans, skin, hair = "#3cc24a", "#3f5f8f", "#6b4430", "#161616"
    y = 0.05
    parts = []
    for sx in (-1, 1):
        parts.append(k.box((0.34, 0.36, 0.75), (sx * 0.19, y, 2.27), jeans, rough=0.8, bevel=0.04))      # legs
    parts.append(k.box((0.8, 0.42, 0.78), (0, y, 3.03), hood, rough=0.8, bevel=0.05))                  # hoodie
    parts.append(k.box((0.56, 0.5, 0.56), (0, y, 3.72), skin, rough=0.7, bevel=0.06))                  # head
    parts.append(k.box((0.64, 0.56, 0.2), (0, y - 0.02, 4.02), hair, rough=0.8, bevel=0.05))           # hair top
    for sx in (-1, 1):
        parts.append(k.box((0.12, 0.5, 0.62), (sx * 0.33, y - 0.02, 3.7), hair, rough=0.8, bevel=0.03))  # long sides
        parts.append(k.sphere(0.09, (sx * 0.13, y + 0.26, 3.82), "#ffffff", scale=(1, 0.4, 1.2), rough=0.3))
        parts.append(k.sphere(0.04, (sx * 0.13, y + 0.3, 3.8), "#111111", rough=0.2))                  # wide eyes
    parts.append(k.sphere(0.11, (0, y + 0.26, 3.57), "#3a0d0d", scale=(1, 0.4, 1.3), rough=0.5))      # scream
    _adopt(parts, parent)
    for sx, nm in ((-1, "L"), (1, "R")):                                                         # arms up at the glass
        piv = _empty(k, "cm_kid_arm_" + nm, (sx * 0.5, y, 3.35), parent)
        arm = [k.box((0.24, 0.24, 0.7), (0, 0, -0.32), hood, rough=0.8, bevel=0.04),
               k.box((0.26, 0.26, 0.2), (0, 0, -0.74), skin, rough=0.7, bevel=0.05)]                # fist
        _adopt(arm, piv)
        piv.rotation_euler = (math.radians(125), math.radians(sx * -10), 0)                       # fists at the glass


def clock_man(k, pose="down", red=False, frozen=False, open_=False, kid=False):
    """The bedtime giant (rebuilt 2026-12-17 so he no longer shares the Gatekeeper's blocky build):
    a walking grandfather clock. A tall narrow walnut case for a body with a hollow belly behind a glass door (on a
    hinge; Theo is trapped inside, the pendulum swings behind him); a big hood whose whole front is the clock face
    (bold ticks, thick black hands, a jagged crack for a mouth); two glowing keyhole eyes in the dark arch over the
    face; long thin iron arms with brass gear elbows and fingers shaped like clock hands.
    About 8.6 tall at scale 1 (the kitchen ceiling is 9.5: keep scale <= 1.05 indoors; scale 3+ outdoors).
    pose: "down" (arms hanging, elbows bent so the claws point ahead), "reach" (both arms straight out, claws spread),
    "grip" (elbows out, forearms in, claws closed at (+-0.6, 1.93, 2.7): holding someone in front of the door;
    plan.json "in_fist" knows this point, plan_story.CLOCK_FIST).
    red: hunting (red eyes, the face glows red). frozen: stuck at 7:40 (eyes out, face warm white, pendulum still).
    open_: the belly door starts open. kid: Theo is in the case.
    Rig (keyed over time by plan.json, see plan_story "rig" keys): pivots "cm_min" / "cm_hour" (face hands),
    "cm_door" (hinge), "cm_pendulum", "cm_kid_arm_L/R", arms "cm_arm_L/R" + "cm_elbow_L/R"; switchable groups
    "cmg_dial_plain/red/white", "cmg_eyes_amber/red/off", "cmg_kid"."""
    import proplib
    wood, trim, dark = "#3a2116", "#5c3a22", "#150c07"
    brass, iron, ink = "#c9a227", "#24211f", "#0d0d10"
    state_face = "white" if frozen else ("red" if red else "plain")
    state_eyes = "off" if frozen else ("red" if red else "amber")

    # -- feet, legs, plinth
    for sx in (-1, 1):
        k.sphere(0.4, (sx * 0.7, 0.1, 0.25), brass, scale=(1, 1.2, 0.65), rough=0.35)        # brass ball feet
        k.box((0.7, 0.8, 1.1), (sx * 0.7, 0, 0.85), wood, rough=0.6, bevel=0.12)               # stubby carved legs
    k.box((2.3, 1.5, 0.45), (0, 0, 1.5), trim, rough=0.55, bevel=0.1)                          # plinth
    k.box((2.1, 1.4, 0.12), (0, 0, 1.78), brass, rough=0.4, bevel=0.03)                        # brass band

    # -- the trunk: a hollow case (back, sides, roof, floor) with a dim red glow inside
    k.box((1.9, 0.2, 2.9), (0, -0.55, 3.25), wood, rough=0.6, bevel=0.06)                      # back
    for sx in (-1, 1):
        k.box((0.2, 1.3, 2.9), (sx * 0.85, 0, 3.25), wood, rough=0.6, bevel=0.06)              # sides
        k.box((0.22, 0.22, 2.9), (sx * 0.9, 0.6, 3.25), trim, rough=0.5, bevel=0.06)           # corner columns
    k.box((1.9, 1.3, 0.2), (0, 0, 4.6), wood, rough=0.6, bevel=0.04)                           # roof
    k.box((1.9, 1.3, 0.1), (0, 0, 1.86), wood, rough=0.6, bevel=0.02)                          # floor
    k.box((1.45, 0.04, 2.6), (0, -0.44, 3.25), "#2a1a12" if frozen else "#5a1010",            # inner glow (out
          emit=0.0 if frozen else 0.7, rough=0.9, bevel=0.0)                                    # when he's stuck)
    pend = _empty(k, "cm_pendulum", (0, -0.3, 4.45))                                            # behind the kid
    _adopt([k.box((0.07, 0.03, 1.3), (0, -0.3, 3.8), brass, rough=0.35, bevel=0.0),
            k.cyl(0.3, 0.06, (0, -0.3, 3.05), brass, rot=(90, 0, 0), sides=24, rough=0.25)], pend, (0, -0.3, 4.45))
    pend.rotation_euler = (0, math.radians(0 if frozen else 12), 0)
    g = _group(k, "kid", [], kid)                                # Theo in the case (hidden unless "kid")
    _cm_kid(k, g)
    _hide_tree(g, not kid)
    door = _empty(k, "cm_door", (0.7, 0.68, 3.25))                                              # hinge: +x side
    fr = [k.box((0.12, 0.08, 2.25), (0.64, 0.68, 3.25), brass, rough=0.4, bevel=0.02),          # frame bars
          k.box((0.12, 0.08, 2.25), (-0.64, 0.68, 3.25), brass, rough=0.4, bevel=0.02),
          k.box((1.4, 0.08, 0.12), (0, 0.68, 4.32), brass, rough=0.4, bevel=0.02),
          k.box((1.4, 0.08, 0.12), (0, 0.68, 2.18), brass, rough=0.4, bevel=0.02),
          k.sphere(0.07, (-0.55, 0.75, 3.2), brass, rough=0.3)]                                 # knob
    pane = k.box((1.18, 0.03, 2.02), (0, 0.7, 3.25), "#e6f2f6", rough=0.05, bevel=0.0)
    pane.data.materials[0] = proplib._glass("#e6f2f6", 0.09)
    _adopt(fr + [pane], door, (0.7, 0.68, 3.25))
    door.rotation_euler = (0, 0, math.radians(-100 if open_ else 0))
    k.box((2.4, 1.6, 0.3), (0, 0, 4.85), trim, rough=0.55, bevel=0.08)                         # waist cornice

    # -- the hood: the whole front is the clock face
    hx, hz = CM_HUB
    k.box((2.8, 1.5, 2.6), (0, 0, 6.2), wood, rough=0.6, bevel=0.12)
    for sx in (-1, 1):                                                                          # hood columns
        k.cyl(0.13, 2.5, (sx * 1.3, 0.72, 6.2), brass, sides=12, rough=0.35)
    for nm, col, em in (("plain", "#f3ecd9", 0.25), ("red", "#e8382c", 1.4), ("white", "#fff4dc", 1.2)):
        _group(k, "dial_" + nm, [k.cyl(1.2, 0.1, (0, 0.78, hz), col, rot=(90, 0, 0), sides=40, emit=em, rough=0.4)],
               nm == state_face)                                                                # face plates
    k.torus(1.2, 0.09, (0, 0.82, hz), brass, rot=(90, 0, 0), seg=40)                           # bezel
    for i in range(12):                                                                         # bold ticks
        a = math.radians(i * 30)
        ln, w = (0.34, 0.14) if i % 3 == 0 else (0.2, 0.08)
        rr = 1.02 - ln / 2
        k.box((w, 0.04, ln), (-math.sin(a) * rr, 0.85, hz + math.cos(a) * rr), ink, rot=(0, -i * 30, 0), bevel=0.0)
    ha, ma = clock_angles("7:40" if frozen else "12:00")
    for nm, length, width, y, ang in (("cm_hour", 0.62, 0.17, 0.88, ha), ("cm_min", 0.92, 0.12, 0.9, ma)):
        piv = _empty(k, nm, (hx, y, hz))                                                         # hands on pivots
        before = set(k.root.children)
        _clock_hand(k, (hx, hz), 0, length, width, ink, y)                                      # built at 12 ...
        _adopt([o for o in k.root.children if o not in before], piv, (hx, y, hz))
        piv.rotation_euler = (0, math.radians(-ang), 0)                                         # ... then turned
    k.cyl(0.1, 0.08, (0, 0.93, hz), brass, rot=(90, 0, 0), sides=16)                          # centre pin
    # the crack sits on the viewer's lower right (-x) so the 7:40 hands (lower left, +x) stay clear of it
    crack = [(-0.7, -0.38), (-0.55, -0.55), (-0.38, -0.42), (-0.2, -0.6), (-0.02, -0.47), (0.12, -0.62), (0.28, -0.52)]
    for (x0, z0), (x1, z1) in zip(crack, crack[1:]):                                            # jagged crack mouth
        ln = math.hypot(x1 - x0, z1 - z0)
        ang = math.degrees(math.atan2(z1 - z0, x1 - x0))
        k.box((ln + 0.04, 0.04, 0.07), ((x0 + x1) / 2, 0.86, hz + (z0 + z1) / 2), ink, rot=(0, -ang, 0), bevel=0.0)

    # -- the arch over the face: a dark crest with two keyhole eyes (amber / red hunting / out)
    arch = [(1.4 * math.cos(math.radians(a)), 0.85 * math.sin(math.radians(a))) for a in range(0, 181, 15)]
    k.prism(arch, 1.5, (0, 0, 7.5), wood, rot=(90, 0, 0))
    inner = [(1.15 * math.cos(math.radians(a)), 0.66 * math.sin(math.radians(a))) for a in range(0, 181, 15)]
    k.prism(inner, 0.1, (0, 0.72, 7.5), dark, rot=(90, 0, 0))
    k.box((2.9, 1.6, 0.14), (0, 0, 7.5), brass, rough=0.4, bevel=0.03)                         # brass ledge
    for nm, col, em in (("amber", "#ffb020", 8.0), ("red", "#ff2a2a", 8.0), ("off", "#2a1a12", 0.0)):
        eyes = []
        for sx in (-1, 1):
            eyes.append(k.sphere(0.15, (sx * 0.5, 0.79, 7.88), col, scale=(1, 0.4, 1), emit=em, rough=0.3))     # hole
            eyes.append(k.cyl(0.1, 0.22, (sx * 0.5, 0.79, 7.7), col, r2=0.05, sides=8, emit=em, bevel=0.0))    # slot
        _group(k, "eyes_" + nm, eyes, nm == state_eyes)
    k.cyl(0.13, 0.4, (0, 0, 8.5), brass, r2=0.0, sides=10, rough=0.3)                          # finial spike
    k.sphere(0.13, (0, 0, 8.33), brass, rough=0.3)

    # -- long thin iron arms: brass gear shoulders and elbows, clock-hand claws
    for sx, nm in ((-1, "L"), (1, "R")):
        k.cyl(0.34, 0.2, (sx * 1.02, 0, 4.4), brass, rot=(0, 90, 0), sides=16, rough=0.35)    # shoulder gear
        piv = _empty(k, "cm_arm_" + nm, (sx * 1.2, 0, 4.4))
        elb = _cm_arm(k, piv, nm, iron, brass, ink, grip=(pose == "grip"))
        if pose == "reach":
            piv.rotation_euler = (math.radians(92), 0, math.radians(sx * 8))
            elb.rotation_euler = (math.radians(6), 0, 0)
        elif pose == "grip":                     # solved so the claws close at (+-0.6, 1.93, 2.7): CM_GRIP
            piv.rotation_euler = (math.radians(-20), math.radians(sx * -25), math.radians(sx * 40))
            elb.rotation_euler = (math.radians(100), 0, 0)
        else:
            piv.rotation_euler = (math.radians(8), math.radians(sx * 18), 0)
            elb.rotation_euler = (math.radians(55), 0, 0)


def clock_arm(k, red=False, grip=False):
    """ONE arm of the Clock Man, for "a hand comes out of a clock": rooted at its brass shoulder gear at the origin
    and pointing straight along +y (place it behind a wall/dial, yaw it so +y comes out of the clock face, "z" at the
    dial's height). The pivot "cm_reach" slides the whole arm along +y: plan.json "reach_keys" [[w, 0..1]] (0 = all of
    it hidden behind the origin, 1 = out to the claw tips, ~4.8 at scale 1). red: the wrist hub glows red (hunting).
    grip: claws closed (holding a wrist or a collar)."""
    brass, iron, ink = "#c9a227", "#24211f", "#0d0d10"
    reach = _empty(k, "cm_reach", (0, 0, 0))
    sh = _empty(k, "cm_arm_R", (0, 0, 0), reach)
    _adopt([k.cyl(0.34, 0.2, (0, 0, 0), brass, rot=(0, 90, 0), sides=16, rough=0.35)], sh)
    elb = _cm_arm(k, sh, "R", iron, brass, ink, grip=grip)
    if red:
        _adopt([k.sphere(0.27, (0, 0, -2.0), "#ff2a2a", emit=5.0, rough=0.3)], elb)                # glowing hub
    sh.rotation_euler = (math.radians(90), 0, 0)                                               # straight out (+y)
    elb.rotation_euler = (0, 0, 0)


def giant(k, pose="down", mouth_open=False, tape=False, frozen=False, joe=False, sleep=False, cry=False):
    """The hungry giant: big belly, huge mouth, tusks, chunky bare toes. Kid-sized units like the
    other creatures: about 9 tall at scale 1, so scale 2.5 is about 22 studs.
    pose "down" (arms hanging) | "grab" (right fist held out at chest height) | "lift" (right fist high over the mouth).
    Fist centres (x, y, z at scale 1) are in GIANT_FIST, so plan.json can put a person in the fist."""
    if frozen:
        skin = skin2 = "#a9ddf5"
        shorts, hair, lip, inside, tongue = "#6fa8c9", "#e8f7ff", "#6fa8c9", "#3b6f8f", "#8fc4de"
    else:
        skin, skin2 = "#d99a6c", "#e6ab7d"
        shorts, hair, lip, inside, tongue = "#5b4326", "#3a2414", "#9c4a3c", "#3d0b10", "#e8607a"
    if joe:                                            # Too Slow Joe: violet sky giant, red headband
        skin, skin2, shorts, hair, lip = "#8b7fe0", "#a79cee", "#f59e0b", "#1e1b4b", "#4c3f9e"
    for sx in (-1, 1):                                                             # bare feet with chunky toes, legs
        k.box((1.5, 1.7, 0.65), (sx * 1.15, 0.45, 0.33), skin, rough=0.8, bevel=0.22)
        k.sphere(0.46, (sx * 0.72, 1.55, 0.42), skin2, scale=(1, 1.25, 0.9), rough=0.7)           # BIG toe
        k.box((0.4, 0.1, 0.22), (sx * 0.72, 2.07, 0.58), "#f3e2cf", bevel=0.05)                    # toenail
        for j, r in enumerate((0.27, 0.23, 0.2)):
            k.sphere(r, (sx * (1.2 + 0.34 * j), 1.4 - 0.1 * j, 0.27), skin2, rough=0.7)
        k.box((1.15, 1.2, 2.1), (sx * 1.05, 0.0, 1.6), skin, rough=0.8, bevel=0.3)
        k.box((1.4, 1.5, 0.9), (sx * 0.95, 0.0, 2.75), shorts, rough=0.9, bevel=0.15)
    k.box((3.5, 2.1, 0.9), (0, 0.0, 3.15), shorts, rough=0.9, bevel=0.2)
    k.box((3.4, 0.2, 0.28), (0, 1.07, 3.5), "#c9a227", bevel=0.05)                                   # rope belt
    k.sphere(2.0, (0, 0.2, 4.5), skin, scale=(1.05, 0.82, 0.82), rough=0.75)                       # belly
    k.sphere(0.14, (0, 1.83, 4.25), lip, scale=(1, 0.5, 1))                                         # belly button
    k.box((4.2, 2.0, 1.4), (0, -0.1, 5.35), skin, rough=0.8, bevel=0.55)                            # shoulders
    # head: the mouth takes up the lower half
    k.box((3.0, 2.4, 1.7), (0, 0.35, 7.75), skin2, rough=0.75, bevel=0.45)                          # skull
    for sx in (-1, 1):
        if sleep or cry:                       # eyes squeezed shut (asleep: a calm line; crying: ^ ^)
            if sleep:
                k.box((0.62, 0.12, 0.1), (sx * 0.65, 1.6, 7.92), "#111111", bevel=0.03)
            else:
                for s2 in (-1, 1):
                    k.box((0.36, 0.12, 0.1), (sx * 0.65 + s2 * 0.15, 1.62, 7.98), "#111111",
                          rot=(0, s2 * -28, 0), bevel=0.03)
        else:
            k.sphere(0.34, (sx * 0.65, 1.55, 8.0), "#ffffff", scale=(1, 0.5, 1), rough=0.3)
            k.sphere(0.15, (sx * 0.6, 1.73, 7.95), "#111111", scale=(1, 0.5, 1), rough=0.2)
        brow = 24 if cry else (-4 if sleep else -18)                                             # sad / calm / angry
        k.box((0.95, 0.2, 0.22), (sx * 0.65, 1.65, 8.42 + (0.06 if cry else 0)), hair, rot=(0, sx * brow, 0),
              bevel=0.06)
        k.sphere(0.45, (sx * 1.62, 0.2, 7.5), skin, scale=(0.55, 0.8, 1.1), rough=0.8)              # ears
        if cry:                                # two waterfalls of tears down the cheeks and off the belly
            tear = "#5cc8ff"
            k.box((0.32, 0.22, 1.9), (sx * 0.72, 1.72, 6.95), tear, rough=0.1, emit=0.25, bevel=0.08)
            k.box((0.3, 0.4, 0.22), (sx * 0.72, 1.95, 6.05), tear, rot=(-30, 0, 0), rough=0.1, emit=0.25, bevel=0.08)
            for j, (dy, dz) in enumerate(((2.35, 5.2), (2.55, 4.2), (2.45, 3.0))):
                k.sphere(0.2 - 0.03 * j, (sx * (0.8 + 0.12 * j), dy, dz), tear, scale=(1, 1, 1.4), rough=0.1,
                         emit=0.25)
    k.sphere(0.36, (0, 1.72, 7.5), skin, scale=(1.15, 0.9, 0.85), rough=0.7)                       # nose
    for x, z, a in ((-0.7, 8.75, -25), (0.0, 8.9, 5), (0.65, 8.72, 28)):                             # hair tufts
        k.box((0.55, 0.7, 0.5), (x, 0.3, z), hair, rot=(0, a, 0), bevel=0.14)
    if mouth_open:
        k.box((2.5, 1.7, 1.7), (0, 0.5, 6.2), inside, rough=0.9, bevel=0.25)                        # mouth cavity
        k.box((2.9, 2.2, 0.5), (0, 0.55, 5.2), skin2, rough=0.75, bevel=0.2)                        # dropped jaw
        for sx in (-1, 1):
            k.box((0.28, 1.9, 1.8), (sx * 1.35, 0.5, 6.1), skin2, rough=0.75, bevel=0.1)            # cheeks
        k.box((2.5, 0.2, 0.16), (0, 1.62, 5.42), lip, bevel=0.05)
        k.box((2.5, 0.2, 0.16), (0, 1.52, 6.98), lip, bevel=0.05)
        k.box((1.4, 1.5, 0.24), (0, 1.15, 5.56), tongue, rot=(-6, 0, 0), bevel=0.1)
        for x in (-0.82, -0.28, 0.28, 0.82):
            k.box((0.38, 0.2, 0.36), (x, 1.45, 6.73), "#fff6d8", bevel=0.05)                        # top teeth
        for sx in (-1, 1):
            k.cyl(0.2, 0.65, (sx * 0.95, 1.55, 5.75), "#fff6d8", r2=0.02, sides=8, bevel=0.0)        # tusks
    else:
        k.box((2.9, 2.2, 1.35), (0, 0.45, 6.25), skin2, rough=0.75, bevel=0.35)                     # shut jaw
        k.box((2.2, 0.14, 0.2), (0, 1.57, 6.52), inside, bevel=0.04)
        for sx in (-1, 1):
            k.cyl(0.2, 0.6, (sx * 0.8, 1.66, 6.72), "#fff6d8", r2=0.02, sides=8, bevel=0.0)          # tusks
    if joe:
        k.box((3.15, 2.55, 0.42), (0, 0.35, 8.68), "#ef4444", bevel=0.08)                          # sweatband
        k.box((1.5, 0.12, 0.2), (0, 1.62, 6.18), "#ffffff", bevel=0.04)                            # smug grin
    if tape:
        for z, a in ((6.55, 7), (6.35, -9), (6.7, -3)):
            k.box((2.7, 0.08, 0.34), (0, 1.76 + z * 0.002 * a / 7, z), "#c3c7cf", rot=(0, a, 0), rough=0.35, bevel=0.02)
    if frozen:                                                                                     # snow + icicles
        k.box((3.1, 2.5, 0.35), (0, 0.35, 9.05), "#ffffff", rough=0.6, bevel=0.15)
        for sx in (-1, 1):
            k.box((1.5, 1.9, 0.3), (sx * 1.45, -0.1, 6.15), "#ffffff", rough=0.6, bevel=0.12)
        for x in (-1.1, -0.6, 0.0, 0.55, 1.1):
            k.cyl(0.02, 0.7, (x, 1.68, 5.1), "#e8f7ff", r2=0.14, sides=6, emit=0.4, bevel=0.0)

    def limb(a, b, th, color):
        """A box from point a to point b."""
        from mathutils import Vector
        d = Vector(b) - Vector(a)
        o = k.box((th, th, d.length + th * 0.5), tuple((Vector(a) + Vector(b)) / 2), color, rough=0.8, bevel=th * 0.3)
        o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()

    for sx in (-1, 1):
        sh = (sx * 2.35, 0.0, 5.6)
        mode = pose if sx > 0 else "down"
        if mode == "down":
            el, hand = (sx * 3.0, 0.15, 4.0), (sx * 3.05, 0.5, 2.55)
        elif mode == "grab":
            el, hand = (3.4, 1.2, 4.1), GIANT_FIST["grab"]
        elif mode in ("up", "yank", "low"):                       # open palm: offered high, snatched back, held low
            el = {"up": (4.1, 0.5, 6.4), "yank": (4.2, -1.2, 6.9), "low": (3.8, 1.2, 3.9)}[mode]
            hand = GIANT_FIST[mode]
            limb(sh, el, 1.15, skin)
            limb(el, hand, 1.0, skin2)
            x, y, z = hand
            k.box((1.7, 0.65, 1.5), (x, y, z), skin2, rough=0.8, bevel=0.22)                         # palm
            for j in (-0.63, -0.21, 0.21, 0.63):
                k.box((0.36, 0.5, 1.05), (x + j, y, z + 1.15), skin, rough=0.8, bevel=0.14)          # fingers
            k.box((0.9, 0.5, 0.4), (x - 1.15, y, z - 0.1), skin, rough=0.8, bevel=0.14)              # thumb
            continue
        else:
            el, hand = (3.5, 1.2, 7.4), GIANT_FIST["lift"]
        limb(sh, el, 1.15, skin)
        limb(el, hand, 1.0, skin2)
        k.box((1.45, 1.35, 1.2), hand, skin, rough=0.8, bevel=0.38)                                  # fist
        for j in (-0.42, 0.0, 0.42):
            k.box((0.34, 0.35, 0.95), (hand[0] + j, hand[1] + 0.68, hand[2] - 0.05), skin2, rough=0.8, bevel=0.13)


def _limb(k, a, b, th, color, rough=0.8):
    """A box from point a to point b (th thick)."""
    from mathutils import Vector
    d = Vector(b) - Vector(a)
    o = k.box((th, th, d.length + th * 0.5), tuple((Vector(a) + Vector(b)) / 2), color, rough=rough, bevel=th * 0.3)
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    return o


def old_year(k, pose="down", head_down=False, sand="low"):
    """2026-12-22: the Old Year, an old giant in a long grey robe who leaves town at midnight with every
    sleeper. "giant:old_year[:pinch|:carry|:fist][:down][:empty]" (a branch of the giant, so it is always solid and
    counts as a giant for the picture check). About 9.3 tall at scale 1 (scale 14 = ~130 studs), facing +y.
    Bald dome with a wispy white fringe, sad bushy brows, small tired eyes, a big soft nose, a white beard to the belt,
    a gold sash reading "2026" (shoulder to hip, screen-left to screen-right), a rope belt, an hourglass on his left hip
    (gold sand: low = the last grains in the top bulb, empty = all run out), wide sleeves, toes peeking out under
    the hem.
    pose "down" (both arms hanging) | "pinch" (RIGHT arm reaching forward-down, finger and thumb pinched: grips a
    chair) | "carry" (LEFT palm up, cupped at chest: people ride it) | "fist" (the left hand closed there, on nothing).
    "pinch" also keeps the left palm cupped (he lifts with the right and carries with the left). Grip points (scale 1)
    are in GIANT_FIST "pinch" / "carry" / "fist". down = head tipped ~30 deg down toward the left hand."""
    skin, skin2 = "#e7b896", "#f0c7a6"
    robe, robe2, robe_dark = "#8b909c", "#9aa0ab", "#6b707b"
    white, rope, gold, ink = "#f4f4f2", "#a7814f", "#e8b923", "#4a3500"
    # feet + the robe's skirt (a flared cone to the hem) and the hem trim
    for sx in (-1, 1):
        k.box((1.05, 1.5, 0.55), (sx * 0.85, 1.25, 0.28), skin, rough=0.8, bevel=0.2)
        for j, r in enumerate((0.25, 0.21, 0.18)):
            k.sphere(r, (sx * (0.6 + 0.3 * j), 1.95 - 0.08 * j, 0.25), skin2, rough=0.7)
    k.cyl(2.1, 3.05, (0, 0, 0.3 + 3.05 / 2), robe, r2=1.72, sides=28, rough=0.9, bevel=0.0)
    k.cyl(2.16, 0.32, (0, 0, 0.42), robe_dark, r2=2.12, sides=28, rough=0.9, bevel=0.0)
    # upper body (rounded, a little stooped: the chest leans forward)
    k.box((3.7, 2.6, 3.1), (0, 0.15, 4.75), robe2, rough=0.9, bevel=0.6)
    k.box((4.1, 2.3, 1.1), (0, -0.05, 6.0), robe2, rough=0.9, bevel=0.5)                           # shoulders
    k.box((1.2, 0.5, 2.6), (0, -1.15, 5.7), robe_dark, rough=0.9, bevel=0.3)                       # hunch
    k.cyl(1.86, 0.36, (0, 0.05, 3.33), rope, sides=28, rough=0.85, bevel=0.06)                     # rope belt
    for dx, dz in ((0.35, 2.75), (0.6, 2.45)):
        k.box((0.18, 0.18, 0.8), (dx, 1.72, dz), rope, rot=(0, -12, 0), bevel=0.06)                # belt tassels
    # the gold sash: his right shoulder (+x, screen-left) to his left hip (-x, screen-right), "2026" on it
    import sets_school
    a_ = math.degrees(math.atan2(2.75, 2.35))
    k.box((0.85, 0.12, 3.75), (0.05, 1.47, 4.68), gold, rot=(0, a_, 0), rough=0.35, emit=0.15, bevel=0.04)
    k.box((0.95, 0.1, 0.9), (1.55, 0.6, 6.25), gold, rot=(0, 0, -30), rough=0.35, emit=0.15, bevel=0.04)  # over the shoulder
    t = sets_school.text("2026", (-0.8, 1.56, 3.96), 0.5, ink, rot=(math.radians(90), math.radians(a_ - 90),
                                                                      math.radians(180)), extrude=0.02)
    t.parent = k.root
    # the hourglass on his left hip (-x): wooden caps + posts, glass bulbs, gold sand
    hx, hy, hz = -2.02, 0.95, 2.55
    wood, glass = "#6b4423", "#d8eef8"
    for dz in (-0.72, 0.72):
        k.cyl(0.5, 0.14, (hx, hy, hz + dz), wood, sides=16, rough=0.6, bevel=0.03)
    for a in (0, 120, 240):
        k.cyl(0.05, 1.3, (hx + 0.42 * math.cos(math.radians(a)), hy + 0.42 * math.sin(math.radians(a)), hz), wood,
              sides=6, rough=0.6, bevel=0.0)
    for bulb in (k.cyl(0.36, 0.62, (hx, hy, hz + 0.34), glass, r2=0.06, rot=(180, 0, 0), sides=18, bevel=0.0),
                 k.cyl(0.36, 0.62, (hx, hy, hz - 0.34), glass, r2=0.06, sides=18, bevel=0.0)):  # lower bulb: wide end down
        bulb.data.materials[0] = proplib._glass(glass, 0.12)          # see-through, so the sand inside shows
    k.cyl(0.33, 0.36, (hx, hy, hz - 0.47), gold, r2=0.14, sides=18, rough=0.6, emit=0.6, bevel=0.0)   # the pile below
    if sand != "empty":
        k.cyl(0.04, 0.1, (hx, hy, hz + 0.12), gold, r2=0.09, sides=10, rough=0.6, emit=0.6, bevel=0.0)  # last grains (inside the glass)
        k.cyl(0.025, 0.24, (hx, hy, hz - 0.08), gold, sides=6, rough=0.6, emit=0.8, bevel=0.0)          # the trickle
    k.box((0.16, 0.5, 0.16), (hx + 0.15, hy - 0.3, hz + 0.85), rope, bevel=0.04)                     # tied to the belt
    # head (on a neck pivot so ":down" can tip it): bald dome, fringe, brows, tired eyes, nose, ears, the beard
    before = set(k.root.children)
    hy0, hz0 = 0.55, 7.55                                                                              # head centre
    k.box((2.7, 2.5, 2.3), (0, hy0, hz0), skin, rough=0.75, bevel=0.6)
    k.sphere(1.36, (0, hy0 - 0.05, hz0 + 0.75), skin, scale=(1.0, 0.95, 0.62), rough=0.55)          # bald dome
    for sx in (-1, 1):
        k.sphere(0.42, (sx * 1.45, hy0 - 0.15, hz0 - 0.05), skin, scale=(0.5, 0.75, 1.0), rough=0.8)  # ears
        for j, (dy, dz) in enumerate(((0.25, 0.35), (-0.35, 0.45), (-0.95, 0.3))):                  # side fringe
            k.blob(0.38, (sx * 1.38, hy0 + dy, hz0 + dz), white, scale=(0.6, 0.9, 0.8), rough=0.95)
        ex = sx * 0.6
        k.sphere(0.21, (ex, hy0 + 1.23, hz0 + 0.12), "#ffffff", scale=(1, 0.5, 0.8), rough=0.3)         # eye
        k.sphere(0.11, (ex - sx * 0.02, hy0 + 1.33, hz0 + 0.08), "#1b1b1b", scale=(1, 0.5, 1), rough=0.2)
        k.box((0.52, 0.2, 0.17), (ex, hy0 + 1.32, hz0 + 0.27), skin2, rot=(0, -sx * 10, 0), bevel=0.06)  # heavy lid
        k.box((0.95, 0.42, 0.34), (ex, hy0 + 1.26, hz0 + 0.62), white, rot=(0, sx * 24, 0), rough=0.95,
              bevel=0.12)                                                                              # sad bushy brow
        k.box((0.3, 0.06, 0.06), (ex + sx * 0.1, hy0 + 1.26, hz0 - 0.2), "#c98f6e", rot=(0, sx * 15, 0), bevel=0.02)
    k.blob(0.6, (0, hy0 - 1.05, hz0 + 0.25), white, scale=(1.6, 0.5, 0.75), rough=0.95)               # back fringe
    k.sphere(0.46, (0, hy0 + 1.43, hz0 - 0.32), skin2, scale=(1.0, 0.85, 0.95), rough=0.6)            # big soft nose
    for sx in (-1, 1):                                                                                 # moustache
        k.blob(0.34, (sx * 0.42, hy0 + 1.32, hz0 - 0.68), white, scale=(1.2, 0.6, 0.55), rough=0.95)
    # the beard: stacked tapered slabs from the cheeks down to the belt, in front of the chest
    for i, (w, z, y) in enumerate(((2.5, 6.95, 1.28), (2.25, 6.35, 1.52), (1.85, 5.75, 1.62), (1.4, 5.15, 1.66),
                                   (0.95, 4.6, 1.62), (0.55, 4.12, 1.58))):
        k.box((w, 0.62 - i * 0.04, 0.78), (0, y, z), white if i % 2 == 0 else "#ececea", rough=0.95,
              bevel=min(0.25, w * 0.2))
    head_objs = [o for o in k.root.children if o not in before]
    neck = _empty(k, "oy_neck", (0, 0.4, 6.4))
    _adopt(head_objs, neck, (0, 0.4, 6.4))
    if head_down:
        neck.rotation_euler = (math.radians(-30), 0, 0)
    # arms: wide grey sleeves, bare hands
    for sx in (-1, 1):
        sh = (sx * 2.1, 0.0, 5.95)
        if sx > 0 and pose == "pinch":                                         # right: reach forward-down, pinch
            el, wr = (2.75, 1.55, 5.0), (2.35, 3.15, 4.15)
        elif sx < 0 and pose in ("carry", "fist", "pinch"):                    # left: forearm level, palm up at chest
            el, wr = (-2.55, 0.55, 4.45), (-1.75, 1.95, 4.55)
        else:
            el, wr = (sx * 2.45, 0.2, 4.35), (sx * 2.5, 0.55, 2.95)
        _limb(k, sh, el, 1.15, robe2, rough=0.9)
        _limb(k, el, wr, 1.05, robe2, rough=0.9)
        from mathutils import Vector
        d = (Vector(wr) - Vector(el)).normalized()
        cuff = Vector(wr) - d * 0.15
        c = k.cyl(0.78, 0.55, tuple(cuff), robe_dark, r2=0.86, sides=16, rough=0.9, bevel=0.03)          # wide cuff
        c.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
        x, y, z = wr
        if sx > 0 and pose == "pinch":
            px, py, pz = GIANT_FIST["pinch"]
            k.box((0.8, 0.85, 0.7), (x, y + 0.45, z - 0.1), skin, rough=0.8, bevel=0.22)                # hand
            _limb(k, (x - 0.15, y + 0.75, z + 0.1), (px, py, pz + 0.12), 0.26, skin2)                   # index
            _limb(k, (x - 0.4, y + 0.45, z - 0.3), (px, py, pz - 0.12), 0.28, skin2)                    # thumb
            for j, dx in enumerate((0.12, 0.34)):                                                      # curled fingers
                k.box((0.24, 0.4, 0.3), (x + dx, y + 0.85, z - 0.25 - 0.08 * j), skin2, bevel=0.08)
        elif sx < 0 and pose in ("carry", "pinch"):
            cx, cy, cz = GIANT_FIST["carry"]
            k.box((1.0, 0.82, 0.22), (cx, cy, cz - 0.11), skin2, rough=0.75, bevel=0.08)                # palm
            # fingers curled up at the +y edge: a low lip (~0.15 above the palm = ~2 studs at scale 14), so the
            # people standing in it stay in view
            for j in (-0.36, -0.12, 0.12, 0.36):
                k.box((0.22, 0.26, 0.24), (cx + j, cy + 0.5, cz + 0.02), skin, rot=(-20, 0, 0), rough=0.8,
                      bevel=0.08)
            k.box((0.24, 0.45, 0.3), (cx + 0.6, cy - 0.05, cz + 0.05), skin, rot=(0, 15, 0), bevel=0.08)  # thumb
            k.box((0.2, 0.7, 0.14), (cx - 0.5, cy, cz + 0.02), skin, bevel=0.05)                       # outer edge
        elif sx < 0 and pose == "fist":
            fx, fy, fz = GIANT_FIST["fist"]
            k.box((1.0, 0.95, 0.8), (fx, fy, fz), skin, rough=0.8, bevel=0.3)                           # closed fist
            for j in (-0.33, -0.11, 0.11, 0.33):
                k.box((0.22, 0.25, 0.6), (fx + j, fy + 0.5, fz + 0.02), skin2, rough=0.8, bevel=0.09)
            k.box((0.28, 0.6, 0.3), (fx + 0.5, fy + 0.1, fz + 0.3), skin2, bevel=0.08)
        else:
            k.box((0.8, 0.7, 0.95), (x, y + 0.05, z - 0.55), skin, rough=0.8, bevel=0.25)               # hanging hand
            k.box((0.25, 0.35, 0.5), (x - sx * 0.45, y + 0.25, z - 0.4), skin2, bevel=0.08)


def old_year_hand(k):
    """"giant:old_year:hand": ONLY the Old Year's right forearm and pinching hand, reaching straight DOWN (for the
    hand through Mr. Fogg's ceiling): the pinch point (finger and thumb tips) at the origin, the hand above it, the
    bare wrist and the wide grey sleeve rising along +z to z ~6 (at scale 1; scale ~10 = finger and thumb ~2.5
    thick). Hide the root above the ceiling and bring it down with "z" keys."""
    # The back of the hand faces the camera (+y), the fingers point down; it is his RIGHT hand, so the thumb is on
    # the screen-right (-x). Index finger and thumb come down and meet at the origin; the other three fingers curl
    # under toward the palm (-y). Knuckles, nails, knuckle creases and a few age spots make it read as an old man's
    # hand up close.
    skin, skin2, robe2, robe_dark = "#e7b896", "#f0c7a6", "#9aa0ab", "#6b707b"
    nail, crease, spot = "#f6e2d3", "#d9a184", "#c8936f"
    o = 0.12                                                        # shift so the fingertips meet at x 0
    k.box((1.08, 0.52, 1.0), (0.08 + o, 0.0, 1.38), skin, rough=0.75, bevel=0.22)                 # back of the hand
    knuckles = {"index": -0.28, "middle": -0.02, "ring": 0.24, "pinky": 0.48}
    for name, x in knuckles.items():
        x += o
        k.sphere(0.15 if name != "pinky" else 0.13, (x, 0.12, 0.88), skin2, rough=0.7)            # knuckle
        for dz, w in ((-0.035, 0.09), (0.035, 0.12)):                                             # knuckle creases
            k.box((w, 0.015, 0.016), (x, 0.268, 0.88 + dz), crease, rough=0.8, bevel=0.0)
        if name == "index":
            continue
        th = 0.25 if name != "pinky" else 0.21
        _limb(k, (x, 0.05, 0.86), (x, -0.04, 0.44), th, skin, rough=0.75)                         # curled down...
        _limb(k, (x, -0.04, 0.44), (x, -0.32, 0.56), th * 0.94, skin2, rough=0.75)               # ...and under
    # the pinch: the index finger hooks down and back (no longer than the curled fingers, so it doesn't read as
    # pointing) and the thumb comes across from the side to meet its tip just under the knuckle row
    ix = knuckles["index"] + o
    tip = (ix + 0.06, -0.2, 0.3)                                                                  # where they meet
    _limb(k, (ix, 0.05, 0.86), (ix - 0.01, 0.0, 0.5), 0.27, skin, rough=0.75)                     # index, 1st joint
    _limb(k, (ix - 0.01, 0.0, 0.5), tip, 0.25, skin2, rough=0.75)                                 # hooked back
    k.sphere(0.13, (ix - 0.01, 0.0, 0.5), skin, rough=0.75)                                       # its middle knuckle
    k.box((0.15, 0.03, 0.16), (ix + 0.03, -0.08, 0.36), nail, rot=(-55, 0, 0), rough=0.35, bevel=0.03)  # index nail
    _limb(k, (-0.38 + o, -0.08, 1.1), (-0.44 + o, -0.14, 0.62), 0.33, skin, rough=0.75)           # thumb
    _limb(k, (-0.44 + o, -0.14, 0.62), tip, 0.29, skin2, rough=0.75)
    k.sphere(0.15, (-0.44 + o, -0.14, 0.62), skin, rough=0.75)                                     # thumb joint
    k.box((0.04, 0.16, 0.17), (-0.36 + o, -0.18, 0.44), nail, rot=(0, 40, 0), rough=0.35, bevel=0.03)  # thumbnail
    for (x, z, r) in ((0.3, 1.55, 0.06), (0.05, 1.25, 0.045), (0.42, 1.2, 0.05)):                 # age spots
        k.cyl(r, 0.02, (x + o, 0.265, z), spot, rot=(90, 0, 0), sides=10, rough=0.8, bevel=0.0)
    k.cyl(0.44, 0.95, (0.08 + o, 0.0, 2.3), skin, r2=0.48, sides=16, rough=0.75, bevel=0.03)     # wrist
    k.cyl(0.64, 0.5, (0.08 + o, 0.0, 2.85), robe_dark, r2=0.74, sides=18, rough=0.9, bevel=0.03)  # cuff
    k.cyl(0.7, 3.4, (0.08 + o, 0.0, 4.8), robe2, sides=18, rough=0.9, bevel=0.03)                 # sleeve
    for ob in list(k.root.children):                                 # the pinch point (fingertips) to the origin
        ob.location = (ob.location[0] - tip[0], ob.location[1] - tip[1], ob.location[2] - tip[2])


PRESENT_COLORS = {"red": ("#e11d48", "#facc15"), "blue": ("#2563eb", "#f8fafc"), "green": ("#16a34a", "#ef4444"),
                  "purple": ("#7e22ce", "#facc15"), "pink": ("#ec4899", "#a7f3d0"), "orange": ("#f97316", "#2563eb")}


def present(k, color="red", opened=False, hat=False, holes=False):
    """A person turned into a wrapped present: chunky box, ribbon cross, big bow, two worried eyes on the front.
    opened = lid off and leaning at the side, torn paper around. hat = the Mayor's top hat on the lid.
    holes = a real gift box with something alive inside (a puppy): no face, round air holes punched
    in the front and both sides."""
    body, rib = PRESENT_COLORS.get(color, PRESENT_COLORS["red"])
    if not opened:
        k.box((2.5, 2.2, 2.1), (0, 0, 1.05), body, rough=0.45, bevel=0.1)
        k.box((2.7, 2.4, 0.5), (0, 0, 2.3), body, rough=0.45, bevel=0.1)                       # lid
        for size, loc in (((0.42, 2.46, 2.12), (0, 0, 1.06)), ((0.42, 2.48, 0.54), (0, 0, 2.32)),
                          ((2.56, 0.42, 0.2), (0, 0, 0.35)), ((2.74, 0.42, 0.54), (0, 0, 2.325))):
            k.box(size, loc, rib, rough=0.3, bevel=0.02)
        for sx in (-1, 1):                                                                     # bow loops + tails
            k.torus(0.42, 0.15, (sx * 0.48, 0, 2.95), rib, rot=(90, sx * 28, 0), rough=0.3)
            k.box((0.28, 0.12, 0.8), (sx * 0.35, 1.24, 2.15), rib, rot=(0, sx * -35, 0), bevel=0.04)
        k.sphere(0.27, (0, 0, 2.72), rib, rough=0.3)
        if holes:                                                                              # air holes, no face
            hole = "#1a0f0a"
            for x in (-0.85, -0.45, 0.45, 0.85):
                for z in (0.75, 1.4):
                    k.cyl(0.13, 0.06, (x, 1.1, z), hole, rot=(90, 0, 0), sides=14, bevel=0.0)
            for sx in (-1, 1):
                for y in (-0.6, 0.0, 0.6):
                    for z in (0.85, 1.5):
                        k.cyl(0.13, 0.06, (sx * 1.25, y, z), hole, rot=(0, 90, 0), sides=14, bevel=0.0)
        else:
            _eyes(k, 0.62, 1.16, 1.4, r=0.3)
            k.box((0.7, 0.08, 0.14), (0, 1.14, 0.8), "#111111", bevel=0.03)                    # flat little mouth
        if hat:
            k.cyl(0.75, 0.12, (-0.75, 0.2, 2.65), "#111318", rot=(0, -14, 0))
            k.cyl(0.46, 0.95, (-0.88, 0.2, 3.15), "#111318", rot=(0, -14, 0))
            k.cyl(0.48, 0.2, (-0.78, 0.2, 2.82), "#ef4444", rot=(0, -14, 0), bevel=0.0)
    else:
        for size, loc in (((2.5, 0.15, 1.5), (0, 1.05, 0.75)), ((2.5, 0.15, 1.5), (0, -1.05, 0.75)),
                          ((0.15, 2.1, 1.5), (1.18, 0, 0.75)), ((0.15, 2.1, 1.5), (-1.18, 0, 0.75)),
                          ((2.4, 2.1, 0.15), (0, 0, 0.08))):
            k.box(size, loc, body, rough=0.45, bevel=0.03)
        k.box((0.42, 0.18, 1.52), (0, 1.07, 0.76), rib, rough=0.3, bevel=0.0)
        k.box((2.7, 2.4, 0.4), (2.35, -0.2, 0.95), body, rot=(0, 62, 8), rough=0.45, bevel=0.08)    # lid leaning
        k.torus(0.4, 0.14, (2.75, -0.2, 1.35), rib, rot=(90, 55, 0), rough=0.3)
        for i, (x, y, a) in enumerate(((-1.9, 1.0, 20), (-1.4, -0.6, -35), (0.9, 1.9, 55), (-0.4, 1.8, -15),
                                       (1.9, 1.4, 70), (-2.2, 0.1, 5))):
            k.box((0.8, 0.55, 0.05), (x, y, 0.06 + i * 0.01), body if i % 2 else rib, rot=(8, 6, a), bevel=0.0)


MOON_R = 20.0                    # moon_face radius at scale 1 (40 studs across); its base (bottom) sits at z = 0
MOON_FACE_TILT = 16.0            # deg the face centre sits below the equator (it hangs in the sky, looking down)
MOON_GOLD, MOON_SHADE, MOON_RIM, MOON_ROSY = "#f6d77e", "#d9a441", "#fff0bf", "#f08a4b"
MOON_DARK, MOON_MOUTH = "#3a2410", "#2a0e06"
# glow-keyed parts: emission strength = glow level x this (level 2 = normal sky, 3 = a catch, 1 = pout / yard)
MOON_EMIT = {"body": 1.0, "shade": 0.42, "rim": 1.05, "rosy": 0.3, "eye": 0.35, "nose": 0.3}


def _moon_xyz(u, v, lift=0.0, ax0=0.0, az0=0.0):
    """A point on the moon (centre (0, 0, R)): u, v studs right/up on the surface around the direction
    (ax0, az0) (radians; 0, 0 = the front of the face, +y), lifted `lift` studs off the surface."""
    R = MOON_R
    az = az0 + v / R
    ax = ax0 + u / (R * max(0.3, math.cos(az0)))
    r = R + lift
    return (r * math.sin(ax) * math.cos(az), r * math.cos(ax) * math.cos(az), R + r * math.sin(az)), (ax, az)


def _moon_patch(k, pts, mat, lift, ax0=0.0, az0=0.0, cuts=3):
    """A flat 2-D outline (u, v studs) wrapped onto the moon's surface, `lift` studs above it (higher lift = on top)."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new((u, v, 0.0)) for (u, v) in pts]
    es = [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=es)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=cuts, use_grid_fill=True)
    for vt in bm.verts:
        vt.co = _moon_xyz(vt.co.x, vt.co.y, lift, ax0, az0)[0]
    bm.normal_update()
    flip = [f for f in bm.faces if f.normal.dot(f.calc_center_median() - _mvec((0, 0, MOON_R))) < 0]
    if flip:
        bmesh.ops.reverse_faces(bm, faces=flip)
    ob = k._ob(bm, "#000000", (0, 0, 0), (0, 0, 0), 0.6, 0.0, 0.0, True)
    ob.data.materials[0] = mat
    return ob


def _mvec(p):
    from mathutils import Vector
    return Vector(p)


def _ellipse(cu, cv, rx, ry, n=36, a0=0.0, a1=2 * math.pi):
    return [(cu + rx * math.cos(a0 + (a1 - a0) * i / n), cv + ry * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + (0 if a1 - a0 >= 2 * math.pi - 1e-6 else 1))]


def _stroke(line, w):
    """A thick pen line through the (u, v) points, round-capped, as one outline polygon."""
    n = len(line)
    left, right = [], []
    for i, (u, v) in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(n - 1, i + 1)]
        du, dv = b[0] - a[0], b[1] - a[1]
        L = math.hypot(du, dv) or 1.0
        nu, nv = -dv / L * w / 2, du / L * w / 2
        left.append((u + nu, v + nv))
        right.append((u - nu, v - nv))

    def cap(p, q):                     # half circle round p, away from q
        ang = math.atan2(p[1] - q[1], p[0] - q[0])
        return [(p[0] + w / 2 * math.cos(ang + math.pi / 2 - math.pi * j / 6),
                 p[1] + w / 2 * math.sin(ang + math.pi / 2 - math.pi * j / 6)) for j in range(1, 6)]
    return left + cap(line[-1], line[-2]) + right[::-1] + cap(line[0], line[1])


def _moon_bulge(k, u, v, r, mat, scale=(1, 0.5, 1), out=0.0, az0=0.0):
    """A round lump (nose, cheek, lip) sitting on the surface at (u, v), flattened along the surface normal."""
    p, (ax, az) = _moon_xyz(u, v, out, 0.0, az0)
    ob = k.sphere(r, p, "#000000", scale=scale, rough=0.6)
    ob.rotation_euler = (az, 0.0, -ax)            # local +y -> the surface normal
    ob.data.materials[0] = mat
    return ob


def _moon_mats(glow):
    """Fresh materials for one moon (so its glow keys don't touch any other prop). glow: level or [(t, level)]."""
    import bpy
    import sets as S
    keys = glow if isinstance(glow, list) else [(0.0, float(glow))]
    cols = {"body": MOON_GOLD, "shade": MOON_SHADE, "rim": MOON_RIM, "rosy": MOON_ROSY, "eye": "#ffffff",
            "nose": "#efb24e"}
    rough = {"body": 0.75, "shade": 0.8, "rim": 0.7, "rosy": 0.6, "eye": 0.3, "nose": 0.55}
    M = {}
    fps = bpy.context.scene.render.fps or 24
    for nm, col in cols.items():
        m = S.mat("moon_%s" % nm, col, rough[nm], MOON_EMIT[nm] * keys[0][1])
        M[nm] = m
        if len(keys) > 1:
            sock = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
            for t, lv in keys:
                sock.default_value = MOON_EMIT[nm] * lv
                sock.keyframe_insert("default_value", frame=int(round(t * fps)) + 1)
    M["dark"] = S.mat("moon_dark", MOON_DARK, 0.7)
    M["mouth"] = S.mat("moon_mouth", MOON_MOUTH, 0.9)
    M["tongue"] = S.mat("moon_tongue", "#e0566e", 0.5)
    M["pupil"] = S.mat("moon_pupil", "#120a05", 0.25)
    return M


MOON_CRATERS = ((62, 40, 3.0), (-64, 36, 3.3), (-68, -28, 2.8), (66, -34, 3.4), (2, 66, 3.4), (32, 64, 2.0),
                (-28, -66, 2.6), (20, -68, 1.9), (90, 10, 5.0), (-92, -6, 4.4), (122, 38, 4.0), (-128, 22, 5.0),
                (178, 0, 6.0), (148, -40, 4.0), (-160, -34, 3.5), (105, -25, 3.0), (-108, -40, 3.2), (-36, 62, 2.2))
MOON_PEOPLE = ((-60, 24), (62, 16), (-66, -10), (64, -26), (-46, -55), (44, -58), (-18, 63), (20, 61), (-72, 46),
               (74, 42), (-82, -36), (80, -6), (0, -70), (-5, 73), (-88, 8), (88, -48))
MOON_SHIRTS = ("#ef4444", "#3b82f6", "#22c55e", "#a855f7", "#f97316", "#ec4899", "#14b8a6", "#eab308")


def _moon_person(k, ax_deg, az_deg, i):
    """A tiny blocky person (~3.2 tall at scale 1) standing out of the surface, arms up: 'stuck to the moon'."""
    import bpy
    from mathutils import Vector
    ax, az = math.radians(ax_deg), math.radians(az_deg)
    n = Vector((math.sin(ax) * math.cos(az), math.cos(ax) * math.cos(az), math.sin(az)))
    piv = bpy.data.objects.new("moon_kid", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.parent = k.root
    piv.location = n * MOON_R + Vector((0, 0, MOON_R)) - n * 0.15
    piv.rotation_euler = Vector((0, 0, 1)).rotation_difference(n).to_euler()
    piv.rotation_euler.rotate_axis("Z", math.radians(37 * i))
    piv.scale = (1.7, 1.7, 1.7)                                      # ~3.2 tall: reads as people from far away
    shirt = MOON_SHIRTS[i % len(MOON_SHIRTS)]
    skin = ("#f5c9a0", "#c68a5a", "#8d5a3b", "#f2d0b0")[i % 4]
    pants = ("#1e3a8a", "#374151", "#4b2e1a")[i % 3]
    wave = 25 if i % 3 else -15
    parts = [k.box((0.26, 0.28, 0.7), (-0.17, 0, 0.35), pants, bevel=0.04),
             k.box((0.26, 0.28, 0.7), (0.17, 0, 0.35), pants, bevel=0.04),
             k.box((0.72, 0.4, 0.72), (0, 0, 1.05), shirt, bevel=0.06),
             k.box((0.5, 0.5, 0.5), (0, 0, 1.68), skin, bevel=0.08),
             k.box((0.22, 0.22, 0.7), (-0.5, 0, 1.6), shirt, rot=(0, -wave, 0), bevel=0.04),
             k.box((0.22, 0.22, 0.7), (0.5, 0, 1.6), shirt, rot=(0, 25, 0), bevel=0.04)]
    for o in parts:
        loc = o.location.copy()
        o.parent = piv
        o.location = loc


def moon_face(k, mood="smug", glow=2.0, people=False, level=False):
    """The Man in the Moon (2026-12-15): a huge pale-gold glowing ball with crater dimples and a big
    carved face on the front (+y). 40 studs across at scale 1 (base at z = 0, centre at z = 20 x scale); scale ~0.24
    = a 9.6-stud moon sitting in a yard. mood: smug | open (a dark O, cheeks puffed: breathing in) | grin (wide toothy
    open grin) | pout (lower lip out, brows down, lids heavy). glow: emission level (2 normal, 3 a catch, 1 dim) or
    keys [(t_seconds, level), ...]. people: ~16 tiny blocky people stuck round the face's edge.
    The face sits MOON_FACE_TILT deg below the equator (it looks down at cameras below it); level = on the equator,
    for cameras at the moon's own height (the yard moon)."""
    import bmesh
    tilt = 0.0 if level else MOON_FACE_TILT
    M = _moon_mats(glow)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=72, v_segments=44, radius=MOON_R)
    ob = k._ob(bm, "#000000", (0, 0, MOON_R), (0, 0, 0), 0.75, 0.0, 0.0, True)
    ob.data.materials[0] = M["body"]
    for (a, e, r) in MOON_CRATERS:                                   # dimples: a light rim low, a shaded dish above it
        ax0, az0 = math.radians(a), math.radians(e - (tilt if abs(a) < 100 else 0.0))
        _moon_patch(k, _ellipse(0, -0.12 * r, r * 1.16, r * 1.08, n=28), M["rim"], 0.04, ax0, az0, cuts=2)
        _moon_patch(k, _ellipse(0, 0.08 * r, r, r * 0.92, n=28), M["shade"], 0.09, ax0, az0, cuts=2)
    dark = M["dark"]
    FS, VO = 1.38, 1.0                       # the face is drawn on a 20-radius layout, then blown up FS x, raised VO
    TILT = math.radians(-tilt)               # ... and centred below the equator: it looks down at the town

    def P(k_, pts, mat, lift):
        return _moon_patch(k_, [(u * FS, v * FS + VO) for (u, v) in pts], mat, lift, 0.0, TILT)

    def bulge(u, v, r, mat, scale, out=0.0):
        return _moon_bulge(k, u * FS, v * FS + VO, r * FS, mat, scale=scale, out=out * FS, az0=TILT)
    # eyes -------------------------------------------------------------------------------------------------------
    if mood == "open":                                               # wide, round, looking up: the big breath in
        for sx in (-1, 1):
            P(k, _ellipse(sx * 6.5, 5.6, 2.7, 3.1), M["eye"], 0.12)
            P(k, _ellipse(sx * 6.3, 6.4, 1.25, 1.35), M["pupil"], 0.22)
    else:
        lid_v = {"smug": 4.7, "pout": 4.3, "grin": None}[mood]
        look = {"smug": (1.0, -0.4), "pout": (0.0, -1.0), "grin": (0.0, -0.2)}[mood]
        for sx in (-1, 1):
            cu, cv = sx * 6.5, 4.5
            ry = 2.5 if mood == "grin" else 2.1
            P(k, _ellipse(cu, cv, 2.9, ry), M["eye"], 0.12)
            pu = cu + (look[0] if mood == "smug" else -sx * 0.3 if mood == "grin" else 0.0)
            P(k, _ellipse(pu, cv + look[1], 1.2, 1.2), M["pupil"], 0.22)
            if lid_v is not None:                                    # heavy upper lid down to lid_v + its dark edge
                top = [(cu + 3.15 * math.cos(math.pi * j / 24), max(lid_v, cv + (ry + 0.3) * math.sin(math.pi * j / 24)))
                       for j in range(25)]
                P(k, top, M["shade"], 0.3)
                P(k, _stroke([(cu - 3.1, lid_v), (cu, lid_v - 0.15), (cu + 3.1, lid_v)], 0.6), dark, 0.36)
    # brows (u, v points per side; the -x one first) ---------------------------------------------------------------
    brows = {"smug": ([(-9.6, 8.7), (-6.6, 10.6), (-3.7, 9.8)], [(3.6, 8.3), (6.6, 8.6), (9.6, 8.0)]),
             "open": ([(-9.6, 10.4), (-6.6, 12.4), (-3.6, 11.4)], [(3.6, 11.4), (6.6, 12.4), (9.6, 10.4)]),
             "grin": ([(-9.8, 10.4), (-6.6, 9.8), (-3.6, 8.2)], [(3.6, 8.2), (6.6, 9.8), (9.8, 10.4)]),
             "pout": ([(-9.8, 8.6), (-6.6, 7.8), (-3.4, 6.2)], [(3.4, 6.2), (6.6, 7.8), (9.8, 8.6)])}[mood]
    for line in brows:
        P(k, _stroke(line, 1.45), dark, 0.2)
    # nose + cheeks --------------------------------------------------------------------------------------------------
    bulge(0.0, -0.6, 2.3, M["nose"], (0.95, 0.8, 1.0), out=0.5)
    P(k, _stroke([(-2.4, -2.4), (-1.2, -3.0), (0.0, -3.15), (1.2, -3.0), (2.4, -2.4)], 0.5), dark, 0.2)    # nose shadow
    cheek = {"smug": (10.8, -3.8, 3.0, 0.4), "open": (10.4, -5.2, 4.4, 0.62), "grin": (11.2, -3.0, 3.2, 0.45),
             "pout": (10.6, -4.8, 2.6, 0.3)}[mood]
    for sx in (-1, 1):
        bulge(sx * cheek[0], cheek[1], cheek[2], M["rosy"], (1, cheek[3], 0.9))
    # mouth ------------------------------------------------------------------------------------------------------------
    if mood == "smug":                                               # a lopsided smirk, one corner hitched up
        P(k, _stroke([(-6.2, -9.4), (-3.0, -10.4), (0.5, -10.5), (4.0, -9.4), (6.6, -7.4)], 1.35), dark, 0.2)
        P(k, _stroke([(6.0, -6.4), (7.4, -7.9)], 0.7), dark, 0.2)                                     # dimple tick
    elif mood == "open":                                             # the dark O with fat lips round it
        P(k, _ellipse(0.0, -10.0, 3.4, 4.1), M["rosy"], 0.12)
        P(k, _ellipse(0.0, -10.0, 2.4, 3.05), M["mouth"], 0.22)
    elif mood == "grin":                                             # wide open D, top teeth, tongue
        W, top0, depth = 11.0, -7.4, 6.6
        top = [(u, top0 + 2.6 * (u / W) ** 2) for u in [W * (i / 12.0 - 1) * 1.0 for i in range(25)]]
        bot = [(W * math.cos(math.pi * j / 24), top0 + 2.6 - (depth + 2.6) * math.sin(math.pi * j / 24) ** 0.9)
               for j in range(1, 24)]
        mouth = top + bot                                            # left -> right along the top, back along the bottom
        P(k, _stroke(top + [(W, top0 + 2.6)], 0.5), dark, 0.25)
        P(k, mouth, M["mouth"], 0.12)
        P(k, _ellipse(0.0, -13.2, 4.6, 1.9), M["tongue"], 0.2)
        teeth = [(u, top0 + 2.6 * (u / W) ** 2 + 0.05) for u in [W * 0.86 * (i / 10.0 - 1) for i in range(21)]]
        teeth += [(u, v - 1.9) for (u, v) in teeth[::-1]]
        P(k, teeth, M["eye"], 0.26)
        for i in range(-3, 4):
            u = i * 2.55
            v = top0 + 2.6 * (u / W) ** 2
            P(k, _stroke([(u, v - 0.1), (u, v - 1.75)], 0.22), M["shade"], 0.3)
    else:                                                            # pout: frown + a fat lower lip stuck out
        P(k, _stroke([(-5.2, -10.8), (-2.6, -9.5), (0.0, -9.2), (2.6, -9.5), (5.2, -10.8)], 1.1), dark, 0.2)
        bulge(0.0, -11.6, 3.0, M["rosy"], (1.3, 0.75, 0.55), out=0.35)
    if people:
        for i, (a, e) in enumerate(MOON_PEOPLE):
            _moon_person(k, a, e - tilt, i)


EGG_SHELL, EGG_ROT, EGG_BROWN, EGG_STINK = "#efe6c4", "#9bbf5a", "#a0845c", "#8bc34a"


def _egg_surface(a_deg, z):
    """A point on the egg's front-ish surface: angle around z (0 = +y, the face side) at height z."""
    # two stacked ellipsoids: lower (wide) r 1.25 at z 1.3, upper (narrow) r 1.2 at z 1.56 (z semi-axis 1.56)
    r_lo = 1.25 * math.sqrt(max(0.0, 1 - ((z - 1.3) / 1.31) ** 2))
    r_hi = 1.2 * math.sqrt(max(0.0, 1 - ((z - 1.56) / 1.56) ** 2))
    r = max(r_lo, r_hi)
    a = math.radians(a_deg)
    return (r * math.sin(a), r * math.cos(a), z), r


def egg(k, hat=False, grandma=False, hair=None, stink=True):
    """A person turned into an egg gone bad (2026-12-14): a cream egg ~3.1 tall at scale 1, green rot
    speckles, a crack on top, worried eyes and a wobbly mouth on the front (+y), green stink lines rising off it.
    hat = the Mayor's top hat; grandma = grey bun, round glasses and a blue cardigan; hair = '#hex' tuft on top."""
    k.sphere(1.25, (0, 0, 1.3), EGG_SHELL, scale=(1, 1, 1.05), rough=0.55)                # wide bottom
    k.sphere(1.2, (0, 0, 1.56), EGG_SHELL, scale=(1, 1, 1.3), rough=0.55)                 # narrow top
    for i, (a, z, s, c) in enumerate(((70, 1.0, 0.26, EGG_ROT), (115, 1.7, 0.2, EGG_ROT), (-80, 1.3, 0.3, EGG_ROT),
                                      (-130, 2.1, 0.18, EGG_BROWN), (160, 0.8, 0.28, EGG_ROT),
                                      (-35, 0.55, 0.16, EGG_BROWN), (40, 2.55, 0.14, EGG_ROT), (-160, 1.6, 0.22, EGG_BROWN))):
        if grandma and z < 1.4:
            continue                                                                         # under the cardigan
        (x, y, zz), r = _egg_surface(a, z)
        k.sphere(s, (x * 0.985, y * 0.985, zz), c, scale=(1.0, 1.0, 0.75), rough=0.8)          # rot speckles
    for j, (dx, dz, ang) in enumerate(((-0.25, 0.0, 35), (0.05, -0.12, -40), (0.32, 0.02, 30))):   # zigzag crack
        k.box((0.42, 0.07, 0.07), (dx, 0.42, 2.98 + dz), "#5b4a32", rot=(-20, 0, ang), bevel=0.0)
    face_z = 2.0
    _eyes(k, 0.42, 1.1, face_z, r=0.3)
    for sx in (-1, 1):                                                                       # worried brows
        k.box((0.5, 0.08, 0.1), (sx * 0.42, 1.12, face_z + 0.45), "#3b2f22", rot=(0, sx * 18, 0), bevel=0.02)
    for i in range(4):                                                                       # wobbly mouth
        k.box((0.2, 0.08, 0.07), (-0.3 + i * 0.2, 1.22, 1.45 + (0.05 if i % 2 else -0.05)), "#111111",
              rot=(0, 30 if i % 2 else -30, 0), bevel=0.0)
    top = 3.12
    if hat:                                                                                  # the Mayor's top hat
        k.cyl(0.75, 0.12, (0, 0, top - 0.1), "#111318", rot=(-8, 0, 0))
        k.cyl(0.46, 0.95, (0, -0.06, top + 0.4), "#111318", rot=(-8, 0, 0))
        k.cyl(0.48, 0.2, (0, -0.02, top + 0.05), "#22d3ee", rot=(-8, 0, 0), bevel=0.0)    # the Mayor's teal band
        top += 0.95
    if grandma:
        grey = "#c9c9cc"
        k.sphere(0.95, (0, -0.15, 2.72), grey, scale=(1.05, 1.05, 0.48), rough=0.9)        # hair cap
        k.sphere(0.42, (0, -0.25, 3.3), grey, rough=0.9)                                    # bun
        for sx in (-1, 1):                                                                   # round glasses
            k.torus(0.3, 0.045, (sx * 0.42, 1.26, face_z), "#4b5563", rot=(90, 0, 0), rough=0.3)
        k.box((0.24, 0.05, 0.05), (0, 1.3, face_z + 0.05), "#4b5563", bevel=0.0)
        blue, trim = "#4f7fd1", "#e8eefc"
        k.cyl(1.0, 0.92, (0, 0, 0.74), blue, r2=1.29, sides=32, rough=0.95, bevel=0.06)     # cardigan wrapped round
        k.torus(1.28, 0.07, (0, 0, 1.2), trim, rough=0.8)                                    # ribbed top edge
        k.torus(1.0, 0.07, (0, 0, 0.29), trim, rough=0.8)                                    # ribbed hem
        for sx in (-1, 1):
            k.box((0.07, 0.1, 0.92), (sx * 0.12, 1.18, 0.74), trim, rot=(-17, 0, 0), bevel=0.0)        # placket
        for zz, yy in ((0.5, 1.12), (0.78, 1.2), (1.06, 1.28)):                             # buttons
            k.sphere(0.07, (0.0, yy + 0.04, zz), trim)
        top = 3.75
    if hair:                                                                                 # a kid's hair tuft
        for (x, y, h, a) in ((-0.35, 0.1, 0.6, -18), (0.0, 0.2, 0.75, 0), (0.35, 0.1, 0.6, 18), (0.0, -0.3, 0.6, 0)):
            k.box((0.32, 0.32, h), (x, y, 2.95 + h / 2), hair, rot=(10, a, 0), bevel=0.08)
        top = max(top, 3.7)
    if stink:                                                                                # wavy stink lines
        for xi, (x0, ph) in enumerate(((-0.75, 0.0), (0.05, 1.8), (0.8, 3.4))):
            for i in range(9):
                t = i / 8.0
                k.sphere(0.075 + 0.03 * (1 - t), (x0 + 0.22 * math.sin(ph + t * 2 * math.pi), 0.1,
                                                  top + 0.25 + t * 1.5),
                         EGG_STINK, emit=0.5, rough=0.4)


BOARD_KINDS = ("surf", "snow", "skate", "keys", "plank")
BOARD_TALL = {"surf": 3.6, "snow": 3.2, "plank": 3.6}          # upright boards: height (z) at scale 1
BOARD_THICK = {"surf": 0.26, "snow": 0.2, "plank": 0.24}


def _board_face(k, y, z, scale=1.0, sad=False, mustache=False):
    """Worried cartoon face on a board's front (+y) at height z: eyes, brows, a small wobbly mouth."""
    _eyes(k, 0.26 * scale, y, z, r=0.2 * scale)
    for sx in (-1, 1):                                                                       # worried brows
        k.box((0.32 * scale, 0.06, 0.07 * scale), (sx * 0.26 * scale, y + 0.04, z + 0.3 * scale), "#2b2118",
              rot=(0, sx * (24 if sad else 14), 0), bevel=0.02)
    if mustache:                                                                             # Mayor Plank's handlebar
        for sx in (-1, 1):
            k.sphere(0.2 * scale, (sx * 0.17 * scale, y + 0.06, z - 0.36 * scale), "#1c1917", scale=(1.5, 0.6, 0.7),
                     rough=0.9)
            k.sphere(0.1 * scale, (sx * 0.43 * scale, y + 0.06, z - 0.3 * scale), "#1c1917", rough=0.9)   # curled ends
        mz = z - 0.62 * scale
    else:
        mz = z - 0.45 * scale
    for i in range(3):                                                                       # wobbly mouth (one joined
        k.box((0.17 * scale, 0.05, 0.05 * scale), ((-0.14 + i * 0.14) * scale, y + 0.03,    # zigzag, flush on the face)
                                                   mz + (0.025 if i % 2 else -0.025) * scale),
              "#111111", rot=(0, 22 if i % 2 else -22, 0), bevel=0.0)


def board(k, kind="plank", mustache=False, cap=False, flat=False, sad=False):
    """2026-12-14: a person turned into a board, with a worried face on the front (+y).
    surf  = a teal surfboard standing on its tail (3.6 tall), white stripe, fin on the back
    snow  = an orange snowboard standing up (3.2 tall), black bindings on the back
    plank = a plain wooden fence plank (3.6 tall, wood grain, two nails); "mustache" = Mayor Plank's handlebar
    skate = a red skateboard lying flat (2.6 long along y), the face on the deck's nose looking up;
            "cap" = Dad's red cap sitting on the nose
    keys  = an electronic piano keyboard (2.6 wide) on the floor/bench, the face on its raised back panel
    flat  = lay an upright board (surf/snow/plank) on its back, face up, centred on the origin."""
    if kind == "skate":
        deck = "#dc2626"
        k.box((0.85, 2.6, 0.1), (0, 0, 0.36), deck, bevel=0.04)
        for sy in (-1, 1):                                                                     # kicktails
            k.box((0.85, 0.4, 0.1), (0, sy * 1.42, 0.45), deck, rot=(sy * 22, 0, 0), bevel=0.04)
        k.box((0.86, 1.6, 0.02), (0, -0.25, 0.42), "#1f2937", bevel=0.0)                         # grip tape
        for y in (-0.85, 0.85):
            k.box((0.62, 0.14, 0.12), (0, y, 0.25), "#9ca3af", bevel=0.02)
            for x in (-0.34, 0.34):
                k.cyl(0.13, 0.13, (x, y, 0.13), "#facc15", rot=(0, 90, 0))
        # face on the top of the nose (looks up): build it standing, then lay it on the deck
        fz = 0.43
        for sx in (-1, 1):
            k.sphere(0.17, (sx * 0.2, 0.75, fz), "#ffffff", scale=(1, 1.15, 0.5), rough=0.3)
            k.sphere(0.085, (sx * 0.19, 0.8, fz + 0.07), "#111111", scale=(1, 1, 0.5), rough=0.2)
            k.box((0.26, 0.06, 0.05), (sx * 0.2, 1.0, fz + 0.03), "#2b2118", rot=(0, 0, sx * 16), bevel=0.0)
        for i in range(3):
            k.box((0.12, 0.05, 0.04), (-0.12 + i * 0.12, 0.42, fz + 0.02), "#111111",
                  rot=(0, 0, 30 if i % 2 else -30), bevel=0.0)
        if cap:                                                                                # Dad's red cap, on the tail
            k.sphere(0.34, (0, -0.75, fz + 0.04), "#dc2626", scale=(1.0, 1.0, 0.6), rough=0.6)
            k.box((0.48, 0.4, 0.05), (0, -1.15, fz + 0.02), "#b91c1c", bevel=0.02)
        return
    if kind == "keys":
        body, white, black = "#1f2937", "#f8fafc", "#0b0f17"
        k.box((2.6, 0.9, 0.3), (0, 0, 0.15), body, bevel=0.06)
        k.box((2.4, 0.5, 0.06), (0, 0.18, 0.32), white, rough=0.3, bevel=0.0)                   # white keys
        for i in range(15):
            k.box((0.02, 0.5, 0.07), (-1.2 + i * 0.16, 0.18, 0.33), "#9ca3af", bevel=0.0)     # key gaps
        for i in range(14):
            if i % 7 in (2, 6):
                continue
            k.box((0.09, 0.28, 0.1), (-1.12 + i * 0.16, 0.07, 0.37), black, bevel=0.01)       # black keys
        k.box((2.6, 0.25, 0.75), (0, -0.34, 0.6), body, bevel=0.05)                            # raised back panel
        k.box((0.5, 0.04, 0.16), (0.85, -0.2, 0.8), "#38bdf8", emit=1.0, bevel=0.0)           # little screen
        _board_face(k, -0.2, 0.62, scale=0.75, sad=sad)
        return
    tall, thick = BOARD_TALL[kind], BOARD_THICK[kind]
    hold = k.root
    if flat:                                                                                   # lie on the back
        import bpy
        tilt = bpy.data.objects.new(k.name + "_flat", None)
        bpy.context.scene.collection.objects.link(tilt)
        tilt.parent = k.root
        tilt.rotation_euler = (math.radians(90), 0, 0)                                         # +y (face) -> +z
        tilt.location = (0, tall / 2, thick / 2)
    if kind == "surf":
        col, w = "#14b8a6", 1.25
        k.box((w, thick, tall - w), (0, 0, (tall - w) / 2 + w / 2), col, bevel=0.1)
        k.sphere(w / 2, (0, 0, tall - w / 2), col, scale=(1, thick / w * 1.9, 1.15), rough=0.4)     # rounded nose
        k.sphere(w / 2, (0, 0, w / 2), col, scale=(1, thick / w * 1.9, 0.9), rough=0.4)            # rounded tail
        k.box((0.16, thick + 0.02, tall - 0.5), (0, 0, tall / 2), "#f8fafc", bevel=0.0)          # stripe
        k.box((0.08, 0.5, 0.55), (0, -thick / 2 - 0.25, 0.75), "#0f766e", bevel=0.03)             # fin
        face_z = 2.35
    elif kind == "snow":
        col, w = "#f97316", 1.05
        k.box((w, thick, tall - w * 0.6), (0, 0, tall / 2), col, bevel=0.08)
        for z in (w * 0.3, tall - w * 0.3):                                                     # rounded ends
            k.cyl(w / 2, thick, (0, 0, z), col, rot=(90, 0, 0), sides=24)
        for z in (1.0, 2.25):                                                                     # bindings (back)
            k.box((0.8, 0.3, 0.35), (0, -thick / 2 - 0.15, z), "#111318", bevel=0.05)
        k.box((w * 0.9, thick + 0.02, 0.18), (0, 0, 0.55), "#fde047", bevel=0.0)                 # yellow band
        face_z = 1.95
    else:                                                                                         # plank
        col, w = "#b08355", 1.0
        k.box((w, thick, tall), (0, 0, tall / 2), col, rough=0.8, bevel=0.03)
        for i, (x, z0, h) in enumerate(((-0.28, 0.2, 1.3), (0.22, 0.7, 1.6), (-0.05, 2.3, 1.1), (0.33, 2.6, 0.8))):
            k.box((0.04, thick + 0.01, h), (x, 0, z0 + h / 2), "#8a6038", bevel=0.0)              # grain
        k.sphere(0.12, (-0.18, thick / 2, 1.05), "#7a5330", scale=(1.2, 0.3, 0.8))              # knot
        for z in (0.6, tall - 0.6):                                                               # nail heads
            k.cyl(0.07, 0.04, (0.32, thick / 2 + 0.01, z), "#6b7280", rot=(90, 0, 0), sides=10)
        face_z = 2.55
    _board_face(k, thick / 2 + 0.04, face_z, sad=sad, mustache=mustache)
    if flat:
        for ob in list(k.root.children):
            if ob is not tilt:
                ob.parent = tilt


def goat(k, confused=True):
    """A goat, kid-sized, facing +y."""
    w, horn, hoof = "#eeeae0", "#b99a6b", "#4b3a2a"
    k.box((1.5, 2.6, 1.4), (0, -0.1, 1.9), w, rough=0.95, bevel=0.35)
    for x in (-0.5, 0.5):
        for y in (-1.0, 0.75):
            k.box((0.34, 0.34, 1.3), (x, y, 0.75), w, bevel=0.1)
            k.box((0.38, 0.4, 0.25), (x, y, 0.13), hoof, bevel=0.06)
    k.box((0.7, 0.7, 1.1), (0, 1.15, 2.7), w, rot=(-25, 0, 0), bevel=0.2)
    k.box((1.2, 1.05, 1.1), (0, 1.5, 3.45), w, bevel=0.3)
    k.box((0.8, 0.65, 0.55), (0, 2.1, 3.2), "#e7c9bd", bevel=0.18)
    for s in (-1, 1):
        k.box((0.75, 0.25, 0.32), (s * 0.9, 1.35, 3.55), w, rot=(0, s * 22, 0), bevel=0.1)
        k.box((0.22, 0.25, 0.8), (s * 0.35, 1.25, 4.3), horn, rot=(22, s * 18, 0), bevel=0.08)
    _eyes(k, 0.33, 2.02, 3.75, r=0.25 if confused else 0.2)
    k.box((0.34, 0.25, 0.65), (0, 2.1, 2.7), "#d8d2c2", bevel=0.1)
    k.box((0.35, 0.2, 0.55), (0, -1.45, 2.65), w, rot=(35, 0, 0), bevel=0.1)


def parrot(k):
    """A bright pirate parrot, about 2.4 tall at scale 1, facing +y."""
    red, blue, yel = "#e0242c", "#2563eb", "#facc15"
    k.sphere(0.65, (0, 0, 1.05), red, scale=(1, 0.95, 1.3))
    k.sphere(0.55, (0, 0.18, 2.1), red)
    for s in (-1, 1):
        k.sphere(0.45, (s * 0.62, -0.1, 1.05), blue, scale=(0.4, 0.9, 1.45))
        k.sphere(0.2, (s * 0.64, 0.05, 1.2), yel, scale=(0.5, 1, 1.2))
        k.box((0.16, 0.3, 0.45), (s * 0.25, 0.05, 0.22), "#6b7280", bevel=0.05)
    _eyes(k, 0.25, 0.62, 2.22, r=0.17)
    k.box((0.32, 0.5, 0.28), (0, 0.8, 1.95), yel, rot=(-15, 0, 0), bevel=0.1)
    k.box((0.24, 0.22, 0.34), (0, 0.98, 1.75), "#374151", bevel=0.08)
    k.box((0.4, 0.25, 1.5), (0, -0.65, 0.2), blue, rot=(-35, 0, 0), bevel=0.1)
    k.box((0.2, 0.2, 0.45), (0, 0.1, 2.75), yel, rot=(25, 0, 0), bevel=0.06)


CHICKEN_COATS = {"white": ("#f8f6f0", "#e4ded0"), "brown": ("#b0612c", "#7c3f18"), "black": ("#2b2b2e", "#151517")}


def chicken(k, coat="white", angry=False, rooster=False):
    """A chunky blocky chicken, about 3.6 tall at scale 1 (kid-sized, like the turkey), facing +y.
    coat: white | brown | black. rooster = taller comb and a tall dark-green tail."""
    body, shade = CHICKEN_COATS.get(coat, CHICKEN_COATS["white"])
    red, beak, leg = "#e3262e", "#f5a524", "#f2b632"
    k.box((1.9, 2.3, 1.6), (0, -0.15, 1.6), body, rough=0.9, bevel=0.45)                    # body
    k.box((1.5, 0.9, 1.3), (0, 0.85, 1.75), body, rough=0.9, bevel=0.4)                     # puffed chest
    k.box((1.1, 1.1, 1.25), (0, 0.75, 2.85), body, rough=0.9, bevel=0.35)                   # head + neck
    for s in (-1, 1):
        k.box((0.3, 1.6, 1.0), (s * 1.0, -0.2, 1.7), shade, rot=(-8, 0, 0), rough=0.9, bevel=0.14)   # wings
        k.box((0.18, 0.18, 0.75), (s * 0.42, 0.1, 0.42), leg, bevel=0.05)                  # legs
        for a in (-30, 0, 30):                                                              # three toes
            k.box((0.14, 0.55, 0.1), (s * 0.42 + math.sin(math.radians(a)) * 0.22,
                                      0.1 + math.cos(math.radians(a)) * 0.22, 0.05), leg,
                  rot=(0, 0, -a), bevel=0.03)
    _eyes(k, 0.3, 1.31, 3.05, r=0.21, angry=angry)
    k.box((0.42, 0.5, 0.24), (0, 1.5, 2.8), beak, bevel=0.08)                               # top beak
    k.box((0.32, 0.36, 0.14), (0, 1.42, 2.6), "#d9861a", bevel=0.05)                        # lower beak
    k.sphere(0.15, (0, 1.38, 2.32), red, scale=(1.0, 0.8, 1.7))                             # wattle
    tall = 1.6 if rooster else 1.0
    for y, h in ((0.95, 0.42), (0.65, 0.55), (0.35, 0.42)):                                 # comb (3 lumps)
        k.box((0.22, 0.32, h * tall), (0, y, 3.45 + h * tall / 2 - 0.05), red, bevel=0.1)
    tail = "#1f5f3a" if rooster else shade
    for s, h in ((-1, 0.9), (0, 1.15), (1, 0.9)):                                          # tail feathers
        k.box((0.32, 0.3, h * tall), (s * 0.35, -1.35, 2.15 + h * tall / 2 - 0.1), tail,
              rot=(-30, s * 18, 0), rough=0.9, bevel=0.1)


MOUSE_COATS = {"grey": ("#9ca3af", "#e5e7eb"), "brown": ("#8b5e3c", "#e2c9a6"), "white": ("#f4f4f2", "#ffffff")}


def _mouse_head(k, hy, hz, coat, angry):
    pink, dark = "#f9a8c0", "#3f3f46"
    k.sphere(0.75, (0, hy, hz), coat, scale=(1.0, 1.05, 0.95), rough=0.9)                   # head
    k.sphere(0.42, (0, hy + 0.72, hz - 0.15), coat, scale=(0.85, 1.1, 0.75), rough=0.9)     # snout
    k.sphere(0.14, (0, hy + 1.18, hz - 0.1), pink, rough=0.4)                               # nose
    _eyes(k, 0.3, hy + 0.62, hz + 0.22, r=0.22, angry=angry)
    for s in (-1, 1):
        k.cyl(0.6, 0.12, (s * 0.62, hy - 0.1, hz + 0.7), coat, rot=(90, 0, -s * 20), rough=0.9)   # round ears
        k.cyl(0.42, 0.16, (s * 0.62, hy - 0.1, hz + 0.7), pink, rot=(90, 0, -s * 20), rough=0.6)
        for a, dz in ((14, 0.06), (0, -0.06), (-14, -0.18)):                               # whiskers
            k.box((0.85, 0.035, 0.035), (s * 0.62, hy + 0.92, hz - 0.12 + dz), dark, rot=(0, -s * a, s * -12),
                  bevel=0.0)
        k.box((0.12, 0.06, 0.18), (s * 0.065, hy + 0.95, hz - 0.5), "#ffffff", bevel=0.02)  # buck teeth


def _mouse_tail(k, y0, z0, rise=1.6, length=2.2):
    n = 22
    for i in range(n):
        t = i / (n - 1)
        k.sphere(0.13 * (1 - 0.5 * t), (0.35 * math.sin(t * math.pi * 1.5), y0 - length * t, z0 + rise * t * t),
                 "#f4a3b8", rough=0.6)


def mouse(k, coat="grey", angry=False, stand=False):
    """A round cartoon mouse, facing +y. On all fours by default (about 2.8 tall to the ear tips, 4 long at scale 1;
    scale 0.15-0.25 = a real house mouse). stand = up on its hind legs, paws up, about 4.1 tall (a kid turned mouse).
    coat: grey | brown | white."""
    body, belly = MOUSE_COATS.get(coat, MOUSE_COATS["grey"])
    pink = "#f9a8c0"
    if stand:
        k.sphere(1.0, (0, 0, 1.6), body, scale=(1.0, 0.85, 1.35), rough=0.9)                # pear body
        k.sphere(0.75, (0, 0.35, 1.5), belly, scale=(0.95, 0.75, 1.2), rough=0.9)          # belly patch
        for s in (-1, 1):
            k.sphere(0.32, (s * 0.5, 0.35, 0.12), pink, scale=(1.0, 1.9, 0.45))             # big feet
            k.box((0.26, 0.26, 0.75), (s * 0.55, 0.72, 2.35), body, rot=(35, 0, s * 12), bevel=0.1)   # arms
            k.sphere(0.18, (s * 0.48, 1.0, 2.05), pink)                                     # paws in front
        _mouse_head(k, 0.25, 3.4, body, angry)
        _mouse_tail(k, -0.75, 0.45, rise=1.8, length=2.0)
    else:
        k.sphere(1.0, (0, -0.2, 1.15), body, scale=(0.95, 1.35, 0.95), rough=0.9)           # long round body
        k.sphere(0.8, (0, 0.2, 0.85), belly, scale=(0.85, 1.1, 0.6), rough=0.9)            # belly
        for s in (-1, 1):
            for y in (0.75, -1.0):
                k.box((0.3, 0.3, 0.5), (s * 0.5, y, 0.35), body, bevel=0.1)                # legs
                k.sphere(0.2, (s * 0.52, y + 0.12, 0.1), pink, scale=(1.0, 1.6, 0.5))       # feet
        _mouse_head(k, 1.35, 1.6, body, angry)
        _mouse_tail(k, -1.5, 0.8)


BUNNY_COATS = {"white": ("#f6f4ef", "#ffffff"), "brown": ("#a47148", "#ecdcc6"), "grey": ("#9ca3af", "#eef0f3"),
               "black": ("#2f2f34", "#6b6b72")}


def _bunny_head(k, hy, hz, coat, belly, angry, lop):
    pink, dark = "#f9a8c0", "#3f3f46"
    k.sphere(0.78, (0, hy, hz), coat, scale=(1.0, 0.95, 0.92), rough=0.9)                   # round head
    for s in (-1, 1):
        k.sphere(0.3, (s * 0.18, hy + 0.65, hz - 0.25), belly, scale=(1.0, 0.8, 0.85), rough=0.9)   # puffy muzzle
    k.sphere(0.11, (0, hy + 0.85, hz - 0.08), pink, scale=(1.3, 0.8, 0.9), rough=0.4)       # nose
    _eyes(k, 0.36, hy + 0.57, hz + 0.23, r=0.22, angry=angry)
    for s in (-1, 1):
        k.box((0.12, 0.06, 0.22), (s * 0.065, hy + 0.78, hz - 0.55), "#ffffff", bevel=0.02)   # buck teeth
        for a, dz in ((12, 0.05), (0, -0.05), (-12, -0.15)):                                # whiskers
            k.box((0.8, 0.035, 0.035), (s * 0.62, hy + 0.7, hz - 0.22 + dz), dark, rot=(0, -s * a, s * -12),
                  bevel=0.0)
        if lop:                                                                             # lop ears: hang down
            k.sphere(0.5, (s * 0.98, hy - 0.05, hz - 0.5), coat, scale=(0.44, 0.34, 1.8), rough=0.9)
            k.sphere(0.5, (s * 0.98, hy + 0.06, hz - 0.55), pink, scale=(0.24, 0.12, 1.35), rough=0.6)   # inner
            k.sphere(0.32, (s * 0.78, hy - 0.05, hz + 0.42), coat, scale=(1.1, 0.9, 0.8), rough=0.9)    # ear root
        else:                                                                               # tall ears, leaning out
            k.box((0.5, 0.22, 1.7), (s * 0.3, hy - 0.2, hz + 1.3), coat, rot=(10, s * 14, 0), rough=0.9, bevel=0.22)
            k.box((0.28, 0.06, 1.3), (s * 0.3, hy - 0.08, hz + 1.3), pink, rot=(10, s * 14, 0), rough=0.6,
                  bevel=0.03)


def bunny(k, coat="white", angry=False, stand=False, lop=False):
    """A round cartoon bunny, facing +y. Sitting on its haunches by default (about 4.6 tall to the ear tips, 3.3 long
    at scale 1; scale 0.25-0.35 = a real rabbit). stand = up on its hind legs, paws up, about 5.7 tall to the ear tips
    (a kid turned bunny). lop = floppy ears hanging down. coat: white | brown | grey | black. Cotton tail at the back."""
    body, belly = BUNNY_COATS.get(coat, BUNNY_COATS["white"])
    if stand:
        k.sphere(0.95, (0, 0, 1.7), body, scale=(1.0, 0.85, 1.3), rough=0.9)                # pear body
        k.sphere(0.72, (0, 0.33, 1.6), belly, scale=(0.95, 0.75, 1.2), rough=0.9)           # belly patch
        for s in (-1, 1):
            k.sphere(0.5, (s * 0.45, 0.0, 0.62), body, scale=(0.8, 1.0, 1.0), rough=0.9)    # haunches
            k.sphere(0.32, (s * 0.45, 0.45, 0.12), body, scale=(0.9, 2.4, 0.45), rough=0.9)  # long feet
            k.box((0.26, 0.26, 0.75), (s * 0.6, 0.6, 2.3), body, rot=(35, 0, s * 12), bevel=0.1)   # arms
            k.sphere(0.18, (s * 0.5, 0.9, 2.0), belly)                                      # paws in front
        _bunny_head(k, 0.2, 3.55, body, belly, angry, lop)
        k.sphere(0.36, (0, -0.85, 0.95), "#ffffff", rough=0.95)                             # cotton tail
    else:
        k.sphere(1.0, (0, -0.25, 1.15), body, scale=(1.0, 1.15, 1.05), rough=0.9)           # round body
        k.sphere(0.7, (0, 0.45, 1.1), belly, scale=(0.85, 0.6, 1.0), rough=0.9)             # chest
        for s in (-1, 1):
            k.sphere(0.55, (s * 0.6, -0.45, 0.75), body, scale=(0.7, 1.1, 1.0), rough=0.9)  # haunches
            k.sphere(0.35, (s * 0.62, 0.15, 0.12), body, scale=(0.8, 2.2, 0.4), rough=0.9)  # long hind feet
            k.box((0.24, 0.24, 0.7), (s * 0.32, 0.7, 0.5), body, bevel=0.1)                 # front legs
            k.sphere(0.2, (s * 0.32, 0.85, 0.15), belly, scale=(1.0, 1.4, 0.7))             # front paws
        _bunny_head(k, 0.55, 2.55, body, belly, angry, lop)
        k.sphere(0.38, (0, -1.45, 0.75), "#ffffff", rough=0.95)                             # cotton tail


CAT_COATS = {"orange": ("#ed8c39", "#fff1d9", "#b85a1c"), "grey": ("#8d939e", "#eef0f3", "#5c626c"),
             "black": ("#2b2b31", "#55555d", None), "white": ("#f6f4ef", "#ffffff", None),
             "tabby": ("#a8845e", "#f1e4cf", "#6e5236")}         # body, belly / muzzle, stripes (None = plain)


def _shade(hexc, f):
    h = hexc.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(int(h[i:i + 2], 16) * f))) for i in (0, 2, 4))


def cat(k, coat="orange", angry=False, stand=False, sit=False):
    """A round cartoon cat, facing +y (Bell Park idea from IpYosh's fork, drawn here to match the mouse and bunny).
    On all fours by default (about 3.0 tall to the ear tips, 3.6 long at scale 1; scale 0.3-0.4 = a house cat).
    sit = sitting up on its haunches, tail curled round the front; stand = up on its hind legs (a kid turned cat).
    coat: orange | grey | black | white | tabby, or "#hex" for any colour (belly and stripes worked out from it).
    On all fours the legs are parts named "pawleg" with a "stride" of +-1: a cat on a "path" trots (sets.py)."""
    if str(coat).startswith("#"):
        body, belly, stripe = coat, _shade(coat, 1.45), _shade(coat, 0.7)
    else:
        body, belly, stripe = CAT_COATS.get(coat, CAT_COATS["orange"])
    pink, dark = "#f9a8c0", "#2a2a30"

    def head(hy, hz):
        k.sphere(0.78, (0, hy, hz), body, scale=(1.08, 0.95, 0.9), rough=0.9)                # round head
        for s in (-1, 1):
            k.sphere(0.3, (s * 0.17, hy + 0.62, hz - 0.22), belly, scale=(1.0, 0.75, 0.75), rough=0.9)   # muzzle
            k.cyl(0.34, 0.62, (s * 0.46, hy - 0.05, hz + 0.72), body, r2=0.03, sides=4, rot=(0, -s * 14, 45),
                  rough=0.9, bevel=0.02, smooth=False)                                      # pointy ears
            k.cyl(0.2, 0.42, (s * 0.46, hy + 0.06, hz + 0.68), pink, r2=0.02, sides=4, rot=(0, -s * 14, 45),
                  rough=0.6, bevel=0.01, smooth=False)
            for a, dz in ((12, 0.04), (-6, -0.08)):                                         # whiskers
                k.box((0.95, 0.03, 0.03), (s * 0.66, hy + 0.68, hz - 0.18 + dz), dark, rot=(0, -s * a, s * -10),
                      bevel=0.0)
        k.sphere(0.1, (0, hy + 0.83, hz - 0.08), pink, scale=(1.3, 0.8, 0.8), rough=0.4)     # nose
        _eyes(k, 0.3, hy + 0.6, hz + 0.18, r=0.23, angry=angry)
        if stripe:                                                                          # forehead stripes
            for dx in (-0.16, 0.0, 0.16):
                k.box((0.07, 0.3, 0.05), (dx, hy + 0.32, hz + 0.68), stripe, rot=(-30, 0, 0), bevel=0.02)

    def tail(y0, z0, curl):
        n = 18
        for i in range(n):
            t = i / (n - 1)
            if curl:                                                                        # round the front paws
                p = (0.9 * math.sin(t * math.pi * 0.9), y0 + 0.9 * (1 - math.cos(t * math.pi * 0.9)) - 0.2, z0)
            else:                                                                           # up in a question mark
                p = (0.15 * math.sin(t * math.pi), y0 - 0.5 * t - 0.25 * t * t, z0 + 1.9 * t ** 0.8)
            k.sphere(0.17 * (1 - 0.3 * t), p, stripe if (stripe and i % 4 == 3) else body, rough=0.9)

    if stand or sit:
        hz = 3.5 if stand else 2.75
        k.sphere(0.95, (0, 0, 1.55 if stand else 1.05), body, scale=(1.0, 0.85, 1.3 if stand else 1.05), rough=0.9)
        k.sphere(0.65, (0, 0.38, 1.5 if stand else 1.0), belly, scale=(0.9, 0.6, 1.2 if stand else 1.0), rough=0.9)
        for s in (-1, 1):
            k.sphere(0.3, (s * 0.42, 0.35, 0.12), belly, scale=(1.0, 1.7, 0.45))                # back paws
            if stand:
                k.box((0.26, 0.26, 0.75), (s * 0.58, 0.62, 2.3), body, rot=(35, 0, s * 12), bevel=0.1)   # arms
                k.sphere(0.18, (s * 0.48, 0.92, 2.0), belly)
            else:
                k.box((0.26, 0.26, 0.85), (s * 0.3, 0.62, 0.45), body, bevel=0.1)          # front legs, straight
                k.sphere(0.19, (s * 0.3, 0.72, 0.1), belly, scale=(1.0, 1.4, 0.6))
        head(0.2, hz)
        tail(-0.7, 0.25, curl=not stand)
    else:
        k.sphere(1.0, (0, -0.15, 1.3), body, scale=(0.85, 1.4, 0.85), rough=0.9)            # long body
        k.sphere(0.75, (0, 0.15, 1.05), belly, scale=(0.8, 1.15, 0.55), rough=0.9)          # belly
        if stripe:                                                                          # stripes over the back
            for y in (-0.9, -0.45, 0.0, 0.45):
                k.box((1.5, 0.14, 0.08), (0, y, 2.1), stripe, rot=(0, 0, 0), bevel=0.04)
        for s in (-1, 1):
            for sy, y in ((1, 0.85), (-1, -1.05)):
                leg = k.box((0.3, 0.3, 1.05), (s * 0.45, y, 0.55), body, bevel=0.1)           # legs
                paw = k.sphere(0.2, (s * 0.46, y + 0.1, 0.1), belly, scale=(1.0, 1.4, 0.6))
                for o in (leg, paw):                         # leg and paw step together;
                    o.name = "pawleg"                        # diagonal pairs together (a trot)
                    o["stride"] = s * sy
        head(1.35, 1.95)
        tail(-1.65, 1.3, curl=False)


def _spike(k, base, tip, r, color, emit=0.0, sides=8):
    """A cone from base to tip (r = base radius)."""
    from mathutils import Vector
    d = Vector(tip) - Vector(base)
    o = k.cyl(r, d.length, tuple((Vector(base) + Vector(tip)) / 2), color, r2=0.02, sides=sides, emit=emit,
              bevel=0.0, smooth=False)
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    return o


MONSTER_EYES = {"amber": "#ffb020", "red": "#ff2a1a", "green": "#7dff4a", "blue": "#4ad8ff"}


def monster(k, color="#5b3f86", pose="down", eyes="amber", calm=False):
    """A person turned monster (idea from davidhagan3211-stack's fork, our own build, 2026-12-23): a hunched blocky
    beast with huge shoulders and a hump, the head sunk low between them, glowing slit eyes under a heavy brow, an
    underbite with tusks, curled horns, and long arms that hang to the knuckles. The body is a DARK shade of the
    person's colour, with stripes in their real colour on the shoulders and back so the viewer knows who it is.
    About 7.6 tall at scale 1 (horns), 7 wide across the shoulders.
    pose: "down" (knuckles by the feet) | "up" (both arms raised) | "reach" (both forward at kid height) |
    "point" (one clawed finger stretched out ~4.6 ahead). eyes: amber | red | green | blue. calm: round eyes, no
    glow (it's still them inside)."""
    body, deep = _shade(color, 0.42), _shade(color, 0.26)
    stripe, plate = color, _shade(color, 0.62)
    bone, claw = "#cfc4a8", "#e9e0c8"
    eye = MONSTER_EYES.get(eyes, MONSTER_EYES["amber"])
    for sx in (-1, 1):                                                                    # short, thick, bent legs
        k.box((1.4, 1.5, 1.5), (sx * 1.05, -0.3, 1.15), body, rough=0.85, bevel=0.35)
        k.box((1.3, 1.4, 0.9), (sx * 1.1, 0.0, 0.45), deep, rough=0.85, bevel=0.3)
        k.box((1.6, 2.1, 0.55), (sx * 1.15, 0.45, 0.28), deep, rough=0.85, bevel=0.2)    # feet
        for dx in (-0.5, 0.0, 0.5):
            _spike(k, (sx * 1.15 + dx, 1.4, 0.25), (sx * 1.15 + dx, 1.85, 0.12), 0.16, claw)
    k.box((3.2, 2.1, 1.2), (0, -0.2, 2.15), deep, rough=0.85, bevel=0.4)                # hips
    k.box((3.8, 2.6, 2.6), (0, 0.15, 3.55), body, rot=(14, 0, 0), rough=0.85, bevel=0.55)   # hunched torso
    k.box((2.3, 0.3, 1.9), (0, 1.45, 3.35), plate, rot=(14, 0, 0), rough=0.8, bevel=0.12)   # chest plate
    k.box((3.6, 2.2, 1.5), (0, -0.55, 5.05), body, rot=(-8, 0, 0), rough=0.85, bevel=0.55)  # the hump
    for sx in (-1, 1):                                                                    # HUGE shoulders
        k.box((2.0, 2.4, 1.9), (sx * 2.35, 0.05, 4.75), body, rough=0.85, bevel=0.6)
        k.box((1.7, 0.4, 0.35), (sx * 2.35, 0.0, 5.75), stripe, rough=0.7, bevel=0.1)    # their colour, on top
        k.box((1.7, 0.4, 0.35), (sx * 2.35, -0.6, 5.6), stripe, rough=0.7, bevel=0.1)
        for i in range(3):                                                                # shoulder spikes
            _spike(k, (sx * (1.9 + 0.45 * i), -0.3, 5.6), (sx * (2.1 + 0.55 * i), -0.6, 6.3 - 0.1 * i), 0.22, bone)
    for i, (y, z) in enumerate(((-1.25, 5.5), (-1.55, 4.6), (-1.6, 3.6))):              # back: stripes + spikes
        k.box((2.6 - 0.3 * i, 0.3, 0.3), (0, y, z - 0.35), stripe, rot=(-8, 0, 0), rough=0.7, bevel=0.08)
        _spike(k, (0, y + 0.1, z), (0, y - 0.8, z + 0.55), 0.32, deep, sides=4)
    hz = 4.85                                                                             # head, sunk low and forward
    k.box((2.3, 2.0, 1.7), (0, 1.35, hz), body, rough=0.85, bevel=0.45)
    k.box((2.6, 0.75, 0.55), (0, 2.2, hz + 0.6), deep, rough=0.85, bevel=0.2)           # heavy brow
    if calm:
        for sx in (-1, 1):
            k.sphere(0.28, (sx * 0.55, 2.38, hz + 0.15), "#f4f0e6", scale=(1, 0.5, 1.1), rough=0.3)
            k.sphere(0.13, (sx * 0.52, 2.5, hz + 0.1), "#111111", scale=(1, 0.5, 1), rough=0.2)
    else:
        for sx in (-1, 1):                                                                # glowing slits, angled in
            k.box((0.62, 0.14, 0.24), (sx * 0.58, 2.38, hz + 0.18), eye, rot=(0, sx * -14, 0), rough=0.3,
                  emit=9.0, bevel=0.03)
    k.box((2.0, 1.0, 0.75), (0, 1.95, hz - 0.75), deep, rough=0.85, bevel=0.25)         # jutting jaw (underbite)
    k.box((1.5, 0.2, 0.22), (0, 2.42, hz - 0.45), "#14070b", bevel=0.05)                 # mouth line
    for sx in (-1, 1):                                                                    # tusks, up from the jaw
        _spike(k, (sx * 0.72, 2.3, hz - 0.5), (sx * 0.8, 2.45, hz + 0.15), 0.17, claw)
    for x in (-0.3, 0.3):
        _spike(k, (x, 2.45, hz - 0.38), (x, 2.48, hz - 0.65), 0.08, claw, sides=6)       # little top fangs
    for sx in (-1, 1):                                                                    # curled horns
        a, b, c = (sx * 0.95, 1.0, hz + 0.75), (sx * 1.75, 0.8, hz + 1.55), (sx * 1.85, 1.3, hz + 2.4)
        _limb(k, a, b, 0.5, bone, rough=0.6)
        _spike(k, b, c, 0.24, bone)
    for sx in (-1, 1):                                                                    # long arms with an elbow
        sh = (sx * 2.7, 0.4, 4.4)
        if pose == "up":
            el, hand = (sx * 3.6, 0.5, 5.9), (sx * 3.4, 0.9, 7.6)
        elif pose == "reach" or (pose == "point" and sx == -1):
            el, hand = (sx * 2.9, 2.2, 4.0), (sx * 1.6, 4.0, 3.8)
        else:
            el, hand = (sx * 3.4, 0.6, 2.9), (sx * 3.2, 1.0, 1.0)
        _limb(k, sh, el, 1.05, body)
        _limb(k, el, hand, 0.95, body)
        k.box((0.5, 0.5, 0.5), el, stripe, rough=0.7, bevel=0.15)                       # elbow knob, their colour
        k.box((1.5, 1.4, 1.3), hand, deep, rough=0.85, bevel=0.4)                       # big fist
        if pose == "point" and sx == -1:
            _limb(k, (hand[0], hand[1] + 0.5, hand[2] + 0.1), (hand[0] - 0.05, hand[1] + 1.6, hand[2] + 0.15),
                  0.36, deep)
            _spike(k, (hand[0] - 0.05, hand[1] + 1.75, hand[2] + 0.15), (hand[0] - 0.05, hand[1] + 2.25,
                                                                         hand[2] + 0.1), 0.17, claw)
        else:
            d = (0, 0.0, 1.0) if pose == "up" else (0, 1.0, 0.0) if pose in ("reach", "point") else (0, 0.35, -1.0)
            for dx in (-0.45, 0.0, 0.45):
                p = (hand[0] + dx, hand[1] + d[1] * 0.65, hand[2] + d[2] * 0.6)
                _spike(k, p, (p[0], p[1] + d[1] * 0.55, p[2] + d[2] * 0.55), 0.16, claw)


# ------------------------------------------------------------------ the fish (samjennings975-oss's fork, 2026-12-21)

def _pivot(k, name, loc, parts):
    """An empty the renderer animates (tail wag, jaw), with the given parts hung on it."""
    import bpy
    piv = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(piv)
    piv.parent = k.root
    piv.location = loc
    for o in parts:
        o.parent = piv
    return piv


def fish(k, colour="orange", crown=False):
    body, fin, belly = {"orange": ("#ff8a1f", "#ffd23f", "#ffe3b0"), "blue": ("#2f7df0", "#7dd3fc", "#dbeafe"),
                        "pink": ("#f25aa3", "#c084fc", "#ffe0ef"), "gold": ("#f5b301", "#ff7a1a", "#fff0b8")}[colour]
    k.sphere(1.35, (0, 0, 1.6), body, scale=(0.82, 1.3, 1.0), rough=0.25, segs=60)               # body
    k.sphere(1.2, (0, 0.15, 1.12), belly, scale=(0.76, 1.22, 0.86), rough=0.3, segs=60)              # pale belly
    for z, y in ((2.2, -0.35), (1.7, -0.75), (2.0, -1.0)):                                   # scales
        for sx in (-1, 1):
            k.sphere(0.24, (sx * (0.98 - 0.2 * abs(y) - 0.25 * (z - 1.7)), y, z), fin, scale=(0.3, 1, 1), rough=0.3)
    for i, (y, h) in enumerate(((0.35, 0.7), (-0.15, 1.0), (-0.65, 0.75))):                  # back fin
        k.box((0.16, 0.6, h), (0, y, 2.85 + h * 0.18), fin, rot=(18, 0, 0), bevel=0.06)
    for sx in (-1, 1):                                                                       # side fins
        k.box((1.0, 0.65, 0.14), (sx * 1.3, 0.05, 1.25), fin, rot=(0, sx * 28, sx * -20), bevel=0.05)
    _eyes(k, 0.62, 1.32, 2.12, r=0.42)
    for sx in (-1, 1):                                                                       # brows
        k.box((0.62, 0.16, 0.14), (sx * 0.62, 1.42, 2.72), fin, rot=(0, sx * 14, 0), bevel=0.05)
    k.box((1.15, 0.45, 0.24), (0, 1.66, 1.46), "#ff6b6b", bevel=0.1)                         # upper lip
    k.box((0.95, 0.4, 0.3), (0, 1.66, 1.24), "#5b1020", bevel=0.05)                          # mouth inside
    _pivot(k, "fishjaw", (0, 1.1, 1.2), [k.box((1.05, 0.95, 0.26), (0, 0.45, 0.02), "#ff6b6b", bevel=0.1)])
    _pivot(k, "fishtail", (0, -1.6, 1.6), [
        k.box((0.2, 0.7, 0.6), (0, -0.2, 0), body, bevel=0.08),
        k.box((0.18, 1.3, 0.6), (0, -0.85, 0.5), fin, rot=(-38, 0, 0), bevel=0.08),
        k.box((0.18, 1.3, 0.6), (0, -0.85, -0.5), fin, rot=(38, 0, 0), bevel=0.08)])
    if crown:
        k.cyl(0.62, 0.32, (0, 0.75, 3.0), "#facc15", sides=20, rough=0.25)
        for a in range(6):
            x, y = 0.52 * math.cos(a * math.pi / 3), 0.52 * math.sin(a * math.pi / 3)
            k.cyl(0.17, 0.42, (x, 0.75 + y, 3.35), "#facc15", r2=0.02, sides=6, rough=0.25, bevel=0.0)


# ------------------------------------------------------------------ aliens and shadows (2026-12-23, ported from
# ypv6wbr4mt-a11y's fork, their One Key story): five static aliens, and ":shadow" on any style = a black silhouette
# with glowing purple eye slits (ShadowKit recolours every part as it is made).

SHADOW_BODY, SHADOW_EYE = "#07030f", "#d05cff"


class ShadowKit(proplib.Kit):
    def _ob(self, bm, color, loc, rot, rough, emit, bevel, smooth):
        eye = emit >= 4.0
        return super()._ob(bm, SHADOW_EYE if eye else SHADOW_BODY, loc, rot, 0.95, 9.0 if eye else 0.0, bevel, smooth)


def moss_bear(k):
    """A baker turned into a giant moss bear: shaggy green body, mushrooms and flowers, a tiny chef hat. ~7.4 tall."""
    g, g2, br = "#4c9a3a", "#6fbf4a", "#6b4a2f"
    for sx in (-1, 1):
        k.box((1.35, 1.5, 1.9), (sx * 0.95, 0, 0.95), g, bevel=0.3, rough=0.95)
        k.box((1.45, 1.9, 0.5), (sx * 0.95, 0.2, 0.25), br, bevel=0.15, rough=0.9)
        k.box((1.15, 1.25, 3.0), (sx * 2.15, 0.35, 3.3), g, rot=(-28, sx * -14, 0), bevel=0.3, rough=0.95)
        k.box((1.25, 1.35, 0.8), (sx * 2.45, 1.15, 2.0), br, bevel=0.2, rough=0.9)
        k.sphere(0.48, (sx * 0.95, 0.1, 7.0), g, scale=(1, 0.6, 1), rough=0.95)
        k.sphere(0.26, (sx * 0.95, 0.35, 7.0), "#d8a06a", scale=(1, 0.5, 1))
    k.box((3.6, 2.5, 3.2), (0, 0, 3.2), g, bevel=0.6, rough=0.95)
    k.box((2.1, 0.3, 2.0), (0, 1.22, 3.0), "#a6d676", bevel=0.2, rough=0.95)
    k.box((2.6, 2.2, 2.0), (0, 0.35, 5.75), g2, bevel=0.55, rough=0.95)
    k.box((1.2, 0.7, 0.8), (0, 1.6, 5.35), "#d8b98a", bevel=0.2)
    k.box((0.5, 0.25, 0.32), (0, 1.98, 5.6), "#1a1410", bevel=0.1)
    _eyes(k, 0.65, 1.42, 6.05, r=0.3)
    for (x, y, z) in ((-1.5, 0.9, 4.7), (1.4, 1.0, 4.4), (-1.0, 1.2, 2.2), (1.2, 1.2, 2.0), (0.2, 0.9, 4.8), (-0.8, -0.3, 6.8)):
        k.sphere(0.42, (x, y, z), g2, scale=(1.2, 0.8, 0.7), rough=1.0)
    for (x, y, z, c) in ((-1.7, 0.5, 4.95, "#ff6b6b"), (1.7, 0.4, 4.95, "#ffd23f"), (1.0, 1.35, 3.9, "#ff9ad5")):
        k.cyl(0.1, 0.4, (x, y, z), "#f4ead2")
        k.sphere(0.32, (x, y, z + 0.25), c, scale=(1, 1, 0.6), rough=0.5)
    k.cyl(0.55, 0.5, (0, 0.2, 6.95), "#ffffff")
    k.sphere(0.75, (0, 0.2, 7.4), "#ffffff", scale=(1, 1, 0.65), rough=0.8)


def paper_moth(k):
    """A postman turned into a moth with folded letter-paper wings, stamps and airmail stripes. ~5.8 tall, 9 wide."""
    k.box((1.2, 1.1, 2.6), (0, 0, 2.2), "#e9d9b6", bevel=0.35, rough=0.9)
    k.box((1.3, 1.2, 0.2), (0, 0, 1.7), "#c0392b", bevel=0.05)
    k.box((1.3, 1.2, 0.2), (0, 0, 2.3), "#2c5fb3", bevel=0.05)
    k.box((1.5, 1.3, 1.25), (0, 0.15, 4.0), "#f5ead0", bevel=0.35, rough=0.9)
    k.box((1.6, 1.0, 0.35), (0, 0.1, 4.75), "#2c5fb3", bevel=0.1)
    k.box((1.1, 0.6, 0.12), (0, 0.75, 4.6), "#1f447f", bevel=0.04)
    _eyes(k, 0.4, 0.82, 4.05, r=0.3)
    _antennae(k, 0.35, 0.3, 4.8, "#8a6b3d", "#ffd23f", length=1.0)
    for sx in (-1, 1):
        for (cx, cz, w, h, a, c) in ((2.35, 3.6, 3.4, 2.5, 18, "#fffaf0"), (1.95, 1.75, 2.5, 1.8, -20, "#f3e6c8")):
            k.box((w, 0.12, h), (sx * cx, -0.25, cz), c, rot=(0, sx * -a, sx * 14), emit=0.35, bevel=0.03, rough=0.95)
            for j in range(3):
                k.box((w * 0.66, 0.05, 0.09), (sx * cx, -0.12 - 0.02 * j, cz + 0.42 - j * 0.38), "#7f8fb5",
                      rot=(0, sx * -a, sx * 14), bevel=0)
        k.box((0.7, 0.08, 0.8), (sx * 3.4, 0.12, 4.4), "#e0475b", rot=(0, sx * -18, sx * 14), bevel=0.02)


def glass_tiger(k):
    """A see-through-looking glass tiger: icy facets, white stripes, burning eyes. ~6.5 long, 4.5 tall."""
    ice, deep, hot = "#8fe9ff", "#38b6e8", "#ffffff"
    k.box((1.9, 4.0, 1.7), (0, -0.3, 2.3), ice, emit=0.5, rough=0.04, bevel=0.3)
    k.box((1.8, 1.7, 1.6), (0, 2.2, 3.2), ice, emit=0.55, rough=0.04, bevel=0.35)
    k.box((1.1, 0.8, 0.7), (0, 3.2, 2.85), hot, emit=0.5, rough=0.05, bevel=0.15)
    k.box((0.4, 0.2, 0.25), (0, 3.62, 3.1), "#0b3550", bevel=0.06)
    for sx in (-1, 1):
        k.box((0.5, 0.25, 0.3), (sx * 0.5, 3.06, 3.5), "#ffb31f", rot=(0, sx * 16, 0), emit=8.0, bevel=0.05)
        k.cyl(0.36, 0.7, (sx * 0.62, 1.95, 4.25), deep, r2=0.05, sides=4, emit=0.5, bevel=0)
        k.cyl(0.1, 0.45, (sx * 0.32, 3.5, 2.35), hot, rot=(180, 0, 0), r2=0.02, sides=6, emit=1.2, bevel=0)
        for y in (1.1, -1.7):
            k.box((0.65, 0.75, 1.9), (sx * 0.72, y, 0.95), ice, emit=0.45, rough=0.05, bevel=0.15)
            k.box((0.75, 1.0, 0.35), (sx * 0.72, y + 0.15, 0.18), hot, emit=0.6, bevel=0.1)
        for y in (-1.8, -0.8, 0.2, 1.2):
            k.box((0.12, 0.3, 1.2), (sx * 0.97, y, 2.45), deep, rot=(18, 0, 0), emit=1.4, bevel=0.02)
    for y in (-1.8, -0.8, 0.2):
        k.box((1.5, 0.3, 0.12), (0, y, 3.18), deep, emit=1.4, bevel=0.02)
    for i in range(4):
        k.box((0.35, 0.9, 0.35), (0, -2.5 - i * 0.55, 2.7 + i * 0.5), ice if i % 2 else deep, rot=(-40, 0, 0), emit=0.7,
              bevel=0.1)


def storm_jelly(k):
    """A thundercloud jellyfish: glowing dome, lightning inside, long tentacles. ~8.5 tall (float it with "z")."""
    k.sphere(2.3, (0, 0, 6.0), "#6a5cff", scale=(1, 1, 0.75), emit=0.9, rough=0.15)
    k.torus(2.1, 0.35, (0, 0, 5.4), "#a58bff", emit=1.2)
    for (x, y, z, r) in ((-1.2, 0.8, 7.2, 0.9), (0.9, 0.6, 7.5, 1.0), (0.0, -0.6, 7.9, 1.0)):
        k.sphere(r, (x, y, z), "#3b3566", scale=(1.2, 1, 0.7), rough=1.0)
    _eyes(k, 0.75, 2.02, 5.95, r=0.42)
    for i in range(8):
        a = 2 * math.pi * i / 8
        x, y = 1.5 * math.cos(a), 1.5 * math.sin(a)
        for j in range(5):
            k.box((0.3, 0.3, 1.05), (x + 0.22 * math.sin(j * 1.7 + i), y, 4.8 - j * 0.9), "#9f8bff" if j % 2 else "#6fe3ff",
                  rot=(0, 16 * math.cos(j * 1.7 + i), 0), emit=1.6, bevel=0.08)
    for sx in (-1, 1):
        for (dx, z, a) in ((0, 5.0, 35), (0.35, 4.1, -35), (0.1, 3.2, 35), (0.5, 2.3, -35)):
            k.box((0.28, 0.2, 1.25), (sx * (2.5 + dx), 0.5, z), "#fff04a", rot=(0, sx * a, 0), emit=8.0, bevel=0.02)


def magnet_giant(k):
    """A steel giant with two huge red horseshoe magnets for fists. ~9 tall."""
    st, st2, red, tip = "#59627c", "#7e89a8", "#e3263a", "#e9eef7"
    for sx in (-1, 1):
        k.box((1.3, 1.5, 2.8), (sx * 1.0, 0, 1.4), st, bevel=0.15, rough=0.3)
        k.box((1.6, 2.2, 0.6), (sx * 1.0, 0.3, 0.3), st2, bevel=0.15, rough=0.3)
        k.box((1.0, 1.0, 2.2), (sx * 2.7, 0.5, 5.0), st2, rot=(-38, 0, 0), bevel=0.12, rough=0.3)
        k.box((2.0, 1.0, 0.9), (sx * 2.8, 1.7, 3.9), red, bevel=0.2, rough=0.3)               # horseshoe magnet
        for q in (-1, 1):
            k.box((0.65, 1.6, 0.9), (sx * 2.8 + q * 0.68, 2.7, 3.9), red, bevel=0.12, rough=0.3)
            k.box((0.67, 0.6, 0.92), (sx * 2.8 + q * 0.68, 3.75, 3.9), tip, bevel=0.06, rough=0.2, emit=0.4)
        k.sphere(0.85, (sx * 2.3, 0, 6.4), st, rough=0.3)
        k.box((0.55, 0.15, 0.32), (sx * 0.5, 1.12, 8.0), "#6fe3ff", emit=8.0, bevel=0.04)
    k.box((3.8, 2.2, 3.4), (0, 0, 4.6), st, bevel=0.3, rough=0.3)
    k.cyl(0.75, 0.3, (0, 1.15, 5.0), "#6fe3ff", rot=(90, 0, 0), emit=5.0)
    k.box((2.2, 2.0, 1.8), (0, 0.1, 7.8), st2, bevel=0.25, rough=0.3)
    k.box((1.3, 0.12, 0.25), (0, 1.12, 7.3), "#1b2030", bevel=0.03)
    for (x, z, a) in ((-1.6, 9.0, 30), (1.7, 8.9, -25), (3.9, 5.6, 50)):
        k.box((0.15, 0.15, 0.9), (x, 0.4, z), "#c9d2e6", rot=(0, a, 0), bevel=0.02)


ALIENS = dict(moss_bear=moss_bear, paper_moth=paper_moth, glass_tiger=glass_tiger, storm_jelly=storm_jelly,
              magnet_giant=magnet_giant)


def build(style_spec, loc=(0, 0, 0), yaw=0.0, scale=1.0):
    style, _, arg = str(style_spec).partition(":")
    shadow = "shadow" in arg.split(":")              # ":shadow" anywhere: a black silhouette (ypv6wbr4mt-a11y's fork)
    if shadow:
        arg = ":".join(o for o in arg.split(":") if o != "shadow")
    k = (ShadowKit if shadow else proplib.Kit)("bug_" + style)
    if style in ALIENS:
        ALIENS[style](k)
    elif style in doodles.STYLES:                      # the living drawings (render/doodles.py; samjennings975-oss's fork)
        doodles.build(k, style, arg.split(":") if arg else [])
    elif style == "donkey":                          # "donkey", "donkey:scarf", "donkey:snow"; acts: moves/donkey_moves.py
        import donkey
        donkey.build(k, arg.split(":") if arg else [])
    elif style == "fish":                            # "fish", "fish:blue", "fish:gold:crown"
        opts = arg.split(":") if arg else []
        fish(k, colour=next((o for o in opts if o in ("blue", "pink", "gold")), "orange"), crown="crown" in opts)
    elif style == "beetle":
        beetle(k, cap=arg or None)
    elif style == "ladybug":
        ladybug(k, sash=(arg == "sash"))
    elif style == "firefly":
        firefly(k)
    elif style == "housefly":
        housefly(k)
    elif style == "cootie":                          # "cootie[:sleep][:blanket]"
        opts = arg.split(":") if arg else []
        cootie(k, sleep="sleep" in opts, blanket="blanket" in opts)
    elif style == "queen":                           # "queen[:open][:sleep][:blanket]"
        opts = arg.split(":") if arg else []
        queen(k, mouth_open="open" in opts, sleep="sleep" in opts, blanket="blanket" in opts)
    elif style == "dog":                             # "dog", "dog:lie", "dog:buff", "dog:plank", "dog:talk", "dog:#hex"
        opts = arg.split(":") if arg else []
        dog(k, coat=next((o for o in opts if o.startswith("#")), "#c58a50"),
            pose=next((o for o in opts if o in ("lie", "buff", "plank")), ""), talk="talk" in opts)
    elif style == "goat":
        goat(k)
    elif style == "parrot":
        parrot(k)
    elif style == "chicken":                         # "chicken[:white|brown|black][:angry][:rooster]"
        opts = arg.split(":") if arg else []
        chicken(k, coat=next((o for o in opts if o in CHICKEN_COATS), "white"), angry="angry" in opts,
                rooster="rooster" in opts)
    elif style == "mouse":                           # "mouse[:grey|brown|white][:angry][:stand]"
        opts = arg.split(":") if arg else []
        mouse(k, coat=next((o for o in opts if o in MOUSE_COATS), "grey"), angry="angry" in opts,
              stand="stand" in opts)
    elif style == "bunny":                           # "bunny[:white|brown|grey|black][:angry][:stand][:lop]"
        opts = arg.split(":") if arg else []
        bunny(k, coat=next((o for o in opts if o in BUNNY_COATS), "white"), angry="angry" in opts,
              stand="stand" in opts, lop="lop" in opts)
    elif style == "cat":                             # "cat[:orange|grey|black|white|tabby|#hex][:angry][:sit][:stand]"
        opts = arg.split(":") if arg else []
        cat(k, coat=next((o for o in opts if o in CAT_COATS or o.startswith("#")), "orange"),
            angry="angry" in opts, sit="sit" in opts, stand="stand" in opts)
    elif style == "present":                         # "present[:red|blue|green|purple|pink|orange][:open][:hat][:holes]"
        opts = arg.split(":") if arg else []
        present(k, color=next((o for o in opts if o in PRESENT_COLORS), "red"), opened="open" in opts,
                hat="hat" in opts, holes="holes" in opts)
    elif style == "moon_face":                       # "moon_face[:smug|open|grin|pout][:people][:bright|dim|glow=t/v,..]"
        opts = arg.split(":") if arg else []
        glow = 3.0 if "bright" in opts else 1.0 if "dim" in opts else 2.0
        for o in opts:
            if o.startswith("glow="):                # glow=0/2,2.6/3.2,3.2/2: emission level keys at t seconds
                glow = sorted((float(a), float(b)) for a, b in (kv.split("/") for kv in o[5:].split(",") if kv))
        moon_face(k, mood=next((o for o in opts if o in ("smug", "open", "grin", "pout")), "smug"), glow=glow,
                  people="people" in opts, level="level" in opts)
    elif style == "egg":                             # "egg[:hat][:grandma][:#hex hair][:nostink]"
        opts = arg.split(":") if arg else []
        egg(k, hat="hat" in opts, grandma="grandma" in opts,
            hair=next((o for o in opts if o.startswith("#")), None), stink="nostink" not in opts)
    elif style == "board":                           # "board[:surf|snow|skate|keys|plank][:mustache][:cap][:flat][:sad]"
        opts = arg.split(":") if arg else []
        board(k, kind=next((o for o in opts if o in BOARD_KINDS), "plank"), mustache="mustache" in opts,
              cap="cap" in opts, flat="flat" in opts, sad="sad" in opts)
    elif style == "gatekeeper":                      # "gatekeeper", "gatekeeper:reach", "gatekeeper:wide:red"
        opts = arg.split(":") if arg else []
        (gatekeeper_v2 if "v2" in opts else gatekeeper)(
            k, pose=next((o for o in opts if o in ("down", "reach", "wide", "brace")), "down"), red="red" in opts)
    elif style == "monster":                         # "monster[:#hex][:down|up|reach|point][:amber|red|green|blue][:calm]"
        opts = arg.split(":") if arg else []
        monster(k, color=next((o for o in opts if o.startswith("#")), "#5b3f86"),
                pose=next((o for o in opts if o in ("down", "up", "reach", "point")), "down"),
                eyes=next((o for o in opts if o in MONSTER_EYES), "amber"), calm="calm" in opts)
    elif style == "clock_man":                       # "clock_man[:reach|:grip][:red][:frozen][:open][:kid]", ":arm"
        opts = arg.split(":") if arg else []
        if "arm" in opts:                            # one arm out of a clock: "clock_man:arm[:red][:grip]"
            clock_arm(k, red="red" in opts, grip="grip" in opts)
        else:
            clock_man(k, pose=next((o for o in opts if o in ("down", "reach", "grip")), "down"), red="red" in opts,
                      frozen="frozen" in opts, open_="open" in opts, kid="kid" in opts)
    elif style == "giant":                           # "giant[:grab|:lift][:open][:tape][:frozen]"
        opts = arg.split(":") if arg else []
        if "old_year" in opts and "hand" in opts:    # "giant:old_year:hand": the forearm through the ceiling
            old_year_hand(k)
            k.root.location = loc
            k.root.rotation_euler = (0, 0, math.radians(yaw))
            k.root.scale = (scale, scale, scale)
            return k.root
        if "old_year" in opts:                       # "giant:old_year[:pinch|:carry|:fist][:down][:empty]"
            old_year(k, pose=next((o for o in opts if o in ("pinch", "carry", "fist")), "down"),
                     head_down="down" in opts, sand="empty" if "empty" in opts else "low")
            k.root.location = loc
            k.root.rotation_euler = (0, 0, math.radians(yaw))
            k.root.scale = (scale, scale, scale)
            return k.root
        giant(k, pose=next((o for o in opts if o in ("down", "grab", "lift", "up", "yank", "low")), "down"),
              mouth_open="open" in opts or "cry" in opts, tape="tape" in opts, frozen="frozen" in opts,
              joe="joe" in opts, sleep="sleep" in opts, cry="cry" in opts)
    elif style == "trex":                            # "trex", "trex:open" (jaw wide open, mid-chomp)
        trex(k, open_jaw="open" in (arg.split(":") if arg else []))
    elif style == "stego":
        stego(k)
    elif style == "longneck":
        longneck(k)
    elif style == "ghost":                           # "ghost", "ghost:sad", "ghost:cap:#1e3a8a", "ghost:sad:bow:#f472b6"
        opts = arg.split(":") if arg else []
        ghost(k, hat=next((o for o in opts if o in ("cap", "beanie", "bow")), None),
              color=next((o for o in opts if o.startswith("#")), None), sad="sad" in opts)
    elif style == "snowman":                         # "snowman[:evil][:melt][:nohat][:#scarf]"
        opts = arg.split(":") if arg else []
        snowman(k, evil="evil" in opts, scarf=next((o for o in opts if o.startswith("#")), "#d6262e"),
                hat="nohat" not in opts, melt="melt" in opts)
    else:
        raise ValueError("unknown creature style %r" % style_spec)
    k.root.location = loc
    k.root.rotation_euler = (0, 0, math.radians(yaw))
    k.root.scale = (scale, scale, scale)
    return k.root


# ------------------------------------------------ fork review round 2 (2026-12-25)
def _dino_eyes(k, x0, y, z, r=0.36):
    """Cartoon eyes sitting on top of a dinosaur's head, looking forward (+y)."""
    _eyes(k, x0, y, z, r=r)


def trex(k, open_jaw=False):
    """A green T. rex (negro0935's fork): big head, teeth, tiny arms; ~7.4 tall at scale 1."""
    g, belly, dark, tooth = "#3fa34d", "#c9e7a1", "#2b7a37", "#fffbea"
    for sx in (-1, 1):                                                                    # legs
        k.box((1.0, 1.4, 1.9), (sx * 0.95, -0.4, 3.0), g, rot=(15, 0, 0), bevel=0.25)       # thigh
        k.box((0.7, 0.75, 2.0), (sx * 0.95, -0.55, 1.1), g, bevel=0.18)                    # shin
        k.box((0.95, 1.5, 0.45), (sx * 0.95, -0.15, 0.23), dark, bevel=0.12)               # foot
        for dx in (-0.3, 0.0, 0.3):
            k.box((0.18, 0.3, 0.2), (sx * 0.95 + dx, 0.65, 0.12), tooth, bevel=0.05)        # toe claws
    k.box((2.5, 4.0, 2.5), (0, 0.0, 3.8), g, rot=(12, 0, 0), bevel=0.45)                    # body
    k.box((1.9, 2.6, 1.6), (0, 0.6, 3.35), belly, rot=(12, 0, 0), bevel=0.35)               # belly
    for (y, z) in ((-0.6, 5.1), (0.4, 5.3), (-1.6, 4.85)):
        k.box((0.9, 0.6, 0.12), (0, y, z), dark, rot=(12, 0, 0), bevel=0.05)                # back stripes
    k.box((1.8, 2.4, 1.7), (0, -2.9, 3.45), g, rot=(-6, 0, 0), bevel=0.35)                  # tail
    k.box((1.25, 2.4, 1.15), (0, -5.0, 3.05), g, rot=(-8, 0, 0), bevel=0.28)
    k.box((0.7, 2.1, 0.65), (0, -6.9, 2.7), g, rot=(-10, 0, 0), bevel=0.18)
    k.box((1.7, 1.4, 1.8), (0, 2.0, 5.0), g, rot=(20, 0, 0), bevel=0.35)                    # neck
    k.box((2.1, 3.0, 1.55), (0, 3.3, 6.0), g, bevel=0.4)                                    # head (upper jaw)
    k.box((1.6, 0.9, 0.25), (0, 2.6, 6.85), dark, bevel=0.08)                               # brow
    for sx in (-1, 1):
        k.sphere(0.12, (sx * 0.35, 4.75, 6.5), "#1f2937", rough=0.3)                        # nostrils
    k.box((1.8, 2.6, 0.6), (0, 3.25, 4.6 if open_jaw else 4.9), belly, rot=(-28 if open_jaw else -4, 0, 0),
          bevel=0.2)                                                                        # lower jaw
    if open_jaw:
        k.box((1.75, 2.2, 0.3), (0, 3.55, 5.25), "#b91c1c", bevel=0.1)                      # inside of the mouth
    for y in (2.5, 3.1, 3.7, 4.3):                                                          # upper teeth
        for sx in (-1, 1):
            k.cyl(0.14, 0.42, (sx * 0.78, y, 5.08), tooth, r2=0.02, rot=(180, 0, 0), sides=6, bevel=0.0)
    k.cyl(0.14, 0.42, (0, 4.6, 5.08), tooth, r2=0.02, rot=(180, 0, 0), sides=6, bevel=0.0)
    _dino_eyes(k, 0.55, 2.45, 7.0, r=0.4)
    for sx in (-1, 1):                                                                      # the tiny arms
        k.box((0.32, 0.85, 0.32), (sx * 1.05, 1.95, 3.8), g, rot=(-35, 0, 0), bevel=0.1)
        k.box((0.28, 0.5, 0.28), (sx * 1.05, 2.35, 3.35), g, rot=(30, 0, 0), bevel=0.08)
        for dx in (-0.08, 0.08):
            k.box((0.08, 0.22, 0.08), (sx * 1.05 + dx, 2.55, 3.12), tooth, bevel=0.02)       # two fingers


def stego(k):
    """A Stegosaurus (negro0935's fork): orange back plates, tail spikes, a tiny smiling head; ~4.6 tall."""
    body, belly, plate, dark, spike = "#5aa58f", "#cfe8c8", "#f97316", "#3d7a68", "#fff4d6"
    for sx in (-1, 1):                                                                      # legs (back ones longer)
        k.box((0.95, 1.0, 2.0), (sx * 0.95, -1.3, 1.0), body, bevel=0.2)
        k.box((0.8, 0.85, 1.5), (sx * 0.9, 1.4, 0.75), body, bevel=0.18)
        k.box((1.05, 1.2, 0.35), (sx * 0.95, -1.15, 0.18), dark, bevel=0.1)
        k.box((0.9, 1.05, 0.35), (sx * 0.9, 1.55, 0.18), dark, bevel=0.1)
    k.sphere(1.0, (0, -0.4, 2.55), body, scale=(1.25, 2.4, 1.15), rough=0.45)                # round body
    k.sphere(1.0, (0, 0.2, 2.1), belly, scale=(1.0, 1.8, 0.7), rough=0.45)                   # belly
    for i, (y, sz) in enumerate(((1.7, 0.7), (1.0, 1.0), (0.2, 1.25), (-0.7, 1.4), (-1.6, 1.3), (-2.5, 1.05),
                                 (-3.3, 0.8))):
        sx = -1 if i % 2 else 1
        top = 2.55 + 1.15 * math.sqrt(max(0.0, 1 - ((y + 0.4) / 2.6) ** 2))
        k.box((0.16, sz, sz), (sx * 0.22, y, top + sz * 0.35), plate, rot=(45, 0, 0), bevel=0.05)   # back plates
    k.box((1.3, 2.2, 1.0), (0, -3.6, 2.4), body, rot=(-8, 0, 0), bevel=0.25)                 # tail
    k.box((0.8, 2.2, 0.7), (0, -5.5, 2.15), body, rot=(-6, 0, 0), bevel=0.18)
    for (y, sx) in ((-6.0, -1), (-6.0, 1), (-6.6, -1), (-6.6, 1)):                           # tail spikes
        k.cyl(0.16, 1.1, (sx * 0.55, y, 2.6), spike, r2=0.02, rot=(0, sx * 55, 0), sides=6, bevel=0.0)
    k.box((0.9, 1.4, 0.9), (0, 2.3, 1.85), body, rot=(-18, 0, 0), bevel=0.25)                # neck
    k.box((1.1, 1.4, 0.95), (0, 3.2, 1.55), body, bevel=0.3)                                 # small head
    k.box((0.9, 0.08, 0.1), (0, 3.92, 1.3), "#1f2937", bevel=0.02)                          # smile
    _dino_eyes(k, 0.3, 3.1, 2.1, r=0.27)


def longneck(k):
    """A long-neck sauropod (negro0935's fork): ~10 tall and ~14 long at scale 1; scale 2-4 for huge."""
    body, belly, dark = "#6f9fd8", "#d3e3f6", "#4a76ad"
    for sx in (-1, 1):                                                                      # pillar legs
        for y in (1.7, -1.9):
            k.box((1.3, 1.3, 3.4), (sx * 1.25, y, 1.7), body, bevel=0.3)
            k.box((1.45, 1.45, 0.35), (sx * 1.25, y + 0.05, 0.18), dark, bevel=0.1)
    k.sphere(1.0, (0, -0.1, 4.2), body, scale=(1.75, 3.0, 1.5), rough=0.45)                  # big body
    k.sphere(1.0, (0, 0.2, 3.55), belly, scale=(1.4, 2.4, 0.9), rough=0.45)                  # belly
    for (y, z) in ((0.6, 5.65), (-0.6, 5.7), (-1.8, 5.5)):
        k.sphere(0.35, (0, y, z), dark, scale=(1.6, 1.0, 0.4), rough=0.4)                   # back spots
    for (y, z, w) in ((2.9, 5.2, 1.3), (3.6, 6.3, 1.15), (4.2, 7.4, 1.0), (4.7, 8.5, 0.9)):
        k.box((w, 1.3, 1.5), (0, y, z), body, rot=(-35, 0, 0), bevel=0.3)                   # long neck
    k.box((1.2, 1.8, 0.95), (0, 5.4, 9.4), body, bevel=0.3)                                  # head
    k.box((0.9, 0.08, 0.1), (0, 6.32, 9.15), "#1f2937", bevel=0.02)                         # smile
    _dino_eyes(k, 0.35, 5.0, 10.0, r=0.3)
    for (y, z, w, h) in ((-3.4, 4.0, 1.7, 1.4), (-5.2, 3.4, 1.2, 1.0), (-6.9, 2.8, 0.8, 0.7), (-8.3, 2.3, 0.45, 0.4)):
        k.box((w, 2.0, h), (0, y, z), body, rot=(-12, 0, 0), bevel=0.2)                     # long tail


def ghost(k, hat=None, color=None, sad=False):
    """A glowing white sheet ghost (negro0935's fork), kid-sized: ~4.6 tall, the hem at z 0.5 (it floats; use
    "hover"). sad = a frown; hat "cap" / "beanie" / "bow" in `color` tells ghosts apart."""
    w, glow = "#f8fafc", 0.6
    k.sphere(1.25, (0, 0, 3.1), w, scale=(1, 0.95, 1.05), rough=0.6, emit=glow)          # dome head
    k.cyl(1.25, 2.1, (0, 0, 2.05), w, r2=1.32, sides=28, rough=0.6, emit=glow)            # body
    for i in range(8):                                                                    # wavy hem
        a = math.radians(i * 45 + 22)
        k.sphere(0.42, (1.18 * math.sin(a), 1.18 * math.cos(a), 1.0), w, scale=(1, 1, 1.25), rough=0.6, emit=glow)
    for sx in (-1, 1):                                                                    # stubby arms
        k.sphere(0.42, (sx * 1.45, 0.25, 2.35), w, scale=(1.1, 0.8, 0.7), rough=0.6, emit=glow)
        k.sphere(0.26, (sx * 0.45, 1.13, 3.25), "#111111", scale=(0.8, 0.5, 1.3), rough=0.2)   # eyes
        k.sphere(0.07, (sx * 0.4, 1.27, 3.4), "#ffffff", rough=0.2)
    if sad:
        k.torus(0.22, 0.06, (0, 1.2, 2.45), "#111111", rot=(90, 0, 0))
        k.box((0.6, 0.3, 0.3), (0, 1.25, 2.3), w, emit=glow, bevel=0.02)                  # hide the lower half: a frown
    else:
        k.sphere(0.2, (0, 1.2, 2.55), "#111111", scale=(0.9, 0.4, 1.2), rough=0.2)        # "O" mouth
    c = color or "#dc2626"
    if hat == "cap":
        k.cyl(0.95, 0.5, (0, 0, 4.2), c, sides=24)
        k.box((1.3, 0.9, 0.1), (0, 0.95, 4.0), c, rot=(-8, 0, 0), bevel=0.03)
    elif hat == "beanie":
        k.sphere(1.0, (0, 0, 4.05), c, scale=(1, 1, 0.6))
        for sx in (-1, 1):
            k.sphere(0.25, (sx * 0.6, 0, 4.55), c)
    elif hat == "bow":
        for sx in (-1, 1):
            k.sphere(0.35, (sx * 0.45, 0.2, 4.25), c, scale=(1.2, 0.5, 0.8))
        k.sphere(0.16, (0, 0.25, 4.25), c)


def snowman(k, evil=False, scarf="#d6262e", hat=True, melt=False):
    """A snowman (Ricky-001-2's fork; the melt from negro0935's): three snowballs, coal eyes, carrot nose, stick
    arms, top hat and scarf; ~6.4 tall at scale 1. evil: the coal eyes glow red, a jagged grin, the arms reach
    forward with twig fingers. melt: drips running down and a puddle at its foot. hat=False: no hat."""
    import bpy
    snow = "#f4f8ff"
    k.sphere(1.45, (0, 0, 1.3), snow, scale=(1, 1, 0.92), rough=0.75)
    k.sphere(1.1, (0, 0, 3.25), snow, scale=(1, 1, 0.95), rough=0.75)
    k.sphere(0.85, (0, 0.05, 4.85), snow, rough=0.75)
    for z in (2.85, 3.45):                                                               # coal buttons
        k.sphere(0.13, (0, 1.06, z), "#151515", rough=0.6)
    k.sphere(0.13, (0, 1.38, 1.55), "#151515", rough=0.6)
    k.torus(0.82, 0.2, (0, 0.05, 4.12), scarf, rot=(0, 0, 0), rough=0.8)                 # scarf ring
    k.box((0.42, 0.2, 1.2), (0.45, 0.95, 3.6), scarf, rot=(8, 0, -10), rough=0.8, bevel=0.06)   # scarf tail
    if hat:
        k.cyl(0.95, 0.12, (0, 0.05, 5.55), "#1b1b1f", rough=0.5)                         # hat brim
        k.cyl(0.6, 0.95, (0, 0.05, 6.05), "#1b1b1f", rough=0.5)                          # hat crown
        k.cyl(0.62, 0.18, (0, 0.05, 5.7), "#7f1d1d", rough=0.5)                          # hat band
    k.cyl(0.13, 0.75, (0, 1.2, 4.8), "#f07a1a", rot=(-90, 0, 0), r2=0.02, rough=0.5)    # carrot nose
    if evil:
        for sx in (-1, 1):
            k.sphere(0.15, (sx * 0.3, 0.76, 5.12), "#ff2a1a", emit=4.0, rough=0.3)
            k.sphere(0.06, (sx * 0.3, 0.9, 5.14), "#fff0d0", emit=6.0, rough=0.3)          # hot pupil
            k.box((0.42, 0.1, 0.1), (sx * 0.3, 0.78, 5.38), "#151515", rot=(0, -sx * 25, 0), bevel=0.03)  # angry brows (inner end low)
        k.box((1.05, 0.18, 0.36), (0, 0.76, 4.55), "#2a0606", rot=(12, 0, 0), bevel=0.06)   # open grin
        for i in range(7):                                                                    # jagged teeth
            k.cyl(0.07, 0.2, (-0.45 + i * 0.15, 0.83, 4.69 if i % 2 else 4.42), "#f4f8ff",
                  rot=(0 if i % 2 else 180, 0, 0), r2=0.0, sides=4, rough=0.6)
        L = bpy.data.lights.new("snowman_glow", "POINT")
        L.energy, L.color, L.shadow_soft_size = 12.0, (1.0, 0.15, 0.1), 0.3
        gl = bpy.data.objects.new("snowman_glow", L)
        bpy.context.scene.collection.objects.link(gl)
        gl.parent = k.root
        gl.location = (0, 1.5, 5.1)
    else:
        for sx in (-1, 1):
            k.sphere(0.13, (sx * 0.3, 0.76, 5.1), "#151515", rough=0.5)
        for a in (-50, -25, 0, 25, 50):                                                       # coal smile
            r = math.radians(a)
            k.sphere(0.07, (math.sin(r) * 0.4, 0.82, 4.62 + (1 - math.cos(r)) * 0.4), "#151515", rough=0.5)
    twig = "#5b3a1f"
    for sx in (-1, 1):
        if evil:
            k.cyl(0.08, 2.0, (sx * 0.8, 1.55, 3.55), twig, rot=(-80, 0, sx * -15), sides=6)        # reaching
            for d in (-20, 20):
                k.cyl(0.05, 0.6, (sx * 1.0 + 0.1 * d / 20, 2.55, 3.7 + 0.08 * d / 20), twig,
                      rot=(-80 + d, 0, sx * -15), sides=6)
        else:
            k.cyl(0.08, 2.0, (sx * 1.8, 0, 3.75), twig, rot=(0, sx * 60, 0), sides=6)
            k.cyl(0.05, 0.55, (sx * 2.45, 0, 4.45), twig, rot=(0, sx * 20, 0), sides=6)
    if melt:
        for (x, y, z, r) in ((0.6, 0.95, 2.9, 0.1), (-0.4, 1.0, 3.3, 0.08), (0.2, 0.75, 4.5, 0.08),
                             (-0.85, 1.05, 1.4, 0.12), (0.95, 0.9, 1.0, 0.1)):
            k.sphere(r, (x, y, z), "#93c5fd", scale=(1, 1, 1.7), rough=0.05)                 # drips
        k.cyl(2.3, 0.04, (0, 0.25, 0.03), "#bfdbfe", sides=28, rough=0.05)                    # puddle


def is_bug(style_spec):
    return str(style_spec).partition(":")[0] in STYLES
