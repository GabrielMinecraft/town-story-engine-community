---
name: make-town-video
description: Make a finished vertical "In this town..." Roblox-style story Short from an idea or a script, start to finish (script, characters, staging, voice, checks, render). Use when the user says "make a video", gives an "in this town / in this world" idea, pastes a script, or says "render it". Talks at the user's level (beginner or advanced, settings.json "level") and does all the commands for them.
---

# Make a town story video

The user talks; you do the work. Check `python settings.py level` first (CLAUDE.md "Who you are talking to").

- **beginner:** keep them posted in short, friendly lines ("Writing the script...", "Now drawing the video, this
  part takes a while"). Never show them JSON or code unless they ask.
- **advanced:** short technical updates: the commands you run, files you change (plan.json beats, sets, props),
  `check` results and render settings. Show plan.json snippets when they help a decision. Same approval stops.

## 0. Ready?

If `settings.json` is missing or a command says something isn't installed, use the `setup` skill first.

## 1. The story

- **They pasted a script:** use it word for word. Only change it if they ask. If a line names something the engine
  can't show (see step 3), tell them which line and suggest a small rewording.
- **They pasted a script with gaps** (missing in-between lines, "...", notes like "(something here)", or they say
  "fill in the blanks"): fill only the gaps with `town-story-scripts` section 10. Keep their lines word for word,
  plant one callback gag early that pays off near the end, and mark what you added so they can see it.
- **They gave an idea:** write the script with the `town-story-scripts` skill. Show them the script (just the text,
  plus the title) and ask "Want me to make this, or change anything?" Wait for a yes.
- **They have nothing:** run `python make_video.py ideas` first and offer the ideas marked `next` (then `maybe`,
  if they want more). Only if none fit, use `town-story-scripts` to pitch 3 new ones and let them pick.
- **Ideas backlog:** once they pick an idea, `ideas set <id> next`; right after `make_video.py new <name>`, set it
  `used <name>` (CLAUDE.md "Keep the ideas backlog" has every status).
- **Length:** default **45 seconds (about 190 words)**; see `town-story-scripts` section 1 and
  `my-notes/what-works.md` for why. Go longer only if the user asks.
- Pick a short folder name: lowercase, underscores (`nose_grows`).

## 2. Start it

```
python make_video.py new <name> --text "<the whole script>"
python make_video.py cast
```

That makes `bounce/clips/<name>/` with `script.txt` and a starter `plan.json` (one beat per sentence).
Look at `assets/cast_lineup.jpg` to choose who plays whom. Ask the user only if they care ("Want to pick the
characters, or should I?"). Need someone who doesn't exist (a coach, a robot kid)? Use the `new-character` skill.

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
  the closest set. Tell the user which.

## 4. Voice

```
python make_video.py voice <name> --target <seconds>
```

Uses the voice in settings.json (free Microsoft voice by default; falls back to Kokoro only if it is set up, never to an online voice nobody picked: if it stops, tell the user and offer `--provider edge`, which sends the script to Microsoft).
`--target` is the length they wanted. If the user recorded their own voice, put it at
`bounce/clips/<name>/audio/vo_raw.mp3` first; it always wins. `--redo` makes a fresh voice after a script change.

A made-up name the voice could say wrong (Nubi, Xyla): add `"say": {"Nubi": "Nooby"}` to plan.json before the voice
(only the voice reads the respelling; captions keep the real name). `python audio_tools/make_voice.py
bounce/clips/<name> --say Nubi` shows how it will be said. You can't hear the result: ask the user to listen. If the
video is already staged or drawn and a name or line needs fixing, don't `--redo` (every action would move): use
`python make_video.py voice <name> --fit --words Nubi`, then `post`. That speaks only those sentences again, fitted
to the old times.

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

## 7. Final

Tell the user: "Now drawing the full-quality video. This is the slow part: roughly 5-30 minutes depending on the
length and your computer. I'll tell you when it's done."

```
python make_video.py final <name>
```

Run it in the background if you can. If the computer struggles, set `"render_jobs": 1` in settings.json.

## 8. Done!

- Tell them the file: `bounce/clips/<name>/out.mp4` (1080x1920, ready for YouTube Shorts / TikTok). Open the
  folder for them if you can.
- Say what you checked (the pictures) and what you could not (you can't hear it): ask them to listen to the voice.
- **Music (optional):** without a music file, a soft background bed is made automatically. For real music: free
  instrumental tracks from the YouTube Audio Library (studio.youtube.com -> Audio library) or pixabay.com/music.
  Save them in `assets/music/` (no singing!) and every video from then on uses them — a track saved as
  `bounce/clips/<name>/audio/music.mp3` overrides that for one video. After adding music to a finished video, run
  `python make_video.py post <name>` (a few seconds; it only redoes the sound and captions).
- Want changes? Small sound/caption changes: `post`. Picture changes: edit plan.json, `check`, then `final` again.
