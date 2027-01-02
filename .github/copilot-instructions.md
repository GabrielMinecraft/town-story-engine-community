# Town Story Engine: instructions for GitHub agents

This repo makes vertical "In this town..." Roblox-style story Shorts (30-150 s). Blender draws the pictures, Python does
everything else. Full guide: `CLAUDE.md` (written for Claude Code, but the rules and commands apply to you too).
The environment (Python deps, FFmpeg, Blender) is installed by `.github/workflows/copilot-setup-steps.yml`.

## Commands

```
Install.cmd                                        Windows: install missing tools after confirmation and open the tutorial
python setup_check.py --fix --interactive          Windows installer only: offer a manual Blender download if needed
python setup_check.py                              is everything installed?
python make_video.py cast                          list characters
python make_video.py new <name> --script file.txt  start a video (bounce/clips/<name>/)
python make_video.py voice <name> --target <sec>   narration + word timings (needs internet: edge-tts)
python make_video.py check <name>                  staging problems: must report 0
python make_video.py checkall                      picture check on every video vs my-notes/picture_baseline.json
                                                   (run after editing picture_words.json; --save: new baseline)
python make_video.py preview <name>                low-res render + contact sheets
python make_video.py final <name>                  1080x1920 -> bounce/clips/<name>/out.mp4
python make_video.py final <name> --fast           1080x1920, preview lighting (much faster without a GPU)
python make_video.py verify <name>                 out.mp4 file check (runs after final): must report 0
python make_video.py pacing <name>                 pacing report (shots, cuts vs words, hook, sound, captions)
python make_video.py srt <name>                    captions.srt for YouTube Studio > Subtitles (also after final)
python make_video.py punchup <name> [--apply]      split long holds into fresh angles (dry run without --apply)
python make_video.py nudge <name> [--apply]        move people off the line between a shot's camera and a face
python make_video.py angles <name> [--apply]       turn flagged hand-written shots to the nearest clean angle
python make_video.py <command> ... --no-log        no line in the video's work log (TSE_NO_LOG=1 does the same)
python settings.py labs [on|off <feature>]         experimental features (Labs, #107): sparks, angles_apply, nudge_apply
python new_character.py <name> --like <x> ...      new character (see CHARACTERS.md)
```

There is no unit-test suite. Validate changes with `python setup_check.py`, then `check` / `preview` on
`examples/demo` (`python make_video.py demo`) or on a clip you touched. Testing on a real clip, add `--no-log` to every
`make_video.py` command so it stays out of the user's work log and streak (clips named `zz_*` are never logged).

## Rules

- Read `bounce/STORY_PIPELINE.md` and the docstring of `bounce/tools/plan_story.py` before changing staging, sets,
  props, creatures or verbs. Read `my-notes/staging-issues.md` before staging a new plan.json.
- Never read, print, log or commit `keys.env` or `settings.json` (private). `keys.example.env` / `settings.example.json`
  are the templates. Roblox catalog items need `ROBLOX_API_KEY`; without it use `--shirt-from/--hair-from` mixes.
- Clothes for a new character: search the Roblox catalog first, then borrow from the cast (`--shirt-from` etc.), and
  only if both fail draw your own 585x559 template PNG (`--shirt`/`--pants`). Details: `.claude/skills/new-character`.
- Rendered output is ignored by git (`bounce/clips/*/`, `bounce/out/`, `cast_lineup.png`). Do not commit it.
  Hand-written sources worth committing: `my-notes/staging-issues.md`,
  `my-notes/templates/`, `avatars_classic/*.json`, `assets/avatars_classic/<name>/`, `bounce/render/**`,
  `bounce/core/**`, `bounce/tools/**`.
- The user's own notes are private and gitignored: their scripts (`scripts/*.md`), music (`assets/music/*`), and
  `my-notes/` ledger, channel stats, what-works, roadmap, reviewer log/rules and user-taste. Blank starters live in
  `my-notes/templates/` (copied in when missing by `settings.seed_notes()`); change a template, never commit a copy.
- Commit messages: Conventional Commits + gitmoji. One change per commit where practical. Layout:

  ```
  <type>(<scope>)[!]: :<gitmoji>: <imperative summary, ≤ 72 chars, no full stop>

  <body: optional. Add it when the subject isn't enough: a few sentences or bullets on what changed and why,
  what the user will notice, anything left out or still to do. Wrap at ~100 chars.>

  BREAKING CHANGE: <what stops working / must be done differently, and how to adapt>
  Closes #<issue>
  ```

  Footers go after a blank line, one per line, only when they apply: `BREAKING CHANGE:` for anything that changes
  how an existing command, file or setting behaves (also add `!` after the type/scope, e.g. `feat(render)!:`);
  `Closes #N` / `Fixes #N` / `Refs #N` for GitHub issues it resolves or touches (never invent issue numbers).
  Pairs: `feat` :sparkles:, `fix` :bug:, `docs` :memo:, `refactor` :recycle:, `perf` :zap:, `style` :lipstick:,
  `chore` :wrench: (config) / :card_file_box: (ledger, notes, data), `feat(assets)` :bento: (music, models, characters),
  `revert` :rewind:, removals :fire:, :boom: when a breaking change is the point of the commit (a feature or fix
  that breaks something on the way keeps its usual gitmoji; the `!` and the footer are always there). Example: `fix(sets): :bug: stop school_front doors z-fighting with their frame`.
  Reword a commit into this style only while it is unpushed; never rewrite pushed history without the user's OK.
- Only commit when the user says so: finishing a task is not permission. Leave the changes uncommitted and say
  they're ready. Never push unless asked.
- Commit straight to `main`. When asked to push: `git pull --ff-only` (or `git pull --rebase` if it can't
  fast-forward; it only moves unpushed commits), then `git push`; `Closes #N` closes the issue once it's on `main`.
  Watch the `checks` run the push starts and fix a failure with a follow-up commit, never a force-push. A branch and a
  pull request only for a big or risky change or when the user asks: merge it once `checks` passes, with a merge commit
  (not squash: CREDITS lists commit hashes).
- A user-provided script is used word for word. Original characters/stories only; kid-safe cartoon peril.
- House style: the rule is visible and something big moves in the first second; every place/object/action a line names
  is on screen; no shot over 3 s; no back-of-head shots; `check` must pass.
- Agents cannot hear audio: say so, and never claim the voice/music was verified.
- After `preview`/`final`, add a row to `my-notes/video-ledger.md`. Log new staging traps in `my-notes/staging-issues.md`.
- Rendering is slow (final: 5-30+ min). Prefer `check` and `preview`; only run `final` when asked.
- Windows-first project (PowerShell paths in notes), but the code runs on Linux. Use `os.path`, no hard-coded drive paths.
- GitHub text (issues, comments, PRs) through `gh` on Windows: write it to a file as UTF-8 without a BOM
  (`[IO.File]::WriteAllText($f, $text, (New-Object Text.UTF8Encoding $false))`) and pass `--body-file`, never
  `--body "..."` or a pipe. Windows PowerShell 5 re-reads piped text as cp437, so `×`, `→` and IPA come out as `├ù`,
  `ΓåÆ` and `╩â` (issues #9, #11, #13). Reading `gh` output back, let Python call `gh` and decode its bytes as UTF-8.
