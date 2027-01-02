# Credits

Town Story Engine is open source (MIT, see [LICENSE](LICENSE)). Many people have forked it and built their own
pieces. When one of those pieces is good, we bring it over: we read it and test it, and usually rewrite it to fit
this repo. This page says where each piece came from. The commit that brought it in says the same, in more detail.

Thank you to everyone below.

## Where this project comes from

- **[CocajolaOffical/town-story-engine](https://github.com/CocajolaOffical/town-story-engine)**: the original
  project this repo is a fork of (MIT).
  - Pull request #3: over-the-shoulder shots in `plan.json`, without its comic style (`c0cf70c`, fixed in
    `b3c9b71`).

## Community forks

Every fork below is MIT, like this repo. "Rewritten" means the idea came from the fork but the code here is new.
"Ported" means the fork's code was adapted.

| Fork | What came over | Commits |
|---|---|---|
| [Adria418](https://github.com/Adria418/town-story-engine) | `drive` (an open-top car with everyone seated in it); `fade` / `unfade`, `grey` / `color` and the beat key `world_grey`; real park benches, picnic tables, school windows and table legs. All rebuilt by hand, not merged. The `"overgrown"` maze (ivy, creepers, flowers, litter, richer stone; opt-in) and `"claw_marks"`. `stone` in ice (rebuilt on our stone material). | `627a498`, `d2998a5`, `e311506`, `819d17c2`, `6fdc329d` |
| [anthonyFalter](https://github.com/anthonyFalter/town-story-engine) | Captions that shrink to fit, gold / red highlight words and clearing in long pauses; the beat keys `faces`, `lying`, `elevated` and `avatars`; no music (`music_db` `"off"`). All rewritten to fit ours. | `bdae655`, `0f17d45`, `801b5b9`, `7f2c503` |
| [ashely-cope](https://github.com/ashely-cope/town-story-engine) | The Sleepover kit (`snore` with Zzz, `pour`, `pull`, leaf blower); removing the empty voice file when the Microsoft voice fails. | `3362af6`, `acea66e` |
| [awesomarcus-web](https://github.com/awesomarcus-web/town-story-engine) | The script skill's stronger hook rules, the "but / therefore" rule, and filling the user's blanks with a callback gag. | `1c72668` |
| [deividolivera219-tech](https://github.com/deividolivera219-tech/town-story-engine) | The body kit (`buff`, `thin`, `pants_down`, abs, balloons, `rip`, `float_away`); the `party`, `bakery_street` and `elevator` sets with four props; 10 synth sounds (`zap`, `powerdown`, `boom`, `crickets`, `puf`, `coin`, `camera`, `applause`, `freada`, `roar`); rendering only chosen frames with `--pick`. | `0cd451a`, `c3d800e`, `3cd8efc`, `5b892af` |
| [fejelude](https://github.com/fejelude/town-story-engine-codex) | Render tools read a clip's `plan.json` instead of running its `story.py`; renders fail on a crash exit code; safe video names (`safe_paths.py`); no silent switch to an online voice and no surprise Kokoro download; no `sudo` or pip self-upgrade in `setup_check.py --fix`; the `.gitignore` entries; SECURITY.md. Rewritten to fit ours. | `6f670b3` |
| [IpYosh](https://github.com/IpYosh/town-story-engine) | Tracking shots (`"track"` with a `"reveal"` up to a face) and the verb `watch` (`camera/tracking.py`, adapted); `"life": "auto"` (extras whose route would bump the cast are left out) and extras never copying a story character's avatar; the cat creature (redrawn in our style); `bald` and the clippers prop (reworked as beat windows); two-pass loudness without the compressor (`"loudness": "dynamic"`, opt-in). | `c18e646` |
| [kimcm86](https://github.com/kimcm86/town-story-engine) | Snow and rain (the beat key `"fx"`); `final --fast`; `verify` (a check of the out.mp4 file); the free Microsoft voice working through `HTTPS_PROXY`; the mixer stopping when a video has word timings but no voice file (`NO_VOICE=1` to allow it); `voice --fit` (a new voice fitted to a staged video's word times, rewritten from their Kokoro-only `fit_voice.py` for every voice) and the `"say"` name respellings. Kim was also the inspiration for the dashboard's Studio, the pixel-art office (our own build), and for its doorways (Kim's office drew a door at the top and bottom of each middle room; ours open as people walk through). Slow turns and turning on steps (`turn` `"dur"` / `"steps"`); the beat keys `"sun_az"` and `"dof"`. | `55a3532`, `1214ae1`, `847f656`, `f3074ad`, `cafc2d2`, `c8b18988`, `35392b7d`, `434e09ee`, `3c285d4a`, `e32a676b` |
| [mo10salih-ops](https://github.com/mo10salih-ops/town-story-engine) | The `cash` and `money_pile` props and the money picture words. The `swap` verb (rewritten). | `063a0ef`, `3c285d4a` |
| [oneraid](https://github.com/oneraid/town-story-engine) | The `roblox-animation-skill` (premise, story bible, script critique, camera direction, storyboard; we kept the English references and its Town Story bridge); the `city_alley`, `classroom`, `hilltop` and `small_island` sets. Ported. | `f51418c` |
| [sahilstha0007](https://github.com/sahilstha0007/town-story-engine) | The Fight kit (`punch`, high `kick`, `guard`, `dodge`, `block`, `stagger`, `knockback`, `double_take`; ported and retuned for R6); auras (ported, with a facing fix); swing smears and ground cracks (rewritten); the `golden` look (its sun numbers, retuned); the music dip before a big hit and the per-beat render cache (rewritten). | `661f687`, `5a4627e`, `f7185cc`, `70caed1` |
| [Taher640](https://github.com/Taher640/town-story-engine) | No render while `check` fails (and none with missing frames); automatic shots that skip an angle `check` would fail; an error for a beat with no set; picture-check fixes (night sets, flying props, `ignore_phrases`); the `gem`, `treasure_chest`, `school_desk`, `envelope` and `silver_key` props; centred prop shots with `"aim"`. Rewritten to fit ours. | `29e3c4d` |
| [xuz24](https://github.com/xuz24/town-story-engine) | `make_video.py draft` (the whole video at 180x320 in a minute or two); `preview` obeying `--jobs` / `render_jobs`; the `wave` verb's `"cycles"`; the audit note that an automatic close-up showed the first cast member, not whoever is acting. | `a045404` |
| [davidhagan3211-stack](https://github.com/davidhagan3211-stack/town-story-engine) | The hair kit (single curly hairs, `shave` with flying clumps); the `reappear`, `upturned` and `boom` verbs; party and park props (balloons, cake, scissors, fence panel, balcony, toy car, park bench); the `storm` look; grouped 2-4 word captions as an option; the ideas for a person-turned-monster creature and a living-shadow avatar (both rebuilt in our own look). | `d068aa5` |
| [noahchowdhury963-hue](https://github.com/noahchowdhury963-hue/town-story-engine) | The low-poly fire kit (`fire` verb, fire pits, rings, building fire, fireballs, candles); promise lights (`orb` verb, `burst` effect, `gold` look, `sky_lights`); the `size` verb; chatting groups and `life_min` for a busy town; the smooth animation profile and big walk; `face_set` / `face_rest`; the watermark option; the `town_square` and `clock_top` sets; props (closed pizza box, clock face and hand, birdseed, stopwatch, backpack, duck night light, poster); `tools/import_obj_avatars.py`. | `c298c2f` |
| [risstxx8-hue](https://github.com/risstxx8-hue/town-story-engine) | The `city_street`, `living_room_stairs` and `classroom_desks` sets; per-shot camera feel (`drift`, `orbit`, `orbit_drift`, `pan`) and `plan_camfeel.py`; the `caps_top` and `lower_mid` captions; the `rich` grade; the voice `clear` EQ and `tape_voice.py`; `music_gen.py`; picture words for the new sets. The punch-up pass (`make_video.py punchup`, rewritten for our faces, poses and shot vocabulary, with every new shot tried against check's camera rules). | `130e557`, `f36e320` |
| [samjennings975-oss](https://github.com/samjennings975-oss/town-story-engine) | The fish (`fish` creature, rods, hand fish; `river` and `underwater` sets, `underwater` look); the living drawings (`doodles.py`: doodle dog, stick men, dragon, potato cat; the `erase` verb; sketchbook, pencil, eraser, drawings, cartoon school and rubble, giant pencil and eraser, puddle props; `school_yard`, `paper_world`, `void_black` sets); the winter kit (the donkey and `donkey_moves.py`, `skate` and `laugh` verbs, beat `outfit`, boots and skates, `frozen_lake`, `lake_shore`, `snow_village` and `cabin` sets and looks); beat `lead`, creature `talk` windows, `pigeon:hat`, six sounds, faster caption drawing, the `gpu_backend` setting; `tools/stills.py`; the beat key `"caption_y"` and caption shadows blurred only around the words (ported). | `74e07d8`, `ea5eccf`, `9f7636e3`, `ffa5a520` |
| [RollyPanda](https://github.com/RollyPanda/town-story-engine) | The `stable_background` plan option; the export fix (no `-shortest`, `+faststart`); the ribbed crew collar, cuff width and `paint_atlas(meshes=)` in `rbx/outfit.py`; spotting the missing font licences; review and face notes in `my-notes/staging-issues.md`. | `87e0192`, `f7ca74c` |
| [yashhhh200](https://github.com/yashhhh200/town-story-engine) | The `musicbox` music mode (their creepy music-box loop, rebuilt in numpy); the idea for the `caption_color` option (rewritten). | `aee6e21` |
| [ypv6wbr4mt-a11y](https://github.com/ypv6wbr4mt-a11y/town-story-engine) | The clip check for things going through things (`clip_scan.py`, `clip_check.py`), picking renders up after a crash, the `give` fix, `kneel`, one-way lanes and beat `seed`, fades, light shows, confetti, 7 looks and the night-sky options, 21 props, 5 creatures and `:shadow`, the `coins` sound, ElevenLabs stability / style, the extra last checks. Round 2: `freeze` / `unfreeze` and the beat key `"frozen"` (rewritten on our stone kit). Props that grow or shrink checked at their size. The `clock_room`, `tower_stairs`, `stranger_den`, `xmas_home` and `xmas_town` sets and the `tower` and `xmas_night` looks. The `giant_key`, `key_stand` and `lights_string` props; the idea for `glow_eyes`. | `7e9cb99`, `9546bf7`, `3c285d4a`, `2804a90b`, `5fffe4ce`, `620ab1ce` |
| [blackkingdom204-eng](https://github.com/blackkingdom204-eng/town-story-engine) | The camera rule behind `check`'s angle-repeat warning (written fresh; their engine is three.js). The ideas for 13 extra synth sound effects (#16); the audio recipes are original. | `86fd774` |
| [torreslarry242-spec](https://github.com/torreslarry242-spec/town-story-engine) | A failed voice's half-written file is removed before the next voice is tried, and `voice` ignores a leftover file under 2 KB (ported). `drop` landing on the feet and fall puffs that follow `"scales"` (rewritten). See-through props that never block a shot. The `snow_street`, `xmas_living`, `xmas_square`, `fogfloor` and `treetops` sets and the `fog` and `fogfloor` looks. | `6d4a170e`, `3c285d4a`, `2804a90b`, `5fffe4ce` |
| [seiussfy3](https://github.com/seiussfy3/town-story-engine) | Floor holes keep the same shape in every Blender process (`crc32` instead of Python's salted `hash()`); waiting and trying again, up to 30 minutes, when Blender can't start drawing after the PC slept (rewritten into `bounce/run.py`). The `"raised"` shot height. The CUT warning for a body half out of frame and `check --continuity` (rewritten, cut down to what our engine has). | `c0680b1a`, `65aa58f0`, `e32a676b`, `2804a90b` |
| [tfburgosamador-spec](https://github.com/tfburgosamador-spec/town-story-engine) | The EEVEE engine name on Blender 4.2-4.5 (`BLENDER_EEVEE_NEXT`) in the renderer and the thumbnail tool (rewritten as a try / fallback). `pose` with a `"dur"`. | `471ec4f6`, `3c285d4a` |
| [Ricky-001-2](https://github.com/Ricky-001-2/town-story-engine) | `give` turns both people the short way round instead of nearly spinning in a full circle (ported); the idea for the plan's `"hook"` banner (rewritten on our caption layout). The ElevenLabs model setting `"elevenlabs_model"`. The `snowman` and `dog:talk` / `dog:#hex`; the idea for swing seats that follow the swing's scale. | `5d32e2bc`, `c2a09c73`, `9769686f`, `7d903ae9`, `e62f17c1` |
| [arnavbisht1115-cmyk](https://github.com/arnavbisht1115-cmyk/town-story-engine) | The idea for the beat fx `"glitch"` with its camera hit (rewritten in `core/fx.py` and `tools/post.py`). The `red_door`, `server_screen` and `stone` props. | `132072fc`, `2ac7a49d` |
| [renzovisser069](https://github.com/renzovisser069/town-story-engine) | The idea for a pop when a prop appears mid-shot, as the opt-in `"prop_pops"` (rewritten; their sound files were left out). | `ba2d77b2` |
| [Mauuuu111](https://github.com/Mauuuu111/town-story-engine) | The `sidestep` verb (ported, with real position keys). The second pair of arms and its rider (their `arms4`, ported as `extra_arms`). The `police_car` and `police_radio` props. | `3c285d4a`, `4caa882b`, `2ac7a49d` |
| [pearbearr](https://github.com/pearbearr/town-story-engine) | The idea for `tremble` (rewritten as a verb for people; theirs shook creatures). The `clock_hand_min` and `clock_hand_hr` props. The ice bursts (`frost` / `shatter`) and the synthesized ice sounds for freezing and thawing. | `3c285d4a`, `2ac7a49d`, `324ec5ad` |
| [wwrzky568t-boop](https://github.com/wwrzky568t-boop/town-story-engine) | The `bow` and `strain` poses; the school bus's `"bus_y"` lane and `"bus_speed"`. The `prison` set. The `cell_door`, `candy_cane` and `sack` props. | `3c285d4a`, `e32a676b`, `5fffe4ce`, `620ab1ce` |
| [kietsmall161203-arch](https://github.com/kietsmall161203-arch/town-story-engine) | Followers changing face on a cue (`"face_at"`, `"face_step"`). The plan's `"fps"`; Baloo 2 for caption letters Fredoka lacks; no EDGE for someone under the floor. The `apartment_hall`, `apartment_bedroom` and `lantern_plaza` sets and the `full_moon` prop. | `3c285d4a`, `2804a90b`, `0a72af8a`, `1f60f88a`, `5fffe4ce` |
| [robloxclipsvx-sketch](https://github.com/robloxclipsvx-sketch/town-story-engine) | The per-shot `"width"` for group shots. | `e32a676b` |
| [negro0935](https://github.com/negro0935/town-story-engine) | The idea that glass never blocks a shot (rewritten as `propinfo.CLEAR` and the prop key `"clear"`). The `dino_plain` set. The `trex`, `stego`, `longneck` and `ghost` creatures and the snowman's melt; the `gingerbread` and `snow_globe` props. The `light_switch` props and head flames (`flame`, `flicker`, `hat_off` / `hat_on`). | `2804a90b`, `5fffe4ce`, `7d903ae9`, `620ab1ce`, `2ac7a49d`, `a5a3af73`, `4387b09a` |
| [relaxdosevl1](https://github.com/relaxdosevl1/town-story-engine) | The empty dark mirror, as the opt-in `"mirror": "dark"` (ported). | `8b84cbf6` |
| [jukez625](https://github.com/jukez625/town-story-engine) | `bleep.py`, a bleep over starred words (rewritten). | `34dab92a` |
| [janivalajit-tech](https://github.com/janivalajit-tech/town-story-engine) | The `library` set and look. | `5fffe4ce` |
| [geromejose16-hub](https://github.com/geromejose16-hub/town-story-engine) | The `forest_camp` set and the `forest` look. | `5fffe4ce` |
| [philmmmm-maker](https://github.com/philmmmm-maker/town-story-engine) | The `mansion` and `tiny_house` sets. Heart meter signs and shaking signs; the idea for swing seats that follow the swing's scale. The `rain_cloud`, `umbrella` and `window_broken` props. | `5fffe4ce`, `25fe20a5`, `e62f17c1`, `2ac7a49d` |
| bencefullxx-ai (account since deleted) | The idea for a pacing report on our own finished videos (`make_video.py pacing`, rewritten from scratch; the remake skill it came with was left out). | `ce0f3ff`, `af83956` |
| [limyuzhevic](https://github.com/limyuzhevic/Vic-engine) | Finishing every frame in one pass (grade, fades, `clean.mp4`, captions and the contact-sheet tile together, with the sound mix running alongside; rewritten for our fades, signs and hook from their `finish_frames`). | `3fe0d81` |

The first round of fork reviews was finished on 2026-12-23. Some ideas we liked aren't built yet (they're
noted in `bounce/STORY_PIPELINE.md`). A scan that day found about 35 more forks with new work, for a second
round.

## Ideas from other projects

- **`make_video.py scriptcheck`** (`tools/scriptcheck.py`, `9268b44`): the idea of an automatic script checker with
  PASS / WARN / FAIL lines and banned endings comes from
  [in-this-town-story-skill](https://github.com/viewgum/in-this-town-story-skill) by ViewGum, licensed
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We found it in sahilstha0007's fork. Changes: written
  fresh in Python on this repo's own script rules; no ViewGum code or text is copied.

- **The measured camera** (`"camera": "measured"`, `STYLES` in `bounce/camera/shots.py`, #2) and the cutting
  pace warning: tuned on the shot measurements from
  [snx-style-skills](https://github.com/Stupi9/snx-style-skills) by Stupi9 (MIT), 1,448 shots of the 20
  most-viewed Roblox-look "In this town" Shorts. We found them in sahilstha0007's fork. Only the numbers are
  used; no code or text is copied.

## Sounds, pictures, fonts and voices

These aren't from forks. Their own licence notes are in:

- [`assets/sfx/LICENSES.md`](assets/sfx/LICENSES.md): sound effects (Kenney, CC0; BigSoundBank).
- [`assets/textures/LICENSES.md`](assets/textures/LICENSES.md): ground textures (ambientCG, CC0).
- The "License" section of the [README](README.md): Roblox avatar items and models, and the fonts (Fredoka and
  Montserrat, SIL Open Font License).

## Adding to this page

When you bring something in from a fork or another project, add a row here in the same commit. Give the fork's
link, what came over, whether it was ported or rewritten, and the commit. When a piece is removed later, take it
off this page in the commit that removes it. Leave out anything that copies someone
else's characters, story or art, and anyone based on a real person: a fork's licence only covers what its author
made.
