# Fix seconds 3 to 9, not the camera

The changes most likely to help our "In this town..." Shorts are not new tricks. They are about removing friction. On another channel built from a fork of our repo, the best videos were calm and easy to follow. They had one clear picture per line, a first-person hero with a small personal stake, plain framing, and one simple rule said once. Almost every lost viewer left in the first ~9 seconds, mostly at lines 2-4, the setup lines just after the hook. Their busier "creative standard 2" (forced camera variety, crowded beats) did clearly worse: **48.8 % mean viewed vs 69.6 %**. YouTube says the swipe decision comes first and the hold comes second. One preprint finds the costly drop on promise-led channels at 10-20 % of the runtime. For a 45 s video that is about seconds 4.5-9. Our rules already get the first 2.5 s right. They are weakest at seconds 2.5-9, and in our habit of packing more shots and actions into each line than the story needs. All of this rests on small samples: 14 fork videos with ~1,100-2,300 views each, and 7 of ours with retention numbers. So treat every change below as a test, not a law.

## 1. The short answer

Ranked by how likely each change is to help:

1. **Make seconds 2.5-9 a second hook.** Lines 2-4 must show the rule biting someone or the hero's problem. No scene-setting lines ("Friday lunch..."), no lines that only name the hero.
2. **One clear picture per line.** Cap the actions and shots in each beat. Stop adding cuts and events just for speed.
3. **Plain, readable framing by default.** Characters medium or close and big in frame. No forced low or odd angles, no wide openings, no empty sky or ground.
4. **First-person hero with a loved one on screen early.** Put the sibling or parent in by sentence 2-3, not just "in danger by 15 s". Avoid third-person narration.
5. **One rule, said once, that pays off.** Cut second rules and repeated premises unless they win the climax.
6. **End hard on a landed callback or punchline.** Don't build loop bait. Cut any wind-down before the last line.
7. **Test showing the rule word on screen at frame 0.** Use the unused gold `highlights` option, or a ~1.5 s rule title. Cheap to try, and only a hypothesis.

## 2. What the other channel's numbers show

The data comes from `refs/forks/davidhagan:bot/lessons.md`, generated 2026-12-21 from the YouTube Analytics API. It has 14 judged videos (at least 100 views and 2 days old). "Completion" means average watch over the last 10 % of the video. "Rewatch" is their own estimate, because YouTube has no rewatch metric. **This data has no "stayed to watch" or swipe-away numbers.**

| # | video | views | avg % viewed | completion | std | beats | words/beat |
|---|---|---|---|---|---|---|---|
| 1 | Complaint Elves | 1095 | 85 | 65 | 1 | 26 | 9.2 |
| 2 | The Promise Door | 1212 | 89 | 60 | 1 | 23 | 11.6 |
| 3 | Gold Teeth | 1648 | 80 | 58 | 1 | 35 | 4.7 |
| 4 | Don't Whisper | 1233 | 79 | 55 | 1 | 34 | 7.8 |
| 5 | Heavy Hugs | 1748 | 75 | 49 | 1 | 26 | 10.0 |
| 6 | Golden Compliments | 1871 | 65 | 42 | **2** | 17 | 11.2 |
| 7 | Fading Out | 1217 | 61 | 36 | 1 | 30 | 8.5 |
| 8 | Laughing at a fall | 2344 | 61 | 36 | 1 | 32 | 8.0 |
| 9 | The Tattle Count | 1100 | 56 | 40 | 1 | 27 | 9.8 |
| 10 | Picked Last | 1306 | 55 | 37 | 1 | 31 | 8.7 |
| 11 | Stuck Feet | 1348 | 55 | 37 | 1 | 25 | 10.5 |
| 12 | Height Thief | 1489 | 50 | 27 | **2** | 24 | 8.6 |
| 13 | It Wasn't Me | 1118 | 42 | 19 | **2** | 17 | 15.3 |
| 14 | Birthday Lift | 1350 | 38 | 17 | **2** | 7 | 17.6 |

**Creative standard 2 hurt.** EVIDENCE: all 4 std-2 videos fell below the channel's frozen baseline (68 % viewed, 46 % completion). Mean % viewed was 48.8 for std 2 vs 69.6 for std 1. Completion was 26 % vs 47 %. Views were about equal (1,457 vs 1,425 mean), so less reach does not explain the gap. Std 2 forced camera variety: it failed a plan with more than 40 % medium-chest shots, under 20 % close-ups, or fewer than 3 low, 2 high and 2 wide shots. It also added impact "kick" jolts and denser beats.

Confounders (HYPOTHESIS level). On the same day std 2 began (2026-12-08), the channel also **removed a ~1.5 s rule title card** ("rule in huge yellow/white outlined text"). So std-2 videos lost a frame-0 text hook too. Which videos had the card is inferred from commit times, not checked per file. Other confounders: a slower narrator from 12-16 (Birthday Lift only), two uploads on 12-09, topic differences, and channel age. Std 2 changed many things at once, so no single part of it can be blamed.

Patterns, each marked:

- EVIDENCE: **viewers leave early.** Of the top-3 losses logged per video, 34 of 42 come before 10 s, and the biggest sit at 5-9 s (beats 1-3). The worst two lost 8-9 % of remaining viewers there; the best lost about 4-7 %.
- EVIDENCE: **quiet setup lines lose people.** "Friday lunch. The cafeteria line was a mile long." (−5 %), "At recess, two captains picked teams." (−6 %), and "I'm Red." as its own beat (−4 %).
- EVIDENCE: **forced camera variety went with worse results.** Gold Teeth (#3, 80 %) used only 2 shot types, 82 % medium-chest and no low, high or wide shots. All four std-2 videos used 11-12 types and 19-34 low shots.
- EVIDENCE: **more, shorter beats did better.** The top 4 had 23-35 beats. The worst two had 17 and 7 beats, at 15-18 words per beat. Birthday Lift put 8 shots into one beat.
- EVIDENCE (n=2): the only two third-person videos were the two worst.
- EVIDENCE: the ending type did not sort winners from losers. 12 of 14 end with an "In this town, I..." moral. The two twist/loop endings ranked 6th and 13th.
- EVIDENCE: their AI critic's predicted scores (55-64) did not predict the real ranking. It rated Birthday Lift best of the std-2 videos, and it came last.
- HYPOTHESIS: a younger-sibling stake helps. It appears in 3-4 of the top 4, but also in the low-scoring Stuck Feet.
- HYPOTHESIS: a wind-down before the last line costs a little (Promise Door −3 % at 67 s, Heavy Hugs −4 %).

## 3. What published research and YouTube itself say

**The swipe gate comes first, then the hold.** YouTube ranks Shorts on "% of viewers who chose to view, avg. view duration and avg. % viewed", then checks likes and surveys ([YouTube Help](https://support.google.com/youtube/answer/11914225?co=YOUTUBE._YTVideoType%3Dshorts&hl=en)). Average % viewed only counts people who stayed. A high number can therefore hide a weak opening, so read it next to "stayed to watch" ([YouTube Help](https://support.google.com/youtube/answer/12220281?co=GENIE.Platform%3DDesktop&hl=en)). The Shorts lead says flops usually just had a much higher swipe-away share ([Inside YouTube podcast](https://www.youtube.com/watch?v=_tWy-_otnUc)). YouTube also tells creators to compare a Short with their last ~10 Shorts of similar length.

**The first 2 seconds, then seconds ~4-9.** A Korean log study of Shorts found the most common exit was at 2 seconds. Viewers who got past that point often finished ([Park et al., KSC 2023](http://uxc.khu.ac.kr/file/ksc2023/KSC2023_%EB%B0%95%EA%B1%B4%EC%9A%B0.pdf)). A creator's preprint on 2,597 Shorts found that on promise-led channels, drop-off at 10-20 % of the runtime went with fewer views per day ([OSF "The Second Decision"](https://osf.io/preprints/socarxiv/c2evy_v1)). It is correlational and written by one creator, but it lines up with the fork's 5-9 s leak.

**Faster isn't better.** In one experiment (242 people), "higher pacing reduced sustained engagement overall", and the authors say "avoid chasing speed for its own sake" ([Dost & Huang 2026](https://opus4.kobv.de/opus4-UBICO/frontdoor/index/index/docId/38175)). It tested a talking-head clip, not animation. For kids, a meta-analysis found pace itself has no effect on attention ([Hinten et al. 2025](https://onlinelibrary.wiley.com/doi/10.1111/desc.70069)).

**Easy to follow, complete story.** YouTube's kids-and-family principles apply to Shorts. They reward "a complete narrative" and mark down "hard to follow" videos with "jumbled storylines", which they link to "mass production or autogeneration" ([YouTube Help](https://support.google.com/youtube/answer/10774223?hl=en)). A top Shorts creator warns that cramming in information "dilute[s] your message" ([Inside YouTube podcast](https://www.youtube.com/watch?v=_tWy-_otnUc)). Designers of minute-long videos stress "one storyline" ([ACM 2025](https://dl.acm.org/doi/10.1145/3743722)).

**Length: the research contradicts itself.** vidIQ's 331M Shorts favour 45-59 s for views ([vidIQ](https://www.youtube.com/post/UgkxSdfHudOs_nKF0o2n9yYFQ7J17bDI_n3P)). Virlo calls 30-90 s the weakest band ([Virlo](https://virlo.ai/data/how-long-should-a-youtube-short-be)). Sendhour favours 10 s or less ([Sendhour](https://sendhour.com/tools/best-length-for-youtube-shorts)). All three are vendors measuring views, not retention. YouTube says it partly adjusts for length and tells creators to let the story set it ([SEJ](https://www.searchenginejournal.com/youtube-explains-how-shorts-algorithm-works/494953)). One solid finding: length is the strongest predictor of finishing a video ([ACM WebSci 2026](https://dl.acm.org/doi/10.1145/3795513.3810457)). So shorter raises completion almost automatically.

**Loops: weak support.** Engaged views exclude loops ([YouTube Blog](https://blog.youtube/news-and-events/youtube-monetization-qualified-watch-hours-shorts-views/)). YouTube's staff say rewatchability "could be important" for very short videos, but "we don't strictly optimise for two loops" ([podcast](https://www.youtube.com/watch?v=_tWy-_otnUc)). No source shows that loop endings raise ranking ([Clyper](https://www.clyper.io/guides/youtube-shorts-algorithm)).

**Captions and text.** Captions help people understand and feel the story in lab studies ([Springer 2025](https://link.springer.com/chapter/10.1007/978-3-031-93730-9_13)). TikTok's ad data says "fewer and sooner" ([TikTok](https://ads.tiktok.com/business/creativecenter/quicktok/online/Power_Creative_Elements/pc/en)), and text in the first 7 s lifted ad conversions ([TikTok 2021](https://ads.tiktok.com/business/en-US/blog/creative-that-drives-conversions)). That is ad data, not retention. On organic videos the findings conflict: Virlo found word-by-word captions got 0.48× views ([Virlo](https://virlo.ai/data/tiktok-captions)), while others found the opposite ([Blossom](https://blossai.com/blog/text-overlay-reach)).

**Treat as weak or guru claims:** "pattern interrupt every 3-5 s" ([OpusClip](https://www.opus.pro/blog/tiktok-length-format-retention-data)), OpusClip's completion percentages, cold-open retention tables with no method ([allin1panel](https://allin1panel.com/how-i-tested-cold-opens-across-20-videos)), and "payoff at 83 %" from 72 anime edits ([Azelify](https://azelify.com/blog/video-marketing/how-to-improve-youtube-retention)).

## 4. How our current rules compare

**Where we match the evidence.** Our hook rules are strong and we follow them. The rule is always sentence 1 and is fully said by a median of 2.42 s. `.claude/skills/town-story-scripts/SKILL.md:47-48` says: "The rule + a cartoon-deadly or permanent consequence in sentence 1-2... The consequence is what stops the swipe." `bounce/STORY_PIPELINE.md:28-46` says: "The first 1-2 s must show the rule happening AND be full of motion." Our own data backs this. Big openings (achoo, knock_on_wood) had 62-71 % stay rates, while quiet ones (three_times, lock_up) had 27-50 % (`my-notes/roadmap.md`). "Every rule has to pay off" (SKILL.md:42-44) fits Height Thief's failure. "Four named characters at most" and "One sentence = one or two pictures" (SKILL.md:119-122) fit the fork's "one picture per line" winners. "First person ("I") works best" (SKILL.md:24-30) fits the fork too.

**Where we contradict it, or drift from our own rules.**

- **Seconds 2.5-8.** The 45 s map plans "2.5-8 s | ~25 | ONE world example, one joke", then "8-12 s | "I'm the [losing end]." + loophole said like trivia" (SKILL.md:105-116). That is exactly the window where the fork lost the most viewers, and "I'm Red." as its own line cost them 4 %. Our sleep_tight had the best stay rate (68.3 %) but only 40.5 % viewed, after "~115 words of rules before Dad is bitten" (`my-notes/what-works.md:19`).
- **Speed for its own sake.** Our budget implies ~0.92 shots/s ("a new picture about every second"), but we average 1.18 shots/s (median 1.31). `make-town-video/SKILL.md:61` says "Shots are automatic. Add "shots" only to fix a problem", yet since three_times every beat has hand-written shots. Our actions per beat average 4.6, with leap_year at 16.0 and clean_your_plate at 8.6. That is in or above the fork's losing std-2 range (4.5-7.7 events per beat; winners were 2.1-4.5). Fair counterpoint: in our own 7 measured videos, shot density showed no visible link with retention.
- **"third person is fine too"** (SKILL.md:24-30). The fork's only two third-person videos were its two worst. That is n=2, but it is a cheap thing to avoid.
- **Length.** The 45 s default (SKILL.md:15-17) rests on achoo (190 words, 71 %) against sleep_tight. Yet dont_fake_it (63 s, 273 words) held 71.4 %, and the fork's best were ~60-75 s. Meanwhile 14 of our 20 scripts still run 246-282 words. The evidence points at "nothing slow", not at a set number of seconds.
- **Kick jolts in beat 1.** Most of our hooks use `kick` or `punch` (for example achoo "medium + kick"). The fork added kick as part of the std-2 package that did worse. Nothing isolates its effect, so this is an open question.

**What's missing.** We have no rule for actions or shots per beat. We have no rule that bans setup-only or ID-only lines at seconds 2.5-9 (STORY_PIPELINE's "No standing" covers only the first 1-2 s). We have no rule to bring a loved one on screen early. Our own data hints at this: dont_fake_it and knock_on_wood name family by 2.8 s, while the two 40.5 % videos wait until 25-28 s. No plan uses `highlights`. And we have no rule on a camera framing default.

## 5. Concrete changes to try

**A heads-up on testing.** Our feed stalled after 2026-12-09: 9 uploads in a row got 0-6 views (`what-works.md:22-24`). Results from fewer than ~100 views can't judge a script. The fork only judged videos with at least 100 views that were at least 2 days old, so use the same bar. Change one thing per video where you can, and log it in `my-notes/what-works.md`. For each video, pull: Stayed to watch, average % viewed, where the retention graph dips (seconds), the end-of-curve level (completion), and any spikes (rewatches).

1. **Second-hook window (cheap).**
   - What to change: in `town-story-scripts` SKILL.md, rewrite the 2.5-12 s rows so lines 2-4 each show the rule hitting someone, or the hero losing. Fold "I'm the [losing end]" into an action line, not a line of its own. In planning, check that every beat before 9 s has a visible change.
   - Why: this is the fork's main leak, it matches the 10-20 % preprint, and it matches sleep_tight's slide.
   - Expected effect: a smaller dip at 4-9 s and higher % viewed.
   - How to measure: the size of the graph dip between 4 and 9 s, compared with our older videos.
2. **Cap per-beat busyness (cheap).**
   - What to change: as a plan habit, at most ~2 shots and ~4 `do` actions per beat. Let the auto shots work unless there is a real problem, as make-town-video already says.
   - Why: the fork's std-2 losers stacked 6-13 events into a beat, the cut-rate experiment found more cuts lowered engagement, and YouTube marks down "hard to follow" videos.
   - Expected effect: a flatter middle of the retention graph.
   - How to measure: % viewed, and the slope of the graph after 10 s.
3. **Plain framing default (cheap).**
   - What to change: in STORY_PIPELINE.md / plan habits, default to medium or close shots with the characters filling the frame. No wides in the hook (already a rule; lock_up broke it). No low ground angles that leave empty sky.
   - Why: the fork's forced-variety rule went with a big drop, and its #3 video used almost only medium shots.
   - How to measure: Stayed to watch and % viewed.
4. **Loved one early, first person.**
   - What to change: add to the scorecard "loved one on screen by sentence 2-3", and change "third person is fine too" to "use first person".
   - Why: the fork's winners, our dont_fake_it and knock_on_wood, and the fork's n=2 third-person losers.
   - How to measure: % viewed and the size of the mid-video drop.
5. **One rule only.**
   - What to change: in the scorecard or checker, flag any second rule that doesn't fire at the climax, and any premise said twice.
   - How to measure: % viewed.
6. **Hard ending, no loop bait.**
   - What to change: keep "stop on the last word" (already a rule). Check the last 3 s for wind-down lines.
   - Why: the fork lost 3-4 % at its wind-downs, and loops have weak evidence.
   - How to measure: completion, and whether the end of the graph stays flat.
7. **Frame-0 rule text (cheapest, pure test).**
   - What to change: set `"highlights": {"gold": [rule word]}` on the next few plans. Separately, try a ~1.5 s rule title on one video.
   - Why: the fork's decline came the same day it removed its title card, and TikTok's ad data favours early text.
   - How to measure: Stayed to watch.
8. **Length.**
   - What to change: don't change the rule yet. Do write the next tests at 45 s and actually hit the budget, then try one tight 60 s script.
   - Why: our data and the published research contradict each other on length.
   - How to measure: compare average view duration in seconds, not just %, because % favours short videos.

## 6. Open questions and what to pull from YouTube Studio

Open questions:

- Was the fork's decline caused by std 2's camera rules, by the busier beats, by losing the title card, or by its channel aging?
- Do our `kick` hooks help or hurt?
- Is 45 s really better, given that dont_fake_it held 71.4 % at 63 s?
- Do one-word captions beat 2-4-word ones? The fork's std 2 used 2-4 words and its std-1 caption style is unknown.
- Why did reach stall on 12-09, and is anything we upload affected? Video quality is unlikely to be the cause, since very different scripts all stalled. But YouTube's link between "mass production" and low quality is worth keeping in mind.

For each of our videos with 100+ views, pull these from YouTube Studio:

- Stayed to watch vs swiped away
- Average % viewed and average view duration
- The full retention graph, as a screenshot with the dip times written down
- The "typical retention" comparison
- Traffic source (Shorts feed vs search)
- "Shown in feed" impressions
- Likes and shares
- For the post-stall videos: impressions, to confirm the stall

## 7. Sources

**Repo data:**

- Fork data:
  - `refs/forks/davidhagan:bot/lessons.md`
  - `bot/retention_baseline.json`
  - `bot/write_prompt.md`
  - `bot/critic.md`
  - `videos/*/plan.json`, `script.txt`, `timings.json`, `published.json`, `meta.json`
  - commits 8e2379a, 0fcd91e, 0989170, 70072f9
- Ours:
  - `.claude/skills/town-story-scripts/SKILL.md`
  - `.claude/skills/make-town-video/SKILL.md`
  - `bounce/STORY_PIPELINE.md`
  - `CLAUDE.md`
  - `tools/scriptcheck.py`
  - `bounce/clips/*/{script.txt,plan.json,timings.json}`
  - `my-notes/what-works.md`, `my-notes/channel-stats.json`, `my-notes/roadmap.md`
  - `scripts/*.md`

**Published:**

- https://support.google.com/youtube/answer/11914225?co=YOUTUBE._YTVideoType%3Dshorts&hl=en
- https://support.google.com/youtube/answer/12220281?co=GENIE.Platform%3DDesktop&hl=en
- https://support.google.com/youtube/answer/12942217?co=YOUTUBE._YTVideoType%3Dshorts&hl=en
- https://support.google.com/youtube/answer/9314415?co=GENIE.Platform%3DDesktop&hl=en
- https://support.google.com/youtube/answer/10774223?hl=en
- https://support.google.com/youtube/answer/9527654
- https://blog.youtube/creator-and-artist-stories/renes-top-five-march-4-2024
- https://blog.youtube/creator-and-artist-stories/youtube-shorts-deep-dive
- https://blog.youtube/news-and-events/youtube-monetization-qualified-watch-hours-shorts-views/
- https://blog.youtube/inside-youtube/engaged-views-youtube-explained
- https://blog.youtube/news-and-events/tall-updates-coming-to-shorts
- https://www.youtube.com/watch?v=_tWy-_otnUc
- https://viewrankai.com/tools/youtube-transcript/_tWy-_otnUc
- https://www.searchenginejournal.com/youtube-explains-how-shorts-algorithm-works/494953
- http://uxc.khu.ac.kr/file/ksc2023/KSC2023_%EB%B0%95%EA%B1%B4%EC%9A%B0.pdf
- https://osf.io/preprints/socarxiv/c2evy_v1
- https://opus4.kobv.de/opus4-UBICO/frontdoor/index/index/docId/38175
- https://onlinelibrary.wiley.com/doi/10.1111/desc.70069
- https://dl.acm.org/doi/10.1145/3743722
- https://dl.acm.org/doi/10.1145/3795513.3810457
- https://dl.acm.org/doi/fullHtml/10.1145/3648188.3677048
- https://www.youtube.com/post/UgkxSdfHudOs_nKF0o2n9yYFQ7J17bDI_n3P
- https://virlo.ai/data/how-long-should-a-youtube-short-be
- https://virlo.ai/data/tiktok-captions
- https://sendhour.com/tools/best-length-for-youtube-shorts
- https://www.clyper.io/guides/youtube-shorts-algorithm
- https://link.springer.com/chapter/10.1007/978-3-031-93730-9_13
- https://ads.tiktok.com/business/creativecenter/quicktok/online/Power_Creative_Elements/pc/en
- https://ads.tiktok.com/business/en-US/blog/creative-that-drives-conversions
- https://blossai.com/blog/text-overlay-reach
- https://www.opus.pro/blog/tiktok-length-format-retention-data
- https://allin1panel.com/how-i-tested-cold-opens-across-20-videos
- https://azelify.com/blog/video-marketing/how-to-improve-youtube-retention
