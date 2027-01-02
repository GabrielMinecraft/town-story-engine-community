"""Prop library metadata (no Blender). The geometry lives in render/proplib.py; this file says how big each prop is,
whether it can be held, how a hand holds it, and where the furniture surfaces are in each set.

Use in plan.json:
    "props": [{"prop": "cookie_jar", "on": "dining_table", "x": -3},            # sits on the table top
              {"prop": "lamp_broken", "pos": [1.6, -1.0, 0], "yaw": 30}]        # on the floor
    {"who": "leo", "do": "hold", "item": "controller", "at": "w2", "until": "w9"}   # in the right hand
"""

# name: size (x, y, z studs, base at z=0, front = +y), hand: can be held. Held items use the classic Roblox tool
# hold: the right arm points forward and the item sits upright in the fist, its front (+y) pointing away from the
# body (grip computed by grip()). Optional per-item "grip" (x, y, z in arm space) / "hold_rot" overrides.
PROPS = {
    # hand props
    "controller":   dict(size=(1.4, 0.8, 0.45), hand=True),
    "mug":          dict(size=(0.9, 0.7, 0.9), hand=True),
    "knife":        dict(size=(0.25, 2.0, 0.12), hand=True),
    "soda":         dict(size=(0.55, 0.55, 1.0), hand=True),
    "toothbrush":   dict(size=(0.18, 1.5, 0.2), hand=True),
    "ticket":       dict(size=(1.0, 0.04, 0.55), hand=True),
    "cash":         dict(size=(1.9, 0.2, 1.0), hand=True),       # money (mo10salih-ops's fork)
    "money_pile":   dict(size=(2.6, 2.6, 0.45)),
    "school_desk":  dict(size=(4.2, 4.4, 2.5), seat_h=1.05, seat_at=(0.0, -1.1)),   # Taher640's fork (its
                                                                  # "desk"): sit "on" it = its own chair
    "gem":          dict(size=(2.2, 2.2, 2.4)),
    "envelope":     dict(size=(1.8, 1.2, 0.35), hand=True),
    "treasure_chest": dict(size=(3.95, 2.3, 2.35)),
    "silver_key":   dict(size=(1.5, 0.5, 0.6), hand=True),
    # party and park props (davidhagan3211-stack's fork)
    "balloon_bunch": dict(size=(2.6, 1.4, 6.2)),
    "balloon":      dict(size=(1.6, 1.6, 5.0)),
    "balloon_yellow": dict(size=(1.6, 1.6, 5.0)),
    "cake":         dict(size=(3.4, 3.4, 3.0)),
    "scissors":     dict(size=(1.6, 4.0, 0.45), hand=True),
    "fence_panel":  dict(size=(4.0, 0.4, 3.1)),
    "balcony":      dict(size=(6.0, 3.0, 7.6)),
    "toy_car":      dict(size=(4.0, 6.0, 3.2)),
    "park_bench":   dict(size=(5.2, 1.8, 3.3), seat_h=1.75),       # sit "on" it, facing +y
    # from noahchowdhury963-hue's fork (2026-12-23)
    "pizza_box_closed": dict(size=(2.4, 2.4, 0.5), hand=True),      # carried shut, lid on top
    "clock_face":   dict(size=(2.2, 0.4, 2.2)),                     # radius 1 at scale 1, centre z 1, faces +y
    "clock_hand":   dict(size=(0.2, 0.2, 1.1)),                     # pivot at the origin; pitch = -(clock angle)
    "birdseed":     dict(size=(0.8, 0.5, 1.1), hand=True),
    "stopwatch":    dict(size=(0.65, 0.2, 0.8), hand=True),
    "backpack":     dict(size=(1.4, 1.8, 0.9)),                     # lying on its back (a trip hazard)
    "duck_night_light": dict(size=(1.1, 0.8, 1.0)),
    "sky_lights":   dict(size=(30.0, 20.0, 6.0)),                   # hundreds of floating lights; place at the town centre
    "promise_poster": dict(size=(5.4, 0.6, 6.6)),
    "fire_pit":     dict(size=(8.0, 8.0, 8.0)),                     # samjennings975-oss's fork: the fish town (2026-12-21), drawings come alive and winter (2026-12-22)
    "fishing_rod":  dict(size=(0.6, 6.0, 3.4), hand=True, grip=(0.0, 0.0, -1.75)),
    "fishing_rod_backwards": dict(size=(0.6, 6.0, 3.4), hand=True, grip=(0.0, 0.0, -1.75)),
    "fish":         dict(size=(1.9, 0.7, 1.3), hand=True),
    "fish_blue":    dict(size=(1.9, 0.7, 1.3), hand=True),
    "fish_pink":    dict(size=(1.9, 0.7, 1.3), hand=True),
    "boot":         dict(size=(1.24, 2.0, 1.3), hand=True),
    "boot_skate":   dict(size=(1.24, 2.3, 1.6), hand=True),
    "skate_blade":  dict(size=(0.34, 2.6, 0.6), hand=True),
    "hammer":       dict(size=(0.42, 1.05, 2.2), hand=True),
    "workbench":    dict(size=(4.6, 2.0, 2.4)),
    "danger_sign":  dict(size=(4.7, 0.6, 5.5)),
    "ice_crack":    dict(size=(5.0, 5.0, 0.04)),
    "sketchbook":   dict(size=(3.4, 2.3, 0.28)),
    "sketchpad":    dict(size=(1.7, 0.2, 2.0), hand=True),
    "dragon_drawing": dict(size=(2.6, 0.2, 3.0), hand=True),
    "cat_drawing":  dict(size=(2.6, 0.1, 3.0), hand=True),
    "pencil":       dict(size=(0.4, 0.4, 2.7), hand=True),
    "pencil_stub":  dict(size=(0.4, 0.4, 1.3), hand=True),
    "eraser":       dict(size=(0.8, 0.5, 1.25), hand=True),
    "pee_puddle":   dict(size=(2.4, 2.0, 0.06)),
    "pee_arc":      dict(size=(2.2, 0.2, 1.7)),
    "toon_school":  dict(size=(26.0, 10.0, 12.0)),
    "toon_school_bit": dict(size=(26.0, 10.0, 11.5)),
    "toon_school_bit2": dict(size=(12.0, 10.0, 9.0)),
    "school_rubble": dict(size=(22.0, 8.0, 4.6)),
    "giant_pencil": dict(size=(8.0, 7.0, 40.0)),
    "giant_eraser": dict(size=(8.0, 7.0, 40.0)),
    # fire kit: low-poly flames that flicker
    "fire_pit_big": dict(size=(8.0, 8.0, 15.0)),
    "fire_ring":    dict(size=(70.0, 70.0, 10.0)),                  # a wall of fire round the town (radius 34)
    "fire_ring_near": dict(size=(42.0, 42.0, 10.0)),                # radius 20
    "fire_ring_close": dict(size=(26.0, 26.0, 10.0)),               # radius 12
    "fire_ring_blue": dict(size=(26.0, 26.0, 10.0)),
    "building_fire": dict(size=(12.0, 4.0, 22.0)),                  # flames + smoke off a building front
    "burnt_handprint": dict(size=(1.3, 0.1, 1.8)),
    "broom":        dict(size=(1.2, 0.4, 4.2), hand=True, grip=(0.0, 0.0, -1.7), hold_rot=(-20.0, 0.0, 0.0)),
    "candle_holder": dict(size=(1.1, 1.1, 2.2)),
    "candle_holder_melted": dict(size=(2.5, 1.8, 0.5)),
    "ash_pile":     dict(size=(5.0, 3.0, 0.8)),
    "fireball":     dict(size=(2.2, 2.2, 3.0)),
    "fireball_blue": dict(size=(1.2, 1.2, 1.8)),
    "flame":        dict(size=(3.0, 3.0, 5.0)),                     # one standing flame, for a small fire anywhere
    "golden_key":   dict(size=(0.75, 0.25, 1.35), hand=True, grip=(0.0, 0.0, -1.2), hold_rot=(-90.0, 0.0, 0.0)),
    "clippers":     dict(size=(0.62, 0.5, 1.45), hand=True, grip=(0.0, -0.24, -1.08)),   # hair clippers (verb "bald")
    "remote":       dict(size=(0.4, 1.3, 0.18), hand=True),
    "cookie":       dict(size=(0.6, 0.6, 0.15), hand=True),
    "salad_fork":   dict(size=(0.5, 0.8, 0.2), hand=True),
    "pizza_slice":  dict(size=(1.0, 1.4, 0.15), hand=True),
    "half_sandwich": dict(size=(1.7, 1.7, 0.82), hand=True,
                          grip=(-0.35, -0.18, -1.65), hold_rot=(-70.0, 0.0, 0.0)),
    "tape_roll":    dict(size=(1.5, 0.6, 1.5), hand=True),
    "homework":     dict(size=(1.3, 1.7, 0.12), hand=True),
    "phone":        dict(size=(0.55, 0.12, 0.95), hand=True),          # built in blender_render._hand_item
    "camera":       dict(size=(1.0, 0.6, 0.65), hand=True),
    # table / floor props
    "lamp":         dict(size=(1.4, 1.4, 3.2)),
    "lamp_broken":  dict(size=(3.0, 2.4, 0.6)),
    "mud":          dict(size=(4.5, 3.5, 0.06)),
    "cookie_jar":   dict(size=(1.3, 1.3, 1.7)),
    "plates_broken": dict(size=(3.2, 2.6, 0.2)),
    "plate_stack":  dict(size=(1.6, 1.6, 0.7)),
    "pizza_box":    dict(size=(2.4, 2.4, 0.5), hand=True),          # held flat, like a tray
    "nest":         dict(size=(1.8, 1.8, 0.7)),
    "night_light":  dict(size=(0.5, 0.25, 0.7)),
    "alarm_clock":  dict(size=(1.7, 0.55, 2.3), hand=True),
    "homework_desk": dict(size=(2.2, 1.6, 0.2)),
    "console":      dict(size=(3.0, 1.6, 2.6)),
    "skateboard":   dict(size=(0.9, 2.8, 0.45)),
    "bike":         dict(size=(0.7, 4.6, 3.0)),
    "car":          dict(size=(6.6, 9.2, 3.3)),         # open-top family car, front +y (moves/use.py drive)
    "swing_set":    dict(size=(10.0, 4.0, 7.0)),
    "bleachers":    dict(size=(12.0, 6.0, 4.5)),
    "stairs":       dict(size=(5.0, 6.0, 3.0)),
    "remote_floor": dict(size=(0.4, 1.3, 0.18)),
    "tray":         dict(size=(1.8, 1.3, 0.55), hand=True),
    # cooties (2026-11-19)
    "marker":       dict(size=(0.5, 0.5, 2.7), hand=True),
    "pool_noodle":  dict(size=(0.64, 5.0, 0.64), hand=True, grip=(0.0, 0.0, -1.7)),
    "leaf_blower":  dict(size=(1.0, 3.6, 1.3), hand=True, grip=(0.0, -0.4, -1.65)),
    "oven_mitt":    dict(size=(0.9, 0.7, 1.0), hand=True),
    "mailbag":      dict(size=(1.5, 0.6, 1.4), hand=True),
    "microphone":   dict(size=(1.2, 1.2, 4.9)),
    "soccer_ball":  dict(size=(1.3, 1.3, 1.3)),
    "cereal_bowl":  dict(size=(1.6, 1.6, 0.7)),
    "wedding_arch": dict(size=(8.0, 1.0, 7.8)),
    "rocking_chair": dict(size=(2.2, 2.8, 4.0)),
    "shelf_photo":  dict(size=(3.0, 0.9, 1.4)),
    "sandbox":      dict(size=(9.0, 8.4, 0.9)),
    "slide":        dict(size=(3.0, 11.0, 6.4)),
    "jungle_gym":   dict(size=(6.4, 3.4, 5.0)),
    "exam_bed":     dict(size=(2.7, 6.1, 3.2)),
    "medical_cabinet": dict(size=(4.1, 1.7, 5.2)),
    # the maze (2026-11-20)
    "maze_door":    dict(size=(7.4, 2.0, 36.0)),
    "maze_slab":    dict(size=(16.0, 3.0, 36.0)),
    "door_leaf":    dict(size=(3.6, 0.4, 5.6)),
    "statue_broken": dict(size=(4.4, 4.4, 8.4)),
    "puddle":       dict(size=(4.4, 4.4, 0.1)),
    "fallen_slab":  dict(size=(9.0, 7.0, 7.5)),
    "map_paper":    dict(size=(1.5, 0.05, 1.15), hand=True),
    "map_paper:v2": dict(size=(1.5, 0.05, 1.15), hand=True, grip=(-0.55, -0.2, -0.8)),   # the fist grips the sheet's
                                         # edge, the map and its title clear (the default floated past the fist)
    "map_stack":    dict(size=(2.6, 2.0, 9.8)),
    "map_pile":     dict(size=(3.0, 2.0, 0.4)),
    "pizza_box_open": dict(size=(2.4, 2.4, 2.6), hand=True),
    "finish_ribbon": dict(size=(8.4, 0.6, 4.8)),
    # the presents story (2026-12-04)
    "soap":         dict(size=(1.1, 0.7, 1.0), hand=True),
    "fruitcake":    dict(size=(1.7, 1.0, 1.3), hand=True),
    "socks":        dict(size=(2.0, 0.35, 1.6), hand=True),
    "macaroni_necklace": dict(size=(1.5, 0.3, 1.65), hand=True),
    "macaroni_hat": dict(size=(2.0, 2.0, 1.7), hand=True),
    "glue_bottle":  dict(size=(0.75, 0.55, 1.65), hand=True),
    "macaroni_pile": dict(size=(2.2, 1.4, 0.28)),
    "gift_box":     dict(size=(1.35, 1.35, 1.5), hand=True),
    "gift_pile":    dict(size=(14.0, 4.5, 4.8)),
    "xmas_tree":    dict(size=(12.4, 12.4, 18.6)),
    "paper_scraps": dict(size=(5.6, 3.6, 0.2)),
    # birthday party (2026-12-04)
    "birthday_cake": dict(size=(2.5, 2.5, 2.3)),
    "cake_smashed": dict(size=(4.2, 2.2, 0.9)),
    "balloon_strings": dict(size=(7.8, 0.8, 8.4)),
    # pirates (2026-12-05)
    "couch":        dict(size=(5.4, 2.4, 2.8)),
    "armchair":     dict(size=(3.2, 3.0, 3.6), seat_h=1.55),     # armchair[:olive|rose|blue|brown]
    "coffee_table": dict(size=(3.6, 1.8, 1.2)),                  # low table, top z 1.2
    "kitchen_chair": dict(size=(2.0, 2.0, 4.1), seat_h=1.7),     # chairs on the square (stand: z 1.7)
    "saucepan":     dict(size=(1.3, 2.2, 0.8), hand=True, grip=(0.0, 0.0, -1.6), hold_rot=(-90.0, 0.0, 0.0)),  # :left
    "party_horn":   dict(size=(0.35, 1.0, 0.9), hand=True, grip=(-0.7, 0.43, -0.87), hold_rot=(-119.3, -44.3, 14.6)),
    "party_horn:out": dict(size=(0.35, 3.25, 0.9), hand=True, grip=(-0.7, 0.43, -0.87), hold_rot=(-119.3, -44.3, 14.6)),
    "jump_banner":  dict(size=(14.0, 0.3, 2.6)),                  # "JUMP AT TWELVE!", faces +y, hang by base z
    "pocket_phone": dict(size=(0.7, 0.12, 1.15)),                 # ringing in a pocket, "LEO" on the screen
    "robe_pass":    dict(size=(2.6, 0.05, 4.8)),                  # the Old Year's robe sliding past a window
    "ceiling_hole": dict(size=(7.0, 7.0, 0.8)),                   # faces DOWN: place just under a ceiling
    "plaster_chunk": dict(size=(0.9, 0.9, 0.4)),
    "rooftop":      dict(size=(10.0, 6.6, 6.3)),                  # snowy roof slab + lit windows (the fall)
    "chimney":      dict(size=(2.5, 2.5, 5.5)),
    "bathtub":      dict(size=(4.4, 2.3, 2.9)),
    "fridge":       dict(size=(2.8, 2.4, 6.0)),
    "loose_bed":    dict(size=(6.8, 3.8, 3.2)),
    "mailbox":      dict(size=(1.7, 2.2, 5.0)),
    "gold_heap":    dict(size=(4.2, 4.2, 1.4)),
    "loot_sack":    dict(size=(1.5, 1.3, 2.2), hand=True),
    "top_hat":      dict(size=(2.1, 2.1, 1.7), hand=True),
    "pirate_hat":   dict(size=(3.0, 1.3, 1.2), hand=True),
    "shoes":        dict(size=(2.4, 1.8, 1.0)),
    "doorframe":    dict(size=(8.9, 0.9, 8.0)),
    "door_knob":    dict(size=(1.4, 0.7, 1.1)),
    # sneezes (2026-12-06)
    "pie":          dict(size=(1.6, 1.6, 0.9), hand=True),             # held flat; scale ~3.5 for a giant pie
    "tissue_box":   dict(size=(1.2, 0.8, 1.4), hand=True),
    "fancy_hat":    dict(size=(3.8, 3.8, 2.6), hand=True, wear=(0.0, 0.0, 0.28)),    # worn: verb "wear"
    "sneeze_cloud": dict(size=(1.6, 1.4, 1.5)),                         # flies along a path (moving prop)
    "hill":         dict(size=(36.0, 20.0, 9.0)),
    # wooden spoon and tree (2026-12-07)
    "wooden_spoon": dict(size=(0.96, 0.4, 3.4), hand=True),             # held upright like the marker
    "spoon_handle": dict(size=(0.34, 0.34, 1.6), hand=True),            # the snapped bottom half
    "spoon_head":   dict(size=(0.96, 2.4, 0.42)),                       # the snapped top half, on the floor
    "tree":         dict(size=(1.6, 1.6, 11.0)),                         # the trunk (the canopy is up over heads)
    # bedtime kit (2026-12-07)
    "bed_bare":     dict(size=(6.8, 3.8, 3.2)),                          # loose_bed without the quilt (top z 2.0)
    "blanket":      dict(size=(4.4, 4.0, 0.3)),                          # the quilt: lay it on bed_bare / kick it off
    "pillow":       dict(size=(1.6, 0.55, 1.1), hand=True),             # thrown (verb "throw")
    "storybook":    dict(size=(1.5, 0.3, 1.15), hand=True),
    "glow_eyes":    dict(size=(2.3, 0.3, 0.6)),                          # eyes glowing under the bed
    # egg, crown and cafeteria kit (2026-12-09)
    "egg":          dict(size=(0.8, 0.8, 1.05), hand=True),             # a big cartoon egg (held, or on the floor)
    "meatloaf":     dict(size=(1.6, 1.6, 0.7), hand=True),              # on a plate, held flat like the tray
    "crown":        dict(size=(1.7, 1.7, 1.1), hand=True, wear=(0.0, 0.0, 0.28)),   # worn: verb "wear"
    "feathers":     dict(size=(1.2, 0.4, 1.5), hand=True),              # a fistful of spare feathers
    # soccer goal (2026-12-09)
    "soccer_goal":  dict(size=(9.4, 3.4, 4.7)),                          # mouth open toward +y
    # wind fan kit (2026-12-12)
    "giant_fan":    dict(size=(8.9, 4.0, 10.6)),                         # blows toward +y; "spin" keys turn the blades
    "broccoli":     dict(size=(0.9, 0.9, 1.3), hand=True),              # a fat broccoli floret (held up, "ew")
    "worksheet":    dict(size=(1.5, 0.12, 1.9), hand=True),             # a math worksheet held up (2 + 2 = ?)
    # rocks and town hall kit (2026-12-14)
    "rock":         dict(size=(0.85, 0.7, 0.6), hand=True),             # one of Leo's rocks (held, or on the stage)
    "rock_pile":    dict(size=(2.2, 1.6, 0.8)),                          # his whole collection dumped out
    "rock_bag":     dict(size=(1.3, 1.0, 1.75)),                         # bulging rock backpack on the floor
    "padlock":      dict(size=(2.7, 0.5, 3.4)),                          # chain + lock on the door handles (lock z ~2.6)
    "door_key":     dict(size=(0.6, 1.2, 0.2), hand=True),              # the mayor's big gold key
    "board_pile":   dict(size=(4.4, 4.0, 1.9)),                          # the heap of people-boards by the stage
    **{"wall_clock_%d" % h: dict(size=(3.8, 0.5, 3.8)) for h in range(4)},   # town hall clock, hour hand on h
    # prizes, sky and snow kit (2026-12-15)
    "trophy":       dict(size=(0.95, 0.6, 1.25), hand=True),            # gold cup with handles
    "lottery_ticket": dict(size=(1.3, 0.1, 0.8), hand=True),            # held up, face +y
    "kazoo":        dict(size=(0.4, 1.3, 0.55), hand=True),             # tube along y (narrow end -y)
    "whistle":      dict(size=(0.36, 1.0, 0.47), hand=True),            # the Referee's; mouthpiece -y (Everybody WINS)
    "unicorn":      dict(size=(1.3, 1.3, 2.05), hand=True),             # white plush, rainbow mane, gold horn
    "slime_jar":    dict(size=(1.05, 1.05, 1.25), hand=True),           # clear jar, purple slime, pink lid
    "slime_jar_open": dict(size=(1.05, 1.05, 1.35), hand=True),         # lid off, oozing over the rim
    "santa_hat":    dict(size=(2.1, 1.9, 2.0), hand=True, wear=(0.0, 0.0, 0.05)),    # worn: verb "wear"
    "party_hat":    dict(size=(1.3, 1.3, 1.85), hand=True, wear=(0.0, 0.0, 0.1)),    # worn: party_hat[:pink..][:crooked]
    "lawn_hat":     dict(size=(2.0, 2.0, 1.9), hand=True, wear=(0.0, 0.0, -0.12)),     # worn: the lawn on his head
    "lawn_patch":   dict(size=(6.0, 6.0, 1.0)),                          # top z ~1.0; roots hang 1 below z 0
    "snowbank":     dict(size=(14.0, 6.0, 4.0)),
    "moon_crater":  dict(size=(13.0, 13.0, 1.8)),                        # inner floor radius ~4.6 (the moon sits in it)
    "cloud":        dict(size=(10.0, 4.0, 4.6)),
    "cloud_big":    dict(size=(18.0, 7.0, 8.0)),
    "cloud_small":  dict(size=(6.0, 2.6, 2.8)),
    "snowy_pine":   dict(size=(8.0, 8.0, 14.5)),
    "window_frame": dict(size=(9.4, 2.0, 9.3)),                          # opening x -2.2..2.2, z 2.4..6.0, front +y
    "height_counter":    dict(size=(10.6, 0.6, 9.4)),                    # "1,000 FT" + scale bar to the moon (3K)
    "height_counter_2k": dict(size=(10.6, 0.6, 9.4)),                    # "2,000 FT"
    "height_counter_3k": dict(size=(10.6, 0.6, 9.4)),                    # "3,000 FT" (bar full)
    "jump_rope_end": dict(size=(3.0, 1.0, 0.35)),                        # snapped end lying along x, frayed at +x
    # clocks (2026-12-17): "name:opt:H:MM" options (proplib.OPTS), the colour rule, plan "hands_keys"
    "house_clock":  dict(size=(3.3, 0.65, 3.3)),                         # wall clock, dial centre z 1.63; :cracked
    "house_clock:mantel":   dict(size=(2.6, 1.0, 3.2)),                  # domed mantel clock, dial centre z 1.85
    "tower_clock":  dict(size=(5.6, 0.45, 5.6)),                         # gold tower face, dial centre z 2.8
    "house_clock:pendulum": dict(size=(3.3, 0.65, 5.9)),                 # pendulum box below, dial centre z 4.25
    "microwave":    dict(size=(3.2, 2.0, 1.9)),                          # 7-segment clock on the screen-right panel
    "wristwatch":   dict(size=(1.3, 1.5, 0.62), hand=True, wear=(0.0, 0.0, 0.55), wrist=True),   # verb "wear": wrist
    "headset":      dict(size=(2.7, 1.2, 1.45), hand=True, wear=(0.0, 0.0, -1.05)),     # worn: cups over the ears
    "cookie_plate": dict(size=(1.8, 1.8, 0.6), hand=True),             # cookies + "FOR SANTA" tent card (+y)
    "wreath":       dict(size=(2.4, 0.8, 2.6)),                          # door wreath, gold bow (no red)
    "bus_sign":     dict(size=(2.8, 0.15, 1.2)),                         # "BUS 7:30" card for the bus stop board
}
# Sets track (2026-12-17): the oven front (kitchen_doorway, pos (0, -7.2, 0); keys in
# plan_story._oven_keys) and the plug Dad holds (its cord: a "tether" with "hand": "r")
PROPS.update({
    "oven_front":   dict(size=(3.6, 0.5, 4.7)),         # door 3.4 x 2.5 (bottom hinge z 0.26), backguard z 3.3-4.66
    "plug":         dict(size=(0.34, 0.9, 0.3), hand=True),   # prongs forward (+y)
})
# Plate kit (2026-12-21): states are options after ":" (proplib.OPTS), e.g. {"prop": "dinner_plate:mound"} /
# {"do": "hold", "item": "fork:bite"}. Swap states with two props and show / hide on a cut. Picture check: every
# state counts as prop:<base> too (prop:dinner_plate, prop:pie_tin, ...); held items as held:<item as written>.
_PLATE_GRIP = (0.0, 0.18, -2.0)                 # held flat by the near rim, whatever is piled on it
PROPS.update({
    "dinner_plate":        dict(size=(1.5, 1.5, 0.14), hand=True, grip=_PLATE_GRIP),    # white plate r 0.75, empty
    "dinner_plate:food":   dict(size=(1.5, 1.5, 0.55), hand=True, grip=_PLATE_GRIP),    # a normal helping
    "dinner_plate:bite":   dict(size=(1.5, 1.5, 0.55), hand=True, grip=_PLATE_GRIP),    # ONE brown roast cube
    "dinner_plate:mound":  dict(size=(1.5, 1.5, 2.25), hand=True, grip=_PLATE_GRIP),    # the mountain of food
    "dinner_plate:half":   dict(size=(1.5, 1.5, 1.15), hand=True, grip=_PLATE_GRIP),    # the mound at half height
    "dinner_plate:pea":    dict(size=(1.5, 1.5, 0.5), hand=True, grip=_PLATE_GRIP),     # ONE green pea (r 0.22)
    "dinner_plate:licked": dict(size=(1.5, 1.5, 0.45), hand=True, grip=_PLATE_GRIP),    # empty, extra shiny, glints
    "giant_spoon":         dict(size=(0.95, 0.45, 3.8), hand=True, grip=(0.0, -0.7, -1.6)),   # Ladle's silver spoon
    "giant_spoon:full":    dict(size=(0.95, 0.45, 3.8), hand=True, grip=(0.0, -0.7, -1.6)),   # gravy in the bowl
    "fork":                dict(size=(0.52, 0.2, 1.9), hand=True),      # held upright, tines up
    "fork:bite":           dict(size=(0.52, 0.45, 1.9), hand=True),     # a roast cube on the tines (the last bite)
    "pie_tin":             dict(size=(1.9, 1.9, 0.5)),                   # empty, licked shiny (":first": 1ST rosette)
    "pie_tin:bite":        dict(size=(1.9, 1.9, 0.45)),                  # one wedge left + crumbs
    "pie_tin:full":        dict(size=(1.9, 1.9, 0.55)),                  # a whole lattice pie
    "crumb_banner":        dict(size=(8.0, 0.3, 3.0)),                   # "LEAVE ONE CRUMB" cloth, 2 lines, faces +y
    "crumb_banner:strip":  dict(size=(8.0, 0.3, 1.5)),                   # the same on one line
    "plate_stack:peas":    dict(size=(1.65, 1.65, 1.85)),                # ten plates, a pea peeking out at every rim
    "cookie_plate:one":    dict(size=(1.8, 1.8, 0.6), hand=True),       # ONE cookie + crumbs, "FOR SANTA" card
    "cardigan_button":     dict(size=(0.35, 0.1, 0.35)),                 # glossy white, thread cross; fly it on a path
    "pie_table":           dict(size=(16.2, 3.3, 3.0)),                  # trestle table, white cloth, top z 3.0
})
# Ported from deividolivera219-tech's fork (2026-12-22), with the party / bakery_street / elevator sets
PROPS.update({
    "bakery_oven":  dict(size=(3.2, 2.6, 4.2)),          # steel deck oven, glowing door +y, loaves on top
    "tree_roots":   dict(size=(5.6, 5.0, 10.4)),         # roots + dirt clump hang below z 0 (pull it out of the ground)
    "grape":        dict(size=(0.55, 0.55, 0.7), hand=True),
    "iv_stand":     dict(size=(1.2, 1.2, 6.0)),          # hospital drip on a wheeled pole
})
# Bank, street and city props, ported from ypv6wbr4mt-a11y's fork (2026-12-23). Doors / lever move with path keys.
PROPS.update({
    "coin":         dict(size=(0.84, 0.12, 0.84), hand=True),    # one big gold coin, on edge, faces +y
    "coin_pile":    dict(size=(2.6, 2.6, 1.3)),
    "coin_cart":    dict(size=(4.4, 4.2, 6.4)),                  # banker's cart, coins + canopy, push handle at -y
    "ledger":       dict(size=(1.9, 0.5, 2.4), hand=True),       # closed giant book, held up
    "ledger_open":  dict(size=(5.0, 3.4, 0.7)),                  # lying open (on a desk: "on")
    "trash_can":    dict(size=(2.0, 2.0, 2.9)),
    "statue":       dict(size=(4.4, 4.4, 9.9)),                  # founder on a pedestal (plaque +y)
    "statue_mustache": dict(size=(4.4, 4.4, 9.9)),               # ... with a painted-on mustache
    "paintbrush":   dict(size=(0.42, 0.22, 2.3), hand=True),
    "donut":        dict(size=(0.96, 0.96, 0.75), hand=True),
    "donut_box":    dict(size=(2.2, 1.6, 1.4), hand=True),       # open box, held flat like a tray
    "vault_door":   dict(size=(7.2, 1.2, 7.4)),                  # leaf spans x 0..7.2 from its hinge; path yaw -100 = open
    "vault_lever":  dict(size=(1.0, 0.6, 2.3)),                  # pivot at its origin (plate z -0.8..0.8); path pitch pulls
    "bread":        dict(size=(1.5, 0.8, 0.65), hand=True),
    "glass_door":   dict(size=(3.4, 0.3, 7.8)),                  # sliding leaf: slide it on a path
    "hover_car":    dict(size=(2.6, 5.8, 2.4)),                  # flying car, front +y: fly it on a path (z up)
    "cell_bars":    dict(size=(9.0, 0.4, 9.0)),
    "cage_door":    dict(size=(4.2, 0.3, 7.6)),                  # hinge at x 0, spans x 0..4; path yaw 100 = open
    "watering_can": dict(size=(0.9, 1.6, 1.1), hand=True),
    "chandelier":   dict(size=(7.4, 7.4, 7.4)),                  # hangs DOWN from its origin: pos z = ceiling height
    "chandelier_off": dict(size=(7.4, 7.4, 7.4)),                # the same, candles out
    "full_moon":    dict(size=(2.0, 2.0, 2.0)),                  # a glowing moon to scale up and hang in the sky
    # fork review round 2 (2026-12-25): wwrzky568t-boop, ypv6wbr4mt-a11y, negro0935
    "glow_eyes":    dict(size=(0.5, 0.15, 0.3), face=True),     # worn on the face: verb "wear"; ":red", ":one"
    "cell_door":    dict(size=(3.8, 0.4, 7.6)),                  # sliding barred door (prison); see-through
    "giant_key":    dict(size=(4.6, 3.0, 2.4)),                  # turns about its root (path pitch)
    "key_stand":    dict(size=(4.4, 2.4, 5.4)),
    "candy_cane":   dict(size=(1.0, 0.3, 2.2), hand=True),
    "sack":         dict(size=(2.6, 2.2, 3.2), hand=True),
    "lights_string": dict(size=(12.5, 0.5, 1.4)),                # a glowing garland
    "gingerbread":  dict(size=(1.3, 0.15, 1.35), hand=True),
    "gingerbread_burnt": dict(size=(1.3, 0.15, 1.35), hand=True),
    "snow_globe":   dict(size=(1.1, 1.1, 1.5), hand=True),
    "snow_globe_shaken": dict(size=(1.1, 1.1, 1.5), hand=True),  # the same, a blizzard inside
    # fork review round 2, batch 5: Mauuuu111, philmmmm-maker, arnavbisht1115-cmyk, pearbearr, negro0935
    "police_car":   dict(size=(6.0, 13.2, 5.0)),                 # nose to +y, a glowing light bar
    "police_radio": dict(size=(1.5, 0.9, 4.5), hand=True),
    "window_broken": dict(size=(7.0, 0.6, 8.5)),                 # a wall panel with a smashed pane, shards
    "rain_cloud":   dict(size=(4.0, 2.4, 2.4)),                  # base at z 0; the rain hangs 4.6 below it
    "umbrella":     dict(size=(3.8, 3.8, 4.1), hand=True, grip=(0.0, -0.3, -1.7)),
    "red_door":     dict(size=(4.4, 0.55, 6.2)),
    "server_screen": dict(size=(4.0, 1.0, 3.9)),
    "clock_hand_min": dict(size=(0.4, 1.1, 7.9)),                # turns about its root (path pitch)
    "clock_hand_hr": dict(size=(0.4, 1.9, 5.8)),
    "light_switch": dict(size=(1.1, 0.5, 1.6)),                  # z = its centre; on a back wall
    "light_switch_off": dict(size=(1.1, 0.5, 1.6)),
})
HAND = {k for k, v in PROPS.items() if v.get("hand")}
# See-through props: glass, bars. The shot check looks through them instead of calling them a wall in front of the
# subject (negro0935's and torreslarry242-spec's forks). A plan prop can say "clear": true too.
CLEAR = {"glass_door", "cell_bars", "cage_door", "cell_door"}

# Furniture tops per set: name -> (x0, y0, x1, y1, z). A prop "on" one gets z = top and x/y clamped inside.
SURFACES = {
    "dining_room": {"dining_table": (-10.0, -8.4, 10.0, -3.6, 3.05)},
    "dining_room_thanksgiving": {"dining_table": (-10.0, -8.4, 10.0, -3.6, 3.05)},
    "dining_room_christmas": {"dining_table": (-10.0, -8.4, 10.0, -3.6, 3.11)},
    "dining_room_christmas_open": {"dining_table": (-10.0, -8.4, 10.0, -3.6, 3.11)},
    "kitchen": {"island": (-2.8, -3.4, 2.8, -0.6, 3.3), "counter": (-6.0, -8.7, 6.0, -7.3, 3.3)},
    "bedroom": {"desk": (8.7, -0.5, 11.6, 5.3, 3.15), "bed": (-11.4, -8.0, -5.4, 2.0, 2.5)},
    "bedroom_classic": {"desk": (8.7, -0.5, 11.6, 5.3, 3.15), "bed": (-11.4, -8.0, -5.4, 2.0, 2.5)},
    "cafeteria": {"caf_table_l": (-26.0, 3.8, -17.0, 6.2, 3.1), "caf_table_r": (17.0, 3.8, 26.0, 6.2, 3.1)},
    "map_room": {"desk": (-4.0, -4.4, 4.0, -1.6, 3.1)},
    "living_room_stairs": {"coffee_table": (5.8, -5.8, 10.2, -3.8, 1.4)},       # risstxx8-hue's fork
    "classroom_desks": {"teacher_desk": (6.7, 6.0, 12.3, 8.4, 3.05)},
    "party": {"party_table": (-5.6, -9.9, 5.6, -7.1, 3.05)},   # cake at x 0, pizza boxes at x -3.4 / 3.6
}
SURFACES["kitchen_doorway"] = SURFACES["kitchen"]       # sets track: the kitchen variant


# Seats per set: name -> (x, y, yaw, h). yaw = the way the sitter faces (0 = toward the camera side +y).
SEATS = {
    "dining_room": {"chair%d" % (i + 1): (x, -10.0, 0.0, 1.55) for i, x in enumerate((-8, -4, 0, 4, 8))},
    "dining_room_thanksgiving": {"chair%d" % (i + 1): (x, -10.0, 0.0, 1.55) for i, x in enumerate((-8, -4, 0, 4, 8))},
    "dining_room_christmas": {"chair%d" % (i + 1): (x, -10.0, 0.0, 1.55) for i, x in enumerate((6.5, 0.5, -6.0))},
    "dining_room_christmas_open": {"chair%d" % (i + 1): (x, -10.0, 0.0, 1.55) for i, x in enumerate((6.5, 0.5, -6.0))},
    # benches: render/sets_school.py park_bench_box, seat top 1.75 (+ the 0.16 sidewalk on school_front)
    "park": {"bench%d" % (i + 1): (x, -4.6, 0.0, 1.75) for i, x in enumerate((-22.0, -6.0, 10.0, 34.0))},
    "school_front": {"bench": (30.0, 3.9, 0.0, 1.91)},
    "bedroom": {"bed": (-5.9, -3.0, -90.0, 2.5)},
    "bedroom_classic": {"bed": (-5.9, -3.0, -90.0, 2.5)},
    "leo_room": {"bed": (-5.75, -6.4, -60.0, 2.0)},          # the side of Leo's bed (bed_bare at (-8, -6.4), yaw 90)
    "map_room": {"chair": (0.0, -6.4, 0.0, 1.6)},
    "cabin": {"stool": (0.0, -2.6, 0.0, 1.5)},                                 # samjennings975-oss's fork
    "classroom_desks": {"desk%d" % (i + 1): (x, y, 0.0, 1.55)                 # risstxx8-hue's fork
                        for i, (y, x) in enumerate((y, x) for y in (-2.8, -7.8) for x in (-11.0, -5.5, 5.5, 11.0))},
    "living_room_stairs": {"sofa%d" % (i + 1): (x, -9.1, 0.0, 2.0) for i, x in enumerate((5.4, 8.0, 10.6))},
    # town_hall: pews facing the stage (-y); rows 1-4 front to back, a = aisle seat, b = wall seat (5.5 apart: a
    # seated person is ~5 wide, knees and arms); L = +x (screen-left)
    "town_hall": {"pew%d%s%s" % (r + 1, side, seat): (sx * (3.7 + j * 5.5), y + 0.35, 180.0, 1.5)
                  for r, y in enumerate((-4.0, 0.5, 5.0, 9.5))
                  for side, sx in (("L", 1), ("R", -1))
                  for j, seat in enumerate("ab")},
}
SWING_SEATS = ((-2.2, 0.0), (2.2, 0.0))       # seat offsets inside a swing_set prop; seat top 1.66


def seat(set_name, name, props=()):
    """-> dict(x, y, yaw, h) for a named seat in the set, or "swing1"/"swing2" on a swing_set prop in the beat."""
    import math
    if name.startswith("swing"):
        k = int(name[5:] or 1) - 1
        for p in props:
            if p.get("prop") == "swing_set":
                sc = p.get("scale", 1.0) or 1.0              # a scaled swing set moves its seats too (the idea
                ox, oy = SWING_SEATS[k][0] * sc, SWING_SEATS[k][1] * sc   # from philmmmm-maker's / Ricky-001-2's forks)
                c, s = math.cos(math.radians(p.get("yaw", 0))), math.sin(math.radians(p.get("yaw", 0)))
                x, y = p["pos"][0] + ox * c - oy * s, p["pos"][1] + ox * s + oy * c
                return dict(x=x, y=y, yaw=p.get("yaw", 0), h=1.66 * sc)
        raise ValueError("sit on %r: the beat has no swing_set prop" % name)
    x, y, yaw, h = SEATS[set_name][name]
    return dict(x=x, y=y, yaw=yaw, h=h)


def grip(name):
    """-> (loc, rot_deg) of a held item in the right arm's space (arm local -z runs shoulder -> fist, arm local +y
    = world up when the arm points forward)."""
    info = PROPS.get(base(name), {})
    sx, sy, sz = info.get("size", (0.5, 0.5, 0.5))
    loc = info.get("grip", (0.0, -sz * 0.5 + 0.25, -1.6 - max(0.0, sy / 2 - 0.35)))
    return loc, info.get("hold_rot", (-90.0, 0.0, 0.0))


def base(name):
    """"house_clock:mantel:7:40" -> "house_clock:mantel" if that has its own entry, else "house_clock"."""
    parts = [p for p in name.split(":") if not p.isdigit()]
    for o in parts[1:]:
        if parts[0] + ":" + o in PROPS:
            return parts[0] + ":" + o
    return parts[0]


def size(name):
    return PROPS[base(name)]["size"]


def place_on(set_name, on, x=None, y=None):
    """-> (x, y, z) on top of furniture `on` in `set_name` (x/y default to its middle, clamped inside)."""
    x0, y0, x1, y1, z = SURFACES[set_name][on]
    x = (x0 + x1) / 2 if x is None else min(max(x, x0 + 0.5), x1 - 0.5)
    y = (y0 + y1) / 2 if y is None else min(max(y, y0 + 0.5), y1 - 0.5)
    return x, y, z
