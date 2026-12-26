"""Render a preview for every avatar in assets/avatars_classic/ into avatars_classic/previews/<name>_full.webp
(+ <name>_close.webp). Blender draws PNGs; they're turned into WebP right after (tools/asset_previews.py to_webp).

    python tools/avatar_previews.py                  # render all avatars
    python tools/avatar_previews.py --only kai,nora  # render specific avatars
    python tools/avatar_previews.py --missing        # only render avatars without a preview yet
    python tools/avatar_previews.py --only myavatar,kai,nora --sheet Project/<name>/cast_sheet.jpg
"""
import argparse
import glob
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))
import thumb  # noqa: E402
import asset_previews as AP  # noqa: E402

PREVIEWS_DIR = AP.CHAR_OUT


def _preview(name):
    """The preview image for an avatar: <name>_full (the renderer's full-body shot), else the old <name>; WebP or a
    PNG not converted yet."""
    return AP.character_picture(name)


def build_sheet(names, out_path):
    from PIL import Image, ImageDraw, ImageFont

    if not names:
        return
    cell_w, cell_h, label_h, pad = 320, 420, 46, 18
    cols = min(len(names), 4 if len(names) <= 8 else 5)
    rows = math.ceil(len(names) / cols)
    sheet = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * (cell_h + label_h) + (rows + 1) * pad), (238, 240, 244))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arialbd.ttf", 24)
    except Exception:
        font = ImageFont.load_default()

    for idx, name in enumerate(names):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = pad + r * (cell_h + label_h + pad)
        draw.rounded_rectangle([x0, y0, x0 + cell_w, y0 + cell_h + label_h], radius=14, fill=(255, 255, 255), outline=(215, 219, 226), width=2)
        p = _preview(name)
        if p:
            im = Image.open(p).convert("RGBA")
            im.thumbnail((cell_w - 20, cell_h - 16), Image.LANCZOS)
            px = x0 + (cell_w - im.width) // 2
            py = y0 + (cell_h - im.height) // 2
            sheet.paste(im, (px, py), im)
        bbox = draw.textbbox((0, 0), name, font=font)
        tw = bbox[2] - bbox[0]
        draw.text((x0 + (cell_w - tw) // 2, y0 + cell_h + 8), name, fill=(30, 34, 42), font=font)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    sheet.save(out_path, quality=92)
    print(f"Cast sheet ({len(names)} characters) -> {out_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None, help="comma-separated avatar names")
    ap.add_argument("--missing", action="store_true", help="skip avatars that already have a preview")
    ap.add_argument("--sheet", default=None, help="save a labeled cast sheet image (e.g. Project/<name>/cast_sheet.jpg)")
    ap.add_argument("--res", type=int, default=640, help="image height in px (width is 0.75*res)")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--engine", default="cycles", choices=["cycles", "eevee"])
    args = ap.parse_args()

    all_names = sorted(
        os.path.basename(os.path.dirname(p))
        for p in glob.glob(os.path.join(ROOT, "assets", "avatars_classic", "*", "avatar.json"))
    )
    if args.only:
        wanted = [n.strip() for n in args.only.split(",") if n.strip()]
        names = [n for n in wanted if n in all_names]
        missing_cast = [n for n in wanted if n not in all_names]
        if missing_cast:
            sys.exit(f"Character(s) not found in assets/avatars_classic/: {', '.join(missing_cast)}")
    else:
        names = all_names

    to_render = [n for n in names if not _preview(n)] if (args.missing or args.sheet) else list(names)

    if to_render:
        os.makedirs(PREVIEWS_DIR, exist_ok=True)
        specs = {n: dict(avatar=n, pose="rest", face="smile", yaw=-8) for n in to_render}
        st, order = thumb.bake(specs)
        thumb.run_blender(
            dict(
                mode="previews",
                chars=st,
                joint_order=order,
                out=PREVIEWS_DIR,
                res=args.res,
                samples=args.samples,
                engine=args.engine,
            )
        )
        AP.webp_folder(PREVIEWS_DIR)
        print(f"Done: {len(to_render)} preview(s) in {PREVIEWS_DIR}")
    elif not args.sheet:
        print("All avatar previews already exist.")

    if args.sheet:
        build_sheet(names, args.sheet)


if __name__ == "__main__":
    main()
