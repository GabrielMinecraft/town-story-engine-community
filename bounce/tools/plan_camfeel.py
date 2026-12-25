"""Calmer, more varied camera for a staged plan.json. From risstxx8-hue's fork (2026-12-13).

    python bounce/tools/plan_camfeel.py bounce/clips/<clip> [--mingap 1.0]

Measured on a popular story Short: a cut every ~1.2 s (median shot), and the camera mixes slow sideways glides
(~45 %), still shots (~30 %) and gentle push-ins (~25 %, about 0.07 % zoom per frame), where our plans push in on
almost every shot. This tool:
  1. drops shots that start less than --mingap seconds after the previous one in the same beat (beat 0 keeps
     its cuts so the hook still moves),
  2. gives every shot a move from a repeating mix: glide / hold / push / glide / hold / glide / push,
  3. removes "punch" zooms outside the hook.
Tracking shots ("track") and exact cameras ("cam") are left as they are.
A backup of the plan is written to plan_before_camfeel.json the first time, and every run starts from it.
Uses the shot keys "drift", "orbit", "orbit_drift" and "pan" (plan_story passes them to camera/shots.py).
"""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan_story  # noqa: E402

GLIDE = 0.22          # deg per frame of slow orbit around the subject (reads as a sideways glide)
MIX = ["glide", "hold", "push", "glide", "hold", "glide", "push"]


def feel(kind, sign):
    if kind == "glide":
        return {"move": "hold", "orbit": 4 * sign, "orbit_drift": GLIDE * sign}
    if kind == "hold":
        return {"move": "hold", "drift": 0.03}
    return {"move": "push", "amount": 0.08, "drift": 0.09}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--mingap", type=float, default=1.0)
    a = ap.parse_args()
    pj = os.path.join(a.clip, "plan.json")
    bk = os.path.join(a.clip, "plan_before_camfeel.json")
    if not os.path.exists(bk):
        shutil.copyfile(pj, bk)
    plan = plan_story.Plan(a.clip)
    p = json.load(open(bk, encoding="utf8"))
    n_drop = n = 0
    sign = 1
    for i, (b, bt) in enumerate(zip(p["beats"], plan.p["beats"])):
        shots = b.get("shots")
        if not shots:
            continue
        keep, last = [], None
        for sh in shots:
            t = plan_story._at(bt, sh.get("at", 0), bt["_t0"])
            if last is not None and i > 0 and t - last < a.mingap:
                n_drop += 1
                continue
            keep.append(sh)
            last = t
        for sh in keep:
            if "track" in sh or isinstance(sh.get("cam"), dict):
                continue
            for k in ("move", "amount", "drift", "orbit", "orbit_drift"):
                sh.pop(k, None)
            if i > 0:
                sh.pop("punch", None)
            kind = MIX[n % len(MIX)]
            if sh.get("follow"):
                kind = "hold"
            sh.update(feel(kind, sign))
            if kind == "glide":
                sign = -sign
            n += 1
        b["shots"] = keep
    json.dump(p, open(pj, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    print("shots kept %d, dropped %d" % (n, n_drop))


if __name__ == "__main__":
    main()
