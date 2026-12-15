"""Эпизод «One Dead Bulb» (Одна перегоревшая лампочка): снежный двор, ёлка и маленький помощник.

Hook: two cord ends snap together, the tree blazes on — and instantly dies.
He taps every bulb ("Not this one."), finds the dead one at the very top, can't reach it,
jumps, throws a snowball that lands on his own head and gives up in the snow.
Twist: a robin lands on the top, pecks the bulb — the tree and then the whole street light up.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import Painter, color, clamp, ease, mix, WHITE, GOLD
from poses import point, fast, ik, limb
from actor import UPPER, FORE, CORE
from performance import sample
import rigs
from rigs import Walk, knit_cap
from typography import draw_titles as _draw_titles
from stage import bump, keyed, K, finish_state, draw_actor, draw_sky, clamp_camera


FPS, DURATION = 60, 36.0
GROUND_Y = 816
F = -1  # the hero faces left (towards the tree) all episode

# ================================================================ tree and bulbs

TREE_X = 170
TIERS = [(318, 470, 52), (400, 580, 78), (500, 690, 100), (600, 792, 122)]
TOP_BULB = (163, 362)
PERCH = (186, 377)
BULB_COLORS = ['#ff4b4b', '#ffd23f', '#4bd06b', '#4aa8ff', '#ff8a3d', '#e46bff']


def tier_half(y, tier):
    top, bottom, hw = tier
    return hw*clamp((y-top)/(bottom-top))


def make_garlands():
    garlands = []
    specs = [(1, .55, .92, 5), (2, .52, .90, 7), (3, .45, .86, 8), (3, .75, .97, 9)]
    specs = [(0, .62, .95, 3)]+specs
    for ti, a, b, n in specs:
        top, bottom, hw = TIERS[ti]
        pts = []
        for i in range(n):
            u = -.9+1.8*i/(n-1)
            y = top+(bottom-top)*mix(a, b, (u+.9)/1.8)+7*math.sin(math.pi*(u+.9)/1.8)
            x = TREE_X+u*tier_half(y, TIERS[ti])*.94
            pts.append((round(x, 1), round(y, 1)))
        garlands.append(pts)
    return garlands


GARLANDS = make_garlands()
BULBS = [pt for g in GARLANDS for pt in g]


def pick_taps():
    """Six bulbs he can touch: three low ones (crouching), three at chest height."""
    want = [(246, 671), (218, 662), (193, 653), (231, 566), (198, 554), (170, 539)]
    return [min(BULBS, key=lambda b: math.dist(b, w)) for w in want]


TAPS = pick_taps()
TAP_TIMES = [4.75, 5.95, 6.95, 7.70, 8.25, 8.70]
LIGHT_ON = 25.62


def bulb_on(t, b):
    if t < .16:
        return 0.
    if t < .95:
        if t > .70:
            return 1. if math.sin(t*95) > -.2 else .25
        return 1.
    if t < LIGHT_ON:
        return 0.
    y = b[1]
    at = LIGHT_ON+.08+1.0*(y-TOP_BULB[1])/(792-TOP_BULB[1])
    return clamp((t-at)/.08)


def top_on(t):
    if t < LIGHT_ON:
        return 0.
    return clamp((t-LIGHT_ON)/.06)


def bulb_wiggle(t, b):
    for ta, tb in zip(TAP_TIMES, TAPS):
        if tb == b and ta <= t < ta+.6:
            return 3.2*math.sin((t-ta)*30)*math.exp(-(t-ta)*6)
    return 0.


def draw_bulb(p, x, y, c, on, s=1., ang=0.):
    a = math.radians(ang)
    def tr(dx, dy):
        return x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a)
    if on > 0:
        p.glow(x, y+4*s, 17*s, c, .55*on)
    body = color(color(c, '#1a1e2c', .62), c, on)
    p.rect((x-2.4*s, y-3.2*s, x+2.4*s, y+.4*s), '#5c6470')
    pts = [tr(4.2*s*math.cos(k/12*2*math.pi), 5.6*s+6*s*math.sin(k/12*2*math.pi)) for k in range(12)]
    pts = [(px, py-1.2*s) for px, py in pts]
    p.poly(pts, body)
    if on > .5:
        p.ellipse((x-1.3*s, y+2.4*s, x+1.1*s, y+5*s), '#ffffff', a=.8*on)
    else:
        p.ellipse((x-1.6*s, y+1.6*s, x, y+3.6*s), '#ffffff', a=.25)


def tree_static(p):
    p.rect((TREE_X-11, 780, TREE_X+11, 818), '#4b3324')
    for i, (top, bottom, hw) in enumerate(TIERS):
        p.poly([(TREE_X, top), (TREE_X+hw, bottom), (TREE_X-hw, bottom)], '#1d4a37')
        p.poly([(TREE_X, top), (TREE_X+hw, bottom), (TREE_X+hw*.15, bottom)], '#25583f')
        # snow along the lower edge of each tier
        n = 7+i*2
        for k in range(n):
            x = TREE_X-hw+2*hw*(k+.5)/n
            p.ellipse((x-hw/n-2, bottom-6, x+hw/n+2, bottom+4), '#e9f0f8')
        p.poly([(TREE_X, top-2), (TREE_X+hw*.22, top+(bottom-top)*.2), (TREE_X-hw*.25, top+(bottom-top)*.18)], '#e9f0f8')
    # wires
    for g in GARLANDS:
        p.line(g, '#0f2219', 1.1)


def tree_dynamic(p, t):
    for i, b in enumerate(BULBS):
        on = bulb_on(t, b)
        w = bulb_wiggle(t, b)
        draw_bulb(p, b[0]+w, b[1], BULB_COLORS[i % 6], on, 1., w*6)
    on = top_on(t)
    wob = 0.
    for at in (24.62, 25.02, 25.42):
        if at <= t < at+.5:
            wob = 7*math.sin((t-at)*28)*math.exp(-(t-at)*7)
    if 25.42 <= t < LIGHT_ON:
        wob += 40*ease((t-25.42)/.2)
    p.line([(TREE_X, 330), TOP_BULB], '#0f2219', 1.1)
    if 9.9 <= t < 11.4:
        # the culprit: a pulsing ring and a wisp of smoke
        q = ((t-9.9)*1.6) % 1
        r = 12+16*q
        cx, cy = TOP_BULB[0], TOP_BULB[1]+4
        ring = [(cx+r*math.cos(k*math.pi/16), cy+r*math.sin(k*math.pi/16)) for k in range(33)]
        p.line(ring, GOLD, 3.2, (1-q))
        for k in range(3):
            ph = ((t-9.9)*.8+k/3) % 1
            x = TOP_BULB[0]+6*math.sin(ph*7+k)
            y = TOP_BULB[1]-4-30*ph
            p.ellipse((x-3-3*ph, y-3-3*ph, x+3+3*ph, y+3+3*ph), '#9aa3b5', a=.5*(1-ph))
    if on > 0:
        p.glow(TOP_BULB[0], TOP_BULB[1]+6, 46, '#ffd86a', .7*on)
    draw_bulb(p, TOP_BULB[0], TOP_BULB[1], '#ffd34d', on, 2.0, wob)
    if on > 0 and t < LIGHT_ON+1.2:
        # a star-shaped flash when it catches
        q = (t-LIGHT_ON)/1.2
        r = 10+40*q
        x, y = TOP_BULB[0], TOP_BULB[1]+6
        for k in range(8):
            a = k*math.pi/4+.3
            p.line([(x+math.cos(a)*r*.4, y+math.sin(a)*r*.4), (x+math.cos(a)*r, y+math.sin(a)*r)],
                   '#fff4c0', 2.2, (1-q)*.9)


# ================================================================ set

STARS = [(((i*97) % 540), ((i*61) % 430)+10, .6+.8*((i*37) % 10)/10) for i in range(46)]
HOUSES = [(-10, 120, 548, '#1b2240'), (118, 250, 520, '#202948'), (262, 372, 556, '#1b2240'),
          (390, 470, 530, '#212a4a')]
WINDOWS = [(20, 590), (70, 590), (150, 580), (205, 580), (290, 600), (338, 600), (412, 585)]


def backdrop(p):
    draw_sky(p, '#091029', '#2a3866', 0, 700)
    for x, y, s in STARS:
        p.ellipse((x-s, y-s, x+s, y+s), '#e8ecff', a=.75)
    p.glow(470, 262, 80, '#cfd8ff', .35)
    p.ellipse((448, 240, 492, 284), '#f2efdc')
    for x, y, r in ((462, 256, 4.5), (478, 272, 3.5), (470, 270, 2.2)):
        p.ellipse((x-r, y-r, x+r, y+r), '#d9d5bf')
    # back row of houses
    for x0, x1, top, c in HOUSES:
        mid = (x0+x1)/2
        p.rect((x0, top+40, x1, 760), c)
        p.poly([(x0-8, top+42), (mid, top), (x1+8, top+42)], '#151b33')
        p.poly([(x0-8, top+42), (mid, top), (mid+10, top+6), (x0+6, top+42)], '#dde6f3')
        p.poly([(mid, top), (x1+8, top+42), (x1-4, top+42), (mid-2, top+8)], '#c9d5e8')
    for x, y in WINDOWS:
        p.rect((x-13, y-15, x+13, y+15), '#2b3356')
        p.line([(x, y-15), (x, y+15)], '#151b33', 1.5)
    # snowy back yards
    p.rect((-20, 690, 560, 760), '#b9c6dc')
    # fence
    p.rect((-20, 714, 560, 722), '#5a4738')
    p.rect((-20, 752, 560, 760), '#5a4738')
    for x in range(-10, 560, 26):
        p.poly([(x, 776), (x, 700), (x+8, 692), (x+16, 700), (x+16, 776)], '#6e5644')
        p.ellipse((x-1, 688, x+17, 700), '#e6eef8')
    # front yard snow
    p.rect((-20, 772, 560, 980), '#d9e3f0')
    for i in range(18):
        y = 790+i*11
        p.rect((-20, y, 560, y+12), color('#d9e3f0', '#aebfd8', i/17))
    for x, w in ((40, 70), (330, 90), (470, 60)):
        p.ellipse((x-w, 808, x+w, 830), '#eaf1f9', a=.7)
    # porch on the right: wall, window with warm light, outlet
    p.rect((474, 440, 560, 818), '#4a3a44')
    for y in range(452, 818, 18):
        p.line([(474, y), (560, y)], '#3c2f38', 1.2)
    p.rect((490, 500, 548, 600), '#ffcf86', stroke='#2c2229', width=4)
    p.glow(518, 550, 70, '#ffbf6a', .45)
    p.line([(519, 500), (519, 600)], '#2c2229', 3)
    p.line([(490, 550), (548, 550)], '#2c2229', 3)
    p.rect((482, 430, 560, 444), '#e6eef8')
    p.rect((470, 800, 560, 822), '#3a2d34')
    p.rect((486, 746, 498, 764), '#d8d2c4', stroke='#7d7468', width=1)
    tree_static(p)


def windows_dynamic(p, t):
    for k, (x, y) in enumerate(WINDOWS):
        q = clamp((t-(27.55+.16*k))/.12)
        if q > 0:
            p.rect((x-13, y-15, x+13, y+15), '#ffcf7a', a=q)
            p.glow(x, y, 34, '#ffbe62', .45*q)
            p.line([(x, y-15), (x, y+15)], '#3a2a20', 1.5)
    # roof edge lights on every neighbour's house
    for hi, (x0, x1, top, c) in enumerate(HOUSES):
        mid = (x0+x1)/2
        for k in range(9):
            q = k/8
            x = mix(x0-4, x1+4, q)
            y = top+42-abs(x-mid)/(mid-x0+8)*0+3+3*math.sin(q*math.pi*4)
            on = clamp((t-(27.3+.22*hi+.03*k))/.06)
            if on > 0:
                c2 = BULB_COLORS[(k+hi) % 6]
                p.glow(x, y, 11, c2, .5*on)
                p.ellipse((x-2.3, y-2.3, x+2.3, y+2.3), c2, a=on)


def snowfall(p, t):
    for i in range(64):
        x0 = (i*83.7) % 560
        sp = 22+(i*13) % 25
        y = (i*151.3+t*sp) % 1000-30
        x = x0+9*math.sin(t*.9+i)
        r = 1.2+(i % 4)*.45
        p.ellipse((x-r, y-r, x+r, y+r), '#ffffff', a=.75)


# ================================================================ cords and plug

PLUG_DROP = (404, 806)
OUTLET = (492, 755)


def cords(p, t, s):
    if t < 1.72:
        a, b = s['hand'], s['farhand']
    else:
        q = ease((t-1.72)/.22)
        a = point(s['hand'], (PLUG_DROP[0]-5, PLUG_DROP[1]), q) if t < 1.94 else (PLUG_DROP[0]-5, PLUG_DROP[1])
        b = point(s['farhand'], (PLUG_DROP[0]+5, PLUG_DROP[1]), q) if t < 1.94 else (PLUG_DROP[0]+5, PLUG_DROP[1])
    # tree side
    p.path([('M', TREE_X+10, 806), ('Q', 300, 818, 360, 810), ('Q', a[0]-8, 812, a[0], a[1]+4)], stroke='#163024', width=2.2)
    # house side
    p.path([('M', OUTLET[0], OUTLET[1]+6), ('Q', 470, 815, 440, 812), ('Q', b[0]+8, 812, b[0], b[1]+4)], stroke='#2d2d35', width=2.2)
    p.rect((OUTLET[0]-3, OUTLET[1]-2, OUTLET[0]+3, OUTLET[1]+8), '#2d2d35')
    p.rect((a[0]-5, a[1]-3, a[0]+2, a[1]+6), '#1f3a2b')
    p.rect((b[0]-2, b[1]-4, b[0]+6, b[1]+7), '#e4e0d8', stroke='#55505a', width=.8)
    if .14 <= t < .45:
        q = (t-.14)/.31
        x, y = point(a, b, .5)
        for k in range(6):
            ang = k*math.pi/3+.5
            p.line([(x+math.cos(ang)*4, y+math.sin(ang)*4), (x+math.cos(ang)*(6+16*q), y+math.sin(ang)*(6+16*q))],
                   '#fff2a8', 1.6, 1-q)


# ================================================================ hero

def rest_hands(hip):
    return (hip[0]-20, hip[1]-10), (hip[0]+14, hip[1]-7)


FA = ((410, 816), (430, 816))
WALK1 = Walk(2.55, 420, 300, steps=3, step_time=.45, facing=F)
_END = WALK1.state(WALK1.end_time)
FB = (_END['foot'], _END['farfoot'])
RN, RF = _END['hand'], _END['farhand']


def _within(origin, target, lo=10., hi=UPPER+FORE-1.):
    d = math.dist(origin, target)
    if d > hi:
        return point(origin, target, hi/d)
    if d < lo:
        return target
    return target


def KF(hip, torso, hand, far, feet=None, head=0):
    """Authored key; hand targets just out of reach are pulled in along the arm line."""
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)
    return K(hip, torso, _within(sh, hand), _within(fs, far), feet or FB, head, F)


KEYS_A = [
    (0.00, K((420, 672), -94, (366, 618), (398, 610), FA, -4, F)),
    (0.15, K((420, 671), -96, (380, 612), (386, 612), FA, -6, F)),
    (0.30, K((420, 672), -95, (380, 613), (386, 613), FA, -2, F)),
    (0.55, K((420, 670), -92, (380, 610), (386, 610), FA, 8, F)),
    (0.92, K((420, 670), -92, (380, 610), (386, 610), FA, 8, F)),
    (1.05, K((421, 676), -97, (384, 620), (390, 620), FA, -6, F)),
    (1.45, K((422, 680), -84, (390, 660), (396, 662), FA, -18, F)),
    (1.72, K((422, 680), -84, (392, 664), (398, 666), FA, -18, F)),
    (2.05, K((420, 674), -88, rest_hands((420, 674))[0], rest_hands((420, 674))[1], FA, -8, F)),
    (2.55, dict(hip=(420, 673), torso=-90, arms=rigs.rest_arms(F), feet=FA, head=0)),
]


def tap_keys():
    keys = [(WALK1.end_time, KF((300, 673), -90, RN, RF, FB, 0))]
    hip = (300, 672)
    for i, (ta, b) in enumerate(zip(TAP_TIMES, TAPS)):
        tgt = (b[0]+4, b[1]-1)
        low = b[1] > 600
        hip = (300, 700) if low else (300, 672)
        torso = -125 if low else -100
        head = -8 if low else 0
        lead = .34 if i < 3 else .22
        keys.append((ta-lead, KF(hip, torso, (tgt[0]+10, tgt[1]-6), RF, FB, head)))
        keys.append((ta, KF(hip, torso, tgt, RF, FB, head)))
        keys.append((ta+.14, KF(hip, torso, (tgt[0]+2, tgt[1]), RF, FB, head+(5 if i % 2 else -5))))
        if i < 3:
            keys.append((ta+.55, KF(hip, torso+2, (tgt[0]+12, tgt[1]+4), RF, FB, head)))
    hip = (300, 672)
    keys += [
        (9.15, KF(hip, -92, (276, 640), RF, FB, 0)),
        (9.45, KF((300, 673), -88, RN, RF, FB, 16)),
        (11.30, KF((300, 673), -88, RN, RF, FB, 18)),
        # reach up with both hands: far too short
        (11.70, KF((300, 671), -94, (282, 456), (300, 460), FB, 14)),
        (11.95, KF((299, 670), -95, (280, 455), (298, 458), FB, 16)),
        (12.20, KF((301, 671), -93, (284, 457), (302, 461), FB, 12)),
        (12.45, KF((299, 670), -95, (280, 455), (298, 458), FB, 16)),
        (12.75, KF((300, 674), -90, (282, 520), (304, 522), FB, 10)),
        # crouch, jump, land
        (13.05, KF((304, 705), -104, (330, 650), (325, 655), FB, 6)),
        (13.30, KF((300, 620), -92, (288, 400), (300, 404), ((294, 760), (310, 764)), 14)),
        (13.48, KF((300, 592), -92, (290, 374), (302, 378), ((296, 728), (310, 732)), 16)),
        (13.70, KF((300, 640), -92, (290, 420), (302, 424), ((294, 782), (308, 786)), 10)),
        (13.86, KF((302, 704), -100, (268, 640), (300, 650), FB, -6)),
        (14.15, KF((300, 674), -90, RN, RF, FB, 4)),
        (14.35, KF((300, 674), -90, RN, RF, FB, 4)),
        # snowball: squat, scoop, pack, wind up, throw
        (14.75, KF((300, 742), -150, (232, 798), (242, 800), FB, -8)),
        (15.05, KF((300, 744), -152, (248, 794), (256, 797), FB, -8)),
        (15.40, KF((300, 694), -96, (258, 620), (266, 624), FB, -10)),
        (15.70, KF((300, 694), -96, (258, 616), (266, 628), FB, -10)),
        (15.95, KF((300, 694), -96, (258, 624), (266, 620), FB, -10)),
        (16.20, KF((300, 694), -96, (258, 616), (266, 628), FB, -10)),
        (16.45, KF((300, 694), -96, (258, 624), (266, 620), FB, -10)),
        (16.70, KF((300, 680), -92, (262, 616), (270, 620), FB, 6)),
        (17.00, KF((306, 672), -80, (390, 522), (270, 600), FB, 18)),
        (17.10, KF((306, 672), -80, (390, 522), (270, 600), FB, 18)),
        (17.25, KF((296, 672), -104, (205, 480), (330, 620), FB, 14)),
        (17.55, KF((298, 672), -92, (250, 560), (318, 640), FB, 18)),
        (18.30, KF((300, 673), -90, (268, 600), (320, 630), FB, 20)),
        # bonk
        (18.40, KF((302, 684), -84, (270, 630), (324, 650), FB, -14)),
        (18.70, KF((302, 682), -86, (276, 640), (324, 650), FB, -10)),
        (19.55, KF((302, 682), -86, (276, 640), (324, 650), FB, -10)),
        # shake the snow off
        (19.70, KF((300, 676), -82, (270, 600), (330, 600), FB, 12)),
        (19.85, KF((300, 676), -98, (270, 600), (330, 600), FB, -12)),
        (20.00, KF((300, 676), -82, (270, 600), (330, 600), FB, 12)),
        (20.15, KF((300, 676), -98, (270, 600), (330, 600), FB, -12)),
        (20.35, KF((300, 674), -90, RN, RF, FB, -4)),
        # sit down in the snow
        (20.80, KF((306, 730), -104, (270, 700), (300, 706), FB, -8)),
        (21.25, KF((312, 778), -100, (268, 744), (282, 748), ((246, 812), (258, 814)), -14)),
        (23.70, KF((312, 778), -100, (268, 744), (282, 748), ((246, 812), (258, 814)), -16)),
        (24.10, KF((312, 778), -86, (268, 744), (282, 748), ((246, 812), (258, 814)), 22)),
        (25.80, KF((312, 778), -86, (268, 744), (282, 748), ((246, 812), (258, 814)), 22)),
        (26.05, KF((314, 776), -82, (276, 730), (292, 734), ((246, 812), (258, 814)), 26)),
        # stand up and cheer
        (26.75, KF((306, 726), -100, (272, 694), (300, 700), FB, 8)),
        (27.15, KF((300, 673), -90, RN, RF, FB, 10)),
        (27.40, KF((300, 690), -92, (270, 640), (320, 640), FB, 6)),
        (27.62, KF((300, 628), -90, (270, 466), (318, 462), ((296, 768), (310, 770)), 16)),
        (27.85, KF((300, 676), -90, (262, 480), (326, 476), FB, 14)),
        (28.10, KF((300, 672), -90, (262, 486), (326, 482), FB, 12)),
        (28.60, KF((300, 672), -90, (250, 560), RF, FB, 10)),
        (29.20, KF((300, 672), -90, (244, 558), RF, FB, 6)),
        (29.60, KF((300, 674), -90, (244, 562), RF, FB, 0)),
        (36.00, KF((300, 674), -90, (244, 562), RF, FB, 0)),
    ]
    return keys


KEYS_B = tap_keys()


def hero(t):
    if t < WALK1.t0:
        return finish_state(sample(t, KEYS_A, knee_bend=-1), F)
    if t < WALK1.end_time:
        return WALK1.state(t)
    s = finish_state(sample(t, KEYS_B, knee_bend=-1), F)
    if 29.6 < t:
        b = .8*math.sin((t-29.6)*3.2)
        s['hip'] = (s['hip'][0], s['hip'][1])
        s['head'] = (s['head'][0], s['head'][1]+b)
    return s


@lru_cache(maxsize=1)
def bonk_head():
    return hero(18.36)['head']


def ball_pos(t):
    """Snowball in flight: up past the bulb, then straight back onto his own head."""
    if not 17.22 <= t < 18.38:
        return None
    p0 = hero(17.22)['hand']
    hx, hy = bonk_head()
    p2 = (hx-6, hy-36)
    p1 = (150, 120)
    q = (t-17.22)/1.16
    q = q**1.15
    u = 1-q
    return (u*u*p0[0]+2*u*q*p1[0]+q*q*p2[0], u*u*p0[1]+2*u*q*p1[1]+q*q*p2[1])


def costume(t):
    def dress(p, s):
        knit_cap(p, s, fill='#c63b3b', band='#f1e6d6')
        # scarf around the neck, tail streaming behind (to the right)
        n, sh = s['neck'], s['shoulder']
        c = point(n, sh, .55)
        p.line([(c[0]-13, c[1]-1), (c[0]+13, c[1]+1)], '#2f6fb3', 8, caps=True)
        w = math.sin(t*5.5)*4
        p.path([('M', c[0]+8, c[1]), ('Q', c[0]+22, c[1]+8+w, c[0]+30, c[1]+16-w*.5)], stroke='#2f6fb3', width=6)
        p.line([(c[0]+27, c[1]+12-w*.5), (c[0]+33, c[1]+20-w*.5)], '#f1e6d6', 3)
        if 18.36 <= t < 19.75:
            hx, hy = s['head']
            p.ellipse((hx-30, hy-46, hx+26, hy-18), '#f3f7fc')
            p.ellipse((hx-20, hy-56, hx+14, hy-30), '#f3f7fc')
            p.ellipse((hx-38, hy-32, hx-16, hy-12), '#e7eef8')
    return dress


# ================================================================ robin

def robin(p, x, y, face=1, flap=None, s=1., peck=0.):
    """(x, y) is where the feet touch; flap in [-1, 1] when flying, None when perched."""
    bx, by = x, y-9*s
    p.poly([(bx-face*9*s, by-2*s), (bx-face*21*s, by-7*s), (bx-face*19*s, by+2*s)], '#5a3f2b')
    p.ellipse((bx-11*s, by-7*s, bx+11*s, by+7*s), '#6b4e36')
    p.ellipse((bx+face*1*s-7*s, by-4*s, bx+face*1*s+8*s, by+7*s), '#e2643a')
    hx = bx+face*(9+6*peck)*s
    hy = by-8*s+7*peck*s
    p.ellipse((hx-6.5*s, hy-6.5*s, hx+6.5*s, hy+6.5*s), '#6b4e36')
    p.ellipse((hx+face*1*s-4*s, hy, hx+face*1*s+4*s, hy+6*s), '#e2643a')
    p.poly([(hx+face*5*s, hy-2*s), (hx+face*12*s, hy+(.5+2*peck)*s), (hx+face*5*s, hy+2*s)], '#f0b030')
    p.ellipse((hx+face*2*s-1.4*s, hy-3.4*s, hx+face*2*s+1.4*s, hy-.6*s), '#111111')
    if flap is None:
        p.line([(bx-2*s, by+6*s), (bx-3*s, y)], '#c9852f', 1.2)
        p.line([(bx+2*s, by+6*s), (bx+2*s, y)], '#c9852f', 1.2)
        p.path([('M', bx-face*6*s, by-4*s), ('Q', bx-face*1*s, by-8*s, bx+face*5*s, by-2*s),
                ('Q', bx, by+4*s, bx-face*6*s, by-4*s)], '#523826')
    else:
        wy = by-4*s-18*s*flap
        p.path([('M', bx-7*s, by-3*s), ('Q', bx-face*4*s, wy, bx-face*16*s, wy-3*s*flap), ('L', bx+7*s, by-3*s)], '#523826')


BIRD_PATH = [(22.55, (600, 150)), (23.10, (420, 220)), (23.55, (260, 300)), (23.90, PERCH)]
HAND_PERCH_T = (28.80, 29.55)


def bird_state(t):
    """Returns (x, y, face, flap or None, peck)."""
    if t < BIRD_PATH[0][0]:
        return None
    if t < BIRD_PATH[-1][0]:
        for (a, pa), (b, pb) in zip(BIRD_PATH, BIRD_PATH[1:]):
            if t <= b:
                q = (t-a)/(b-a)
                x, y = point(pa, pb, q)
                return x, y-10*math.sin(math.pi*q), -1, math.sin(t*36), 0.
    if t < HAND_PERCH_T[0]:
        peck = 0.
        for at in (24.55, 24.95, 25.35):
            peck = max(peck, bump(t, at, .22))
        hop = 0
        if 24.15 <= t < 24.35:
            hop = 6*math.sin(math.pi*(t-24.15)/.2)
        x = PERCH[0]+(-2 if t > 24.35 else 0)
        if t > 26.4:
            hop = 5*bump(t, 26.4, .25)+5*bump(t, 26.9, .25)
        return x, PERCH[1]-hop, -1, None, peck
    s = hero(29.6)
    hand = s['hand']
    dest = (hand[0]+2, hand[1]-5)
    if t < HAND_PERCH_T[1]:
        q = ease((t-HAND_PERCH_T[0])/(HAND_PERCH_T[1]-HAND_PERCH_T[0]))
        x, y = point(PERCH, dest, q)
        return x, y-60*math.sin(math.pi*q), 1, math.sin(t*34), 0.
    sh = hero(t)['hand']
    hop = 4*bump(t, 31.2, .25)+4*bump(t, 31.5, .25)+3*bump(t, 34.0, .22)
    face = 1 if t < 32.6 else -1
    return sh[0]+2, sh[1]-5-hop, face, None, .4*bump(t, 33.2, .3)


# ================================================================ camera and frame

def camera(t):
    if t < 2.5:
        return 1.32+.06*ease(t/2.5), (mix(330, 320, ease(t/2.5)), 610)
    if t < 9.4:
        q = ease((t-2.5)/1.6)
        z = mix(1.38, 1.46, q)+.06*ease((t-6)/3)
        return z, (mix(320, 248, q), mix(610, 612, q))
    if t < 11.4:
        q = ease((t-9.55)/.9)
        return mix(1.52, 2.15, q), (mix(248, 160, q), mix(612, 410, q))
    if t < 23.6:
        q = ease((t-11.4)/.55)
        return mix(2.15, 1.24, q), (mix(160, 244, q), mix(410, 566, q))
    if t < 25.9:
        q = ease((t-23.75)/.9)
        return mix(1.24, 1.95, q), (mix(244, 170, q), mix(566, 470, q))
    if t < 28.6:
        q = ease((t-25.95)/1.1)
        return mix(1.95, 1.1, q), (mix(170, 262, q), mix(470, 560, q))
    if t < 31.6:
        q = ease((t-28.6)/1.0)
        return mix(1.1, 1.42, q), (mix(262, 262, q), mix(560, 590, q))
    q = ease((t-31.6)/1.6)
    return mix(1.42, 1.0, q), (270, mix(590, 480, q))


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    backdrop(Painter(im, z, off))
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1215).normal(0, 1.1, (h, width, 1))
    yy = np.linspace(0, 1, h)[:, None, None]
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.07*np.abs(xx)**2-.05*np.maximum(0, yy-.7)/.3
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


def tree_glow_amount(t):
    lit = sum(bulb_on(t, b) for b in BULBS)/len(BULBS)
    return max(lit, top_on(t)*.3)


def state(t):
    s = hero(t)
    bird_state(t)
    ball_pos(t)
    return s


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    zr = round(z, 3); cr = (round(c[0], 2), round(c[1], 2))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    im = static_layer(width, zr, *cr).copy()
    p = Painter(im, zr, off)
    windows_dynamic(p, t)
    g = tree_glow_amount(t)
    if g > 0:
        p.glow(TREE_X, 600, 260, '#ffcf80', .28*g)
        p.poly([(TREE_X-150, 818), (TREE_X+200, 818), (TREE_X+260, 900), (TREE_X-200, 900)], '#ffd9a0', a=.10*g)
    tree_dynamic(p, t)
    s = hero(t)
    cords(p, t, s)
    p.ellipse((s['hip'][0]-42, 810, s['hip'][0]+40, 824), '#5a6b88', a=.25)
    draw_actor(im, s, zr, off, halo=(220, 232, 255), strength=.75, costume=costume(t))
    if t < 1.72:
        for h in (s['hand'], s['farhand']):
            p.ellipse((h[0]-5, h[1]-5, h[0]+5, h[1]+5), CORE)
    # snowball in hand / flying / splat
    if 15.05 <= t < 17.22:
        a, b = s['hand'], s['farhand']
        if t < 15.4:
            x, y = a[0]+2, a[1]+2
        elif t < 17.0:
            x, y = point(a, b, .5)
            y += 4
        else:
            x, y = a
        r = 4+3*ease((t-15.05)/1.2)
        p.ellipse((x-r, y-r, x+r, y+r), '#f6f9fd', stroke='#c2cfe2', width=.8)
        p.ellipse((a[0]-5, a[1]-5, a[0]+5, a[1]+5), CORE)
    bp_ = ball_pos(t)
    if bp_:
        p.ellipse((bp_[0]-7, bp_[1]-7, bp_[0]+7, bp_[1]+7), '#f6f9fd', stroke='#c2cfe2', width=.8)
    if 18.36 <= t < 18.95:
        q = (t-18.36)/.59
        hx, hy = bonk_head()
        for k in range(9):
            ang = -math.pi*(.1+.8*k/8)
            r = 10+40*q
            x = hx+math.cos(ang)*r
            y = hy-30+math.sin(ang)*r+60*q*q
            p.ellipse((x-3, y-3, x+3, y+3), '#f6f9fd', a=1-q)
    if 19.7 <= t < 20.4:
        q = (t-19.7)/.7
        hx, hy = s['head']
        for k in range(10):
            ang = (k/10)*2*math.pi
            x = hx+math.cos(ang)*(20+50*q)
            y = hy-20+math.sin(ang)*(20+30*q)+80*q*q
            p.ellipse((x-2.6, y-2.6, x+2.6, y+2.6), '#f6f9fd', a=1-q)
    b = bird_state(t)
    if b:
        x, y, face, flp, peck = b
        robin(p, x, y, face, flp, 1.25, peck)
    snowfall(p, t)
    im = im if im.mode == 'RGB' else im.convert('RGB')
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=.10, end=.95, hit=.18, lines=[(150, 70, [('Perfect.', GOLD)], 0)]),
    dict(start=1.02, end=2.45, hit=1.1, lines=[(150, 58, [('...or ', WHITE), ('not.', GOLD)], 0)]),
    dict(start=2.70, end=4.45, hit=3.3, lines=[(118, 40, [('One dead bulb', WHITE)], 0), (176, 54, [('somewhere.', GOLD)], .35)]),
    dict(start=4.70, end=6.55, hit=5.95, lines=[(150, 52, [('Not this one.', WHITE)], 0)]),
    dict(start=6.85, end=9.20, hit=8.25, lines=[(118, 48, [('Nope.', WHITE)], 0), (186, 48, [('Nope. ', WHITE), ('Nope.', GOLD)], .8)]),
    dict(start=10.15, end=11.35, hit=10.5, lines=[(150, 66, [('Found it.', GOLD)], 0)]),
    dict(start=11.70, end=13.0, hit=12.2, lines=[(150, 62, [('Too high.', WHITE)], 0)]),
    dict(start=14.75, end=16.60, hit=15.4, lines=[(150, 62, [('Plan ', WHITE), ('B.', GOLD)], 0)]),
    dict(start=18.40, end=19.90, hit=18.5, lines=[(150, 66, [('...ow.', WHITE)], 0)]),
    dict(start=21.30, end=23.30, hit=22.0, lines=[(150, 58, [('I give up.', WHITE)], 0)]),
    dict(start=24.20, end=25.55, hit=24.6, lines=[(150, 52, [('Little ', WHITE), ('helper?', GOLD)], 0)]),
    dict(start=26.20, end=28.50, hit=27.0, lines=[(150, 68, [('IT WORKS!', GOLD)], 0)]),
    dict(start=31.00, end=36.20, hit=32.0, lines=[(108, 44, [('Best decoration', WHITE)], 0), (166, 56, [('of the year.', GOLD)], .6)]),
]


# ================================================================ sound

import sound as S  # noqa: E402
from sound import (tt, bp, lp, hp, add, clampf, pan_of, fade, click_metal, thump, whoosh, flap,  # noqa: E402
                   ceramic, pat, pluck, pad, midi, noise)


def snow_step(variant=0):
    d = .2
    t = tt(d)
    crunch = np.zeros_like(t)
    for k in range(14):
        at = S.RNG.uniform(0, .09)
        s = int(at*S.SR); e = min(len(t), s+int(.01*S.SR))
        crunch[s:e] += S.RNG.uniform(.3, 1)*np.exp(-np.arange(e-s)/S.SR*500)
    crunch = bp(crunch*S.RNG.normal(size=len(t)), 1200+variant*150, 7000)
    body = lp(noise(d), 500)*np.exp(-30*t)*.4
    return fade(crunch*1.2+body, .001, .04)


def chirp(n=3, f0=3200):
    out = []
    for k in range(n):
        d = .07+.02*(k % 2)
        t = tt(d)
        f = f0+1400*t/d+300*k
        ph = 2*np.pi*np.cumsum(f)/S.SR
        out.append(np.sin(ph)*np.sin(np.pi*t/d)**1.5)
        out.append(np.zeros(int(.045*S.SR)))
    return fade(np.concatenate(out)*.5, .001, .01)


def power_down(d=.6):
    t = tt(d)
    f = 520*np.exp(-3.2*t)+60
    ph = 2*np.pi*np.cumsum(f)/S.SR
    return fade((np.sin(ph)+.3*np.sign(np.sin(ph)))*np.exp(-2.5*t)*.5, .002, .1)


def pop(d=.18):
    t = tt(d)
    return fade(bp(noise(d), 800, 7000)*np.exp(-60*t)+np.sin(2*np.pi*180*t)*np.exp(-30*t)*.6, .0005, .03)


def hum(d):
    t = tt(d)
    return fade((np.sin(2*np.pi*120*t)+.4*np.sin(2*np.pi*240*t))*.3, .02, .05)


def sparkle(d=1.2, base=2400):
    x = np.zeros(int(d*S.SR))
    for k in range(18):
        at = S.RNG.uniform(0, d*.8)
        f = base*S.RNG.uniform(1, 2.2)
        t = tt(.25)
        tone = np.sin(2*np.pi*f*t)*np.exp(-18*t)
        s = int(at*S.SR)
        x[s:s+len(tone)] += tone[:len(x)-s]*S.RNG.uniform(.3, 1)
    return fade(x*.3, .002, .2)


def splat(d=.3):
    t = tt(d)
    return fade(lp(noise(d), 1800)*np.exp(-18*t)+np.sin(2*np.pi*90*t)*np.exp(-25*t)*.5, .001, .06)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, click_metal(.06, 2100), .15, .35, .2, 'plug snaps into the socket', 'foley')
    add(fx, sparkle(.9, 2600), .16, .35, -.3, 'tree lights burst on', 'foley')
    add(fx, hum(.8), .16, .06, -.4, 'electric hum', 'foley')
    for at in (.74, .81, .88):
        add(fx, click_metal(.03, 3000), at, .1, -.4, 'flicker', 'foley')
    add(fx, pop(), .95, .45, -.4, 'bulb pops, string goes dark', 'foley')
    add(fx, power_down(), .96, .22, -.4, 'power-down whine', 'foley')
    add(fx, thump(.2, 120, .6), 1.92, .25, .3, 'plugs dropped in the snow', 'foley')
    for k, (at, x) in enumerate(WALK1.contacts):
        add(fx, snow_step(k % 3), at, .32, pan_of(x), 'step in snow', 'foley')
    for i, ta in enumerate(TAP_TIMES):
        add(fx, ceramic(.14, 3300+120*i), ta, .2, -.2, 'tap on a bulb', 'foley')
        add(fx, pluck(midi(60+i), .3, .2), ta+.05, .12, -.2, 'dud', 'foley')
    add(fx, whoosh(.5, 400, 3000), 9.6, .2, -.3, 'look up', 'foley')
    add(fx, ceramic(.6, 1800), 10.2, .14, -.3, 'found it', 'foley')
    add(fx, whoosh(.3, 300, 2500), 13.2, .3, .05, 'jump', 'foley')
    add(fx, snow_step(1), 13.86, .45, .05, 'land in the snow', 'foley')
    add(fx, thump(.25, 90, .4), 13.86, .3, .05, 'landing thump', 'foley')
    add(fx, snow_step(2), 14.8, .3, -.05, 'scoop snow', 'foley')
    add(fx, snow_step(0), 15.05, .3, -.05, 'scoop snow', 'foley')
    for at in (15.70, 15.95, 16.20, 16.45):
        add(fx, pat(.09), at, .35, -.05, 'packing the snowball', 'foley')
    add(fx, whoosh(.35, 300, 3500), 17.12, .4, -.1, 'throw', 'foley')
    t = tt(1.0)
    up = np.sin(2*np.pi*np.cumsum(900+700*np.sin(np.pi*t))/S.SR)*np.sin(np.pi*t)*.2
    add(fx, up, 17.3, .15, -.2, 'slide-whistle arc', 'foley')
    add(fx, splat(), 18.36, .6, .05, 'snowball lands on his head', 'foley')
    for at in (19.7, 19.85, 20.0, 20.15):
        add(fx, flap(.15), at, .18, .05, 'shake off the snow', 'foley')
    add(fx, snow_step(1), 21.2, .38, .05, 'sits in the snow', 'foley')
    add(fx, thump(.3, 80, .3), 21.2, .25, .05, 'sits (thump)', 'foley')
    tf = 22.6
    while tf < 23.9:
        b = bird_state(tf)
        if b:
            add(fx, flap(.12), tf, .08, pan_of(b[0]))
        tf += .14
    S.CUES.append(dict(time=22.6, duration=1.3, name='robin wing flaps', layer='foley'))
    add(fx, chirp(3, 3300), 23.95, .25, -.4, 'robin chirps', 'foley')
    for at in (24.62, 25.02, 25.42):
        add(fx, click_metal(.04, 4200), at, .3, -.4, 'peck on glass', 'foley')
    add(fx, click_metal(.06, 2600), LIGHT_ON-.02, .3, -.4, 'bulb twists into place', 'foley')
    add(fx, sparkle(1.6, 2200), LIGHT_ON, .45, -.3, 'lights cascade on', 'foley')
    add(fx, hum(1.4), LIGHT_ON, .05, -.4, 'hum', 'foley')
    add(fx, sparkle(1.6, 1800), 27.3, .3, .2, 'street lights up', 'foley')
    add(fx, snow_step(2), 27.85, .3, .05, 'happy hop', 'foley')
    add(fx, chirp(2, 3600), 26.5, .22, -.4, 'robin chirps', 'foley')
    add(fx, chirp(4, 3000), 29.6, .22, -.1, 'robin on his hand', 'foley')
    add(fx, chirp(3, 3500), 31.2, .18, -.1, 'robin chirps', 'foley')
    add(fx, chirp(2, 3300), 34.0, .16, -.1, 'robin chirps', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    t = np.arange(S.N)/S.SR
    wind = bp(S.RNG.normal(size=S.N), 250, 1200)*(.5+.5*np.sin(2*np.pi*.08*t+1))**2
    hush = lp(S.RNG.normal(size=S.N), 400)
    for ch in (0, 1):
        amb[:, ch] += wind*.05+hush*.03
    S.CUES.append(dict(time=0, duration=S.DUR, name='quiet winter night: soft wind and hush', layer='ambience'))
    return amb


def bells(d):
    """Sleigh-bell shaker: bright noise bursts."""
    t = tt(d)
    return fade(hp(noise(d), 6000)*np.exp(-35*t), .001, .02)


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/100
    minor = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]
    major = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]
    def section(t0, t1, chords, bass, dens, gain, sleigh=False):
        bar = beat*4
        nb = int(math.ceil((t1-t0)/bar))
        for b in range(nb):
            c = chords[b % 4]
            bt = t0+b*bar
            if bt >= t1:
                break
            add(mus, pad([midi(n) for n in c], min(bar, t1-bt)+.3), bt, .8*gain, 0)
            if bass:
                add(mus, pluck(midi(c[0]-12), 1.5, .4), bt, .5*gain, -.1)
            pat_ = [0, 1, 2, 1, 2, 1, 0, 2] if dens > 1 else [0, None, 2, None, 1, None, 2, None]
            for i, idx in enumerate(pat_):
                at = bt+i*beat/2
                if idx is None or at >= t1:
                    continue
                add(mus, pluck(midi(c[idx]+12), 1.0, 1.), at, (.22 if i % 2 == 0 else .15)*gain, .3*(1 if i % 2 else -1))
                if sleigh:
                    add(mus, bells(.08), at, .05*gain, .4)
    section(0.0, .95, major, False, 2, .9)
    section(2.4, 9.4, minor, False, 1, .8)
    section(9.4, 21.2, minor, True, 2, .85)
    # sitting in the snow: one sad held chord
    add(mus, pad([midi(n) for n in (45, 52, 57, 60)], 3.0), 21.2, 1.0, 0)
    for i, n in enumerate((76, 72, 69)):
        add(mus, pluck(midi(n), 1.4, .6), 21.4+i*.5, .14, 0)
    # robin: tiny hopeful motif
    for i, n in enumerate((79, 81, 84)):
        add(mus, pluck(midi(n), .8, 1.), 24.6+i*.4, .12, -.3)
    # lights: rising glissando and the bright section with sleigh bells
    for i, n in enumerate((72, 76, 79, 84, 88, 91)):
        add(mus, pluck(midi(n), 1.3, 1.), LIGHT_ON+i*.1, .18, -.4+.15*i)
    section(26.1, 34.4, major, True, 2, 1.0, sleigh=True)
    add(mus, pad([midi(n) for n in (48, 55, 60, 64, 67)], 3.0), 33.0, 1.3, 0)
    for n in (60, 64, 67, 72, 76):
        add(mus, pluck(midi(n), 2.6, .7), 33.0, .18, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: blink in major, minor plucks for the search, sad chord in the snow, major with sleigh bells when the lights come on', layer='music'))
    k = int(1.4*S.SR)
    mus[-k:] *= np.linspace(1, 0, k)[:, None]
    return mus


def build_audio(out_dir):
    """Render the episode soundtrack into out_dir; returns (mix path, lufs, true peak)."""
    S.reset(DURATION, 20261215)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    return S.master(fx, amb, mus, out_dir)
