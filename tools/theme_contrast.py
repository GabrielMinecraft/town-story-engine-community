"""Contrast check for the dashboard themes (tools/themes.css), WCAG 2 ratios worked out from the CSS itself.

    python tools/theme_contrast.py            every theme: the pairs below, and FAIL lines for any under the bar
    python tools/theme_contrast.py --all      also print the pairs that pass

What is checked, per [data-look=...] block: text, dim, faint and the status colours (ok, warn, bad, info, note-ink,
accent) on bg, surface and surface2; text and dim on surface3; accent-ink on accent; each status colour on its own
-soft background laid over the surface (see-through colours are blended first). The bar is 4.5:1 (normal text),
7:1 for high_contrast and high_contrast_light. Exit code 1 when anything fails, so it can run in CI.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSS = os.path.join(HERE, "themes.css")
BAR = dict(high_contrast=7.0, high_contrast_light=7.0)
INKS = ("text", "dim", "faint", "ok", "warn", "bad", "info", "note-ink", "accent")


def parse(path=CSS):
    """{theme: {var: value}} for every [data-look=name]{...} block."""
    css = re.sub(r"/\*.*?\*/", "", open(path, encoding="utf8").read(), flags=re.S)
    out = {}
    for m in re.finditer(r"\[data-look=(\w+)\]\{([^}]*)\}", css):
        v = out.setdefault(m.group(1), {})
        for k, val in re.findall(r"--([\w-]+):([^;]+)", m.group(2)):
            v[k] = val.strip()
    return out


def rgba(s):
    """#rgb / #rrggbb / rgba(r,g,b,a) -> (r, g, b, a), or None for anything else (gradients, var(...))."""
    s = s.strip()
    m = re.match(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$", s)
    if m:
        h = m.group(1)
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (1.0,)
    m = re.match(r"^rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)$", s)
    if m:
        return (float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4) or 1))
    return None


def over(fg, bg):
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3)) + (1.0,)


def lum(c):
    def ch(x):
        x /= 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def pairs(v):
    """[(ink name, background name, ratio)] for one theme's variables."""
    col = {k: rgba(x) for k, x in v.items()}
    base = col.get("surface") or col.get("bg")
    out = []

    def add(ink, bgname, bgc):
        c = col.get(ink)
        if c and bgc:
            out.append((ink, bgname, ratio(over(c, bgc), bgc)))
    for bgname in ("bg", "surface", "surface2"):
        for ink in INKS:
            add(ink, bgname, col.get(bgname) and over(col[bgname], base))
    for ink in ("text", "dim"):
        add(ink, "surface3", col.get("surface3") and over(col["surface3"], base))
    add("accent-ink", "accent", col.get("accent") and over(col["accent"], base))
    for k in ("ok", "warn", "bad", "info", "accent"):
        soft = col.get(k + "-soft")
        if soft and base:
            add(k, k + "-soft", over(soft, base))
    return out


def main(argv):
    show_all = "--all" in argv
    bad = 0
    for theme, v in parse().items():
        bar = BAR.get(theme, 4.5)
        ps = pairs(v)
        fails = [p for p in ps if p[2] < bar]
        bad += len(fails)
        print("%-20s %s  (bar %.1f:1, lowest %.2f:1 %s on %s)" % (
            theme, "FAIL %d" % len(fails) if fails else "ok", bar, *min((p[2], p[0], p[1]) for p in ps)))
        for ink, bgn, r in ps if show_all else fails:
            print("    %-5s %-10s on %-12s %.2f:1" % ("FAIL" if r < bar else "", ink, bgn, r))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
