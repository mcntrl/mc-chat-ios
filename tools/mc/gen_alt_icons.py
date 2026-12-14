#!/usr/bin/env python3
"""MIS-291: alternate app icons = colourways of the MC mark, cut from the primary icon.

The primary icon (ElementX/Resources/AppIcon.icon/Assets/AppIcon.png) is the orange mark on ink. Its red channel
separates the two cleanly (orange R=255, ink R=22), so it gives an anti-aliased mask of the exact mark; every
colourway is that mask composited fg-over-bg. Adding an icon = one line in COLOURWAYS + one entry in
MissionControlAppIcons.all (ElementX/Sources/AppHooks/Hooks/MissionControlAppearance.swift), then re-run:

    python3 tools/mc/gen_alt_icons.py
    python3 tools/mc/gen_alt_icons.py --skeuo   # MIS-294: Kraft's skeuomorphic set only (see SKEUO)

Writes ElementX/Resources/Assets.xcassets/MCAppIcons/AppIcon-<Id>.appiconset (1024 universal, alternate icon) and
MCIconPreview-<Id>.imageset (180 px, for the picker; alternate icons can't be loaded as images at runtime).
"""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# MIS-302: the primary icon is now Kraft's Astronaut, so the MC mark master moved here (byte-identical to the old primary).
SRC = os.path.join(ROOT, "tools/mc/mark-ink-1024.png")
PRIMARY_ICON = os.path.join(ROOT, "ElementX/Resources/AppIcon.icon/Assets/AppIcon.png")
OUT = os.path.join(ROOT, "ElementX/Resources/Assets.xcassets/MCAppIcons")

INK, ORANGE, PAPER = "#16130E", "#FF4A1C", "#F2EFE7"
# id: (mark, background). Since MIS-302 every colourway, Ink included, is an alternate icon.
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


SKEUO_DIR = os.path.join(ROOT, "docs/icon-concepts/skeuo")
# MIS-294: Kraft's skeuomorphic icons, id -> picker label, in picker order. Source: docs/icon-concepts/skeuo/<id>.png
# (1024 px, full bleed, no text; do not redraw). Each id also needs a line in MCAppIcon.realistic and its
# AppIcon-<Id> name in ASSETCATALOG_COMPILER_ALTERNATE_APPICON_NAMES (ElementX/SupportingFiles/target.yml).
# MIS-302: the primary icon (Astronaut). --skeuo writes it into AppIcon.icon (flat, opaque, full bleed; the system
# derives tinted from the single layer) and makes its picker preview. It is not an alternate.
PRIMARY = ("astronaut", "Astronaut")
SKEUO = {
    "headset": "Headset",
    "hotline": "Hotline",
    "squawkbox": "Squawk Box",
    # MIS-312: dark variations of Squawk Box (Eddie 14 Dec: A, B and E). Sources gunmetal/crackle/go from squawk_dark.py.
    "squawkgunmetal": "Gunmetal",
    "squawkblack": "Console Black",
    "squawkgo": "Go",
    "commkeys": "Comm Keys",
    "ptube": "Tube Mail",
    "crt": "CRT",
    "patch": "Mission Patch",
}


# MIS-312: realistic icons that have dark art get a real iOS dark slot: id -> SKEUO id whose rendering is the dark
# image. Every other realistic icon has one drawing only, so its dark slot repeats the light image (iOS then shows the
# same icon in dark mode; there is no dark art for them, and auto-darkening skeuomorphic art looks muddy). The dark
# source stays separately selectable under its own id.
DARK = {
    "squawkbox": "squawkgunmetal",
}


def appiconset(name, light, tinted, dark=None):
    d = os.path.join(OUT, f"AppIcon-{name}.appiconset")
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    Image.open(light).save(os.path.join(d, "light.png"), optimize=True)
    Image.open(dark or light).save(os.path.join(d, "dark.png"), optimize=True)
    Image.open(tinted).save(os.path.join(d, "tinted.png"), optimize=True)
    img = {"idiom": "universal", "platform": "ios", "size": "1024x1024"}
    write_json(os.path.join(d, "Contents.json"), {"images": [
        dict(img, filename="light.png"),
        dict(img, filename="dark.png", appearances=[{"appearance": "luminosity", "value": "dark"}]),
        dict(img, filename="tinted.png", appearances=[{"appearance": "luminosity", "value": "tinted"}]),
    ], "info": {"author": "tools/mc/gen_alt_icons.py", "version": 1}})


def skeuo():
    """One flat rendering per icon for light and dark; tinted is greyscale luminance (same recipe as Astrocast MIS-284)."""
    if not SKEUO:
        sys.exit("SKEUO is empty: add Kraft's ids and labels first")
    work = tempfile.mkdtemp(prefix="mc-skeuo-")
    for icon_id in SKEUO:
        src = os.path.join(SKEUO_DIR, f"{icon_id}.png")
        if not os.path.exists(src):
            sys.exit(f"missing source art {src}")
        name = icon_id[0].upper() + icon_id[1:]
        light, tinted = (os.path.join(work, f"{icon_id}-{v}.png") for v in ("light", "tinted"))
        subprocess.run(["magick", src, "-resize", "1024x1024!", "-background", "black", "-alpha", "remove",
                        "-alpha", "off", "-strip", "-define", "png:color-type=2", light], check=True)
        subprocess.run(["magick", light, "-colorspace", "Gray", "-auto-level", "-define", "png:color-type=2", tinted],
                       check=True)
        dark = None
        if icon_id in DARK:
            dark = os.path.join(work, f"{icon_id}-dark.png")
            subprocess.run(["magick", os.path.join(SKEUO_DIR, f"{DARK[icon_id]}.png"), "-resize", "1024x1024!",
                            "-background", "black", "-alpha", "remove", "-alpha", "off", "-strip",
                            "-define", "png:color-type=2", dark], check=True)
        appiconset(name, light, tinted, dark)
        d = os.path.join(OUT, f"MCIconPreview-{name}.imageset")
        os.makedirs(d, exist_ok=True)
        Image.open(light).resize((180, 180), Image.LANCZOS).save(os.path.join(d, "preview.png"), optimize=True)
        write_json(os.path.join(d, "Contents.json"), {
            "images": [{"filename": "preview.png", "idiom": "universal"}],
            "info": {"author": "tools/mc/gen_alt_icons.py", "version": 1}})
        print("skeuo", icon_id, SKEUO[icon_id])
    pid, plabel = PRIMARY
    src = os.path.join(SKEUO_DIR, f"{pid}.png")
    subprocess.run(["magick", src, "-resize", "1024x1024!", "-background", "black", "-alpha", "remove",
                    "-alpha", "off", "-strip", "-define", "png:color-type=2", PRIMARY_ICON], check=True)
    name = pid[0].upper() + pid[1:]
    d = os.path.join(OUT, f"MCIconPreview-{name}.imageset")
    os.makedirs(d, exist_ok=True)
    Image.open(PRIMARY_ICON).resize((180, 180), Image.LANCZOS).save(os.path.join(d, "preview.png"), optimize=True)
    write_json(os.path.join(d, "Contents.json"), {
        "images": [{"filename": "preview.png", "idiom": "universal"}],
        "info": {"author": "tools/mc/gen_alt_icons.py", "version": 1}})
    print("primary", pid, plabel)
    print("alternate names:", " ".join("AppIcon-" + i[0].upper() + i[1:] for i in SKEUO))


def main():
    if "--skeuo" in sys.argv:
        skeuo()
        return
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
