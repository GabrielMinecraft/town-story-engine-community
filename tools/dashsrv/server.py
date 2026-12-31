"""The HTTP side of the dashboard: Handler (the Host and X-Dashboard guards, the page and its files, /file/ with
byte ranges, sent in 1 MB pieces) and the route list it answers from, made of each area module's GET and POST tables.
LAN_MODE is set by tools/dashboard.py serve() (--lan) and read on every request, so it is always looked up here
(server.LAN_MODE), never copied."""
import json
import mimetypes
import os
import re
from http.server import BaseHTTPRequestHandler
from urllib.parse import unquote, urlparse

from dashsrv.common import DASH, FILE_ROOTS, FONTS, PAGE_FILE, ROOT, STATIC, TOOLS, VENDOR, read_text, video_names
from dashsrv import assets, health, ideas, prefs, render, stage, studio, tools_runs, videos
import settings as ST


# ---------------------------------------------------------------- the route list

# a route table row is (path, function) or (path, function, "unquote"): an exact path, a compiled pattern, or a
# "^...$" pattern with these in it. <video> must be a video (else 404 "no such video", the check about 20 routes
# share); the function gets the handler and the pattern's groups. Exact paths are looked up first, then the patterns
# in table order (they don't overlap, except where a table says so).
ROUTE_PARTS = {"<video>": r"(?P<video>[A-Za-z0-9_\-]+)", "<name>": r"([A-Za-z0-9_\-]+)", "<n>": r"(\d+)"}


def route_tables(*tables):
    exact, patterns = {}, []
    for table in tables:
        for pat, fn, *opts in table:
            if isinstance(pat, str) and not pat.startswith("^"):
                exact[pat] = fn
                continue
            if isinstance(pat, str):
                for k, v in ROUTE_PARTS.items():
                    pat = pat.replace(k, v)
                pat = re.compile(pat)
            patterns.append((pat, fn, "unquote" in opts))
    return exact, patterns


ROUTES = dict(GET=route_tables(assets.GET, videos.GET, studio.GET, ideas.GET, health.GET, prefs.GET, stage.GET,
                               tools_runs.GET, render.GET),
              POST=route_tables(assets.POST, videos.POST, studio.POST, ideas.POST, health.POST, prefs.POST,
                                stage.POST, tools_runs.POST, render.POST))


class Handler(BaseHTTPRequestHandler):
    server_version = "TownDashboard"

    def log_message(self, fmt, *args):  # keep the terminal quiet
        pass

    def handle(self):
        try:
            super().handle()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass  # the browser hung up mid-request (normal when switching pages quickly): no traceback

    def _host_ok(self):
        # refuse DNS-rebinding: only answer requests addressed to this machine
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        if host in ("127.0.0.1", "localhost", "::1"):
            return True
        if LAN_MODE:  # --lan: also answer requests addressed to a private (home network) IP
            import ipaddress
            try:
                return ipaddress.ip_address(host).is_private
            except ValueError:
                return False
        return False

    def _send(self, code, body, ctype="text/plain; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj):
        self._send(200, json.dumps(obj), "application/json")

    def _route(self, method, path, missing):
        """Answer from the route tables; `missing` is the 404's text when no route matches."""
        exact, patterns = ROUTES[method]
        if path in exact:
            return exact[path](self)
        for pat, fn, unquoted in patterns:
            m = pat.match(unquote(path) if unquoted else path)
            if m:
                if "video" in pat.groupindex and m.group("video") not in video_names():
                    return self._send(404, "no such video")
                return fn(self, *m.groups())
        self._send(404, missing)

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, "forbidden")
        path = unquote(urlparse(self.path).path)
        if path == "/":                              # the saved theme goes in before the first paint (no flash)
            t = ST.theme()                               # and Golden Lantern's switch and chime. Auto: the
            labs = ST.labs()                             # script after <body> picks light or dark first. Labs
            page = read_text(PAGE_FILE, 10 ** 7).replace(    # (#107): every feature in it, and the ones turned off
                'data-look="studio_dark"', 'data-look="%s" data-pref="%s" data-gamify="%s" data-chime="%s" data-level="%s"'
                ' data-labs="%s" data-labs-off="%s"' % (
                    ST.AUTO["dark"] if t == "auto" else t, t,
                    "on" if ST.flag("gamify") else "off", "on" if ST.flag("unlock_sound") else "off", ST.level(),
                    " ".join(x["key"] for x in labs), " ".join(x["key"] for x in labs if not x["on"])), 1)
            return self._send(200, page, "text/html; charset=utf-8")
        if path in FONTS and os.path.isfile(FONTS[path]):
            with open(FONTS[path], "rb") as f:
                return self._send(200, f.read(), "font/ttf")
        if path in STATIC:
            p = os.path.join(TOOLS, path.lstrip("/"))
            return self._send(200, read_text(p, 10 ** 7), STATIC[path] + "; charset=utf-8")
        if path.startswith("/dash/"):
            full = os.path.realpath(os.path.join(DASH, path[len("/dash/"):]))
            if not full.startswith(os.path.realpath(DASH) + os.sep) or not full.endswith((".js", ".json")) \
                    or not os.path.isfile(full):
                return self._send(404, "not found")
            return self._send(200, read_text(full, 10 ** 7), "application/json; charset=utf-8" if full.endswith(".json")
                              else "text/javascript; charset=utf-8")       # .json: Home's splashes.json (#97)
        if path.startswith("/vendor/"):
            full = os.path.realpath(os.path.join(VENDOR, path[len("/vendor/"):]))
            if not full.startswith(os.path.realpath(VENDOR) + os.sep) or not os.path.isfile(full):
                return self._send(404, "not found")
            with open(full, "rb") as f:
                return self._send(200, f.read(), "text/javascript; charset=utf-8" if full.endswith(".js")
                                  else "text/plain; charset=utf-8")
        if path.startswith("/file/"):
            return self._file(path[len("/file/"):])
        self._route("GET", path, "not found")

    def do_POST(self):
        if not self._host_ok():
            return self._send(403, "forbidden")
        # a custom header forces a CORS preflight, so other websites can't trigger this
        if self.headers.get("X-Dashboard") != "1":
            return self._send(403, "forbidden")
        self._route("POST", urlparse(self.path).path, "no such video")   # (POST paths aren't unquoted)

    def _body(self, limit=65536):
        """JSON request body (max 64 KB unless a route allows more); None after sending an error."""
        n = int(self.headers.get("Content-Length") or 0)
        if n > limit:
            self._send(413, "too big")
            return None
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            self._send(400, "bad json")
            return None
        if not isinstance(body, dict):
            self._send(400, "bad json")
            return None
        return body

    def _file(self, rel):
        full = os.path.realpath(os.path.join(ROOT, rel))
        allowed = [os.path.realpath(b) + os.sep for b in FILE_ROOTS]
        if not any(full.startswith(a) for a in allowed) or not os.path.isfile(full):
            return self._send(404, "not found")
        size = os.path.getsize(full)
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)$", rng or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
            else:  # suffix range: last N bytes
                start = max(0, size - int(m.group(2)))
            if start > end or start >= size:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        try:
            with open(full, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass  # the browser stopped loading (normal when scrubbing video)


LAN_MODE = False                         # --lan: set by tools/dashboard.py serve()
