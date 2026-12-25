"""Channel stats (the dashboard's Channel page): the numbers from YouTube Studio or TikTok Studio, typed in per upload.

Saved in my-notes/channel-stats.json:

    {"videos": {"<name>": {"hook": "big", "platforms": ["youtube", "tiktok"],
                           "readings": [{"date": "2026-12-07", "views": 433, "stayed": 62.4, "retention": 71,
                                         "source": "feed", "note": "..."},
                                        {"date": "2026-12-07", "platform": "tiktok", "views": 980, "watch": 21.4,
                                         "retention": 47.6, "full": 18, "source": "foryou"}]}}}

    platform    youtube | tiktok; a reading without one is youtube, so older files need no change
    views       views so far
    stayed      % "stayed to watch" (vs swiped away); YouTube only, TikTok has no match for it
    retention   average % viewed (YouTube's "average percentage viewed"); watch time = retention x length. For TikTok
                it's worked out from watch / the video's length when the reading is saved
    watch       TikTok's average watch time, in seconds
    full        TikTok's "watched full video" %
    source      where most views came from. YouTube: feed | search | mixed. TikTok: foryou | following | search |
                profile. "" = not recorded
    hook        how the video opens: big (something big happens in the first second) | quiet | "" (not set)
    platforms   where the video went (ticked on the Upload or Channel page). Not set: the platforms its readings are
                from, else settings.json "platforms"; see platforms_of()

Each reading can leave fields out (an update that only gives views); the page uses the newest value of each field,
per platform: the two audiences behave differently, so numbers are never mixed across platforms.
A new reading can also add a line to my-notes/what-works.md, which Claude reads before writing scripts.
"""
import json
import os
import re
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "my-notes", "channel-stats.json")
WORKS = os.path.join(ROOT, "my-notes", "what-works.md")
HOOKS = ("", "big", "quiet")
PLATFORMS = ("youtube", "tiktok")
LABEL = dict(youtube="YouTube", tiktok="TikTok")
STUDIO = dict(youtube="YouTube Studio", tiktok="TikTok Studio")         # where the numbers are read
SOURCES_BY = dict(youtube=("", "feed", "search", "mixed"), tiktok=("", "foryou", "following", "search", "profile"))
SOURCES = SOURCES_BY["youtube"]
FIELDS = ("views", "stayed", "retention", "watch", "full")
_lock = threading.Lock()


def platform_of(r):
    """A reading's platform: youtube when it has none (every reading from before TikTok support)."""
    return r.get("platform") or "youtube"


def platforms(cfg):
    """settings.json "platforms" as a clean list, the main one first (records and hook averages use it): only known
    names, no repeats, ["youtube"] when it's missing or empty. A single string is allowed too."""
    p = cfg.get("platforms") if isinstance(cfg, dict) else None
    p = [p] if isinstance(p, str) else p if isinstance(p, list) else []
    out = []
    for x in p:
        x = str(x).strip().lower()
        if x in PLATFORMS and x not in out:
            out.append(x)
    return out or ["youtube"]


def platforms_of(v, default=("youtube",)):
    """Where a video went: its own "platforms" if set, else the platforms its readings are from, else the default
    (settings.json "platforms"), so a video with YouTube readings from before TikTok support stays YouTube only."""
    own = [p for p in (v or {}).get("platforms") or [] if p in PLATFORMS]
    if own:
        return own
    seen = []
    for r in (v or {}).get("readings") or []:
        if platform_of(r) not in seen:
            seen.append(platform_of(r))
    return [p for p in PLATFORMS if p in seen] or list(default)


def load():
    if not os.path.exists(FILE):
        return dict(videos={})
    with open(FILE, encoding="utf8") as f:
        data = json.load(f)
    data.setdefault("videos", {})
    return data


def _save(data):
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf8", newline="\n") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, FILE)


def latest(v, platform="youtube"):
    """The newest value of each field across a video's readings on one platform, with the date it was read."""
    out = dict(date=None, source="")
    for r in sorted((r for r in v.get("readings", []) if platform_of(r) == platform), key=lambda r: r.get("date", "")):
        for k in FIELDS:
            if r.get(k) is not None:
                out[k], out[k + "_date"] = r[k], r.get("date")
        if r.get("source"):
            out["source"] = r["source"]
        out["date"] = r.get("date")
    return out


def _num(x, lo, hi, what):
    if x is None or str(x).strip() == "":
        return None
    try:
        n = float(str(x).strip().rstrip("%").replace(",", ""))
    except ValueError:
        raise ValueError("%s should be a number" % what)
    if not lo <= n <= hi:
        raise ValueError("%s should be between %g and %g" % (what, lo, hi))
    return int(n) if n == int(n) and what == "views" else round(n, 1)


def _works_line(name, r):
    bits = []
    if r.get("views") is not None:
        bits.append("%d views" % r["views"])
    if r.get("stayed") is not None:
        bits.append("%g%% stayed to watch vs %g%% swiped away" % (r["stayed"], round(100 - r["stayed"], 1)))
    if r.get("retention") is not None:
        bits.append("%g%% audience retention (average %% viewed)" % r["retention"])
    if r.get("watch") is not None:
        bits.append("%g s average watch time" % r["watch"])
    if r.get("full") is not None:
        bits.append("%g%% watched the full video" % r["full"])
    on = " (TikTok)" if platform_of(r) == "tiktok" else ""      # YouTube lines stay as they always were
    line = "- %s: %s%s: %s" % (r["date"], name, on, ", ".join(bits) or "no numbers")
    line += "; traffic source: %s." % r["source"] if r.get("source") else "."
    if r.get("note"):
        line += " " + r["note"].rstrip(".") + "."
    return line


def _append_works(line):
    with open(WORKS, encoding="utf8", newline="") as f:
        raw = f.read()
    crlf = raw.count("\r\n")
    nl = "\r\n" if crlf > raw.count("\n") - crlf else "\n"     # whichever ending the file mostly uses
    raw = raw.rstrip("\r\n") + nl + line + nl
    tmp = WORKS + ".tmp"
    with open(tmp, "w", encoding="utf8", newline="") as f:
        f.write(raw)
    os.replace(tmp, WORKS)


def add_reading(name, date=None, views=None, stayed=None, retention=None, source="", note="", to_works=False,
                platform="youtube", watch=None, full=None, seconds=None, default=None):
    """One reading. TikTok gives average watch time (watch, seconds) instead of average % viewed: with the video's
    length (seconds, from its timings.json) the % viewed is worked out and stored too, so day-7 retention, records
    and the length chart read it the same way on both platforms. TikTok has no "stayed to watch".
    default = settings.json "platforms" (the dashboard passes it): a video's first reading then fixes where it went."""
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", str(name)):
        raise ValueError("bad video name")
    platform = str(platform or "youtube")
    if platform not in PLATFORMS:
        raise ValueError("platform should be youtube or tiktok")
    date = str(date or time.strftime("%Y-%m-%d"))
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", date):
        raise ValueError("the date should look like 2026-12-21")
    if source not in SOURCES_BY[platform]:
        raise ValueError("source should be %s" % ", ".join(s for s in SOURCES_BY[platform] if s))
    r = dict(date=date, views=_num(views, 0, 10 ** 10, "views"), stayed=_num(stayed, 0, 100, "stayed to watch"),
             retention=_num(retention, 0, 200, "average % viewed"), watch=_num(watch, 0, 3600, "average watch time"),
             full=_num(full, 0, 100, "watched full video"), source=source, note=" ".join(str(note or "").split()))
    if platform == "youtube" and (r["watch"] is not None or r["full"] is not None):
        raise ValueError("average watch time and watched full video are TikTok numbers")
    if platform == "tiktok":
        if r["stayed"] is not None:
            raise ValueError("TikTok has no \"stayed to watch\"; leave it out")
        if r["watch"] is not None and r["retention"] is None:
            if not seconds:
                raise ValueError("the video's length isn't known (no timings.json), so type in average % viewed instead")
            r["retention"] = round(r["watch"] / float(seconds) * 100, 1)
    if all(r[k] is None for k in FIELDS) and not r["source"]:
        raise ValueError("type at least one number")
    r = {k: v for k, v in r.items() if v not in (None, "")}
    if platform != "youtube":
        r = dict(r, platform=platform)
    with _lock:
        data = load()
        v = data["videos"].setdefault(name, dict(hook="", readings=[]))
        if default is not None and not v.get("platforms") and len(set(default) | {platform}) > 1:
            # fix where it went now (settings.json "platforms"), so typing in one platform's numbers first doesn't
            # make the other one look not posted (platforms_of() would go by the readings alone otherwise)
            was = platforms_of(v, default)
            v["platforms"] = [p for p in PLATFORMS if p in was or p == platform]
        v.setdefault("readings", []).append(r)
        v["readings"].sort(key=lambda x: x.get("date", ""))
        _save(data)
        if to_works:
            _append_works(_works_line(name, r))
    return data


def set_hook(name, hook):
    if hook not in HOOKS:
        raise ValueError("hook should be big or quiet")
    with _lock:
        data = load()
        data["videos"].setdefault(name, dict(hook="", readings=[]))["hook"] = hook
        _save(data)
    return data


def set_platforms(name, ps):
    """Where a video went (the Upload page's ticks when it's marked uploaded, or the Channel page). [] clears it, so
    platforms_of() goes back to its readings and settings.json."""
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", str(name)):
        raise ValueError("bad video name")
    if not isinstance(ps, list) or any(p not in PLATFORMS for p in ps):
        raise ValueError("platforms should be a list of youtube and tiktok")
    ps = [p for p in PLATFORMS if p in ps]
    with _lock:
        data = load()
        v = data["videos"].setdefault(name, dict(hook="", readings=[]))
        if ps:
            v["platforms"] = ps
        else:
            v.pop("platforms", None)
        _save(data)
    return data


def delete_reading(name, index):
    with _lock:
        data = load()
        rs = data["videos"].get(name, {}).get("readings", [])
        if not 0 <= index < len(rs):
            raise ValueError("no such reading")
        rs.pop(index)
        _save(data)
    return data
