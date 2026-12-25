Staging/animation lessons caught while making videos, so we stop repeating them. Grouped by topic; the video a
lesson came from is in brackets. Skim this before staging a new plan.json. Add new lessons to the matching section
(not a per-video list), and merge them into an existing entry when it's the same problem again.

## Workflow

- **Edit `bounce/clips/<name>/make_plan.py`, not plan.json** (the script generates it). [lock_up]
- **`make_video.py new --text "..."` breaks on scripts with quotes in PowerShell:** write the script to a file and use
  `--script <file>`. [chicken_out, rotten_egg]
- **PowerShell `Set-Content` on a JSON file also adds a BOM** and `json.load` then fails (picture_words.json, and
  plan.json: the render dies with "Unexpected UTF-8 BOM"): edit JSON with Python, or
  `[IO.File]::WriteAllText(path, text, (New-Object Text.UTF8Encoding $false))`. [im_board, over_the_moon]
- **PowerShell `@( @('a', 'b' + "`n" + 'c') )`:** the comma binds before `+`, so the second line is dropped. Use the
  edit tool for multi-line replacements. [leap_year]
- **Things high up (a wall clock) can't be framed with a `spot`** (it's always at floor level): make the thing a lib
  prop and frame it with `"on": "prop:<name>"` (wall_clock_0..3 in front of town_hall's clock). [im_board]
- **`voice` reuses audio/vo_raw.mp3 unless `--redo`:** after changing script.txt, `voice <name> --redo`; the TTS
  reads a trailing hyphen ("I'm b-") as "dash": write a cut-off as "I'm bor...". [im_board]
- **A voice fix after staging: `voice --fit`, not `--redo`.** `--redo` re-times every word, so every action and cut
  moves; `voice <name> --fit [--words Name]` speaks the sentences again fitted to the old times (then `post`). Made-up
  names: plan.json `"say": {"Nubi": "Nooby"}` before the voice. A later plain `voice` goes back to the original take.
- **Write script.txt without a BOM** (PowerShell `Set-Content utf8` adds one): it lands in the first caption. [lock_up]
- **`make_video.py new` splits a beat at "Mr."**: merge it back. [left_hanging]
- **`story_render.py --segs 0,5,10`** re-renders only those beats (then re-joins and re-mixes everything): ~40 s per
  beat at preview quality instead of 7 min for the whole preview. [achoo]
- **Contact-sheet thumbnails are too small/dark to judge faces** (especially on a night look). Pull the full-res
  `frames/XXXX.png` before deciding a shot is wrong, and trust `check`'s face angle over a squinted sheet. [dont_stay_up]
- **`check` now sees set geometry** (2026-12-16, `tools/set_geo.py`): BLOCK / INSIDE / COVER name "the set's
  <piece>" (trees, benches, bins, walls, toy box, bed...), and SIGN checks every floating sign is readable in some
  shot. First run on old videos: the dont_stay_up bedroom toy box hides ~38% of whoever stands at the desk, the
  words_left bed hides Red, Grump is behind the yards_snow bank in over_the_moon beat 30, and most videos have a
  sign whose letters run off the frame edge in a close shot. Still look at the sheets: the check samples two
  moments per shot. [go_ahead, knock_on_wood, hush]
- **A `belly_slide` `"prone"` with `to` = where they already lie has no direction** and starts them at yaw 0 (they
  swing round in the first frames): give it a small slide the way the body points. [dont_stay_up_v2]
- **Every `parked_bus` `"leave"` fires its own pull-away sound,** so a follow-on beat that keeps the bus moving
  doubles it (heard as a fresh wind-up at the cut): use `"sfx": false` on the follow-on beat's `parked_bus`.
  [dont_stay_up_v2]
- **`living_room` mantel: stockings hang across its whole front** (x -14.1..-6.9, front y about -9.1, z 3.7-5.3),
  so a forward reach at shoulder height toward the mantel clock (e.g. the `draw` loop) goes into one; raise the arm
  overhead and stand at y >= -7.5. The side walls are at x +/-17: an actor within ~2 studs of one clips raised
  arms into it, and an az that puts a medium shot's camera past x -17 shows the wall's cut end. `check` caught
  neither. [dont_stay_up_v2]
- **`Actor.bounds()` ignores plan `"scales"`** (the renderer scales from the feet): shot_check corrects for it, but
  camera framing (`shots.frame`) and `S.collisions()` still use the full-size body. [over_the_moon]
  A character recipe's own `"scale"` (e.g. 0.667 for a big-headed mascot) IS applied by `bounds()` (2026-12-22); doing that for plan
  `"scales"` too re-framed over_the_moon and gave it 2 new problems (beat 10 BLOCK, beat 18 COVER), so it stays opt-in.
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
  nineteen: that was go_ahead's). Re-measured on all 21 videos: lost tail words ~100 -> 36; already-aligned words
  don't move. Still lost: **chicken_out (last 14) and stuck_like_that (last 21)**: `fill()` now places those over the
  speech (skipping pauses) and `voice` lists them as "guessed" in `timings.json` and in its output. Check the
  captions of the listed words; fix by hand in `timings.json` if they drift. [go_ahead, sleep_tight, knock_on_wood,
  chicken_out, stuck_like_that, demo]
  Padding is NOT the fix (tested 2026-12-16); `voice` pads 0.6 s + fades 30 ms for the ending only.
  Speeding a voice to atempo 1.25 (a too-short `--target`) can make the aligner fail on every word. [over_the_moon]
- **Re-running `voice` on an old take used to change its speed** (no `--target` meant 89 s: leap_year went 60.6 ->
  69.3 s, out of step with its plan and renders). Fixed 2026-12-22: without `--target` / `--redo`, `voice` keeps the
  take's speed (timings.json `"speed"`, or worked out from the old length), so it only re-aligns. Re-aligning
  leap_year that way moved 0 of 258 words; demo's last 6 words move up to 0.8 s earlier (they were spread over the
  tail silence by the old aligner), so re-render demo's last beats if you re-run it. [leap_year, demo]
- **ElevenLabs + tidy cut "squeaks" at exactly 60.0 s** (the final s still at -30 dB): faded 30 ms, padded 0.35 s,
  timings duration 60.35. [hush]
- **ElevenLabs out of credits:** `voice` no longer falls back to edge on its own (2026-12-23: the script is never sent to an online voice nobody picked); run `python audio_tools/make_voice.py <clip> --provider edge` to use it. Check the voice line in
  the output before moving on. [sore_loser]
- **Edge voice dropped the connection 3 times in a row**, then worked on a later retry: wait and rerun `voice --redo`.
  [dont_fake_it]

## Directions and facing

- **+x is SCREEN LEFT** with the default camera (on +y). Two people facing each other: the one at the larger x needs a
  positive yaw, the one at the smaller x a negative yaw. Moving a sign "+x" moves it toward the left edge. [achoo, hush]
- **Runners going toward +x need a negative `az`** (world_az), toward -x a positive one. [lock_up]
- **Two-person shots need `"world_az": true`:** without it `az` is relative to the subjects' facing, and couples angled
  toward each other come out BACK / BLOCK. [dont_fake_it]
- **A `follow` shot that starts before a `run`** takes its angle from the old facing: use `world_az` aimed at the run
  side. [dont_fake_it]
- **A runner heading at a giant faces away from any camera behind them:** shoot from the side they run toward and
  check BACK. [three_times]
- **Two people facing each other are pure profiles** (`give` turns them face to face): use `give` `"cheat"`, or cheat
  them toward the camera (yaw +-50). [go_ahead]
- **`whisper` with a `to` TURNS the whisperer** (toward the listener + a cheat toward the camera). A later sneeze /
  blow-back goes opposite THAT facing, not her `place` yaw. [achoo]

## Spacing and collisions

- **A Roblox R6 body is ~4 studs wide (arms included); keep people >= 4 apart.** More when moving or posing:
  - side-by-side runners ~5 studs between lanes (at 2.6-3.2 the swinging arms CLIP) [sore_loser]
  - people cheering (`both_arms_up`) ~5 studs [stuck_like_that]
  - follower crowds `gap` >= 3.9 and `row` >= 4.2 (followers jitter +-0.35); a crowd turned ~55 deg needs gap ~4.6,
    row ~4.3 (the check uses world-axis boxes) [achoo, rotten_egg]
  - a belly slide beside a line of extras >= 4 studs off the line's axis [go_ahead]
  - an egg/creature >= 2.6 from a person, unless it's meant to touch them (`"touch"`) [rotten_egg]
- **A follower block starts walking right away** (not when the leader does): if the leader waits before running, the
  crowd runs into him. Start the leader at the beat start. [rotten_egg]
- **"Reach" creatures (clock_man, gatekeeper) need a 6+ stud root-to-root gap** at scale 1, or the arms CLIP; let
  close framing sell the contact. [dont_stay_up]
  - seated people side by side need ~5.5 studs (knees + arms): town_hall pews hold 2 a side (a / b) [im_board]
  - flat props/creatures (boards) on a seat: the check box follows the long side (shot_check `board` styles) [im_board]
- **Rows of seats facing the stage:** the stage-side camera on row 3 looks straight through row 2 (BLOCK / camera
  INSIDE someone). Put the background crowd in the row BEHIND the subject, not in front. [im_board]
- **Two-shots of people facing each other** (Leo in the pews, Plank on the stage) always fail BACK / BLOCK: use
  singles, or cheat both toward the same side camera (yaw 140 and 40, camera az 0..90). [im_board]
- **Two people at the same x (or y) are collinearity traps:** most BLOCK reports trace back to that. Offset them in
  both axes. [dont_stay_up]
- **`hug` with people ~5 apart doesn't touch** and reads as two profiles: start ~2.8 apart, or skip it. [dont_fake_it]
- **Meant-to-touch pairs:** `contacts` window on the beat (someone in bed + someone on its edge; a `shove` fling that
  passes in front of the shover), turkey key `"touch": "<name>"` (a bug on an arm), lib prop `"cover": true` (a quilt
  over someone). [go_ahead, sleep_tight]
- **Moving props that end where a fallen body lies trigger BLOCK** (a mailbox landed on Fogg's head): send them farther
  than the faller's landing spot (blow distance + ~3). [achoo]

## Camera and framing

- **BACK fires at 70 deg, not 80.** A line of people facing -x is a profile from the default camera: shoot it from
  az 40-70. Lying bodies are skipped; bodies on the sea (z -3.45) are not. [go_ahead]
- **`"wide"` comes out tiny** on a `frames` box, a spread group or across the school_front lawn (mostly empty ground).
  Use `"medium"`. [left_hanging, rotten_egg]
- **Groups more than ~6 studs apart come out tiny in 9:16** (no TINY warning on group shots). Keep groups within ~6
  studs, or cut between singles. [achoo, chicken_out, stuck_like_that]
- **Shots on a bending/crouching person follow the head down to the floor:** frame it with a spot on where they
  stand. [rotten_egg]
- **Big things (a giant, a hill) and small props:** `spot` / `prop:` / `close` shots on them put the camera next to or
  INSIDE them (toes filling the frame, a solid green frame inside a hill, inside a door, a blurry blanket). Frame an
  invisible `frames` box the size of the thing instead. [knock_on_wood, lock_up, sleep_tight]
- **...but not for a really huge giant:** `"wide"` on a `frames` box pushes the camera hundreds of studs away (size =
  projected span of the box / frame height, wide = 0.25): beat 0's 112-tall box put the camera beyond the street and
  the Old Year was a speck behind the trees. Give giant shots an exact `"cam": {"pos", "look", "fov"}` instead.
  [leap_year]
- **Giant faces need the frame width, not the height:** the Old Year's face is ~38 studs wide at scale 14 and a 9:16
  frame is only ~0.56 as wide as it is tall, so a face close-up needs the camera ~130 back at fov 40. [leap_year]
- **`el` is + when the camera is ABOVE, looking down**; a fixed `el` also sets the camera height from the framing
  distance (el -35 put the camera 36 studs up in the air, not in the yard). [leap_year]
- **The camera focuses at its look point, so a far look point blurs everything near the lens into soft blobs.**
  The top-down drop (look 85 below) turned the giant's fingertips 5 studs from the lens into a pink blob that could
  read as something else; a camera over Fogg made him a pink smear; the square's string lights (z 13, a strand at
  y 24) became huge glowing bulbs in a low shot looking up at the tower. For any shot aimed far away, keep everything
  near the lens out of frame (move the camera past it, or outside the plaza). [leap_year]
- **Cameras are clamped to z >= 0.3 (anim.CAM_FLOOR)**, silently: in night_aerial with the palm off (the town at
  z -85) every low camera was lifted into the sky, so the giant's face shot ended up 24 studs higher and too tight,
  and a "from far below" wide became a high one. Beat `"cam_floor": -84` lowers it. [leap_year]
- **Lying x, y = the HIPS:** the head lands ~1.5 further toward the yaw. Aim close-ups with shot_check's own
  `_bounds(actor, t)["head"]` instead of guessing. [leap_year]
- **`prop:` frames the prop's START position:** cut away as soon as a flying prop leaves. [achoo]
- **`spot` at someone's feet shows only legs:** frame the person, low (height 1.8), from the side their face points.
  [go_ahead]
- **Camera heights:** falls and fall_backs `"high"` (a low camera shows only legs); perched people perch z + 3.4
  (`"chest"` looks up at their knees, `"ground"` too); subjects on the sea a numeric height like -1.4. [achoo, go_ahead,
  knock_on_wood, hush]
- **Slides:** `"medium"`, the camera in FRONT of the slider's face (az = their yaw), `"follow": 0.6`, a low numeric
  height (1.8) so the lifted face reads. `wide` + `follow` at az 60+ drove into set dressing. A camera riding a slide
  passes everyone in the line (the coach filled the frame): use a steady shot for the trip, then cut to the reaction.
  [go_ahead]
- **`follow` shots on a runner past trees / lamps / benches drive into them:** use a static spot, a shorter run, or
  `"chest"` height instead of `"ground"`. [knock_on_wood, chicken_out]
- **Lines read best from the front** (az 75-90 for a line facing -x) so they recede into depth; from az 0-30 only 3
  profiles fit. Turn a shot on the FIRST person 25 deg off the line's axis, or they hide the rest. [go_ahead]
- **Anything flung toward the camera shows only its back** and lands in front of the lens: shoot from the side so the
  fling crosses the frame, and use `"pose_at"` after the landing. Same `"pose_at"` trick for someone who starts lying
  and gets up. [go_ahead]
- **Cameras that look toward the sun wash faces out blue-white** (school_front: looking toward +x). Turn people toward
  +y and keep the camera az between about -60 and +60. [rotten_egg]
- **Faces get covered by:** tall hand props held with `rarm.twist` 20+ (use swing ~62, twist ~-6); a tissue box / pie
  at chest height in a close-up (medium, ~30 deg); `hands_on_head` in a close (use `shrug` + a scared face); a custom
  arms-high yawn pose (use `both_arms_up`); a whisper hand from the hand side (shoot the whisperer from her LEFT; the
  engine now cups with the far hand); a shush hand in `close` (use `medium`). [dont_fake_it, achoo, sore_loser,
  stuck_like_that, hush]
- **White-outs:** never shoot a sneeze head-on (camera 50-65 deg off its facing, `aim` the puff away); big `puffs` at an
  impact or near a face white out the shot for half a second (keep them away from faces, let motion + sound sell it).
  [achoo, left_hanging, hush]

## Beat effects

- **`"fx"` per beat (2026-12-22): shake, flash, tint, vignette, debris** (core/fx.py docstring; test
  `scenes/beatfxtest.py`). Rendered in a full video (fxdemo, 2026-12-22): blocks and glass burst at a fall and
  settle, the shake moves the lens ~1 % (medium) / ~2 % (big), tint and vignette sit under the captions. Debris pieces are ~0.3-0.6 studs: tiny in a wide shot, so
  use `"size": 1.5-2` there; they land on z = `"ground"` (0 = the floor), so on a raised floor or a table set
  `"ground"`. Pieces fly any direction, so keep the break 6+ studs from the camera. A tint / vignette with no
  `"until"` runs to the cut. Flash / tint / vignette are drawn per segment, so the colour grade goes over them.
  [beatfxtest]
- **A step-shake that runs into the next shot blurs it** (the "high" top shot looked out of focus): end it with
  `"until"`. [leap_year]
- **Snow `fx` with a low camera under a dark sky:** the flakes nearest the lens blur into big white blobs. Leave the
  snow off for a ground-low shot looking up. [leap_year]

## Signs

- **A sign the set keeps hiding or the frame keeps cropping: make it a screen sign** (`"screen": true`, 2026-12-22;
  see the plan_story.py docstring). Drawn on the finished frames, it is always readable; with `"over"` it tracks the
  head on screen. In a close shot a head sign clamped under the title (or a stacked one) can sit on the hair or
  brow, so check the sheets. [screensigntest] Rendered in a full segmented video (fxdemo, 2026-12-22): drawn once,
  crisp. An `"over"` sign waits while that person is out of shot (pinned to the frame edge it read as the line of
  whoever was on screen), so put the shot on them while it is up. `"middle"` in a medium shot lands on the face:
  use `"top"` (the default). [fxdemo]
- **The rule's sign must be clearly framed:** after staging a beat with `"signs"`, add a shot that frames the sign and
  check it on the sheets (words_left's counter was off-camera, and it flopped). [words_left]
- **Big signs get cropped in close shots:** keep `"over"` signs <= 0.55 and counters ~0.55-0.65 (stack a count
  vertically and leave them all up). Signs placed to the side get cropped: put them above the head (z ~7). [three_times,
  dont_fake_it, stuck_like_that]
- **A counter over person A is cropped in a single on person B:** use a two-shot whenever the count changes. [hush]
- **`"over"` ignores `perch` and `fling` heights:** for someone up high use a `pos` sign at perch z + 7.2. [hush]
- **Moving people:** `"over"` signs sit over the head (`bounds()`); add `"follow": true` so they ride along (a static
  one gets driven through by the following camera), and `"yaw"` toward side cameras (otherwise you see the thin edge).
  [go_ahead]

## Poses and actions

- **A bow right after a walk tips over like a plank:** a pose with `torso.pitch` (e.g. `tie_shoe`) counter-swings the
  legs to keep the feet planted, but a `walk` still settling overwrites that. Start the bow after the walk has fully
  stopped. [rotten_egg]
- **`"sit"` at 0 plays the whole sit-down on frame 1 of every beat:** a table scene cut into many beats bobs on every
  cut. Use `"already": true` (added 2026-12-21). [clean_your_plate]
- **`sit` / `sleep` / `lie` `"on"` furniture teleports to a hardcoded spot**, ignoring `place`: place everyone around the
  furniture's real coordinate (`propinfo.SEATS`), or just use a face on a standing actor. [dont_stay_up]
- **`turkey` / `unturkey` work once per person per beat:** a second poof cycle in the same beat erases the first.
  [chicken_out]
- **`drop` keeps the person hanging in the sky until 0.7 s before impact:** in staggered drops, `hide` later fallers at
  0 and `show` them ~0.6 s before their drop. [knock_on_wood]
- **Faces that don't exist fall back silently** to the avatar's own face (`think`): check the face list (`sus` for
  thinking). [achoo]
- **A person in a giant's fist:** `"flying": {name: fist_z - 0.7}` at the fist's x/y (GIANT_FIST x scale); one actor
  can't be in two places in a beat, so cast a second role with the same avatar. [three_times]
- **Creatures with a path are "movers" and get hidden for a whole shot** if they might block it (unless within 3 studs
  of the target): turkey key `"solid": true` keeps a big one visible; then shoot from the side it isn't on.
  [sleep_tight]
- **Kid-sized creature tails (mouse) sweep across the frame** near the hero: keep them out of close-up beats. [hush]
- **Named poses reset a seated or lying body** ("think" stood Leo up off the floor): give a partial dict
  (`{"rarm.swing": 118, ...}`) instead. [leap_year]
- **Upside down = torso.pitch 180** (the legs are children of the torso), but it also turns the face to the other
  side: someone facing the lens ends up facing away. Turn them round (yaw 180) and pitch 180 +- the tilt. shot_check's
  BACK test now accounts for it. [leap_year]
- **Falling formations:** lying sleepers seen from above with the town behind them read as hovering. Upright, limp,
  from slightly below with sky behind (and props sliding up past) reads as falling. [leap_year]
- **`fling` then `in_fist` doubled the offset:** in_fist used to add the fist position on top of the fling's final
  offset (Fogg landed 45 studs past the palm). in_fist is a final layer now; also, the fling's `height` is ADDED
  to the landing height (height 50 sent him up to z 84). [leap_year]
- **Bodies flung off a hand hit its curled fingers:** a fling's arc is z = zl*u + 4*height*u*(1-u), so one arc from
  the palm to far below dips into the fingers. Hop over them first (to just past, z ~0.4, height 4.5), then a second
  fling drops them out of frame. [leap_year]
- **`snore` "times" is a count (+ "every"), not a list of cues**, and its Zzz stay where the snorer was at the cue:
  give `pos` for someone riding a giant's hand. [leap_year]

## Sets and set dressing

- **school_front:** the bus parked with `parked_bus` blocks side views of its door (the folded leaves): shoot the
  door from the front (az 0-40). Cameras toward +x face the sun (see Camera). [rotten_egg]
- **park:** benches at x -22, -6, 10, 34 (y -4.6), bins x -15 / 21, lamps x -8 / 8 / 22: things behind them get a giant
  bench back or bin in the foreground (bleachers at (2, -11), trees at (16, -15) / (-12, -16) were clear). Keep crowds
  inside x -9..9 and shoot from the front ((10, 3) from az -25 was a solid teal frame). `"wide"` + `"high"` spots look
  over a bench at the playground and people come out tiny. Pine trees and lamps block low cameras on the playground's
  far side: use `"high"`. [hush, stuck_like_that, knock_on_wood]
- **playground:** a spot on the slide deck at `DECK + (1, 2)` from az 20 / -30 puts a bin / bench in the foreground;
  `spot(DECK x, DECK y, medium, az 25, height 7.0)` is clean. [chicken_out]
- **Race props:** the `finish_ribbon` banner is at head height and blocks faces from the front even with `"cover"`:
  drop it (running + a sign reads fine). [sore_loser]
- **cafeteria:** bins at (x -28 / -25.5, y 14.3) swallow `wide` + `follow` cameras. [go_ahead]
- **dining_room:** chest-height shots of people at the table (chair3, y -10) look through the hanging lamp (solid
  orange): stand them in front of the table (y ~ -1). [stuck_like_that]
- **bedroom:** the built-in bed has its quilt baked in, and the beanbag / toy box fill low shots: use `leo_room` +
  `bed_bare` + `blanket`. Lying on bed_bare at z 2.1, the body top is ~3.3, so a quilt over them needs z ~3.45.
  [sleep_tight]
- **maze_exit `dusk` turns every face magenta:** use `"look": "day"` at the pizza shop. [go_ahead]
- **Giants and hills:** a giant lying behind a hill pokes its toes over unless its feet are near the hill's middle
  (hill y -48, feet y -50). "Living inside the hill": `giant:sleep`, scale 2.5, `"z": -10`, y = hill y - 4; frame a
  `frames` box at the head (z ~9) from az -15..-20. [knock_on_wood, chicken_out]
- **Knocking on a tree:** tree front-left of a 3/4-turned person (yaw -50, tree ~2.2 away along the facing), shot ~60 deg
  off the tree direction (az 10). [knock_on_wood]
- **High spots inside a flock** put the camera among the birds: use a `wide` `chest` spot in front of the crowd.
  [chicken_out]
- **Z-fighting (blotchy, flickering faces) = two boxes sharing a face plane.** Work out each box's front face
  (centre ± depth/2) when stacking glass/signs/doors on a frame or wall, and keep them at least ~0.05 studs apart.
  school_front's entrance glass doors sat flush with their frame (both front faces at Y0+0.4); fixed by bringing
  the glass 0.1 forward. Check new sets on the dashboard's Assets page (`make_video.py previews`). [assets page, 2026-12-14]
  Inner parts count too: fogg_room's bookshelf flickered twice (a dark "inside" panel flush with the case front, then
  the back panel's ends flush with the side boards and its top flush with the top board). Inset inner parts by a few
  hundredths, or shorten them. [leap_year]
- **Haze at giant scale:** a 130-stud giant and a town 85 below sit 100-250 studs from the camera. The `night` haze
  (start 30) swallows them; the dawn haze made the Old Year look faint. `night_sky` starts at 45 with scale 120.
  [leap_year]
- **fogg_house:** the hole lamp at 900 W blew the hole out to white in a medium shot from the yard; 80 reads as lamp
  light. [leap_year]
- **night_aerial's palm has a ~1-stud lip on the camera side (+y):** a low camera at y > ~3 sits inside it and the
  palm vanishes into blue haze. [leap_year]
- **A prop's `path` pitch turns it about its base:** the upside-down armchair at the hole's z sank into the attic
  out of sight. Raise it by its height (z ~15.5 at the hole) so the legs stick up. [leap_year]
- **The yards sets (`yards_snow`/`_hole`/`_spring`) have no back:** from behind the house the frame is a flat blank.
  Keep every camera on the street side (+y). [over_the_moon]
- **moon_face is too big for the engine's "camera inside a mover" guard** (its hide box is kid-sized): always
  `"solid": true`, frame it with `frames` boxes, never `spot`/`close` on it; turn it toward the camera or its face
  reads sideways. [over_the_moon]
- **Ropes (`tether`) at the default 0.07 thickness barely show on a phone:** use `"thick": 0.11`. [over_the_moon]

## Characters and avatars

- **See-through accessory textures render with a black box:** add the accessory id to `SEE_THROUGH` in
  `blender/rbx_import.py`. [lock_up]
- **Gray clothes hide the stone stages** (Dad's shirt): pick a colourful avatar for whoever turns gray step by step.
  [sore_loser]
- **Copied Roblox avatars can wear floating pets/orbs** (moon, planets, stars): remove those accessory ids from
  `avatars_classic/<name>.json` and rebuild. [rotten_egg prep]
- **avatar.json "height" is ignored by the renderer:** every avatar draws the same size. For a smaller/bigger
  character put `"scales": {"bea": 0.8}` at the top of plan.json (the chain grips follow it). [over_the_moon]
- **`avatar_previews.py` keeps the old picture of a rebuilt character:** delete
  `avatars_classic/previews/<name>_*.png` before making the cast sheet. [over_the_moon]
- **Catalog "cardigan" shirts are often cropped** (bare belly between shirt and pants): look at the cast picture
  before using a catalog shirt on an adult. [over_the_moon]
- **Face names don't mean the same thing in every face set.** In the classic set (`assets/generated/faces_classic`)
  `happy` is a wide open laugh, `blank` has no mouth and `neutral` is the easy smile; in the default set `neutral`
  is a flat line and `happy` a small smile. Look at the character's set before picking. Put surprise on the event,
  worry while the danger lasts and relief after it clears, and check the faces carry over a cut.
  [RollyPanda's fork notes]

## Checks

- **Before showing a preview, look at every catch, handoff, landing and impact frame by frame** (before, during,
  after), at full res: feet and props resting on something, props staying in the hand that grips them, faces
  readable, people standing still really holding their pose, the background with some depth. Fix and re-render
  just those beats (`story_render.py --segs`) before sharing. [RollyPanda's fork notes]
- **`picture_words.json` can false-positive on an unrelated sense of a word** ("wall" expects the maze, "hands"
  expects `give`): waive with `"not_shown"`. [dont_stay_up]
- **A prop name that contains a word of the line must be framed (PROP):** naming plates "dad plate" / "mom plate" made
  every "plate" line fail, and a "wall clock" on a line with "Clock Man" did the same. Name background props without
  the line's words ("dishd", "dishm", "wallclock"). [clean_your_plate, dont_stay_up_v2]
- **Tall props in front of seated people BLOCK them** (a food mound on the table in front of Dad): shoot from ~30 deg
  off and a little high (6.4), not straight on. [clean_your_plate]
- **Rebuilding a character under an existing name keeps the old clothing:** delete `assets/avatars_classic/<name>/`
  (and its json and previews) before running `new_character.py` again. [clean_your_plate]
- **New picture words can break finished videos** ("grabbed", "feet", "sky", "santa", "breath" each flagged old
  lines). Automated 2026-12-20 (`tools/checkall.py`): `python make_video.py checkall` runs the picture check on
  every staged video and diffs it against `my-notes/picture_baseline.json`, so a new word's damage shows as
  "NEW beat N says 'word'" per video (exit 1). No Blender, ~0.2 s for the whole corpus. Workflow: `checkall`
  (clean) -> edit `picture_words.json` -> `checkall` -> fix or waive what's new -> `checkall --save`. The
  baseline records today's 62 pre-existing problems as "the way things are", so it only ever reports changes.
  Keep the word narrow or give it broad evidence ("ceiling" = every indoor set). [over_the_moon]

## Kits quick reference (details in STORY_PIPELINE.md)

- **Joe kit** [left_hanging]: `giant:joe[:up|:yank|:low]` ("low" offers a palm at kid height; at scale 2 it is
  +(7.8, 5.8, 5.4) from the giant); props `birthday_cake`, `cake_smashed`, `balloon_strings` (origin = the fist;
  floaters' feet at (0.5, 6.5), (3.9, 8.0), (7.3, 5.8) in x/z); `high_five` between floaters sparkles at their height.
- **Present kit** [dont_fake_it]: `present[:color][:open][:hat]`, `"shake"`, carried with `"trail": actor, "ahead": 1.5,
  "z": 2.0`; props soap, fruitcake, socks, macaroni_necklace / _hat / _pile, glue_bottle, gift_box, gift_pile,
  xmas_tree, paper_scraps.
- **Pirate kit** [lock_up]: sets `harbor`, `ship_deck`; creatures `goat`, `parrot`; props couch, bathtub, fridge,
  loose_bed, mailbox, gold_heap, loot_sack, top_hat, pirate_hat, shoes, doorframe, door_knob. Carried furniture: lib prop `"trail": [a, b]` + verb `carried` (carriers at the two ENDS, half
  ~3.3, running toward +y).
- **Creatures:** `chicken[:white|brown|black][:angry][:rooster]` (scale 1 kid-sized, 0.4-0.5 farm size; test
  `scenes/chickentest.py`), `mouse[:grey|brown|white][:angry][:stand]` (0.15-0.25 a real mouse; `scenes/mousetest.py`),
  `bunny[:white|brown|grey|black][:angry][:stand][:lop]` (sits up by default, ~4.6 tall to the ear tips at scale 1;
  0.25-0.35 a real rabbit; first rendered in castdemo 2026-12-22, real-size hopping in and kid-size `stand` beside
  Leo, both read well; `check` still uses the default kid-sized creature box),
  `egg[:hat][:grandma][:#hair][:nostink]`, `housefly` (scale ~0.28 with `hover`; `scenes/eggtest.py`,
  `scenes/eggkit.py`). [lock_up, rotten_egg]
- **chicken_out:** props `egg`, `meatloaf` (held flat), `crown` (worn), `feathers`; loop `shiver`.
- **stuck_like_that:** gusts, stone/crack verbs, giant_fan (+ spin), broccoli, worksheet, face `silly`.
- **sore_loser:** verbs `stomp` (n, up), `clap` (until); synth sfx `clap`; poses `clap`, `fists_down`.
- **hush:** verb `shush` (times, until, big, hand); standing `kick`; prop `soccer_goal` (mouth +y; yaw 90 faces -x);
  synth sfx `squeak`, `shh`, `shh_big`.
- **rotten_egg:** pose `tie_shoe`; beat key `parked_bus` {pos, yaw, door, honk, leave} (`sets_school.BUS_STEP` = the
  top step, z 1.6); sounds `honk`, `flies` (BigSoundBank).

