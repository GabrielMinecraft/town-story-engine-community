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

CI (`.github/workflows/ci.yml`) checks that every Python file compiles, runs `moves.py --check` and `tools/ideas.py
--check` (the Studio's idea garden rules), and stops private
files from being committed. It doesn't render, so step 3 is up to you.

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
