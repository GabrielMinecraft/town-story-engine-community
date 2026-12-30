"""Where an AI session's tokens go (#100, after kimcm86's studio/budget.md): read from OpenCode, no agent needed.

    python tools/token_report.py                    this project's sessions active today (subagents included)
    python tools/token_report.py --days 3           the last 3 days
    python tools/token_report.py --session ses_...  one session
    python tools/token_report.py --check            the counting rules on made-up messages (CI; no OpenCode needed)

It asks the running OpenCode server (`opencode api`), so OpenCode must be installed and running. For every model
call it reads the tokens OpenCode recorded: new input, output (and reasoning), and the conversation history the
provider kept in its cache: read again (cheap) or written again (expensive).

What it reports, per session and in total:
  - calls, and the history each call carried (how big the conversation had grown)
  - the spend in "units", by kind. The weights are assumptions (input 1, history written 1.25, history read 0.1,
    output 5: roughly Anthropic's price ratios), NOT a bill: they show the split, not the money
  - re-saves after a wait: a call that wrote a big piece of history (over 20k tokens) again after 5 minutes or more
    of quiet, which is when the provider's cache has run out. Split by the length of the quiet: under an hour is
    usually the agent waiting on something (a render, CI, a background job); an hour or more is usually the person
    being away (that one can't be helped)
  - the biggest single calls, so a huge tool output or a pile of pictures can be found

Kim found 83 % of their history re-saves came from agents waking up after a long render: the fix is to wait once
(CLAUDE.md "Spending tokens"). Nothing here is sent anywhere; it only reads this computer's own OpenCode.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEIGHTS = dict(input=1.0, write=1.25, read=0.1, output=5.0)   # assumptions (see the docstring), not a bill
BIG_WRITE = 20000          # tokens of history written again in one call that count as a re-save
CACHE_GAP = 5 * 60         # seconds of quiet after which the provider's cache has run out
AWAY = 60 * 60             # a quiet this long is the person being away, not the agent waiting


# ------------------------------------------------ the counting (pure: --check tests this)
def _toks(m):
    t = m.get("tokens") or {}
    c = t.get("cache") or {}
    return dict(input=t.get("input") or 0, output=(t.get("output") or 0) + (t.get("reasoning") or 0),
                read=c.get("read") or 0, write=c.get("write") or 0)


def analyse(messages):
    """Assistant messages (OpenCode Session.Message.Assistant, oldest first) -> the numbers for one session."""
    out = dict(calls=0, input=0, output=0, read=0, write=0, wait_resaves=0, wait_tokens=0, away_resaves=0,
               away_tokens=0, peak_history=0, biggest=[])
    prev_end = None
    for m in sorted(messages, key=lambda x: (x.get("time") or {}).get("created") or 0):
        t, tm = _toks(m), m.get("time") or {}
        start = (tm.get("created") or 0) / 1000.0
        out["calls"] += 1
        for k in ("input", "output", "read", "write"):
            out[k] += t[k]
        history = t["read"] + t["write"] + t["input"]
        out["peak_history"] = max(out["peak_history"], history)
        if t["write"] >= BIG_WRITE and prev_end is not None and start - prev_end >= CACHE_GAP:
            key = "away" if start - prev_end >= AWAY else "wait"
            out[key + "_resaves"] += 1
            out[key + "_tokens"] += t["write"]
        out["biggest"].append((t["write"] + t["output"], m.get("id", "")))
        end = (tm.get("completed") or tm.get("streamed") or tm.get("created") or 0) / 1000.0
        prev_end = end or start
    out["biggest"] = sorted(out["biggest"], reverse=True)[:3]
    return out


def units(a):
    """The spend by kind, in weighted units (WEIGHTS)."""
    return {k: a[k] * w for k, w in WEIGHTS.items()}


def total(parts):
    t = dict(calls=0, input=0, output=0, read=0, write=0, wait_resaves=0, wait_tokens=0, away_resaves=0,
             away_tokens=0, peak_history=0)
    for a in parts:
        for k in t:
            t[k] = max(t[k], a[k]) if k == "peak_history" else t[k] + a[k]
    return t


def advice(t):
    """Plain-words notes on where the waste is (empty when nothing stands out)."""
    u = units(t)
    spend = sum(u.values()) or 1
    notes = []
    if t["write"] and t["wait_tokens"] / t["write"] >= 0.2:
        notes.append("%d%% of the history written again came after the agent waited 5-60 minutes (%d times): chain "
                     "long jobs into one command and wake once at the end" % (100 * t["wait_tokens"] / t["write"],
                                                                              t["wait_resaves"]))
    if u["read"] / spend >= 0.5 and t["calls"]:
        notes.append("%d%% of the spend is reading the history again, %d times at about %dk tokens a call: fewer, "
                     "bigger steps (independent tool calls together, one script instead of many commands) and a "
                     "smaller history (subagents for wide searches, short tool outputs)"
                     % (100 * u["read"] / spend, t["calls"], t["read"] / t["calls"] / 1000))
    return notes


# ------------------------------------------------ reading OpenCode
def _api(path, **params):
    exe = shutil.which("opencode") or shutil.which("opencode.cmd")
    if not exe:
        sys.exit("OpenCode isn't installed here (no `opencode` command): this report reads its sessions.")
    cmd = [exe, "api", "GET", path] + [a for k, v in params.items() if v is not None for a in ("--param", "%s=%s" % (k, v))]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode != 0:
        sys.exit("OpenCode didn't answer (is it running?): " + (r.stderr or r.stdout).strip().splitlines()[-1][:200])
    return json.loads(r.stdout)


def _pages(path, pages=200, **params):
    r = _api(path, **params)
    yield from r.get("data", [])
    for _ in range(pages):
        nxt = (r.get("cursor") or {}).get("next")
        if not nxt:
            return
        keep = {k: v for k, v in params.items() if k == "type"}
        r = _api(path, cursor=nxt, **keep)
        yield from r.get("data", [])


def sessions(days):
    """This project's sessions (subagents too) updated in the last `days` days (0 = since midnight)."""
    since = time.mktime(time.localtime()[:3] + (0, 0, 0, 0, 0, -1)) - max(0, days - 1) * 86400 if days else 0
    out = []
    for s in _pages("/api/session", pages=10, directory=ROOT, order="desc", limit=50):
        if ((s.get("time") or {}).get("updated") or 0) / 1000.0 >= since:
            out.append(s)
    return out, since


def messages(sid, since=0):
    return [m for m in _pages("/api/session/%s/message" % sid, type="assistant", order="asc", limit=200)
            if ((m.get("time") or {}).get("created") or 0) / 1000.0 >= since]


# ------------------------------------------------ the report
def _k(n):
    return "%.1fM" % (n / 1e6) if n >= 1e6 else "%dk" % round(n / 1e3)


def report(rows, title):
    t = total([a for _s, a in rows])
    u, spend = units(t), sum(units(t).values()) or 1
    print(title)
    print("  %-34s %6s %8s %8s %8s %8s %6s" % ("session", "calls", "history", "read", "written", "output", "waits"))
    for s, a in sorted(rows, key=lambda r: -sum(units(r[1]).values())):
        name = ("  ↳ " if s.get("parentID") else "") + (s.get("title") or s["id"])
        print("  %-34s %6d %8s %8s %8s %8s %6d" % (name[:34], a["calls"], _k(a["peak_history"]), _k(a["read"]),
                                                   _k(a["write"]), _k(a["output"]), a["wait_resaves"]))
    print("  %-34s %6d %8s %8s %8s %8s %6d" % ("total", t["calls"], _k(t["peak_history"]), _k(t["read"]),
                                               _k(t["write"]), _k(t["output"]), t["wait_resaves"]))
    print("\nThe spend by kind (weights are assumptions, not a bill: %s):" % ", ".join(
        "%s %g" % kv for kv in WEIGHTS.items()))
    for k, label in (("read", "history read again"), ("write", "history written again"), ("output", "output"),
                     ("input", "new input")):
        print("  %-22s %5.1f%%" % (label, 100 * u[k] / spend))
    if t["write"]:
        print("\nHistory written again after a quiet of 5+ minutes (the cache had run out):")
        print("  the agent waiting (5-60 min): %d times, %s (%d%% of all written)" % (
            t["wait_resaves"], _k(t["wait_tokens"]), 100 * t["wait_tokens"] / t["write"]))
        print("  the person away (1 h+):       %d times, %s (%d%%, can't be helped)" % (
            t["away_resaves"], _k(t["away_tokens"]), 100 * t["away_tokens"] / t["write"]))
    notes = advice(t)
    if notes:
        print("\nWhere to save:")
        for n in notes:
            print("  - " + n)


def check():
    """The counting rules on made-up messages."""
    def msg(i, start, end, read=0, write=0, out=100):
        return dict(id="m%d" % i, time=dict(created=start * 1000, completed=end * 1000),
                    tokens=dict(input=10, output=out, reasoning=0, cache=dict(read=read, write=write)))
    ms = [msg(0, 0, 10, write=100000),                    # the first call: a write, but no quiet before it
          msg(1, 20, 30, read=100000, write=2000),        # a normal step
          msg(2, 30 + 8 * 60, 520, write=110000),         # 8 min quiet (a render), the history written again
          msg(3, 530, 540, read=110000, write=500),
          msg(4, 540 + 2 * 3600, 7750, write=120000),     # 2 h quiet: the person away
          msg(5, 7760, 7770, read=120000, write=30000)]   # a big write with no quiet: not a re-save
    a, bad = analyse(list(reversed(ms))), []             # any order in: sorted by time
    want = dict(calls=6, wait_resaves=1, wait_tokens=110000, away_resaves=1, away_tokens=120000,
                read=330000, write=362500, peak_history=150010)
    for k, v in want.items():
        if a[k] != v:
            bad.append("%s = %s, not %s" % (k, a[k], v))
    if a["biggest"][0][1] != "m4":
        bad.append("biggest call should be m4, not %s" % a["biggest"][0][1])
    t = total([a, a])
    if t["calls"] != 12 or t["peak_history"] != a["peak_history"]:
        bad.append("total() adds calls and keeps the peak")
    if not any("waited" in n for n in advice(dict(t, wait_tokens=t["write"] // 2))):
        bad.append("advice() names the waits when they're a big share")
    if advice(total([analyse([msg(0, 0, 1, write=1000, out=100000)])])):
        bad.append("advice() stays quiet when nothing stands out")
    for b in bad:
        print("FAIL", b)
    print("token_report: %s" % ("all good" if not bad else "%d problem(s)" % len(bad)))
    return not bad


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int, default=0, help="the last N days (0 = today, the default)")
    ap.add_argument("--session", help="one session ID (ses_...)")
    ap.add_argument("--check", action="store_true", help="test the counting on made-up messages (CI)")
    a = ap.parse_args()
    if a.check:
        sys.exit(0 if check() else 1)
    if a.session:
        s = _api("/api/session/%s" % a.session)["data"]
        report([(s, analyse(messages(s["id"])))], "Session %s" % (s.get("title") or s["id"]))
        return
    ss, since = sessions(a.days)
    rows = [(s, analyse(messages(s["id"], since))) for s in ss]
    rows = [r for r in rows if r[1]["calls"]]
    if not rows:
        print("No OpenCode sessions in this project %s." % ("today" if not a.days else "in %d days" % a.days))
        return
    report(rows, "Tokens %s, this project (%d sessions)" % (
        "today" if not a.days else "in the last %d days" % a.days, len(rows)))


if __name__ == "__main__":
    main()
