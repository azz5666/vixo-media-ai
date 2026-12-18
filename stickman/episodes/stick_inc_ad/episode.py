"""Эпизод «Stick Inc. #5» (реклама): три рекламы Stick, каждая дороже и хуже.

Hook (frame 0): close-up — the wind rips a stack of "BURGERS $5" flyers out of Stick's hands. "THE AD." -$1,586.
Ad 1: flyers ($10) blow away. Ad 2: a balloon banner ($40) — tied to Oink, it lifts Oink into the sky; Stick catches
Oink, the balloons fly off. Ad 3: a giant BILLBOARD ($500, -$2,136) crashes down behind the stand — its arrow points
at the MEGA food truck; the crowd goes there, the truck owner gives a thumbs-up. A gust flips the arrow back, the crowd
runs to Stick — and the billboard falls flat on the stand ("AD BLOCKED.", -$300, -$2,436). The crowd leaves, Oink
faints, the truck owner gives another thumbs-up. CTA: like = +$1, NEXT: THE PARTNER, back to frame 0. Hidden shell: on the sidewalk.
Stick's voice: wordless sounds only.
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
STAND = (180, 652, 350, 816)
BOARD = (194, 516, 278, 574)       # Stick's price board on a post
OINK = (334, 621)
PINK, PINK_D = '#f6a9b8', '#d9788d'
GOLD_C, GOLD_D, GOLD_L = '#f4bd35', '#b8860b', '#ffe58a'
INK = '#23232b'
RED = '#e0453a'
SUIT, SUIT_D = '#2f3442', '#1f232d'
PATTY, PATTY_D = '#7a4a2a', '#4e2c16'
BUN, BUN_D = '#e9b46a', '#b9813c'
TRUCK_X = 176
SIGN = (146, 664, 236, 724)
BB = (104, 190, 436, 360)          # billboard face

FLIPS = [(0., 'stick', '$5'), (0., 'truck', '$4')]
T_FLY, T_PAY1 = -.25, .3
T_BAL, T_PAY2, T_TIE, T_LIFT, T_GRAB, T_GONE = 1.6, 1.8, 2.25, 2.4, 3.05, 3.25
T_BB, T_PAY3 = 4.0, 4.06
T_CROWD1, T_THUMB_O = 5.0, 5.6
T_GUST, T_TURN = 7.2, 7.55
T_TIP, T_CRASH, T_PAY4 = 9.0, 9.28, 9.34           # the billboard falls on the stand as the crowd arrives
T_LEAVE, T_FAINT, T_THUMB2 = 9.9, 10.1, 10.7
T_FREE, T_SHOW = 99., 99.                           # (beat removed)
CROWD = [(0., 2), (T_CROWD1, 0), (7.7, 1), (T_LEAVE, 0)]   # 0 truck, 1 stand, 2 walking by
T_CTA = 12.6
T_THUMB, T_COIN, T_PRESS, T_NEXT, T_YANK = T_CTA+.65, T_CTA+.85, T_CTA+1.5, T_CTA+1.85, T_CTA+2.6
DURATION = T_CTA+3.2

FA = ((384, 816), (408, 816))
H = (396, 672)
REST = ((380, 662), (348, 666))
OFF = (120, 672)
FLYH = ((338, 580), (356, 586))    # hands holding the flyers


def frame0_pose():
    return KF((398, 674), -96, (330, 568), (346, 574), FA, -2)


def keys():
    k = [(0.0, frame0_pose()),
         (T_FLY+.12, KF((400, 676), -84, (300, 520), (330, 500), FA, 10)),                # grabs after the flyers
         (.7, KF(H, -84, (304, 516), (332, 498), FA, 12)),
         (1.2, KF(H, -96, (354, 640), (376, 646), FA, -8)),
         (T_BAL, KF(H, -90, (350, 560), (372, 600), FA, 6)),                             # holds up the balloon string
         (T_PAY2+.3, KF(H, -90, (352, 556), (372, 600), FA, 8)),
         (T_TIE, KF(H, -104, (330, 616), (360, 640), FA, -12)),                           # ties it to Oink
         (T_LIFT+.1, KF(H, -88, (352, 600), (372, 610), FA, 18)),
         (T_GRAB-.12, KF((396, 690), -92, (340, 600), (360, 604), FA, 10)),
         (T_GRAB, KF((392, 610), -88, (338, 470), (352, 466), ((382, 756), (404, 752)), 18)),   # jumps for Oink
         (T_GRAB+.25, KF(H, -96, (340, 610), (360, 614), FA, 0)),
         (3.8, KF(H, -96, (354, 640), (376, 646), FA, -4)),
         (T_BB+.06, KF((398, 676), -86, (346, 556), (366, 552), FA, 8)),                  # flinch at the crash
         (4.6, KF(H, -88, (330, 470), (412, 480), FA, 14)),                               # ta-da!
         (T_CROWD1+.1, KF(H, -88, (330, 472), (412, 482), FA, 14)),
         (5.5, KF((398, 674), -88, (344, 556), (362, 552), FA, 4)),                       # shock: crowd leaves
         (6.6, KF(H, -100, (370, 700), (388, 704), FA, -16)),
         (T_GUST+.1, KF(H, -92, (350, 600), (372, 610), FA, 8)),
         (7.8, KF(H, -88, (330, 470), (412, 480), FA, 14)),                               # crowd comes!
         (8.6, KF(H, -88, (332, 474), (412, 484), FA, 12)),
         (T_TIP+.05, KF(H, -90, (350, 560), (372, 556), FA, 14)),                          # looks up: creak!
         (T_CRASH+.05, KF((404, 676), -82, (372, 520), (420, 516), ((392, 816), (416, 816)), 10)),   # blown back
         (9.9, KF((402, 674), -86, (370, 620), (412, 624), ((390, 816), (414, 816)), 2)),
         (11.0, KF((402, 676), -96, (372, 690), (392, 694), ((390, 816), (414, 816)), -10)),
         (12.2, KF((402, 678), -100, (374, 700), (394, 704), ((390, 816), (414, 816)), -16)),
         (T_CTA+.15, KF((402, 678), -100, (374, 700), (394, 704), ((390, 816), (414, 816)), -16)),
         (T_CTA+.2, KF(OFF, -92, (100, 662), (68, 666), ((108, 816), (132, 816)), -2)),
         (T_YANK+.27, KF(OFF, -92, (100, 662), (68, 666), ((108, 816), (132, 816)), -4)),
         (T_YANK+.3, KF((398, 674), -96, (330, 568), (346, 574), FA, -2)),
         (DURATION, frame0_pose())]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (.7, 'sad'), (T_BAL, 'grin'), (T_LIFT+.1, 'shock'), (T_GRAB+.25, 'tired'), (T_BB, 'shock'),
        (4.5, 'grin'), (5.4, 'shock'), (6.4, 'sad'), (T_GUST, 'neutral'), (7.7, 'happy'), (T_FREE, 'shock'),
        (T_TIP, 'shock'), (10.2, 'tired'), (11.0, 'sad'), (T_CTA+.2, 'neutral'),
        (T_YANK+.1, 'shock')]
LOOK = [(0, (-1, -.4)), (.7, (-1, -.8)), (T_BAL, (0, -1)), (T_TIE, (-1, .6)), (T_LIFT, (0, -1)), (T_GRAB+.25, (-1, .3)),
        (T_BB, (0, -1)), (4.5, (1, -.2)), (5.2, (-1, .1)), (6.6, (-1, .8)), (T_GUST, (0, -1)), (7.7, (-1, .6)),
        (T_TIP, (0, -1)), (9.9, (-1, .5)), (T_THUMB2, (-1, 0)), (11.0, (-1, .8)), (T_CTA+.2, (-1, .3)),
        (T_YANK+.1, (-1, -.4))]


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




# ================================================================ Oink

def oink_state(t):
    x, y = OINK
    if t >= T_YANK+.3:
        return x, y, 0., 'wide'
    if t >= T_CTA:
        return x, y, 0., 'front'
    if T_CRASH <= t:                                       # thrown clear of the crash onto the sidewalk
        q = ease(clamp((t-T_CRASH)/.35))
        if t >= T_FAINT:
            return 300, 752, -180., "faint"
        return mix(x, 300, q), mix(y, 752, q)-120*math.sin(math.pi*q), 360*q, "wide"
    if T_LIFT <= t < T_GRAB+.45:                           # lifted by the balloons
        if t < T_GRAB:
            q = ease(clamp((t-T_LIFT)/(T_GRAB-T_LIFT)))
            return x-10*q+6*math.sin(t*9), y-170*q, 12*math.sin(t*7), 'wide'
        q = ease(clamp((t-T_GRAB)/.45))
        return mix(x-10, x, q), mix(y-170, y, q), 0., 'wide'
    mood = 'calm'
    if t < 1.2:
        mood = 'wide'
    elif T_BB <= t < T_BB+.6 or T_CROWD1 <= t < 6.5 or T_FREE <= t:
        mood = 'wide'
    return x, y, 0., mood


# ================================================================ money

MONEY = [(0, -1586), (T_PAY1, -1586), (T_PAY1+.25, -1596), (T_PAY2, -1596), (T_PAY2+.25, -1636),
         (T_PAY3, -1636), (T_PAY3+.35, -2136), (T_PAY4, -2136), (T_PAY4+.3, -2436)]
COUNTER_END = -2436
MONEY += [(T_COIN, -2436), (T_COIN+.01, -2435), (99, -2435)]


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
    flash = any(at <= t < at+.6 and int((t-at)/.15) % 2 == 0 for at in (T_PAY1, T_PAY2, T_PAY3, T_PAY4))
    sc = 1.12 if flash else 1.
    if cta_on:
        sc = 1.25*(1+.12*bump_(t, T_COIN, .25))
    w, h = 262*sc, 40*sc
    cy = 262 if cta_on else 256
    x0, y0 = 270-w/2, cy-h/2
    bg = '#c62828' if flash else '#1d2a24'
    p.rect((x0, y0, x0+w, y0+h), bg, a=.85, radius=20*sc)
    col = (255, 255, 255, 255) if flash else ((255, 96, 84, 255) if v < 0 else (130, 236, 130, 255))
    p.d.text(p.p((x0+20*sc, cy)), fmt(v), font=font(round(22*sc*p.scale)), anchor='lm', fill=col)
    p.d.text(p.p((x0+w-18*sc, cy)), '/ $1,000,000', font=font(round(17*sc*p.scale)), anchor='rm',
             fill=(244, 189, 53, 255))
    for at, txt, c in ((T_PAY1, '-$10', (255, 96, 84)), (T_PAY2, '-$40', (255, 96, 84)),
                       (T_PAY3, '-$500', (255, 60, 50)), (T_PAY4, '-$300 STAND', (255, 60, 50)),
                       (T_COIN, '+$1', (120, 230, 120))):
        if at <= t < at+.7:
            k = (t-at)/.7
            p.d.text(p.p((x0+w-50, cy+30+16*k)), txt, font=font(round(32*p.scale)), anchor='mm',
                     fill=c+(round(255*(1-k)),))


def price(t, who):
    """(current text, previous text, flip progress 0..1) for a board."""
    cur, prev, at0 = None, None, -9.
    for at, w, txt in FLIPS:
        if w == who and t >= at:
            prev, cur, at0 = cur, txt, at
    if t >= T_YANK+.3 or (T_CTA+.2 <= t and who == 'stick'):
        return ('$5' if who == 'stick' else '$4'), None, 1.
    if T_CTA+.2 <= t:
        return '$4', None, 1.
    return cur, prev, clamp((t-at0)/.16)


@lru_cache(maxsize=64)
def board_sprite(px_w, px_h, text, red):
    im = Image.new('RGBA', (px_w, px_h))
    p = Painter(im)
    p.scale = 1
    p.d.rounded_rectangle((0, 0, px_w-1, px_h-1), radius=round(px_h*.12), fill=(255, 250, 232, 255),
                          outline=(120, 80, 40, 255), width=max(2, round(px_w*.03)))
    size = px_h*(.62 if len(text) <= 3 else .46 if len(text) <= 5 else .27)
    p.d.text((px_w/2, px_h*.53), text, font=font(round(size)), anchor='mm',
             fill=(214, 52, 46, 255) if red else (40, 120, 60, 255))
    return im


def draw_board(p, im, box, text, prev, q, red_words=('FREE!', 'SOLD OUT')):
    x0, y0, x1, y1 = box
    wpx = max(8, round((x1-x0)*p.scale*p.zoom))
    hpx = max(6, round((y1-y0)*p.scale*p.zoom))
    shown, sx = (text, 1.)
    if q < 1 and prev is not None:
        shown = prev if q < .5 else text
        sx = abs(1-2*q)
    spr = board_sprite(wpx, hpx, shown, shown in red_words)
    if sx < .999:
        spr = spr.resize((max(1, round(wpx*sx)), hpx))
    px, py = p.p(((x0+x1)/2, (y0+y1)/2))
    im.paste(spr, (round(px-spr.width/2), round(py-spr.height/2)), spr)
    if q < 1 and prev is not None:
        for k in range(6):
            a = k*math.pi/3
            r1, r2 = 40+40*q, 60+60*q
            cx, cy = (x0+x1)/2, (y0+y1)/2
            p.line([(cx+r1*math.cos(a), cy+r1*math.sin(a)*.6), (cx+r2*math.cos(a), cy+r2*math.sin(a)*.6)],
                   GOLD_C, 4, 1-q)


def truck_dx(t):
    return 0.


def truck(p, im, t):
    dx = truck_dx(t)
    x1 = TRUCK_X+dx
    x0 = x1-330
    body = (x0, 470, x1-70, 792)
    p.rect(body, '#f7f3ea', stroke='#9aa0a8', width=3, radius=10)
    p.rect((x0, 690, x1-70, 712), RED)
    p.rect((x1-72, 560, x1, 792), '#f7f3ea', stroke='#9aa0a8', width=3, radius=14)     # cab
    p.poly([(x1-64, 572), (x1-12, 572), (x1-4, 640), (x1-64, 640)], '#9fd0ee', stroke='#6f8fae', width=2)
    p.rect((x1-8, 700, x1+6, 740), '#ffe680', stroke='#9aa0a8', width=1.5)               # headlight
    p.rect((x0+60, 540, x1-110, 640), '#2d2d33', stroke='#8a8f97', width=3)              # serving window
    p.rect((x0+54, 640, x1-104, 654), '#c9ced6', stroke='#8a8f97', width=2)
    world_text(p, ((x0+x1-70)/2, 750), 'MEGA BURGER', 20, (200, 40, 40, 255))
    for wx in (x0+70, x1-60):
        p.ellipse((wx-34, 758, wx+34, 826), '#2a2a2e')
        p.ellipse((wx-14, 778, wx+14, 806), '#9aa0a8')


def truck_sign(p, im, t):
    dx = truck_dx(t)*1.5
    sx0, sy0, sx1, sy1 = SIGN
    txt, prev, q = price(t, 'truck')
    p.line([(sx0+dx+12, sy1), (sx0+dx-4, GROUND)], '#8a8f97', 5)
    p.line([(sx1+dx-12, sy1), (sx1+dx+4, GROUND)], '#8a8f97', 5)
    draw_board(p, im, (sx0+dx, sy0, sx1+dx, sy1), txt, prev, q, red_words=('$6',))
    world_text(p, ((sx0+sx1)/2+dx, sy0-12), 'MEGA', 14, (200, 40, 40, 255))


# ================================================================ set

def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#9fd6f2')
    p.rect((-20, 380, 560, GROUND), '#bfe6f7')
    p.ellipse((400, 40, 520, 160), '#ffe680')
    p.rect((-20, 430, 120, 720), '#f2c89a', stroke='#d9a978', width=2)
    p.poly([(-30, 430), (50, 360), (130, 430)], '#c9604c')
    p.rect((400, 470, 560, 720), '#cfe0b8', stroke='#a9bf8c', width=2)
    p.poly([(390, 470), (480, 400), (570, 470)], '#7b8fa6')
    p.rect((440, 520, 490, 580), '#bfe4f4', stroke='#a9bf8c', width=3)
    p.rect((-20, 742, 560, GROUND), '#8ccf6a')
    p.rect((-20, GROUND, 560, 980), '#d9d3c7')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#c4bdb0', 1.5)


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    pp = Painter(im, z, off)
    backdrop(pp)
    shell(pp, 372, 846, 1.3)
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1224).normal(0, 1.1, (h, width, 1))
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.07*np.abs(xx)**2
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


def crashed(t):
    return T_CRASH <= t < T_CTA


def stand(p, im, t):
    x0, y0, x1, y1 = STAND
    if crashed(t):                                         # flattened: planks stick out under the billboard
        for k in range(5):
            xx = x0+k*36
            p.poly(rot_pts([(xx, 790), (xx+40, 790), (xx+40, 804), (xx, 804)], xx+20, 797, (k-2)*9), '#e8b36a',
                   stroke='#b98244', width=1.5)
        return
    p.rect((x0, y0, x1, y1), '#e8b36a', stroke='#b98244', width=2)
    for xx in range(x0+18, x1, 36):
        p.line([(xx, y0+6), (xx, y1)], '#d39c55', 2)
    p.rect((x0-8, y0-10, x1+8, y0+4), '#f6d39b', stroke='#b98244', width=2)
    for xx in (x0+4, x1-10):
        p.rect((xx, 412, xx+6, y0-10), '#b98244')
    for i in range(6):
        xa = x0-12+i*(x1-x0+24)/6
        xb = xa+(x1-x0+24)/6
        c = '#f04f5a' if i % 2 == 0 else '#ffffff'
        p.poly([(xa, 404), (xb, 404), (xb, 440), (xa, 440)], c)
        p.ellipse((xa, 426, xb, 452), c)
    p.rect((x0-12, 396, x1+12, 406), '#d63a46')
    p.rect((233, 574, 239, y0-10), '#8a5a2b')
    txt, prev, q = price(t, 'stick')
    draw_board(p, im, BOARD, txt, prev, q)
    if T_SHOW <= t < T_LEAVE:                              # "$5" board wiggles as Stick points at it
        p.line([(BOARD[0]-6, BOARD[1]-8), (BOARD[0]-16, BOARD[1]-18)], GOLD_C, 3)
        p.line([(BOARD[2]+6, BOARD[1]-8), (BOARD[2]+16, BOARD[1]-18)], GOLD_C, 3)
    world_text(p, ((x0+x1)/2, y0+70), "STICK'S", 16, (150, 60, 30, 255))
    world_text(p, ((x0+x1)/2, y0+96), 'BURGERS', 16, (150, 60, 30, 255))


def burgers(p, t):
    if crashed(t):
        return
    for i in range(6):
        x, y = 246+16*(i % 4)+(8 if i >= 4 else 0), 640-13*(i >= 4)
        burger(p, x, y-8, .5)


def flyer(p, x, y, ang, s=1.):
    pts = rot_pts([(x-14*s, y-18*s), (x+14*s, y-18*s), (x+14*s, y+18*s), (x-14*s, y+18*s)], x, y, ang)
    p.poly(pts, '#fff8d8', stroke='#c9b98a', width=1.2)
    p.line(rot_pts([(x-9*s, y-8*s), (x+9*s, y-8*s)], x, y, ang), RED, 3*s)
    p.line(rot_pts([(x-8*s, y+4*s), (x+8*s, y+4*s)], x, y, ang), '#2e7d32', 2.5*s)


def flyers(p, t, s):
    if t >= T_YANK+.3:
        t = T_YANK+.3-DURATION+max(0., t-(T_YANK+.3))*0.          # loop: the same frame-0 tear
        t = 0.
    if t >= 2.0 or T_CTA <= t:
        return
    for k in range(9):
        q = clamp((t-T_FLY-k*.04)/1.4)
        if q <= 0:
            hx, hy = point(s['hand'], s['farhand'], .5)
            flyer(p, hx-6, hy-10, 0)
            continue
        x = mix(330, -60, q)+30*math.sin(q*9+k)
        y = 560-260*q+90*q*q+40*math.sin(q*7+k*1.3)-k*14*q
        flyer(p, x, y, 600*q+k*40)


def gust(p, t):
    for at, d in ((T_FLY, .9), (T_GUST, .8), (T_TIP-.1, .4)):
        if at <= t < at+d:
            q = (t-at)/d
            for k in range(6):
                y = 300+k*70
                x = mix(560, -80, (q*1.6+k*.13) % 1)
                p.line([(x, y), (x+90, y+4), (x+150, y-6)], '#ffffff', 3, .6*(1-q))


def balloons(p, t, s):
    if not T_BAL <= t < T_GONE+.8 or T_CTA <= t:
        return
    if t < T_TIE:
        ax, ay = s['hand']
    elif t < T_GRAB:
        ox, oy, _, _ = oink_state(t)
        ax, ay = ox, oy-26
    else:
        ax, ay = None, None
    rise = 0.
    if t < T_PAY2:
        rise = -80*(1-ease(clamp((t-T_BAL)/.2)))
    if t >= T_GRAB:
        rise = -620*ease(clamp((t-T_GRAB)/.75))
        ax, ay = 300+20*math.sin(t*3), 560+rise
    bx, by = ax-20+8*math.sin(t*2), ay-170+rise*0 if t < T_GRAB else ay-170
    p.line([(ax, ay), (bx, by+46)], '#555555', 1.6)
    p.rect((bx-46, by+40, bx+46, by+66), '#ffffff', stroke='#d63a46', width=2)
    world_text(p, (bx, by+53), "STICK'S", 14, (214, 58, 70, 255))
    for k, (dx, dy, c) in enumerate(((-26, 0, '#e53935'), (0, -16, '#fbc02d'), (26, 0, '#1e88e5'),
                                     (-13, -32, '#43a047'), (13, -32, '#8e24aa'))):
        x, y = bx+dx+2*math.sin(t*4+k), by+dy
        p.line([(x, y+20), (bx, by+40)], '#555555', 1)
        p.ellipse((x-17, y-21, x+17, y+19), c, stroke='#00000033'[:7], width=1)
        p.ellipse((x-9, y-13, x-3, y-5), '#ffffff', a=.6)


def bb_state(t):
    """(visible, drop offset, fall angle 0..1)."""
    if not T_BB-.25 <= t < T_CTA:
        return None
    if t < T_BB:
        q = clamp((t-(T_BB-.25))/.25)
        return -600*(1-q*q), 0.
    if t < T_TIP:
        return (6*math.sin((t-T_BB)*40)*(1-(t-T_BB)/.2) if t < T_BB+.2 else 0.), 0.
    q = clamp((t-T_TIP)/(T_CRASH-T_TIP))
    return 0., min(1., q*q*(1.3 if t < T_CRASH else 1.)) if t < T_CRASH else 1.


def arrow_dir(t):
    if t < T_GUST:
        return -1.
    q = ease(clamp((t-T_GUST)/(T_TURN-T_GUST)))
    return math.cos(math.pi*(1-q))*-1 if False else mix(-1, 1, q)


def billboard(p, t):
    st = bb_state(t)
    if st is None:
        return
    dy, fall = st
    x0, y0, x1, y1 = BB
    if fall >= 1:                                          # flat on the stand
        p.poly([(x0-20, 776), (x1+20, 776), (x1+30, 812), (x0-30, 812)], '#f4f1e6', stroke='#7a6a52', width=3)
        world_text(p, ((x0+x1)/2, 794), "STICK'S BURGERS", 16, (214, 58, 70, 255))
        return
    # falling forward: the face compresses toward the ground
    top = mix(y0+dy, 776, fall)
    bot = mix(y1+dy, 812, fall**.6)
    for px in (150, 390):
        p.rect((px-6, bot, px+6, GROUND), '#7a6a52')
    p.rect((x0, top, x1, bot), '#f4f1e6', stroke='#7a6a52', width=4)
    if bot-top > 30:
        hgt = bot-top
        p.d.text(p.p(((x0+x1)/2, top+hgt*.3)), "STICK'S BURGERS", font=font(max(1, round(hgt*.2*p.scale*p.zoom))),
                 anchor='mm', fill=(214, 58, 70, 255))
        d = arrow_dir(t)
        cx, cy = (x0+x1)/2, top+hgt*.68
        L = 120*d
        hw = hgt*.12
        pts = [(cx-L, cy-hw*.5), (cx+L*.4, cy-hw*.5), (cx+L*.4, cy-hw*1.2), (cx+L, cy), (cx+L*.4, cy+hw*1.2),
               (cx+L*.4, cy+hw*.5), (cx-L, cy+hw*.5)]
        p.poly(pts, '#2e7d32', stroke='#1b5e20', width=2)


def dust(p, t):
    if not T_CRASH <= t < T_CRASH+.9:
        return
    q = (t-T_CRASH)/.9
    for k in range(10):
        x = 100+k*36+20*math.sin(k)
        y = 790-70*q-k % 3*20
        r = 30+40*q
        p.ellipse((x-r, y-r*.7, x+r, y+r*.7), '#d8cdb8', a=.8*(1-q))


def crowd_side(t):
    side, at0, prev = 2, -9., 2
    for at, s_ in CROWD:
        if t >= at:
            prev, side, at0 = side, s_, at
    return side, prev, at0


def crowd_x(t, k):
    if T_CTA+.2 <= t < T_YANK+.3:
        return 470+(k-2.5)*36
    if t >= T_YANK+.3:
        t = 0.
    side, prev, at0 = crowd_side(t)
    walk = 470-20*t if t < T_CROWD1 else 370
    base = lambda s_: (300 if s_ == 1 else 60 if s_ == 0 else walk)+(k-2.5)*36
    q = ease(clamp((t-at0-k*.025)/.32))
    return mix(base(prev), base(side), q)


def crowd(p, t):
    tt_ = t if t < T_YANK+.3 else 0.
    side, _, at0 = crowd_side(min(tt_, T_CTA))
    for k in range(6):
        x = crowd_x(t, k)
        moving = at0 <= tt_ < at0+.45 or (side == 2 and tt_ < T_CROWD1)
        y = 760+(6*abs(math.sin(t*22+k)) if moving else 2*math.sin(t*3+k))
        col = ('#f7f7f4', '#f0e6d8', '#e6eef6')[k % 3]
        p.rect((x-26, y+22, x+26, y+80), ('#5b8bd9', '#d9735b', '#6cbf7a')[k % 3], radius=12)
        p.ellipse((x-25, y-25, x+25, y+25), col, stroke='#2a2a33', width=2)
        lx = -1 if side == 0 else 1 if side == 1 else -1
        for d in (-7, 7):
            p.ellipse((x+d+3*lx-3.2, y-6, x+d+3*lx+3.2, y+3), '#23232b')
        if T_FREE <= tt_ < T_LEAVE+.2 and side == 1 and k % 2 == 0:
            bx, by = x, y-58-6*(k % 2)
            p.rect((bx-30, by-14, bx+30, by+14), '#ffffff', stroke='#2a2a33', width=2, radius=10)
            p.poly([(bx-6, by+13), (bx+4, by+13), (bx-2, by+24)], '#ffffff')
            world_text(p, (bx, by), 'FREE?', 12, (214, 52, 46, 255))


def owner(p, t):
    """The truck owner's cufflinked hand gives a thumbs-up from the truck."""
    if T_THUMB2-.2 <= t < 12.4:
        q = ease(clamp((t-(T_THUMB2-.2))/.2))*(1-ease(clamp((t-12.1)/.3)))
    elif T_THUMB_O-.2 <= t < 6.9:
        q = ease(clamp((t-(T_THUMB_O-.2))/.2))*(1-ease(clamp((t-6.6)/.3)))
    else:
        return
    x, y = mix(-60, 120, q), 560
    sx0, sy0 = x-240, y+40
    c0, c1 = point((x, y), (sx0, sy0), .2), point((x, y), (sx0, sy0), .14)
    p.line([(sx0, sy0), c0], SUIT_D, 24, caps=True)
    p.line([(sx0, sy0), c0], SUIT, 19, caps=True)
    p.line([point(c0, c1, -.3), c1], '#ffffff', 13)
    p.ellipse((c0[0]+2, c0[1]-3, c0[0]+8, c0[1]+3), GOLD_C)
    p.ellipse((x-14, y-10, x+10, y+12), '#f7f7f4', stroke='#2a2a33', width=2)
    p.line([(x-2, y-8), (x-2, y-30)], '#2a2a33', 9, caps=True)
    p.line([(x-2, y-8), (x-2, y-30)], '#f7f7f4', 6, caps=True)
    if t < T_THUMB_O+.4 or T_THUMB2 <= t < T_THUMB2+.4:
        for k in range(4):
            a = -math.pi/2+(k-1.5)*.5
            p.line([(x+30*math.cos(a), y-30+30*math.sin(a)), (x+44*math.cos(a), y-30+44*math.sin(a))], GOLD_C, 3)


C0 = (2.6, 335, 565)
WIDE = (1.3, 250, 591)
CAM = [(0, C0), (.5, (2.0, 290, 560)), (1.3, (1.7, 290, 560)), (T_BAL+.05, (1.9, 320, 560)), (T_LIFT, (1.7, 320, 520)),
       (T_GRAB+.2, (1.7, 320, 520)), (3.6, (1.7, 300, 560)), (T_BB-.1, WIDE), (T_CROWD1+1.0, WIDE),
       (T_CROWD1+1.2, (2.0, 150, 560)), (6.4, (2.0, 150, 560)), (6.55, (2.4, 360, 560)), (7.0, (2.4, 360, 560)),
       (T_GUST+.05, WIDE), (T_CTA-.02, WIDE),
       (T_CTA+.12, (3.0, 330, 565)), (T_YANK, (3.1, 330, 566)), (DURATION-.2, C0), (DURATION, C0)]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    sh = 0.
    for at, amp in ((0., 4.), (T_BB, 14.), (T_CRASH, 18.), (T_FAINT+.25, 4.), (T_COIN, 3.)):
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
    truck(p, im, t)
    if not crashed(t):
        billboard(p, t) if (bb_state(t) or (0, 0))[1] < .05 else None
    stand(p, im, t)
    burgers(p, t)
    truck_sign(p, im, t)
    ox, oy, oa, om = oink_state(t)
    if om == 'front':
        oink_front(p, ox, oy-4*bump_(t, T_COIN, .25), 'happy' if t >= T_COIN else 'hope', t)
    elif not (T_LIFT <= t < T_GRAB+.45):
        oink(p, ox, oy, oa, om, t, 1.3)
    coin_drop(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8a7a60', a=.3)
    draw_actor(im, s, zr, off, halo=(240, 248, 250), strength=.7)
    if T_LIFT <= t < T_GRAB+.45:
        oink(p, ox, oy, oa, om, t, 1.3)
    balloons(p, t, s)
    flyers(p, t, s)
    st = bb_state(t)
    if st and st[1] >= .05:
        billboard(p, t)
    owner(p, t)
    crowd(p, t)
    gust(p, t)
    dust(p, t)
    im = im if im.mode == 'RGB' else im.convert('RGB')
    hud(im, t)
    cta(im, t)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=1.3, hit=.05, lines=[(186, 28, [('STICK INC. #5', WHITE)], 0),
                                             (124, 80, [('THE ', WHITE), ('AD.', GOLD)], 0)]),
    dict(start=T_CRASH+.1, end=10.6, hit=T_CRASH+.15, lines=[(124, 64, [('AD ', WHITE), ('BLOCKED.', '#ff6054')], 0)]),
    dict(start=T_CTA+.1, end=T_YANK, hit=T_COIN, lines=[(150, 56, [('LIKE', GOLD), (' = +$1', WHITE)], 0),
                                                        (204, 28, [("FOR STICK'S MILLION", WHITE)], .05)]),
    dict(start=T_NEXT, end=T_YANK, hit=T_NEXT+.15, lines=[(470, 40, [('NEXT: ', WHITE), ('THE PARTNER', GOLD)], 0)]),
    dict(start=DURATION-.45, end=DURATION+1, hit=DURATION+1, lines=[(186, 28, [('STICK INC. #5', WHITE)], 0),
                                                                    (124, 80, [('THE ', WHITE), ('AD.', GOLD)], 0)]),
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




def honk(d=.35):
    t = tt(d)
    v = np.sign(np.sin(2*np.pi*330*t))*.3+np.sign(np.sin(2*np.pi*415*t))*.3
    return fade(lp(v, 2500), .01, .05)


def steps(d):
    t = tt(d)
    return bp(noise(d), 150, 900)*(np.sin(2*np.pi*9*t) > .6)*.8


def clack(d=.08):
    t = tt(d)
    return fade(bp(noise(d), 1200, 5000)*np.exp(-40*t)+np.sin(2*np.pi*700*t)*np.exp(-50*t)*.5, .001, .02)


def munch(d=.25):
    t = tt(d)
    return fade(bp(noise(d), 1500, 6000)*(np.sin(2*np.pi*14*t) > .3)*np.exp(-4*t), .005, .03)


def kaching_sfx():
    t = tt(.6)
    return fade(np.sin(2*np.pi*2637*t)*np.exp(-6*t)*.5+np.sin(2*np.pi*3136*t)*np.exp(-7*t)*.4, .002, .1)




def wind(d):
    t = tt(d)
    return fade(bp(noise(d), 300, 2500)*(.4+.6*np.sin(np.pi*t/d))*.6, .05, .1)


def flap(d=.6):
    t = tt(d)
    return fade(bp(noise(d), 1500, 7000)*(np.sin(2*np.pi*18*t) > 0)*.5, .01, .05)


def squeak(d=.3, f0=900, f1=1300):
    t = tt(d)
    f = f0+(f1-f0)*t/d
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.5, .01, .05)


def creak(d=.5):
    t = tt(d)
    f = 120+60*np.sin(2*np.pi*3*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    return fade(lp(np.sign(np.sin(ph))*.3, 1200)*(.5+.5*np.sin(2*np.pi*11*t)), .02, .08)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 70, .6), 0.0, .6, 0, 'hook sting on frame 0', 'foley')
    add(fx, wind(1.0), 0.0, .6, -.3, 'gust of wind rips the flyers away', 'foley')
    add(fx, flap(.9), T_FLY, .45, -.4, 'flyers flap away', 'foley')
    add(fx, voice(.3, 420, 300), .15, .26, .1, 'Stick: shocked gasp (wordless)', 'voice')
    add(fx, bell_ring(.7, 1500), T_PAY1, .25, 0, 'reverse register: -$10', 'foley')
    add(fx, squeak(.25, 700, 1000), T_BAL, .3, .1, 'balloons squeak', 'foley')
    add(fx, bell_ring(.7, 1400), T_PAY2, .25, 0, 'reverse register: -$40', 'foley')
    add(fx, voice(.4, 600, 820, lo=400, hi=3500), T_LIFT+.1, .25, .2, 'Oink: high squeal as it is lifted', 'voice')
    add(fx, voice(.3, 460, 640), T_GRAB-.15, .26, 0, 'Stick: hup! jump (wordless)', 'voice')
    add(fx, whoosh(.6, 600, 3000), T_GRAB+.05, .35, .2, 'balloons fly away', 'foley')
    add(fx, thump(.2, 120, .3), T_GRAB+.45, .4, .2, 'Oink lands back on the stand', 'foley')
    add(fx, whoosh(.3, 200, 1500), T_BB-.25, .45, 0, 'billboard falls from above', 'foley')
    add(fx, clunk(.5, 70), T_BB, .9, 0, 'BOOM: giant billboard lands', 'foley')
    add(fx, thump(.5, 45, .6), T_BB, .7, 0, None, 'foley')
    add(fx, buzzer(.35), T_PAY3+.05, .25, 0, 'reverse register: -$500', 'foley')
    for i, n in enumerate((60, 64, 67, 72)):
        add(fx, pluck(midi(n), .7, .8), 4.5+i*.06, .15, 0, 'ta-da chord' if i == 0 else None, 'music')
    for at, s_ in CROWD[1:]:
        add(fx, steps(.45), at, .5, -.3 if s_ == 0 else .3, 'crowd footsteps' if at == CROWD[1][0] else None, 'foley')
    add(fx, click_metal(.05, 2600), T_THUMB_O, .35, -.5, 'truck owner thumbs-up click', 'foley')
    add(fx, voice(.4, 300, 200), 5.5, .24, 0, 'Stick: dismayed groan (wordless)', 'voice')
    add(fx, wind(.8), T_GUST, .55, .3, 'wind gust', 'foley')
    add(fx, creak(.4), T_GUST+.05, .4, 0, 'arrow creaks around', 'foley')
    add(fx, voice(.4, 330, 520), 7.75, .26, 0, 'Stick: delighted whoop (wordless)', 'voice')
    add(fx, voice(.5, 260, 300, lo=200, hi=1400), T_FREE, .3, 0, 'crowd murmurs (wordless)', 'voice')
    add(fx, clack(), T_SHOW, .45, .2, 'taps the $5 board', 'foley')
    add(fx, whoosh(.3, 300, 1500), T_FAINT, .2, .2, 'Oink faints', 'foley')
    add(fx, thump(.2, 110, .3), T_FAINT+.25, .45, .2, 'thud: Oink on its back', 'foley')
    add(fx, wind(.4), T_TIP-.1, .35, 0, None, 'foley')
    add(fx, creak(.3), T_TIP, .5, 0, 'billboard creaks and tips forward', 'foley')
    add(fx, clunk(.5, 60), T_CRASH, 1.0, 0, 'CRASH: billboard falls flat on the stand', 'foley')
    add(fx, thump(.6, 40, .8), T_CRASH, .8, 0, None, 'foley')
    add(fx, bp(noise(.6), 600, 4000)*np.exp(-5*tt(.6)), T_CRASH+.05, .4, 0, 'dust and splinters', 'foley')
    add(fx, voice(.3, 300, 240, lo=150, hi=1200), 11.7, .22, 0, 'Stick: cough (wordless)', 'voice')
    add(fx, whoosh(.25, 600, 2500), T_CTA, .25, 0, 'cut to Oink: whoosh', 'foley')
    add(fx, voice(.3, 520, 700, lo=400, hi=3500), T_CTA+.2, .18, 0, 'Oink: hopeful squeak', 'voice')
    add(fx, click_metal(.05, 1500), T_THUMB, .5, -.2, 'LIKE click', 'foley')
    add(fx, pluck(midi(84), .3, 1.), T_THUMB+.02, .25, -.2, 'like pop', 'foley')
    add(fx, bell_ring(.9, 2093), T_COIN, .45, 0, 'CLINK: coin into Oink, counter +$1', 'foley')
    add(fx, click_metal(.05, 1500), T_PRESS, .5, .2, 'SUBSCRIBE click', 'foley')
    add(fx, bell_ring(1.0, 1568), T_PRESS+.05, .4, .2, 'notification bell rings', 'foley')
    add(fx, thump(.2, 90, .5), T_NEXT, .35, 0, 'NEXT: THE PARTNER sting', 'foley')
    add(fx, whoosh(.4, 300, 2500), T_YANK, .4, -.3, 'whip back to the stand (loops into frame 0)', 'foley')
    add(fx, wind(.4), DURATION-.4, .4, -.3, None, 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    street = lp(S.RNG.normal(size=S.N), 400)
    amb += (street*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='street tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/118
    chords = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]
    t0, b = 0., 0
    while t0 < T_TIP-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .42, 0)
        for i, idx in enumerate([0, 2, 1, 2]):
            at = t0+i*beat/2
            if at < T_TIP-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .12, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    for i, n in enumerate((72, 76, 79, 84, 79, 84, 88, 84, 88, 91)):
        add(mus, pluck(midi(n), .5, 1.), T_CTA+.1+i*.16, .15, .2*(-1)**i)
    add(mus, pad([midi(n) for n in (60, 64, 67)], DURATION-T_CTA-.1), T_CTA+.1, .35, 0)
    S.CUES.append(dict(time=T_CTA+.1, duration=DURATION-T_CTA-.1, name='CTA jingle: bright arpeggio + warm pad', layer='music'))
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: hopeful street groove until the billboard tips; '
                       'silence for the crash; cheerful jingle on the subscribe call', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261221)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
