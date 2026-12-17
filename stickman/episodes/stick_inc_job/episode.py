"""Эпизод «Stick Inc. #3» (работа): Stick жарит бургеры, чтобы отдать долг $1,100.

Hook (frame 0): close-up — Stick in a paper cap, spatula up over a flaming grill, a patty in mid-air, Oink on the
counter shaking its head. "DAY 1." Counter -$1,100.
Flip 1: the patty sticks to the ceiling (planted detail). Flip 2: lands in the bun — "PERFECT.", coin into Oink.
Rush: order tickets pile up, he juggles three patties, coins fly into Oink (-$1,060). The grill overheats, he throws
soda on the grease fire — fireball ("OOPS."), soot, burnt grill. The boss's hand (the banker's cufflink) brings
"PAYCHECK $40" and flips it: "GRILL -$500" (-$1,560), Oink faints, "FIRED.", the hand takes his burnt cap.
Punchline: the ceiling patty falls on his head; he takes a bite — "PERFECT." CTA: like = +$1, NEXT: THE SIDE HUSTLE,
camera returns to the grill (loop). Hidden shell: on the floor under the counter. Stick's voice: wordless sounds only.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import Painter, clamp, ease, mix, font, WHITE, GOLD
from poses import point
from actor import UPPER, FORE
from performance import sample
from typography import draw_titles as _draw_titles
from stage import keyed, K, finish_state, draw_actor, shell, clamp_camera


FPS = 60
F = -1
GROUND = 816
CEIL = 150
COUNTER = (40, 652, 336, 816)
GRILL = (160, 310)                 # grill plate x-range on the counter
GY = 640                           # grill plate top
GX = 235
OINK = (452, 621)
REG = (410, 652, 530, 816)          # cash-register stand behind Stick (Oink sits on it)
PINK, PINK_D = '#f6a9b8', '#d9788d'
GOLD_C, GOLD_D, GOLD_L = '#f4bd35', '#b8860b', '#ffe58a'
INK = '#23232b'
RED = '#e0453a'
SUIT, SUIT_D = '#2f3442', '#1f232d'
PATTY, PATTY_D = '#7a4a2a', '#4e2c16'
BUN, BUN_D = '#e9b46a', '#b9813c'
STUCK = (214, CEIL+8)              # where patty #1 sticks on the ceiling

T_FLIP1, T_SPLAT = 1.4, 1.72
T_FLIP2, T_CATCH, T_PERFECT = 2.7, 3.08, 3.2
T_PAY1 = 3.75
T_RUSH = 4.3
TICKETS = (4.3, 4.62, 4.88, 5.1, 5.3, 5.48, 5.64)
JUG0, JUG1 = 4.7, 6.7
PAYS = (5.25, 5.85, 6.45)
T_HOT, T_SODA, T_THROW, T_BOOM = 6.8, 7.1, 7.38, 7.5
T_CLEAR = 8.1
T_PAYCHECK, T_FLIPBILL, T_FAINT = 8.9, 9.35, 9.65
T_FIRED, T_CAP = 10.2, 10.6
T_FALL, T_PLOP, T_BITE, T_PERFECT2 = 11.35, 11.55, 11.95, 12.0
T_CTA = 12.6
T_THUMB, T_COIN, T_PRESS, T_NEXT, T_YANK = T_CTA+.65, T_CTA+.85, T_CTA+1.5, T_CTA+1.85, T_CTA+2.6
DURATION = T_CTA+3.2

FA = ((360, 816), (384, 816))
H = (372, 672)
REST = ((392, 662), (360, 666))
UP = (300, 548)                    # spatula hand after a flick
DOWN = (290, 606)                  # spatula hand under a patty
BUNH = (336, 596)                  # far hand holding the bun
OFF_R = (200, 672)


def frame0_pose():
    return KF(H, -96, (298, 566), (338, 612), FA, -8)


def keys():
    k = [(0.0, frame0_pose())]
    t, up = .3, True
    while t < T_FLIP1-.15:
        k.append((t, KF(H, -95 if up else -97, (298, 560 if up else 570), (338, 612), FA, -6 if up else -10)))
        t += .3
        up = not up
    k += [
        (T_FLIP1-.1, KF(H, -100, DOWN, (338, 612), FA, -12)),
        (T_FLIP1, KF(H, -94, UP, (338, 608), FA, 6)),
        (T_SPLAT, KF(H, -88, (320, 560), (350, 600), FA, 26)),                   # looks up at the ceiling
        (2.05, KF(H, -88, (320, 562), (350, 600), FA, 26)),
        (2.25, KF(H, -90, (330, 590), (412, 590), FA, 2)),                        # shrug
        (2.5, KF(H, -100, DOWN, BUNH, FA, -10)),
        (T_FLIP2, KF(H, -94, UP, BUNH, FA, 8)),
        (T_CATCH, KF(H, -92, (318, 600), (330, 584), FA, 14)),
        (T_PERFECT+.1, KF(H, -88, (318, 600), (352, 520), FA, 12)),             # raises the burger
        (3.6, KF(H, -88, (318, 600), (352, 522), FA, 10)),
        (3.9, KF(H, -94, REST[0], REST[1], FA, 0)),
        (T_RUSH, KF(H, -94, REST[0], REST[1], FA, 4)),
        (4.55, KF(H, -100, DOWN, (338, 604), FA, -10)),
    ]
    t, s = JUG0, 0
    while t < JUG1:                                   # juggling three patties
        k.append((t, KF(H, -97 if s % 2 else -94, UP if s % 2 else DOWN, (345, 566) if s % 2 else (334, 604), FA,
                        8 if s % 2 else -6)))
        t += .2
        s += 1
    k += [
        (T_HOT, KF((376, 676), -86, (330, 470), (350, 466), FA, 8)),             # flames! arms up
        (T_SODA, KF(H, -92, (334, 600), (350, 470), FA, 2)),
        (T_THROW-.05, KF(H, -86, (420, 590), (350, 480), FA, 4)),                 # wind up
        (T_THROW, KF(H, -112, (250, 572), (352, 520), FA, -8)),                   # splash
        (T_BOOM+.08, KF((396, 676), -74, (364, 496), (412, 486), ((384, 816), (408, 816)), 12)),   # blown back
        (T_BOOM+.4, KF((392, 672), -84, (372, 640), (394, 644), ((380, 816), (404, 816)), 2)),
        (T_CLEAR+.5, KF((392, 672), -88, (372, 650), (394, 652), ((380, 816), (404, 816)), 0)),
        (T_PAYCHECK+.1, KF(H, -96, (320, 600), (360, 640), FA, -8)),             # reaches for the paycheck
        (T_FLIPBILL-.05, KF(H, -96, (318, 598), (360, 640), FA, -8)),
        (T_FLIPBILL+.1, KF((376, 674), -88, (344, 556), (362, 552), FA, 8)),      # shock
        (9.9, KF(H, -100, (360, 700), (378, 704), FA, -18)),                     # slump
        (T_FIRED+.1, KF(H, -100, (360, 700), (378, 704), FA, -14)),
        (T_CAP-.05, KF(H, -96, (360, 700), (378, 704), FA, -6)),
        (T_CAP+.1, KF((376, 676), -88, (344, 520), (360, 516), FA, 8)),          # grabs at his head
        (11.1, KF(H, -100, (360, 700), (378, 704), FA, -18)),
        (T_PLOP-.02, KF(H, -100, (360, 700), (378, 704), FA, -16)),
        (T_PLOP+.08, KF((372, 686), -98, (356, 706), (374, 710), FA, -24)),       # squashed by the patty
        (11.88, KF(H, -92, (352, 500), (376, 704), FA, -2)),                       # takes it off his head
        (T_BITE, KF(H, -90, (340, 532), (378, 702), FA, 6)),                      # bite
        (12.4, KF(H, -88, (342, 540), (390, 600), FA, 10)),
        (T_CTA+.15, KF(H, -88, (342, 540), (390, 600), FA, 10)),
        (T_CTA+.2, KF(OFF_R, -92, (228, 662), (196, 666), ((196, 816), (220, 816)), -2)),   # off camera
        (T_YANK, KF(OFF_R, -92, (228, 662), (196, 666), ((196, 816), (220, 816)), -4)),
        (T_YANK+.35, KF(H, -96, (300, 572), (338, 612), FA, -8)),
        (DURATION, frame0_pose()),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (.6, 'grin'), (T_SPLAT, 'shock'), (2.25, 'smug'), (T_FLIP2, 'neutral'), (T_CATCH, 'grin'),
        (3.9, 'happy'), (T_RUSH, 'neutral'), (5.2, 'grin'), (T_HOT, 'shock'), (T_THROW, 'angry'), (T_BOOM, 'shock'),
        (T_CLEAR, 'tired'), (T_PAYCHECK, 'happy'), (T_FLIPBILL, 'shock'), (9.9, 'sad'), (T_CAP, 'shock'),
        (11.0, 'sad'), (T_PLOP, 'shock'), (11.8, 'neutral'), (T_BITE+.1, 'happy'), (T_PERFECT2+.1, 'grin'),
        (T_CTA+.2, 'neutral'), (T_YANK+.1, 'grin'), (DURATION-.3, 'shock')]
LOOK = [(0, (-1, .5)), (.7, (-1, -.6)), (T_FLIP1, (0, -1)), (2.25, (-1, 0)), (T_FLIP2, (0, -1)), (T_CATCH, (1, -.6)),
        (3.9, (-1, .3)), (T_RUSH, (-1, -.6)), (JUG0, (0, -1)), (T_HOT, (-1, -.2)), (T_BOOM, (-1, 0)),
        (T_CLEAR, (1, .2)), (T_PAYCHECK, (-1, .3)), (9.9, (-1, .8)), (T_FIRED, (-1, .1)), (T_CAP, (0, -1)),
        (11.0, (-1, .8)), (T_PLOP, (0, -1)), (11.8, (-1, -.3)), (T_BITE, (1, 0)), (T_CTA+.2, (-1, .3)),
        (T_YANK+.2, (-1, .5))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), F)
    s['t'] = t if .25 < t < DURATION-.4 else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    return s


def KF(hip, torso, hand, far, feet=FA, head=0):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, F)


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


def rot_pts(pts, cx, cy, ang):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx+(x-cx)*ca-(y-cy)*sa, cy+(x-cx)*sa+(y-cy)*ca) for x, y in pts]


def ell(cx, cy, rx, ry, ang=0., n=28):
    pts = [(cx+rx*math.cos(2*math.pi*k/n), cy+ry*math.sin(2*math.pi*k/n)) for k in range(n)]
    return rot_pts(pts, cx, cy, ang) if ang else pts


def world_text(p, xy, text, size, fill=(40, 40, 46, 255)):
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale*p.zoom))), anchor='mm', fill=fill)


def bump_(t, at, w):
    q = (t-at)/w
    return math.sin(math.pi*q) if 0 < q < 1 else 0.


def face_at(s, fw, up):
    """Same face frame as stage.draw_face: fw forward, up along the neck."""
    hx, hy = s['head']
    sx, sy = s['shoulder']
    d = math.hypot(hx-sx, hy-sy) or 1.
    ux, uy = (hx-sx)/d, (hy-sy)/d
    f = 1 if s.get('facing', 1) >= 0 else -1
    fx, fy = -uy*f, ux*f
    if fx*f < 0:
        fx, fy = -fx, -fy
    return hx+fx*fw+ux*up, hy+fy*fw+uy*up


def oink(p, x, y, ang=0., mood='calm', t=0., s=1., mx=-1.):
    """Piggy bank. (x, y) = body centre, ang = rotation (180 = upside down)."""
    def tr(dx, dy):
        a = math.radians(ang)
        dx *= mx
        return x+(dx*math.cos(a)-dy*math.sin(a))*s, y+(dx*math.sin(a)+dy*math.cos(a))*s
    shake = 7*math.sin(t*34) if mood == 'shake' else 0.
    for lx in (-16, -6, 8, 18):
        p.poly([tr(lx-4, 12), tr(lx+4, 12), tr(lx+4, 22), tr(lx-4, 22)], PINK_D)
    body = [tr(26*math.cos(2*math.pi*k/30), 19*math.sin(2*math.pi*k/30)) for k in range(30)]
    p.poly(body, PINK, stroke=PINK_D, width=1.6)
    p.poly([tr(-6, -21), tr(8, -21), tr(8, -17), tr(-6, -17)], INK)               # coin slot
    hx = 27+shake                                                                  # snout on the right (faces Stick)

    def circ(dx, dy, r, c, **kw):
        p.poly(ell(*tr(dx, dy), r*s, r*s, n=16), c, **kw)
    p.poly([tr(hx+2, -8), tr(hx+9, -6), tr(hx+9, 6), tr(hx+2, 8)], '#f48ea4', stroke=PINK_D, width=1.2)
    for ny in (-3, 3):
        circ(hx+5.5, ny, 1.7, PINK_D)
    p.poly([tr(12+shake, -17), tr(4+shake, -27), tr(1+shake, -15)], '#f48ea4', stroke=PINK_D, width=1.2)   # ear
    p.line([tr(-26, -2), tr(-31, -6), tr(-30, 2), tr(-34, 0)], PINK_D, 1.6)       # tail
    ex, ey = 15+shake, -6
    if mood == 'faint':
        for d in (-1, 1):
            p.line([tr(ex-3, ey-3*d), tr(ex+3, ey+3*d)], INK, 1.8)
    else:
        r = 6.2 if mood in ('wide', 'shake') else 4.4 if mood == 'hope' else 3.2
        circ(ex, ey, r, WHITE, stroke=INK, width=1.2)
        circ(ex+1.5, ey+.5, 1.5 if mood in ('wide', 'shake') else 1.7, INK)
        if mood in ('wide', 'shake'):
            p.line([tr(ex+6, ey-10), tr(ex-3, ey-12)], INK, 1.8)              # raised brow
            circ(hx+3, 11, 2.6, INK)                                          # gasping mouth
        if mood == 'hope':
            circ(ex+.8, ey-1.9, .8, WHITE)
    if mood in ('shake', 'wide'):
        yy = 8*((t*1.7) % 1)
        circ(-4, -24+yy, 3.2, '#7cc4ef')
        circ(30, -18+yy*.7, 2.6, '#7cc4ef')
    if mood == 'shake':                                                       # "no-no-no" motion arcs
        p.line([tr(4, -32), tr(16, -40), tr(28, -32)], INK, 3)
        p.line([tr(42, -18), tr(51, -6), tr(42, 6)], INK, 3)


def oink_front(p, x, y, mood='hope', t=0., s=1.4):
    """Oink facing the camera (CTA)."""
    for lx in (-14, 14):
        p.rect((x+(lx-5)*s, y+14*s, x+(lx+5)*s, y+26*s), PINK_D, radius=2)
    p.poly(ell(x, y, 27*s, 23*s), PINK, stroke=PINK_D, width=1.8)
    for d in (-1, 1):
        p.poly([(x+d*14*s, y-17*s), (x+d*25*s, y-31*s), (x+d*25*s, y-12*s)], '#f48ea4', stroke=PINK_D, width=1.3)
    p.rect((x-7*s, y-25*s, x+7*s, y-21*s), INK, radius=1)                           # coin slot on top
    p.poly(ell(x, y+5*s, 10*s, 7.5*s), '#f48ea4', stroke=PINK_D, width=1.3)
    for d in (-1, 1):
        p.poly(ell(x+d*3.6*s, y+5*s, 1.8*s, 2.6*s, n=12), PINK_D)
    for d in (-1, 1):
        ex, ey = x+d*10*s, y-7*s
        r = 5*s
        p.poly(ell(ex, ey, r, r, n=18), WHITE, stroke=INK, width=1.2)
        p.poly(ell(ex, ey+1*s, 2.6*s, 2.6*s, n=14), INK)
        p.poly(ell(ex-1*s, ey-1*s, 1*s, 1*s, n=10), WHITE)
    if mood == 'happy':
        p.line([(x-6*s, y+15*s), (x, y+18*s), (x+6*s, y+15*s)], INK, 1.8)


# ================================================================ props


def thumb_icon(p, x, y, r, on):
    p.ellipse((x-r, y-r, x+r, y+r), '#1e88e5' if on else '#ffffff', stroke='#1565c0', width=2)
    c = '#ffffff' if on else '#1565c0'
    k = r/34
    p.rect((x-18*k, y-2*k, x-9*k, y+18*k), c, radius=2)
    p.poly([(x-6*k, y-2*k), (x+2*k, y-20*k), (x+8*k, y-18*k), (x+6*k, y-4*k), (x+17*k, y-4*k), (x+18*k, y+2*k),
            (x+14*k, y+18*k), (x-6*k, y+18*k)], c)


def cursor(p, x, y, press):
    k = .85 if press else 1.
    pts = [(x, y), (x, y+30*k), (x+8*k, y+22*k), (x+14*k, y+34*k), (x+19*k, y+31*k), (x+13*k, y+20*k), (x+24*k, y+20*k)]
    p.poly(pts, '#ffffff', stroke='#23232b', width=2)


def cta(im, t):
    if t < T_CTA+.15 or t >= T_YANK+.3:
        return
    p = Painter(im)
    q = ease(clamp((t-(T_CTA+.15))/.15))*(1-ease(clamp((t-T_YANK)/.3)))
    lx, ly = 150, 372
    liked = t >= T_THUMB+.06
    rr = 34*(1+.2*bump_(t, T_THUMB, .25))*mix(.5, 1, q)
    thumb_icon(p, lx, ly, rr, liked)
    sub_on = t >= T_PRESS+.12
    press = T_PRESS <= t < T_PRESS+.12
    bx, by, bw, bh = 330, 372, 196*mix(.5, 1, q), 58*mix(.5, 1, q)
    p.rect((bx-bw/2, by-bh/2+(3 if press else 0), bx+bw/2, by+bh/2+(3 if press else 0)),
           '#5f6368' if sub_on else '#cc0000', radius=12)
    p.d.text(p.p((bx, by+(3 if press else 0))), 'SUBSCRIBED' if sub_on else 'SUBSCRIBE',
             font=font(max(1, round(24*p.scale*mix(.5, 1, q)))), anchor='mm', fill=(255, 255, 255, 255))
    gx, gy = bx+bw/2+30, by
    ring = 18*math.sin((t-T_PRESS)*28)*math.exp(-2.5*(t-T_PRESS)) if t >= T_PRESS else 0.
    bell = rot_pts([(gx-17, gy+12), (gx-14, gy-6), (gx-7, gy-17), (gx+7, gy-17), (gx+14, gy-6), (gx+17, gy+12)],
                   gx, gy-20, ring)
    p.poly(bell, '#f4bd35', stroke='#b8860b', width=2)
    p.ellipse((gx-5, gy+10, gx+5, gy+20), '#b8860b')
    if T_CTA+.3 <= t < T_PRESS+.5:
        if t < T_THUMB:
            k = ease(clamp((t-(T_CTA+.3))/(T_THUMB-T_CTA-.3)))
            cx, cy = mix(300, lx, k), mix(560, ly, k)
        elif t < T_PRESS-.25:
            k = ease(clamp((t-T_THUMB-.25)/(T_PRESS-T_THUMB-.5)))
            cx, cy = mix(lx, bx, k), ly
        else:
            cx, cy = bx, by
        cursor(p, cx, cy, abs(t-T_THUMB) < .08 or abs(t-T_PRESS) < .08)
    for at, (x, y) in ((T_THUMB, (lx, ly)), (T_PRESS, (bx, by))):
        if at <= t < at+.4:
            k = (t-at)/.4
            for i in range(8):
                a = i*math.pi/4
                r1, r2 = 50+30*k, 64+50*k
                p.line([(x+r1*math.cos(a), y+r1*math.sin(a)), (x+r2*math.cos(a), y+r2*math.sin(a))], '#f4bd35', 4, 1-k)


def coin_drop(p, t):
    if not T_COIN-.35 <= t < T_COIN+.05:
        return
    q = clamp((t-(T_COIN-.35))/.35)
    x, y = OINK[0], mix(OINK[1]-72, OINK[1]-34, q*q)
    p.poly(ell(x, y, 13, 13, n=20), '#f4bd35', stroke='#b8860b', width=2)
    world_text(p, (x, y), '$', 14, (150, 100, 10, 255))


# ================================================================ set




# ================================================================ Oink

def oink_state(t):
    x, y = OINK
    if t >= T_YANK+.35:
        return x, y, 0., 'shake'
    if t >= T_CTA:
        return x, y, 0., 'front'
    if t >= T_FAINT:
        q = ease(clamp((t-T_FAINT)/.25))
        return x-4*q, y+4*q, mix(0, -180, q), 'faint'
    mood, hop = 'calm', 0.
    if t < T_FLIP1+.1:
        mood = 'shake'
    elif T_SPLAT <= t < T_SPLAT+.6:
        mood = 'wide'
    elif T_RUSH <= t < T_HOT:
        mood = 'calm'
    elif T_HOT <= t < T_BOOM:
        mood = 'shake'
    elif T_BOOM <= t:
        mood = 'wide'
    for at in (T_PAY1,)+PAYS:
        if at <= t < at+.45:
            mood, hop = 'hope', -12*bump_(t, at, .35)
    return x, y+hop, 0., mood


# ================================================================ money

MONEY = [(0, -1100), (T_PAY1, -1100), (T_PAY1+.2, -1090)]
_v = -1090
for _a in PAYS:
    MONEY += [(_a, _v), (_a+.2, _v+10)]
    _v += 10
MONEY += [(T_FLIPBILL, _v), (T_FLIPBILL+.3, _v-500), (T_COIN, _v-500), (T_COIN+.01, _v-499), (99, _v-499)]
COUNTER_END = _v-500


def money(t):
    for (a, x), (b, y) in zip(MONEY, MONEY[1:]):
        if a <= t < b:
            return round(mix(x, y, clamp((t-a)/(b-a)))) if b-a < .5 else x
    return MONEY[-1][1]


def fmt(v):
    return ('-$' if v < 0 else '$')+f'{abs(v):,}'


def hud(im, t):
    p = Painter(im)
    cta_on = T_CTA <= t < T_YANK+.3
    v = money(t)
    flash = T_FLIPBILL <= t < T_FLIPBILL+1.0 and int((t-T_FLIPBILL)/.15) % 2 == 0
    green = any(at <= t < at+.3 for at in (T_PAY1,)+PAYS)
    sc = 1.15 if flash else 1.06 if green else 1.
    if cta_on:
        sc = 1.25*(1+.12*bump_(t, T_COIN, .25))
    w, h = 262*sc, 40*sc
    cy = 262 if cta_on else 256
    x0, y0 = 270-w/2, cy-h/2
    bg = '#c62828' if flash else '#1f7a3a' if green else '#1d2a24'
    p.rect((x0, y0, x0+w, y0+h), bg, a=.85, radius=20*sc)
    col = (255, 255, 255, 255) if (flash or green) else ((255, 96, 84, 255) if v < 0 else (130, 236, 130, 255))
    p.d.text(p.p((x0+20*sc, cy)), fmt(v), font=font(round(22*sc*p.scale)), anchor='lm', fill=col)
    p.d.text(p.p((x0+w-18*sc, cy)), '/ $1,000,000', font=font(round(17*sc*p.scale)), anchor='rm',
             fill=(244, 189, 53, 255))
    pops = [(at, '+$10', (120, 230, 120)) for at in (T_PAY1,)+PAYS]
    pops += [(T_FLIPBILL, '-$500', (255, 70, 60)), (T_COIN, '+$1', (120, 230, 120))]
    for at, txt, c in pops:
        if at <= t < at+.5:
            k = (t-at)/.5
            p.d.text(p.p((x0+w-40, cy+30+16*k)), txt, font=font(round(30*p.scale)), anchor='mm',
                     fill=c+(round(255*(1-k)),))


# ================================================================ props

def patty(p, x, y, ang=0., s=1., flat=1., bite=False, col=None):
    c, d = col or (PATTY, PATTY_D)
    p.poly(ell(x, y, 17*s*flat, 6.5*s/flat, ang, n=20), c, stroke=d, width=1.6)
    for k in (-8, 0, 8):
        a = math.radians(ang)
        px, py = x+k*s*math.cos(a), y+k*s*math.sin(a)
        p.line([(px-2*s, py-1.5*s), (px+2*s, py-1.5*s)], '#3a2010', 1.4, .7)
    if bite:
        p.poly(ell(x-15*s, y-2*s, 7*s, 6*s, n=14), '#f3e7d2')


def burger(p, x, y, s=1.):
    p.poly([(x-20*s, y+2*s), (x+20*s, y+2*s), (x+18*s, y+10*s), (x-18*s, y+10*s)], BUN, stroke=BUN_D, width=1.4)
    patty(p, x, y-2*s, 0, s*1.05)
    p.line([(x-19*s, y-7*s), (x-6*s, y-4*s), (x+6*s, y-8*s), (x+19*s, y-5*s)], '#6dbb4a', 3)
    top = [(x+20*s*math.cos(a), y-8*s-16*s*math.sin(a)) for a in np.linspace(0, math.pi, 14)]
    p.poly(top, BUN, stroke=BUN_D, width=1.4)
    for dx, dy in ((-8, -15), (2, -19), (10, -13)):
        p.ellipse((x+dx*s-1.5, y+dy*s-1, x+dx*s+1.5, y+dy*s+1), '#fff4d8')


def spatula_tip(s):
    hx, hy = s['hand']
    ex, ey = s.get('elbow', s['shoulder'])
    d = math.hypot(hx-ex, hy-ey) or 1.
    ux, uy = (hx-ex)/d, (hy-ey)/d
    return (hx+ux*46, hy+uy*46), (ux, uy)


def spatula(p, s):
    hx, hy = s['hand']
    (tx, ty), (ux, uy) = spatula_tip(s)
    p.line([(hx-ux*6, hy-uy*6), (hx+ux*20, hy+uy*20)], '#2b2b30', 5)
    nx, ny = -uy, ux
    blade = [(hx+ux*20+nx*10, hy+uy*20+ny*10), (tx+nx*11, ty+ny*11), (tx-nx*11, ty-ny*11),
             (hx+ux*20-nx*10, hy+uy*20-ny*10)]
    p.poly(blade, '#c9ced6', stroke='#7d838c', width=1.4)


def heat(t):
    if T_BOOM <= t < T_CTA+.2:
        return -1.
    if t < T_HOT or t >= T_CTA+.2:
        flare = .45*(1-clamp(t/.7)) if t < 1. else .45*clamp((t-(DURATION-.3))/.3) if t > T_CTA else 0.
        return .04+.08*(T_RUSH <= t < T_HOT)+flare
    return mix(.4, 1., ease(clamp((t-T_HOT)/.3)))


def flames(p, t):
    hv = heat(t)
    if hv < 0:
        return
    for i in range(8):
        x = GRILL[0]+8+i*(GRILL[1]-GRILL[0]-16)/7
        h = (26+14*math.sin(t*13+i*1.7)+8*math.sin(t*23+i))*(1+hv*9)
        w = 11+hv*8
        p.poly([(x-w, GY), (x+w*.2, GY-h*.6+6*math.sin(t*17+i)), (x, GY-h), (x+w, GY)], '#f0682a', a=.9)
        p.poly([(x-w*.55, GY), (x, GY-h*.6), (x+w*.55, GY)], '#ffd84a', a=.95)
    if hv > .5:
        p.glow(GX, GY-120, 200*hv, '#ffb347', .5)


def grill(p, t):
    burnt = T_BOOM <= t < T_CTA+.2
    x0, x1 = GRILL
    body = '#262628' if burnt else '#4a4d55'
    p.rect((x0, GY, x1, COUNTER[1]), body, stroke='#2a2c31', width=2)
    for k in range(8):
        xx = x0+8+k*(x1-x0-16)/7
        p.line([(xx, GY+1), (xx, COUNTER[1]-2)], '#1c1d21' if burnt else '#6a6e77', 2)
    if burnt:
        p.line([(x0+20, GY+2), (x0+50, GY+10), (x0+44, COUNTER[1])], '#555555', 2)
        for k in range(3):
            q = ((t*.8+k*.33) % 1)
            x = x0+30+k*40+8*math.sin(t*3+k)
            p.ellipse((x-10-12*q, GY-20-90*q-10, x+10+12*q, GY-20-90*q+10), '#8a8a8a', a=.45*(1-q))
    elif t < T_HOT or t >= T_CTA+.2:
        patty(p, x0+24, GY-4)                                      # two patties cooking on the grill
        if not (T_FLIP2-.3 <= t < T_CTA):
            patty(p, x1-26, GY-4)


def ticket_y(t, i):
    at = TICKETS[i]
    if t < at-.12:
        return None
    q = clamp((t-(at-.12))/.12)
    return mix(380, 476, q*q)+(4*math.sin((t-at)*40)*(1-clamp((t-at)/.15)) if t > at else 0)


def tickets(p, t):
    p.rect((40, 466, 336, 472), '#9aa1ab', stroke='#6c727b', width=1)           # rail
    if t >= T_CTA+.2:
        return
    for i in range(len(TICKETS)):
        y = ticket_y(t, i)
        if y is None:
            continue
        x = 62+i*40
        burnt = T_BOOM <= t
        p.rect((x-14, y-6, x+14, y+40), '#5a544c' if burnt else '#fffdf6', stroke='#b9b2a2', width=1)
        for k in range(3):
            p.line([(x-9, y+6+k*9), (x+(9 if k < 2 else 2), y+6+k*9)], '#9a948a', 1.5)
        p.line([(x-14, y-6), (x+14, y-6)], RED, 3)


def patty0_pos(t):
    """Patty #1: mid-air at frame 0, lands on the spatula, flies to the ceiling, sticks, falls on Stick's head."""
    if t < T_FLIP1-.12:
        q = t/(T_FLIP1-.12)
        return mix(296, 262, q), mix(452, 540, q*q), 300*q
    return None


def draw_patty0(p, t, s):
    if t >= T_YANK+.35:                                          # loop: the patty is back in mid-air (frame 0)
        q = clamp((t-(T_YANK+.35))/(DURATION-T_YANK-.35))
        x, y, a = patty0_pos(0.)
        patty(p, x, y-60*(1-q), a)
        return
    pos = patty0_pos(t)
    if pos:
        patty(p, *pos)
        return
    if t < T_FLIP1:
        (tx, ty), _ = spatula_tip(s)
        patty(p, tx, ty-6)
        return
    if t < T_SPLAT:
        q = ease(clamp((t-T_FLIP1)/(T_SPLAT-T_FLIP1)))
        patty(p, mix(262, STUCK[0], q), mix(540, STUCK[1], q), 720*q)
        return
    if t < T_FALL:
        wob = .1*math.sin(t*20)*clamp((T_SPLAT+.4-t)/.4) if t < T_SPLAT+.4 else 0.
        patty(p, STUCK[0], STUCK[1], 0, 1.15, 1.25+wob)
        if T_FALL-.25 <= t:                                       # drips, about to fall
            p.ellipse((STUCK[0]-3, STUCK[1]+8, STUCK[0]+3, STUCK[1]+16), PATTY_D)
        return
    if t < T_PLOP:
        q = clamp((t-T_FALL)/(T_PLOP-T_FALL))
        hx, hy = face_at(s, 4, 38)
        patty(p, mix(STUCK[0], hx, q), mix(STUCK[1], hy, q*q), 180*q)
        return
    if t < 11.85:
        hx, hy = face_at(s, 4, 36)
        patty(p, hx, hy, 0, 1.1, 1.3)
        return
    if t < T_CTA:
        hx, hy = s['hand']
        patty(p, hx-6, hy-6, -20, 1.05, 1., bite=t >= T_BITE)


def flip2(p, t, s):
    if T_FLIP2-.3 <= t < T_FLIP2:
        (tx, ty), _ = spatula_tip(s)
        patty(p, tx, ty-6)
    elif T_FLIP2 <= t < T_CATCH:
        q = clamp((t-T_FLIP2)/(T_CATCH-T_FLIP2))
        bx, by = s['farhand']
        patty(p, mix(262, bx-6, q), mix(540, by-16, q)-90*math.sin(math.pi*q), 360*q)
    if 2.5 <= t < 3.95:
        bx, by = s['farhand']
        if t < T_CATCH:
            p.poly([(bx-26, by-8), (bx+14, by-8), (bx+12, by), (bx-24, by)], BUN, stroke=BUN_D, width=1.4)
        else:
            burger(p, bx-6, by-12, 1.05)
            if T_PERFECT <= t < T_PERFECT+.5:
                p.glow(bx-6, by-20, 50, '#fff3a0', .6)


def juggle(p, t):
    if not JUG0 <= t < JUG1:
        return
    for k in range(3):
        ph = (t-JUG0)*1.65+k/3
        f = ph % 1
        x = mix(238, 300, f) if int(ph) % 2 == 0 else mix(300, 238, f)
        y = 560-170*math.sin(math.pi*f)
        patty(p, x, y, 360*f+k*60)


def soda(p, t, s):
    if T_SODA <= t < T_THROW:
        hx, hy = s['hand']
        p.poly([(hx-10, hy-24), (hx+10, hy-24), (hx+8, hy+6), (hx-8, hy+6)], '#e53935', stroke='#a52623', width=1.4)
        p.rect((hx-9, hy-14, hx+9, hy-8), '#ffffff')
        p.line([(hx+2, hy-24), (hx+8, hy-40)], '#ffffff', 3)
    if T_THROW <= t < T_BOOM:
        q = clamp((t-T_THROW)/(T_BOOM-T_THROW))
        for k in range(9):
            x = mix(250, GX+(k-4)*12, q)
            y = mix(572, GY-10, q)-40*math.sin(math.pi*q)+k % 3*4
            p.ellipse((x-4, y-4, x+4, y+4), '#4fa3e0')


def fireball(p, t):
    if not T_BOOM <= t < T_BOOM+.55:
        return
    q = (t-T_BOOM)/.55
    r = 60+560*ease(min(1., q*3.))
    a = 1-q
    p.poly(ell(GX, GY-80, r, r*.9, n=40), '#f05a24', a=.85*a)
    p.poly(ell(GX, GY-80, r*.7, r*.62, n=36), '#ffb300', a=.9*a)
    p.poly(ell(GX, GY-80, r*.4, r*.36, n=30), '#fff3b0', a=.95*a)


def smoke(p, t):
    if not T_BOOM+.25 <= t < T_CLEAR+.7:
        return
    q = (t-T_BOOM-.25)/(T_CLEAR+.45-T_BOOM)
    for k in range(9):
        x = 120+k*36+14*math.sin(k*2.3+t)
        y = 560-80*q-k % 3*50
        r = 46+30*q
        p.ellipse((x-r, y-r*.8, x+r, y+r*.8), '#7d7d80', a=.75*(1-q))


def paper_cap(p, s, burnt=False):
    a, b, c = face_at(s, -30, 22), face_at(s, 28, 25), face_at(s, -6, 52)
    p.poly([a, b, c], '#4b433b' if burnt else '#ffffff', stroke='#6b6157' if burnt else '#c9c4ba', width=1.6)
    p.line([point(a, c, .25), point(b, c, .25)], '#3b2a20' if burnt else RED, 4)


def cap_now(p, t, s):
    burnt = T_BOOM <= t < T_CTA+.2
    if t < T_CAP or t >= T_CTA+.2:
        paper_cap(p, s, burnt)


def soot(p, t, s):
    if not T_BOOM+.05 <= t < T_CTA+.2:
        return
    for fw, up, rx, ry in ((2, -14, 5, 3), (-14, 8, 6, 3.5), (28, 14, 4, 2.5)):
        x, y = face_at(s, fw, up)
        p.ellipse((x-rx, y-ry, x+rx, y+ry), '#3a3a3c', a=.45)
    if t < T_CLEAR+.6:
        for k in range(3):
            q = ((t*1.3+k*.33) % 1)
            x, y = face_at(s, -10+k*14, 40+60*q)
            p.ellipse((x-6-6*q, y-6-6*q, x+6+6*q, y+6+6*q), '#9a9a9a', a=.5*(1-q))


def coin_fly(p, t):
    for at in (T_PAY1,)+PAYS:
        if at-.35 <= t < at:
            q = (t-(at-.35))/.35
            x = mix(500, OINK[0], q)
            y = mix(470, OINK[1]-30, q)-120*math.sin(math.pi*q)
            p.poly(ell(x, y, 11, 11, n=18), GOLD_C, stroke=GOLD_D, width=2)
            world_text(p, (x, y), '$', 12, (150, 100, 10, 255))


@lru_cache(maxsize=8)
def paper_sprite(px_w, kind):
    w, h = px_w, round(px_w*.7)
    im = Image.new('RGBA', (w, h))
    p = Painter(im)
    p.scale = 1
    p.d.rectangle((0, 0, w-1, h-1), fill=(252, 252, 248, 255), outline=(150, 150, 160, 255), width=max(1, round(w*.02)))
    if kind == 'pay':
        p.d.text((w/2, h*.24), 'PAYCHECK', font=font(round(h*.16)), anchor='mm', fill=(40, 40, 46, 255))
        p.d.text((w/2, h*.6), '$40', font=font(round(h*.36)), anchor='mm', fill=(46, 140, 70, 255))
    else:
        p.d.text((w/2, h*.24), 'GRILL', font=font(round(h*.18)), anchor='mm', fill=(40, 40, 46, 255))
        p.d.text((w/2, h*.6), '-$500', font=font(round(h*.36)), anchor='mm', fill=(214, 52, 46, 255))
    return im


def paper(p, im, cx, cy, wid, kind, sx=1.):
    wpx = max(6, round(wid*p.scale*p.zoom))
    spr = paper_sprite(wpx, kind)
    if sx < .999:
        spr = spr.resize((max(1, round(spr.width*sx)), spr.height))
    px, py = p.p((cx, cy))
    im.paste(spr, (round(px-spr.width/2), round(py-spr.height/2)), spr)


def boss_pos(t, s):
    """Boss hand fingertip (x, y), item — or None."""
    if T_PAYCHECK-.2 <= t < T_FIRED:
        q = ease(clamp((t-(T_PAYCHECK-.2))/.2))
        return (mix(-80, 236, q), 590+3*math.sin(t*3)), 'paper'
    if T_FIRED <= t < T_CAP:
        return (236, 590), 'point'
    if T_CAP <= t < 11.15:
        hx, hy = face_at(s, -6, 40)
        if t < T_CAP+.12:
            q = ease((t-T_CAP)/.12)
            return (mix(236, hx-4, q), mix(590, hy, q)), 'point'
        q = ease(clamp((t-T_CAP-.12)/.43))
        return (mix(hx-4, -120, q), mix(hy, 380, q)), 'cap'
    return None


def boss(p, im, t, s):
    bp_ = boss_pos(t, s)
    if bp_ is None:
        return
    (x, y), item = bp_
    if item == 'paper':
        if t < T_FLIPBILL-.08:
            paper(p, im, x+30, y-40, 74, 'pay')
        elif t < T_FLIPBILL+.08:
            q = abs((t-T_FLIPBILL)/.08)
            paper(p, im, x+30, y-40, 74, 'pay' if t < T_FLIPBILL else 'grill', max(.05, q))
        else:
            paper(p, im, x+30, y-40, 74, 'grill')
    sx0, sy0 = x-300, y+60
    c0, c1, w0 = point((x, y), (sx0, sy0), .16), point((x, y), (sx0, sy0), .11), point((x, y), (sx0, sy0), .03)
    p.line([(sx0, sy0), c0], SUIT_D, 26, caps=True)
    p.line([(sx0, sy0), c0], SUIT, 21, caps=True)
    p.line([point(c0, c1, -.3), c1], '#ffffff', 14)
    p.ellipse((c0[0]+2, c0[1]-3, c0[0]+8, c0[1]+3), GOLD_C)                          # the banker's cufflink
    p.line([c1, w0], '#2a2a33', 15, caps=True)
    p.line([c1, w0], '#f7f7f4', 10, caps=True)
    p.ellipse((x-12, y-10, x+8, y+10), '#f7f7f4', stroke='#2a2a33', width=2)
    if item == 'point':
        p.line([(x+4, y-2), (x+26, y-14)], '#2a2a33', 8, caps=True)
        p.line([(x+4, y-2), (x+26, y-14)], '#f7f7f4', 5, caps=True)
    else:
        for k in range(3):
            p.line([(x+3, y-6+k*5), (x+10, y-6+k*5)], '#2a2a33', 1.5)
    if item == 'cap':
        a, b, c = (x-26, y-2), (x+24, y+2), (x-2, y-30)
        p.poly([a, b, c], '#4b433b', stroke='#6b6157', width=1.6)


def sweat(p, t, s):
    if not (JUG0 <= t < T_BOOM):
        return
    for k, (fw, up) in enumerate(((-24, 14), (-30, -6))):
        x, y = face_at(s, fw, up)
        yy = y+8*((t*1.3+k*.4) % 1)
        p.poly([(x, yy-8), (x+4, yy+2), (x, yy+5), (x-4, yy+2)], '#7cc4ef', stroke='#4a9ad0', width=1)


# ================================================================ set

def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#eef3f2')
    for y in range(160, GROUND, 34):                                   # wall tiles
        p.line([(-20, y), (560, y)], '#d3dedc', 1.5)
    for x in range(-20, 560, 34):
        p.line([(x, 160), (x, GROUND)], '#d3dedc', 1.5)
    p.rect((-20, -400, 560, CEIL), '#f6f3ec')                           # ceiling
    p.rect((-20, CEIL-8, 560, CEIL+6), '#d6cfbf')
    p.rect((160, CEIL+6, 300, CEIL+26), '#b9bec6', stroke='#8b9098', width=1.5)    # hood
    p.rect((10, 290, 150, 400), '#2d2d33', stroke='#8b6a3e', width=6)         # menu board
    p.d.text(p.p((80, 320)), 'MENU', font=font(round(14*p.scale*p.zoom)), anchor='mm', fill=(244, 189, 53, 255))
    p.d.text(p.p((80, 352)), 'BURGER', font=font(round(17*p.scale*p.zoom)), anchor='mm', fill=(255, 255, 255, 255))
    p.d.text(p.p((80, 380)), '$5', font=font(round(20*p.scale*p.zoom)), anchor='mm', fill=(244, 120, 60, 255))
    p.rect((-20, GROUND, 560, 980), '#c9b79c')
    for x in range(-20, 560, 48):
        p.line([(x, GROUND), (x-20, 980)], '#b6a387', 1.5)


def register(p):
    x0, y0, x1, y1 = REG
    p.rect((x0, y0+8, x1, y1), '#c84a3a', stroke='#8f2f24', width=2)
    p.rect((x0-6, y0-4, x1+6, y0+10), '#e2695a', stroke='#8f2f24', width=2)
    p.d.text(p.p(((x0+x1)/2, y0+60)), 'ORDER', font=font(round(15*p.scale*p.zoom)), anchor='mm', fill=(255, 240, 200, 255))


def counter(p):
    x0, y0, x1, y1 = COUNTER
    p.rect((x0, y0+8, x1, y1), '#b8bec6', stroke='#8b9098', width=2)
    for xx in range(x0+30, x1, 60):
        p.line([(xx, y0+20), (xx, y1-10)], '#a3a9b2', 2)
    p.rect((x0-8, y0-4, x1+8, y0+10), '#d5dae0', stroke='#8b9098', width=2)
    for xx in (150, 190, 230):
        p.ellipse((xx-6, y0+30, xx+6, y0+42), '#2a2c31')


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    pp = Painter(im, z, off)
    backdrop(pp)
    counter(pp)
    register(pp)
    shell(pp, 352, 842, 1.1)
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1223).normal(0, 1.1, (h, width, 1))
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.07*np.abs(xx)**2
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


C0 = (2.8, 362, 540)
CAM = [(0, C0), (.6, (2.8, 362, 540)), (1.0, (2.0, 330, 545)), (1.2, (2.0, 330, 545)), (T_FLIP1+.04, (1.6, 290, 420)), (2.3, (1.6, 290, 422)),
       (2.5, (2.6, 300, 560)), (T_CATCH, (2.6, 312, 560)), (T_PERFECT, (3.0, 330, 560)), (3.55, (3.0, 330, 560)),
       (3.62, (2.2, 400, 560)), (4.2, (2.2, 400, 560)), (T_RUSH+.05, (1.5, 300, 540)), (5.9, (1.55, 300, 545)),
       (6.5, (1.7, 300, 550)), (T_HOT, (1.45, 300, 470)), (T_BOOM, (1.45, 300, 490)), (T_CLEAR-.05, (1.45, 300, 490)),
       (T_CLEAR, (2.6, 370, 545)), (8.75, (2.6, 370, 545)), (T_PAYCHECK, (2.0, 300, 570)), (T_FLIPBILL, (2.4, 300, 560)),
       (T_FAINT-.05, (2.4, 300, 560)), (T_FAINT, (3.0, 450, 600)), (9.95, (3.0, 450, 600)),
       (10.05, (2.2, 320, 560)), (11.15, (2.2, 320, 560)), (11.25, (1.5, 300, 420)), (T_PLOP, (1.6, 310, 440)),
       (T_PLOP+.1, (2.8, 350, 545)), (T_CTA-.02, (2.9, 350, 545)),
       (T_CTA+.12, (3.0, 450, 565)), (T_YANK, (3.1, 450, 566)), (DURATION-.2, C0), (DURATION, C0)]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    sh = 0.
    for at, amp in ((T_SPLAT, 5.), (T_BOOM, 18.), (T_FLIPBILL, 5.), (T_FAINT+.25, 4.), (T_PLOP, 6.), (T_COIN, 3.))+\
            tuple((a, 3.) for a in TICKETS):
        if at <= t < at+.45:
            sh += amp*math.sin((t-at)*60)*(1-(t-at)/.45)
    return z, (x+sh, y+sh*.5)


def state(t):
    return hero(t)


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    zr = round(z, 3); cr = (round(c[0], 2), round(c[1], 2))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    im = static_layer(width, zr, *cr).copy()
    p = Painter(im, zr, off)
    s = hero(t)
    tickets(p, t)
    grill(p, t)
    flames(p, t)
    ox, oy, oa, om = oink_state(t)
    if om == 'front':
        oink_front(p, ox, oy-4*bump_(t, T_COIN, .25), 'happy' if t >= T_COIN else 'hope', t)
    else:
        oink(p, ox, oy, oa, om, t, 1.4)
    coin_fly(p, t)
    coin_drop(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#7a6a52', a=.3)
    draw_actor(im, s, zr, off, halo=(248, 250, 248), strength=.7)
    cap_now(p, t, s)
    soot(p, t, s)
    sweat(p, t, s)
    draw_patty0(p, t, s)
    flip2(p, t, s)
    juggle(p, t)
    if t < T_SODA or t >= T_YANK+.35:
        spatula(p, s)
    soda(p, t, s)
    boss(p, im, t, s)
    fireball(p, t)
    smoke(p, t)
    if T_BOOM <= t < T_BOOM+.1:
        p.rect((-20, -400, 560, 980), '#ffffff', a=.3*(1-(t-T_BOOM)/.1))
    im = im if im.mode == 'RGB' else im.convert('RGB')
    hud(im, t)
    cta(im, t)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=T_FLIP1-.05, hit=.05, lines=[(186, 28, [('STICK INC. #3', WHITE)], 0),
                                                     (124, 80, [('DAY ', WHITE), ('1.', GOLD)], 0)]),
    dict(start=T_PERFECT, end=3.9, hit=T_PERFECT+.05, lines=[(124, 72, [('PERFECT.', GOLD)], 0)]),
    dict(start=T_BOOM+.15, end=T_CLEAR+.5, hit=T_BOOM+.2, lines=[(124, 80, [('OOPS.', GOLD)], 0)]),
    dict(start=T_FIRED, end=11.2, hit=T_FIRED+.05, lines=[(124, 80, [('FIRED.', '#ff6054')], 0)]),
    dict(start=T_PERFECT2, end=T_CTA-.02, hit=T_PERFECT2+.05, lines=[(124, 72, [('PERFECT.', GOLD)], 0)]),
    dict(start=T_CTA+.1, end=T_YANK, hit=T_COIN, lines=[(150, 56, [('LIKE', GOLD), (' = +$1', WHITE)], 0),
                                                        (204, 28, [("FOR STICK'S MILLION", WHITE)], .05)]),
    dict(start=T_NEXT, end=T_YANK, hit=T_NEXT+.15, lines=[(470, 34, [('NEXT: ', WHITE), ('THE SIDE HUSTLE', GOLD)], 0)]),
    dict(start=DURATION-.45, end=DURATION+1, hit=DURATION+1, lines=[(186, 28, [('STICK INC. #3', WHITE)], 0),
                                                                    (124, 80, [('DAY ', WHITE), ('1.', GOLD)], 0)]),
]


KEYS = keys()


# ================================================================ sound

import sound as S  # noqa: E402
from sound import (tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, click_metal,  # noqa: E402
                   bell_ring)


def voice(d, f0, f1, vib=0., lo=200, hi=2400):
    t = tt(d)
    f = f0+(f1-f0)*t/d+vib*np.sin(2*np.pi*7*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k for k in range(1, 6))
    return fade(bp(v, lo, hi)*.5, .02, .06)


def flutter(d=1.):
    t = tt(d)
    return fade(bp(noise(d), 200, 900)*(.5+.5*np.sign(np.sin(2*np.pi*24*t)))*.5, .05, .2)


def rustle(d=.3):
    t = tt(d)
    return fade(bp(noise(d), 1500, 6000)*np.exp(-6*t)*.6, .005, .05)


def buzzer(d=.45):
    t = tt(d)
    return fade(np.sign(np.sin(2*np.pi*110*t))*.25+np.sign(np.sin(2*np.pi*116*t))*.25, .005, .05)


def kaching(fx, at, label):
    add(fx, click_metal(.05, 2000), at, .4, 0, label, 'foley')
    add(fx, bell_ring(.9, 2637), at+.06, .35, 0, None, 'foley')
    add(fx, bell_ring(.7, 3136), at+.1, .25, 0, None, 'foley')


def cha_down(fx, at, label):
    for i, n in enumerate((76, 72, 67)):
        add(fx, pluck(midi(n), .3, 1.), at+i*.07, .16, .2, label if i == 0 else None, 'foley')


def sizzle(d):
    t = tt(d)
    return bp(noise(d), 3000, 9000)*(.6+.4*np.abs(np.sin(2*np.pi*3.3*t)))*.5


def splat(d=.2):
    t = tt(d)
    return fade(bp(noise(d), 200, 1500)*np.exp(-18*t)+np.sin(2*np.pi*120*t)*np.exp(-25*t)*.6, .001, .04)


def roar(d, f0=200, f1=900):
    t = tt(d)
    return fade(bp(noise(d), f0, f1)*np.linspace(.3, 1, len(t)), .05, .05)


def munch(d=.25):
    t = tt(d)
    return fade(bp(noise(d), 1500, 6000)*(np.sin(2*np.pi*14*t) > .3)*np.exp(-4*t), .005, .03)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 70, .6), 0.0, .6, 0, 'hook sting on frame 0', 'foley')
    add(fx, pluck(midi(45), .5, .4), 0.0, .3, 0, 'hook sting: low pluck', 'foley')
    add(fx, roar(.4, 300, 1500), 0.0, .25, -.3, 'grill flames flare up', 'foley')
    add(fx, voice(.3, 600, 760, lo=400, hi=3500), .3, .18, -.2, 'Oink: worried squeak', 'voice')
    add(fx, whoosh(.3, 400, 3000), T_FLIP1, .4, 0, 'flip: patty flies up', 'foley')
    add(fx, splat(), T_SPLAT, .6, -.2, 'SPLAT: patty sticks to the ceiling', 'foley')
    add(fx, voice(.35, 320, 220), T_SPLAT+.15, .22, 0, 'Stick: puzzled hum (wordless)', 'voice')
    add(fx, whoosh(.25, 400, 2500), T_FLIP2, .35, 0, 'flip 2', 'foley')
    add(fx, thump(.12, 160, .2), T_CATCH, .35, .1, 'patty lands in the bun', 'foley')
    for i, n in enumerate((72, 76, 79, 84)):
        add(fx, pluck(midi(n), .6, 1.), T_PERFECT+i*.07, .14, 0, 'PERFECT arpeggio' if i == 0 else None, 'foley')
    add(fx, voice(.4, 220, 330), T_PERFECT, .2, 0, 'Stick: satisfied mmm (wordless)', 'voice')
    for at in (T_PAY1,)+PAYS:
        add(fx, bell_ring(.7, 2093), at, .35, .2, 'coin drops into Oink: +$10' if at == T_PAY1 else None, 'foley')
    for i, at in enumerate(TICKETS):
        add(fx, thump(.1, 200, .2), at, .5, -.4, 'order tickets slam onto the rail' if i == 0 else None, 'foley')
        add(fx, bell_ring(.9, 3136), at+.02, .25, -.4, None, 'foley')
    t = JUG0
    while t < JUG1:
        add(fx, whoosh(.15, 500, 2500), t, .18, .2*(-1)**int(t*5), 'juggling three patties' if t == JUG0 else None, 'foley')
        t += .2
    add(fx, roar(T_BOOM-T_HOT, 200, 1200), T_HOT, .55, -.2, 'grease fire roars up to the ceiling', 'foley')
    add(fx, voice(.3, 500, 700), T_HOT+.05, .26, 0, 'Stick: panicked yelp (wordless)', 'voice')
    add(fx, rustle(.2), T_SODA, .3, 0, 'grabs a soda cup', 'foley')
    add(fx, whoosh(.2, 600, 3000), T_THROW, .35, -.2, 'splashes soda on the grease fire', 'foley')
    add(fx, thump(.6, 45, .8), T_BOOM, 1.0, 0, 'BOOM: fireball', 'foley')
    add(fx, roar(.8, 100, 800), T_BOOM, .7, 0, None, 'foley')
    add(fx, voice(.18, 300, 240, lo=150, hi=1200), T_CLEAR+.1, .22, 0, 'Stick: cough (wordless)', 'voice')
    add(fx, voice(.18, 300, 240, lo=150, hi=1200), T_CLEAR+.35, .2, 0, None, 'voice')
    add(fx, rustle(.3), T_PAYCHECK-.15, .35, -.4, 'boss hand brings the paycheck', 'foley')
    add(fx, voice(.3, 260, 380), T_PAYCHECK+.1, .2, 0, 'Stick: hopeful ooh (wordless)', 'voice')
    add(fx, rustle(.15), T_FLIPBILL-.05, .4, -.3, 'paper flips over: GRILL -$500', 'foley')
    add(fx, buzzer(), T_FLIPBILL+.05, .32, 0, 'error buzzer: -$1,560', 'foley')
    add(fx, voice(.35, 420, 260), T_FLIPBILL+.1, .28, 0, 'Stick: shocked gasp (wordless)', 'voice')
    add(fx, whoosh(.3, 300, 1500), T_FAINT, .2, .2, 'Oink faints', 'foley')
    add(fx, thump(.2, 110, .3), T_FAINT+.25, .45, .2, 'thud: Oink on its back', 'foley')
    add(fx, thump(.25, 80, .6), T_FIRED, .45, 0, 'FIRED sting', 'foley')
    add(fx, pluck(midi(40), .8, .3), T_FIRED, .35, 0, None, 'foley')
    add(fx, whoosh(.3, 500, 2500), T_CAP, .35, -.3, 'boss snatches the burnt paper cap', 'foley')
    add(fx, voice(.5, 240, 160), 11.0, .2, 0, 'Stick: defeated sigh (wordless)', 'voice')
    add(fx, whoosh(.2, 800, 2000), T_FALL, .2, 0, 'the ceiling patty falls', 'foley')
    add(fx, splat(.25), T_PLOP, .7, 0, 'PLOP: patty lands on his head', 'foley')
    add(fx, munch(), T_BITE, .45, 0, 'munch: he bites the patty', 'foley')
    for i, n in enumerate((72, 76, 79, 84)):
        add(fx, pluck(midi(n), .6, 1.), T_PERFECT2+i*.07, .14, 0, 'PERFECT arpeggio (callback)' if i == 0 else None, 'foley')
    add(fx, voice(.45, 220, 330), T_PERFECT2+.05, .2, 0, 'Stick: happy mmm (wordless)', 'voice')
    add(fx, whoosh(.25, 600, 2500), T_CTA, .25, 0, 'cut to Oink: whoosh', 'foley')
    add(fx, voice(.3, 520, 700, lo=400, hi=3500), T_CTA+.2, .18, 0, 'Oink: hopeful squeak', 'voice')
    add(fx, click_metal(.05, 1500), T_THUMB, .5, -.2, 'LIKE click', 'foley')
    add(fx, pluck(midi(84), .3, 1.), T_THUMB+.02, .25, -.2, 'like pop', 'foley')
    add(fx, bell_ring(.9, 2093), T_COIN, .45, 0, 'CLINK: coin into Oink, counter -$1,560 -> -$1,559', 'foley')
    add(fx, click_metal(.05, 1500), T_PRESS, .5, .2, 'SUBSCRIBE click', 'foley')
    add(fx, bell_ring(1.0, 1568), T_PRESS+.05, .4, .2, 'notification bell rings', 'foley')
    add(fx, thump(.2, 90, .5), T_NEXT, .35, 0, 'NEXT: THE SIDE HUSTLE sting', 'foley')
    add(fx, whoosh(.4, 300, 2500), T_YANK, .4, -.3, 'camera whips back to the grill (loops into frame 0)', 'foley')
    add(fx, roar(.4, 300, 1500), DURATION-.4, .2, -.3, None, 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    room = lp(S.RNG.normal(size=S.N), 300)
    amb += (room*.02)[:, None]
    t = np.arange(S.N)/S.SR
    on = ((t < T_BOOM) | (t >= T_YANK)).astype(float)
    amb += (sizzle(S.DUR)[:S.N]*.05*on)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='kitchen room tone; grill sizzle until the fireball', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/128
    chords = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]
    t0, b = 0., 0
    while t0 < T_BOOM-.05:
        c = chords[b % 4]
        fast = t0 >= T_RUSH
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .42, 0)
        for i, idx in enumerate([0, 2, 1, 2, 0, 2, 1, 2] if fast else [0, 2, 1, 2]):
            at = t0+i*beat/(4 if fast else 2)
            if at < T_BOOM-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .12, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    for i, n in enumerate((52, 50, 47)):
        add(mus, pluck(midi(n), 1.2, .3), T_FLIPBILL+.2+i*.45, .35, 0)
    for i, n in enumerate((72, 76, 79, 84, 79, 84, 88, 84, 88, 91)):
        add(mus, pluck(midi(n), .5, 1.), T_CTA+.1+i*.16, .15, .2*(-1)**i)
    add(mus, pad([midi(n) for n in (60, 64, 67)], DURATION-T_CTA-.1), T_CTA+.1, .35, 0)
    S.CUES.append(dict(time=T_CTA+.1, duration=DURATION-T_CTA-.1, name='CTA jingle: bright arpeggio + warm pad', layer='music'))
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: upbeat kitchen groove that doubles its speed in '
                       'the rush, cut by the fireball; three falling notes on the bill; cheerful jingle on the '
                       'subscribe call', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261219)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
