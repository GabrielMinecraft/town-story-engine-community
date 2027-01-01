# Contributing

Thanks for helping with the Town Story Engine. Pull requests, bug reports and ideas are all welcome. This page covers
what you need for a change to land quickly.

New here? [START_HERE.md](START_HERE.md) has two paths: making videos, and changing the engine. For the engine, read
[CLAUDE.md](CLAUDE.md) (the full project guide: commands, house style, a map of every file) and
[`bounce/STORY_PIPELINE.md`](bounce/STORY_PIPELINE.md) (staging rules).

## Set up

```
python setup_check.py --fix     installs the Python packages, FFmpeg and Blender; makes your settings.json / keys.env
python make_video.py demo       the built-in test video: voice, check and a quick render
```

Python 3.10+ and Blender 5.x. Windows is the main platform, but the code also runs on Linux and macOS. Use
`os.path` and never hard-code drive letters or user folders.

## Test your change

There's no unit-test suite. Before you open a pull request:

1. `python setup_check.py` reports everything ready.
2. `python tools/moves.py --check` passes. Added a verb or a `plan.json` key? Describe it in `tools/moves.py`.
3. On `examples/demo` (`python make_video.py demo`) or a clip your change touches:
   `python make_video.py check <name>` reports 0 problems, and `python make_video.py preview <name>` looks right.
   On one of your own videos, add `--no-log` so test runs stay out of its work log and streak.
   Attach a contact sheet (`bounce/clips/<name>/sheet_*.jpg`) to the PR for anything visual.
4. Changed staging, sets, props, creatures or verbs? Read the `plan_story.py` docstring and
   [`my-notes/staging-issues.md`](my-notes/staging-issues.md) first. If you find a new trap, log it there.
5. Changed `picture_words.json`? Run `python make_video.py checkall` and say what moved.

CI (`.github/workflows/ci.yml`) stops private files from being committed, checks that every Python file compiles,
and runs the quick `--check` self-tests: `tools/moves.py`, `tools/ideas.py` (the Studio's idea garden rules),
`tools/worklog.py`, `bounce/tools/plan_fewercuts.py`, `shot_check.py`, `plan_nudge.py`, `plan_angles.py`,
`compare_looks.py`, `tools/asset_previews.py`, `tools/token_report.py`, `tools/update_check.py` (the one-step update,
backup and git rules, and the release-notes format), `audio_tools/mix_check.py` and `tools/dash_smoke.py` (every
dashboard route answers as recorded). It also checks that the starter notes get copied in. It doesn't render, so
step 3 is up to you.

## Release notes

`RELEASE_NOTES.md` is what `python make_video.py update` and the dashboard Help panel show before someone updates.
They read the notes that are coming in (from the upstream branch or the release being installed), not just the old
ones on disk, so people see what's new before they take it.

- **Headings:** only `## ` headings split the file, and HTML comments are ignored. `## Unreleased` is always the
  first section. Shipped milestones sit directly below it, titled `## X.Y: Name` (for example `## 1.3: Silver Screen`).
- **Bullets:** short, plain language that a player of the engine understands. Leave out internal refactors.
- **Every pull request with a change people can see** adds one bullet under `## Unreleased`.
- **Shipping a milestone:** add a `## X.Y: Name` section right below `## Unreleased` and move the bullets that
  shipped into it, so `## Unreleased` keeps only what isn't out yet. Use the same notes in the GitHub release for the
  tag, so the release page and the update screen agree. Only add a section when you ship, never for a milestone that
  hasn't.
- **Keep the template:** the example heading at the bottom of `RELEASE_NOTES.md` lives inside an `<!-- ... -->`
  comment, so it is never read as a real release. Leave it there.

## What not to commit

- **Your keys and settings:** `keys.env` and `settings.json` (`*.example.*` are the templates).
- **Render output:** `bounce/clips/*/`, `bounce/out/`, `cast_lineup.png`, `Project/*`.
- **Your own notes, scripts and music:** `scripts/*`, `assets/music/*`, and the ledger, channel stats, what-works,
  roadmap, reviewer log/rules and user-taste in `my-notes/`. They're gitignored. To change what a new user starts
  with, edit the blank starter in `my-notes/templates/`.

`.gitignore` covers all of this. Don't force-add (`git add -f`) anything it ignores.

## Commits and pull requests

- Commit messages follow Conventional Commits with gitmoji, e.g.
  `fix(sets): :bug: stop school_front doors z-fighting with their frame`. The pairs and the layout are in
  [`.github/copilot-instructions.md`](.github/copilot-instructions.md) ("Commit messages").
- Make one change per commit where practical, and keep each pull request to one feature or fix.
- If you bring code in from someone else's fork or project, add a row to [CREDITS.md](CREDITS.md) in the same
  commit. Say whether you ported it or rewrote it.

## Content rules

The engine makes videos that kids watch, so everything that ships with it has to be:

- **Original:** no characters, stories, art or music copied from existing shows or games, and nobody based on a
  real person. A fork's licence only covers what its author made.
- **Kid-safe:** cartoon peril is fine; gore, cruelty and anything scary beyond a bedtime story are not.
- **Licensed:** every sound, texture, font or model needs a licence that allows redistribution, recorded in the
  matching `LICENSES.md`. Don't commit music (see `assets/music/README.md`).

## Security

Found a security problem? Don't open a public issue. See [SECURITY.md](SECURITY.md).

## Licence

By contributing, you agree that your work is released under the [MIT License](LICENSE).
