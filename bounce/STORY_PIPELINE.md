# Story pipeline: script to finished "In this world" Short (bounce engine)

This is the template every new video follows. The smallest complete example is `examples/demo/` (script.txt +
plan.json); `python make_video.py demo` renders it. The steps are:

1. Script.
2. Voice + timings.
3. `story.py` (segments).
4. Preview.
5. Fix.
6. Final.
7. Post.

## 0. What every video needs (fixed decisions)

| area | rule |
|---|---|
| animation | Potemer-style spring animation (STYLE.md, ENGINE.md, BOUNCE_ANIMATION_GUIDE.md). Never compromise it. |
| cuts | A cut or camera change at least every 3 s. Hard cuts. A whoosh only when the place changes. |
| scenes | **Every line happens in the place the script names.** School → hallway with lockers and kids. Walking to school → sidewalk with the school behind and a bus passing. Cafeteria → counter, trays, lunch lady. "In the mirror" → bedroom with a real mirror. |
| fullness | Backgrounds are never empty. Extras walk the lanes and stand in groups (moves/crowd.py), set dressing fills every angle. Skip extras only where it makes no sense (alone in a bedroom, at night). |
| captions | ONE word at a time, lowercase. Fredoka Bold, white, thick black outline, soft shadow, pop-in. Cap height 34/540 of the width, baseline 61 % down. No speech bubbles. A word too wide for the frame shrinks to fit. In a pause of over 0.5 s the word clears 0.35 s after it's said. Plan top level `"highlights": {"gold": ["never"], "red": ["mom"]}`: those words in CAPITALS, a size up, gold / red (use it for the rule word and the twist, not every line). Option (from davidhagan3211-stack's fork): `"captions": "group"` in plan.json (or settings.json for every video) shows 2-4 word phrases instead (the word being said in yellow, breaks at punctuation and pauses); one-word stays the default. |
| colour | Vivid but not crunchy: `tools/grade.py` preset `vivid` (v2: slightly brighter, less contrast/saturation than v1). Applied to every frame in post. |
| music | Instrumental only: no sung words. Check a downloaded track with faster-whisper and cut around any vocals. Bed 21 dB under the voice, ducked under speech. Other levels or **no music**: plan top level `"music_db": "off"` (or a number), `make_video.py final <name> --music-db off`, or `"music_db"` in settings.json for every video (the flag wins, then the plan, then the setting). Which music: `"music"` in plan.json or settings.json (Settings -> Music): `"library"` (default: a track from assets/music), `"bed"` (the soft built-in synth), `"upbeat"` (music_gen.py made to the video's length), `"off"`, or a track's path; the video's own audio/music.* always wins (assets/music/README.md). Loudness: `"loudness": "dynamic"` (plan or settings.json, or `--loudness dynamic` on preview / final / post) drops the compressor and runs loudnorm in two passes (-13.8 LUFS, LRA 11), so a whisper stays quiet and a shout stays loud; the default `"standard"` is compressed and even. On narrator-only videos it changes almost nothing (measured 2026-12-23: LRA 1-3 either way, and loudnorm falls back from linear because the sound effects' peaks are too high): it's for videos with whispered and shouted lines. |
| sound | Foley on everything visible: footsteps per surface, body falls, cloth, landings. Story accents (sparkle, ding, boing) on the beats. Quality samples only (assets/sfx). **No ambience beds** (street/hallway/park noise reads as hiss): `story_render.py` leaves them out unless `--ambience` is passed. |
| voice | `python make_video.py voice <name>` makes it from script.txt with the voice in settings.json (free Microsoft voice by default; Kokoro offline; ElevenLabs with a key). A recording at `audio/vo_raw.mp3` always wins. |

## 0b. The hook: motion from frame 1 (rule 2026-11-18)

The first 1-2 s must show the rule happening AND be full of motion: the first frames are what stops the swipe.
- The line's action is visible in the first frames, not after a setup (no standing, no slow push-in on a still person).
- Something big and fast happens immediately, and it is **this story's own action** (rule 2026-11-19):
  - Design the hook from the premise. Ask: what is the most eye-catching moment of THIS rule firing? Show that.
    "Every photo makes you fall 10 feet" -> a flash goes off and the kid drops out of frame mid-pose.
    "Followers follow you" -> a flood of kids pours around a corner behind one boy.
  - It does NOT have to be someone running at or past the camera. That is one option among many and must not
    become the default. Don't repeat the previous video's hook action.
  - Other kinds of action: a fall or launch, a transformation at its peak, a crowd surging, an object crashing in,
    a reaction chain (one thing knocks over the next), a sudden reveal, a slam, a collision, a counter exploding.
    Start mid-action at its peak.
  - The test: with the sound off, does the first second make someone stop scrolling, AND hint at the rule?
- Use the strongest camera energy here: a low wide with the action crossing frame, a `kick`/`punch` on the impact,
  a whip or fast follow. One cut inside the first 1.5 s is fine; three static shots are not.
- Sound lands with it from frame 1 (whoosh, impact, sparkle on the rule), on top of the first spoken words.
- Check: export frames 1-12 of the hook segment as a strip. If any of the first 6 frames looks like a still photo,
  restage the hook.

## 0c. Viral hooks: how to design the first 2 seconds

The hook is the most important part of the video. It must stop the swipe in the first frames.

1. **Show the rule's payoff, not its setup.** Start at the most visual moment of the premise, the one that makes
   a viewer think "wait, what?". For example, if the rule were "you earn a coin per step": a kid sprints with
   coins spraying out behind him. (Example only; don't reuse.) **Every video gets its own hook action, invented
   from its premise. Never default to "character runs into or past the camera"; vary it from video to video.**
2. **Motion fills the frame within 6 frames.** Whatever action fits this premise: a fall, a launch, a crowd
   surge, a transformation in progress, a crash, a chain reaction, a reveal. Plus a camera hit on the peak (kick
   or punch).
3. **Close and tight.** Medium or close framing, a low or wide angle with depth, the subject big in frame. No
   establishing wides.
4. **Sound on frame 1.** A whoosh, impact or sparkle under the first spoken words.
5. **It connects instantly.** The action IS the rule from the first sentence, so the narration and the picture
   say the same thing within 1 s.
6. **Fast.** At least two cuts or one continuous fast move in the first 2.5 s. Nothing holds still.

In plan.json, the first beat starts its main action at "w0", in frame and close to the camera. `make_video.py check`
passes the hook if, in the first second, a person moves 2.5+ studs from where they started (run, fall, launch,
crowd surge), a moving prop with a `path` travels 2.5+ studs (crash, thrown object, vehicle), or a body changes
size (girth 0.3+). Otherwise it fails the hook and prints what it measured.

## 0d. Making and keeping new sets

When no set in `core/setinfo.py` or `render/setlib/*.json` fits the line's place, build one:

1. Create `render/setlib/<name>.py` with `build(rng, lk)`. Use the helpers from `sets.py` and `sets_school.py`:
   - `Batch` boxes;
   - `grass_mat` / `concrete_mat` / `asphalt_mat` and `checker_mat`;
   - `text`, `place(model_id, ..., occ=True)` for free-standing props;
   - `cutaway(...)` for indoor walls;
   - `school_bus`.
   Model `render/setlib/north_pole.py` on these. Actors stand around the origin and the camera comes from +y: keep
   that side clear.
2. Write `render/setlib/<name>.json` with use, look, surface, stage, lanes and spots (copy `north_pole.json`).
3. Check every catalogue model with `tools/model_preview.py` before using it, since many are broken.
4. Run `SET=<name> python bounce/run.py bounce/scenes/settest.py --sheet-only --out <tmp>` and look at the 6
   stills: full background, no camera inside props, no empty sky or void.
5. Keep it. It is now in the catalogue for every future video.

Saved sets: `north_pole` (Santa's Workshop, snow, tree, sleigh, reindeer), `pier` (a long pier over open water; see
"Pier kit"). `city_street`, `living_room_stairs` and `classroom_desks` (from risstxx8-hue's fork): see
"City street, a house with stairs..." near the end.

Ported from deividolivera219-tech's fork (2026-12-22):
- `party`: a backyard birthday party. The party table is behind the actors at y -8.5 (`"on": "party_table"`, top
  z 3.05) with a birthday cake and pizza boxes, a PARTY! banner on the fence, bunting, balloon bunches, gifts and a
  speaker. The house on screen-left is a cutaway and the table an occluder, so reverse and wide shots stay clear.
- `bakery_street`: a sunny shop street. Actors on a wide sidewalk, the BAKERY with bread in the window behind them,
  colourful shops either side (the row is a cutaway at y -9), lamps on the curb, the road and houses on the camera side.
- `elevator`: inside a 13 x 12 steel lift car. Closed doors and a floor display on the back wall, the button panel on
  the screen-right wall, handrails, a ceiling light. Every wall is a cutaway.
- Props with them: `bakery_oven` (steel deck oven, glowing door, loaves on top), `tree_roots` (a tree whose roots
  and dirt clump hang below z 0, for pulling one out of the ground), `grape` (hand) and `iv_stand` (hospital drip).
  Picture words: these sets and props also count for oven, street/road/sidewalk, tree and cake.

## 0e. Characters

`python make_video.py cast` lists every character (picture: `assets/cast_lineup.jpg`). 34 come bundled, in real
catalogue clothing:
- **Kids:** red (Leo), mia, jax, nora, theo, zoe, ben, kai, lily, remy, tess, skye, rosa, milo, ivy, dex, yura.
- **Adults:** mom, dad, teacher, principal, lunchlady, mayor, grandma, doctor, fogg, gary, pizza_guy, coach.
- **Christmas:** santa, mrsclaus, and the elves pip and holly.
- **Special:** shadow, a living see-through silhouette (see "Avatar `shadow`" below).

Need an outfit change (pajamas, a raincoat) or a one-off for your story? Make it with `new_character.py`
(`--like <name>` keeps the face and body, see CHARACTERS.md).

To add a character: `python new_character.py` (see CHARACTERS.md).

## 1. Script

Use the `roblox-story-scripts` skill. In the script's beat table, name the **place** of every beat. The place
decides the set (section 3).

## 2. Voice and timings

```
python make_video.py voice <name> --target <seconds>
```

This makes `audio/vo_raw.*` (if there is none yet), tightens pauses, speeds the voice to the target length and force-aligns every word into `timings.json`.

## 3. Staging: `plan.json` (automatic) or a hand-written `story.py`

The normal path is `plan.json`: per beat, give the line, the set, the marks and the actions. `bounce/tools/plan_story.py` turns it into segments, with automatic shots, extras, a bus and sound. Its docstring is the format reference. Hand-write `story.py` only for something the verbs can't do.

### Segments on sets

`SEGMENTS = [(name, t0, t1, set_name, builder), ...]`. Each segment is one place and one beat group (0.9-8 s),
built fresh: actors, moves, shots and extras. Times in builders are absolute video seconds; `L(t)` makes them local.

### Sets (render/sets.py + render/sets_school.py; metadata in core/setinfo.py)

| set | use it for | surface | ambience |
|---|---|---|---|
| `school_hall` | inside school, lockers, between classes, running, fire drill | tile | hallway murmur |
| `school_hall_night` | same hallway after hours (lights off, moonlight, exit signs) | tile | hallway murmur |
| `cafeteria` | lunch, lunch lady, food | tile | hallway murmur |
| `school_front` | walking to school, sidewalk, bus, outside the school, street | concrete | street |
| `driveway` | home: house, front yard, driveway, mornings, family | concrete/grass | suburb |
| `bedroom` | at home inside, mirror, getting ready, alone | wood/carpet | house |
| `park` | park, playground, weekend | grass/path | park |
| `baseplate` / `baseplate_night` | abstract Roblox world, rule explainers | grass | park / night |

- Coordinates are in studs. Actors stay near the origin, inside `setinfo.get(set)["stage"]`. The default camera sits
  on the +y side.
- In `school_front` the road and the school are behind the actors (−y). In `school_hall` the hallway runs along x,
  with lockers at y = ±7.7.
- Indoor sets cut away any wall the camera is behind, so every shot angle works inside.

### Background life (moves/crowd.py)

```python
life(S, walkers=4, groups=2, seed=11, keep_out=(x0, y0, x1, y1))   # helper in story.py
crowd.walkers(S, 0, S.duration, n=8, gait="scurry", speed=7.0)     # fire drill
```

- Walkers use the set's lanes. Front-lane walkers start away from the action and walk away from it, so they never
  block the hero.
- Groups idle at the set's spots: they breathe, look around and gesture.
- Use a different seed per segment.
- Extras never wear the avatar of anyone already in the scene (`avoid=None` default: the scene's non-extras; pass
  `avoid=(...)` to choose). Add the story characters first, then the crowd.
- **`"life": "auto"`** in `plan.json` (a beat, or the whole plan; 2026-12-23, idea from IpYosh's fork): the set's
  usual crowd (4 walkers and 2 groups where it has lanes and spots, nobody where it has none), minus any extra whose
  route would come within ~3 studs of the cast, another extra or a creature (`turkeys`, its size counted) at any
  moment of the beat (`crowd.clear_paths`). Tested over six videos' beats: it drops 10-20% of the extras and none of
  the rest come near anyone. `[walkers, groups]` still sets exact numbers (no clearing); `[0, 0]` = nobody.

### Prop library (real props, 2026-11-19)

Never use a coloured box for an object the line names. Real props live in `render/proplib.py` (geometry: chunky,
bevelled, Roblox-style) and `core/propinfo.py` (sizes, which can be held, furniture surfaces per set).

- Place: `"props": [{"prop": "cookie_jar", "on": "dining_table", "x": 2}]` (sits on the table top) or
  `{"prop": "lamp_broken", "name": "lamp", "pos": [x, y, z], "yaw": 25}`. `name` is the word the line uses.
- Hold: `{"who": "leo", "do": "hold", "item": "controller", "at": "w2", "until": "w9"}` puts it in the right hand
  with the classic Roblox tool hold (arm out front). `"arm": "down"` keeps the arm at the side.
- Frame it: a shot `"on": ["leo", "prop:controller"]` or `"on": "prop:night-lights"`. `check` fails a prop the line
  names that is never clearly in frame (PROP).
- Have: controller, mug, knife, soda, toothbrush, ticket, remote, cookie, pizza_slice, homework, tray (hand);
  lamp, lamp_broken, mud, cookie_jar, plates_broken, plate_stack, pizza_box, nest, night_light, homework_desk,
  console (TV + game), skateboard, bike, swing_set, bleachers, stairs (placed).
- Money (2026-12-23, from mo10salih-ops's fork): `cash` (a fanned, banded stack of green bills: hand) and
  `money_pile` (bills scattered on the floor with two banded stacks). Picture words money / cash / dollar(s) want
  one of them; "rich" also takes a `gold_heap`. On grass the green pile blends in: use it on pavement or a floor.
- Story props (2026-12-23, from Taher640's fork): `gem` (a glowing cyan crystal), `treasure_chest` (gold bands, a
  glowing emblem on its front, local -y), `school_desk` (a desk with its own chair: `{"do": "sit", "on":
  "school_desk"}` seats them on it, legs under the desktop); `envelope` and `silver_key` (hand). Picture words gem /
  crystal / jewel, envelope, treasure, key, desk.
- A shot on a prop alone centres the prop (no head room); `"aim": [x, y, z]` (in the prop's own space, z up from
  its base) centres a detail instead: `{"on": "prop:treasure_chest", "size": "close", "az": 180, "aim": [0, -1.2,
  1.2]}` = the chest's emblem.
- Add one: a builder in proplib.py + a size line in propinfo.py, then check it with
  `HANDS=1 python bounce/run.py bounce/scenes/proptest.py --fps 24 --sheet-only` (hand items) or without HANDS (all).
  To see one from every side, `python bounce/tools/prop_orbit.py prop:<name>[:opts] ...` (also `creature:<name>`)
  writes an 8-view sheet per item to `bounce/out/orbit/`, framed on its measured size whatever the scale.
- Keep props off walls by ~0.8 studs (the wall is thick) and above rugs (z 0.1).

### Using the set: actions (2026-11-19)

Characters use the furniture and do the thing the line says, instead of standing in a line-up:

| verb | plan.json | notes |
|---|---|---|
| sit | `{"do": "sit", "on": "chair3"}` | seats in `core/propinfo.py` SEATS: dining_room / dining_room_thanksgiving chair1-5 (behind the table), park bench1-4, school_front bench, bedroom bed (edge); `"floor"`; `"swing1"`/`"swing2"` on a swing_set prop in the beat (hands go up on the chains) |
| stand | `{"do": "stand"}` | gets up from sitting |
| lie / sleep | `{"do": "sleep", "on": "bed"}` or `{"do": "lie", "x", "y", "z", "yaw"}` | on the back; sleep adds the closed-eye `sleep` face and breathing |
| eat | `{"do": "eat", "item": "cookie", "until": "w9"}` | hand to mouth, repeated |
| ride | `{"do": "ride", "to": [x, y], "until": "w9"}` | pedals a library bike that follows him |
| give | `{"do": "give", "to": "mia", "item": "pizza_slice"}` | they turn to each other, the item changes hands |
| hold | `{"do": "hold", "item": "controller"}` | classic Roblox tool hold (see Prop library) |

Also automatic now: everyone in a beat gets a small always-on drift (no statues between actions), and a held
reaction `pose` relaxes back to rest after ~1.6 s unless the next action comes first (`"keep": true` holds it,
`"hold": s` changes the time). New face: `sleep`. Test them with
`SET=dining_room|bedroom|park python bounce/run.py bounce/scenes/actiontest.py --fps 24 --sheet-only`.

### Moving props

`bus_pass(S, t_mid)` drives a school bus along the road behind the action, with its sound. Any converted Roblox
model can be a prop: `S.props.append(dict(kind="model", id=..., pos=..., yaw=..., path=[(t, x, y, yaw), ...]))`.
Preview models with `python bounce/tools/model_preview.py out.png <id> ...`; the catalogue is in
`assets/models/*/model.json`. For new sets, look for Roblox models first (`python tools/find_models.py "<keyword>"`,
or `python -m rbx.model <id>`), and only build props procedurally when no usable model turns up.

### Sound in the story

Only the accents go in the story: `sfx(S, t, "sparkle" | "ding" | "boing" | "rise" | "thud" | "fire_alarm", gain, dur=None)`.
`fire_alarm` is a 12 s recording, so the mixer (`audio_tools/mix.py` `DEFAULT_LEN`) plays only 3 s of it with a fade
unless `dur` asks for more. In plan.json, a fourth number sets the length: `["fire_alarm", "w3", 0.7, 5.0]`.

Footsteps, falls, landings, cloth, whooshes at place changes and ambience are automatic (`tools/foley.py`). They
come from the baked events (`step`, `impact`, `land`, `takeoff`, `flop`, `up`, `sit`), the surface under each
actor and the distance to the camera.

**Changing the music partway (#99):** a beat's `"music"` changes the music when that beat starts, and it stays
changed until another beat changes it. It takes any value the plan-level `"music"` takes (`library`, `bed`,
`upbeat`, `musicbox`, `off`, a track's path). Use it when the story turns: a cheerful bed until the rule is broken,
then `"musicbox"`; `"off"` for the scare (the room goes quiet); `"upbeat"` for the escape. The long form is
`{"to": "upbeat", "at": "w3", "fade": 0, "from": 12.0}`:
- `at` is when in the beat (seconds or a word).
- `fade` is the crossfade in seconds (default 0.6; 0 = a hard cut, for a jump scare).
- `from` starts that far into the track (default: its beginning, so the new music comes in on its first beat).

`story_render.py` writes the changes to `music.json`, and `audio_tools/mix.py` makes each section for its own
stretch, levels it under the voice on its own and crossfades them with equal power; ducking and dips run over the
whole track as before. The video's own `audio/music.*` is the music until the first change. `check` lists the
changes and warns when one lands inside a spoken word or two come under 3 s apart; `verify` and the video page
(markers on the beat strip, a line under the voice) show what plays from when.

### Automatic protections (built in, nothing to write)

- **Cutaways:** inside rooms, any wall (with everything mounted on it) and the ceiling are hidden on frames where
  the camera is behind them. Floors and ceilings run past the walls, so wide shots never see the void.
- **Occluders:** free-standing props (tables, benches, lamps, bins, vending machines; `place(..., occ=True)`) are
  hidden on frames where they stand between the camera and the shot's subject.
- **Extras:** an extra within 5.5 studs of the lens, or inside the view, nearer than the subject and within
  10 studs, is hidden for those frames (`anim._hide_blocking_extras`). Foley skips hidden extras.
- **First frame:** a segment's first shot is clamped to t = 0, so frame 1 never shows the default camera.

### Staging lessons (from the "fall for you" video)

- Mirrors: EEVEE planar reflections did not work here. Do the film trick instead: a side shot as he walks up to
  the mirror, then the reverse shot from inside the mirror (camera behind the cut-away wall, he points at us).
- Counters and tables hide people behind them. Put the lunch lady in front of the serving line.
- A slide or a run toward a low camera fills the lens. Shoot slides from the side (az ~100).
- Moving vehicles: time a pass for shots whose camera is on the +y side; never during a high wide shot that
  hangs over the road.
- Pick props with `tools/model_preview.py`. Many catalogue "rooms" are closed boxes, so build interiors.

### v3 rules (review 2026-11-18): apply to every video

- **Roblox clothing:** actors render from `assets/avatars_classic/<name>` (real catalogue shirts/pants, built by
  `tools/classic_cast.py`) when it exists; painted outfits only as a fallback (`PAINTED=1` forces them).
  New cast members get classic clothing too.
- **Textured ground:** lawns, sidewalks and roads use `sets.grass_mat / concrete_mat / asphalt_mat` (CC0 ambientCG
  textures in `assets/textures`, tinted to Roblox greens and greys). Never flat noise for ground.
- **Collisions:** run `S.collisions()` on every segment before rendering and fix every pair it reports. Falls need
  their body length (~5 studs) clear in the fall direction. Side-by-side falls need about 5 studs between them.
  Someone helping a fallen person stands ~6 studs from the faller's start mark.
- **Vehicles:** use the procedural `school_bus()` (sets_school), not catalogue vehicle models (they render broken).
  Before using any other catalogue model, check it with `tools/model_preview.py`.
- **Signs:** keep window sills, trims and other boxes out of the area in front of text.
- **Dark scenes:** night looks must keep faces readable (hall_night: ambient 0.9, lights 0.4).
- **Sound balance:** effects calibrated to peak about 5 dB over the voice RMS. Footsteps are light (walk 0.14), the
  music bed is 21 dB under the voice, ambience 26-34 dB under. Effects support the voice and never compete with it.

### Plan features added for cold_turkey (2026-11-18)

- **Turkeys / creatures:** `"turkeys": [{"id", "at": [x, y, yaw] | actor, "walk": [["w4", x, y]], "speed",
  "pecks": ["w9"], "z", "trail": actor}]`. Verbs `turkey` (the person poofs into it) and `unturkey` (they pop back).
  `trail` glues the creature to an actor's path, which is how the hook's poof-mid-sprint works.
  `"waddle"` / `"bob"` (default 1, 2026-12-29) scale the walk's side-to-side rock (8°) and step bounce: a turkey's
  waddle makes a big creature (the Gatekeeper) look silly and swings braced arms off the walls, so use `"waddle": 0`.
- **Spot shots:** `"on": {"x", "y", "yaw"}` frames a place or creature (an invisible stand-in). Spot shots are never
  "close".
- **Box props:** `"props": [{"pos", "size", "color"}]` (pizza box, mug, homework).
- **`loop` verb:** a repeated arm motion (sharpening, stirring).
- **Moving props hide per frame** whenever they would block the lens or the subject (`sets.MOVERS`), like extras.
- **Extras never wear a cast member's avatar.**
- **Saved sets now:** north_pole, dining_room (everyday family dinner table: placemats, fruit bowl, flowers),
  dining_room_thanksgiving (the same room as a Thanksgiving table with the ham, pies, pumpkins and leaf garland). The bedroom has a beanbag.
  `kitchen` (standalone: counter run, stove, sink + window, fridge, pantry, island) and `home_hallway` (upstairs
  hall running along x, bedroom doors on both walls, runner rug, photos) added 2026-12-03. Rebuilt 2026-12-17 with
  two floors: from the landing at x -20 a full-width staircase runs down along -x (x -20..-35) to the front hall at
  z -8 (x -48..-35, front door on the end wall). Put someone downstairs with beat `"perch": {"name": -8.0}` near
  (-38.5, 0); no `stairs` prop needed. Test: `SET=home_hallway python bounce/run.py bounce/scenes/settest.py --fps 24 --sheet-only`.
  `kitchen_doorway` and `living_room_doorway` (2026-12-17): the kitchen with a doorway onto a dark hall, an oven cavity
  and a wall socket (no fruit bowl), and the living room with a kitchen doorway in the back wall; see "Night home
  kit" below.

### Follower crowds (followers video, 2026-11-18)

`"followers": [{"leader": "jax", "n": 28, "cols": 4, "gap": 2.2, "back": 2.6, "row": 2.3, "gait": "walk"|"run",
"appear": "w13", "appear_step": 0.03, "leave": "w14", "leave_step": 0.07, "loop": "scrub", "loop_at": "w5"}]`.

- A block of extras stands behind the leader. They walk where he walks, pop in on a cue (`appear`), copy an action
  (`loop`), or turn around one by one and leave (`leave`).
- Keep n at 40 or fewer per beat (render time). A high wide shot sells "hundreds".
- Pigeons: a turkey with `"style": "pigeon", "scale": 0.35`.

### Translated versions (dubs)

1. Make `bounce/clips/<name>_<lang>/beats_<lang>.json`: a list with the translation of every plan.json beat, in the
   same order. Translate per beat. Keep it tight, because Spanish runs about 25 % longer when spoken.
2. Record the translated narration (same narrator) to `audio/vo_raw.mp3`, or let `make_video.py dub` make it
   (`--voice <id>`, see section 7).
3. Run `python bounce/tools/dub.py bounce/clips/<name> bounce/clips/<name>_<lang> --lang es --retime --target <s>`.
   This tightens pauses, applies a mild speed-up, times every word with faster-whisper, and re-stages the plan on
   the new words (every "wN" maps to the matching translated word).
4. Run `python make_video.py check` and then `final` on the new clip. Captions come out in the new language
   (Fredoka covers accents, and ¿ ¡ are stripped).

Without `--retime`, dub.py keeps the original frames and squeezes the dub into the original cuts. Only use that when
the translation runs within about 15 % of the original length.

### selfie_pound additions (2026-11-18)

- **No phasing (rule):** nothing may pop in or out mid-shot. Extras, occluding props and moving creatures that
  would block a shot are hidden for that WHOLE shot, so changes only happen on cuts (`fr["cut"]` in the bake,
  `sets.precompute_shot_hides`). Story-driven pop-ins (poofs, appear) still use a sparkle so they read as magic.
- **Line of sight:** every plan shot checks whether another cast member stands between the lens and the subject
  and rotates the angle (+-45, +-90, +-135 degrees) until it's clear. Facing pairs never show the back of a head.
- **Verbs:**
  - `sink` (`to` depth in studs, or `by`): heavy characters sink into the floor. A 4th value in `place` starts them
    already sunk.
  - `selfie` (arm up, flash, shutter; `sink` per snap).
  - `photo` (camera to the eye, flash; the `target` rises by `lift`).
- **Characters:** 26 in catalogue clothing. New this video: remy, tess, skye, rosa, milo, ivy, dex. Milo, ivy and dex
  also join the crowd pool. Reuse a few familiar faces per video, but give every new story its own leads.

### Hand props and belly (2026-11-18)

- `selfie` puts a phone in the right hand around the snap. `photo` does the same with a camera. Use
  `{"do": "hold", "item": "phone"|"camera", "at", "until"}` to keep one in hand for a whole beat.
  These come from the bake's `held` field and are built in blender_render.
- Belly: `sink` also sets a girth (sink depth / 2.6, so full at 2.6 studs), and the renderer widens a copy of the
  torso (same shirt texture) to match. It slims back down as the character rises. Limbs and head are untouched.

- **Holes (rule):** nobody may go into the floor invisibly. Anyone below floor level stands in a visible pit
  (a dark hole and cracked chunks around the rim). It follows them and grows with depth.

### Cooties kit: bugs, flying, new verbs, sets (2026-11-19)

Built for the "cooties" video; reusable for any creature or transformation premise.

- **Bug stages on a person** (rendered on their own body): `{"who": "lily", "do": "bug", "to": 1|2|3, "dur"}`.
  0-1: green spots climb from the left arm over the torso and legs to the head (over `dur`, default 0.9 s);
  2: antennae pop out; 3: buzzing wings. `{"do": "cure"}` clears everything at once (sparkle) and lands a flyer.
  Start a beat already infected with `"bugs": {"lily": 2}`.
- **Flying:** `{"do": "fly", "h": 5}` hovers at that height with a buzz bob; `{"do": "land"}`. Start a beat in
  the air with `"flying": {"fogg": 5}`. Pair with bug stage 3 for wings.
- **Bug creatures** (`render/creatures.py`), through the turkey system (`"turkeys": [...]` + `turkey`/`unturkey`
  verbs to poof a person into one and back): styles `beetle` (`"beetle:#ef4444"` = wearing a cap in that colour),
  `ladybug` (`"ladybug:sash"` = the mayor), `firefly` (glowing tail, flapping wings; use `"z"` or `"hover"`),
  `cootie` (small bug; scale 0.3-0.5 for swarms), `queen` (the Cootie Queen, scale 3.5-4.5). Extra keys:
  `"z_keys": [["w3", -14], ["w5", 0]]` (rise out of the ground / dive), `"scale_keys": [["w9", 1], ["w11", 0.2]]`
  (shrink / grow), `"hover": 0.3` (bob). Wings flap automatically.
- **New verbs:** `hug` (`"to"`), `high_five` (`"to"`, slap + sparkle), `draw` (`"on"` a person, marker in hand,
  small circles; pair with `cure` on the target), `scoop` (`"target"`: lifts a person into his arms).
- **New props:** marker, pool_noodle, oven_mitt, mailbag (hand); microphone, soccer_ball, cereal_bowl, wedding_arch,
  rocking_chair, shelf_photo, sandbox, slide, jungle_gym, exam_bed, medical_cabinet (placed).
- **New sets:** `playground` (night by default; sandbox at (0, -10) right behind the stage, slide, jungle gym,
  swings, fence, lamps; `"look": "day"` for daytime) and `doctor_office` (exam bed, cabinet, eye and height charts).
- **New cast:** grandma, doctor, fogg (Mr. Fogg the mailman).
- **Checks:** `picture_words.json` knows spots, antennae, wings, beetle, ladybug, firefly, bug/cooties, queen,
  marker, draw, high-five, fly, sandbox, doctor, wedding, noodles, mitts, tv, announcements, soccer, breakfast.
- **Tests:** `python bounce/run.py bounce/scenes/bugtest.py --fps 24 --sheet-only` (stages + every bug);
  `ONLY=marker,sandbox python bounce/run.py bounce/scenes/proptest.py --fps 24 --sheet-only` (any props).

### Maze kit: maze sets, the Gatekeeper, moving walls (2026-11-20)

Built for "the maze". Shared pieces live in `render/maze_kit.py` (36-stud block-stone
walls with ivy, a real random grid maze, lanterns, moon fills, houses, the tiny door wall).
- **Sets** (all saved in `render/setlib/`):
  - `maze_gate`: the town plaza at the great gate. Start line at y -6. Looks day, `dusk`, night.
  - `maze_hall`: a long hall along y, 20 wide, with corners at left y -36..-24 and right y 20..32. Night by default.
    The side walls are cutaways.
  - `maze_deadend`: the hall stops at the outer wall, which holds the tiny door and a NO RUNNING plaque.
  - `maze_exit`: outside the wall at sunrise (dusk look), with a pizza shop. Its open window at x 11..17 shows a
    person standing at (14, -3.6).
  - `maze_aerial`: the town ringed by the maze.
  - `map_room`: desk (`"on": "desk"`), seat `chair`, map stacks.
- **New look** `dusk`: an orange-pink sky and a low warm sun (LOOKS in sets.py). Any look can now set `sky` and
  `clouds` colour stops.
- **Look** `golden` (2026-12-23): golden hour, late afternoon. A low gold sun (26 degrees) with long shadows, a warm
  far haze, and a sky still blue. Between `day` and `dusk`: walking home after school, the last game before dinner,
  a warm memory. Use `dusk` when night should feel close. On any outdoor set: beat `"look": "golden"`.
- **The Gatekeeper**: creature style `gatekeeper[:reach|:wide][:red]` in a beat's `turkeys`.
  - Use scale 3.2, which makes it about 23 studs tall and fits a 20-wide hall. At scale 4 its arms vanish into the
    walls.
  - To change pose or eye colour, swap variants with show/hide.
  - `walk` moves it; `pecks` makes it lean down (the sniff).
  - Frame it with spot shots (`"on": {"x", "y"}`) or on the kid with the giant behind. Never use `wide` on the
    giant box from the side: the camera ends up inside a wall.
- **Props**:
  - `maze_door`: a gate leaf. It slides from x ±10.6 to ±3.7 at y -15.5.
  - `maze_slab`: a moving wall segment.
  - `door_leaf`: hinged at its x 0 edge. Swing it with a path yaw of -100.
  - The rest: `statue_broken`, `puddle`, `fallen_slab`, `map_paper` (hand), `map_stack`, `map_pile`,
    `pizza_box_open` (hand), `finish_ribbon`.
  - Every prop takes a `path` of `[t, x, y, yaw, z, pitch]`. Use it for throws, slides and swings.
- **Verb** `rock_race`: `{"to": [x, y], "dur": 3}`. The person sits in a rocking chair that rocks itself along.
- **Aerial**: add a beat `"frames": [{"name": "maze_ring", "pos": [0, 0, 0], "size": [470, 470, 36]}]`. It is an
  invisible framing box. Shoot it with `{"on": "prop:maze_ring", "size": "wide", "height": "top"}`.
- **Cast**: `gary` (long grey beard) and `pizza_guy` (red cap, beard).
- **Test**: `python bounce/tools/prop_orbit.py creature:gatekeeper` renders the Gatekeeper from all around.

#### Maze kit: moving walls, a running crowd, hand on the wall (2026-12-27)

Tested in a throwaway clip (`maze_hall`, a night preview). Two of the three needed no new code; one pose is new.
- **Walls that close across the hall** (works today): `maze_slab` is 16 long x 3 thick x 36 tall. The hall is 20 wide
  (x -10..10), so close it with two slabs at yaw 0, one sliding in from each side, a little apart in y so they don't
  overlap flat: `{"prop": "maze_slab", "name": "slab1", "pos": [-28, 4, 0], "yaw": 0, "path": [[0, -28, 4, 0, 0, 0],
  [0.3, -28, 4, 0, 0, 0], [1.2, -2, 4, 0, 0, 0]]}` and `slab2` from x 28 to x 6 at y 7.5. Time the slide with the
  `path` times (seconds from the beat start). At yaw 90 the slab lies along the side walls and slides into them, which
  is not what you want. `check --through` lists the slab going through the floor and side walls while it slides:
  expected, the slab is meant to scrape.
- **A crowd running down the hall** (works today): `"followers": [{"leader": "leo", "n": 8, "cols": 4, "gait": "run",
  "gap": 4.6, "back": 4.6, "row": 4.6}]`. With the default 2.2 spacing, 8 extras clip each other; 3.4 still clipped
  a little at the start; 4.6 is clean. A high wide shot from behind reads best (the hall is dark).
- **Poses `wall_hand_l` / `wall_hand_r`** (new, `moves/act.py`): one arm straight out sideways at shoulder height, the
  body leaning a touch toward it. Keep the pose through a walk: start `walk`, then `pose` a moment later (the arm stays
  up through the whole walk cycle). Stand 2.2 studs from the wall for the hand to rest on it: x -7.8 for the left
  wall at x -10 (`wall_hand_l`), x 7.8 for the right wall (`wall_hand_r`). At 7.0 the hand floats short of the wall.
  `check --through` then reports the arm going through `mz_side_L` / `mz_side_R` by 0.38: that's the hand on the
  wall, on purpose. Shoot it from the front (world az 0, the actor facing +y at yaw 0), where the raised arm reads.
  A side-on shot hides it behind the body.
- **Overgrown look** (older, Adria418, see "Maze look keys" below): beat `"look": {"overgrown": true}` for an ancient,
  ivy-and-creepers maze; `"claw_marks": true` adds claw marks to the hall walls.
- **v2 maze sets** (2026-12-28, hand_on_the_wall): `"v2": true` in a beat's look (`{"base": "dusk", "v2": true}`,
  `{"overgrown": true, "v2": true}`) dresses `maze_gate`, `maze_hall`, `maze_aerial`, `maze_exit` and `maze_deadend`
  (a cracked, glowing-eyed stone face over the tiny door, claw / tally marks, rubble, a fallen lantern, mist) up (bolder
  stone, copings, landmarks, a lively town square with a fountain and a bell over the gate, moon / dusk sky / sunrise
  light) without moving a wall, opening or gap; slabs and gate leaves match with `maze_slab:v2` / `maze_door:v2`.
  `check` measures each set again in every look a beat gives it that adds set pieces (v2, overgrown, claw_marks...:
  `bounce/out/setgeo/<set>__<look>.npz`, ~10-30 s once), so it sees the v2 dressing too (#95). The looks are listed
  in each set's json `"looks"` and shown as buttons on Assets > Sets.
  `map_room` takes the same key: `{"base": "room", "v2": true}` turns the Runners' map room into Gary's old map shop
  (sign, a big framed maze map, a 1987 photo, a handprint stone, rolled-map shelves, a globe, a rug), same desk and chair.

#### Story shapes the maze kit supports (2026-12-27)

What the sets, props and creatures can already carry, so a script can be written to fit (idea #104 "Hand on the WALL"
is the first one built on this list). Keep away from the known film's look: no camp, no glade, no "runner" wording.
| beat | kit pieces |
|---|---|
| a rule at the gate (the walls move at dusk, the Gatekeeper takes anyone inside) | `maze_gate` (look `dusk`), `maze_door` leaves sliding shut, the Gatekeeper's shadow, `maze_aerial` for the town ringed by the maze |
| plant a fact as trivia (the left/right-kid gag, "walls never move under a hand") | `map_room` (desk, chair, map stacks), the `map_paper` hand prop (held upside down), cast `gary` |
| the chase | `maze_hall`, the Gatekeeper at scale 3.2 with `walk` and `pecks` (the sniff), slabs closing behind, a running `followers` crowd |
| the loophole | hand on the wall (`wall_hand_l`, `wall_hand_r`); or the tiny door at `maze_deadend` (5.6 tall: kids fit, the Gatekeeper does not) |
| the way out | `maze_exit` at sunrise (`dusk` look turns faces magenta: use `"look": "day"` at the pizza shop), `pizza_guy`, `finish_ribbon` |
| a darker, older maze | `"overgrown": true` + `"claw_marks": true` |

### Clock Man kit: alarm clock prop, the Clock Man creature (2026-12-03)

Reusable for any clock/time premise.

- **`alarm_clock` prop** (`render/proplib.py` + `core/propinfo.py`): a chunky twin-bell retro alarm clock, face toward
  +y, both hands stuck at 12. Hand-holdable (`size=(1.7, 0.55, 2.3)`); place it with `"props": [{"prop":
  "alarm_clock", "name": "clock", ...}]` or hold it (`{"do": "hold", "item": "alarm_clock"}`).
  `"alarm_clock:7:40"` (or `"time": "7:40"` on the prop) sets its hands and the colour rule below.
- **Clocks + the colour rule (2026-12-17):** a clock showing **12:00 glows red**, **7:40 glows warm white**, any
  other time is a plain cream dial. Lib props take options after `:` and a time anywhere (`proplib.OPTS`):
  `house_clock[:cracked|:mantel|:pendulum]` (round wall clock 3.3 wide, base z 0, dial centre z 1.63, face +y: hang
  it with pos y = wall + 0.25; mantel 2.6 x 3.2 on a shelf; pendulum 5.9 tall; school clock = scale 1.4; default
  10:10), `alarm_clock`, `microwave` (7-segment digits, default 11:59), `wristwatch[:digital]` (verb `wear`: goes on
  the LEFT wrist, face forward). Plan prop keys: `"time": "7:40"`, `"hands_keys": [["w3", "12:00", 0], ["w9",
  "7:40", 1, 0.6]]` ([landing, time, extra full turns, optional seconds]; clockwise, ease-out, a click on landing,
  the dial / digits switch on the landing frame; works with show/hide), `"shake": ["w5"]` (a bong shudder; not with
  a `path`). Small props: `headset` (worn on the head too), `cookie_plate` ("FOR SANTA" card), `wreath` (gold, no
  red), `bus_sign` ("BUS 7:30"). Test: `ONLY=house_clock,headset,cookie_plate,wreath,bus_sign python bounce/run.py
  bounce/scenes/proptest.py --fps 24 --sheet-only`.
- **`clock_man` creature** (`render/creatures.py`, through the turkey system like the Gatekeeper; rebuilt
  2026-12-17 so he no longer looks like the Gatekeeper): a walking grandfather clock. Narrow walnut case with a
  glass belly door and a pendulum (`cm_pendulum`), a big clock-face hood (bold ticks, thick hands at 12, a jagged
  crack mouth), two glowing keyhole eyes in the arch above the face, thin iron arms with gear elbows and
  clock-hand claws (`cm_arm_L/R`, `cm_elbow_L/R`). Style spec `"clock_man[:reach][:red][:frozen]"`: red = hunting
  (red eyes, the face glows red); frozen = hands at 7:40, eyes out, the face glows warm white. ~8.6 tall at
  scale 1: keep scale <= 1.05 indoors (kitchen ceiling 9.5); scale 3+ for an outdoor/threshold reveal.
  **Rig (2026-12-17):** `"clock_man[:reach|:grip][:red][:frozen][:open][:kid]"` (grip = claws closed at
  (±0.6, 1.93, 2.7), `in_fist` knows it; open = belly door open; kid = Theo trapped behind the see-through glass)
  and `"clock_man:arm[:red][:grip]"` (ONE arm along +y from its shoulder: put it behind a clock, `"z"` at the dial).
  Keys on the `turkeys` entry (`plan_story._clock_rig`): `hands_keys` [["w3","12:00"],["w5","7:40",0]] (clockwise,
  dial red/white/plain on landing), `dial_keys`, `eye_keys` (amber/red/off), `door_keys` (degrees open),
  `pendulum_keys` (swing amplitude), `kid_keys`, `pound` [["w2","w4"]] (Theo's fists on the glass), `reach_keys`
  (arm: 0 hidden .. 1 out). `"touch"` takes a list of names.
  Beat `"ripples"`: [[x, y, z, at, radius=1.6, yaw=0, color]] = bright rings spreading over a clock face (someone
  pulled in) + a whoosh. Pose `check_watch` (left forearm up, the worn wristwatch to the eyes).
- **Picture word:** `clock` / `clocks` / `alarm` need `prop:alarm_clock`, `prop:house_clock` or `creature:clock_man` (either the object
  or the giant's own clock-face head counts as showing "clock").
- **Test:** `python bounce/tools/prop_orbit.py creature:clock_man` (the giant from all around);
  `HANDS=1 ONLY=alarm_clock python bounce/run.py bounce/scenes/proptest.py --fps 24 --sheet-only` (the clock prop).

### Pirate kit: harbor and ship deck (2026-12-05)

Shared pieces live in `render/pirate_kit.py` (planks, water, barrels, crates, lanterns, masts,
skull sails, couches, bathtubs, gold piles).

- **`harbor`**: wooden quay with the pirate ship moored behind (loot on its deck, gangplank at x 14..18). `day` by
  default; `dusk` also works.
- **`ship_deck`**: on board, with the captain's cabin at the back. Its doorway (x -1.8..1.8) is empty: add the prop
  `door_leaf` at [-1.8, -9.9, 0], yaw 0 shut / 100 open.

### Sleepover kit: snores, Zzz, pour, pull, a leaf blower (2026-12-19)

Built for "fell asleep first"; reusable for any sleep, night-in or prank story.
- **Verbs:**
  - `snore` (`"times"`, `"every"`, `"gain"`, `"pos": [x, y, z]` or `"z"`/`"dx"` from the root): a cartoon snore sound
    (synth `snore` in `audio_tools/mix.py`) plus floating blue "zZZ" letters (effect `zzz`, `render/sets.py`).
    For someone lying down, give `pos` at the head (`lie` yaw 0 = head toward -y, yaw -90 = head toward -x).
  - `pour` (`"on"`, `"item": "soda"`): reaches over the target and tips the drink; fizzy drips land on their head
    (lower if they have sunk). Add a `hold` of the same item before it so `check` sees the drink.
  - `pull` (`"on"`, `"until"`): grabs the target's arms and tugs, leaning back.
- **Prop:** `leaf_blower` (hand).
- **Checks:** `picture_words.json` knows snore (`verb:snore` counts too), blower, movie (the `console` TV),
  dumped/poured, pulled, carpet and sleepover.
- **Lessons:** in the bedroom the bed is part of the left wall, so a camera on the -x side cuts it away and the
  sleeper floats. Shoot the bed from +y (`"world_az": true, "az": 0`) and from above (a chest-height camera there
  ends up inside the mattress). `point` turns the body toward the target, so put signs on the camera side.

## 4. Render

```
python bounce/tools/story_render.py bounce/clips/<name> --res 540x960 --samples 8 --jobs 4         # preview
python bounce/tools/story_render.py bounce/clips/<name> --res 1080x1920 --samples 32 --quality final --jobs 3
python bounce/tools/story_render.py bounce/clips/<name> --only-post        # re-grade / re-caption / re-mix only
```

Steps, in order:

1. Render the segments in parallel.
2. Join them.
3. Apply the vivid grade.
4. Generate foley and ambience.
5. Add one-word captions.
6. Mix: voice, music (`MUSIC_DB`), effects, ambience; -14 LUFS.
7. Write `out.mp4` and contact sheets.

The raw segment frames stay in `segs/` without grading or captions, so the look and the captions can change without
re-rendering.

## 5. Check before delivering

**The picture shows what the line says (rule 2026-11-19).** Every object, place and action a line names is on
screen in that line's shots, used the way the line says: the controller is in his hand, he is on the swing, the bike
goes down the stairs. A stand-in (a coloured box, the wrong place, a generic fall, someone standing with arms out)
does not count. Crowd sizes are the exception: "three thousand" only needs to look like a lot. Background:
the review of earlier videos.

`python make_video.py check <name>` now enforces it, together with the camera and collision problems from that review:

| tag | what it means | fix |
|---|---|---|
| PICTURE | the line names a word from `core/picture_words.json` and the beat stages none of its evidence | stage it (set, named prop, `hold` item, verb, face, creature); if it can't be built, rewrite the line BEFORE voicing. A beat may waive a word with `"not_shown": {"word": "why"}` (e.g. "the remote went missing"); every waiver is printed for the user |
| BACK | the subject's posed face is turned more than 70 deg from the lens in plan view; torso and head turns count, not just the feet's yaw (including `point`) | turn the subject toward the camera or move the camera (`world_az` in front of the actual face) |
| BLOCK | a cast member, a box prop or a set piece ("the set's park_trees") is between the lens and a subject | move the camera or the blocker |
| INSIDE | the camera is inside a body or prop, or in / right against a set piece (a solid-colour frame) | move the camera |
| COVER | a set piece in the nearer 70 % of the way hides 35 %+ of a subject's body (a toy box, a bed side, a pew), or one in the nearer half fills 40 %+ of the frame (a giant bench back) | move the camera or the subject; pieces at the subject's own depth (a shop counter) don't count |
| SIGN | a floating sign is never fully in frame, facing the lens (within 60 deg), with letters at least 2.5 % of the frame height and unblocked while it is up; or its letters are cut off by the frame edge in a shot | add a shot that frames it, `"yaw"` it to the camera, shorten the text or keep `"over"` signs <= 0.55, or make it a screen sign (`"screen": true`: drawn on the frame, never blocked or cropped, not checked). Flashes under 0.4 s (a counter ticking) are skipped |
| EDGE / TINY | head out of frame or at the edge / subject under 12 % of the frame height | tighter size, recentre |
| CLIP | extras, crowd members or creatures pass through someone | spread the crowd (`gap`, `row`), move the creature |
| NO SET | a beat has no `"set"` (it would quietly be the plain baseplate) | name the place; `"set": "baseplate"` only when you mean the test world |

**`preview` and `final` run this check first and don't render while it reports any problem** (2026-12-23, idea from
Taher640's fork): fix them, or add `--force` to render anyway (e.g. a known, accepted problem). `post` (captions /
grade / sound only) skips it. The render also stops instead of making a video with missing frames (a beat that
failed, or frames removed by `make_video.py cleanup`).

Automatic shots (a beat with no `"shots"`) try the planned angle, then 40 / 80 degrees either side, and take the
first one this check passes (no BLOCK, INSIDE, head out of frame or BACK); failing that, one that is only clear.

The picture check also counts a `_night` set as its day set ("hallway" in `school_hall_night`), a prop flying on a
`"path"` as `verb:fly`, and skips senses a word entry lists in `"ignore_phrases"` (regexes: "took two steps
forward" is not stairs, "the times table" is not a table, "her hands" is not giving).

Name props in `plan.json` (`"name": "lamp"`) so the check can see them; a named plain box is reported as a
placeholder. Set dressing (trees, benches, bins, lamps, walls, hills) is measured once per set by
`tools/set_geo.py` (Blender, ~10-30 s, cached in `bounce/out/setgeo/`, rebuilt when the set's source changes);
`check` does that itself the first time a set is used. Walls the renderer cuts away and free-standing props it
hides for a shot (`sets.cutaway` / `sets.occluder`) are left out the same way. Glass (alpha < 0.6) never blocks. `preview` also runs `tools/frame_qc.py`, which flags frames that are almost one flat colour (the camera
inside a wall or counter). Then:

- Look at the contact sheets (`sheet_*.jpg`). Check that every shot shows the place the line names, that extras
  never block the hero, that no camera sits inside a wall or prop, and that the bus and other moving props read.
- The file itself: `make_video.py final` ends with `tools/verify.py` (also `python make_video.py verify <name>`):
  1080x1920, 24 fps, an audio stream, length within 0.3 s of `timings.json`, `sfx.json` / `amb.json` present, sound
  not silent; warnings for loudness more than 2 LU off -14 LUFS and for `plan.json` / `timings.json` / voice / music
  / `captions.json` edited after the render. It must report 0 problems before upload.
- You cannot hear the audio: say so, and list what was placed.

## 6. Assets added for this pipeline

| path | what |
|---|---|
| `assets/sfx/` | 141 sounds: CC0 Kenney packs and BigSoundBank. See `LICENSES.md`; rebuild with `tools/build_sfx_lib.py`. |
| `assets/fonts/Fredoka-var.ttf` | Caption font (OFL, Google Fonts). |
| `assets/music/` | Your instrumentals (no singing). Every video uses them; see `assets/music/README.md`. |
| `bounce/clips/<name>/audio/music.(wav|mp3)` | Optional. A track for that one video only. Without it, the music folder is used, then a soft synth bed. |

## 7. Translated versions (dubs)

A dub reuses the finished clip's staging and its music (never regenerate the music). Make `bounce/clips/<name>_es/`
with `beats_es.json`: `{"source": "<name>", "lang": "es", "signs": {"3 DAYS": "3 DÍAS"}, "beats": [one translated line
per source beat]}`. Put the same narrator's translated voice at `audio/vo_raw.mp3`, or let dub make it with a voice that speaks the
language: `--voice es-MX-JorgeNeural` (provider guessed from the id, or `--provider`; saved in `beats_es.json` as
`"voice"`, settings.json untouched; without one, the saved voice, else the Settings voice, with a note when it speaks
another language). The dashboard's Dub box has the same **Voice** field, pre-filled for the language, with a warning
on a mismatch. Kokoro reads es, fr, it, pt and hi (`em_alex`, `ff_siwis`, `im_nicola`, `pm_alex`, `hm_omega`) and
refuses other languages rather than read them with English sounds. Set dubbing up once with
`python setup_check.py --dub` (faster-whisper and its "small" model, a few hundred MB; a Hugging Face "HF_TOKEN"
warning during the download is harmless). Then:

    python make_video.py dub <name>_es [--voice <id>]   # voice, align words (faster-whisper), stretch per beat
    python make_video.py check <name>_es    # stretched beats can break the 3 s shot limit or end a hug early: fix in
    python make_video.py final <name>_es    # <name>_es/plan.json (a copy; the source stays as it was)

Captions come from `captions.json` (the spoken language); `timings.json` keeps the source words so every `wN` still
lands in its beat. Spanish runs ~15 % longer than English: expect the 1.25x speed cap.

### Teleport kit: the hungry giant, appear, tape (2026-12-03)

- **Creature `giant[:grab|:lift][:open][:tape][:frozen]`** (turkey system): a big-bellied ogre with a mouth that
  opens, tusks and chunky toes; about 9 tall at scale 1 (use 2.5 outdoors). `grab` holds the right fist out, `lift`
  holds it over the mouth (`creatures.GIANT_FIST`). Swap variants with `show`/`hide`. It is never auto-hidden.
- **Verb `appear`:** teleport in (flash, sparkles, dust, landing hop; `"hop": false` for none). Pair with `vanish`.
- **Beat `"puffs": [[x, y, z, at]]`:** big white bursts (snow, smoke).
- **Hand prop `tape_roll`.** Test: `python bounce/tools/prop_orbit.py creature:giant creature:giant:grab
  prop:tape_roll`.

### Sneeze kit (2026-12-06)

Verbs in `plan_story.py`, poses/loops in `moves/act.py`.

- **`sneeze`** `{"who", "do": "sneeze", "at": "w4"}`: the ACHOO lands at the word. Before it a wind-up ("ah... ah...":
  head back, face `talk`, `windup` s, default 0.42), then the snap forward (face `pain`) with a white puff jet out of
  the face (dust effect with `dir`/`cone`). Options: `size` (puff/power), `face` (after), `aim` (deg, + = to their
  left: turn the puff away from the lens), `blow` (studs: the recoil shoves them BACKWARD, feet off the floor; `up`
  arc), `land` `stand`|`fall`|`sit` (+ `z` seat height: lands sitting in something, e.g. a giant pie at z 1.25),
  `launch` (blown out of town: rockets backward into the sky, tumbling; `dist`, `height`, `dur`; `arc: true` comes
  back down at `dist`, e.g. behind a hill), `twitch` (wind-up only: "his nose twitched").
  Several sneezes in one beat stack (each one starts from where the last blow left them).
- **`whisper`** `{"to": "rosa", "until"}`: hand cupped at the mouth, leaning in, head bobbing (`face` default `sus`).
  It turns her toward `to` (cheated to the camera) and cups with the hand AWAY from the camera side (left hand when
  she faces -x / yaw > 0; `"hand": "r"|"l"` overrides), so her face stays readable.
- **`pinch`**: own nose (`face` pain) or `{"on": "mom"}` (reaches for their nose; stand ~2.8 apart).
- **`beg`** (hands clasped up), **`wear`** `{"item": "fancy_hat"}` (a prop on the HEAD; moves with it; propinfo
  `wear` offset). Followers can `"loop": "pinch"` / `"whisper"`.
- **`bald`** `{"who": "leo", "do": "bald", "at": "w4", "until": "w9"}` (2026-12-23, from IpYosh's fork): hides
  everything the avatar wears on its head (hair, hats, glasses; the face stays), from `at` to `until` or the end of
  the beat. A `wear` hat still shows. One beat at a time: repeat it in each later beat he stays bald. Pair with the
  **`clippers`** prop (`hold`). Picture words: bald / hairless (verb:bald), clippers.
- **Props:** `pie` (hand; scale 3.2 = a giant pie to land in), `tissue_box` (hand), `fancy_hat` (worn),
  `sneeze_cloud` (fly it along a `path` with a growing 7th-value scale: sneezes bouncing back), `hill` (36 x 20 x 9).
- **Beat key** `"sparkles": [[x, y, z, at]]`: twinkles + sound (a blush, a happy ending).
- **Picture words:** sneeze/achoo, gossip/whisper/muttered, pinch, nose, pie, tissues, hill, launched/blasted/blown,
  hat (also `worn:*`).
- **Camera:** never point a camera straight at a sneeze: the puff whites out the frame for half a second. Keep the
  shot 50-65 deg off the sneezer's facing and `aim` the puff away from the lens.

### Pier kit: belly slides, shoves, the pier, splashes (2026-12-06)

Verbs in `plan_story.py`, poses/loops in `moves/act.py`.

- **`belly_slide`** `{"who", "do": "belly_slide", "at": "w8", "to": [x, y], "dur": 0.9}`: a faceplant (impact at
  "at") and a slide on the belly until the FEET are at [x, y]. `"backward": true` drags them feet-first (the face stays
  toward where they were facing: the front of the line); otherwise they spin to face the slide and go head-first,
  arms out. `"prone": true` = already down at the beat start (montage shots of the same slide). `"ease"`: `out`
  (skid to a stop) / `linear` (still flying when the shot cuts) / `inout`. `"stop": "w9"` stops it dead (sparkle),
  `"get_up": "w10"`. `"z": -3.45` slides on the sea (white wake puffs). `"plunge": true` slides off the end into the
  air at [x, y], hangs (`hang` s, looks down), drops into the water (`water`, default -3.5): splash, gone.
  `"plant": true` drops the face into the floor at the end (face-first into a sandbox). The head is lifted while
  sliding, so the face reads from a LOW camera in front of it: `"height": 1.8` (a number = camera height), az = the
  slider's yaw, `"follow": 0.6`.
- **`shove`** `{"target", "dist"}`: two-handed shove, the target lurches away. `"to": [x, y]` (+ `"via"`, `"fly"`,
  `"hop"`) flings them along a curve instead (shoved past him into the front of the line).
- **Loops** `"beg"` (followers can loop it: a whole crowd begging) and `"knuckles"` (+ sfx `crack`).
- **`give`** takes `"cheat": 2.0`: both turn toward a point that far toward the camera, so the hand-off is not two
  pure profiles.
- **Beat key `"splashes"`**: `[[x, y, z (water surface), at, size]]`. Effect kind `splash` in render/sets.py.
- **Signs (every video):** `"over": actor` now puts the sign over the HEAD where the body really is (slides
  included). `"follow": true` makes it ride over that person while they move (a counter over a slide); without it
  the sign stays where they were, and a camera following them drives straight through it. `"yaw": az` turns the
  sign to face a camera at that world az (signs face +y by default, so side cameras saw a thin yellow edge).
- **Synth sounds** (audio_tools/mix.py): `splash`, `crack` (knuckles), `skid` (belly slide).
  Also (2026-12-22, from a community fork): `zap` (electricity), `powerdown` (machine dying), `boom` (explosion),
  `crickets` (awkward silence), `puf` (smoke poof), `coin`, `camera` (shutter), `applause`, `freada` (brake
  screech), `roar` (monster), `coins` (a scatter of clinks; ypv6wbr4mt-a11y's fork). Use any of them as an `sfx`
  effect name.
  Extra synth accents (#16): `thunder` (rolling storm), `swish` (short airy movement), `slap` (sharp contact),
  `bass_hit` (low impact), `click` (mechanical click), `clank` (metallic impact), `shing` (metallic slide),
  `bell` (single strike), `blip` (8-bit), `heartbeat` (one lub-dub), `riser` (rising tension), `sting` (dramatic
  accent), `sad_trombone` (comic letdown). Use them as normal `sfx` cues; listen to them on Assets > Sounds.
- **Set `pier`**: a 9-wide wooden pier along x; its END is at x = -14 (screen right), open sea beyond, the deck runs
  back to x = 160. Water at z -3.5. Put a line along y = -2.2 and the slide along y = 1.8.
- **Picture words:** trip/tripped/tripping (belly_slide or fall), shove(d), pier, sea/ocean, splash (`fx:splash`).
- **Spacing (rule):** a slide must run >= 4 studs off a line's axis (standing extras are 4 wide with arms, plus
  jitter), or `check` reports CLIP. Fast slides need `"follow": 0.6` on their shot (the default follow lags and the
  head leaves the frame). Shots of a backward drag: put the camera on the side the face points to (az = yaw +- 60).

### Knocking kit: spoons, knocking, a giant that sits up / trips / cries / carries (2026-12-07)

Staging source: an earlier video's `clips/<name>/make_plan.py`.

- **Props:** `wooden_spoon` (hand, held upright like the marker), `spoon_handle` (hand: the snapped bottom half),
  `spoon_head` (placed: the snapped top, drop it with a `path`), `tree` (a blocky park tree, ~11 tall; propinfo size
  is the trunk only, so BLOCK ignores the canopy over heads). Test: `python bounce/tools/prop_orbit.py
  creature:giant:sleep prop:wooden_spoon prop:tree`.
- **Verb `knock`** `{"who", "do": "knock", "at", "until" | "n": 3, "item": "wooden_spoon" (null = bare knuckles),
  "face"}`: forearm rapping forward, a `wood_knock` sound on every tap (6 fr). Loop kind `knock` in `moves/act.py`.
- **Verb `fling`** `{"to": [x, y], "z": landing height (0.7 = sitting in the playground sandbox), "height": apex,
  "dur", "spin": deg, "land": "sit" | "fall" | "stand" | "none", "face", "after", "from": [x, y, z]}`: thrown along
  an arc and landing. Works from a `flying` start or from an absolute `from` (out of a giant's fist). Also used as a
  quick hop up onto a slide deck (`spin: 0`, `land: "stand"`, `z`: the deck height).
- **Beat key `perch`** `{"leo": 5.15}`: stands someone on something high (a slide deck), no flying bob.
- **Beat key `in_fist`** `{"gma": {"id": "g", "from": "w7", "until": "w10", "dz": -0.7}}`: a person rides in the
  giant's fist (GIANT_FIST for the style's pose x scale) through walks, `yaw_keys`, pecks and `pitch_keys`. Their
  `place` is ignored. One actor per creature: cast a second role with the same avatar for a second fist.
- **Creature keys** (any turkey-system creature): `pitch_keys` `[["w1", -85], ["w3", 0]]` tips it about its feet
  (+ forward, - backward; a topple away from upright accelerates), `yaw_keys` turns it, `z_ease: "in"` makes
  `z_keys` fall accelerating (a giant dropping out of the sky).
- **Giant styles:** `giant:sleep` (eyes shut), `giant:cry` (squeezed eyes, sad brows, wailing mouth, tear streams).
- **Picture check:** `knock` -> held spoon; falling props (a `path` dropping 4+ studs) count as drop/land; a creature
  going from lying back to upright counts as sit ("the hill sat up"); a topple counts as fall/trip; `fling` counts
  as fly/launch/land. New words: spoon, knock, package(s), snap.

### Bed kit: a movable bed, a kickable quilt, the Bedbug Queen's moods (2026-12-07)

Staging source: an earlier video's `clips/<name>/make_plan.py`.

- **Set `leo_room`** (saved): the normal `bedroom` with its built-in bed (quilt baked in) taken out. Put the bed in as
  a prop: `bed_bare` at [-8, -6.4, 0] yaw 90 (headboard on the back wall, mattress top z 2.0). Someone asleep in it:
  `{"do": "sleep", "x": -8.6, "y": -5.8, "z": 2.1, "yaw": 0, "dur": 0.01}` (head on the pillow at -y; `"dur"` on
  `lie`/`sleep` = how long getting into place takes, 0.01 = already lying there). Seat `bed` = its side edge.
- **Props:** `bed_bare` (a bed with no quilt; give it a `path` to shake it), `blanket` (the patchwork quilt, flat: lay
  it on the bed at yaw 90, z 2.05 empty / ~2.95 over someone; fly it with a `path` when it gets kicked off; `scale`
  0.6 for a bug-sized one), `pillow` and `storybook` (hand), `glow_eyes` (two glowing eyes, e.g. under the bed).
- **Verbs:** `kick` `{"until", "big": "wN", "amp"}` (on someone lying down: legs kick up in turn; `big` = one huge
  both-legs kick: launch the quilt at that moment), `throw` `{"at": release, "item", "windup"}` (arm cocked back, an
  overhand throw; the item leaves the hand at "at": fly it with a prop `path` that starts there and `show`s there),
  `tuck` (lean over the bed, tuck in, stand tall).
- **Creatures:** `queen[:open][:sleep][:blanket]` (open = a wide gulping/yawning mouth; sleep = eyes shut; blanket =
  under Leo's quilt, head out) at scale 1.8 indoors (~8 tall, the size of a car); `cootie[:sleep][:blanket]` (a small
  bug asleep under a little quilt). Swap moods with `show`/`hide` on the same spot.
- **Keys for any creature / prop (every video):** turkey `"solid": true` = never auto-hidden as a "blocker" (moving
  creatures are otherwise hidden for a whole shot whenever they might block it: a big walking Queen vanished from
  her own entrance); turkey `"touch": "theo"` = meant to touch that person (no CLIP); lib prop `"cover": true` = a
  quilt over someone, meant to cover them (no BLOCK).
- **Picture words:** blanket/quilt, pillow, kick, throw/threw, story/book/reading, mailbag, bite/bit/bitten/bedbug,
  yawn, snore, tuck; "ate" also accepts `creature:queen:open`; leo_room counts as a bedroom (bed, room, door, desk...).
- **Test:** `python bounce/run.py bounce/scenes/sttest.py --fps 24 --sheet-only` (the Queen's moods, bed + quilt, a
  big kick, pillow, storybook, a throw).

### Shush kit: shushes, mice, a soccer goal (2026-12-09)

Staging source: an earlier video's `clips/<name>/make_plan.py`.

- **Verb `shush`** `{"who", "do": "shush", "at", "until", "times": ["w1", "w2", "w3"], "face", "hand": "r"|"l"}`: one
  finger up at the lips, leaning in (pose / loop `shush`, `shush_l`); on every time in `times` a forward jab, a small
  white puff out of the mouth and a soft synth `shh`. `"big": true` = the loudest shush ever: a huge breath in, a
  three-stage white blast cone, an impact ring, `shh_big` + whoosh. Like whisper, the hand defaults to the side away
  from the camera.
- **Standing kick:** `{"do": "kick", "stand": true, "at"}`: right leg cocks back and swings through, foot meets the
  ball at "at" (fly a `soccer_ball` prop along a `path` starting there).
- **Prop `soccer_goal`** (9.4 x 3.4 x 4.7, mouth toward +y; yaw 90 = facing -x). Mouth centre at local (0, 1.5, 2.2).
- **Mouse creature** `mouse[:grey|brown|white][:angry][:stand]` (see `scenes/mousetest.py`): scale 0.9-1 = a person
  who got turned into one, 0.25-0.3 = a real mouse (one ran up Dad's leg with `z_keys` + `touch`).
- **Cat creature** (2026-12-23, idea from IpYosh's fork, drawn to match the mouse and bunny)
  `cat[:orange|grey|black|white|tabby|#hex][:angry][:sit][:stand]` (see `scenes/cattest.py`): a `turkeys` entry
  like the mouse. Scale 0.3-0.4 = a house cat, 1 = a big cartoon cat; `#94745e` = any coat (belly and stripes
  follow it). On all fours, a cat with a `path` **trots**: the legs swing in diagonal pairs with the ground it
  covers and settle when it stops (any creature part with a "stride" does this; sets.py `_trot`). Picture words:
  cat / cats / kitten / kitty (creature:cat).
- **Synth sfx:** `squeak`, `shh`, `shh_big`. **Picture words:** shush/shushed/shh (verb:shush), squeak (creature:mouse),
  goal (prop:soccer_goal), trees.
- **Signs over someone standing up high** (perch / fling): `"over"` ignores the height. Use a `pos` sign at the perch z
  + 7.2.

### Wind and stone kit: wind gusts, turning to stone, cracking free, the giant fan (2026-12-12)

Staging source: an earlier video's
`clips/<name>/make_plan.py`. Test: `python bounce/run.py bounce/scenes/slttest.py --fps 24 --sheet-only`.

- **Beat key `"gusts"`** `[{"at", "pos": [x, y, 3], "dir": [dx, dy], "dur": 0.9, "width": 10, "len": 22, "n": 26,
  "leaves": 14, "height": 6, "sound": true, "gain": 0.9}]`: white wind streaks racing along `dir` plus tumbling
  leaves (effect kind `gust` in render/sets.py) and a whoosh. Picture evidence `fx:gust` (wind, breeze, gust, whoosh).
- **Verb `stone`** `{"to": 0..1, "dur": 1.2, "freeze"}`: gray stone creeps up from the feet (legs 0-0.4, torso +
  arms 0.4-0.75, head + hair/hats 0.75-1). The colours keep their light/dark pattern, so clothes and the stuck face
  still read on a statue. `to: 1` also stops the breathing. Beat key `"stone": {"dad": 0.32}` starts a beat that gray.
  Rendered by `_stone_kit` in blender_render (object-linked material copies, a moving line in each part's height).
- **Verb `crack`** `{"face"}`: a stuck face cracks free: sparkle, impact lines, a `crack` sound, any stone gone.
- **Prop `giant_fan`** (8.9 x 4 x 10.6, blows toward +y; hub at z 6.2): `"spin": [[t, revs/s], ...]` turns the
  blades (eased between keys; any prop with a child empty named `fanspin` can spin). Turn the whole fan with a path yaw.
- **Hand props:** `broccoli`, `worksheet` (math page with a red "?").
- **Face `silly`** (crossed eyes, flared nostrils, tongue out).
- **Picture words:** wink, fan, stone/statue/gray, wind/breeze/gust/whoosh, crack, broccoli, math, confused,
  disgusted/gross, nervous, silliest/tongue/crossed/nostrils, smiling. laugh also accepts faces `laugh` / `cry_laugh`,
  cry accepts `cry_laugh`, sneeze accepts face `sneeze`, giant accepts `prop:fan`.

### Stomp and clap kit: stomping, clapping (2026-12-13)

Staging source: an earlier video's `clips/<name>/make_plan.py`.

- **Verb `stomp`** `{"who", "do": "stomp", "at", "n": 1, "face": "angry", "up": false, "keep"}`: fists balled down at
  the sides (pose `fists_down`), one leg kicks up, then slams down AT "at": thud, a dust ring at the foot, a ground
  impact, a body dip. `n` 2+ = a tantrum (legs alternate every 0.34 s). `"up": true` stops at the top with the leg
  raised. For a statue frozen mid-stomp, pose `{"arms.swing": (-14, -14), "arms.raise": (16, 16), "rleg.swing": 58,
  "torso.pitch": -6}` at 0 + `stone` to 1 (dur 0.01) at 0.12 (`statue()` in the make_plan).
- **Verb `clap`** `{"until", "face": "happy"}`: hands open and meet in front of the chest (loop kind `clap`, 7 fr per
  clap), a synth `clap` sound on every meet.
- **Picture words:** stomp/stomped/stomps/stomping (verb:stomp), clap/clapped/claps/clapping (verb:clap).
- **Races:** the `finish_ribbon` banner sits at head height, so cameras in front of runners look through it. Skip
  the ribbon (running + a sign is enough), or give it `"cover": true` and shoot from the side.

### Present kit (2026-12-04)

Creature `present[:color][:open][:hat]` through the turkey system (colors red, blue, green,
purple, pink, orange; `hat` = the Mayor's top hat). Extra turkey keys: `"shake": [["w1", "w3"]]` (rattle), and
`"trail": actor, "ahead": 1.5, "z": 2.0` to carry one in someone's arms. Props: soap, fruitcake, socks,
macaroni_necklace, macaroni_hat, glue_bottle, macaroni_pile, gift_box (hand); gift_pile, xmas_tree, paper_scraps (placed).

### Hanging kit: hanging chains, ropes, the Man in the Moon, sizes (2026-12-15)

- **Sets:** `yards_snow` / `yards_hole` (a hole in the roof) / `yards_spring` / `driveway_snow`: Leo's house with an
  attic dormer and a roof perch, Mr. Grump's yard behind a fence (x -13.5) with a 1-stud lawn pit (put `lawn_patch` at
  base z -1). Marks in the .json (porch, roof_hole, perch, dormer_sill, lawn_pit_centre, snowbank, moon_land). Never
  shoot these from behind the house (the back view is blank). `living_room` (look `cozy`): tree, gifts, fireplace,
  moon in the window, a ceiling at 11 that stays for low cameras; **the couch is a plan prop**:
  `{"prop": "couch", "pos": [0, -2], "scale": 1.4}` (1.4 so two kids can sit side by side). `sky_dawn` (town 90 studs
  below), `sky_clouds` (cloud sea 30 below), `moon_surface` (gold dome of radius 70: keep actors within ~6 of the
  origin). Looks: `dawn` (pink low, blue high, no magenta faces), `sky_high`, `spring`, `cozy`.
- **Creature:** `moon_face[:smug|open|grin|pout][:people][:level][:bright|:dim|:glow=t/v,t/v]`: 40 studs across at
  scale 1, base at the turkey's z (centre z + 20 x scale). Sky, top third: scale 1 about 60 behind (-y), z ~20. Yard:
  scale 0.24 with `:level`. Always `"solid": true` and frame it with `frames` boxes (its hide box is kid-sized). Turn
  it (yaw) toward the camera or the face reads sideways. `:glow=` times are seconds from the video start.
  `present[:colour]:holes` = the box with air holes.
- **Props:** trophy, lottery_ticket, kazoo, unicorn, slime_jar(_open) (hand); santa_hat, lawn_hat (`wear`);
  lawn_patch, snowbank, moon_crater, cloud / cloud_big / cloud_small, snowy_pine, window_frame, height_counter /
  _2k / _3k (swap them with show/hide on the word), jump_rope_end (placed).
- **Chains:** `{"who": "leo", "do": "grab_ankle", "of": "bea", "at": "w3"}` (`"hand": "one"` = one arm) hangs Leo
  from Bea's ankles from that word on; `"chain": ["bea", "leo", "dad"]` (top to bottom) or `{"order": [...],
  "anchor", "swing", "sway", "fall", "floor", "hands"}` keeps every link while the top person flies or drops;
  `{"who": "dad", "do": "let_go", "at": "w9"}`. Details: `add_chains` in plan_story.py, `moves/chain.py`.
- **Ropes:** `"tether": {"from": "couch" | [x, y, z] | person, "to": "bea", "len": 4, "snap": "w7", "thick": 0.11}`:
  a live rope to the waist that holds the person at `len` until the snap, then two flopping halves (crack + whoosh;
  a boing when it first pulls taut). Use `thick` ~0.11 (0.07 is hard to see on a phone).
- **Scoot:** `{"who": "bea", "do": "scoot", "to": "couch_l"}`: a seated slide to another seat (couch_l = +x end,
  couch_m, couch_r).
- **Breath:** gusts entry `{"at": "w12", "toward": "moon", "dur": 1.5}` (a creature id or [x, y, z]): streaks and
  flakes pulled into the moon's mouth; add `"sputter": true` for a breath that fails.
- **Sizes:** plan top level `"scales": {"bea": 0.8}` draws a character smaller from the feet (opt-in: without it every
  avatar renders the same size, whatever its avatar.json "height" says).
- **Picture check:** evidence `tether`, `tether:snap`, `chain`, `contact` (a beat with `contacts`); words moon, rope,
  ankle, ceiling, attic, treetops, snowbank, lottery, kazoo, unicorn, slime/glitter, thousand.

### Night home kit: night interiors, night windows, the oven, doorways (2026-12-17)

- **Night looks** (beat `"look"`): `room_night` (bedroom, bedroom_classic, leo_room, home_hallway), `kitchen_night`
  (kitchen, kitchen_doorway), `cozy_night` (living_room, living_room_doorway). The hall_night recipe (blue ambient,
  no sun) plus: the set's own lamps drop to the look's `lamps` (0.35-0.4; sets.build scales every light the set makes
  except ones tagged `night_keep`), `windows: "night"` swaps every window for a night card (render/night_kit.py: navy
  sky, stars, a moon, houses with snowy roofs), moonlight through the window and a soft cool fill from the camera side
  (faces stay readable, dark skin included: judge on full-res frames). What stays warm: the bedroom's laptop glow +
  nightstand lamp (string lights at 20 %), Leo's desk lamp, the hallway sconces, the living room's fire and tree. A
  look dict can start from one: `"look": {"base": "room_night", "ambient": {"strength": 0.6}}`. Old looks (`night`,
  `hall_night`) don't set `windows` / `lamps`, so earlier videos render as before.
- **Leo's window** (leo_room at night): the neighbour's gable with a big wall clock glowing red at 12:00, screen-right
  of the window's centre bar (about (5.8, -9.6, 4.7)). Plain night window instead: `"look": {"base": "room_night",
  "neighbour_clock": false}`.
- **`kitchen_doorway`:** the kitchen + a doorway in the screen-right wall (x -14, y -5..-1, 4 x 7.5) onto a dark hall
  (stand someone in it at about (-13, -3)); a real oven cavity behind the `oven_front` prop; a wall socket at
  (2.4, -7.27, 3.9); no fruit bowl. Surfaces `island` / `counter` as in `kitchen`.
- **`oven_front` prop** (kitchen_doorway: `{"prop": "oven_front", "pos": [0, -7.2, 0]}` in every kitchen beat): door
  with a dark glass window on a bottom hinge, a backguard on the counter with a 7-segment display (digits 0.56 tall)
  and four clock buttons, the plug in the socket with its cord. Keys on the prop entry:
  `"display": "off" | "12" | "7:40"` or `[["w3", "12"], ["w9", "off"], [2.1, "7:40"]]` (12:00 red + a red glow,
  7:40 warm white; off = dim 88:88 ghosts); `"blink": ["w5", "w9"]` (or `[from, until, half_s]`, default 0.35 s on /
  0.35 s off; a list of windows works); `"eyes": "w4"` or `[[t, true], [t, false]]` (two red keyhole eyes in the door
  glass); `"door_keys": [["w2", 0], ["w2+0.4", -90]]` (0 shut, -90 open, eased); `"press": ["w3", "w3+0.25"]`
  (buttons nudge in, a click each); `"unplug": "w6"` (the plug + cord loop leave the socket); `"sfx": false` mutes the
  automatic clicks / door / pop. Never `close` on it: `"on": "prop:oven_front"`, size `medium`, height `high` or
  ~4.2 (a chest-height camera from the front sits inside the island).
- **The plug Dad holds:** `{"who": "dad", "do": "hold", "item": "plug", "at": "w6"}` + the cord as a tether tied to
  the fist: `"tether": {"from": [1.75, -7.15, 3.55], "to": "dad", "hand": "r", "len": 6, "thick": 0.05,
  "color": "#1c1c1c", "show": "w6"}` (`"hand": "r" | "l"`: the fist instead of the waist, no length clamp, no twang;
  `"show"`: not drawn before then). Set `"unplug"` on the oven at the same word.
- **`living_room_doorway`:** the living room with the window narrowed to 5 wide at x +3 and a kitchen doorway
  3.4 x 8.8 at x -4.6 in the back wall; behind it a tiled kitchen nook (a cabinet on the screen-right side) with room
  for a statue at (-4.6, -15). The side table + lamp move to the other couch end (x +4.6). The mantel (top z 5.6,
  clock spot (-10.5, -9.9, 5.65)) is unchanged. Morning: look `cozy`; night: `cozy_night`.
- **Test:** `SET=<set> python bounce/run.py bounce/scenes/settest.py --fps 24 --sheet-only` for each set (add
  `--res 1080x1920` to judge faces).

### Balloon belly kit: swelling up, the POP, a let-go-balloon flight (2026-12-21)

- **Verb `grow` / `deflate`** `{"who", "do": "grow", "to": 1.6, "dur": 0.4, "at"}`: the belly swells (or goes down)
  WITHOUT sinking, on the same belly shell `sink` uses. Girth 0-1 = a normal to full belly (exactly as before); 1-2
  = swollen round like a beach ball (the shell is subdivided and cast toward a sphere, wider than deep). A rise / whoosh
  sound plays when it changes by more than 0.05 (`"sound": false` mutes it). `sink` is still capped at 1.0.
- **Beat key `"girth": {"dad": 1.2, "ladle": 1.6}`**: starts the beat that round (carry girths across segments with it,
  as `"bugs"` / `"stone"` do).
- **Verb `burst`** `{"who", "do": "burst", "at", "debris": "crumbs" | "gravy" | "#hex", "to": [dx, dz], "dur": 1.6,
  "zig": 4.5, "turns": 6, "deflate": 0.5, "spin": 540, "face": "scream", "fx": true}`: the POP. A glowing ring snaps
  open BEHIND the body (the face stays readable on the pop frame), ~30 chunks fly out sideways (never straight up the
  face) and fall, impact streaks, pop + punch + whoosh. Then the person shoots off along `to` (studs across / up;
  +x = screen left, so the default [-26, 22] leaves up and to screen-right) with sharp zig-zag turns, spinning, the
  belly going down to `deflate`. They stay where the flight ends: cut away or `hide` them. For a frame-1 hook start
  the beat already round (`"girth"`) and put the burst at w0. A 3rd value in `to` moves them along y too (out a back
  window: `[1.4, 2.0, -7.5]`). Carry a flight into the next beat with `"flying"` + a second burst with `"fx": false,
  "sfx": false, "deflate": null`.
- **`sit` `"already": true`:** seated before the beat starts (no sit-down on frame 1). Use it on every cut of a table
  scene; plain `sit` at 0 replays the sit-down on each cut.
- **Look:** girth up to ~1.2 reads as "ate too much"; 1.6+ reads as a ball. Faces stay readable at 1.6 from the
  front; from az > 60 the belly hides the face (shoot round people from the front 3/4).
- **Test:** `python bounce/run.py bounce/scenes/growtest.py --fps 24 --sheet-only` (fixed girths 0.6 / 1.2 / 1.6 and
  a 0 -> 2 -> 0 swell).

### Body kit: muscles, skinny, pants, abs, balloons (2026-12-22, ported from deividolivera219-tech's fork)

For rules that change a body ("every compliment gives you muscles", "lie and you get skinnier"). Verbs in
`plan_story.py`, drawn by `blender_render._body_kit` (only built for people who use it):
- `buff` / `thin` (`"to"`, `"dur"` 0.45): 1 = a muscly giant (wider torso, fat arms with biceps, 22% taller), 0 =
  normal, -1 = skinny as a stick. Springy ease with a little overshoot, a synth `grow` / `deflate` sound, dust when
  it goes big. It stacks with plan `"scales"`. A buff change in the first second counts as hook action.
- `pants_down` / `pants_up`: shorts at the ankles (denim piles), white boxers with a red band, bare legs.
- `abs` (`"to": 0` takes it off): a six-pack over the shirt in a darker skin tone, front only.
- `balloons` (`"n"` up to 8) stuffs balloons under the shirt; `pop_balloons` (`"to"`, `"every"` 0.17) bursts them one
  by one with a pop each.
- `rip`: the shirt tears at the shoulders (a tear sound, an impact and scraps). Pair it with `buff`.
- `float_away` (`"to": [dx, dy]`, `"h"` 14, `"dur"` 2.2): lifted off and carried away tumbling, like a bag in the
  wind. Good with `thin`.
- Beat `"body": {"leo": {"buff": -1, "pants": 1}}` starts the beat in that state.
- Dog poses: creature `dog:lie` (flat out, tongue on the floor), `dog:buff` (a bodybuilder dog), `dog:plank`.
- **Test:** `python bounce/run.py bounce/scenes/bodytest.py --fps 24 --sheet-only` (one still per state, the dogs at
  the end; `BACK=kai` adds a view from behind).

### Fight kit: punches, a high kick, guard, dodge, block, getting hit, auras, smears, ground cracks (2026-12-23, from sahilstha0007's fork)

Kid-safe cartoon fighting (fists and feet only, no weapons, no blood) for showdowns, sore losers and "in this town
you have to fight your shadow" rules. Motion in `bounce/moves/fight.py`, verbs in `plan_story.py`. Every strike
LANDS at `"at"` (the wind-up comes 0.2-0.3 s before it), so put `"at"` on the word the hit should land on.

```json
{"who": "leo", "do": "guard", "at": 0, "until": "w2"},
{"who": "leo", "do": "punch", "target": "jax", "at": "w3", "guard": "box"},
{"who": "leo", "do": "punch", "target": "jax", "at": "w6", "kind": "uppercut", "result": "knock", "dist": 2.5},
{"who": "mia", "do": "kick", "high": true, "target": "jax", "at": "w2", "result": "dodge", "side": "back"}
```

- `punch` (`"kind"` jab | uppercut, `"hand"` r | l) and `kick` with `"high": true` (a roundhouse, foot at head
  height) do both sides: the attacker turns to the target and steps in (up to 1.4 studs) so it connects, the target
  turns to face them, and `"result"` picks the reaction: `hit` (default: staggers back, pain face), `knock` (a
  crouched skid `"dist"` studs back with dust and a skid sound), `block` (forearms up, a soft hit), `dodge` (slips
  it; `"side"` left | right | back), `none` (no reaction: add your own, e.g. a `fall` on them at the same time).
  A whoosh on every swing; on a hit a punch sound, an impact burst and a camera shake (bigger for an uppercut, a
  kick or a knock; `"shake": false` turns it off). `"guard"`: settle back into that guard afterwards.
  Uppercuts and high kicks draw a **smear**: a bright curved motion streak along the swing, 4 frames, drawn like a
  cartoon motion line (flattened to face the camera and in front of the bodies, so it reads from any shot);
  `"smear": false` turns it off. `"crack": true` = the floor **cracks** under the target on the hit. Uppercuts,
  high kicks and knockouts (`"result": "knock"`) that land also **dip the music**: it drops out just before the
  hit (see beat sfx `"dip"`); `"dip": false` keeps it playing (a flurry of hits).
- **Ground crack** (any beat, not only fights): `"fx": [{"type": "crack", "at": "w5", "on": "leo"}]` or `"pos": [x, y]`;
  `"size"` (1 = ~2.5 studs across, 0.2-5), `"stay"` (seconds, then it closes up; default: to the end of the beat),
  `"sfx"` (default `crack`; false = silent). Jagged dark cracks race out in ~3 frames and lie on whatever floor the
  set built there (found by a ray at render time: the park path's top is 0.08, not 0). For landings, stomps, a
  giant's step. Pair with `debris` and a `shake` for a big one.
- `guard` (`"until"`, `"style"` box | brawler): fists up at the chin, a boxer's bounce.
- Single sides, for timing them yourself: `dodge`, `block` (`"until"`, `"from"`), `stagger` (`"from"`, `"power"`),
  `knockback` (`"from"`, `"dist"`). `"from"` = who hit them (a cast name or [x, y]); default: straight in front.
- `double_take` (`"target"`: who | [x, y]): glances at them, looks away, then whips back at `"at"` with a shock face,
  a little hop and arms up. Loop kind `"talk"`: explaining with both hands.
- **Aura** (beat key, `render/aura.py`, from the fork's `lookism-r6` branch): a glowing energy field around someone:
  tall flame shards that reach past the head, a ring on the floor, a soft glow, rising sparks and a coloured light
  that tints them and the floor. `"aura": {"leo": "rage", "jax": "#58b8ff"}`; presets `rage` (red), `calm` (blue),
  `gold`, `dark` (violet), `toxic` (green), `ice` (pale). A plain colour lasts the whole beat at full strength; a dict
  `{"color": "gold", "at": "w3", "until": "w7", "fade": 0.25}` flares up on a word and dies down on another. The
  flames always stand on the side away from the camera (never over the face), turning with the person. Not only
  for fights: powering up, a rule kicking in, being "chosen".
- **Staging:** place fighters about 2.8-3.2 studs apart facing each other. Side-on they are both in profile, which
  `check` lists as BACK; frame the attacker from a three-quarter angle (`"az": 30-45` on them) or use an exact
  side-on `"cam"` for the hit itself (no shot over 3 s anyway). Picture words: "punch / uppercut / jab" need a
  `punch`, "dodged" a `dodge` (or a punch / kick with a dodge result), "knocked" also accepts `knockback`.
- **Tested** 2026-12-23 on a 4-beat test clip (jab hit, block, uppercut knock, high kick dodge, double take, talk;
  auras: whole beat, flaring on a word, dying on a word, a hex colour, side-on people; an uppercut and a kick
  smear, a crack under a knocked-back target, an fx crack): picks of every contact,
  `check` clean apart from the expected profile flags.

### Weather: snow and rain (2026-12-21, ported from kimcm86's fork)

Weather that fills the camera's view. A beat key in `plan.json` (not the `"fx"` flag inside a `burst` verb):

```json
{"text": "In this town it snows when you lie.", "set": "driveway_snow", "fx": [{"type": "snow", "amount": "medium"}]}
{"text": "Then the rain came.",                 "set": "yards_spring",  "fx": [{"type": "rain", "amount": "medium"}]}
```

- `type`: `snow` (round soft flakes, slow sway) | `rain` (short light-blue streaks + ripple rings on the ground).
  `amount`: `light` (default) | `medium`. No lightning, no flashing; the picture is not darkened (use `"look"` for a
  grey day).
- The effect runs on the video's own clock, so the same `fx` on consecutive beats carries on across cuts without a
  jump. For the whole video put `"fx": [...]` once at the top of the plan (next to `"cast"`); a beat with `"fx": []`
  then has none (indoors).
- Start or stop inside a beat: `"at": "w3"`, `"until": "w9"` (word or seconds, like actions); it grows in / shrinks
  out over 0.6 s. To start mid-beat and carry on: `"at"` on the starting beat only, the same `fx` without `"at"` on
  the beats after. An `"at"` / `"until"` in the plan-wide default applies to every beat separately.
- Amount: rain `light` is faint at phone size, so use `medium` when the rain matters. On a white snow set the flakes
  read against the sky, not the snow: prefer `medium` there.
- Other keys: `"ripples": false` (rain without rings: on snow, or on hilly sets, because the rings lie flat at one
  height), `"ground": 0.0` (that height), `"seed": 7` (another pattern).
- Faces stay clear automatically: anything between the camera and a cast member's head shrinks away near the head
  (extras don't get this). Particles only exist inside the picture, in 3 depth layers.
- Cost: none measurable (12 preview frames: 7.2 s with snow, 7.5 s without, 2026-12-21).
- `make_video.py check` lists wrong entries as `FX: ...` (not a list, unknown type / amount / key, `until` before
  `at`, the same effect twice). A wrong entry is left out of the picture until it's fixed.
- Not there yet: rain doesn't stop under a roof or umbrella, rings don't follow hills or hide under puddles, no
  sound (add rain / wind with `"sfx"`), no wet ground.
- Code: `core/fx.py` (plan side), `render/fxlib.py` (Blender side), hooked in by `Scene.bake` (head centres) and
  `sets.build_effects` / `update_effects`. In a scene script: `import fx; fx.add(S, {"type": "snow"}, abs0=<start in
  the video>)`.
- **Test:** `FX=snow|rain|none AMOUNT=light|medium SET=driveway_snow python bounce/run.py
  bounce/scenes/weathertest.py --fps 4 --sheet-only` (6 angles x 2 pictures 0.25 s apart).

### How a beat starts: faces, lying, elevated, avatars (2026-12-23, ideas from anthonyFalter's fork)

Beat keys for where things already are when the beat opens (so a cut lands on the state, not on it happening):

- `"faces": {"mom": "sad_soft"}`: the face at t=0 (a `face` verb later in the beat still changes it).
- `"lying": {"mom": [x, y, z, yaw]}`: already lying on her back there, breathing (`z` 2.5 = on a bed top; yaw 0 =
  head toward -y). She doesn't get the standing idle. Same as `{"do": "lie", "dur": 0.01}` plus the sleep breathing.
- `"elevated": {"theo": 11.25}`: stands that many studs up the whole beat (a 2nd-floor window, a balcony, a roof).
  Nothing is built under him: pair it with a set or prop that has a floor there.
- `"avatars": {"noah": "noah_rune"}`: another avatar for this beat only (a transformation, a disguise). Extras
  never take that avatar either. For a change that happens on a word and lasts, use `become` (below).

### Turning into someone else: `become` / `unbecome` (2026-12-31, idea #109 Odd One OUT)

```json
{"who": "grandma", "do": "become", "into": "dad", "at": "w3"}
{"who": "grandma", "do": "become", "into": "dad", "how": "creep", "dur": 1.5, "at": "w3"}
{"who": "grandma", "do": "unbecome", "at": "w2"}
```

- `into`: a cast role (that role's look: with `"cast": {"dad": "red"}`, `"into": "dad"` draws red) or any built
  character's name (`assets/avatars_classic/<name>`). A name that isn't built stops `check` in plain words.
- `"how": "poof"` (default): a lumpy cartoon cloud of smoke (effect `poof_cloud`: laid out by `core/poof.py`,
  drawn by render/sets.py) over the whole body, head, hair and hats included, sized to the bigger of the two looks:
  big core puffs up the middle, mixed-size puffs jittered round them and small ones poking out, seeded from the beat,
  the person and the change so a re-render matches. Every puff is full on the frame before the switch and on the
  switch; before and after, each swells and thins out on its own timing (about 4 frames in, 6 out), with sparkles
  and a pop (`ui_pop` + `sparkle`, the turkey sounds). `shot_check --check` tests that every point of both looks'
  heads is inside a puff on those two frames.
  Under it the other look takes over: same spot, same facing, same pose, mid-move if they're walking. `"creep"`: the
  new look climbs from the feet up over `"dur"` (1.2 s) in three steps (legs, then the body and arms, then the head
  with its hair and hats), each step hidden by a small puff over just that part (full on that step's frame), with
  a twinkle and a soft sound.
- It **carries**: every later beat starts them in the new look (no `"avatars"` needed) until `unbecome` (back to
  their cast look, the same `how`), or a `become` into their own look. A beat's `"avatars"` still wins for that beat.
- The person keeps their name: shots `"on": "grandma"`, later verbs and `"place"` still mean her. Under the hood a
  stand-in body named `grandma~dad` copies every move and shows from the word (`plan_story._become_twins`), so there
  is never a pop before the word or two bodies at once; check messages after the change name it (`BACK:
  grandma~dad ...`), and the CUT, TINY, BACK and lead rules judge the look that shows.
- The picture check knows who's on screen: every beat carries `char:<look>` evidence for each look in it (the start
  looks, carried ones, and each `become`'s new look, also as `char:<role>` when `into` is a role), so a
  `picture_words.json` entry like `{"words": ["normals"], "need": ["char:mr_normal"]}` passes once Grandma becomes
  one. `make_video.py check --continuity` warns `LOOK` when someone ends a beat as one character and starts the next
  as another with no `become` (a `swap` in the beat before is fine).
- Extras never wear a look someone becomes. Held items and the outfit / aura go along to the new look; while a
  `creep` climbs, what they hold shows on the new look only (other effects on the person, flames or bugs, show on
  both for that second).
- Test: `python bounce/tools/shot_check.py --check` (no Blender) builds a become, a carried beat, a creep back and the
  picture and continuity checks.

### Tracking shots and `watch` (2026-12-23, ported from IpYosh's fork)

A camera that travels with something that moves, and people whose eyes follow it:

```json
"turkeys": [{"id": "pip", "style": "mouse", "at": [-9, 1.3, -90], "walk": [[0, 3, 1.3]], "speed": 7.25}],
"do": [{"who": "leo", "do": "watch", "target": "creature:pip", "until": "w6"}],
"shots": [{"track": "creature:pip", "az": 67, "el": 12, "reveal": {"at": 1.62, "until": 2.5, "who": "leo"}},
          {"at": "w7", "track": "creature:peach", "az": 49}]
```

- **Shot `"track"`**: `"creature:<turkeys id>"`, `"prop:<name>"` (a library prop, e.g. one flying on a `"path"`) or
  `"actor:<name>"`. The camera stays on it the whole shot, a touch ahead when it's fast, smoothed so it never jitters.
  `"az"` is relative to the way it faces when the shot starts, then held (the camera doesn't swing round when it
  turns; 90 = side-on from its left). `"el"` (default 7), `"distance"` (default from its size: mouse ~7, cat ~9,
  person 14), `"lift"`, `"lead"` (0-0.25 s), `"fov"`.
- **`"reveal"`** `{"at", "until", "who", "end_distance": 6.5}`: between at and until the camera rises from the
  thing to that person's face and eases back to end_distance: "it ran straight to ... ME". Put the reveal where it
  reaches them.
- The tracked creature is never auto-hidden as a lens blocker in its own shot (it is the subject).
- **Verb `watch`** `{"who", "target", "at", "until"}` (same target refs): the head (most of it) and the shoulders
  follow it, a beat behind, up to 58 degrees each way, looking down at small things; it fades when the thing goes
  behind them. It blends with `face`, `hop` and so on, and two people can `watch` each other. Chain two watches to
  switch targets (mouse, then cat).
- Test: build the fork's chase (`git show refs/forks/IpYosh:examples/chase/plan.json`, azimuths are relative here).
  Code: `camera/tracking.py`; wired in `tools/plan_story.py` (before the shots).
### Old Year kit: the Old Year, party hats (2026-12-22)

- **Creature `giant:old_year[:pinch|:carry|:fist][:down][:empty]`** (`render/creatures.py` `old_year()`, a branch of
  the giant, so it is always solid and counts as `creature:giant` for the picture check): an old giant in a long grey
  robe, bald with a white fringe, sad bushy brows, a white beard to the rope belt, a gold sash reading "2026" (his
  right shoulder to his left hip) and an hourglass on his left hip. ~9.3 tall at scale 1; one video uses scale 14
  (~130 studs). `pinch` = the RIGHT arm reaching forward-down, finger and thumb pinched (the left palm stays cupped);
  `carry` = the LEFT palm up at chest; `fist` = that hand closed on nothing; `down` = head tipped ~30 deg down;
  `empty` = the hourglass has run out (default: the last grains trickling). Grip points in `GIANT_FIST`
  (`pinch`, `carry` = the palm's top surface, `fist`), so `in_fist` works: stand someone in the palm with
  `"in_fist": {"leo": {"id": "oy", "dz": 0}}`. The palm's finger lip is ~2 studs at scale 14. Frame him with
  `frames` boxes, never `spot`/`close`. Haze swallows him in wide shots at this size, so use a look with no haze or a long one.
- **Prop `party_hat[:gold|pink|blue|green|purple|red][:crooked]`** (worn: `{"do": "wear", "item": "party_hat:pink"}`):
  a striped cone with a pompom; `crooked` = knocked sideways (after the snowbank).
- **Prop `armchair[:olive|rose|blue|brown]`**: overstuffed, faces +y, 3.2 x 3.0 x 3.6, seat at z 1.55 (propinfo
  `seat_h`, which `chain.prop_seat` now reads for any prop): `{"prop": "armchair:olive", "pos": [0, -2]}` +
  `{"do": "sit", "on": "armchair"}`. Olive = Mr. Fogg's, rose = Grandma's.
- **Set `fogg_room`** (`living_room.build(..., fogg=True)`): Leo's living-room shape without Christmas: grey-green
  walls, the fire out, a brown rug, an old TV screen-right (screen toward the chair, blue glow + a blue light), a
  bookshelf in the screen-left back corner, a coat rack, the side table + lamp + mug at x +3.4. Plan props: the
  armchair at (0, -2) and `house_clock:11:59` at (6.8, -11.6, 5.37) (the same spot as in Leo's living room, so the
  clock shots match). Look `cozy_night`.
- **Set `night_aerial`** (look `night_sky`, new: navy stars, moonlight from above, a blue ambient, haze from 45 so the
  town sinks into the distance): the floor is the Old Year's left palm at actor scale (top z 0, x -7..7, y
  -5.5..5.5; fingers curl into a ~2-stud lip along -x, the thumb rises ~5 at -y, the heel / wrist / robe cuff along
  +x; open-backed, so never shoot from beyond -y / +x). The night town is 85 below: lit windows, string lights, the
  square at (0, -15) with chair rows and the gold clock tower at (0, -22), Fogg's house with the roof hole at (46, 6).
  A warm glow from below-front lights the palm and faces; the moon is far out at +y. No palm (the fall):
  `"look": {"base": "night_sky", "palm": false}`. The set is static: the walk bob and the town drifting past are
  camera / plan work.
- **Left-hand holds:** any hand prop with `:left` goes in the LEFT hand with the same grip
  (`{"do": "hold", "item": "saucepan:left"}`; the picture check counts it as `held:saucepan`). Two saucepans +
  `clap` = banging pots.
- **Props:**
  - `saucepan` (hand: a long handle along +y from the fist, meeting the pan just under its rim).
  - `party_horn[:out]` (hand, held at the mouth with the `shush` pose: its hold_rot is solved for that pose, so it
    points straight forward from the mouth, the mouthpiece on the lips; rolled = a tight spiral hanging under it,
    `:out` = blown: a round striped tube ~3.2 long that droops and curls at the tip). Swap rolled -> out with two
    holds at the word. Its grip is solved for `shush` only: other arm poses put it off to the side.
  - `jump_banner` ("JUMP AT TWELVE!", 14 x 2.6, faces +y, hang it by its base z).
  - `kitchen_chair` (seat 1.7: stand people on it with z 1.7; `seat_h` for `sit`). Built in code, not the
    catalogue's Wooden Chair: plan props can only be library props.
  - `ceiling_hole` (faces DOWN: put it just under a ceiling, e.g. z 10.95 in fogg_room; dark sky + a star, torn
    plaster flaps and lath; swap it on with show at the word).
  - `plaster_chunk` (debris on paths).
  - `rooftop` (a snowy roof slab with lit windows and a chimney, 10 x 6.6 x 6.3) and `chimney` (2.5 x 2.5 x 5.5):
    slide them up on paths past the fallers.
- **Creature `giant:old_year:hand`**: only the right forearm and pinching hand, reaching straight down, the pinch
  point at the origin and the sleeve rising along +z (scale ~2.6 in fogg_room). Hide it above the ceiling and bring
  it down with z keys. `in_fist` knows its pinch (GIANT_FIST `hand` = the origin): ride the chair up with it.
- **Set `fogg_house`** (look `town_night`, new): the yards_hole set re-dressed as Mr. Fogg's house: a brown door, no
  wreath, every window dark, the porch and attic lights off, and warm lamp light pouring UP out of the roof hole
  (a point light + a spot aimed at the Old Year's face at about (-26, -42, 99)). `town_night` = `night_sky` with the
  haze pushed out to 90 so a giant 100 studs behind the houses stays crisp.
- **Putting his pinch in the roof hole:** at scale 14 the pinch is ~30 to his side and ~80 in front, so he stands
  ~100 back, at about (-11, -100) yaw 15, tipped ~31 forward (`pitch_keys`). His LEFT palm is ~50 from the pinch:
  get someone from one to the other with a `fling` (`from` the pinch, `to` the palm), not a slide.
  An earlier video's `clips/<name>/make_plan.py` has `solve_root` / `grip_world` for the maths.
- **`in_fist` additions:** a LIST of windows per person (`{"fogg": [{"id": "oy", "until": "w6"}, {"id": "oyc",
  "from": "w6+0.5"}]}`); `"dx"` / `"dy"` (studs, the creature's yaw frame) to sit someone in a chair that hangs
  from the pinch; and it is a final layer now (it sees the fling that ended before it instead of adding on top).
  A second grip on the same giant = a hidden twin (same `at` and keys, the other pose, `"show": 999`).
- **Shot additions:** `"cam": {"pos": [x, y, z], "look": [x, y, z], "fov": 50}` puts the camera exactly there (giant
  shots: the size-based framing pushes it hundreds of studs back); `"fov"`, `"el"` (+ = above looking down) and
  `"side"` pass straight to `camera/shots.py`.
- **Tower window:** `"look": {"base": "cozy_night", "tower_window": true}` in living_room adds the town's clock
  tower far off in the night window (screen-left, the face glowing gold). Leo's wall clock is the existing
  `house_clock:H:MM` at (6.8, -11.6, 5.37); name it `wallclock` in the beats.
- **Set `square_nye`** (look `town_night`; `town_hall_steps.build(..., nye=True)`): snow, amber hall windows, 15
  kitchen chairs facing +y in rows y 4 / 9 / 14 at x -10..10 (stand people on them: beat `"perch": {name: 1.7}`;
  hop off = `fling` to [x, y + 2.6], z -1.7, height 1.8, spin 0, land "stand"), the JUMP AT TWELVE! banner, string
  lights at z 13 on poles round the plaza (corners (+-23, -0.5) / (+-23, 24)). The tower's own clock is left off for
  the plan prop `{"prop": "tower_clock", "pos": [0, -18.3, 24.7], "time": "11:59", "hands_keys": [["w2", "12:00"]]}`
  (gold glowing dial; at 12:00 it flashes brighter). A low camera inside the plaza looking up sees the strings as
  big blurred bulbs: shoot the tower from outside it (y ~60).
- **More props:** `coffee_table` (3.6 x 1.8, top z 1.2), `pocket_phone` (ringing in a coat pocket, "LEO" on the
  screen, a soft blue glow; pair with sfx `phone_buzz`), `robe_pass` (the Old Year's robe sliding past a window:
  give it a `path` along x just outside the glass), `snowbank` (14 x 6, 4 tall).
- **Beat `"fireworks"`:** `[[x, y, z, at, colour="red", radius=9, trail=0.35], ...]`: a rising streak of `trail` s,
  then a spark burst and a light pulse (colours red / blue / green / white / pink / #hex; gold belongs to the Old
  Year's fade). `trail` 0 = a burst sitting ON something: a run of gold radius-26 bursts over the giant's body,
  edges first, then hiding him (`turkeys` `"hide"`) = he fades away like a firework.
- **Beat `"cam_floor"`:** cameras are clamped to z >= 0.3; `"cam_floor": -84` lowers it for that beat's exact
  `cam` shots (night_aerial with `"palm": false`, where the town is at z -85 and the sky is all there is at z 0).
- **Poses / loops / verb keys:** poses `cross_heart`, `fist_up`; loops `strain` (heaving someone's arm up: both
  arms up, a 6 Hz shake) and `shake` (shaking someone lying in front by the shoulders, sit beside them first);
  `fling` `"limp": true` (tossed asleep: no flailing); `lie`/`sleep` `"already": true` (lying from frame 1); `clap`
  `"sound": "metal"` (two saucepans clanging). Named poses reset a seated / lying body: pass a partial dict instead.
- **Upside down:** `{"do": "pose", "pose": {"torso.pitch": 180}, "snap": true}` flips the whole body (the legs are
  children of the torso; root.ground keeps the head at root.z). It also turns the face to the other side, so
  someone meant to face the lens upside down gets yaw 180 (and pitch 180 +- a tilt, e.g. 214 to tip the feet back
  into a snowbank). Head-first into a snowbank: that pose, then a `fling` `from` above to z ~1.5, land "none".
- **Beat sfx `"carry"`:** `[name, when, gain, seconds|None, "carry"]` rings on past the next change of place
  (story_render otherwise cuts every sound there): the midnight bong over the cut to the sky.
- **Beat sfx `"dip"`** (2026-12-23): `[name, when, gain, seconds|None, "dip"]` (or `"carry dip"`): the music drops
  out ~0.3 s before the sound and swells back over 0.35 s after, so it lands in silence (story_render writes
  `dips.json`, audio_tools/mix.py cuts the bed). For the one big moment: the slam, the giant's step, the reveal
  pop. Uppercuts, high kicks and knockouts do it by themselves (Fight kit). Use it sparingly: three in a minute and
  the music sounds broken.
- **Sounds (CC0 BigSoundBank, `build_sfx_lib.py --party <dir>`):** `party_horn_0..2`, `phone_buzz`, `crowd_far_0..1`
  (a muffled distant crowd roar).
- **Test:** `SET=fogg_room|night_aerial python bounce/run.py bounce/scenes/settest.py --fps 24 --sheet-only`.

### Hair, monsters, shadows, party props, storm (2026-12-23, from davidhagan3211-stack's fork)

- **Hair kit** (drawn by `blender_render._hair_kit`, only for people who use it):
  - `hair` `{"add": 1}` or `{"to": n}` (up to 12, `"dur"` 0.18): single curly cartoon hairs spring up on top of the
    head with a boing and a wobble, one per count ("every lie grows a hair").
  - `shave` `{"target": "jax", "until"}`: the doer runs `clippers` over the target's head with a buzz; clumps of the
    target's own hair colour fly off and land on the floor, and the target ends bald. Unlike `bald`, it hides only
    the HAIR accessories (hats and glasses stay). Hair = an accessory with `"hair": true` in its avatar.json, or a
    hair-like name (hair, bun, pony, braid, mohawk, ...).
  - Beat `"hair": {"jax": {"hairs": 3, "bald": 1, "lie_color": "#7a4a0c"}}` starts the beat in that state (each
    beat starts fresh: carry it into every later beat).
  - Picture words: hair / hairs / haircut, bald / shaved / shiny, clippers, shave.
- **Verbs:** `reappear` (back after `hide`, quietly: a few sparkles, no flash or hop; `appear` is the big entrance),
  `upturned` `{"x", "y", "z", "yaw"}` (flung onto something on their back, legs kicking up, dizzy),
  `boom` `{"x", "y", "radius"}` (a shockwave ring and dust on the ground, with a thud).
- **Creature `monster`** (our own build of the fork's idea): `monster[:#hex][:down|up|reach|point][:amber|red|green|blue][:calm]`
  in `turkeys`. A hunched blocky beast: huge shoulders and a hump, glowing slit eyes, tusks, curled horns, long arms
  with claws. The body is a dark shade of `#hex` (the person's colour) with stripes in the real colour so the viewer
  knows who it is. `calm` = round eyes, no glow. About 7.6 tall and 7 wide at scale 1; give it room (~5 studs from a
  kid's centre).
- **Avatar `shadow`**: a living shadow. Dark, see-through (plan_story fades it to 0.3 from the start of every beat; a
  `fade` verb still changes it), casts no shadow of its own, two glowing eyes and no mouth in every expression
  (`assets/generated/faces_shadow`).
- **Props:** `balloon_bunch`, `balloon`, `balloon_yellow` (string end at z 0), `cake` (a party cake on a gold
  stand; `birthday_cake` is the plain one), `scissors` (hand), `fence_panel` (a picket section to smash),
  `balcony` (floor 6 up), `toy_car`, `park_bench` (sit on it).
- **Look `storm`** (beat `"look": "storm"`): slate overcast sky, cold soft light, thick haze.
- **Sounds (synth, `audio_tools/mix.py`):** `clippers` (a buzzing hair clipper; give it a `dur`).

### Fire, promise lights, size, a busy town, smooth timing (2026-12-23, from noahchowdhury963-hue's fork)

- **Fire kit** (chunky low-poly flames that stretch, squash and turn every frame, a soft glow and a warm light):
  - Verb `fire` `{"state": "orange" | "blue" | "body" | "body_blue" | "off", "k", "dur"}`. orange / blue = a flame in
    the right hand (k 0.7 by default; the arm comes up, out to the side, unless `"pose"` names another pose or is
    `false`); body / body_blue = the whole body on fire (k 1). A whoosh or pop when it lights.
  - Props: `fire_pit` / `fire_pit_big` (stone ring, coals, a big fire), `fire_ring` (a wall of fire round the town,
    radius 34) / `fire_ring_near` (20) / `fire_ring_close` (12) / `fire_ring_blue`, `building_fire` (flames and smoke
    off a building front), `flame` (one standing flame), `fireball` / `fireball_blue` (throw them on a `path`),
    `candle_holder` / `candle_holder_melted`, `ash_pile`, `burnt_handprint`, `broom` (hand).
- **Promise lights:** verb `orb` `{"state": "glow" | "black" | "off" | "burst", "k"}`: a glowing ball over the head
  with rays and orbiting sparkles (black = a dark churning ball with a purple rim and smoke wisps; burst = a shower
  of gold stars, then it's gone). Look `gold` (beat `"look": "gold"`): warm gold glow over everything. Prop
  `sky_lights`: hundreds of floating lights (place it at the town centre).
- **Size:** verb `size` `{"to": 2.0, "dur": 0.5}`: grows giant (or shrinks, `"to": 0.5`) about the feet, back with
  `"to": 1`. Framing and the picture check ("giant") use the drawn size. Not `grow`: that one swells the belly.
- **Busy town** (plan.json, opt-in): `"group_sizes": [2, 3]` turns the standing extras into little groups chatting
  (one talks and gestures, the others look, nod, laugh), kept 6 studs from the story; `"life_min": [walkers, groups]`
  gives every beat at least that crowd (a beat with `"quiet": true` keeps its own), with groups right behind the
  story when `group_sizes` is set.
- **Smooth timing** (plan.json, opt-in): `"anim_style": "smooth"`: Roblox Studio timing instead of our snappy one
  (softer springs, poses over ~6 fr, the head and arms trail the body, slower turns, everyone breathes and shifts
  weight; seated / lying people start down on frame 1). `"walk_style": "big"`: longer strides, arms swinging over
  the whole step, shoulder twist. `moves/style_smooth.py`; the default profile is back for the next video.
- **Faces:** plan `"face_set": "<name>"` uses `assets/generated/faces_<name>/` for expressions first (a character's
  own faces folder still wins); `"face_rest": {"red": "smug"}` (actor or avatar name) is the face shown whenever no
  expression is keyed.
- **Watermark:** plan.json or settings.json `"watermark": "My Channel"`: small see-through text low in the frame,
  under the captions (not on clean.mp4, so thumbnails stay clean). Off by default.
- **Sets:** `town_square` (a clock tower with steps and a door, shops round a plaza, benches, lamps; walk lanes and
  spots for extras) and `clock_top` (out on a ledge under a giant clock face, the town far below). Their clocks use
  the new `clock_face` / `clock_hand` props (hand: yaw 90, path pitch = -(clock angle)).
- **Props:** `pizza_box_closed`, `birdseed`, `stopwatch`, `backpack` (lying down), `duck_night_light`,
  `promise_poster`.
- **Tool:** `tools/import_obj_avatars.py` turns your own Roblox Studio avatar export into characters (CHARACTERS.md).

### City street, a house with stairs, a classroom with desks, camera feel, captions, grade, voice, music (2026-12-23, from risstxx8-hue's fork)

- **Sets:**
  - `city_street`: downtown, with shop fronts (awnings, signs), apartment blocks, glass towers, a 4-lane road with
    parked cars, crosswalks, traffic lights, a bus shelter, a bench. The near side has its own shops, cut away when
    the camera is behind them. Lanes and spots for extras.
  - `living_room_stairs`: inside a house, with a wooden staircase up to a landing and an upstairs door, the front
    door and coats, a sofa (seats `sofa1`-`sofa3`), a coffee table (surface `coffee_table`), a TV wall. Not our
    `living_room` (the Christmas one).
  - `classroom_desks`: 8 student desks in two rows each side of an aisle (seats `desk1`-`desk8`, facing +y), a
    chalkboard ("TEST ON FRIDAY!") and the teacher's desk (surface `teacher_desk`) on the front wall (az 180 to see
    them), cork board, cubbies, windows. Not our `classroom`.
  - Give anyone who sits a `place` near their seat: a shot framed on someone with no place aims at the middle.
- **Camera feel per shot:** `"drift"` (%/frame of slow zoom), `"orbit"` (deg in the ease-out), `"orbit_drift"`
  (deg/frame: a slow sideways glide round the subject), `"pan"` (deg). `python bounce/tools/plan_camfeel.py
  bounce/clips/<clip> [--mingap 1.0]` makes a plan's camera calmer: it drops cuts under 1 s apart (not in the hook)
  and gives the shots a repeating glide / hold / push mix (tracking and exact cameras are left alone; the old plan
  is kept as plan_before_camfeel.json and every run starts from it).
- **Punch-up pass (the other direction):** `python make_video.py punchup <name> [--max 2.0] [--faces] [--apply]`
  splits every hand-written shot holding longer than `--max` s into fresh angles, on word starts (`"wN"`), never
  under 0.6 s. Each new shot is tried with check's camera rules and swapped or left out if it would add a problem,
  an angle repeat or a half-out-of-frame warning, so `check` never gets worse. It also turns down angles check would
  pass but that look weak: a sign panel in front of the subject's face, a sign the shot before showed (a counter over
  a head) cropped or gone, the subject turned over 45 deg away, and wide shots of one person; mostly close and extra
  close reaction shots come out. Cuts no angle passes are left out (it says why). Tracking, over-the-shoulder, exact
  and `"follow"` shots stay as they are. `--faces`: a stronger face on new single-person close-ups (happy -> joy,
  sad -> teary...) and sometimes a pose with it. It only shows what it would add until `--apply` (the old plan ->
  plan.prev.json). Added items carry `"punchup": true` and a new run replaces them, so hand edits are kept. Run
  `pacing` before and after: most of our videos are already over one shot a second, so this is for the slow ones;
  `--max 1.0` is the fast compilation look. Running `plan_camfeel.py` afterwards would drop its sub-1 s cuts.
- **Nudge marks off the camera's line:** `python make_video.py nudge <name> [--apply]`. Two people at the same x
  (or y) line up with the camera: one covers the other's face (BLOCK), or a hand-written shot quietly turns up to
  135 deg off its `"az"` to see past them. `check` lists both as `~ marks:` warnings (not counted). Nudge moves
  the one in front (else the one behind) a step sideways, square to the camera's line, off their `"place"` mark:
  1.5 studs at most, only while they stand on it, never out of the set's stage, and only when check's rules on the
  rebuilt beat find nothing new. Dry run until `--apply` (the old plan -> plan.prev.json).
- **Turn flagged hand-written shots (#105):** `python make_video.py angles <name> [--apply] [--json]`. Automatic
  shots try other angles when the first is blocked; hand-written ones get the same search here. For each shot
  `check` flags with BACK, BLOCK, INSIDE, EDGE, CUT, TINY, COVER or a sign cut off in it, it tries turning the
  shot's `"az"` 20, 40, 60 then 80 deg each side (a TINY one also one size closer), first for an angle that clears
  all of that shot's problems, then for one that clears some, and keeps a turn only when the rebuilt beat has
  fewer problems and no new problem or warning kind. Subject, height and move stay as written; track / over / cam
  shots are left alone. `world_az` shots turn too: read the suggestions for deliberate reverse shots. Dry run until
  `--apply` (the old plan -> plan.prev.json), then `check` and look at the sheets.
- **Fewer cuts (for the fast ones, #79):** `python make_video.py fewercuts <name> [--target 1.4] [--max 2.8]
  [--two-shots] [--apply]`, or the Fewer cuts box in the video page's Pacing section. When `check` warns about the
  pace (over 70 cuts a minute), it merges a hand-written shot into the one before it, shortest pairs first, until a
  shot holds `--target` s on average. A pair merges only inside one beat (every beat starts with a cut, so the floor
  is about one shot per beat), on the same subject at sizes one step apart, with the merged shot under `--max` s,
  never in the first 3 s (the hook), never across a `kick` or `crash` or a tracking / over / exact / `"follow"`
  shot. A `punch` on the later shot moves onto the held one (the push-in stays, without the cut); two punches stay
  apart. `--two-shots` (opt-in) also lets a speaker + reactor pair become one shot of both (2-3 people or props,
  no close-ups, standing 5 studs apart at most), at the earlier shot's angle, straight on or the later's. Every merge
  is tried with check's camera rules on the rebuilt beat and refused if it adds a problem or warning kind that
  wasn't there (one fixed and another made is still refused). Dry run until `--apply` (old plan -> plan.prev.json).
  Most of our videos stage a cut to the one reacting, so same-subject merges alone take only a few cuts out; with
  two-shots achoo went 85 -> 77 a minute. Then `check`, `pacing` and a preview: look at the two-shots.
- **Compare two looks (#81):** `python make_video.py compare <name> --beats 2-4 --a '{}' --b '{"camera":
  "measured"}'`, or the Compare two looks box under the beats. Before changing a whole video's camera, animation
  style or grade, render a few beats both ways: each side is a throwaway copy with those plan.json top-level keys
  changed, the beats are drawn at the preview's size (a side that changes nothing reuses the frames already drawn),
  each half gets its own grade, and the two play side by side with the voice under them in `<video>/compare/`. The
  numbers next to it come from the built cameras: on achoo's beats 2-3 the measured camera pushed +11 %/s with a 62
  deg lens against +4 %/s and 51 deg. The sound keys (music, music_db, loudness) aren't compared: only the voice
  plays. Fades, captions and on-screen signs are left out.
- **Captions:** `"captions": "caps_top"` (one CAPS word at a time above the heads, Montserrat; clashes with a
  "title" caption) or `"lower_mid"` (small lowercase words a little lower, thin outline), in plan.json or
  settings.json. Highlights still work in both.
- **Grade:** plan.json `"grade": "rich"`: darker and more saturated than `vivid`, stronger texture (`"none"` = no
  grade; `story_render.py --grade` still overrides).
- **Voice:** settings.json `"voice"` -> `"clear": true` (or `make_voice.py --clear`): cuts the low boom, good with
  `"pitch"` above 1. `python audio_tools/tape_voice.py bounce/clips/<clip>` re-voices a finished clip in the
  sped-up "tape" style (Kokoro spoken slowly, played x1.3), fitted to the existing word times, so no re-render:
  then `make_video.py post <clip>`. Old voice and timings are kept as *_before_tape.
- **Music:** `python audio_tools/music_gen.py bounce/clips/<clip> [--seed 3] [--key 0] [--bpm 128]` writes an
  upbeat instrumental the length of the video to audio/music.wav (used instead of the shared music); it's busy,
  so try plan `"music_db": 16` for louder or leave the default. `"music": "upbeat"` (plan or settings) makes it
  automatically at mix time instead.

### Fish, living drawings, a donkey on the ice, and quick stills (2026-12-23, from samjennings975-oss's fork)

- **Fish town:** creature `"fish[:blue|:pink|:gold][:crown]"` (scale 0.5-0.8 small, 3-4 for a giant talking one): its
  tail always wags; the entry's `"talk": [["w3", "w9"]]` flaps its jaw. Hand props `fishing_rod`,
  `fishing_rod_backwards`, `fish`, `fish_blue`, `fish_pink`. Sets `river` (the riverbank outside town) and
  `underwater` (the river bed; look `underwater`: blue haze, light from above).
- **Drawings come alive** (render/doodles.py): creatures `doodle_dog[:pee]`, `stickman[:0..3|:roll]`,
  `dragon[:cry]`, `potato_cat[:scream]`; their mouths move in the `"talk"` windows and their legs while they travel.
  Props `sketchbook`, `sketchpad`, `dragon_drawing`, `cat_drawing`, `pencil`, `pencil_stub`, `eraser`, `pee_puddle`,
  `pee_arc`, `toon_school` (+ `toon_school_bit`, `toon_school_bit2`, `school_rubble`), `giant_pencil`, `giant_eraser`.
  Verb `erase` (`{"who", "do": "erase", "part": "Left Arm", "at"}`): the end of that limb is rubbed out from then on.
  Sets `school_yard` (the lawn in front of a cartoon school), `paper_world` (inside a child's drawing: a giant sheet
  on a desk; use the giant pencil / eraser) and `void_black` (nothing: black).
- **Winter** (moves/donkey_moves.py, render/donkey.py, render/winter_kit.py): creature `"donkey[:scarf][:snow]"` acts
  from its entry's `"acts"` list (walk, run, plod, slide, crawl, slip, splat, stand, sit, rear, shake, hop, stomp,
  point, turn, look, face; see the docstring) and `"talk"` windows; a hidden stand-in follows its head, so a shot can
  be `"on": "<its id>"`. Verbs `skate` (`"path": [[x, y], ...]`, `"until"`, `"style": "pro" | "wobbly"`, `"trail":
  false` = no skate marks) and `laugh` (`"until"`, `"big"`). Beat (or plan-wide) `"outfit": {"man": ["scarf:#c0392b",
  "boots"]}`: scarf, boots, skates (lift the wearer onto the blades) or a woolly hat, worn all beat (a beat's `outfit`
  wins over the plan's). Props `boot`, `boot_skate`, `skate_blade`, `hammer`, `workbench`, `danger_sign`,
  `ice_crack`. Sets `frozen_lake`, `lake_shore` (the snowy road round it), `snow_village`, `cabin` (seat `stool`);
  looks `winter`, `winter_dusk`, `cabin`.
- **Also:** beat `"lead": 1.5` starts the beat that long before its first word (action before the line); creature
  `"pigeon:hat"` wears a little top hat; sounds `dragon_roar`, `dragon_sob`, `crunch`, `burp`, `pee`, `snap`;
  settings.json `"gpu_backend": "opengl"` for laptops whose Blender needs it; captions are drawn on several frames at
  once (faster post).
- **Quick look:** `python bounce/tools/stills.py bounce/clips/<clip> [--beats 0,3-5] [--at 0.2,0.8]` renders a
  few small stills of every shot onto one sheet, without drawing the whole video.

### A steadier background, a fuller export, outfit options (2026-12-23, from RollyPanda's fork)

- **plan.json `"stable_background": true`:** less flicker from frame to frame, for busy or detailed backgrounds:
  no haze, softer bloom, no fast GI, no shadow jitter, plain school brick on `school_front`, cutaway walls opened for
  the whole shot (not popping mid-shot) and floating signs that just appear (no pop-in). Off by default; worth a try
  when a preview shimmers.
- **Export:** the final mux keeps every frame (`-shortest` could drop the last one or two when the audio ends a hair
  early) and puts the MP4 index first, so it starts playing at once on the web.
- **Painted outfits (`rbx/outfit.py`):** a top can take `"collar": "ribbed_crew"` (a raised ribbed crew neck) and
  `"cuff_width"` (sleeve cuffs, default 0.10); `paint_atlas(spec, meshes=...)` paints onto R6 meshes you already
  have instead of reading them from a Roblox install.
- **Fonts:** the OFL licence texts now sit next to the fonts (`assets/fonts/LICENSES.md`).

### Music box music and caption colour (2026-12-23, from yashhhh200's fork)

- **`"music": "musicbox"`** (plan.json or settings.json, or Settings -> Music on the dashboard): a creepy wind-up
  music box, a minor arpeggio with bell partials, a soft bass, echo and a slow wobble, made on the spot to the
  video's length. Good for spooky "In this town" rules.
- **`"caption_color": "#FFE600"`** (plan.json, else settings.json): the spoken-word captions (`word`, `group`,
  `caps_top`, `lower_mid`) in that colour instead of white. Highlighted words keep their gold / red, titles stay
  white, and in `group` the word being said stays the bright yellow.
- Their GitHub Actions render workflow is parked with the other ideas for rendering without this PC, not built yet.

### From ypv6wbr4mt-a11y's fork (2026-12-23)

- **`make_video.py check <name> --through`** (or `python bounce/tools/clip_check.py <clip>`): builds every beat in
  Blender without drawing (about 10 s a beat) and lists body parts, held / worn items, creatures and moving props
  going through the floor, walls, props or each other, only what's in the picture (render/clip_scan.py). Contact on
  purpose: beat `"touch_ok": {"fogg~sandbox": "he dives in"}` (both names in the line; it's printed, not counted).
  Copies of one thing (`counter`, `counter.001`) are one line. Off by default: `check` stays fast.
- **Renders pick up after a crash:** if Blender dies part way through a beat, run.py drops the newest frame (it may
  be half written) and draws again from the first missing one; it gives up when a try draws nothing new (5 tries).
- **`give`:** the taker lowers the gift to a carry 0.45 s after the hand-off (it stayed up in front of their face).
- **Verb `kneel`** {"until", "depth" 0-1, "already"}: down on one knee (or crouching to hide), up again at "until".
- **Lanes:** a set lane's 5th value 1 = one-way (everyone walks x0,y0 -> x1,y1, no head-ons). Beat `"seed"`:
  reshuffles the extras (default: the beat number).
- **Fades:** beat `"fade_out": 0.9` (its last 0.9 s sinks to black) and `"fade_in": 0.6` or `[0.4, 0.6]` (black for
  0.4 s, then up), on the finished frames; a word caption never hangs over the black after a fade_out.
- **Beat `"lightshow"`** (render/lightshow.py): `{"kind": "flicker", "at", "until", "depth": 0.8}` (the set's lamps and
  sky light stutter), `"off"` (`"level": 0.2`: lights down), `"alarm"` (`"pos": [[x, y, z]]`, `"energy"`, `"rate"`: red
  lamps pulse; put them under the ceiling). Only the set's own lamps dim (props' glows and effects keep theirs);
  the picture's exposure follows so self-lit sets darken too.
- **Beat `"lights"`** (2026-12-29, hand_on_the_wall): `[{"pos": [x, y, z], "energy": 600, "color": "#ffd9a0",
  "radius": 1.0, "shadow": true, "at", "until"}]` adds plain point lamps for the beat (only `pos` is needed; `at` /
  `until` switch it on and off). For a story spot the set's lamps don't reach: a palm on a night maze wall, a slab end,
  a face in a dark hall. Keep it out of frame (it has no bulb) and motivated (near a lantern, the moon side). A
  `lightshow` doesn't dim these. Point lamps fall off fast: ~400-900 at 4-8 studs from the subject.
- **Beat `"confetti"`**: `[{"at", "area": [x0, y0, x1, y1], "z": 14, "n": 120, "dur": 3, "colors"}]`.
- **Looks:** `neon` (night city), `neon_room`, `cavern`, `city_dusk`, `purple_storm`, `black`, `academy_sunset`
  (golden hour). Any night look can set its own `"sky"` ramp and `"stars": False`.
- **Props:** coin, coin_pile, coin_cart, ledger, ledger_open, trash_can, statue, statue_mustache, paintbrush, donut,
  donut_box, vault_door, vault_lever, bread, glass_door, hover_car, cell_bars, cage_door, watering_can, chandelier,
  chandelier_off (hangs down from its origin: pos z = the ceiling). Doors swing / slide with a prop `path`.
- **Creatures:** moss_bear, paper_moth, glass_tiger, storm_jelly, magnet_giant; `:shadow` on any style (`dog:shadow`)
  = a black silhouette, purple eye slits where the creature uses the shared eyes.
- **Sound:** sfx `coins`; settings.json `"voice"` -> `"stability"` (0.45) and `"style"` (0) for ElevenLabs.
- **After `final`, verify also warns:** true peak over -1 dBTP, a video frame count that doesn't match the drawn
  frames, the voice under 6 dB over the music (mix.py now writes the levels it used to the clip's `mix.json`).
- Parked, not built yet: their neon city kit, the academy kit and bank set, and the element powers.

### Angle-repeat warnings (2026-12-23, from blackkingdom204-eng's fork)

- `make_video.py check` now warns (`~ angle:`, not counted as a problem) when a cut goes to nearly the same
  angle as the shot before it: under 20 degrees round, 10 up or down, and 25 % closer or further on the same
  spot. Counted inside a beat, and across beats in the same set. The same view carried on into the next beat
  is fine. Fix it by changing the side, height or size. The camera rule comes from that fork's skill (a
  separate three.js engine, so none of its code is used); its other ideas are parked, not built yet.

### Fork review round 2

- **Plan `"hook"`** (idea from Ricky-001-2's fork): `"hook": "NOBODY CAN LIE"` puts the rule as a big yellow
  Fredoka banner near the top of the frame, popping in at the start and cutting out at the end of the first beat.
  Or `{"text": "...", "until": 2.5 | "w6", "color": "#facc15"}` ("w6" = word 6 of the script; a `\n` in the text
  breaks the line). Long text wraps to up to three lines and shrinks to fit. It can't be used with
  `"captions": "caps_top"`, which sits at the same height.
- **Beat `"caption_y"`** (samjennings975-oss's fork): `"caption_y": 0.86` moves that beat's spoken captions (single
  words and groups) to 86 % down the frame instead of 61 %, off a face or a sign. 0.1-0.92; a caption goes by the
  beat it starts in. The watermark sits at about 0.77-0.8, so use 0.86+ or 0.7 and under. Titles don't move.
- **Faster caption shadows** (samjennings975-oss's fork): the soft shadow is blurred on a strip around the words,
  not the whole frame. The same pixels, about 3-5x quicker per caption.
- **Beat fx `"glitch"`** (idea from arnavbisht1115-cmyk's fork): `{"type": "glitch", "at": "w5"}` tears the picture
  for 0.3 s (or to `"until"`): bands of the frame slide sideways and the colours split, with a short camera shake
  and the `ui_glitch` sound. `"amount"` light / medium / big, `"shake": false`, `"sfx": false` or another sound,
  `"seed"`. Drawn on the finished frames, under signs and captions.
- **`"prop_pops": true`** (plan.json, else settings.json; idea from renzovisser069's fork): a soft pop each time a
  prop or creature appears mid-beat (its `"show"`), unless a story sound is already within 0.15 s. Off by default.
- **`make_video.py voice <name> --fit [--words Nubi ...]`** (`audio_tools/fit_voice.py`; idea and method from
  kimcm86's fork, rewritten for every voice): a new voice for a video that's already staged or drawn, fitted to its
  word times so nothing on screen moves; then `post`. Each sentence (a quote with its "says Tali.", long ones split
  at a comma pause) is spoken alone with the settings.json voice, sped or slowed to the old sentence's length (never
  into the next one), put at the old start, made as loud as the rest, with loud syllables softened. `--words`: only
  the sentences with those words. Writes `audio/vo.wav` (old: `vo_before_fit.wav`) and `captions.json` (marked
  `"by": "fit_voice"`, the new voice's word times for the captions); `timings.json` stays. ElevenLabs is asked once
  per sentence, Kokoro and Edge up to twice. A later plain `voice` goes back to the original take. Measured on the
  demo with Kokoro: words moved 0.07 s on average, 0.17 s at most.
- **`"say"`** (plan.json, or settings.json `"voice"` -> `"say"` for every video; kimcm86's fork): `{"Nubi":
  "Nooby"}` respells names for the voice only, in `voice` and `voice --fit`; the script, captions and word times
  keep the real names. `python audio_tools/make_voice.py bounce/clips/<name> --say Nubi` shows the respelling and
  (with Kokoro set up) the sounds Kokoro reads.
- **Small verbs and keys:**
  - `sidestep` (Mauuuu111): `{"to": [x, y]}` or `{"x": 4}`, one step there without turning (a half step back
    works too); `"dur"` 0.6. A later walk starts from the new spot.
  - `swap` (mo10salih-ops): `{"with": "mia"}`, a flash and sparkles on both for a body swap; swap their
    `"avatars"` in the next beat.
  - `freeze` (ypv6wbr4mt-a11y): time stops for them (no breath, drift or settle; they keep their colours, unlike
    `stone`). `"until": "w9"` thaws, `"sound": false` drops the ding. `unfreeze` lets go; beat `"frozen": ["mom"]`
    = still all beat.
  - `tremble` (pearbearr): `{"until": "w9", "amp": 1.0, "face": "scared"}`, shaking with fear.
  - `drop` `"feet": true` (torreslarry242-spec): lands standing up, with the jumps' crouch. Fall puffs follow plan
    `"scales"`, so small people make small puffs.
  - `turn` with `"dur": 0.6` (kimcm86): a slow, smooth turn instead of the snap. Add `"steps": 4` to turn on small
    steps, head first; `"side": "r"` turns a half circle to the right.
  - Poses `"bow"` and `"strain"` (wwrzky568t-boop): a deep bow with the arms forward, and a stiff, failed bow.
  - `pose` with `"dur": 0.5` (tfburgosamador-spec): a slow, smooth move into the pose instead of the snap.
  - Followers `"face": "sleep", "face_at": "w3", "face_step": 0.05` (kietsmall161203-arch): the whole crowd
    changes face on a cue, one after another.
  - Beat `"sun_az": 134` (kimcm86): the sun comes from there in that beat, so a shot looking against the sun keeps
    faces lit. Beat `"dof": -1` turns the background blur off for that beat (`>0` = that f-stop; `--dof` wins).
  - Beat `"bus_y"` / `"bus_speed"` (wwrzky568t-boop): the school bus's lane and speed.
  - Shot `"width": 0.7` (robloxclipsvx-sketch): how much of the frame a group spans (0.9 by default). Shot
    `"height": "raised"` (seiussfy3): a gentle 20 deg look down, between chest and `high`; flat held props read.
  - settings.json `"voice"` -> `"elevenlabs_model"` (Ricky-001-2): the ElevenLabs model, default
    `eleven_multilingual_v2`; `eleven_v3` gets the nearest stability it takes (0, 0.5 or 1).
  - Already ours, so not added: `show` with a poof (`reappear`), `trail_fwd` (turkeys' `"ahead"`), `stand_on`
    (`elevated` / `perch`), beat `"flash"` (fx `flash`), shot `"fov"`. Camera `to_on` needs
    kimcm86's camera, which we don't have.
- **Checks and render tools:**
  - CUT (seiussfy3): someone's body hangs half out of the frame, group shots too. A problem (counted) for a lead:
    a shot's only subject, or in a group shot anyone the beat's `do` lines are about (`"who"`) or aimed at
    (`"target"`, `"on"`, `"of"`, `"to"`, `"with"`). A bystander in a group shot or an extra only gets a warning
    (`~ frame:`, not counted).
  - `make_video.py check <name> --continuity` (seiussfy3, cut down): warns about jumps across the cut between two
    beats in the same place: TELEPORT (more than 2.5 studs), POSTURE (sitting / standing), REAPPEAR, and PROP JUMP
    (also across places). `"cut_ok": "why"` on the later beat silences its cut. Opt-in, because finished videos cut
    on purpose a lot; their PLACE JUMP rule is left out, town stories change places
    all the time.
  - See-through props (negro0935, torreslarry242-spec): `glass_door`, `cell_bars` and `cage_door` (and any prop with
    `"clear": true`) never count as BLOCK; the shot check looks through them.
  - Props that grow or shrink on their path (a 7th value, the scale) are checked at their size at that moment
    (ypv6wbr4mt-a11y). Someone swallowed under the floor is no EDGE problem (kietsmall161203-arch).
  - Captions draw a word Fredoka can't (Vietnamese ơ, ư, ạ...) in Baloo 2 (OFL, `assets/fonts`;
    kietsmall161203-arch).
  - Plan `"fps": 30` (or 60; env `STORY_FPS`; kietsmall161203-arch): the video's frame rate, 24 by default.
    Smoother motion; a render takes about fps/24 times as long. `verify` expects the plan's rate.
  - Plan or beat `"mirror": "dark"` (relaxdosevl1): the bedroom mirrors are empty dark glass, nobody shows in them.
  - `python bounce/tools/bleep.py bounce/clips/<name>` (jukez625, rewritten): a 1 kHz bleep over every script word
    written with a `*` (`sh*t`); the captions keep the stars. Run it after `voice` / `voice --fit`; the clean voice
    stays in `audio/vo_clean.wav`, so it's safe to run again. What the voice says for a starred word is up to the
    voice: give it a `"say"` spelling if it reads the star.
  - Already ours or not needed: snow kept off the lens (our weather starts 6 studs out), look `"base"`, the fast
    quality (`final --fast`). Their ground fog washed our sets out and showed a hard edge: parked. Things on a
    wall hiding with their wall was inside their own set.
- **Sets** (all in `render/setlib/`, each with its notes at the top of the .py; the camera side is +y, so most
  have nothing to see from behind):
  - `prison` (wwrzky568t-boop): a cell block on two tiers along x, the cells on the back wall. Look keys
    `"night": true` (dark, the lamps on) and `"lights"` (lamp strength, 1).
  - `library` (janivalajit-tech): a grand spooky library with a red carpet, two-high walls of bookshelves, aisles
    to hide in and a locked gold door at the back (y -44). Look `library`.
  - `clock_room`, `tower_stairs`, `stranger_den`, `xmas_home`, `xmas_town` (ypv6wbr4mt-a11y): the room behind a
    clock tower's face with shelves of glowing jars (`"jars_empty": true` = all dark); an endless tower staircase
    climbing along +x, height (x + 14) / 2, for `climb` (look `tower`); a villain's dark round room with photos and
    hourglasses; a living room on Christmas Eve; a snowy Christmas town square under a clock tower (look
    `xmas_night`). The last two take `"clock": "11:58"` and `"lights_out": true` (every light out).
  - `snow_street`, `xmas_living`, `xmas_square`, `fogfloor`, `treetops` (torreslarry242-spec): a snowed-in street
    with snowmen and a closed school (dusk); a Christmas living room with a mantel, stockings and a tree; a snowy
    square at night with a NAUGHTY LIST board; the forest floor under a fog ceiling with glowing mushrooms (look
    `fogfloor`); a town of decks high in the trees with vines across the gaps, over a sea of fog (look `fog`).
  - `dino_plain` (negro0935): an open prehistoric plain with nothing within 230 studs, for giant creatures, and a
    volcano far back.
  - `forest_camp` (geromejose16-hub): a dark pine clearing with a campfire (look `forest`).
  - `mansion`, `tiny_house` (philmmmm-maker): a white three-storey mansion on a lawn, with a tiny roofless shack far
    off at (-110, 6) for a reveal; inside that shack.
  - `apartment_hall`, `apartment_bedroom`, `lantern_plaza` (kietsmall161203-arch): a red apartment corridor at night
    with numbered doors and an open doorway for a `door_leaf`; a bedroom at 2 a.m. high over the city, through a
    real window; a plaza on a lantern festival night under a huge full moon. New prop `full_moon` (scale it up).
  - Looks for them: `forest`, `library`, `fog`, `fogfloor`, `tower`, `xmas_night`.
  - Maze look keys `"overgrown": true` (Adria418): weathered stone, thick ivy, creepers, bushes, flowers and
    roots on the hall walls, grass and litter on the hall floor, greenery in every maze cell. Add
    `"claw_marks": true` for claw marks in the hall walls. Beat or plan `"look": {"overgrown": true}`. Off by
    default; with it off the maze sets render the same, pixel for pixel.
  - Not taken: `birthday_room` (our `dining_room` is already the clear table), the moon set (we have
    `moon_surface`), the maze camp (too close to a known film's camp). The sets' `cell_door` and `giant_key` props came with the
    next batch (below).
- **Creatures** (beat `"turkeys"`, `"style"`; pictures with `python tools/asset_previews.py --only creatures`):
  - `trex` (`trex:open` = jaw open), `stego`, `longneck` (negro0935): cartoon dinosaurs, ~7.4, ~4.6 and ~10 tall at
    scale 1; scale them 2-4 on `dino_plain`.
  - `ghost` (negro0935): a glowing sheet ghost, kid-sized, floating (use `"hover"`). `ghost:sad` frowns;
    `ghost:cap|beanie|bow:#hex` gives it a coloured hat to tell ghosts apart.
  - `snowman` (Ricky-001-2, with negro0935's melt): `snowman[:evil][:melt][:nohat][:#scarf]`. Evil = glowing eyes
    and a light; melt = drips and a puddle.
  - `dog:talk` (Ricky-001-2): the mouth wide open; swap it with a plain `dog` (show / hide) for a talking dog.
    `dog:#hex` = its coat.
- **Props** (beat `"props"`; pictures with `--only props`): `cell_door` (wwrzky568t-boop; a sliding barred cell
  door, see-through for the shot check), `giant_key` and `key_stand` (ypv6wbr4mt-a11y; the key turns about its root
  with a path pitch), `lights_string` (ypv6wbr4mt-a11y; a glowing garland ~12 wide), `candy_cane` and `sack`
  (wwrzky568t-boop; both held), `gingerbread`, `gingerbread_burnt`, `snow_globe`, `snow_globe_shaken` (negro0935;
  held; shaken = a blizzard inside). Not taken: their `present` / `present_pile` (we have `gift_box` /
  `gift_pile`) and a string of lights shaped for one story's house.
  - `police_car` (nose to +y, a glowing light bar) and `police_radio` (held) (Mauuuu111).
  - `rain_cloud` (base at z 0, the rain hangs 4.6 below it: float it over a head), `umbrella` (held, open) and
    `window_broken` (a wall panel with a smashed pane, shards and the ball) (philmmmm-maker).
  - `red_door`, `server_screen` and `stone` (a small held stone; the size was listed already, the prop wasn't)
    (arnavbisht1115-cmyk).
  - `clock_hand_min` and `clock_hand_hr` (pearbearr): a giant clock's hands, 6.4 and 4.4 from the pivot to the
    tip; they turn about their root with a path pitch.
  - `light_switch` and `light_switch_off` (negro0935): z = its centre, on a back wall; swap them with show / hide.
- **Effects:**
  - Verb `extra_arms` (Mauuuu111's `arms4`, renamed; `core/extra_arms.py`, `render/extra_arms_render.py`): a second
    pair of arms below the first. `"pose": [lsw, lra, rsw, rra]` (swing / raise in degrees) or `"reach": [[x, y,
    z], [x, y, z]]` (where the lower hands go, torso space: y forward, z up), with `"dur"`; `"wrap": 1` closes them
    round the waist from behind; `"drain": true` turns them grey and sleeveless from then on; `"rider": true` shows
    the thing on the back they belong to, `"head": [turn, tilt, peek]` moves its head; `"show": false` hides the
    pair; `"items": {"Left Arm": "phone"}` puts props in the lower hands.
  - Glowing eyes (the idea from ypv6wbr4mt-a11y's element powers): `{"do": "wear", "item": "glow_eyes:red"}`
    (red, blue, green, purple, yellow, white, orange or `#hex`; `:one` = only one eye) sits over the face and glows.
  - Ice (Adria418): `stone` with `"ice": true`, or beat `"stone": {"mia": "ice"}`, turns them pale blue, glassy
    ice instead of grey stone. Frost crystals flash out and an ice sound plays as it closes (`"sound": false`
    drops it); `crack` on someone in ice bursts it off in chunks that land and melt, with an ice-shatter sound
    (pearbearr; effects `"frost"` / `"shatter"`, sounds `ice_freeze` / `ice_shatter`).
  - Head flames (negro0935): plan `"flames": 1.0` gives everyone a flame on top of the head; beat `"flames":
    {"mia": 0.3}` (or `"flames_all"`) sets the size a beat starts at. `flame` `{"to": 0 | 0.15 | 1 | 1.6 | 10+,
    "dur"}` grows, shrinks or puts it out (a whoosh and sparks for a big flare, smoke when it goes out); `flicker`
    `{"low": 0.25, "dur": 0.6}` dips it and brings it back. `hat_off` / `hat_on` hide and show hats, so the flame
    sits on the hair.
  - Signs (philmmmm-maker): `{"hearts": 2, "empty": 1}` instead of `"text"` is a heart meter (red hearts, then grey
    ones); `"shake": ["w3", "w6"]` makes a sign tremble between those times (not a sign that follows someone).
    Hearts are world signs only, not `"screen"` ones.
  - Swing seats follow the swing set's `"scale"` (philmmmm-maker, Ricky-001-2), so `sit` on `swing1` lands on a
    big swing's seat.
  - Parked: Lile-stu's decals and `prop_motion.py` (the joints of converted models) belong to their Roblox model
    importer (parked on the issue for importing Roblox models), and no fork had a volume fog to take. negro0935's "coatings" weren't in their code.
- **Fixes:** floor holes keep their shape across render jobs (seiussfy3); EEVEE's name on Blender 4.2-4.5
  (tfburgosamador-spec); `give` turns the short way (Ricky-001-2); renders wait out a GPU that hasn't woken up
  yet, up to 30 minutes (seiussfy3); the mix stops when a video has word timings but no `vo.wav`, `NO_VOICE=1`
  allows it (kimcm86).

### The measured camera and the cutting pace (2026-12-27, #2)

Numbers from [Stupi9/snx-style-skills](https://github.com/Stupi9/snx-style-skills) (MIT), found in sahilstha0007's
fork: 1,448 shots measured from the 20 most-viewed Roblox-look "In this town" Shorts.

- **`"camera": "measured"`** (plan.json, top level) switches a video to the camera tuned on those numbers
  (`STYLES["measured"]` in `camera/shots.py`; `"classic"`, the default, is the old camera, so old plans render
  exactly as before). It never stops: every shot is a straight dolly-in at a constant +12.7 % a second, no ease in
  or out (`move: "hold"` still creeps ~1.5 % a second); a normal lens (62 deg, wides 76, close-ups 52; a shot's own
  `"fov"` wins); and about 1 shot in 3 gets a slow dutch roll of 2-5 deg at 3.3 deg a second riding on the push
  (picked from the beat and shot number, so a re-render rolls the same way). A shot's `"amount"` still adds an
  opening move; punches and kicks work as before and add on top.
- **`"roll"`** on a shot: degrees of slow dutch roll (`-4`, `3`), or `0` for none. Works with both cameras.
- **`"crash"`** on a shot: `"wN"`, a fast speeding-up push into the shock word (0.3 s, +110 %, or +80 % on the
  measured camera; `"crash_amount"` changes it). Put the cut right after it.
- **Pace:** the popular Shorts hold a shot about 1.4 s (most 0.8-2 s, longest ~3.4 s), about 43 cuts a minute. Ours
  ran 60-90. `check` now warns (not a problem) past 70 cuts a minute, and the pacing report's "busy" flag starts
  at 1.2 shots a second. Let one shot cover two or three lines instead of cutting on every one.
- A wider lens puts the camera closer for the same framing, so a plan switched to the measured camera can get new
  BLOCK or SIGN problems in `check` (achoo beat 9 did): fix them with an `az` or size like any other.
