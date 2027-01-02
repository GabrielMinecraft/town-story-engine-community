# Where to start

This folder has a lot of pages. You only need a few of them, and which ones depends on what you want to do. Pick
your path:

- **[I want to make videos](#path-1-making-videos)**. No coding: you talk to Claude, and it does the work.
- **[I want to change the engine](#path-2-changing-the-engine)**. A new set, verb, prop or dashboard page, a fix,
  or a fork of your own.

---

## Path 1: making videos

### Not set up yet?

Follow **[TUTORIAL.md](TUTORIAL.md)** from the top. It goes from nothing to your first video in about 20-30
minutes, and most of that is waiting. If you've used Claude Code before, the short version is in the
[README](README.md#start-here-about-15-minutes-no-coding).

### Made the test video? Here's what to do next

1. **Make your first real video.** Tell Claude an idea (*"in this town, every time you lie, your nose grows"*), or
   say *"give me 3 video ideas"* and pick one. Claude stops for your OK at the big steps: the script, a 10-second
   voice sample, any new character or place, and the final video. A reviewer checks the storyboard for you. How
   many stops you get depends on your level (beginner, intermediate or advanced; **Settings > How you work**).
2. **Do your checking on the dashboard.** Say *"open the dashboard"*. At first you only need three pages:
   - **Home** tells you what's waiting on you. Start here every time. Until your first upload, its **Getting
     started** card shows the next step and what to say to Claude for it (turn it on or off in Settings).
   - **Videos**, and each video's own page: it opens simple, with the one thing to do next and a big button for it
     (**Show everything** opens the rest). Listen to the voice (Claude can't hear audio), then **approve** the step
     or **leave a note**.
   - **Ideas** is where Claude saves its pitches. Mark the ones you like as **next**.
3. **Let the rest wait.** Assets, Moves, Notes, History, Channel, Health and the Studio are all useful later on.
   The [README](README.md#5-your-dashboard) says what each one does.

### When you want more

| you want... | read or say |
|---|---|
| a new character, or your own Roblox clothes | *"Make a new character: ..."* · [CHARACTERS.md](CHARACTERS.md) |
| your own background music | [assets/music/README.md](assets/music/README.md) |
| a different voice | *"Use a deeper voice"*, or the dashboard's **Settings** page |
| to choose more yourself (the voice, the cast, the storyboard) | **Settings > How you work > Intermediate** |
| shorter, more technical answers and every step | **Settings > How you work > Advanced** |
| to know what's free and what isn't | [README: Free vs paid options](README.md#free-vs-paid-options) |
| help with a problem | tell Claude what happened · [TUTORIAL: If something goes wrong](TUTORIAL.md#if-something-goes-wrong) |
| get the newest engine | `python make_video.py update` shows this copy, what it would update to and what's new, and changes nothing. Then `python make_video.py update --yes` backs up by default and updates, for a Download-ZIP folder or a git one alike (add `--source release` for the latest release instead of the latest `main`). Or the dashboard: **Settings > Updates > Check for updates**. You can turn off personal backups there; ZIP rollback copies are still made. It keeps your notes, `settings.json`, keys, scripts, videos and music, never deletes your files, won't go to an older version, and undoes itself if something fails. Backups go in `bounce/out/update-backups/`. |

---

## Path 2: changing the engine

Sending your change back as a pull request? **[CONTRIBUTING.md](CONTRIBUTING.md)** has the checklist.

### Read these first, in this order

1. **[CLAUDE.md](CLAUDE.md)**: the whole project on one page. It covers the commands, the house style for every
   video, and a map of the files. It's written for Claude, but it's the best overview for people too.
2. **[.github/copilot-instructions.md](.github/copilot-instructions.md)**: the repo rules. These are what never
   gets committed, the commit message style, and how to test a change.
3. **[examples/demo/](examples/demo/)**: the smallest complete video, `script.txt` plus `plan.json`. Run
   `python make_video.py demo` and look at what comes out.
4. **The docstring at the top of `bounce/tools/plan_story.py`**: the `plan.json` format, with every verb, shot
   and beat key.
5. **[bounce/STORY_PIPELINE.md](bounce/STORY_PIPELINE.md)**: all the staging rules, sets, props and checks. It's
   long, so read the start and search the rest when you need it.

Only if you're changing how things *move or look*: [bounce/STYLE.md](bounce/STYLE.md) (the style and its numbers),
[bounce/ENGINE.md](bounce/ENGINE.md) (the animation model) and
[bounce/BOUNCE_ANIMATION_GUIDE.md](bounce/BOUNCE_ANIMATION_GUIDE.md) (everything in depth).

### How a video gets made

```
make_video.py new      script.txt                       -> bounce/clips/<name>/
make_video.py voice    audio_tools/make_voice.py        -> audio/vo.wav + timings.json (one entry per word)
               (Claude or you write plan.json: who stands where and does what, on which word)
make_video.py check    bounce/tools/plan_story.py       -> animated segments, one per beat
                       picture_check.py, shot_check.py  -> staging problems (must be 0)
make_video.py preview  bounce/tools/story_render.py     -> bounce/run.py -> Blender (bounce/render/blender_render.py)
         / final       bounce/tools/post.py             -> captions, contact sheets
                       audio_tools/mix.py               -> voice + music + sound effects -> out.mp4
make_video.py verify   tools/verify.py                  -> checks the out.mp4 file itself
```

`make_video.py` is the one entry point: every command above goes through it. The dashboard
(`make_video.py dashboard`) reads the same clip folders and calls the same tools.

### Where to start for what you want to change

| you want to... | start in | then |
|---|---|---|
| add a set (a place) | `bounce/render/setlib/` (`<name>.py` + `<name>.json`) | the "Making and keeping new sets" part of STORY_PIPELINE.md; `make_video.py previews --only sets` |
| add a prop | `bounce/render/proplib.py`, `bounce/core/propinfo.py` | `python bounce/tools/prop_orbit.py prop:<name>` to look at it from every side |
| add a creature | `bounce/render/creatures.py` | its options in `VARIANTS` there (the dashboard's option buttons), and `CREATURES` in `tools/asset_previews.py` to draw it up front |
| add a verb (something a character does) | `bounce/tools/plan_story.py` | its docstring, and `tools/moves.py` for the Moves page |
| change the camera | `bounce/camera/shots.py`, `bounce/camera/tracking.py` | `shot_check.py` for the angle checks |
| change what `check` flags | `bounce/tools/picture_check.py`, `bounce/core/picture_words.json` | `make_video.py checkall` (it compares every video against the saved baseline) |
| change the voice or the sound | `audio_tools/` (`make_voice.py`, `mix.py`) | `bounce/tools/foley.py` for footsteps and effects |
| change the captions | `bounce/tools/post.py` | |
| add a character | `new_character.py` | [CHARACTERS.md](CHARACTERS.md) |
| change the dashboard | `tools/dashsrv/` (the server: one module per area, with its routes; `tools/dashboard.py` starts it), `tools/dashboard_page.html` (markup) and `tools/dashboard.css` (its styles) | `tools/dash/*.js`: `main.js` is the router, `core.js` the shared helpers, then one file per page |
| change the setup | `Install.cmd` (Windows), `setup_check.py`, `settings.py` | `.claude/skills/setup/` |
| change how Claude writes or runs videos | `.claude/skills/` | `CLAUDE.md` |
| change the subagent team | `.claude/agents/` (one file per agent) | the "The team" table in `CLAUDE.md` |

### Before you send a change

- **There are no unit tests.** Test with `python setup_check.py`, then `check` and `preview` on `examples/demo` or
  on a video your change affects. If you touched `check`, run `checkall` as well.
- **Never commit** `keys.env`, `settings.json` or render output (`bounce/clips/*/`, `bounce/out/`). The full list
  is in `.github/copilot-instructions.md`.
- **Commit messages** use Conventional Commits with a gitmoji, e.g. `feat(props): :sparkles: add the gem prop`.
  Ask Claude to *"commit this"* and it writes them in the house style.
- **Bringing something over from a fork?** Add it to [CREDITS.md](CREDITS.md).
