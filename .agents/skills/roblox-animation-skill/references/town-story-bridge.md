# Town Story Engine Bridge

When `roblox-animation-skill` is used inside **Town Story Engine**, follow this 4-stage production workflow so every video moves cleanly from story to final MP4. Its six
checkpoints (Stage 1, 2, 3A, 3B, 4A and the final in 4B) are the six stops: every one is a real stop here, not
only when the user asks for one.

## Who comes here (#41)

This is how a user at the **advanced** level (`python settings.py level`) makes a video: the full pre-production
package and all six stops below (`python settings.py stops advanced`). Beginner and intermediate users make videos
with `make-town-video`, which has fewer stops; at those levels come here only for the parts they ask for (a bible,
a critique, a shot breakdown). If an advanced user says "just make it" or "skip the package", that's the **quick
path**: use `make-town-video` instead, with the script and the final as stops and the rest recorded with
`python make_video.py review <name> --skip <stop> --why "quick path"`. Talk technically: the commands, the files,
the real output.

At every stop, record an OK given in chat (the Stage 1 one once Stage 2's `new` has made the video's folder) with `python make_video.py review <name> --approve <stop>` (`preprod`,
`voice`, `cast`, `sets`, `storyboard`, `final`), and have the `reviewer` look before you show the work.

**Extra controls**, offered at the stop where they matter (one line each, never a menu of everything):
- Pre-production: the full package is the default; offer to drop parts they don't want this time.
- Voice: the provider and its settings, or their own recording (`audio/vo_raw.mp3`); a fix to a few words without
  moving the video with `voice <name> --fit --words ...`.
- Sets and staging: edit plan.json beats directly (show the snippet you change), and the raw `check` output.
- Storyboard: `draft <name>` for timing at a glance, or skip the preview and go straight to the final if they say so
  (the storyboard is then skipped with `--why "no preview, asked for"`); a single beat again from the video page's
  **Redo beat**.
- Final: `final <name> --fast` (preview lighting at full size), `render_jobs` / `--jobs`, and the raw `verify` and
  `scriptcheck` output.

## Stage 1 — Pre-Production & Review Checkpoint (MANDATORY)
1. **Story First (Do NOT limit ideas to existing assets):** Write the episode bible, script, setting notes, stills, and camera shot breakdown (`shot-breakdown.md`) freely for the strongest story. **Characters, locations, and props must fit the script — never shrink or alter the script just to match existing avatars or sets.** Any new character or location will be built in Stage 3.
2. Save all Stage 1 docs inside `Project/<name>/preprod/` (the dashboard shows them). Everything after Stage 1 (script.txt, voice, plan.json, sheets, out.mp4) lives in `bounce/clips/<name>/`, where `make_video.py` works.
3. **STOP and show the Stage 1 results (summary + file links) to the user for review and approval** before moving to Stage 2. At every checkpoint below, also run `python make_video.py review <name>`: an approval the user gave on the dashboard counts, and open notes must be fixed. Only proceed after the user confirms or finishes revisions.

## Stage 2 — Voice Over (VO), Word Timings & Review Checkpoint (MANDATORY)
1. Create the project and write the approved spoken narration into `bounce/clips/<name>/script.txt`:
   - `python make_video.py new <name> --script Project/<name>/preprod/script.txt` (or `--text "..."`)
2. Generate narration audio and word timings (`audio/vo.wav` + `timings.json`) first so exact shot durations and pacing are locked before 3D work:
   - `python make_video.py voice <name> --target <sec>` (or place custom recording at `bounce/clips/<name>/audio/vo_raw.mp3` first).
3. **STOP and show the Stage 2 results (clickable path to `bounce/clips/<name>/audio/vo.wav`, total duration, word count/pacing, and `timings.json`) to the user so they can listen, check, and approve** before moving to Stage 3 (3D assets). Only proceed after the user confirms or requests VO adjustments.

## Stage 3A — Characters & Cast Sheet (MANDATORY Review Checkpoint)
1. **Reuse First, Build Only Missing:** Check existing characters in `avatars_classic/` (`python make_video.py cast`). **Do NOT recreate characters that already exist.** Only create new characters needed by the script, with the `character-builder` agent (or the `new-character` skill; both run `new_character.py`).
2. **Generate Project Cast Sheet:** Run:
   - `python tools/avatar_previews.py --only <char1,char2,...> --sheet bounce/clips/<name>/cast_sheet.jpg`
   (This renders previews only for any new/missing characters and combines every character used in this project into one labeled `cast_sheet.jpg`.)
3. **STOP and show `bounce/clips/<name>/cast_sheet.jpg` (visually inspect/embed or link it) to the user for approval** before moving to Stage 3B (3D Sets). Only proceed after the user approves the cast.

## Stage 3B — 3D Sets, Props, Textures & Sky (MANDATORY Review Checkpoint)
1. **3D Sets & Props:** Map locations to existing sets in `bounce/render/setlib/` / `sets.py` / `sets_school.py` **only if they truly match the script**. If the script calls for a new location or custom props not built yet, **build a reusable 3D set** in `bounce/render/setlib/<name>.py` + `<name>.json` (and reusable props in `bounce/render/proplib.py` if needed) with clear foreground/midground/background depth and `cutaway` walls for indoors — never force a scene onto a flat `baseplate`.
2. **Textures, Materials & Sky/Atmosphere:** Ensure every new or updated set uses proper procedural/image textures and materials — building walls (brick, wood, concrete, trim), ground/nature (grass, dirt, cobblestone, sand, water, rock), props, and matching sky/lighting/haze (`sky`, `look`, `sun`, night/indoor fill lights) so the 3D world never looks flat.
3. Run `python make_video.py previews` (pictures for anything new), then make the dashboard's Sets sheet:
   `python tools/sets_sheet.py <name> --sets a,b --creatures style:variant,... --props p1,p2` -> `bounce/clips/<name>/sets_sheet.jpg`.
   **Show the sets in the looks the video will use**, not just their defaults: add
   `--looks "maze_gate=v2+dusk,maze_hall=night+overgrown+v2"` (a set may be listed more than once, one row per look;
   names and keys joined by `+`, or JSON). Once a `plan.json` exists the sheet reads each set's looks from its beats
   by itself. A look's missing pictures are drawn first (~5 s per set and look). A new look worth keeping goes into the
   set's `setlib/<set>.json` `"looks"` so it gets buttons on Assets > Sets.
4. **STOP and show the Stage 3B summary (3D sets, props, textures, sky/look, and `sets_sheet.jpg`) to the user for approval** before proceeding to Stage 4 (`plan.json` & rendering).

## Stage 4A — Plan, Check & Storyboard Sheet (MANDATORY Review Checkpoint)
1. Translate `shot-breakdown.md` + `stills.md` into `bounce/clips/<name>/plan.json` aligned to `timings.json` (following `bounce/STORY_PIPELINE.md` and `bounce/tools/plan_story.py`).
2. Run `python make_video.py check <name>` until `0 problem(s)`.
3. Run `python make_video.py preview <name>` to generate the fast preview and storyboard contact sheets (`bounce/clips/<name>/sheet_01.jpg`, `sheet_02.jpg`, ...).
4. **STOP, inspect `bounce/clips/<name>/sheet_*.jpg` yourself, and show the storyboard sheets to the user for approval** before running the slow full-resolution render. Only proceed after the user approves or requests shot/camera fixes.

## Stage 4B — Final Render (1080x1920)
1. After the storyboard sheets are approved, render final 1080x1920 (`python make_video.py final <name>`) -> `bounce/clips/<name>/out.mp4`.
2. *(Optional)* If custom background music is added at `bounce/clips/<name>/audio/music.mp3`, run `python make_video.py post <name>` to remix without re-rendering 3D.
3. Run `python make_video.py verify <name>`, then **STOP and show `bounce/clips/<name>/out.mp4`** (what you checked,
   and that you can't hear it) **for the final approval** (`review <name> --approve final`). Then the `publisher`'s
   picks, shown to the user as always.
