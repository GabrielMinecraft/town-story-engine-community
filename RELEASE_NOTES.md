# Release notes

These notes are what `python make_video.py update` shows before updating.

## Unreleased

- Update in one step (#39): `python make_video.py update` checks for updates, shows what's new, makes a backup of your personal files first, then updates a git install with `git pull --ff-only` and runs `setup_check.py --fix`. Zip installs get a backup and manual download/copy steps (no files overwritten automatically).
- Update backups (#38, minimal): before an update, the engine copies `my-notes/`, `settings.json`, `keys.env`, and small per-video project files (script/plan/review/audio/timings/notes) into a timestamped zip in `bounce/out/update-backups/`. Renders/frames are not copied.

<!-- When a milestone ships, add a section like:
## 1.4: Copper Wire
- short, plain-language bullets
-->
