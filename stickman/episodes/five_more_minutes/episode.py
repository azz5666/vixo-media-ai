"""Эпизод «Five More Minutes» (Ещё пять минут): зимнее утро, будильник и бесшовная петля.

Hook: an alarm clock is already ringing and a hand shoots out of the blanket to slap it.
Snooze, snooze again (blanket over the head), the clock hops off the shelf onto his chest.
FINE — he gets up, stretches ("Big day!"), opens the curtains, opens the window: blizzard.
Back to bed, clock back on the shelf: "Tomorrow." The clock spins straight to 6:00 and rings —
the last frame is the first frame, so the video loops forever.
Hidden detail: the little seashell on the shelf next to the clock.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import Painter, color, clamp, ease, mix, WHITE, GOLD
from poses import point
from actor import UPPER, FORE, CORE
from performance import sample
from rigs import knit_cap
from typography import draw_titles as _draw_titles
from stage import bump, K, finish_state, draw_actor, clamp_camera


FPS, DURATION = 60, 24.0
F = 1  # the hero faces right (towards the window) all episode

# ================================================================ room geometry

SHELF = (70, 178, 668)          # x0, x1, top y of the wall shelf above the pillow
CLOCK_HOME = (118, 652)          # clock centre when it stands on the shelf
WIN = (440, 530, 440, 622)       # window opening x0, x1, y0, y1
BED = (62, 422, 752)             # bed x0, x1, mattress top
SHELL = (158, 664)

# ================================================================ hero keys

LIE_HIP = (265, 730)
LIE_FEET = ((408, 731), (406, 733.5))
SIT_HIP = (380, 742)
SIT_FEET = ((428, 816), (412, 816))
STAND_HIP = (420, 672)
STAND_FEET = ((430, 816), (410, 816))
REST = ((225, 722), (235, 726))


def _within(origin, target, hi=UPPER+FORE-1.):
    d = math.dist(origin, target)
    if d > hi:
        return point(origin, target, hi/d)
    return target


def KF(hip, torso, hand, far, feet, head=0):
    """Authored key; a hand target just out of reach is pulled in along the arm line."""
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)
    return K(hip, torso, _within(sh, hand), _within(fs, far), feet, head, F)


def LIE(hand=REST[0], far=REST[1], head=8, hip=LIE_HIP):
    return KF(hip, 180, hand, far, LIE_FEET, head)


def SIT(hand, far, torso=-88, head=0, hip=SIT_HIP):
    return KF(hip, torso, hand, far, SIT_FEET, head)


def STAND(hand, far, torso=-90, head=0, hip=STAND_HIP):
    return KF(hip, torso, hand, far, STAND_FEET, head)


SR_HANDS = ((400, 712), (392, 716))           # sitting: hands on the knees
ST_HANDS = ((402, 664), (432, 668))           # standing: hands by the hips

KEYS = [
    # 0: ringing; hand shoots out and slaps the clock
    (0.00, LIE()),
    (0.12, LIE()),
    (0.26, LIE((140, 618), REST[1], 4)),
    (0.42, LIE((118, 638), REST[1], 2)),
    (0.80, LIE((120, 640), REST[1], 4)),
    (1.40, LIE((190, 712), REST[1], 8)),
    (1.65, LIE()),
    # snuggle
    (1.95, LIE(head=14)),
    (2.25, LIE(head=4)),
    (2.55, LIE(head=10)),
    (3.30, LIE(head=10)),
    # ring two: grab the blanket edge and pull it over the head
    (3.45, LIE(head=2)),
    (3.70, LIE((172, 706), REST[1], 2)),
    (4.10, LIE((96, 700), REST[1], 0)),
    (4.30, LIE((100, 704), REST[1], 0)),
    # wriggling under the blanket
    (4.60, LIE((104, 706), REST[1], 0, (268, 730))),
    (4.85, LIE((100, 704), REST[1], 0, (262, 730))),
    (5.10, LIE((104, 706), REST[1], 0, (268, 730))),
    (5.35, LIE((100, 704), REST[1], 0, (262, 730))),
    (6.36, LIE((100, 704), REST[1], 0)),
    # the clock lands on him: bolt upright
    (6.46, KF((265, 731), -100, (310, 690), (300, 700), LIE_FEET, -6)),
    (6.62, KF((265, 733), -86, (300, 700), (292, 706), LIE_FEET, 6)),
    (6.80, KF((265, 733), -90, (300, 700), (292, 706), LIE_FEET, 0)),
    # presses the button
    (7.00, KF((265, 733), -84, (300, 716), (292, 712), LIE_FEET, 12)),
    (7.20, KF((265, 733), -86, (300, 714), (292, 712), LIE_FEET, 10)),
    (7.45, KF((265, 733), -90, (300, 700), (292, 706), LIE_FEET, 0)),
    # scoots to the edge of the bed
    (7.75, KF((320, 736), -90, (350, 712), (345, 716), ((440, 772), (430, 774)), 0)),
    (8.05, SIT(SR_HANDS[0], SR_HANDS[1])),
    (8.40, SIT((420, 700), (410, 704), -72, -6)),
    # stands up
    (8.85, STAND(ST_HANDS[0], ST_HANDS[1], -86, 0)),
    (9.15, STAND(ST_HANDS[0], ST_HANDS[1])),
    # big stretch
    (9.55, STAND((410, 460), (436, 462), -92, -12)),
    (9.90, STAND((404, 458), (440, 460), -94, -16, (420, 670.5))),
    (10.15, STAND((414, 470), (434, 472), -90, -8)),
    # fist pump: big day!
    (10.40, STAND((460, 560), (432, 668), -88, 4)),
    (10.55, STAND((452, 500), (432, 668), -92, 10)),
    (10.75, STAND((458, 520), (432, 668), -90, 6)),
    (11.10, STAND(ST_HANDS[0], ST_HANDS[1], -90, 0)),
    # curtains
    (11.40, STAND((484, 548), (476, 552), -84, 0)),
    (11.55, STAND((486, 548), (478, 552), -84, 0)),
    (11.85, STAND((524, 540), (446, 548), -88, 0)),
    (12.05, STAND((520, 560), (450, 560), -90, -4)),
    # latch, window opens
    (12.25, STAND((486, 574), (436, 664), -86, 0)),
    (12.45, STAND((490, 572), (436, 664), -84, 0)),
    # blizzard pushes him back
    (12.60, STAND((452, 548), (444, 556), -112, -14, (412, 674))),
    (12.85, STAND((446, 540), (440, 548), -108, -10, (412, 674))),
    (13.10, STAND((452, 546), (444, 552), -112, -16, (412, 674))),
    (13.35, STAND((446, 540), (440, 548), -108, -10, (412, 674))),
    (13.60, STAND((452, 546), (444, 552), -112, -16, (412, 674))),
    (13.85, STAND((446, 540), (440, 548), -108, -10, (412, 674))),
    # lunges and slams the window shut
    (14.15, STAND((500, 548), (494, 556), -76, 6, (424, 676))),
    (14.32, STAND((488, 560), (480, 566), -82, 4)),
    (14.60, STAND((470, 600), (452, 640), -90, 0)),
    # shakes the snow off
    (14.80, STAND(ST_HANDS[0], ST_HANDS[1], -84, 16)),
    (14.95, STAND(ST_HANDS[0], ST_HANDS[1], -96, -16)),
    (15.10, STAND(ST_HANDS[0], ST_HANDS[1], -84, 16)),
    (15.25, STAND(ST_HANDS[0], ST_HANDS[1], -96, -16)),
    (15.40, STAND(ST_HANDS[0], ST_HANDS[1], -90, 0)),
    # closes the curtains
    (15.65, STAND((520, 552), (452, 556), -88, 0)),
    (15.95, STAND((488, 552), (480, 556), -86, 0)),
    # flops straight back onto the bed
    (16.15, STAND(ST_HANDS[0], ST_HANDS[1], -96, 16)),
    (16.45, SIT((396, 700), (388, 704), -100, 18)),
    (16.60, SIT(SR_HANDS[0], SR_HANDS[1], -92, 8, (380, 746))),
    # grabs the clock lying on the bed
    (16.80, SIT((304, 728), SR_HANDS[1], -115, 8)),
    (17.00, SIT((300, 726), SR_HANDS[1], -112, 8)),
    (17.25, SIT((330, 640), SR_HANDS[1], -96, 4)),
    # lies down, clock held up, blanket pulled up with the other hand
    (17.60, KF((320, 736), -150, (240, 640), (300, 720), ((440, 772), (430, 774)), 0)),
    (17.95, LIE((150, 632), (235, 726), 4)),
    # puts the clock back on the shelf
    (18.25, LIE((118, 638), (235, 726), 2)),
    (18.45, LIE((122, 640), (235, 726), 4)),
    (18.85, LIE()),
    # content snuggle
    (19.25, LIE(head=14)),
    (19.60, LIE(head=4)),
    (19.95, LIE(head=10)),
    (20.50, LIE()),
    (24.00, LIE()),
]


def hero(t):
    return finish_state(sample(t, KEYS, knee_bend=-1), F)


def lying(t):
    return t < 6.40 or t >= 17.90


# ================================================================ the clock

NIGHT = (19.85, 22.50)   # the whole night whirrs past on the clock


def clock_minutes(t):
    """Minutes after midnight shown on the face (360 = 6:00)."""
    m = 360+5*ease((t-2.85)/.4)
    if t >= NIGHT[0]:
        m += (1800-365)*ease((t-NIGHT[0])/(NIGHT[1]-NIGHT[0]))
    return m


def ringing(t):
    if t < .42 or t >= 23.55:
        return 1.
    if 3.3 <= t < 7.0:
        return 1.35
    return 0.


HOPS = [(5.00, 118, 134), (5.35, 134, 150), (5.70, 150, 166)]
FALL = (6.00, 6.36)
LAP = (300, 730)
BED_SPOT = (300, 742)


def clock_state(t):
    """Returns (x, y, tilt, layer) where layer is 'back' (on the shelf) or 'front'."""
    shake = ringing(t)
    jx = 1.6*shake*math.sin(t*95) if shake else 0.
    tilt = 7*shake*math.sin(t*61) if shake else 0.
    if t < HOPS[0][0] or t >= 18.25:
        if 0.42 <= t < .62:
            # squashed by the slap
            return CLOCK_HOME[0], CLOCK_HOME[1]+3*bump(t, .42, .2), 0., 'back'
        hop = 6*abs(math.sin(t*26)) if (t < .42 or t >= 23.55) else 0.
        return CLOCK_HOME[0]+jx, CLOCK_HOME[1]-hop, tilt, 'back'
    for at, x0, x1 in HOPS:
        if at <= t < at+.35:
            q = (t-at)/.3
            return mix(x0, x1, clamp(q)), CLOCK_HOME[1]-14*math.sin(math.pi*clamp(q)), tilt, 'back'
    if t < FALL[0]:
        return 166+jx, CLOCK_HOME[1], tilt, 'back'
    if t < FALL[1]:
        q = (t-FALL[0])/(FALL[1]-FALL[0])
        x = mix(166, 212, q)
        y = CLOCK_HOME[1]-20*math.sin(math.pi*q*.6)+60*q*q
        return x, y, 200*q, 'front'
    if t < 6.46:
        return 212+jx, 696, tilt, 'front'
    if t < 6.80:
        q = (t-6.46)/.34
        x = mix(212, LAP[0], q)
        y = mix(696, LAP[1], q)-26*math.sin(math.pi*q)
        return x, y, 360*q, 'front'
    if t < 16.80:
        if t >= 7.6:
            return BED_SPOT[0], BED_SPOT[1]-12, -90., 'front'
        if t >= 7.2:
            q = ease((t-7.2)/.4)
            return mix(LAP[0], BED_SPOT[0], q), mix(LAP[1], BED_SPOT[1]-12, q), -90*q, 'front'
        return LAP[0]+jx, LAP[1], tilt, 'front'
    if t < 17.00:
        q = ease((t-16.80)/.2)
        return BED_SPOT[0], BED_SPOT[1]-12, -90*(1-q), 'front'
    h = hero(t)['hand']
    return h[0], h[1]+12, 0., 'front'


def draw_clock(p, x, y, t, tilt=0.):
    a = math.radians(tilt)

    def tr(dx, dy):
        return x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a)
    ring = ringing(t)
    # legs
    for sx in (-1, 1):
        p.line([tr(sx*8, 10), tr(sx*12, 17)], '#2a2a32', 2.6, caps=True)
    # bells with the hammer between them
    for sx in (-1, 1):
        bx, by = tr(sx*9, -15)
        p.ellipse((bx-7, by-6, bx+7, by+6), '#e9c45a', stroke='#8f6f22', width=.9)
    hx = 2.4*math.sin(t*140) if ring else 0
    p.line([tr(0, -10), tr(hx, -21)], '#2a2a32', 1.6)
    kx, ky = tr(hx, -21)
    p.ellipse((kx-2, ky-2, kx+2, ky+2), '#2a2a32')
    # body and face
    p.ellipse((x-15, y-15, x+15, y+15), '#d8443a')
    p.poly([tr(11.5*math.cos(k*math.pi/12), 11.5*math.sin(k*math.pi/12)) for k in range(24)], '#fbf3df')
    for k in range(12):
        ang = k*math.pi/6
        p.line([tr(9.5*math.sin(ang), -9.5*math.cos(ang)), tr(10.8*math.sin(ang), -10.8*math.cos(ang))], '#6b5b4a', .9)
    m = clock_minutes(t)
    ha = math.radians(m/720*360)
    ma = math.radians(m/60*360)
    p.line([tr(0, 0), tr(5.6*math.sin(ha), -5.6*math.cos(ha))], '#2a2a32', 2.0)
    p.line([tr(0, 0), tr(8.6*math.sin(ma), -8.6*math.cos(ma))], '#2a2a32', 1.3)
    p.ellipse((x-1.4, y-1.4, x+1.4, y+1.4), '#d8443a')
    if ring:
        # ring lines either side of the bells
        q = (t*6) % 1
        for sx in (-1, 1):
            for k in range(3):
                ang = math.radians(-60+k*30)*sx
                r0, r1 = 20+6*q, 27+8*q
                p.line([(x+sx*r0*math.cos(math.radians(-35+k*28)), y-14+r0*math.sin(math.radians(-35+k*28))),
                        (x+sx*r1*math.cos(math.radians(-35+k*28)), y-14+r1*math.sin(math.radians(-35+k*28)))],
                       '#ffe7a0', 2.0*ring, (1-q)*.9)


# ================================================================ room

def backdrop(p):
    # wall
    p.rect((-20, -20, 560, 816), '#1b2036')
    for i in range(14):
        y = 300+i*37
        p.rect((-20, y, 560, y+38), color('#1b2036', '#232944', i/13))
    for x in range(-10, 560, 48):
        p.line([(x, 0), (x, 816)], '#1e2440', 1.2)
    # skirting and floor
    p.rect((-20, 796, 560, 818), '#2c2a3c')
    p.rect((-20, 816, 560, 980), '#3a2e33')
    for i in range(8):
        y = 820+i*18
        p.line([(-20, y), (560, y)], '#33282d', 1.4)
    p.ellipse((150, 836, 400, 880), '#5b3f52')
    p.ellipse((166, 842, 384, 874), '#6c4a60')
    # framed picture of the sea (he dreams of summer)
    p.rect((238, 518, 338, 592), '#7a5a3a')
    p.rect((244, 524, 332, 586), '#7fc3dc')
    p.rect((244, 560, 332, 586), '#2f7fa8')
    p.ellipse((304, 532, 322, 550), '#ffd25e')
    p.poly([(264, 562), (276, 544), (286, 562)], '#f1ece0')
    # shelf, its bracket, the seashell
    x0, x1, y = SHELF
    p.rect((x0, y, x1, y+7), '#7a5a3a')
    p.poly([(x0+14, y+7), (x0+20, y+7), (x0+20, y+26)], '#5e4530')
    p.poly([(x1-20, y+7), (x1-14, y+7), (x1-20, y+26)], '#5e4530')
    sx, sy = SHELL
    p.path([('M', sx-9, sy+3), ('Q', sx-10, sy-9, sx, sy-10), ('Q', sx+10, sy-9, sx+9, sy+3), ('L', sx-9, sy+3)], '#f2c9b0')
    for k in (-5, 0, 5):
        p.line([(sx+k*.4, sy-8), (sx+k, sy+3)], '#c98f78', .9)
    p.rect((sx-4, sy+2, sx+4, sy+4), '#e2a98f')
    # window frame and sill
    wx0, wx1, wy0, wy1 = WIN
    p.rect((wx0-10, wy0-10, wx1+10, wy1+10), '#d9d3c4')
    p.rect((wx0-18, wy1+8, wx1+14, wy1+18), '#e6e0d2')
    # curtain rod
    p.rect((wx0-30, wy0-26, 560, wy0-20), '#5e4530')
    p.ellipse((wx0-36, wy0-29, wx0-24, wy0-17), '#7a5a3a')
    # bed: headboard, frame, legs, mattress, pillow
    bx0, bx1, top = BED
    p.rect((bx0-6, 640, bx0+12, 812), '#6a4a32', radius=6)
    p.rect((bx1-10, 716, bx1+6, 812), '#6a4a32', radius=5)
    p.rect((bx0, 782, bx1, 800), '#5a3e2a')
    for x in (bx0+6, bx1-12):
        p.rect((x, 800, x+10, 816), '#4a3222')
    p.rect((bx0+8, top, bx1-6, 784), '#e8e4f0', radius=6)
    p.rect((bx0+8, 770, bx1-6, 784), '#c9c3d6')
    p.rect((80, 726, 156, 758), '#f4f1f8', radius=14)
    p.rect((84, 748, 152, 758), '#d9d4e4', radius=6)


SNOW = [((i*83.7) % 140, (i*151.3) % 220, 1.2+(i % 4)*.5, 120+(i*37) % 90) for i in range(70)]


def window_dynamic(p, t, open_q, curtain_q):
    wx0, wx1, wy0, wy1 = WIN
    # outside: grey-blue storm, snow streaming sideways
    p.rect((wx0, wy0, wx1, wy1), '#8b98b4')
    p.rect((wx0, wy0+120, wx1, wy1), '#c7d1e3')
    p.ellipse((wx0+8, wy0+94, wx0+48, wy0+134), '#e9eef7')   # a buried snowman's head
    p.ellipse((wx0+22, wy0+108, wx0+26, wy0+112), '#2a2a32')
    p.ellipse((wx0+34, wy0+108, wx0+38, wy0+112), '#2a2a32')
    p.poly([(wx0+29, wy0+115), (wx0+44, wy0+118), (wx0+29, wy0+120)], '#ef8a2c')
    for x, y, r, sp in SNOW:
        xx = wx1-((x+t*sp*1.6) % 140)+20
        yy = wy0+((y+t*sp*.6) % 190)
        if wx0 < xx < wx1:
            p.ellipse((xx-r, yy-r, xx+r, yy+r), '#ffffff', a=.85)
    # the pane: two halves; the right one swings open into the room (looks narrower)
    mid = (wx0+wx1)/2
    p.rect((wx0, wy0, mid, wy1), '#bcd2ea', a=.18)
    p.line([(wx0, wy0), (wx0, wy1)], '#f2ede2', 4)
    p.line([(mid, wy0), (mid, wy1)], '#f2ede2', 4)
    w = (wx1-mid)*(1-.82*open_q)
    p.rect((wx1-w, wy0, wx1, wy1), '#bcd2ea', a=.18)
    p.line([(wx1-w, wy0+open_q*8), (wx1-w, wy1-open_q*8)], '#f2ede2', 4)
    p.line([(wx0, (wy0+wy1)/2), (mid, (wy0+wy1)/2)], '#f2ede2', 3)
    p.line([(wx1-w, (wy0+wy1)/2), (wx1, (wy0+wy1)/2)], '#f2ede2', 3)
    p.line([(wx1, wy0), (wx1, wy1)], '#f2ede2', 4)
    p.rect((mid-6, (wy0+wy1)/2+14, mid-1, (wy0+wy1)/2+26), '#b9a27a')
    # frost on the glass in the corners
    for cx, cy in ((wx0+6, wy1-6), (wx1-6, wy1-6)):
        p.ellipse((cx-16, cy-12, cx+16, cy+12), '#eef3fb', a=.5)
    # curtains: q = 0 closed, 1 fully open
    gap = mix(0, 52, curtain_q)
    left = [(wx0-30, wy0-22), (mid-gap, wy0-22), (mid-gap-4, wy1+24), (wx0-30, wy1+24)]
    right = [(mid+gap, wy0-22), (560, wy0-22), (560, wy1+24), (mid+gap+4, wy1+24)]
    for pts in (left, right):
        p.poly(pts, '#5c2f45')
    for k in range(5):
        x = mix(wx0-24, mid-gap-6, k/4)
        p.line([(x, wy0-20), (x-1, wy1+22)], '#4a2537', 2)
        x = mix(mid+gap+6, 556, k/4)
        p.line([(x, wy0-20), (x+1, wy1+22)], '#4a2537', 2)
    if curtain_q < .05:
        p.line([(mid, wy0-18), (mid, wy1+20)], '#c4d4f0', 1.5, .5)


def curtain_open(t):
    if t < 11.55 or t >= 15.95:
        return 0.
    if t < 11.85:
        return ease((t-11.55)/.3)
    if t >= 15.65:
        return 1-ease((t-15.65)/.3)
    return 1.


def window_open(t):
    if t < 12.45 or t >= 14.32:
        return 0.
    if t < 12.58:
        return ease((t-12.45)/.13)
    if t >= 14.15:
        return 1-ease((t-14.15)/.17)
    return 1.


def blanket(p, t, s):
    """Covers him in bed; a crumpled heap while he is up."""
    lie = LIE_HIP
    cover = (s['shoulder'][0]-6, LIE_FEET[0][0]+22, 708)
    over = (54, LIE_FEET[0][0]+22, 694)
    heap = (232, 424, 720)
    if t < 3.70:
        a = cover
    elif t < 4.10:
        a = tuple(mix(u, v, ease((t-3.7)/.4)) for u, v in zip(cover, over))
    elif t < 6.40:
        a = over
    elif t < 6.70:
        a = tuple(mix(u, v, ease((t-6.4)/.3)) for u, v in zip(over, heap))
    elif t < 17.45:
        a = heap
    elif t < 17.95:
        a = tuple(mix(u, v, ease((t-17.45)/.5)) for u, v in zip(heap, cover))
    else:
        a = cover
    x0, x1, top = a
    wig = 0.
    if 4.4 <= t < 6.4:
        wig = 4*math.sin(t*15)
    bottom = 772
    lump_head = top-6 if x0 < 100 else top
    pts = [('M', x0, bottom), ('Q', x0-8, (top+bottom)/2, x0+10, lump_head),
           ('Q', mix(x0, x1, .25), top-10+wig, mix(x0, x1, .45), top+4),
           ('Q', mix(x0, x1, .7), top+10-wig*.5, x1-26, top+6),
           ('Q', x1-6, top-12, x1, top+18), ('L', x1+4, bottom+10), ('L', x0, bottom+10)]
    p.path(pts, '#4f6fb4')
    # stripes
    for k in range(3):
        q = .2+.28*k
        x = mix(x0, x1, q)
        p.line([(x-4, top+12), (x+4, bottom+6)], '#43609f', 5)
    p.path([('M', x0+6, lump_head+8), ('Q', mix(x0, x1, .25), top-2+wig, mix(x0, x1, .45), top+12)],
           stroke='#6f8fd0', width=3)


# ================================================================ costume: nightcap and snow on him

def snow_amount(t):
    if t < 12.6:
        return 0.
    if t < 14.3:
        return ease((t-12.6)/1.5)
    if t < 14.8:
        return 1.
    return 1-ease((t-14.8)/.6)


def costume(t):
    def dress(p, s):
        knit_cap(p, s, fill='#3c7d6b', band='#f1e6d6')
        sn = snow_amount(t)
        if sn > 0:
            hx, hy = s['head']
            sx, sy = s['shoulder']
            k = min(1, sn*1.6)
            p.ellipse((hx-30*k, hy-36-14*sn, hx+30*k, hy-24), '#ffffff', stroke='#b8c6dc', width=1.2)
            p.ellipse((hx-14*k, hy-44-18*sn, hx+18*k, hy-26), '#ffffff', stroke='#b8c6dc', width=1.2)
            p.ellipse((sx-20*k, sy-10-6*sn, sx+20*k, sy+6), '#ffffff', stroke='#b8c6dc', width=1.2)
            for k in range(14):
                x = s['hip'][0]+((k*37) % 50)-25
                y = sy+((k*53) % 100)
                p.ellipse((x-2.6, y-2.6, x+2.6, y+2.6), '#ffffff', stroke='#b8c6dc', width=.6, a=sn)
    return dress


# ================================================================ camera and frame

BEDSHOT = (1.55, (214, 640))
WIDE = (1.30, (295, 636))
WINSHOT = (1.45, (410, 598))
CLOCKSHOT = (2.35, (166, 616))


def _blend(a, b, q):
    return mix(a[0], b[0], q), (mix(a[1][0], b[1][0], q), mix(a[1][1], b[1][1], q))


def camera(t):
    """Two places (bed, window) joined by smooth pans; a close-up on the clock for the night."""
    if t < 6.45:
        return _blend(BEDSHOT, (1.75, (190, 646)), ease((t-3.3)/2.5))
    if t < 9.0:
        return _blend((1.75, (190, 646)), WIDE, ease((t-6.45)/.7))
    if t < 16.0:
        z, c = _blend(WIDE, WINSHOT, ease((t-9.0)/2.0))
        if 12.55 < t < 14.4:
            c = (c[0]+4*math.sin(t*41)*math.exp(-(t-12.55)*1.6), c[1])
        return z, c
    if t < 18.3:
        return _blend(WINSHOT, WIDE, ease((t-16.0)/1.2))
    if t < 19.75:
        return _blend(WIDE, BEDSHOT, ease((t-18.3)/.9))
    if t < 23.38:
        return _blend(BEDSHOT, CLOCKSHOT, ease((t-19.75)/.5))
    return _blend(CLOCKSHOT, BEDSHOT, ease((t-23.38)/.16))


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    backdrop(Painter(im, z, off))
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1216).normal(0, 1.1, (h, width, 1))
    yy = np.linspace(0, 1, h)[:, None, None]
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.10*np.abs(xx)**2-.06*np.maximum(0, yy-.7)/.3
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


def state(t):
    s = hero(t)
    clock_state(t)
    return s


def zzz(p, t, start, end):
    if not start <= t < end:
        return
    for k in range(3):
        ph = ((t-start)*.8+k/3) % 1
        x = 128+18*ph+6*math.sin(ph*6)
        y = 690-60*ph
        sz = 5+6*ph
        a = math.sin(math.pi*ph)*.85
        p.line([(x-sz, y-sz), (x+sz, y-sz), (x-sz, y+sz), (x+sz, y+sz)], '#c9d6f2', 2.2, a)


def blast(p, t):
    """Snow pouring in through the open window."""
    q = window_open(t)
    if q <= 0:
        return
    wx0, wx1, wy0, wy1 = WIN
    p.glow(470, 540, 160, '#dbe6ff', .35*q)
    for i in range(90):
        ph = ((t-12.45)*1.7+i/90) % 1
        y0 = wy0+((i*53) % (wy1-wy0))
        x = wx1-ph*260
        y = y0+40*ph*ph+8*math.sin(i+t*9)
        r = 1.4+(i % 3)*.8
        p.ellipse((x-r, y-r, x+r, y+r), '#ffffff', a=q*(1-ph*.6))
        p.line([(x, y), (x+10+6*(i % 3), y-2)], '#ffffff', 1, q*.35)


def shake_off(p, t, s):
    if not 14.8 <= t < 15.6:
        return
    q = (t-14.8)/.8
    hx, hy = s['head']
    for k in range(14):
        ang = (k/14)*2*math.pi
        x = hx+math.cos(ang)*(20+60*q)
        y = hy-10+math.sin(ang)*(20+30*q)+90*q*q
        p.ellipse((x-2.8, y-2.8, x+2.8, y+2.8), '#f6f9fd', a=1-q)


def slap_burst(p, t):
    for at in (.42, 7.0):
        if at <= t < at+.3:
            q = (t-at)/.3
            x, y = (CLOCK_HOME[0], CLOCK_HOME[1]-18) if at < 1 else (LAP[0], LAP[1]-16)
            for k in range(7):
                ang = math.pi+k*math.pi/6
                p.line([(x+math.cos(ang)*(8+4*q), y+math.sin(ang)*(8+4*q)),
                        (x+math.cos(ang)*(14+16*q), y+math.sin(ang)*(14+16*q))], '#fff2a8', 2.2, 1-q)


CAL = (166, 506, 232, 584)


def calendar(p, t):
    """Wall calendar: it says MON. The night flips a page… and it says MON again."""
    x0, y0, x1, y1 = CAL
    p.rect((x0+3, y0+3, x1+3, y1+3), '#10131f', a=.5)
    p.rect((x0, y0, x1, y1), '#f4f1e8')
    p.rect((x0, y0, x1, y0+16), '#d8443a')
    for k in range(4):
        p.ellipse((x0+8+k*12, y0-3, x0+12+k*12, y0+3), '#2a2a32')
    _text(p, ((x0+x1)/2, y0+44), 'MON', 22, '#2a2a32')
    _circle(p, (x0+x1)/2, y0+44, 29, 15)
    fq = clamp((t-22.55)/.55) if NIGHT[0] < t < NIGHT[1]+.8 else 0.
    if 0 < fq < 1:
        # the torn-off page flies away and turns
        x = (x0+x1)/2+30*fq
        y = y0+16+170*clamp((fq-.25)/.75)**2
        w = (x1-x0)*(1-fq*.6)
        h = y1-y0-16
        p.poly([(x-w/2, y), (x+w/2, y+14*fq), (x+w/2, y+h), (x-w/2, y+h-10*fq)], '#fbf8f0', stroke='#9a9384', width=1, a=1-fq*fq)
        _text(p, (x, y+h/2+2*fq), 'MON', 20, '#6b6b72')


def _circle(p, cx, cy, rx, ry):
    """A hand-drawn red ring: the 'big day' is marked on the calendar."""
    pts = [(cx+rx*(1+.06*math.sin(k*.9))*math.cos(k*math.pi/14), cy+ry*math.sin(k*math.pi/14)) for k in range(31)]
    p.line(pts, '#d8443a', 2.2)


def _text(p, xy, text, size, fill):
    from drawing import font
    px, py = p.p(xy)
    f = font(max(6, round(size*p.scale*p.zoom)))
    p.d.text((px, py), text, font=f, anchor='mm', fill=fill)


def night(p, t):
    """While the clock whirrs: the room goes dark, then pink dawn, then normal."""
    if not NIGHT[0] < t < NIGHT[1]+.05:
        return
    q = (t-NIGHT[0])/(NIGHT[1]-NIGHT[0])
    dark = math.sin(math.pi*clamp(q/.6))
    dawn = math.sin(math.pi*clamp((q-.45)/.55))
    p.rect((-20, -20, 560, 980), '#05060c', a=.55*dark)
    p.rect((-20, -20, 560, 980), '#ff9a8a', a=.18*dawn)
    if dark > .2:
        for k in range(18):
            x = (k*67) % 540
            y = 380+(k*41) % 300
            tw = .5+.5*math.sin(t*9+k)
            p.ellipse((x-1.3, y-1.3, x+1.3, y+1.3), '#e8ecff', a=.6*dark*tw)


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    zr = round(z, 3); cr = (round(c[0], 2), round(c[1], 2))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    im = static_layer(width, zr, *cr).copy()
    p = Painter(im, zr, off)
    co = curtain_open(t)
    window_dynamic(p, t, window_open(t), co)
    calendar(p, t)
    if co > 0:
        p.glow(470, 560, 230, '#aebfe6', .30*co)
        p.poly([(440, 622), (530, 622), (470, 816), (300, 816)], '#9fb2dc', a=.10*co)
    s = hero(t)
    cx, cy, tilt, layer = clock_state(t)
    if layer == 'back':
        draw_clock(p, cx, cy, t, tilt)
    p.ellipse((s['hip'][0]-40, 810, s['hip'][0]+40, 822), '#141422', a=.25) if not lying(t) else None
    draw_actor(im, s, zr, off, halo=(200, 214, 255), strength=.6, costume=costume(t))
    blanket(p, t, s)
    if layer == 'front':
        draw_clock(p, cx, cy, t, tilt)
        if 16.80 <= t < 18.30:
            h = s['hand']
            p.ellipse((h[0]-5, h[1]-5, h[0]+5, h[1]+5), CORE)
    if .2 < t < 0.95 or 18.15 <= t < 18.55:
        h = s['hand']
        p.ellipse((h[0]-5, h[1]-5, h[0]+5, h[1]+5), CORE)
    slap_burst(p, t)
    zzz(p, t, 1.9, 3.25)
    zzz(p, t, 18.85, 19.9)
    night(p, t)
    blast(p, t)
    shake_off(p, t, s)
    if 23.0 <= t < 23.55:
        q = clamp((t-23.0)/.12)
        hx, hy = s['head']
        _text(p, (hx+92, hy-34-6*q), '!', 44*q+1, GOLD)
    if NIGHT[0] < t < NIGHT[1]+.05:
        draw_clock(p, cx, cy, t, tilt)
        p.glow(cx, cy, 40, '#fff1c0', .35)
    im = im if im.mode == 'RGB' else im.convert('RGB')
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.1, end=1.30, hit=.42, lines=[(150, 78, [('6:00', GOLD)], 0)]),
    dict(start=1.40, end=2.80, hit=1.7, lines=[(122, 46, [('Five more', WHITE)], 0), (182, 58, [('minutes.', GOLD)], .2)]),
    dict(start=3.32, end=4.50, hit=3.5, lines=[(150, 70, [('Again?!', GOLD)], 0)]),
    dict(start=4.60, end=6.00, hit=4.9, lines=[(150, 66, [('Nope.', WHITE)], 0)]),
    dict(start=6.48, end=7.90, hit=6.6, lines=[(150, 80, [('FINE!', GOLD)], 0)]),
    dict(start=9.55, end=11.10, hit=10.5, lines=[(150, 70, [('Big day!', GOLD)], 0)]),
    dict(start=12.65, end=14.30, hit=13.0, lines=[(150, 62, [('...or not.', WHITE)], 0)]),
    dict(start=18.45, end=19.90, hit=18.7, lines=[(150, 58, [('Tomorrow.', GOLD)], 0)]),
]


# ================================================================ sound

import sound as S  # noqa: E402
from sound import (tt, bp, lp, hp, add, pan_of, fade, click_metal, thump, whoosh, flap,  # noqa: E402
                   creak, slam, clap_soft, pluck, pad, midi, noise, shell_click)


def alarm(d, loud=1.):
    """Mechanical alarm bell: a hammer striking two bells ~22 times a second."""
    t = tt(d)
    strike = (np.sin(2*np.pi*22*t) > 0).astype(float)
    env = lp(strike, 120)
    tone = np.sin(2*np.pi*2350*t)+.6*np.sin(2*np.pi*3140*t)+.3*np.sin(2*np.pi*5400*t)
    rattle = bp(noise(d), 3000, 9000)*.25
    return fade((tone*.5+rattle)*env*loud*.5, .002, .015)


def rustle(d=.45):
    t = tt(d)
    return fade(bp(noise(d), 700, 5000)*(.4+.6*np.sin(np.pi*t/d)**2)*.5, .02, .08)


def snore(d=1.2):
    t = tt(d)
    breath = np.sin(np.pi*t/d)**2
    return fade(lp(noise(d), 300)*breath*(1+.6*np.sin(2*np.pi*28*t))*.6, .05, .2)


def tick(d=.03):
    return click_metal(d, 4200)


def wind(d):
    t = tt(d)
    w = bp(noise(d), 300, 2400)*(1+.5*np.sin(2*np.pi*.9*t))
    return fade(w*.7, .06, .25)


def boing(d=.3):
    t = tt(d)
    f = 300+200*np.sin(2*np.pi*9*t)*np.exp(-6*t)
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*np.exp(-7*t)*.6, .001, .05)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, alarm(.44), 0.0, .55, -.3, 'alarm clock ringing (loop point)', 'foley')
    add(fx, thump(.2, 150, .7), .42, .5, -.3, 'slap on the clock', 'foley')
    add(fx, clap_soft(), .42, .4, -.3, 'slap', 'foley')
    add(fx, rustle(.6), 1.5, .25, -.1, 'hand back under the blanket', 'foley')
    add(fx, snore(1.3), 1.9, .3, -.3, 'soft snore', 'foley')
    for k in range(10):
        add(fx, tick(), 2.85+k*.04, .12, -.3)
    S.CUES.append(dict(time=2.85, duration=.4, name='clock hands whirr forward to 6:05', layer='foley'))
    add(fx, alarm(3.7, 1.25), 3.3, .6, -.3, 'alarm rings again, louder', 'foley')
    add(fx, rustle(.5), 3.65, .35, -.2, 'blanket pulled over the head', 'foley')
    for k in range(6):
        add(fx, rustle(.25), 4.45+k*.33, .14, -.1)
    S.CUES.append(dict(time=4.45, duration=1.9, name='wriggling under the blanket', layer='foley'))
    for at, x0, x1 in HOPS:
        add(fx, click_metal(.05, 1500), at+.3, .3, -.35, 'clock hops along the shelf', 'foley')
    add(fx, whoosh(.35, 400, 2600), 6.0, .25, -.2, 'clock falls off the shelf', 'foley')
    add(fx, thump(.25, 110, .4), 6.36, .55, -.15, 'clock lands on him', 'foley')
    add(fx, boing(), 6.40, .3, -.15, 'boing', 'foley')
    add(fx, whoosh(.3, 300, 2000), 6.42, .35, -.1, 'he bolts upright', 'foley')
    add(fx, rustle(.4), 6.45, .35, 0, 'blanket falls to his lap', 'foley')
    add(fx, click_metal(.06, 2000), 7.0, .5, 0, 'presses the button: silence', 'foley')
    add(fx, rustle(.5), 7.6, .25, .1, 'scoots to the edge', 'foley')
    add(fx, creak(.5, 160, 230), 8.4, .25, .2, 'bed creaks as he stands', 'foley')
    add(fx, thump(.15, 90, .3), 8.85, .3, .3, 'feet on the floor', 'foley')
    t = tt(.8)
    yawn = np.sin(2*np.pi*np.cumsum(260-90*t)/S.SR)*np.sin(np.pi*t/.8)*.3
    add(fx, lp(yawn, 1200), 9.45, .35, .3, 'big stretch and yawn (hum, no words)', 'foley')
    add(fx, clap_soft(), 10.42, .35, .35, 'fist pump', 'foley')
    add(fx, whoosh(.35, 300, 2400), 11.55, .4, .45, 'curtains swish open', 'foley')
    add(fx, click_metal(.05, 1700), 12.3, .4, .5, 'window latch', 'foley')
    add(fx, creak(.3, 220, 320), 12.42, .3, .5, 'window swings open', 'foley')
    add(fx, wind(1.9), 12.5, .9, .55, 'blizzard bursts in', 'foley')
    add(fx, whoosh(.6, 200, 4000), 12.5, .6, .55, 'gust', 'foley')
    add(fx, slam(.6), 14.3, .7, .5, 'window slammed shut', 'foley')
    for k in range(4):
        add(fx, flap(.14), 14.8+k*.15, .25, .3, 'shaking the snow off', 'foley')
    add(fx, whoosh(.35, 300, 2200), 15.65, .35, .45, 'curtains closed', 'foley')
    t = tt(.5)
    sigh = lp(noise(.5), 900)*np.sin(np.pi*t/.5)**2*.5
    add(fx, sigh, 16.0, .4, .3, 'short sigh', 'foley')
    add(fx, creak(.5, 200, 150), 16.42, .35, .2, 'flops onto the bed', 'foley')
    add(fx, boing(), 16.45, .3, .2, 'mattress boing', 'foley')
    add(fx, click_metal(.04, 1600), 16.95, .25, 0, 'picks up the clock', 'foley')
    add(fx, rustle(.6), 17.45, .35, -.1, 'lies down, pulls the blanket up', 'foley')
    add(fx, click_metal(.05, 1400), 18.27, .3, -.3, 'clock set on the shelf', 'foley')
    add(fx, snore(1.0), 18.9, .32, -.3, 'contented snore', 'foley')
    at = NIGHT[0]
    while at < NIGHT[1]:
        q = (at-NIGHT[0])/(NIGHT[1]-NIGHT[0])
        add(fx, tick(), at, .10+.10*q, -.3)
        at += .10-.07*q
    S.CUES.append(dict(time=NIGHT[0], duration=NIGHT[1]-NIGHT[0], name='clock whirrs through the whole night to 6:00; room goes dark, then pink dawn', layer='foley'))
    t = tt(.4)
    page = bp(noise(.4), 1500, 7000)*np.exp(-9*t)*.6
    add(fx, page, 22.6, .3, -.2, 'calendar page tears off (it still says MON)', 'foley')
    t = tt(.5)
    owl = np.sin(2*np.pi*420*t)*np.sin(np.pi*np.clip(t/.25, 0, 1))**2*.3
    add(fx, owl, 20.6, .12, .4, 'owl hoot in the night', 'foley')
    t = tt(.6)
    rooster = np.sin(2*np.pi*np.cumsum(700+500*np.sin(np.pi*t/.6))/S.SR)*np.sin(np.pi*t/.6)*.3
    add(fx, rooster, 21.9, .16, .4, 'distant rooster at dawn', 'foley')
    add(fx, pluck(midi(84), .3, 1.5), 23.0, .3, 0, 'reaction sting: "!" — it is Monday again', 'foley')
    add(fx, alarm(.45), 23.55, .55, -.3, 'alarm rings: the loop restarts', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    t = np.arange(S.N)/S.SR
    room = lp(S.RNG.normal(size=S.N), 300)*.03
    outside = bp(S.RNG.normal(size=S.N), 200, 900)*(.5+.5*np.sin(2*np.pi*.11*t))**2*.025
    for ch in (0, 1):
        amb[:, ch] += room+outside*(1.2 if ch else .8)
    # the storm is much louder while the window is open
    w = np.array([window_open(x) for x in t[::480]])
    w = np.interp(t, t[::480], w)
    storm = bp(S.RNG.normal(size=S.N), 250, 3000)*w*.22
    amb[:, 0] += storm*.7
    amb[:, 1] += storm
    S.CUES.append(dict(time=0, duration=S.DUR, name='quiet room tone, faint wind outside; storm roar while the window is open', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    # lullaby (music box) while he sleeps
    lull = [76, 79, 81, 79, 76, 74, 72, 74]
    for i, n in enumerate(lull):
        add(mus, pluck(midi(n), 1.2, 1.4), 1.45+i*.18, .16, -.2)
    add(mus, pad([midi(n) for n in (60, 64, 67)], 1.8), 1.4, .45, 0)
    # tension while the clock hops
    for i, at in enumerate((5.0, 5.35, 5.7, 6.0)):
        add(mus, pluck(midi(55+i), .3, .8), at, .22, 0)
    # bouncy optimism: up and stretching
    beat = 60/120
    chords = [(60, 64, 67), (65, 69, 72), (67, 71, 74), (60, 64, 67)]
    for b in range(4):
        bt = 8.6+b*beat*2
        c = chords[b % 4]
        add(mus, pad([midi(n) for n in c], beat*2+.2), bt, .55, 0)
        add(mus, pluck(midi(c[0]-12), .6, .5), bt, .45, -.1)
        for k in range(4):
            add(mus, pluck(midi(c[k % 3]+12), .4, 1.2), bt+k*beat/2, .18, .25*(1 if k % 2 else -1))
    # record scratch / stop at the blizzard
    t = tt(.35)
    scratch = bp(noise(.35), 800, 5000)*np.sin(np.pi*t/.35)*.5
    add(mus, scratch, 12.5, .35, 0)
    add(mus, pad([midi(n) for n in (57, 60, 63)], 1.6), 12.9, .5, 0)
    # lullaby returns, slower
    for i, n in enumerate(lull):
        add(mus, pluck(midi(n), 1.0, 1.2), 18.45+i*.16, .15, -.2)
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], 1.5), 18.45, .45, 0)
    # rising run while the night flies by
    for i in range(16):
        add(mus, pluck(midi(55+i*2), .3, 1.4), NIGHT[0]+i*.145, .11+.008*i, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: music-box lullaby in bed, bouncy major groove when he gets up, scratch-stop at the blizzard, lullaby returns, rising run into the ring', layer='music'))
    return mus


def build_audio(out_dir):
    """Render the episode soundtrack into out_dir; returns (mix path, lufs, true peak)."""
    S.reset(DURATION, 20261216)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    return S.master(fx, amb, mus, out_dir)
