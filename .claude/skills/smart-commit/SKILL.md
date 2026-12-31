---
name: smart-commit
description: Commit this repo's changes in the house style (Conventional Commits + gitmoji), splitting the working tree into one commit per real change and writing the subject, body and footers. Use whenever the user says "commit", "commit this", "commit my changes", "save this to git", asks for a commit message, or asks to reword, squash or fix up a commit that hasn't been pushed. Also use it to check what is safe to commit before committing.
---

# Smart commit

The user says "commit this"; you work out *what* changed, split it into commits that each tell one story, and write
messages in this repo's style. The format is non-negotiable (it's in `.github/copilot-instructions.md`), but the
judgment — what belongs together, what the subject should say — is the actual work.

Being asked to commit *is* the permission to commit. The standing rule "only commit when the user says so" is about
not committing on your own after finishing a task; it doesn't make you ask twice here. **Pushing is separate: never
push unless they ask for that too.**

## 1. Look before you write

Always start here, even if you think you know what changed — another session may have touched the repo.

```
git status -sb                  branch, ahead/behind, and every changed path
git diff                        unstaged changes
git diff --staged               anything already staged
git log --format=%s -15         the style in use right now (match it, don't guess)
```

Read the actual diff, not just the file names. A message that says "update the dashboard" when the diff adds a
button and fixes a crash is two commits badly described as one.

### What must never be committed

`keys.env` and `settings.json` are private, and rendered output is huge and regenerable. They're gitignored, so
normally they won't appear — but if one shows up as staged or untracked (a `git add -f`, a new ignore gap, a file
from another machine), stop and tell the user instead of committing it.

| never | why |
|---|---|
| `keys.env`, `settings.json` | the user's private keys and machine settings (`*.example.*` are the templates) |
| `bounce/clips/*/`, `bounce/out/`, `avatars_classic/previews/`, `cast_lineup.png`, `Project/*` | render output and working files |
| `my-notes/ideas.json`, `my-notes/progress.json`, `my-notes/picture_baseline.json` | local data and state, derived from gitignored files |
| `FILMING_NOTES.md`, `*.log` | the user's own notes and logs |
| `scripts/*` (not its README), `assets/music/*` (not its README), `my-notes/video-ledger.md`, `what-works.md`, `roadmap.md`, `channel-stats.json`, `reviewer-log.md`, `reviewer-rules.md`, `user-taste.md` | the user's own scripts, music, videos, channel numbers and taste (blank starters: `my-notes/templates/`) |

Worth committing: `my-notes/staging-issues.md`, `my-notes/templates/`,
`avatars_classic/*.json`, `assets/avatars_classic/<name>/`, `bounce/render/**`, `bounce/core/**`,
`bounce/tools/**`, `tools/**`, the root `*.py`, and the docs.

## 2. Split into one commit per real change

"One change per commit where practical." A reviewer (and a future `git log`) should be able to read one subject and
know what happened. Split when the working tree holds changes that would need "and" to describe together:

- a new feature **and** a doc update that only exists because of it → **one commit** (the docs are part of the feature)
- a new feature **and** an unrelated bug fix you noticed on the way → **two commits**
- a renderer fix **and** a new staging trap it taught you → **two commits** (different scopes, different reasons)
- three new sets added in one sitting → usually **one commit**, unless each needs its own explanation

Use `git add <paths>` to stage each group, and commit it before staging the next. When one *file* contains two
unrelated changes, `git add -p` splits it by hunk — reach for that rather than lumping them together or asking the
user to sort it out.

If you're unsure where a line falls, prefer fewer, well-described commits over many thin ones. Say how you split it
when you report back, so the user can tell you to merge or separate differently.

## 3. Write the message

```
<type>(<scope>)[!]: :<gitmoji>: <imperative summary, ≤ 72 chars, no full stop>

<body: only when the subject isn't enough. What changed, why, what the user will notice,
anything left out or still to do. Wrap at ~100 chars.>

BREAKING CHANGE: <what stops working, and how to adapt>
Closes #<issue>
```

### Type and gitmoji pairs

| type | gitmoji | for |
|---|---|---|
| `feat` | `:sparkles:` | a new capability |
| `feat(assets)` | `:bento:` | new music, models, characters, sounds, faces |
| `fix` | `:bug:` | something was broken and now works |
| `docs` | `:memo:` | documentation |
| `refactor` | `:recycle:` | same behaviour, better shape |
| `perf` | `:zap:` | faster |
| `style` | `:lipstick:` | how it looks (UI, layout) |
| `chore` | `:wrench:` | config |
| `chore` | `:card_file_box:` | shared notes and data files |
| `revert` | `:rewind:` | undoing a commit |
| any | `:fire:` | removing something |
| any, with `!` | `:boom:` | a breaking change is the point of the commit |

Removal beats the type: dropping a doc is `docs(<scope>): :fire: ...`, dropping assets is
`chore(assets): :fire: ...`. Pick the gitmoji for *what the change does*, not for the file's folder.

A breaking change **always** gets the `!` and the `BREAKING CHANGE:` footer. The gitmoji depends on what the commit
is mostly about:

- The break is the point (a command, setting or plan.json key renamed, removed or made to mean something else):
  `:boom:`, e.g. `refactor(staging)!: :boom: rename the shot key "zoom" to "push"`.
- A new feature or fix that breaks one small thing on the way: keep its usual gitmoji, and the `!` and the footer
  mark the break, e.g. `feat(render)!: :sparkles: measured camera by default for new videos`.

### Scope: the area, as this repo names it

Scopes already in use — reuse one rather than inventing a synonym (`render` not `renderer`, `notes` not `my-notes`):

| scope | what it covers |
|---|---|
| `assets` | `assets/`, avatars, sounds, faces, the cast |
| `dashboard` | `tools/dashboard*.py`, `tools/dashboard_page.html`, `tools/dash/*.js` |
| `sets` | `bounce/render/setlib/`, `bounce/render/sets*.py` |
| `render` | `bounce/tools/story_render.py`, the Blender drawing side |
| `staging` | `bounce/tools/plan_story.py`, how beats become segments |
| `check` | `picture_check.py`, `shot_check.py`, `set_geo.py`, `checkall.py` |
| `voice` / `audio` | `audio_tools/`, narration, timings, sound mixing |
| `characters` / `creatures` / `props` / `verbs` / `models` / `scenes` | the thing being added or fixed |
| `notes` | the shared `my-notes/` files (staging traps, research, the blank `templates/`) |
| `pipeline` | `bounce/STORY_PIPELINE.md` |
| `agents` / `skills` | `CLAUDE.md`, `AGENTS.md`, `.github/copilot-instructions.md`, `.claude/skills/` |
| `ideas` / `review` / `upload` / `thumbnail` / `demo` / `settings` | the matching tool |
| `readme` | `README.md`, `TUTORIAL.md` |

A video's own name (`<name>`) is a valid scope when the change really is about that one video.

### What makes a good subject

Write what the change *does for someone*, in the imperative, not what you edited. The repo's own history is the
best guide:

**Example 1:**
Diff: the renderer drew a dark floor pit under anyone crouching or lying down, now keyed off real sinking
Subject: `fix(render): :bug: floor pits only for real sinking, not for bodies that are low`

**Example 2:**
Diff: new `snore`, `pour`, `pull` verbs and a leaf-blower prop for a sleepover video
Subject: `feat(verbs): :sparkles: add the Sleepover kit: snore with Zzz, pour, pull, leaf blower`

**Example 3:**
Diff: a new entry in `my-notes/staging-issues.md` about doors that z-fight
Subject: `chore(notes): :card_file_box: log the school_front door z-fighting trap`

**Example 4:**
Diff: `dashboard_page.html` moved out of `dashboard.py`, no behaviour change
Subject: `refactor(dashboard): :recycle: move the page into tools/dashboard_page.html`

Avoid: `fix(render): :bug: fix bug`, `feat: :sparkles: update files`, `chore: changes`. If the subject needs "and"
or won't fit in 72 characters, that's usually the signal to split the commit (step 2).

### When to add a body

Skip it when the subject says everything (most notes entries, most small fixes). Write one when:

- the change has several parts worth listing → `- ` bullets, blank line between them
- the *cause* isn't obvious from the subject → a short paragraph, like
  "The plain face set draws the mouth right where toto's snout sits, so the bear never showed a mouth."
- something is deliberately left out, or still to do
- it reverts or supersedes earlier commits → name them by short hash

Footers only when they apply: `BREAKING CHANGE:` (plus `!` after the type, e.g. `feat(render)!:`) for anything that
changes how an existing command, file or setting behaves, and `Closes #N` / `Fixes #N` / `Refs #N` for **real**
GitHub issues — never invent an issue number.

## 4. Commit it

A body with bullets won't survive repeated `-m` flags cleanly, and on Windows writing the message with PowerShell's
`Set-Content` puts a BOM at the front — this repo already has one commit whose subject starts with an invisible
`﻿`. Write the file with .NET instead, then `-F` it:

```powershell
$msg = @'
feat(check): :sparkles: add checkall, the picture check over every video

- Diffs every staged plan.json against my-notes/picture_baseline.json, so a new picture word can't
  silently break a finished video.
'@
[IO.File]::WriteAllText("$env:TEMP\commitmsg.txt", $msg, (New-Object Text.UTF8Encoding $false))
git commit -F "$env:TEMP\commitmsg.txt"
```

Use the **single-quoted** here-string `@' ... '@`, not `@" ... "@`. A double-quoted one expands `$...` and
backticks, so a body mentioning `$false` commits the word "False", and `$env:TEMP` commits
`C:\Users\<name>\AppData\Local\Temp` — which both breaks the sentence and writes the user's own username into public
history. You won't notice until you read the log back. Nothing in a commit message ever needs expanding, so the
literal form is always the right one.

Inside `@' ... '@` apostrophes are literal and need no doubling (`don't`, `the narrator's tail` are all fine) — that
doubling rule belongs to ordinary `'...'` strings, and using it here would commit two quote marks. The one real
constraint is that the closing `'@` must start at column 0 of its own line. The `"$env:TEMP\..."` on the
`WriteAllText` line stays double-quoted — that one *should* expand.

For a subject with no body, a single `git commit -m "..."` is fine — `:sparkles:`, parentheses and a breaking-change
`!` are all literal inside PowerShell double quotes. (In **bash** it's the opposite: `!` triggers history expansion
in double quotes, so use single quotes there.)

Then confirm with `git log --format=%s -3` and `git status -sb`, and tell the user what you committed, how you split
it, and that nothing is pushed.

**Commit on `main`** (CLAUDE.md, "Commits"): no branch or pull request unless the change is big or risky, or the
user asks for one. When the user asks to push: `git pull --ff-only` (or `git pull --rebase` if it can't fast-forward:
it only moves your unpushed commits), `git push`, then watch the `checks` run it starts and say how it went:
`gh run list --commit (git rev-parse HEAD) --json databaseId --jq '.[0].databaseId'` (retry every ~10 s until the
run shows up; `--branch main --limit 1` can return the previous push's run), then `gh run watch <id> --exit-status`.
`--commit` needs the **full** sha: a short one finds nothing. In PowerShell 5, don't pipe `gh ... --json` into
`ConvertFrom-Json | Where-Object`: it passes the whole array as one object, so the filter never matches. Use `--jq`,
or store the result in a variable and pipe that. A failure gets a follow-up fix commit, never a force-push. With a
branch: push it, `gh pr create`, wait for `checks`, merge with `gh pr merge --merge --delete-branch`.

## 5. Rewording and fixing up

Only ever rewrite **unpushed** history. Check `git status -sb` right before: if it says `ahead N`, those N commits
are yours to reword; anything already on the remote is not. Another session may have pushed since you last looked,
so don't rely on what you saw earlier in the conversation.

- last commit, message only → `git commit --amend -F <file>`
- last commit, forgot a file → `git add <path>` then `git commit --amend --no-edit`
- several unpushed commits → `git rebase -i HEAD~N` (`reword`)

Never force-push to fix pushed history without asking. If the user wants a pushed commit reworded, explain that it
means a force-push and what that does to anyone else's clone, then let them decide.

## Reporting back

Short and concrete: the subjects you wrote, how you grouped them, anything you refused to commit (a private file) or
left uncommitted, and the reminder that pushing is still up to them. At the user's `beginner` or `intermediate`
level (`python settings.py level`) skip the git vocabulary — "I saved your changes as two commits, nothing is uploaded
yet" — and at `advanced` show the subjects verbatim.
