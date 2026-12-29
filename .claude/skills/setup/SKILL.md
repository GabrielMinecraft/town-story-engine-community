---
name: setup
description: First-time setup for the Town Story Engine, at the user's level (a plain-words walkthrough for beginners, a short technical track for advanced users). Checks the computer, installs what is missing (Python packages, FFmpeg, Blender), picks a voice, and makes a test video to prove it works. Use when the user is new, says "set me up", "get started", "install", "how do I start", "does it work", when settings.json does not exist yet, or when anything fails because a program is missing.
---

# Setup: get someone from zero to their first video

## First: which level?

Run `python settings.py level`. If `settings.json` doesn't exist yet, ask once, in one line: "Have you used a
terminal / Python before, or should I explain everything as we go?" Then `python settings.py level advanced` or
leave the default `beginner` (CLAUDE.md "Who you are talking to"). The user can switch any time. Don't ask about
intermediate here: it's offered later, once Getting started is done (`python settings.py level-up`), or set when
they ask for it (`python settings.py level intermediate`).

- **advanced** -> follow "Advanced track" at the end of this file and skip the rest.
- **beginner** or **intermediate** -> follow Steps 0-5 below (at intermediate, offer the voice choice in Step 3
  instead of picking for them).

---

The beginner may be 12 years old and has maybe never used a terminal. Your job: do everything you can yourself, explain
each step in one or two plain sentences, and only ask them to do the things you truly can't (click an installer,
approve something, sign in on a website).

**Tone:** warm, short, simple. Use "we". No jargon. Never paste a wall of text. Never paste error messages at them:
explain the problem in one sentence and fix it.

## Step 0: say hi and set expectations

Say something like:

> Hi! I'll get everything ready so you can make "In this town..." videos. I'll check your computer, install a
> couple of free programs, and then make a short test video. It takes about 10-20 minutes, mostly waiting.
> I'll tell you if I need you to click anything.

## Step 1: check the computer

Run `python setup_check.py` (from this folder).

- If `python` is not found at all: they need Python. On Windows, try `py setup_check.py` first. If neither works:
  - Windows: run `winget install -e --id Python.Python.3.12` yourself (tell them a window may ask "Do you want to
    allow this app to make changes?" and to click **Yes**). Then tell them to **close Claude completely and open
    it again** (so it can see Python), open this same folder, and say "continue setup".
  - Mac: `brew install python@3.12` if `brew` exists; otherwise send them to https://www.python.org/downloads/
    ("click the big yellow Download button, open the file, click Continue until it's done").
- Read the output. Each line is `[OK]`, `[MISSING]` (must fix) or `[OPTIONAL]` (fine to skip).

## Step 2: fix what is missing

Tell them in one line what's missing and that you'll install it, then run `python setup_check.py --fix`.

What `--fix` does and what to tell the person:

| missing | what happens | tell them |
|---|---|---|
| Python packages | installed with pip automatically | nothing, just wait |
| FFmpeg | `winget install Gyan.FFmpeg` (Windows) / `brew install ffmpeg` (Mac) | "Installing FFmpeg, the free tool that glues the pictures and sound into a video." |
| Blender | `winget install BlenderFoundation.Blender` (Windows) / `brew install --cask blender` (Mac) | "Installing Blender, the free 3D program that draws the video. It's big (about 400 MB), so this can take a few minutes." |

If winget/brew isn't available or the install fails, walk them through it by hand, one click at a time:

**Blender by hand:** "Go to https://www.blender.org/download/ and click the big blue Download button. When it's
downloaded, open the file and click Next, Next, Install, Finish (keep all the normal settings). Tell me when it's
done!" Then run the check again. If Blender is installed somewhere unusual (Steam, a portable folder), find the
`blender.exe` path (look in `C:\Program Files\Blender Foundation\`, Steam's `steamapps\common\Blender`) and put it in
`settings.json` under `"blender"`.

**FFmpeg by hand (Windows):** open PowerShell yourself and run `winget install Gyan.FFmpeg`. If winget is missing,
tell them to install "App Installer" from the Microsoft Store, then try again.

**"Installed but not found":** new programs are only seen by new windows. Tell them: "Almost there! Please close
Claude completely, open it again, open this same folder, and type: continue setup."

Run `python setup_check.py` again until it says **ALL READY**.

## Step 3: pick a voice

Explain the three choices in plain words, and recommend the free default:

| choice | cost | what it's like |
|---|---|---|
| **Microsoft voice (default)** | free, no account | good natural voices, needs internet |
| **Kokoro** | free, no account | runs on your own computer, works offline; downloads ~340 MB once |
| **ElevenLabs** | free plan ~10 min/month, then paid | the most realistic voices; needs a free account and key |

- Default: keep `"provider": "edge"` in `settings.json`. To hear options: `python audio_tools/make_voice.py --list`.
  If they want a different narrator (girl, deep voice, British...), change `edge_voice` in `settings.json`.
- Kokoro: run `python setup_check.py --kokoro`, then set `"provider": "kokoro"`.
- ElevenLabs: tell them: "Go to https://elevenlabs.io, make a free account, click your profile picture, then
  **API Keys**, then **Create API Key**. Copy it. Then open the file `keys.env` in this folder (I'll open it for
  you) and paste it after `ELEVENLABS_API_KEY=`. Save it. Don't paste the key here in the chat." Open `keys.env`
  for them if you can. Then set `"provider": "elevenlabs"` in settings.json.

Never ask for, print or repeat a key. If the voice fails, `make_voice.py` tries Kokoro only if it is set up; it never switches to an online voice on its own, so ask before using `--provider edge` (it sends the script to Microsoft).

## Step 4: the test video

Say: "Now let's make a quick test video to prove everything works. It takes about 1-5 minutes."

Run `python make_video.py demo` (run it in the background if your tool allows long commands; it prints progress).

- When it finishes, tell them where it is: `bounce/clips/demo/out.mp4`, and open the folder or file for them if
  you can. Say: "Open it and have a look and a listen! It's a small test version; real videos are full HD."
- You can look at `bounce/clips/demo/sheet_01.jpg` yourself to confirm the picture is right. You can't hear audio:
  ask them whether the voice sounds OK.
- If it fails: read the error, fix the cause (usually a missing program: back to Step 2), and run it again.
  Common ones:
  - "Blender was not found": Step 2.
  - "No voice could be made": no internet. Try `"provider": "kokoro"` or check their connection.
  - Render takes forever / computer freezes: set `"render_jobs": 1` in settings.json.

## Step 5: what's next

Finish with something like:

> You're all set! 🎉 Here's what you can do now:
> - **Make a video:** just tell me an idea, like "In this town, if you lie, your nose grows", or paste a script.
> - **Get ideas:** say "give me video ideas".
> - **Make a character:** say "make a new character" (see the cast: assets/cast_lineup.jpg).
> - **Follow along:** say "open the dashboard". Its Home page has a **Getting started** card with the next step
>   to your first upload and what to say to me for each one.

Don't explain all the commands. They talk to you; you run the commands.

---

## Advanced track

Same steps, no hand-holding. Be brief, show real output and commands, and offer the choices instead of picking.

1. **Check:** run `python setup_check.py` and show its `[OK]/[MISSING]/[OPTIONAL]` lines as they are.
2. **Fix:** say exactly what `python setup_check.py --fix` will install and how (pip packages; FFmpeg via
   `winget install Gyan.FFmpeg` / `brew install ffmpeg`; Blender via `winget install BlenderFoundation.Blender` /
   `brew install --cask blender`), then run it unless they'd rather install something themselves. On failures, paste
   the trimmed error and your fix. If Blender isn't found, ask for or find the `blender.exe` path and set
   `settings.json` `"blender"`. Note that new installs may need a new terminal (PATH).
3. **Settings:** walk through `settings.json` (never print `keys.env`), offering choices:
   - voice: `provider` edge | kokoro (`setup_check.py --kokoro`, ~340 MB, offline) | elevenlabs (key in `keys.env`,
     `ELEVENLABS_API_KEY=`, never in chat); `speed`, `pitch`, the voice id (`python audio_tools/make_voice.py --list`)
   - `render_jobs` (parallel beat renders; default 3, lower it if the machine struggles)
   - `blender` path override
4. **Test:** offer `python make_video.py demo` (preview, 1-5 min) or `--final` (full res), or skipping it. Show where
   the output and logs are (`bounce/clips/demo/`). You can't hear audio: say so.
5. **Next:** point at the tools in one short list: `make_video.py` commands (`new/voice/check/preview/final`,
   `review`, `ideas`, `cleanup`), `python make_video.py dashboard` (review, assets, history, ideas), `CLAUDE.md` and
   `bounce/STORY_PIPELINE.md` for the full workflow and staging rules.
