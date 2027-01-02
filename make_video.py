"""One command for a whole "In this world" Short (bounce engine). Run from the project folder.

    python make_video.py new <name> --script my_script.txt      start a video from YOUR script (or --text "...")
    python make_video.py new <name>                             empty folder; write script.txt yourself / with the skill
    python make_video.py voice <name> [--target 89]             makes the narration from script.txt (free voice by
                                                                default, see settings.json) -> vo.wav + word timings.
                                                                Your own recording at audio/vo_raw.mp3 always wins.
                                                                --redo makes a new voice even if one exists.
                                                                Re-run on a voice that exists (no --redo, no
                                                                --target): re-aligns it at the same speed.
    python make_video.py voice <name> --fit [--words Nubi ...]  a new voice for a staged video, fitted to its word
                                                                times (nothing on screen moves; then post). --words:
                                                                only the sentences with those words. plan.json "say":
                                                                {"Nubi": "Nooby"} respells a name for the voice only
    python make_video.py check <name>                           every beat: picture matches the line, collisions
                                                                (incl. extras/creatures), hook motion, cut rate,
                                                                camera (back of head, blocked, tiny, edge, inside)
    python make_video.py checkall [--save]                      picture check on EVERY video vs my-notes/
                                                                picture_baseline.json: run it after editing
                                                                picture_words.json so a new word can't silently
                                                                break a finished video (--save: new baseline)
    python make_video.py draft <name>                           the whole video at 180x320, 1 sample: check timing, cuts
                                                                and captions in a minute or two (replaces out.mp4; the
                                                                next preview redraws every beat)
    python make_video.py preview <name>                         540x960 render + contact sheets (fast)
    python make_video.py final <name> [--fast]                  1080x1920 final -> bounce/clips/<name>/out.mp4
                                                                --fast: preview lighting at full size (12 samples,
                                                                no raytraced GI, softer shadows): looks nearly the
                                                                same, several times faster on a computer without a GPU
                                                                preview / final only re-render the beats that changed
                                                                since the last one at that size (--fresh: all of them)
    python make_video.py verify <name> [--preview]              checks the out.mp4 FILE (size, 24 fps, sound, length vs
                                                                timings.json, loudness, changed since the render); runs
                                                                by itself after final (tools/verify.py)
    python make_video.py scriptcheck <name> [--target 45]       checks a SCRIPT against the script skill's rules before
                                                                anything is built (rule first, word budget, sentence
                                                                length, danger / reveal timing, no moral, callback):
                                                                a video, scripts/<name>.md or a file (tools/scriptcheck.py)
    python make_video.py pacing <name> [--no-sheet]              how the video is timed: every shot's length, cut rate,
                                                                where cuts land on the words, the hook's first 1-3 s,
                                                                sound effects vs cuts, voice gaps, captions; flags
                                                                what's off the house style -> pacing.json + pacing.jpg
                                                                (tools/pacing.py; works after cleanup, no Blender)
    python make_video.py punchup <name> [--max 2.0] [--faces] [--apply]
                                                                splits shots holding over --max s into fresh angles on
                                                                word starts, each tried with check's camera rules;
                                                                --faces: stronger faces on new close-ups. Shows what it
                                                                would add; --apply writes plan.json (old one ->
                                                                plan.prev.json). bounce/tools/plan_punchup.py
    python make_video.py fewercuts <name> [--target 1.4] [--max 2.8] [--two-shots] [--apply] [--json]
                                                                the opposite: merges a shot into the one before it
                                                                (same beat, same subject, similar size, a punch moves
                                                                onto it), shortest pairs first, until a shot holds
                                                                --target s on average; each tried with check's camera
                                                                rules, never in the hook's first 3 s. --two-shots: a
                                                                speaker + reactor pair may become one shot of both.
                                                                --apply writes plan.json (old one -> plan.prev.json).
                                                                bounce/tools/plan_fewercuts.py (#79)
    python make_video.py nudge <name> [--apply]                 moves people standing in line between a shot's camera
                                                                and someone's face (check's ~ marks) a small step
                                                                sideways, each tried with check's rules; shows what it
                                                                would move, --apply writes plan.json (old one ->
                                                                plan.prev.json). bounce/tools/plan_nudge.py
                                                                (--apply is in Labs: python settings.py labs)
    python make_video.py angles <name> [--apply] [--json]       turns hand-written shots check flags (BACK, BLOCK,
                                                                EDGE, CUT, TINY, COVER...) to the nearest angle that
                                                                clears them without new problems (the auto shots'
                                                                search); shows what it would turn, --apply writes
                                                                plan.json (old one -> plan.prev.json).
                                                                bounce/tools/plan_angles.py (#105)
                                                                (--apply is in Labs: python settings.py labs)
    python make_video.py compare <name> --beats 0-5 [--a '{}'] [--b '{"camera": "measured"}'] [--keep]
                                                                the same beats rendered twice with two sets of
                                                                plan.json changes, side by side with a label each and
                                                                the voice under them, plus the camera numbers (push,
                                                                roll, lens) -> <video>/compare/*.mp4. Works on
                                                                throwaway copies (zz_cmp_*); the video is never
                                                                touched. bounce/tools/compare_looks.py (#81)
    python make_video.py progress [--year 2026] [--break|--unbreak 2026-W52] [--seen] [--reroll]
                                                                Golden Lantern: weekly streak, milestones, clean
                                                                work, variety, records; --year = "Year in the Studio";
                                                                --reroll swaps this week's challenge (tools/progress.py)
    python make_video.py progress --remind                      one line: which channel numbers are due
    python make_video.py cast                                   list the characters you can use
    python make_video.py dashboard [--port 8765]                local web page to review every video (script, voice,
                                                                cast sheet, storyboard, video, check) in one place
    python make_video.py previews [--only sets] [--force]       pictures of every character, model and set for the
                                                                dashboard's Assets page (only what's missing)
    python make_video.py previews --clear [--yes]               delete those pictures to free space (drawn again by
                                                                previews; lists them without --yes)
    python make_video.py review <name> [--done 3 --reply "..."] [--approve cast]  the user's approvals + notes from the dashboard;
                                                                --done marks a note fixed (reply shown to them);
                                                                --skip <stop> --why "..." [--score 93]: not asked at
                                                                this video's level; --level <level> changes it
    python make_video.py cleanup <name> [--yes]                 delete render leftovers (frames etc.) of a finished
                                                                video to free disk space (asks first without --yes)
    python make_video.py cleanup --all [--yes]                  the same for every finished video
    python make_video.py ideas [add|list|set|ref] ...           the ideas backlog (my-notes/ideas.json), see tools/ideas.py
    python make_video.py ideas still <id> | --all               a pitch's first-frame still (tools/idea_stills.py)
    python make_video.py ideas make <id> [name]                 Make this: start the video from an idea
    python make_video.py ideas spark "text" | ideas sparks      the Sparks inbox: half-thoughts (my-notes/sparks.json)
    python make_video.py ideas link <id> <kind> <id> | ideas links   links between ideas: grew, riff, rule, setting, note
    python make_video.py thumbnail <name> [--at 12.4 | --auto] [--text "The BIG Day"]
                                          [--pos auto|top|middle|bottom] [--accent yellow|red|...] [--zoom auto|1]
                                          [--sheet]
                                                                a caption-free frame, zoomed onto the characters, +
                                                                a big outlined title -> thumbnail.jpg (--auto: pick
                                                                the best frame; --sheet: the 12 best, ranked)
    python make_video.py srt <name>                             captions.srt: every spoken word with its timing, to
                                                                upload in YouTube Studio > Subtitles so search can
                                                                read the story (also written after final; tools/srt.py)
    python make_video.py demo [--final]                         make the built-in test video (checks everything works)
    python make_video.py post <name>                            redo grade / captions / sound mix only
    python make_video.py dub <name>_es [--voice <id>]           translated copy of a finished clip: needs
                                                                beats_es.json (one line per source beat); voice from
                                                                audio/vo_raw.*, else made with --voice (e.g.
                                                                es-MX-JorgeNeural; settings.json is not changed) or the
                                                                voice in settings.json; needs  python setup_check.py
                                                                --dub  once; reuses the source staging + music; then
                                                                check + final as usual

    Any command + --no-log                                      writes nothing to the video's work log (worklog.jsonl,
                                                                which progress and the streak read): for tests and
                                                                agents checking a real clip. TSE_NO_LOG=1 in the
                                                                environment does the same; clips named zz_* are
                                                                never logged (tools/worklog.py)

Files in bounce/clips/<name>/: script.txt, plan.json (staging, see bounce/tools/plan_story.py), story.py (generated
stub; a hand-written story.py also works), audio/vo_raw.*, audio/music.wav (instrumental), timings.json, out.mp4.
Full rules: bounce/STORY_PIPELINE.md.
"""
import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(ROOT, "bounce")
CLIPS = os.path.join(B, "clips")
STUB = '''import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import plan_story  # noqa: E402
FPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))
'''


def clip_dir(name):
    """bounce/clips/<name>, for a plain name only: lowercase letters, digits, _ and -, not a name Windows reserves,
    and not a symbolic link, so nothing is read or written outside bounce/clips (idea from fejelude's fork)."""
    import safe_paths
    try:
        return safe_paths.clip_dir(name, CLIPS)
    except ValueError as e:
        sys.exit(str(e))


def cmd_new(a):
    d = clip_dir(a.name)
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    text = a.text or (open(a.script, encoding="utf8").read() if a.script else "")
    text = re.sub(r"\s+", " ", text).strip()
    if text:
        open(os.path.join(d, "script.txt"), "w", encoding="utf8").write(text)
    if not os.path.exists(os.path.join(d, "story.py")):
        open(os.path.join(d, "story.py"), "w").write(STUB)
    pp = os.path.join(d, "plan.json")
    if text and not os.path.exists(pp):
        # skeleton: one beat per sentence, to be staged (set, place, do) by the assistant
        sents = re.findall(r"[^.!?]+[.!?\"]*", text)
        beats = [dict(text=s.strip(), set="baseplate", place={}, do=[]) for s in sents if s.strip()]
        json.dump(dict(cast={}, beats=beats), open(pp, "w", encoding="utf8"), indent=2)
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import review                            # approvals/notes given on the dashboard before this folder existed
    n = review.adopt(d, os.path.join(ROOT, "Project", a.name))
    if n:
        print("brought over %d approval(s)/note(s) from Project/%s/review.json" % (n, a.name))
    if a.level or "level" not in review.load(d):     # the video keeps this level's stops (#41), whatever comes later
        import settings
        lv = a.level or settings.level()
        review.set_level(d, lv)
        print("made at the %s level: %s" % (lv, ", ".join(s["stage"] for s in settings.stops(lv) if not s.get("with"))))
    print("ready:", d)
    print("next: stage plan.json (sets, places, actions), then: python make_video.py voice", a.name,
          "   (or put your own recording at audio/vo_raw.mp3 first)")


def make_voice(d, provider=None, voice=None, lang=None):
    sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
    import make_voice as MV
    MV.make(d, provider, voice, lang=lang)
    return True


def cmd_voice(a):
    d = clip_dir(a.name)
    if not os.path.exists(os.path.join(d, "script.txt")):
        sys.exit("no script.txt in %s yet: run  python make_video.py new %s --script your_script.txt" % (d, a.name))
    if a.fit or a.words:                 # a new voice fitted to the staged word times (kimcm86's fork)
        if a.redo or a.target is not None:
            sys.exit("voice --fit keeps the video's timing: leave out --redo / --target")
        sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
        import fit_voice
        fit_voice.fit(d, only=a.words)
        return
    for f in glob.glob(os.path.join(d, "audio", "vo_raw.*")):
        if os.path.getsize(f) < 2000:    # an earlier failed voice try leaves an empty or half file: drop it
                                         # (no real recording is under 2 KB; torreslarry242-spec's fork)
            os.remove(f)
    have = glob.glob(os.path.join(d, "audio", "vo_raw.*"))
    fresh = not have or a.redo
    if fresh:
        make_voice(d)
    # no --target on a take that is already prepped: keep its speed (re-aligning must not change the video's length)
    target = a.target if a.target is not None else (
        "keep" if not fresh and os.path.exists(os.path.join(d, "timings.json")) else 89.0)
    subprocess.run([sys.executable, os.path.join(B, "tools", "vo_prep.py"), d, os.path.join(d, "script.txt"),
                    str(target)], check=True)


def cmd_dub(a):
    d = clip_dir(a.name)
    cfg = glob.glob(os.path.join(d, "beats_*.json"))
    if not cfg:
        sys.exit("write " + os.path.join(d, "beats_es.json") + " first (see bounce/tools/dub.py)")
    c = json.load(open(cfg[0], encoding="utf8"))
    open(os.path.join(d, "script.txt"), "w", encoding="utf8").write(" ".join(c["beats"]))
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
    import make_voice as MV
    lang = str(c.get("lang") or "")
    # the dub's voice: --voice, else the one saved in beats_<lang>.json (the dashboard's Dub box), else Settings
    old = c.get("voice") if isinstance(c.get("voice"), dict) else {}
    if a.voice:
        want = dict(provider=a.provider or MV.guess_provider(a.voice), voice=a.voice.split(" ")[0])
    elif a.provider:
        sys.exit("dub --provider goes with --voice <id> (e.g. --voice es-MX-JorgeNeural)")
    else:
        want = old
    have = glob.glob(os.path.join(d, "audio", "vo_raw.*"))
    if have and want and want != old:            # a new voice picked: the old take goes to voice_prev/ first
        import shutil
        keep = os.path.join(d, "voice_prev")
        os.makedirs(keep, exist_ok=True)
        for f in have + [os.path.join(d, "audio", "vo.wav"), os.path.join(d, "timings.json")]:
            if os.path.exists(f):
                shutil.copy2(f, os.path.join(keep, os.path.basename(f)))
        for f in have:
            os.remove(f)
        print("new voice %s (%s): the old one is copied to voice_prev/" % (want["voice"], want["provider"]))
        have = []
    if want != old:
        c["voice"] = want
        with open(cfg[0] + ".tmp", "w", encoding="utf8") as f:
            json.dump(c, f, ensure_ascii=False, indent=1)
        os.replace(cfg[0] + ".tmp", cfg[0])
    if not have:
        if not want:
            vc = MV.settings.load()["voice"]
            p = vc.get("provider", "edge")
            v = str(vc.get(p + "_voice") or MV.DEFAULT_VOICE.get(p)).split(" ")[0]
            if MV.voice_lang(p, v) not in (lang, "*", None):
                print("note: the Settings voice %s speaks '%s', not '%s': pick one with  --voice <id>  (e.g. %s)"
                      % (v, MV.voice_lang(p, v), lang, MV.DUB_VOICES["edge"].get(lang, "python -m edge_tts "
                                                                                     "--list-voices")))
        make_voice(d, want.get("provider"), want.get("voice"), lang=lang)
    subprocess.run([sys.executable, os.path.join(B, "tools", "dub.py"), d], check=True)


def _story(d):
    sys.path.insert(0, os.path.join(B, "tools"))
    import plan_story
    return plan_story.load_clip(d)                  # plan.json read directly; no code from the clip folder runs


def _prop_xyz(path, t):
    """Position of a moving prop at time t from its path [(t, x, y, yaw[, z]), ...] (clamped at the ends)."""
    keys = sorted(path, key=lambda k: k[0])
    pt = lambda k: (k[1], k[2], k[4] if len(k) > 4 else 0.0)
    if t <= keys[0][0]:
        return pt(keys[0])
    for k0, k1 in zip(keys, keys[1:]):
        if t <= k1[0]:
            u = (t - k0[0]) / max(1e-6, k1[0] - k0[0])
            return tuple(a + (b - a) * u for a, b in zip(pt(k0), pt(k1)))
    return pt(keys[-1])


def _hook_action(S, secs=1.0, fps=24):
    """Does something big happen in the hook's first second? Any of: a person moves 2.5+ studs (run, fall, launch,
    crowd surge; measured as the farthest point from where they started, so a fall-and-bounce counts), a moving
    prop travels 2.5+ studs (crash, thrown object, vehicle), or a body visibly changes size (girth or buff 0.3+)."""
    fr = S.bake(fps)["frames"][:int(secs * fps)]
    people = size = 0.0
    for n in fr[0]["actors"]:
        a0 = fr[0]["actors"][n]
        p0, g0, b0 = a0["loc"], a0.get("girth", 0.0), a0.get("buff", 0.0)
        for f in fr:
            people = max(people, math.dist(p0, f["actors"][n]["loc"]))
            size = max(size, abs(f["actors"][n].get("girth", 0.0) - g0), abs(f["actors"][n].get("buff", 0.0) - b0))
    props = 0.0
    for p in S.props:
        if p.get("path") and len(p["path"]) > 1:
            q0 = _prop_xyz(p["path"], 0.0)
            props = max(props, max(math.dist(q0, _prop_xyz(p["path"], j / fps)) for j in range(len(fr))))
    ok = people >= 2.5 or props >= 2.5 or size >= 0.3
    return ok, "people move max %.1f studs, props %.1f, size change %.2f" % (people, props, size)


def cmd_check(a):
    """Build every beat without rendering. Problems: collisions, a hook with no motion in its first second,
    shots longer than 3 s, unknown or missing sets."""
    d = clip_dir(a.name)
    sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
    import setinfo
    st = _story(d)
    bad = 0
    sys.path.insert(0, os.path.join(B, "tools"))
    import set_geo                          # set dressing for the shot check: measured once per set (Blender)
    for sn in sorted({seg[3] for seg in st.SEGMENTS}):
        set_geo.build(sn)
    pp = os.path.join(d, "plan.json")
    if os.path.exists(pp):                  # a look that adds set pieces (v2, overgrown...) is measured on its own (#95)
        import setlooks
        for sn, lks in setlooks.beat_looks(json.load(open(pp, encoding="utf8"))).items():
            done = set()
            for lk in lks:
                dr, slug = set_geo.look_dressing(sn, lk)
                if slug and slug not in done:
                    done.add(slug)
                    set_geo.build(sn, look=dr)
    if os.path.exists(pp):                  # the picture shows what the line says (house rule)
        sys.path.insert(0, os.path.join(B, "tools"))
        import picture_check
        for i, missing, waived, warn in picture_check.check_plan(json.load(open(pp, encoding="utf8"))):
            for word, need in missing:
                bad += 1
                print("beat %2d PICTURE: the line says %r but the beat stages none of: %s" % (i, word, need))
            for word, why in waived:
                print("beat %2d picture waiver %r: %s   <- show the user" % (i, word, why))
            for x in warn:
                print("beat %2d picture warning: %s" % (i, x))
        for i, b in enumerate(json.load(open(pp, encoding="utf8"))["beats"]):   # never a silent baseplate (idea
            if not b.get("set"):                                                  # from Taher640's fork)
                bad += 1
                print("beat %2d NO SET: give it a \"set\" (the place the line happens; \"baseplate\" if you really "
                      "mean the plain test world)" % i)
    prev_view = None                         # (set, last camera view) of the beat before: a jump cut across beats
    scenes = []                              # every built beat, for the continuity check after the loop
    for i, seg in enumerate(st.SEGMENTS):
        name, t0, t1, set_name = seg[:4]
        os.environ["SEG"] = str(i)
        S = st.build(i)
        scenes.append(S)
        msgs = []
        import shot_check
        warns = shot_check.angle_repeats(S)          # warnings only (blackkingdom204-eng's fork camera rule)
        warns += shot_check.body_cuts(S)             # a bystander half out of the frame (seiussfy3's CUT rule; a
        #                                              lead half out is a problem, from shot_check.check below)
        cuts_ = sorted(S.cuts, key=lambda c: c[0])
        if cuts_:
            first = shot_check.cam_view(cuts_[0][1], 0.05)
            if prev_view and prev_view[0] == set_name:
                why = shot_check.same_angle(prev_view[1], first)
                if why:
                    warns.append("the cut into this beat goes to nearly the same angle as the last shot (%s): change "
                                 "the side, height or size" % why)
            prev_view = (set_name, shot_check.cam_view(cuts_[-1][1], max(cuts_[-1][0], S.duration - 0.05)))
        if set_name.replace("_night", "") not in setinfo.SETS and set_name not in setinfo.SETS:
            msgs.append("unknown set %r: build it (render/setlib) first" % set_name)
        for t, x, y, ov in S.collisions():
            msgs.append("bodies overlap: %s + %s at %.2fs (%.2f studs)" % (x, y, t, ov))
        import shot_check                     # camera + extras/creature checks (OLD_VIDEO_ISSUES.md 10-18)
        msgs += shot_check.check(S)
        msgs += ["FX: " + m for m in getattr(S, "fx_problems", [])]      # screen effects (core/fx.py)
        cuts = sorted([c[0] for c in S.cuts] + [S.duration])
        for c0, c1 in zip(cuts, cuts[1:]):
            if c1 - c0 > 3.05:
                msgs.append("shot %.1f-%.1fs is %.1fs long (max 3 s)" % (c0, c1, c1 - c0))
        if i == 0:
            ok, what = _hook_action(S)
            if not ok:
                msgs.append("HOOK: nothing big happens in the first second (%s): stage this premise's own action "
                            "at w0 (a fall, crowd surge, crash, prop flying in, growing...)" % what)
        print("beat %2d %-14s %5.2f-%5.2f %-16s %s" % (i, name, t0, t1, set_name, "ok" if not msgs else ""))
        for m in msgs:
            print("    - " + m)
        for m in warns:
            print("    ~ %s: %s" % ("frame" if " CUT: " in m else "angle", m))
        import plan_nudge                     # people lined up with a shot's camera (fix: make_video.py nudge)
        for h in shot_check.lined_up(S):
            print("    ~ marks: %s (python make_video.py nudge %s)" % (plan_nudge.describe(None, 0.0, h), a.name))
        bad += len(msgs)
    pace = _cut_pace(scenes)
    if pace:
        print("\n    ~ pace: " + pace)
    try:
        for m in _music_warns(st, scenes, d):
            print("    ~ music: " + m)
    except ValueError as e:                  # a beat "music" that can't be read (#99): counted, like a bad set
        print("    - music: %s" % e)
        bad += 1
    if getattr(a, "continuity", False) and os.path.exists(pp) and scenes:   # --continuity: across the cuts
        import continuity_check
        beats = json.load(open(pp, encoding="utf8"))["beats"]
        if len(beats) == len(scenes):
            cw = continuity_check.check(beats, scenes)
            if cw:
                print("\ncontinuity (warnings, not counted; \"cut_ok\": \"why\" on the later beat silences a cut):")
                for m in cw:
                    print("    ~ continuity: " + m)
    if getattr(a, "through", False):          # --through: build each beat in Blender and look for things going
        import clip_check                     # through the floor, walls, props or each other (ypv6wbr4mt-a11y's fork)
        print("\nthings going through things (Blender, some seconds a beat):")
        bad += clip_check.run(d, jobs=min(4, os.cpu_count() or 2))
    print("\n%d problem(s)" % bad)
    _log(d, "check", problems=bad, by=getattr(a, "check_by", "you"), through=bool(getattr(a, "through", False)),
         plan=_plan_hash(d))
    return bad


CUTS_PER_MIN = 70          # the 20 most-viewed Roblox-look Shorts: median shot 1.40 s (~43 cuts a minute)


def _cut_pace(scenes):
    """A warning (not counted) when the video cuts faster than CUTS_PER_MIN, else "" (#2)."""
    dur = sum(S.duration for S in scenes)
    n = sum(max(1, len(S.cuts)) for S in scenes)
    if dur < 10 or n / dur * 60 <= CUTS_PER_MIN:
        return ""
    return ("%d shots in %.0f s is %.0f cuts a minute, a shot every %.2f s: the most-viewed Shorts hold a shot "
            "about 1.4 s (0.8-2 s). Let some shots run over two or three lines" % (n, dur, n / dur * 60, dur / n))


MUSIC_GAP = 3.0            # s: music changes closer than this read as a glitch, not a turn in the story (#99)


def _music_changes(st, d):
    """Beat "music" changes (#99) as [(beat, whole-video seconds, choice, fade)]: plan_story.music_changes(), the
    times story_render writes to music.json, with the beat each lands in."""
    import plan_story
    starts = [s[1] for s in st.SEGMENTS]
    return [(max([k for k, s in enumerate(starts) if s <= t + 1 / st.FPS] or [0]), t, to, f)
            for t, to, f, _ in plan_story.music_changes(d)]


def _music_warns(st, scenes, d):
    """Warnings (not counted): a music change in the middle of a spoken word (move it to the gap before), or two
    changes closer than MUSIC_GAP. The list of changes itself is printed as the first line."""
    if not os.path.exists(os.path.join(d, "plan.json")):
        return []
    ch = _music_changes(st, d)
    if not ch:
        return []
    out = ["changes " + ", ".join("in beat %d at %.1fs to %s%s" % (i, t, to, " (hard cut)" if not f else "")
                                  for i, t, to, f in ch)]
    try:
        tm = json.load(open(os.path.join(d, "timings.json"), encoding="utf8"))
        words = list(zip(tm["words"], tm["times"]))
    except (OSError, ValueError, KeyError):
        words = []
    for i, t, to, f in ch:
        w = next(((k, wd) for k, (wd, (a, b)) in enumerate(words) if a + 0.03 < t < b - 0.03), None)
        if w:
            out.append("beat %d: the change to %s at %.2fs lands inside the word %r: move it to the gap before it "
                       "(\"at\": a time just before the word)" % (i, to, t, w[1]))
    for (i0, t0, _, _), (i1, t1, to, _) in zip(ch, ch[1:]):
        if t1 - t0 < MUSIC_GAP:
            out.append("beat %d: the change to %s comes %.1fs after the one before (beat %d): under %.0fs sounds like a "
                       "glitch" % (i1, to, t1 - t0, i0, MUSIC_GAP))
    return out


def _plan_hash(clip):
    """A short hash of plan.json's contents (read as JSON, so spacing and key order don't count): the work log's
    "plan version", so a check that passes the first time is counted once per version, not per rerun."""
    import hashlib
    try:
        with open(os.path.join(clip, "plan.json"), encoding="utf-8-sig") as f:
            plan = json.load(f)
    except (OSError, ValueError):
        return None
    return hashlib.sha1(json.dumps(plan, sort_keys=True, separators=(",", ":")).encode("utf8")).hexdigest()[:12]


def no_log_switch(argv):
    """--no-log, on any command: sets TSE_NO_LOG=1 (read by tools/worklog.py record(), so this process and every
    command it starts, renders and scriptcheck included, leave the work log alone) and returns argv without it."""
    if "--no-log" not in argv:
        return list(argv)
    os.environ["TSE_NO_LOG"] = "1"
    return [x for x in argv if x != "--no-log"]


def _log(clip, event, **fields):
    """One line in the clip's work log (tools/worklog.py: clean-work facts for progress.py). Never fails. Writes
    nothing with --no-log / TSE_NO_LOG, or for a zz_ clip (worklog.enabled())."""
    try:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import worklog
        worklog.record(clip, event, **fields)
    except Exception:
        pass


def _render(a, extra):
    d = clip_dir(a.name)
    if "--only-post" not in extra and not getattr(a, "force", False):   # the same audit as `check`, every time:
        a.check_by = "render"                # the work log: this check ran before a render (it can block it)
        print("checking the staging before drawing (make_video.py check %s)..." % a.name)   # a video never renders
        bad = cmd_check(a)                                                                 # with problems check
        if bad:                                                                            # would show (idea from
            print("\nNOT RENDERING: check found %d problem(s) (above). Fix them, or add --force to render anyway."
                  % bad)                                                                   # Taher640's fork)
            sys.exit(2)
    out = os.path.join(d, "out.mp4")
    if os.path.exists(out):                  # keep the last version for the dashboard's before/after
        import shutil
        shutil.copy2(out, os.path.join(d, "out_prev.mp4"))
    if getattr(a, "fresh", False):          # re-render every beat, even unchanged ones (skips the render cache)
        extra = extra + ["--fresh"]
    if getattr(a, "music_db", None) is not None:   # else plan.json / settings.json "music_db" (story_render.py)
        extra = extra + ["--music-db", str(a.music_db)]
    if getattr(a, "loudness", None):               # else plan.json / settings.json "loudness" (story_render.py)
        extra = extra + ["--loudness", a.loudness]
    subprocess.run([sys.executable, os.path.join(B, "tools", "story_render.py"), d] + extra, check=True)


def _verify(name, preview=False):
    """tools/verify.py on the clip's out.mp4: prints the result, returns the number of problems."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import verify
    n = verify.report(clip_dir(name), preview)
    _log(clip_dir(name), "verify", problems=n, preview=bool(preview))
    return n


def _srt(name, quiet=True):
    """tools/srt.py: <clip>/captions.srt, the spoken words with timing for YouTube Studio > Subtitles. Returns its
    path; quiet (after final) never stops the command over it."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import srt
    try:
        return srt.write(clip_dir(name))
    except (OSError, ValueError, KeyError, IndexError) as e:
        if quiet:
            print("(no captions file: %s)" % e)
            return ""
        sys.exit("no captions file: %s (make the voice first: python make_video.py voice %s)" % (e, name))


def cmd_demo(a):
    """The test video: copies examples/demo into bounce/clips/demo, then voice, check and a quick render."""
    import shutil
    d = clip_dir("demo")
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    for f in ("script.txt", "plan.json"):
        shutil.copy(os.path.join(ROOT, "examples", "demo", f), os.path.join(d, f))
    if not os.path.exists(os.path.join(d, "story.py")):
        open(os.path.join(d, "story.py"), "w").write(STUB)
    a.name, a.target, a.redo = "demo", 15.0, False
    print("1/3 making the voice...")
    cmd_voice(a)
    print("2/3 checking the staging...")
    cmd_check(a)
    print("3/3 drawing the video (about 1-5 minutes)...")
    if a.final:
        _render(a, ["--res", "1080x1920", "--samples", "24", "--quality", "final", "--jobs", a.jobs])
    else:
        _render(a, ["--res", "540x960", "--samples", "8", "--jobs", a.jobs])
    print()
    print("YOUR TEST VIDEO IS READY: " + os.path.join(d, "out.mp4"))


def cmd_cast():
    """Every character you can put in a video (assets/avatars_classic/<name>)."""
    base = os.path.join(ROOT, "assets", "avatars_classic")
    names = sorted(n for n in os.listdir(base) if os.path.exists(os.path.join(base, n, "avatar.json")))
    roles, base = {}, {}
    for n in names:
        spec = os.path.join(ROOT, "avatars_classic", n + ".json")
        if os.path.exists(spec):
            s = json.load(open(spec, encoding="utf8"))
            roles[n] = s.get("role", "")
            if s.get("variant_of") in names:
                base[n] = s["variant_of"]
    print("%d characters (picture of all of them: assets/cast_lineup.jpg; after adding characters: python tools/cast_picture.py):" % len(names))
    for n in names:
        if n in base:
            continue                                  # listed under the character it's a version of
        print("  %-15s %s" % (n, roles.get(n, "")))
        for v in sorted(v for v, b in base.items() if b == n):
            print("    - %-15s %s" % (v, roles.get(v, "")))


def _lab_or_exit(feature):
    """A command whose Labs feature (#107, settings.py LABS) is off stops here and says how to turn it on."""
    sys.path.insert(0, ROOT)
    import settings
    if not settings.lab(feature):
        sys.exit(settings.off_text(feature))


def main():
    sys.argv = no_log_switch(sys.argv)                     # --no-log works on every command (#83)
    sys.path.insert(0, ROOT)
    import settings
    settings.seed_notes()                                  # blank ledger, channel stats... when missing (gitignored)
    if len(sys.argv) > 1 and sys.argv[1] == "ideas":       # its own little command line (tools/ideas.py)
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import ideas
        return ideas.main(sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] == "progress":    # Golden Lantern: tools/progress.py
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import progress
        sys.exit(progress.cli(sys.argv[2:]))
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["new", "voice", "check", "checkall", "draft", "preview", "final", "post", "dub",
                                    "cast", "demo", "dashboard", "previews", "review", "cleanup", "ideas", "thumbnail",
                                    "verify", "scriptcheck", "pacing", "punchup", "fewercuts", "nudge", "angles", "compare",
                                    "srt", "update"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--script")
    ap.add_argument("--text")
    ap.add_argument("--target", type=float, default=None,
                    help="voice length to speed up to (s); default 89 for a new voice, the same speed for an old one. "
                         "fewercuts: the average shot to aim for (s, default 1.4)")
    ap.add_argument("--jobs", default=None)
    ap.add_argument("--redo", action="store_true", help="voice: make a new voice even if one exists")
    ap.add_argument("--fit", action="store_true", help="voice: a new voice for a staged / drawn video, every sentence "
                    "fitted to the old word times so nothing on screen moves (audio_tools/fit_voice.py); then post")
    ap.add_argument("--words", nargs="+", default=(), metavar="WORD",
                    help="voice --fit: only the sentences with these words (a name said wrong, one flat line)")
    ap.add_argument("--voice", help="dub: the voice that reads the dub (a voice id that speaks its language, e.g. "
                                    "es-MX-JorgeNeural); kept in beats_<lang>.json. Default: the one saved there, "
                                    "else the Settings voice")
    ap.add_argument("--provider", choices=("edge", "kokoro", "elevenlabs"),
                    help="dub --voice: whose voice it is (guessed from the id when left out)")
    ap.add_argument("--final", action="store_true", help="demo: full quality 1080x1920")
    ap.add_argument("--fresh", action="store_true", help="preview / final: re-render every beat, even the ones that "
                    "did not change since the last render")
    ap.add_argument("--fast", action="store_true", help="final: 1080x1920 with the preview lighting (much faster "
                                                        "without a GPU, looks nearly the same)")
    ap.add_argument("--music-db", help="preview / final: music level under the voice in dB (default 21), or \"off\" "
                                       "for no music. Also plan.json / settings.json \"music_db\"")
    ap.add_argument("--loudness", choices=("standard", "dynamic"),
                    help="preview / final / post: standard (default, compressed and even) or dynamic (two-pass, keeps "
                         "whispers quiet and shouts loud). Also plan.json / settings.json \"loudness\"")
    ap.add_argument("--preview", action="store_true", help="verify: the file is a 540x960 preview")
    ap.add_argument("--port", type=int, default=8765, help="dashboard: port")
    ap.add_argument("--no-open", action="store_true", help="dashboard: don't open the browser")
    ap.add_argument("--lan", action="store_true", help="dashboard: also listen on the home network (phone testing)")
    ap.add_argument("--only", choices=["characters", "models", "sets", "props", "creatures", "poses"],
                    help="previews: one kind only")
    ap.add_argument("--clear", action="store_true", help="previews: delete every drawn picture to free space "
                                                         "(lists them; --yes deletes)")
    ap.add_argument("--force", action="store_true", help="preview / final: render even when check finds problems; "
                                                         "previews: redraw everything")
    ap.add_argument("--through", action="store_true", help="check: also build every beat in Blender and look for "
                    "body parts, held items, creatures or moving props going through the floor, walls, props or each "
                    "other (slower; plan beat \"touch_ok\": {\"kai~nia\": \"they hug\"} allows contact on purpose)")
    ap.add_argument("--continuity", action="store_true", help="check: also warn about jumps across the cuts in " 
                    "the same place (teleports, sitting/standing, held items, someone back from nowhere)")
    ap.add_argument("--done", type=int, help="review: mark this note id fixed")
    ap.add_argument("--reply", help="review: short reply shown to the user with --done")
    ap.add_argument("--all", action="store_true", help="review: include notes already done; "
                                                       "cleanup: every finished video")
    ap.add_argument("--approve", help="review: record the user's chat approval of a stop on the dashboard "
                                      "(preprod, voice, cast, sets, storyboard, final)")
    ap.add_argument("--skip", help="review: a stop not asked at this video's level (#41, settings.py stops): shown as "
                                   "checked for the user (with --why and the reviewer's --score)")
    ap.add_argument("--unskip", help="review: ask the user for a skipped stop after all")
    ap.add_argument("--why", help="review --skip: why it wasn't asked (\"nothing new was built\")")
    ap.add_argument("--score", type=int, help="review --skip: the reviewer's score")
    ap.add_argument("--level", choices=["beginner", "intermediate", "advanced"],
                    help="new: the level to make it at (default: settings.json's); review: change it")
    ap.add_argument("--yes", action="store_true", help="cleanup, previews --clear: really delete; "
                    "update: consent to update (backs up first)")
    ap.add_argument("--save", action="store_true", help="checkall: record the current state as the new baseline")
    ap.add_argument("--at", type=float, help="thumbnail: time in seconds of the frame to use")
    ap.add_argument("--pos", choices=["auto", "top", "middle", "bottom"], help="thumbnail: where the title goes")
    ap.add_argument("--auto", action="store_true", help="thumbnail: pick the best frame (ignores the saved time)")
    ap.add_argument("--zoom", help="thumbnail: auto (default) or a number, 1 = no zoom")
    ap.add_argument("--accent", help="thumbnail: colour of the ALL-CAPS word (yellow, red, green, cyan, pink, "
                                     "orange, white)")
    ap.add_argument("--sheet", action="store_true", help="thumbnail: make a sheet of candidate frames instead")

    ap.add_argument("--check", action="store_true", help="update: only show what's new (no backup, no update)")
    ap.add_argument("--source", choices=["main", "release"], default="main",
                    help="update (zip installs): main = latest main snapshot (default), release = latest release tag")
    ap.add_argument("--no-sheet", action="store_true", help="pacing: numbers only, no pacing.jpg")
    ap.add_argument("--max", type=float, default=None, help="punchup: split shots holding longer than this (s, "
                                                            "default 2.0); fewercuts: the longest merged shot (2.8)")
    ap.add_argument("--faces", action="store_true", help="punchup: a stronger face (+ a pose) on new close-ups")
    ap.add_argument("--apply", action="store_true", help="punchup / fewercuts / nudge / angles: write plan.json (else it only "
                                                         "shows what it would do; the old plan is kept as "
                                                         "plan.prev.json)")
    ap.add_argument("--two-shots", action="store_true", help="fewercuts: a speaker + reactor pair may become one shot "
                                                             "of both")
    ap.add_argument("--json", action="store_true", help="fewercuts / angles: print the report as JSON (the dashboard)")
    ap.add_argument("--beats", default=None, help="compare: one beat (3) or a run of them (0-5)")
    ap.add_argument("--a", default="{}", help="compare: side A's plan.json changes as JSON ({} = as it is)")
    ap.add_argument("--b", default='{"camera": "measured"}', help="compare: side B's plan.json changes as JSON")
    ap.add_argument("--keep", action="store_true", help="compare: keep the two throwaway copies")
    ap.add_argument("--no-log", action="store_true", help="any command: don't write the video's work log "
                    "(worklog.jsonl, read by progress and the streak); for tests and agents. Same as TSE_NO_LOG=1")
    a = ap.parse_args()
    if a.cmd == "cast":
        return cmd_cast()
    if a.cmd == "previews":
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import asset_previews
        if a.clear:
            return asset_previews.clear_cli(a.yes)
        sys.exit(0 if asset_previews.run(a.only, a.force) else 1)
    if a.cmd == "checkall":
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import checkall
        sys.exit(checkall.cli(a.save))
    if a.cmd == "dashboard":
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import dashboard
        return dashboard.serve(a.port, not a.no_open, a.lan)
    if a.jobs is None:
        sys.path.insert(0, ROOT)
        import settings
        a.jobs = str(settings.load().get("render_jobs", 3))
    if a.cmd == "compare":
        sys.path.insert(0, os.path.join(B, "tools"))
        import compare_looks
        if not a.beats:
            sys.exit("compare needs --beats: one beat (3) or a run of them (0-5)")
        try:
            compare_looks.run(clip_dir(a.name), a.beats, a.a, a.b, jobs=int(a.jobs), keep=a.keep)
        except (ValueError, FileNotFoundError, RuntimeError) as e:
            sys.exit(str(e))
        return
    if a.cmd == "demo":
        return cmd_demo(a)
    if a.cmd == "update":
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import update_engine as UE
        # --check: never fetches or changes anything. default (no --yes): fetch + show, then stop.
        fetch = not a.check
        st = UE.status(fetch=fetch, source=a.source)
        print("Engine folder: " + st["root"])
        if st.get("commit"):
            print("This copy: %s%s" % (st["commit"], (" (" + st["date"] + ")") if st.get("date") else ""))
        if st.get("latest_note"):
            print("Latest release notes: " + st["latest_note"])
        if st["git"]:
            if st.get("upstream"):
                behind, ahead = st.get("behind", 0), st.get("ahead", 0)
                if behind:
                    print("Updates waiting: %d new commit(s) on %s." % (behind, st["upstream"]))
                elif st.get("fetch", {}).get("ran") and st.get("fetch", {}).get("ok"):
                    print("Already up to date with %s." % st["upstream"])
                elif not st.get("fetch", {}).get("ran"):
                    print("Upstream: %s (run with --check/--yes to refresh; this run did not fetch)." % st["upstream"])
                if ahead:
                    print("Note: this copy is %d commit(s) ahead of upstream (local engine changes)." % ahead)
            if st.get("fetch", {}).get("ran") and not st.get("fetch", {}).get("ok"):
                print("Could not check GitHub: " + (st.get("fetch", {}).get("error") or "unknown error"))
            if st.get("error"):
                print(st["error"])
            if st.get("dirty_blocking"):
                print("Local changes to engine files (update will stop before pulling):")
                for d in st["dirty_blocking"][:20]:
                    print("  " + d["status"] + " " + d["path"])
            if st.get("commits"):
                print("\nWhat's new:")
                for c in st["commits"][:20]:
                    print("  - %s %s" % (c["commit"], c["subject"]))
                if len(st["commits"]) > 20:
                    print("  ... and %d more" % (len(st["commits"]) - 20))
        else:
            guide = UE.zip_update_guide()
            label = "latest release tag" if a.source == "release" else "latest main snapshot"
            fch = st.get("fetch", {})
            tgt = st.get("upstream") or a.source
            can = bool(st.get("can_pull") or st.get("behind", 0) > 0)
            print("Target source: " + label + (" (" + st["upstream"] + ")" if st.get("upstream") else ""))
            if fch.get("ran"):
                if not fch.get("ok"):
                    print("Could not check GitHub: " + (fch.get("error") or st.get("error") or "unknown error"))
                    print("Nothing was changed.")
                elif st.get("error"):
                    print(st["error"])
                elif can:
                    print("An update is available from " + tgt + ".")
                else:
                    print("Already up to date for this target (" + tgt + ").")
                if fch.get("ok") and not st.get("error") and can and not st.get("commit"):
                    print("Note: this zip install does not record its version yet, so I can't tell whether your "
                          "current files are older or newer than the target. Updating will replace engine files "
                          "with the target (keeping your protected personal files) and record the version for "
                          "future checks.")
            else:
                print("Target source: %s (offline --check: run without --check to check GitHub)." % label)
                if st.get("error"):
                    print(st["error"])
            web = st.get("web")
            print("Download: " + ((web + "/releases/latest") if a.source == "release" and web
                                  else (web or guide["download"])))
        if st.get("notes"):
            print("\nRelease notes:")
            for sec in st["notes"]:
                print("\n## " + sec["title"])
                body = sec.get("body", "").strip()
                if body:
                    lines = body.splitlines()[:40]
                    print("\n".join(lines))
                    if len(body.splitlines()) > 40:
                        print("  ... (see RELEASE_NOTES.md)")
        if a.check:
            return
        import settings
        backup_personal = settings.update_backup_enabled()
        if st["git"]:
            if not st.get("behind"):
                return
            if st.get("dirty_blocking"):
                sys.exit("Update stopped: local engine changes would conflict. Your files were not changed.")
            if not a.yes:
                print("\nThis will " + ("make a personal backup, then " if backup_personal else "skip the personal backup and ")
                      + "run: git pull --ff-only, then: python setup_check.py --fix")
                print("It will NOT touch my-notes/, settings.json, keys.env, or your videos/characters/sets.")
                print("To go ahead, run: python make_video.py update --yes")
                return
            print("\nBacking up your personal files..." if backup_personal else "\nSkipping personal backup (Settings > Updates).")
            res = UE.apply_git_update(backup_personal=backup_personal)
            if not res.get("ok"):
                if res.get("backup"):
                    print("Backup: " + res["backup"]["path"])
                sys.exit(res.get("error", "update failed"))
            if not res.get("updated"):
                print(res.get("message", "Already up to date."))
                return
            b = res["backup"]
            if b:
                print("Backup saved: %s (%d files)" % (b["path"], b["count"]))
            print("\nPulled:")
            print(res.get("pull", ""))
            fx = res.get("setup_fix", {})
            print("\nSetup check --fix: %s" % ("ok" if fx.get("ok") else "finished with issues"))
            if fx.get("output"):
                tail = "\n".join(fx["output"].splitlines()[-25:])
                print(tail)
            print("\nUpdate done. If the dashboard was open, restart it.")
            return
        else:
            if not a.yes:
                print("\nA zip update will:")
                print("  - use the " + ("latest release tag" if a.source == "release" else "latest main snapshot")
                      + " (incoming release notes are shown above first)")
                print("  - " + ("back up your personal files, and " if backup_personal else "skip the personal backup, but ")
                      + "save rollback copies of the files it replaces in bounce/out/update-backups/")
                print("  - never overwrite existing my-notes/ files, settings.json, keys.env or other key/env "
                      "files, your scripts (scripts/), videos, clips, renders or music; nothing is deleted")
                print("  - then run: python setup_check.py --fix")
                print("  - refuse automatically if switching to an older or diverged release than a marked install")
                if st.get("fetch", {}).get("ran") and not st["fetch"].get("ok"):
                    print("\nManual fallback:")
                    for i, step in enumerate(UE.zip_update_guide()["steps"], 1):
                        print("  %d. %s" % (i, step))
                print("\nTo go ahead, run: python make_video.py update --yes"
                      + (" --source release" if a.source == "release" else ""))
                return
            print("\nDownloading the update; backing up personal and replaced files..." if backup_personal
                  else "\nDownloading the update; skipping the personal backup but keeping rollback copies...")
            res = UE.apply_zip_update(source=a.source, backup_personal=backup_personal)
            if not res.get("ok"):
                if res.get("backup"):
                    print("Personal backup: " + str(res["backup"].get("path") or res["backup"]))
                if res.get("overwrite_backup"):
                    print("Overwrite backup: " + str(res["overwrite_backup"].get("path") or res["overwrite_backup"]))
                sys.exit(res.get("error") or "update failed")
            if not res.get("updated"):
                print(res.get("message") or "Already up to date.")
                return
            b = res.get("backup") or {}
            if b:
                print("Personal backup saved: %s (%s files)" % (b.get("path"), b.get("count", "?")))
            ob = res.get("overwrite_backup") or {}
            if ob:
                print("Overwrite backup saved: %s (%s files)" % (ob.get("path"), ob.get("count", "?")))
            print("Copied %s engine files (kept your existing notes, settings, keys, scripts and videos)."
                  % res.get("copied", 0))
            fx = res.get("setup_fix")
            if fx and (not fx.get("ok") or fx.get("output")):
                print("\nSetup check --fix: %s" % ("ok" if fx.get("ok") else "finished with issues"))
                if fx.get("output"):
                    print("\n".join(fx["output"].splitlines()[-25:]))
                if not fx.get("ok"):
                    print("Run python setup_check.py --fix (or python setup_check.py) to see what is left.")
            print("\nUpdate done. If the dashboard was open, restart it.")
            return
    if a.cmd == "cleanup" and a.all and not a.name:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import cleanup
        return cleanup.all_cli(CLIPS, a.yes)
    if not a.name:
        ap.error("give the video's name, e.g.  python make_video.py %s my_video" % a.cmd)
    if a.cmd == "cleanup":
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import cleanup
        return cleanup.cli(clip_dir(a.name), a.yes)
    if a.cmd == "thumbnail":
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import thumbnail
        return thumbnail.cli(clip_dir(a.name), a.name, a.at, a.text, a.pos, a.accent, a.sheet, a.auto, a.zoom)
    if a.cmd == "verify":
        sys.exit(1 if _verify(a.name, a.preview) else 0)
    if a.cmd == "scriptcheck":
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import scriptcheck
        try:
            sys.exit(1 if scriptcheck.report(a.name, a.target) else 0)
        except FileNotFoundError as e:
            sys.exit(str(e))
    if a.cmd == "pacing":
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import pacing
        try:
            pacing.report(clip_dir(a.name), sheet=not a.no_sheet)
        except FileNotFoundError as e:
            sys.exit(str(e))
        return
    if a.cmd == "srt":
        print("captions file: " + _srt(a.name, quiet=False))
        return
    if a.cmd == "punchup":
        sys.path.insert(0, os.path.join(B, "tools"))
        import plan_punchup
        d = clip_dir(a.name)
        if not os.path.exists(os.path.join(d, "plan.json")):
            sys.exit("no plan.json in %s yet: stage the video first" % d)
        try:
            plan_punchup.run(d, a.max if a.max is not None else plan_punchup.MAX_HOLD, a.faces, a.apply)
        except FileNotFoundError as e:
            sys.exit(str(e))
        return
    if a.cmd == "fewercuts":
        sys.path.insert(0, os.path.join(B, "tools"))
        import plan_fewercuts
        d = clip_dir(a.name)
        if not os.path.exists(os.path.join(d, "plan.json")):
            sys.exit("no plan.json in %s yet: stage the video first" % d)
        try:
            plan_fewercuts.run(d, a.target if a.target is not None else plan_fewercuts.TARGET,
                               a.max if a.max is not None else plan_fewercuts.MAX_HOLD, a.apply, a.json, a.two_shots)
        except FileNotFoundError as e:
            sys.exit(str(e))
        return
    if a.cmd == "nudge":
        if a.apply:                              # Labs (#107): --apply can be turned off in Settings
            _lab_or_exit("nudge_apply")
        sys.path.insert(0, os.path.join(B, "tools"))
        import plan_nudge
        d = clip_dir(a.name)
        if not os.path.exists(os.path.join(d, "plan.json")):
            sys.exit("no plan.json in %s yet: stage the video first" % d)
        try:
            plan_nudge.run(d, a.apply)
        except FileNotFoundError as e:
            sys.exit(str(e))
        return
    if a.cmd == "angles":
        if a.apply:                              # Labs (#107)
            _lab_or_exit("angles_apply")
        sys.path.insert(0, os.path.join(B, "tools"))
        import plan_angles
        d = clip_dir(a.name)
        if not os.path.exists(os.path.join(d, "plan.json")):
            sys.exit("no plan.json in %s yet: stage the video first" % d)
        try:
            plan_angles.run(d, a.apply, a.json)
        except FileNotFoundError as e:
            sys.exit(str(e))
        return
    if a.cmd == "review":
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import review
        proj = os.path.join(ROOT, "Project", a.name)
        d = clip_dir(a.name) if os.path.isdir(clip_dir(a.name)) else proj
        return review.cli(d, a.name, a.done, a.reply, a.all, a.approve, other=proj if d != proj else None,
                          set_lv=a.level, skip_stage=a.skip, why=a.why, score=a.score, unskip=a.unskip)
    if a.cmd == "new":
        cmd_new(a)
    elif a.cmd == "voice":
        cmd_voice(a)
    elif a.cmd == "check":
        if cmd_check(a):          # problems -> exit code 1, so a script or CI step can stop before rendering
            sys.exit(1)
    elif a.cmd == "draft":       # the whole video, tiny and rough: timing, cuts and captions in a minute or two
        _render(a, ["--res", "180x320", "--samples", "1", "--quality", "preview", "--jobs", a.jobs])   # (xuz24's fork)
    elif a.cmd == "preview":     # --jobs / settings.json "render_jobs" like final (was always 4; xuz24's fork)
        _render(a, ["--res", "540x960", "--samples", "8", "--jobs", a.jobs])
        subprocess.run([sys.executable, os.path.join(B, "tools", "frame_qc.py"), clip_dir(a.name)])
    elif a.cmd == "final":
        if a.fast:   # full size, preview lighting (blender_render.py: 1 shadow ray, no raytraced GI, half shadow res)
            _render(a, ["--res", "1080x1920", "--samples", "12", "--quality", "preview", "--jobs", a.jobs])
        else:
            _render(a, ["--res", "1080x1920", "--samples", "24", "--quality", "final", "--jobs", a.jobs])
        print()
        sp = _srt(a.name)                  # the captions file for YouTube Studio > Subtitles (tools/srt.py)
        if sp:
            print("captions file for YouTube: " + sp)
        if _verify(a.name):
            sys.exit(1)
    elif a.cmd == "dub":
        cmd_dub(a)
    elif a.cmd == "post":
        _render(a, ["--only-post"])


if __name__ == "__main__":
    main()
