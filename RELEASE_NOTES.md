# Release notes

These notes are what `python make_video.py update` shows before updating.

## Unreleased

- Windows setup (#39): double-click `Install.cmd` in the extracted folder to install missing tools after confirmation, then open the tutorial for your first video.
- Update in one step (#39): from **Settings > Updates** or with `python make_video.py update --yes`. It works for git installs and for zip installs (no git needed). It always shows what's coming first and only updates once you confirm. A git install backs up by default, runs `git pull --ff-only`, then `setup_check.py --fix`.
- Zip installs update from the latest `main` by default. Use `--source release` (or the dashboard's "Latest release tag" choice) to get the latest release instead. It backs up your personal files by default and always backs up the files it replaces before copying, so it can roll back if copying fails.
- What a zip update leaves alone: it never overwrites your `my-notes/` (it only adds missing starter templates), `settings.json`, key files, your `scripts/`, videos or music. It never deletes your files, and it refuses to go backwards to an older version.
- Update backups (#38): by default, before an update the engine copies `my-notes/`, `settings.json`, `keys.env` and small per-video project files (script/plan/review/audio/timings/notes) into a timestamped zip in `bounce/out/update-backups/`. Renders and frames are not copied. It also copes with a `my-notes` that is a symlink, and the backup's file count only includes what the zip really holds. In **Settings > Updates**, turn off **Back up personal files before updating** to skip future personal backups; it applies to command-line updates too. ZIP replacement files are still backed up for rollback, and existing backups are kept.
- Labs: a new switch for each experimental feature in Settings. Sparks and links, `angles --apply` and `nudge --apply` now live behind Labs switches.
- Sparks: an inbox for half-thoughts on the Ideas page. Pin one to the top, merge duplicates, sort newest or oldest first, attach pictures, fold the list away, link ideas to each other (shown on both ends) and delete a dropped spark for good.
- Ideas: ask for anywhere from 1 to 10 pitches, see a first-frame still for each pitch, press Make this to start one, save an idea for a date with a reminder, and use a Pitch me ideas button.
- Story tools: `become` / `unbecome` turns someone into another character with a cartoon cloud, flagged hand-written shots can be turned to a clean angle, and a beat can change the music partway with a crossfade.
- Checks: `check` finds people lined up with the camera, warns when a video cuts faster than popular Shorts, and counts a lead who is half out of frame as a problem. `fewercuts` merges shots so a video cuts less often.
- Dashboard: compare two looks side by side, start, duplicate, rename and delete videos, a Script check and Verify button on the video page, a script lab that checks as you type, and dubbing into another language.
- Dashboard look: new High Contrast, Light and Storyboard Paper themes, Auto (following your computer's light or dark mode) is now the default, and there are many splash lines.
- Accessibility: every clickable picture and row can be reached with the keyboard, pages keep your place and focus when they refresh, nothing scrolls sideways at 400% zoom, and the text is never smaller than 12 px.
- Studio: a Basement with a Storage vault, a Planning office upstairs, an idea garden, a Screening room, a List view of the office in words, and the office starts paused if your system asks for reduced motion. The New Year fireworks no longer crash it.

## 1.2: Golden Lantern

- A weekly streak, with planned breaks and one forgiven week a month.
- Milestones, personal records, trophies, lanterns and certificates in the Studio office.
- Weekly challenges and a Getting started path for beginners, from setup to the first upload.
- Channel numbers kept current for YouTube and TikTok, with a reminder when readings are due.
- A switch to turn the whole game layer off.
- A character maker on the dashboard's Assets page, upload text defaults and other dashboard quick wins.
- 1.1: Neon Circuit brought over work from 16 community forks: the Fight kit, highlight captions, tracking shots, new sets, props, creatures and kits, and many fixes. Each one is credited in CREDITS.md.
- Also included: the dashboard (Home, Studio, Channel, Assets, Health, Notes, Moves, Settings), the 4-stage workflow and its subagent team, 34 bundled characters, free voices, and the checks (check, checkall, verify, scriptcheck).
- Blank starter notes come in `my-notes/templates/`, copied in on first run. Your own ledger, channel numbers, scripts and music stay on your computer and out of git.

<!-- When a milestone ships, add a section like:
## 1.4: Copper Wire
- short, plain-language bullets
-->
