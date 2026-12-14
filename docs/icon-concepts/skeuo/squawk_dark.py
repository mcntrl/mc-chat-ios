#!/usr/bin/env python3
"""MC Chat: dark variations of the Squawk Box icon (W10, 14 Dec 2026). Original artwork, hand-built SVG.
Derived from our own squawkbox() in ~/mission-control-site/mc-chat-icon-concepts/mcchat_skeuo.py (helpers imported
from there so finish and lighting match the family). 1024 px, opaque, full bleed, no text.

    python3 squawk_dark.py            -> <id>.svg, <id>.png, small/<id>-{180,120,60}.png, sheet.png, check-light.png
Needs rsvg-convert + ImageMagick + Pillow."""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.expanduser('~/mission-control-site/mc-chat-icon-concepts'))
from mcchat_skeuo import lin, rad, svg, conic, ramp, aniso, STEEL  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
# Brand, read from ~/mission-control-site/site/css (:root): --ink #16130E, --orange #FF4A1C, --paper #F2EFE7
INK, ORANGE, PAPER = '#16130E', '#FF4A1C', '#F2EFE7'

AMBER = dict(jewel=[(0, '#fff6dc'), (0.25, '#ffc27c'), (0.6, '#ff6a1f'), (1, '#9a2c04')], glow='#ff6a1f', halo='#ffd9a0', rim='#5a1602')
MCORANGE = dict(jewel=[(0, '#fff1e6'), (0.22, '#ffb08c'), (0.6, ORANGE), (1, '#8a1f04')], glow=ORANGE, halo='#ffc8a8', rim='#5a1602')
GREEN = dict(jewel=[(0, '#f2ffe4'), (0.25, '#a8ff84'), (0.6, '#2bd24a'), (1, '#075c1c')], glow='#35f05a', halo='#c8ffb8', rim='#053d12')

CREAM = dict(g=[(0, '#f4ecd8'), (0.55, '#d9cdb0'), (0.8, '#ac9f7e'), (1, '#746a50')], top=[(0, '#efe7d2'), (1, '#cfc3a4')], rib='#5d5440')
PAPERKEY = dict(g=[(0, PAPER), (0.55, '#dcd8cc'), (0.8, '#aaa69a'), (1, '#6e6b62')], top=[(0, PAPER), (1, '#d6d2c6')], rib='#55524a')
OLIVEKEY = dict(g=[(0, '#d9dccb'), (0.55, '#b9bda8'), (0.8, '#8c907c'), (1, '#5c6050')], top=[(0, '#d4d8c6'), (1, '#b2b6a0')], rib='#474a3c')

CHROME = dict(out=[(0, '#f2f4f6'), (0.45, '#737a84'), (1, '#14171c')], inn=[(0, '#0c0e12'), (0.5, '#454b54'), (1, '#c9cdd2')])
DARKCHROME = dict(out=[(0, '#aeb4bb'), (0.4, '#4a5059'), (1, '#07080a')], inn=[(0, '#050608'), (0.55, '#2a2f36'), (1, '#8a9098')])
BLACKCHROME = dict(out=[(0, '#7c8188'), (0.4, '#2c3036'), (1, '#030304')], inn=[(0, '#020203'), (0.55, '#1c1f24'), (1, '#5e636a')])
BRASS = dict(out=[(0, '#ffb890'), (0.4, '#a8401c'), (1, '#2a0c04')], inn=[(0, '#1a0703'), (0.55, '#5e2410'), (1, '#e07a4c')])

THEMES = {
    # id: (letter, label, params)
    'gunmetal': ('A', 'Gunmetal', dict(
        plate=[(0, '#565c66'), (0.3, '#3a3f48'), (0.62, '#23272e'), (1, '#30353d')], tex='brush', bw=0.34, bk=0.55, sheen=0.22,
        bezel=CHROME, dome=[(0, '#8c939c'), (0.45, '#4b515a'), (0.85, '#22262c'), (1, '#101216')], pitch=38, hr=12.5, hhi=0.30,
        panel=[(0, '#020306'), (0.2, '#06080e'), (1, '#10141f')], lamp=AMBER, key=CREAM, screw=0.28, spill=0.0)),
    'crackle': ('B', 'Console Black', dict(
        plate=[(0, '#2a2b2d'), (0.5, '#1a1b1d'), (1, '#0e0f10')], tex='crackle', sheen=0.14,
        bezel=CHROME, dome=[(0, '#9aa0a8'), (0.45, '#535962'), (0.85, '#24282e'), (1, '#101216')], pitch=38, hr=12.5, hhi=0.32,
        panel=[(0, '#000'), (0.2, '#050505'), (1, '#121212')], lamp=AMBER, key=CREAM, screw=0.15, spill=0.0)),
    'nightshift': ('C', 'Night Shift', dict(
        plate=[(0, '#23262c'), (0.3, '#16181d'), (0.62, '#0c0d11'), (1, '#121419')], tex='brush', bw=0.16, bk=0.5, sheen=0.08,
        bezel=DARKCHROME, dome=[(0, '#4a4f57'), (0.45, '#25282e'), (0.85, '#101216'), (1, '#060709')], pitch=38, hr=12.5, hhi=0.16,
        panel=[(0, '#000'), (0.2, '#030304'), (1, '#0a0a0e')], lamp=AMBER, key=CREAM, screw=0.6, spill=1.0, keydim=0.22)),
    'mc': ('D', 'Mission Control', dict(
        plate=[(0, '#3a332a'), (0.3, '#241f18'), (0.62, INK), (1, '#1d1912')], tex='matte', sheen=0.12,
        bezel=BRASS, dome=[(0, '#5a5145'), (0.45, '#342e25'), (0.85, '#1a1711'), (1, '#0c0a07')], pitch=38, hr=12.5, hhi=0.2,
        panel=[(0, '#050403'), (0.2, '#0a0806'), (1, '#1a1610')], lamp=MCORANGE, key=PAPERKEY, screw=0.3, spill=0.35)),
    'go': ('E', 'Go', dict(
        plate=[(0, '#4a5248'), (0.3, '#30372f'), (0.62, '#1c211c'), (1, '#272d26')], tex='brush', bw=0.26, bk=0.55, sheen=0.16,
        bezel=DARKCHROME, dome=[(0, '#7d857c'), (0.45, '#434a43'), (0.85, '#1e231e'), (1, '#0d100d')], pitch=38, hr=12.5, hhi=0.26,
        panel=[(0, '#010301'), (0.2, '#040805'), (1, '#0d150f')], lamp=GREEN, key=OLIVEKEY, screw=0.35, spill=0.45)),
    'flat': ('F', 'Flat', dict(flat=True)),
}
ORDER = ['gunmetal', 'crackle', 'nightshift', 'mc', 'go', 'flat']


def screw(x, y, dark, r=26, ang=-0.62):
    dx, dy = 0.58 * r * math.cos(ang), 0.58 * r * math.sin(ang)
    i = 'sc%d_%d' % (x, y)
    return ('<clipPath id="%s"><circle cx="%d" cy="%d" r="%d"/></clipPath>' % (i, x, y, r)
            + '<circle cx="%d" cy="%d" r="%d" fill="#000" opacity="0.6" filter="url(#blur8)"/>' % (x + 3, y + 5, r + 3)
            + '<g clip-path="url(#%s)">' % i + conic(x, y, r + 4, lambda a, k: ramp(STEEL, aniso(a, 0.7, 3, 0.2)), 60)
            + '<circle cx="%d" cy="%d" r="%d" fill="#05060a" opacity="%s"/></g>' % (x, y, r + 2, dark)
            + '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#050608" stroke-width="2.5"/>' % (x, y, r)
            + '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#fff" stroke-width="1.5" opacity="%.2f"/>' % (x, y, r - 3, 0.45 * (1 - dark))
            + '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#050608" stroke-width="%.1f" stroke-linecap="round"/>' % (x - dx, y - dy, x + dx, y + dy, r * 0.27))


def holes(gx, gy, gr, pitch, hr, hi, inset=34, fill='#030405'):
    out, row, y = '', 0, gy - gr
    # centre the lattice on the grille so it is symmetric
    y = gy - math.floor(gr / (pitch * 0.866)) * pitch * 0.866
    while y < gy + gr:
        x = gx - math.floor(gr / pitch) * pitch + (pitch / 2 if row % 2 else 0)
        while x < gx + gr:
            if math.hypot(x - gx, y - gy) < gr - inset - hr * 0.6:
                if hi:
                    out += '<circle cx="%.1f" cy="%.1f" r="%s" fill="#fff" opacity="%s"/>' % (x + 2, y + 2.6, hr, hi)
                out += '<circle cx="%.1f" cy="%.1f" r="%s" fill="%s"/>' % (x, y, hr, fill)
            x += pitch
        y += pitch * 0.866
        row += 1
    return out


def box(p):
    gx, gy, gr = 512, 392, 292
    L, K = p['lamp'], p['key']
    lx, ly = 270, 832
    kd = p.get('keydim', 0.0)
    facets = ''.join('<line x1="%d" y1="%d" x2="%.1f" y2="%.1f" stroke="#fff" stroke-width="2" opacity="0.28"/>' % (
        lx, ly, lx + 50 * math.cos(k * math.pi / 8), ly + 50 * math.sin(k * math.pi / 8)) for k in range(16))
    ribs = ''.join('<rect x="%d" y="778" width="9" height="78" rx="4.5" fill="%s" opacity="0.7"/><rect x="%d" y="778" width="3" height="78" rx="1.5" fill="#fff" opacity="0.5"/>' % (x, K['rib'], x + 9)
                   for x in range(580, 700, 26))
    defs = ''.join([
        lin('plate', p['plate']),
        lin('sheen', [(0, '#fff', 0), (0.3, '#fff', p['sheen']), (0.42, '#fff', 0.02), (0.7, '#000', 0.14), (1, '#000', 0.38)], 0, 0, 1, 1),
        lin('bz', p['bezel']['out'], 0.15, 0, 0.85, 1), lin('bzIn', p['bezel']['inn'], 0.15, 0, 0.85, 1),
        rad('dome', p['dome'], '50%', '50%', '62%', '34%', '28%'),
        lin('panel', p['panel']),
        rad('jewel', L['jewel'], '50%', '50%', '55%', '40%', '34%'),
        lin('keyG', K['g']), lin('keyTop', K['top']),
        lin('gloss', [(0, '#fff', 0.6), (1, '#fff', 0)]),
        rad('spill', [(0, L['halo'], 0.55), (0.18, L['glow'], 0.42), (0.5, L['glow'], 0.14), (1, L['glow'], 0)], lx, ly, 640, user=True),
        rad('vig', [(0, '#000', 0), (0.62, '#000', 0), (1, '#000', 0.5)], '50%', '50%', '75%'),
        '<clipPath id="gc"><circle cx="%d" cy="%d" r="%d"/></clipPath>' % (gx, gy, gr - 30),
        '<clipPath id="ipc"><rect x="150" y="732" width="724" height="200" rx="40"/></clipPath>',
        # wrinkle / crackle paint: lit turbulence
        '<filter id="crackle" x="0" y="0" width="100%" height="100%"><feTurbulence type="turbulence" baseFrequency="0.035" numOctaves="3" seed="5" result="n"/>'
        '<feColorMatrix in="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.6 0.8 0 0 -0.25" result="h"/>'
        '<feDiffuseLighting in="h" surfaceScale="9" diffuseConstant="1.05" lighting-color="#4a4c50"><feDistantLight azimuth="225" elevation="52"/></feDiffuseLighting></filter>',
        '<filter id="crackleS" x="0" y="0" width="100%" height="100%"><feTurbulence type="turbulence" baseFrequency="0.035" numOctaves="3" seed="5" result="n"/>'
        '<feColorMatrix in="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.6 0.8 0 0 -0.25" result="h"/>'
        '<feSpecularLighting in="h" surfaceScale="9" specularConstant="0.9" specularExponent="22" lighting-color="#cfd4da"><feDistantLight azimuth="225" elevation="38"/></feSpecularLighting></filter>',
    ])
    tex = p['tex']
    if tex == 'brush':
        surf = ('<rect width="1024" height="1024" fill="url(#plate)"/>'
                + '<rect width="1024" height="1024" fill="#fff" filter="url(#brushW)" opacity="%s"/>' % p['bw']
                + '<rect width="1024" height="1024" fill="#000" filter="url(#brushK)" opacity="%s"/>' % p['bk'])
    elif tex == 'crackle':
        surf = ('<rect width="1024" height="1024" fill="#1a1b1d"/><rect width="1024" height="1024" filter="url(#crackle)"/>'
                + '<rect width="1024" height="1024" filter="url(#crackleS)" opacity="0.5"/>'
                + '<rect width="1024" height="1024" fill="url(#plate)" opacity="0.38"/>')
    else:  # matte painted
        surf = ('<rect width="1024" height="1024" fill="url(#plate)"/>'
                + '<rect width="1024" height="1024" fill="#888" filter="url(#grain)" opacity="0.55"/>')
    sp = p['spill']
    body = (surf
            + '<rect width="1024" height="1024" fill="url(#sheen)"/><rect width="1024" height="1024" fill="url(#vig)"/>'
            + '<rect width="1024" height="6" fill="#fff" opacity="0.22"/><rect width="6" height="1024" fill="#fff" opacity="0.12"/>'
            + '<rect y="1016" width="1024" height="8" fill="#000" opacity="0.5"/><rect x="1016" width="8" height="1024" fill="#000" opacity="0.4"/>'
            # lamp light spilling over the faceplate
            + ('<rect width="1024" height="1024" fill="url(#spill)" opacity="%.2f"/>' % sp if sp else '')
            # grille
            + '<circle cx="%d" cy="%d" r="%d" fill="#000" opacity="0.6" filter="url(#blur12)"/>' % (gx + 8, gy + 14, gr + 6)
            + '<circle cx="%d" cy="%d" r="%d" fill="url(#bz)"/>' % (gx, gy, gr)
            + '<circle cx="%d" cy="%d" r="%d" fill="url(#bzIn)"/>' % (gx, gy, gr - 16)
            + '<circle cx="%d" cy="%d" r="%d" fill="#030405"/>' % (gx, gy, gr - 27)
            + '<g clip-path="url(#gc)"><circle cx="%d" cy="%d" r="%d" fill="url(#dome)"/>' % (gx, gy, gr - 30)
            + holes(gx, gy, gr, p['pitch'], p['hr'], p['hhi'])
            + '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#000" stroke-width="46" opacity="0.65" filter="url(#blur12)"/>' % (gx + 10, gy + 16, gr - 14)
            + '<ellipse cx="%d" cy="%d" rx="170" ry="80" fill="#fff" opacity="%.2f" filter="url(#blur20)" transform="rotate(-35 %d %d)"/>' % (gx - 90, gy - 110, 0.5 * p['hhi'], gx - 90, gy - 110)
            + ('<circle cx="%d" cy="%d" r="%d" fill="url(#spill)" opacity="%.2f"/>' % (gx, gy, gr, 0.8 * sp) if sp else '')
            + '</g>'
            # lamp-coloured kiss on the lower-left of the bezel
            + ('<path d="M %.1f %.1f A %d %d 0 0 1 %.1f %.1f" fill="none" stroke="%s" stroke-width="7" stroke-linecap="round" opacity="%.2f" filter="url(#blur3)"/>' % (
                gx + (gr - 8) * math.cos(math.radians(80)), gy + (gr - 8) * math.sin(math.radians(80)), gr - 8, gr - 8,
                gx + (gr - 8) * math.cos(math.radians(150)), gy + (gr - 8) * math.sin(math.radians(150)), L['glow'], 0.6 * sp) if sp else '')
            + '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#000" stroke-width="3" opacity="0.7"/>' % (gx, gy, gr)
            # control strip
            + '<rect x="144" y="726" width="736" height="212" rx="46" fill="url(#bzIn)"/>'
            + '<rect x="150" y="732" width="724" height="200" rx="40" fill="url(#panel)"/>'
            + '<g clip-path="url(#ipc)"><rect x="150" y="732" width="724" height="200" fill="#888" filter="url(#grain)" opacity="0.4"/>'
            + '<rect x="130" y="712" width="764" height="240" rx="50" fill="none" stroke="#000" stroke-width="40" opacity="0.7" filter="url(#blur8)" transform="translate(6,10)"/>'
            + '<circle cx="%d" cy="%d" r="150" fill="%s" opacity="0.7" filter="url(#blur40)"/></g>' % (lx, ly, L['glow'])
            # lamp
            + '<circle cx="%d" cy="%d" r="76" fill="url(#bz)"/><circle cx="%d" cy="%d" r="63" fill="url(#bzIn)"/>' % (lx, ly, lx, ly)
            + '<circle cx="%d" cy="%d" r="55" fill="url(#jewel)"/>' % (lx, ly) + facets
            + '<circle cx="%d" cy="%d" r="55" fill="none" stroke="%s" stroke-width="3" opacity="0.6"/>' % (lx, ly, L['rim'])
            + '<circle cx="%d" cy="%d" r="66" fill="%s" opacity="0.5" filter="url(#blur20)"/>' % (lx, ly, L['halo'])
            + '<ellipse cx="%d" cy="%d" rx="20" ry="11" fill="#fff" opacity="0.9" transform="rotate(-32 %d %d)"/>' % (lx - 18, ly - 20, lx - 18, ly - 20)
            # talk key
            + '<rect x="424" y="756" width="412" height="152" rx="28" fill="#010102"/>'
            + '<rect x="424" y="756" width="412" height="152" rx="28" fill="none" stroke="#fff" stroke-width="2" opacity="0.10"/>'
            + '<rect x="436" y="764" width="388" height="134" rx="20" fill="url(#keyG)"/>'
            + '<rect x="446" y="770" width="368" height="98" rx="14" fill="url(#keyTop)"/>'
            + '<rect x="446" y="770" width="368" height="40" rx="14" fill="url(#gloss)" opacity="0.6"/>'
            + ribs
            + ('<rect x="436" y="764" width="388" height="134" rx="20" fill="#05060a" opacity="%s"/>' % kd if kd else '')
            + '<rect x="436" y="764" width="388" height="134" rx="20" fill="none" stroke="#2a251a" stroke-width="2.5" opacity="0.8"/>'
            + screw(96, 96, p['screw']) + screw(928, 96, p['screw'], ang=0.4) + screw(96, 928, p['screw'], ang=1.1) + screw(928, 928, p['screw'], ang=-0.2))
    return svg(defs, body)


def flat():
    """Simplified: few big holes, flat shapes, built to survive 60 px. Brand ink, orange lamp, paper key."""
    gx, gy, gr = 512, 384, 300
    lx, ly = 262, 828
    defs = ''.join([
        lin('plate', [(0, '#2b2620'), (1, INK)]),
        lin('ring', [(0, '#8d8679'), (1, '#3b362e')], 0.15, 0, 0.85, 1),
        rad('dome', [(0, '#4a443a'), (1, '#26221b')], '50%', '50%', '60%', '36%', '30%'),
        rad('jewel', [(0, '#ffd2b8'), (0.35, '#ff7a4a'), (1, ORANGE)], '50%', '50%', '55%', '38%', '32%'),
        lin('keyG', [(0, PAPER), (1, '#cfcbbf')]),
        '<clipPath id="ipc"><rect x="120" y="716" width="784" height="224" rx="56"/></clipPath>',
    ])
    body = ('<rect width="1024" height="1024" fill="url(#plate)"/>'
            + '<circle cx="%d" cy="%d" r="%d" fill="#000" opacity="0.45" filter="url(#blur12)"/>' % (gx + 6, gy + 12, gr + 4)
            + '<circle cx="%d" cy="%d" r="%d" fill="url(#ring)"/>' % (gx, gy, gr)
            + '<circle cx="%d" cy="%d" r="%d" fill="url(#dome)"/>' % (gx, gy, gr - 26)
            + holes(gx, gy, gr, 74, 25, 0, inset=30, fill='#090806')
            + '<rect x="120" y="716" width="784" height="224" rx="56" fill="#080705"/>'
            + '<g clip-path="url(#ipc)"><circle cx="%d" cy="%d" r="170" fill="%s" opacity="0.55" filter="url(#blur40)"/></g>' % (lx, ly, ORANGE)
            + '<circle cx="%d" cy="%d" r="80" fill="#3b362e"/><circle cx="%d" cy="%d" r="64" fill="url(#jewel)"/>' % (lx, ly, lx, ly)
            + '<ellipse cx="%d" cy="%d" rx="22" ry="12" fill="#fff" opacity="0.85" transform="rotate(-32 %d %d)"/>' % (lx - 20, ly - 22, lx - 20, ly - 22)
            + '<rect x="408" y="752" width="456" height="152" rx="34" fill="url(#keyG)"/>'
            + '<rect x="408" y="870" width="456" height="34" rx="17" fill="#000" opacity="0.18"/>'
            + ''.join('<rect x="%d" y="788" width="16" height="66" rx="8" fill="#55524a" opacity="0.75"/>' % x for x in (592, 628, 664))
            + ''.join('<circle cx="%d" cy="%d" r="24" fill="#4a443a"/><circle cx="%d" cy="%d" r="24" fill="none" stroke="#000" stroke-width="3" opacity="0.5"/>'
                      '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#14110c" stroke-width="7" stroke-linecap="round"/>' % (x, y, x, y, x - 11, y + 8, x + 11, y - 8)
                      for x, y in ((92, 92), (932, 92), (92, 932), (932, 932))))
    return svg(defs, body)


def mask(src, dst, size):
    r = round(size * 0.2246)
    subprocess.run(['magick', src, '-filter', 'Lanczos', '-resize', '%dx%d' % (size, size), '(', '-size', '%dx%d' % (size, size), 'xc:black', '-fill', 'white',
                    '-draw', 'roundrectangle 0,0 %d,%d %d,%d' % (size - 1, size - 1, r, r), ')', '-alpha', 'off',
                    '-compose', 'CopyOpacity', '-composite', dst], check=True)


def sheet(path, bg, fg, sub):
    from PIL import Image, ImageDraw, ImageFont
    bold = ImageFont.truetype('/usr/share/fonts/liberation/LiberationSans-Bold.ttf', 44)
    reg = ImageFont.truetype('/usr/share/fonts/liberation/LiberationSans-Regular.ttf', 26)
    tiny = ImageFont.truetype('/usr/share/fonts/liberation/LiberationSans-Regular.ttf', 18)
    cw, ch, cols = 560, 760, 3
    im = Image.new('RGB', (cw * cols + 80, ch * 2 + 150), bg)
    d = ImageDraw.Draw(im)
    d.text((40, 30), 'MC Chat  ·  Squawk Box, dark variations  ·  14 Dec 2026', font=reg, fill=sub)
    for n, i in enumerate(ORDER):
        letter, label, _ = THEMES[i]
        x0, y0 = 40 + (n % cols) * cw, 90 + (n // cols) * ch
        d.text((x0 + 30, y0 + 8), letter, font=bold, fill=fg)
        d.text((x0 + 76, y0 + 22), label, font=reg, fill=sub)
        tmp = os.path.join(OUT, 'small', '_m.png')
        mask(os.path.join(OUT, i + '.png'), tmp, 440)
        t = Image.open(tmp).convert('RGBA')
        im.paste(t, (x0 + 30, y0 + 70), t)
        x = x0 + 30
        for s in (180, 120, 60):
            mask(os.path.join(OUT, i + '.png'), tmp, s)
            t = Image.open(tmp).convert('RGBA')
            im.paste(t, (x, y0 + 540 + (180 - s)), t)
            d.text((x, y0 + 728), '%d px' % s, font=tiny, fill=sub)
            x += s + 34
        os.remove(tmp)
    im.save(path)


if __name__ == '__main__':
    os.makedirs(os.path.join(OUT, 'small'), exist_ok=True)
    only = sys.argv[1:]
    for i in ORDER:
        if only and i not in only:
            continue
        p = THEMES[i][2]
        s = flat() if p.get('flat') else box(p)
        sp = os.path.join(OUT, i + '.svg')
        with open(sp, 'w') as f:
            f.write(s)
        png = os.path.join(OUT, i + '.png')
        subprocess.run(['rsvg-convert', '-w', '1024', '-h', '1024', sp, '-o', png], check=True)
        subprocess.run(['magick', png, '-background', '#0b0b0c', '-alpha', 'remove', '-alpha', 'off', '-define', 'png:color-type=2', png], check=True)
        for sz in (180, 120, 60):
            subprocess.run(['magick', png, '-filter', 'Lanczos', '-resize', '%dx%d' % (sz, sz), os.path.join(OUT, 'small', '%s-%d.png' % (i, sz))], check=True)
        print(i, subprocess.run(['magick', 'identify', '-format', '%w %h %[opaque]', png], capture_output=True, text=True).stdout)
    sheet(os.path.join(OUT, 'sheet.png'), '#0d0d0f', '#ffffff', '#9a9aa2')
    sheet(os.path.join(OUT, 'check-light.png'), '#f2f2f4', '#111111', '#55555c')
