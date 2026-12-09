#!/usr/bin/env python3
"""Mission Control Chat: headset-on-a-head icon concepts. Same technique and helpers as mcchat_skeuo.py.
python3 mcchat_heads.py OUTDIR  ->  <id>.svg, <id>.png, sheet.png"""
import math, os, subprocess, sys
from mcchat_skeuo import lin, rad, svg, console, conic, ramp, aniso, STEEL, bez, poly

def cup(i, x, y, w, h, lampside):
    """Ear cup: black shell, steel ring, orange lamp."""
    d = lin('cup' + i, [(0, '#4a5160'), (0.35, '#1c2029'), (1, '#05060a')], 0, 0, 1, 1)
    b = ('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="#000" opacity="0.6" filter="url(#blur12)" transform="translate(10,16)"/>' % (x, y, w, h, w // 2)
         + '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="url(#cup%s)"/>' % (x, y, w, h, w // 2, i)
         + '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="none" stroke="url(#bev)" stroke-width="7"/>' % (x + 5, y + 5, w - 10, h - 10, w // 2 - 5)
         + '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="#fff" opacity="0.28" filter="url(#blur8)"/>' % (x + 16, y + 22, w // 3, h // 3, w // 6))
    lx = x + (w * 0.5)
    b += ('<circle cx="%.0f" cy="%d" r="34" fill="#ff5a1f" opacity="0.7" filter="url(#blur12)"/>' % (lx, y + h - 54)
          + '<circle cx="%.0f" cy="%d" r="17" fill="#ffb27a"/><circle cx="%.0f" cy="%d" r="17" fill="none" stroke="#c23a08" stroke-width="4"/>' % (lx, y + h - 54, lx, y + h - 54)
          + '<circle cx="%.0f" cy="%d" r="6" fill="#fff" opacity="0.85"/>' % (lx - 5, y + h - 60)) if lampside else ''
    return d, b

def band(pts, wd=46):
    p = poly(pts)
    return ('<path d="%s" fill="none" stroke="#000" stroke-width="%d" stroke-linecap="round" opacity="0.55" filter="url(#blur12)" transform="translate(8,14)"/>' % (p, wd + 6)
            + '<path d="%s" fill="none" stroke="#14171d" stroke-width="%d" stroke-linecap="round"/>' % (p, wd)
            + '<path d="%s" fill="none" stroke="url(#bandg)" stroke-width="%d" stroke-linecap="round"/>' % (p, wd - 10)
            + '<path d="%s" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity="0.7" transform="translate(-3,-7)"/>' % p)

def boom(pts, mx, my, rot, k=1.0):
    p = poly(pts)
    return ('<path d="%s" fill="none" stroke="#000" stroke-width="22" stroke-linecap="round" opacity="0.5" filter="url(#blur8)" transform="translate(8,12)"/>' % p
            + '<path d="%s" fill="none" stroke="#1a1d24" stroke-width="20" stroke-linecap="round"/>' % p
            + '<path d="%s" fill="none" stroke="#d9dee3" stroke-width="10" stroke-linecap="round"/>' % p
            + '<path d="%s" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" transform="translate(-1,-3)"/>' % p
            + '<g transform="translate(%d %d) scale(%s) translate(%d %d)">' % (mx, my, k, -mx, -my)
            + '<g transform="rotate(%d %d %d)"><ellipse cx="%d" cy="%d" rx="62" ry="40" fill="#000" opacity="0.55" filter="url(#blur8)" transform="translate(8,12)"/>' % (rot, mx, my, mx, my)
            + '<ellipse cx="%d" cy="%d" rx="60" ry="38" fill="url(#foam)"/><ellipse cx="%d" cy="%d" rx="60" ry="38" fill="#888" filter="url(#grain)" opacity="0.9"/>' % (mx, my, mx, my)
            + '<ellipse cx="%d" cy="%d" rx="26" ry="10" fill="#fff" opacity="0.22" filter="url(#blur3)"/></g></g>' % (mx - 14, my - 16))

BANDG = lin('bandg', [(0, '#f4f6f8'), (0.3, '#aab1b9'), (0.7, '#565d67'), (1, '#22262d')], 0, 0, 1, 1)
FOAM = rad('foam', [(0, '#4b505b'), (0.6, '#1d2028'), (1, '#07080c')], '38%', '30%', '80%')

# ------------------------------------------------------------------------------------------------- astronaut
def astronaut():
    d0, b0 = console()
    dl, bl = cup('L', 62, 372, 128, 246, True)
    dr, br = cup('R', 834, 372, 128, 246, False)
    defs = d0 + dl + dr + BANDG + FOAM + ''.join([
        rad('helm', [(0, '#ffffff'), (0.45, '#e9edf2'), (0.8, '#aab3c2'), (1, '#5d6678')], '34%', '26%', '82%'),
        rad('visor', [(0, '#fff9d6'), (0.16, '#ffd766'), (0.45, '#e59a1c'), (0.78, '#8a4a0c'), (1, '#2e1604')], '50%', '50%', '78%', '30%', '22%'),
        lin('vland', [(0, '#3a1c05', 0), (0.5, '#3a1c05', 0.55), (1, '#150900', 0.9)]),
        lin('vgl', [(0, '#fff', 0.7), (0.5, '#fff', 0.08), (1, '#fff', 0)], 0.1, 0, 0.6, 1),
        lin('suit', [(0, '#f7f8fa'), (0.5, '#cfd5de'), (1, '#7f8898')], 0.1, 0, 0.8, 1),
        lin('ringg', [(0, '#5a616b'), (0.2, '#f6f8f9'), (0.5, '#aab1b9'), (0.8, '#4c525c'), (1, '#1c1f25')], 0, 0, 1, 0),
        '<clipPath id="vc"><rect x="232" y="268" width="560" height="430" rx="205"/></clipPath>',
    ])
    suit = ('<path d="M-20,1040C0,900 150,840 300,820L724,820C874,840 1024,900 1044,1040Z" fill="url(#suit)"/>'
            '<path d="M-20,1040C0,900 150,840 300,820L724,820C874,840 1024,900 1044,1040Z" fill="#888" filter="url(#grain)" opacity="0.6"/>'
            '<ellipse cx="512" cy="838" rx="290" ry="66" fill="#000" opacity="0.5" filter="url(#blur12)"/>'
            '<ellipse cx="512" cy="822" rx="282" ry="62" fill="url(#ringg)"/><ellipse cx="512" cy="812" rx="262" ry="46" fill="#c8341c"/>'
            '<ellipse cx="512" cy="806" rx="262" ry="42" fill="none" stroke="#fff" stroke-width="4" opacity="0.5"/>')
    helmet = ('<circle cx="524" cy="494" r="372" fill="#000" opacity="0.6" filter="url(#blur20)"/>'
              '<circle cx="512" cy="470" r="368" fill="url(#helm)"/>'
              '<rect x="216" y="252" width="592" height="462" rx="221" fill="#1a1d24"/>'
              '<rect x="220" y="256" width="584" height="454" rx="217" fill="none" stroke="url(#bevIn)" stroke-width="8"/>'
              '<rect x="232" y="268" width="560" height="430" rx="205" fill="url(#visor)"/>'
              '<g clip-path="url(#vc)"><path d="M200,560C360,500 660,500 830,560L830,720L200,720Z" fill="url(#vland)"/>'
              '<rect x="232" y="268" width="560" height="430" rx="205" fill="none" stroke="#2a1200" stroke-width="34" opacity="0.6" filter="url(#blur12)"/>'
              '<path d="M250,470C260,330 380,276 520,272C420,330 330,400 300,520Z" fill="url(#vgl)"/>'
              '<rect x="610" y="330" width="64" height="88" rx="12" fill="#fff" opacity="0.55" transform="skewX(-8)"/>'
              '<rect x="690" y="340" width="34" height="74" rx="10" fill="#fff" opacity="0.35" transform="skewX(-8)"/></g>')
    arc = [(512 + 392 * math.cos(math.radians(a)), 470 + 392 * math.sin(math.radians(a))) for a in range(-176, -3, 3)]
    mic = bez((120, 600), (130, 760), (250, 800), (372, 742))
    body = b0 + suit + helmet + band(arc) + bl + br + boom(mic, 420, 722, -22)
    return svg(defs, body)

# ------------------------------------------------------------------------------------------------ controller
def controller():
    defs = BANDG + FOAM + ''.join([
        rad('bg', [(0, '#1b2440'), (0.55, '#0a0f20'), (1, '#03040a')], '50%', '30%', '90%'),
        rad('hair', [(0, '#5a4636'), (0.5, '#2c2019'), (1, '#0e0906')], '36%', '26%', '80%'),
        lin('neck', [(0, '#b98564'), (0.5, '#d9a47e'), (1, '#8a5c40')], 0, 0, 1, 0),
        lin('shirt', [(0, '#ffffff'), (0.45, '#dfe5ee'), (1, '#8a94a8')], 0.2, 0, 0.7, 1),
        lin('scrG', [(0, '#7dffa4'), (1, '#1f9c52')]), lin('scrA', [(0, '#ffd08a'), (1, '#ff7a30')]), lin('scrB', [(0, '#a8d8ff'), (1, '#3a7fd0')]),
    ])
    body = '<rect width="1024" height="1024" fill="url(#bg)"/>'
    scr = ''
    for (x, y, w, h, g) in ((-40, 90, 330, 250, 'scrG'), (330, 60, 364, 280, 'scrB'), (734, 90, 330, 250, 'scrA')):
        scr += '<rect x="%d" y="%d" width="%d" height="%d" rx="34" fill="url(#%s)"/>' % (x, y, w, h, g)
        for k in range(5):
            scr += '<rect x="%d" y="%d" width="%d" height="14" rx="7" fill="#fff" opacity="0.55"/>' % (x + 34, y + 44 + k * 40, (w - 68) * (0.9, 0.6, 0.8, 0.45, 0.7)[k])
    body += '<g filter="url(#blur40)" opacity="0.75">' + scr + '</g><g filter="url(#blur12)" opacity="0.95">' + scr + '</g>'
    body += '<rect y="420" width="1024" height="604" fill="#04060c" opacity="0.55" filter="url(#blur40)"/><rect width="1024" height="1024" fill="#888" filter="url(#grain)" opacity="0.45"/>'
    sh = 'M-30,1040C-10,900 150,850 330,826L420,800L604,800L694,826C874,850 1034,900 1054,1040Z'
    body += ('<path d="%s" fill="#000" opacity="0.6" filter="url(#blur20)" transform="translate(0,-14)"/>' % sh
             + '<rect x="418" y="660" width="188" height="190" fill="url(#neck)"/><rect x="418" y="660" width="188" height="80" fill="#000" opacity="0.35" filter="url(#blur12)"/>'
             + '<path d="%s" fill="url(#shirt)"/><path d="%s" fill="#888" filter="url(#grain)" opacity="0.5"/>' % (sh, sh)
             + '<path d="M392,812C440,770 584,770 632,812C590,850 434,850 392,812Z" fill="#ffffff"/>'
             + '<path d="M392,812C440,850 584,850 632,812" fill="none" stroke="#8a94a8" stroke-width="6" opacity="0.8"/>'
             + '<path d="M512,850L512,1024" stroke="#8a94a8" stroke-width="5" opacity="0.5"/>')
    head = 'M512,236C664,236 742,356 736,520C730,650 664,742 512,742C360,742 294,650 288,520C282,356 360,236 512,236Z'
    body += ('<path d="%s" fill="#000" opacity="0.6" filter="url(#blur20)" transform="translate(10,18)"/>' % head
             + '<path d="%s" fill="url(#hair)"/><path d="%s" fill="#fff" filter="url(#brushW)" opacity="0.09"/>' % (head, head)
             + '<path d="%s" fill="none" stroke="#9fd4ff" stroke-width="10" opacity="0.75" filter="url(#blur8)"/>' % head
             + '<path d="M340,330C400,262 520,246 600,262" fill="none" stroke="#fff" stroke-width="16" opacity="0.3" filter="url(#blur12)"/>')
    dl, bl = cup('L', 212, 430, 116, 230, True)
    dr, br = cup('R', 696, 430, 116, 230, False)
    arc = [(512 + 252 * math.cos(math.radians(a)), 500 + 290 * math.sin(math.radians(a))) for a in range(-172, -7, 3)]
    cord = [(246 + 24 * math.sin(t / 8 * 2 * math.pi) - t * 0.16, 660 + t * 1.25 + 9 * math.cos(t / 8 * 2 * math.pi)) for t in range(0, 232)]
    cp = poly(cord)
    body += (band(arc, 44) + boom(bez((228, 610), (150, 640), (110, 600), (96, 520)), 92, 500, 70)
             + '<path d="%s" fill="none" stroke="#000" stroke-width="16" opacity="0.5" filter="url(#blur8)" transform="translate(6,8)"/>' % cp
             + '<path d="%s" fill="none" stroke="#15181e" stroke-width="11" stroke-linecap="round"/><path d="%s" fill="none" stroke="#6b727d" stroke-width="4" stroke-linecap="round" transform="translate(-3,-3)"/>' % (cp, cp)
             + bl + br)
    return svg(defs + dl + dr, body)

# ---------------------------------------------------------------------------------- Apollo "Snoopy cap" astronaut
def snoopy():
    d0, b0 = console('#2a3560', '#121a36', '#050812')
    defs = d0 + FOAM + BANDG + ''.join([
        rad('skin', [(0, '#f3c9a6'), (0.55, '#d79f78'), (1, '#8f5d3e')], '40%', '34%', '75%'),
        rad('cap', [(0, '#ffffff'), (0.5, '#e6e9ee'), (1, '#98a1b2')], '36%', '22%', '85%'),
        rad('ear', [(0, '#6a4a34'), (0.6, '#3a2618'), (1, '#170d07')], '36%', '28%', '80%'),
        rad('bub', [(0, '#fff', 0), (0.8, '#cfe2ff', 0.05), (0.95, '#dcebff', 0.35), (1, '#fff', 0.7)]),
        lin('bgl', [(0, '#fff', 0.6), (0.5, '#fff', 0.06), (1, '#fff', 0)], 0.1, 0, 0.6, 1),
        lin('suit', [(0, '#f7f8fa'), (0.5, '#cfd5de'), (1, '#7f8898')], 0.1, 0, 0.8, 1),
        lin('ringg', [(0, '#5a616b'), (0.2, '#f6f8f9'), (0.5, '#aab1b9'), (0.8, '#4c525c'), (1, '#1c1f25')], 0, 0, 1, 0),
        '<clipPath id="bc"><circle cx="512" cy="462" r="400"/></clipPath>',
    ])
    suit = ('<path d="M-20,1040C0,920 150,870 300,852L724,852C874,870 1024,920 1044,1040Z" fill="url(#suit)"/>'
            '<ellipse cx="512" cy="856" rx="330" ry="70" fill="#000" opacity="0.5" filter="url(#blur12)"/>'
            '<ellipse cx="512" cy="842" rx="322" ry="64" fill="url(#ringg)"/><ellipse cx="512" cy="832" rx="300" ry="46" fill="#1d4fb0"/>'
            '<ellipse cx="512" cy="826" rx="300" ry="42" fill="none" stroke="#fff" stroke-width="4" opacity="0.5"/>')
    face = 'M512,250C640,250 700,350 694,500C688,640 610,744 512,744C414,744 336,640 330,500C324,350 384,250 512,250Z'
    capp = 'M512,206C672,206 748,326 742,470C740,520 730,560 716,600L690,470C676,380 610,340 512,340C414,340 348,380 334,470L308,600C294,560 284,520 282,470C276,326 352,206 512,206Z'
    head = ('<rect x="440" y="700" width="144" height="130" fill="#b9825f"/>'
            '<path d="%s" fill="url(#skin)"/>' % face
            + '<path d="M512,430C500,500 486,548 500,566C512,574 530,572 540,562" fill="none" stroke="#8f5d3e" stroke-width="9" stroke-linecap="round" opacity="0.55" filter="url(#blur3)"/>'
            + '<path d="M404,418C430,404 462,406 482,418M542,418C562,406 594,404 620,418" fill="none" stroke="#3a2618" stroke-width="11" stroke-linecap="round" opacity="0.75"/>'
            + '<ellipse cx="444" cy="462" rx="17" ry="20" fill="#1c1410"/><ellipse cx="580" cy="462" rx="17" ry="20" fill="#1c1410"/>'
            + '<circle cx="438" cy="455" r="6" fill="#fff" opacity="0.85"/><circle cx="574" cy="455" r="6" fill="#fff" opacity="0.85"/>'
            + '<path d="M466,628C496,648 530,648 560,626" fill="none" stroke="#7a3f30" stroke-width="10" stroke-linecap="round" opacity="0.75"/>'
            + '<path d="%s" fill="#000" opacity="0.45" filter="url(#blur12)" transform="translate(0,14)"/>' % capp
            + '<path d="%s" fill="url(#cap)"/><path d="%s" fill="#888" filter="url(#grain)" opacity="0.6"/>' % (capp, capp)
            + '<path d="M512,206L512,340" stroke="#98a1b2" stroke-width="6" opacity="0.7"/>')
    ears = ''
    for x in (262, 762):
        ears += ('<ellipse cx="%d" cy="530" rx="78" ry="128" fill="#000" opacity="0.5" filter="url(#blur12)" transform="translate(6,12)"/>' % x
                 + '<ellipse cx="%d" cy="520" rx="74" ry="124" fill="url(#ear)"/><ellipse cx="%d" cy="520" rx="60" ry="108" fill="none" stroke="#8a6a50" stroke-width="5" opacity="0.6"/>' % (x, x)
                 + '<ellipse cx="%d" cy="472" rx="24" ry="40" fill="#fff" opacity="0.18" filter="url(#blur8)"/>' % (x - 18))
    strap = '<path d="M300,636C380,790 644,790 724,636" fill="none" stroke="#3a2618" stroke-width="30" stroke-linecap="round"/><path d="M300,636C380,790 644,790 724,636" fill="none" stroke="#7a5a42" stroke-width="5" opacity="0.7" transform="translate(0,-9)"/>'
    mics = boom(bez((250, 620), (262, 690), (320, 700), (372, 672)), 392, 664, -24, 0.6) + boom(bez((774, 620), (762, 690), (704, 700), (652, 672)), 632, 664, 24, 0.6)
    bubble = ('<circle cx="512" cy="462" r="400" fill="url(#bub)"/><circle cx="512" cy="462" r="398" fill="none" stroke="#fff" stroke-width="5" opacity="0.7"/>'
              '<g clip-path="url(#bc)"><path d="M130,470C140,250 300,100 520,84C380,180 250,300 210,520Z" fill="url(#bgl)"/>'
              '<rect x="690" y="170" width="70" height="110" rx="14" fill="#fff" opacity="0.4" transform="rotate(24 725 225)"/></g>')
    return svg(defs, b0 + suit + head + strap + ears + mics + bubble)

ICONS = [('astronaut', astronaut), ('controller', controller), ('snoopy', snoopy)]
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for n, f in ICONS:
        open('%s/%s.svg' % (out, n), 'w').write(f())
        subprocess.run(['rsvg-convert', '-w', '1024', '-h', '1024', '%s/%s.svg' % (out, n), '-o', '%s/%s.png' % (out, n)], check=True)
        subprocess.run(['magick', '%s/%s.png' % (out, n), '-background', '#0b1020', '-alpha', 'remove', '-alpha', 'off', '%s/%s.png' % (out, n)], check=True)
        subprocess.run(['magick', '%s/%s.png' % (out, n), '-resize', '460x460', '(', '+clone', '-alpha', 'transparent', '-fill', 'white', '-draw', 'roundrectangle 0,0 459,459 104,104', ')', '-compose', 'DstIn', '-composite', '%s/_%s.png' % (out, n)], check=True)
    subprocess.run(['magick', 'montage'] + ['%s/_%s.png' % (out, n) for n, _ in ICONS] + ['-tile', '3x1', '-geometry', '+26+26', '-background', '#16181d', '%s/sheet.png' % out], check=True)
    for n, _ in ICONS: os.remove('%s/_%s.png' % (out, n))
