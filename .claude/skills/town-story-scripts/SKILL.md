---
name: town-story-scripts
description: Write scripts and pitch ideas for vertical "In this town..." / "In this world..." Roblox-style story Shorts that hold viewers to the end. Covers ideas, the hook, the beat map, word budgets, writing rules, a scorecard, titles, and making sure every line can actually be animated. Use when the user asks for a script, video ideas, a hook, a title, "what should my next video be", or gives a premise to turn into a script.
---

# Town story scripts

You write the script. The `make-town-video` skill turns it into a video. Explain things at the user's level
(`python settings.py level`): simply for beginners; at intermediate in the same plain words, but offer the length
(around 40-55 s unless they want something different) and say in one line why the hook works; for advanced users you can name the beat map,
word budget and per-question scorecard directly. Show them the script as plain text and ask before building: the
script is a stop at every level.

## 1. Before writing

1. If there's no premise, pitch ideas (section 6) and let the user pick. Ask at most one question.
2. Length: **aim for around 40-55 s**, choosing the length that fits the story. On this channel, one 190-word,
   46 s video held 71% while ~260-word, 60 s scripts since then lost viewers in a slow, steady slide (one fell to
   40.5%). Use a different length if the user asks or the story needs it; don't pad a script to reach a length.
3. Cast: use the bundled characters (`python make_video.py cast`, picture `assets/cast_lineup.jpg`). Use short,
   original names (Leo, Mia, Jax...).
4. If `my-notes/what-works.md` exists, read it first: the user's own results beat anything in this file.

## 2. The numbers

| thing | target |
|---|---|
| narration pace | about 4.3 words per second, no pauses over 0.8 s |
| first sentence | 12 words or fewer, contains the rule AND its consequence |
| shots | a new picture about every 1.4 s (most 0.8-2 s; `check` warns past 70 cuts a minute) |
| narrator | first person ("I") works best; third person is fine too |
| ending | stop on the last word |

| video | words | shots |
|---|---|---|
| 30 s | 130 | 21 |
| **40-55 s (default range)** | **about 170-235** | **about 29-39** |
| 45 s (example) | 190 | 32 |
| 60 s | 260 | 43 |
| 90 s | 390 | 64 |
| 120 s | 520 | 86 |

Count the words; don't estimate. Stay within 5%. The budget is a ceiling, not a target: fewer words is fine.

**Every rule has to pay off.** Each rule, fact or bit of trivia said before the danger must be used later (by the
climax or the last line). If nothing uses it, cut it. Example: one video spent ~115 words (~27 s) on rules before
Dad was bitten, and its "the doctor can cure you" rule never came back.

**A common pattern in hit videos (an example, not a required plot):**
1. **The rule + a cartoon-deadly or permanent consequence in sentence 1-2.** "In this town, kids who lie turn to
   stone." A visible consequence or an irresistible question can stop the swipe; stakes need not be deadly.
2. **Two to four quick world examples**, each a joke with its own picture, done by ~15 s.
3. **A second rule, the loophole**, said like trivia by ~30 s. It decides the ending.
4. **"I" am on the losing end of the rule**, in exactly the way that wins at the end.
5. **Someone I love** (mom, dad, best friend) **is taken or in danger by 15-40 s.**
6. **A villain with a face**: troll, giant, monster teacher, the mayor.
7. **Escalation**: helpers fail one after another; a counter or clock ticks.
8. **A reveal** at ~60-70% ("That's when I realized..."), leaving room for the loophole to fire and the callback.
9. **An action climax** won with the loophole (action, not talking).
10. **Last line: a concrete callback or gag** that echoes the start. Never a moral.

## 3. The rule (the premise)

Every script starts with **"In this town,"** or **"In this world,"** plus one rule and its consequence.

**The rule's effect must be visible and animatable.** Check it against what the engine can show
(`bounce/STORY_PIPELINE.md`; the main kinds):
- falls, launches, drops from the sky, sinking into the floor, popping out of the floor, flying
- a body growing wider (belly), poofing into a creature and back (turkey, pigeon, bugs, beetles, fireflies), bug
  spots/antennae/wings on a person
- crowds that follow a leader, appear, copy an action or leave one by one
- giant creatures (the Gatekeeper), counters and signs, sparkles and flashes when the rule fires
- 20+ faces (shock, joy, cry, scream, love, dizzy...), poses, pointing, waving, hugs, high fives
- props held or placed (phone, controller, pizza, bike, cookie jar, lamp...), sitting, eating, riding, sleeping
- places: school front/hallway/cafeteria, house driveway, bedroom, dining room, park, playground, doctor's office,
  North Pole, a maze (gate plaza, long hall, dead end, exit, aerial, map room; walls that slide shut across the hall,
  a crowd running through it, a hand on the wall, the Gatekeeper, an overgrown/ancient look), and a plain Roblox
  baseplate

If the idea needs something not on this list, say so with the script: it can either be built first (Claude can add
sets, props and verbs to the engine) or the line can be changed.

A good rule is concrete, visible and intriguing. These are story possibilities:
- **Concrete:** a known thing becomes real (a game, an object, a job, a saying). Picturable in one second.
- **Consequences** that matter: cartoon peril, a lost opportunity, embarrassment, separation or another personal cost.
- **Visible** on a body, creature or sign.
- **Status at stake:** it may sort people into winners and losers.
- **Unfair to the hero:** the protagonist may start at a disadvantage.
- **Has a payoff:** a planted fact, loophole or choice resolves the story.

**Kid-safe:** cartoon peril only. No gore, no blood, no realistic weapons on people, no real tragedies.

## 4. Example beat map (times for ~110 s; scale to the length)

| time | beat | what happens |
|---|---|---|
| 0-2.5 s | hook | "In this town, [rule + consequence]." The first picture shows the rule happening, with big motion. |
| 2.5-15 s | world | 2-4 examples, one joke and one picture each. |
| 15-25 s | me | "I'm the [losing end]." One sight gag. A best friend in one line. |
| ~25-30 s | loophole | The second rule, said like trivia, with its own picture. |
| 15-40 s | loved one | Someone I love is taken or in danger. |
| 35-55 s | first try | "So I..." it goes wrong. |
| 55-68 s | escalation | The villain moves; helpers fail; a counter ticks. Something changes every 8-10 s. |
| ~68-76 s | reveal | "That's when I realized..." |
| 76-100 s | climax | The loophole fires. Fast action shots. |
| last | button | A concrete callback to the start. Hard stop. |

For 30-60 s: keep world examples brief and skip long helper montages. Make the hook, escalation and payoff clear.
The villain, loved-one peril, loophole, narration perspective, reveal timing and callback gag can vary with the story.

**45 s example beat map (about 190 words):** Scale it to the chosen length within the 40-55 s range.

| time | words | beat |
|---|---|---|
| 0-2.5 s | ~12 | hook: rule + consequence, the rule happening on screen with big motion |
| 2.5-8 s | ~25 | ONE world example, one joke |
| 8-12 s | ~15 | "I'm the [losing end]." + loophole said like trivia (can share a sentence) |
| **by 15 s** | ~10 | **personal stakes are clear** (a loved one in danger is one option) |
| 15-27 s | ~50 | try, fail, escalate; something new every 5-6 s; a counter or clock ticks |
| 27-31 s | ~20 | reveal: "That's when I realized..." |
| 31-44 s | ~50 | climax: the loophole fires, action |
| last | ~8 | callback to the start, hard stop |

**Writing rules**
- One sentence = one or two pictures. If blocky characters can't act it out, cut it.
- Sentences of 4-12 words. Exact numbers ("212 crushes", "one bite").
- Never more than two "list" sentences in a row before something happens.
- Four named characters at most.
- End on the last word. No moral, no "follow for more".
- Original characters and stories only. Never copy another creator's script, names or channel.

**The hook, in more detail**
- **Three hooks at once:** what is *said* (the rule), what is *seen* (the rule happening, big motion in frame 1)
  and what is *written* (the caption). They should agree, and the picture must make sense with the sound off.
- **Open a loop in the first sentence** and don't close it until the end. "Except me." is a loop: why not you?
- **No warm-up.** No "Hi, my name is..." before the rule. The name comes after the hook.
- **Lead with the strangest part.** Ask "what is the single most puzzling thing in this story?" and put it first.

**Keep them watching: "but" and "therefore"**
Every beat should connect to the next with "but" or "therefore", never "and then". "And then" is a list; "but" is
a new problem; "therefore" is a choice the hero makes. If two beats in a row are "and then", cut or merge one.

## 5. Why it works

Shorts get pushed when people stay instead of swiping and watch to the end (or again). First 2.5 s: the rule and
its consequence on screen, understandable with the sound off. By roughly the first third: it's personal (a goal, loss or someone at risk). Middle: escalate or surprise without filler.
End: pay off the opening question with an earned twist, resolution or callback.

## 6. Ideas

1. **Brainstorm 30, throw away the first 15.** The first ones are what everyone else thought of (floor is lava,
   freeze tag, "every lie makes you shorter"...).
2. **Start from a specific kid moment**, not a famous game: being picked last, the substitute teacher, the group
   project, the last slice of pizza, mom's "we'll see", the fire drill during a test, the sleepover where you fall
   asleep first. Ask the user for one from their own life: those are the best.
3. **Collide two unrelated things** (a literal bee at a spelling bee).
4. **Make it real** with a clear rule, meaningful stakes and a payoff. Cartoon peril, villains and loopholes are options.
5. **Give the narrator a specific weakness** (the slowest kid, a 3-letter name).

Before pitching, search YouTube for the idea (a few phrasings) if you can, and drop anything already made.
Pitch as many as were asked for (a request says 1 to 10; 3 when nobody said) with the quick test: (a) first
sentence, (b) first picture, (c) what makes it personal by the first third, (d) the setup/payoff, (e) the last line, plus one line on
why it could work ("a loved one at risk by 10 s"). Let the user pick. Spread a batch: no two on the same set or
with the same villain, at most one food rule.

**Check the backlog before pitching:** `python make_video.py ideas`. Offer the user's `next` ideas first, rework a
`maybe` when they ask, never re-pitch `used` or `dropped` ones (the statuses and when to change them: CLAUDE.md
"Keep the ideas backlog").

**Save every pitch to the dashboard in the same turn, unasked** (see CLAUDE.md "Keep the ideas backlog"):
`python make_video.py ideas` first (avoid dropped ones), then `ideas add` each pitch, `ideas ref <id> <url> "title"`
for every look-alike the YouTube search turned up, and save the ideas you dropped as already-made too (add + refs +
`ideas set <id> dropped`). Tell the user they're on the dashboard's Ideas page. Give each pitch its four lines as
fields, not inside the notes: `ideas add "Title" "In this town, ..." "notes" --first "..." --frame "..." --danger
"..." --why "..."` (or `ideas edit <id> <first|frame|danger|why> "..."` later). `ideas add` checks the rule against
every video and idea: `REPEAT? same idea` = already made or saved (drop it or rework it); `same rule` = the same
trigger and consequence in a new setting (keep it only if the twist is new, and say so).

**Pitch requests come first** (the Ideas page's Pitch me ideas button): whenever you're asked to pitch, run
`python make_video.py ideas requests` before anything else and answer a waiting one; only with none waiting, pitch
your own. Write
the count it asks for, on its theme (a setting, a season, a mood) or riffing on its idea (the same kind of rule or
twist, not the same rule), with the batch rules above, and save each with `--request <n>` on `ideas add`. A batch
nobody requested gets `--pitch` instead. Both save the idea as a pitch (`source: "pitch"` and the batch date), and
the Ideas page marks it "new pitch" and jumps to it.

**Sparks are seeds** (#102): the user's half-thoughts, one line each (`python make_video.py ideas sparks`). A request
"from spark #n" has the spark's text as its theme: grow that half-thought into whole pitches (find the rule hiding in
it, don't just restate it). With no request waiting, check the open sparks before pitching your own and say which one
a pitch grew from; a pitch that grows straight out of one gets `--spark <n>` on `ideas add` (once per spark). A
half-thought the user gives you in chat, without asking for pitches, is saved with `ideas spark "text"`, not as an idea.

**Link a pitch to the ideas it comes from** (#102): when a pitch grew out of, riffs on, shares a rule family or a
setting with a saved idea, say so with `python make_video.py ideas link <new id> <grew|riff|rule|setting|note> <id>
"why"` (a guess the user keeps or takes off; a pitch for a request that riffs on an idea is linked by itself). Never
add `--you` unless the user said it in chat, and never answer the backlog's own suggestions (`ideas links`) for them.

**A first-frame still for every pitch** (#42): a rough picture of what's on screen at 0 s, so the user sees the
hook before any script exists. Right after `ideas add`, stage the `--frame` line as a one-beat plan in
`my-notes/idea_stills/<id>.plan.json`: an ordinary plan.json (`bounce/tools/plan_story.py` docstring, the staging
rules in `bounce/STORY_PIPELINE.md`) with exactly one beat: `cast`, and a beat with `set`, `place`, `faces`, `do`,
one `shots` entry at 0 and whatever props, creatures (`turkeys`) or signs the frame shows. Leave out `text` (the
`--first` line is used). Stage the real frame, not what's easy: name the set, character or creature it needs even
when it isn't built yet. Then run `python make_video.py ideas still --all` once for the batch (preview quality, one
frame: seconds each) and look at the stills. One that names something not built yet isn't drawn: the
idea records what's missing and, without a To build line of its own, gets it as the guess. The format and the
states are in `tools/idea_stills.py`. **Make this** on the card starts the video from it: the title as the name,
the first sentence as the script and beat 1 staged like the still.

**Pitch scorecard** (#42): score every pitch you save on its own card, not the script scorecard below. Your answers are saved as guesses; the user confirms or changes them on the Ideas page, and
theirs always win. Two gates first, pass or fail, no points; a failed gate means fix it or drop it:

| gate | how it's checked |
|---|---|
| `new`: not already made | worked out: no look-alike in its refs, no similar rule in the backlog or ledger; judge it when it asks |
| `short`: the rule and its consequence in one sentence of 12 words or fewer, after "In this town," | worked out from the `rule` |

**To build** (information, never a gate: building never fails an idea): what the engine would need, e.g. "a dragon,
its nest", or "" when everything exists.

Then four questions, 0/1/2 each, **8 max** (no numeric pass threshold until calibration, #103). Before scoring,
check `python make_video.py ideas card <id>`: it prints the version and the actual questions. Labs `story_rubrics`
(see `python settings.py labs`) selects v2 for new or unscored ideas when on. Old scores retain v1.

**V1 questions (Labs off for new cards):**

| # | question | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | One clear picture? | needs a paragraph | a stretch | one picture |
| 2 | Is the hero breaking the rule for, or because of, someone they love? | no | mentioned | they're the reason |
| 3 | I'm on the losing end, in first person? | no | mildly | exactly |
| 4 | One rule that pays off at the climax, said once? | none | a second rule or said twice | one rule, pays off |

**V2 questions (Labs on for new cards):**

| # | question | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | One clear rule and picture? | needs a paragraph | needs explanation | instantly clear |
| 2 | Hook makes you want to see what happens? | no curiosity | some curiosity | compelling question |
| 3 | Meaningful personal stakes? | no reason to care | some stakes | clear reason to care |
| 4 | Potential for an earned payoff? | none yet | possible ending | clear setup and payoff |

Save them right after `ideas add`: `python make_video.py ideas score <id> <1-4> <0|1|2> "why"` for each question,
`ideas needs <id> "what to build"` (`""` = nothing), and `ideas gate <id> new <pass|fail> "why"` when the worked-out
answer is still "check"; `ideas card <id>` shows the
card. The gates and questions live in `tools/scorecard.py` (`IDEA_GATES`, `IDEA_QUESTIONS`): change both together.

**Script scorecards** (0/1/2 each, 22 max). Check `python settings.py labs` first: use v1 for new cards when
`story_rubrics` is off (default), v2 when on. Retain the version of a previously scored card even when Labs changes.
**V2:** aim for 15+ **and no zero on any of questions 1–3** (the hook gate).
Answer all 11 questions before treating a draft as ready. If a hook question fails, revise the hook first, regardless
of the total. Get the user's usual approval; this score is a judgement, not a prediction of views. A 40–55 s story
that makes the strange rule clear in 1–2 s, escalates and pays off is the target. No required villain, endangered
relative, exact reveal time or first-person narrator. List missing assets in the Pictures table as `to build`; do not
subtract points for production difficulty. Keep legacy unversioned `/22` cards on v1; write `scorecard: 1` or `scorecard: 2` for new cards according to Labs. Do not transfer answers by row number. No weights or claimed retention predictions before calibration (#103).
The dashboard reads the 11 questions from `tools/scorecard.py`; keep both skill copies in sync.

**Script check** before showing a saved script: `python make_video.py scriptcheck <slug>` checks the hard rules from
the words alone (the "In this town," start, the word budget for its `length:`, sentence lengths, personal stakes and optional
reveal timing, four names at most, no "and then" twice, no moral / dream / part two / follow, and the ending payoff).
Fix every FAIL; fix a WARN or tell the user why it stays; eyeball each LOOK. Its numbers are this skill's
(sections 2 and 4, `tools/scriptcheck.py`): change both together.

| # | question | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | One clear visual premise? | confusing | needs explanation | one clear picture |
| 2 | Hook opens a question or stakes immediately? | no reason to stay | implied | immediate curiosity |
| 3 | First frame shows the rule without sound? | unrelated | needs narration | clear on its own |
| 4 | Setup pays off naturally? | unresolved or random | partly planted | earned payoff |
| 5 | Conflict is clear? | unclear | understandable | specific obstacle |
| 6 | Personal stakes become clear early? | no reason to care | some stakes | clear emotional stakes |
| 7 | Hero makes meaningful choices? | passive | reacts | choices drive events |
| 8 | Tension builds or changes? | repeats | one turn | escalates or surprises |
| 9 | Climax resolves the central problem visually? | explained away | partial resolution | earned visual resolution |
| 10 | Ending delivers on the hook? | unresolved or moral | adequate | memorable payoff or callback |
| 11 | Every beat earns its time? | padding | some slow beats | tight and purposeful |

**V1 questions (Labs off for new cards):** Legacy threshold 15+/22, no hook gate.

| # | question | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | Concrete? | needs a paragraph | a stretch | one picture |
| 2 | Deadly or forever in sentence 1-2? | social only | implied | stated |
| 3 | Rule visible in the first frame? | a kid standing | after 2 s | frame 1 |
| 4 | Loophole by 30 s, used at the climax? | none | a catch | yes |
| 5 | Villain with a face? | none | a force | a character |
| 6 | Loved one at risk by 15 s (45 s video) / 20 s (60 s)? | no | emotional | physical |
| 7 | I'm on the losing end, in the way that wins? | no | mildly | exactly |
| 8 | Reveal at ~60-70%? | none | small | reframes it |
| 9 | Action climax? | talk | some | action + one line |
| 10 | Ending? | moral | an image | callback to the start |
| 11 | Can the engine show it today? | no | one new thing | yes |

## 7. Titles

2-4 words, at most one word in CAPS: "Don't Splash", "Never Say DAD", "The Riddle Game". Or the rule itself:
"In This Town You Are A Chess Piece". Offer three. This names the script and goes on the thumbnail; the YouTube
title (written for search, starting with the rule) is the `publisher` agent's job at upload time.

## 8. Output

Save to `scripts/<slug>.md`:

```
# <Title>
length: 45 s | words: 188
rule: <one sentence with its consequence>
payoff: <planted rule, detail or choice> -> <how it resolves the story>
cast: <hero and other roles = characters as needed>
scorecard: <1 or 2>
score: <n>/22

## Script
<the full narration, one paragraph>

## Pictures
| sentence | objects | places | actions | engine has it? |

## Scorecard

| # | question | score | note |
|---|---|---|---|
| 1 | <first question of chosen rubric> | 2 | <why, a few words> |
... one row per question, 1-11, question text exactly as in the table above
```

`score:` must equal the sum of the Scorecard rows. Check the total is at least 15; for v2 also check that the first three scores are nonzero.

Then give the user just the title and the script text, and ask if they want it made.

## 9. Check before showing

- [ ] Starts with "In this town," or "In this world,".
- [ ] First sentence 12 words or fewer, with the consequence.
- [ ] Every sentence's objects, places and actions are in the Pictures table, and the engine can show them (or
      they're flagged "to build").
- [ ] Word count at or under the budget for the chosen length (about 170-235 words for 40-55 s).
- [ ] The hook is clear within 1–2 s; personal stakes are clear by about the first third.
- [ ] Every rule and fact said before the danger is used again later. No unused rules.
- [ ] The central conflict builds, the payoff is earned, and the last line is not a moral.
- [ ] Kid-safe, original names, no real brands or creator names.
- [ ] If using a callback gag, plant it early and pay it off (section 10).

## 10. Filling in the user's blanks (and the callback gag)

Often the user writes the story in their own words and leaves gaps: missing in-between lines, a "...", a note
like "(something happens here)", or they just say "fill in the blanks". Do this:

1. **Their words stay.** Keep every line they wrote, word for word (tidy capitals and punctuation only). Fill only
   the gaps. Never rewrite a line they wrote to make your addition fit.
2. **Match their voice.** Short, plain sentences. Specific, slightly silly details said with a straight face
   ("even the books I don't read", "a switch right on his butt"). Kid logic, not grown-up jokes.
3. **Each filler line does a job:** it moves the story forward ("but" or "therefore"), shows a picture the engine
   can make, or plants something for later. A line that does none of these gets cut.
4. **Plant one callback gag. Pay it off near the end.** This is the user's signature, so every filled-in script
   gets one (two at most).
5. **Show what you added.** Put added lines in *italics* or [brackets] when you show the script, and name the
   gag in one line: "Gag: X, planted at line N, pays off at line M." Then ask for their okay.

**How the callback gag works**
- **The plant** is a throwaway detail in the first third, usually inside a world-building example. It should
  get a small laugh on its own and look unimportant. Give it a picture, so the payoff can show the same picture.
- **Let it be forgotten.** At least 40% of the video between plant and payoff. Too soon and it's just a repeat.
- **The payoff** is in the last 20%, often the very last line. It brings the detail back **changed**: it solves
  the problem, proves who is real, flips its meaning, or is the one thing that didn't change. Same words or same
  picture, so viewers recognise it, but a new meaning.
- **Rule of three works:** mention it once, bring it back once in the middle (small), then pay it off big.
- **Never explain it.** Show it and stop. If it needs a sentence of explanation, pick a different gag.

**Patterns from this channel's own scripts (copy the shape, not the content)**
| plant | payoff | kind |
|---|---|---|
| "One kid in my class is so tired he walks through walls." | last line: "Except my classmate. He's still stuck in the wall." | the gag is the last line |
| "I did fifty squats." (staying awake) | "One last squat. I jumped." to reach the switch | the silly detail wins the climax |
| "Two grannies fighting over one cat." | the cat sits by the real granny's stake and won't leave | the gag becomes a clue |
| "Except me." (first line) | "Except me." with a new, darker meaning at the end | the hook line flips |
| "Mom has a mole on her face." | the mole decides who is real | a detail becomes proof |

**Quick test before showing it:** cover the payoff line and read the plant. Is it funny or odd on its own? Now
read the payoff. Would someone who skipped the middle still get a "wait, that again!" feeling? If yes, keep it.
