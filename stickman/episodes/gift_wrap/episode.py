"""Эпизод «Gift Wrap» (Упаковка подарка): скотч, бумага, бант — и телефон внутри.

Hook: the tape snaps and sticks to his nose. Rule of three: the paper is too short, then it
rips, then a giant sheet works and the bow is perfect. Twist: the gift starts RINGING — his
phone was lying on the box since the first frame. He rips it open, the call is missed, he sighs
and picks up the tape again: the last frame is the first (seamless loop).
Hidden shell: on the shelf behind him, next to the photo.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import Painter, color, clamp, ease, mix, WHITE, GOLD
from poses import point, fast
from actor import UPPER, FORE, CORE
from performance import sample
from typography import draw_titles as _draw_titles
from stage import bump, keyed, K, finish_state, draw_actor, shell, clamp_camera


FPS, DURATION = 60, 20.0
F = 1

# ================================================================ set geometry

TABLE_Y = 648          # back edge of the table top
TABLE_FRONT = 664
BOX = (316, 588, 384, 650)   # x0, y0, x1, y1
BOX_CX = (BOX[0]+BOX[2])/2
SHEET = (292, 410)           # small sheet on the table under the box
ROLL_REST = (300, 643)       # tape roll lying on the table
BIG_ROLL = (392, 452)        # wrapping-paper roll lying along the table (x0, x1)
PHONE = (BOX_CX, BOX[1])     # phone lying on top of the box

T_SNAP, T_PEEL = .06, 1.20
T_FOLD, T_SHORT = 1.60, 2.70
T_PULL, T_RIP = 4.30, 5.85
T_BALL, T_TOSS = 6.25, 7.05
T_GRAB, T_THROW, T_LAND = 7.70, 8.25, 8.95
T_WRAP0, T_WRAP1 = 9.10, 12.40
TAPE_HITS = (10.30, 11.05, 11.80)
T_BOW = 12.55
T_PHOTO = 13.80
T_BUZZ = 16.20
T_SHAKE0, T_SHAKE1 = 16.70, 17.55
T_TEAR = 18.20
T_MISSED = 19.35
T_PICK = 19.42


def hip_x():
    return 285


def KF(hip, torso, hand, far, head=0):
    """Authored key behind the table (feet hidden but kept planted); far targets pulled into reach."""
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    fy = min(816, hip[1]+145)
    feet = ((hip[0]+10, fy), (hip[0]-12, fy))
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, F)


H = (285, 672)
STRIP = (352, 588)        # near hand pinching the tape end (first = last frame)
ROLL_HELD = (326, 626)    # far hand holding the roll
FLAP_L0, FLAP_R0 = (SHEET[0]+6, 646), (SHEET[1]-6, 646)
FLAP_L, FLAP_R = (BOX[0]-2, 618), (BOX[2]+2, 618)


def wrap_hands(i):
    """Flurry of hands around the package."""
    pts = [((372, 606), (318, 620)), ((380, 632), (330, 596)), ((350, 592), (316, 640)),
           ((384, 616), (340, 598)), ((362, 600), (318, 612))]
    return pts[i % len(pts)]


def keys():
    k = [
        (0.00, KF(H, -88, (366, 508), (328, 628), -6)),
        (0.20, KF((285, 676), -96, (360, 520), (326, 628), -12)),
        (0.80, KF((285, 674), -92, (352, 500), (326, 628), -4)),
        (1.05, KF((285, 674), -92, (348, 496), (326, 628), -4)),
        (1.30, KF(H, -86, (392, 470), (310, 640), 6)),
        (1.50, KF(H, -82, (380, 600), ROLL_REST, 8)),
        # fold the short sheet up the sides of the box
        (T_FOLD, KF(H, -78, FLAP_R0, FLAP_L0, 12)),
        (T_SHORT-.35, KF(H, -78, FLAP_R, FLAP_L, 10)),
        (T_SHORT, KF(H, -78, FLAP_R, FLAP_L, 10)),
        (T_PULL-.4, KF(H, -80, FLAP_R, FLAP_L, 4)),
        # pull harder... rip
        (T_PULL, KF(H, -82, (BOX[2]+1, 612), (BOX[0]-1, 612), 0)),
        (T_RIP-.5, KF((287, 670), -86, (BOX[2]-2, 606), (BOX[0]+2, 606), -4)),
        (T_RIP-.15, KF((288, 668), -88, (BOX[2]-4, 600), (BOX[0]+4, 600), -6)),
        (T_RIP, KF((283, 676), -94, (392, 590), (312, 596), -14)),
        (T_RIP+.25, KF((283, 676), -94, (392, 600), (312, 604), -10)),
        # crumple into a ball and toss it over the shoulder
        (T_BALL, KF(H, -90, (338, 556), (330, 562), 6)),
        (T_BALL+.25, KF(H, -90, (342, 552), (326, 566), 6)),
        (T_BALL+.5, KF(H, -90, (336, 592), (332, 556), 6)),
        (T_TOSS-.25, KF(H, -82, (350, 548), (330, 600), 4)),
        (T_TOSS, KF(H, -100, (250, 468), (318, 610), -10)),
        (T_TOSS+.3, KF(H, -92, (300, 592), (318, 620), -4)),
        # the big roll: grab, swing, throw — the sheet unfurls over the table
        (T_GRAB-.25, KF(H, -78, (380, 630), ROLL_REST, 6)),
        (T_GRAB, KF(H, -76, (BIG_ROLL[0]+4, 640), (330, 630), 10)),
        (T_THROW-.15, KF(H, -86, (350, 520), (330, 630), -6)),
        (T_THROW, KF(H, -76, (404, 592), (334, 626), 6)),
        (T_LAND, KF(H, -80, (384, 610), (322, 616), 10)),
    ]
    t = T_WRAP0
    i = 0
    while t < T_WRAP1-.05:
        a, b = wrap_hands(i)
        k.append((t, KF(H, -80+3*(i % 2), a, b, 8+4*(i % 3))))
        t += .2
        i += 1
    k += [
        (T_WRAP1, KF(H, -82, (380, 610), (318, 616), 6)),
        (T_BOW-.1, KF(H, -86, (356, 592), (340, 566), 4)),
        (T_BOW+.2, KF(H, -88, (352, 552), (342, 560), 0)),
        # proud presentation
        (T_BOW+.6, KF((283, 672), -94, (400, 592), (262, 606), -6)),
        (T_PHOTO-.1, KF((283, 672), -94, (402, 590), (262, 604), -8)),
        # a photo of it! ...where is the phone? pat the pocket
        (T_PHOTO+.2, KF((285, 674), -88, (308, 616), (290, 662), 6)),
        (T_PHOTO+.38, KF((285, 674), -88, (310, 604), (292, 666), 6)),
        (T_PHOTO+.56, KF((285, 674), -88, (308, 616), (290, 662), 6)),
        (T_PHOTO+.74, KF((285, 674), -88, (310, 604), (292, 666), 6)),
        # search: look left, look right, scratch the head
        (T_PHOTO+1.1, KF(H, -95, (300, 664), (290, 662), -14)),
        (T_PHOTO+1.45, KF(H, -95, (300, 664), (290, 662), -14)),
        (T_PHOTO+1.75, KF(H, -86, (300, 664), (290, 662), 10)),
        (T_PHOTO+2.0, KF(H, -86, (300, 664), (290, 662), 10)),
        (T_PHOTO+2.25, KF(H, -90, (322, 478), (290, 662), 2)),
        (T_PHOTO+2.40, KF(H, -90, (316, 472), (290, 662), 2)),
        (T_BUZZ-.05, KF(H, -90, (322, 478), (290, 662), 2)),
        # buzz! from inside the gift
        (T_BUZZ+.15, KF((286, 676), -84, (370, 560), (270, 600), 12)),
        # pick the gift up and shake it
        (T_SHAKE0, KF(H, -80, (384, 612), (318, 618), 10)),
        (T_SHAKE0+.2, KF(H, -86, (380, 592), (316, 598), 2)),
        (T_SHAKE0+0.30, KF(H, -86, (387, 592), (323, 598), 2)),
        (T_SHAKE0+0.42, KF(H, -86, (373, 592), (309, 598), 2)),
        (T_SHAKE0+0.54, KF(H, -86, (387, 592), (323, 598), 2)),
        (T_SHAKE0+0.66, KF(H, -86, (373, 592), (309, 598), 2)),
        (T_SHAKE0+0.78, KF(H, -86, (387, 592), (323, 598), 2)),
        (T_SHAKE1+.1, KF(H, -80, (384, 612), (318, 618), 8)),
        (T_TEAR-.35, KF(H, -80, (384, 612), (318, 618), 8)),
        # rip it open
        (T_TEAR-.2, KF(H, -80, (356, 584), (342, 588), 6)),
        (T_TEAR+.1, KF((282, 674), -92, (412, 536), (268, 548), -6)),
        (T_TEAR+.45, KF(H, -82, (386, 600), (304, 624), 12)),
        (T_MISSED+.12, KF((286, 678), -78, (368, 614), (304, 640), 18)),
        (T_PICK+.1, KF((286, 678), -78, (368, 614), ROLL_REST, 16)),
        (T_PICK+.28, KF(H, -84, (344, 600), (320, 630), 6)),
        (DURATION-.12, KF(H, -86, STRIP, ROLL_HELD, 2)),
        (DURATION, KF(H, -88, (366, 508), (328, 628), -6)),
    ]
    return k


KEYS = keys()

EXPR = [(0, 'shock'), (.70, 'angry'), (1.30, 'neutral'), (1.6, 'happy'), (T_SHORT, 'sad'),
        (T_PULL, 'angry'), (T_RIP, 'shock'), (T_BALL, 'angry'), (T_GRAB, 'smug'), (T_WRAP0, 'grin'),
        (T_BOW+.2, 'happy'), (T_PHOTO+.3, 'shock'), (T_PHOTO+1.0, 'sad'), (T_PHOTO+2.2, 'tired'),
        (T_BUZZ, 'shock'), (T_SHAKE0+.25, 'angry'), (T_TEAR+.2, 'shock'), (T_MISSED, 'sad'),
        (T_PICK+.3, 'angry'), (DURATION-.1, 'shock')]

LOOK = [(0, (0, -.6)), (1.3, (.6, .6)), (T_RIP, (0, 0)), (T_TOSS, (-.8, -.5)),
        (T_TOSS+.4, (.5, .5)), (T_BOW+.6, (1, -.2)), (T_PHOTO+.2, (0, 1)), (T_PHOTO+1.0, (-1, -.3)),
        (T_PHOTO+1.6, (1, -.4)), (T_PHOTO+2.2, (0, -1)), (T_BUZZ, (.8, .6)), (T_SHAKE0+.2, (.8, -.2)),
        (T_TEAR, (.6, .7)), (T_MISSED, (.6, .8)), (DURATION-.12, (0, -.6))]


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


def look(t):
    for (a, va), (b, vb) in zip(LOOK, LOOK[1:]):
        if t < b:
            q = ease((t-a)/.15)
            return (mix(va[0], vb[0], 0), mix(va[1], vb[1], 0)) if q < 0 else (va[0], va[1])
    return LOOK[-1][1]


def hero(t):
    s = finish_state(sample(t % DURATION, KEYS, knee_bend=-1), F)
    s['t'] = t
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    return s


# ================================================================ props

PAPER = '#d8414a'      # red paper with gold dots
PAPER_DARK = '#a82e37'
BIG = '#2f7d5b'        # green paper with white stars
BIG_DARK = '#215c42'


def box(p, jitter=(0, 0)):
    x0, y0, x1, y1 = BOX
    dx, dy = jitter
    p.rect((x0+dx, y0+dy, x1+dx, y1+dy), '#c99a62', stroke='#8b6a40', width=1.2)
    p.line([(x0+dx, y0+dy+8), (x1+dx, y0+dy+8)], '#b38654', 1, .7)


def phone(p, x, y, ring=0., t=0., lit=0., missed=0.):
    """Phone lying on the box, tilted towards us so the screen reads as a phone."""
    if lit > 0:
        p.glow(x, y-8, 34, '#9fd2ff', .6*lit)
    a = math.radians(-14)
    def tr(dx, dy):
        return x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a)
    p.poly([tr(-17, -1), tr(17, -1), tr(15, -13), tr(-15, -13)], '#1d2230')
    p.poly([tr(-14, -3), tr(14, -3), tr(12.5, -11), tr(-12.5, -11)], color('#2b3346', '#cfeaff', lit))
    cx, cy = tr(10, -7)
    p.ellipse((cx-1.2, cy-1.2, cx+1.2, cy+1.2), '#0b0e16')
    if missed > 0:
        px, py = tr(4, -7)
        p.ellipse((px-5, py-5, px+5, py+5), '#9cc3d5', a=missed)
        p.ellipse((px-2, py-4, px+2, py), '#f7f2e4', a=missed)
        p.ellipse((px-3.4, py, px+3.4, py+4.5), '#f7f2e4', a=missed)
        mx, my = tr(-8, -7)
        p.ellipse((mx-4, my-4, mx+4, my+4), '#e04444', a=missed)
        p.line([(mx-2, my-2), (mx+2, my+2)], '#ffffff', 1.2, missed)
        p.line([(mx-2, my+2), (mx+2, my-2)], '#ffffff', 1.2, missed)
    if ring > 0:
        for k in range(3):
            ph = (t*2.2+k/3) % 1
            r = 12+28*ph
            arc = [(x+r*math.cos(q), y-12+r*.7*math.sin(q)) for q in np.linspace(-math.pi*.85, -math.pi*.15, 9)]
            p.line(arc, '#4a90d9', 2, ring*(1-ph))


def flat_sheet(p, x0, x1, c=PAPER, dots=True):
    p.poly([(x0, TABLE_Y+1), (x1, TABLE_Y+1), (x1+4, TABLE_Y+4), (x0-4, TABLE_Y+4)], c)
    if dots:
        for x in range(int(x0)+6, int(x1)-2, 12):
            p.ellipse((x-1.2, TABLE_Y+1.8, x+1.2, TABLE_Y+3.2), GOLD)


def paper_front(p, x0, x1, top, bottom, stretch=0., torn=False):
    """Red paper covering the front of the box from the table up to `top` (jagged when torn)."""
    pts = [(x0, bottom)]
    n = 9
    for k in range(n+1):
        x = mix(x0, x1, k/n)
        y = top+(3*math.sin(k*2.3) if torn else 1.2*math.sin(k*1.7))
        pts.append((x, y))
    pts.append((x1, bottom))
    p.poly(pts, PAPER, stroke=PAPER_DARK, width=1)
    for yy in range(int(top)+5, int(bottom), 9):
        for xx in range(int(x0)+5+(yy % 2)*5, int(x1)-2, 11):
            p.ellipse((xx-1.4, yy-1.4, xx+1.4, yy+1.4), GOLD)
    if stretch > 0:
        for k in range(5):
            x = mix(x0+6, x1-6, k/4)
            p.line([(x, top+4), (x+2, bottom-6)], '#ffffff', 1, .6*stretch)


def flap(p, base, tip, c=PAPER, width=4.5, stretch=0.):
    """A paper flap rising from the table along the box side; (base -> tip) line, drawn as a strip."""
    p.line([base, tip], c, width)
    p.line([point(base, tip, .3), point(base, tip, .32)], GOLD, width*.6, .8)
    if stretch > 0:
        for q in (.35, .55, .75):
            m = point(base, tip, q)
            p.line([(m[0]-3, m[1]), (m[0]+3, m[1]-2)], '#ffffff', .8, stretch*.7)


def short_sheet_state(t, s):
    """Small sheet: flat -> flaps up the sides -> stretched -> torn -> crumpled into a ball."""
    if t < T_FOLD or t >= DURATION-.0001:
        return 'flat', None
    if t < T_RIP:
        return 'flaps', (s['farhand'], s['hand'])
    if t < T_BALL:
        return 'torn', None
    return 'gone', None


def draw_short_sheet(p, t, s):
    st, hands = short_sheet_state(t, s)
    if st == 'flat':
        flat_sheet(p, *SHEET)
    elif st == 'flaps':
        x0, y0, x1, y1 = BOX
        flat_sheet(p, x0-2, x1+2)
        fold = ease((t-T_FOLD)/(T_SHORT-.35-T_FOLD))
        stretch = clamp((t-T_PULL)/(T_RIP-T_PULL))
        h = (y1-y0)*(.62*fold+.16*stretch)
        paper_front(p, x0-2, x1+2, y1-h, y1, stretch)
    elif st == 'torn':
        q = clamp((t-T_RIP)/.35)
        hd = s['head']
        for k in range(4):
            u = clamp((t-T_RIP)/.18)
            x = mix(BOX_CX+(k-1.5)*10, hd[0]+12+(k-1.5)*8, u)
            y = mix(BOX[1]+10, hd[1]-4+(k % 2)*12, u)
            p.poly([(x-4, y-3), (x+4, y-4), (x+3, y+4), (x-3, y+3)], PAPER)
        x0, y0, x1, y1 = BOX
        flat_sheet(p, x0-2, x1+2)
        h = (y1-y0)*.78*(1-q)
        if h > 2:
            paper_front(p, x0-2, BOX_CX-3-10*q, y1-h, y1, 0, torn=True)
            paper_front(p, BOX_CX+3+10*q, x1+2, y1-h*.9, y1, 0, torn=True)
    if st == 'gone' and t < T_TOSS:
        a, b = s['hand'], s['farhand']
        c = point(a, b, .5)
        r = 9+3*math.sin(t*20)
        p.ellipse((c[0]-r, c[1]-r+4, c[0]+r, c[1]+r+4), PAPER, stroke=PAPER_DARK, width=1)
        p.line([(c[0]-5, c[1]+2), (c[0]+4, c[1]+7)], PAPER_DARK, 1)
    elif st == 'gone' and t < T_TOSS+1.0:
        q = (t-T_TOSS)/1.0
        x0, y0 = hero(T_TOSS)['hand']
        x = x0-260*q
        y = y0-160*q+300*q*q
        p.ellipse((x-10, y-10, x+10, y+10), PAPER, stroke=PAPER_DARK, width=1)


def big_roll_state(t, s):
    if t < T_GRAB:
        return 'rest', None
    if t < T_THROW:
        return 'held', s['hand']
    if t < T_LAND:
        return 'fly', (t-T_THROW)/(T_LAND-T_THROW)
    return 'gone', None


def draw_big_roll(p, t, s):
    st, v = big_roll_state(t, s)
    if st == 'rest':
        p.rect((BIG_ROLL[0], TABLE_Y-10, BIG_ROLL[1], TABLE_Y), BIG, radius=5)
        for x in range(BIG_ROLL[0]+8, BIG_ROLL[1], 14):
            star(p, x, TABLE_Y-5, 2.2)
        p.ellipse((BIG_ROLL[1]-5, TABLE_Y-10, BIG_ROLL[1]+5, TABLE_Y), '#e9e1cf', stroke=BIG_DARK, width=1)
    elif st == 'held':
        hx, hy = v
        ang = math.radians(-20*ease((t-T_GRAB)/.4))
        L = 60
        x1, y1 = hx+L*math.cos(ang), hy+L*math.sin(ang)
        p.line([(hx, hy), (x1, y1)], BIG, 10, caps=True)
        p.ellipse((hx-5, hy-5, hx+5, hy+5), CORE)
    elif st == 'fly':
        q = v
        hx, hy = hero(T_THROW)['hand']
        x = hx+330*q
        y = hy-90*math.sin(math.pi*q*.8)+80*q*q
        # the unfurling sheet: a wave from his hand to the flying roll
        h0 = s['hand']
        pts = []
        for k in range(16):
            u = k/15
            px = mix(h0[0], x, u)
            py = mix(h0[1], y, u)-22*math.sin(math.pi*u)*(1-q)+10*math.sin(u*9-t*16)*(1-q*.5)
            pts.append((px, py))
        lower = [(px, py+16) for px, py in pts[::-1]]
        p.poly(pts+lower, BIG)
        for px, py in pts[2::3]:
            star(p, px, py+8, 2.4)
        p.ellipse((x-9, y-9+8, x+9, y+9+8), BIG_DARK)


def star(p, x, y, r):
    pts = []
    for k in range(10):
        a = -math.pi/2+k*math.pi/5
        rr = r if k % 2 == 0 else r*.45
        pts.append((x+rr*math.cos(a), y+rr*math.sin(a)))
    p.poly(pts, '#f6f1e4')


def package_shape(t):
    """Lumpy outline of the wrapped package around the box (grows during the flurry)."""
    g = ease((t-T_LAND)/(T_WRAP1-T_LAND))
    x0, y0, x1, y1 = BOX
    pad = mix(10, 6, g)
    pts = []
    n = 28
    cx, cy = BOX_CX, (y0+y1)/2-3
    rx, ry = (x1-x0)/2+pad, (y1-y0)/2+pad
    for k in range(n):
        a = 2*math.pi*k/n
        lump = 1+.08*math.sin(a*5+1.3)+.06*math.sin(a*3)
        x = cx+rx*lump*math.copysign(abs(math.cos(a))**.55, math.cos(a))
        y = cy+ry*lump*math.copysign(abs(math.sin(a))**.55, math.sin(a))
        pts.append((x, min(y, TABLE_Y)))
    return pts


def buzz_offset(t):
    if T_BUZZ <= t < T_TEAR:
        ph = (t-T_BUZZ) % .9
        if ph < .5:
            return (1.8*math.sin(t*120), -2.5*abs(math.sin(t*30)))
    return (0., 0.)


def lift_offset(t, s):
    if T_SHAKE0 <= t < T_SHAKE1+.2:
        c = point(s['hand'], s['farhand'], .5)
        return c[0]-351, min(0., c[1]-615)
    return 0., 0.


def draw_package(p, t, s):
    if not T_LAND <= t < T_TEAR+.05:
        return
    dx, dy = buzz_offset(t)
    lx, ly = lift_offset(t, s)
    dx += lx; dy += ly
    pts = [(x+dx, y+dy) for x, y in package_shape(t)]
    p.poly(pts, BIG, stroke=BIG_DARK, width=1.2)
    for k, (x, y) in enumerate(pts[::3]):
        if TABLE_Y-4 > y:
            star(p, mix(x, BOX_CX+dx, .3), mix(y, BOX[1]+20+dy, .3), 2.4)
    for k in range(4):
        a = k*1.3+.4
        x, y = BOX_CX+dx+18*math.cos(a), BOX[1]+22+dy+12*math.sin(a)
        p.line([(x-5, y-3), (x+4, y+2), (x+7, y-1)], BIG_DARK, 1, .8)
    # tape strips, one per hit
    strips = [((-24, -8), 30), ((10, 6), -25), ((-6, 20), 10)]
    for at, ((ox, oy), ang) in zip(TAPE_HITS, strips):
        if t >= at:
            a = math.radians(ang)
            cx, cy = BOX_CX+ox+dx, BOX[1]+24+oy+dy
            p.line([(cx-10*math.cos(a), cy-10*math.sin(a)), (cx+10*math.cos(a), cy+10*math.sin(a))], '#eef4f6', 4.5, .8)
    # flurry: flying scraps while he wraps
    if t < T_WRAP1:
        for k in range(6):
            ph = (t*2.5+k/6) % 1
            ang = k*1.05+t*3
            x = BOX_CX+math.cos(ang)*(40+50*ph)
            y = BOX[1]+10+math.sin(ang)*(30+40*ph)-20*ph
            p.poly([(x-3, y-2), (x+3, y-3), (x+2, y+3), (x-2, y+2)], BIG if k % 2 else '#eef4f6', a=1-ph)
    if t >= T_BOW:
        q = clamp((t-T_BOW)/.18)
        z = 1+.35*math.sin(math.pi*q) if q < 1 else 1
        bx, by = BOX_CX+dx, min(y for _, y in pts)+2
        p.line([(BOX_CX+dx, by), (BOX_CX+dx, TABLE_Y+dy)], '#d23b3b', 4)
        p.ellipse((bx-14*z, by-10*z, bx-2*z, by+2*z), '#e04444', stroke='#a52a2a', width=1)
        p.ellipse((bx+2*z, by-10*z, bx+14*z, by+2*z), '#e04444', stroke='#a52a2a', width=1)
        p.ellipse((bx-3.5*z, by-5*z, bx+3.5*z, by+2*z), '#c03333')
    if t >= T_BUZZ:
        # the phone's screen glows through the paper, and the ring waves come out of the gift
        ph = (t-T_BUZZ) % .9
        lit = 1. if ph < .5 else .55
        top = min(y for _, y in pts)
        p.glow(BOX_CX+dx, top+8, 30, '#a8dcff', .55*lit)
        p.rect((BOX_CX+dx-17, top+3, BOX_CX+dx+17, top+15), '#1d2230', a=.35*lit, radius=2)
        p.rect((BOX_CX+dx-14, top+5, BOX_CX+dx+14, top+13), '#d9f2ff', a=.85*lit, radius=1)
        for k in range(3):
            q = ((t-T_BUZZ)*1.8+k/3) % 1
            r = 22+40*q
            arc = [(BOX_CX+dx+r*math.cos(a), top-4+r*.75*math.sin(a)) for a in np.linspace(-math.pi*.85, -math.pi*.15, 11)]
            p.line(arc, '#4a90d9', 2.4, 1-q)
        for side in (-1, 1):
            x = BOX_CX+dx+side*(48+3*math.sin(t*60))
            p.line([(x, BOX[1]+12+dy), (x+side*7, BOX[1]+8+dy)], '#4a90d9', 2, .8)
            p.line([(x, BOX[1]+26+dy), (x+side*8, BOX[1]+26+dy)], '#4a90d9', 2, .8)


def draw_tear(p, t):
    if not T_TEAR <= t < T_TEAR+1.0:
        return
    q = (t-T_TEAR)/1.0
    for k in range(14):
        ang = -math.pi*(.08+.84*k/13)
        sp = 140+40*(k % 3)
        x = BOX_CX+math.cos(ang)*sp*q
        y = BOX[1]+10+math.sin(ang)*sp*q+160*q*q
        rot = k*.8+q*9
        w = 7+(k % 3)*2
        pts = [(x+w*math.cos(rot+a), y+w*.7*math.sin(rot+a)) for a in (0, 2.1, 3.3, 4.6)]
        p.poly(pts, BIG if k % 3 else '#eef4f6')
    # the bow flies off up and to the right
    bx = BOX_CX+120*q
    by = BOX[1]-20-180*q+200*q*q
    p.ellipse((bx-12, by-8, bx, by+2), '#e04444')
    p.ellipse((bx+2, by-8, bx+14, by+2), '#e04444')


def tape_roll(p, x, y):
    p.ellipse((x-8, y-8, x+8, y+8), '#d9e4e8', stroke='#9fb0b6', width=1.4)
    p.ellipse((x-4, y-4, x+4, y+4), '#f3ead8', stroke='#9fb0b6', width=1)


def tape_state(t, s):
    """Where the tape roll is, and the strip it trails."""
    if t < T_SNAP or t >= T_PICK+.28:
        return s['farhand'], s['hand']
    if t < 1.50:
        return s['farhand'], None
    if t < T_PICK+.05:
        return ROLL_REST, None
    return s['farhand'], None


def draw_tape(p, t, s):
    roll, strip = tape_state(t, s)
    tape_roll(p, roll[0], roll[1]+2)
    if strip is not None:
        p.line([(roll[0]+6, roll[1]-4), strip], '#e9f2f4', 3.2, .85)
        p.ellipse((strip[0]-4, strip[1]-4, strip[0]+4, strip[1]+4), CORE)
    # snapped piece stuck on the nose
    if T_SNAP <= t < T_PEEL:
        hd = s['head']; sh = s['shoulder']
        d = math.dist(hd, sh) or 1
        ux, uy = (hd[0]-sh[0])/d, (hd[1]-sh[1])/d
        fx, fy = -uy, ux
        if fx < 0:
            fx, fy = -fx, -fy
        nx, ny = hd[0]+fx*33-ux*10, hd[1]+fy*33-uy*10
        a, b = (nx-9*fx-6*ux, ny-9*fy-6*uy), (nx+4*fx+8*ux, ny+4*fy+8*uy)
        if t > .95:
            q = ease((t-.95)/.3)
            a = point(a, s['hand'], q)
        p.line([a, b], '#5f7a86', 14, 1.)
        p.line([a, b], '#bcd9e4', 11, 1.)
        p.line([point(a, b, .2), point(a, b, .8)], '#ffffff', 2, .8)


# ================================================================ room

def backdrop(p):
    p.rect((-20, -20, 560, 820), '#e7c9a2')
    for x in range(-20, 560, 30):
        p.rect((x, -20, x+14, 820), '#e1c197')
    p.rect((-20, 760, 560, 820), '#b98a5e')
    # window with an evening snowfall
    p.rect((44, 236, 214, 470), '#6d4a33')
    for i in range(20):
        q = i/19
        p.rect((54, 246+i*11.2, 204, 246+(i+1)*11.2+1), color('#24345e', '#6b7fb0', q))
    p.rect((54, 430, 204, 460), '#dfe7f2')
    p.line([(129, 246), (129, 460)], '#6d4a33', 4)
    p.line([(54, 350), (204, 350)], '#6d4a33', 4)
    p.rect((36, 466, 222, 478), '#8a6243')
    # wreath
    cx, cy = 412, 505
    for k in range(18):
        a = k*math.pi/9
        p.ellipse((cx+34*math.cos(a)-12, cy+34*math.sin(a)-12, cx+34*math.cos(a)+12, cy+34*math.sin(a)+12), '#3d7a4c')
    for k in range(6):
        a = k*math.pi/3+.3
        p.ellipse((cx+36*math.cos(a)-4, cy+36*math.sin(a)-4, cx+36*math.cos(a)+4, cy+36*math.sin(a)+4), '#d23b3b')
    p.poly([(cx-10, cy+30), (cx+10, cy+30), (cx+16, cy+52), (cx, cy+40), (cx-16, cy+52)], '#d23b3b')
    # shelf with a photo frame, a little plant and the hidden shell
    p.rect((380, 430, 540, 440), '#8a6243')
    p.rect((396, 380, 438, 430), '#f3ead8', stroke='#6d4a33', width=3)
    p.rect((404, 388, 430, 422), '#9cc3d5')
    p.ellipse((411, 396, 423, 408), '#f7f2e4')
    p.rect((413, 406, 421, 422), '#f7f2e4')
    shell(p, 458, 428, 1.25, '#f4c7b4', kind=0)
    p.rect((490, 402, 516, 430), '#b06b47')
    for dx, dy in ((-8, -10), (0, -18), (8, -8)):
        p.ellipse((503+dx-8, 402+dy-6, 503+dx+8, 402+dy+6), '#5f9a5c')
    # floor lamp glow
    p.glow(500, 260, 150, '#ffe1a6', .45)
    p.line([(520, 760), (520, 250)], '#5b4636', 4)
    p.poly([(488, 250), (552, 250), (538, 200), (502, 200)], '#f4dcae')


def table(p):
    p.poly([(140, TABLE_Y), (560, TABLE_Y), (560, TABLE_FRONT), (130, TABLE_FRONT)], '#8a5a3c')
    p.line([(140, TABLE_Y), (560, TABLE_Y)], '#a7754f', 2)
    # tablecloth front with a stripe; hides his legs
    p.rect((-20, 830, 560, 980), '#9b6b45')
    p.rect((126, TABLE_FRONT, 560, 840), '#c64a44')
    p.rect((126, 800, 560, 812), '#f1e6d2')
    for x in range(140, 560, 36):
        p.line([(x, TABLE_FRONT+2), (x+4, 840)], '#b13f3a', 1.4, .6)
    for y in (840, 880, 930):
        p.line([(-20, y), (560, y)], '#875b3a', 1.2, .7)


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
    vign = 1-.07*np.abs(xx)**2-.05*np.maximum(0, yy-.7)/.3
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


def window_snow(p, t):
    for i in range(16):
        x = 58+(i*37) % 142
        y = 250+((i*53+t*(24+i % 5*4)) % 178)
        p.ellipse((x-1.6, y-1.6, x+1.6, y+1.6), '#ffffff', a=.8)


# ================================================================ camera, frame

CAM = [(0.0, (1.72, 336, 584)), (1.6, (1.72, 336, 584)), (2.6, (1.85, 342, 590)), (4.3, (1.85, 342, 590)),
       (6.4, (1.78, 336, 588)), (8.0, (1.66, 346, 584)), (9.4, (1.72, 340, 588)), (T_BUZZ, (1.72, 336, 584)),
       (T_SHAKE0+.2, (1.8, 340, 584)), (T_TEAR+.4, (1.72, 336, 584)), (DURATION, (1.72, 336, 584))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    shake = 0.
    for at, amp in ((T_SNAP, 2.5), (T_RIP, 3.), (T_TEAR, 3.5)):
        if at <= t < at+.3:
            shake += amp*math.sin((t-at)*70)*(1-(t-at)/.3)
    return z*1.25, (x+shake, y-82)


def state(t):
    s = hero(t)
    tape_state(t, s)
    short_sheet_state(t, s)
    big_roll_state(t, s)
    return s


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    zr = round(z, 3); cr = (round(c[0], 2), round(c[1], 2))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    im = static_layer(width, zr, *cr).copy()
    p = Painter(im, zr, off)
    window_snow(p, t)
    s = hero(t)
    draw_actor(im, s, zr, off, halo=(255, 240, 214), strength=.7)
    table(p)
    # things on the table
    draw_big_roll(p, t, s)
    if not (T_LAND <= t < T_TEAR):
        box(p)
    if t < T_LAND or t >= T_TEAR:
        draw_short_sheet(p, t, s) if t < T_TEAR else flat_sheet(p, *SHEET)
    elif t >= T_LAND:
        flat_sheet(p, BOX[0]-40, BOX[2]+60, BIG, dots=False)
    if t < T_LAND or t >= T_TEAR:
        if t >= T_TEAR:
            ring = 1. if t < T_MISSED else 0.
            lit = 1.
            missed = clamp((t-T_MISSED)/.12)
        else:
            # first frames: the screen still shows the missed call (the loop), then goes dark
            ring = 0.
            lit = 1-ease((t-.55)/.45)
            missed = lit
        phone(p, PHONE[0], PHONE[1]-1, ring=ring, t=t, lit=lit, missed=missed)
    draw_package(p, t, s)
    draw_tape(p, t, s)
    # hands that hold paper are drawn over it
    st, hands = short_sheet_state(t, s)
    if st == 'flaps':
        for h in hands:
            p.ellipse((h[0]-6, h[1]-6, h[0]+6, h[1]+6), CORE)
    draw_tear(p, t)
    im = im if im.mode == 'RGB' else im.convert('RGB')
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=.08, end=1.25, hit=.32, lines=[(128, 60, [('Easy, ', WHITE), ('right?', GOLD)], 0)]),
    dict(start=T_SHORT+.05, end=T_PULL, hit=T_SHORT+.3, lines=[(128, 64, [('Too ', WHITE), ('short.', GOLD)], 0)]),
    dict(start=T_RIP+.05, end=T_BALL+.4, hit=T_RIP+.2, lines=[(128, 70, [('NOOO!', GOLD)], 0)]),
    dict(start=T_GRAB+.2, end=T_WRAP0+.6, hit=T_THROW+.1, lines=[(128, 70, [('BIGGER.', GOLD)], 0)]),
    dict(start=T_BOW+.15, end=T_PHOTO+.1, hit=T_BOW+.5, lines=[(128, 66, [('Perfect.', GOLD)], 0)]),
]


# ================================================================ sound

import sound as S  # noqa: E402
from sound import (tt, bp, lp, hp, add, fade, noise, click_metal, thump, whoosh, flap as s_flap,  # noqa: E402
                   pat, pluck, pad, midi)


def tape_squeal(d):
    t = tt(d)
    f = 900+1400*t/d
    ph = 2*np.pi*np.cumsum(f)/S.SR
    stick = (np.sin(2*np.pi*55*t) > .3).astype(float)
    return fade(bp(np.sin(ph)*.5+noise(d)*.6, 700, 6000)*(.5+.5*stick), .01, .03)


def tape_rip(d=.28):
    t = tt(d)
    grain = bp(noise(d), 1500, 9000)*(.6+.4*np.sign(np.sin(2*np.pi*70*t)))
    return fade(grain*np.minimum(1, t/.02)*np.exp(-3*t), .002, .04)


def paper_crinkle(d):
    x = np.zeros(int(d*S.SR))
    for k in range(int(d*70)):
        at = S.RNG.uniform(0, d)
        s = int(at*S.SR); e = min(len(x), s+int(.008*S.SR))
        x[s:e] += S.RNG.uniform(.3, 1)*np.exp(-np.arange(e-s)/S.SR*600)
    return fade(bp(x*S.RNG.normal(size=len(x)), 1500, 9000)*1.4, .01, .05)


def paper_tear(d=.45):
    t = tt(d)
    return fade(bp(noise(d), 900, 7000)*(.7+.3*np.sin(2*np.pi*90*t))*np.minimum(1, t/.04)*np.exp(-2.5*t), .002, .05)


def slap(d=.12):
    t = tt(d)
    return fade(bp(noise(d), 600, 5000)*np.exp(-60*t)+np.sin(2*np.pi*160*t)*np.exp(-50*t)*.5, .0005, .02)


def boing(d=.4):
    t = tt(d)
    f = 300+220*np.exp(-6*t)*np.sin(2*np.pi*14*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    return fade(np.sin(ph)*np.exp(-5*t)*.6, .002, .06)


def vibrate(d):
    t = tt(d)
    on = (((t % .9) < .5)).astype(float)
    buzz = np.sign(np.sin(2*np.pi*150*t))*.4+np.sin(2*np.pi*75*t)*.6
    return fade(lp(buzz, 900)*on*.6, .01, .05)


def ringtone(d):
    """Muffled original ringtone (inside the paper): short repeating up-down figure."""
    out = np.zeros(int(d*S.SR))
    notes = [76, 83, 79, 83]
    k = 0
    at = 0.
    while at < d:
        n = notes[k % 4]
        tone = pluck(midi(n), .22, 1.)
        s = int(at*S.SR)
        out[s:s+len(tone)] += tone[:max(0, len(out)-s)]
        at += .15 if k % 4 != 3 else .45
        k += 1
    return lp(out, 1500)*1.6


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, tape_squeal(.12), DURATION-.12, .3, .1, 'tape yanked off the roll (loops into the slap)', 'foley')
    add(fx, click_metal(.04, 2600), DURATION-.03, .25, .1, 'tape snaps', 'foley')
    add(fx, slap(), 0.0, .5, .1, 'tape slaps onto his nose', 'foley')
    add(fx, boing(.35), 0.01, .35, .1, 'comic sting on the slap', 'foley')
    add(fx, fade(hp(noise(.5), 5000)*np.exp(-7*tt(.5)), .001, .1), 0.0, .18, .2, 'cymbal splash sting', 'foley')
    add(fx, tape_rip(.3), .98, .35, .1, 'peeling the tape off his nose', 'foley')
    add(fx, thump(.15, 200, .4), 1.50, .2, .1, 'tape roll set down', 'foley')
    add(fx, paper_crinkle(.9), T_FOLD, .25, .15, 'folding the paper up', 'foley')
    add(fx, pluck(midi(55), .5, .3), T_SHORT, .2, 0, 'sting: too short', 'foley')
    add(fx, paper_crinkle(1.3), T_PULL, .25, .15, 'paper stretching', 'foley')
    add(fx, paper_tear(.5), T_RIP-.05, .55, .1, 'paper rips', 'foley')
    add(fx, slap(.08), T_RIP+.18, .3, .1, 'scraps hit his face', 'foley')
    add(fx, paper_crinkle(.8), T_BALL, .4, .05, 'crumpling into a ball', 'foley')
    add(fx, whoosh(.4, 300, 2500), T_TOSS-.05, .3, -.3, 'ball tossed over the shoulder', 'foley')
    add(fx, thump(.2, 180, .6), T_TOSS+.95, .15, -.8, 'ball lands off-screen', 'foley')
    add(fx, thump(.18, 140, .3), T_GRAB, .2, .3, 'grabs the big roll', 'foley')
    add(fx, whoosh(.7, 200, 2200), T_THROW-.1, .45, .4, 'roll thrown, sheet unfurls', 'foley')
    add(fx, s_flap(.4), T_THROW+.3, .35, .4, 'sheet flaps', 'foley')
    add(fx, s_flap(.3), T_LAND-.05, .35, .2, 'sheet settles over the box', 'foley')
    add(fx, paper_crinkle(T_WRAP1-T_WRAP0), T_WRAP0, .45, .15, 'wrapping flurry', 'foley')
    for at in TAPE_HITS:
        add(fx, tape_rip(.22), at-.2, .35, .15, 'tape strip', 'foley')
        add(fx, pat(.07), at, .3, .15, 'tape pressed down', 'foley')
    add(fx, boing(), T_BOW, .4, .1, 'bow pops on', 'foley')
    add(fx, vibrate(T_TEAR-T_BUZZ), T_BUZZ, .45, .15, 'phone vibrates inside the gift', 'foley')
    add(fx, ringtone(T_MISSED-T_BUZZ), T_BUZZ, .35, .15, 'muffled ringtone inside the gift', 'foley')
    for i in range(5):
        add(fx, paper_crinkle(.1), T_SHAKE0+.3+i*.12, .5, .15, 'shaking the gift' if i == 0 else None, 'foley')
    add(fx, ringtone(.7)*1.8, T_SHAKE0+.2, .3, .15, 'ringtone louder while he shakes it', 'foley')
    for at in (T_PHOTO+.2, T_PHOTO+.38, T_PHOTO+.56, T_PHOTO+.74):
        add(fx, pat(.08), at, .3, .05, 'pats his empty pocket', 'foley')
    add(fx, paper_tear(.7), T_TEAR-.05, .7, .15, 'rips the gift open', 'foley')
    add(fx, paper_crinkle(.6), T_TEAR+.05, .35, .2, 'scraps fly', 'foley')
    t = tt(.5)
    wah = np.sin(2*np.pi*np.cumsum(330*np.exp(-1.2*t))/S.SR)*np.exp(-2*t)*.5
    add(fx, fade(wah, .005, .08), T_MISSED, .25, .15, 'call ends: missed', 'foley')
    add(fx, thump(.15, 200, .4), T_PICK+.05, .15, .1, 'picks the tape up again', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    room = lp(S.RNG.normal(size=S.N), 350)
    for ch in (0, 1):
        amb[:, ch] += room*.03
    S.CUES.append(dict(time=0, duration=S.DUR, name='warm room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/120
    chords = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]

    def section(t0, t1, gain):
        bar = beat*4
        b = 0
        while t0+b*bar < t1:
            c = chords[b % 4]
            bt = t0+b*bar
            add(mus, pad([midi(n) for n in c], min(bar, t1-bt)+.2), bt, .6*gain, 0)
            add(mus, pluck(midi(c[0]-12), 1.2, .4), bt, .45*gain, -.1)
            for i, idx in enumerate([0, 1, 2, 1, 2, 1, 0, 2]):
                at = bt+i*beat/2
                if at < t1:
                    add(mus, pluck(midi(c[idx]+12), .8, 1.), at, (.2 if i % 2 == 0 else .13)*gain, .3*(1 if i % 2 else -1))
                    add(mus, fade(hp(noise(.06), 6000)*np.exp(-40*tt(.06)), .001, .02), at, .05*gain, .4)
            b += 1
    section(0.0, T_BUZZ, 1.)
    # buzz: the band stops, a low tension note
    t = tt(T_TEAR-T_BUZZ)
    drone = np.sin(2*np.pi*midi(43)*t)*np.minimum(1, t/.1)*np.minimum(1, (T_TEAR-T_BUZZ-t)/.2)
    add(mus, lp(drone, 400)*.08, T_BUZZ, 1., 0)
    # sad two notes on the missed call, then a pickup that lands on the loop's first beat
    add(mus, pluck(midi(67), .7, .5), T_MISSED+.1, .16, 0)
    add(mus, pluck(midi(63), 1.0, .5), T_MISSED+.45, .16, 0)
    for i, n in enumerate((67, 69, 71)):
        add(mus, pluck(midi(n), .5, 1.), DURATION-.75+i*.25, .16, .2)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: bright plucks and a shaker in C, stops dead on the buzz, two sad notes, pickup back into the loop', layer='music'))
    return mus


def build_audio(out_dir):
    """Render the episode soundtrack into out_dir; returns (mix path, lufs, true peak)."""
    S.reset(DURATION, 20261216)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    return S.master(fx, amb, mus, out_dir)
