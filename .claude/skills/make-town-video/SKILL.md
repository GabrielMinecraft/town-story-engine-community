---
name: make-town-video
description: Make a finished vertical "In this town..." Roblox-style story Short from an idea or a script, start to finish (script, characters, staging, voice, checks, render). Use when the user says "make a video", gives an "in this town / in this world" idea, pastes a script, or says "render it". Talks at the user's level and does all the commands for them. This is the skill for the beginner and intermediate levels (settings.json "level"), and for an advanced user's quick path ("just make it"); a plain "make a video" at advanced goes to roblox-animation-skill and its Town Story Bridge instead.
---

# Make a town story video

The user talks; you do the work. Check `python settings.py level` first (CLAUDE.md "Who you are talking to").

- **advanced:** a "make a video" goes to `roblox-animation-skill` and its Town Story Bridge (the full
  pre-production package, every stop), not this skill. Use this skill at advanced only for the **quick path**,
  when they ask for it ("just make it", "skip the package"): short technical updates (the commands, the files you
  change, `check` results, plan.json snippets when they help), the script and the final as the only stops. The
  voice, cast, sets and storyboard are skipped even when something new was built:
  `review <name> --skip <stop> --why "quick path"` (with the reviewer's `--score` for the storyboard).
- **beginner:** keep them posted in short, friendly lines ("Writing the script...", "Now drawing the video, this
  part takes a while"). Never show them JSON or code unless they ask. Use the defaults instead of asking: the
  voice in settings.json, around 40-55 seconds, the automatic music, and a cast you pick for them (say who plays whom and
  offer to swap; don't ask first).
- **intermediate:** the same plain words, but offer the choices a beginner gets defaults for, one short line each,
  with your pick first: the voice (keep the one in settings or try another), the length (around 40-55 s unless they want
  something different) and who plays whom (show the cast lineup). Those are questions, not stops: who plays whom doesn't make
  the cast a stop. The preview always comes first: its storyboard is one of their stops.

## Your stops

The level chooses which decisions are the user's. `python settings.py stops` prints the table; once the video
exists, its own level is in `python make_video.py review <name>` ("Made at the ... level"), and **that** is the one
you follow, even if the user switches level halfway. The checks never change: `scriptcheck`, the `reviewer`'s 90+
before anything is shown, `check` to 0 problems and `verify` run at every level. A beginner skips decisions, never
checks.

At each stop, first run `python make_video.py review <name>` (an OK given on the dashboard counts, and open notes
must be fixed first). The stop's "when" in the table says what to do:

Every OK they give in chat is recorded the same way, whatever the stop:
`python make_video.py review <name> --approve <stop>` (`preprod`, `voice`, `cast`, `sets`, `storyboard`, `final`).

- **every video:** show the work (with the reviewer's three lines) and wait for their OK, then `--approve` it.
- **only when something new was built** (cast, sets): "new" means a character made for this video (also an existing
  one in new clothes), or a set, prop, creature or set look built or added for it. Then it's a stop: show the sheet
  and wait. If nothing new was built for it, don't ask: `review <name> --skip cast --why "nothing new was built"`
  (the same for `sets`). At beginner the cast and the sets are **one** stop ("with cast"): skip it (`--skip cast`)
  only when **neither** has anything new. If either does, it's the stop: show the sheet of whatever is new (both
  if both are), and one OK covers both (`--approve cast` approves the sets too; don't skip either). At
  intermediate they're two stops, each skipped on its own.
- **a 10-second sample, before anything is drawn** (beginner's voice): right after the voice is made (step 4), ask
  them to listen to the first 10 seconds (the video page's Script & voice tab, or `bounce/clips/<name>/audio/vo.wav`):
  "Does the voice sound OK? If not, I can try another before I draw anything." You can't hear it, and a bad voice
  found in the final means drawing the whole video again. A yes is `--approve voice`.
- **only when the reviewer doesn't pass it** (beginner's storyboard): the reviewer still looks at the storyboard.
  At 90+, don't stop: `review <name> --skip storyboard --score <score> --why "the reviewer passed it"`, keep its
  three lines for the final's summary ("I checked the storyboard for you: ..."), and write the row in
  `my-notes/reviewer-log.md` with "skipped for a beginner" as the user's answer. Under 90 after the fixes, show it
  as a stop, with what's still weak, and `--approve storyboard` on their OK.

Only the storyboard skip waits for the reviewer's pass. A "nothing new was built" skip has nothing to review, and
the reviewer can't hear the voice. A skipped stop shows on the dashboard as "checked for you". If the user asks to
see it after all ("show me the storyboard"), `review <name> --unskip storyboard` and treat it as a stop.

## 0. Ready?

If `settings.json` is missing or a command says something isn't installed, use the `setup` skill first.

## 1. The story

- **They pasted a script:** use it word for word. Only change it if they ask. If a line names something the engine
  can't show (see step 3), tell them which line and suggest a small rewording.
- **They pasted a script with gaps** (missing in-between lines, "...", notes like "(something here)", or they say
  "fill in the blanks"): fill only the gaps with `town-story-scripts` section 10. Keep their lines word for word,
  plant one callback gag early that pays off near the end, and mark what you added so they can see it.
- **They gave an idea:** write the script with the `town-story-scripts` skill. Show them the script (just the text,
  plus the title) and ask "Want me to make this, or change anything?" Wait for a yes. That is the script stop
  (`preprod`) at every level: once `new` has made the folder, record it with `review <name> --approve preprod`.
  A script they pasted word for word needs no stop: they wrote it, so record their OK the same way.
- **They have nothing:** run `python make_video.py ideas` first and offer the ideas marked `next` (then `maybe`,
  if they want more). Only if none fit, use `town-story-scripts` to pitch 3 new ones and let them pick.
- **Ideas backlog:** once they pick an idea, `ideas set <id> next`; right after `make_video.py new <name>`, set it
  `used <name>` (CLAUDE.md "Keep the ideas backlog" has every status).
- **Length:** aim for **around 40-55 seconds**, choosing the length that fits the story; see `town-story-scripts`
  section 1 and `my-notes/what-works.md`. Use a different length if the user asks; do not pad to fill the range.
- Pick a short folder name: lowercase, underscores (`nose_grows`).

## 2. Start it

```
python make_video.py new <name> --text "<the whole script>"
python make_video.py cast
```

That makes `bounce/clips/<name>/` with `script.txt` and a starter `plan.json` (one beat per sentence), and records
the level the video is made at (it prints its stops). Look at `assets/cast_lineup.jpg` to choose who plays whom:
at beginner pick them yourself and say who's who; at intermediate show the lineup with your picks and let them swap.
Need someone who doesn't exist (a coach, a robot kid)? Use the `new-character` skill (or the `character-builder`
agent); a place no set fits, see step 3. Their stops come at the end of step 4, once everything is built.

## 3. Stage it: write plan.json

Before the first video in a session, read:
1. `bounce/STORY_PIPELINE.md` (all rules: hooks, sets, props, verbs, checks): the whole file.
2. The docstring at the top of `bounce/tools/plan_story.py` (the plan.json format and every verb).
3. `examples/demo/plan.json` (a small working example).

Then fill in every beat:
- `"cast"`: role -> character name (`{"leo": "red", "mia": "mia"}`).
- Each beat: `"set"` (the place the line names: school_front, school_hall, cafeteria, bedroom, driveway, park,
  playground, dining_room, doctor_office, north_pole, baseplate, ...), `"place"` (where everyone stands:
  `[x, y, yaw]`, yaw 0 faces the camera), `"do"` (actions on words: `"at": "w3"` = the 4th word of that beat).
- **Beat 1 is the hook:** the rule happening with big motion from the first frame (run, fall, crash, crowd...).
- Every object, place and action a line names must be on screen (props, `hold`, verbs). See STORY_PIPELINE.
- Shots are automatic. Add `"shots"` only to fix a problem. Sizes are `wide`, `medium`, `close`, `xclose`.
  Hold a shot about 1.4 s (0.8-2 s): let one shot run over two or three lines; `check` warns past 70 cuts a
  minute. `"camera": "measured"` in plan.json gives the camera of the most-viewed Shorts (STORY_PIPELINE
  "The measured camera").
- Busy places get extras automatically; `"life": [walkers, groups]` changes it (`[0, 0]` = nobody).
- If no set fits a place in the script, you can build one (STORY_PIPELINE "Making and keeping new sets"), or pick
  the closest set. Tell the user which. A new set is shown at the sets stop after the voice, and they may want it
  changed: stage its beats roughly until they've seen it, and finish the fine placing after their OK.

## 4. Voice

```
python make_video.py voice <name> --target <seconds>
```

Uses the voice in settings.json (free Microsoft voice by default; falls back to Kokoro only if it is set up, never to an online voice nobody picked: if it stops, tell the user and offer `--provider edge`, which sends the script to Microsoft).
`--target` is the length they wanted. If the user recorded their own voice, put it at
`bounce/clips/<name>/audio/vo_raw.mp3` first; it always wins. `--redo` makes a fresh voice after a script change.

A made-up name the voice could say wrong (Nubi, Xyla): add `"say": {"Nubi": "Nooby"}` to plan.json before the voice
(only the voice reads the respelling; captions keep the real name). `python audio_tools/make_voice.py
bounce/clips/<name> --say Nubi` shows how it will be said. You can't hear the result: ask the user to listen. That
is the **voice stop**: at beginner the 10-second sample (see "Your stops"), at intermediate the whole voice, before
you draw anything. If the
video is already staged or drawn and a name or line needs fixing, don't `--redo` (every action would move): use
`python make_video.py voice <name> --fit --words Nubi`, then `post`. That speaks only those sentences again, fitted
to the old times.

Then the **cast and sets stops** (see "Your stops"), now that any new character or set is built. A stop's sheet
shows the whole video's side, not only the new part: the cast sheet every character in the video, the sets sheet
every set it uses (`python make_video.py previews` first draws pictures of anything new):

```
python tools/avatar_previews.py --only <char1,char2,...> --sheet bounce/clips/<name>/cast_sheet.jpg
python tools/sets_sheet.py <name> --sets <set1,set2> [--props p1,p2] [--creatures style:variant]
```

The sets sheet (`bounce/clips/<name>/sets_sheet.jpg`) reads each set's looks from plan.json's beats. The reviewer
looks at each sheet before the user does. Nothing new: skip as "nothing new was built" (at beginner, only when
neither side has anything new).

## 5. Check and fix (repeat until 0 problems)

```
python make_video.py check <name>
```

Fix **every** problem it lists in plan.json, then run it again. What the tags mean and how to fix each is in
STORY_PIPELINE section 5 (PICTURE, BACK, BLOCK, INSIDE, EDGE, TINY, CLIP, HOOK). Typical fixes: turn people to face
the camera, move them apart, give a shot a different `az` or size, fewer extras (`life`).

If check's last lines warn about the pace (`~ pace: ... cuts a minute`), the video cuts too fast. Run
`python make_video.py fewercuts <name> --two-shots` to see which shots it would merge, then add `--apply`
and run check again. Look at the two-shots in the preview.

## 6. Preview and look

Tell the user: "Making a quick preview so I can check how it looks (a minute or two)."

```
python make_video.py preview <name>
```

Then **look at the contact sheets yourself**: `bounce/clips/<name>/sheet_01.jpg`, `sheet_02.jpg`, ... (one row = a
few seconds). Check: the right place for each line, faces visible, nobody tiny or cut off, no camera inside a wall,
the hook moves. Fix what's wrong in plan.json, then check + preview again. One or two rounds is normal.

You can offer the preview to the user too: `bounce/clips/<name>/out.mp4` (small, quick quality).

Then the **storyboard stop**: the `reviewer` scores the sheets first. At intermediate show them the sheets and wait
for their OK. At beginner a 90+ pass is recorded as skipped (see "Your stops") and you go on to the final.

## 7. Final

Tell the user: "Now drawing the full-quality video. This is the slow part: roughly 5-30 minutes depending on the
length and your computer. I'll tell you when it's done."

```
python make_video.py final <name>
```

Run it in the background if you can. If the computer struggles, set `"render_jobs": 1` in settings.json.
When it's done, check the file before you tell them: `python make_video.py verify <name>` (fix anything it
finds first).

## 8. Done!

- Tell them the file: `bounce/clips/<name>/out.mp4` (1080x1920, ready for YouTube Shorts / TikTok). Open the
  folder for them if you can.
- Say what you checked (the pictures) and what you could not (you can't hear it): ask them to listen to the voice.
  Add the reviewer's three lines for every stop you checked for them ("I checked the storyboard for you: ...").
  The final is a stop at every level: wait for their OK (`review <name> --approve final`) before the publisher.
- **Moving up a level:** run `python settings.py level-up`. If it prints a line (a beginner who has done every
  Getting started step, and hasn't been asked yet), offer intermediate once in plain words, as it says. Yes:
  `python settings.py level intermediate`. Then, yes or no, `python settings.py level-up --offered` so it's never
  asked again. Never switch the level yourself.
- **Music (optional):** without a music file, a soft background bed is made automatically. For real music: free
  instrumental tracks from the YouTube Audio Library (studio.youtube.com -> Audio library) or pixabay.com/music.
  Save them in `assets/music/` (no singing!) and every video from then on uses them — a track saved as
  `bounce/clips/<name>/audio/music.mp3` overrides that for one video. After adding music to a finished video, run
  `python make_video.py post <name>` (a few seconds; it only redoes the sound and captions).
- Want changes? Small sound/caption changes: `post`. Picture changes: edit plan.json, `check`, then `final` again.
