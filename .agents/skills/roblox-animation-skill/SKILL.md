---
name: roblox-animation-skill
description: "Creates and reviews the creative package for vertical Roblox-style animations produced in Blender. Use for premise, story bible, script, critique, setting design, stills, storyboard, shot breakdown, camera direction, or a sequel. In Town Story Engine this is also how an advanced-level user (settings.json \"level\") makes a video: the full package and every stop through its Town Story Bridge (beginner and intermediate use make-town-video)."
---

# Roblox Animation Skill

Turn the idea into a creative package ready for direction. If the user asks for a specific stage, start there with the material already available. If they ask for the full package, run every stage in the same session. Stop for an approval checkpoint when the user asks for that flow.

## Language and audience

Use the language the user explicitly requests for the deliverables. If they only name an audience or region, adapt the variety and register to it. When they don't specify a language, match the language of their request, using the main instruction as the reference when it quotes material in another language.

Use that language in the conversation, story bible, script, critique, still-frame notes, setting notes, shot breakdown, and Blender brief. Adapt dialogue, expressions, and the hook so they sound natural to the audience and setting. Keep proper names and deliberate lines in another language. When handing off work, state the delivery language and any requested variety or audience.

## Workflow

Inside Town Story Engine, the files go where the [bridge](references/town-story-bridge.md) says, not to the `stories/` and `outputs/` paths below: every pre-production doc (bible, script, critique, setting, stills, shot breakdown, Blender brief) in `Project/<name>/preprod/`. Tell the camera subagent that path too.

1. **Story.** Read [Showrunner](references/showrunner.md). Define the rule, risk, protagonist, escalation, clues, twists, and closing beat. Write the bible in `stories/NN-name-bible.md` and the script in `stories/NN-name-script.md` using the [episode template](references/episode-template.md). For a revision or sequel, preserve established facts and record what changed.
2. **Critique.** Apply the [script critique guide](references/script-critique.md) to the whole script. Fix the causes of plot holes and save the review to `outputs/NN-name/script-critique.md`. Use the [script checker](references/script-validation.md) for independent reviews when the CLIs are available. Pass the delivery language with `--language`. Record the result and which checks could run.
3. **Setting design.** Follow the [setting design guide](references/setting-design.md). Document locations, cast, palette, lighting, scale, and props that make the rule visible in `outputs/NN-name/direction/setting.md`. Review what changes between scenes and what needs continuity.
4. **Stills.** Follow the [stills guide](references/stills.md). Plan the opening frame, the location, the cast's silhouettes, and a detail of the rule or a reaction. Produce frames with the available visual tools when the deliverable calls for images. If no visual tool is available, deliver frame notes ready for staging and label them as notes, not images. Save `outputs/NN-name/direction/stills.md` and put any images beside it.
5. **Camera direction.** Use the revised script and honor any requested approval checkpoint. Delegate this stage to a Camera Director subagent using the native subagent tool in a separate context. Send the [camera direction guide](references/camera-direction.md), the delivery language, the script, and, when available, the bible, setting notes, and stills. Ask only for `shot-breakdown.md` and `blender-brief.md` in `outputs/NN-name/direction/`. If the subagent works in a separate checkout or has read-only access, ask for the contents of both files and save them in the project. If no subagent tool is available, handle camera direction in this session with the same guide. Check both deliverables before replying.

## Final review

Check that the stills and shot breakdown show the same rule the script promises, that every cut has a reason, and that the first second works with the sound off. Report file paths, open decisions, and the checks you ran. The [earlier episode-writing method](references/legacy-episode-writing.md) remains available for revising premises, twists, and part twos.

## Town Story Engine integration

When used inside this repository (`town-story-engine`), follow the [Town Story Engine Bridge](references/town-story-bridge.md): the pre-production docs go in `Project/<name>/preprod/` (not `stories/` or `outputs/`), and the revised script + shot breakdown become `bounce/clips/<name>/script.txt` and `bounce/clips/<name>/plan.json` for rendering with `make_video.py`. Every checkpoint in the bridge is a stop there, not only when the user asks for one.
