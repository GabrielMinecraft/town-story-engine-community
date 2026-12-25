# Security and privacy

The Town Story Engine runs on your own computer. Here is what leaves it, what to keep private, and what not to
trust. (Based on the SECURITY.md in fejelude's fork, rewritten for this repo.)

## What goes online, and only when

| What | Who gets it | When |
|---|---|---|
| Your script (the narration text) | Microsoft | the voice is `edge` (the default) |
| Your script | ElevenLabs | the voice is `elevenlabs` (your key in `keys.env`) |
| A Roblox username or search words | Roblox | making a character from a Roblox account or catalog item (`new_character.py`, `build_avatar.py`, the cast tools) |
| Nothing of yours: a ~340 MB download | GitHub (kokoro-onnx) | `python setup_check.py --kokoro`, once |

Kokoro runs offline: nothing leaves your computer. If the voice you picked fails, `make_voice.py` only tries Kokoro
(and only if it is set up). It never sends your script to an online voice you didn't pick.

The dashboard (`tools/dashboard.py`) listens on 127.0.0.1 only, so other computers on your network can't open it.

## Keep private

- `keys.env` (API keys) and `settings.json` are gitignored: never commit, paste or screenshot them, and never put a
  key in a script, a plan or a prompt.
- Use a Roblox **API key** (Creator Hub), never your browser's `.ROBLOSECURITY` cookie.
- Prefer keys that can only do what this needs, and that expire.

## Don't trust what you didn't make

- A clip folder's `plan.json` is read as data: `make_video.py` and the render tools never run code from a clip
  folder that has a `plan.json`. A folder without one runs its `story.py`, so only use those from people you trust.
- Scenes in `bounce/scenes/` and every `.py` file are code: read anything someone sends you before running it.
- Video names are plain names only (lowercase letters, digits, `_`, `-`), so `make_video.py` never reads or writes
  outside `bounce/clips`.
- Downloaded Roblox assets (`assets/cache/`) and other media are files from the internet: the renderer opens them,
  but no one has audited it for hostile files.
- `setup_check.py --fix` installs Python packages with pip, and FFmpeg / Blender with winget or Homebrew. It never
  uses `sudo`; on Linux it tells you the command to run.

## Reporting a problem

Found a security problem? Open a private report on GitHub (the repository's **Security** tab, "Report a
vulnerability") instead of a public issue. Never include your keys.
