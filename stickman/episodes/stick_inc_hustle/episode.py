"""Эпизод «Stick Inc. #4» (подработка): своя бургерная точка и ценовая война с фудтраком.

Hook (frame 0): Stick proud at his stand ("$5"), a giant food truck honks into frame with "$4" on its roof.
"SIDE HUSTLE." Counter -$1,560. The crowd (heads along the bottom) walks to the truck.
PRICE WAR: $3 vs $2, $1 vs 50¢, FREE! — the crowd runs wherever it is cheaper. The crowd eats all ten burgers
(-$2 each, -$1,580), SOLD OUT. The truck flips to $6, the crowd walks back, Oink faints. Hungry, Stick pays the
truck's cufflinked hand $6 for a burger (-$1,586): "CUSTOMER." CTA: like = +$1, NEXT: THE AD, back to frame 0.
Hidden shell: on the sidewalk. Stick's voice: wordless sounds only.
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
TRUCK_X = 176                      # truck front (right edge) when parked
SIGN = (146, 664, 236, 724)         # the truck's A-frame price board on the sidewalk (parked)

T_PARK, T_HONK = .7, .05
FLIPS = [(0., 'stick', '$5'), (0., 'truck', '$4'), (2.6, 'stick', '$3'), (3.1, 'truck', '$2'),
         (3.6, 'stick', '$1'), (4.1, 'truck', '50¢'), (4.6, 'stick', 'FREE!'), (7.7, 'stick', 'SOLD OUT'),
         (8.5, 'truck', '$6')]
CROWD = [(0., 1), (1.2, 0), (2.7, 1), (3.2, 0), (3.7, 1), (4.2, 0), (4.7, 1), (8.6, 0)]   # 1 = at Stick's stand
SALES = [5.05+i*.24 for i in range(10)]
T_SOLD, T_SIX, T_FAINT = 7.7, 8.5, 8.9
T_HAND, T_PAY, T_GET, T_BITE = 9.8, 10.25, 10.6, 11.25
T_CTA = 12.6
T_THUMB, T_COIN, T_PRESS, T_NEXT, T_YANK = T_CTA+.65, T_CTA+.85, T_CTA+1.5, T_CTA+1.85, T_CTA+2.6
DURATION = T_CTA+3.2

FA = ((384, 816), (408, 816))
H = (396, 672)
REST = ((380, 662), (348, 666))
OFF = (120, 672)


def frame0_pose():
    return KF(H, -92, (352, 560), (374, 470), FA, 6)


def flip_keys(at):
    return [(at-.14, KF((392, 676), -120, (286, 586), (360, 640), ((380, 816), (404, 816)), -14)),
            (at, KF((392, 676), -118, (262, 600), (360, 640), ((380, 816), (404, 816)), -18)),
            (at+.22, KF(H, -94, (352, 600), (372, 610), FA, 0))]


def keys():
    k = [(0.0, frame0_pose()), (.5, KF(H, -90, (350, 556), (372, 466), FA, 8)),
         (1.0, KF(H, -96, (354, 640), (376, 646), FA, -6)), (1.5, KF(H, -96, (354, 640), (376, 646), FA, -8)),
         (2.2, KF(H, -90, (350, 610), (404, 606), FA, 0))]
    for at, who, _ in FLIPS:
        if who == 'stick' and at > 0:
            k += flip_keys(at)
    for at in (3.1, 4.1):
        k.append((at+.12, KF((398, 674), -88, (346, 560), (366, 556), FA, 4)))            # angry fists
    k += [
        (5.2, KF(H, -88, (346, 488), (372, 482), FA, 10)),                                # FREE! arms up
        (5.6, KF(H, -88, (350, 492), (374, 486), FA, 12)),
        (6.6, KF(H, -92, (350, 600), (404, 600), FA, 0)),
        (7.3, KF(H, -96, (340, 640), (372, 644), FA, -10)),
        (T_SIX+.12, KF((398, 676), -86, (346, 556), (364, 552), FA, 8)),                  # shock at $6
        (9.2, KF(H, -100, (370, 700), (388, 704), FA, -18)),                               # slump
        (T_HAND, KF(H, -100, (370, 700), (388, 704), FA, -14)),
        (T_PAY-.1, KF(H, -100, (318, 590), (388, 704), FA, -6)),                          # hands over the coin
        (T_PAY+.1, KF(H, -100, (316, 588), (388, 704), FA, -6)),
        (T_GET, KF(H, -100, (316, 588), (388, 704), FA, -6)),
        (11.0, KF(H, -92, (360, 560), (388, 704), FA, 0)),
        (T_BITE, KF(H, -90, (350, 528), (388, 704), FA, 4)),                              # bite
        (12.2, KF(H, -90, (352, 536), (388, 704), FA, 2)),
        (T_CTA+.15, KF(H, -90, (352, 536), (388, 704), FA, 2)),
        (T_CTA+.2, KF(OFF, -92, (100, 662), (68, 666), ((108, 816), (132, 816)), -2)),
        (T_YANK, KF(OFF, -92, (100, 662), (68, 666), ((108, 816), (132, 816)), -4)),
        (T_YANK+.27, KF(OFF, -92, (100, 662), (68, 666), ((108, 816), (132, 816)), -4)),
        (T_YANK+.3, KF(H, -92, (352, 560), (374, 470), FA, 6)),
        (DURATION, frame0_pose()),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (.6, 'angry'), (1.2, 'sad'), (2.3, 'angry'), (2.6, 'smug'), (3.1, 'angry'), (3.6, 'smug'),
        (4.1, 'angry'), (4.6, 'grin'), (5.2, 'happy'), (6.6, 'neutral'), (7.3, 'shock'), (7.9, 'sad'),
        (T_SIX, 'shock'), (9.2, 'sad'), (T_HAND, 'neutral'), (T_PAY, 'tired'), (T_BITE, 'happy'), (11.6, 'tired'),
        (T_CTA+.2, 'neutral'), (T_YANK+.1, 'shock')]
LOOK = [(0, (-1, -.2)), (1.2, (-1, .6)), (2.6, (-1, .3)), (3.1, (-1, -.2)), (3.6, (-1, .3)), (4.1, (-1, -.2)),
        (4.6, (-1, .3)), (5.2, (-1, .8)), (7.3, (-1, .5)), (T_SIX, (-1, -.2)), (9.2, (-1, .8)), (T_HAND, (-1, .1)),
        (T_BITE, (1, 0)), (T_CTA+.2, (-1, .3)), (T_YANK+.1, (-1, -.2))]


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
        return x, y, 0., 'shake'
    if t >= T_CTA:
        return x, y, 0., 'front'
    if t >= T_FAINT:
        q = ease(clamp((t-T_FAINT)/.25))
        return x-4*q, y+4*q, mix(0, -180, q), 'faint'
    mood, hop = 'calm', 0.
    if t < 1.2:
        mood = 'shake'
    elif 2.6 <= t < 4.6:
        mood = 'wide'
    elif 4.6 <= t < 5.2:
        mood, hop = 'shake', 0.
    elif 5.2 <= t < T_SOLD:
        mood = 'cover' if False else 'shake'
    elif T_SOLD <= t:
        mood = 'wide'
    return x, y+hop, 0., mood


# ================================================================ money

MONEY = [(0, -1560)]
_v = -1560
for _a in SALES:
    MONEY += [(_a, _v), (_a+.15, _v-2)]
    _v -= 2
MONEY += [(T_PAY, _v), (T_PAY+.25, _v-6)]
_v -= 6
COUNTER_END = _v
MONEY += [(T_COIN, _v), (T_COIN+.01, _v+1), (99, _v+1)]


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
    sale = any(at <= t < at+.15 for at in SALES)
    flash = (T_PAY <= t < T_PAY+.6 and int((t-T_PAY)/.15) % 2 == 0) or sale
    sc = 1.08 if flash else 1.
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
    pops = [(a, '-$2', (255, 96, 84)) for a in SALES]+[(T_PAY, '-$6', (255, 70, 60)), (T_COIN, '+$1', (120, 230, 120))]
    for at, txt, c in pops:
        if at <= t < at+.45:
            k = (t-at)/.45
            p.d.text(p.p((x0+w-50, cy+30+16*k)), txt, font=font(round(28*p.scale)), anchor='mm',
                     fill=c+(round(255*(1-k)),))


# ================================================================ props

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


def stand(p, im, t):
    x0, y0, x1, y1 = STAND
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
    p.rect((233, 574, 239, y0-10), '#8a5a2b')                                  # board post
    txt, prev, q = price(t, 'stick')
    draw_board(p, im, BOARD, txt, prev, q)
    world_text(p, ((x0+x1)/2, y0+70), "STICK'S", 16, (150, 60, 30, 255))
    world_text(p, ((x0+x1)/2, y0+96), 'BURGERS', 16, (150, 60, 30, 255))


STACK = [(236+20*(i % 4)+(10 if i >= 4 else 0)+(10 if i >= 7 else 0), 640-15*(0 if i < 4 else 1 if i < 7 else 2 if i < 9 else 3))
         for i in range(10)]
STACK = [(x if i < 9 else 266, y) for i, (x, y) in enumerate(STACK)]


def burgers(p, t):
    if t >= T_CTA+.2:
        if t >= T_YANK+.3:
            for x, y in STACK:
                burger(p, x, y-8, .55)
        return
    order = list(range(9, -1, -1))                                   # sold top first
    for i, (x, y) in enumerate(STACK):
        k = order.index(i)
        at = SALES[k]
        if t < at:
            burger(p, x, y-8, .55)
        elif t < at+.4:
            q = (t-at)/.4
            tx = crowd_x(t, k % 6)
            burger(p, mix(x, tx, q), mix(y-8, 900, q)-140*math.sin(math.pi*q), .55+.2*q)


def truck_dx(t):
    if t >= T_CTA+.2 and t < T_YANK+.3:
        return 0.
    tt_ = t if t < T_CTA else t-DURATION
    if tt_ < -0.:
        q = clamp((tt_+.3)/.3)
        return mix(-90, -20, q)
    q = ease(clamp((tt_+.0)/T_PARK))
    return mix(-20, 0, q)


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


def crowd_side(t):
    side, at0, prev = 1, -9., 1
    for at, s in CROWD:
        if t >= at:
            prev, side, at0 = side, s, at
    return side, prev, at0


def crowd_x(t, k):
    if t >= T_CTA+.2 and t < T_YANK+.3:
        return 300+(k-2.5)*30
    if t >= T_YANK+.3:
        t = 0.
    side, prev, at0 = crowd_side(t)
    base = lambda s: (300 if s else 60)+(k-2.5)*36
    q = ease(clamp((t-at0-k*.025)/.32))
    return mix(base(prev), base(side), q)


def crowd(p, t):
    side, _, at0 = crowd_side(min(t, T_CTA) if not (t >= T_YANK+.3) else 0.)
    for k in range(6):
        x = crowd_x(t, k)
        moving = at0 <= t < at0+.45
        y = 910+(6*abs(math.sin(t*22+k)) if moving else 2*math.sin(t*3+k))
        col = ('#f7f7f4', '#f0e6d8', '#e6eef6')[k % 3]
        p.rect((x-30, y+24, x+30, y+90), ('#5b8bd9', '#d9735b', '#6cbf7a')[k % 3], radius=12)
        p.ellipse((x-29, y-29, x+29, y+29), col, stroke='#2a2a33', width=2)
        lx = -1 if (x > 180) == bool(side) and side else 1
        lx = -1 if side == 0 else 1
        for d in (-8, 8):
            p.ellipse((x+d+3*lx-3.5, y-6, x+d+3*lx+3.5, y+4), '#23232b')
        if 5.0 <= t < T_SOLD and side == 1:
            p.line([(x-8, y+10), (x, y+14), (x+8, y+10)], '#23232b', 2)


def coin_hand(p, t, s):
    if T_PAY-.25 <= t < T_PAY+.15:
        hx, hy = s['hand']
        p.poly(ell(hx-8, hy-6, 9, 9, n=16), GOLD_C, stroke=GOLD_D, width=1.6)
    if T_GET <= t < T_CTA:
        hx, hy = s['hand']
        if t < T_BITE:
            burger(p, hx-8, hy-8, .7)
        else:
            burger(p, hx-8, hy-8, .7)
            p.poly(ell(hx-20, hy-14, 7, 7, n=14), '#f7f7f4')


def owner(p, t):
    """The truck owner's cufflinked hand reaches over with a burger, takes the coin."""
    if not T_HAND-.2 <= t < 11.0:
        return
    if t < T_HAND:
        q = ease((t-(T_HAND-.2))/.2)
    elif t < T_GET+.05:
        q = 1.
    else:
        q = 1-ease(clamp((t-T_GET-.05)/.3))
    x, y = mix(-80, 300, q), 580+3*math.sin(t*3)
    sx0, sy0 = x-300, y+60
    c0, c1, w0 = point((x, y), (sx0, sy0), .16), point((x, y), (sx0, sy0), .11), point((x, y), (sx0, sy0), .03)
    p.line([(sx0, sy0), c0], SUIT_D, 26, caps=True)
    p.line([(sx0, sy0), c0], SUIT, 21, caps=True)
    p.line([point(c0, c1, -.3), c1], '#ffffff', 14)
    p.ellipse((c0[0]+2, c0[1]-3, c0[0]+8, c0[1]+3), GOLD_C)
    p.line([c1, w0], '#2a2a33', 15, caps=True)
    p.line([c1, w0], '#f7f7f4', 10, caps=True)
    p.ellipse((x-12, y-10, x+8, y+10), '#f7f7f4', stroke='#2a2a33', width=2)
    if t < T_GET:
        burger(p, x+10, y-16, .7)
    elif t >= T_PAY+.05:
        p.poly(ell(x+6, y-10, 9, 9, n=16), GOLD_C, stroke=GOLD_D, width=1.6)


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


C0 = (1.9, 282, 610)
STK = (2.2, 305, 580)
TRK = (2.3, 170, 640)
WIDE = (1.3, 230, 591)
CAM = [(0, C0), (1.1, (1.85, 280, 610)), (1.3, WIDE), (2.45, WIDE),
       (2.55, STK), (2.95, STK), (3.05, TRK), (3.45, TRK), (3.55, STK), (3.95, STK), (4.05, TRK), (4.45, TRK),
       (4.55, (2.4, 300, 580)), (4.95, (2.4, 300, 580)), (5.05, WIDE), (7.5, WIDE),
       (7.62, STK), (8.35, STK), (8.45, TRK), (8.8, TRK), (8.86, (3.0, 330, 640)), (9.3, (3.0, 330, 640)),
       (9.5, WIDE), (T_HAND-.25, WIDE), (T_HAND, (2.1, 320, 575)), (T_GET+.2, (2.1, 320, 575)),
       (T_BITE-.1, (2.8, 365, 548)), (T_CTA-.02, (2.9, 365, 548)),
       (T_CTA+.12, (3.0, 330, 565)), (T_YANK, (3.1, 330, 566)), (DURATION-.2, C0), (DURATION, C0)]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    sh = 0.
    for at, amp in [(T_HONK, 6.), (T_SIX, 6.), (T_FAINT+.25, 4.), (T_COIN, 3.)]+[(a, 5.) for a, _, _ in FLIPS if a > 0]:
        if at <= t < at+.4:
            sh += amp*math.sin((t-at)*60)*(1-(t-at)/.4)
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
    stand(p, im, t)
    burgers(p, t)
    truck_sign(p, im, t)
    ox, oy, oa, om = oink_state(t)
    if om == 'front':
        oink_front(p, ox, oy-4*bump_(t, T_COIN, .25), 'happy' if t >= T_COIN else 'hope', t)
    else:
        oink(p, ox, oy, oa, om, t, 1.3)
    coin_drop(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8a7a60', a=.3)
    draw_actor(im, s, zr, off, halo=(240, 248, 250), strength=.7)
    coin_hand(p, t, s)
    owner(p, t)
    crowd(p, t)
    im = im if im.mode == 'RGB' else im.convert('RGB')
    hud(im, t)
    cta(im, t)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=1.25, hit=.05, lines=[(186, 28, [('STICK INC. #4', WHITE)], 0),
                                              (124, 70, [('SIDE ', WHITE), ('HUSTLE.', GOLD)], 0)]),
    dict(start=2.6, end=3.5, hit=2.65, lines=[(124, 72, [('PRICE ', WHITE), ('WAR.', '#ff6054')], 0)]),
    dict(start=T_PAY+.1, end=T_CTA-.02, hit=T_PAY+.15, lines=[(124, 72, [('CUSTOMER.', GOLD)], 0)]),
    dict(start=T_CTA+.1, end=T_YANK, hit=T_COIN, lines=[(150, 56, [('LIKE', GOLD), (' = +$1', WHITE)], 0),
                                                        (204, 28, [("FOR STICK'S MILLION", WHITE)], .05)]),
    dict(start=T_NEXT, end=T_YANK, hit=T_NEXT+.15, lines=[(470, 40, [('NEXT: ', WHITE), ('THE AD', GOLD)], 0)]),
    dict(start=DURATION-.45, end=DURATION+1, hit=DURATION+1, lines=[(186, 28, [('STICK INC. #4', WHITE)], 0),
                                                                    (124, 70, [('SIDE ', WHITE), ('HUSTLE.', GOLD)], 0)]),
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


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 70, .6), 0.0, .6, 0, 'hook sting on frame 0', 'foley')
    add(fx, honk(), T_HONK, .55, -.6, 'HONK: giant food truck rolls in', 'foley')
    add(fx, honk(.2), T_HONK+.45, .45, -.6, None, 'foley')
    add(fx, voice(.3, 420, 300), .25, .25, .1, 'Stick: shocked gasp (wordless)', 'voice')
    add(fx, voice(.3, 600, 760, lo=400, hi=3500), .5, .18, .2, 'Oink: worried squeak', 'voice')
    for at, s in CROWD[1:]:
        add(fx, steps(.4), at, .45, -.3 if s == 0 else .3, 'crowd footsteps switch sides' if at == CROWD[1][0] else None, 'foley')
    add(fx, voice(.4, 260, 180), 1.3, .2, 0, 'Stick: sad hum (wordless)', 'voice')
    for at, who, txt in FLIPS:
        if at > 0:
            add(fx, clack(), at, .55, .2 if who == 'stick' else -.5, 'price board flips: '+txt, 'foley')
            add(fx, thump(.12, 150, .3), at, .3, 0, None, 'foley')
    for i, at in enumerate((2.6, 3.6, 4.6)):
        add(fx, voice(.25, 300+60*i, 420+80*i), at+.05, .22, 0, 'Stick: determined grunt (wordless)' if i == 0 else None, 'voice')
    add(fx, voice(.4, 330, 520), 4.7, .26, 0, 'Stick: triumphant whoop (wordless)', 'voice')
    for i, at in enumerate(SALES):
        add(fx, whoosh(.18, 600, 2500), at, .45, .2, 'burgers fly to the crowd' if i == 0 else None, 'foley')
        add(fx, munch(.2), at+.35, .4, -.1, 'crowd munches' if i == 0 else None, 'foley')
        add(fx, pluck(midi(67-i % 3), .2, 1.), at+.05, .3, 0, 'reverse cash register: -$2 per free burger' if i == 0 else None, 'foley')
    add(fx, buzzer(), T_SOLD, .32, 0, 'error buzzer: SOLD OUT', 'foley')
    add(fx, kaching_sfx(), T_SIX+.05, .4, -.5, 'truck flips to $6: ka-ching', 'foley')
    add(fx, voice(.35, 420, 260), T_SIX+.1, .26, 0, 'Stick: shocked gasp (wordless)', 'voice')
    add(fx, whoosh(.3, 300, 1500), T_FAINT, .2, .2, 'Oink faints', 'foley')
    add(fx, thump(.2, 110, .3), T_FAINT+.25, .45, .2, 'thud: Oink on its back', 'foley')
    add(fx, voice(.5, 240, 160), 9.3, .2, 0, 'Stick: defeated sigh (wordless)', 'voice')
    add(fx, rustle(.3), T_HAND-.2, .35, -.4, 'truck owner hand reaches over with a burger', 'foley')
    add(fx, bell_ring(.7, 2093), T_PAY, .4, -.2, 'Stick pays the coin: -$6', 'foley')
    add(fx, munch(), T_BITE, .45, 0, 'munch: Stick bites the $6 burger', 'foley')
    add(fx, voice(.5, 230, 200), T_BITE+.3, .2, 0, 'Stick: resigned mmm (wordless)', 'voice')
    add(fx, whoosh(.25, 600, 2500), T_CTA, .25, 0, 'cut to Oink: whoosh', 'foley')
    add(fx, voice(.3, 520, 700, lo=400, hi=3500), T_CTA+.2, .18, 0, 'Oink: hopeful squeak', 'voice')
    add(fx, click_metal(.05, 1500), T_THUMB, .5, -.2, 'LIKE click', 'foley')
    add(fx, pluck(midi(84), .3, 1.), T_THUMB+.02, .25, -.2, 'like pop', 'foley')
    add(fx, bell_ring(.9, 2093), T_COIN, .45, 0, 'CLINK: coin into Oink, counter +$1', 'foley')
    add(fx, click_metal(.05, 1500), T_PRESS, .5, .2, 'SUBSCRIBE click', 'foley')
    add(fx, bell_ring(1.0, 1568), T_PRESS+.05, .4, .2, 'notification bell rings', 'foley')
    add(fx, thump(.2, 90, .5), T_NEXT, .35, 0, 'NEXT: THE AD sting', 'foley')
    add(fx, whoosh(.4, 300, 2500), T_YANK, .4, -.3, 'whip back to the stand (loops into frame 0)', 'foley')
    add(fx, honk(.25), DURATION-.3, .35, -.6, None, 'foley')
    return fx


def kaching_sfx():
    t = tt(.6)
    return fade(np.sin(2*np.pi*2637*t)*np.exp(-6*t)*.5+np.sin(2*np.pi*3136*t)*np.exp(-7*t)*.4, .002, .1)


def build_ambience():
    amb = np.zeros((S.N, 2))
    street = lp(S.RNG.normal(size=S.N), 400)
    amb += (street*.02)[:, None]
    t = np.arange(S.N)/S.SR
    chatter = bp(S.RNG.normal(size=S.N), 300, 1800)*(.5+.5*np.sin(2*np.pi*.7*t))*.012
    amb += chatter[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='street tone with crowd murmur', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/120
    chords = [(57, 60, 64), (53, 57, 60), (55, 59, 62), (52, 55, 59)]
    t0, b = 0., 0
    while t0 < T_SOLD-.05:
        c = chords[b % 4]
        war = 2.6 <= t0 < 5.0
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .42, 0)
        for i, idx in enumerate([0, 2, 1, 2]*(2 if war else 1)):
            at = t0+i*beat/(4 if war else 2)
            if at < T_SOLD-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .12, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    for i, n in enumerate((52, 50, 47)):
        add(mus, pluck(midi(n), 1.2, .3), T_SIX+.2+i*.45, .35, 0)
    for i, n in enumerate((72, 76, 79, 84, 79, 84, 88, 84, 88, 91)):
        add(mus, pluck(midi(n), .5, 1.), T_CTA+.1+i*.16, .15, .2*(-1)**i)
    add(mus, pad([midi(n) for n in (60, 64, 67)], DURATION-T_CTA-.1), T_CTA+.1, .35, 0)
    S.CUES.append(dict(time=T_CTA+.1, duration=DURATION-T_CTA-.1, name='CTA jingle: bright arpeggio + warm pad', layer='music'))
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: street groove that doubles its speed in the '
                       'price war, cut at SOLD OUT; three falling notes on $6; cheerful jingle on the subscribe call',
                       layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261220)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
