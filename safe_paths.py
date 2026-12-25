"""Video names: plain names only, so make_video.py never reads or writes outside bounce/clips.

From fejelude's fork (town-story-engine-codex), adapted: a name like "../somewhere", "C:/x" or "con" is refused
before any folder is made or touched.
"""
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.join(ROOT, "bounce", "clips")
NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}")
RESERVED = {"con", "prn", "aux", "nul"} | {p + str(n) for p in ("com", "lpt") for n in range(1, 10)}


def clip_dir(name, root=CLIPS):
    """-> the absolute folder for video `name` in `root`; ValueError (a sentence for the user) if it is unsafe."""
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError("%r is not a video name: use lowercase letters, digits, _ and - (like my_video-2), "
                         "at most 80 characters." % (name,))
    if name in RESERVED:
        raise ValueError("%r is a name Windows keeps for itself; pick another video name." % name)
    root = os.path.abspath(root)
    if os.path.islink(root):
        raise ValueError("bounce/clips must not be a symbolic link.")
    target = os.path.join(root, name)
    if os.path.islink(target):
        raise ValueError("bounce/clips/%s is a symbolic link; use a real folder." % name)
    if os.path.isdir(target):
        for dp, dns, fns in os.walk(target):                 # os.walk never follows links, so check each entry
            for n in dns + fns:
                if os.path.islink(os.path.join(dp, n)):
                    raise ValueError("bounce/clips/%s contains a symbolic link (%s); use a plain folder."
                                     % (name, os.path.relpath(os.path.join(dp, n), target)))
    return target
