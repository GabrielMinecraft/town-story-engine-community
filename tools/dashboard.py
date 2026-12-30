"""A local web page for reviewing videos: every approval stop in one place.

    python make_video.py dashboard [--port 8765] [--no-open] [--lan]

Opens on "What needs you" (renders, open notes, stops waiting for approval, check results, videos ready to upload,
ideas marked "next"). Shows each video in bounce/clips/<name>/ and Project/<name>/ with its stage, script, voice (play
it here: the assistant can't hear audio), cast sheet, pre-production docs, storyboard sheets, the rendered video, the
render logs, and a button that runs `check` in the background (its output streams in). Titles and status come from
my-notes/video-ledger.md. The side rail has the pages (Home, Videos, Ideas, Assets, Studio, History, Moves, Channel,
Notes, Health, Settings) and a find box (icons only on narrow windows, a bar along the bottom on phones). Its look is a theme from tools/themes.css, picked
on the Settings page (settings.json "theme", default studio_dark) and written into the page before it's sent;
the Videos page shows every video as a cover picture (/poster/<name>) with its stages. The Studio page is a little
pixel-art office (from kimcm86's studio/office.html) whose rooms are the pipeline and whose staff are the cartoon;
it feeds its "!" badges, rooms and lists from /api/videos and /api/home, and clicking a video character (or anything
waiting on you) opens an action card that can approve a stop, run `check`, start a preview or stop a render through
the same endpoints the video page uses. Each set on the Assets page has a 3D button: tools/set3d.js spins around the set
in three.js (tools/vendor/three, served at /vendor/), from a model bounce/tools/set_glb.py exports on demand
(/api/set3d/<set>). Press ? for keyboard shortcuts.

It writes only what its buttons say: review notes/approvals, ideas, scores, upload text, clean-ups, new, duplicated,
renamed and binned videos (tools/video_admin.py; a delete moves the folders to bounce/clips/.bin/), settings.json
fields (Settings page; keys.env is never shown or changed), and renders ("Make a new preview", or "redo" one beat with
story_render.py --segs at the size the other beats were drawn at; one render at a time, with a Stop button).
Listens on 127.0.0.1 only, unless --lan (for trying it on a phone on the same Wi-Fi): then on every interface,
answering requests addressed to a private IP too; there is no login, so only on a trusted network. Standard library only. The page itself is tools/dashboard_page.html (markup; its CSS is tools/dashboard.css) and its
code is the ES modules in tools/dash/ (served at /dash/; main.js is the entry point, core.js the shared helpers, one
module per page, studio.js the Studio page with tools/studio.css and studio_look.js its floors, doors and lighting,
stage.js the stage editor). No build step: these,
the CSS files and themes.css are read on every load, so a change shows after a browser refresh (no restart).

This file is only the entry point: serve() and the command line. The server is the package tools/dashsrv/ (#104), one
module per area, each with the functions behind its pages and a route table (GET / POST rows of a path or pattern and
the function that answers it): common (paths, a video's files, the ledger, _kill_tree), videos, studio, ideas, assets,
health, prefs (settings, script and captions), stage (the stage editor), tools_runs (compare, pacing, Fewer cuts, the
check job), render (the render job and Stop), and server (Handler, the route list, LAN_MODE).
"""
import os
import sys
import threading
import webbrowser
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dashsrv.common import refresh_catalogues  # noqa: E402
from dashsrv import server  # noqa: E402
import settings as ST  # noqa: E402


def serve(port=8765, open_browser=True, lan=False):
    server.LAN_MODE = lan                # read by Handler._host_ok on every request (never copied)
    refresh_catalogues()                 # note the asset sources' times, to reload them when they change
    ST.seed_notes()                      # blank personal notes (ledger, channel stats...) when missing
    httpd = ThreadingHTTPServer(("0.0.0.0" if lan else "127.0.0.1", port), server.Handler)
    url = "http://127.0.0.1:%d/" % port
    print("Dashboard running at " + url)
    if lan:
        print("LAN mode: reachable from other devices on this network (no login). Use a trusted network only.")
    print("Leave this window open while you use it. Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true", help="don't open the browser")
    ap.add_argument("--lan", action="store_true", help="also listen on the home network (for testing on a phone)")
    a = ap.parse_args()
    serve(a.port, not a.no_open, a.lan)
