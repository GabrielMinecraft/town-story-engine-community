"""Sets, looks, props and effects for the bounce renderer (Blender side).

Looks (LOOKS, chosen per set in SET_LOOK, overridable from bake.json "look" or --look):
    day       Roblox Future daylight: warm sun (2 deg penumbra), blue-violet ambient, bloom 0.3, sat 1.1x,
              pale-cyan distance haze from 60 studs, light DOF on mediums/close-ups.
    night     moonlit baseplate: same strong key (the floor stays lime), dark navy ambient, bloom 0.6,
              sat 1.5x + contrast, dark blue haze, heavy DOF.
    interior  pastel high key: +0.7 EV, soft key, sat 0.85, warm-pink lift, bloom on highlights.
Sets
    baseplate        Roblox 2022 baseplate (lime, inset rounded squares) under a cloud sky, voxel pines,
                     stepped grey/lavender pillars, pastel blocks far away.
    baseplate_night  the Forsaken-slap look: same floor, navy sky with grey 4-point stars, lavender stepped
                     pillars, dark voxel pines, a few neon glows.
    driveway         suburban: brick house with a white garage door, concrete driveway, lawn, mulch + bushes,
                     road with double yellow, houses across the street and far rows, low-poly pines, clouds.
Props: dict(kind="box", pos=(x,y,z_bottom), size=(sx,sy,sz), color="#rrggbb", yaw=deg)
Effects (keyed per frame at build time, see build_effects):
    dust     t, pos, n=7, size=0.55, spread=2.0, dur=0.45
    sparkle  t, pos, size=0.8, hold=3 (frames), n=1, area=0 (studs), every=4.5 (frames between stars)
    impact   t, pos, radius=1.6, n=7, style="burst" (radial strokes facing camera) | "ground" (arcs on floor), frames=2
    flash    handled in tools/post.py (t, color="#ffffff", half=3 frames, peak=1.0); tint / vignette there too
    debris   t, pos, colors, n=14, size, spread, up, stay, seed, ground, until: chunky blocks burst, bounce, settle
             (plan "fx" debris, core/fx.py; _debris)
    snow, rain   screen effects (weather) moved every frame by render/fxlib.py; put on a scene with core/fx.py
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# ------------------------------------------------------------------ looks

LOOKS = {
    "day": dict(
        exposure=0.0, sat=1.1, contrast=0.04, lift=(0.0, 0.0, 0.0),
        bloom=0.3, bloom_threshold=0.9, bloom_size=0.55,
        haze=dict(color="#cfe6f4", start=60.0, scale=160.0, max=0.72),
        dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),           # (framed height studs, background blur px @540)
        sun=dict(energy=2.75, elev=52.0, az=-38.0, color="#fff1dc", angle=2.0),
        ambient=dict(color="#a7aef0", strength=0.62),
    ),
    "night": dict(
        # measured on slap f10/f45: floor (88,196,72) = the plain baseplate colour fully lit, sky (3,12,22),
        # pillars (92,87,140), far pines (15,32,39) = sunk into a dark teal haze. The "1.4-1.6x saturation" is
        # saturated albedos against near-black, not a heavy grade: keep the grade mild.
        exposure=0.0, sat=1.12, contrast=0.1, lift=(0.0, 0.0, 0.0),
        bloom=0.6, bloom_threshold=0.9, bloom_size=0.6,
        haze=dict(color="#0f2029", start=30.0, scale=50.0, max=0.85),
        dof=((18.0, 1.5), (10.0, 6.5), (5.5, 10.0)),
        sun=dict(energy=4.5, elev=50.0, az=35.0, color="#eef0ff", angle=2.0),
        ambient=dict(color="#565cb0", strength=0.36),
    ),
    "interior": dict(
        exposure=0.7, sat=0.85, contrast=-0.06, lift=(0.035, 0.012, 0.02),
        bloom=0.4, bloom_threshold=0.85, bloom_size=0.5,
        haze=None,
        dof=((16.0, 0.0), (10.0, 2.0), (5.5, 4.0)),
        sun=dict(energy=1.8, elev=60.0, az=-20.0, color="#fff4ec", angle=6.0),
        ambient=dict(color="#f2e4ec", strength=0.9),
    ),
}
LOOKS["hall"] = dict(          # school interiors: bright even fluorescent key, clean whites, colour from the props
    exposure=0.05, sat=1.05, contrast=0.04, lift=(0.0, 0.0, 0.0),
    bloom=0.35, bloom_threshold=0.92, bloom_size=0.5, haze=None,
    dof=((16.0, 0.0), (10.0, 2.5), (5.5, 5.0)),
    sun=dict(energy=0.0, elev=70.0, az=-30.0, color="#fff6ea", angle=8.0, shadow=False),
    ambient=dict(color="#eef0ff", strength=0.55), lights=1.0)
LOOKS["hall_night"] = dict(    # same rooms after hours: lights off, moonlight through the windows, exit signs
    exposure=0.0, sat=1.1, contrast=0.08, lift=(0.0, 0.0, 0.0),
    bloom=0.6, bloom_threshold=0.85, bloom_size=0.6, haze=None,
    dof=((16.0, 1.5), (10.0, 5.0), (5.5, 8.0)),
    sun=dict(energy=0.0, elev=40.0, az=40.0, color="#9fb4ff", angle=4.0, shadow=False),
    ambient=dict(color="#5a6cc0", strength=0.9), lights=0.4, night=True)
LOOKS["room"] = dict(          # bedroom: warm lamp + window daylight
    exposure=0.3, sat=1.05, contrast=0.04, lift=(0.01, 0.0, 0.0),
    bloom=0.4, bloom_threshold=0.9, bloom_size=0.5, haze=None,
    dof=((16.0, 0.0), (10.0, 3.0), (5.5, 5.5)),
    sun=dict(energy=0.0, elev=40.0, az=-30.0, color="#fff1dc", angle=4.0, shadow=False),
    ambient=dict(color="#f6ecf0", strength=0.6), lights=1.0)
LOOKS["dusk"] = dict(          # sunset: orange-pink sky, low warm sun, long shadows (the maze gates closing)
    exposure=0.05, sat=1.15, contrast=0.06, lift=(0.01, 0.0, 0.0),
    bloom=0.45, bloom_threshold=0.85, bloom_size=0.6,
    haze=dict(color="#f2a37a", start=50.0, scale=140.0, max=0.7),
    dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=3.2, elev=14.0, az=-70.0, color="#ffb070", angle=2.5),
    ambient=dict(color="#b48ad8", strength=0.55),
    sky=[(0.0, "#ffcf8a"), (0.05, "#ff9a62"), (0.2, "#e2607a"), (0.55, "#6a4aa8"), (1.0, "#2d2a6e")],
    clouds=[(0.5, "#d9879a"), (0.75, "#ffd2a8")])
# from samjennings975-oss's fork: under the river (2026-12-21), the frozen lake and the cabin (2026-12-22)
LOOKS["underwater"] = dict(    # the river bed: everything sinks into blue, soft light from above
    exposure=0.15, sat=1.1, contrast=0.04, lift=(0.0, 0.01, 0.03),
    bloom=0.5, bloom_threshold=0.85, bloom_size=0.6,
    haze=dict(color="#1f86c4", start=16.0, scale=26.0, max=0.92),
    dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=2.2, elev=70.0, az=-30.0, color="#c8f2ff", angle=6.0),
    ambient=dict(color="#7fc4f0", strength=0.75),
    sky=[(0.0, "#1f86c4"), (0.3, "#3fb0e6"), (1.0, "#b5ecff")],
    clouds=[(0.5, "#3fb0e6"), (0.75, "#8fdcff")])
LOOKS["winter"] = dict(        # a crisp snowy morning: low sun, cold shadows, pale sky (the frozen lake)
    exposure=-0.12, sat=1.12, contrast=0.07, lift=(0.0, 0.0, 0.0),
    bloom=0.3, bloom_threshold=0.95, bloom_size=0.6,
    haze=dict(color="#d3e4f6", start=85.0, scale=230.0, max=0.6),
    dof=((18.0, 0.0), (10.0, 2.0), (5.5, 4.5)),
    sun=dict(energy=2.5, elev=36.0, az=-24.0, color="#ffe6c4", angle=2.0),
    ambient=dict(color="#93aef0", strength=0.6),
    sky=[(0.0, "#fbe3d3"), (0.05, "#cfe3f7"), (0.22, "#86bdf0"), (0.7, "#3f83d8")],
    clouds=[(0.5, "#dbe4f3"), (0.75, "#ffffff")])
LOOKS["winter_dusk"] = dict(LOOKS["winter"], exposure=0.0, sat=1.18, bloom=0.5, bloom_threshold=0.85,
    haze=dict(color="#e59a9c", start=110.0, scale=260.0, max=0.42),
    sun=dict(energy=2.7, elev=19.0, az=-38.0, color="#ffab72", angle=2.5),
    ambient=dict(color="#a08ade", strength=0.62),
    sky=[(0.0, "#ffd79a"), (0.05, "#ffa573"), (0.18, "#ea7490"), (0.5, "#7a5cba"), (1.0, "#33307c")],
    clouds=[(0.5, "#d98aa6"), (0.75, "#ffd6b8")])
LOOKS["cabin"] = dict(         # indoors by the fire at night
    exposure=0.1, sat=1.08, contrast=0.06, lift=(0.01, 0.0, 0.0),
    bloom=0.5, bloom_threshold=0.9, bloom_size=0.6, haze=None,
    dof=((16.0, 0.0), (10.0, 2.5), (5.5, 5.0)),
    sun=dict(energy=0.0, elev=40.0, az=-30.0, color="#fff1dc", angle=4.0, shadow=False),
    ambient=dict(color="#e0b496", strength=0.55), lights=1.0)
# night city, cave, city dusk, purple storm, pure black, golden-hour palace (ypv6wbr4mt-a11y's fork); "sky" and
# "stars": False also work on any night look
LOOKS["neon"] = dict(          # neon city at night: blue-purple sky, coloured neon carries the light
    exposure=0.15, sat=1.12, contrast=0.06, lift=(0.01, 0.0, 0.02),
    bloom=0.85, bloom_threshold=0.75, bloom_size=0.65,
    haze=dict(color="#2b1f5e", start=45.0, scale=140.0, max=0.75),
    dof=((18.0, 1.0), (10.0, 4.5), (5.5, 8.0)),
    sun=dict(energy=1.3, elev=48.0, az=30.0, color="#b9b4ff", angle=3.0),
    ambient=dict(color="#7a6fe0", strength=0.62), night=True, lights=1.0,
    sky=[(0.0, "#4a2a7a"), (0.05, "#33236e"), (0.22, "#1d1a55"), (0.55, "#110f3a"), (1.0, "#080822")])
LOOKS["neon_room"] = dict(     # inside at night: dim warm lamp, neon spill through the window, faces still readable
    exposure=0.2, sat=1.1, contrast=0.05, lift=(0.01, 0.0, 0.02),
    bloom=0.75, bloom_threshold=0.78, bloom_size=0.6, haze=None,
    dof=((16.0, 1.0), (10.0, 4.0), (5.5, 7.0)),
    sun=dict(energy=0.0, elev=40.0, az=30.0, color="#b9b4ff", angle=4.0, shadow=False),
    ambient=dict(color="#8579e6", strength=0.75), night=True, lights=1.0,
    sky=[(0.0, "#4a2a7a"), (0.05, "#33236e"), (0.22, "#1d1a55"), (0.55, "#110f3a"), (1.0, "#080822")])
LOOKS["cavern"] = dict(        # a cave: dark blue rock, coloured pipe glow, faces readable
    exposure=0.15, sat=1.12, contrast=0.06, lift=(0.0, 0.0, 0.015),
    bloom=0.7, bloom_threshold=0.8, bloom_size=0.6, haze=None,
    dof=((18.0, 0.5), (10.0, 3.5), (5.5, 6.5)),
    sun=dict(energy=0.0, elev=50.0, az=20.0, color="#b9c4ff", angle=4.0, shadow=False),
    ambient=dict(color="#a3a9e6", strength=0.95), night=True, lights=1.0)
LOOKS["city_dusk"] = dict(     # a big city at golden hour, warm glass towers, everything bright and readable
    exposure=0.12, sat=1.12, contrast=0.05, lift=(0.01, 0.0, 0.0),
    bloom=0.5, bloom_threshold=0.85, bloom_size=0.6,
    haze=dict(color="#f0a58c", start=70.0, scale=200.0, max=0.6),
    dof=((18.0, 0.5), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=2.9, elev=38.0, az=-35.0, color="#ffd2a0", angle=2.5),
    ambient=dict(color="#b9a4ea", strength=0.75), lights=1.0,
    sky=[(0.0, "#ffd79a"), (0.06, "#ffae78"), (0.2, "#f08a9a"), (0.5, "#8a78d8"), (1.0, "#3a4cb0")])
LOOKS["purple_storm"] = dict(LOOKS["neon"],     # a storm-purple sky over the neon city
    exposure=0.2, haze=dict(color="#5a1f9a", start=45.0, scale=130.0, max=0.75),
    sun=dict(energy=1.7, elev=48.0, az=30.0, color="#d9a8ff", angle=3.0),
    ambient=dict(color="#9a62ea", strength=0.75),
    sky=[(0.0, "#e06bff"), (0.06, "#a93cf0"), (0.22, "#6a1fc0"), (0.55, "#3a0f86"), (1.0, "#1c0648")])
LOOKS["black"] = dict(LOOKS["neon_room"], stars=False, exposure=0.0, ambient=dict(color="#000000", strength=0.0),
    sky=[(0.0, "#000000"), (0.5, "#000000"), (1.0, "#000000")])
LOOKS["academy_sunset"] = dict(  # the academy at golden hour: honey light, violet shadows, clear faces
    exposure=0.08, sat=1.12, contrast=0.06, lift=(0.012, 0.004, 0.0),
    bloom=0.5, bloom_threshold=0.88, bloom_size=0.6,
    haze=dict(color="#ffc79a", start=120.0, scale=420.0, max=0.6),
    dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=3.6, elev=27.0, az=-42.0, color="#ffc584", angle=2.0),
    ambient=dict(color="#b3a2ea", strength=0.72), lights=1.0,
    sky=[(0.0, "#ffd894"), (0.07, "#ffb277"), (0.2, "#f18a8e"), (0.5, "#8d6fc6"), (1.0, "#3d3f9e")],
    clouds=[(0.5, "#e79a9c"), (0.75, "#ffe0b4")])
LOOKS["aerial"] = dict(LOOKS["day"], haze=None,
                       dof=((18.0, 0.0), (10.0, 0.0), (5.5, 0.0)))     # high aerials: no haze wash, no blur
# 2026-12-15. Dawn = the `day` rig with a pink-low / blue-high sky and a soft peach sun. The ambient
# stays blue-grey (NOT the dusk purple: dusk's #b48ad8 ambient + orange sun turned faces magenta at maze_exit).
LOOKS["dawn"] = dict(
    exposure=0.05, sat=1.05, contrast=0.04, lift=(0.0, 0.0, 0.0),
    bloom=0.4, bloom_threshold=0.88, bloom_size=0.6,
    haze=dict(color="#ecd6e2", start=60.0, scale=160.0, max=0.6),
    dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=2.6, elev=24.0, az=-35.0, color="#ffe0c8", angle=2.5),
    ambient=dict(color="#b3c0e8", strength=0.62),
    sky=[(0.0, "#ffd2b4"), (0.05, "#f9b2be"), (0.18, "#d7b6dc"), (0.42, "#8fb0ea"), (1.0, "#4a7fd8")],
    clouds=[(0.5, "#f1c2cc"), (0.75, "#fff6f2")])
# Golden hour (2026-12-23; the sun numbers from sahilstha0007's fork, TOD_PRESETS "golden"): late afternoon, the
# `day` rig with a low gold sun and long shadows, a warm haze far out, and a sky still blue (paler, warm at the
# horizon). Between `day` and `dusk`: warm, not "night is coming". The ambient stays blue-violet like `day`/`dawn`
# (a purple one turns faces magenta under an orange key; see dawn).
LOOKS["golden"] = dict(
    exposure=0.15, sat=1.15, contrast=0.05, lift=(0.02, 0.008, 0.0),
    bloom=0.45, bloom_threshold=0.85, bloom_size=0.6,
    haze=dict(color="#ffd59a", start=60.0, scale=160.0, max=0.5),
    dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=3.8, elev=26.0, az=-46.0, color="#ffbb66", angle=2.6),
    ambient=dict(color="#b4b2e0", strength=0.55),
    sky=[(0.0, "#ffd08a"), (0.06, "#f6dcb4"), (0.25, "#9cc2ea"), (0.7, "#4a8ae0")],
    clouds=[(0.5, "#f0c48e"), (0.75, "#fff0d8")])
# Gold (2026-12-23, from noahchowdhury963-hue's fork): warm gold glow over everything (a promise kept, a wish
# come true). Per beat: "look": "gold".
LOOKS["gold"] = dict(
    exposure=-0.05, sat=1.15, contrast=0.12, lift=(0.02, 0.01, 0.0),
    bloom=0.55, bloom_threshold=0.9, bloom_size=0.6,
    haze=dict(color="#ffcf6b", start=40.0, scale=140.0, max=0.35),
    dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=3.0, elev=28.0, az=-40.0, color="#ffc45a", angle=3.0),
    ambient=dict(color="#ffd48a", strength=0.6),
    sky=[(0.0, "#fff1b8"), (0.1, "#ffd36b"), (0.35, "#ffb347"), (0.7, "#f08a3c"), (1.0, "#b85a2e")],
    clouds=[(0.5, "#ffd9a0"), (0.75, "#fff3d6")])
# Storm (2026-12-23, from davidhagan3211-stack's fork): slate overcast sky, cold soft light, thick haze. For storms,
# bad news or a scary turn; set it per beat ("look": "storm"), most beats keep their set's own look.
LOOKS["storm"] = dict(
    exposure=-0.1, sat=0.85, contrast=0.1, lift=(0.0, 0.005, 0.02),
    bloom=0.35, bloom_threshold=0.9, bloom_size=0.55,
    haze=dict(color="#5d6878", start=25.0, scale=90.0, max=0.85),
    dof=((18.0, 0.5), (10.0, 4.0), (5.5, 7.0)),
    sun=dict(energy=1.2, elev=65.0, az=-20.0, color="#c8d4e6", angle=12.0),
    ambient=dict(color="#6f7c96", strength=0.75),
    sky=[(0.0, "#8a94a6"), (0.3, "#5d6878"), (0.7, "#3c4456"), (1.0, "#262c3a")],
    clouds=[(0.45, "#4a5266"), (0.7, "#6a7486")])
LOOKS["sky_high"] = dict(      # above the clouds: brighter, cooler blue, a white sun
    exposure=0.1, sat=1.08, contrast=0.04, lift=(0.0, 0.0, 0.0),
    bloom=0.4, bloom_threshold=0.88, bloom_size=0.6, haze=dict(color="#dbe9fb", start=70.0, scale=180.0, max=0.6),
    dof=((18.0, 0.0), (10.0, 2.0), (5.5, 4.0)),
    sun=dict(energy=2.8, elev=40.0, az=-30.0, color="#fff4e6", angle=2.0),
    ambient=dict(color="#b0c4f0", strength=0.66),
    sky=[(0.0, "#f6dce4"), (0.04, "#cfe4fb"), (0.2, "#7fb6f2"), (0.6, "#3f86e6"), (1.0, "#2a6ad6")],
    clouds=[(0.5, "#f3d6de"), (0.75, "#ffffff")])
LOOKS["spring"] = dict(        # the spring flashback: warm, saturated, a little brighter than the winter scenes
    exposure=0.12, sat=1.2, contrast=0.05, lift=(0.012, 0.006, 0.0),
    bloom=0.35, bloom_threshold=0.9, bloom_size=0.55,
    haze=dict(color="#d6ecf2", start=60.0, scale=160.0, max=0.65),
    dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=3.0, elev=50.0, az=-38.0, color="#fff0d2", angle=2.0),
    ambient=dict(color="#aab6ea", strength=0.62),
    sky=[(0.0, "#e2f3fa"), (0.06, "#b4ddf8"), (0.25, "#64aef2"), (0.7, "#2f7ee6")])
LOOKS["cozy"] = dict(LOOKS["room"], exposure=0.35, sat=1.08, ambient=dict(color="#f8e6dc", strength=0.62),
                     bloom=0.5, bloom_threshold=0.85)        # living room: warm tree lights + fireplace
# Night interiors at home (2026-12-17), on the hall_night recipe: a strong blue ambient keeps faces
# readable, the set's own lights drop to `lamps` (sets.build scales every light the set makes, except ones tagged
# night_keep: a desk lamp, the fire, the tree, the moonlight), `windows: "night"` swaps the window cards for a
# night sky over snowy roofs (render/night_kit.py). Only these looks set those keys, so old videos don't change.
LOOKS["room_night"] = dict(    # bedrooms + the upstairs hall: moonlight, a lamp or a screen as the warm key
    exposure=0.1, sat=1.0, contrast=0.08, lift=(0.0, 0.0, 0.0),
    bloom=0.6, bloom_threshold=0.85, bloom_size=0.6, haze=None,
    dof=((16.0, 1.5), (10.0, 5.0), (5.5, 8.0)),
    sun=dict(energy=0.0, elev=40.0, az=40.0, color="#9fb4ff", angle=4.0, shadow=False),
    ambient=dict(color="#7882c4", strength=0.75), night=True, windows="night", lamps=0.4)
LOOKS["kitchen_night"] = dict(LOOKS["room_night"], lamps=0.35,
                              ambient=dict(color="#7480c4", strength=0.75))  # pendants low, cool window fill
LOOKS["cozy_night"] = dict(LOOKS["room_night"], exposure=0.15, lamps=0.4, bloom=0.65,
                           ambient=dict(color="#7e7cbc", strength=0.65))     # living room: the tree + fire carry it
# 2026-12-22: high over the snowy town at midnight (night_aerial). The navy star sky of `night`, a cold
# moonlight key from above, a strong blue ambient so faces read; the haze starts far out (the town is 85 below and
# the 130-stud Old Year is shot from 150+ away: the `night` haze at 30 swallowed both; from 45 the town sinks\n# into a blue distance, so the height reads). The warm town glow from
# below is a light in the set (night_aerial.py), not part of the look.
LOOKS["night_sky"] = dict(
    exposure=0.12, sat=1.08, contrast=0.08, lift=(0.0, 0.0, 0.0),
    bloom=0.6, bloom_threshold=0.85, bloom_size=0.6,
    haze=dict(color="#1c2c52", start=45.0, scale=120.0, max=0.55),
    dof=((18.0, 1.0), (10.0, 4.0), (5.5, 7.0)),
    sun=dict(energy=2.4, elev=62.0, az=25.0, color="#c9d6ff", angle=3.0),
    ambient=dict(color="#6c76c8", strength=0.72), night=True)
# The town's streets at midnight (fogg_house, the square). night_sky's navy stars and moonlight, with the
# haze pushed far out: the 130-stud Old Year stands 60-80 behind the houses and must stay crisp.
LOOKS["town_night"] = dict(LOOKS["night_sky"], exposure=0.15,
                           haze=dict(color="#1c2c52", start=90.0, scale=220.0, max=0.45))
# Fork review round 2 (2026-12-25): the looks the new sets need. forest (geromejose16-hub's fork), library
# (janivalajit-tech), fogfloor and fog (torreslarry242-spec), tower and xmas_night (ypv6wbr4mt-a11y).
LOOKS["forest"] = dict(        # moonlit forest camp, warm firelight, very dark teal haze
    exposure=0.0, sat=1.1, contrast=0.12, lift=(0.0, 0.0, 0.0),
    bloom=0.7, bloom_threshold=0.85, bloom_size=0.65,
    haze=dict(color="#07121a", start=22.0, scale=40.0, max=0.9),
    dof=((18.0, 1.5), (10.0, 6.0), (5.5, 9.0)),
    sun=dict(energy=2.8, elev=48.0, az=35.0, color="#b4c2ff", angle=3.0),
    ambient=dict(color="#4a58b0", strength=0.62), night=True)
LOOKS["library"] = dict(       # a spooky grand library: dark warm, saturated, glowing lanterns
    exposure=0.0, sat=1.18, contrast=0.1, lift=(0.0, 0.0, 0.0),
    bloom=0.7, bloom_threshold=0.8, bloom_size=0.65, haze=None,
    dof=((16.0, 1.5), (10.0, 5.0), (5.5, 8.0)),
    sun=dict(energy=0.0, elev=60.0, az=-30.0, color="#ffd9a0", angle=6.0, shadow=False),
    ambient=dict(color="#7a5a48", strength=0.45), lights=1.0, night=True)
LOOKS["fogfloor"] = dict(      # under the fog: dim blue-grey gloom, thick close haze, mushrooms glow
    exposure=0.25, sat=1.0, contrast=0.05, lift=(0.0, 0.0, 0.0),
    bloom=0.5, bloom_threshold=0.8, bloom_size=0.6,
    haze=dict(color="#8c9a9f", start=14.0, scale=45.0, max=0.95),
    dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=0.9, elev=70.0, az=-30.0, color="#dfe8f0", angle=10.0),
    ambient=dict(color="#9fb0c8", strength=0.8))
LOOKS["fog"] = dict(           # treetops: soft daylight, everything far sinks into pale fog
    exposure=0.05, sat=1.05, contrast=0.03, lift=(0.0, 0.0, 0.0),
    bloom=0.35, bloom_threshold=0.9, bloom_size=0.6,
    haze=dict(color="#c3ccce", start=24.0, scale=70.0, max=0.9),
    dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=2.4, elev=55.0, az=-30.0, color="#fff4e2", angle=3.0),
    ambient=dict(color="#b8c2e6", strength=0.7))
LOOKS["tower"] = dict(LOOKS["room"], exposure=0.2, sun=dict(energy=1.6, elev=50.0, az=20.0, color="#dfe4ff", angle=4.0),
                      ambient=dict(color="#a59be8", strength=0.55))     # inside a stone tower: cool window light
LOOKS["xmas_night"] = dict(    # snowy Christmas Eve: deep blue sky, bright moon on the snow, warm lamps
    exposure=0.1, sat=1.12, contrast=0.05, lift=(0.0, 0.0, 0.01),
    bloom=0.5, bloom_threshold=0.95, bloom_size=0.55,
    haze=dict(color="#24386e", start=60.0, scale=120.0, max=0.8),
    dof=((18.0, 0.0), (10.0, 3.0), (5.5, 6.0)),
    sun=dict(energy=2.0, elev=46.0, az=30.0, color="#cfdcff", angle=3.0),
    ambient=dict(color="#7f8ee6", strength=0.62), night=True)
SET_LOOK = {"baseplate": "day", "baseplate_night": "night", "driveway": "day", "interior": "interior",
            "school_hall": "hall", "school_hall_night": "hall_night", "cafeteria": "hall", "bedroom": "room", "bedroom_classic": "room",
            "park": "day", "school_front": "day"}


def look_for(set_name, override=None):
    """Look dict for a set; override: a look name or a dict of keys to replace (from bake.json "look")."""
    base = SET_LOOK.get(set_name, "night" if str(set_name).endswith("night") else "day")
    jp = os.path.join(HERE, "setlib", str(set_name) + ".json")          # saved sets declare their look
    if set_name not in SET_LOOK and os.path.exists(jp):
        import json
        base = json.load(open(jp, encoding="utf8")).get("look", base)
    if isinstance(override, str):
        base, override = override, None
    elif isinstance(override, dict) and override.get("base"):   # {"base": "room_night", "neighbour_clock": false}
        override = dict(override)
        base = override.pop("base")
    lk = {k: (dict(v) if isinstance(v, dict) else v) for k, v in LOOKS[base].items()}
    lk["name"] = base
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(lk.get(k), dict):
            lk[k].update(v)
        else:
            lk[k] = v
    return lk


# ------------------------------------------------------------------ basics


def hexcol(h, a=1.0):
    if not isinstance(h, str):
        return tuple(h) if len(h) == 4 else (h[0], h[1], h[2], a)
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    return (c[0], c[1], c[2], a)


def mat(name, color, rough=0.6, emit=0.0, spec=0.35):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexcol(color)
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    if emit:
        b.inputs["Emission Color"].default_value = hexcol(color)
        b.inputs["Emission Strength"].default_value = emit
    return m


def emit_mat(name, color, strength=1.0, alpha=1.0):
    """Pure emission (effects, glows, stars): no shading, no haze, optional alpha."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexcol(color)
    em.inputs["Strength"].default_value = strength
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    m["no_haze"] = True
    return m


def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(name, loc, size, material, yaw=0.0, bevel=0.06):
    me = bpy.data.meshes.new(name)
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.materials.append(material)
    ob = _link(bpy.data.objects.new(name, me))
    ob.location = loc
    ob.rotation_euler = (0, 0, math.radians(yaw))
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width = bevel
        md.segments = 2
    return ob


class Batch:
    """Many boxes / prisms merged into one mesh per material (hundreds of set pieces at the cost of a few objects)."""

    def __init__(self, name):
        self.name = name
        self.parts = {}     # material -> (verts, faces)

    def box(self, center, size, material, yaw=0.0):
        cx, cy, cz = center
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        vs, fs = self.parts.setdefault(material, ([], []))
        o = len(vs)
        for (x, y, z) in ((-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
                          (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)):
            vs.append((cx + x * c - y * s, cy + x * s + y * c, cz + z))
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            fs.append(tuple(o + i for i in f))

    def obox(self, center, ux, uy, uz, size, material):
        """Oriented box: unit axes ux, uy, uz (e.g. a roof slab tilted along a slope)."""
        vs, fs = self.parts.setdefault(material, ([], []))
        o = len(vs)
        hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
        for (a, b, c) in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                          (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            vs.append(tuple(center[i] + a * hx * ux[i] + b * hy * uy[i] + c * hz * uz[i] for i in range(3)))
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            fs.append(tuple(o + i for i in f))

    def mesh(self, verts, faces, material):
        vs, fs = self.parts.setdefault(material, ([], []))
        o = len(vs)
        vs.extend(verts)
        fs.extend(tuple(o + i for i in f) for f in faces)

    def gable(self, x0, x1, yf, yb, z, rise, material, over=0.0):
        """Triangular-prism roof, ridge along x (front eave at yf > back eave at yb, eaves at z)."""
        ym = (yf + yb) / 2
        x0, x1, yf, yb = x0 - over, x1 + over, yf + over, yb - over
        zz = z - over * rise / max(1e-6, (yf - yb) / 2 - over)
        v = [(x0, yf, zz), (x1, yf, zz), (x1, ym, z + rise), (x0, ym, z + rise), (x0, yb, zz), (x1, yb, zz)]
        self.mesh(v, [(0, 1, 2, 3), (3, 2, 5, 4), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2)], material)

    def cone(self, center, r0, r1, h, material, sides=7, rot=0.0):
        """Frustum (r1=0: cone) standing on center (bottom centre)."""
        cx, cy, cz = center
        vs, fs = self.parts.setdefault(material, ([], []))
        o = len(vs)
        for k in range(sides):
            a = rot + 2 * math.pi * k / sides
            vs.append((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cz))
        top = []
        if r1 > 1e-4:
            for k in range(sides):
                a = rot + 2 * math.pi * k / sides
                vs.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cz + h))
            for k in range(sides):
                k2 = (k + 1) % sides
                fs.append((o + k, o + k2, o + sides + k2, o + sides + k))
            fs.append(tuple(o + sides + k for k in range(sides)))
        else:
            vs.append((cx, cy, cz + h))
            for k in range(sides):
                fs.append((o + k, o + (k + 1) % sides, o + sides))
        fs.append(tuple(o + k for k in reversed(range(sides))))

    def build(self, shadows=True):
        obs = []
        for m, (vs, fs) in self.parts.items():
            me = bpy.data.meshes.new(self.name)
            me.from_pydata(vs, [], fs)
            me.materials.append(m)
            me.update()
            ob = _link(bpy.data.objects.new(self.name, me))
            if not shadows:
                ob.visible_shadow = False
            obs.append(ob)
        return obs


def plane(name, x0, y0, x1, y1, z, material):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.materials.append(material)
    return _link(bpy.data.objects.new(name, me))


# ------------------------------------------------------------------ baseplate texture

STUD_PITCH = 1.36  # studs between square centres: slap f10 floor rows give pitch/camera-height 0.38 with h 3.6


def _stud_images(px=256):
    """Colour + height for one tile of the Roblox 2022 baseplate: a lime plate with one inset rounded square
    (48 % of the pitch, corner radius 30 % of its half size), a dark-green groove ring around it, the square
    floor a touch lighter. Measured from slap f10/f45: plate (82,184,72), square (90,199,72), groove ~#2e8f2c."""
    import numpy as np
    y, x = np.mgrid[0:px, 0:px].astype(np.float32) / px
    cx, cy = x - 0.5, y - 0.5
    half, rad = 0.235, 0.075
    qx, qy = np.abs(cx) - (half - rad), np.abs(cy) - (half - rad)
    d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - rad
    plate = np.array(hexcol("#58bb47")[:3], np.float32)
    floor = np.array(hexcol("#5fc44c")[:3], np.float32)
    groove = np.array(hexcol("#17681a")[:3], np.float32)
    inside = np.clip(0.5 - d / 0.006, 0, 1)[..., None]
    col = floor * inside + plate * (1 - inside)
    ring = np.exp(-((d + 0.011) / 0.019) ** 2)[..., None]          # groove just inside the edge
    col = col * (1 - ring) + groove * ring
    halo = (np.exp(-np.maximum(d, 0) / 0.03) * (d > 0))[..., None]  # soft shade on the plate around the edge
    col = col * (1 - 0.12 * halo)
    # height: plate 1, recess 0 with a short rounded wall
    h = np.clip((d + 0.012) / 0.024, 0, 1)
    h = h * h * (3 - 2 * h)
    rgba = np.concatenate([col, np.ones_like(col[..., :1])], -1)
    img = bpy.data.images.new("stud_col", px, px, alpha=False, float_buffer=True)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    himg = bpy.data.images.new("stud_h", px, px, alpha=False, float_buffer=True)
    hh = np.repeat(h[..., None], 3, -1)
    himg.pixels.foreach_set(np.concatenate([hh, np.ones_like(hh[..., :1])], -1).astype(np.float32).ravel())
    try:
        himg.colorspace_settings.name = "Non-Color"
    except Exception:
        pass
    img.update()
    himg.update()
    return img, himg


def baseplate(size=1600.0, pitch=STUD_PITCH):
    ob = plane("baseplate", -size / 2, -size / 2, size / 2, size / 2, 0, bpy.data.materials.new("baseplate"))
    m = ob.data.materials[0]
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.62
    try:
        b.inputs["Specular IOR Level"].default_value = 0.3
    except KeyError:
        pass
    col, hgt = _stud_images()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / pitch, 1 / pitch, 1)
    mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = col
    tx.interpolation = "Smart"
    th = nt.nodes.new("ShaderNodeTexImage")
    th.image = hgt
    th.interpolation = "Smart"
    for t in (tx, th):
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(th.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    return ob


# ------------------------------------------------------------------ procedural ground materials


def _noise_mat(name, c1, c2, scale=40.0, rough=0.85, speck=None, speck_scale=260.0, bump=0.0, detail=4.0):
    """Two-colour noise material (concrete, asphalt, lawn, mulch); optional dark speckles and bump."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = 0.25
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale / 100.0
    nz.inputs["Detail"].default_value = detail
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = hexcol(c1)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = hexcol(c2)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    col = ramp.outputs[0]
    if speck:
        vz = nt.nodes.new("ShaderNodeTexNoise")
        vz.inputs["Scale"].default_value = speck_scale / 100.0 * 10
        vz.inputs["Detail"].default_value = 2.0
        nt.links.new(tc.outputs["Object"], vz.inputs["Vector"])
        r2 = nt.nodes.new("ShaderNodeValToRGB")
        r2.color_ramp.elements[0].position = 0.3
        r2.color_ramp.elements[0].color = (1, 1, 1, 1)
        r2.color_ramp.elements[1].position = 0.36
        r2.color_ramp.elements[1].color = (0, 0, 0, 1)
        nt.links.new(vz.outputs["Fac"], r2.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(r2.outputs[0], mix.inputs[0])
        nt.links.new(col, mix.inputs[6])
        mix.inputs[7].default_value = hexcol(speck)
        col = mix.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.02
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


TEX = os.path.join(ROOT, "assets", "textures")


def tex_mat(name, kind, tile=10.0, tint="#ffffff", tint_mix=0.0, bright=1.0, rough=0.85, normal=0.6):
    """Image-textured ground (assets/textures/<kind>_col.jpg + _nrm.jpg, CC0), tiled every `tile` studs in object
    space (planes/batches sit at the origin, so this is world space), optionally tinted toward a Roblox colour."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = 0.25
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / tile, 1.0 / tile, 1.0 / tile)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    col = nt.nodes.new("ShaderNodeTexImage")
    col.image = bpy.data.images.load(os.path.join(TEX, kind + "_col.jpg"), check_existing=True)
    nt.links.new(mp.outputs["Vector"], col.inputs["Vector"])
    out = col.outputs["Color"]
    if tint_mix > 0:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "COLOR"
        mix.inputs[0].default_value = tint_mix
        nt.links.new(out, mix.inputs[6])
        mix.inputs[7].default_value = hexcol(tint)
        out = mix.outputs[2]
    if abs(bright - 1.0) > 1e-3:
        bc = nt.nodes.new("ShaderNodeBrightContrast")
        bc.inputs["Bright"].default_value = bright - 1.0
        nt.links.new(out, bc.inputs["Color"])
        out = bc.outputs["Color"]
    nt.links.new(out, b.inputs["Base Color"])
    np_ = os.path.join(TEX, kind + "_nrm.jpg")
    if normal and os.path.exists(np_):
        nm = nt.nodes.new("ShaderNodeTexImage")
        nm.image = bpy.data.images.load(np_, check_existing=True)
        nm.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], nm.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal
        nt.links.new(nm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    return m


def grass_mat(name="grass"):
    return tex_mat(name, "grass", tile=9.0, tint="#7fd13b", tint_mix=0.5, bright=1.28, rough=0.95, normal=0.8)


def concrete_mat(name="concrete", tint="#c9c5cf"):
    return tex_mat(name, "concrete", tile=12.0, tint=tint, tint_mix=0.25, bright=1.0, rough=0.9, normal=0.5)


def asphalt_mat(name="asphalt"):
    return tex_mat(name, "asphalt", tile=10.0, tint="#44444c", tint_mix=0.2, bright=1.0, rough=0.85, normal=0.5)


def _brick_mat(name="brick", c1="#a66a5c", c2="#97604f", mortar="#d4c6c0", scale=1.7):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    # bricks on vertical faces: use (x + y, z) so walls facing either axis get bricks
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], add.inputs[0])
    nt.links.new(sep.outputs["Y"], add.inputs[1])
    nt.links.new(add.outputs[0], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    nt.links.new(comb.outputs[0], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = hexcol(c1)
    br.inputs["Color2"].default_value = hexcol(c2)
    br.inputs["Mortar"].default_value = hexcol(mortar)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.035
    br.inputs["Brick Width"].default_value = 1.1
    br.inputs["Row Height"].default_value = 0.42
    br.offset = 0.5
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.35
    bp.inputs["Distance"].default_value = 0.03
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


# ------------------------------------------------------------------ sky / lights


def sky(scene, kind, lk):
    """World: the camera sees a painted skybox (gradient + clouds, or navy + 4-point stars); everything else is lit
    by a flat ambient colour (blue-violet: that is what tints the shadows)."""
    w = bpy.data.worlds.new("sky")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    L = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nrm = nt.nodes.new("ShaderNodeVectorMath")
    nrm.operation = "NORMALIZE"
    L(tc.outputs["Generated"], nrm.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(nrm.outputs[0], sep.inputs[0])

    def math(op, a, b=None, v=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n.outputs[0]

    def ramp(fac, stops):
        r = nt.nodes.new("ShaderNodeValToRGB")
        els = r.color_ramp.elements
        while len(els) < len(stops):
            els.new(0.5)
        for e, (p, c) in zip(els, stops):
            e.position = p
            e.color = hexcol(c)
        L(fac, r.inputs[0])
        return r.outputs[0]

    def mixc(fac, a, b, blend="MIX"):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        for i, x in ((0, fac), (6, a), (7, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            elif isinstance(x, tuple):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n.outputs[2]

    z = sep.outputs["Z"]
    # dome projection for clouds / stars: p = xy / (z + 0.12)
    zc = math("ADD", z, 0.12)
    zc = math("MAXIMUM", zc, 0.02)
    px = math("DIVIDE", sep.outputs["X"], zc)
    py = math("DIVIDE", sep.outputs["Y"], zc)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    L(px, comb.inputs["X"])
    L(py, comb.inputs["Y"])
    dome = comb.outputs[0]
    if kind == "night":
        col = ramp(z, lk.get("sky") or [(0.0, "#0f2029"), (0.06, "#08141f"), (0.3, "#040c16"), (1.0, "#02060c")])
        # big sparse grey 4-point stars + a few small dots
        rot = nt.nodes.new("ShaderNodeVectorRotate")
        rot.rotation_type = "Z_AXIS"
        rot.inputs["Angle"].default_value = math_rad(17)
        L(dome, rot.inputs["Vector"])
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.voronoi_dimensions = "2D"
        vor.inputs["Scale"].default_value = 1.5
        vor.inputs["Randomness"].default_value = 0.7
        L(rot.outputs[0], vor.inputs["Vector"])
        d = nt.nodes.new("ShaderNodeVectorMath")
        d.operation = "SUBTRACT"
        L(rot.outputs[0], d.inputs[0])
        L(vor.outputs["Position"], d.inputs[1])
        ds = nt.nodes.new("ShaderNodeSeparateXYZ")
        L(d.outputs[0], ds.inputs[0])
        ax = math("POWER", math("ABSOLUTE", ds.outputs["X"]), 0.5)
        ay = math("POWER", math("ABSOLUTE", ds.outputs["Y"]), 0.5)
        astro = math("ADD", ax, ay)                     # astroid-like: small along the axes -> 4 points
        star = math("SUBTRACT", 1.0, math("DIVIDE", astro, 0.42))
        star = math("MAXIMUM", star, 0.0)
        star = math("POWER", star, 1.6)
        # keep only ~35 % of cells, random brightness
        cs = nt.nodes.new("ShaderNodeSeparateColor")
        L(vor.outputs["Color"], cs.inputs[0])
        keep = math("GREATER_THAN", cs.outputs[0], 0.78)
        star = math("MULTIPLY", star, keep)
        star = math("MULTIPLY", star, math("ADD", 0.45, math("MULTIPLY", cs.outputs[1], 0.5)))
        above = math("GREATER_THAN", z, 0.06 if lk.get("stars", True) else 2.0)   # "stars": False = plain sky
        star = math("MULTIPLY", star, above)
        col = mixc(star, col, hexcol("#8a90b8"))
        # tiny dots
        vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
        vor2.voronoi_dimensions = "2D"
        vor2.inputs["Scale"].default_value = 14.0
        L(dome, vor2.inputs["Vector"])
        dot = math("LESS_THAN", vor2.outputs["Distance"], 0.035)
        cs2 = nt.nodes.new("ShaderNodeSeparateColor")
        L(vor2.outputs["Color"], cs2.inputs[0])
        dot = math("MULTIPLY", dot, math("GREATER_THAN", cs2.outputs[0], 0.7))
        dot = math("MULTIPLY", dot, math("MULTIPLY", above, 0.0))
        col = mixc(dot, col, hexcol("#9aa0c8"))
    else:
        col = ramp(z, lk.get("sky") or [(0.0, "#cfe9f6"), (0.06, "#a9d6f6"), (0.25, "#5aa6f2"), (0.7, "#2a78e6")])
        # cumulus: fbm noise on the dome, thresholded, with a slightly grey-blue underside
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.noise_dimensions = "3D"
        nz.inputs["Scale"].default_value = 0.9
        nz.inputs["Detail"].default_value = 7.0
        nz.inputs["Roughness"].default_value = 0.58
        L(dome, nz.inputs["Vector"])
        cov = ramp(nz.outputs["Fac"], [(0.48, "#000000"), (0.62, "#ffffff")])
        cs = nt.nodes.new("ShaderNodeSeparateColor")
        L(cov, cs.inputs[0])
        cloud = cs.outputs[0]
        fade = math("MULTIPLY", math("SUBTRACT", z, 0.015), 9.0)
        fade = math("MINIMUM", math("MAXIMUM", fade, 0.0), 1.0)
        cloud = math("MULTIPLY", cloud, fade)
        shade = ramp(nz.outputs["Fac"], lk.get("clouds") or [(0.5, "#c8d6ea"), (0.75, "#ffffff")])
        col = mixc(math("MULTIPLY", cloud, 0.95), col, shade)
    cam_bg = nt.nodes.new("ShaderNodeBackground")
    cam_bg.inputs["Strength"].default_value = 1.0
    L(col, cam_bg.inputs["Color"])
    amb = lk["ambient"]
    light_bg = nt.nodes.new("ShaderNodeBackground")
    light_bg.inputs["Color"].default_value = hexcol(amb["color"])
    light_bg.inputs["Strength"].default_value = amb["strength"]
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    L(lp.outputs["Is Camera Ray"], mix.inputs[0])
    L(light_bg.outputs[0], mix.inputs[1])
    L(cam_bg.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    return w


def math_rad(d):
    return math.radians(d)


def sun(energy=2.75, elev=52, az=-38, color="#fff1dc", angle=2.0, shadow=True):
    """az in camera terms: 0 = behind the default camera (+y side), negative = screen-left (+x)."""
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy = energy
    s.data.angle = math.radians(angle)
    s.data.color = hexcol(color)[:3]
    s.data.use_shadow = shadow
    a, e = math.radians(az), math.radians(elev)
    d = Vector((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    s.rotation_mode = "QUATERNION"
    s.rotation_quaternion = d.to_track_quat("Z", "Y")
    try:
        s.data.shadow_maximum_resolution = 0.02
    except Exception:
        pass
    _link(s)
    return s


def point(loc, color, energy=300.0, radius=0.5):
    L = bpy.data.lights.new("glow", "POINT")
    L.energy = energy
    L.color = hexcol(color)[:3]
    L.shadow_soft_size = radius
    ob = _link(bpy.data.objects.new("glow", L))
    ob.location = loc
    return ob


# ------------------------------------------------------------------ haze


def apply_haze(lk):
    """Distance haze baked into every set material (not actors, not effects): mix toward the haze colour by
    view distance, f = max * (1 - exp(-(d - start) / scale)). Cheap, anti-aliased, leaves the skybox alone."""
    hz = lk.get("haze")
    if not hz:
        return
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.get("no_haze") or m.get("hazed"):
            continue
        nt = m.node_tree
        outs = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"]
        if not outs or not outs[0].inputs["Surface"].is_linked:
            continue
        o = outs[0]
        src = o.inputs["Surface"].links[0].from_socket
        cam = nt.nodes.new("ShaderNodeCameraData")
        n1 = nt.nodes.new("ShaderNodeMath")
        n1.operation = "SUBTRACT"
        nt.links.new(cam.outputs["View Distance"], n1.inputs[0])
        n1.inputs[1].default_value = hz["start"]
        n2 = nt.nodes.new("ShaderNodeMath")
        n2.operation = "MULTIPLY"
        nt.links.new(n1.outputs[0], n2.inputs[0])
        n2.inputs[1].default_value = -1.0 / hz["scale"]
        n3 = nt.nodes.new("ShaderNodeMath")
        n3.operation = "MINIMUM"
        nt.links.new(n2.outputs[0], n3.inputs[0])
        n3.inputs[1].default_value = 0.0
        n4 = nt.nodes.new("ShaderNodeMath")
        n4.operation = "EXPONENT"
        nt.links.new(n3.outputs[0], n4.inputs[0])
        n5 = nt.nodes.new("ShaderNodeMath")
        n5.operation = "MULTIPLY_ADD"     # (exp * -max) + max
        nt.links.new(n4.outputs[0], n5.inputs[0])
        n5.inputs[1].default_value = -hz["max"]
        n5.inputs[2].default_value = hz["max"]
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = hexcol(hz["color"])
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(n5.outputs[0], mix.inputs[0])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], o.inputs["Surface"])
        m["hazed"] = True


# ------------------------------------------------------------------ dressing


def voxel_pine(B, x, y, s, leaf, trunk, steps=5, rot=0.0):
    """Blocky stepped pine (slap video): a square trunk and 5 stacked square slabs getting narrower."""
    B.box((x, y, 2.0 * s), (1.6 * s, 1.6 * s, 4.0 * s), trunk, rot)
    w0, hstep = 9.0, 2.2
    for i in range(steps):
        w = w0 * (1 - i / (steps + 0.6))
        B.box((x, y, (3.2 + hstep * (i + 0.5)) * s), (w * s, w * s, hstep * s), leaf, rot)
    B.box((x, y, (3.2 + hstep * steps + 0.8) * s), (1.4 * s, 1.4 * s, 1.6 * s), leaf, rot)


def lowpoly_pine(B, x, y, s, leaf, trunk, rot=0.0):
    """Low-poly suburban pine (groceries video): 3 stacked 7-sided cones on a short trunk."""
    B.cone((x, y, 0), 0.45 * s, 0.38 * s, 2.0 * s, trunk, 6, rot)
    for i, (r, z0, h) in enumerate(((2.9, 1.6, 4.2), (2.3, 3.8, 3.8), (1.6, 5.9, 3.6))):
        B.cone((x, y, z0 * s), r * s, 0.0, h * s, leaf, 7, rot + i * 0.4)


def stepped_wall(B, x0, y, length, base_h, material, depth=4.0, yaw=0.0, rng=None, w=(2.5, 4.5)):
    """Row of tall blocks of varying height side by side (the lavender pillars in the slap video)."""
    rng = rng or random.Random(1)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    u = 0.0
    while u < length:
        bw = rng.uniform(*w)
        h = base_h * rng.uniform(0.55, 1.25)
        cx, cy = x0 + c * (u + bw / 2), y + s * (u + bw / 2)
        B.box((cx, cy, h / 2), (bw, depth * rng.uniform(0.8, 1.2), h), material, yaw)
        u += bw


def ring(rng, r0, r1, n, fn, a0=0.0, a1=2 * math.pi):
    for i in range(n):
        a = rng.uniform(a0, a1)
        r = rng.uniform(r0, r1)
        fn(math.cos(a) * r, math.sin(a) * r, i)


def _clear(x, y, r=14.0):
    """Keep the acting area (origin) free."""
    return math.hypot(x, y) > r


def _behind_ok(x, y):
    """Near dressing must not stand between the default camera (+y, up to ~40 studs out) and the actors."""
    return _lane_ok(x, y, 16.0, 22.0)


def _lane_ok(x, y, half=9.0, r0=22.0):
    """Outside the action radius and outside a lane toward the default camera (+y, az 0)."""
    if math.hypot(x, y) < r0:
        return False
    return not (y > 0 and abs(x) < half + 0.15 * y)


def _midground(B, rng, night):
    """Small Roblox builds between the action and the tree wall: little block houses with pyramid roofs, crate
    stacks, low walls, lamp posts, a spawn pad."""
    if night:
        wallc = [mat("mg_wall%d" % i, c, 0.7) for i, c in enumerate(("#8e88c4", "#7a76a8", "#a69ee0"))]
        roofc = [mat("mg_roof%d" % i, c, 0.7) for i, c in enumerate(("#5a3a6a", "#3a4a6a"))]
    else:
        wallc = [mat("mg_wall%d" % i, c, 0.7) for i, c in enumerate(("#f5f0e6", "#f2c14e", "#7cc3e8", "#e8a0b4",
                                                                      "#b9b5d9"))]
        roofc = [mat("mg_roof%d" % i, c, 0.7) for i, c in enumerate(("#c4473a", "#3b6fb6", "#6b4630"))]
    crate = mat("mg_crate", "#a8743e" if not night else "#7a5a3e", 0.8)
    stone = mat("mg_stone", "#a3a2a5" if not night else "#6e6c88", 0.75)
    lamp = emit_mat("mg_lamp", "#ffe2a0" if not night else "#ff9ae8", 4.0)
    placed = []

    def spot(r0, r1, pad):
        for _ in range(60):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(r0, r1)
            x, y = math.cos(a) * r, math.sin(a) * r
            if not _lane_ok(x, y):
                continue
            if 0 < x < 50 and -40 < y < -22:
                continue
            if all(math.hypot(x - px, y - py) > pad + pp for px, py, pp in placed):
                placed.append((x, y, pad))
                return x, y
        return None

    for i in range(7):                      # block houses
        p = spot(28, 58, 7)
        if not p:
            continue
        x, y = p
        w, d, h = rng.uniform(7, 11), rng.uniform(7, 10), rng.uniform(5, 7)
        yaw = rng.choice((0, 15, 30, 45, 60, 90))
        B.box((x, y, h / 2), (w, d, h), rng.choice(wallc), yaw)
        B.cone((x, y, h), max(w, d) * 0.78, 0.0, rng.uniform(3, 4.5), rng.choice(roofc), 4,
               math.radians(yaw + 45))
        B.box((x, y, 1.6), (1.8, d + 0.1, 3.2), stone, yaw)          # door strip
    for i in range(8):                      # crate stacks
        p = spot(23, 50, 3)
        if not p:
            continue
        x, y = p
        for k in range(rng.randint(2, 4)):
            B.box((x + rng.uniform(-1.2, 1.2), y + rng.uniform(-1.2, 1.2), 1.0 + 2.0 * (k // 2)), (2, 2, 2), crate,
                  rng.uniform(0, 90))
    for i in range(6):                      # low walls
        p = spot(24, 55, 5)
        if not p:
            continue
        x, y = p
        B.box((x, y, 1.0), (rng.uniform(7, 12), 1.0, 2.0), stone, rng.uniform(0, 180))
    for i in range(8):                      # lamp posts
        p = spot(23, 55, 2)
        if not p:
            continue
        x, y = p
        B.box((x, y, 4.0), (0.45, 0.45, 8.0), stone)
        B.box((x, y, 8.4), (1.0, 1.0, 1.0), lamp)
    p = spot(24, 40, 5)                     # spawn pad
    if p:
        B.box((p[0], p[1], 0.2), (6, 6, 0.4), stone)


def _models():
    sys.path.insert(0, os.path.join(ROOT, "blender"))
    import props as rbx_props   # blender/props.py: converted Roblox models (reused, not modified)
    return rbx_props


# ------------------------------------------------------------------ sets


def _baseplate_set(rng, night):
    bp = baseplate()
    if night:
        bp.data.materials[0]["no_haze"] = True     # slap: the lime floor stays bright to the horizon
    B = Batch("set")
    if night:
        leaf, trunk = mat("leaf", "#2c3e37", 0.85), mat("trunk", "#6a1c24", 0.8)
        pillar, pillar2 = mat("pillar", "#a69ee0", 0.7), mat("pillar2", "#8e88c4", 0.7)
    else:
        leaf, trunk = mat("leaf", "#3f9c3c", 0.8), mat("trunk", "#6b4630", 0.8)
        pillar, pillar2 = mat("pillar", "#b9b5d9", 0.7), mat("pillar2", "#a3a2a5", 0.7)
    # a wall of stepped pillars on screen-left (+x) and behind-left, like the slap arena
    stepped_wall(B, 9.0, -30.0, 34.0, 16.0, pillar, depth=6.0, yaw=0, rng=rng, w=(4.0, 8.0))
    stepped_wall(B, 44.0, -30.0, 40.0, 18.0, pillar2, depth=6.0, yaw=90, rng=rng, w=(4.0, 8.0))
    stepped_wall(B, -40.0, 60.0, 50.0, 18.0, pillar, depth=6.0, yaw=-60, rng=rng, w=(4.0, 8.0))
    stepped_wall(B, -70.0, -50.0, 40.0, 22.0, pillar2, depth=6.0, yaw=20, rng=rng, w=(4.0, 8.0))
    # mid-ground 24-60 studs (clear 22-stud radius around the action, a narrow lane toward the default camera):
    # voxel pines + small Roblox builds, so wides and cameras 30-45 studs out never see bare floor
    for i in range(46):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(26, 60) if i < 30 else rng.uniform(60, 92)
        x, y = math.cos(a) * r, math.sin(a) * r
        if 0 < x < 50 and -40 < y < -6:
            continue            # leave the pillar wall readable (screen-left of the default camera)
        if not _lane_ok(x, y, 11.0):
            continue
        voxel_pine(B, x, y, rng.uniform(1.1, 1.9), leaf, trunk, rot=rng.uniform(-0.3, 0.3))
    _midground(B, rng, night)
    for i in range(90):         # far ring (hazed): fills the horizon everywhere
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(95, 220)
        voxel_pine(B, math.cos(a) * r, math.sin(a) * r, rng.uniform(2.0, 3.6), leaf, trunk)
    if not night:
        cols = ["#f2c14e", "#e86a5c", "#7cc3e8", "#b58be0", "#f5f0e6", "#8fd18b"]
        cm = [mat("bldg%d" % i, c, 0.7) for i, c in enumerate(cols)]
        for i in range(26):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(140, 260)
            B.box((math.cos(a) * r, math.sin(a) * r, 0), (rng.uniform(12, 26), rng.uniform(12, 26),
                                                          2 * rng.uniform(14, 40)), rng.choice(cm), rng.uniform(0, 90))
    B.build()
    if night:
        # neon glows: a pink gem + magenta lamps that tint the floor (Future-style local lights)
        gem = emit_mat("gem", "#ff4fd8", 6.0)
        for (x, y) in ((-14.0, -16.0), (18.0, 22.0), (-26.0, 10.0)):
            g = box("gem", (x, y, 1.4), (0.9, 0.9, 1.3), gem, yaw=45, bevel=0)
            g.rotation_euler[0] = math.radians(45)
            g.visible_shadow = False
            point((x, y, 1.6), "#ff5ae0", 900.0, 0.3)


def _driveway_set(rng, season=None):
    """Suburban driveway. Actors around the origin on the driveway, facing +y (camera side). The house is behind
    them (-y), the street in front (+y). season="snow" (driveway_snow): snow lawn, shovelled pale driveway with
    snow ridges, snow on the roofs, snowy pines and procedural snowy houses instead of the catalogue houses."""
    snowy = season == "snow"
    Bm = Batch("ground")
    lawn = snow_mat("lawn") if snowy else grass_mat("lawn")
    concrete = concrete_mat("concrete", "#d3d8e2" if snowy else "#bdb6c0")
    asphalt = asphalt_mat("asphalt")
    sidewalk = concrete_mat("sidewalk", "#e2e6ee" if snowy else "#d0cdd4")
    mulch = (snow_mat("mulch") if snowy else
             _noise_mat("mulch", "#6a3626", "#7d4430", scale=90.0, rough=0.95, bump=0.4))
    yellow = mat("yline", "#f2c230", 0.6)
    white = mat("white", "#f4f4f2", 0.55)
    plane("lawn", -900, -900, 900, 900, 0.0, lawn)
    # driveway: from the garage (y=-26) to the road (y=26), x -8..8
    Bm.box((0.0, 0.0, 0.04), (17.0, 54.0, 0.08), concrete)
    # walk to the front door
    Bm.box((16.0, -18.0, 0.04), (3.0, 12.0, 0.08), concrete)
    # sidewalk, curb, road (double yellow), far sidewalk
    Bm.box((0.0, 24.0, 0.06), (900.0, 5.0, 0.12), sidewalk)
    Bm.box((0.0, 37.0, 0.03), (900.0, 21.0, 0.06), asphalt)
    Bm.box((0.0, 36.75, 0.07), (900.0, 0.25, 0.02), yellow)
    Bm.box((0.0, 37.25, 0.07), (900.0, 0.25, 0.02), yellow)
    Bm.box((0.0, 26.75, 0.07), (900.0, 0.3, 0.02), white)
    Bm.box((0.0, 47.25, 0.07), (900.0, 0.3, 0.02), white)
    Bm.box((0.0, 50.0, 0.06), (900.0, 5.0, 0.12), sidewalk)
    # mulch beds along the house front
    Bm.box((25.5, -27.5, 0.05), (30.0, 3.0, 0.1), mulch)
    Bm.box((-14.0, -30.0, 0.05), (6.0, 8.0, 0.1), mulch)
    if snowy:
        _snow_edges(Bm, lawn)
        for sx in (-1, 1):                                   # shovelled ridges along the driveway
            Bm.box((sx * 9.0, -2.0, 0.3), (1.4, 48.0, 0.6), lawn)
    Bm.build()
    # ---- the house: a garage block with a front-facing brick gable (groceries f91) + a living wing on screen-left
    brick = _brick_mat()
    trim = mat("trim", "#f2f0ec", 0.6)
    roofm = _noise_mat("roof", "#4f4a52", "#5d5860", scale=120.0, rough=0.9, bump=0.3)
    door = mat("door", "#7a3a2a", 0.6)
    glass = mat("glass", "#9cc8e8", 0.12, emit=0.15, spec=0.8)
    y0 = -26.0
    H = Batch("house")
    gw, gd, gh, pitch = 21.0, 26.0, 11.0, math.radians(32)
    H.box((0.0, y0 - gd / 2, gh / 2), (gw, gd, gh), brick)
    ww, wd, wh = 30.0, 22.0, 10.0                     # wing: x 10.5 .. 40.5, set back 3 studs
    H.box((gw / 2 + ww / 2, y0 - 3 - wd / 2, wh / 2), (ww, wd, wh), brick)
    H.build()
    # garage gable (front + back) and its roof (ridge along y)
    rise = gw / 2 * math.tan(pitch)
    for yy in (y0 + 0.01, y0 - gd - 0.01):
        me = bpy.data.meshes.new("gable")
        me.from_pydata([(gw / 2, yy, gh), (-gw / 2, yy, gh), (0.0, yy, gh + rise)], [], [(0, 1, 2)])
        me.materials.append(brick)
        _link(bpy.data.objects.new("gable", me))
    slab = gw / 2 / math.cos(pitch) + 1.0
    for side in (-1, 1):
        r = box("roof", (side * (gw / 4 + 0.25), y0 - gd / 2, gh + rise / 2 + 0.45), (slab, gd + 1.6, 0.6), roofm, bevel=0)
        r.rotation_euler[1] = side * pitch
    # wing roof (ridge along x, slopes front/back)
    wrise = wd / 2 * math.tan(math.radians(26))
    wslab = wd / 2 / math.cos(math.radians(26)) + 1.0
    for side in (-1, 1):
        r = box("roof", (gw / 2 + ww / 2 + 0.5, y0 - 3 - wd / 2 + side * (wd / 4 + 0.2), wh + wrise / 2 + 0.4),
                (ww + 1.0, wslab, 0.6), roofm, bevel=0)
        r.rotation_euler[0] = -side * math.radians(26)
    for xx in (gw / 2 + ww + 0.01,):
        me = bpy.data.meshes.new("gable")
        me.from_pydata([(xx, y0 - 3, wh), (xx, y0 - 3 - wd, wh), (xx, y0 - 3 - wd / 2, wh + wrise)], [], [(0, 1, 2)])
        me.materials.append(brick)
        _link(bpy.data.objects.new("gable", me))
    if snowy:                                                # snow caps on both roofs
        cap = snow_mat("roof_snow")
        for side in (-1, 1):
            r = box("roof_snow", (side * (gw / 4 + 0.15), y0 - gd / 2, gh + rise / 2 + 0.95),
                    (slab - 0.6, gd + 1.2, 0.5), cap, bevel=0.15)
            r.rotation_euler[1] = side * pitch
            r = box("roof_snow", (gw / 2 + ww / 2 + 0.5, y0 - 3 - wd / 2 + side * (wd / 4 + 0.1), wh + wrise / 2 + 0.9),
                    (ww + 0.6, wslab - 0.6, 0.5), cap, bevel=0.15)
            r.rotation_euler[0] = -side * math.radians(26)
    # garage door: white panels in a trim frame, a row of small windows, white fascia along the gable
    G = Batch("garage")
    G.box((0.0, y0 + 0.15, 4.45), (17.2, 0.3, 8.9), trim)
    gdoor = mat("garage_door", "#ececea", 0.45)
    for k in range(4):
        G.box((0.0, y0 + 0.35, 0.95 + k * 2.05), (16.0, 0.25, 1.85), gdoor)
    for k in range(4):
        G.box((-5.7 + k * 3.8, y0 + 0.5, 7.0), (3.0, 0.12, 0.85), glass)
    G.box((0.0, y0 + 0.2, gh + 0.2), (gw + 0.4, 0.4, 0.4), trim)
    # wing: front door, two windows with sills
    wy = y0 - 3 + 0.01
    G.box((16.0, wy + 0.2, 3.6), (4.2, 0.3, 7.4), trim)
    G.box((16.0, wy + 0.35, 3.4), (3.4, 0.3, 6.8), door)
    for wx in (24.0, 34.0):
        G.box((wx, wy + 0.2, 5.6), (6.4, 0.3, 4.8), trim)
        G.box((wx, wy + 0.4, 5.6), (5.6, 0.25, 4.0), glass)
        G.box((wx, wy + 0.55, 5.6), (0.3, 0.12, 4.0), trim)
        G.box((wx, wy + 0.3, 3.0), (7.0, 0.8, 0.4), trim)
    G.build()
    # ---- models: bushes on the mulch, houses next door / across the street / far rows, lamps
    P = _models()
    BUSH, BUSH2, LAMP = "1353190583", "5003870763", "15077974482"
    HOUSES = ["8881398029", "9870718323", "8990504731"]
    if snowy:
        _snowy_suburb(rng, P, LAMP, near=((-75.0, -46.0), (70.0, -46.0), (-130.0, -46.0), (125.0, -46.0)))
        return
    for bx in (20, 29, 38):
        P.place(BUSH if bx % 2 else BUSH2, (bx, -27.5, 0.1), yaw=bx * 17, scale=0.42)
    P.place(BUSH2, (-14.0, -29.0, 0.1), yaw=40, scale=0.5)

    def house_row(y, yaw, xs, scale=1.0, cheap=False):
        for i, x in enumerate(xs):
            mid = HOUSES[(i + int(abs(y))) % len(HOUSES)]
            r = P.place(mid, (x, y, 0), yaw=yaw, scale=scale)
            if cheap:
                for o in [r] + list(r.children_recursive):
                    try:
                        o.visible_shadow = False
                    except Exception:
                        pass

    house_row(-46.0, 0, (-75.0, 70.0, -130.0, 125.0))                       # next door (beside our house)
    house_row(78.0, 180, (-60.0, -10.0, 40.0, 90.0, -110.0, 140.0))          # across the street
    house_row(-120.0, 0, (-160.0, -100.0, -40.0, 20.0, 80.0, 140.0, 200.0), 1.1, cheap=True)
    house_row(170.0, 180, (-170.0, -100.0, -30.0, 40.0, 110.0, 180.0), 1.1, cheap=True)
    for lx in (-40.0, 30.0, 95.0, -105.0):
        P.place(LAMP, (lx, 22.0, 0.12), yaw=180, scale=0.9)
    for lx in (-70.0, 0.0, 65.0):
        P.place(LAMP, (lx, 52.0, 0.12), yaw=0, scale=0.9)
    # ---- pines: yard edges, behind the houses, far rings (all hazed with distance)
    T = Batch("pines")
    leaf, trunk = mat("pine", "#2f6b48", 0.85), mat("pine_trunk", "#5a3a28", 0.9)
    for (x, y, s) in ((-40.0, -12.0, 1.6), (38.0, -8.0, 1.5), (-52.0, 14.0, 1.3), (46.0, 12.0, 1.4),
                      (-8.0, 64.0, 1.5), (34.0, 62.0, 1.3), (-48.0, 63.0, 1.6), (-20.0, -66.0, 2.2),
                      (24.0, -70.0, 2.4), (60.0, -64.0, 2.0), (-60.0, -70.0, 2.3)):
        lowpoly_pine(T, x, y, s, leaf, trunk, rot=rng.uniform(0, 1))
    for i in range(120):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(110, 320)
        lowpoly_pine(T, math.cos(a) * r, math.sin(a) * r, rng.uniform(2.0, 3.6), leaf, trunk, rot=rng.uniform(0, 1))
    T.build()


# ------------------------------------------------------------------ snow / spring suburb (2026-12-15)


def snow_mat(name="snow"):
    return _noise_mat(name, "#eef4ff", "#ffffff", scale=10.0, rough=0.55, bump=0.25, detail=5)


def _snow_edges(B, snow, gaps=((-8.5, 8.5),)):
    """Plough berms along both kerbs of the street (y 26.5 and 47.5), open where driveways / paths cross."""
    xs = sorted(gaps)
    for y in (26.9, 47.6):
        x = -450.0
        for g0, g1 in xs + [(450.0, 450.0)]:
            if g0 > x:
                B.box(((x + g0) / 2, y, 0.3), (g0 - x, 0.9, 0.6), snow)
            x = g1


def snowy_pine(B, x, y, s, leaf, trunk, cap, rot=0.0):
    """lowpoly_pine with a white cap on the top part of every tier."""
    lowpoly_pine(B, x, y, s, leaf, trunk, rot)
    for i, (r, z0, h) in enumerate(((2.9, 1.6, 4.2), (2.3, 3.8, 3.8), (1.6, 5.9, 3.6))):
        B.cone((x, y, (z0 + h * 0.42) * s), r * 0.62 * s, 0.0, h * 0.6 * s, cap, 7, rot + i * 0.4)


def leafy_tree(B, x, y, s, leaf, leaf2, trunk, rot=0.0):
    """Blocky round deciduous tree (spring): a trunk and three stacked leafy frustums."""
    B.cone((x, y, 0), 0.55 * s, 0.4 * s, 4.2 * s, trunk, 6, rot)
    B.cone((x, y, 3.4 * s), 2.4 * s, 3.4 * s, 2.0 * s, leaf, 8, rot)
    B.cone((x, y, 5.4 * s), 3.4 * s, 2.6 * s, 1.8 * s, leaf2, 8, rot + 0.2)
    B.cone((x, y, 7.2 * s), 2.6 * s, 1.0 * s, 1.5 * s, leaf, 8, rot + 0.4)


_HOUSE_WALLS = ("#c9a27e", "#8fb3d9", "#e8d9b5", "#b5655a", "#9bbf9a", "#f2efe8", "#d7b5d6", "#7f93ad")
_HOUSE_ROOFS = ("#5b3a32", "#3f4652", "#6b3b2e", "#4a3b46")


def town_house(B, x, y, w, d, h, wall, roof, trim, glow, cap=None, face=1, rise=None, chimney=False, door=None):
    """Simple gabled house (ridge along x), front toward +y (face=1) or -y (face=-1); cap = snow on the roof."""
    rise = rise if rise is not None else d / 2 * 0.62
    B.box((x, y, h / 2), (w, d, h), wall)
    B.gable(x - w / 2, x + w / 2, y + d / 2, y - d / 2, h, rise, roof, over=0.8)
    if cap is not None:
        B.gable(x - w / 2 + 0.25, x + w / 2 - 0.25, y + d / 2, y - d / 2, h + 0.3, rise, cap, over=0.55)
    fy = y + face * (d / 2 + 0.12)
    B.box((x, fy, 3.0), (2.6, 0.25, 6.0), door or trim)
    for wx in (x - w * 0.3, x + w * 0.3):
        B.box((wx, fy, 4.2), (3.6, 0.22, 3.2), trim)
        B.box((wx, fy + face * 0.08, 4.2), (3.0, 0.2, 2.6), glow)
    if chimney:
        B.box((x + w * 0.28, y - face * d * 0.18, h + rise * 0.8), (1.6, 1.6, rise * 1.2), roof)
        if cap is not None:
            B.box((x + w * 0.28, y - face * d * 0.18, h + rise * 1.42), (1.9, 1.9, 0.35), cap)


def _snowy_suburb(rng, P, LAMP, near=(), across=(-110.0, -60.0, -10.0, 40.0, 90.0, 140.0), across_y=70.0,
                  spring=False, skip=None):
    """Neighbourhood around a home set in snow (or spring): procedural houses next door / across the street / far
    rows, street lamps, pines (snowy) or leafy trees. skip(x, y) -> True keeps a spot free."""
    B = Batch("suburb")
    trim = mat("sb_trim", "#f6f4ef", 0.55)
    glow = emit_mat("sb_glow", "#ffd08a", 1.5) if not spring else mat("sb_glass", "#9cc8e8", 0.15, emit=0.1)
    cap = None if spring else snow_mat("sb_snow")
    walls = [mat("sb_wall%d" % i, c, 0.75) for i, c in enumerate(_HOUSE_WALLS)]
    roofs = [mat("sb_roof%d" % i, c, 0.85) for i, c in enumerate(_HOUSE_ROOFS)]
    k = 0

    def put(x, y, face, s=1.0):
        nonlocal k
        town_house(B, x, y, 22 * s, 18 * s, 9 * s, walls[k % len(walls)], roofs[k % len(roofs)], trim, glow, cap,
                   face=face, chimney=k % 2 == 0)
        k += 1

    for (x, y) in near:
        put(x, y, 1)
    for x in across:
        put(x, across_y, -1)
    for x in range(-190, 220, 50):
        put(x + rng.uniform(-6, 6), -110.0 + rng.uniform(-6, 6), 1, 1.1)
        put(x + 20 + rng.uniform(-6, 6), across_y + 90.0 + rng.uniform(-6, 6), -1, 1.1)
    B.build()
    for lx in (-40.0, 30.0, 95.0, -105.0):
        P.place(LAMP, (lx, 22.0, 0.12), yaw=180, scale=0.9)
    for lx in (-70.0, 0.0, 65.0):
        P.place(LAMP, (lx, 52.0, 0.12), yaw=0, scale=0.9)
    T = Batch("pines")
    leaf, trunk = mat("pine", "#2f6b48" if spring else "#2b5a42", 0.85), mat("pine_trunk", "#5a3a28", 0.9)
    pcap = snow_mat("pine_snow") if not spring else None
    leafm, leafm2 = mat("leafy", "#4caf3f", 0.8), mat("leafy2", "#6cc644", 0.8)
    near_trees = ((-58.0, -8.0, 1.5), (56.0, -4.0, 1.4), (-60.0, 14.0, 1.3), (58.0, 14.0, 1.4), (-8.0, 64.0, 1.5),
                  (34.0, 62.0, 1.3), (-48.0, 63.0, 1.6), (-20.0, -66.0, 2.2), (24.0, -70.0, 2.4), (60.0, -64.0, 2.0),
                  (-60.0, -70.0, 2.3))
    for (x, y, s) in near_trees:
        if skip and skip(x, y):
            continue
        if spring:
            leafy_tree(T, x, y, s, leafm, leafm2, trunk, rot=rng.uniform(0, 1))
        else:
            snowy_pine(T, x, y, s, leaf, trunk, pcap, rot=rng.uniform(0, 1))
    for i in range(120):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(110, 320)
        if spring:
            lowpoly_pine(T, math.cos(a) * r, math.sin(a) * r, rng.uniform(2.0, 3.6), leaf, trunk, rot=rng.uniform(0, 1))
        else:
            snowy_pine(T, math.cos(a) * r, math.sin(a) * r, rng.uniform(2.0, 3.6), leaf, trunk, pcap,
                       rot=rng.uniform(0, 1))
    T.build()


# Leo's house (yards_* sets). Front wall y -12, x -11 .. 11, walls 9 high, roof pitch 40 deg (ridge z 17.4 at y -22).
# Front slope, left to right on screen (+x .. -x): attic DORMER (x 4.4 .. 9.6), the flat snowy PERCH (x 0.4 .. 3.4,
# top z 13.0), the roof HOLE (x -4.0 .. -0.2, centre (-2.1, -16.5, 12.8)), the chimney (x -8).
YARD = dict(porch=(0.0, -10.3, 0.9), door=(0.0, -12.0, 0.9), roof_hole=(-2.1, -16.5, 12.8), perch=(1.9, -16.4, 13.0),
            dormer_sill=(7.0, -13.4, 10.6), dormer_inside=(7.0, -16.0, 10.6), lawn_pit=(-21.0, 0.0, -1.0),
            lawn=(-24.0, -3.0, -18.0, 3.0), snowbank=(16.5, 3.0, 0.0), moon_land=(0.0, -1.0, 0.0), fence_x=-13.5)
_PITCH = math.radians(40.0)


def _slope_pieces(x0, x1, s0, s1, holes):
    """Split the rectangle (x0..x1) x (s0..s1) into rectangles around the holes [(hx0, hx1, hs0, hs1)]."""
    xs = sorted({x0, x1} | {h[0] for h in holes} | {h[1] for h in holes})
    out = []
    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-6 or b <= x0 or a >= x1:
            continue
        cuts = sorted((h[2], h[3]) for h in holes if h[0] < b - 1e-6 and h[1] > a + 1e-6)
        s = s0
        for c0, c1 in cuts:
            if c0 > s:
                out.append((a, b, s, c0))
            s = max(s, c1)
        if s < s1:
            out.append((a, b, s, s1))
    return out


def _leo_house(rng, spring=False, hole=False, fogg=False):
    """fogg = Mr. Fogg's house (fogg_house): a plain brown door, no wreath, every window dark, the porch
    and attic lights off, and warm lamp light pouring UP out of the roof hole (lighting the Old Year's face)."""
    X0, X1, YF, YB, WH = -11.0, 11.0, -12.0, -32.0, 9.0
    ca, sa = math.cos(_PITCH), math.sin(_PITCH)
    half = (YF - YB) / 2
    rise = half * math.tan(_PITCH)
    wall = mat("leo_wall", "#efdfb4", 0.75)
    trim = mat("leo_trim", "#fbfaf6", 0.5)
    roofm = _noise_mat("leo_roof", "#6b3b2e", "#5a3127", scale=60.0, rough=0.9, bump=0.3)
    snow = (_noise_mat("leo_roofsnow", "#e2e9f6", "#f8fbff", scale=8.0, rough=0.6, bump=0.35, detail=4)
            if not spring else None)
    reddoor = mat("fogg_door", "#5a3b28", 0.6) if fogg else mat("leo_door", "#c0262d", 0.45)
    glow = emit_mat("leo_glow", "#ffcf8a", 1.6) if not spring else mat("leo_glass", "#9cc8e8", 0.15, emit=0.1)
    if fogg:
        glow = mat("fogg_glass", "#1b2233", 0.2)                                # every window dark
    brick = _brick_mat("leo_brick")
    dark = mat("leo_attic", "#2a1d18", 0.9)
    H = Batch("leo_house")
    H.box(((X0 + X1) / 2, (YF + YB) / 2, WH / 2), (X1 - X0, YF - YB, WH), wall)
    H.box(((X0 + X1) / 2, (YF + YB) / 2, WH + 0.02), (X1 - X0 - 0.4, YF - YB - 0.4, 0.06), dark)   # attic floor
    body = H.build()                 # walls / porch / garage: cut away when the camera is behind the front wall
    H = Batch("leo_gables")
    for x in (X0 - 0.01, X1 + 0.01):                                            # end gables
        H.mesh([(x, YF, WH), (x, YB, WH), (x, YF - half, WH + rise)], [(0, 1, 2)], wall)
    roof_objs = H.build()
    # ---- roof: back slope whole, front slope split around the dormer + the hole
    ux = (1.0, 0.0, 0.0)
    df, nf = (0.0, -ca, sa), (0.0, sa, ca)                                      # front slope: up-slope, outward normal
    db, nb = (0.0, ca, sa), (0.0, -sa, ca)
    t, ts = 0.6, 0.5
    s_top = half / ca + 0.35

    def piece(Bt, side, x0, x1, s0, s1, material, off, thick):
        d, n = (df, nf) if side > 0 else (db, nb)
        y0 = YF if side > 0 else YB
        sm = (s0 + s1) / 2
        c = ((x0 + x1) / 2, y0 + d[1] * sm + n[1] * off, WH + d[2] * sm + n[2] * off)
        Bt.obox(c, ux, d, n, (x1 - x0, s1 - s0, thick), material)

    R = Batch("leo_roof")
    holes = [(4.4, 9.6, 1.0, 9.9)]                                              # dormer opening
    hole_r = (-4.0, -0.2, 4.2, 7.6)
    if hole:
        holes.append(hole_r)
    for (a, b, s0, s1) in _slope_pieces(X0 - 0.9, X1 + 0.9, -1.3, s_top, holes):
        piece(R, 1, a, b, s0, s1, roofm, t / 2, t)
        if snow is not None:
            piece(R, 1, a + (0.2 if a < X0 else 0), b - (0.2 if b > X1 else 0), max(s0, -1.0), s1, snow, t + ts / 2 - 0.05, ts)
    piece(R, -1, X0 - 0.9, X1 + 0.9, -1.3, s_top, roofm, t / 2, t)
    if snow is not None:
        piece(R, -1, X0 - 0.7, X1 + 0.7, -1.0, s_top, snow, t + ts / 2 - 0.05, ts)
    R.box((0.0, YF + 1.3 * ca + 0.1, WH - 1.3 * sa - 0.1), (X1 - X0 + 1.8, 0.3, 0.45), trim)       # fascia
    if hole:                                                                    # broken shingles + snow chunks
        hx0, hx1, hs0, hs1 = hole_r
        for i in range(16):
            u = rng.uniform(0, 1)
            if i % 4 == 0:
                x, s = hx0 + u * (hx1 - hx0), hs0 - 0.25
            elif i % 4 == 1:
                x, s = hx0 + u * (hx1 - hx0), hs1 + 0.25
            elif i % 4 == 2:
                x, s = hx0 - 0.25, hs0 + u * (hs1 - hs0)
            else:
                x, s = hx1 + 0.25, hs0 + u * (hs1 - hs0)
            tilt = rng.uniform(-0.5, 0.5)
            n2 = (math.sin(tilt) * 0.6, nf[1], nf[2])
            ln = math.sqrt(sum(v * v for v in n2))
            n2 = tuple(v / ln for v in n2)
            c = (x, YF + df[1] * s + nf[1] * 0.75, WH + df[2] * s + nf[2] * 0.75)
            R.obox(c, ux, df, n2, (rng.uniform(0.6, 1.2), rng.uniform(0.5, 1.0), 0.3),
                   roofm if i % 3 else (snow or roofm))
        # rafters seen through the hole
        for x in (hx0 + 1.2, hx1 - 1.2):
            sm = (hs0 + hs1) / 2
            R.obox((x, YF + df[1] * sm - nf[1] * 0.25, WH + df[2] * sm - nf[2] * 0.25), ux, df, nf,
                   (0.35, hs1 - hs0 + 1.0, 0.45), mat("leo_rafter", "#7a5236", 0.8))
    # ---- the perch: a flat snowy ledge beside the hole (screen-left of it), top z 13.0
    px, py, pz = YARD["perch"]
    R.box((px, py, pz - 1.0), (3.0, 2.6, 2.0), snow or roofm)
    roof_objs += R.build()
    # ---- dormer (hollow: Leo, Dad and Mom climb out of its window)
    D = Batch("leo_dormer")
    dx0, dx1, dyf, dyb = 4.4, 9.6, -13.0, -19.6
    zf, ze, zp = WH, 15.3, 17.0
    xm = (dx0 + dx1) / 2
    for x in (dx0 + 0.15, dx1 - 0.15):                                         # side walls
        D.box((x, (dyf + dyb) / 2, (zf + ze) / 2), (0.3, dyf - dyb, ze - zf), wall)
    D.box((xm, dyb + 0.15, (zf + zp) / 2), (dx1 - dx0, 0.3, zp - zf), dark)    # back wall
    D.box((xm, (dyf + dyb) / 2, 10.3), (dx1 - dx0 - 0.4, dyf - dyb - 0.4, 0.2), mat("leo_attic_floor", "#6e4a33", 0.8))
    wx0, wx1, wz0, wz1 = 5.4, 8.6, 10.6, 14.4                                   # the window opening (3.2 x 3.8)
    D.box((xm, dyf, (zf + wz0) / 2), (dx1 - dx0, 0.3, wz0 - zf), wall)         # below the sill
    D.box((xm, dyf, (wz1 + ze) / 2), (dx1 - dx0, 0.3, ze - wz1), wall)         # above the window
    for (a, b) in ((dx0, wx0), (wx1, dx1)):
        D.box(((a + b) / 2, dyf, (wz0 + wz1) / 2), (b - a, 0.3, wz1 - wz0), wall)
    D.box((xm, dyf + 0.2, wz0 - 0.1), (wx1 - wx0 + 0.8, 0.7, 0.25), trim)       # sill
    D.box((xm, dyf + 0.2, wz1 + 0.12), (wx1 - wx0 + 0.6, 0.35, 0.25), trim)
    for x in (wx0 - 0.12, wx1 + 0.12):
        D.box((x, dyf + 0.2, (wz0 + wz1) / 2), (0.25, 0.35, wz1 - wz0), trim)
    D.mesh([(dx0, dyf, ze), (dx1, dyf, ze), (xm, dyf, zp)], [(0, 1, 2)], wall)  # front gable
    D.mesh([(dx0, dyb, ze), (dx1, dyb, ze), (xm, dyb, zp)], [(0, 2, 1)], wall)
    for (m, dz, o) in ((roofm, 0.0, 0.5), (snow, 0.3, 0.3)):                   # dormer roof (+ snow)
        if m is None:
            continue
        a0, a1 = dx0 - o, dx1 + o
        drop = o * (zp - ze) / ((dx1 - dx0) / 2)
        D.mesh([(a0, dyf - 0.5, ze - drop + dz), (a0, dyb, ze - drop + dz), (xm, dyb, zp + dz), (xm, dyf - 0.5, zp + dz),
                (a1, dyf - 0.5, ze - drop + dz), (a1, dyb, ze - drop + dz)],
               [(0, 1, 2, 3), (3, 2, 5, 4)], m)
    roof_objs += D.build()
    if not fogg:
        point((xm, -16.5, 12.6), "#ffcf8a", 60.0, 0.6)                          # warm attic light in the window
    if fogg and hole:                       # the room lamp below, pouring up out of the hole onto the giant's face
        hx, hy, hz = YARD["roof_hole"]
        glow_in = point((hx, hy + 0.8, hz - 2.6), "#ffbe73", 80.0, 1.2)
        glow_in["night_keep"] = True
        L = bpy.data.lights.new("hole_beam", "SPOT")
        L.energy, L.color, L.spot_size, L.spot_blend, L.shadow_soft_size = 2.6e5, hexcol("#ffc07a")[:3], \
            math.radians(34), 0.6, 1.5
        beam = _link(bpy.data.objects.new("hole_beam", L))
        beam.location = (hx, hy + 0.5, hz - 0.5)
        from mathutils import Vector as _V
        beam.rotation_euler = (_V((-26.0, -42.0, 99.0)) - _V(beam.location)).to_track_quat("-Z", "Y").to_euler()
        beam["night_keep"] = True
    # ---- chimney
    C = Batch("leo_chimney")
    C.box((-8.0, -20.0, 14.5), (2.2, 2.2, 11.0), brick)
    if snow is not None:
        C.box((-8.0, -20.0, 20.15), (2.6, 2.6, 0.35), snow)
    roof_objs += C.build()
    # a camera inside the roof (below both slopes, above the walls) hides the whole roof
    cutaway(roof_objs, (0.0, YF + nf[1], WH + nf[2]), nf, margin=0.0,
            also=[((0.0, YB + nb[1], WH + nb[2]), nb), ((0.0, 0.0, WH - 0.5), (0.0, 0.0, -1.0)),
                  ((X0 - 1.8, 0.0, 0.0), (-1.0, 0.0, 0.0)), ((X1 + 1.8, 0.0, 0.0), (1.0, 0.0, 0.0))])
    # ---- front: porch, red door + wreath, windows
    F = Batch("leo_front")
    F.box((0.0, -10.3, 0.45), (9.0, 3.4, 0.9), mat("leo_porch", "#9a6b4a", 0.7))
    F.box((0.0, -8.2, 0.22), (5.0, 1.0, 0.45), mat("leo_step", "#b8b2aa", 0.8))
    for x in (-4.2, 4.2):
        F.box((x, -8.9, 4.2), (0.5, 0.5, 6.6), trim)
    F.box((0.0, -10.2, 7.7), (9.8, 4.2, 0.4), trim)
    if snow is not None:
        F.box((0.0, -10.2, 8.1), (9.6, 4.0, 0.4), snow)
    F.box((0.0, YF + 0.15, 4.2), (3.8, 0.3, 6.8), trim)
    F.box((0.0, YF + 0.32, 4.0), (3.0, 0.2, 6.2), reddoor)
    F.box((1.0, YF + 0.5, 3.8), (0.3, 0.2, 0.3), mat("leo_knob", "#e6b422", 0.3))
    if not spring and not fogg:                                                 # wreath
        green, bow = mat("wreath", "#1f7a3a", 0.8), mat("wreath_bow", "#d62828", 0.5)
        for i in range(12):
            a = 2 * math.pi * i / 12
            F.box((0.95 * math.cos(a), YF + 0.55, 5.4 + 0.95 * math.sin(a)), (0.6, 0.3, 0.6), green, yaw=0)
        F.box((0.0, YF + 0.75, 4.5), (0.7, 0.2, 0.45), bow)
    for x in (-7.0, 7.0):
        F.box((x, YF + 0.15, 5.0), (5.2, 0.3, 4.6), trim)
        F.box((x, YF + 0.3, 5.0), (4.4, 0.2, 3.8), glow)
        F.box((x, YF + 0.42, 5.0), (0.25, 0.15, 3.8), trim)
        F.box((x, YF + 0.5, 2.6), (5.6, 0.8, 0.3), trim)
        if snow is not None:
            F.box((x, YF + 0.55, 2.85), (5.4, 0.7, 0.25), snow)
    if spring:                                                                  # flower beds
        F.box((-7.0, -10.5, 0.25), (8.0, 2.4, 0.5), mat("leo_mulch", "#6a3626", 0.95))
        F.box((7.0, -10.5, 0.25), (8.0, 2.4, 0.5), mat("leo_mulch", "#6a3626", 0.95))
        fl = [mat("flower%d" % i, c, 0.6) for i, c in enumerate(("#f472b6", "#facc15", "#f87171", "#a78bfa"))]
        for i in range(18):
            x = (-10.5 if i < 9 else 3.5) + (i % 9) * 0.9
            F.box((x, -10.5 + rng.uniform(-0.7, 0.7), 0.75), (0.5, 0.5, 0.5), fl[i % 4])
    front = F.build()
    if not fogg:
        point((0.0, -9.6, 7.0), "#ffd9a0", 120.0, 0.4)                           # porch light
    # ---- garage wing (screen-left, +x)
    G = Batch("leo_garage")
    G.box((17.75, -22.0, 4.25), (12.5, 16.0, 8.5), wall)
    G.gable(11.5, 24.0, -14.0, -30.0, 8.5, 4.0, roofm, over=0.6)
    if snow is not None:
        G.gable(11.7, 23.8, -14.0, -30.0, 8.8, 4.0, snow, over=0.4)
    G.mesh([(24.01, -14.0, 8.5), (24.01, -30.0, 8.5), (24.01, -22.0, 12.5)], [(0, 1, 2)], wall)
    G.box((17.75, -13.85, 3.6), (9.6, 0.3, 7.2), trim)
    for k in range(3):
        G.box((17.75, -13.7, 1.2 + k * 2.3), (9.0, 0.25, 2.1), mat("leo_gdoor", "#f1f0ec", 0.45))
    cutaway(body + front + G.build(), (0.0, YF, 0.0), (0.0, 1.0, 0.0))


def _yards_set(rng, season="snow", hole=False, fogg=False):
    """Leo's front yard + Mr. Grump's yard next door (screen-right, -x, behind a low picket fence) in snow (or
    spring). The origin is the middle of Leo's front yard, ~8 studs in front of the porch (the moon lands there).
    Mr. Grump's lawn: a 1-stud-deep square pit (6 x 6, x -24 .. -18, y -3 .. 3) in the snow: the lawn_patch prop
    sits in it flush (its base at z -1); when it tears loose the dirt-lined hole stays. Spring: all grass."""
    spring = season == "spring"
    ground = grass_mat("lawn") if spring else snow_mat("yard_snow")
    LX0, LY0, LX1, LY1 = YARD["lawn"]
    if spring:
        plane("yard_ground", -900, -900, 900, 900, 0.0, ground)
    else:
        plane("yard_g1", -900, -900, LX0, 900, 0.0, ground)
        plane("yard_g2", LX1, -900, 900, 900, 0.0, ground)
        plane("yard_g3", LX0, -900, LX1, LY0, 0.0, ground)
        plane("yard_g4", LX0, LY1, LX1, 900, 0.0, ground)
        dirt = _noise_mat("pit_dirt", "#5b3a24", "#6e4a2e", scale=20.0, rough=0.95, bump=0.4)
        Pt = Batch("lawn_pit")
        Pt.box(((LX0 + LX1) / 2, (LY0 + LY1) / 2, -1.05), (LX1 - LX0, LY1 - LY0, 0.1), dirt)
        for (cx, cy, sx, sy) in ((LX0 + 0.05, 0, 0.1, LY1 - LY0), (LX1 - 0.05, 0, 0.1, LY1 - LY0),
                                 ((LX0 + LX1) / 2, LY0 + 0.05, LX1 - LX0, 0.1), ((LX0 + LX1) / 2, LY1 - 0.05, LX1 - LX0, 0.1)):
            Pt.box((cx, cy, -0.5), (sx, sy, 1.0), dirt)
        Pt.build()
    concrete = concrete_mat("concrete", "#bdb6c0" if spring else "#d3d8e2")
    asphalt = asphalt_mat("asphalt")
    sidewalk = concrete_mat("sidewalk", "#d0cdd4" if spring else "#e2e6ee")
    yellow, white = mat("yline", "#f2c230", 0.6), mat("white", "#f4f4f2", 0.55)
    Bm = Batch("ground")
    Bm.box((18.0, 3.75, 0.04), (10.0, 35.5, 0.08), concrete)                   # Leo's driveway (screen-left)
    Bm.box((0.0, 6.5, 0.04), (3.2, 30.0, 0.08), concrete)                     # path porch -> sidewalk
    Bm.box((0.0, 24.0, 0.06), (900.0, 5.0, 0.12), sidewalk)
    Bm.box((0.0, 37.0, 0.03), (900.0, 21.0, 0.06), asphalt)
    Bm.box((0.0, 36.75, 0.07), (900.0, 0.25, 0.02), yellow)
    Bm.box((0.0, 37.25, 0.07), (900.0, 0.25, 0.02), yellow)
    Bm.box((0.0, 26.75, 0.07), (900.0, 0.3, 0.02), white)
    Bm.box((0.0, 47.25, 0.07), (900.0, 0.3, 0.02), white)
    Bm.box((0.0, 50.0, 0.06), (900.0, 5.0, 0.12), sidewalk)
    if not spring:
        _snow_edges(Bm, ground, gaps=((-2.0, 2.0), (12.5, 23.5)))
        for x in (12.6, 23.4):                                                  # shovelled ridges
            Bm.box((x, 3.0, 0.3), (1.2, 33.0, 0.6), ground)
        for x in (-2.1, 2.1):
            Bm.box((x, 6.5, 0.25), (1.0, 29.0, 0.5), ground)
    Bm.build()
    _leo_house(rng, spring=spring, hole=hole, fogg=fogg)
    # ---- Mr. Grump's low picket fence (x -13.5, y -12 .. 21.5, then along his front)
    Fn = Batch("grump_fence")
    wood = mat("fence", "#f1ece2" if spring else "#e9e2d4", 0.7)
    fx = YARD["fence_x"]
    y = -11.6
    while y < 21.0:
        Fn.box((fx, y, 1.1), (0.3, 0.45, 2.2), wood)
        y += 0.9
    Fn.box((fx, 4.8, 0.7), (0.2, 32.8, 0.25), wood)
    Fn.box((fx, 4.8, 1.6), (0.2, 32.8, 0.25), wood)
    if not spring:
        Fn.box((fx, 4.8, 2.25), (0.45, 32.8, 0.12), snow_mat("fence_snow"))
    occluder(Fn.build())                      # a camera standing in the fence line hides it
    Fn = Batch("grump_fence_front")
    x = fx - 0.9
    while x > -52.0:
        if not (-26.5 < x < -23.0):                                             # a gate gap
            Fn.box((x, 21.2, 1.1), (0.45, 0.3, 2.2), wood)
        x -= 0.9
    Fn.box(((fx - 52.0) / 2, 21.2, 0.7), (52.0 + fx, 0.2, 0.25), wood)
    Fn.box(((fx - 52.0) / 2, 21.2, 1.6), (52.0 + fx, 0.2, 0.25), wood)
    occluder(Fn.build())
    # ---- Mr. Grump's house (screen-right) and the house beyond Leo's garage (screen-left)
    cap = None if spring else snow_mat("nb_snow")
    trim = mat("nb_trim", "#f6f4ef", 0.55)
    dim = emit_mat("grump_glow", "#c9a46a", 0.6) if not spring else mat("nb_glass", "#9cc8e8", 0.15, emit=0.1)
    Hs = Batch("grump_house")
    town_house(Hs, -35.0, -24.0, 22.0, 20.0, 9.0, mat("grump_wall", "#8d7b68", 0.8), mat("grump_roof", "#3f3a3a", 0.85),
               trim, dim, cap, face=1, chimney=True, door=mat("grump_door", "#4a3426", 0.6))
    occluder(Hs.build())
    Hs = Batch("blue_house")
    town_house(Hs, 40.0, -26.0, 22.0, 18.0, 9.0, mat("nb_wall", "#8fb3d9", 0.75), mat("nb_roof", "#3f4652", 0.85),
               trim, emit_mat("nb_glow", "#ffd08a", 1.4) if not spring else dim, cap, face=1)
    occluder(Hs.build())
    P = _models()
    if spring:
        BUSH, BUSH2 = "1353190583", "5003870763"
        for (bx, by) in ((-9.0, -13.2), (9.0, -13.2), (-30.0, -13.0), (-40.0, -13.0)):
            P.place(BUSH if bx > 0 else BUSH2, (bx, by, 0.1), yaw=bx * 17, scale=0.42)
    else:
        for (bx, by, s) in ((-9.3, -13.3, 1.2), (9.3, -13.3, 1.2), (-30.0, -13.4, 1.0), (-40.0, -13.4, 1.1)):
            Bs = Batch("snow_bush")
            Bs.cone((bx, by, 0), 1.6 * s, 0.6 * s, 1.5 * s, snow_mat("bush_snow"), 9)
            Bs.build()

    def skip(x, y):
        return -50 < x < 50 and -40 < y < 30

    _snowy_suburb(rng, P, "15077974482", near=((-80.0, -24.0), (78.0, -24.0), (-125.0, -26.0), (124.0, -26.0)),
                  spring=spring, skip=skip)
    if not spring:                                                              # a few snowy pines framing the yards
        for (x, y, s) in ((-52.0, -6.0, 0.55), (52.0, -8.0, 0.6), (-18.0, -42.0, 0.7), (26.0, -44.0, 0.65)):
            P.place("2620742046", (x, y, 0.0), yaw=rng.uniform(0, 360), scale=s)
    else:
        T = Batch("spring_trees")
        leafm, leafm2, trunk = mat("lt_leaf", "#4caf3f", 0.8), mat("lt_leaf2", "#6cc644", 0.8), mat("lt_trunk", "#6b4630", 0.9)
        for (x, y, s) in ((-52.0, -6.0, 1.3), (52.0, -8.0, 1.4), (-18.0, -42.0, 1.6), (26.0, -44.0, 1.5),
                          (-30.0, 12.0, 1.0)):
            leafy_tree(T, x, y, s, leafm, leafm2, trunk, rot=rng.uniform(0, 1))
        T.build()


SCHOOL_SETS = ("school_hall", "cafeteria", "bedroom", "bedroom_classic", "park", "school_front")


def build(name, scene, look=None):
    rng = random.Random(7)
    lk = look or look_for(name)
    night = lk["name"] == "night" or bool(lk.get("night"))
    sky(scene, "night" if night else "day", lk)
    s = lk["sun"]
    if s["energy"] > 0:
        sun(s["energy"], s["elev"], s["az"], s["color"], s["angle"], s.get("shadow", True))
    base = name[:-6] if name.endswith("_night") and name != "baseplate_night" else name
    lights_before = {o.name for o in bpy.data.objects if o.type == "LIGHT"}
    if base == "driveway":
        _driveway_set(rng)
    elif base in SCHOOL_SETS:
        import sets_school
        sets_school.build(base, rng, lk)
    elif os.path.exists(os.path.join(HERE, "setlib", base + ".py")):
        # saved sets: render/setlib/<name>.py with build(rng, lk) (+ <name>.json metadata for core/setinfo.py)
        import importlib.util
        spec = importlib.util.spec_from_file_location("setlib_" + base, os.path.join(HERE, "setlib", base + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.build(rng, lk)
    else:
        _baseplate_set(rng, night)
    if lk.get("lamps") is not None:             # night interiors (room_night...): the set's own lamps turned down
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.name not in lights_before and not o.get("night_keep") \
                    and o.data.type != "SUN":
                o.data.energy *= float(lk["lamps"])
    return dict(night=night, look=lk)


def finish(lk):
    """Call after the set and the scene props exist (before actors): haze on everything built so far."""
    apply_haze(lk)


# ------------------------------------------------------------------ cutaways (indoor sets)
# A wall group is hidden on every frame the camera is behind it (outside the room), like a sitcom set, so any
# shot angle works indoors. Register: cutaway(objs, point_on_wall, inward_normal).
CUTAWAYS = []


def cutaway(objs, p, n, margin=0.25, also=()):
    """also: more (p, n) planes; the group hides only when the camera is behind ALL of them (e.g. inside a roof)."""
    CUTAWAYS.append(dict(objs=[o for o in objs if o is not None], p=p, n=n, m=margin, also=list(also)))


def _all_children(ob):
    out = [ob]
    for c in ob.children:
        out += _all_children(c)
    return out


OCCLUDERS = []


def occluder(objs, pad=0.15):
    """Free-standing props (tables, benches, lamps, bins): hidden on frames where they stand between the camera
    and the shot's subject (segment camera -> target crosses their box), so a prop never blocks the hero."""
    objs = [o for o in objs if o is not None]
    bpy.context.view_layer.update()
    lo, hi = [1e9] * 3, [-1e9] * 3
    for o in objs:
        for oo in _all_children(o):
            if oo.type != "MESH":
                continue
            for c in oo.bound_box:
                w = oo.matrix_world @ Vector(c)
                for i in range(3):
                    lo[i], hi[i] = min(lo[i], w[i] - pad), max(hi[i], w[i] + pad)
    if lo[0] < hi[0]:
        OCCLUDERS.append(dict(objs=objs, lo=lo, hi=hi))


def _seg_hits_box(a, b, lo, hi):
    t0, t1 = 0.0, 1.0
    for i in range(3):
        d = b[i] - a[i]
        if abs(d) < 1e-9:
            if a[i] < lo[i] or a[i] > hi[i]:
                return False
            continue
        u0, u1 = (lo[i] - a[i]) / d, (hi[i] - a[i]) / d
        if u0 > u1:
            u0, u1 = u1, u0
        t0, t1 = max(t0, u0), min(t1, u1)
        if t0 > t1:
            return False
    return True


MOVERS = []      # animated props (turkeys, vehicles): dict(objs, keys [(t, x, y, z)], half=(hx, hy, hz))


def _trot(legs, path, fps, scale):
    """Swing creature legs (parts with a "stride" of +-1: the pairs on opposite sides of the cycle) along a path of
    (t, x, y, ...) keys: a step every ~1.6 studs of ground at scale 1, forward/back 0.22 and lifted 0.15 on the swing
    (part space, so it scales with the creature). Speed under ~0.5 studs/s = standing: the legs settle back."""
    keys = sorted(path, key=lambda q: q[0])
    t_end = keys[-1][0]
    dist, prev, j = 0.0, None, 0
    for i in range(int(t_end * fps) + 2):
        t = i / fps
        while j < len(keys) - 2 and keys[j + 1][0] <= t:
            j += 1
        a, b = keys[j], keys[min(j + 1, len(keys) - 1)]
        u = 0.0 if b[0] <= a[0] else max(0.0, min(1.0, (t - a[0]) / (b[0] - a[0])))
        x, y = a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
        step = math.hypot(x - prev[0], y - prev[1]) if prev else 0.0
        prev = (x, y)
        dist += step
        speed = step * fps
        amount = max(0.0, min(1.0, (speed - 0.5) / 1.5))
        phase = dist / max(0.1, scale) * (2 * math.pi / 1.6)
        for o, base in legs:
            ph = phase + (math.pi if o["stride"] < 0 else 0.0)
            o.location = (base.x, base.y + 0.22 * math.sin(ph) * amount, base.z + 0.15 * max(0.0, math.cos(ph)) * amount)
            o.keyframe_insert("location", frame=i + 1)


def _mover_pos(keys, t):
    if t <= keys[0][0]:
        return keys[0][1:4]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * u for i in (1, 2, 3))
    return keys[-1][1:4]


def _rig_value(ks, t):
    """A rig channel at t: keys [(t, [a, b, c])], smoothstep-eased between them, held outside."""
    if t <= ks[0][0]:
        return ks[0][1]
    for (ta, va), (tb, vb) in zip(ks, ks[1:]):
        if ta <= t <= tb:
            u = (t - ta) / max(1e-6, tb - ta)
            u = u * u * (3 - 2 * u)
            return [a + (b - a) * u for a, b in zip(va, vb)]
    return ks[-1][1]


def update_movers(t, cam_pos, target):
    if not MOVERS or target is None:
        return
    d = [target[i] - cam_pos[i] for i in range(3)]
    n = max(1e-6, sum(v * v for v in d) ** 0.5)
    end = [target[i] - d[i] / n * 2.4 for i in range(3)]
    for m in MOVERS:
        x, y, z = _mover_pos(m["keys"], t)
        hx, hy, hz = m["half"]
        lo, hi = (x - hx, y - hy, z), (x + hx, y + hy, z + 2 * hz)
        if ((x - target[0]) ** 2 + (y - target[1]) ** 2) ** 0.5 < 3.0:
            m["blocked"] = False                  # it IS the shot's subject: always visible
            continue
        if m.get("solid"):
            m["blocked"] = False
            continue
        near = sum((cam_pos[i] - (x, y, z + hz)[i]) ** 2 for i in range(3)) ** 0.5 < 5.0
        block = near or _seg_hits_box(cam_pos, end, lo, hi)
        if block:
            for o in m["objs"]:
                o.hide_render = True
        m["blocked"] = block


def occluder_blocks(g, cam_pos, target):
    d = [target[i] - cam_pos[i] for i in range(3)]
    n = max(1e-6, sum(v * v for v in d) ** 0.5)
    end = [target[i] - d[i] / n * 1.2 for i in range(3)]
    return _seg_hits_box(cam_pos, end, g["lo"], g["hi"])


def mover_blocks(m, t, cam_pos, target):
    if m.get("solid"):
        return False
    x, y, z = _mover_pos(m["keys"], t)
    if ((x - target[0]) ** 2 + (y - target[1]) ** 2) ** 0.5 < 3.0:
        return False
    hx, hy, hz = m["half"]
    if sum((cam_pos[i] - (x, y, z + hz)[i]) ** 2 for i in range(3)) ** 0.5 < 5.0:
        return True
    d = [target[i] - cam_pos[i] for i in range(3)]
    n = max(1e-6, sum(v * v for v in d) ** 0.5)
    end = [target[i] - d[i] / n * 2.4 for i in range(3)]
    return _seg_hits_box(cam_pos, end, (x - hx, y - hy, z), (x + hx, y + hy, z + 2 * hz))


SHOT_HIDE = {}   # ("occ"|"mov", index, cut) -> True: precomputed per shot by precompute_shot_hides()


def precompute_shot_hides(frames, fps):
    SHOT_HIDE.clear()
    for i, fr in enumerate(frames):
        cam, cut = fr["cam"], fr.get("cut", 0)
        tg = cam.get("target")
        if tg is None:
            continue
        for gi, g in enumerate(OCCLUDERS):
            if ("occ", gi, cut) not in SHOT_HIDE and occluder_blocks(g, cam["pos"], tg):
                SHOT_HIDE[("occ", gi, cut)] = True
        for mi, m in enumerate(MOVERS):
            if m.get("cid") is not None and fr.get("tracked") == "creature:%s" % m["cid"]:
                continue                          # a tracking shot's own creature (plan shot "track"): never hidden
            if ("mov", mi, cut) not in SHOT_HIDE and mover_blocks(m, i / fps, cam["pos"], tg):
                SHOT_HIDE[("mov", mi, cut)] = True


def apply_shot_hides(cut, t):
    for gi, g in enumerate(OCCLUDERS):
        hide = SHOT_HIDE.get(("occ", gi, cut), False)
        for o in g["objs"]:
            for oo in _all_children(o):
                oo.hide_render = hide
    for mi, m in enumerate(MOVERS):
        vis = True
        for tv, v in (m.get("vis") or []):
            if t + 1e-6 >= tv:
                vis = v
        hide = (not vis) or SHOT_HIDE.get(("mov", mi, cut), False)
        for o in m["objs"]:
            o.hide_render = hide
        for objs, keys, on in m.get("parts", ()):   # rig groups (the Clock Man's dial / eyes / Theo in the case)
            for tv, v in keys:
                if t + 1e-6 >= tv:
                    on = v
            if not on:
                for o in objs:
                    o.hide_render = True


def _cutaway_open(g, cam_pos):
    return all(sum((cam_pos[i] - p[i]) * n[i] for i in range(3)) < g["m"] for p, n in [(g["p"], g["n"])] + g.get("also", []))


def precompute_cutaway_hides(frames):
    """plan "stable_background": {(cutaway index, cut)} = that wall is open for the whole shot if the camera needs
    it open on any frame of it (no wall popping in and out mid-shot; RollyPanda's fork)."""
    hides = set()
    for fr in frames:
        for gi, g in enumerate(CUTAWAYS):
            if _cutaway_open(g, fr["cam"]["pos"]):
                hides.add((gi, fr.get("cut", 0)))
    return hides


def apply_cutaway_hides(cut, hides):
    for gi, g in enumerate(CUTAWAYS):
        hide = (gi, cut) in hides
        for o in g["objs"]:
            for oo in _all_children(o):
                oo.hide_render = hide


def update_cutaways(cam_pos, target=None):
    if target is not None and OCCLUDERS and not SHOT_HIDE and False:
        d = [target[i] - cam_pos[i] for i in range(3)]
        n = max(1e-6, sum(v * v for v in d) ** 0.5)
        end = [target[i] - d[i] / n * 1.2 for i in range(3)]       # stop short of the subject itself
        for g in OCCLUDERS:
            hide = _seg_hits_box(cam_pos, end, g["lo"], g["hi"])
            for o in g["objs"]:
                for oo in _all_children(o):
                    oo.hide_render = hide
    for g in CUTAWAYS:
        hide = _cutaway_open(g, cam_pos)
        for o in g["objs"]:
            for oo in _all_children(o):
                oo.hide_render = hide


def _heart_mesh(name, size, material, depth=0.35):
    """An extruded heart in the x-z plane, facing +y, about `size` studs tall, centred (philmmmm-maker's fork)."""
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        hx = 16 * math.sin(t) ** 3
        hz = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((hx / 34.0 * size, (hz + 2.5) / 30.0 * size))
    n = len(pts)
    verts = [(px, -depth / 2, pz) for px, pz in pts] + [(px, depth / 2, pz) for px, pz in pts]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(material)
    _link(ob)
    return ob


def _sign(p, fps):
    """Floating sign (plan "signs"): bold text on a dark rounded panel, facing the +y camera side, pops in.
    "yaw" (deg) turns it to face a camera at that world az instead (same convention as an actor's yaw).
    "hearts": 2, "empty": 1 = a heart meter instead of text; "shake": [t0, t1] = it trembles (philmmmm-maker's fork)."""
    import sets_school
    x, y, z = p["pos"]
    sz = p.get("size", 1.0)
    root = bpy.data.objects.new("sign", None)
    bpy.context.scene.collection.objects.link(root)
    txt = str(p.get("text") or "")
    nh, ne = p.get("hearts"), p.get("empty", 0) or 0
    if nh is not None:                              # the fonts have no heart glyph: hearts are meshes
        w = max(2.0, (nh + ne) * 1.55 * sz + 0.9)
    else:
        w = max(2.0, 0.85 * len(txt) * sz + 1.0)
    pan = box("sign_panel", (0, 0, 0), (w, 0.25, 1.7 * sz), emit_mat("sign_panel", "#111827", 1.0), bevel=0.35)
    pan.parent = root
    rim = box("sign_rim", (0, -0.03, 0), (w + 0.3, 0.2, 1.7 * sz + 0.3), emit_mat("sign_rim", p.get("color", "#facc15"), 1.5),
              bevel=0.4)
    rim.parent = root
    if nh is not None:
        n = nh + ne
        for i in range(n):
            col, em = ("#ef2b3c", 2.2) if i < nh else ("#4b5563", 0.6)
            h = _heart_mesh("sign_heart", 1.25 * sz, emit_mat("heart_%s" % col, col, em))
            h.location = (((n - 1) / 2.0 - i) * 1.55 * sz, 0.22, 0.0)   # full first, in reading order
            h.parent = root
    else:
        t = sets_school.center_caps(sets_school.text(txt, (0, 0.2, 0), 1.15 * sz, "#ffffff", emit=2.5))
        t.parent = root
    root.location = (x, y, z)
    root.rotation_euler[2] = math.radians(p.get("yaw", 0.0))
    for (tt, px, py, pz) in p.get("ride") or ():      # "follow": rides over a moving person, one key per frame
        root.location = (px, py, pz)
        root.keyframe_insert("location", frame=int(round(tt * fps)) + 1)
    if p.get("shake") and not p.get("ride"):        # "shake": [t0, t1]: it trembles (a sign riding a person can't)
        a, b2 = p["shake"]
        f0, f1 = int(round(a * fps)) + 1, int(round(b2 * fps)) + 1
        root.keyframe_insert("location", frame=f0)
        for k, fr in enumerate(range(f0 + 1, f1, 2)):
            amp = 0.22 * sz * (1.0 if k % 2 else -1.0)
            root.location = (x + amp, y, z + 0.5 * abs(amp) * (1 if k % 3 else -1))
            root.keyframe_insert("location", frame=fr)
        root.location = (x, y, z)
        root.keyframe_insert("location", frame=f1)
    if p.get("static_panel"):                       # stable_background: no pop-in, it just appears
        return root
    s0 = p.get("show", 0.0)
    for (tt, sc) in ((max(0.0, s0 - 0.01), 0.001), (s0, 0.2), (s0 + 0.12, 1.2), (s0 + 0.22, 1.0)):
        root.scale = (sc, sc, sc)
        root.keyframe_insert("scale", frame=int(round(tt * fps)) + 1)
    return root


def prop(p, fps=24):
    if p.get("kind") == "sign":
        r = _sign(p, fps)
        obs = _all_children(r)
        for o in obs:
            o.hide_render = not p["vis"][0][1]
            o.keyframe_insert("hide_render", frame=0)
            for t, v in p["vis"]:
                o.hide_render = not v
                o.keyframe_insert("hide_render", frame=int(round(t * fps)) + 1)
        return r
    if p.get("kind") == "trail":                     # skate marks (verb skate; samjennings975-oss's fork): each bit of the line shows once it has been skated
        m = mat("trail", "#f6fcff", 0.6)
        pts, prior = p["pts"], p.get("from", 0.0)
        for (t0, x0, y0), (t1, x1, y1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            if L < 1e-3:
                continue
            yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
            nx, ny = -(y1 - y0) / L * p.get("gap", 0.55), (x1 - x0) / L * p.get("gap", 0.55)
            for sd in (-1, 1):
                o = box("trail", ((x0 + x1) / 2 + nx * sd, (y0 + y1) / 2 + ny * sd, 0.012), (L + 0.06, p.get("width", 0.2), 0.012), m,
                        yaw, bevel=0)
                o.visible_shadow = False
                if t1 > 0:
                    o.hide_render = True
                    o.keyframe_insert("hide_render", frame=0)
                    o.hide_render = False
                    o.keyframe_insert("hide_render", frame=int(round(t1 * fps)) + 1)
        return None
    if p.get("kind") in ("model", "bus", "turkey", "lib"):
        x, y, z = p.get("pos", (0, 0, 0))
        if p.get("kind") == "lib":                    # prop library (render/proplib.py, core/propinfo.py)
            import proplib
            r = proplib.build(p["prop"])
            r.location = (x, y, z)
            r.rotation_euler = (0, 0, math.radians(p.get("yaw", 0)))
            sc = p.get("scale", 1.0)
            r.scale = (sc, sc, sc)
        elif p.get("kind") == "bus":
            import sets_school
            r = sets_school.school_bus((x, y, z), p.get("yaw", 0), door=bool(p.get("door")))
        elif p.get("kind") == "turkey":
            import creatures
            if creatures.is_bug(p.get("style", "turkey")):        # cooties bugs (render/creatures.py)
                r = creatures.build(p["style"], (x, y, z), p.get("yaw", 0), p.get("scale", 1.0))
            else:
                import sets_school
                r = sets_school.turkey((x, y, z), p.get("yaw", 0), p.get("scale", 1.0), p.get("style", "turkey"))
        else:
            r = _models().place(p["id"], (x, y, z), yaw=p.get("yaw", 0), scale=p.get("scale", 1.0),
                                shadows=p.get("shadows", True))
        for key in p.get("path", []):         # animated prop: keys (t, x, y, yaw[, z, pitch]), linear between
            t, px, py, pyaw = key[:4]
            pz = key[4] if len(key) > 4 else z
            pitch = key[5] if len(key) > 5 else 0.0
            r.location = (px, py, pz)
            r.rotation_euler = (math.radians(pitch), 0, math.radians(pyaw))
            f = int(round(t * fps)) + 1
            r.keyframe_insert("location", frame=f)
            r.keyframe_insert("rotation_euler", frame=f)
            if len(key) > 6:                  # 7th value: scale (creatures that grow / shrink)
                r.scale = (key[6],) * 3
                r.keyframe_insert("scale", frame=f)
        spinners = [o for o in _all_children(r) if o.name.startswith("fanspin")]
        if spinners and p.get("spin"):        # spinning part (giant_fan): "spin": [[t, revs/s], ...], eased between
            keys = sorted(p["spin"], key=lambda q: q[0])
            t_end = keys[-1][0] + p.get("spin_tail", 20.0)
            ang, prev = 0.0, 0.0

            def _rate(tt):
                if tt <= keys[0][0]:
                    return 0.0 if len(keys) > 1 or keys[0][0] > 0 else keys[0][1]
                for (ta, ra), (tb, rb) in zip(keys, keys[1:]):
                    if tt <= tb:
                        u = (tt - ta) / max(1e-6, tb - ta)
                        return ra + (rb - ra) * (u * u * (3 - 2 * u))
                return keys[-1][1]
            for i in range(int(t_end * fps) + 2):
                tt = i / fps
                ang += 2 * math.pi * _rate(tt) / fps
                for o in spinners:
                    o.rotation_euler = (0, ang, 0)
                    o.keyframe_insert("rotation_euler", frame=i + 1)
        wings = [o for o in _all_children(r) if o.name.startswith("bugwing")]
        if wings and p.get("path"):           # buzzing wings: flap on every frame of the path
            t_end = p["path"][-1][0]
            rate = p.get("flap", 7.0)
            for i in range(int(t_end * fps) + 2):
                for w in wings:
                    sx = w.get("side", 1)
                    w.rotation_euler = (0, math.radians(-sx * (30 + 25 * math.sin(i / fps * 2 * math.pi * rate))),
                                        math.radians(sx * 10))           # V-shaped, beating around 30 deg up
                    w.keyframe_insert("rotation_euler", frame=i + 1)
        fishy = [o for o in _all_children(r) if o.name.startswith(("fishtail", "fishjaw"))]
        if fishy and p.get("path"):           # fish (samjennings975-oss's fork): the tail always wags, the jaw flaps while it talks
            for i in range(int(p["path"][-1][0] * fps) + 2):
                t = i / fps
                talking = any(a <= t < b for a, b in p.get("talk", []))
                for o in fishy:
                    if o.name.startswith("fishtail"):
                        o.rotation_euler = (0, 0, math.radians(24 * math.sin(t * 2 * math.pi * 1.7)))
                    else:
                        o.rotation_euler = (math.radians(-34 * abs(math.sin(t * math.pi * 4.2)) if talking else 0), 0, 0)
                    o.keyframe_insert("rotation_euler", frame=i + 1)
        legs = [(o, o.location.copy()) for o in _all_children(r) if "stride" in o]
        if legs and len(p.get("path") or []) > 1:   # trotting legs (the cat; idea from IpYosh's fork): the stride
            _trot(legs, p["path"], fps, p.get("scale", 1.0))   # follows the ground covered, still when it stops
        rig = p.get("rig") or {}                  # creature rigs (the Clock Man): keyed pivots and switchable groups
        for chan in ("rot", "loc"):               # "rot"/"loc": {pivot name: [[t, [x, y, z]], ...]} (deg / studs),
            for name, ks in (rig.get(chan) or {}).items():                  # eased between keys, baked per frame
                piv = [o for o in _all_children(r) if o.name.split(".")[0] == name]
                ks = sorted(ks, key=lambda q: q[0])
                if not piv or not ks:
                    continue
                for i in range(int(ks[-1][0] * fps) + 2):
                    v = _rig_value(ks, i / fps)
                    for o in piv:
                        if chan == "rot":
                            o.rotation_euler = tuple(math.radians(a) for a in v)
                            o.keyframe_insert("rotation_euler", frame=i + 1)
                        else:
                            o.location = tuple(v)
                            o.keyframe_insert("location", frame=i + 1)
        parts = []                                # groups "cmg_<name>": shown/hidden by the per-frame pass (MOVERS)
        for g in [o for o in _all_children(r) if o.name.startswith("cmg_")]:
            base = g.name.split(".")[0][4:]
            parts.append(([o for o in _all_children(g) if o is not g],
                          sorted(((t, bool(v)) for t, v in (rig.get("show") or {}).get(base, [])), key=lambda q: q[0]),
                          bool(g.get("on", True))))
        if p.get("kind") == "turkey" and p.get("path"):
            import doodles                            # living drawings and the donkey (samjennings975-oss's fork)
            if p.get("joints"):
                import donkey
                donkey.animate(_all_children(r), p["joints"])
            doodles.animate(_all_children(r), fps, p["path"], p.get("talk", []), p["path"][-1][0])
            solid = bool(p.get("solid")) or str(p.get("style", "")).startswith("giant")   # "solid": never auto-hidden
            sc = p.get("scale", 1.0) * (p.get("size_mult", 1.0))
            MOVERS.append(dict(objs=_all_children(r), keys=[(k[0], k[1], k[2], k[4] if len(k) > 4 else z)
                                                             for k in p["path"]], half=(1.6 * sc, 1.6 * sc, 1.9 * sc),
                               vis=p.get("vis"), solid=solid, parts=parts, cid=p.get("creature_id")))
        if p.get("vis") and p.get("kind") != "turkey":   # timed visibility keys (turkeys: per-frame, see MOVERS)
            obs = _all_children(r)
            for o in obs:
                o.hide_render = not p["vis"][0][1]
                o.keyframe_insert("hide_render", frame=0)
                for t, v in p["vis"]:
                    o.hide_render = not v
                    o.keyframe_insert("hide_render", frame=int(round(t * fps)) + 1)
                pass                           # constant interpolation is set by blender_render's final pass
        if p.get("kind") == "lib" and (p.get("parts") or p.get("door") or p.get("press")):
            _oven_parts(r, p, fps)             # sets track: oven display / eyes / door / buttons
        return r
    if p.get("kind", "box") == "box":
        sx, sy, sz = p["size"]
        x, y, z = p["pos"]
        return box(p.get("name") or "prop", (x, y, z + sz / 2), (sx, sy, sz), mat("prop", p.get("color", "#a3a2a5")),
                   p.get("yaw", 0), bevel=p.get("bevel", 0.05))


def _oven_parts(r, p, fps):
    """The oven, sets track (2026-12-17): keys from plan_story._oven_keys on a lib prop's named children
    (render/proplib.oven_front). "parts": {name: [[t, on], ...]} shows / hides the children of each "part_<name>"
    empty (combined with the prop's own show / hide); "door": [[t, deg], ...] turns "hinge_door" about local x,
    smoothstep-eased between keys, baked per frame; "press": [t, ...] nudges "press_btn" 0.06 in for ~0.15 s."""
    kids = _all_children(r)

    def named(n):
        return [o for o in kids if o.name.split(".")[0] == n]
    pvis = sorted(p.get("vis") or [[0.0, True]], key=lambda q: q[0])

    def at(keys, t, dflt):
        v = dflt
        for tk, vv in keys:
            if t + 1e-6 >= tk:
                v = vv
        return v
    for name, keys in (p.get("parts") or {}).items():
        keys = sorted(keys, key=lambda q: q[0])
        times = sorted({0.0} | {k[0] for k in keys} | {k[0] for k in pvis})
        for g in named("part_" + name):
            for o in _all_children(g):
                if o is g:
                    continue
                for t in times:
                    o.hide_render = not (at(keys, t, True) and at(pvis, t, pvis[0][1]))
                    o.keyframe_insert("hide_render", frame=0 if t <= 0 else int(round(t * fps)) + 1)
    door = sorted(p.get("door") or [], key=lambda q: q[0])
    if door:
        for o in named("hinge_door"):
            for i in range(int(door[-1][0] * fps) + 2):
                t = i / fps
                v = door[0][1]
                for (ta, va), (tb, vb) in zip(door, door[1:]):
                    if t >= tb:
                        v = vb
                    elif t > ta:
                        u = (t - ta) / max(1e-6, tb - ta)
                        v = va + (vb - va) * u * u * (3 - 2 * u)
                        break
                o.rotation_euler = (math.radians(v), 0, 0)
                o.keyframe_insert("rotation_euler", frame=i + 1)
    for o in named("press_btn"):
        base = tuple(o.location)
        o.keyframe_insert("location", frame=1)
        for t in p.get("press") or []:
            for dt, dy in ((-0.02, 0.0), (0.04, -0.06), (0.16, 0.0)):
                o.location = (base[0], base[1] + dy, base[2])
                o.keyframe_insert("location", frame=max(1, int(round((t + dt) * fps)) + 1))
        o.location = base


# ------------------------------------------------------------------ effects
# Every effect is keyed on every frame it lives (no interpolation surprises), hidden outside its life.


def _key_life(ob, f0, f1):
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=max(0, f0 - 1))
    ob.hide_render = False
    ob.keyframe_insert("hide_render", frame=f0)
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=f1 + 1)


def _star_mesh(name, inner=0.16):
    """Flat 4-point star in XY (points at +-1), facing +Z."""
    v = [(0, 0, 0)]
    for k in range(8):
        a = math.pi / 2 * (k / 2)
        r = 1.0 if k % 2 == 0 else inner
        a = math.pi / 4 * k
        v.append((r * math.cos(a), r * math.sin(a), 0))
    f = [(0, 1 + k, 1 + (k + 1) % 8) for k in range(8)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    return me


def _billboard(ob):
    cam = bpy.context.scene.camera
    if cam is None:
        return
    c = ob.constraints.new("TRACK_TO")
    c.target = cam
    c.track_axis = "TRACK_Z"
    c.up_axis = "UP_Y"


def _ease_out(u):
    return 1 - (1 - u) ** 3


# ------------------------------------------------------------------ ice bursts (pearbearr's fork)
_ICE_MATS = {}


def _ice_mats():
    if not _ICE_MATS:
        cry = emit_mat("ice_crystal", "#e4f7ff", 5.0)
        chunk = mat("ice_chunk", "#bfe8ff", rough=0.08, emit=0.0, spec=0.9)
        b = chunk.node_tree.nodes["Principled BSDF"]
        b.inputs["Alpha"].default_value = 0.78
        b.inputs["Emission Color"].default_value = hexcol("#d8f3ff")
        b.inputs["Emission Strength"].default_value = 0.55
        try:
            chunk.surface_render_method = "BLENDED"
        except Exception:
            pass
        me = bpy.data.meshes.new("ice_cube")
        s = 0.5
        v = [(-s, -s, -s), (s, -s, -s), (s, s, -s), (-s, s, -s), (-s, -s, s), (s, -s, s), (s, s, s), (-s, s, s)]
        me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        me.materials.append(chunk)
        dm = bpy.data.meshes.new("ice_diamond")         # a long octahedron: a frost crystal
        dv = [(0, 0, 1), (0, 0, -1), (0.32, 0, 0), (-0.32, 0, 0), (0, 0.32, 0), (0, -0.32, 0)]
        dm.from_pydata(dv, [], [(0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2), (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5)])
        dm.materials.append(cry)
        _ICE_MATS.update(cube=me, diamond=dm)
    return _ICE_MATS


def _ice_burst(e, f0, fps, rng, kind):
    """frost: crystals flash out of the body and fade (someone freezes solid). shatter: ice chunks burst off the
    body, tumble, land on the floor and melt away (someone thaws). pos = the person's feet; h = body height."""
    M = _ice_mats()
    px, py, pz = e["pos"]
    h = e.get("h", 5.0)
    scale = e.get("scale", 1.0)
    if kind == "frost":
        n = e.get("n", 14)
        dur = max(6, int(round(e.get("dur", 0.55) * fps)))
        for i in range(n):
            ob = _link(bpy.data.objects.new("frost", M["diamond"]))
            ob.visible_shadow = False
            a = 2 * math.pi * i / n + rng.uniform(-0.4, 0.4)
            z = pz + rng.uniform(0.3, h)
            p0 = Vector((px + math.cos(a) * 0.9, py + math.sin(a) * 0.6, z))
            p1 = p0 + Vector((math.cos(a), math.sin(a), rng.uniform(-0.1, 0.5))) * rng.uniform(1.0, 2.2) * scale
            rot = (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), a)
            sz = rng.uniform(0.22, 0.42) * scale
            _key_life(ob, f0, f0 + dur)
            for f in range(f0, f0 + dur + 1):
                u = (f - f0) / dur
                ob.location = p0.lerp(p1, _ease_out(u))
                ob.rotation_euler = (rot[0], rot[1] + u * 1.5, rot[2])
                s = sz * min(1.0, 0.3 + u / 0.15) * (1.0 if u < 0.5 else max(0.0, 1 - (u - 0.5) / 0.5))
                ob.scale = (s, s, s)
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("rotation_euler", frame=f)
                ob.keyframe_insert("scale", frame=f)
        return
    n = e.get("n", 18)
    g = 34.0
    nf = max(8, int(round(e.get("dur", 1.0) * fps)))
    for i in range(n):
        ob = _link(bpy.data.objects.new("shard", M["cube"]))
        ob.visible_shadow = False
        a = 2 * math.pi * i / n + rng.uniform(-0.35, 0.35)
        z0 = pz + rng.uniform(0.4, h)
        p = Vector((px + math.cos(a) * 0.8, py + math.sin(a) * 0.5, z0))
        v = Vector((math.cos(a) * rng.uniform(3.0, 7.5), math.sin(a) * rng.uniform(3.0, 7.5),
                    rng.uniform(1.5, 7.0))) * scale
        spin = Vector((rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-6, 6)))
        sz = rng.uniform(0.22, 0.55) * scale
        dims = (sz * rng.uniform(0.7, 1.3), sz * rng.uniform(0.7, 1.3), sz * rng.uniform(0.7, 1.3))
        _key_life(ob, f0, f0 + nf)
        rest, last_rot = None, (0.0, 0.0, 0.0)
        for j in range(nf + 1):
            t = j / fps
            if rest is None:
                q = p + v * t + Vector((0, 0, -0.5 * g * t * t))
                if q.z < pz + dims[2] * 0.5 and t > 0.05:
                    rest = Vector((q.x, q.y, pz + dims[2] * 0.5))
            if rest is not None:
                q = rest                                           # lying still on the floor
            else:
                last_rot = tuple(spin * t)
            melt = 1.0 if j < nf * 0.6 else max(0.0, 1 - (j - nf * 0.6) / (nf * 0.4))
            ob.location = q
            ob.rotation_euler = last_rot
            ob.scale = (dims[0] * melt, dims[1] * melt, dims[2] * melt)
            ob.keyframe_insert("location", frame=f0 + j)
            ob.keyframe_insert("rotation_euler", frame=f0 + j)
            ob.keyframe_insert("scale", frame=f0 + j)


def _poof_cloud(e, fps, rng, mtl):
    """Effect "poof_cloud": {"pos": [x, y], "z0", "z1", "r", "peak" (s), "grow" / "fade" (frames)}: overlapping
    puffs filling a column of radius r from z0 to z1 (a ring of six round a centre puff on every layer), so it hides
    what's inside from any side. They swell over `grow` frames, are full on the frame before `peak` and on `peak`
    (the switch the cloud hides), then shrink and drift out and up over `fade` frames."""
    x, y = e["pos"][:2]
    z0, z1, r = float(e["z0"]), float(e["z1"]), float(e["r"])
    pf = int(round(e["peak"] * fps)) + 1                       # render frames are 1-based: time i / fps = frame i + 1
    grow, fade = max(1, int(e.get("grow", 4))), max(2, int(e.get("fade", 6)))
    fa, fb = max(1, pf - 1 - grow), pf + fade                  # first and last frame alive
    rr = 0.55 * r                                              # a ring puff's radius (the centre one is bigger)
    n_lay = max(1, int(math.ceil((z1 - z0) / (0.75 * rr))))
    ds = (z1 - z0) / n_lay                                     # layer spacing: puffs are squashed to stay in the band
    for k in range(n_lay):
        zc = z0 + (k + 0.5) * ds
        spots = [(0.0, 0.0, 0.7 * r)] + [(0.5 * r * math.cos(a), 0.5 * r * math.sin(a), rr)
                                         for a in (rng.uniform(0, 1.0) + j * math.pi / 3 for j in range(6))]
        for dx, dy, rad in spots:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
            ob = bpy.context.object
            ob.name = "smoke_poof"
            bpy.ops.object.shade_smooth()
            ob.data.materials.append(mtl)
            ob.visible_shadow = False
            p = Vector((x + dx, y + dy, zc + rng.uniform(-0.08, 0.08) * ds))
            out = Vector((dx, dy, 0.0)).normalized() if (dx or dy) else Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized()
            sz = rad * rng.uniform(0.92, 1.08)
            flat = min(1.0, 0.8 * ds / sz)                     # height / width: never past the band by much
            _key_life(ob, fa, fb)
            for f in range(fa, fb + 1):
                if f < pf - 1:                                 # swelling up to full, evenly (full only at the peak)
                    u, drift = (f - fa + 1) / (pf - fa), 0.0
                    s = sz * (0.2 + 0.65 * u)
                elif f <= pf:                                  # full: the frame before the switch and the switch
                    s, drift = sz, 0.0
                else:                                          # thinning out
                    u = (f - pf) / fade
                    s, drift = sz * max(0.0, 1 - u) ** 1.3, u
                ob.location = p + out * (0.5 * r * drift) + Vector((0, 0, 0.5 * drift))
                ob.scale = (s, s, s * flat)
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("scale", frame=f)


def build_effects(data):
    fps = data["fps"]
    rng = random.Random(3)
    puff = mat("puff", "#eeeae6", rough=1.0, emit=0.35, spec=0.1)
    puff["no_haze"] = True
    spark = emit_mat("sparkle", "#ffffff", 9.0)
    arcs = emit_mat("impact", "#ffffff", 2.2, alpha=0.85)
    star_me = None
    k = fps / 30.0            # effect timings are in 30-fps frames
    build_screen_effects(data)
    for e in data.get("effects", []):
        kind = e["kind"]
        f0 = int(round(e["t"] * fps)) + 1
        if kind == "dust":
            n, size = e.get("n", 7), e.get("size", 0.55)
            spread = e.get("spread", 2.0)
            dur = max(4, int(round(e.get("dur", 0.45) * fps)))
            d0 = e.get("dir")                 # optional (dx, dy): a jet in that direction (sneezes) instead of a ring
            for i in range(n):
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
                ob = bpy.context.object
                bpy.ops.object.shade_smooth()
                ob.data.materials.append(puff)
                ob.visible_shadow = False
                a = 2 * math.pi * i / n + rng.uniform(-0.35, 0.35)
                if d0:
                    cone = e.get("cone", 0.55)
                    a = math.atan2(d0[1], d0[0]) + (2 * cone) * (i / max(1, n - 1) - 0.5) + rng.uniform(-0.12, 0.12)
                dirv = Vector((math.cos(a), math.sin(a), 0))
                p0 = Vector(e["pos"]) + dirv * 0.45 + Vector((0, 0, 0.25))
                reach = rng.uniform(0.35, 1.25) if d0 else rng.uniform(0.75, 1.15)
                p1 = p0 + dirv * spread * reach + Vector((0, 0, rng.uniform(0.35, 0.8) * (0.5 if d0 else 1.0)))
                sz = size * rng.uniform(0.75, 1.2)
                _key_life(ob, f0, f0 + dur)
                for f in range(f0, f0 + dur + 1):
                    u = (f - f0) / dur
                    ob.location = p0.lerp(p1, _ease_out(u))
                    grow = min(1.0, 0.45 + u / 0.25 * 0.55)
                    shrink = 1.0 if u < 0.45 else max(0.0, 1 - (u - 0.45) / 0.55) ** 1.5
                    s = sz * grow * shrink
                    ob.scale = (s, s, s * 0.8)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("scale", frame=f)
        elif kind == "poof_cloud":               # verbs become / unbecome (plan_story._become_clouds): a solid
            _poof_cloud(e, fps, rng, puff)       # column of smoke, fullest on the switch frame and the one before
        elif kind == "sparkle":
            n = e.get("n", 1)
            area = e.get("area", 0.0)
            hold = max(1, int(round(e.get("hold", 3) * k)))
            every = e.get("every", 4.5) * k
            if star_me is None:
                star_me = _star_mesh("star")
                star_me.materials.append(spark)
            for i in range(n):
                fs = f0 + int(round(i * every + (rng.uniform(-1, 1) * k if i else 0)))
                ob = _link(bpy.data.objects.new("sparkle", star_me))
                ob.visible_shadow = False
                _billboard(ob)
                off = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * area if i else Vector()
                ob.location = Vector(e["pos"]) + off
                sz = e.get("size", 0.8) * (rng.uniform(0.6, 1.1) if i else 1.0)
                # pop in at full size, hold, shrink out over 2 frames
                seq = [1.0] * hold + [0.55, 0.22]
                _key_life(ob, fs, fs + len(seq) - 1)
                for j, sc in enumerate(seq):
                    ob.scale = (sz * sc, sz * sc, sz * sc)
                    ob.keyframe_insert("scale", frame=fs + j)
        elif kind == "burst":                    # plan verb orb burst: gold stars fly out of a point (noahchowdhury963-hue's fork)
            n, rad = e.get("n", 46), e.get("radius", 4.0)
            dur = max(6, int(round(e.get("dur", 1.1) * fps)))
            size = e.get("size", 0.42)
            if star_me is None:
                star_me = _star_mesh("star")
                star_me.materials.append(spark)
            gold = emit_mat("burst_gold", "#ffd66b", 10.0)
            pos = Vector(e["pos"])
            flash = _link(bpy.data.objects.new("burst_flash", star_me))       # one big flash on the pop
            flash.visible_shadow = False
            _billboard(flash)
            flash.location = pos
            _key_life(flash, f0, f0 + 3)
            for j, sc in enumerate((2.4, 3.2, 1.6, 0.6)):
                fsz = size * sc * (rad / 4.0) ** 0.5
                flash.scale = (fsz, fsz, fsz)
                flash.keyframe_insert("scale", frame=f0 + j)
            for i in range(n):
                ob = _link(bpy.data.objects.new("burst", star_me))
                ob.visible_shadow = False
                if i % 3:
                    ob.material_slots[0].link = "OBJECT"
                    ob.material_slots[0].material = gold
                _billboard(ob)
                z = rng.uniform(-0.55, 1.0)
                a = rng.uniform(0, 2 * math.pi)
                r_ = math.sqrt(max(0.0, 1 - z * z))
                dirv = Vector((r_ * math.cos(a), r_ * math.sin(a), z))
                dist = rad * rng.uniform(0.45, 1.1)
                d_ = int(dur * rng.uniform(0.7, 1.0))
                fs = f0 + int(rng.uniform(0, 2.5) * k)
                sz = size * rng.uniform(0.5, 1.15)
                tw = rng.uniform(0, 6.28)
                _key_life(ob, fs, fs + d_)
                for f in range(fs, fs + d_ + 1):
                    u = (f - fs) / d_
                    ob.location = pos + dirv * dist * _ease_out(u) + Vector((0, 0, -0.9 * rad * 0.25 * u * u))
                    tws = 0.75 + 0.25 * math.sin(tw + u * 18)
                    sc = sz * tws * (1.0 if u < 0.55 else max(0.0, 1 - (u - 0.55) / 0.45))
                    ob.scale = (sc, sc, sc)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("scale", frame=f)
        elif kind == "hair_burst":         # hair kit (shave): clumps fly off a head, tumble, land and stay
            hm = mat("hair_clump_%s" % e.get("color", "#2a1d16").strip("#"), e.get("color", "#2a1d16"), rough=0.6)
            n = e.get("n", 7)                # (from davidhagan3211-stack's fork)
            last = len(data["frames"])
            fly = max(6, int(round(e.get("dur", 1.5) * fps)))   # long enough to land from head height
            for i in range(n):
                bpy.ops.mesh.primitive_cube_add(size=1.0)
                ob = bpy.context.object
                ob.data.materials.append(hm)
                md = ob.modifiers.new("bevel", "BEVEL")
                md.width, md.segments = 0.06, 2
                sz = e.get("size", 0.32) * rng.uniform(0.7, 1.3)
                ob.scale = (sz * rng.uniform(1.4, 2.2), sz * rng.uniform(0.5, 0.9), sz * 0.45)
                a = 2 * math.pi * (i + rng.uniform(-0.4, 0.4)) / n
                spd = e.get("spread", 2.6) * rng.uniform(0.6, 1.2)
                p0 = Vector(e["pos"]) + Vector((math.cos(a) * 0.4, math.sin(a) * 0.4, rng.uniform(-0.1, 0.25)))
                v = Vector((math.cos(a) * spd, math.sin(a) * spd, rng.uniform(2.5, 4.5)))
                floor = e.get("floor", 0.0) + 0.05
                spin = Vector((rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-6, 6)))
                _key_life(ob, f0, last)
                landed = None
                for j in range(fly + 1):
                    tt = j / fps
                    p = p0 + v * tt + Vector((0, 0, -0.5 * 16.0 * tt * tt))
                    if p.z <= floor or landed is not None:
                        landed = landed or Vector((p.x, p.y, floor))
                        ob.location = landed
                        ob.rotation_euler = (0, 0, spin.z * 0.3)
                    else:
                        ob.location = p
                        ob.rotation_euler = tuple(spin * tt)
                    ob.keyframe_insert("location", frame=f0 + j)
                    ob.keyframe_insert("rotation_euler", frame=f0 + j)
        elif kind == "confetti":           # paper bits fluttering down (beat "confetti"; ypv6wbr4mt-a11y's fork)
            x0, y0, x1, y1 = e.get("area") or (-6, -4, 6, 4)
            n, top = int(e.get("n", 120)), e.get("z", 14.0)
            dur = max(8, int(round(e.get("dur", 3.0) * fps)))
            cols = e.get("colors") or ["#ff4fd8", "#22e5ff", "#b56cff", "#ffd23f", "#7cff6b", "#ffffff"]
            cmats = [emit_mat("confetti_%s" % c, c, 2.5) for c in cols]
            bpy.ops.mesh.primitive_plane_add(size=1)
            src = bpy.context.object
            me = src.data
            bpy.data.objects.remove(src)
            for j in range(n):
                ob = _link(bpy.data.objects.new("confetti", me.copy()))
                ob.data.materials.append(cmats[j % len(cmats)])
                ob.visible_shadow = False
                ob.scale = (0.32, 0.18, 1.0)
                start = f0 + rng.randint(0, max(1, dur // 3))
                life = max(2, int(dur * rng.uniform(0.7, 1.0)))
                px, py = rng.uniform(x0, x1), rng.uniform(y0, y1)
                z0 = top + rng.uniform(-2.0, 3.0)
                sway, ph = rng.uniform(0.4, 1.1), rng.uniform(0, 6.28)
                spin = Vector((rng.uniform(4, 9), rng.uniform(3, 8), rng.uniform(1, 4)))
                _key_life(ob, start, start + life)
                for f in range(start, start + life + 1, 2):
                    u = (f - start) / life
                    tt = (f - start) / fps
                    ob.location = (px + sway * math.sin(ph + tt * 3.1), py + sway * math.cos(ph + tt * 2.3),
                                   z0 - (z0 - 0.05) * u)
                    ob.rotation_euler = (spin.x * tt + ph, spin.y * tt, spin.z * tt)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("rotation_euler", frame=f)
        elif kind == "firework":           # a sky burst (plan beat "fireworks": [[x, y, z, at, colour]])
            _build_firework(e, fps, f0, rng)
        elif kind == "zzz":
            _build_zzz(e, fps, f0, rng)
        elif kind in ("frost", "shatter"):           # ice: freezing solid / bursting free (pearbearr's fork)
            _ice_burst(e, f0, fps, rng, kind)
        elif kind == "impact":
            nlines = e.get("n", 7)
            rad = e.get("radius", 1.6)
            frames = max(1, int(round(e.get("frames", 2) * k)))
            style = e.get("style", "burst")
            pos = Vector(e["pos"])
            for i in range(nlines):
                a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / nlines
                span = math.radians(rng.uniform(18, 30))
                me = bpy.data.meshes.new("impact")
                if style == "ground":
                    # thin curved arc lying on the floor
                    seg = 5
                    vs, fs_ = [], []
                    for j in range(seg + 1):
                        t = a - span / 2 + span * j / seg
                        w = 0.07 * math.sin(math.pi * j / seg) + 0.01
                        for rr in (1 - w / 2, 1 + w / 2):
                            vs.append((math.cos(t) * rr, math.sin(t) * rr, 0.0))
                    for j in range(seg):
                        fs_.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
                    me.from_pydata(vs, [], fs_)
                else:
                    # radial streak in the camera plane (billboarded group)
                    r0, r1, w = 0.75, 1.35, 0.045
                    c, s = math.cos(a), math.sin(a)
                    vs = [(c * r0, s * r0, 0), (c * r1 - s * w, s * r1 + c * w, 0), (c * r1 + s * w, s * r1 - c * w, 0)]
                    me.from_pydata(vs, [], [(0, 1, 2)])
                me.materials.append(arcs)
                ob = _link(bpy.data.objects.new("impact", me))
                ob.visible_shadow = False
                ob.location = pos + Vector((0, 0, 0.06 if style == "ground" else 0))
                if style != "ground":
                    _billboard(ob)
                _key_life(ob, f0, f0 + frames - 1)
                for j in range(frames):
                    sc = rad * (1.0 + 0.45 * j / max(1, frames - 1))
                    ob.scale = (sc, sc, sc)
                    ob.keyframe_insert("scale", frame=f0 + j)
        elif kind == "ripple":
            # 2026-12-17: three glowing rings spread across a clock face (someone pulled into it),
            # staggered, thinning as they grow. pos = the dial centre, a hair in front of it; yaw 0 = facing +y.
            col = emit_mat("ripple_%s" % e.get("color", "#fff0e8").strip("#"), e.get("color", "#fff0e8"), 4.0)
            rad, dur = e.get("radius", 1.6), max(4, int(round(e.get("dur", 0.5) * fps)))
            for i in range(3):
                bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.1, major_segments=40,
                                                 minor_segments=6)
                ob = bpy.context.object
                ob.data.materials.append(col)
                ob.visible_shadow = False
                ob.location = Vector(e["pos"])
                ob.rotation_euler = (math.radians(90), 0, math.radians(e.get("yaw", 0.0)))
                fs = f0 + i * max(1, dur // 4)
                _key_life(ob, fs, fs + dur)
                for f in range(fs, fs + dur + 1):
                    u = _ease_out((f - fs) / dur)
                    r = rad * (0.15 + 0.95 * u)
                    th = max(0.05, 1.0 - u)                 # the ring thins out as it spreads
                    ob.scale = (r, r, r * th)
                    ob.keyframe_insert("scale", frame=f)
        elif kind == "gust":
            # wind gust (2026-12-12): white wind streaks racing across in "dir" plus tumbling leaves.
            # pos = the middle of the gust; it runs `length` studs along dir, `width` across, from z 0.5 to `height`.
            dur = max(6, int(round(e.get("dur", 0.9) * fps)))
            dx, dy = e.get("dir", (-1.0, 0.0))
            dl = math.hypot(dx, dy) or 1.0
            dx, dy = dx / dl, dy / dl
            px_, py_ = -dy, dx
            length, width, height = e.get("length", 22.0), e.get("width", 10.0), e.get("height", 6.0)
            cx, cy, cz = e["pos"]
            ang = math.atan2(dy, dx)
            streak = emit_mat("gust", "#ffffff", 1.4, alpha=0.55)
            streak["no_haze"] = True
            leaf_ms = [mat("leaf_%d" % i, c, rough=0.8, emit=0.1) for i, c in
                       enumerate(("#4fa83d", "#84cc16", "#f59e0b", "#ea580c"))]
            for i in range(e.get("n", 26)):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1)
                ob = bpy.context.object
                bpy.ops.object.shade_smooth()
                ob.data.materials.append(streak)
                ob.visible_shadow = False
                side = rng.uniform(-0.5, 0.5) * width
                z0 = 0.5 + rng.uniform(0, 1) * (height - 0.5)
                st = f0 + int(rng.uniform(0, 0.45) * dur)
                life = max(4, int(dur * rng.uniform(0.45, 0.7)))
                run = length * rng.uniform(0.8, 1.15)
                ln = rng.uniform(1.6, 3.4)
                th = rng.uniform(0.05, 0.09)
                ph = rng.uniform(0, 6.28)
                _key_life(ob, st, st + life)
                for f in range(st, st + life + 1):
                    u = (f - st) / life
                    s = -length / 2 + run * u
                    ob.location = (cx + dx * s + px_ * side, cy + dy * s + py_ * side,
                                   cz - 3.0 + z0 + 0.35 * math.sin(ph + 7.0 * u))
                    grow = min(1.0, u / 0.2) * (1.0 if u < 0.7 else max(0.0, 1 - (u - 0.7) / 0.3))
                    ob.scale = (ln * (0.3 + 0.7 * grow), th * grow + 0.001, th * grow + 0.001)
                    ob.rotation_euler = (0, 0.12 * math.sin(ph + 7.0 * u), ang)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("scale", frame=f)
                    ob.keyframe_insert("rotation_euler", frame=f)
            for i in range(e.get("leaves", 14)):
                bpy.ops.mesh.primitive_cube_add(size=1.0)
                ob = bpy.context.object
                ob.data.materials.append(leaf_ms[i % len(leaf_ms)])
                ob.visible_shadow = False
                side = rng.uniform(-0.5, 0.5) * width
                z0 = 0.4 + rng.uniform(0, 1) * (height - 0.4)
                st = f0 + int(rng.uniform(0, 0.35) * dur)
                life = max(6, int(dur * rng.uniform(0.6, 0.9)))
                run = length * rng.uniform(0.7, 1.05)
                spin = rng.uniform(8, 16) * rng.choice((-1, 1))
                ph = rng.uniform(0, 6.28)
                sz = rng.uniform(0.3, 0.45)
                _key_life(ob, st, st + life)
                for f in range(st, st + life + 1):
                    u = (f - st) / life
                    s = -length / 2 + run * u
                    ob.location = (cx + dx * s + px_ * (side + 0.6 * math.sin(ph + 5 * u)),
                                   cy + dy * s + py_ * (side + 0.6 * math.sin(ph + 5 * u)),
                                   cz - 3.0 + z0 + 0.8 * math.sin(ph + 9.0 * u))
                    ob.scale = (sz, sz * 0.7, 0.04)
                    ob.rotation_euler = (spin * u + ph, 0.7 * spin * u, ang + 2.0 * u)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("scale", frame=f)
                    ob.keyframe_insert("rotation_euler", frame=f)
        elif kind == "splash":
            # water splash (2026-12-06): a crown of droplets thrown up and out that falls back, a tall
            # plume in the middle, and a ring of white foam spreading on the surface. pos = the water surface point.
            size = e.get("size", 1.0)
            dur = max(6, int(round(e.get("dur", 0.8) * fps)))
            pos = Vector(e["pos"])
            drop = mat("splash_drop", "#dff6ff", rough=0.12, emit=0.3, spec=0.6)
            drop["no_haze"] = True
            jets = [(2 * math.pi * i / 16 + rng.uniform(-0.2, 0.2), rng.uniform(0.75, 1.1), rng.uniform(6.5, 9.5))
                    for i in range(16)] + [(rng.uniform(0, 6.28), rng.uniform(0.05, 0.2), rng.uniform(11.0, 14.0))
                                           for _ in range(6)]
            for a, sp, vz0 in jets:
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
                ob = bpy.context.object
                bpy.ops.object.shade_smooth()
                ob.data.materials.append(drop)
                ob.visible_shadow = False
                vx, vy, vz = math.cos(a) * 3.4 * size * sp, math.sin(a) * 3.4 * size * sp, vz0 * size ** 0.5
                sz = rng.uniform(0.28, 0.5) * size
                _key_life(ob, f0, f0 + dur)
                for f in range(f0, f0 + dur + 1):
                    tt = (f - f0) / fps
                    z = pos.z + vz * tt - 13.0 * tt * tt
                    ob.location = (pos.x + vx * tt, pos.y + vy * tt, max(pos.z - 0.4, z))
                    s = sz * (1.0 if z > pos.z - 0.1 else 0.25)
                    ob.scale = (s, s, s * 1.3)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("scale", frame=f)
            for i in range(14):                      # foam ring on the surface
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
                ob = bpy.context.object
                bpy.ops.object.shade_smooth()
                ob.data.materials.append(puff)
                ob.visible_shadow = False
                a = 2 * math.pi * i / 14 + rng.uniform(-0.15, 0.15)
                _key_life(ob, f0, f0 + dur)
                for f in range(f0, f0 + dur + 1):
                    u = (f - f0) / dur
                    r = (0.6 + 2.6 * _ease_out(u)) * size
                    ob.location = (pos.x + math.cos(a) * r, pos.y + math.sin(a) * r, pos.z + 0.05)
                    s = 0.55 * size * (1.0 - u) ** 0.8
                    ob.scale = (s, s, s * 0.45)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("scale", frame=f)
        elif kind == "burst":
            # the POP (2026-12-21): a glowing ring that snaps open behind the body, plus a burst of
            # small chunks (crumbs / gravy) thrown out sideways that fall. pos = the belly centre. The ring faces the
            # camera; chunks leave in the camera plane (x/z), a little toward the lens, never straight up the face.
            size = e.get("size", 1.0)
            pos = Vector(e["pos"])
            ring_fr = max(3, int(round(e.get("ring", 0.2) * fps)))
            glow = emit_mat("burst_ring", e.get("ring_color", "#fff3b0"), 8.0)
            seg, me = 28, bpy.data.meshes.new("burst_ring")
            vs, fs_ = [], []
            for j in range(seg):
                t = 2 * math.pi * j / seg
                for rr in (0.82, 1.0):
                    vs.append((math.cos(t) * rr, math.sin(t) * rr, 0.0))
            for j in range(seg):
                j2 = (j + 1) % seg
                fs_.append((2 * j, 2 * j + 1, 2 * j2 + 1, 2 * j2))
            me.from_pydata(vs, [], fs_)
            me.materials.append(glow)
            ob = _link(bpy.data.objects.new("burst_ring", me))
            ob.visible_shadow = False
            ob.location = pos + Vector((0, -0.9, 0))             # behind the body, so the face stays readable
            _billboard(ob)
            _key_life(ob, f0, f0 + ring_fr)
            for j in range(ring_fr + 1):
                u = j / ring_fr
                sc = size * (1.6 + 4.4 * _ease_out(u))
                ob.scale = (sc, sc, sc)
                ob.keyframe_insert("scale", frame=f0 + j)
            debris = e.get("debris", "crumbs")
            cols = {"crumbs": ("#d9a95b", "#c98a3c", "#f0cf8a"), "gravy": ("#5a2d12", "#7a3e1d", "#f3e6c4")}.get(
                debris, (debris,) if isinstance(debris, str) and debris.startswith("#") else ("#d9a95b",))
            mats = [mat("burst_%s_%d" % (str(debris).strip("#"), i), c, rough=0.6) for i, c in enumerate(cols)]
            n = e.get("n", 30)
            dur = max(6, int(round(e.get("dur", 0.75) * fps)))
            for i in range(n):
                bpy.ops.mesh.primitive_cube_add(size=1)
                ob = bpy.context.object
                ob.data.materials.append(mats[i % len(mats)])
                ob.visible_shadow = False
                a = 2 * math.pi * i / n + rng.uniform(-0.25, 0.25)
                if 0.25 * math.pi < a % (2 * math.pi) < 0.75 * math.pi:   # not straight up past the face: sideways
                    a += math.pi / 2 if rng.random() < 0.5 else -math.pi / 2
                sp = rng.uniform(5.0, 9.5) * size
                vx, vz, vy = math.cos(a) * sp, math.sin(a) * sp + 2.0, rng.uniform(0.5, 3.0)
                sz = rng.uniform(0.16, 0.34) * size
                rx, rz = rng.uniform(-9, 9), rng.uniform(-9, 9)
                _key_life(ob, f0, f0 + dur)
                for f in range(f0, f0 + dur + 1):
                    tt = (f - f0) / fps
                    u = (f - f0) / dur
                    ob.location = (pos.x + vx * tt, pos.y + vy * tt, max(0.1, pos.z + vz * tt - 16.0 * tt * tt))
                    ob.rotation_euler = (rx * tt, 0.0, rz * tt)
                    s = sz * (1.0 if u < 0.7 else max(0.0, 1 - (u - 0.7) / 0.3))
                    ob.scale = (s, s, s)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("rotation_euler", frame=f)
                    ob.keyframe_insert("scale", frame=f)
        elif kind == "debris":
            _debris(e, f0, fps)
        elif kind == "crack":
            _build_crack(e, f0, fps)
        elif kind == "smear":
            fr_ = data["frames"][max(0, min(len(data["frames"]) - 1, f0 - 1))]
            _build_smear(e, f0, fps, fr_["cam"]["pos"])


def _build_crack(e, f0, fps):
    """Ground crack (plan fx "crack", core/fx.py add_crack; Fight kit 2026-12-23): 6-8 jagged dark cracks with a few
    side branches race out from pos over ~3 frames (30-fps frames) around a small dark dent, lying a hair above the
    floor; they stay to e["until"] (the beat's end) or fade by shrinking after e["stay"] seconds."""
    rng = random.Random(e.get("seed", 5))
    size = e.get("size", 1.0)
    dark = mat("crack_dark", "#24201d", rough=1.0, spec=0.05)
    vs, fs_ = [], []

    def strip(pts, w0, w1):
        """A tapering quad strip along pts (xy), width w0 at the start to w1 at the end."""
        n = len(pts)
        for j, (x, y) in enumerate(pts):
            ax, ay = pts[min(j + 1, n - 1)][0] - pts[max(j - 1, 0)][0], pts[min(j + 1, n - 1)][1] - pts[max(j - 1, 0)][1]
            L = math.hypot(ax, ay) or 1.0
            w = (w0 + (w1 - w0) * j / (n - 1)) / 2
            b = len(vs)
            vs.extend([(x - ay / L * w, y + ax / L * w, 0.0), (x + ay / L * w, y - ax / L * w, 0.0)])
            if j:
                fs_.append((b - 2, b - 1, b + 1, b))

    def crack(x, y, ang, length, w, depth):
        pts, seg = [(x, y)], 5
        for _ in range(seg):
            ang += rng.uniform(-0.45, 0.45)
            x, y = x + math.cos(ang) * length / seg, y + math.sin(ang) * length / seg
            pts.append((x, y))
        strip(pts, w, 0.012)
        if depth and rng.random() < 0.75:                    # a side branch from somewhere along the middle
            j = rng.randint(1, seg - 2)
            crack(pts[j][0], pts[j][1], ang + rng.choice((-1, 1)) * rng.uniform(0.5, 0.9), length * 0.45,
                  w * 0.55, depth - 1)

    n = rng.randint(6, 8)
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / n
        r0 = 0.25 * size
        crack(math.cos(a) * r0, math.sin(a) * r0, a, size * rng.uniform(0.85, 1.35), 0.11 * size, 1)
    m = 11                                                   # the dent in the middle: a jagged dark blob
    c0 = len(vs)
    vs.append((0.0, 0.0, 0.0))
    for i in range(m):
        a = 2 * math.pi * i / m
        r = 0.32 * size * rng.uniform(0.75, 1.15)
        vs.append((math.cos(a) * r, math.sin(a) * r, 0.0))
    fs_.extend((c0, c0 + 1 + i, c0 + 1 + (i + 1) % m) for i in range(m))
    me = bpy.data.meshes.new("crack")
    me.from_pydata(vs, [], fs_)
    me.materials.append(dark)
    ob = _link(bpy.data.objects.new("crack", me))
    ob.visible_shadow = False
    x, y, z = e["pos"]
    ob.location = (x, y, _floor_z(x, y, z) + 0.02)
    ob.rotation_euler = (0, 0, rng.uniform(0, 2 * math.pi))
    k = fps / 30.0
    grow = max(2, int(round(3 * k)))
    end = f0 + max(grow, int(round(e.get("until", 10.0) * fps)))
    if e.get("stay") is not None:
        end = min(end, f0 + int(round(e["stay"] * fps)))
    _key_life(ob, f0, end)
    for j in range(grow + 1):                               # races out from the middle
        s = 0.25 + 0.75 * _ease_out(j / grow)
        ob.scale = (s, s, 1.0)
        ob.keyframe_insert("scale", frame=f0 + j)
    if e.get("stay") is not None and end - f0 > grow + 4:   # then closes up over the last 4 frames
        ob.keyframe_insert("scale", frame=end - 4)
        ob.scale = (0.05, 0.05, 1.0)
        ob.keyframe_insert("scale", frame=end)


def _floor_z(x, y, z, reach=1.5):
    """Height of the floor the set built at (x, y), near z: a ray straight down from reach above. Paths, sidewalks
    and rugs sit a little above 0 (the park path's top is 0.08), so a decal at a fixed height hides inside them.
    People's parts (meshes hanging off a joint empty) and effects are skipped; no hit = z."""
    dg = bpy.context.evaluated_depsgraph_get()
    o = Vector((x, y, z + reach))
    for _ in range(12):
        hit, loc, nrm, _i, ob, _m = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, -1)), distance=reach * 2 + 0.5)
        if not hit:
            return z
        if (ob.parent is not None and ob.parent.type == "EMPTY") or ob.name.startswith(("crack", "smear")):
            o = loc - Vector((0, 0, 0.01))                   # through a person or an effect: keep going down
            continue
        return loc.z
    return z


def _build_smear(e, f0, fps, cam_pos=None):
    """Swing smear (Fight kit 2026-12-23, idea from sahilstha0007's fork): a bright curved streak along the path of a
    fast fist or foot, like a drawn motion arc. e: pos = the centre of the swing (shoulder / hip), u, v = the arc's
    plane (angle 0 along u, 90 along v), r = radius, a0 -> a1 (degrees, a1 = where the fist ends up), w = the widest
    band (at the fist end, tapering to nothing at the tail), frames (30-fps frames). It shows at full length, then
    the tail eats up toward the fist and it is gone.
    Drawn like a cartoon motion line: the arc keeps the shape it has on screen but is flattened onto a plane facing
    cam_pos and pulled 2 studs toward the lens, so it reads over the bodies (a true 3D arc was edge-on or hidden
    behind the fighters from most shots)."""
    k = fps / 30.0
    frames = max(2, int(round(e.get("frames", 3) * k)))
    c, u, v = Vector(e["pos"]), Vector(e["u"]).normalized(), Vector(e["v"]).normalized()
    if cam_pos is not None:
        n = (Vector(cam_pos) - c).normalized()
        u2, v2 = u - n * u.dot(n), v - n * v.dot(n)
        if u2.length < 0.35 and v2.length >= 0.35:          # edge-on (a kick seen from the side): rebuild the
            v2 = v2.normalized()                             # missing direction inside the camera plane
            u2 = n.cross(v2) * (1 if n.cross(v2).dot(u) >= 0 else -1)
        elif v2.length < 0.35 and u2.length >= 0.35:
            u2 = u2.normalized()
            v2 = u2.cross(n) * (1 if u2.cross(n).dot(v) >= 0 else -1)
        if u2.length >= 0.35 and v2.length >= 0.35:
            u, v = u2, v2                                    # keeps the on-screen ellipse (lengths shrink with it)
            c = c + n * 2.0                                  # past the bodies (an R6 torso is 2 studs wide)
    r, w = e.get("r", 2.0), e.get("w", 0.35)
    a0, a1 = math.radians(e["a0"]), math.radians(e["a1"])
    col = emit_mat("smear", "#ffffff", 3.0, alpha=0.8)
    col["no_haze"] = True
    seg = 16
    for j in range(frames):
        cut = j / frames                                     # the tail eats up toward the fist end
        vs, fs_ = [], []
        for i in range(seg + 1):
            q = cut + (1 - cut) * i / seg                    # 0 = tail .. 1 = fist
            a = a0 + (a1 - a0) * q
            radial = u * math.cos(a) + v * math.sin(a)
            hw = w * (0.12 + 0.88 * q ** 1.2) / 2           # a thin tail swelling to the fist / foot end
            vs.extend([tuple(radial * (r - hw)), tuple(radial * (r + hw))])
            if i:
                fs_.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
        me = bpy.data.meshes.new("smear")
        me.from_pydata(vs, [], fs_)
        me.materials.append(col)
        ob = _link(bpy.data.objects.new("smear", me))
        ob.visible_shadow = False
        ob.location = c
        _key_life(ob, f0 + j, f0 + j)


DEBRIS_G = 30.0          # studs/s^2: a little floatier than real, so the arcs read
DEBRIS_BOUNCE = 0.38     # vertical speed kept per bounce
DEBRIS_SLIDE = 0.8       # sideways speed kept per frame while sliding on the floor


def _debris(e, f0, fps):
    """Plan "fx" debris (core/fx.py): n chunky bevelled blocks burst from pos, tumble through the air, bounce on the
    floor (z = ground) losing speed, slide to a stop and settle flat on a face. They stay until "stay" s after the
    break (then shrink away in 0.25 s) or to the end of the beat. Seeded: the same plan gives the same pieces."""
    r = random.Random(e.get("seed", 3))
    size, spread, up = e.get("size", 1.0), e.get("spread", 1.0), e.get("up", 1.0)
    ground = e.get("ground", 0.0)
    cols = e.get("colors") or ["#8d8d93"]
    mats = [mat("debris_%s" % c.strip("#"), c, rough=0.55) for c in cols]
    stay = e.get("stay")
    life = stay if stay is not None else e.get("until", 3.0)
    f_end = f0 + max(2, int(round(life * fps)))
    shrink = int(round(0.25 * fps)) if stay is not None else 0
    px, py, pz = e["pos"]
    dt = 1.0 / fps
    q = math.pi / 2
    for i in range(int(e.get("n", 14))):
        bpy.ops.mesh.primitive_cube_add(size=1)
        ob = bpy.context.object
        ob.name = "debris"
        ob.data.materials.append(mats[i % len(mats)])
        bev = ob.modifiers.new("bevel", "BEVEL")
        bev.width, bev.segments = 0.08, 2
        dims = [r.uniform(0.75, 1.3) for _ in range(3)]
        sz = r.uniform(0.28, 0.55) * size
        sc = [sz * d for d in dims]
        half = sc[2] / 2
        a = 2 * math.pi * i / max(1, e.get("n", 14)) + r.uniform(-0.4, 0.4)
        hs = r.uniform(2.5, 6.5) * spread * size ** 0.5
        v = [math.cos(a) * hs, math.sin(a) * hs, r.uniform(4.0, 9.0) * up]
        p = [px + r.uniform(-0.3, 0.3) * size, py + r.uniform(-0.3, 0.3) * size, max(ground + half, pz)]
        rot = [r.uniform(0, 6.28), r.uniform(0, 6.28), r.uniform(0, 6.28)]
        w = [r.uniform(-14, 14), r.uniform(-14, 14), r.uniform(-8, 8)]
        resting = False
        _key_life(ob, f0, f_end)
        for f in range(f0, f_end + 1):
            if not resting:
                v[2] -= DEBRIS_G * dt
                for k in range(3):
                    p[k] += v[k] * dt
                    rot[k] += w[k] * dt
                if p[2] - half <= ground:                  # the floor: bounce, lose speed, spin less
                    p[2] = ground + half
                    if abs(v[2]) > 1.6:
                        v[2] = -v[2] * DEBRIS_BOUNCE
                        v[0] *= 0.62
                        v[1] *= 0.62
                        w = [x * 0.5 for x in w]
                    else:                                  # sliding: friction, then settle flat on a face
                        v[2] = 0.0
                        v[0] *= DEBRIS_SLIDE
                        v[1] *= DEBRIS_SLIDE
                        w = [0.0, 0.0, w[2] * 0.7]
                        for k in (0, 1):
                            rot[k] += (round(rot[k] / q) * q - rot[k]) * 0.35
                        if math.hypot(v[0], v[1]) < 0.15:
                            for k in (0, 1):
                                rot[k] = round(rot[k] / q) * q
                            resting = True
            s = 1.0
            if shrink and f > f_end - shrink:
                s = max(0.0, (f_end - f) / shrink)
            ob.location = p
            ob.rotation_euler = rot
            ob.scale = [x * s for x in sc]
            if not resting or f == f_end or (shrink and f >= f_end - shrink - 1):
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("rotation_euler", frame=f)
                ob.keyframe_insert("scale", frame=f)
            elif resting and not ob.get("_rest_keyed"):
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("rotation_euler", frame=f)
                ob.keyframe_insert("scale", frame=f)
                ob["_rest_keyed"] = 1


def _zzz_font():
    path = os.path.join(ROOT, "assets", "fonts", "Fredoka-var.ttf")
    try:
        return bpy.data.fonts.load(path, check_existing=True)
    except Exception:
        return None


FIREWORK_COLORS = {"red": "#ff3b4e", "blue": "#4d8dff", "green": "#3ee07a", "white": "#f4f6ff", "pink": "#ff6ad5",
                   "gold": "#ffc94a"}      # gold belongs to the Old Year's fade: use the others elsewhere


def _build_firework(e, fps, f0, rng):
    """A firework bursting in the sky. {"kind": "firework", "pos": [x, y, z] (the burst), "color": "red" |
    "blue" | "green" | "white" | "pink" | "#hex", "radius": 9 (studs the sparks fly), "n": 44, "dur": 1.3 (s),
    "trail": 0.35 (s of rising streak before the burst; 0 = none), "light": 1500 (a point light pulse that lights faces)}.
    Bright little balls fly out on a sphere, slow down, droop and shrink out; each leaves two fading trail dots."""
    col = FIREWORK_COLORS.get(e.get("color", "red"), e.get("color", "#ff3b4e"))
    em = emit_mat("firework_" + col.lstrip("#"), col, 14.0)
    rad, n = e.get("radius", 9.0), e.get("n", 44)
    dur = max(8, int(round(e.get("dur", 1.3) * fps)))
    pos = Vector(e["pos"])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
    proto = bpy.context.object
    me = proto.data
    me.materials.append(em)
    bpy.data.objects.remove(proto)
    trail = int(round(e.get("trail", 0.35) * fps))
    if trail > 0:                                      # the rising streak
        ob = _link(bpy.data.objects.new("fw_rise", me))
        ob.visible_shadow = False
        _key_life(ob, f0 - trail, f0 - 1)
        for f in range(f0 - trail, f0):
            u = (f - (f0 - trail)) / max(1, trail)
            ob.location = pos + Vector((0, 0, -rad * 1.6 * (1 - _ease_out(u))))
            ob.scale = (0.22, 0.22, 0.5)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("scale", frame=f)
    g = rad * 0.35                                     # droop at the end
    for i in range(n):
        zz = 1 - 2 * (i + 0.5) / n                     # a Fibonacci sphere of directions, jittered
        a = i * 2.39996 + rng.uniform(-0.15, 0.15)
        rr = math.sqrt(max(0.0, 1 - zz * zz))
        d = Vector((rr * math.cos(a), rr * math.sin(a) * 0.6, zz))   # flattened toward the lens: reads as a disc
        reach = rad * rng.uniform(0.8, 1.05)
        sz0 = rng.uniform(0.26, 0.36) * rad / 9.0
        for lag, shrink in ((0, 1.0), (2, 0.6), (4, 0.35)):         # the spark and two trail dots behind it
            ob = _link(bpy.data.objects.new("fw_spark", me))
            ob.visible_shadow = False
            _key_life(ob, f0 + lag, f0 + dur)
            for f in range(f0 + lag, f0 + dur + 1):
                u = (f - lag - f0) / dur
                ob.location = pos + d * reach * _ease_out(max(0.0, u)) - Vector((0, 0, g * u * u))
                s = sz0 * shrink * (1.0 if u < 0.55 else max(0.0, 1 - (u - 0.55) / 0.45))
                ob.scale = (s, s, s)
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("scale", frame=f)
    if e.get("light", 1500.0):
        L = point(tuple(pos), col, 0.0, rad * 0.5)
        for f, en in ((f0 - 1, 0.0), (f0, e.get("light", 1500.0) * rad * rad / 10.0), (f0 + dur // 2, 0.0)):
            L.data.energy = en
            L.data.keyframe_insert("energy", frame=f)


def _build_zzz(e, fps, f0, rng):
    """Floating sleep letters: "z" "Z" "Z" puff out of a sleeper's head one by one, drift up and away, then pop out.
    {"kind": "zzz", "pos": [x, y, z] (just above the head), "n": 3, "size": 1.0, "dur": 1.3, "drift": 1}"""
    n, size = e.get("n", 3), e.get("size", 1.0) * 1.9       # ~2-stud letters: readable in a wide shot
    dur = max(6, int(round(e.get("dur", 1.3) * fps)))
    drift = e.get("drift", 1.0)
    fill = emit_mat("zzz", e.get("color", "#3b82f6"), 1.8)
    font = _zzz_font()
    for i in range(n):
        fs = f0 + int(round(i * 0.22 * fps))
        cu = bpy.data.curves.new("zzz", "FONT")
        cu.body = "z" if i == 0 else "Z"
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.extrude = 0.08
        if font:
            cu.font = font
        cu.materials.append(fill)
        ob = _link(bpy.data.objects.new("zzz", cu))
        ob.visible_shadow = False
        _billboard(ob)
        p0 = Vector(e["pos"]) + Vector((0.25 * i * drift, 0, 0.15 * i))
        p1 = p0 + Vector((rng.uniform(0.9, 1.4) * drift, rng.uniform(-0.3, 0.3), rng.uniform(1.8, 2.4)))
        sz = size * (0.7 + 0.2 * i)
        _key_life(ob, fs, fs + dur)
        for f in range(fs, fs + dur + 1, 2):
            u = (f - fs) / dur
            ob.location = p0.lerp(p1, _ease_out(u)) + Vector((0.18 * math.sin(u * 6.0), 0, 0))
            grow = min(1.0, u / 0.18)
            out = 1.0 if u < 0.8 else max(0.0, 1 - (u - 0.8) / 0.2)
            s = sz * grow * out
            ob.scale = (s, s, s)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("scale", frame=f)


_FXLIB = None      # set only when the bake has a snow / rain effect; scenes without one never load fxlib


def build_screen_effects(data):
    """Snow / rain (render/fxlib.py): meshes made once here, moved every frame by update_effects."""
    global _FXLIB
    if any(e.get("kind") in ("snow", "rain") for e in data.get("effects", [])):
        import fxlib
        if fxlib.build(data):
            _FXLIB = fxlib


def update_effects(frame, data, fr):
    if _FXLIB is not None:
        _FXLIB.update(frame, data, fr)
