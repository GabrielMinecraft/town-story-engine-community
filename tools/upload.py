"""Upload prep for a finished video (used by the dashboard): title, description, tags, thumbnail, ledger status.

Saved in <video folder>/upload.json; the thumbnail is <video folder>/thumbnail.jpg, a full-size frame of out.mp4
at the time the user picked, with a big title on it (made by tools/thumbnail.py; thumbnail() below is the old
plain-frame grab). "Mark uploaded" sets the video's row in my-notes/video-ledger.md
to "uploaded" (or adds a row); set_status() also sets "scheduled for <date>" with a note. The suggested text
uses settings.json "upload" for fields with nothing saved yet.
"""
import datetime
import json
import os
import re
import subprocess
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "my-notes", "video-ledger.md")
_lock = threading.Lock()


# limits: YouTube's title, description and tags (all tags together); TikTok's caption, in UTF-16 units as
# its Content Posting API counts them. Over a limit is an error with the numbers, never a silent cut.
TITLE_MAX, DESC_MAX, TAGS_MAX, TIKTOK_MAX = 100, 5000, 500, 2200
FOOTER_MAX = 4000                         # leaves room for the hook line in the description


def utf16_len(s):
    return len(str(s).encode("utf-16-le")) // 2


def clean_defaults(u):
    """settings.json "upload" checked and tidied: title_pattern (only {title} in it), footer, tags (YouTube,
    comma-separated) and tiktok_hashtags (each "#word", space-separated). Raises ValueError with what's wrong."""
    u = u if isinstance(u, dict) else {}
    pat = " ".join(str(u.get("title_pattern") or "").split())
    if pat and "{title}" not in pat:
        raise ValueError('the title pattern needs {title} in it, e.g. "{title} #shorts"')
    if re.search(r"[{}]", pat.replace("{title}", "")):
        raise ValueError("the title pattern can only use {title}")
    if len(pat) > TITLE_MAX:
        raise ValueError("the title pattern is %d characters; YouTube titles allow %d" % (len(pat), TITLE_MAX))
    footer = "\n".join(line.rstrip() for line in str(u.get("footer") or "").replace("\r\n", "\n").split("\n")).strip()
    if len(footer) > FOOTER_MAX:
        raise ValueError("the description footer is %d characters; keep it under %d so the hook still fits YouTube's "
                         "%d" % (len(footer), FOOTER_MAX, DESC_MAX))
    tags = ", ".join(t.strip() for t in str(u.get("tags") or "").split(",") if t.strip())
    if len(tags) > TAGS_MAX:
        raise ValueError("the default tags are %d characters; YouTube allows %d for all tags" % (len(tags), TAGS_MAX))
    hs = str(u.get("tiktok_hashtags") or "").split()
    bad = [h for h in hs if not re.fullmatch(r"#[^\s#]+", h)]
    if bad:
        raise ValueError("each TikTok hashtag starts with # and has no spaces: %s" % " ".join(bad[:3]))
    hs = " ".join(hs)
    if utf16_len(hs) > 500:
        raise ValueError("the TikTok hashtags are too long (keep them under 500 characters)")
    return dict(title_pattern=pat, footer=footer, tags=tags, tiktok_hashtags=hs)


def _hook(d):
    sp = os.path.join(d, "script.txt")
    if not os.path.exists(sp):
        return ""
    s = open(sp, encoding="utf8", errors="replace").read().strip()
    return re.split(r"(?<=[.!?])\s", s, maxsplit=1)[0]


def load(d, name, ledger_row=None, defaults=None):
    """The Upload panel's text. Fields saved in upload.json stay as they are; the rest are suggestions: the ledger
    title (or the name), the script's hook line, and settings.json "upload" (defaults): the title pattern,
    the footer under the description, default tags, and a TikTok caption (hook + hashtags)."""
    p = os.path.join(d, "upload.json")
    if os.path.exists(p):
        try:
            u = json.load(open(p, encoding="utf8"))
        except ValueError:
            u = {}
    else:
        u = {}
    try:
        df = clean_defaults(defaults or {})
    except ValueError:                       # a hand-edited settings.json that doesn't pass: no defaults, no crash
        df = clean_defaults({})
    filled = []
    hook = None
    if "title" not in u:                     # suggestion: the quoted title from the ledger, else the name
        m = re.match(r'^\s*"([^"]+)"', (ledger_row or {}).get("title", ""))
        base = m.group(1) if m else name.replace("_", " ").title()
        t = df["title_pattern"].replace("{title}", base) if df["title_pattern"] else base
        u["title"] = t if len(t) <= TITLE_MAX else base
        if df["title_pattern"]:
            filled.append("title")
    if "description" not in u:               # suggestion: the hook line of the script, then the footer
        hook = _hook(d)
        u["description"] = (hook + "\n\n" + df["footer"]).strip() if df["footer"] else hook
        if df["footer"]:
            filled.append("description")
    if "tags" not in u:
        u["tags"] = df["tags"]
        if df["tags"]:
            filled.append("tags")
    if "tiktok_caption" not in u:            # TikTok has no title: the hook and the hashtags
        hook = _hook(d) if hook is None else hook
        u["tiktok_caption"] = (hook + "\n\n" + df["tiktok_hashtags"]).strip() if df["tiktok_hashtags"] else hook
        if df["tiktok_hashtags"]:
            filled.append("tiktok_caption")
    u["saved"] = os.path.exists(p)
    u["from_defaults"] = filled
    u["limits"] = dict(title=TITLE_MAX, description=DESC_MAX, tags=TAGS_MAX, tiktok_caption=TIKTOK_MAX)
    t = os.path.join(d, "thumbnail.jpg")
    u["thumbnail"] = t if os.path.exists(t) else None
    return u


def save(d, title, description, tags, tiktok_caption=None):
    """Write the panel's text into upload.json (other fields kept). Over a limit is an error, not a cut.
    tiktok_caption None leaves a saved one as it is."""
    title, description, tags = str(title).strip(), str(description).replace("\r\n", "\n").strip(), str(tags).strip()
    for what, val, lim in (("title", title, TITLE_MAX), ("description", description, DESC_MAX),
                           ("tags", tags, TAGS_MAX)):
        if len(val) > lim:
            raise ValueError("the %s is %d characters; YouTube allows %d" % (what, len(val), lim))
    if tiktok_caption is not None:
        tiktok_caption = str(tiktok_caption).replace("\r\n", "\n").strip()
        if utf16_len(tiktok_caption) > TIKTOK_MAX:
            raise ValueError("the TikTok caption is %d characters; TikTok allows %d"
                             % (utf16_len(tiktok_caption), TIKTOK_MAX))
    with _lock:
        p = os.path.join(d, "upload.json")
        old = json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}
        old.update(title=title, description=description, tags=tags)
        if tiktok_caption is not None:
            old["tiktok_caption"] = tiktok_caption
        json.dump(old, open(p, "w", encoding="utf8"), indent=1, ensure_ascii=False)

def thumbnail(d, t):
    """Grab the frame at t seconds of out.mp4 as thumbnail.jpg (full size)."""
    src = os.path.join(d, "out.mp4")
    if not os.path.exists(src):
        raise RuntimeError("no out.mp4")
    dst = os.path.join(d, "thumbnail.jpg")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % max(0.0, float(t)), "-i", src,
                        "-frames:v", "1", "-q:v", "2", dst], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(dst):
        raise RuntimeError("ffmpeg could not grab that frame: " + (r.stderr or "").strip()[-300:])
    with _lock:
        p = os.path.join(d, "upload.json")
        old = json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}
        old["thumb_t"] = round(float(t), 3)
        json.dump(old, open(p, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    return dst


def mark_uploaded(name, title):
    """Set the ledger row's status to 'uploaded on <today>' (keeps any note after it), or add a row. The row's own
    date is the day it was written (often days before the upload), so the status carries the upload day: the
    numbers reminders count from it (progress.shipped)."""
    up = "uploaded on %s" % datetime.date.today().isoformat()
    with _lock:
        lines = open(LEDGER, encoding="utf8").read().splitlines() if os.path.exists(LEDGER) else []
        for k, line in enumerate(lines):
            c = line.strip().strip("|").split("|")
            if len(c) >= 5 and c[1].strip() == name:
                status = c[3].strip()
                if "uploaded" not in status.lower():
                    c[3] = " %s " % up
                    lines[k] = "|" + "|".join(c) + "|"
                break
        else:
            lines.append("| %s | %s | \"%s\" | %s | bounce/clips/%s/out.mp4 |"
                         % (datetime.date.today().isoformat(), name, title.replace("|", "/"), up, name))
        open(LEDGER, "w", encoding="utf8", newline="\n").write("\n".join(lines) + "\n")


# ---------------------------------------------------------------- the ledger's status cell
# Other tools read the status as free text: progress.py counts "uploaded" in its first ";" part and "scheduled for
# <date>" anywhere, and skips rows with "test" in them; the dashboard counts "uploaded" anywhere. So a status is
# written as "uploaded on <date>" (old rows: plain "uploaded") or "scheduled for <date>", then "; <note>", and a note
# can't carry those words.
def status_parts(status):
    """(kind, date, note) from a ledger status: kind "uploaded", "scheduled" or "" (anything else, kept as the note).
    date: the upload day ("uploaded on <date>"; None on old rows that only say "uploaded") or the scheduled day."""
    s = str(status or "").strip()
    m = re.match(r"(?i)uploaded\b(?:\s+on\s+(\d{4}-\d\d-\d\d))?\s*[;,:]?\s*(.*)$", s)
    if m:
        kind, date, note = "uploaded", m.group(1), m.group(2)
    else:
        m = re.match(r"(?i)scheduled for (\d{4}-\d\d-\d\d)\s*[;,:]?\s*(.*)$", s)
        if not m:
            return "", None, s
        kind, date, note = "scheduled", m.group(1), m.group(2)
    note = note.strip()
    if note.startswith("(") and note.endswith(")") and note.count("(") == 1:
        note = note[1:-1].strip()
    return kind, date, note


def set_status(name, kind, date=None, note="", title=None):
    """Set a video's ledger status: "uploaded" (on date, default today) or "scheduled" (for date, YYYY-MM-DD), with an
    optional one-line note. Adds a row (dated today) when the video has none. Returns the new status text."""
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", str(name)):
        raise ValueError("bad video name")
    note = " ".join(str(note or "").replace("|", "/").split())
    low = note.lower()
    if kind == "uploaded":
        date = date or datetime.date.today().isoformat()
        try:
            day = datetime.date.fromisoformat(str(date))
        except ValueError:
            raise ValueError("pick the date it went up")
        if day > datetime.date.today():
            raise ValueError("that date hasn't come yet: pick \"Scheduled for\" instead")
        status = "uploaded on %s" % day.isoformat()
    elif kind == "scheduled":
        try:
            datetime.date.fromisoformat(str(date))
        except ValueError:
            raise ValueError("pick the date it's scheduled for")
        status = "scheduled for %s" % date
        if "uploaded" in low:
            raise ValueError('a scheduled video\'s note can\'t say "uploaded": the dashboard would count it as out')
    else:
        raise ValueError("the status is uploaded or scheduled")
    if "test" in low:
        raise ValueError('the note can\'t contain "test": the streak skips ledger rows that say it')
    if re.search(r"scheduled for", low):
        raise ValueError('the note can\'t contain "scheduled for": the streak reads the date from it')
    if len(note) > 300:
        raise ValueError("keep the note under 300 characters")
    status += "; " + note if note else ""
    with _lock:
        lines = open(LEDGER, encoding="utf8").read().splitlines() if os.path.exists(LEDGER) else []
        for k, line in enumerate(lines):
            c = line.strip().strip("|").split("|")
            if len(c) >= 5 and c[1].strip() == name:
                c[3] = " %s " % status
                lines[k] = "|" + "|".join(c) + "|"
                break
        else:
            lines.append("| %s | %s | \"%s\" | %s | bounce/clips/%s/out.mp4 |"
                         % (datetime.date.today().isoformat(), name, str(title or name).replace("|", "/"), status, name))
        open(LEDGER, "w", encoding="utf8", newline="\n").write("\n".join(lines) + "\n")
    return status
