"""One-step engine update (#39): show what's new, optionally back up personal files, then update.

    python make_video.py update            show what's waiting and how to update
    python make_video.py update --yes      back up by default, then update (asks nothing more)
    python make_video.py update --check    only show what changed (no backup, no update)

Git install (the normal one): fetches the latest names from GitHub, shows the commits and release notes, backs up
your personal files by default, then runs `git pull --ff-only` and `python setup_check.py --fix` so anything new gets installed.
If the pull can't be fast-forwarded (you changed engine files), it stops and tells you what to do; nothing is lost.

Zip install (no git): checks GitHub for a newer engine version (source='main', the default snapshot, or 'release' for
the latest release tag; marker-based when a .engine-update.json marker records the installed commit; an unmarked
copy is only offered 'main', since a release could be older), shows the release notes, and CAN update automatically
(apply_zip_update). Any .git (folder, worktree file or link) means a git checkout, which is never zip-updated. It downloads the SHA-pinned archive, validates every
entry before extracting anything, backs up your personal files by default, always saves a separate pre-update copy of every engine file
it is about to replace, copies the new engine files in atomically (rolling everything back if a copy fails), writes the
marker, then runs `python setup_check.py --fix`. It never deletes any file, never overwrites existing my-notes/ files
(only brand-new my-notes/templates/ files are added), and never touches settings.json, keys/.env files, bounce/clips/
(your videos), scripts/, Project/ or other personal folders. zip_update_guide() remains as the manual fallback.
Network access happens only through the validated _http_get() helper.

Never runs without being asked. Never touches my-notes/, settings.json, keys.env, or your videos/characters/sets.
"""
from __future__ import annotations

import datetime as dt
import errno
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELEASE_NOTES = os.path.join(ROOT, "RELEASE_NOTES.md")
BACKUPS = os.path.join(ROOT, "bounce", "out", "update-backups")

ZIP_REPO = "GabrielMinecraft/town-story-engine-community"
ZIP_WEB = "https://github.com/" + ZIP_REPO
ZIP_SOURCES = ("main", "release")

# Personal/small project files worth backing up before an update (#38 minimal).
# These are COPIED, never moved or changed. Renders/frames are left out (big, rebuildable).
KEEP_TOP = ("settings.json", "keys.env")
KEEP_DIRS = ("my-notes",)
CLIP_SMALL = {
    "script.txt", "plan.json", "plan.prev.json", "review.json", "upload.json", "timings.json", "sfx.json",
    "notes.txt", "story.py", "make_plan.py", "worklog.jsonl", "voice.txt", "beats.json",
}
CLIP_SMALL_PREFIXES = ("beats_", "script_")
CLIP_DIRS = ("audio", "preprod")  # voice/timings and preprod docs (small)
CLIP_MAX_BYTES = 2 * 1024 * 1024  # skip any single "small" file bigger than this


def _run(args, cwd=ROOT, check=False, timeout=120):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout)
    except (OSError, subprocess.SubprocessError) as e:
        return type("R", (), {"returncode": 1, "stdout": "", "stderr": str(e), "ok": False})()
    r.ok = r.returncode == 0
    return r


def _git(*args, check=False, timeout=120):
    return _run(["git", "-C", ROOT, *args], cwd=ROOT, check=check, timeout=timeout)


def git_checkout_present():
    """True when ROOT has a .git of any kind: a folder, a file (git worktree / submodule) or a link."""
    return os.path.lexists(os.path.join(ROOT, ".git"))


def git_available():
    return git_checkout_present() and shutil.which("git") is not None


_NO_GIT_MSG = ("This copy is a git checkout (it has a .git), but git wasn't found on this computer, so it can't be "
               "updated here. Install git (https://git-scm.com) and run the update again, or update it with git "
               "yourself (git pull --ff-only). A zip update is never used on a git checkout because it would "
               "overwrite your working tree.")


def _origin_web():
    url = _git("remote", "get-url", "origin").stdout.strip()
    m = re.match(r"^(?:https://github\.com/|git@github\.com:)([\w.\-]+/[\w.\-]+?)(?:\.git)?/?$", url)
    return "https://github.com/" + m.group(1) if m else ""


def _norm_zip_source(source):
    if source in ZIP_SOURCES:
        return source
    return "main"


def _valid_ref(ref):
    if not isinstance(ref, str) or not (1 <= len(ref) <= 100):
        return False
    if ref.endswith("/") or ref.endswith(".lock"):
        return False
    if ".." in ref or "//" in ref or "\\" in ref:
        return False
    return re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", ref) is not None


def _valid_sha40(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def _validate_https_url(url):
    if not isinstance(url, str) or not url:
        raise RuntimeError("Update URL is missing or invalid")
    try:
        parsed = urllib.parse.urlsplit(url)
    except ValueError as e:
        raise RuntimeError("Update URL is invalid") from e
    if parsed.scheme.lower() != "https" or parsed.scheme != parsed.scheme.lower():
        # urlsplit lowercases scheme, but keep explicit https-only rule.
        if parsed.scheme != "https":
            raise RuntimeError("Update URL must use https")
    if parsed.username is not None or parsed.password is not None:
        raise RuntimeError("Update URL must not include credentials")
    hostname = (parsed.hostname or "").lower()
    if not hostname or hostname.endswith("."):
        raise RuntimeError("Update URL host is not allowed")
    allowed = {"api.github.com", "github.com", "codeload.github.com", "raw.githubusercontent.com"}
    if hostname not in allowed:
        raise RuntimeError("Update URL host is not allowed")
    try:
        port = parsed.port
    except ValueError as e:
        raise RuntimeError("Update URL port is invalid") from e
    if port not in (None, 443):
        raise RuntimeError("Update URL port is not allowed")
    if not parsed.path:
        raise RuntimeError("Update URL path is missing")


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urljoin(req.full_url, newurl)
        try:
            _validate_https_url(target)
        except RuntimeError as e:
            raise urllib.error.URLError(str(e))
        new_req = super().redirect_request(req, fp, code, msg, headers, target)
        if new_req is None:
            return None
        old_host = (urllib.parse.urlsplit(req.full_url).hostname or "").lower()
        new_host = (urllib.parse.urlsplit(new_req.full_url).hostname or "").lower()
        if old_host != new_host:
            for header in ("Authorization", "Cookie"):
                try:
                    new_req.remove_header(header)
                except KeyError:
                    pass
            if hasattr(new_req, "unredirected_hdrs"):
                for header in ("Authorization", "Cookie"):
                    new_req.unredirected_hdrs.pop(header, None)
        return new_req


def _http_get(url, timeout=30, max_bytes=16777216, deadline=None):
    """GET url (validated, https, GitHub hosts only). timeout is the socket timeout for each connect/read; deadline
    (seconds, default = timeout) caps the whole download. Returns the body (bytes-like)."""
    _validate_https_url(url)
    if deadline is None:
        deadline = timeout
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "town-story-engine-updater",
            "Accept": "application/vnd.github+json",
        },
    )
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    started = time.monotonic()
    response = None
    try:
        response = opener.open(request, timeout=timeout)
        length = response.headers.get("Content-Length")
        if length:
            try:
                length_n = int(length)
            except (TypeError, ValueError):
                length_n = None
            if length_n is not None and length_n > max_bytes:
                raise RuntimeError("Update download is too large")
        chunks = bytearray()
        while True:
            if time.monotonic() - started > deadline:
                raise RuntimeError("Update download timed out")
            chunk = response.read(65536)
            if not chunk:
                break
            chunks.extend(chunk)
            if len(chunks) > max_bytes:
                raise RuntimeError("Update download is too large")
        return chunks  # bytearray: no second in-memory copy of a large archive
    except RuntimeError as e:
        msg = str(e) or "Update request failed"
        raise RuntimeError(msg[:200])
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, socket.timeout, OSError, ValueError) as e:
        msg = str(e) or "Update request failed"
        raise RuntimeError(msg[:200])
    finally:
        try:
            if response is not None:
                response.close()
        except Exception:
            pass


def _read_marker():
    path = os.path.join(ROOT, ".engine-update.json")
    try:
        with open(path, "rb") as f:
            raw = f.read(4096)
    except OSError:
        return None
    try:
        data = json.loads(raw.decode("utf-8", "replace"))
    except (ValueError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    sha = data.get("sha")
    if sha and not _valid_sha40(sha):
        return None
    return data


def _parse_release_notes(text):
    # Sections start with "## 1.4: Copper Wire" or "## Unreleased".
    sections = []
    cur = None
    # HTML comments (the "when a milestone ships" template) are notes to the writer, not release notes.
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    for line in text.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = {"title": m.group(1).strip(), "body": []}
            sections.append(cur)
            continue
        if cur is not None:
            cur["body"].append(line)
    for s in sections:
        s["body"] = "\n".join(s["body"]).strip()
    return sections


def release_notes_text():
    try:
        with open(RELEASE_NOTES, encoding="utf8") as f:
            return f.read()
    except OSError:
        return ""


def _version_from_notes():
    for s in _parse_release_notes(release_notes_text()):
        if s["title"].lower() != "unreleased":
            return s["title"]
    return ""


def _pick_notes_sections(text):
    secs = _parse_release_notes(text or "")
    non_u = [s for s in secs if s["title"].lower() != "unreleased" and s["body"].strip()]
    unreleased = None
    for section in secs:
        if section["title"].lower() == "unreleased":
            unreleased = section
            break
    if unreleased is not None and unreleased["body"].strip():
        picked = [unreleased]
        seen_unreleased = False
        for section in secs:
            if section is unreleased:
                seen_unreleased = True
                continue
            if seen_unreleased and section in non_u:
                picked.append(section)
                if len(picked) >= 2:
                    break
        return picked
    if non_u:
        return non_u[:2]
    if secs:
        return secs[:1]
    return []


def _first_milestone_title(text):
    for section in _parse_release_notes(text or ""):
        if section["title"].lower() != "unreleased":
            return section["title"]
    return ""


def _resolve_zip_target(source):
    src = _norm_zip_source(source)
    if src == "release":
        data = _http_get(
            "https://api.github.com/repos/" + ZIP_REPO + "/releases/latest",
            timeout=30,
            max_bytes=2097152,
        )
        try:
            obj = json.loads(data.decode("utf-8", "replace"))
        except (ValueError, TypeError) as e:
            raise RuntimeError("GitHub returned an invalid release response") from e
        if not isinstance(obj, dict):
            raise RuntimeError("GitHub returned an invalid release response")
        tag_name = obj.get("tag_name")
        if not isinstance(tag_name, str) or not _valid_ref(tag_name):
            raise RuntimeError("Unsafe or missing release tag from GitHub")
        ref = tag_name
        tag = tag_name
    else:
        ref = "main"
        tag = ""

    commit_data = _http_get(
        "https://api.github.com/repos/" + ZIP_REPO + "/commits/" + urllib.parse.quote(ref, safe=""),
        timeout=30,
        max_bytes=2097152,
    )
    try:
        commit_obj = json.loads(commit_data.decode("utf-8", "replace"))
    except (ValueError, TypeError) as e:
        raise RuntimeError("GitHub returned an invalid commit response") from e
    if not isinstance(commit_obj, dict):
        raise RuntimeError("GitHub returned an invalid commit response")
    sha = commit_obj.get("sha")
    if not _valid_sha40(sha):
        raise RuntimeError("GitHub returned an invalid commit sha")
    commit_info = commit_obj.get("commit")
    if not isinstance(commit_info, dict):
        commit_info = {}
    committer = commit_info.get("committer")
    if not isinstance(committer, dict):
        committer = {}
    date = str(committer.get("date") or "")[:10]
    msg = str(commit_info.get("message") or "")
    subject = msg.splitlines()[0] if msg else ""
    archive_url = "https://github.com/" + ZIP_REPO + "/archive/" + sha + ".zip"
    notes_url = "https://raw.githubusercontent.com/" + ZIP_REPO + "/" + sha + "/RELEASE_NOTES.md"
    return {
        "source": src,
        "ref": ref,
        "tag": tag,
        "sha": sha,
        "short_sha": sha[:7],
        "date": date,
        "subject": subject,
        "archive_url": archive_url,
        "notes_url": notes_url,
    }


def _fetch_compare(base_sha, head_sha):
    if not _valid_sha40(base_sha) or not _valid_sha40(head_sha):
        raise RuntimeError("Invalid compare revision")
    data = _http_get(
        "https://api.github.com/repos/" + ZIP_REPO + "/compare/" + base_sha + "..." + head_sha,
        timeout=30,
        max_bytes=8388608,
    )
    try:
        obj = json.loads(data.decode("utf-8", "replace"))
    except (ValueError, TypeError) as e:
        raise RuntimeError("GitHub returned an invalid compare response") from e
    if not isinstance(obj, dict) or obj.get("status") not in ("ahead", "behind", "diverged", "identical"):
        raise RuntimeError("Unexpected compare response from GitHub")
    return obj


def _zip_update_decision(marker, target, compare):
    msha = ""
    if isinstance(marker, dict):
        candidate = marker.get("sha")
        if isinstance(candidate, str) and _valid_sha40(candidate):
            msha = candidate
    target_sha = target.get("sha") if isinstance(target, dict) else ""
    if msha and target_sha and msha == target_sha:
        return {
            "can_update": False,
            "up_to_date": True,
            "behind": 0,
            "ahead": 0,
            "can_pull": False,
            "commits": [],
            "error": "",
        }
    if not msha and isinstance(target, dict) and (target.get("source") != "main" or target.get("ref") != "main"):
        # Without a recorded version there is nothing to compare against, and a release tag can be older than the
        # main snapshot this copy came from. Only 'main' (never older than any snapshot) is offered unmarked.
        return {
            "can_update": False,
            "up_to_date": False,
            "behind": 0,
            "ahead": 0,
            "can_pull": False,
            "commits": [],
            "error": "This copy's version isn't recorded yet, so updating from the release could go backwards. "
                     "Update from 'main' once first; after that the release choice works.",
        }
    if not msha:
        return {
            "can_update": True,
            "up_to_date": False,
            "behind": 1,
            "ahead": 0,
            "can_pull": True,
            "commits": [
                {
                    "commit": str(target.get("short_sha") or ""),
                    "date": str(target.get("date") or ""),
                    "subject": str(target.get("subject") or ""),
                }
            ],
            "error": "",
        }

    if not isinstance(compare, dict) or compare.get("status") not in ("ahead", "behind", "diverged", "identical"):
        return {
            "can_update": False,
            "up_to_date": False,
            "behind": 0,
            "ahead": 0,
            "can_pull": False,
            "commits": [],
            "error": "Could not compare the installed version with the target, so no update is offered (this avoids a possible downgrade). Check your connection and try again.",
        }

    status = compare.get("status")
    if status == "identical":
        return {
            "can_update": False,
            "up_to_date": True,
            "behind": 0,
            "ahead": 0,
            "can_pull": False,
            "commits": [],
            "error": "",
        }
    if status == "ahead":
        try:
            ahead_by = int(compare.get("ahead_by") or 0)
        except (TypeError, ValueError):
            ahead_by = 0
        try:
            behind_by = int(compare.get("behind_by") or 0)
        except (TypeError, ValueError):
            behind_by = 0
        ahead_by = max(0, ahead_by)
        behind_by = max(0, behind_by)
        commits = []
        raw_commits = compare.get("commits")
        if isinstance(raw_commits, list):
            for item in raw_commits[-50:][::-1]:
                if not isinstance(item, dict):
                    continue
                commit_info = item.get("commit")
                if not isinstance(commit_info, dict):
                    commit_info = {}
                committer = commit_info.get("committer")
                if not isinstance(committer, dict):
                    committer = {}
                message = str(commit_info.get("message") or "")
                commits.append({
                    "commit": str(item.get("sha") or "")[:7],
                    "date": str(committer.get("date") or "")[:10],
                    "subject": message.splitlines()[0] if message else "",
                })
        return {
            "can_update": True,
            "up_to_date": False,
            "behind": max(1, ahead_by),
            "ahead": behind_by,
            "can_pull": True,
            "commits": commits,
            "error": "",
        }

    return {
        "can_update": False,
        "up_to_date": False,
        "behind": 0,
        "ahead": 0,
        "can_pull": False,
        "commits": [],
        "error": "The selected source (" + str(target.get("ref") or "") + ") is older than or has diverged from your installed version (" + msha[:7] + "). It will not overwrite newer files automatically. Choose 'main' or update manually.",
    }


def status(fetch=False, source="main"):
    """What's waiting. Network only when fetch=True. source selects zip target ('main' or 'release'); git ignores it.

    info['git'] is True for any git checkout (a .git folder, file or link), even when git itself isn't installed:
    such a copy is never offered a zip update (can_pull False, error says git wasn't found)."""
    have_git = bool(git_available())
    checkout = bool(git_checkout_present())
    info = {
        "git": have_git or checkout,
        "root": ROOT,
        "web": _origin_web() if have_git else "",
        "branch": "",
        "commit": "",
        "date": "",
        "upstream": "",
        "behind": 0,
        "ahead": 0,
        "commits": [],
        "notes": [],
        "latest_note": _version_from_notes(),
        "fetch": {"ran": False, "ok": False, "error": ""},
        "can_pull": False,
        "dirty": [],
        "dirty_blocking": [],
        "error": "",
    }
    try:
        if not info["git"]:
            info["web"] = ZIP_WEB
            local_secs = _parse_release_notes(release_notes_text())
            marker = _read_marker()
            info["notes"] = local_secs[:1]
            if isinstance(marker, dict):
                marker_sha = marker.get("sha")
                short_sha = marker.get("short_sha")
                if isinstance(short_sha, str) and short_sha:
                    info["commit"] = short_sha
                elif isinstance(marker_sha, str) and _valid_sha40(marker_sha):
                    info["commit"] = marker_sha[:7]
                else:
                    info["commit"] = ""
                info["date"] = marker.get("date") if isinstance(marker.get("date"), str) else ""
                info["upstream"] = marker.get("ref") if isinstance(marker.get("ref"), str) else ""
            if not fetch:
                return info

            info["fetch"] = {"ran": True, "ok": False, "error": ""}
            src = _norm_zip_source(source)
            try:
                target = _resolve_zip_target(src)
            except Exception as e:
                msg = (str(e) or "Could not reach GitHub")[:500]
                info["fetch"]["error"] = msg
                info["error"] = msg
                info["can_pull"] = False
                info["behind"] = 0
                return info

            info["fetch"]["ok"] = True
            info["upstream"] = target["ref"]
            incoming_text = ""
            try:
                incoming_text = _http_get(target["notes_url"], timeout=30, max_bytes=4194304).decode("utf-8", "replace")
            except Exception:
                incoming_text = ""
            if incoming_text.strip() and _parse_release_notes(incoming_text):
                info["notes"] = _pick_notes_sections(incoming_text)
                info["latest_note"] = _first_milestone_title(incoming_text) or _version_from_notes()

            msha_valid = ""
            if isinstance(marker, dict):
                marker_sha = marker.get("sha")
                if isinstance(marker_sha, str) and _valid_sha40(marker_sha):
                    msha_valid = marker_sha
            compare = None
            if msha_valid and msha_valid != target["sha"]:
                try:
                    compare = _fetch_compare(msha_valid, target["sha"])
                except Exception:
                    compare = None
            decision = _zip_update_decision(marker, target, compare)
            info["behind"] = decision["behind"]
            info["ahead"] = decision["ahead"]
            info["commits"] = decision["commits"]
            info["can_pull"] = decision["can_pull"]
            info["error"] = decision["error"]
            return info

        if not have_git:
            # A git checkout without git on PATH: no git commands can run and a zip update must never be offered.
            info["can_pull"] = False
            info["behind"] = 0
            info["error"] = _NO_GIT_MSG
            local_text = release_notes_text()
            if _parse_release_notes(local_text):
                info["notes"] = _pick_notes_sections(local_text)
            return info

        info["commit"] = _git("rev-parse", "--short", "HEAD").stdout.strip()
        info["date"] = _git("log", "-1", "--format=%cs").stdout.strip()
        info["branch"] = _git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        info["upstream"] = _git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}").stdout.strip()

        if fetch:
            info["fetch"]["ran"] = True
            r = _git("fetch", "--prune", "--tags", "origin", timeout=180)
            info["fetch"]["ok"] = r.ok
            if not r.ok:
                info["fetch"]["error"] = (r.stderr or r.stdout or "git fetch failed").strip()[-500:]

        st = _git("status", "--porcelain")
        dirty = []
        for line in st.stdout.replace("\r\n", "\n").split("\n"):
            if not line.strip():
                continue
            path = line[3:] if len(line) > 3 else line.strip()
            dirty.append({"status": line[:2], "path": path})
        info["dirty"] = dirty
        # ff-only pull is safe around untracked files but not conflicting tracked changes.
        blocking = [d for d in dirty if not d["status"].startswith("??")]
        info["dirty_blocking"] = blocking

        upstream = info["upstream"]
        if upstream:
            counts = _git("rev-list", "--left-right", "--count", "HEAD...@{u}").stdout.strip()
            m = re.match(r"(\d+)\s+(\d+)", counts)
            if m:
                info["ahead"] = int(m.group(1))
                info["behind"] = int(m.group(2))
            if info["behind"] > 0:
                log = _git("log", "--pretty=format:%h%x09%cs%x09%s", "HEAD..@{u}", "--max-count=50")
                commits = []
                for line in log.stdout.replace("\r\n", "\n").split("\n"):
                    if not line.strip():
                        continue
                    parts = line.split("\t", 2)
                    commits.append({"commit": parts[0], "date": parts[1] if len(parts) > 1 else "", "subject": parts[2] if len(parts) > 2 else line})
                info["commits"] = commits
        else:
            info["error"] = "No upstream branch is set for this copy, so I can't tell what's new automatically."

        notes_text = release_notes_text()
        if upstream:
            r = _git("show", upstream + ":RELEASE_NOTES.md")
            if r.ok and r.stdout.strip():
                notes_text = r.stdout
        sections = _parse_release_notes(notes_text)
        if sections:
            info["notes"] = _pick_notes_sections(notes_text)
        info["latest_note"] = _first_milestone_title(notes_text) or _version_from_notes()

        info["can_pull"] = info["git"] and bool(upstream) and info["behind"] > 0 and not blocking
        return info
    except Exception as e:
        info["error"] = (str(e) or "Update status failed")[:500]
        return info


def _safe_rel(path, root):
    real = os.path.realpath(path)
    r = os.path.realpath(root)
    if real == r:
        return os.path.basename(real)
    if not real.startswith(r + os.sep):
        return None
    return os.path.relpath(real, r)


def _clip_small_files(clip_dir):
    out = []
    try:
        names = os.listdir(clip_dir)
    except OSError:
        return out
    for name in names:
        p = os.path.join(clip_dir, name)
        if os.path.isfile(p):
            low = name.lower()
            keep = low in CLIP_SMALL or any(low.startswith(x) for x in CLIP_SMALL_PREFIXES)
            if not keep and (low.endswith(".txt") or low.endswith(".md") or low.endswith(".json")):
                keep = True
            if keep:
                try:
                    if os.path.getsize(p) <= CLIP_MAX_BYTES:
                        out.append(p)
                except OSError:
                    pass
        elif os.path.isdir(p) and name in CLIP_DIRS:
            for root, _dirs, files in os.walk(p):
                for fn in files:
                    fp = os.path.join(root, fn)
                    try:
                        if os.path.getsize(fp) <= CLIP_MAX_BYTES:
                            out.append(fp)
                    except OSError:
                        pass
    return out


def backup_files(skipped=None):
    """List (abs_path, arc_name) pairs to back up. Copies only.

    A personal folder (my-notes) that is itself a symlink/junction to somewhere else is still backed up, under its
    normal name. Files inside it whose real path leaves that folder, and clip files that resolve outside the
    project, are left out; their names are appended to `skipped` when a list is given."""
    items = []
    for name in KEEP_TOP:
        p = os.path.join(ROOT, name)
        if os.path.isfile(p):
            items.append((p, name))
    for name in KEEP_DIRS:
        p = os.path.join(ROOT, name)
        if os.path.isdir(p):
            real_base = os.path.realpath(p)
            for root, _dirs, files in os.walk(p):
                relroot = os.path.relpath(root, ROOT).replace("\\", "/")
                if relroot.startswith("my-notes/.backups"):
                    continue
                for fn in files:
                    fp = os.path.join(root, fn)
                    arc = os.path.relpath(fp, ROOT).replace("\\", "/")
                    if _safe_rel(fp, real_base) is None:
                        if skipped is not None:
                            skipped.append(arc)
                        continue
                    items.append((fp, arc))
    for base in ("bounce/clips", "Project"):
        bdir = os.path.join(ROOT, base.replace("/", os.sep))
        if not os.path.isdir(bdir):
            continue
        for name in os.listdir(bdir):
            clip = os.path.join(bdir, name)
            if not os.path.isdir(clip) or name == ".bin":
                continue
            for fp in _clip_small_files(clip):
                rel = _safe_rel(fp, ROOT)
                if rel:
                    items.append((fp, rel.replace("\\", "/")))
                elif skipped is not None:
                    skipped.append(os.path.relpath(fp, ROOT).replace("\\", "/"))
    seen = set()
    uniq = []
    for fp, arc in items:
        key = os.path.normcase(os.path.realpath(fp))
        if key in seen:
            continue
        seen.add(key)
        uniq.append((fp, arc))
    return uniq


def make_backup():
    os.makedirs(BACKUPS, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(BACKUPS, "update-backup-%s.zip" % stamp)
    if os.path.exists(path):
        i = 2
        while True:
            cand = os.path.join(BACKUPS, "update-backup-%s-%d.zip" % (stamp, i))
            if not os.path.exists(cand):
                path = cand
                break
            i += 1
    skipped = []
    items = backup_files(skipped)
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as z:
        manifest = {"made": stamp, "root": ROOT, "files": []}
        for fp, arc in items:
            try:
                z.write(fp, arc)
                manifest["files"].append(arc)
            except OSError:
                skipped.append(arc)
        manifest["skipped"] = skipped
        z.writestr("backup-manifest.json", json.dumps(manifest, indent=2))
    os.replace(tmp, path)
    return {"path": path, "name": os.path.basename(path), "count": len(manifest["files"]), "skipped": skipped}


def apply_git_update(backup_personal=True):
    """Optionally back up personal files, then ff-only pull. Assumes caller already confirmed."""
    if not git_available():
        if git_checkout_present():
            return {"ok": False, "error": _NO_GIT_MSG, "backup": None}
        return {"ok": False, "error": "This is not a git install.", "backup": None}
    st = status(fetch=False)
    if st["dirty_blocking"]:
        return {"ok": False, "error": "There are local changes to engine files. Update stopped so nothing is overwritten.", "backup": None, "dirty": st["dirty_blocking"]}
    if not st["upstream"]:
        return {"ok": False, "error": st["error"] or "No upstream branch is set.", "backup": None}
    if st["behind"] == 0:
        return {"ok": True, "updated": False, "message": "Already up to date.", "backup": None, "status": st}

    backup = make_backup() if backup_personal is not False else None
    pull = _git("pull", "--ff-only", "--tags", "origin", timeout=300)
    out = (pull.stdout or "") + (("\n" + pull.stderr) if pull.stderr else "")
    if not pull.ok:
        msg = "git pull --ff-only did not work. " + ("Your backup is safe." if backup else "Personal backup was skipped.")
        return {"ok": False, "error": msg, "detail": out.strip()[-2000:], "backup": backup}

    fix = _run([sys.executable, os.path.join(ROOT, "setup_check.py"), "--fix"], cwd=ROOT, timeout=1800)
    fix_out = ((fix.stdout or "") + ("\n" + fix.stderr if fix.stderr else "")).strip()
    return {
        "ok": True,
        "updated": True,
        "backup": backup,
        "pull": out.strip()[-2000:],
        "setup_fix": {"ok": fix.ok, "code": fix.returncode, "output": fix_out[-4000:]},
        "status_after": status(fetch=False),
    }


def zip_update_guide():
    web = _origin_web() or "https://github.com/GabrielMinecraft/town-story-engine-community"
    return {
        "ok": True,
        "git": False,
        "message": "This copy is not a git install, so the engine can't pull updates by itself.",
        "steps": [
            "Make a backup first (this command can do that).",
            "Download the newest release from GitHub.",
            "Copy the new engine files over this folder.",
            "Keep these as they are: my-notes/, settings.json, keys.env, and bounce/clips/ (your videos).",
            "Then run: python setup_check.py --fix",
        ],
        "download": web + "/releases/latest",
    }


# ------------------------------------------------------------------ zip auto-update (#39)

# Read at call time (module globals) so tests can shrink them and restore.
MAX_ARCHIVE_BYTES = 300 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024
MAX_SINGLE_FILE_BYTES = 512 * 1024 * 1024
MAX_ZIP_ENTRIES = 20000

_RESERVED_NAMES = (
    {"con", "prn", "aux", "nul"}
    | {"com%d" % i for i in range(1, 10)}
    | {"lpt%d" % i for i in range(1, 10)}
    | {"com¹", "com²", "com³", "lpt¹", "lpt²", "lpt³"}
)

# Casefolded, segment-boundary prefixes that never receive updates from the zip. scripts/ holds the user's own story
# scripts (e.g. achoo.md), so even tracked README files in these folders are not updated from the zip.
_ZIP_BLOCKED_PREFIXES = (
    "bounce/clips", "bounce/out", "assets/cache", "project", "outputs", ".venv", "avatars_classic/previews",
    "scripts", "assets/music", "assets/music2",
)
_ZIP_ROOT_ONLY = ("filming_notes.md", "version", ".engine-update.json", ".engine-update.json.tmp")
_ZIP_BLOCKED_SEGMENTS = (".git", ".swarm", "__pycache__", ".pytest_cache")
_ZIP_TEMPLATE_KEYS = ("keys.example.env",)  # tracked template, not a secret


def _sleep(seconds):
    time.sleep(seconds)


def _real_inside(path, root_real):
    """True when path (resolved) is root_real or inside it. root_real = normcase(realpath(root))."""
    try:
        p = os.path.normcase(os.path.realpath(path))
        return os.path.commonpath([p, root_real]) == root_real
    except (ValueError, OSError):
        return False


def _is_reparse(path):
    try:
        return bool(getattr(os.lstat(path), "st_file_attributes", 0) & 0x400)
    except OSError:
        return False


def _check_zip_rel_name(rel):
    """Raise ValueError when an archive-relative name is unsafe on any platform."""
    if not isinstance(rel, str) or rel == "":
        raise ValueError("empty entry name")
    if rel.startswith("/"):
        raise ValueError("absolute entry name: %r" % rel)
    for seg in rel.split("/"):
        if seg == "":
            raise ValueError("empty path segment in %r" % rel)
        if seg in (".", ".."):
            raise ValueError("'.' or '..' path segment in %r" % rel)
        if ":" in seg:
            raise ValueError("':' in path segment of %r" % rel)
        if any(ord(c) < 0x20 for c in seg):
            raise ValueError("control character in %r" % rel)
        if any(c in '<>|"?*' for c in seg):
            raise ValueError("forbidden character in %r" % rel)
        if seg.endswith(" ") or seg.endswith("."):
            raise ValueError("segment ends with space or dot in %r" % rel)
        if re.search(r"~\d", seg):
            raise ValueError("8.3 short-name pattern in %r" % rel)
        if seg.split(".")[0].strip().lower() in _RESERVED_NAMES:
            raise ValueError("reserved device name in %r" % rel)


def _zip_key(rel):
    return "/".join(unicodedata.normalize("NFC", s).casefold() for s in rel.split("/"))


def _validate_zip_entries(infos, prefix):
    """Validate every entry (duck-typed ZipInfo) without extracting. Returns [(info, rel, kind)] with kind in
    'dir' / 'file' / 'skip' (symlinks and special files are skipped). Raises ValueError on any problem."""
    infos = list(infos)
    if len(infos) > MAX_ZIP_ENTRIES:
        raise ValueError("archive has too many entries (%d)" % len(infos))
    plan = []
    file_keys = set()
    dir_keys = set()
    parents = set()
    total = 0
    for info in infos:
        name = info.filename
        norm = name.replace("\\", "/")
        if norm.startswith("/") or not norm.startswith(prefix):
            raise ValueError("entry outside the expected top folder: %r" % name)
        if info.flag_bits & 1:
            raise ValueError("encrypted entry: %r" % name)
        size = int(info.file_size)
        if size > MAX_SINGLE_FILE_BYTES:
            raise ValueError("entry too large: %r" % name)
        total += size
        if total > MAX_UNCOMPRESSED_BYTES:
            raise ValueError("archive expands to too much data")
        rel = norm[len(prefix):]
        if rel == "":
            continue
        is_dir = name.endswith("/")
        if not is_dir and norm.endswith("/"):
            raise ValueError("file entry with a trailing slash: %r" % name)
        _check_zip_rel_name(rel[:-1] if is_dir else rel)
        rel = rel[:-1] if is_dir else rel
        key = _zip_key(rel)
        if is_dir:
            if key in file_keys:
                raise ValueError("file and folder share a name: %r" % name)
            dir_keys.add(key)
        else:
            if key in file_keys or key in dir_keys:
                raise ValueError("duplicate or colliding entry: %r" % name)
            file_keys.add(key)
        parts = key.split("/")
        for i in range(1, len(parts)):
            anc = "/".join(parts[:i])
            if anc in file_keys:
                raise ValueError("entry inside a file name: %r" % name)
            parents.add(anc)
        ftype = (int(info.external_attr) >> 16) & 0o170000
        if is_dir:
            kind = "dir" if ftype in (0, stat.S_IFDIR) else "skip"
        else:
            kind = "file" if ftype in (0, stat.S_IFREG) else "skip"
        plan.append((info, rel, kind))
    for key in file_keys:
        if key in parents:
            raise ValueError("file and folder share a name: %r" % key)
    return plan


def _extract_zip_plan(zf, plan, xdir):
    """Stream every 'file' entry into xdir, counting ACTUAL bytes. Returns total bytes."""
    xreal = os.path.normcase(os.path.realpath(xdir))
    total = 0
    for info, rel, kind in plan:
        if kind != "file":
            continue
        out = os.path.normpath(os.path.join(xdir, *rel.split("/")))
        if not _real_inside(out, xreal):
            raise ValueError("entry would be extracted outside the temp folder: %r" % rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        part = out + ".part"
        n = 0
        try:
            with zf.open(info, "r") as src, open(part, "wb") as dst:
                while True:
                    chunk = src.read(65536)
                    if not chunk:
                        break
                    n += len(chunk)
                    total += len(chunk)
                    if n > MAX_SINGLE_FILE_BYTES:
                        raise ValueError("entry is larger than allowed: %r" % rel)
                    if total > MAX_UNCOMPRESSED_BYTES:
                        raise ValueError("archive expands to too much data")
                    dst.write(chunk)
                dst.flush()
            os.replace(part, out)
        except BaseException:
            try:
                if os.path.lexists(part):
                    os.unlink(part)
            except OSError:
                pass
            raise
    return total


def _zip_classify(rel):
    """'skip' / 'engine' / 'notes' for an archive-relative POSIX path (pure; casefolded on every platform)."""
    low = rel.casefold()
    segs = low.split("/")
    base = segs[-1]
    if low == "settings.json" or base == "settings.local.json":
        return "skip"
    if base in _ZIP_TEMPLATE_KEYS:
        env_like = False
    else:
        env_like = (base == ".env" or base.startswith(".env.") or base in ("keys.env", "keys.local.env")
                    or (base.startswith("keys.") and base.endswith(".env"))
                    or base.endswith(".pem") or base.endswith(".key"))
    if env_like:
        return "skip"
    if "/" not in low and low in _ZIP_ROOT_ONLY:
        return "skip"
    for p in _ZIP_BLOCKED_PREFIXES:
        if low == p or low.startswith(p + "/"):
            return "skip"
    if any(s in _ZIP_BLOCKED_SEGMENTS for s in segs):
        return "skip"
    if base.endswith(".pyc") or base.endswith(".pyo") or base.startswith(".tse-upd-"):
        return "skip"
    if low == "my-notes" or low.startswith("my-notes/"):
        rest = segs[1:]
        if len(rest) < 2 or rest[0] != "templates" or any(s in ("", ".backups", "research") for s in rest):
            return "skip"
        return "notes"
    return "engine"


def _name_exists_ci(dest):
    """True when dest (or a differently-cased sibling) exists; unreadable parent counts as existing."""
    if os.path.lexists(dest):
        return True
    parent = os.path.dirname(dest)
    if not os.path.lexists(parent):
        return False
    try:
        want = os.path.basename(dest).casefold()
        return any(n.casefold() == want for n in os.listdir(parent))
    except OSError:
        return True


def _build_zip_copy_plan(src_root, root, root_real):
    items = []
    skipped = []
    backups_real = os.path.normcase(os.path.realpath(BACKUPS))
    src_real = os.path.realpath(src_root)
    for cur, dirs, files in os.walk(src_root, followlinks=False):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(cur, d))]
        for fn in files:
            fp = os.path.join(cur, fn)
            rel = os.path.relpath(fp, src_root).replace("\\", "/")
            if os.path.islink(fp) or not _real_inside(fp, os.path.normcase(src_real)):
                skipped.append(rel)
                continue
            kind = _zip_classify(rel)
            dest = os.path.join(root, *rel.split("/"))
            if kind != "skip" and _real_inside(dest, backups_real):
                kind = "skip"
            if kind != "skip":
                # Classify where the file REALLY lands too: a link/junction inside the project (e.g. tools/x ->
                # my-notes) must not let an engine path write into a protected folder.
                try:
                    dest_real = os.path.normcase(os.path.realpath(dest))
                    if os.path.commonpath([dest_real, root_real]) == root_real and dest_real != root_real:
                        real_kind = _zip_classify(os.path.relpath(dest_real, root_real).replace("\\", "/"))
                        if real_kind == "skip" or (real_kind == "notes" and kind != "notes"):
                            kind = "skip"
                except (ValueError, OSError):
                    kind = "skip"
            if kind == "notes" and _name_exists_ci(dest):
                kind = "skip"
            if kind == "skip":
                skipped.append(rel)
                continue
            items.append({"rel": rel, "src": fp, "dest": dest, "kind": kind, "existed": os.path.lexists(dest)})
    items.sort(key=lambda i: i["rel"])
    return items, skipped


def _preflight_zip_dest(item, root, root_real):
    """Raise RuntimeError when a planned destination is unsafe. Runs BEFORE any backup or write."""
    rel, dest = item["rel"], item["dest"]
    cur = root
    segs = rel.split("/")[:-1]
    for i, seg in enumerate(segs):
        cur = os.path.join(cur, seg)
        if not os.path.lexists(cur):
            break
        if not os.path.isdir(cur):
            raise RuntimeError("Unsafe destination: %s (a file is in the way of folder %s)" % (rel, seg))
        if not _real_inside(cur, root_real):
            folder = "/".join(segs[:i + 1])
            raise RuntimeError("Unsafe destination: %s (the folder %s/ is a link that leads outside this project). "
                               "Nothing was changed. Update by hand instead: download the engine from GitHub and "
                               "copy the new engine files over this folder, leaving %s/ as it is."
                               % (rel, folder, folder))
    if os.path.lexists(dest):
        if os.path.islink(dest) or _is_reparse(dest):
            raise RuntimeError("Unsafe destination: %s is a link" % rel)
        if os.path.isdir(dest):
            raise RuntimeError("Unsafe destination: %s is a folder" % rel)
        if not _real_inside(dest, root_real):
            raise RuntimeError("Unsafe destination: %s leads outside this project" % rel)


def _replace_with_retry(src, dst):
    for attempt in range(5):
        try:
            os.replace(src, dst)
            return
        except OSError as e:
            retry = (isinstance(e, PermissionError) or getattr(e, "winerror", None) in (5, 32, 33)
                     or e.errno in (errno.EACCES, errno.EBUSY))
            if not retry or attempt == 4:
                raise
            _sleep(0.05 * (attempt + 1))


def _zip_fail(error, backup=None, overwrite_backup=None, **extra):
    res = {"ok": False, "updated": False, "backup": backup, "overwrite_backup": overwrite_backup,
           "error": (str(error) or "Update failed")[:1000]}
    res.update(extra)
    return res


def _make_overwrite_backup(items, skipped):
    """Zip of the CURRENT contents of every file about to be replaced, verified before use."""
    os.makedirs(BACKUPS, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(BACKUPS, "zip-overwrite-backup-%s.zip" % stamp)
    i = 2
    while os.path.exists(path):
        path = os.path.join(BACKUPS, "zip-overwrite-backup-%s-%d.zip" % (stamp, i))
        i += 1
    tmp = path + ".tmp"
    modes = {}
    unix_modes = {}
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for it in items:
                st = os.stat(it["dest"])
                modes[it["rel"]] = bool(not (st.st_mode & stat.S_IWRITE))
                unix_modes[it["rel"]] = stat.S_IMODE(st.st_mode)
                z.write(it["dest"], it["rel"])
            z.writestr("zip-overwrite-manifest.json", json.dumps({
                "made": stamp, "root": ROOT, "kind": "zip-overwrite", "files": [it["rel"] for it in items],
                "skipped": skipped[:1000], "skipped_count": len(skipped), "modes": modes, "unix_modes": unix_modes,
            }, indent=2))
        os.replace(tmp, path)
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None:
                raise RuntimeError("the pre-update copy failed its integrity check")
    except BaseException:
        for p in (tmp, path):
            try:
                if os.path.lexists(p):
                    os.unlink(p)
            except OSError:
                pass
        raise
    return {"path": path, "name": os.path.basename(path), "count": len(items)}


def apply_zip_update(source="main", backup_personal=True):
    """Download the SHA-pinned GitHub archive and update a NON-git install in place. Caller already has consent.

    Never prompts and never raises on expected errors (returns ok False). Everything is validated, extracted to a
    system temp folder and pre-flight checked BEFORE any backup or write; a failure after that point rolls every
    file back. Never deletes anything. Never overwrites existing my-notes/ files (new my-notes/templates/ files are
    created exclusively), settings.json, keys/.env files, or the protected user-data folders (scripts/, Project/,
    bounce/clips, bounce/out, assets/cache, assets/music...): those never receive updates from the zip, even
    tracked README files inside them. Only the personal snapshot is optional; pre-update copies for rollback are
    always saved when files will be replaced. Keys: ok, updated, backup, overwrite_backup, error (failures), copied,
    notes_templates_created, skipped, setup_fix, status_after (success)."""
    if source not in ZIP_SOURCES:
        return _zip_fail("Unknown update source (use 'main' or 'release').")
    # Any .git (folder, worktree/submodule file, or link) means a git checkout: never overwrite its working tree,
    # even when git itself isn't on PATH. Checked before any network, backup or write.
    if git_checkout_present():
        if shutil.which("git") is None:
            return _zip_fail(_NO_GIT_MSG)
        return _zip_fail("This is a git install; refusing zip overwrite. Use the git update path instead.")
    if git_available():
        return _zip_fail("This is a git install; refusing zip overwrite. Use the git update path instead.")
    root = ROOT
    backup = None
    overwrite_backup = None
    tmpdir = None
    tracked = set()
    try:
        try:
            target = _resolve_zip_target(source)
        except Exception as e:
            return _zip_fail("Could not resolve update target: " + ((str(e) or "unknown error")[:300]))
        marker = _read_marker()
        msha = ""
        if isinstance(marker, dict) and _valid_sha40(marker.get("sha")):
            msha = marker.get("sha")
        cmp = None
        if msha and msha != target["sha"]:
            try:
                cmp = _fetch_compare(msha, target["sha"])
            except Exception:
                cmp = None
        decision = _zip_update_decision(marker, target, cmp)
        if decision["up_to_date"]:
            return {"ok": True, "updated": False, "message": "Already up to date for " + target["ref"] + ".",
                    "backup": None, "overwrite_backup": None}
        if not decision["can_update"]:
            return _zip_fail(decision["error"] or "No update is available.")

        tmpdir = tempfile.mkdtemp(prefix="tse-zip-")
        try:
            # 60 s per socket read, up to an hour for the whole archive (slow connections still finish).
            data = _http_get(target["archive_url"], timeout=60, max_bytes=MAX_ARCHIVE_BYTES, deadline=3600)
        except Exception as e:
            return _zip_fail("Could not download the update archive: " + ((str(e) or "unknown error")[:300]))
        if not isinstance(data, (bytes, bytearray)) or not data:
            return _zip_fail("Could not download the update archive: empty response")
        repo_name = ZIP_REPO.split("/")[-1]
        top = repo_name + "-" + target["sha"]
        archive = os.path.join(tmpdir, "archive.zip")
        xdir = os.path.join(tmpdir, "x")
        try:
            with open(archive, "wb") as f:
                f.write(data)
            del data
            os.makedirs(xdir, exist_ok=True)
            with zipfile.ZipFile(archive) as zf:
                plan = _validate_zip_entries(zf.infolist(), top + "/")
                _extract_zip_plan(zf, plan, os.path.join(xdir, top))
        except (zipfile.BadZipFile, NotImplementedError, RuntimeError, zlib.error, OSError, ValueError) as e:
            return _zip_fail("The update archive was rejected: " + ((str(e) or type(e).__name__)[:300]))
        archive_skipped = sum(1 for _i, _r, k in plan if k == "skip")

        xreal = os.path.normcase(os.path.realpath(xdir))
        src_root = os.path.join(xdir, top)
        for need in ("make_video.py", os.path.join("tools", "update_engine.py")):
            p = os.path.join(src_root, need)
            if not os.path.isfile(p) or not _real_inside(p, xreal):
                return _zip_fail("The update archive does not look like the engine (missing %s)." % need.replace("\\", "/"))

        root_real = os.path.normcase(os.path.realpath(root))
        items, plan_skipped = _build_zip_copy_plan(src_root, root, root_real)
        skipped_count = len(plan_skipped) + archive_skipped
        marker_path = os.path.join(root, ".engine-update.json")
        try:
            for it in items:
                _preflight_zip_dest(it, root, root_real)
            if os.path.islink(marker_path) or os.path.isdir(marker_path) or _is_reparse(marker_path):
                raise RuntimeError("Unsafe destination: .engine-update.json")
        except RuntimeError as e:
            return _zip_fail(str(e))

        overwrite_items = [it for it in items if it["kind"] == "engine" and it["existed"]]
        backup = make_backup() if backup_personal is not False else None
        if overwrite_items:
            try:
                overwrite_backup = _make_overwrite_backup(overwrite_items, plan_skipped)
            except Exception as e:
                return _zip_fail("Could not save pre-update copies of the files to be replaced: "
                                 + ((str(e) or "unknown error")[:300]), backup=backup)

        created_files = []
        created_dirs = []
        overwritten = []
        notes_created = 0
        notes_skipped = 0
        new_files = 0

        def make_parents(parent):
            missing = []
            cur = parent
            while not os.path.lexists(cur):
                missing.append(cur)
                nxt = os.path.dirname(cur)
                if nxt == cur:
                    break
                cur = nxt
            for d in reversed(missing):
                os.mkdir(d)
                created_dirs.append(d)
            if not _real_inside(parent, root_real):
                raise RuntimeError("destination folder leads outside this project: " + parent)

        def stage(src_fp, parent):
            fd, tmp_path = tempfile.mkstemp(prefix=".tse-upd-", suffix=".tmp", dir=parent)
            tracked.add(tmp_path)
            with os.fdopen(fd, "wb") as out, open(src_fp, "rb") as src:
                shutil.copyfileobj(src, out)
                out.flush()
                os.fsync(out.fileno())
            os.chmod(tmp_path, 0o644)
            return tmp_path

        def rollback():
            failed = []
            zf = None
            modes = {}
            unix_modes = {}
            if overwritten and overwrite_backup:
                try:
                    zf = zipfile.ZipFile(overwrite_backup["path"])
                    man = json.loads(zf.read("zip-overwrite-manifest.json"))
                    modes = man.get("modes") or {}
                    unix_modes = man.get("unix_modes") or {}
                except Exception:
                    zf = None
            for rel in reversed(overwritten):
                dest = os.path.join(root, *rel.split("/"))
                try:
                    if zf is None:
                        raise RuntimeError("no pre-update copy")
                    fd, tmp_path = tempfile.mkstemp(prefix=".tse-upd-", suffix=".tmp", dir=os.path.dirname(dest))
                    tracked.add(tmp_path)
                    with os.fdopen(fd, "wb") as out, zf.open(rel) as src:
                        shutil.copyfileobj(src, out)
                        out.flush()
                        os.fsync(out.fileno())
                    if os.path.lexists(dest):
                        os.chmod(dest, os.stat(dest).st_mode | stat.S_IWRITE)
                    _replace_with_retry(tmp_path, dest)
                    umode = unix_modes.get(rel)
                    if os.name != "nt" and isinstance(umode, int) and not isinstance(umode, bool):
                        os.chmod(dest, umode)  # exact original bits, read-only ones included
                    elif modes.get(rel):
                        os.chmod(dest, stat.S_IREAD)
                    elif isinstance(umode, int) and not isinstance(umode, bool):
                        os.chmod(dest, umode | stat.S_IWRITE)
                    else:
                        os.chmod(dest, 0o644)
                except Exception:
                    failed.append(rel)
            if zf is not None:
                try:
                    zf.close()
                except Exception:
                    pass
            for fp in sorted(created_files, key=len, reverse=True):
                try:
                    if _real_inside(os.path.dirname(fp), root_real) and os.path.lexists(fp) and not os.path.isdir(fp):
                        os.unlink(fp)
                except Exception:
                    failed.append(os.path.relpath(fp, root).replace("\\", "/"))
            for d in sorted(created_dirs, key=len, reverse=True):
                try:
                    os.rmdir(d)
                except OSError:
                    pass
            for p in list(tracked):
                try:
                    if os.path.lexists(p):
                        os.unlink(p)
                except OSError:
                    pass
            return failed

        current = ""
        fail = None
        try:
            for it in items:
                current = it["rel"]
                dest = it["dest"]
                parent = os.path.dirname(dest)
                if it["kind"] == "notes":
                    if _name_exists_ci(dest):
                        notes_skipped += 1
                        continue
                    make_parents(parent)
                    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
                    try:
                        fd = os.open(dest, flags, 0o644)
                    except FileExistsError:
                        notes_skipped += 1
                        continue
                    created_files.append(dest)
                    with os.fdopen(fd, "wb") as out, open(it["src"], "rb") as src:
                        shutil.copyfileobj(src, out)
                        out.flush()
                    notes_created += 1
                    continue
                if os.path.lexists(dest) != it["existed"]:
                    raise RuntimeError("the file changed while updating")
                if it["existed"]:
                    if os.path.islink(dest) or _is_reparse(dest) or os.path.isdir(dest):
                        raise RuntimeError("destination became a link or folder")
                    if not _real_inside(parent, root_real):
                        raise RuntimeError("destination folder leads outside this project")
                else:
                    make_parents(parent)
                tmp_path = stage(it["src"], parent)
                # Record BEFORE the replace, so a Ctrl+C right after it still rolls this file back. Restoring from
                # the verified pre-update copy is harmless if the replace never happened, and the delete of a
                # created file checks it exists first.
                if it["existed"]:
                    overwritten.append(it["rel"])
                else:
                    created_files.append(dest)
                orig_mode = None
                try:
                    if it["existed"]:
                        orig_mode = os.stat(dest).st_mode
                        if not (orig_mode & stat.S_IWRITE):
                            os.chmod(dest, orig_mode | stat.S_IWRITE)
                    try:
                        _replace_with_retry(tmp_path, dest)
                    except BaseException:
                        if orig_mode is not None and not (orig_mode & stat.S_IWRITE):
                            try:
                                os.chmod(dest, orig_mode)
                            except OSError:
                                pass
                        raise
                finally:
                    try:
                        if os.path.lexists(tmp_path):
                            os.unlink(tmp_path)
                    except OSError:
                        pass
                if not it["existed"]:
                    new_files += 1
            current = ".engine-update.json"
            mtmp = marker_path + ".tmp"
            tracked.add(mtmp)
            with open(mtmp, "w", encoding="utf-8") as f:
                json.dump({
                    "sha": target["sha"], "short_sha": target["short_sha"], "date": target["date"],
                    "source": target["source"], "ref": target["ref"], "tag": target["tag"],
                    "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                }, f, indent=2)
            _replace_with_retry(mtmp, marker_path)
        except Exception as e:
            fail = e
        except BaseException:
            rollback()
            raise
        if fail is not None:
            failed = rollback()
            msg = "Update stopped at %s (%s). " % (current, (str(fail) or type(fail).__name__)[:200])
            if failed:
                msg += "Could NOT restore %d file(s): %s. Restore them from the pre-update copy. " % (
                    len(failed), ", ".join(failed[:10]))
            else:
                msg += "Every change was undone. "
            msg += ("Personal backup: %s." % backup["path"]) if backup else "Personal backup was skipped."
            if overwrite_backup:
                msg += " Pre-update copies: %s." % overwrite_backup["path"]
            return _zip_fail(msg, backup=backup, overwrite_backup=overwrite_backup, copied=len(overwritten),
                             rolled_back=(len(failed) == 0), rollback_failed=failed[:50])

        fix = _run([sys.executable, os.path.join(ROOT, "setup_check.py"), "--fix"], cwd=ROOT, timeout=1800)
        fix_out = ((fix.stdout or "") + ("\n" + fix.stderr if fix.stderr else "")).strip()
        setup_fix = {"ok": fix.ok, "code": fix.returncode, "output": fix_out[-4000:]}
        return {
            "ok": True,
            "updated": True,
            "backup": backup,
            "overwrite_backup": overwrite_backup,
            "source": source,
            "ref": target["ref"],
            "copied": len(overwritten) + new_files,
            "notes_templates_created": notes_created,
            "skipped": skipped_count + notes_skipped,
            "message": "Updated to " + target["ref"] + " (" + target["short_sha"] + "). "
                       + ("Personal files were backed up. " if backup else "Personal backup was skipped. ")
                       + ("Pre-update copies of replaced files were backed up." if overwrite_backup else "No engine files needed a rollback backup.")
                       + ("" if setup_fix["ok"] else " Note: setup_check.py --fix reported items needing attention."),
            "setup_fix": setup_fix,
            "status_after": status(fetch=False, source=source),
        }
    except Exception as e:
        return _zip_fail((str(e) or type(e).__name__)[:1000], backup=backup, overwrite_backup=overwrite_backup)
    finally:
        for p in list(tracked):
            try:
                if os.path.lexists(p):
                    os.unlink(p)
            except OSError:
                pass
        if tmpdir:
            shutil.rmtree(tmpdir, ignore_errors=True)
