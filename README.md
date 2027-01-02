# Town Story Engine

Make **"In this town..."** story videos: the vertical Roblox-style Shorts where a weird rule runs a whole town.
Blocky characters in real Roblox clothing, bouncy animation, a narrator, one-word captions, fast cuts. You
describe the idea; **Claude writes it, stages it, voices it and renders it** on your own computer.

![The 34 characters that come with it](assets/cast_lineup.jpg)

This README describes release **1.2: Golden Lantern** (streaks, rewards and TikTok numbers). See all releases on the
[milestones page](../../milestones).

**Cost:** everything is free except Claude. You need a **Claude Pro plan** (or higher) to use Claude Code. Voices,
music, Blender and all the tools are free.

---

## Start here (about 15 minutes, no coding)

New to all of this? **[TUTORIAL.md](TUTORIAL.md)** walks through every click, with what you'll see at each step.
Not sure which page you need, or want to change the engine itself? **[START_HERE.md](START_HERE.md)** points you
to the right one.

### 1. Get Claude

1. Get a Claude plan at **https://claude.ai** (Pro or higher includes Claude Code).
2. Install the **Claude desktop app**: **https://claude.ai/download**, and sign in.

### 2. Get this folder

1. On this GitHub page, click the green **Code** button, then **Download ZIP**.
2. Open your Downloads, right-click the ZIP, click **Extract All**, and put it somewhere easy, like your Desktop.

**Windows shortcut:** double-click `Install.cmd` inside the extracted folder. Press **Y** to install missing
tools (Python, Python packages, FFmpeg and Blender). When the tutorial opens, continue below. If you prefer
Claude to walk you through installation, or you're on a Mac, skip this shortcut.

### 3. Open it in Claude

1. In the Claude app, click **Code** (top left).
2. Choose this folder (the one with `README.md` in it) as your project folder.
3. Type: **`set me up`** and press Enter.

Claude checks your computer and installs what's missing: Python packages, FFmpeg (glues picture and sound
together) and **Blender** (the free 3D program that draws the video). It explains each step and tells you if you
need to click anything. Then it makes a short **test video** so you know it all works.

**Updating later:** in the same folder, run `python make_video.py update` to see what's new (it changes nothing),
then `python make_video.py update --yes` to update. Or use **Settings > Updates > Check for updates**. It works for a
Download-ZIP folder and a git one alike; add `--source release` for the latest release instead of the latest `main`.
It backs up personal files by default (in `bounce/out/update-backups/`). Turn off **Back up personal files before updating**
in Settings > Updates if you already have your own backups; ZIP installs still save replaced engine files for rollback.
It keeps your notes, `settings.json`, keys, scripts, videos and
music, never deletes your files, won't go to an older version, and undoes itself if something fails. A brand-new
computer starts with `set me up` above instead.

### 4. Make videos

Just talk to Claude:

- *"Make a video: in this town, every time you lie, your nose grows."*
- *"Give me 3 video ideas."*
- *"Here's my script: ..."* (it uses your words exactly)
- *"Make a new character: a gym coach with a beard."*

Your finished video appears at `bounce/clips/<name>/out.mp4` (1080x1920, ready for Shorts / TikTok / Reels).

New here? Until your first upload, the dashboard's Home page shows a **Getting started** card that walks you through
the first steps, from setup to that first upload. The full walkthrough is in [TUTORIAL.md](TUTORIAL.md).

### 5. Your dashboard

Say *"open the dashboard"* (or run `python make_video.py dashboard`). It's a page in your browser at
**http://127.0.0.1:8765** that only works on your own computer, and it's where you check Claude's work.

The pages are listed down the left side, in three groups. The **Find a video** box at the top (or press **/**) jumps
straight to any video.

**Make**

- **Home** greets you with the best next step, then lists each video that's waiting on you (notes Claude hasn't
  fixed yet, steps ready for your OK, renders in progress, check problems, videos ready to upload), each with its own
  button. A red banner appears here if the picture check finds a new problem.
- Home's **This week** card shows your weekly streak and one goal for the week, plus "Next to earn": the three
  rewards you're closest to. Breaks, and one free week a month, keep the streak going. Under the streak, a mark counts
  the weeks you kept your channel numbers up; it never costs you the streak. **Taking a break?** plans a break for this
  week or next (**Take it back** undoes it). A "new rewards in the Studio" link shows when something new is unlocked.
- The card also has a **weekly challenge** (for example, use a set no video has used yet). **Swap it** gives you a
  different one, once a week.
- Before your first upload, the **Getting started** card takes the place of This week.
- The **Enter numbers** card lists the uploads whose channel numbers are due, each opening its form on the Channel
  page.
- From mid-December to mid-January, Home links to **Year in the Studio**, a recap of your year.
- **Videos** shows all your videos as covers, with how far along each one is. Filter them by **All**, **In progress**
  or **Uploaded**. **New video** starts one: a name and, if you have it, the script.
- **Ideas** is your list of future videos, shown as a compact list (click a row to open it) or as cards. Each idea is
  checked against your other ideas and videos so you don't make the same one twice: it tells you when it's the same
  idea, or the same rule in a new setting. Each idea can carry four pitch lines (its first sentence, its first frame,
  who's in danger by 15 s, and why it could work), and each one has a **pitch card**:
  two gates (not already made, the rule in 12 words), four questions scored 0, 1 or 2, out of 8, and what it would
  need built (just so you know: building never fails an idea). The assistant's scores show as guesses until you confirm or change them; sort by score, or show only the
  ideas not scored yet or failing a gate. **Pitch me ideas** asks the assistant for a batch (any number from 1 to 10,
  with a theme or an idea to riff on if you like): the next time you start the assistant in this folder it offers to
  write them (or tell it "pitch"), and they show up on the page marked **new pitch**, with their pitch lines, a guessed
  pitch card and a **first-frame still**: a rough picture of the first second, drawn with the real sets and cast, so
  you can judge the hook before there's a script. A pitch whose set, character or creature isn't built yet has no
  still, and says what's missing instead. **Draw the stills** draws any that are staged but not drawn yet (you can
  watch it and stop it). **Make this** on an idea starts the video from it: it asks first, then makes the folder with
  the idea's first sentence as the script and the first beat staged like the still, marks the idea used and opens
  the video's page. It never overwrites a video you already have.
  An idea that only works at one time of year can be **saved for a date**: a season (Thanksgiving, Christmas,
  New Year, Halloween, Valentine's Day, back to school, summer) that comes round every year, a season in one year
  ("thanksgiving 2027") or a plain date. It gets a calendar tag (sort by "Soonest date", or show only "Saved for a
  date"), and three weeks before the date, the time it takes to make a video, Home tells you to start it.
- **Script lab** is where you write or paste a script and watch the script check follow as you type, before anything
  is voiced: the word budget for the length you pick, what's heard in the first 3 seconds, a timeline of the sentences
  (too long ones in amber and red, the danger deadline, the reveal window) and the scorecard. A draft stays in your
  browser. **Open in the script lab** on a video's Script & voice tab brings its script in, and **Save** writes it
  back (the old one is kept as `script.prev.txt`).
- **Studio** is a cartoon office that shows your videos being made. The assistant's real helpers sit at the desks
  (a blue spinner over one means it just saved its work: a review, a plan, a cast sheet, a set),
  the walls show your real numbers and notes, and the yellow **!** marks stand for work that's waiting. Your Golden
  Lantern rewards live here too: trophies, lanterns by the doors, the Growth plaque and a certificate wall, plus a
  bronze, silver or gold medal under the plaque for each hook type you've mastered (the Channel page shows them by its
  hook bars, with what the next one needs), and the Study's lantern for 5 problems fixed (check problems put right, or guessed caption words moved into place). New ones
  sparkle once. The office's panel lists "Everything to earn", and the Growth desk lists your clean scripts and
  records (quickest idea to upload, cleanest first check, best script score). The Control room's wall calendar shows
  your weekly streak. The office has three floors: production on the ground floor (where it opens), the offices
  upstairs (yours, Control, Review, the Study, the Archive and Growth) and the basement. The buttons over it (or Page
  Up and Page Down, or a click on the lift at the end of the hall) switch floors, each with its rooms' lamps and how
  many are waiting on you, and the team takes the lift. The **Idea garden**, after Upload, grows a plant for every
  idea you keep: a seed when it's new, a pot for maybe, a sprout when it's next and a bloom once it's made into a video
  (blooms stay); a new idea that passed its pitch card is a bud, taller the better it scored. Dropped ideas go on the compost heap. Hover a plant for its idea, click to open it. Upstairs, the **Screening room** has two screens that play
  your newest **Compare two looks** side by side (A on the left, B on the right); hover a screen for which look it is,
  click it to open the comparison, and the projector at the back runs while one renders. Next to it, the **Planning
  office** looks ahead: a corkboard of this month and the next two with a pin for every upload scheduled in the ledger
  and every idea saved for a date (red once it's time to start it), planned breaks and this week's challenge, and a
  flip calendar counting the days to the next one. Down in the basement, the **Machine room** is your computer: a gauge of free disk space (red when a render could run
  out), server lights that race while it renders, and a machine for each thing the setup check looks for, broken and
  smoking if it's missing. Next to it, the **Storage vault** has a box on the shelves for every video, as big as the
  video is on disk: a box glows when cleaning up its render leftovers would free a lot, and a click cleans it up (it asks
  first; a video still rendering stays taped shut). The brass plates along the corridor upstairs are the wall of fame: one for every fork in
  [CREDITS.md](CREDITS.md) that gave the engine a piece. Marking a video uploaded drops confetti in the Archive and
  the team cheers; a finished render rings the bell on the Render floor (with sound if the Studio's Sound is on).
  From about 9 pm the team goes home and comes back in the morning; anyone with something waiting on you stays.
  The office's floors and walls follow your dashboard theme.

**Each video's page**

- At the top right, **Duplicate** makes a copy to work on (a v2: the script and staging, nothing drawn or spoken),
  **Rename** changes its name everywhere at once, and **Delete** moves it to the bin on the History page.
- A row of steps across the top shows how far the video has got. Under it, a **"your turn"** card says what to do
  next, with a button for it. At the beginner level the page opens simple: just that, a line saying where the video
  is, and the player, with everything below under **Show everything** (remembered; **Simple view** goes back).
  Below advanced, **Logs** sits under **More** at the end of the tabs.
- On the left are the player and a strip of the video's beats (one beat per sentence). Click the strip to jump to a
  beat. Press **T** to pause and leave a note about that exact moment.
- The tabs on the right: **Beats** (each sentence with its key frames and check problems; **stage** lets you drag
  the characters and camera into place on a map of the set, and **Undo last save** takes back up to 3 saves),
  **Notes & approvals**, **Script & voice** (Claude can't hear audio, so listen here; caption words whose timing was
  guessed are flagged for you to check, and **Fix caption timing** shows the voice's waveform with every caption word
  on it: drag a word or its edge into place (zoom in down to half a second across, with the buttons, + and −,
  Ctrl+wheel or a pinch, for fine work), listen to it, Save (Undo puts the original times back), then
  **Captions & mix again**; **Check the script** marks each house rule PASS, WARN or FAIL), **Pictures**
  (characters, sets and storyboard), **Upload**, **Planning** and **Logs**.
- **Verify the file**, under the player, checks the video file itself: its size, 24 fps, sound, length and loudness.
  Neither this nor Check the script approves anything; that's still up to you.
- The **Upload** tab has the title, description and tags (with a counter for each limit), a TikTok caption box if you
  post there, and a **Ledger** box to mark the video uploaded or scheduled for a date, with a note.
- **Approve** each step or **leave a note** on a beat. Claude reads your notes and replies when they're fixed.
  Which steps are yours depends on the level the video was made at (it says so under the buttons):
  - **beginner:** the script, a 10-second voice sample, new characters and places (one OK for both), and the final.
    The storyboard is checked for you by the reviewer, and you only see it if it doesn't pass.
  - **intermediate:** the script, the voice, the storyboard, the final, and the cast and sets when something new
    was built.
  - **advanced:** all six, with Claude's full pre-production package, or only the script and the final if you say
    *"just make it"*.

  A step the level skips shows as **checked for you**, with the reason. Click it to be asked after all. The checks
  underneath are the same at every level. `python settings.py stops` prints the table.
- **Make a new preview**, or **redo one beat** after a fix (about a minute or two), and watch the progress bar.
  Next to them: a quick **Draft**, **Captions & mix again** (no redraw), and the **Final** or **Final (fast)**. A
  final checks the file when it's done and makes the YouTube captions file. On the Script & voice tab, **Make the
  voice again** keeps the staging (only the words you list, if you like) or starts over. Starting over keeps a copy
  of the old voice. **Dub into another language** there makes a translated copy of a finished video from one
  translated line per beat, read by the voice you pick in its **Voice** box (it suggests one that speaks the
  language and warns when the voice doesn't; Settings stay as they are). Set dubbing up once with
  `python setup_check.py --dub`. The **Tools** box under the beats has one-shot extras: **Quick stills** (every shot as small pictures
  on one sheet, in seconds to minutes, before a long render), **Calmer camera**, **Tape voice** and **Upbeat music**.
  Each keeps a backup, and **Undo** puts it back. **Compare two looks** renders a few beats twice, once each way (as
  it is, the measured camera, smooth animation, another grade, or any plan.json setting), and plays them side by side
  with the voice under them and the camera numbers next to them (shots, push, roll, lens), so you can judge a change
  before you make it. It works on copies, so your video stays as it is. **Video settings** there sets this video's own captions, caption
  colour, watermark, music, music level, loudness, gold and red words and outfits (each shows the default from
  Settings it falls back to), and on Script & voice you can **edit the script**: Save runs the script check, and it
  tells you when the voice or the staging still has the old words. None of these buttons approves anything.

**Library**

- **Assets** has every character, set, model, prop, creature, pose, face, sound and music track, and shows which videos
  use each one. Sets have a **3D** button so you can look around them. Assets > Characters > **New character** is a
  form for making a new character, and a **crowd** tag marks the characters who walk by in the background (click it for
  Settings > Crowd).
- **Moves** lists everything a beat can ask a character to do, each with a real line from your videos.
- **Notes** collects what staging has taught so far, what worked on the channel, and what's planned next. **Edit**
  changes a notes file right there; the old copy is kept in `my-notes/.backups/`.

**Track**

- **History** lists every video, newest first, with its numbers and the disk space it uses, plus a button to free
  that space. Deleted videos wait in **the bin** there: **Restore** puts one back, **Empty the bin** deletes them for
  good.
- **Channel** is where you type in each upload's numbers from YouTube Studio, TikTok Studio, or both (pick in
  Settings > Where you post; posting to both gives a tab per platform). Numbers are due on day 2 and day 7 after an
  upload, and the page marks "day N due" and "not settled yet". It shows what the numbers say about hooks and video
  length.
- **Health** runs the picture check over every video and checks that this computer still has everything installed.
- **Year in the Studio** is your yearly recap. It isn't in the side bar: open it from Home's banner, or at
  <http://127.0.0.1:8765/#@year/2026> (also `python make_video.py progress --year 2026`).

At the bottom of the side bar:

- **Settings** shows one tab at a time: **Appearance** (three themes), **Voice**, **Captions** (style, colour,
  watermark), **Music** (including loudness), **Rendering** (including the GPU backend), **Where you post** (YouTube,
  TikTok or both), **Upload text** (the title pattern, description footer, tags and TikTok hashtags a new video's
  Upload tab starts with), **Streaks & rewards**, **How you work** (beginner, intermediate or advanced: how Claude
  talks and which steps are yours) and **Keys**. Streaks & rewards has the
  Golden Lantern switch (off hides the streak and rewards, but your progress is still counted), a chime for a new
  reward, and the reminder: when channel numbers are due, Claude mentions it once a day at the start of a session.
- **Shortcuts** (or press **?**) lists the keyboard shortcuts.
- **Help** lists the guides, and the side bar shows which version you have.

---

## Free vs paid options

| part | free option (default) | other options |
|---|---|---|
| the brain (script, staging) | (needs Claude Pro) | Claude API key also works in Claude Code |
| voice | **Microsoft voices** via edge-tts: free, no account | **Kokoro**: free, offline, runs on your PC · **ElevenLabs**: best quality, free plan ~10 min/month, then paid |
| music | a soft background bed is made for you | drop free instrumentals in `assets/music/` and every video uses them (free: YouTube Audio Library, pixabay.com/music) |
| drawing the video | **Blender** (free) | |
| characters | 34 included; mix and match into new ones | any Roblox item with a free Roblox API key ([CHARACTERS.md](CHARACTERS.md)) |

Change the voice on the dashboard's **Settings** page, or ask Claude (*"use a girl's voice"*, *"switch to
Kokoro"*). Both write `settings.json`. Keys you add (ElevenLabs, Roblox) go in `keys.env`, which never leaves your
computer. The dashboard only shows whether each key is set, never the key itself.

**This project never asks for your Roblox password or browser cookie.** If any tool asks for your `.ROBLOSECURITY`
cookie, don't give it: that's how accounts get stolen.

## What your computer needs

- Windows 10/11 or a Mac (Linux works too). Tested on Windows 11.
- About 3 GB free space (Blender + this folder + renders).
- Any normal computer works; a graphics card makes rendering faster. A 60-second video takes roughly 5-30 minutes
  to render in full quality, depending on the computer.
- Internet for the free voice (or use the offline Kokoro voice).

## For the curious: doing it by hand

Claude runs these for you, but you can too:

```
python setup_check.py --fix                         install / check everything
python make_video.py demo                           test video -> bounce/clips/demo/out.mp4
python make_video.py new my_video --text "In this town, ..."
# write bounce/clips/my_video/plan.json  (format: top of bounce/tools/plan_story.py; example: examples/demo)
python make_video.py scriptcheck my_video          check the script against the house rules first
python make_video.py voice my_video --target 30     narration + word timings
python make_video.py check my_video                 fix every problem it lists
python make_video.py checkall                       the picture check on every video
python make_video.py draft my_video                 tiny whole-video render: timing, cuts, captions
python make_video.py preview my_video               quick look
python make_video.py final my_video                 full quality
python make_video.py final my_video --fast          full size, lighter lighting (much faster with no GPU)
python make_video.py verify my_video                check the out.mp4 file (runs by itself after final)
python make_video.py check my_video --no-log        any command, kept out of your work log and streak (for tests)
python make_video.py pacing my_video                how the video is timed, on one sheet (also on the dashboard)
python make_video.py srt my_video                   captions file for YouTube search (also after final)
python make_video.py punchup my_video               cut long holds into fresh angles (--apply to write it)
python make_video.py post my_video                  redo only the colour, captions and sound mix
python make_video.py thumbnail my_video --auto      thumbnail.jpg from the best frame
python make_video.py dub my_video_es                translated copy (needs beats_es.json and setup_check.py
                                                    --dub once; --voice es-MX-JorgeNeural picks who reads it)
python make_video.py review my_video                your approvals and notes from the dashboard
                                                    (--skip <step> --why "...": checked for you at its level)
python settings.py stops [level]                    which steps are yours at a level
python make_video.py cleanup my_video               free the disk space a finished video uses
python make_video.py cleanup --all                  the same for every finished video (add --yes to delete)
python make_video.py previews --clear               delete the Assets page pictures (add --yes; drawn again later)
python make_video.py ideas                          the ideas list (add / set / ref to change it)
python make_video.py cast                           list the characters you can use
python make_video.py progress                       Golden Lantern: streak, rewards, records
python make_video.py progress --year 2026           Year in the Studio
python make_video.py progress --break 2026-W52      plan a break week (--unbreak 2026-W52 undoes it)
python make_video.py progress --reroll              swap this week's challenge
python make_video.py progress --seen                mark new rewards as seen
python make_video.py progress --remind              which channel numbers are due
python make_video.py dashboard                      review page -> http://127.0.0.1:8765
```

Full list, with every option: the top of [make_video.py](make_video.py) (`python make_video.py --help` gives the
short form).

How it works: `plan.json` says, for each sentence, where it happens, who stands where and what they do on which
word. The engine animates it with spring physics, picks camera shots, adds extras, footsteps and effects, and
Blender renders it. Details: [bounce/STORY_PIPELINE.md](bounce/STORY_PIPELINE.md).

## Problems?

Tell Claude what happened (*"it says Blender was not found"*). The `setup` skill knows the usual fixes. Or run
`python setup_check.py` and read the `[MISSING]` lines. Still stuck? Ask in the Discord (below).

## Join the Discord

Questions, videos you made, ideas for the engine: **[join the Town Story Engine Discord](https://discord.gg/ckCfbW4KC5)**.
Start in #welcome-and-rules. Bugs and feature requests still go in [Issues](../../issues), so they don't get lost.

## Roadmap

Next up are **1.3: Silver Screen** and **1.4: Copper Wire**. What's in each is on the
[milestones page](../../milestones).

## License

The code and docs are MIT licensed (see [LICENSE](LICENSE)): use them, change them, make money with your videos.
Included third-party assets keep their own terms: Roblox avatar items and models belong to Roblox and their
creators (bundled so the tool works out of the box; use them under Roblox's terms); sound effects are from Kenney
(CC0) and BigSoundBank (free, don't resell the raw sounds), see `assets/sfx/LICENSES.md`; ground textures are
ambientCG (CC0); fonts Fredoka and Montserrat are SIL Open Font License. Not affiliated with Roblox.

Pieces brought over from other people's forks, and where each came from (the fork reviews done for
1.1: Neon Circuit), are listed in [CREDITS.md](CREDITS.md).
What goes online, what to keep private and how to report a security problem: [SECURITY.md](SECURITY.md).
Want to help? See [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md).
