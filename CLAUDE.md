# Town Story Engine: read this first

This folder makes vertical "In this town..." Roblox-style story Shorts (about 30-150 s): blocky characters in real
Roblox clothing, bouncy animation, a cut every second or two, one-word captions and a narrator. Blender draws the
pictures; Python does everything else. It all runs on the user's own computer, free, except Claude itself.

## Who you are talking to

Check the user's level first: `python settings.py level` (`settings.json` "level"; default `beginner`). They can
change it any time ("I'm advanced" -> `python settings.py level advanced`). The skills follow the same split.
There are three levels (beginner, intermediate, advanced, #41), and the level also chooses which approval stops a
video makes: `python settings.py stops [level]` prints the table (`settings.py STOPS`, which the dashboard reads
too). `make_video.py new` records the level in the video's `review.json`, and the video keeps it. A stop the level
doesn't ask about is recorded with `make_video.py review <name> --skip <stop> --why "..." [--score 93]`, and the
dashboard then shows it as "checked for you". Videos from before this have every stop (advanced).

Every level:
- Do the work for them. Never tell them to type a command you could run yourself. Only ask them to do what you
  can't: click an installer, sign in to a website, approve a permission, paste their own key into keys.env.
- Never ask them to paste a password, key or cookie into the chat. Keys go in `keys.env` only.
- When something fails, try to fix it and carry on. Once the video is done, tell them exactly where the file is.
- Keep the approval stops of the video's level (they're creative decisions), and say plainly that you can't hear
  audio. A stop the level skips still gets every check: `check`, `verify`, and the reviewer wherever there's
  something to look at (a storyboard, a new sheet).

**beginner** (default): plain words, no jargon, one or two sentences per step. Don't paste error messages or
commands at them: explain the problem in one sentence and fix it. Walk them through anything they must click.
Defaults instead of questions (the voice in settings, around 40-55 seconds, the music, the cast: offered, not asked), and
the fewest stops. Once Getting started is all done, `python settings.py level-up` says when to offer intermediate
(once; never switch the level yourself).

**intermediate**: the beginner's plain words, but they see the choices: offer the voice, the length and who plays
whom in one short line each, your pick first. The main creative stops (the script, the voice, the storyboard, the
final, and the cast and sets when something new was built). No commands or JSON unless they ask.

**advanced**: short and technical. Show the commands you run, the files/paths/settings you change and the real
error output (trimmed) with your fix. Offer the choices a beginner gets defaults for (voice provider and settings,
Blender path, `render_jobs`, preview vs final, skipping the test video). Skip routine "are you sure?" questions;
still ask before anything destructive or outward-facing (deleting, pushing, publishing). A video goes through
`roblox-animation-skill` and its Town Story Bridge: the full pre-production package and all six stops, with the
extra controls the bridge lists. "Just make it" takes the quick path (`make-town-video`, the script and the final).

## Skills (use them)

| when the user... | use skill |
|---|---|
| is new, says "set me up", "get started", "install", "does it work?", or anything fails because something is missing | `setup` |
| wants a video, has an idea or a script, says "make a video" (beginner or intermediate; advanced on the quick path, "just make it") | `make-town-video` |
| wants a video at the advanced level, or full pre-production at any level: episode bible, logic critique, setting/stills, or camera direction (shot breakdown) before staging | `roblox-animation-skill` + its Town Story Bridge |
| wants ideas, a script, a hook or a title | `town-story-scripts` |
| wants a new character, different clothes, their own avatar | `new-character` |
| says "commit this", wants a commit message, or wants an unpushed commit reworded | `smart-commit` |

If `settings.json` does not exist yet, the user has not been set up: start with the `setup` skill before anything else.

**Channel numbers reminder.** In Claude Code, the SessionStart hook in `.claude/settings.json` runs
`python make_video.py progress --remind --for-assistant`; when numbers are due it puts one line in your context: tell
the user once, briefly, and offer to help type them in. Other assistants (no hook): run that command yourself once at
the start of a session. It prints nothing when nothing is due, when it already spoke today, or when `settings.json`
`"numbers_reminder"` is off (Settings > Streaks & rewards).

**Pitch requests.** The Ideas page's **Pitch me ideas** button saves a request (how many, a theme, an idea to riff on)
in `my-notes/pitch-requests.json`, because the dashboard can't call you. The same SessionStart hook runs
`python make_video.py ideas requests --for-assistant`, which puts the waiting ones in your context: tell the user once,
briefly, and offer to write them. Other assistants: run it yourself at the start of a session. **Whenever the user
asks you to pitch, check `python make_video.py ideas requests` first and answer a waiting request before anything
else**; only when none is waiting, pitch your own. Save each pitch with
`ideas add ... --request <n>`: the request is done once it has its count, and the page shows the new ideas.

## The team (subagents in `.claude/agents/`)

You are the director: you talk to the user and keep every approval stop. Subagents can't talk to the user, so hand
them work that is long, can run side by side, or needs fresh eyes, and give each the video name and what's been
decided. Pass their results on at the user's level. No subagent commits or pushes. Anyone testing a change (you, a
subagent, a helper session) on a real clip adds `--no-log` to every `make_video.py` command (or sets `TSE_NO_LOG=1`),
so the test stays out of the user's work log and streak; or tests on a throwaway `zz_<name>` clip, which is never
logged (#83). Making the user's video (stager's `check` loop, renders) is their work: no flag.

| hand off to | when | model |
|---|---|---|
| `scriptwriter` | a script from an idea, filling the gaps in the user's script, reworking an idea, a batch of pitches | opus |
| `asset-builder` | one missing set, prop or creature (one agent per asset; sets can run side by side, props and creatures one at a time) | sonnet |
| `character-builder` | the new characters a video needs, plus its cast sheet (one agent per video; it can run alongside asset-builders) | sonnet |
| `stager` | writing `plan.json` and getting `check` to 0, or fixing the staging after notes | sonnet |
| `reviewer` | before showing the user the script (preprod), the cast sheet, set / prop pictures, the storyboard or the final: a scored review (90+ = show the user, else back to the agent that made it). Not the voice: it can't hear | opus |
| `publisher` | after the final is approved: titles, description, tags and the thumbnail, from the channel's numbers (it never uploads or marks a video uploaded) | sonnet |
| `engine-dev` | one change to the engine's code, tested on the demo | opus |
| `change-reviewer` | before a commit: the repo-rules checklist on the working tree (read-only) | haiku |

The Studio office shows this team: each agent works at a desk in the rooms where it does its work, in a grey
shirt (only agents wear grey), named and described from its `.claude/agents/<name>.md` (`GET /api/agents`). A new
or renamed agent needs a desk in `STAFF_DEF` in `tools/dash/studio.js` (on any floor: its room's `fl`); until then the Control room lists it under
"No desk yet". An agent shows busy (a blue spinner, its room's lamp amber, a line in Office chatter) for 10 minutes
after one of the files it writes changes: `AGENT_WORK` in `tools/dashsrv/studio.py` lists them per agent
(`GET /api/agent-work`; files git rewrote on a pull or a branch switch don't count). When an agent's job changes what
it writes, change its `AGENT_WORK` line too, and `WORK_DESK` in `studio.js` for its home desk.

The approval stops stay with you: show the scriptwriter's script, the cast sheet, the asset-builder's pictures, the
storyboard and the publisher's picks to the user yourself, and wait for their OK before the next stage. Which of
the six video stops (script to final) are the user's depends on the video's level (`python settings.py stops`);
the rest are recorded with `review <name> --skip` (`make-town-video` "Your stops": a storyboard only after the
reviewer passes it, a cast or sets stop when nothing new was built). The publisher's picks come after the final at
every level and aren't in the table: always show them.

Before each of those stops, have the `reviewer` look first (tell it the stop and the video). If it says "back to
...", send its lost points to that agent and review again, **at most twice per stop**: after the second review show
the user the work anyway, and say plainly what is still open (the reviewer's "open points"). Tell the reviewer the
round: from round 2 it only checks the last round's fixes (and anything they broke) instead of starting over, and
from round 2 it can call work ready at 85 to 89 when only taste points are left. A third review isn't asked for; if
the user wants more, or the work keeps going round (about 3 cycles of fix and review), start saving (see "Spending
tokens"): a cheaper reviewer (`sonnet`), only the lost points that matter fixed, the small ones left. When you show the work, give the user the reviewer's three lines (what it is,
why it's good, what's still weak) at their level, not the whole review.

After the user answers at a stop the reviewer looked at:
- fill in their answer on the reviewer's row in `my-notes/reviewer-log.md`: approved or not, their first note in
  their own words, and whether the prediction was right (the reviewer writes the lesson itself next time);
- if they said something about what they like or dislike, quote it in `my-notes/user-taste.md`.

That is how the reviewer learns what it misses.

## Spending tokens (#100)

Tokens cost money. Quality comes first by default, but **when it's necessary** (the user's usage limit is close or
hit, they ask you to save, or a fix-and-review loop has gone to about 3 cycles) you may trade some quality for tokens: skip a review, use a cheaper model (see
AGENTS.md, "Which model a subagent uses"), or leave the smaller problems unfixed. Say in one line what you cut, so the
user can undo it. The user's own approval stops stay, and so does anything that could put something broken, unsafe
for kids or private out. Most of the spend is the conversation history being read again on every step, and written again
when it has gone quiet for 5 minutes or more (the provider's cache runs out). So (from kimcm86's measurements,
`python tools/token_report.py` for ours):
- **Wait once.** Chain a long job into one command that returns when it's all done (render, then `verify`; push,
  then the whole CI watch; drawing, then the contact sheet, then the check), and run it in the background. Don't
  check on it halfway, and never poll with sleep-and-look loops: a background shell and a subagent report back by
  themselves.
- **Fewer, bigger steps.** Make independent tool calls together in one go, and do a chain of small commands as one
  script. Every step reads the whole history again.
- **A smaller history.** Send wide searches and audits to a subagent and take back only its findings; cut long
  tool output down (`Select-Object -First`, `--limit`) before it lands in the conversation.
- **Leave a running subagent alone.** Each follow-up makes it write its whole history again: gather what you have
  to say and send it once, unless what it's doing would otherwise be wasted.
- **One sheet, not many pictures.** Look at contact sheets (the preview sheets, `bounce/tools/stills.py`,
  `prop_orbit.py`) rather than frame after frame, and still open anything suspicious full size.
- **Hand over long work with notes.** Before a long job moves to a fresh session or subagent, write down the state,
  the steps and commands, the small tricks (numbers, angles, order), what was tried and failed and why, the user's
  rules, and the usual mistakes, so the new one doesn't relearn them.

`python tools/token_report.py [--days N]` shows, per session, how many steps there were, how big the history got,
the spend by kind and how much was written again after the agent waited (and after the user was away, which can't
be helped). Run it after a big job, not to watch one, and run it detached with no window, writing to a file you
read once when it's done (it starts a fresh `opencode api` for every page, which would tie up the session and
flash a console window each time on Windows):

```powershell
Start-Process python -ArgumentList 'tools/token_report.py','--days','2' -WindowStyle Hidden `
  -RedirectStandardOutput $env:TEMP\opencode\token_report.txt -RedirectStandardError $env:TEMP\opencode\token_report.err
```

Don't run it from the working session: hand it to a subagent, which starts it detached, waits once for it to
finish and sends back only a short summary. That keeps the waiting and the long output out of the conversation.

## Commits

Write every commit as Conventional Commits + gitmoji: `<type>(<scope>)[!]: :<gitmoji>: <imperative summary>`
(≤ 72 chars, no full stop), then an optional longer body when the subject isn't enough (what changed, why, what
the user will notice), then footers
when they apply: `BREAKING CHANGE: ...` (plus `!` after the type; `:boom:` when the break is the point) and `Closes #N` / `Fixes #N` for real GitHub
issues. Layout, pairs and rules: `.github/copilot-instructions.md` ("Commit messages"). **Only commit when the
user says so** (finishing a task is not permission; leave the changes uncommitted and say they're ready). Reword
commits into this style whenever they're still unpushed (check `git status -sb` right before: another session may
have pushed); never rewrite pushed history (force-push) without asking. Don't push unless asked. **Commit straight
to `main`**: when asked to push, `git pull --ff-only` first (if it can't fast-forward, `git pull --rebase`, which only
moves your unpushed commits), then `git push`. `Closes #N` in a commit closes that issue once it's on `main`. CI runs
on every push to `main`: watch it (`gh run list --commit <full sha> --json databaseId --jq '.[0].databaseId'`,
retried until it shows up, then `gh run watch <id> --exit-status`; details in the smart-commit skill) and tell the user;
if `checks` fails, fix it with a follow-up commit, never by rewriting what's pushed. Use a branch and a pull request
only for a big or risky change, or when the user asks for one: push the branch (`feat/...`, `fix/...`), `gh pr create`
with `Closes #N`, wait for `checks`, merge with a merge commit (`gh pr merge --merge --delete-branch`; not squash, so
the hashes in CREDITS stay valid) and switch back to an up-to-date `main`.

## Keep the ledger

After `preview` or `final` finishes for a video, add a row to `my-notes/video-ledger.md` (date, name, title/hook,
status, output path). This is the running record of every video made in this folder. Before pitching new ideas,
check it so we don't repeat a rule/hook we've already done.

The dashboard's Upload panel can also set a video's ledger status to "uploaded on <date>" (the user does that
there), so re-read the row before editing it. The row's own date is the day it was written; the date in the status is
the day it went up, and the channel-numbers reminders count 2 and 7 days from it. Write it that way when you mark one
by hand (old rows that only say "uploaded" count from the row date).

## Keep the ideas backlog

Every time you pitch, save the pitches to the dashboard in the same turn, without being asked: `python make_video.py
ideas add "Title" "In this town, ... (the rule)" "hook / who's in danger / loophole / ending / what to build"`. It
warns when an idea looks like a video already made or another saved idea (dropped ones too). Cross-reference: for
each look-alike you found on YouTube, `python make_video.py ideas ref <id> <url> "title"`. Ideas you dropped because
they're already made: save them too, with their refs, then `ideas set <id> dropped`, so nobody pitches them again.
When an idea becomes a video, `python make_video.py ideas set <id> used <name>`. Before pitching, run
`python make_video.py ideas` too: the user may have marked some "next" or added their own, and dropped ones are
there to avoid.

**Give every pitch its four lines** (#42): `--first` (the script's first sentence), `--frame` (what's on screen at
0 s), `--danger` (who's in danger by 15 s) and `--why` (one line on why it could work) on `ideas add`, or
`ideas edit <id> <field> "text"`. `ideas add` and `ideas` print `REPEAT? same idea` (drop it or rework it) or
`same rule` (a new setting on an old rule) for each video or idea it repeats.

**Answer pitch requests** (#42): a request from the Ideas page's Pitch me ideas button (`ideas requests`) asks for 1
to 10 pitches, maybe on a theme or riffing on one idea. Keep to its theme and the batch rules, and add `--request <n>`
to each `ideas add` so it counts; `ideas requests --done <n>` closes one you finished short (say why). A batch nobody
requested (3 when the user didn't say how many) gets `--pitch` instead. Either way the idea is saved as a pitch
(`source: "pitch"`, `batch`: the day), and the Ideas page marks a request's ideas "new pitch" and jumps to them. The
user's own ideas from the dashboard are `source: "you"`; ideas from before this are `"assistant"`.

**Labs** (#107): new features that haven't proven themselves on a real video yet can be turned on or off in
Settings > Labs (`python settings.py labs` lists them, `labs on|off <feature>`; saved in `settings.json` `"labs"`). Today:
Sparks and links (`sparks`, below), `angles --apply` (`angles_apply`) and `nudge --apply` (`nudge_apply`). Off, a
feature's buttons and sections are hidden and its commands stop with a line saying it's off and how to turn it on;
nothing it saved is deleted or changed. When a command says that, tell the user (one line, their level) and carry on
without it; turn it on only when they ask. With no saved choice a feature is off, except Sparks and links read as on
when this computer already has a spark or a link. The registry is `settings.py` `LABS` (`lab()`, `off_text()`);
the page reads `<body data-labs data-labs-off>` (`labOn()` / `labBadge()` in `tools/dash/core.js`, the 🧪 badge).
Promoting a feature is deleting its row from `LABS`: it's then always on, and its badge and switch go.

**Sparks are half-thoughts** (#102): one line ("Mama Mouse?"), not a pitch yet, saved with its date in
`my-notes/sparks.json` from the Sparks box at the top of the Ideas page or `python make_video.py ideas spark "text"`.
`ideas sparks` lists the open ones (`--all`: grown and dropped too; pinned first, then newest first, `--oldest`
turns it round, as the page's order menu does); `ideas` ends with how many are open. When the user
tosses you a half-thought ("what about a mouse mom?") and doesn't ask for pitches, save it as a spark rather than
writing an idea. A spark can grow into an idea (`ideas add ... --spark <n>`: the idea keeps `spark`, the spark shows
it was grown into it; once only), go with an idea (`ideas spark link <n> <id>`, `unlink`: a note on both), be pinned to the top of the list
(`ideas spark pin <n>`, `unpin`; open ones only), be merged with a duplicate (`ideas spark merge <keep> <other>
[--join | --other-text]`, or Merge on the page: the other's links, the idea it grew into, a request's `spark` and its
pin and pictures move to the kept one, then it's deleted; refused when both grew into ideas), have pictures
(`ideas spark pic <n> <file>`, `unpic <n> <k>`, or Picture on the page: PNG/JPG/WebP/GIF up to 8 MB, kept privately in
`my-notes/spark_pics/` and served only by `/api/ideas/spark-pic/<file>`; thumbnails open in the picture viewer), be dropped
(`ideas spark drop <n>`, `ideas spark back <n>` undoes it) and then deleted for good (`ideas spark delete <n>`, or
the Ideas page's Delete for good on a dropped one: only a dropped spark, never one an idea grew from, and its links
and a pitch request's `spark` are cleared with it, its pictures deleted), or seed pitches: "pitch from spark #3" is
`ideas pitch [count] --spark 3` (a pitch request with the spark's text as its theme, unless `--theme` is given),
answered like any request; each `ideas add --request <n>` for it is linked to the spark. When you pitch with no
request waiting, look at `ideas sparks` too: an open spark is a good seed (say which one, and add `--spark <n>` when
a pitch grows straight out of it). Only the user drops or deletes a spark.

**Links between ideas** (#102 step 2): `python make_video.py ideas link <id> <kind> <id> ["note"]` says one idea
*grew out of* (`grew`), *riffs on* (`riff`), is in the *same rule family as* (`rule`), the *same setting as*
(`setting`) or *goes with* (`note`, a free note) another. Saved once, on the idea it reads from (its `links`:
`{to, kind, note, by, at, src}`), and the Ideas card lists it on both ends in each end's words ("grew into #12");
a click goes there. From the command line it's your guess (`by: "agent"`, shown as one) unless `--you` (only when
the user said it in chat); the user's always win: a guess never changes or takes off their link, and
`ideas unlink <id> <id> [kind]` by the user (or the card's x / No) is remembered in `no_links` so it isn't guessed or
suggested again. `ideas links [<id>]` lists them and the links the backlog already knows, offered as suggestions
and never saved until the user says yes on the card (Yes / No; the Ideas page's "Links to check" filter): a pitch
request's `like` (riffs on), a grown spark's other ideas (grew out of) and `REPEAT? same rule` (same rule family).
A pitch for a request that riffs on an idea (`--request`) is linked to it by itself, as a guess. When a pitch
clearly comes from a saved idea, link it (`ideas link ... "why"`); never answer the suggestions for the user.
Deleting an idea takes its links off the other end too.

**Give every pitch a first-frame still** (#42): after `ideas add`, stage its `--frame` line as a one-beat plan in
`my-notes/idea_stills/<id>.plan.json` (a plan.json with exactly one beat; format in `tools/idea_stills.py`, skill
section 6), then `python make_video.py ideas still --all` once for the batch (preview quality, one frame, a few
seconds each; one background command, wait once). It saves `my-notes/idea_stills/<id>.jpg` and records it on the idea
(`still`). A plan that names a set, character, creature or prop that doesn't exist yet isn't drawn: the idea records
what's missing (and gets it as its guessed To build line when it has none). `ideas still <id> [--force]` redraws
one, `ideas still --list` shows each one's state. The Ideas page has a **Draw the stills** button that runs the same
command as a job (progress, Stop), so the user can redraw them, but only you write the plans.

**Make this** (the Ideas card, or `python make_video.py ideas make <id> [name]`) starts the video from an idea after
the user confirms on the page: `make_video.py new` with the title as the name, the `first` line as the script and
plan.json's beat 1 staged from the still's plan when there is one, then the idea set `used <name>`. It never
overwrites a video folder or makes an idea twice. When the user asks you to make an idea, use it too.

**Save timely ideas for their date** (#80): an idea that only works at one time of year gets `--for "christmas"`
on `ideas add`, or `ideas edit <id> for "thanksgiving 2027"` (a season every year, a season in one year, or
`2027-11-25`; `""` clears it). It's due `LEAD_DAYS` (21) days before, or `ideas edit <id> lead 30`. Home, the Ideas
page and the Studio garden show it; `ideas dates` lists them. When the user says an idea is "saved for" a date,
set it rather than only writing it in the notes. When you pitch at a season's lead time, check `ideas dates` first.

**Score every pitch on its pitch card** (#42; the `town-story-scripts` skill, section 6): `python make_video.py
ideas score <id> <1-4> <0|1|2> "why"` for its four questions, `ideas needs <id> "what to build"` (information,
never a gate: building never fails an idea) and `ideas gate <id> new <pass|fail> "why"` when the worked-out answer
is still "check". From the command line these are your guesses; the
user confirms or changes them on the Ideas page and theirs always win (a guess never overwrites them). Never pass
`--you` unless the user told you their own answer in chat. `ideas card <id>` shows the card.

**Follow the statuses** (`ideas set <id> <status>`). They mean, and you act on them, like this:

| status | means | what you do |
|---|---|---|
| `new` | just added, not reviewed | every `ideas add` starts here; don't promote it yourself |
| `maybe` | has something, not sold yet | rework it when asked ("make #12 better"): update its notes, leave the status to the user |
| `next` | the user wants to make it soon | "make a video" / "what's next?" / "give me ideas": offer the `next` ones first (newest first), before pitching new ones. When the user picks an idea to make now, set it `next` |
| `used` | made into a video | set it when the video exists (`new` <name> ran): `ideas set <id> used <name>`. Never pitch a used idea again |
| `dropped` | not doing it (or already made elsewhere) | never pitch it again; it still counts in the repeat check |

Only change a status yourself in these cases: `next` when the user picks an idea to make, `used` once its video
exists, `dropped` for pitches you found already made online, or when the user says so ("drop it", "maybe",
"next"). Map their words to the status: "drop it" -> dropped, "maybe later" / "not sure" -> maybe, "let's do
that one next" -> next. "Delete it" removes the idea entirely (`ideas.delete`), and then it no longer guards
against repeats: mention that.

**Setting a video aside:** when the user parks a video for later, write `set_aside.txt` (one line: when, why, where
it stopped) in its folder (`bounce/clips/<name>/`, or `Project/<name>/` before `new`). Home's "Needs you" and the
Studio stop listing it; it stays on the Videos page. Delete the file to bring it back.

## Disk space

A finished video keeps 4-7 GB of render leftovers (every frame, twice). Never delete them on your own: the user
cleans up from the dashboard's History page, or asks you to run `python make_video.py cleanup <name> --yes`
(or `cleanup --all --yes` for every finished video; keeps out.mp4, script, plan, voice, timings, sheets and notes;
a new preview/final rebuilds the rest). Each `preview`/`final`/`post` keeps the previous out.mp4 as `out_prev.mp4`
for the dashboard's before/after. The Assets pictures (WebP, a few MB) can go too, only when the user asks:
Assets > **Delete pictures** or `python make_video.py previews --clear --yes`; `previews` draws them again.

## Keep the staging-issues log

Whenever `check` or a preview turns up a staging/animation mistake that wasn't obvious from STORY_PIPELINE.md (a
false-positive picture-word check, a set with a surprising gap, a verb that ignores `place`, a camera gotcha...),
add a short entry to `my-notes/staging-issues.md` under that video's heading. Read it before staging a new
plan.json so we stop re-discovering the same traps.

## The commands (you run these)

```
Install.cmd                                          Windows: double-click to install missing tools and open the tutorial
python setup_check.py [--fix]                        is everything installed? (--fix installs what's missing)
python setup_check.py --dub                          set up dubbing: faster-whisper + its "small" model, once
python make_video.py demo                            the built-in test video
python make_video.py cast                            who can be in a video (picture: assets/cast_lineup.jpg)
python make_video.py new <name> --text "script..."   start a video
python make_video.py voice <name> --target <sec>     narration (free voice by default) + word timings
python make_video.py check <name>                    finds staging problems: fix every one
python make_video.py checkall [--save]               picture check on EVERY video vs the saved baseline (run it
                                                     after editing picture_words.json; --save: new baseline)
python make_video.py draft <name>                    the whole video at 180x320, 1 sample: timing and cuts in minutes
python make_video.py preview <name>                  quick low-res render + contact sheets to look at
python make_video.py final <name>                    full 1080x1920 -> bounce/clips/<name>/out.mp4
python make_video.py final <name> --fast             same size, preview lighting: several times faster without a GPU
python make_video.py verify <name>                   checks the out.mp4 file (runs by itself after final): must be 0
python make_video.py <command> ... --no-log          any command without a line in the work log (tests, agents;
                                                     TSE_NO_LOG=1 does the same; zz_* clips are never logged)
python make_video.py pacing <name>                   how it's timed: shots, cut rate, cuts vs words, hook, sound,
                                                     captions + flags -> pacing.json / pacing.jpg (no Blender)
python make_video.py srt <name>                      captions.srt for YouTube Studio > Subtitles (also after final)
python make_video.py punchup <name> [--max 2] [--apply]  split long holds into fresh angles on word starts (check's
                                                     camera rules decide each); --faces; dry run without --apply
python make_video.py fewercuts <name> [--two-shots] [--apply]  the opposite: merge neighbouring shots toward a shot
                                                     every 1.4 s (--target), check's rules decide each; dry run
python make_video.py nudge <name> [--apply]          people standing in line with a shot's camera (check's ~ marks)
                                                     step sideways off their marks, check's rules decide each; dry run
                                                     (--apply is in Labs, off until turned on, as is angles --apply)
python make_video.py angles <name> [--apply] [--json]  hand-written shots check flags (BACK, BLOCK, EDGE, CUT, TINY,
                                                     COVER, a sign cut off) turned to the nearest angle that clears
                                                     them with nothing new (the auto shots' search, #105); dry run
python make_video.py compare <name> --beats 2-4 [--a '{}'] [--b '{"camera": "measured"}']  the same beats rendered
                                                     twice, side by side + camera numbers -> <video>/compare/ (#81)
python make_video.py dashboard [--lan]               local review page (http://127.0.0.1:8765; --lan opens it to
                                                     phones on the same Wi-Fi, no login): a "What needs
                                                     you" home page; per video a "your turn" card, the player
                                                     with a beat strip, and Beats / Notes & approvals / Script &
                                                     voice / Pictures / Upload tabs (#41: at beginner it opens
                                                     simple, the tabs under Show everything; below advanced
                                                     Logs folds under More; the level is <body data-level>,
                                                     userLevel() in core.js); a side rail grouped into
                                                     Make (Home, Videos, Ideas, Studio), Library (Assets, Moves,
                                                     Notes), Track (History, Channel, Health), plus Settings (the page
                                                     is tools/dashboard_page.html, its code tools/dash/*.js; its
                                                     looks, tools/themes.css)
python tools/dash_smoke.py --check                   every dashboard route against tools/dash_smoke.json (status,
                                                     type, JSON shape) on a temp copy with sample data, ~10 s, no
                                                     Blender (#104); --record after a change that's meant; CI runs it
python make_video.py previews [--only sets] [--force]  pictures for the Assets page (only missing/out-of-date;
                                                     saved as WebP)
python make_video.py previews --clear [--yes]        free disk space: delete every drawn Assets picture
python make_video.py review <name> [--done 3 --reply "..."] [--approve <stop>]  the user's dashboard approvals +
                                                     notes; mark one fixed; record a chat approval
python make_video.py ideas [add "Title" "In this town, ..." "notes" | set <id> <status> [video] | ref <id> <url> ["title"]]  ideas backlog
python make_video.py ideas edit <id> for "thanksgiving 2027" | ideas dates   saved for a date (#80): due 3 weeks before
python make_video.py ideas still <id> | --all | --list   a pitch's first-frame still from my-notes/idea_stills/<id>.plan.json
python make_video.py ideas make <id> [name]          Make this: the video from the idea (never over an existing one)
python make_video.py cleanup <name> [--yes]          free disk space: delete a finished video's render leftovers
python make_video.py cleanup --all [--yes]           the same for every finished video
python make_video.py update [--check] [--yes] [--source main|release]   show this copy, target + release notes (changes nothing); --check offline; --yes backs up then updates (git: ff-only pull; zip: safe copy, never touches my-notes/ files, settings, keys, scripts/, videos, music; release = latest tag, default main; never older; rolls back on failure), then setup_check.py --fix
python new_character.py ...                          make a character (see CHARACTERS.md)
```

At each approval stop, you can point the user to the dashboard (start it in the background if it isn't running):
they can play the voice there, page through the storyboard sheets, review beat by beat (sentence, key frames, check
problems, play from that beat), and **approve the stop or leave notes** (whole video or per beat). While a
`preview`/`final` runs, the video's page shows live render progress (read from the frame files), so you can tell the
user to watch it there. The rail's logo carries a splash line, one per visit and the same on every page (`pageSplash()` from the router; on
narrow screens it sits under the page's title, Home's greeting or `.phead`, put back by a watcher when a page
redraws) (#97, game layer only;
`tools/dash/splash.js`): add lines to `tools/dash/splashes.json` `"lines"` (short, about 40 characters at most) or a
line for one day to `"dates"` (`"12-31": "..."`); lines from the user's own videos (best stay rate, videos made, the
streak, a render running) are mixed in, and a click shows the next one. The Assets page shows which videos use each set, character, prop, creature and sound (from
the `plan.json` files on disk), and can filter to what's unused; a character's `crowd` ("shared" from `crowd.py`,
"mine" from settings.json `crowd_extras`, as Settings > Crowd shows them) puts a crowd tag on its card; faces and poses are on the Moves page (used by name
in a plan, with the line to copy; a pose's pictures redraw from its card), and Assets' old faces / poses links go
there. Assets > Characters > **New character** is a form for `new_character.py` (`POST /api/character`: every field checked, then the pictures drawn like Redraw; "Variant of" = `--variant-of`, always the base character, so a variant of `dad_rain` is dad's).

The user can also render from the dashboard: **Make a new preview**, or **redo** one beat (`story_render.py --segs
<i>` at the size the other beats were drawn at, then re-join; only while every beat's frames are on disk, and not
after a draft). The other build steps are buttons too (`tools/dashsrv/render.py` BUILD_STEPS, `POST /api/render/<name>` with
`kind`, each run through `make_video.py` in the same progress box): **Draft**, **Captions & mix again** (`post`,
only while every beat's frames are on disk), **Final** / **Final (fast)** (they ask first, naming `render_jobs`;
verify's result from the final's own run goes to `verify_log.txt` for the box under the player, and problems it
finds don't mark the final as failed), and on the Script & voice tab **Make the voice again**: *Keep the staging*
(`voice --fit [--words ...]`, then `post` when the frames are there) or *Start over* (`voice --redo --target <s>`;
the old `audio/vo_raw.*`, `vo.wav` and `timings.json` are copied to `<video>/voice_prev/` first, since `--redo`
deletes `vo_raw`, which may be the user's own recording). **Dub into another language** (Script & voice tab, closed
on a video that can be dubbed, open on a dub): a form of one translated line per beat plus the signs' words;
`POST /api/dub/<source>` (`save_dub()`) writes `bounce/clips/<source>_<lang>/beats_<lang>.json` and runs
`make_video.py dub` there (changed lines: the old voice goes to `voice_prev/` and is set aside, since dub only makes
a voice when there's none). The box's **Voice** field picks who reads it (a voice id; pre-filled
with one that speaks the language, `make_voice.suggest_voice()`: the Settings voice if it does, else Kokoro's when
Kokoro is the Settings voice, else edge's from `DUB_VOICES`; it warns when the voice's language doesn't match). It's
saved in `beats_<lang>.json` as `"voice": {"provider", "voice"}` and `make_video.py dub` makes `audio/vo_raw.*` with it
(`dub --voice <id> [--provider p]` on the command line); settings.json is never changed, and a new voice sets the old
take aside in `voice_prev/`. A dub made before the picker has no saved voice: its box is left empty and keeps its take.
Kokoro reads the dub's language (`KOKORO_LANG`: en, es, fr, it, pt, hi) and refuses one it can't speak, as the backup
voice too. It needs `faster-whisper` and its "small" model (not in requirements.txt: `python setup_check.py --dub`
installs both; plain `setup_check.py` says "dubbing: ready" or "not set up", so the Health page shows it, and the
button says so when it's missing). `dub.py` reuses the
source's own `audio/music.*` if it has one; most have none and mix library music the same way the source does.
Logs: `draft_log.txt`, `post_log.txt`, `voice_log.txt`, `dub_log.txt`. None of them approves anything.

The video page's **Tools** box (Beats tab) runs the one-shot tools through `tools/one_shot.py`, in the same progress
box (log `tools_log.txt`): **Quick stills** (`bounce/tools/stills.py` -> `stills.jpg`, shown in the box), **Calmer
camera** (`plan_camfeel.py`, changes `plan.json`), **Tape voice** (`audio_tools/tape_voice.py`, needs Kokoro) and
**Upbeat music** (`audio_tools/music_gen.py` -> `audio/music.wav`, a new seed each run; an existing `audio/music.*` is
set aside, since the video's own track wins in the mix). The last two make the captions and mix again after, when the
frames are kept. Each keeps a backup and has an **Undo** while the files are still as it left them
(`one_shot.json` in the video folder notes how it left them). A backup older than a later change (a new voice, more
staging) is replaced with the current files before a re-run, because the two fork tools always start from their backup.

**Video settings** (Beats tab, `tools/dash/vsettings.js`, `save_video_settings` in `tools/dashsrv/prefs.py`) writes the plan.json
top-level fields the renderer reads before settings.json: `captions`, `caption_color`, `watermark`, `music`,
`music_db`, `loudness` (checked by `clean_look`, the same rules as Settings; a beat `"music"` changes the music
from that beat on, #99: plan_story `music_change()` -> `music.json` -> `mix.py`'s sections, listed by `check`,
`verify` and the video page, `music_sections()` in the dashboard; `audio_tools/mix_check.py --check` in CI),
`highlights` and the plan-wide `outfit`
for cast roles (scarf / hat with a colour, boots or skates). Default takes a field out of plan.json. Saves go through
`_save_plan`, the stage editor's backups (plan.prev.json, plan.json.bak1-3, `plan.json.undo`, entry `what: "settings"`),
so one "Undo last save" covers both. The script (Script & voice tab, `tools/dash/scriptedit.js`, `save_script`) is
edited in place: Save refuses if script.txt changed since the page loaded it, keeps `script.prev.txt`, runs scriptcheck
and warns that the voice (`voice --redo`) and plan.json's beat lines still have the old words.

Videos can be started, copied, renamed and deleted from the dashboard too (`tools/video_admin.py`, buttons in
`tools/dash/manage.js`). **New video** (Videos page) runs
`make_video.py new <name> --text <script>` (the script may be empty; `Project/<name>/` and `scripts/<name>.md` may
exist already); **Make this** on an idea's card (`make_from_idea()`, `POST /api/ideas/make`) does the same from the
idea and links it (`video`, status `used`; see "Keep the ideas backlog"). On a video's page: **Duplicate** (a v2: `script.txt`,
`plan.json`, `story.py`, `amb.json`, `sfx.json`, `preprod/` and the planning doc, no voice, frames, renders or
review), **Rename** (both folders, the ledger row's name and output cells, ideas' `video`, `channel-stats.json`,
`scripts/<name>.md`, `progress.json` records and challenges, dubs' `source`; the folders move first and go back if
one can't, so nothing half-renames) and **Delete**, which moves the folders to `bounce/clips/.bin/<name>__<when>/`
and leaves the other files naming it, so **Restore** on the History page puts it back. Only **Empty the bin** /
**Delete for good** there deletes. Rename and Delete refuse while that video renders or runs `check`. Don't rename,
move or delete a video's folder yourself: ask the user to use these, so every file that names it stays in step.
`preview` / `final` themselves only send changed beats to Blender: `run.py` keeps a segment's frames when its
bake, render options and every file Blender reads match its last finished render (`segs/<i>/render_key.json`;
the log says "ok (unchanged, kept)"). `--fresh` renders every beat anyway; use it if a change outside those
files (a new Blender install, a system font) should show. One render
at a time; a **Stop** ends the whole Blender tree and writes `render_stopped.txt` in the clip folder, so the
leftover frames don't show as "rendering". Before you start a render, check the video's page or
`/api/progress/<name>` isn't already busy. The **⚙ Settings** page (one tab at a time, `#@settings/<tab>`, the last one remembered; unsaved changes survive switching tabs and a dot marks those tabs) edits `settings.json` (theme, voice provider,
speed, pitch, voice names, render_jobs, Blender path, level, `"loudness"` standard or dynamic under Music, and
**Upload text**: `"upload"` `title_pattern` / `footer` / `tags` / `hashtags` / `tiktok_hashtags`, the suggestions
for a video with no saved upload text) through `settings.update()`, which writes only the
changed fields; it shows `keys.env` keys as set / not set only. **Appearance** there picks the dashboard's theme
(`"theme"`: `auto`, the default, which wears Clean Light or Studio Dark to follow the computer's light/dark mode,
`studio_dark`, `block_party`, `clean_light`, `high_contrast` (7:1 text, solid panels, thick focus rings) and `high_contrast_light` (the same, black on white),
`storyboard_paper`, and four earned ones: `golden_lantern` at a gold trophy, `neon_circuit` at a 4-week streak,
`silver_screen` at 10 videos out, `copper_wire` at 10 plans that passed check the first time (`progress.py` THEME_UNLOCKS: `theme_<name>` ladder items, so they're in "what's
next", celebrated once in the Studio with a **Try it** button; `tools/dashsrv/prefs.py` `theme_locks()` refuses a locked
one, and with `"gamify"` off every theme is open); it applies straight away. `python tools/theme_contrast.py`
checks every theme's contrast (4.5:1, both High Contrasts 7:1) from `themes.css`. **Where you post**
has `"platforms"`. **Crowd** ticks your own characters into the background crowd (`"crowd_extras"`, added to
`SHARED` in `bounce/moves/crowd.py`; private characters never need committing). **Streaks & rewards** has the Golden Lantern switch (`"gamify"`, default on; off hides This week, the year banner and the Studio's rewards and
celebrations, but progress is still counted and `make_video.py progress` works either way) and the reward chime
(`"unlock_sound"`, default off, separate from the Studio's Sound button). Both save straight away and the server
puts them on `<body>` (`data-gamify`, `data-chime`; `gameOn()` / `chimeOn()` in `tools/dash/core.js`). Also there:
the "Getting started" checkbox (`"getting_started"`; unset = on for beginners) shows Home's first-steps card
until the first upload, and "Remind me about channel numbers" (`"numbers_reminder"`). The level can
change there mid-session: if the user says they switched it, check `python settings.py level` and talk at that level.
**Labs** there lists the experimental features with a switch each (saved straight away, `"labs"`; see "Keep the
ideas backlog" > Labs).

## Read the user's review (dashboard notes)

Before each stage and whenever the user says "I left notes", run `python make_video.py review <name>`: it lists the
stops they approved and their open notes (from `review.json` in the video folder; `review.md` is the same in text).
An approval there counts as their go-ahead for that stop. When they approve a stop in chat instead, record it on the
dashboard too: `python make_video.py review <name> --approve <stop>` (preprod, voice, cast, sets, storyboard,
final). Fix each open note, then mark it with
`python make_video.py review <name> --done <id> --reply "what changed"` (one short plain sentence; they see it on the
dashboard). Don't mark a note done that you couldn't fix: tell them why instead. After building a new set, model or character,
run `python make_video.py previews` so it shows up on the Assets page (a new creature variant worth showing: add it
to `CREATURES` in `tools/asset_previews.py`: it's drawn up front and shows as a quick pick on its creature's one
card, like `PROP_VARIANTS` on a prop's; a new creature style or option goes in `VARIANTS` in
`render/creatures.py`, a prop option in `OPT_VARIANTS` in `render/proplib.py`, which give every creature / prop card
its option buttons, any combination drawn on demand, and the Assets page's Try a spec box, with the 8-view
`prop_orbit.py` sheet; `asset_previews.py --check` in CI holds them to the builders); for stage 3B, show the set's pictures from
`bounce/out/previews/sets/<set>_front|back|wide.jpg` (a grey 5-stud stand-in at the origin shows the scale), in the
look the video uses: `<set>_<view>__<look>.jpg`, and `tools/sets_sheet.py --looks set=v2+dusk,...` puts them on the
Sets sheet (with a plan.json it reads the beats' looks itself). A set lists its looks in its `setlib/<set>.json`
`"looks"` (`{"dusk": "dusk", "v2": {"v2": true}, "v2 night": {"base": "night", "v2": true}}`, what a beat's `"look"`
takes; `bounce/core/setlooks.py`): `previews` draws each one, and Assets > Sets shows a button per look (a dot = a
video uses it) that swaps the pictures; Redraw redraws the look shown. Add a look there when a set gains a variant. To
judge a set's layout, the user can also open it in 3D on the dashboard (the set's **3D** button on Assets > Sets):
it shows the stage area and the plan.json coordinates under the mouse, handy for choosing `place` spots.

## Rules for every video (the house style)

Full rules: **bounce/STORY_PIPELINE.md**. Read it before staging a video. The main ones:

- **Creative direction:** hook viewers within the first 1–2 seconds, make the strange town rule immediately
  understandable, escalate the tension, and deliver a satisfying twist and payoff.
- **Hook:** the rule is visible and something big moves in the first second.
- **Places:** every line plays in the place it names; backgrounds have extras (`life`); no shot over 3 s. If the script names a place that is not in `bounce/render/setlib/` yet, build a new reusable 3D set there (`<name>.py` + `<name>.json`) instead of falling back to a flat `baseplate`.
- **Set dressing: Roblox models first, then build your own:** when making a new set (or any prop it needs), first reuse what's in `assets/models/` (names in each `model.json`). For anything missing, search Roblox's free model library with `python tools/find_models.py "<keyword>" ...`, look at `out/models/search_sheet.jpg`, and keep only models that fit the look and scale: the search itself keeps nothing in `assets/models`, so convert each
pick on purpose with `python -m rbx.model <id>` (only the ones you actually use). Preview picks with `python bounce/tools/model_preview.py out.png <id> ...`. Only build the item procedurally when nothing usable turns up (no results, mostly boxed unions, wrong style or scale) or the network is unavailable, and say so in the stage 3B summary.
- **The picture shows what the line says:** every object, place and action a line names is on screen. `check`
  enforces it.
- **No overlaps, no back-of-head shots, nothing blocked or tiny.** `check` reports all of it.
- **Story first (assets follow the script):** Never limit story ideas, characters, or locations to existing assets. Write the best script in Stage 1, then create any new characters (`new_character.py`) and new 3D sets (`bounce/render/setlib/`) in Stage 3 to match it.
- **4-Stage Workflow (when starting from an idea/preprod):** (1) `Project/<name>/preprod/` docs (`roblox-animation-skill`) → **stop & approve**, (2) `new` + `voice` (`audio/vo.wav` & `timings.json`) → **stop & approve**, (3A) characters (reuse existing, build only missing) + `tools/avatar_previews.py --only ... --sheet bounce/clips/<name>/cast_sheet.jpg` → **stop & approve cast sheet**, (3B) 3D sets (`setlib/`), props, textures & sky → **stop & approve**, (4A) `plan.json` → `check` → `preview` (`sheet_*.jpg` storyboard) → **stop & show storyboard sheets for approval**, (4B) `final` → `bounce/clips/<name>/out.mp4`. See `.claude/skills/roblox-animation-skill/references/town-story-bridge.md`.
- If the user gives their own script, use it word for word unless they ask for changes.
- You cannot hear the audio. Say so, and ask the user to listen to the voice and music.

## Map

| path | what |
|---|---|
| `START_HERE.md` | where to start: a path for making videos and one for changing the engine (keep its file table in step with this map) |
| `.claude/agents/*.md` | the subagent team (see "The team"); `.claude/skills/` the skills |
| `make_video.py` | the one command |
| `Install.cmd` | Windows setup: asks first, finds or installs Python, runs `setup_check.py --fix --interactive` (offers a browser download if Blender is missing), then opens `TUTORIAL.md` |
| `setup_check.py` | checks and installs everything (`--kokoro` the offline voice, `--dub` dubbing) |
| `tools/dashboard.py`, `tools/dashsrv/`, `tools/dashboard_page.html`, `tools/dashboard.css` | the local review web page (`make_video.py dashboard`): `dashboard.py` is only the entry point (`serve()` and the command line); the server is the package `tools/dashsrv/` (#104), one module per area, each with the functions behind its pages and its route table (`GET` / `POST` lists of `(path, function)`, the path exact or a `"^...$"` pattern with `<video>` / `<name>` / `<n>` in it; `<video>` answers 404 "no such video" unless it is one): `common` (ROOT, the folders, a video's files, the ledger, `refresh_catalogues`, `_kill_tree`, the one way jobs are stopped), `videos` (the Videos list, the video page, video admin, review notes, upload), `studio` (Studio rooms, Home, History, Channel, Moves, Year), `ideas`, `assets` (Assets pictures, New character, 3D sets), `health` (Health, Notes, version), `prefs` (Settings, Video settings, script and caption saves, the script lab), `stage` (the stage editor), `tools_runs` (Compare two looks' box, pacing, Fewer cuts, Script check / Verify, the check job), `render` (the render job and Stop) and `server` (`Handler`, the route list, `LAN_MODE`, set by `serve()`). State shared between areas (the render job, `_checks`, the caches and locks) lives in one module and is read through it (`render._render`), never copied with `from ... import`; the package imports from `common.ROOT`, never the current folder. A new route: a function and a row in its area's table, and a call in `tools/dash_smoke.py`. `tools/dashboard_page.html` is the page it serves (markup and its two small scripts) and `tools/dashboard.css` its styles (#104: linked after `themes.css` and before `studio.css` / `stage.css`, an order that decides which rule wins), both read on every load |
| `tools/dash/*.js` | the page's code as native ES modules, served at `/dash/` and read on every load (no build step): `main.js` the router and start-up, `core.js` the shared helpers and the state object `S` (anything more than one module reassigns, since imports are read-only), then one module per page (`home`, `list`, `video`, `ideas`, `assets`, ...) |
| `tools/themes.css` | the dashboard's themes: one block of colours, shapes and fonts each (`settings.py` THEMES lists the names; Settings > Appearance picks one; `auto` has no block: a script after `<body>` in `dashboard_page.html` switches between `settings.py` AUTO's two; earned ones also need a `progress.py` THEME_UNLOCKS row; check new colours with `tools/theme_contrast.py`) |
| `tools/dash/studio.js`, `tools/studio.css` | the Studio office on that page (click a room to zoom in, Esc to zoom out; real data on the walls: Archive books = uploads, Study binders = sections of `staging-issues.md`, Review whiteboard = open notes, Growth TV = how long viewers stayed, from `/api/notes` and `/api/channel`; the Study lights for a day after the traps log changes and goes red with the Health alarm; Growth goes red and its lead holds the "!" while channel numbers are due, from `/api/progress-summary` `readings`; the Golden Lantern pieces come from its `rewards`, new ones sparkle once and are marked celebrated with `POST /api/progress-seen`; the upstairs corridor's brass plates are the wall of fame, one per fork in `CREDITS.md` (`GET /api/credits`, `credits()` in `tools/dashsrv/studio.py`: the "Where this project comes from" link and every row of the forks table, so keep that table's `| [name](url) | what came over |` shape); the Control room's wall calendar is the last 12 weeks of the streak, `streak.weeks` from `progress.week_marks()`; floors (#71): `FLOORS`, top to bottom `OF` (upstairs: You, Control, Review, Study, Archive, Growth, the Planning office on the middle plot (see below) and the Screening room on the third plot: #92, `screeningRoom()` with `GET /api/screening` = `screening()` in the dashboard, every video's `compare/*.json` newest first, the comparison rendering now and, with none, the latest preview's poster; its two screens draw A's and B's half of the newest comparison's mp4, muted and looping (`screenVideo()`, the still with reduced motion), hit-tested from `screenRects` like the garden's plants, a click opens `#<name>?go=looks:<id>` on the video page; the projector's beam and the room's amber lamp while a `compare` job runs; and on the middle plot the Planning office, #91, `calRoom()` with `GET /api/planning` = `planning()` in the dashboard: this month and the next two (`PLAN_MONTHS`), uploads "scheduled for <date>" in the ledger from today on, ideas saved for a date by `ideas.when()` (`due` = a red pin, from its lead time) and the break weeks in `progress.json`; the week's challenge comes from the progress summary, and breaks and the challenge only show with the game layer on (`planItems()`); three month sheets on a corkboard, Sunday first, a flip calendar on the table counting the days to the next pin, hit-tested from `planRects` (kind `plan`), a click opens the video's action card, the idea on the Ideas page, or Home for a break or the challenge), `GF` (the ground floor, production, where the Studio opens) and `BF` (the basement: the Machine room and the Storage vault), each its own W x H office with its own `cors`, bottom row `last`, lift corridor `lc`, `lift` spot and empty `plots` ("Room to build"); a room's `fl` (default `GF`), a person's `p.fl`; drawn one at a time (`VIEW`, `onView`, saved in localStorage `studioFloor` as the floor's letter `k`, so adding a floor never shifts it), one `makeLook()` per floor in `LOOKS` (`under: true` for the basement: no windows, cooler or vacuum; `roof: true` only upstairs, for the December snow); `LOOK` is the ground floor's, and a room's celebration goes through `LOOKS[room.fl]`; `route()` goes between floors through `toLift()` / `fromLift()` (a `{ride}` point, then a `{jump}` point that `ride()` cuts to at once and sets `p.fl`), `exitPts()` / `entryPts()` too; the night exit is the ground floor's first corridor; the floor buttons `#stuFloors` (`floorUi()`, lamps and red count per floor), Page Up / Page Down and a click on the lift (`liftArt()`, `liftBox()`; its top half goes up, its bottom half down) switch floors with `setView()`, and `zoomTo()` a room on another floor goes there first; hit tests, the keyboard list and the lamps only see the floor in view; the Idea garden (`garden`, the ground floor's last room) draws `DATA.garden` (`gardenRoom()`, `plantArt()`, hover and click through `gardenRects`, kind `plant`); the Machine room, in the basement, is this PC from `GET /api/machine` (`machine()` in `tools/dashsrv/studio.py`: free disk space, red under 15 GB and amber under 40 GB; the clips / Project / `bounce/out` sizes, added up in the background every 10 minutes; `setup_check.py`'s last lines, run again in the background once they're a day old), with a machine per setup line that's broken while it's missing; next to it the Storage vault (#90, `vaultRoom()`): `/api/machine` `vault`, one box per video (`size`, `leftovers`, `finished`, `rendering`) from the same background walk (`_vault_sizes()`, which also refills History's `_hist_cache`; `finished` and `rendering` = `cleanup.is_rendering` are read live), boxes sized by disk use with the biggest on the bottom shelves, glowing from `VAULT_GLOW` (1 GB) of leftovers, taped shut while rendering; hover and click through `vaultRects` (kind `vbox`), a click on a box that can be cleaned asks first, as History does, then `POST /api/cleanup/<name>` (`vault_cleaned()` takes it off the box at once); the night shift, `nightShift()`: from 9 pm on the office's clock, `LOOK.phase().hour`, each person leaves at their own time, out through their door and off the left end of the middle corridor (`EXIT`), and is back between 7 and 8:30 am; you, anyone with `p.real` and busy agents stay, and someone given real work at night comes back in; `p.home` people aren't drawn, their desks are dark and say who sits there and when they're back, and no meetings start until 8:30 am) |
| `tools/dash/studio_look.js` | how the office looks: floors, walls, doors that open, day and night and the holidays from the computer's clock (December decorations, New Year's Eve hats and countdown, midnight fireworks), lighting, the power cut (exit signs, flicker back on), the Study's Health alarm (`/api/health` picture check finds new problems), small moving things, the Machine room's server racks (faster lights while it renders), the little celebrations
(`celebrate(room, 'confetti'|'bell', T)`: confetti in the Archive when a video is marked uploaded, the Render floor's
bell when a render finishes; started from `reactToChanges` in studio.js, which also makes the team hop and plays the
notes with Sound on; no confetti or hopping with reduced motion), the dashboard theme (`LOOK_SHIFT`: each
`data-look` shifts the floors, corridors and walls; lamps, lanterns and people never change; `window.STUDIO_LOOK`
previews one), and the Golden Lantern pieces: trophies by metal, lanterns by the doors, the Growth plaque, a sparkle for new ones and their hover boxes (`setRewards`, `sparkleFor`, `rewardHits`; preview with `window.STUDIO_HOUR` / `STUDIO_DATE` / `STUDIO_REWARDS` in the browser console) |
| `tools/dash/year.js` | Year in the Studio (`#@year/<year>`): the recap hosted by one character (`HOST` in `tools/dashsrv/studio.py`, `red` until the studio has a mascot; don't build anything that only works with one host), from `/api/progress-summary?year=` (`progress.year()` + pictures from `year_payload()` in `tools/dashsrv/studio.py`). Home links to it from mid-December to mid-January |
| `tools/dash/stage.js`, `tools/stage.css`, `tools/stage_geo.py` | the top-down stage editor on a beat: drag `place`, a move's `to` and a shot's `az` into `plan.json`, over a floor plan of the set's dressing; each save keeps `plan.prev.json` and rotates `plan.json.bak1..3`, and **Undo last save** puts them back (refused once `plan.json` changed since that save, tracked in `plan.json.undo`) |
| `tools/set3d.js`, `bounce/tools/set_glb.py`, `tools/vendor/three/` | the 3D set viewer (Assets > Sets > **3D**): `set_glb.py` exports a set to `bounce/out/previews/sets/<set>.glb` + `<set>_3d.json` on demand (a look the set lists: `<set>__<slug>.glb`, `/api/set3d/<set>@<slug>`, picked in the viewer's look menu or by the card's look button), `set3d.js` spins around it with three.js (r188, MIT, bundled: no internet needed). Shapes, sizes, colours and floor patterns, lit like the look; no haze/bloom/grade. Shows the plan.json (x, y, z) under the mouse |
| `tools/review.py`, `tools/beat_info.py` | dashboard notes/approvals (`review.json`) and the per-beat timing list |
| `tools/ideas.py`, `my-notes/ideas.json`, `my-notes/pitch-requests.json`, `my-notes/sparks.json` | pitch requests (#42 step 3: `request_pitch()`, `set_request()`, `add(request=)`, `remind_requests()` for the SessionStart hook; `GET /api/ideas` `requests`, POST actions `pitch`, `pitch_cancel`, `pitch_seen`; `check_requests()` in CI); sparks (#102 step 1: `add_spark()` (one line, `SPARK_MAX` 200), `drop_spark(back=)`, `delete_spark()` (dropped only; refused while an idea's `spark` is it; clears the ideas' `sparks` and the requests' `spark`), `link_spark(on=)` (the spark's `links`, the idea's `sparks`), `add(spark=)` (the idea's `spark`, the spark's `grown`), `request_pitch(spark=)` (its text as the theme, the request's `spark`); their own file so ideas.json stays a plain list; `GET /api/ideas` `sparks`, POST actions `spark`, `spark_drop`, `spark_back`, `spark_delete`, `spark_link`, `spark_unlink`, and `spark` on `add` / `pitch`; `check_sparks()` in CI); links between ideas (#102 step 2: `LINK_KINDS`, `link()` / `unlink()` (the idea's optional `links` and `no_links`, `by` agent or user), `idea_links()` (both ends), `link_suggestions()` (never saved); `GET /api/ideas` each idea's `linked` and `suggest`, `link_kinds`; POST actions `link`, `unlink`, always the user's; `check_links()` in CI); the ideas backlog (dashboard Ideas page); `garden()` is the Studio's idea garden (#58): a plant per idea that isn't dropped (new = seed, maybe = pot, next = sprout, used = bloom, which stays), its bed spot from its id with older ideas placed first so a new one never moves them, the newest 24 planted and the rest in `more`, and the dropped ones counted for the compost heap (capped at 40); sent as `garden` in `GET /api/ideas`; `python tools/ideas.py --check` tests it on a sample and runs in CI. A new idea fully scored on its pitch card with every gate passed is a bud (sized by its score). The pitch card (#42): `card()` works out the `new` and `short` gates (`rule_words()`, the first sentence after "In this town,", 12 at most) unless judged, and the total (never stored); `set_score()` / `set_gate()` / `set_needs()` / `confirm()` store `score` / `gates` / `needs` (what to build: information, never a gate; an old third gate `engine` reads as it) on the idea with `by` "agent" (a guess) or "user" (always wins); `ideas card / score / gate / needs / confirm` on the command line, `POST /api/ideas` `{action: "score"|"gate"|"needs"|"confirm"}` from the Ideas page (always the user's); `check_card()` tests it on a temp ideas.json in CI. The questions are `IDEA_GATES` / `IDEA_QUESTIONS` in `tools/scorecard.py`. The pitch lines (`PITCH_FIELDS`: first, frame, danger, why) are fields on the idea (`add(**fields)`, `update()`; empty removes one; `ideas edit`), sent as `fields` in `GET /api/ideas`. The repeat check (`repeat()`, used by `similar()` and the `new` gate) compares `concepts()` (key words with `GENERIC` everyday words out, `_stem` and `SYN` synonyms folded) of the whole rule and of its `rule_parts()` (trigger, consequence): "same idea" when most key words match, "same rule" when the trigger and consequence both match or the trigger alone on two or more; 15 pairs on the 104 ideas where shared words flagged 50; `check_pitch()` tests both in CI. Saved for a date (#80): `for` on an idea (`parse_for()`: `SEASONS` + `SEASON_ALIASES`, an optional year, or an ISO date), `lead` (days, default `LEAD_DAYS` 21); `when()` -> label, date, days, state (due / later / past; a season without a year is its next date), `due()` for Home (`home()` `dated`, `due_line()`), `when` on each idea in `GET /api/ideas` and on garden plants; `ideas dates`; `check_dates()` in CI |
| `tools/dash/vsettings.js`, `tools/dash/scriptedit.js` | the video page's Video settings box (a video's own plan.json look and sound fields, highlights and outfits) and the script editor (`saveScript` / `staleText` shared with the script lab) |
| `tools/dash/scriptlab.js` | the Script lab page (`#@scriptlab`, `#@scriptlab/<video>`): `POST /api/scriptlab` (`script_lab()` in `tools/dashsrv/prefs.py`: `scriptcheck.check()` in memory, writes nothing; the voice's real word times only while the text is still a script.txt older than the voice) on each pause in typing; the word budget, the hook's first 3 s, the sentence timeline with `scriptcheck.danger_by()` and the reveal window, the check and the scorecard (a video's planning doc through `/api/score`, else the draft's own). Drafts in localStorage `scriptLab` / `scriptLab:<video>`; Save goes through `save_script` |
| `tools/captime.py`, `tools/dash/captions.js` | the video page's Fix caption timing (#28, Script & voice): the voice's waveform (decoded in the browser) with each caption word on it; drag a word or an edge, arrow keys nudge it, Space plays it; zoom from 12 s down to 0.25 s across the strip (the buttons, + / -, Ctrl+wheel or a pinch where you point; Shift+wheel scrolls), and close up the waveform is drawn from the samples instead of the 10 ms peaks (#72). `GET /api/captions/<name>`, `POST /api/captions/<name>` `{changes:[{i,start,end}], mtime}`, `POST .../undo` (`caption_times()` / `save_caption_times()` in `tools/dashsrv/prefs.py`). `captime.save()` keeps words in order (no overlaps, inside the voice, 30 ms or longer), refuses if `timings.json` changed, takes moved words off `"guessed"`, copies the aligner's file to `timings_before_captions.json` on the first fix (Undo puts it back while the words match) and logs a `captions` work-log event (`captions_fixed`, the Golden Lantern's fixes credit). Moving a beat's first word moves the beat, so `post` may need a preview first; `wN` cues move with their word |
| `tools/one_shot.py` | the video page's Tools box: quick stills, calmer camera, tape voice and upbeat music, each with a backup and an undo (`python tools/one_shot.py run <tool> <name>`, `undo <tool> <name>`, `status <name>`) |
| `tools/video_admin.py`, `tools/dash/manage.js` | start, duplicate, rename and delete a video (and the bin, `bounce/clips/.bin/`, on History): every file that names a video is listed in the module's docstring; a new place that stores a video's name belongs in `rename()` too |
| `tools/channel.py`, `my-notes/channel-stats.json` | YouTube Studio and TikTok Studio numbers per upload and each video's hook type (dashboard Channel page). every reading has a platform (none = `youtube`); TikTok gives average watch time and "watched full video" instead of "stayed to watch", and the % viewed is worked out from the video's length when it's saved. `settings.json` `"platforms"` says where you post, the main one first: records, hook averages and the challenges use the main one, and numbers are never mixed across platforms. Where each video went: its own `platforms` (ticked on the Upload or Channel page, or fixed by its first reading when you post to both), else the platforms of its readings, else the setting (`platforms_of()`). Posting to both gives the Channel page a tab per platform, and readings are due on each |
| `tools/moves.py` | the Moves reference: every plan.json verb, pose, loop, face, shot option, beat / plan / creature key and look, with real examples (dashboard Moves page). Added a verb or a plan.json key? Describe it there: `python tools/moves.py --check` (and Health) fails on anything the engine reads that it doesn't describe |
| `tools/progress.py` | Golden Lantern: `make_video.py progress` (and `/api/progress-summary`). Weekly streak (breaks and one forgiven week a month keep it), milestones, clean work, variety, records (day-7 readings only), `--year` recap, and which unlock becomes which Studio piece (`TROPHIES`, `LANTERNS`, `rewards()`), and the Home page's "This week" card (`this_week()`: the streak and one goal: numbers due, a video out by Sunday, or an untried kit or set), the first steps for beginners (`START`, `first_steps()`, set up, first voice, preview, clean check, final, upload, plus your own character, your own set and a note answered; `compute()["start"]` feeds Home's "Getting started" card in place of This week until the first upload, and `rewards.certificates` the certificate wall under your office's trophy shelf; `seed_start()` quietly marks what an existing install has already done), plus the "Enter numbers" card under it (`readings.due`, one row per video and platform: each opens `#@channel/<video>/<platform>` with that video's form open, and rows 3+ days old say "overdue"; the Channel page marks "day N due" and "not settled yet" from `readings.unsettled_by`), on the This week card: a "N new rewards in the Studio" link while any unlock isn't celebrated yet (also on the Getting started card; the Studio still does the celebrating and marks them seen), and "Taking a break?" for this week or next with "Take it back" (`POST /api/progress-break` `{week, on}`, only this week or next; `progress --break` / `--unbreak` on the command line), and keeping the numbers current (`upkeep()`: a reading is overdue 3 days after it's due; weeks with numbers due and none overdue are "kept up", shown under the streak on This week and unlocked at 4 / 12 / 26, never costing the streak; `readings.overdue`, `readings.current`). clean scripts (`scriptcheck` passed before the voice and the scorecard 15+, `clean["clean_scripts"]`) unlock at 1 / 5 / 10 / 25 as `clean_script_*`, join the clean-work trophy and light the Script room; records (`records_of()`, `record_list()`: best retention, quickest idea to upload, cleanest first check, best script score; 2+ videos to compare, ties to whoever got there first) are `record_<kind>_<video>` unlocks, so a new one is celebrated once, and are listed in the Studio's Growth panel. Hook mastery (`hook_mastery()`, #30: bronze at 3 videos out with a hook type, silver at 3 settled day-7 readings with 100+ views averaging at or above the channel, gold at 6 that are 5+ points above; `hook_<type>_<metal>` unlocks, `compute()["hooks"]` for the Channel page's medals beside its hook bars, `rewards.medals` under the Growth plaque) and check problems fixed (`worklog.summary()["problems_fixed"]`: first check's problems minus the last's, summed in `clean["problems_fixed"]`, plus guessed caption words moved into place, `clean["captions_fixed"]`; demo left out; `fixes_5/25/100`, `fixes_5` lights the Study). `ladder()` lists every unlock, earned or not, with have / need, what's left and its piece (`_pieces()`); `compute()["next"]` has `closest` (three, on Home's This week card and in `progress`) and `all` (the Studio office panel's "Everything to earn"). The channel-numbers reminder: `reminder()` (one line, `progress --remind`) and `remind_assistant()` (the session-start hook's text, once a day, `progress.json` `"reminded"`; never raises). Reads the ledger, channel stats, ideas, plans, work logs, review notes, `scripts/*.md` scorecards and `assets/bundled.json`; its only state is `my-notes/progress.json` (unlocks seen, breaks, `start_seeded`, each week's `challenges`) |
| `tools/challenges.py` | Golden Lantern's weekly challenges: the pool and how each is checked from a video's own files. **Gap** (a kit, set, creature or music mode no video uses yet; new ones join by themselves), **evidence** (five tests from the Shorts retention research notes, kept locally in `my-notes/research/`: rule word in gold, a loved one by sentence 3, first person, calm beats, a hard ending) and **channel** (a hook type that keeps viewers better, hidden until 3 settled 100+ view readings per type). `progress.py` picks one a week (easy on even weeks, stretch on odd, always easy after 2+ weeks with nothing out; no repeat within 6 weeks), stores it in `progress.json` (`settle_challenges()`), counts it done when a video that ships that week meets it, and allows one swap (`reroll()`, `make_video.py progress --reroll`, `POST /api/challenge-reroll`, Home's "Swap it"). Done ones unlock at 1/5/10/25 and fill the shelf's 7th trophy; the Ideas room pins the week's card on its whiteboard |
| `tools/bundled.py` | writes `assets/bundled.json`, the characters and sets the engine ships with, so the first steps can tell a user's own apart (`--check` lists what's here but not in it). **Run it before a release**, after adding characters or sets to the engine itself |
| `tools/worklog.py` | each video's work log (`bounce/clips/<name>/worklog.jsonl`): scriptcheck, check (yours and before renders), which beats each render drew or kept, verify. `summary()` = the clean-work numbers for `progress.py` (check passed first try, beats redone, script ok before the voice, `problems_fixed`, `captions_fixed` from `captime.py`'s `captions` events). `record()` writes nothing when `enabled()` says no: `TSE_NO_LOG` set (not `0`; `make_video.py --no-log` sets it via `no_log_switch()`, so the renders and scriptcheck it starts inherit it) or a clip folder starting `zz_` (#83); the dashboard's buttons log unless the server has `TSE_NO_LOG`; `python tools/worklog.py --check` tests it in a temp folder in CI |
| `tools/kits.py` | the kits (Fight, Hair, Fire, Fish, Winter...) and which videos tried each (Assets > Kits), plus what each plan.json uses and which music it gets. A new kit: add it to `KITS` |
| `tools/checkall.py`, `my-notes/picture_baseline.json` | `checkall`: the picture check over every video, diffed against the baseline |
| `tools/upload.py`, `tools/cleanup.py` | upload prep (`upload.json`, `thumbnail.jpg`, ledger status) and disk clean-up. `load()` fills fields with no saved text with search-friendly suggestions (`seo_title()`: the hook line + "(Roblox Story)"; the description: hook, footer, then `seo_hashtags()`; `seo_tags()`: plain keywords from the hook) and `settings.json` `"upload"` (title pattern, description footer, hashtags, default tags, a TikTok caption = hook + hashtags), and flags `tag_hashtags` when the saved Tags box holds hashtags; `tools/srt.py` writes `captions.srt` (the spoken words with timing, for YouTube Studio > Subtitles) from `timings.json` / `captions.json`, after `final`, on `make_video.py srt <name>`, and fresh for the Upload panel's download link; `save()` refuses text over YouTube's limits (title 100, description 5000, tags 500) and TikTok's caption limit (2,200). `set_status()` writes the ledger status as `uploaded` or `scheduled for <date>`, then `; note` (the video page's Ledger box; notes can't say "test", "scheduled for", or "uploaded" on a scheduled video, because `progress.py` and the dashboard read those words) |
| Notes page Edit, Help box | the Notes page edits a whole notes file as text (`POST /api/notes/save`; the old file is copied to `my-notes/.backups/`, gitignored, the last 5 kept; refused if the file changed since the page loaded). The rail's Help button (`tools/dash/help.js`) lists guides and an About section, with version from `GET /api/version`. Updates are under Settings > Updates; checking GitHub and applying an update require separate user actions. The optional personal backup uses `settings.json` `update_backup` (on by default); ZIP replacement backups for rollback cannot be disabled. The version hint uses only the last fetch |
| `tools/asset_previews.py`, `bounce/tools/set_preview.py`, `bounce/tools/object_preview.py` | pictures of characters/models/sets/props/creatures/poses for the dashboard (sets in every look their setlib json lists) |
| `bounce/core/setlooks.py` | a set's looks without Blender: the `"looks"` a setlib json lists, a beat's look in one form, its file-name slug (`dusk-v2`) and its dressing keys (what `set_geo` measures on its own so `check` sees v2 / overgrown pieces) |
| `bounce/tools/prop_orbit.py` | look at a code-built prop or creature from all around: `python bounce/tools/prop_orbit.py prop:saucepan creature:giant:old_year ...` writes one labelled 8-view sheet each (front, sides, back, high, top; framed on the measured geometry, size in studs) to `bounce/out/orbit/` |
| `settings.json` / `keys.env` | the user's choices (voice etc.) / their private keys (never print these) |
| `my-notes/templates/` | blank starters for the user's own notes (ledger, channel stats, what-works, roadmap, reviewer log/rules, user-taste), copied into `my-notes/` when missing by `settings.seed_notes()` (run by `setup_check.py`, `make_video.py` and the dashboard). The copies, `scripts/*` and `assets/music/*` are gitignored: never commit them; change the template instead. `staging-issues.md` and `research/` are shared and committed |
| `audio_tools/make_voice.py` | voices: edge (free, default), kokoro (free, offline), elevenlabs (key); for dubs `--lang`, `guess_provider()`, `voice_lang()`, `suggest_voice()`, `DUB_VOICES`, `KOKORO_LANG` |
| `bounce/tools/dub.py` | a dub: tidies its voice, lines the words up with faster-whisper ("small", `local_files_only` once `setup_check.py --dub` has fetched it) and stretches the source staging per beat (run by `make_video.py dub`) |
| `new_character.py`, `CHARACTERS.md` | making characters (also from the dashboard: Assets > Characters > New character, `make_character()` in `tools/dashsrv/assets.py`, `openNewChar()` in `tools/dash/assets.js`) |
| `bounce/STORY_PIPELINE.md` | all staging rules, sets, verbs, props, checks |
| `bounce/tools/plan_story.py` | plan.json format (docstring) -> animated segments |
| `bounce/scenes/*test.py` | test scenes: one contact sheet checking a set, prop, creature, body, FX or kit (what to look for is in each docstring; STORY_PIPELINE names the one for each kit). Run one: `python bounce/run.py bounce/scenes/<x>test.py --fps 24 --sheet-only` (some take `SET=` / `ONLY=` / `FX=`) |
| `bounce/render/`, `bounce/render/setlib/` | sets (built-in and saved) |
| `tools/verify.py` | the out.mp4 file check (size, fps, sound, length, loudness, edited since the render; `changed_after()` is shared with pacing). The dashboard's **Verify the file** button under the player and **Check the script** on the Script & voice tab (`POST /api/verify|scriptcheck/<name>`, `run_tool()`: runs `make_video.py`, adds `--preview` for a preview-size out.mp4, keeps `<video>/verify_log.txt` / `scriptcheck_log.txt`, flags them stale when out.mp4 / the script is newer; they never approve) |
| `bounce/tools/plan_punchup.py` | the punch-up pass (`make_video.py punchup`): splits hand-written shots over `--max` s on word starts, angles from `VARIETY` scored with `shot_check` on the rebuilt beat (never more problems or warnings) and `weak()` (a sign panel over the face, a readable sign lost, the subject over `FACE_MAX` deg away; no wide shot of one person), `--faces` (`STRONGER`, `GESTURE`); marks what it adds `"punchup": true` and strips it on the next run; writes only with `--apply` (old plan -> plan.prev.json) |
| `bounce/tools/compare_looks.py` | Compare two looks (`make_video.py compare`, #81; the video page's Compare two looks box, `kind: "compare"` through `start_render`, `compare_info()` / `delete_compare()` in the dashboard): two throwaway copies `zz_cmp_<name>_a/_b` (no work log; hidden from the video list; deleted after, and by the dashboard when stopped) with each side's plan.json top-level changes (`parse_side`; never `beats`), the chosen beats' drawn frames copied in so an unchanged side is a render-cache hit, `story_render.py --segs --render-only`, each side graded with its own `grade` (no fades, captions or screen signs), joined side by side with labels and the voice cut to the beats -> `<video>/compare/<a>_vs_<b>_beats<i>-<j>.mp4` + `.json` (beats, sides, `camera_numbers()`: shots, a shot every, push %/s, shots with a roll, vertical FOV) + `.png`; `MAX_BEATS` 12; `--check` in CI |
| `bounce/tools/plan_nudge.py` | the nudge pass (`make_video.py nudge`): `shot_check.lined_up()` finds people standing in line between a shot's camera and a subject's face (in the shot, or from a hand-written shot's planned angle that `plan_story` turned away from: `cam.info["turned"]`; `check` lists both as `~ marks:`), and it moves the one in front (or behind) a step sideways off their `place` mark, at most `MAX_NUDGE` studs, inside the set's stage, each scored like fewercuts (`no_worse`); `--check` in CI; writes only with `--apply` (old plan -> plan.prev.json) |
| `bounce/tools/plan_angles.py` | the angles pass (`make_video.py angles`, #105): for each hand-written shot `check` flags (BACK, BLOCK, INSIDE, EDGE, CUT, TINY, COVER, a sign cut off in it) tries `"az"` turns of 20-80 deg each side (a TINY one also one size closer) through `shot_check.angle_search`, the search the automatic shots use; each try is the rebuilt beat scored like nudge / fewercuts (fewer problems, no new problem or warning kind); track / over / cam shots left alone; dry run until `--apply` (plan.prev.json) |
| `bounce/tools/plan_fewercuts.py` | Fewer cuts (`make_video.py fewercuts`, #79; the dashboard's Fewer cuts box): merges a shot into the one before it in the same beat (`can_merge`: same subject, sizes one step apart, no kick / crash / special shot, a punch moves over; `--two-shots`: `two_shot()` for 2-3 people within `TWO_SPREAD` studs), shortest first, until `--target` s a shot; never in the first `HOOK` s; each scored with `shot_check` by message kind (`_kinds`, `no_worse`); `--check` tests the rules in CI; writes only with `--apply` (old plan -> plan.prev.json) |
| `tools/pacing.py`, `tools/pacing_sheet.py` | the pacing report (`make_video.py pacing`, the dashboard's Pictures tab, `POST /api/pacing/<name>`): cuts rebuilt from plan.json like `check` (they match the rendered cuts), where they land on the words, cut rate, the hook (`_hook_action` over 1-3 s), sfx vs cuts, voice gaps, captions from `post.spoken_captions` (the same function story_render burns in); flags vs the house style; warns when the plan changed after the render -> `pacing.json` + `pacing.jpg` |
| `bounce/core/fx.py`, `bounce/render/fxlib.py` | weather (snow, rain): plan.json `"fx"`, see STORY_PIPELINE "Weather" |
| `examples/demo/` | the smallest complete example (script.txt + plan.json) |
| `assets/` | characters, set models, sounds, textures, fonts |
