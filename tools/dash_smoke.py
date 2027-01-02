"""Smoke test for the dashboard (#104): every route answers as it did, without touching your own files.

    python tools/dash_smoke.py --check      compare today's answers with tools/dash_smoke.json (CI runs this)
    python tools/dash_smoke.py --record     write tools/dash_smoke.json from today's answers (--update: the same)

It copies the repo's files (those git tracks, plus new ones it doesn't ignore) into a temp folder, adds a small sample
there (examples/demo as the video "demo" with a short captions.srt, the starter notes from settings.seed_notes(), a ledger row, two ideas, a
spark and a pitch request), and starts `make_video.py dashboard --no-open` from that copy on a spare port with
TSE_NO_LOG=1. The dashboard finds everything from its own file's folder (ROOT), so it never sees the real my-notes/,
bounce/clips/ or settings.json. Then it calls:

- every GET route (the per-video ones with "demo" and with a made-up name for the 404), the page, every /dash/ module,
  the CSS, /set3d.js, /vendor/ and the font, and checks every JS import points at a file the server serves;
- every POST route only with what's refused before anything happens (no X-Dashboard header -> 403, bad JSON -> 400,
  too big -> 413, an unknown video -> 404, a bad value -> its error), plus the read-only /api/scriptlab;
- Labs (#107), last: Sparks and links on before any choice (the sample has a spark and a link), then turned off
  (the page's <body> lists it off, its POSTs are refused, my-notes doesn't change) and on again;
- the guards: a Host that isn't this machine (a private IP too, without --lan) -> 403, /file/../ and /dash/../ ->
  404, Range: bytes=0-99 -> 206 with Content-Range, a range past the end -> 416.

For each answer it records the status, the content type, a few headers and the JSON's shape (keys and value types,
never the values), and lists any route it finds in tools/dashboard.py or its package tools/dashsrv/ (the if-chains
and the route tables) that no call reached (a failure under --check, so a new route needs a call here). It never
starts a render, Blender, a voice or a download: the routes that would
(setup check, set measure, previews, stills, renders) only get the refused calls, and the setup check's last answer is
written fresh in the copy so the Machine room doesn't start one. The server and the temp folder go away at the end,
on a failure or Ctrl+C too.
"""
import argparse
import http.client
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORD = os.path.join(REPO, "tools", "dash_smoke.json")
VIDEO = "demo"
NOVIDEO = "zz_no_such_video"
YEAR = 2025                        # /api/progress-summary?year=: a past year, so the answer doesn't move with the date


# ---------------------------------------------------------------- the sample tree

def repo_files():
    out = subprocess.run(["git", "-C", REPO, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                         capture_output=True, check=True).stdout
    return [f for f in out.decode("utf8").split("\0") if f]


def make_tree(root):
    """Copy the repo (no ignored files: no settings.json, keys.env, my-notes, clips or renders) and add the sample."""
    for rel in repo_files():
        src = os.path.join(REPO, rel)
        if not os.path.isfile(src):                  # deleted in the working tree, not yet committed
            continue
        dst = os.path.join(root, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
    clip = os.path.join(root, "bounce", "clips", VIDEO)        # as `make_video.py demo` sets it up, minus the voice
    os.makedirs(os.path.join(clip, "audio"), exist_ok=True)
    for f in ("script.txt", "plan.json"):
        shutil.copyfile(os.path.join(root, "examples", "demo", f), os.path.join(clip, f))
    shutil.copyfile(os.path.join(root, "examples", "demo", "demo_preview.mp4"), os.path.join(clip, "out.mp4"))
    with open(os.path.join(clip, "captions.srt"), "w", encoding="utf8", newline="\n") as f:   # for /vtt/<video>
        f.write("1\n00:00:00,000 --> 00:00:01,250\nIn this town\n\n2\n00:00:01,250 --> 00:00:02,000\nevery time\n\n")
    out = os.path.join(root, "bounce", "out")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "health_setup.json"), "w", encoding="utf8") as f:   # a fresh setup check's answer,
        json.dump(dict(at=time.time(), seconds=1.0, code=0, output="",               # so /api/machine starts none
                       items=[dict(level="ok", text="Python 3", fix="")]), f)
    seed = r"""
import os, sys
sys.path.insert(0, "tools")
import make_video as MV, settings as ST, ideas as ID
open(os.path.join("bounce", "clips", "demo", "story.py"), "w").write(MV.STUB)
ST.seed_notes()
with open(os.path.join("my-notes", "video-ledger.md"), "a", encoding="utf8") as f:
    f.write("| 2025-01-02 | demo | In this town, the demo | preview | bounce/clips/demo/out.mp4 |\n")
ID.add("Floor is lava town", "In this town, the floor turns to lava at noon", "build: lava floor", source="you",
       first="In this town, the floor is lava at noon.", frame="a kid on a couch", danger="the kid", why="simple rule")
ID.add("Moon bus", "In this world, the bus goes to the moon", "", source="pitch")
ID.link(2, 1, "riff", "both a trip")
ID.add_spark("Mama Mouse?")
ID.request_pitch(2, "winter")
"""
    env = dict(os.environ, TSE_NO_LOG="1", PYTHONIOENCODING="utf8")
    r = subprocess.run([sys.executable, "-c", seed], cwd=root, env=env, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("making the sample failed:\n" + r.stdout + r.stderr)


# ---------------------------------------------------------------- the server

def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def start_server(root, port, log):
    env = dict(os.environ, TSE_NO_LOG="1", PYTHONIOENCODING="utf8", PYTHONUNBUFFERED="1")
    extra = dict(creationflags=subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else dict(start_new_session=True)
    return subprocess.Popen([sys.executable, "make_video.py", "dashboard", "--port", str(port), "--no-open"],
                            cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **extra)


def kill_tree(proc):
    """The same as the dashboard's _kill_tree: the whole process tree on Windows, the process group elsewhere."""
    if proc is None or proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except OSError:
            proc.kill()
    try:
        proc.wait(10)
    except subprocess.TimeoutExpired:
        proc.kill()


def blender_count():
    """How many Blender processes run now (to prove the test started none)."""
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe", "/NH"], capture_output=True,
                                 text=True).stdout
            return out.lower().count("blender.exe")
        out = subprocess.run(["pgrep", "-c", "-i", "blender"], capture_output=True, text=True).stdout
        return int(out.strip() or 0)
    except (OSError, ValueError):
        return 0


# ---------------------------------------------------------------- calls and shapes

def shape(v):
    """Keys and value types, never the values. Numbers are one type (0 vs 0.0); a list is the merge of its items."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, (int, float)):
        return "num"
    if isinstance(v, str):
        return "str"
    if isinstance(v, list):
        s = None
        for x in v:
            s = shape(x) if s is None else merge(s, shape(x))
        return ["list", s] if s is not None else ["list"]
    if isinstance(v, dict):
        return {k: shape(x) for k, x in sorted(v.items())}
    return type(v).__name__


def merge(a, b):
    if a == b:
        return a
    if isinstance(a, dict) and isinstance(b, dict) and "|" not in a and "|" not in b:
        return {k: merge(a[k], b[k]) if k in a and k in b else a.get(k, b.get(k)) for k in sorted(set(a) | set(b))}
    if isinstance(a, list) and isinstance(b, list) and a[:1] == b[:1] == ["list"]:
        if len(a) == 1 or len(b) == 1:
            return a if len(a) > 1 else b
        return ["list", merge(a[1], b[1])]
    alts = (a["|"] if isinstance(a, dict) and "|" in a else [a]) + (b["|"] if isinstance(b, dict) and "|" in b else [b])
    obj = lst = None                             # at most one object and one list among the alternatives: merged
    rest = {}
    for x in alts:
        if isinstance(x, dict):
            obj = x if obj is None else merge(obj, x)
        elif isinstance(x, list):
            lst = x if lst is None else merge(lst, x)
        else:
            rest[x] = x
    out = [rest[k] for k in sorted(rest)] + [x for x in (lst, obj) if x is not None]
    return out[0] if len(out) == 1 else {"|": out}


class Client:
    def __init__(self, port):
        self.port = port
        self.results = {}          # label -> what was recorded
        self.called = []           # (method, path) of every call, for the route coverage

    def call(self, method, path, body=None, headers=None, label=None, dash=True, host=None, keep=None, claim=None,
             shapes=True):
        """claim: say the body is this many bytes and send none (the server refuses a too-big body unread).
        shapes=False: a file served as it is (its content is no API), so only the status and headers count."""
        h = {"Host": host or "127.0.0.1:%d" % self.port}
        if method == "POST" and dash:
            h["X-Dashboard"] = "1"
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf8")
        elif isinstance(body, str):
            body = body.encode("utf8")
        if method == "POST":
            h["Content-Type"] = "application/json"
            h["Content-Length"] = str(claim if claim is not None else len(body or b""))
            if claim is not None:
                body = None
        h.update(headers or {})
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=120)
        try:
            c.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            for k, v in h.items():
                c.putheader(k, v)
            c.endheaders(body)
            r = c.getresponse()
            data = r.read()
        finally:
            c.close()
        rec = dict(status=r.status, type=r.getheader("Content-Type") or "")
        for k in ("Cache-Control", "Accept-Ranges"):
            if r.getheader(k):
                rec[k] = r.getheader(k)
        if r.getheader("Content-Range"):
            cr = r.getheader("Content-Range")
            m = re.match(r"bytes (\d+)-(\d+)/(\d+)$", cr)
            if m and int(m.group(2)) == int(m.group(3)) - 1 and int(m.group(1)) > 0:
                # a range to the end ("the last N bytes"): its offsets follow the file's size, which differs
                # between a Windows checkout (CRLF) and Linux (LF), so record it from the end
                cr = "bytes <size-%d>-<end>/<size>" % (int(m.group(3)) - int(m.group(1)))
            rec["Content-Range"] = re.sub(r"\d+$", "<size>", cr)
        if rec["type"].startswith("application/json") and shapes:
            try:
                rec["shape"] = shape(json.loads(data))
            except ValueError:
                rec["shape"] = "not json"
        elif rec["type"].startswith("text/plain") and r.status != 200:
            rec["text"] = data.decode("utf8", "replace")[:80]
        if keep:
            rec.update(keep(data))
        key = label or "%s %s" % (method, path)
        if key in self.results:
            raise RuntimeError("two calls labelled %r" % key)
        self.results[key] = rec
        self.called.append((method, path))
        return r.status, data


# ---------------------------------------------------------------- the routes in the dashboard's code

# what a route table's placeholders stand for (the same as ROUTE_PARTS in the dashboard's server code)
ROUTE_PARTS = {"<video>": r"(?P<video>[A-Za-z0-9_\-]+)", "<name>": r"([A-Za-z0-9_\-]+)", "<n>": r"(\d+)"}


def route_sources(root):
    """tools/dashboard.py and every module of its package, tools/dashsrv/ (#104)."""
    files = [os.path.join(root, "tools", "dashboard.py")]
    pkg = os.path.join(root, "tools", "dashsrv")
    if os.path.isdir(pkg):
        files += [os.path.join(pkg, f) for f in sorted(os.listdir(pkg)) if f.endswith(".py")]
    return [open(f, encoding="utf8").read() for f in files]


def table_routes(src, regexes):
    """(method, kind, pattern) for each row of the route tables in src: a list assigned to GET or POST (or a name
    ending _GET / _POST), each row (path, function, ...). A path starting "^" is a pattern with ROUTE_PARTS in it,
    a name is a compiled pattern from `regexes`, anything else an exact path."""
    import ast
    out = []
    for node in ast.parse(src).body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)):
            continue
        method = node.targets[0].id.rsplit("_", 1)[-1]
        if method not in ("GET", "POST") or not isinstance(node.value, ast.List):
            continue
        for row in node.value.elts:
            if not isinstance(row, ast.Tuple) or not row.elts:
                continue
            first = row.elts[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                pat = first.value
                if pat.startswith("^"):
                    for k, v in ROUTE_PARTS.items():
                        pat = pat.replace(k, v)
                    out.append((method, "regex", pat))
                else:
                    out.append((method, "exact", pat))
            elif isinstance(first, ast.Name) and first.id in regexes:
                out.append((method, "regex", regexes[first.id]))
            else:
                raise ValueError("a route table row the smoke test can't read: " + ast.unparse(row))
    return out


def scan_routes(srcs):
    """(method, kind, pattern) for each route: the ones in do_GET / do_POST (kind exact, prefix, regex or a dict's
    keys) and the rows of the route tables."""
    src = "\n".join(srcs)
    consts = {}
    for name in ("STATIC", "FONTS"):
        m = re.search(r"^%s = \{(.*?)\}\s*(#.*)?$" % name, src, re.M | re.S)
        consts[name] = re.findall(r'"(/[^"]+)":', m.group(1)) if m else []
    regexes = dict(re.findall(r'^(\w+_RE) = re\.compile\(r"([^"]+)"\)', src, re.M))
    set3d = regexes.get("SET3D_RE")
    handler = [s for s in srcs if "    def do_GET(" in s][0]
    get = handler[handler.index("    def do_GET("):handler.index("    def do_POST(")]
    post = handler[handler.index("    def do_POST("):handler.index("    def _body(")]
    routes = []
    for s in srcs:
        routes += table_routes(s, regexes)
    for method, body in (("GET", get), ("POST", post)):
        for p in re.findall(r'path == "([^"]+)"', body):
            routes.append((method, "exact", p))
        for p in re.findall(r'path\.startswith\("([^"]+)"\)', body):
            routes.append((method, "prefix", p))
        for p in re.findall(r're\.match\(r"([^"]+)"', body):
            routes.append((method, "regex", p))
        if "SET3D_RE.match" in body and set3d:
            routes.append((method, "regex", set3d))
        for name in consts:
            if "path in %s" % name in body:
                routes += [(method, "exact", p) for p in consts[name]]
    seen, out = set(), []
    for r in routes:
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


def uncovered(routes, called):
    from urllib.parse import unquote, urlparse
    left = []
    for method, kind, pat in routes:
        paths = [unquote(urlparse(p).path) if method == "GET" else urlparse(p).path for m, p in called if m == method]
        hit = any(p == pat if kind == "exact" else p.startswith(pat) if kind == "prefix" else re.match(pat, p)
                  or re.match(pat, unquote(p)) for p in paths)
        if not hit:
            left.append("%s %s" % (method, pat))
    return left


# ---------------------------------------------------------------- the calls

def js_imports(root):
    """Every module specifier in tools/dash/*.js and tools/set3d.js, resolved to the URL the browser would load."""
    page = open(os.path.join(root, "tools", "dashboard_page.html"), encoding="utf8").read()
    m = re.search(r'<script type="importmap">(.*?)</script>', page, re.S)
    imap = json.loads(m.group(1)).get("imports", {}) if m else {}
    files = sorted("/dash/" + f for f in os.listdir(os.path.join(root, "tools", "dash")) if f.endswith(".js"))
    vendor = []
    for d, _, fs in os.walk(os.path.join(root, "tools", "vendor")):
        vendor += ["/" + os.path.relpath(os.path.join(d, f), os.path.join(root, "tools")).replace(os.sep, "/")
                   for f in fs if f.endswith(".js")]
    found = {}
    for url in files + ["/set3d.js"] + sorted(vendor):
        text = open(os.path.join(root, "tools", *url.lstrip("/").split("/")), encoding="utf8").read()
        specs = re.findall(r'(?:^|[;\s])(?:import|export)\s[^;]*?\bfrom\s*["\']([^"\']+)["\']', text, re.M)
        specs += re.findall(r'(?:^|[;\s])import\s*["\']([^"\']+)["\']', text, re.M)
        specs += re.findall(r'\bimport\(\s*["\']([^"\']+)["\']\s*\)', text)
        for s in specs:
            pre = [k for k in imap if k.endswith("/") and s.startswith(k)]
            if s in imap:
                target = imap[s]
            elif pre:
                target = imap[pre[0]] + s[len(pre[0]):]
            elif s.startswith("."):
                target = os.path.normpath(os.path.join(os.path.dirname(url), s)).replace(os.sep, "/")
            elif s.startswith("/"):
                target = s
            else:
                target = None
            found.setdefault((url, s), target)
    return files, sorted(vendor), found


def run_calls(cl, root):
    sets = sorted(f[:-5] for f in os.listdir(os.path.join(root, "bounce", "render", "setlib")) if f.endswith(".json"))
    a_set = sets[0]
    G = lambda p, **k: cl.call("GET", p, **k)
    P = lambda p, body=None, **k: cl.call("POST", p, body, **k)

    # the page and its files
    G("/", keep=lambda d: dict(theme_put_in=b'data-pref="' in d))
    files, vendor, imports = js_imports(root)
    for url in files:
        G(url)
    for f in sorted(os.listdir(os.path.join(root, "tools", "dash"))):
        if f.endswith(".json"):
            G("/dash/" + f, shapes=False)
    for p in ("/themes.css", "/dashboard.css", "/studio.css", "/stage.css", "/set3d.js", "/fonts/Fredoka-var.ttf"):
        G(p)
    for url in vendor:
        G(url)
    bad_imports = []
    for (url, spec), target in sorted(imports.items()):
        if target is None:
            bad_imports.append("%s imports %r: not a path and not in the page's import map" % (url, spec))
        elif target not in cl.results and "GET " + target not in cl.results:
            st, _ = G(target, label="GET %s (imported)" % target)
            if st != 200:
                bad_imports.append("%s imports %r -> %s: %d" % (url, spec, target, st))
        elif cl.results.get("GET " + target, {}).get("status") != 200:
            bad_imports.append("%s imports %r -> %s: not served" % (url, spec, target))

    # the guards
    G("/api/version", host="evil.example.com", label="guard: GET with a foreign Host")
    G("/api/version", host="192.168.1.20:8765", label="guard: GET with a private-IP Host, no --lan")
    P("/api/ideas", {"action": "nope"}, host="evil.example.com", label="guard: POST with a foreign Host")
    G("/file/../tools/dashboard.py", label="guard: /file/../")
    G("/file/%2e%2e/tools/dashboard.py", label="guard: /file/%2e%2e/")
    G("/file/tools/dashboard.py", label="guard: /file/ outside the served folders")
    G("/dash/../dashboard.py", label="guard: /dash/../")
    G("/dash/%2e%2e/dashboard.py", label="guard: /dash/%2e%2e/")
    G("/dash/nope.js", label="guard: /dash/ missing file")
    G("/vendor/../dashboard.py", label="guard: /vendor/../")
    clip = "/file/bounce/clips/%s/" % VIDEO
    G(clip + "plan.json", label="file: whole", shapes=False)
    G(clip + "plan.json", headers={"Range": "bytes=0-99"}, label="file: Range 0-99", shapes=False,
      keep=lambda d: dict(length=len(d)))
    G(clip + "plan.json", headers={"Range": "bytes=-10"}, label="file: Range last 10", shapes=False,
      keep=lambda d: dict(length=len(d)))
    G(clip + "plan.json", headers={"Range": "bytes=99999999-"}, label="file: Range past the end")
    G(clip + "out.mp4", headers={"Range": "bytes=0-1023"}, label="file: video Range",
      keep=lambda d: dict(length=len(d)))
    G("/nope", label="unknown GET")

    # GET /api/...
    for p in ("/api/videos", "/api/assets", "/api/previews", "/api/character", "/api/history", "/api/machine",
              "/api/screening", "/api/planning", "/api/bin", "/api/progress-summary", "/api/ideas",
              "/api/ideas/stills", "/api/agents", "/api/credits", "/api/agent-work", "/api/home", "/api/health",
              "/api/notes", "/api/version", "/api/update", "/api/channel", "/api/moves", "/api/render", "/api/settings"):
        G(p)
    G("/api/spec?kind=creatures&spec=bunny")
    G("/api/spec?kind=nope&spec=x")
    G("/api/newname?name=fresh_video")
    G("/api/newname?name=" + VIDEO)
    G("/api/newname?name=bad%20name!")
    G("/api/progress-summary?year=%d" % YEAR)
    G("/api/progress-summary?year=soon")
    G("/api/caption-preview?mode=word")
    G("/api/caption-preview?mode=nope")
    G("/api/caption-preview?mode=word&color=red")
    G("/api/set3d/" + a_set)
    G("/api/set3d/%s@no-such-look" % a_set)
    G("/api/set3d/no_such_set")
    G("/api/setgeo/" + a_set)                    # without build: reads the cache, never measures
    G("/api/setgeo/no_such_set")
    for v in (VIDEO, NOVIDEO):
        for p in ("/api/videoadmin/%s", "/api/captions/%s", "/api/check/%s", "/api/progress/%s", "/api/video/%s",
                  "/api/stage/%s/1", "/poster/%s", "/thumb/%s/1"):
            G(p % v)
        G("/vtt/" + v, shapes=False)
    G("/api/ideas/spark-pic/0123456789abcdef.png", label="GET /api/ideas/spark-pic/<file> (none such)")
    G("/api/ideas/spark-pic/..%2f..%2fsettings.json", label="guard: /api/ideas/spark-pic/../")
    G("/api/stage/%s/0" % VIDEO)
    G("/api/stage/%s/99" % VIDEO)

    # POST: only what's refused before anything happens, and the read-only script lab
    P("/api/ideas", {"action": "nope"}, dash=False, label="guard: POST without X-Dashboard")
    P("/api/ideas", "{not json", label="POST bad json")
    P("/api/ideas", "[1, 2]", label="POST json that isn't an object")
    P("/api/ideas", claim=70000, label="POST too big (64 KB)")
    no_body = ("/api/previews/clear", "/api/render-stop", "/api/health/setup", "/api/health/baseline",
               "/api/ideas/stills-stop", "/api/setgeo/" + a_set, "/api/cleanup/" + VIDEO, "/api/pacing/" + VIDEO,
               "/api/scriptcheck/" + VIDEO, "/api/verify/" + VIDEO, "/api/check/" + VIDEO,
               "/api/challenge-reroll")
    for p in no_body:                            # these act at once, so they only get the missing header
        P(p, {}, dash=False, label="POST %s without X-Dashboard" % p)
    for p in ("/api/previews", "/api/orbit", "/api/character", "/api/set3d/" + a_set, "/api/settings",
              "/api/notes/trap", "/api/notes/save", "/api/progress-break", "/api/challenge-reroll",
              "/api/progress-seen", "/api/channel", "/api/ideas/stills", "/api/ideas/make", "/api/videos/new",
              "/api/videoadmin/" + VIDEO, "/api/bin", "/api/dub/" + VIDEO, "/api/compare/" + VIDEO,
              "/api/render/" + VIDEO, "/api/upload/" + VIDEO, "/api/scriptlab", "/api/captions/" + VIDEO,
              "/api/captions/%s/undo" % VIDEO, "/api/video-settings/" + VIDEO,
              "/api/video-settings/%s/undo" % VIDEO, "/api/script/" + VIDEO, "/api/stage/%s/1" % VIDEO,
              "/api/review/" + VIDEO, "/api/fewercuts/" + VIDEO, "/api/ideas/spark-pic",
              "/api/update/check", "/api/update/apply"):
        P(p, "{not json", label="POST %s bad json" % p)
    P("/api/character", claim=9000, label="POST /api/character too big (8 KB)")
    P("/api/notes/save", claim=1200000, label="POST /api/notes/save too big (1.1 MB)")
    P("/api/videos/new", claim=140000, label="POST /api/videos/new too big (128 KB)")
    P("/api/dub/" + VIDEO, claim=270000, label="POST /api/dub too big (256 KB)")
    P("/api/ideas/spark-pic", claim=12000000, label="POST /api/ideas/spark-pic too big (8 MB picture)")
    for body in ({}, {"id": 1}, {"id": 1, "data": "@@ not base64"}, {"id": 1, "data": "aGVsbG8="}):
        P("/api/ideas/spark-pic", body, label="POST /api/ideas/spark-pic " + json.dumps(body, sort_keys=True))
    for p in ("/api/videoadmin/%s", "/api/dub/%s", "/api/compare/%s", "/api/render/%s", "/api/score/%s",
              "/api/cleanup/%s", "/api/upload/%s", "/api/captions/%s", "/api/captions/%s/undo",
              "/api/video-settings/%s", "/api/video-settings/%s/undo", "/api/script/%s", "/api/stage/%s/1/undo",
              "/api/stage/%s/1", "/api/review/%s", "/api/pacing/%s", "/api/fewercuts/%s", "/api/scriptcheck/%s",
              "/api/verify/%s", "/api/check/%s"):
        P(p % NOVIDEO, {})
    P("/api/script/%s/undo" % VIDEO, {}, label="POST /api/script/<v>/undo (no such route)")
    P("/api/update/apply", {}, label="POST /api/update/apply without confirm")
    P("/api/nope", {}, label="unknown POST")
    P("/api/set3d/no_such_set", {})
    P("/api/score/" + VIDEO, {}, label="POST /api/score/<v> with no planning doc")
    P("/api/pacing/" + VIDEO, {}, label="POST /api/pacing/<v> with no timings")
    P("/api/fewercuts/" + VIDEO, {}, label="POST /api/fewercuts/<v> with no timings")
    P("/api/compare/" + VIDEO, {"action": "keep"}, label="POST /api/compare bad action")
    P("/api/render/" + VIDEO, {"kind": "nope"}, label="POST /api/render bad kind")
    P("/api/upload/" + VIDEO, {"action": "nope"}, label="POST /api/upload bad action")
    P("/api/review/" + VIDEO, {"action": "nope"}, label="POST /api/review bad action")
    P("/api/review/" + VIDEO, {"action": "add", "text": "x", "t": "soon"}, label="POST /api/review bad time")
    P("/api/channel", {"name": NOVIDEO, "action": "add"}, label="POST /api/channel unknown video")
    P("/api/channel", {"name": VIDEO, "action": "nope"}, label="POST /api/channel bad action")
    P("/api/progress-break", {"week": "someday"}, label="POST /api/progress-break bad week")
    P("/api/progress-seen", {"ids": "all"}, label="POST /api/progress-seen ids not a list")
    for body in ({"action": "nope"}, {"action": "add", "title": ""}, {"action": "pitch", "count": 99},
                 {"action": "spark", "text": ""}, {"action": "spark_drop"}, {"action": "spark_link", "id": 1},
                 {"action": "spark_delete", "id": 0}, {"action": "spark_pin"},
                 {"action": "spark_merge", "id": 1}, {"action": "spark_merge", "id": 1, "other": 1},
                 {"action": "spark_unpic", "id": 1}, {"action": "spark_unpic", "id": 1, "file": "nope.png"},
                 {"action": "update", "id": 1, "for": "never"}, {"action": "add", "title": "x", "for": "never"},
                 {"action": "link", "id": 1}, {"action": "link", "id": 1, "to": 1, "kind": "rule"},
                 {"action": "link", "id": 1, "to": 2, "kind": "cousin"}, {"action": "link", "id": 1, "to": 2, "kind": "riff"},
                 {"action": "unlink", "id": 1, "to": 99}):
        P("/api/ideas", body, label="POST /api/ideas " + json.dumps(body, sort_keys=True))
    P("/api/scriptlab", {"text": "In this town, the floor is lava. A kid jumps on the couch. The dog does too."},
      label="POST /api/scriptlab a script")
    P("/api/scriptlab", {"text": "In this town, nothing.", "video": VIDEO, "target": 30},
      label="POST /api/scriptlab for a video")
    P("/api/scriptlab", {"text": "x", "target": "long"}, label="POST /api/scriptlab bad target")
    return bad_imports, backup_preference_calls(cl) + scorecard_calls(cl, root) + pitchcard_calls(cl, root) + labs_calls(cl, root)


def backup_preference_calls(cl):
    """Exercise the saved backup choice over HTTP, never actually starting an update."""
    problems = []

    def call(method, path, body, label, field, want):
        def keep(data):
            result = json.loads(data)
            value = (result.get("values") or {}).get("update_backup") if field == "update_backup" else result.get(field)
            return {field: value}
        status, data = cl.call(method, path, body, label="backup: " + label, keep=keep, shapes=False)
        got = keep(data)[field]
        if status != 200 or (got is not want if isinstance(want, bool) else got != want):
            problems.append("backup: %s: expected %r, got %r (HTTP %d)" % (label, want, got, status))

    call("GET", "/api/update", None, "default on", "backup_personal", True)
    call("POST", "/api/settings", {"update_backup": "false"}, "reject non-boolean", "error", "update_backup must be true or false")
    call("POST", "/api/update/apply", {"confirm": True, "backup_personal": False}, "reject stale opt-out", "error",
         "Backup preference changed. Reload the dashboard and confirm again.")
    call("POST", "/api/settings", {"update_backup": False}, "save off", "update_backup", False)
    call("GET", "/api/update", None, "saved off", "backup_personal", False)
    call("POST", "/api/update/apply", {"backup_personal": False}, "still require confirmation", "error",
         "Confirmation required. Nothing was changed.")
    call("POST", "/api/settings", {"update_backup": True}, "save on", "update_backup", True)
    call("GET", "/api/update", None, "saved on", "backup_personal", True)
    return problems


def scorecard_calls(cl, root):
    """Edit only the temporary demo's scorecard via the real dashboard API."""
    problems = []
    doc = os.path.join(root, "scripts", VIDEO + ".md")
    os.makedirs(os.path.dirname(doc), exist_ok=True)
    with open(doc, "w", encoding="utf8") as f:
        f.write("# Demo\nscore: 22/22\n\n## Script\nA test script.\n")

    def call(method, path, body, label, wanted):
        def keep(data):
            result = json.loads(data)
            card = result.get("scorecard", result) or {}
            return {key: card.get(key) for key in wanted}
        status, data = cl.call(method, path, body, label="scorecard: " + label, keep=keep, shapes=False)
        if status != 200 or keep(data) != wanted:
            problems.append("scorecard: %s: expected %r, got %r (HTTP %d)" % (label, wanted, keep(data), status))

    get = "/api/video/" + VIDEO
    post = "/api/score/" + VIDEO
    call("GET", get, None, "legacy total only", dict(total=22, has_breakdown=False, complete=False, version=1, hook="legacy", ready=True))
    for n in range(1, 12):
        call("POST", post, dict(n=n, score=2), "score row %d" % n,
             dict(total=22 if n == 11 else None, scored=n, breakdown_total=2*n, recorded_total=22))
    call("POST", post, dict(n=3, score=None), "clear one response",
         dict(total=None, scored=10, breakdown_total=20, recorded_total=22, complete=False))
    call("GET", get, None, "reload incomplete card",
         dict(total=None, scored=10, recorded_total=22, complete=False))
    call("POST", post, dict(n=3, score=0), "finish with lower score",
         dict(total=20, scored=11, breakdown_total=20, recorded_total=20, complete=True, version=1, ready=True))
    for n in range(1, 12):
        call("POST", post, dict(n=n, score=None), "clear row %d" % n,
             dict(total=None, scored=11-n, recorded_total=20))
    call("GET", get, None, "reload empty breakdown",
         dict(total=None, scored=0, has_breakdown=True, recorded_total=20))
    # With the Labs feature on, new docs start on v2 without reinterpreting any legacy rows. Its high total does not excuse a bad hook.
    with open(doc, "w", encoding="utf8") as f:
        f.write("# Demo v2\n\n## Script\nA new test script.\n")
    call("GET", get, None, "new card default off", dict(total=None, version=1, hook="legacy", ready=False))
    cl.call("POST", "/api/settings", {"labs": {"story_rubrics": True}}, label="scorecard: enable experiment", shapes=False)
    call("GET", get, None, "new card enabled", dict(total=None, version=2, hook="pending", ready=False))
    for label, section in (
        ("empty section", "## Scorecard\n"),
        ("empty table", "## Scorecard\n\n| # | question | score | note |\n|---|---|---|---|\n"),
        ("legacy template", "## Scorecard\n\n| # | question | score | note |\n|---|---|---|---|\n"
                            "| 1 | Concrete? | | |\n| 2 | Deadly or forever in sentence 1-2? | | |\n"),
    ):
        with open(doc, "w", encoding="utf8") as f:
            f.write("# Demo\n\n" + section)
        call("GET", get, None, label, dict(version=2, scored=0, hook="pending"))
    call("POST", post, dict(n=1, score=2, version=2), "score empty legacy template",
         dict(version=2, scored=1, hook="pending"))
    cl.call("POST", "/api/settings", {"labs": {"story_rubrics": False}}, label="scorecard: disable after template", shapes=False)
    call("GET", get, None, "template score stays v2", dict(version=2, scored=1, hook="pending"))
    cl.call("POST", "/api/settings", {"labs": {"story_rubrics": True}}, label="scorecard: re-enable experiment", shapes=False)
    with open(doc, "w", encoding="utf8") as f:
        f.write("# Demo\n\n## Scorecard\n\n| # | question | score | note |\n|---|---|---|---|\n"
                "| 1 | Concrete? | 0 | legacy answer |\n")
    call("GET", get, None, "scored legacy row", dict(version=1, scored=1, breakdown_total=0, hook="legacy"))
    with open(doc, "w", encoding="utf8") as f:
        f.write("# Demo\nscorecard: 1\n\n## Scorecard\n")
    call("GET", get, None, "explicit empty v1", dict(version=1, scored=0, hook="legacy"))
    with open(doc, "w", encoding="utf8") as f:
        f.write("# Demo v2\n\n## Script\nA new test script.\n")
    for n in range(1, 12):
        v = 0 if n == 3 else 2
        call("POST", post, dict(n=n, score=v), "v2 row %d" % n,
             dict(total=20 if n == 11 else None, scored=n, version=2,
                  hook="pending" if n < 3 else "fail", ready=False))
    call("GET", get, None, "v2 high score still fails hook", dict(total=20, version=2, complete=True, hook="fail", ready=False))
    call("POST", post, dict(n=3, score=1), "v2 passes hook", dict(total=21, version=2, hook="pass", ready=True))
    cl.call("POST", "/api/settings", {"labs": {"story_rubrics": False}}, label="scorecard: disable experiment", shapes=False)
    call("GET", get, None, "v2 reload after toggle off", dict(total=21, version=2, hook="pass", ready=True))
    call("POST", post, dict(n=2, score=None), "v2 incomplete again", dict(total=None, version=2, hook="pending", ready=False, recorded_total=21))
    return problems


def pitchcard_calls(cl, root):
    """Old and new pitch ratings stay versioned across Labs changes (temporary ideas only)."""
    problems = []
    path = os.path.join(root, "my-notes", "ideas.json")
    with open(path, encoding="utf8") as f:
        ideas = json.load(f)
    old = next(i for i in ideas if i["id"] == 1)
    old["score"] = {"1": dict(v=2, by="user", note="legacy answer")}
    with open(path, "w", encoding="utf8") as f:
        json.dump(ideas, f)

    def call(method, body, label, wanted):
        def keep(data):
            r = json.loads(data)
            cards = {str(i["id"]): i["card"] for i in r["ideas"]}
            return {i: {k: cards[i].get(k) for k in expected} for i, expected in wanted.items()}
        status, data = cl.call(method, "/api/ideas", body, label="pitchcard: " + label, keep=keep, shapes=False)
        if status != 200 or keep(data) != wanted:
            problems.append("pitchcard: %s: expected %r, got %r (HTTP %d)" % (label, wanted, keep(data), status))

    call("GET", None, "default off", {"1": dict(version=1, total=2), "2": dict(version=1, answered=0)})
    cl.call("POST", "/api/settings", {"labs": {"story_rubrics": True}}, label="pitchcard: enable experiment", shapes=False)
    call("GET", None, "legacy and new", {"1": dict(version=1, total=2, score=old["score"]), "2": dict(version=2, answered=0)})
    call("POST", dict(action="score", id=2, q=1, v=2, version=2), "score v2", {"2": dict(version=2, total=2, answered=1)})
    cl.call("POST", "/api/settings", {"labs": {"story_rubrics": False}}, label="pitchcard: disable experiment", shapes=False)
    call("GET", None, "reload v2 while off", {"1": dict(version=1, score=old["score"]), "2": dict(version=2, total=2)})
    status, _ = cl.call("POST", "/api/ideas", dict(action="score", id=2, q=1, v=0, version=1), label="pitchcard: wrong rubric")
    if status != 400:
        problems.append("pitchcard: stale rubric was not rejected")
    call("POST", dict(action="score", id=1, q=1, v=None, version=1), "clear legacy", {"1": dict(version=1, answered=0)})
    call("POST", dict(action="score", id=2, q=1, v=None, version=2), "clear v2", {"2": dict(version=2, answered=0)})
    return problems


def labs_calls(cl, root):
    """Labs (#107), last (it saves a settings.json in the copy): the sample has a spark and a link, so Sparks and
    links read as on ("in use") before any choice, as an upgrade finds them. Then off: the page's <body> says so, its
    POSTs are refused with how to turn it on, and its data stays as it was; then on again, and it's all back.
    Returns the problems (data changed)."""
    G = lambda p, **k: cl.call("GET", p, **k)
    P = lambda p, body=None, **k: cl.call("POST", p, body, **k)
    notes = os.path.join(root, "my-notes")
    data = lambda: {f: open(os.path.join(notes, f), "rb").read() for f in ("ideas.json", "sparks.json",
                                                                         "pitch-requests.json")}
    labs = lambda d: dict(labs={x["key"]: [x["on"], x["why"]] for x in json.loads(d)["labs"]})
    page = lambda d: dict(labs=re.findall(rb'data-labs="([^"]*)" data-labs-off="([^"]*)"', d)[0][0].decode(),
                          off=re.findall(rb'data-labs-off="([^"]*)"', d)[0].decode())
    ideas = lambda d: dict(sparks=len(json.loads(d)["sparks"]),
                           links=sum(len(i["linked"]) for i in json.loads(d)["ideas"]))
    before = data()
    G("/", label="labs: GET / before any choice", keep=page)
    G("/api/settings", label="labs: GET /api/settings before any choice", keep=labs)
    err = lambda d: dict(error=json.loads(d).get("error", "(none)")[:60])     # this route answers {error}
    P("/api/settings", {"labs": {"nope": True}}, label="labs: POST an unknown feature", keep=err)
    P("/api/settings", {"labs": {"sparks": "off"}}, label="labs: POST a switch that isn't true or false", keep=err)
    P("/api/settings", {"labs": []}, label="labs: POST labs that isn't an object", keep=err)
    P("/api/settings", {"labs": {"sparks": False}}, label="labs: POST Sparks off", keep=labs)
    G("/", label="labs: GET / with Sparks off", keep=page)
    G("/api/ideas", label="labs: GET /api/ideas with Sparks off (kept, only hidden)", keep=ideas)
    for body in ({"action": "spark", "text": "a new one"}, {"action": "spark_pin", "id": 1},
                 {"action": "link", "id": 1, "to": 2, "kind": "rule"}, {"action": "unlink", "id": 2, "to": 1},
                 {"action": "pitch", "count": 1, "spark": 1}, {"action": "add", "title": "x", "spark": 1}):
        P("/api/ideas", body, label="labs: Sparks off: POST /api/ideas " + json.dumps(body, sort_keys=True))
    P("/api/ideas/spark-pic", {"id": 1, "data": "aGVsbG8="}, label="labs: Sparks off: POST /api/ideas/spark-pic")
    off = data() == before
    P("/api/settings", {"labs": {"sparks": True, "nudge_apply": True}}, label="labs: POST Sparks and nudge on",
      keep=labs)
    G("/", label="labs: GET / with Sparks on again", keep=page)
    G("/api/ideas", label="labs: GET /api/ideas with Sparks on again", keep=ideas)
    return ([] if off else ["labs: turning Sparks off changed my-notes (ideas, sparks or requests)"]) + \
        ([] if data() == before else ["labs: turning Sparks on again changed my-notes"])


# ---------------------------------------------------------------- compare

def diff(old, new, path=""):
    out = []
    if isinstance(old, dict) and isinstance(new, dict) and "|" not in old and "|" not in new:
        for k in sorted(set(old) | set(new)):
            p = "%s.%s" % (path, k) if path else k
            if k not in new:
                out.append("%s: gone (was %s)" % (p, json.dumps(old[k])[:120]))
            elif k not in old:
                out.append("%s: new (%s)" % (p, json.dumps(new[k])[:120]))
            else:
                out += diff(old[k], new[k], p)
    elif isinstance(old, list) and isinstance(new, list) and old[:1] == new[:1] == ["list"] \
            and len(old) == len(new) == 2:
        out += diff(old[1], new[1], path + "[]")
    elif old != new:
        out.append("%s: was %s, now %s" % (path or "(answer)", json.dumps(old)[:120], json.dumps(new)[:120]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true", help="compare with tools/dash_smoke.json")
    g.add_argument("--record", "--update", action="store_true", help="write tools/dash_smoke.json")
    ap.add_argument("--keep", action="store_true", help="leave the temp folder (its path is printed)")
    a = ap.parse_args()

    t0 = time.time()
    blenders = blender_count()
    tmp = tempfile.mkdtemp(prefix="dash_smoke_")
    root = os.path.join(tmp, "repo")
    proc, log = None, None
    try:
        make_tree(root)
        port = free_port()
        log = open(os.path.join(tmp, "server.log"), "w", encoding="utf8")
        proc = start_server(root, port, log)
        cl = Client(port)
        for _ in range(300):                     # up to 30 s for the server to listen
            if proc.poll() is not None:
                break
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
                break
            except OSError:
                time.sleep(0.1)
        if proc.poll() is not None:
            log.close()
            raise RuntimeError("the dashboard did not start:\n" + open(os.path.join(tmp, "server.log"),
                                                                          encoding="utf8").read()[-2000:])
        bad_imports, labs_problems = run_calls(cl, root)
        left = uncovered(scan_routes(route_sources(root)), cl.called)
        if proc.poll() is not None:
            raise RuntimeError("the dashboard stopped during the test")
    finally:
        kill_tree(proc)
        if log:
            log.close()
        if a.keep:
            print("temp folder kept:", tmp)
        else:
            for _ in range(5):                   # Windows can hold a file for a moment after the kill
                shutil.rmtree(tmp, ignore_errors=True)
                if not os.path.exists(tmp):
                    break
                time.sleep(0.5)

    problems = list(labs_problems)
    if bad_imports:
        problems += ["JS import: " + x for x in bad_imports]
    if left:
        problems += ["route in the dashboard that no call reached (add a call to tools/dash_smoke.py): " + x
                     for x in left]
    if blender_count() > blenders:
        problems.append("a Blender process started during the test")
    results = cl.results
    if a.record:
        with open(RECORD, "w", encoding="utf8", newline="\n") as f:
            json.dump(results, f, indent=1, sort_keys=False)
            f.write("\n")
        print("recorded %d answers to %s" % (len(results), os.path.relpath(RECORD, REPO)))
    else:
        try:
            old = json.load(open(RECORD, encoding="utf8"))
        except (OSError, ValueError) as e:
            old = {}
            problems.append("no recording to compare with (%s): run --record" % e)
        for k in old:
            if k not in results:
                problems.append("%s: not called any more" % k)
        for k in results:
            if k not in old:
                problems.append("%s: new call (run --record if it's meant)" % k)
            else:
                problems += ["%s: %s" % (k, d) for d in diff(old[k], results[k])]
    routes = len(scan_routes(route_sources(REPO)))
    print("dash_smoke: %d calls, %d routes in the dashboard, %d not reached, %.1f s" % (
        len(results), routes, len(left), time.time() - t0))
    for p in problems:
        print("  " + p)
    if problems:
        print("FAILED: %d problem(s)%s" % (len(problems), "" if a.record else
                                           " (if a change is meant: python tools/dash_smoke.py --record)"))
        return 1
    print("ok" if a.check else "")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nstopped (the server and the temp folder are cleaned up).")
        sys.exit(130)
