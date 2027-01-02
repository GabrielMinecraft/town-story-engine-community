Staging/animation lessons caught while making videos, so we stop repeating them. Grouped by topic; the test or note a
lesson came from is sometimes in brackets. Skim this before staging a new plan.json. Add new lessons to the matching section
(not a per-video list), and merge them into an existing entry when it's the same problem again.

## Workflow

- **Edit `bounce/clips/<name>/make_plan.py`, not plan.json** (the script generates it).
- **`make_video.py new --text "..."` breaks on scripts with quotes in PowerShell:** write the script to a file and use
  `--script <file>`.
- **PowerShell `Set-Content` on a JSON file also adds a BOM** and `json.load` then fails (picture_words.json, and
  plan.json: the render dies with "Unexpected UTF-8 BOM"): edit JSON with Python, or
  `[IO.File]::WriteAllText(path, text, (New-Object Text.UTF8Encoding $false))`.
- **PowerShell `@( @('a', 'b' + "`n" + 'c') )`:** the comma binds before `+`, so the second line is dropped. Use the
  edit tool for multi-line replacements.
- **PowerShell `$r=@( @('old','new') )` with ONE pair flattens to a plain 2-item array**, so `foreach($x in $r)` walks
  the strings and `$x[0]` / `$x[1]` are their first characters: `.Replace('d', 'o')` rewrote every "d" in
  hand_on_the_wall/make_plan.py (rebuilt from a word list, checked by regenerating an identical plan.json). Use a
  Python replace script with a JSON pairs file that aborts on a missing or non-unique match. Also: PowerShell
  variables ignore case (`$P` overwrites `$p`). [hand_on_the_wall]
- **Things high up (a wall clock) can't be framed with a `spot`** (it's always at floor level): make the thing a lib
  prop and frame it with `"on": "prop:<name>"` (wall_clock_0..3 in front of town_hall's clock).
- **`voice` reuses audio/vo_raw.mp3 unless `--redo`:** after changing script.txt, `voice <name> --redo`; the TTS
  reads a trailing hyphen ("I'm b-") as "dash": write a cut-off as "I'm bor...".
- **A voice fix after staging: `voice --fit`, not `--redo`.** `--redo` re-times every word, so every action and cut
  moves; `voice <name> --fit [--words Name]` speaks the sentences again fitted to the old times (then `post`). Made-up
  names: plan.json `"say": {"Nubi": "Nooby"}` before the voice. A later plain `voice` goes back to the original take.
- **Write script.txt without a BOM** (PowerShell `Set-Content utf8` adds one): it lands in the first caption.
- **`make_video.py new` splits a beat at "Mr."**: merge it back.
- **`story_render.py --segs 0,5,10`** re-renders only those beats (then re-joins and re-mixes everything): ~40 s per
  beat at preview quality instead of 7 min for the whole preview.
- **Contact-sheet thumbnails are too small/dark to judge faces** (especially on a night look). Pull the full-res
  `frames/XXXX.png` before deciding a shot is wrong, and trust `check`'s face angle over a squinted sheet.
- **`check` now sees set geometry** (2026-12-16, `tools/set_geo.py`): BLOCK / INSIDE / COVER name "the set's
  <piece>" (trees, benches, bins, walls, toy box, bed...), and SIGN checks every floating sign is readable in some
  shot. First run on old videos: in one the bedroom toy box hides ~38% of whoever stands at the desk, in
  another the bed hides Red, in a third Grump is behind the yards_snow bank, and most videos have a
  sign whose letters run off the frame edge in a close shot. Still look at the sheets: the check samples two
  moments per shot.
- **A `belly_slide` `"prone"` with `to` = where they already lie has no direction** and starts them at yaw 0 (they
  swing round in the first frames): give it a small slide the way the body points.
- **Every `parked_bus` `"leave"` fires its own pull-away sound,** so a follow-on beat that keeps the bus moving
  doubles it (heard as a fresh wind-up at the cut): use `"sfx": false` on the follow-on beat's `parked_bus`.
- **`living_room` mantel: stockings hang across its whole front** (x -14.1..-6.9, front y about -9.1, z 3.7-5.3),
  so a forward reach at shoulder height toward the mantel clock (e.g. the `draw` loop) goes into one; raise the arm
  overhead and stand at y >= -7.5. The side walls are at x +/-17: an actor within ~2 studs of one clips raised
  arms into it, and an az that puts a medium shot's camera past x -17 shows the wall's cut end. `check` caught
  neither.
- **`Actor.bounds()` ignores plan `"scales"`** (the renderer scales from the feet): shot_check corrects for it, but
  camera framing (`shots.frame`) and `S.collisions()` still use the full-size body.
  A character recipe's own `"scale"` (e.g. 0.667 for a big-headed mascot) IS applied by `bounds()` (2026-12-22); doing that for plan
  `"scales"` too re-framed a finished video and gave it 2 new problems (beat 10 BLOCK, beat 18 COVER), so it stays opt-in.
- **A mascot-style recipe with its own `"scale"` (big ball head, 0.667 body): first preview rendered**
  (2026-12-22, the demo with Mia's part played by the mascot). Walking, faces and the camera framing read fine.
  Sitting sank it 0.5 studs into the bench (the recipe scale was applied about the root under it, not its butt on
  the seat); `Actor.world_of` now keeps the contact point, so it sits on top. Second test: run, fall, get_up, jump,
  `sleep` on the bedroom bed (lies on the mattress, head higher than a normal kid's: the ball head), a dining chair
  (`"already": true`) and walking through maze_deadend's tiny door (5.6 tall: the ears clear it) all read fine;
  nothing mascot-only went wrong. Ears that are part of the head mesh: `bounds()["top"]` counts them
  (`top_extra`), collisions don't.
- **A camera outside a room's wall hides the furniture on that wall too** (bedroom: the bed is part of the left
  wall's cutaway group; a `"follow"` shot tracked a sleeper to x -16.8, past the wall at -12, and the bed vanished
  under her). `check` doesn't see it. Keep bed shots on the room side (`"az": -45` with `"world_az": true` in
  `bedroom`), and from the foot of the bed a sleeper shows the top of the head (BACK), any character. [castdemo]
- **school_front's bus-stop bench sat people facing the backrest** (model yaw 270 vs SEATS yaw 0): turned around
  2026-12-22, it now faces +y like the park's benches. [castdemo]

## Voice and timings

- **The aligner can still lose a voice's last words** (it lost its path near the end and dropped every word after:
  7-21 words in 7 of 21 videos). Mostly fixed in `narrate.aligner()` (2026-12-22): default beams first, the old wide
  beams only when they miss, a lost tail re-aligned on the leftover audio, years read as spoken ("2019" = twenty
  nineteen: that was one video's). Re-measured on all 21 videos: lost tail words ~100 -> 36; already-aligned words
  don't move. Still lost: **two videos (last 14 and last 21 words)**: `fill()` now places those over the
  speech (skipping pauses) and `voice` lists them as "guessed" in `timings.json` and in its output. Check the
  captions of the listed words; fix by hand in `timings.json` if they drift. [demo]
  Padding is NOT the fix (tested 2026-12-16); `voice` pads 0.6 s + fades 30 ms for the ending only.
  Speeding a voice to atempo 1.25 (a too-short `--target`) can make the aligner fail on every word.
- **Re-running `voice` on an old take used to change its speed** (no `--target` meant 89 s: one video went 60.6 ->
  69.3 s, out of step with its plan and renders). Fixed 2026-12-22: without `--target` / `--redo`, `voice` keeps the
  take's speed (timings.json `"speed"`, or worked out from the old length), so it only re-aligns. Re-aligning
  it that way moved 0 of 258 words; demo's last 6 words move up to 0.8 s earlier (they were spread over the
  tail silence by the old aligner), so re-render demo's last beats if you re-run it. [demo]
- **ElevenLabs + tidy cut "squeaks" at exactly 60.0 s** (the final s still at -30 dB): faded 30 ms, padded 0.35 s,
  timings duration 60.35.
- **ElevenLabs out of credits:** `voice` no longer falls back to edge on its own (2026-12-23: the script is never sent to an online voice nobody picked); run `python audio_tools/make_voice.py <clip> --provider edge` to use it. Check the voice line in
  the output before moving on.
- **Edge voice dropped the connection 3 times in a row**, then worked on a later retry: wait and rerun `voice --redo`.

## Directions and facing

- **+x is SCREEN LEFT** with the default camera (on +y). Two people facing each other: the one at the larger x needs a
  positive yaw, the one at the smaller x a negative yaw. Moving a sign "+x" moves it toward the left edge.
- **Runners going toward +x need a negative `az`** (world_az), toward -x a positive one.
- **Two-person shots need `"world_az": true`:** without it `az` is relative to the subjects' facing, and couples angled
  toward each other come out BACK / BLOCK.
- **A `follow` shot that starts before a `run`** takes its angle from the old facing: use `world_az` aimed at the run
  side.
- **A runner heading at a giant faces away from any camera behind them:** shoot from the side they run toward and
  check BACK.
- **Two people facing each other are pure profiles** (`give` turns them face to face): use `give` `"cheat"`, or cheat
  them toward the camera (yaw +-50).
- **`whisper` with a `to` TURNS the whisperer** (toward the listener + a cheat toward the camera). A later sneeze /
  blow-back goes opposite THAT facing, not her `place` yaw.
- **`point` at someone BEHIND the pointer twists her away from the lens (now flagged by BACK, #105):** the feet keep
  their yaw while the torso / head turn toward the target and the arm swings back, so a frontal shot can end on the back
  of her head. BACK now reads the posed head, not just the feet. Place the pair facing each other first (larger x = positive yaw),
  and cut to a two-shot (`"on": [pointer, target]`, `world_az`) on the point so the target is in frame. The demo's
  Mia / Leo hallway beats had this (yaws -60 / 60 = back to back).

## Spacing and collisions

- **A Roblox R6 body is ~4 studs wide (arms included); keep people >= 4 apart.** More when moving or posing:
  - side-by-side runners ~5 studs between lanes (at 2.6-3.2 the swinging arms CLIP)
  - people cheering (`both_arms_up`) ~5 studs
  - follower crowds `gap` >= 3.9 and `row` >= 4.2 (followers jitter +-0.35); a crowd turned ~55 deg needs gap ~4.6,
    row ~4.3 (the check uses world-axis boxes)
  - a belly slide beside a line of extras >= 4 studs off the line's axis
  - an egg/creature >= 2.6 from a person, unless it's meant to touch them (`"touch"`)
- **A follower block starts walking right away** (not when the leader does): if the leader waits before running, the
  crowd runs into him. Start the leader at the beat start.
- **"Reach" creatures (clock_man, gatekeeper) need a 6+ stud root-to-root gap** at scale 1, or the arms CLIP; let
  close framing sell the contact.
  - seated people side by side need ~5.5 studs (knees + arms): town_hall pews hold 2 a side (a / b)
  - flat props/creatures (boards) on a seat: the check box follows the long side (shot_check `board` styles)
- **Rows of seats facing the stage:** the stage-side camera on row 3 looks straight through row 2 (BLOCK / camera
  INSIDE someone). Put the background crowd in the row BEHIND the subject, not in front.
- **Two-shots of people facing each other** (Leo in the pews, Plank on the stage) always fail BACK / BLOCK: use
  singles, or cheat both toward the same side camera (yaw 140 and 40, camera az 0..90).
- **Two people at the same x (or y) are collinearity traps:** most BLOCK reports trace back to that. Offset them in
  both axes.
- **`hug` with people ~5 apart doesn't touch** and reads as two profiles: start ~2.8 apart, or skip it.
- **Meant-to-touch pairs:** `contacts` window on the beat (someone in bed + someone on its edge; a `shove` fling that
  passes in front of the shover), turkey key `"touch": "<name>"` (a bug on an arm), lib prop `"cover": true` (a quilt
  over someone).
- **`touch_ok` only quiets `check --through`:** the "bodies overlap" problem (two kids holding hands 3.4 apart)
  needs the beat key `"contacts": [["leo", "bea", 0, "end"]]` too.
- **`pull` doesn't walk the puller in:** at 4.2-4.6 studs the hands grab air. Stand pullers ~3.5 from the target
  (e.g. (-3, -10) and (2, -10) for someone at (-0.5, -12.5)); two pulls on one person don't fight (the target never
  moves). [zz_hotw_test]
- **Moving props that end where a fallen body lies trigger BLOCK** (a mailbox landed on Fogg's head): send them farther
  than the faller's landing spot (blow distance + ~3).

## Camera and framing

- **BACK fires at 70 deg, not 80.** A line of people facing -x is a profile from the default camera: shoot it from
  az 40-70. Lying bodies are skipped; bodies on the sea (z -3.45) are not.
- **`"wide"` comes out tiny** on a `frames` box, a spread group or across the school_front lawn (mostly empty ground).
  Use `"medium"`.
- **Groups more than ~6 studs apart come out tiny in 9:16** (no TINY warning on group shots). Keep groups within ~6
  studs, or cut between singles.
- **Shots on a bending/crouching person follow the head down to the floor:** frame it with a spot on where they
  stand.
- **Big things (a giant, a hill) and small props:** `spot` / `prop:` / `close` shots on them put the camera next to or
  INSIDE them (toes filling the frame, a solid green frame inside a hill, inside a door, a blurry blanket). Frame an
  invisible `frames` box the size of the thing instead.
- **...but not for a really huge giant:** `"wide"` on a `frames` box pushes the camera hundreds of studs away (size =
  projected span of the box / frame height, wide = 0.25): beat 0's 112-tall box put the camera beyond the street and
  the Old Year was a speck behind the trees. Give giant shots an exact `"cam": {"pos", "look", "fov"}` instead.
- **Giant faces need the frame width, not the height:** the Old Year's face is ~38 studs wide at scale 14 and a 9:16
  frame is only ~0.56 as wide as it is tall, so a face close-up needs the camera ~130 back at fov 40.
- **`el` is + when the camera is ABOVE, looking down**; a fixed `el` also sets the camera height from the framing
  distance (el -35 put the camera 36 studs up in the air, not in the yard).
- **The camera focuses at its look point, so a far look point blurs everything near the lens into soft blobs.**
  The top-down drop (look 85 below) turned the giant's fingertips 5 studs from the lens into a pink blob that could
  read as something else; a camera over Fogg made him a pink smear; the square's string lights (z 13, a strand at
  y 24) became huge glowing bulbs in a low shot looking up at the tower. For any shot aimed far away, keep everything
  near the lens out of frame (move the camera past it, or outside the plaza).
- **Cameras are clamped to z >= 0.3 (anim.CAM_FLOOR)**, silently: in night_aerial with the palm off (the town at
  z -85) every low camera was lifted into the sky, so the giant's face shot ended up 24 studs higher and too tight,
  and a "from far below" wide became a high one. Beat `"cam_floor": -84` lowers it.
- **Lying x, y = the HIPS:** the head lands ~1.5 further toward the yaw. Aim close-ups with shot_check's own
  `_bounds(actor, t)["head"]` instead of guessing.
- **`prop:` frames the prop's START position:** cut away as soon as a flying prop leaves.
- **`spot` at someone's feet shows only legs:** frame the person, low (height 1.8), from the side their face points.
- **Camera heights:** falls and fall_backs `"high"` (a low camera shows only legs); perched people perch z + 3.4
  (`"chest"` looks up at their knees, `"ground"` too); subjects on the sea a numeric height like -1.4.
- **Slides:** `"medium"`, the camera in FRONT of the slider's face (az = their yaw), `"follow": 0.6`, a low numeric
  height (1.8) so the lifted face reads. `wide` + `follow` at az 60+ drove into set dressing. A camera riding a slide
  passes everyone in the line (the coach filled the frame): use a steady shot for the trip, then cut to the reaction.
- **`follow` shots on a runner past trees / lamps / benches drive into them:** use a static spot, a shorter run, or
  `"chest"` height instead of `"ground"`.
- **Portrait frames are narrow:** at fov 50 the frame is only ~0.47 x distance wide (about +-8 studs at 23 studs
  away), so a brief's "camera at X looking at Y" often loses the subject sideways. Project the key points before
  rendering (u = right, v = up, |u|,|v| <= 1 = in frame), and put high wides / inserts on a `frames` box (TINY and
  BACK are not judged on a box). [hand_on_the_wall]
- **`run` covers ~21.4 studs/s (walk ~12, scurry ~14.8):** a brief's "~17 studs in ~1.6 s" run finishes in 0.8 s.
  Start the run later or lengthen the path; check the arrival time against the next cue. [hand_on_the_wall]
- **A run waypoint (`"stop": false` then a second `run`) is the way round a corner:** a straight line from a side
  gap to the hall's middle clips the gap's edge (maze_hall's left gap y -36..-24). [hand_on_the_wall]
- **Lines read best from the front** (az 75-90 for a line facing -x) so they recede into depth; from az 0-30 only 3
  profiles fit. Turn a shot on the FIRST person 25 deg off the line's axis, or they hide the rest.
- **Anything flung toward the camera shows only its back** and lands in front of the lens: shoot from the side so the
  fling crosses the frame, and use `"pose_at"` after the landing. Same `"pose_at"` trick for someone who starts lying
  and gets up.
- **Cameras that look toward the sun wash faces out blue-white** (school_front: looking toward +x). Turn people toward
  +y and keep the camera az between about -60 and +60.
- **Faces get covered by:** tall hand props held with `rarm.twist` 20+ (use swing ~62, twist ~-6); a tissue box / pie
  at chest height in a close-up (medium, ~30 deg); `hands_on_head` in a close (use `shrug` + a scared face); a custom
  arms-high yawn pose (use `both_arms_up`); a whisper hand from the hand side (shoot the whisperer from her LEFT; the
  engine now cups with the far hand); a shush hand in `close` (use `medium`).
- **White-outs:** never shoot a sneeze head-on (camera 50-65 deg off its facing, `aim` the puff away); big `puffs` at an
  impact or near a face white out the shot for half a second (keep them away from faces, let motion + sound sell it).

## Beat effects

- **`"fx"` per beat (2026-12-22): shake, flash, tint, vignette, debris** (core/fx.py docstring; test
  `scenes/beatfxtest.py`). Rendered in a full video (fxdemo, 2026-12-22): blocks and glass burst at a fall and
  settle, the shake moves the lens ~1 % (medium) / ~2 % (big), tint and vignette sit under the captions. Debris pieces are ~0.3-0.6 studs: tiny in a wide shot, so
  use `"size": 1.5-2` there; they land on z = `"ground"` (0 = the floor), so on a raised floor or a table set
  `"ground"`. Pieces fly any direction, so keep the break 6+ studs from the camera. A tint / vignette with no
  `"until"` runs to the cut. Flash / tint / vignette are drawn per segment, so the colour grade goes over them.
  [beatfxtest]
- **A step-shake that runs into the next shot blurs it** (the "high" top shot looked out of focus): end it with
  `"until"`.
- **Snow `fx` with a low camera under a dark sky:** the flakes nearest the lens blur into big white blobs. Leave the
  snow off for a ground-low shot looking up.

## Signs

- **A sign the set keeps hiding or the frame keeps cropping: make it a screen sign** (`"screen": true`, 2026-12-22;
  see the plan_story.py docstring). Drawn on the finished frames, it is always readable; with `"over"` it tracks the
  head on screen. In a close shot a head sign clamped under the title (or a stacked one) can sit on the hair or
  brow, so check the sheets. [screensigntest] Rendered in a full segmented video (fxdemo, 2026-12-22): drawn once,
  crisp. An `"over"` sign waits while that person is out of shot (pinned to the frame edge it read as the line of
  whoever was on screen), so put the shot on them while it is up. `"middle"` in a medium shot lands on the face:
  use `"top"` (the default). [fxdemo]
- **The rule's sign must be clearly framed:** after staging a beat with `"signs"`, add a shot that frames the sign and
  check it on the sheets (one video's counter was off-camera, and it flopped).
- **Big signs get cropped in close shots:** keep `"over"` signs <= 0.55 and counters ~0.55-0.65 (stack a count
  vertically and leave them all up). Signs placed to the side get cropped: put them above the head (z ~7).
- **A counter over person A is cropped in a single on person B:** use a two-shot whenever the count changes.
- **`"over"` ignores `perch` and `fling` heights:** for someone up high use a `pos` sign at perch z + 7.2.
- **Moving people:** `"over"` signs sit over the head (`bounds()`); add `"follow": true` so they ride along (a static
  one gets driven through by the following camera), and `"yaw"` toward side cameras (otherwise you see the thin edge).

## Poses and actions

- **A bow right after a walk tips over like a plank:** a pose with `torso.pitch` (e.g. `tie_shoe`) counter-swings the
  legs to keep the feet planted, but a `walk` still settling overwrites that. Start the bow after the walk has fully
  stopped.
- **`point` aims with `<arm>.twist` (= -angle) and never lowers the arm:** a later pose dict that only sets
  `rarm.swing` / `raise` swings the arm out sideways (the old twist stays). Reset `twist`, the other arm and the
  body follow (`torso.twist`, `torso.roll`, `head.turn`, `head.tilt`) in the next pose. [hand_on_the_wall]
- **A `run` without `"stop": true` freezes mid-stride on arrival** (arms mid-swing, the held map hanging at the hip);
  `run` defaults to no stop. Give every run that ends on screen `"stop": true`, and re-pose a held item's arm after
  the stop has settled (~0.5 s). [hand_on_the_wall]
- **`hold` with `"until"` lowers the arm with an ease that runs past `until`:** a second `hold` right after loses to
  it. Hold once for the whole beat and re-pose the arm instead. [hand_on_the_wall]
- **`"sit"` at 0 plays the whole sit-down on frame 1 of every beat:** a table scene cut into many beats bobs on every
  cut. Use `"already": true` (added 2026-12-21).
- **`sit` / `sleep` / `lie` `"on"` furniture teleports to a hardcoded spot**, ignoring `place`: place everyone around the
  furniture's real coordinate (`propinfo.SEATS`), or just use a face on a standing actor.
- **`turkey` / `unturkey` work once per person per beat:** a second poof cycle in the same beat erases the first.
- **`drop` keeps the person hanging in the sky until 0.7 s before impact:** in staggered drops, `hide` later fallers at
  0 and `show` them ~0.6 s before their drop.
- **Faces that don't exist fall back silently** to the avatar's own face (`think`): check the face list (`sus` for
  thinking).
- **A person in a giant's fist:** `"flying": {name: fist_z - 0.7}` at the fist's x/y (GIANT_FIST x scale); one actor
  can't be in two places in a beat, so cast a second role with the same avatar.
- **Creatures with a path are "movers" and get hidden for a whole shot** if they might block it (unless within 3 studs
  of the target): turkey key `"solid": true` keeps a big one visible; then shoot from the side it isn't on.
- **Kid-sized creature tails (mouse) sweep across the frame** near the hero: keep them out of close-up beats.
- **Named poses reset a seated or lying body** ("think" stood Leo up off the floor): give a partial dict
  (`{"rarm.swing": 118, ...}`) instead.
- **Upside down = torso.pitch 180** (the legs are children of the torso), but it also turns the face to the other
  side: someone facing the lens ends up facing away. Turn them round (yaw 180) and pitch 180 +- the tilt. shot_check's
  BACK test now accounts for it.
- **Falling formations:** lying sleepers seen from above with the town behind them read as hovering. Upright, limp,
  from slightly below with sky behind (and props sliding up past) reads as falling.
- **`fling` then `in_fist` doubled the offset:** in_fist used to add the fist position on top of the fling's final
  offset (Fogg landed 45 studs past the palm). in_fist is a final layer now; also, the fling's `height` is ADDED
  to the landing height (height 50 sent him up to z 84).
- **Bodies flung off a hand hit its curled fingers:** a fling's arc is z = zl*u + 4*height*u*(1-u), so one arc from
  the palm to far below dips into the fingers. Hop over them first (to just past, z ~0.4, height 4.5), then a second
  fling drops them out of frame.
- **A pose during a `walk` / `run` keeps its `raise` but not its `swing`:** every step re-keys both arms' swing
  (walk ±30, run -30..+60), so `wall_hand_r` or a held hand pumps back and forth. To keep an arm still through a
  run: a `"snap": true` pose on EVERY frame, its `at` on the segment's frame grid (`f/24 - (_t0 - T0)`, see
  `plan_story._at`; off-grid keys leak the swing, which is why it worked in one beat and not the next). Use a
  partial dict (only that arm's channels) so the run's lean and the free arm stay. The run's stop also drops the
  pose: keep re-keying past it. [zz_hotw_test, 2026-12-28]
- **`snore` "times" is a count (+ "every"), not a list of cues**, and its Zzz stay where the snorer was at the cue:
  give `pos` for someone riding a giant's hand.

## Sets and set dressing

- **school_front:** the bus parked with `parked_bus` blocks side views of its door (the folded leaves): shoot the
  door from the front (az 0-40). Cameras toward +x face the sun (see Camera).
- **park:** benches at x -22, -6, 10, 34 (y -4.6), bins x -15 / 21, lamps x -8 / 8 / 22: things behind them get a giant
  bench back or bin in the foreground (bleachers at (2, -11), trees at (16, -15) / (-12, -16) were clear). Keep crowds
  inside x -9..9 and shoot from the front ((10, 3) from az -25 was a solid teal frame). `"wide"` + `"high"` spots look
  over a bench at the playground and people come out tiny. Pine trees and lamps block low cameras on the playground's
  far side: use `"high"`.
- **playground:** a spot on the slide deck at `DECK + (1, 2)` from az 20 / -30 puts a bin / bench in the foreground;
  `spot(DECK x, DECK y, medium, az 25, height 7.0)` is clean.
- **Race props:** the `finish_ribbon` banner is at head height and blocks faces from the front even with `"cover"`:
  drop it (running + a sign reads fine).
- **cafeteria:** bins at (x -28 / -25.5, y 14.3) swallow `wide` + `follow` cameras.
- **dining_room:** chest-height shots of people at the table (chair3, y -10) look through the hanging lamp (solid
  orange): stand them in front of the table (y ~ -1).
- **bedroom:** the built-in bed has its quilt baked in, and the beanbag / toy box fill low shots: use `leo_room` +
  `bed_bare` + `blanket`. Lying on bed_bare at z 2.1, the body top is ~3.3, so a quilt over them needs z ~3.45.
- **maze_hall's parallel-hall cross walls (corridor seed 31, fixed):** 3 thick; right side (x 13..29) at y 37.4-40.4,
  77.4-80.4, 137.3-140.3 and centres -46.6, -77.2, -125.7; left side (x -29..-13) at y 35.7-38.7, 69.6-72.6,
  121.4-124.4, -24.8..-21.8 and centres -72.6, -111.9, -141.7.
  A yaw-90 slab sliding along the right parallel hall into the corner gap (y 20..32) can't come from +y (it runs
  through the y 37.4 wall): slide it in from -y, (14.5, 10) -> (14.5, 26). A yaw-0 slab parked at x -28 pokes into
  the grid maze beyond x -29: park it at -20.5. Overgrown floor litter and the rubble at |x| 6.5-9.6 fill the
  foreground of low follow cams in the side lanes: use `"raised"`. [zz_hotw_test]
- **The Gatekeeper's arms at scale 3.2:** `reach` arms stick out ~22.7 studs in front of the root, the right one
  at x +3.3..+7.1 (a lane beside a slab from -x is exactly where it goes); keep the root <= slab face - 23. `wide`
  spans wall to wall (into the side walls) and reads "too big for the gap" from above; its nose is 7.4 in front of
  the root. A spot `"wide"` / `"high"` on the slab line put the camera in the giant's legs: use an exact cam.
  [zz_hotw_test]
- **maze_hall v2 still builds the rubble** (`rng = Random(7)`, all looks): hall B cubes at x 7.12..8.47 / y
  10.74..12.04, x 5.72..7.65 / y 17.38..19.27 (1.25 tall) and x 8.43..9.42 / y 69.52..70.55; hall A one 0.7 cube at x
  -7.21..-6.43, y -8.74..-8.02. The v2 "flat floor" note doesn't remove them: route runs round them. [hand_on_the_wall]
- **A head over a 36-stud maze wall, seen from the plaza:** the sightline height at the head's x/y is
  `cz + (36 - cz) * d_head / d_wall` (camera height cz, distances along the view); the gatekeeper's eyes sit at
  ~22.2 + its `z` at scale 3.2. From the plaza at y ~21 a root 7 studs behind the wall (y -23) needs z ~25; at y -30
  it needs ~28. [hand_on_the_wall]
- **maze_slab v2 ivy stands ~1 stud off the faces and the coping overhangs to 17 x 4 at z 36-37:** keep kids >= 1.2
  off a face, and high cameras well clear of the copings (from 3-10 studs above they're huge white bars).
  [hand_on_the_wall]
- **maze_gate's gate hall is a narrow lane (walls x ~ +-6.5):** a run through the open gate to x -6.5 grinds the
  arms into the hall wall; keep runs inside |x| <= 3 past the gate line. `statue_broken` is 4.4 x 4.4 (not ~3): a
  kid hiding behind it at (-4, -24) needs y <= -28.2 and a route round its side. [hand_on_the_wall]
- **maze_exit's tiny door is ~3.6 wide:** a 4-stud kid always brushes the jambs (~0.2-0.4 through); walk them through
  on x = 0 with a waypoint on the door line, or a straight diagonal cuts through the wall. [hand_on_the_wall]
- **maze_exit `dusk` turns every face magenta:** use `"look": "day"` at the pizza shop.
- **Giants and hills:** a giant lying behind a hill pokes its toes over unless its feet are near the hill's middle
  (hill y -48, feet y -50). "Living inside the hill": `giant:sleep`, scale 2.5, `"z": -10`, y = hill y - 4; frame a
  `frames` box at the head (z ~9) from az -15..-20.
- **Knocking on a tree:** tree front-left of a 3/4-turned person (yaw -50, tree ~2.2 away along the facing), shot ~60 deg
  off the tree direction (az 10).
- **High spots inside a flock** put the camera among the birds: use a `wide` `chest` spot in front of the crowd.
- **Z-fighting (blotchy, flickering faces) = two boxes sharing a face plane.** Work out each box's front face
  (centre ± depth/2) when stacking glass/signs/doors on a frame or wall, and keep them at least ~0.05 studs apart.
  school_front's entrance glass doors sat flush with their frame (both front faces at Y0+0.4); fixed by bringing
  the glass 0.1 forward. Check new sets on the dashboard's Assets page (`make_video.py previews`). [assets page, 2026-12-14]
  Inner parts count too: fogg_room's bookshelf flickered twice (a dark "inside" panel flush with the case front, then
  the back panel's ends flush with the side boards and its top flush with the top board). Inset inner parts by a few
  hundredths, or shorten them.
  Randomly scattered flat things count too: school_hall's (and school_hall_night's, the same builder) bulletin-board
  notes all sat at one depth, so the ones that
  landed on top of each other flickered. Now each note goes one 0.05 layer in front of any note it overlaps (keep the
  rng calls in the same order so the rest of the set doesn't move). map_room had it twice over: overlapping maps at
  one depth, and each map's ink lines at one depth (a lower map's lines showed through the map on top). Now maps
  layer the same way (0.12 a layer) and each line sits 0.015 further out, all under the next layer's paper.
  [demo review note, 2026-12-27]
- **Haze at giant scale:** a 130-stud giant and a town 85 below sit 100-250 studs from the camera. The `night` haze
  (start 30) swallows them; the dawn haze made the Old Year look faint. `night_sky` starts at 45 with scale 120.
- **fogg_house:** the hole lamp at 900 W blew the hole out to white in a medium shot from the yard; 80 reads as lamp
  light.
- **night_aerial's palm has a ~1-stud lip on the camera side (+y):** a low camera at y > ~3 sits inside it and the
  palm vanishes into blue haze.
- **A prop's `path` pitch turns it about its base:** the upside-down armchair at the hole's z sank into the attic
  out of sight. Raise it by its height (z ~15.5 at the hole) so the legs stick up.
- **The yards sets (`yards_snow`/`_hole`/`_spring`) have no back:** from behind the house the frame is a flat blank.
  Keep every camera on the street side (+y).
- **moon_face is too big for the engine's "camera inside a mover" guard** (its hide box is kid-sized): always
  `"solid": true`, frame it with `frames` boxes, never `spot`/`close` on it; turn it toward the camera or its face
  reads sideways.
- **Ropes (`tether`) at the default 0.07 thickness barely show on a phone:** use `"thick": 0.11`.
- **Night maze halls need beat `"lights"` at every story spot** (hand_on_the_wall round 2): the v2 night look
  lights only the lanterns' pools, so a palm on a wall 6 studs from a lantern reads black. One lamp per shot spot,
  ~600-900 energy, radius 1-1.5, 4-8 studs off the subject on the hall side at z ~7, switched with `at`/`until` to
  the shots that need it. A hall seen over a kid's shoulder reads only where a lamp or lantern lights the far floor.
- **A 1-stud gap between a slab end and a wall doesn't read in a portrait frame:** from in front or along the wall
  the kid's own arm and shoulder hide it, and the slab is the same stone as the walls. What reads: a high 3/4 from
  the hall side (the slab as a wall across the hall behind him, ending at his palm) plus a lamp BEHIND the slab, so a
  lit line leaks through the slit (`zz_hotw_test/s4b/proof3.jpg`).
- **A follow shot on a run that stops by a wall backs into the wall:** the follow cam keeps its offset as the kid
  turns to the wall pose and ends inside the stone (2 black frames). Cut before the stop (a seconds `at`, e.g. 5.8).
- **The hall's ivy is proud of the wall face by ~0.4-0.8:** a kid at x +-7.8 in a 20-wide hall, palm on the wall,
  sinks his torso into it (THROUGH mz_side_L/R 0.38). Stand at +-7.4; the palm still reaches the stone.
- **A beat look dict's `"sun": {"color": ...}` does nothing on a v2 maze day look:** even #ff0000 left the frame
  unchanged, and the 1987 grey (world_grey 1 + grey 1) still reads warm tan on Gary's sleeves and legs and on the
  exit walls. Not fixable in the plan; reported as an engine gap.
- **`belly_slide` overshoots `to` by ~3 studs and starts ~3 studs in from `place`:** placed at y -18.5 with to y
  -12.2 it was at -15.5 on frame 1 and stopped at -9.2. Check with the hands helper before aiming the cam.
- **PowerShell `python -c "..."` with inner double quotes breaks** (the quotes get eaten): write a pairs file
  (`R = [(old, new), ...]`) and run a small replace script that asserts each old matches exactly once.

## Characters and avatars

- **See-through accessory textures render with a black box:** add the accessory id to `SEE_THROUGH` in
  `blender/rbx_import.py`.
- **Gray clothes hide the stone stages** (Dad's shirt): pick a colourful avatar for whoever turns gray step by step.
- **Copied Roblox avatars can wear floating pets/orbs** (moon, planets, stars): remove those accessory ids from
  `avatars_classic/<name>.json` and rebuild.
- **avatar.json "height" is ignored by the renderer:** every avatar draws the same size. For a smaller/bigger
  character put `"scales": {"bea": 0.8}` at the top of plan.json (the chain grips follow it).
- **`avatar_previews.py` keeps the old picture of a rebuilt character:** delete
  `avatars_classic/previews/<name>_*` (`.webp`, or `.png` if not converted yet) before making the cast sheet.
- **Catalog "cardigan" shirts are often cropped** (bare belly between shirt and pants): look at the cast picture
  before using a catalog shirt on an adult.
- **Angry brows on code-built creatures: tilt each one `rot=(0, -sx * angle, 0)`** (sx = -1 / +1 for the side). That
  drops the INNER end, making a V. `+sx * angle` drops the outer end, which reads as worried or sad, and every
  `:angry` creature had it (mouse, chicken, bunny, cat, the Cootie Queen, `dog:buff`, `snowman:evil`; fixed
  2026-12-28 in `creatures._eyes()`, which now also sinks the brows into the eye top and levels the pupils). `+sx`
  is right for sad / worried faces (Old Year, egg, boards). Check a new face on `prop_orbit.py`'s front view, not
  the small 3/4 Assets picture.
- **Face names don't mean the same thing in every face set.** In the classic set (`assets/generated/faces_classic`)
  `happy` is a wide open laugh, `blank` has no mouth and `neutral` is the easy smile; in the default set `neutral`
  is a flat line and `happy` a small smile. Look at the character's set before picking. Put surprise on the event,
  worry while the danger lasts and relief after it clears, and check the faces carry over a cut.
  [RollyPanda's fork notes]

## Checks

- **`check --through` never notices a run cutting through a set wall at a doorway or a gap edge until you read the
  list:** a straight line from (-0.8, -11.5) to (-5.3, -2.9) through maze_exit's 3.6-wide door went through the wall,
  and a statue path through `statue_broken`. Read every non-expected THROUGH line, not just the count.
  [hand_on_the_wall]
- **picture_check matched held lib items only by their full name** (`held:map_paper:v2:upside` never counted as
  `held:map_paper`): fixed 2026-12-28 (hold / eat / give add the base name too). [hand_on_the_wall]

- **Before showing a preview, look at every catch, handoff, landing and impact frame by frame** (before, during,
  after), at full res: feet and props resting on something, props staying in the hand that grips them, faces
  readable, people standing still really holding their pose, the background with some depth. Fix and re-render
  just those beats (`story_render.py --segs`) before sharing. [RollyPanda's fork notes]
- **`picture_words.json` can false-positive on an unrelated sense of a word** ("wall" expects the maze, "hands"
  expects `give`): waive with `"not_shown"`.
- **A prop name that contains a word of the line must be framed (PROP):** naming plates "dad plate" / "mom plate" made
  every "plate" line fail, and a "wall clock" on a line with "Clock Man" did the same. Name background props without
  the line's words ("dishd", "dishm", "wallclock").
- **Tall props in front of seated people BLOCK them** (a food mound on the table in front of Dad): shoot from ~30 deg
  off and a little high (6.4), not straight on.
- **Rebuilding a character under an existing name keeps the old clothing:** delete `assets/avatars_classic/<name>/`
  (and its json and previews) before running `new_character.py` again.
- **New picture words can break finished videos** ("grabbed", "feet", "sky", "santa", "breath" each flagged old
  lines). Automated 2026-12-20 (`tools/checkall.py`): `python make_video.py checkall` runs the picture check on
  every staged video and diffs it against `my-notes/picture_baseline.json`, so a new word's damage shows as
  "NEW beat N says 'word'" per video (exit 1). No Blender, ~0.2 s for the whole corpus. Workflow: `checkall`
  (clean) -> edit `picture_words.json` -> `checkall` -> fix or waive what's new -> `checkall --save`. The
  baseline records today's 62 pre-existing problems as "the way things are", so it only ever reports changes.
  Keep the word narrow or give it broad evidence ("ceiling" = every indoor set).

## Kits quick reference (details in STORY_PIPELINE.md)

- **Joe kit**: `giant:joe[:up|:yank|:low]` ("low" offers a palm at kid height; at scale 2 it is
  +(7.8, 5.8, 5.4) from the giant); props `birthday_cake`, `cake_smashed`, `balloon_strings` (origin = the fist;
  floaters' feet at (0.5, 6.5), (3.9, 8.0), (7.3, 5.8) in x/z); `high_five` between floaters sparkles at their height.
- **Present kit**: `present[:color][:open][:hat]`, `"shake"`, carried with `"trail": actor, "ahead": 1.5,
  "z": 2.0`; props soap, fruitcake, socks, macaroni_necklace / _hat / _pile, glue_bottle, gift_box, gift_pile,
  xmas_tree, paper_scraps.
- **Pirate kit**: sets `harbor`, `ship_deck`; creatures `goat`, `parrot`; props couch, bathtub, fridge,
  loose_bed, mailbox, gold_heap, loot_sack, top_hat, pirate_hat, shoes, doorframe, door_knob. Carried furniture: lib prop `"trail": [a, b]` + verb `carried` (carriers at the two ENDS, half
  ~3.3, running toward +y).
- **Creatures:** `chicken[:white|brown|black][:angry][:rooster]` (scale 1 kid-sized, 0.4-0.5 farm size; test
  `scenes/chickentest.py`), `mouse[:grey|brown|white][:angry][:stand]` (0.15-0.25 a real mouse; `scenes/mousetest.py`),
  `bunny[:white|brown|grey|black][:angry][:stand][:lop]` (sits up by default, ~4.6 tall to the ear tips at scale 1;
  0.25-0.35 a real rabbit; first rendered in castdemo 2026-12-22, real-size hopping in and kid-size `stand` beside
  Leo, both read well; `check` still uses the default kid-sized creature box),
  `egg[:hat][:grandma][:#hair][:nostink]`, `housefly` (scale ~0.28 with `hover`; `scenes/eggtest.py`,
  `scenes/eggkit.py`).
- **Egg and crown kit:** props `egg`, `meatloaf` (held flat), `crown` (worn), `feathers`; loop `shiver`.
- **Wind and stone kit:** gusts, stone/crack verbs, giant_fan (+ spin), broccoli, worksheet, face `silly`.
- **Stomp and clap kit:** verbs `stomp` (n, up), `clap` (until); synth sfx `clap`; poses `clap`, `fists_down`.
- **Shush and soccer kit:** verb `shush` (times, until, big, hand); standing `kick`; prop `soccer_goal` (mouth +y; yaw 90 faces -x);
  synth sfx `squeak`, `shh`, `shh_big`.
- **School bus kit:** pose `tie_shoe`; beat key `parked_bus` {pos, yaw, door, honk, leave} (`sets_school.BUS_STEP` = the
  top step, z 1.6); sounds `honk`, `flies` (BigSoundBank).

