#!/usr/bin/env python3
"""MIS-291: alternate app icons = colourways of the MC mark, cut from the primary icon.

The primary icon (ElementX/Resources/AppIcon.icon/Assets/AppIcon.png) is the orange mark on ink. Its red channel
separates the two cleanly (orange R=255, ink R=22), so it gives an anti-aliased mask of the exact mark; every
colourway is that mask composited fg-over-bg. Adding an icon = one line in COLOURWAYS + one entry in
MissionControlAppIcons.all (ElementX/Sources/AppHooks/Hooks/MissionControlAppearance.swift), then re-run:

    python3 tools/mc/gen_alt_icons.py

Writes ElementX/Resources/Assets.xcassets/MCAppIcons/AppIcon-<Id>.appiconset (1024 universal, alternate icon) and
MCIconPreview-<Id>.imageset (180 px, for the picker; alternate icons can't be loaded as images at runtime).
"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "ElementX/Resources/AppIcon.icon/Assets/AppIcon.png")
OUT = os.path.join(ROOT, "ElementX/Resources/Assets.xcassets/MCAppIcons")

INK, ORANGE, PAPER = "#16130E", "#FF4A1C", "#F2EFE7"
# id: (mark, background). "ink" is the primary icon; it gets a preview only.
COLOURWAYS = {
    "ink": (ORANGE, INK),
    "orange": (INK, ORANGE),
    "paper": (ORANGE, PAPER),
    "mono": ("#FFFFFF", "#000000"),
    "amber": ("#FFB020", "#120D02"),
    "green": ("#3DFF7A", "#04140A"),
    "ice": ("#8FDCFF", "#06121F"),
}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def write_json(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def main():
    src = Image.open(SRC).convert("RGB")
    if src.size != (1024, 1024):
        sys.exit(f"expected a 1024 px primary icon, got {src.size}")
    r = src.split()[0]
    lo, hi = rgb(INK)[0], rgb(ORANGE)[0]
    mask = r.point(lambda v: max(0, min(255, round((v - lo) * 255 / (hi - lo)))))

    os.makedirs(OUT, exist_ok=True)
    write_json(os.path.join(OUT, "Contents.json"), {"info": {"author": "xcode", "version": 1}})
    for icon_id, (fg, bg) in COLOURWAYS.items():
        art = Image.composite(Image.new("RGB", src.size, rgb(fg)), Image.new("RGB", src.size, rgb(bg)), mask)
        name = icon_id[0].upper() + icon_id[1:]
        if icon_id != "ink":
            d = os.path.join(OUT, f"AppIcon-{name}.appiconset")
            os.makedirs(d, exist_ok=True)
            art.save(os.path.join(d, "icon.png"), optimize=True)
            write_json(os.path.join(d, "Contents.json"), {
                "images": [{"filename": "icon.png", "idiom": "universal", "platform": "ios", "size": "1024x1024"}],
                "info": {"author": "tools/mc/gen_alt_icons.py", "version": 1}})
        d = os.path.join(OUT, f"MCIconPreview-{name}.imageset")
        os.makedirs(d, exist_ok=True)
        art.resize((180, 180), Image.LANCZOS).save(os.path.join(d, "preview.png"), optimize=True)
        write_json(os.path.join(d, "Contents.json"), {
            "images": [{"filename": "preview.png", "idiom": "universal"}],
            "info": {"author": "tools/mc/gen_alt_icons.py", "version": 1}})
        print(icon_id, fg, "on", bg)


if __name__ == "__main__":
    main()
