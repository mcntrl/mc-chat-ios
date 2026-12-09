#!/usr/bin/env python3
"""Mission Control Chat skeuomorphic icon concepts. Hand-built SVG, 1024x1024, full bleed, no text.
python3 mcchat_skeuo.py OUTDIR [id ...]  ->  <id>.svg, <id>.png, sheet.png      Needs rsvg-convert + ImageMagick.
Technique follows astrocast-icon-concepts/astro_skeuo.py: layered gradients, conic wedges for brushed metal,
blur filters for shadows/glows, turbulence grain, specular highlights, bevels. Light comes from top-left."""
import math
import os
import subprocess
import sys

W = 1024
C = 512
INK = '#0b1020'


# ------------------------------------------------------------------------------------------------------- helpers
def hexc(c):
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def ramp(stops, t):
    t = max(0.0, min(1.0, t))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if t <= p1:
            k = (t - p0) / (p1 - p0) if p1 > p0 else 0
            a, b = hexc(c0), hexc(c1)
            return '#%02x%02x%02x' % tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(3))
    return stops[-1][1]


def conic(cx, cy, r, fn, n=360):
    """Angular gradient as wedges (SVG has no conic gradient). fn(angle, index) -> colour."""
    out = []
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1.25) / n
        out.append('<path d="M%s,%sL%.1f,%.1fL%.1f,%.1fZ" fill="%s"/>' % (
            cx, cy, cx + r * math.cos(a0), cy + r * math.sin(a0), cx + r * math.cos(a1), cy + r * math.sin(a1),
            fn((a0 + a1) / 2, i)))
    return ''.join(out)


def lcg(seed):
    s = seed
    while True:
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        yield (s % 100000) / 100000


def aniso(a, phase, sharp=7, base=0.1, second=0.18):
    """Brightness of a spun disc under one light: two opposite bright fans plus a faint second pair."""
    return base + (1 - base - second) * abs(math.cos(a - phase)) ** sharp + second * abs(math.cos(a - phase - 1.2)) ** 3


def _stops(stops):
    out = ''
    for s in stops:
        out += '<stop offset="%s" stop-color="%s"%s/>' % (s[0], s[1], ' stop-opacity="%s"' % s[2] if len(s) > 2 else '')
    return out


def lin(i, stops, x1=0, y1=0, x2=0, y2=1, user=False):
    return '<linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s"%s>%s</linearGradient>' % (
        i, x1, y1, x2, y2, ' gradientUnits="userSpaceOnUse"' if user else '', _stops(stops))


def rad(i, stops, cx='50%', cy='50%', r='50%', fx=None, fy=None, user=False):
    f = (' fx="%s" fy="%s"' % (fx, fy)) if fx is not None else ''
    return '<radialGradient id="%s" cx="%s" cy="%s" r="%s"%s%s>%s</radialGradient>' % (
        i, cx, cy, r, f, ' gradientUnits="userSpaceOnUse"' if user else '', _stops(stops))


def bez(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def poly(pts, close=False):
    return 'M' + 'L'.join('%.1f,%.1f' % p for p in pts) + ('Z' if close else '')


def offset(pts, d):
    out = []
    for i, (x, y) in enumerate(pts):
        x0, y0 = pts[max(0, i - 1)]
        x1, y1 = pts[min(len(pts) - 1, i + 1)]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1
        out.append((x - dy / L * d, y + dx / L * d))
    return out


def superpath(cx, cy, a, b, n=4.5, steps=200):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        ct, st = math.cos(t), math.sin(t)
        pts.append((cx + a * math.copysign(abs(ct) ** (2 / n), ct), cy + b * math.copysign(abs(st) ** (2 / n), st)))
    return poly(pts, True)


STEEL = [(0, '#30353d'), (0.35, '#7d858f'), (0.65, '#c3c9cf'), (0.88, '#eef1f3'), (1, '#ffffff')]
ORANGE = '#ff5a1f'

COMMON = '''
<filter id="blur3" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"/></filter>
<filter id="blur8" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8"/></filter>
<filter id="blur12" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="13"/></filter>
<filter id="blur20" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="20"/></filter>
<filter id="blur40" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="40"/></filter>
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7"/>
 <feColorMatrix values="0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0.35 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter id="brushW" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.0025 0.5" numOctaves="3" seed="3"/>
 <feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  1.9 0 0 0 -0.62"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter id="brushK" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.003 0.6" numOctaves="3" seed="11"/>
 <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -1.9 0 0 0 1.15"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter id="bevel" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur in="SourceAlpha" stdDeviation="6" result="b"/>
 <feSpecularLighting in="b" surfaceScale="7" specularConstant="0.95" specularExponent="30" lighting-color="#fff" result="s"><feDistantLight azimuth="225" elevation="46"/></feSpecularLighting>
 <feComposite in="s" in2="SourceAlpha" operator="in" result="s2"/><feComposite in="SourceGraphic" in2="s2" operator="arithmetic" k1="0" k2="1" k3="0.75" k4="0"/></filter>
<filter id="bevelS" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur in="SourceAlpha" stdDeviation="2.5" result="b"/>
 <feSpecularLighting in="b" surfaceScale="4" specularConstant="0.8" specularExponent="24" lighting-color="#fff" result="s"><feDistantLight azimuth="225" elevation="42"/></feSpecularLighting>
 <feComposite in="s" in2="SourceAlpha" operator="in" result="s2"/><feComposite in="SourceGraphic" in2="s2" operator="arithmetic" k1="0" k2="1" k3="0.55" k4="0"/></filter>
''' + lin('bev', [(0, '#ffffff'), (0.45, '#8b929b'), (1, '#1f232a')], 0.15, 0, 0.85, 1) \
    + lin('bevIn', [(0, '#14171c'), (0.5, '#5a616b'), (1, '#e6e9ec')], 0.15, 0, 0.85, 1)


def svg(defs, body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024"><defs>'
            + COMMON + defs + '</defs>' + body + '</svg>')


def console(c0='#242e52', c1='#10172f', c2='#050812', cx='30%', cy='24%', grain=0.5):
    """Ink-navy painted console surface, lit from the top-left."""
    d = rad('bg', [(0, c0), (0.5, c1), (1, c2)], cx, cy, '95%')
    b = ('<rect width="1024" height="1024" fill="url(#bg)"/>'
         '<rect width="1024" height="1024" fill="#888" filter="url(#grain)" opacity="%s"/>' % grain)
    return d, b


def screw(x, y, r=26, ang=-0.62):
    dx, dy = 0.58 * r * math.cos(ang), 0.58 * r * math.sin(ang)
    i = 'sc%d_%d' % (x, y)
    return ('<clipPath id="%s"><circle cx="%d" cy="%d" r="%d"/></clipPath>' % (i, x, y, r)
            + '<circle cx="%d" cy="%d" r="%d" fill="#000" opacity="0.55" filter="url(#blur8)"/>' % (x + 3, y + 5, r + 3)
            + '<g clip-path="url(#%s)">' % i + conic(x, y, r + 4, lambda a, k: ramp(STEEL, aniso(a, 0.7, 3, 0.2)), 60) + '</g>'
            + '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#14161a" stroke-width="2.5"/>' % (x, y, r)
            + '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#fff" stroke-width="1.5" opacity="0.5"/>' % (x, y, r - 3)
            + '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#101216" stroke-width="%.1f" stroke-linecap="round"/>' % (x - dx, y - dy, x + dx, y + dy, r * 0.27)
            + '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#fff" stroke-width="1.5" opacity="0.5"/>' % (x - dx + 1, y - dy + 3.5, x + dx + 1, y + dy + 3.5))


# ------------------------------------------------------------------------------------------------------- headset
def headset():
    cx, cy = 690, 625
    band = bez((232, 590), (190, 300), (330, 118), (520, 118)) + bez((520, 118), (700, 118), (800, 270), (772, 470))[1:]
    pad = band[20:62]
    boom = bez((590, 752), (505, 868), (385, 892), (262, 830))
    bd, pd, bb = poly(band), poly(pad), poly(boom)
    cap_t = 'translate(262,830) rotate(25.8)'
    bgd, bgb = console()
    defs = bgd + ''.join([
        lin('bandSteel', [(0, '#f6f8fa'), (0.22, '#8d96a1'), (0.42, '#e9edf0'), (0.62, '#6b737e'), (0.8, '#b9c0c8'), (1, '#2a2f37')], 150, 100, 820, 560, True),
        lin('padHi', [(0, '#fff', 0.30), (0.4, '#fff', 0.03), (1, '#000', 0.35)], 200, 100, 800, 420, True),
        lin('cushHi', [(0, '#fff', 0.38), (0.42, '#fff', 0), (0.6, '#000', 0), (1, '#000', 0.55)], 0.15, 0.1, 0.85, 0.9),
        rad('shell', [(0, '#ffc59a'), (0.25, '#ff7d3a'), (0.6, '#f2500f'), (0.88, '#b83a08'), (1, '#6a1e02')], '50%', '50%', '52%', '30%', '26%'),
        lin('gloss', [(0, '#fff', 0.7), (1, '#fff', 0)]),
        lin('tube', [(0, '#f8fafb'), (0.3, '#9aa2ac'), (0.55, '#dfe3e7'), (1, '#2a2f37')], 300, 700, 420, 920, True),
        lin('capV', [(0, '#40464f'), (0.2, '#f4f6f8'), (0.45, '#aab1ba'), (0.75, '#5a626c'), (1, '#1a1d22')]),
        lin('orgV', [(0, '#8a2a04'), (0.22, '#ffb27c'), (0.5, '#ff5a1f'), (1, '#6a1e02')]),
        lin('rubber', [(0, '#3a3e47'), (0.4, '#17191e'), (1, '#07080a')], 0, 0, 1, 1),
        '<pattern id="mesh" width="13" height="13" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><circle cx="6.5" cy="6.5" r="4.2" fill="#07090c" opacity="0.8"/><circle cx="5.4" cy="5.2" r="1.1" fill="#fff" opacity="0.4"/></pattern>',
        '<clipPath id="cush"><circle cx="%d" cy="%d" r="200"/></clipPath><clipPath id="shellc"><circle cx="%d" cy="%d" r="150"/></clipPath><clipPath id="hub"><circle cx="%d" cy="%d" r="64"/></clipPath>' % (cx, cy, cx, cy, cx, cy),
    ])
    shadow = ('<g transform="translate(30,42)" filter="url(#blur12)" opacity="0.62">'
              + '<path d="%s" fill="none" stroke="#000" stroke-width="56" stroke-linecap="round"/>' % bd
              + '<circle cx="%d" cy="%d" r="204" fill="#000"/>' % (cx, cy)
              + '<path d="%s" fill="none" stroke="#000" stroke-width="24" stroke-linecap="round"/>' % bb
              + '<rect x="-132" y="-44" width="160" height="88" rx="44" fill="#000" transform="%s"/>' % cap_t
              + '<rect x="186" y="540" width="96" height="130" rx="40" fill="#000"/></g>')
    # headband: spring steel with a stitched leather pad over the crown
    bandm = ('<path d="%s" fill="none" stroke="#0a0c10" stroke-width="56" stroke-linecap="round"/>' % bd
             + '<path d="%s" fill="none" stroke="url(#bandSteel)" stroke-width="47" stroke-linecap="round"/>' % bd
             + '<path d="%s" fill="none" stroke="#fff" stroke-width="4" opacity="0.8"/>' % poly(offset(band, -19))
             + '<path d="%s" fill="none" stroke="#000" stroke-width="5" opacity="0.35"/>' % poly(offset(band, 18))
             + '<path d="%s" fill="none" stroke="#08090c" stroke-width="80" stroke-linecap="round"/>' % pd
             + '<path d="%s" fill="none" stroke="#1d2027" stroke-width="72" stroke-linecap="round"/>' % pd
             + '<path d="%s" fill="none" stroke="url(#padHi)" stroke-width="72" stroke-linecap="round"/>' % pd
             + '<path d="%s" fill="none" stroke="#fff" stroke-width="5" opacity="0.45" filter="url(#blur3)"/>' % poly(offset(pad, -27))
             + '<path d="%s" fill="none" stroke="#f1e6cf" stroke-width="3" stroke-dasharray="11 8" opacity="0.75"/>' % poly(offset(pad, -24))
             + '<path d="%s" fill="none" stroke="#f1e6cf" stroke-width="3" stroke-dasharray="11 8" opacity="0.5"/>' % poly(offset(pad, 24)))
    # temple pad on the free end
    temple = ('<g transform="rotate(-8 232 600)"><rect x="184" y="536" width="96" height="132" rx="40" fill="url(#rubber)"/>'
              '<rect x="190" y="542" width="84" height="120" rx="36" fill="none" stroke="#fff" stroke-width="3" opacity="0.22"/>'
              '<rect x="204" y="560" width="56" height="84" rx="26" fill="#000" opacity="0.35"/>'
              '<circle cx="232" cy="556" r="9" fill="url(#bev)"/></g>')
    vents = ''
    for k in range(12):
        a = k * math.pi / 6 + 0.26
        vx, vy = cx + 108 * math.cos(a), cy + 108 * math.sin(a)
        vents += ('<circle cx="%.1f" cy="%.1f" r="9" fill="#ffd0aa" opacity="0.7"/>' % (vx + 1.8, vy + 2.2)
                  + '<circle cx="%.1f" cy="%.1f" r="9" fill="#3a0f00"/>' % (vx, vy))
    g = lcg(9)
    jit = [next(g) for _ in range(300)]
    cup = ('<circle cx="%d" cy="%d" r="200" fill="#0d0e12"/>' % (cx, cy)
           + '<g clip-path="url(#cush)"><circle cx="%d" cy="%d" r="176" fill="none" stroke="url(#cushHi)" stroke-width="50" filter="url(#blur8)"/>' % (cx, cy)
           + '<circle cx="%d" cy="%d" r="200" fill="#999" filter="url(#grain)" opacity="0.55"/>' % (cx, cy)
           + '<circle cx="%d" cy="%d" r="197" fill="none" stroke="#fff" stroke-width="3" opacity="0.14"/></g>' % (cx, cy)
           + '<circle cx="%d" cy="%d" r="157" fill="#000" opacity="0.8" filter="url(#blur3)"/>' % (cx + 3, cy + 5)
           # yoke bracket from the band into the shell
           + '<rect x="748" y="424" width="46" height="100" rx="12" fill="#0a0c10"/><rect x="751" y="426" width="40" height="96" rx="10" fill="url(#bandSteel)"/>'
           + '<rect x="754" y="428" width="6" height="92" rx="3" fill="#fff" opacity="0.7"/>'
           + '<circle cx="771" cy="446" r="8" fill="#15171a"/><circle cx="771" cy="500" r="8" fill="#15171a"/>'
           + '<circle cx="%d" cy="%d" r="154" fill="url(#bev)"/>' % (cx, cy)
           + '<circle cx="%d" cy="%d" r="146" fill="url(#shell)"/>' % (cx, cy)
           + '<g clip-path="url(#shellc)"><ellipse cx="%d" cy="%d" rx="118" ry="58" fill="url(#gloss)" opacity="0.75" transform="rotate(-38 %d %d)"/>' % (cx - 52, cy - 74, cx - 52, cy - 74)
           + '<circle cx="%d" cy="%d" r="140" fill="none" stroke="#ffd9b8" stroke-width="3" opacity="0.5"/></g>' % (cx, cy)
           + vents
           + '<circle cx="%d" cy="%d" r="72" fill="#000" opacity="0.5" filter="url(#blur3)"/>' % (cx + 3, cy + 5)
           + '<circle cx="%d" cy="%d" r="70" fill="url(#bev)"/>' % (cx, cy)
           + '<g clip-path="url(#hub)">' + conic(cx, cy, 70, lambda a, i: ramp(STEEL, 0.9 * aniso(a, 0.8, 5, 0.22, 0.2) + 0.1 * (jit[i] - 0.5)), 300) + '</g>'
           + '<circle cx="%d" cy="%d" r="64" fill="none" stroke="#20242a" stroke-width="2" opacity="0.7"/>' % (cx, cy)
           + '<circle cx="%d" cy="%d" r="15" fill="#15171a"/><circle cx="%d" cy="%d" r="15" fill="none" stroke="#fff" stroke-width="2" opacity="0.5"/>' % (cx, cy, cx, cy))
    boomm = ('<path d="%s" fill="none" stroke="#090a0d" stroke-width="24" stroke-linecap="round"/>' % bb
             + '<path d="%s" fill="none" stroke="url(#tube)" stroke-width="17" stroke-linecap="round"/>' % bb
             + '<path d="%s" fill="none" stroke="#fff" stroke-width="4" opacity="0.85" stroke-linecap="round"/>' % poly(offset(boom, 4.5))
             + '<circle cx="590" cy="752" r="36" fill="#000" opacity="0.6" filter="url(#blur3)"/>'
             + '<circle cx="588" cy="749" r="33" fill="url(#bev)"/><circle cx="588" cy="749" r="24" fill="url(#bevIn)"/><circle cx="588" cy="749" r="9" fill="#15171a"/>')
    mic = ('<g transform="%s">' % cap_t
           + '<rect x="-132" y="-44" width="136" height="88" rx="44" fill="#07080a"/>'
           + '<rect x="-128" y="-40" width="130" height="80" rx="40" fill="url(#capV)"/>'
           + '<rect x="-128" y="-40" width="130" height="80" rx="40" fill="url(#mesh)"/>'
           + '<rect x="-122" y="-35" width="112" height="14" rx="7" fill="#fff" opacity="0.45"/>'
           + '<rect x="-12" y="-36" width="40" height="72" rx="10" fill="#07080a"/>'
           + '<rect x="-9" y="-33" width="34" height="66" rx="8" fill="url(#orgV)"/></g>')
    seam = ('<rect x="0" y="952" width="1024" height="5" fill="#000" opacity="0.55"/><rect x="0" y="957" width="1024" height="2.5" fill="#fff" opacity="0.10"/>')
    return svg(defs, bgb + seam + shadow + bandm + temple + cup + boomm + mic)


# ------------------------------------------------------------------------------------------------------- hotline
def hotline():
    bgd, bgb = console()
    hs = ('M110,330C110,250 180,215 260,215L764,215C844,215 914,250 914,330L914,400C914,440 880,455 850,455'
          'L760,455C725,455 705,430 705,395C705,345 670,320 620,320L404,320C354,320 319,345 319,395'
          'C319,430 299,455 264,455L174,455C144,455 110,440 110,400Z')
    body = ('M262,470L762,470C800,470 822,490 832,524L910,820C922,868 896,900 850,900L174,900'
            'C128,900 102,868 114,820L192,524C202,490 224,470 262,470Z')
    g = lcg(4)
    jit = [next(g) for _ in range(360)]
    defs = bgd + ''.join([
        lin('hsG', [(0, '#ff6a26'), (0.28, '#fb4a0e'), (0.7, '#cf3806'), (1, '#641802')]),
        lin('bodyG', [(0, '#ff5e1e'), (0.25, '#ec460c'), (0.8, '#bf3406'), (1, '#862403')]),
        lin('sideG', [(0, '#7a2204'), (1, '#3a0e00')]),
        lin('gloss', [(0, '#fff', 0.75), (1, '#fff', 0)]),
        rad('lamp', [(0, '#fffdf0'), (0.3, '#ffe2a8'), (0.7, '#ffb054'), (1, '#b86a12')], '50%', '50%', '55%', '38%', '32%'),
        '<clipPath id="hsc"><path d="%s"/></clipPath><clipPath id="bodyc"><path d="%s"/></clipPath><clipPath id="disc"><circle cx="512" cy="700" r="112"/></clipPath>' % (hs, body),
    ])
    # coiled cord running off the bottom-left
    cord = ''
    pts = bez((150, 430), (40, 560), (110, 800), (30, 1040), 46)
    for i, (x, y) in enumerate(pts[:-1]):
        x1, y1 = pts[i + 1]
        ang = math.degrees(math.atan2(y1 - y, x1 - x)) + 72
        cord += ('<ellipse cx="%.1f" cy="%.1f" rx="30" ry="12" fill="none" stroke="#5a1602" stroke-width="12" transform="rotate(%.1f %.1f %.1f)"/>' % (x, y, ang, x, y)
                 + '<ellipse cx="%.1f" cy="%.1f" rx="30" ry="12" fill="none" stroke="#e24a12" stroke-width="8" transform="rotate(%.1f %.1f %.1f)"/>' % (x, y, ang, x, y)
                 + '<ellipse cx="%.1f" cy="%.1f" rx="30" ry="12" fill="none" stroke="#ffb88c" stroke-width="2.5" stroke-dasharray="40 200" stroke-dashoffset="-70" transform="rotate(%.1f %.1f %.1f)"/>' % (x, y, ang, x, y))
    cordsh = '<path d="%s" fill="none" stroke="#000" stroke-width="60" opacity="0.5" filter="url(#blur12)" transform="translate(18,26)"/>' % poly(pts)
    base = ('<path d="%s" fill="#000" opacity="0.65" filter="url(#blur20)" transform="translate(26,70)"/>' % body
            + '<path d="%s" fill="url(#sideG)" transform="translate(0,46)"/>' % body
            + '<path d="%s" fill="url(#bodyG)" filter="url(#bevel)"/>' % body
            + '<g clip-path="url(#bodyc)"><ellipse cx="300" cy="560" rx="230" ry="60" fill="#ffb080" opacity="0.30" filter="url(#blur20)" transform="rotate(-12 300 560)"/>'
            + '<path d="M250,486H774" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity="0.55" filter="url(#blur3)"/>'
            + '<path d="M206,540L140,800" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity="0.4" filter="url(#blur3)"/>'
            + '<rect x="100" y="760" width="830" height="150" fill="#3a0e00" opacity="0.35" filter="url(#blur20)"/>'
            + '</g>'
            # cradle block with plunger slots
            + '<rect x="322" y="392" width="380" height="112" rx="30" fill="#5a1602"/>'
            + '<rect x="322" y="386" width="380" height="110" rx="30" fill="url(#bodyG)" filter="url(#bevelS)"/>'
            + '<rect x="372" y="418" width="70" height="34" rx="12" fill="#1a0500"/><rect x="582" y="418" width="70" height="34" rx="12" fill="#1a0500"/>'
            + '<rect x="380" y="412" width="54" height="30" rx="9" fill="url(#bev)"/><rect x="590" y="412" width="54" height="30" rx="9" fill="url(#bev)"/>'
            # blank dial plate with the single line lamp
            + '<circle cx="512" cy="700" r="132" fill="#4a1200" opacity="0.8"/>'
            + '<circle cx="512" cy="700" r="126" fill="url(#bevIn)"/><circle cx="512" cy="700" r="118" fill="url(#bev)"/>'
            + '<g clip-path="url(#disc)">' + conic(512, 700, 116, lambda a, i: ramp(STEEL, 0.9 * aniso(a, 0.8, 5, 0.22, 0.2) + 0.1 * (jit[i] - 0.5)), 360) + '</g>'
            + ''.join('<circle cx="512" cy="700" r="%d" fill="none" stroke="#fff" stroke-width="1" opacity="0.12"/>' % r for r in range(52, 112, 6))
            + '<circle cx="512" cy="700" r="112" fill="none" stroke="#20242a" stroke-width="2.5" opacity="0.7"/>'
            + '<circle cx="512" cy="700" r="80" fill="#ffc46a" opacity="0.55" filter="url(#blur20)"/>'
            + '<circle cx="512" cy="700" r="50" fill="#15171a"/><circle cx="512" cy="700" r="46" fill="url(#bev)"/>'
            + '<circle cx="512" cy="700" r="38" fill="url(#lamp)"/>'
            + '<ellipse cx="500" cy="686" rx="16" ry="9" fill="#fff" opacity="0.85" transform="rotate(-30 500 686)"/>')
    hand = ('<path d="%s" fill="#000" opacity="0.6" filter="url(#blur12)" transform="translate(16,40)"/>' % hs
            + '<path d="%s" fill="url(#hsG)" filter="url(#bevel)"/>' % hs
            + '<g clip-path="url(#hsc)">'
            + '<path d="M110,420H330V470H110ZM694,420H914V470H694Z" fill="#5a1602" opacity="0.55" filter="url(#blur8)"/>'
            + '<path d="M190,246C330,228 694,228 834,246" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round" opacity="0.8" filter="url(#blur3)"/>'
            + '<path d="M150,300C150,262 190,244 240,240" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" opacity="0.55" filter="url(#blur3)"/>'
            + '<ellipse cx="190" cy="296" rx="44" ry="22" fill="#fff" opacity="0.28" filter="url(#blur8)" transform="rotate(-30 190 300)"/>'
            + '<ellipse cx="790" cy="292" rx="40" ry="18" fill="#fff" opacity="0.18" filter="url(#blur8)" transform="rotate(-30 790 296)"/>'
            + '<path d="M118,378C170,394 262,394 314,378M710,378C762,394 854,394 906,378" fill="none" stroke="#6a1c02" stroke-width="4" opacity="0.7"/>'
            + '<path d="M118,383C170,399 262,399 314,383M710,383C762,399 854,399 906,383" fill="none" stroke="#ffb88c" stroke-width="2.5" opacity="0.6"/>'
            + '</g>'
            + '<path d="%s" fill="none" stroke="#4a1200" stroke-width="3" opacity="0.6"/>' % hs)
    return svg(defs, bgb + cordsh + cord + base + hand)


# ----------------------------------------------------------------------------------------------------- squawk box
def squawkbox():
    gx, gy, gr = 512, 392, 292
    holes = ''
    pitch = 31
    row = 0
    y = gy - gr
    while y < gy + gr:
        x = gx - gr + (pitch / 2 if row % 2 else 0)
        while x < gx + gr:
            if math.hypot(x - gx, y - gy) < gr - 34:
                holes += ('<circle cx="%.1f" cy="%.1f" r="9.5" fill="#fff" opacity="0.55"/>' % (x + 1.8, y + 2.2)
                          + '<circle cx="%.1f" cy="%.1f" r="9.5" fill="#06080b"/>' % (x, y))
            x += pitch
        y += pitch * 0.866
        row += 1
    facets = ''.join('<line x1="270" y1="832" x2="%.1f" y2="%.1f" stroke="#fff" stroke-width="2" opacity="0.28"/>' % (
        270 + 50 * math.cos(k * math.pi / 8), 832 + 50 * math.sin(k * math.pi / 8)) for k in range(16))
    ribs = ''.join('<rect x="%d" y="780" width="7" height="74" rx="3.5" fill="#6d6248" opacity="0.55"/><rect x="%d" y="780" width="3" height="74" rx="1.5" fill="#fff" opacity="0.7"/>' % (x, x + 7)
                   for x in range(590, 700, 22))
    defs = ''.join([
        lin('plate', [(0, '#e6e9ed'), (0.3, '#b9c0c7'), (0.62, '#8e959e'), (1, '#b3bac1')]),
        lin('sheen', [(0, '#fff', 0), (0.3, '#fff', 0.5), (0.42, '#fff', 0.05), (0.7, '#000', 0.12), (1, '#000', 0.3)], 0, 0, 1, 1),
        rad('dome', [(0, '#f4f6f8'), (0.45, '#aab1ba'), (0.85, '#5d646e'), (1, '#30353d')], '50%', '50%', '62%', '34%', '28%'),
        lin('inkpanel', [(0, '#050812'), (0.2, '#0b1020'), (1, '#18203c')]),
        rad('jewel', [(0, '#fff6dc'), (0.25, '#ffc27c'), (0.6, '#ff5a1f'), (1, '#9a2c04')], '50%', '50%', '55%', '40%', '34%'),
        lin('keyG', [(0, '#fffaf0'), (0.55, '#eadfc6'), (0.8, '#c3b693'), (1, '#8d8061')]),
        lin('keyTop', [(0, '#fbf5e4'), (1, '#e0d5b8')]),
        lin('gloss', [(0, '#fff', 0.7), (1, '#fff', 0)]),
        '<clipPath id="gc"><circle cx="%d" cy="%d" r="%d"/></clipPath>' % (gx, gy, gr - 30),
        '<clipPath id="ipc"><rect x="150" y="732" width="724" height="200" rx="40"/></clipPath>',
    ])
    body = ('<rect width="1024" height="1024" fill="url(#plate)"/>'
            + '<rect width="1024" height="1024" fill="#fff" filter="url(#brushW)" opacity="0.6"/>'
            + '<rect width="1024" height="1024" fill="#000" filter="url(#brushK)" opacity="0.45"/>'
            + '<rect width="1024" height="1024" fill="url(#sheen)"/>'
            + '<rect width="1024" height="7" fill="#fff" opacity="0.6"/><rect width="7" height="1024" fill="#fff" opacity="0.35"/>'
            + '<rect y="1016" width="1024" height="8" fill="#000" opacity="0.35"/><rect x="1016" width="8" height="1024" fill="#000" opacity="0.25"/>'
            # grille
            + '<circle cx="%d" cy="%d" r="%d" fill="#000" opacity="0.45" filter="url(#blur12)"/>' % (gx + 8, gy + 14, gr + 6)
            + '<circle cx="%d" cy="%d" r="%d" fill="url(#bev)"/>' % (gx, gy, gr)
            + '<circle cx="%d" cy="%d" r="%d" fill="url(#bevIn)"/>' % (gx, gy, gr - 16)
            + '<circle cx="%d" cy="%d" r="%d" fill="#07090c"/>' % (gx, gy, gr - 27)
            + '<g clip-path="url(#gc)"><circle cx="%d" cy="%d" r="%d" fill="url(#dome)"/>' % (gx, gy, gr - 30)
            + holes
            + '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#000" stroke-width="46" opacity="0.6" filter="url(#blur12)"/>' % (gx + 10, gy + 16, gr - 14)
            + '<ellipse cx="%d" cy="%d" rx="170" ry="80" fill="#fff" opacity="0.22" filter="url(#blur20)" transform="rotate(-35 %d %d)"/></g>' % (gx - 90, gy - 110, gx - 90, gy - 110)
            + '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#000" stroke-width="3" opacity="0.6"/>' % (gx, gy, gr)
            # ink control strip
            + '<rect x="144" y="726" width="736" height="212" rx="46" fill="url(#bevIn)"/>'
            + '<rect x="150" y="732" width="724" height="200" rx="40" fill="url(#inkpanel)"/>'
            + '<g clip-path="url(#ipc)"><rect x="150" y="732" width="724" height="200" fill="#888" filter="url(#grain)" opacity="0.5"/>'
            + '<rect x="130" y="712" width="764" height="240" rx="50" fill="none" stroke="#000" stroke-width="40" opacity="0.6" filter="url(#blur8)" transform="translate(6,10)"/>'
            + '<circle cx="270" cy="832" r="130" fill="#ff5a1f" opacity="0.6" filter="url(#blur40)"/></g>'
            # lamp
            + '<circle cx="270" cy="832" r="74" fill="url(#bev)"/><circle cx="270" cy="832" r="62" fill="url(#bevIn)"/>'
            + '<circle cx="270" cy="832" r="54" fill="url(#jewel)"/>' + facets
            + '<circle cx="270" cy="832" r="54" fill="none" stroke="#5a1602" stroke-width="3" opacity="0.6"/>'
            + '<circle cx="270" cy="832" r="60" fill="#ffd9a0" opacity="0.4" filter="url(#blur20)"/>'
            + '<ellipse cx="252" cy="812" rx="20" ry="11" fill="#fff" opacity="0.9" transform="rotate(-32 252 812)"/>'
            # talk key
            + '<rect x="424" y="756" width="412" height="152" rx="28" fill="#020308"/>'
            + '<rect x="424" y="756" width="412" height="152" rx="28" fill="none" stroke="#fff" stroke-width="2" opacity="0.14"/>'
            + '<rect x="436" y="764" width="388" height="134" rx="20" fill="url(#keyG)"/>'
            + '<rect x="446" y="770" width="368" height="98" rx="14" fill="url(#keyTop)"/>'
            + '<rect x="446" y="770" width="368" height="44" rx="14" fill="url(#gloss)" opacity="0.8"/>'
            + ribs
            + '<rect x="436" y="764" width="388" height="134" rx="20" fill="none" stroke="#4a4230" stroke-width="2.5" opacity="0.7"/>'
            + screw(96, 96) + screw(928, 96, ang=0.4) + screw(96, 928, ang=1.1) + screw(928, 928, ang=-0.2))
    return svg(defs, body)


# ------------------------------------------------------------------------------------------------------ comm keys
def commkeys():
    S, P, X0 = 252, 300, 86
    pal = {  # light, mid, dark
        'cream': ('#f4ecd6', '#d9cfb2', '#a89c7c'),
        'amber': ('#d99a3a', '#a86c18', '#6a4008'),
        'green': ('#6f9a72', '#456e4b', '#274430'),
        'white': ('#e8eaec', '#c4c9ce', '#8d949c'),
    }
    order = ['cream', 'amber', 'green', 'amber', 'LIT', 'white', 'green', 'cream', 'amber']
    defs = ''.join([
        rad('bg', [(0, '#222b4a'), (0.5, '#10172e'), (1, '#060914')], '30%', '24%', '95%'),
        rad('lit', [(0, '#fff6e0'), (0.3, '#ffc98a'), (0.62, '#ff7a30'), (1, '#f04a0c')], '50%', '50%', '70%', '48%', '44%'),
        lin('gloss', [(0, '#fff', 0.55), (1, '#fff', 0)]),
        '<pattern id="lens" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="2" fill="#000" opacity="0.10"/><rect y="2" width="8" height="1.5" fill="#fff" opacity="0.16"/></pattern>',
    ])
    for k, (a, b, c) in pal.items():
        defs += lin('c_' + k, [(0, a), (0.5, b), (1, c)], 0, 0, 1, 1) + lin('f_' + k, [(0, a), (1, b)], 0, 0, 0.4, 1)
    body = ('<rect width="1024" height="1024" fill="url(#bg)"/><rect width="1024" height="1024" fill="#888" filter="url(#grain)" opacity="0.5"/>')
    glow, keys = '', ''
    for n, name in enumerate(order):
        x, y = X0 + (n % 3) * P, X0 + (n // 3) * P
        lit = name == 'LIT'
        cid = 'k%d' % n
        defs += '<clipPath id="%s"><rect x="%d" y="%d" width="%d" height="%d" rx="20"/></clipPath>' % (cid, x, y, S, S)
        k = ('<rect x="%d" y="%d" width="%d" height="%d" rx="32" fill="#02030a"/>' % (x - 16, y - 16, S + 32, S + 32)
             + '<rect x="%d" y="%d" width="%d" height="%d" rx="32" fill="none" stroke="#fff" stroke-width="2.5" opacity="0.13"/>' % (x - 16, y - 14, S + 32, S + 32))
        if not lit:
            k += '<rect x="%d" y="%d" width="%d" height="%d" rx="20" fill="#000" opacity="0.9" filter="url(#blur8)"/>' % (x + 7, y + 11, S, S)
        fill = 'url(#lit)' if lit else 'url(#c_%s)' % name
        face = 'url(#lit)' if lit else 'url(#f_%s)' % name
        i = 20   # chamfer width
        k += ('<g clip-path="url(#%s)"><rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (cid, x, y, S, S, fill)
              + '<path d="M%d,%dH%dL%d,%dH%dZ" fill="#fff" opacity="%s"/>' % (x, y, x + S, x + S - i, y + i, x + i, 0.55 if not lit else 0.45)
              + '<path d="M%d,%dV%dL%d,%dV%dZ" fill="#fff" opacity="0.28"/>' % (x, y, y + S, x + i, y + S - i, y + i)
              + '<path d="M%d,%dH%dL%d,%dH%dZ" fill="%s" opacity="%s"/>' % (x, y + S, x + S, x + S - i, y + S - i, x + i, '#7a1c00' if lit else '#000', 0.5)
              + '<path d="M%d,%dV%dL%d,%dV%dZ" fill="%s" opacity="%s"/>' % (x + S, y, y + S, x + S - i, y + S - i, y + i, '#7a1c00' if lit else '#000', 0.32)
              + '<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="%s"/>' % (x + i, y + i, S - 2 * i, S - 2 * i, face)
              + '<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="url(#lens)"/>' % (x + i, y + i, S - 2 * i, S - 2 * i)
              + '<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="none" stroke="#000" stroke-width="2" opacity="0.25"/>' % (x + i, y + i, S - 2 * i, S - 2 * i)
              + '<path d="M%d,%dH%dV%dC%d,%d %d,%d %d,%dZ" fill="url(#gloss)" opacity="%s"/>' % (
                  x + i, y + i, x + S - i, y + 70, x + S - 80, y + 96, x + 90, y + 120, x + i, y + 150, 0.5 if lit else 0.6)
              + ('' if lit else '<rect x="%d" y="%d" width="%d" height="%d" fill="#888" filter="url(#grain)" opacity="0.3"/>' % (x, y, S, S))
              + '</g>')
        if lit:
            glow += '<rect x="%d" y="%d" width="%d" height="%d" rx="60" fill="#ff5a1f" opacity="0.85" filter="url(#blur40)"/>' % (x - 46, y - 46, S + 92, S + 92)
            k += ('<rect x="%d" y="%d" width="%d" height="%d" rx="50" fill="#ffe2b0" opacity="0.55" filter="url(#blur20)"/>' % (x + 56, y + 56, S - 112, S - 112)
                  + '<rect x="%d" y="%d" width="%d" height="%d" rx="20" fill="none" stroke="#ffb070" stroke-width="3" opacity="0.8"/>' % (x, y, S, S))
        else:
            k += '<rect x="%d" y="%d" width="%d" height="%d" rx="20" fill="none" stroke="#000" stroke-width="2" opacity="0.5"/>' % (x, y, S, S)
        keys += k
    # orange spill onto the neighbouring caps
    spill = '<rect x="%d" y="%d" width="%d" height="%d" rx="120" fill="#ff6a25" opacity="0.22" filter="url(#blur40)"/>' % (X0 + P - 110, X0 + P - 110, S + 220, S + 220)
    lit_n = order.index('LIT')
    lx, ly = X0 + (lit_n % 3) * P, X0 + (lit_n // 3) * P
    relit = '<rect x="%d" y="%d" width="%d" height="%d" rx="40" fill="#ffb070" opacity="0.35" filter="url(#blur20)"/>' % (lx + 20, ly + 20, S - 40, S - 40)
    return svg(defs, body + glow + keys + spill + relit)


# -------------------------------------------------------------------------------------------- pneumatic tube carrier
def ptube():
    L, R, K = 410, 136, 0.24
    bgd, bgb = console('#27325a', '#11182f', '#050812')

    def seg(x0, x1, r, fill, extra=''):
        e = r * K
        return '<path d="M%s,%sA%.1f,%s 0 0 0 %s,%sL%s,%sA%.1f,%s 0 0 1 %s,%sZ" fill="%s"%s/>' % (
            x0, -r, e, r, x0, r, x1, r, e, r, x1, -r, fill, extra)

    alu = [(0, '#3a4049'), (0.07, '#8a929c'), (0.2, '#ffffff'), (0.32, '#c9cfd5'), (0.55, '#8d959f'), (0.78, '#4a515b'), (0.9, '#7f8791'), (1, '#262a31')]
    defs = bgd + ''.join([
        lin('alu', alu), lin('alu2', [(o, ramp([(0, '#000000'), (1, c)], 0.82)) for o, c in alu]),
        lin('felt', [(0, '#7a2404'), (0.1, '#d84a12'), (0.24, '#ff9a5c'), (0.4, '#ff5a1f'), (0.75, '#b83a08'), (1, '#5a1602')]),
        lin('paper', [(0, '#a89b7c'), (0.16, '#fffdf4'), (0.45, '#f3ead4'), (0.8, '#cbbe9e'), (1, '#8f8266')]),
        lin('band', [(0, '#7a2404'), (0.16, '#ffa46c'), (0.45, '#ff5a1f'), (0.8, '#c03c08'), (1, '#5a1602')]),
        lin('glassBack', [(0, '#8fb0d8', 0.30), (0.2, '#3a4a70', 0.25), (0.6, '#0a1024', 0.45), (1, '#5a78a8', 0.35)]),
        lin('glassFront', [(0, '#fff', 0.55), (0.05, '#fff', 0.10), (0.13, '#fff', 0.85), (0.2, '#fff', 0.16), (0.45, '#fff', 0.02),
                           (0.8, '#fff', 0.05), (0.92, '#cfe2ff', 0.38), (1, '#fff', 0.12)]),
        lin('endface', [(0, '#f4f6f8'), (0.5, '#9aa2ac'), (1, '#4a515b')], 0, 0, 1, 1),
        '<pattern id="knurl" width="12" height="12" patternUnits="userSpaceOnUse"><path d="M0,0L12,12M12,0L0,12" stroke="#000" stroke-width="2" opacity="0.4"/><path d="M0,2L10,12M10,0L12,2" stroke="#fff" stroke-width="1.2" opacity="0.4"/></pattern>',
        '<clipPath id="gl">%s</clipPath>' % seg(-236, 236, 120, '#000'),
    ])
    T = 'translate(512,512) rotate(-38)'
    shadow = ('<g transform="translate(548,582) rotate(-38)"><rect x="%d" y="%d" width="%d" height="%d" rx="70" fill="#000" opacity="0.7" filter="url(#blur20)"/></g>' % (-L - 20, -R + 10, 2 * L + 40, 2 * R - 10)
              + '<g transform="translate(524,540) rotate(-38)"><rect x="%d" y="%d" width="%d" height="%d" rx="60" fill="#000" opacity="0.55" filter="url(#blur8)"/></g>' % (-L, -R + 30, 2 * L, 2 * R - 50))
    # paper roll inside
    paper = (seg(-206, 196, 84, 'url(#paper)')
             + '<path d="M-206,-22H196" stroke="#6d6248" stroke-width="3" opacity="0.5"/><path d="M-206,-18H196" stroke="#000" stroke-width="10" opacity="0.10"/>'
             + '<path d="M-206,-26H196" stroke="#fff" stroke-width="2" opacity="0.7"/>'
             + seg(-40, 30, 85.5, 'url(#band)')
             + '<ellipse cx="196" cy="0" rx="%.1f" ry="84" fill="#e9dfc6"/>' % (84 * K)
             + ''.join('<ellipse cx="196" cy="0" rx="%.1f" ry="%d" fill="none" stroke="#8f8266" stroke-width="2.2" opacity="0.8"/>' % (r * K, r) for r in (84, 70, 56, 42, 28))
             + '<ellipse cx="196" cy="0" rx="%.1f" ry="20" fill="#2a2418"/>' % (20 * K))
    glass = (seg(-236, 236, 120, 'url(#glassBack)')
             + '<g clip-path="url(#gl)"><rect x="-270" y="-120" width="520" height="240" fill="#000" opacity="0.25" filter="url(#blur12)" transform="translate(0,150)"/>'
             + '<g transform="translate(6,14)" opacity="0.5" filter="url(#blur8)">' + seg(-206, 196, 84, '#000') + '</g>'
             + paper + '</g>'
             + seg(-236, 236, 120, 'url(#glassFront)')
             + '<path d="M-250,-88H226" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity="0.9"/>'
             + '<path d="M-240,-70H140" stroke="#fff" stroke-width="2" stroke-linecap="round" opacity="0.5"/>'
             + '<path d="M-236,96H236" stroke="#dbe8ff" stroke-width="3" opacity="0.35"/>')

    def cap(x0, x1, r, knurl=False):
        s = seg(x0, x1, r, 'url(#alu)')
        if knurl:
            s += seg(x0, x1, r, 'url(#knurl)') + seg(x0, x1, r, 'url(#capShade)')
        return s

    defs += lin('capShade', [(0, '#000', 0.35), (0.2, '#fff', 0.25), (0.5, '#000', 0), (1, '#000', 0.5)])
    left = (cap(-L, -306, R - 10) + cap(-L + 8, -L + 30, R - 10, True)
            + '<path d="M-306,%dV%d" stroke="#000" stroke-width="3" opacity="0.4"/>' % (-R + 10, R - 10)
            + cap(-312, -284, R) + seg(-286, -246, R + 4, 'url(#felt)')
            + '<g opacity="0.5">' + seg(-286, -246, R + 4, '#999', ' filter="url(#grain)"') + '</g>'
            + cap(-250, -232, R - 6))
    right_ = (cap(232, 250, R - 6) + seg(246, 286, R + 4, 'url(#felt)')
              + '<g opacity="0.5">' + seg(246, 286, R + 4, '#999', ' filter="url(#grain)"') + '</g>'
              + cap(284, 312, R) + cap(306, L, R - 10) + cap(L - 34, L - 10, R - 10, True)
              + '<ellipse cx="%d" cy="0" rx="%.1f" ry="%d" fill="url(#endface)"/>' % (L, (R - 10) * K, R - 10)
              + '<ellipse cx="%d" cy="0" rx="%.1f" ry="%d" fill="none" stroke="#fff" stroke-width="2.5" opacity="0.8"/>' % (L, (R - 10) * K, R - 10)
              + '<ellipse cx="%d" cy="0" rx="%.1f" ry="%d" fill="url(#bevIn)"/>' % (L, (R - 34) * K, R - 34)
              + '<ellipse cx="%d" cy="0" rx="%.1f" ry="%d" fill="url(#endface)"/>' % (L, (R - 44) * K, R - 44)
              + '<ellipse cx="%d" cy="0" rx="%.1f" ry="%d" fill="url(#felt)"/>' % (L, 40 * K, 40)
              + '<ellipse cx="%d" cy="0" rx="%.1f" ry="%d" fill="none" stroke="#3a0e00" stroke-width="2" opacity="0.7"/>' % (L, 40 * K, 40))
    # rings where metal meets glass need the glass drawn between left and right stacks
    body = bgb + shadow + '<g transform="%s">' % T + left + glass + right_ + '</g>'
    return svg(defs, body)


# ----------------------------------------------------------------------------------------------------------- CRT
def crt():
    scr = superpath(512, 508, 396, 396, 4.2)
    bez1 = superpath(512, 508, 446, 446, 4.6)
    bez2 = superpath(512, 508, 418, 418, 4.4)
    bub = ('M392,300H632A104,104 0 0 1 736,404V508A104,104 0 0 1 632,612H486L352,724L392,612'
           'A104,104 0 0 1 288,508V404A104,104 0 0 1 392,300Z')
    dots = ''.join('<circle cx="%d" cy="456" r="31"/>' % x for x in (406, 512, 618))
    grat = (''.join('<line x1="%d" y1="100" x2="%d" y2="920" />' % (x, x) for x in range(172, 900, 85))
            + ''.join('<line x1="100" y1="%d" x2="920" y2="%d"/>' % (y, y) for y in range(168, 900, 85)))
    defs = ''.join([
        rad('bg', [(0, '#343c52'), (0.5, '#1c2236'), (1, '#0a0d1a')], '28%', '20%', '100%'),
        lin('bezA', [(0, '#06080e'), (0.5, '#141a2a'), (1, '#4a5470')], 0.2, 0, 0.8, 1),
        lin('bezB', [(0, '#000'), (0.6, '#0a0d16'), (1, '#262d42')], 0.2, 0, 0.8, 1),
        rad('tube', [(0, '#3a2414'), (0.45, '#1a120e'), (0.85, '#0a0808'), (1, '#040404')], '50%', '48%', '62%'),
        rad('vig', [(0, '#000', 0), (0.62, '#000', 0), (0.88, '#000', 0.55), (1, '#000', 0.9)], '50%', '50%', '62%'),
        rad('bulge', [(0, '#fff', 0.20), (0.5, '#fff', 0.05), (1, '#fff', 0)], '34%', '24%', '60%'),
        lin('refl', [(0, '#fff', 0.42), (0.6, '#fff', 0.10), (1, '#fff', 0)], 0, 0, 0.6, 1),
        '<pattern id="scan" width="8" height="7" patternUnits="userSpaceOnUse"><rect width="8" height="3" fill="#000" opacity="0.42"/></pattern>',
        '<clipPath id="sc"><path d="%s"/></clipPath>' % scr,
        '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1.6"/></filter>',
    ])
    body = ('<rect width="1024" height="1024" fill="url(#bg)"/><rect width="1024" height="1024" fill="#888" filter="url(#grain)" opacity="0.6"/>'
            + '<rect width="1024" height="6" fill="#fff" opacity="0.16"/>'
            + '<path d="%s" fill="#000" opacity="0.5" filter="url(#blur8)"/>' % superpath(512, 508, 452, 452, 4.6)
            + '<path d="%s" fill="url(#bezA)"/>' % bez1
            + '<path d="%s" fill="none" stroke="#fff" stroke-width="2.5" opacity="0.16"/>' % bez1
            + '<path d="%s" fill="url(#bezB)"/>' % bez2
            + '<path d="%s" fill="url(#tube)"/>' % scr
            + '<g clip-path="url(#sc)">'
            + '<ellipse cx="512" cy="500" rx="330" ry="290" fill="#ff5a1f" opacity="0.20" filter="url(#blur40)"/>'
            + '<g stroke="#ff7a35" stroke-width="2" opacity="0.13">' + grat + '</g>'
            # phosphor trace: halo, body, hot core
            + '<g filter="url(#blur20)" opacity="0.95"><path d="%s" fill="#ff5a1f" fill-opacity="0.25" stroke="#ff5a1f" stroke-width="40" stroke-linejoin="round"/><g fill="#ff5a1f">%s</g></g>' % (bub, dots)
            + '<g filter="url(#soft)"><path d="%s" fill="#ff5a1f" fill-opacity="0.16" stroke="#ff6424" stroke-width="26" stroke-linejoin="round"/>' % bub
            + '<path d="%s" fill="none" stroke="#ffc590" stroke-width="9" stroke-linejoin="round"/>' % bub
            + '<g fill="#ff7a35">%s</g><g fill="#ffd2a6" transform="translate(512,456) scale(0.6) translate(-512,-456)" opacity="0.0">%s</g></g>' % (dots, dots)
            + ''.join('<circle cx="%d" cy="456" r="17" fill="#ffd9b4" filter="url(#blur3)"/>' % x for x in (406, 512, 618))
            + '<rect width="1024" height="1024" fill="url(#scan)"/>'
            + '<rect width="1024" height="1024" fill="url(#vig)"/>'
            + '<rect width="1024" height="1024" fill="url(#bulge)"/>'
            # window reflection on the curved glass
            + '<path d="M176,236C236,176 420,150 560,150C420,190 300,260 236,420C210,480 196,560 190,640C150,500 140,330 176,236Z" fill="url(#refl)" opacity="0.55"/>'
            + '<path d="M850,700C860,760 840,820 800,850C830,800 842,750 850,700Z" fill="#fff" opacity="0.12"/>'
            + '<path d="%s" fill="none" stroke="#000" stroke-width="46" opacity="0.75" filter="url(#blur12)" transform="translate(8,12)"/>' % scr
            + '</g>'
            + '<path d="%s" fill="none" stroke="#000" stroke-width="4" opacity="0.9"/>' % scr)
    return svg(defs, body)


# --------------------------------------------------------------------------------------------------------- patch
def patch():
    R0, R1 = 426, 472
    g = lcg(23)
    TH = [(0, '#7a2200'), (0.45, '#f2501a'), (0.75, '#ff7a3c'), (1, '#ffc59a')]
    merrow = ''
    N = 270
    for i in range(N):
        a = 2 * math.pi * i / N
        t = 0.48 + 0.3 * math.cos(a - math.radians(225)) + 0.22 * (next(g) - 0.5)
        tw = 0.045
        merrow += '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="8.5" stroke-linecap="round"/>' % (
            C + R0 * math.cos(a), C + R0 * math.sin(a), C + R1 * math.cos(a + tw), C + R1 * math.sin(a + tw), ramp(TH, t))
    bub = ('M388,292H636A112,112 0 0 1 748,404V520A112,112 0 0 1 636,632H494L352,752L392,632'
           'A112,112 0 0 1 276,520V404A112,112 0 0 1 388,292Z')
    sx, sy, so, si = 512, 458, 124, 52
    star = poly([(sx + (so if k % 2 == 0 else si) * math.cos(-math.pi / 2 + k * math.pi / 5),
                  sy + (so if k % 2 == 0 else si) * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)], True)
    ring_t = 'translate(512,506) rotate(-20)'
    back = 'M-404,0A404,150 0 0 1 404,0'
    front = 'M404,0A404,150 0 0 1 -404,0'

    def thread(d, w, col, dark, light):
        return ('<path d="%s" fill="none" stroke="#000" stroke-width="%d" opacity="0.5" filter="url(#blur3)" transform="translate(4,7)"/>' % (d, w + 4)
                + '<g filter="url(#bevelS)"><path d="%s" fill="none" stroke="%s" stroke-width="%d" stroke-linecap="round"/></g>' % (d, col, w)
                + '<path d="%s" fill="none" stroke="%s" stroke-width="%d" stroke-dasharray="2.2 4.4" opacity="0.5"/>' % (d, dark, w)
                + '<path d="%s" fill="none" stroke="%s" stroke-width="%d" stroke-dasharray="1.4 5.2" stroke-dashoffset="3" opacity="0.28"/>' % (d, light, w))

    tiny = ''
    for (x, y, s) in ((236, 250, 15), (800, 236, 18), (770, 760, 14), (214, 700, 12), (640, 196, 10), (300, 820, 10), (848, 560, 11)):
        tiny += ('<path d="M%d,%dV%dM%d,%dH%d" stroke="#000" stroke-width="7" opacity="0.4" transform="translate(2,3)"/>' % (x, y - s, y + s, x - s, y, x + s)
                 + '<path d="M%d,%dV%dM%d,%dH%d" stroke="#f3ead2" stroke-width="6" stroke-linecap="round"/>' % (x, y - s, y + s, x - s, y, x + s))
    defs = ''.join([
        rad('fab', [(0, '#1d2950'), (0.55, '#10172f'), (1, '#070b1a')], '30%', '24%', '100%'),
        rad('ground', [(0, '#1c2850'), (0.6, '#111936'), (1, '#0a1024')], '32%', '26%', '95%'),
        '<pattern id="twill" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="9" height="3.2" fill="#fff" opacity="0.085"/><rect y="4.5" width="9" height="3" fill="#000" opacity="0.30"/></pattern>',
        '<pattern id="twill2" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><rect width="7" height="2.6" fill="#fff" opacity="0.075"/><rect y="3.5" width="7" height="2.4" fill="#000" opacity="0.30"/></pattern>',
        '<pattern id="satin" width="6.5" height="40" patternUnits="userSpaceOnUse" patternTransform="rotate(28)"><rect width="2.3" height="40" fill="#5a4a22" opacity="0.30"/><rect x="3.2" width="1.8" height="40" fill="#fff" opacity="0.65"/></pattern>',
        '<pattern id="satinO" width="6.5" height="40" patternUnits="userSpaceOnUse" patternTransform="rotate(-62)"><rect width="2.3" height="40" fill="#4a1000" opacity="0.38"/><rect x="3.2" width="1.8" height="40" fill="#ffb080" opacity="0.38"/></pattern>',
        rad('torus', [(0, '#000', 0), (0.895, '#000', 0), (0.905, '#000', 0.55), (0.93, '#000', 0.0), (0.95, '#fff', 0.14), (0.975, '#000', 0.12), (1, '#000', 0.6)], 512, 512, 474, user=True),
        lin('lightL', [(0, '#fff', 0.14), (0.5, '#fff', 0), (1, '#000', 0.30)], 0, 0, 1, 1),
        '<clipPath id="pc"><circle cx="512" cy="512" r="440"/></clipPath><clipPath id="bc"><path d="%s"/></clipPath><clipPath id="stc"><path d="%s"/></clipPath>' % (bub, star),
    ])
    body = ('<rect width="1024" height="1024" fill="url(#fab)"/><rect width="1024" height="1024" fill="url(#twill)"/>'
            + '<rect width="1024" height="1024" fill="#888" filter="url(#grain)" opacity="0.35"/>'
            + '<circle cx="524" cy="530" r="478" fill="#000" opacity="0.7" filter="url(#blur12)"/>'
            + '<circle cx="512" cy="512" r="440" fill="url(#ground)"/><circle cx="512" cy="512" r="440" fill="url(#twill2)"/>'
            + '<circle cx="512" cy="512" r="440" fill="#888" filter="url(#grain)" opacity="0.35"/>'
            + '<g clip-path="url(#pc)">' + tiny
            + '<g transform="%s">' % ring_t + thread(back, 30, '#ff5a1f', '#5a1400', '#ffb080') + '</g>'
            # bubble: satin stitch fill with a raised outline
            + '<path d="%s" fill="#000" opacity="0.6" filter="url(#blur8)" transform="translate(7,11)"/>' % bub
            + '<g filter="url(#bevel)"><path d="%s" fill="#f1e7cd" stroke="#f1e7cd" stroke-width="10" stroke-linejoin="round"/></g>' % bub
            + '<g clip-path="url(#bc)"><rect width="1024" height="1024" fill="url(#satin)"/>'
            + ''.join('<path d="M200,%dL840,%d" stroke="#5a4a22" stroke-width="2.5" opacity="0.22"/>' % (y, y + 60) for y in range(250, 760, 74))
            + '</g>'
            + '<path d="%s" fill="none" stroke="#e2d6b4" stroke-width="15" stroke-linejoin="round"/>' % bub
            + '<path d="%s" fill="none" stroke="#8d7c4c" stroke-width="15" stroke-linejoin="round" stroke-dasharray="2.2 4.6" opacity="0.5"/>' % bub
            + '<path d="%s" fill="none" stroke="#fff" stroke-width="15" stroke-linejoin="round" stroke-dasharray="1.6 5.2" stroke-dashoffset="3" opacity="0.6"/>' % bub
            # star
            + '<path d="%s" fill="#000" opacity="0.45" filter="url(#blur3)" transform="translate(4,6)"/>' % star
            + '<g filter="url(#bevelS)"><path d="%s" fill="#ff5a1f" stroke="#ff5a1f" stroke-width="8" stroke-linejoin="round"/></g>' % star
            + '<g clip-path="url(#stc)"><rect width="1024" height="1024" fill="url(#satinO)"/></g>'
            + '<path d="%s" fill="none" stroke="#b83a08" stroke-width="7" stroke-linejoin="round" stroke-dasharray="2.2 4" opacity="0.8"/>' % star
            + '<g transform="%s">' % ring_t + thread(front, 30, '#ff5a1f', '#5a1400', '#ffb080')
            # satellite bead on the ring
            + '<circle cx="300" cy="-101" r="30" fill="#000" opacity="0.5" filter="url(#blur3)" transform="translate(4,6)"/>'
            + '<g filter="url(#bevelS)"><circle cx="300" cy="-101" r="27" fill="#f1e7cd"/></g>'
            + '<circle cx="300" cy="-101" r="20" fill="none" stroke="#8d7c4c" stroke-width="14" stroke-dasharray="2 4" opacity="0.4"/></g>'
            + '</g>'
            + '<circle cx="512" cy="512" r="449" fill="none" stroke="#7a2200" stroke-width="58"/>' + merrow
            + '<circle cx="512" cy="512" r="474" fill="url(#torus)"/>'
            + '<rect width="1024" height="1024" fill="url(#lightL)"/>')
    return svg(defs, body)


ICONS = [('headset', headset), ('hotline', hotline), ('squawkbox', squawkbox), ('commkeys', commkeys),
         ('ptube', ptube), ('crt', crt), ('patch', patch)]


def mask(src, dst, size):
    r = round(size * 0.2246)
    subprocess.run(['magick', src, '-resize', '%dx%d' % (size, size), '(', '-size', '%dx%d' % (size, size), 'xc:black', '-fill', 'white',
                    '-draw', 'roundrectangle 0,0 %d,%d %d,%d' % (size - 1, size - 1, r, r), ')', '-alpha', 'off',
                    '-compose', 'CopyOpacity', '-composite', dst], check=True)


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    only = sys.argv[2:]
    for name, fn in ICONS:
        if only and name not in only:
            continue
        p = os.path.join(out, name + '.svg')
        with open(p, 'w') as f:
            f.write(fn())
        png = os.path.join(out, name + '.png')
        subprocess.run(['rsvg-convert', '-w', '1024', '-h', '1024', p, '-o', png], check=True)
        # flatten onto ink so the PNG carries no alpha channel at all
        subprocess.run(['magick', png, '-background', INK, '-alpha', 'remove', '-alpha', 'off', png], check=True)
    pngs = [os.path.join(out, n + '.png') for n, _ in ICONS if os.path.exists(os.path.join(out, n + '.png'))]
    # contact sheet: large tiles and a 120px row, both with the iOS-style rounded mask
    big, small = [], []
    for p in pngs:
        b, s = p.replace('.png', '-mb.png'), p.replace('.png', '-ms.png')
        mask(p, b, 420)
        mask(p, s, 120)
        big.append(b)
        small.append(s)
    tb, ts = os.path.join(out, '_big.png'), os.path.join(out, '_small.png')
    subprocess.run(['magick', 'montage', *big, '-tile', '4x', '-geometry', '420x420+26+26', '-background', '#1b1c20', tb], check=True)
    subprocess.run(['magick', 'montage', *small, '-tile', '7x1', '-geometry', '120x120+40+36', '-background', '#1b1c20', ts], check=True)
    subprocess.run(['magick', tb, ts, '-background', '#1b1c20', '-gravity', 'center', '-append', '-alpha', 'remove', '-alpha', 'off',
                    os.path.join(out, 'sheet.png')], check=True)
    for m in big + small + [tb, ts]:
        os.remove(m)
