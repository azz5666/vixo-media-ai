"""Эпизод «Stick Inc. #2» (кредит): серия 2 мини-сериала про путь Stick к $1,000,000.

Hook (frame 0): close-up, a banker's hand in a suit cuff holds out a pen over a "LOAN $1,000" contract; Stick grins
and reaches for it, his piggy bank Oink shakes its head in horror. "SIGN HERE." Counter: -$3.
He signs, a briefcase of cash slams down (-$3 -> $997). He buys gold sunglasses ("BOSS.", $797), a gold chain so heavy
it folds him in half ($497) and a golden CEO throne ("CEO.", $0) — the empty briefcase opens, a moth flies out.
The banker's hand returns with the bill: "PAY BACK $1,100" — "INTEREST.", counter -$1,100, Oink faints.
A REPO hook drops from the sky: takes the throne from under him, the glasses off his face, lifts him by the chain and
drops him — then comes back for the pen ("EVEN THE PEN."). CTA: Oink, a coin into the slot, -$1,100 -> -$1,099,
"LIKE = +$1 FOR STICK'S MILLION", SUBSCRIBE, "NEXT: THE JOB"; the banker's hand slides in with a new pen — frame 0.
Hidden shell: on the floor under the desk.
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
DESK = (96, 652, 318, 816)
OINK = (300, 621)                 # Oink on the desk, facing Stick
CASE = (150, 652)                 # briefcase base centre
PINK, PINK_D = '#f6a9b8', '#d9788d'
GOLD_C, GOLD_D, GOLD_L = '#f4bd35', '#b8860b', '#ffe58a'
INK = '#23232b'
RED = '#e0453a'
SUIT, SUIT_D = '#2f3442', '#1f232d'

T_SIGN0, T_SIGN1 = 1.5, 1.95
T_SNATCH = 2.0                                     # banker snatches the contract (and the pen)
T_CASE = 2.15                                      # briefcase slams down, counter -> $997
T_GLS, T_CATCH, T_WEAR, T_GLINT = 3.05, 3.2, 3.55, 3.85
T_CHAIN, T_HEAVY, T_UP = 4.75, 4.95, 5.7
T_THRONE, T_SIT, T_CEO = 6.55, 6.95, 7.3
T_BILL, T_OWE, T_FAINT, T_BILL_OUT = 8.35, 8.7, 9.2, 8.95
T_REPO, T_G1, T_G1UP = 9.95, 10.2, 10.45           # hook #1: the shades
T_G2, T_G2UP = 10.7, 11.0                          # hook #2: the chain
T_G3, T_LIFT, T_HANG, T_CRASH = 11.22, 11.35, 11.72, 12.12   # hook #3: the throne — with Stick on it, into the ceiling
T_CTA = 12.62
T_GONE = T_CTA
CEIL = 150
T_THUMB, T_COIN, T_PRESS, T_NEXT, T_YANK = T_CTA+.65, T_CTA+.85, T_CTA+1.5, T_CTA+1.85, T_CTA+2.6
DURATION = T_CTA+3.2

FA = ((360, 816), (384, 816))
FH = ((398, 816), (422, 816))
H = (372, 672)
HP = (402, 672)                    # frame-0 stance (signing)
REST = ((392, 662), (360, 666))
SEAT = (410, 726)                  # throne seat centre
SIT_H = (402, 718)
SIT_F = ((330, 816), (350, 816))
PAPER_HAND = (272, 500)            # banker's fingertips holding the contract in frame 0
PAPER = (310, 542)                 # contract centre in frame 0
SIGN_Y = 576


def KF(hip, torso, hand, far, feet=FA, head=0):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, F)


def frame0_pose():
    return KF(HP, -98, (320, SIGN_Y-2), (424, 664), FH, -14)


def keys():
    k = [(0.0, frame0_pose())]
    t, s = .25, 0
    while t < T_SIGN0-.05:                           # pen hovers over the line — greedy wiggle
        k.append((t, KF(HP, -97 if s % 2 else -99, (322+(4 if s % 2 else -2), SIGN_Y-8-(6 if s % 2 else 0)),
                        (424, 664), FH, -12 if s % 2 else -15)))
        t += .25
        s += 1
    t, s = T_SIGN0, 0
    while t < T_SIGN1:                                # scribble the signature
        k.append((t, KF(HP, -100, (316+4*s+(0 if s % 2 else 4), SIGN_Y-2-(5 if s % 2 else 0)), (424, 664), FH, -18)))
        t += .07
        s += 1
    k += [
        (T_SNATCH, KF(HP, -96, (350, 600), (424, 664), FH, -10)),
        (T_CASE-.05, KF(H, -94, REST[0], REST[1], FA, -8)),
        (T_CASE+.08, KF((376, 676), -86, (330, 470), (350, 466), FA, 8)),          # jump back, arms up
        (T_CASE+.35, KF((372, 660), -90, (316, 470), (420, 466), ((362, 804), (386, 806)), 4)),
        (2.7, KF(H, -90, (318, 476), (422, 470), FA, 6)),
        (2.9, KF(H, -92, REST[0], REST[1], FA, 0)),
        (T_GLS, KF(H, -90, (336, 560), REST[1], FA, -6)),
        (T_CATCH, KF(H, -92, (334, 574), REST[1], FA, -10)),
        (T_CATCH+.15, KF(H, -92, (336, 566), REST[1], FA, -6)),
        (T_WEAR, KF(H, -90, (348, 528), REST[1], FA, 2)),
        (T_GLINT-.05, KF(H, -88, (346, 606), (404, 606), FA, 4)),
        (T_GLINT+.6, KF(H, -86, (346, 606), (404, 606), FA, 6)),
        (4.6, KF(H, -90, REST[0], REST[1], FA, 2)),
        (T_CHAIN, KF(H, -90, REST[0], REST[1], FA, 2)),
        (T_HEAVY, KF((372, 700), -132, (300, 734), (316, 740), FA, -36)),           # folded in half
        (5.25, KF((372, 704), -136, (298, 740), (312, 744), FA, -40)),
        (5.45, KF((372, 692), -120, (318, 694), (332, 700), FA, -24)),
        (T_UP, KF((372, 680), -104, (334, 650), (350, 654), FA, -12)),
        (6.0, KF(H, -94, (346, 610), (404, 606), FA, -4)),
        (6.4, KF(H, -94, (346, 610), (404, 606), FA, -4)),
        (T_THRONE+.05, KF((376, 664), -88, (334, 520), (352, 516), ((366, 806), (390, 806)), 10)),
        (T_THRONE+.25, KF(H, -92, (344, 600), (400, 600), FA, 0)),
        (T_SIT, KF(SIT_H, -82, (372, 702), (396, 700), SIT_F, 2)),
        (T_CEO, KF((404, 716), -76, (330, 560), (452, 556), SIT_F, 8)),
        (7.9, KF((404, 716), -76, (332, 564), (452, 560), SIT_F, 8)),
        (8.15, KF((404, 718), -78, (420, 548), (430, 544), SIT_F, 4)),           # hands behind head
        (T_BILL+.1, KF((404, 718), -78, (420, 548), (430, 544), SIT_F, 4)),
        (T_OWE-.1, KF(SIT_H, -96, (372, 702), (396, 700), SIT_F, -12)),
        (T_OWE+.05, KF((402, 712), -90, (344, 556), (362, 552), SIT_F, 8)),        # shock
        (9.3, KF((402, 714), -90, (346, 560), (364, 556), SIT_F, 6)),
        (9.6, KF(SIT_H, -104, (350, 744), (366, 748), SIT_F, -20)),               # slump
        (T_REPO, KF(SIT_H, -102, (350, 744), (366, 748), SIT_F, -16)),
        (T_G1-.12, KF(SIT_H, -88, (372, 702), (396, 700), SIT_F, 10)),            # looks up: hook!
        (T_G1+.08, KF(SIT_H, -86, (372, 702), (396, 700), SIT_F, 14)),
        (T_G1UP, KF(SIT_H, -88, (356, 600), (374, 596), SIT_F, 10)),               # grabs at the shades — too late
        (T_G2, KF(SIT_H, -90, (372, 690), (396, 690), SIT_F, 4)),
        (T_G2+.12, KF(SIT_H, -90, (380, 560), (398, 556), SIT_F, 16)),             # chain yanked up over his head
        (T_G2UP+.1, KF((402, 712), -92, (384, 500), (402, 496), SIT_F, 18)),       # reaching after it
        (T_G3-.08, KF(SIT_H, -84, (372, 698), (396, 696), SIT_F, 10)),
        (T_LIFT, KF(SIT_H, -84, (372, 696), (394, 694), SIT_F, 12)),               # clutches the armrest
    ]
    t = T_LIFT+.05
    while t <= T_GONE+.001:                            # carried away with the throne
        hk = hook_pos(t) or (444, -330)
        dy = hk[1]-520
        dx = hk[0]-444
        flail = (10 if t < T_CRASH else 22)*math.sin(t*(40 if t < T_CRASH else 30))
        k.append((t, KF((SIT_H[0]+dx, SIT_H[1]+dy), -84, (372+dx, 696+dy), (396+dx, 694+dy),
                        ((SIT_F[0][0]+dx+flail, SIT_F[0][1]+dy), (SIT_F[1][0]+dx-flail, SIT_F[1][1]+dy)), 16)))
        t += .05
    up = (SIT_H[0], SIT_H[1]-800)
    k += [
        (T_CTA+.15, KF(up, -84, (372, -104), (396, -106), ((330, 16), (350, 16)), 16)),
        (T_CTA+.2, KF((490, 672), -92, (518, 662), (486, 666), ((486, 816), (510, 816)), -2)),   # off camera
        (T_YANK, KF((490, 672), -92, (518, 662), (486, 666), ((486, 816), (510, 816)), -4)),
        (T_YANK+.35, KF(HP, -96, (350, 600), (424, 664), FH, -10)),
        (DURATION, frame0_pose()),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'grin'), (T_SIGN0, 'smug'), (T_CASE, 'shock'), (T_CASE+.25, 'grin'), (2.9, 'happy'),
        (T_CATCH, 'grin'), (T_WEAR, 'smug'), (T_CHAIN-.05, 'grin'), (T_HEAVY, 'shock'), (5.15, 'angry'),
        (T_UP, 'smug'), (T_THRONE, 'shock'), (T_THRONE+.25, 'grin'), (T_CEO, 'happy'), (8.1, 'smug'),
        (T_OWE-.15, 'neutral'), (T_OWE, 'shock'), (9.55, 'sad'), (T_G1-.15, 'shock'), (T_G1UP+.1, 'angry'),
        (T_G2, 'shock'), (T_G2UP+.15, 'sad'), (T_G3-.1, 'shock'), (T_CTA+.2, 'neutral'), (T_YANK+.1, 'grin')]
LOOK = [(0, (-1, .6)), (.6, (-.4, .9)), (1.0, (-1, .7)), (T_CASE, (-1, .5)), (T_CASE+.3, (0, -1)), (2.9, (-1, -.4)),
        (T_CATCH, (-1, .4)), (T_GLINT, (1, -.1)), (T_CHAIN, (0, -1)), (T_HEAVY, (-1, .8)), (T_UP, (1, -.1)),
        (T_THRONE, (1, 0)), (T_SIT, (-1, 0)), (T_CEO, (1, -.2)), (T_BILL, (-1, .2)), (T_OWE, (-1, 0)),
        (9.55, (-1, .7)), (T_REPO+.1, (0, -1)), (T_G3-.1, (0, -1)), (T_LIFT+.2, (-.5, 1)),
        (T_CTA+.2, (-1, .2)), (T_YANK+.2, (-1, .6))]


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), F)
    tf = t if t < DURATION-.4 else 0.          # frozen clock at the loop edge: no blink mismatch
    s['t'] = tf if t > .25 else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    return s


# ================================================================ helpers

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


def ktrack(t, ks):
    """Eased 2D track [(time, (x, y)), ...]."""
    return keyed(t, [(a, v[0]) for a, v in ks]), keyed(t, [(a, v[1]) for a, v in ks])


def neck(s):
    return point(s['shoulder'], s['head'], .42)


# ================================================================ money

MONEY = [(0, -3), (T_CASE, -3), (T_CASE+.35, 997), (T_CATCH, 997), (T_CATCH+.25, 797), (T_CHAIN, 797),
         (T_CHAIN+.25, 497), (T_THRONE, 497), (T_THRONE+.3, 0), (T_OWE, 0), (T_OWE+.3, -1100), (T_COIN, -1100),
         (T_COIN+.01, -1099), (DURATION, -1099)]


def money(t):
    for (a, x), (b, y) in zip(MONEY, MONEY[1:]):
        if a <= t < b:
            return round(mix(x, y, clamp((t-a)/(b-a)))) if b-a < .5 else x
    return MONEY[-1][1]


def fmt(v):
    return ('-$' if v < 0 else '$')+f'{abs(v):,}'


# ================================================================ Oink

def oink(p, x, y, ang=0., mood='calm', t=0., s=1.):
    """Piggy bank. (x, y) = body centre, ang = rotation (180 = upside down)."""
    def tr(dx, dy):
        a = math.radians(ang)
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


def oink_state(t):
    x, y = OINK
    if t >= T_YANK+.35:
        return x, y, 0., 'shake'                       # "not again!" — matches frame 0
    if t >= T_CTA:
        return x, y, 0., 'front'
    if t >= T_FAINT:
        q = ease(clamp((t-T_FAINT)/.25))
        return x-4*q, y+4*q, mix(0, -180, q), 'faint'  # on its back, legs up
    mood, hop = 'calm', 0.
    if t < T_SIGN1+.1:
        mood = 'shake'
    elif T_CASE <= t < T_CASE+.5:
        mood, hop = 'wide', -10*bump_(t, T_CASE, .35)
    elif T_CATCH <= t < T_CATCH+.6 or T_CHAIN <= t < T_CHAIN+.7:
        mood = 'wide'
    elif T_THRONE <= t < T_THRONE+1.0:
        mood = 'shake'
    elif T_BILL <= t:
        mood = 'wide'
    back = 46*clamp((t-(T_CHAIN-.1))/.2)*(1-clamp((t-6.1)/.3))
    return x-back, y+hop, 0., mood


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

def pen(p, x, y, ang=-30., s=1.):
    pts = [(x-22*s, y-2.6*s), (x+14*s, y-2.6*s), (x+22*s, y), (x+14*s, y+2.6*s), (x-22*s, y+2.6*s)]
    p.poly(rot_pts(pts, x, y, ang), '#1d2b5c', stroke='#0e1530', width=1)
    p.line(rot_pts([(x-14*s, y-3.4*s), (x-2*s, y-3.4*s)], x, y, ang), GOLD_C, 1.6)
    p.poly(rot_pts([(x+18*s, y-1.2*s), (x+23*s, y), (x+18*s, y+1.2*s)], x, y, ang), GOLD_C)


@lru_cache(maxsize=8)
def paper_sprite(px_w, kind):
    w, h = px_w, round(px_w*1.25)
    im = Image.new('RGBA', (w, h))
    p = Painter(im)
    p.scale = 1
    p.d.rectangle((0, 0, w-1, h-1), fill=(252, 252, 248, 255), outline=(170, 170, 180, 255), width=max(1, round(w*.02)))
    if kind == 'loan':
        p.d.text((w/2, h*.14), 'LOAN', font=font(round(h*.15)), anchor='mm', fill=(40, 40, 46, 255))
        p.d.text((w/2, h*.32), '$1,000', font=font(round(h*.17)), anchor='mm', fill=(46, 140, 70, 255))
        p.d.text((w*.5, h*.47), 'repay $1,100', font=font(max(1, round(h*.09))), anchor='mm', fill=(214, 52, 46, 255))
    else:
        p.d.text((w/2, h*.13), 'PAY BACK', font=font(round(h*.12)), anchor='mm', fill=(40, 40, 46, 255))
        p.d.text((w/2, h*.32), '$1,100', font=font(round(h*.19)), anchor='mm', fill=(214, 52, 46, 255))
    for k in range(3):
        y = h*(.58+k*.09)
        p.d.line((w*.14, y, w*(.86 if k < 3 else .5), y), fill=(185, 185, 195, 255), width=max(1, round(h*.015)))
    p.d.line((w*.5, h*.9, w*.86, h*.9), fill=(120, 120, 130, 255), width=max(1, round(h*.012)))
    return im


def paper(p, im, cx, cy, wid, kind, ang=0., signed=0.):
    wpx = max(6, round(wid*p.scale*p.zoom))
    spr = paper_sprite(wpx, kind)
    if signed > 0:
        spr = spr.copy()
        q = Painter(spr)
        q.scale = 1
        w, h = spr.size
        n = max(2, round(10*signed))
        pts = [(w*(.52+.32*k/9), h*(.86-.05*math.sin(k*2.1))) for k in range(n)]
        q.d.line(pts, fill=(30, 50, 140, 255), width=max(1, round(h*.02)))
    if ang:
        spr = spr.rotate(ang, expand=True, resample=Image.Resampling.BICUBIC)
    px, py = p.p((cx, cy))
    im.paste(spr, (round(px-spr.width/2), round(py-spr.height/2)), spr)


def banker_pos(t):
    """Banker hand fingertip, item, signed amount — or None."""
    signed = clamp((t-T_SIGN0)/(T_SIGN1-T_SIGN0)) if t >= T_SIGN0 else 0.
    bob = 2*math.sin(t*3)
    if t < T_SNATCH:
        return (PAPER_HAND[0], PAPER_HAND[1]+bob), 'loan', signed
    if t < T_SNATCH+.3:
        q = ease((t-T_SNATCH)/.3)
        return (mix(PAPER_HAND[0], -120, q), mix(PAPER_HAND[1], 500, q)), 'loan+pen', 1.
    if T_BILL-.2 <= t < T_BILL_OUT+.25:
        if t < T_BILL:
            q = ease((t-(T_BILL-.2))/.2)
        elif t < T_BILL_OUT:
            q = 1.
        else:
            q = 1-ease((t-T_BILL_OUT)/.25)
        return (mix(-60, 300, q), 584+4*math.sin(t*3)), 'bill', 0.
    if t >= T_YANK:
        q = ease(clamp((t-T_YANK)/.45))
        return (mix(-120, PAPER_HAND[0], q), mix(500, PAPER_HAND[1]+2*math.sin(DURATION*3), q)), 'loan', 0.
    return None


def banker(p, im, t):
    bp_ = banker_pos(t)
    if bp_ is None:
        return
    (x, y), item, signed = bp_
    if item == 'bill':
        paper(p, im, x+14, y-46, 58, 'bill', 8.)
    if item.startswith('loan'):
        paper(p, im, x+(PAPER[0]-PAPER_HAND[0]), y+(PAPER[1]-PAPER_HAND[1]), 70, 'loan', 0., signed)
    if item.startswith('loan'):                                                      # arm reaches down from top left
        ux, uy = -.55, -.835
        sx0, sy0 = x+ux*400, y+uy*400
        c0, c1, w0 = (x+ux*46, y+uy*46), (x+ux*30, y+uy*30), (x+ux*8, y+uy*8)
    else:
        sx0, sy0 = -90, y+36
        c0, c1, w0 = (x-50, y+10), (x-34, y+5), (x-8, y)
    p.line([(sx0, sy0), c0], SUIT_D, 26, caps=True)                                 # suit sleeve
    p.line([(sx0, sy0), c0], SUIT, 21, caps=True)
    p.line([point(c0, c1, -.3), c1], '#ffffff', 14, caps=False)                     # shirt cuff
    p.ellipse((c0[0]+2, c0[1]-3, c0[0]+8, c0[1]+3), GOLD_C)                         # cufflink
    p.line([c1, w0], '#2a2a33', 15, caps=True)
    p.line([c1, w0], '#f7f7f4', 10, caps=True)
    p.ellipse((x-12, y-10, x+8, y+10), '#f7f7f4', stroke='#2a2a33', width=2)
    for k in range(3):
        p.line([(x+3, y-6+k*5), (x+10, y-6+k*5)], '#2a2a33', 1.5)
    if item == 'loan+pen':
        pen(p, x+30, y+40, -30)


def alarm(p, t):
    x, y = OINK[0]+16, OINK[1]-62
    j = 2*math.sin(t*30)
    p.poly(ell(x+j, y, 17, 19), '#e53935', stroke='#ffffff', width=2.5)
    world_text(p, (x+j, y+1), '!!', 22, (255, 255, 255, 255))


def ceiling(p, t):
    if not T_LIFT <= t < T_CTA:
        return
    p.rect((-20, -400, 560, CEIL), '#f3eee3')
    p.rect((-20, CEIL-10, 560, CEIL+4), '#d9cfbb')
    if t >= T_CRASH:                                          # cracks around the hole
        k = clamp((t-T_CRASH)/.08)
        for a in (-170, -140, -100, -60, -20, 10):
            r = math.radians(a)
            x0, y0 = 410+58*math.cos(r)*.9, CEIL+2
            p.line([(x0, y0), (x0+40*k*math.cos(r), y0+18*k*abs(math.sin(r))+4)], '#8a7f6a', 2.5)
        p.rect((340, CEIL-8, 480, CEIL+6), '#3a342c')         # broken edge of the hole


def debris(p, t):
    """The throne smashes through the ceiling: plaster chunks rain down."""
    if not T_CRASH <= t < T_CTA+.05:
        return
    q = t-T_CRASH
    for k in range(11):
        x = 350+k*17+6*math.sin(k*3.1)+(k-5)*q*60
        y = CEIL+q*q*900+k*3+q*140*((k % 3)+1)
        a = k*40+q*500
        p.poly(rot_pts([(x-7, y-5), (x+6, y-6), (x+8, y+4), (x-5, y+6)], x, y, a), '#d8d0c0', stroke='#a89f8c', width=1)


def sweat(p, s, t):
    x, y = face_at(s, -22, 12)
    yy = y+6*((t*.9) % 1)
    p.poly([(x, yy-9), (x+5, yy+2), (x, yy+6), (x-5, yy+2)], '#7cc4ef', stroke='#4a9ad0', width=1.2)
    p.ellipse((x-1.8, yy-1, x+.2, yy+2), '#ffffff')


def pen_now(p, t, s):
    """Stick holds the pen while signing (and again when the loop brings the contract back)."""
    if t < T_SNATCH or t >= T_YANK+.35:
        hx, hy = s['hand']
        pen(p, hx-2, hy-12, 116)


def briefcase(p, t):
    if t < T_CASE-.22:
        return
    x, y = CASE
    if t < T_CASE:
        q = clamp((t-(T_CASE-.22))/.22)
        y = mix(y-420, y, q*q)
    elif t < T_CASE+.15:
        y += 5*math.sin((t-T_CASE)*40)*(1-(t-T_CASE)/.15)
    gone = hook_pos(t) is not None and False
    if gone:
        return
    w, h = 76, 52
    p.line([(x-14, y-h-4), (x-14, y-h-14), (x+14, y-h-14), (x+14, y-h-4)], '#5a3a1e', 5)
    p.rect((x-w/2, y-h, x+w/2, y), '#8a5a2b', stroke='#5a3a1e', width=2, radius=6)
    p.rect((x-4, y-h-2, x+4, y-h+8), GOLD_C, stroke=GOLD_D, width=1)
    opened = t >= T_THRONE+.35
    if opened:                                               # flops open — empty; a moth flies out
        p.poly([(x-w/2, y-h), (x+w/2, y-h), (x+w/2+6, y-h-44), (x-w/2-6, y-h-44)], '#7a4e24', stroke='#5a3a1e',
               width=2)
        p.rect((x-w/2+6, y-h+2, x+w/2-6, y-h+8), '#3a2614')
    else:
        stacks = 3-(t >= T_CATCH)-(t >= T_CHAIN)                       # visible bills peek out of the seam
        for k in range(max(0, stacks)):
            p.rect((x-28+k*20, y-h-3, x-12+k*20, y-h+3), '#7cc37a', stroke='#3f8a4a', width=1)


def cash_fly(p, t):
    """A bundle flies out of the case for every purchase."""
    for at in (T_CATCH-.1, T_CHAIN-.1, T_THRONE-.1):
        if at <= t < at+.4:
            q = (t-at)/.4
            x = CASE[0]+340*q
            y = CASE[1]-60-300*q+260*q*q
            r = rot_pts([(x-14, y-7), (x+14, y-7), (x+14, y+7), (x-14, y+7)], x, y, 400*q)
            p.poly(r, '#7cc37a', stroke='#3f8a4a', width=1.2)
            world_text(p, (x, y), '$', 10, (40, 100, 50, 255))


def moth(p, t):
    if not T_THRONE+.4 <= t < T_THRONE+1.8:
        return
    q = (t-T_THRONE-.4)/1.4
    x = CASE[0]+30*q+14*math.sin(q*9)
    y = CASE[1]-60-240*q+10*math.sin(q*13)
    fl = abs(math.sin(t*38))
    m = 1.8
    p.poly([(x, y), (x-12*m, y-(10*fl+2)*m), (x-14*m, y+4*m)], '#9b958c')
    p.poly([(x, y), (x+12*m, y-(10*fl+2)*m), (x+14*m, y+4*m)], '#aaa49a')
    p.ellipse((x-2.5*m, y-3*m, x+2.5*m, y+6*m), '#6f6a62')


def glasses(p, x, y, s=1., glint=0.):
    """Gold-rimmed shades in profile (facing left). (x, y) = front lens centre."""
    p.line([(x+30*s, y-6*s), (x-10*s, y-6*s)], GOLD_D, 2.6*s)
    p.poly(ell(x, y, 10*s, 7.5*s, n=18), '#17171f', stroke=GOLD_C, width=2*s)
    p.poly(ell(x+18*s, y, 7*s, 7*s, n=16), '#17171f', stroke=GOLD_C, width=1.6*s)
    p.line([(x-6*s, y-3*s), (x-1*s, y-5*s)], '#8a8aa0', 1.6*s, .8)
    if glint > 0:
        gx, gy = x-4*s, y-4*s
        for a in range(4):
            ang = a*math.pi/4
            r = 22*glint
            p.line([(gx-r*math.cos(ang), gy-r*math.sin(ang)), (gx+r*math.cos(ang), gy+r*math.sin(ang))], '#ffffff',
                   3 if a % 2 == 0 else 1.6, .95)
        p.glow(gx, gy, 30*glint, '#fff6c0', .8)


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


def shades_on(p, s, glint=0.):
    """Shades worn: lenses exactly over both eyes (no eyes peek out)."""
    a, b = face_at(s, 8, -2), face_at(s, 22, -2)
    back = face_at(s, -24, 2)
    p.line([back, a], GOLD_D, 3)
    p.line([a, b], GOLD_C, 3)
    for (x, y), r in ((a, 10.5), (b, 11.5)):
        p.poly(ell(x, y, r, r*.95, n=20), '#17171f', stroke=GOLD_C, width=2.2)
        p.line([(x-r*.5, y-r*.3), (x-r*.1, y-r*.55)], '#8a8aa0', 1.8, .8)
    if glint > 0:
        gx, gy = b[0]-3, b[1]-4
        for k in range(4):
            ang = k*math.pi/4
            r = 26*glint
            p.line([(gx-r*math.cos(ang), gy-r*math.sin(ang)), (gx+r*math.cos(ang), gy+r*math.sin(ang))], '#ffffff',
                   3 if k % 2 == 0 else 1.6, .95)
        p.glow(gx, gy, 34*glint, '#fff6c0', .8)


def glasses_now(p, t, s):
    if t < T_GLS:
        return
    if t < T_CATCH:
        q = clamp((t-T_GLS)/(T_CATCH-T_GLS))
        x, y = s['hand']
        glasses(p, x-4, mix(y-300, y-6, q*q), 1.)
    elif t < T_WEAR:
        x, y = s['hand']
        glasses(p, x-6, y-6, 1.)
    elif t < T_G1:
        shades_on(p, s, bump_(t, T_GLINT, .5))
    else:
        hk = hook_pos(t)
        if hk and t < T_G2:
            glasses(p, hk[0]-6, hk[1]+12, 1.)


def chain_pts(cx, cy, w, dip):
    return [(cx-w*math.cos(a), cy+dip*math.sin(a)) for a in np.linspace(0, math.pi, 11)]


def gold_chain(p, cx, cy, w=20, dip=44, s=1.):
    pts = chain_pts(cx, cy, w*s, dip*s)
    for i, (x, y) in enumerate(pts):
        r = 5.5*s
        p.ellipse((x-r, y-r*.75, x+r, y+r*.75), GOLD_C, stroke=GOLD_D, width=1.4)
        p.ellipse((x-r*.4, y-r*.3, x+r*.4, y+r*.3), GOLD_D)
    mx, my = pts[5][0], pts[5][1]+14*s
    p.poly(ell(mx, my, 15*s, 15*s, n=22), GOLD_C, stroke=GOLD_D, width=2)
    world_text(p, (mx, my), '$', 18*s, (150, 100, 10, 255))


def chain_anchor(s):
    """Hangs from the base of the neck (below the face even when he is folded in half)."""
    return point(s['shoulder'], s['head'], .12)


def chain_now(p, t, s):
    if t < T_CHAIN-.2:
        return
    nx, ny = chain_anchor(s)
    if t < T_CHAIN:
        q = clamp((t-(T_CHAIN-.2))/.2)
        gold_chain(p, nx-2, mix(ny-420, ny, q*q))
    elif t < T_G2+.02:
        gold_chain(p, nx-2, ny-2)
    else:
        hk = hook_pos(t)
        if hk and t < T_G3:
            gold_chain(p, hk[0]+14, hk[1]-46+30, s=1.)


def throne(p, x, y, ang=0.):
    """Golden CEO throne in profile, facing left. (x, y) = seat centre."""
    def R(pts):
        return rot_pts(pts, x, y-80, ang) if ang else pts
    p.poly(R([(x+26, y+4), (x+44, y+4), (x+50, y-178), (x+34, y-196), (x+22, y-178)]), GOLD_C, stroke=GOLD_D,
           width=2)                                                             # back
    p.poly(R([(x+28, y-8), (x+40, y-8), (x+42, y-160), (x+30, y-166)]), '#c62f3a')    # red velvet
    p.poly(R(ell(x+34, y-196, 8, 8, n=14)), GOLD_L, stroke=GOLD_D, width=1.5)
    for lx in (-30, 34):
        p.poly(R([(x+lx-5, y+4), (x+lx+5, y+4), (x+lx+7, y+90), (x+lx-7, y+90)]), GOLD_C, stroke=GOLD_D, width=1.5)
    p.poly(R([(x-38, y-6), (x+40, y-6), (x+40, y+10), (x-38, y+10)]), GOLD_C, stroke=GOLD_D, width=2)     # seat
    p.poly(R([(x-36, y-14), (x+30, y-14), (x+30, y-5), (x-36, y-5)]), '#c62f3a')
    p.poly(R([(x-40, y-46), (x+30, y-46), (x+30, y-36), (x-40, y-36)]), GOLD_C, stroke=GOLD_D, width=1.5)  # arm
    p.poly(R([(x-36, y-38), (x-28, y-38), (x-28, y-6), (x-36, y-6)]), GOLD_C, stroke=GOLD_D, width=1.2)


def throne_xy(t):
    if t < T_THRONE-.22:
        return None
    x, y = SEAT
    if t < T_THRONE:
        q = clamp((t-(T_THRONE-.22))/.22)
        return x, mix(y-560, y, q*q)
    if t < T_LIFT:
        dy = 5*math.sin((t-T_THRONE)*40)*(1-(t-T_THRONE)/.15) if t < T_THRONE+.15 else 0.
        return x, y+dy
    hk = hook_pos(t)
    if hk and t < T_CTA:
        return hk[0]-34, hk[1]+206
    return None


def throne_now(p, t):
    xy = throne_xy(t)
    if xy:
        throne(p, *xy)


HOOK = [(T_REPO-.05, (392, -160)), (T_G1, (394, 552)), (T_G1+.04, (394, 552)), (T_G1UP, (394, -160)),
        (T_G1UP+.01, (398, -120)), (T_G2, (398, 588)), (T_G2+.03, (398, 588)), (T_G2UP, (398, -120)),
        (T_G2UP+.01, (444, -160)), (T_G3, (444, 520)), (T_LIFT, (444, 520)), (T_HANG, (444, 196)),
        (11.84, (454, 192)), (11.96, (436, 196)), (12.0, (444, 196)), (T_CRASH, (444, -40)), (T_GONE, (444, -40))]


def hook_pos(t):
    if not T_REPO-.05 <= t < T_GONE:
        return None
    for (a, x), (b, y) in zip(HOOK, HOOK[1:]):
        if a <= t < b:
            q = clamp((t-a)/(b-a))
            q = q*q*(3-2*q) if b-a > .05 else q
            return mix(x[0], y[0], q), mix(x[1], y[1], q)
    return None


def repo_hook(p, t):
    hk = hook_pos(t)
    if hk is None:
        return
    x, y = hk
    p.line([(x, -1400), (x, y-40)], '#3b3f47', 4)
    p.rect((x-20, y-58, x+20, y-30), '#f2b51d', stroke='#3b3f47', width=2.5, radius=4)            # block
    world_text(p, (x, y-44), 'REPO', 11, (30, 30, 36, 255))
    p.line([(x, y-30), (x, y-6)], '#55595f', 6)
    pts = [(x+12*math.cos(a), y+4+12*math.sin(a)) for a in np.linspace(-math.pi/2, math.pi*1.25, 14)]
    p.line([(x, y-8)]+pts, '#55595f', 6)
    p.ellipse((pts[-1][0]-3, pts[-1][1]-3, pts[-1][0]+3, pts[-1][1]+3), '#55595f')


def speed_lines(p, t):
    """Vertical streaks while the hook drops — and while it carries Stick away."""
    for a, b, x in ((T_REPO-.05, T_G1, 394), (T_G1UP+.01, T_G2, 398), (T_G2UP+.01, T_G3, 444)):
        if a <= t < b:
            hk = hook_pos(t)
            if hk:
                for dx in (-26, 26):
                    p.line([(x+dx, hk[1]-180), (x+dx, hk[1]-60)], '#ffffff', 2.5, .55)
    if T_LIFT+.05 <= t < T_HANG or 12.0 <= t < T_CRASH:
        hk = hook_pos(t)
        for dx in (-70, -20, 60, 100):
            y0 = hk[1]+260+((t*900+dx*7) % 200)
            p.line([(444+dx-40, y0), (444+dx-40, y0+120)], '#ffffff', 3, .6)


def hud(im, t, red=False):
    """Series counter, screen space (safe zone: top middle)."""
    p = Painter(im)
    cta_on = t >= T_CTA
    v = money(t)
    val = fmt(v)
    flash = red or (T_OWE <= t < T_OWE+1.0 and int((t-T_OWE)/.15) % 2 == 0)
    green = (T_CASE <= t < T_CASE+.6)
    sc = 1.15 if (flash or green) else 1.
    if T_CATCH <= t < T_CATCH+.3 or T_CHAIN <= t < T_CHAIN+.3 or T_THRONE <= t < T_THRONE+.35:
        sc = 1.08
    if cta_on:
        sc = 1.25*(1+.12*bump_(t, T_COIN, .25))
    w, h = 262*sc, 40*sc
    cy = 262 if cta_on else 256
    x0, y0 = 270-w/2, cy-h/2
    bg = '#c62828' if flash else '#1f7a3a' if green else '#1d2a24'
    p.rect((x0, y0, x0+w, y0+h), bg, a=.85, radius=20*sc)
    col = (255, 255, 255, 255) if (flash or green) else ((255, 96, 84, 255) if v < 0 else (130, 236, 130, 255))
    p.d.text(p.p((x0+20*sc, cy)), val, font=font(round(22*sc*p.scale)), anchor='lm', fill=col)
    p.d.text(p.p((x0+w-18*sc, cy)), '/ $1,000,000', font=font(round(17*sc*p.scale)), anchor='rm',
             fill=(244, 189, 53, 255))
    for at, txt, c in ((T_CATCH, '-$200', (255, 96, 84)),
                       (T_CHAIN, '-$300', (255, 96, 84)), (T_THRONE, '-$497', (255, 96, 84)),
                       (T_OWE, '-$1,100', (255, 70, 60)), (T_COIN, '+$1', (120, 230, 120))):
        if at <= t < at+.8:
            k = (t-at)/.8
            p.d.text(p.p((x0+w-40, cy+30+16*k)), txt, font=font(round(30*p.scale)), anchor='mm',
                     fill=c+(round(255*(1-k)),))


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

def backdrop(p):
    p.rect((-20, -20, 560, GROUND), '#e8e1d2')
    p.rect((-20, 600, 560, GROUND), '#ddd4c2')
    # window with a city skyline
    p.rect((150, 300, 400, 560), '#9fd0ee', stroke='#8f7a5e', width=8)
    for x0, w, h in ((158, 40, 120), (200, 30, 180), (232, 46, 90), (280, 34, 150), (316, 44, 110), (362, 32, 170)):
        p.rect((x0, 556-h, x0+w, 556), '#6f8fae')
        for yy in range(int(566-h), 548, 18):
            for xx in range(x0+6, x0+w-6, 12):
                p.rect((xx, yy, xx+5, yy+8), '#cfe6f5')
    p.line([(275, 300), (275, 560)], '#8f7a5e', 6)
    p.line([(150, 430), (400, 430)], '#8f7a5e', 6)
    # goal poster
    p.rect((440, 330, 530, 450), '#fffdf4', stroke='#b9a98a', width=2)
    p.d.text(p.p((485, 352)), 'GOAL', font=font(round(13*p.scale*p.zoom)), anchor='mm', fill=(60, 60, 70, 255))
    p.d.text(p.p((485, 380)), '$1M', font=font(round(22*p.scale*p.zoom)), anchor='mm', fill=(46, 140, 70, 255))
    p.line([(452, 436), (470, 424), (488, 430), (506, 404), (518, 412)], '#d6463e', 3)
    # potted plant
    p.poly([(476, 760), (520, 760), (512, 816), (484, 816)], '#c46a3c')
    for a in (-60, -30, 0, 30, 60):
        r = math.radians(a-90)
        p.poly(ell(498+30*math.cos(r), 740+40*math.sin(r), 9, 26, a), '#5a9a4a')
    p.rect((-20, 800, 560, GROUND), '#b8a988')
    p.rect((-20, GROUND, 560, 980), '#9c7a55')
    for x in range(-20, 560, 60):
        p.line([(x, GROUND), (x-30, 980)], '#8a6a47', 1.5)


def desk(p):
    x0, y0, x1, y1 = DESK
    p.rect((x0, y0+8, x1, y1), '#7a5232', stroke='#53361f', width=2)
    p.rect((x0+14, y0+30, x1-14, y0+90), '#8a6040', stroke='#53361f', width=1.5)
    p.ellipse(((x0+x1)/2-5, y0+56, (x0+x1)/2+5, y0+66), GOLD_C)
    p.rect((x0-10, y0-4, x1+10, y0+10), '#94663f', stroke='#53361f', width=2)
    p.rect(((x0+x1)/2-50, y0+104, (x0+x1)/2+50, y0+128), GOLD_C, stroke=GOLD_D, width=1.5)
    p.d.text(p.p(((x0+x1)/2, y0+116)), 'STICK INC.', font=font(round(13*p.scale*p.zoom)), anchor='mm',
             fill=(70, 50, 10, 255))


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    pp = Painter(im, z, off)
    backdrop(pp)
    desk(pp)
    shell(pp, 128, 830, 1.1)
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1221).normal(0, 1.1, (h, width, 1))
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.07*np.abs(xx)**2
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


C0 = (4.1, 340, 552)
CAM = [(0, C0), (1.3, (4.15, 341, 553)), (T_SIGN0, (4.15, 341, 554)), (T_SIGN1, (4.15, 341, 556)),
       (T_CASE-.05, (1.55, 262, 600)), (2.75, (1.6, 268, 598)), (T_GLS-.05, (2.4, 346, 560)),
       (T_WEAR+.1, (2.6, 352, 548)), (T_GLINT, (3.3, 360, 528)), (4.4, (3.3, 360, 528)),
       (4.6, (1.8, 310, 600)), (T_HEAVY+.1, (1.9, 320, 640)), (6.2, (1.9, 320, 630)),
       (T_THRONE-.1, (1.45, 290, 600)), (T_SIT+.1, (1.5, 300, 606)), (T_CEO+.1, (2.2, 380, 600)),
       (8.15, (2.2, 380, 600)), (T_BILL-.05, (1.6, 300, 610)), (T_OWE-.05, (1.65, 300, 610)),
       (T_OWE+.1, (2.9, 386, 560)), (T_FAINT-.1, (2.9, 386, 560)), (T_FAINT, (3.2, OINK[0], 600)),
       (9.5, (3.2, OINK[0], 600)), (9.62, (2.2, 370, 600)), (T_REPO-.05, (2.2, 370, 600)),
       (T_REPO+.08, (1.6, 340, 620)), (T_G3, (1.6, 340, 620)), (T_LIFT+.1, (1.45, 340, 560)),
       (T_HANG, (2.3, 390, 300)), (11.85, (2.6, 384, 262)), (12.0, (2.6, 384, 262)), (T_CRASH, (2.3, 390, 236)),
       (T_CTA-.02, (2.4, 390, 232)),
       (T_CTA+.12, (3.0, OINK[0], 565)), (T_YANK, (3.1, OINK[0], 566)), (DURATION-.2, C0), (DURATION, C0)]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    sh = 0.
    for at, amp in ((T_CASE, 8.), (T_CHAIN, 6.), (T_THRONE, 12.), (T_OWE, 5.), (T_FAINT+.25, 4.),
                    (T_G1, 4.), (T_G2, 4.), (T_G3, 8.), (T_CRASH, 14.), (T_COIN, 3.)):
        if at <= t < at+.45:
            sh += amp*math.sin((t-at)*60)*(1-(t-at)/.45)
    return z, (x+sh, y+sh*.5)


def state(t):
    return hero(t)


def story_frame(t, width=1080, cam=None, titles=True, red=False):
    z, c = clamp_camera(*(cam or camera(t)))
    zr = round(z, 3); cr = (round(c[0], 2), round(c[1], 2))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    im = static_layer(width, zr, *cr).copy()
    p = Painter(im, zr, off)
    s = hero(t)
    throne_now(p, t)
    briefcase(p, t)
    moth(p, t)
    if not T_BILL-.2 <= t < T_BILL_OUT+.25:
        banker(p, im, t)
    ox, oy, oa, om = oink_state(t)
    if om == 'front':
        oink_front(p, ox, oy-4*bump_(t, T_COIN, .25), 'happy' if t >= T_COIN else 'hope', t)
    else:
        oink(p, ox, oy, oa, om, t, 1.4)
    coin_drop(p, t)
    cash_fly(p, t)
    debris(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#5a4632', a=.3)
    draw_actor(im, s, zr, off, halo=(248, 244, 236), strength=.7)
    chain_now(p, t, s)
    glasses_now(p, t, s)
    pen_now(p, t, s)
    ceiling(p, t)
    if t < T_SIGN0 or t >= T_YANK+.3:
        sweat(p, s, t if t < T_SIGN0 else 0.)
    speed_lines(p, t)
    repo_hook(p, t)
    if T_BILL-.2 <= t < T_BILL_OUT+.25:
        banker(p, im, t)
    if T_THRONE <= t < T_THRONE+.08:
        p.rect((-20, -20, 560, 980), '#ffffff', a=.3*(1-(t-T_THRONE)/.08))
    im = im if im.mode == 'RGB' else im.convert('RGB')
    hud(im, t, red)
    cta(im, t)
    if titles:
        _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=T_SIGN0-.1, hit=.05, lines=[(186, 28, [('STICK INC. #2', WHITE)], 0),
                                                    (124, 72, [('SIGN ', WHITE), ('HERE.', GOLD)], 0)]),
    dict(start=T_CASE, end=2.85, hit=T_CASE+.05, lines=[(124, 70, [('+$1,000!', '#7ee07e')], 0)]),
    dict(start=T_GLINT-.1, end=4.55, hit=T_GLINT, lines=[(124, 76, [('BOSS.', GOLD)], 0)]),
    dict(start=T_CEO, end=8.2, hit=T_CEO+.05, lines=[(124, 80, [('CEO.', GOLD)], 0)]),
    dict(start=T_OWE, end=T_REPO-.1, hit=T_OWE+.05, lines=[(124, 66, [('INTEREST.', '#ff6054')], 0)]),
    dict(start=T_REPO+.05, end=T_LIFT, hit=T_REPO+.15, lines=[(124, 80, [('REPO.', GOLD)], 0)]),
    dict(start=T_HANG-.05, end=T_CTA-.05, hit=T_HANG, lines=[(124, 70, [('EVEN ', WHITE), ('STICK.', GOLD)], 0)]),
    dict(start=T_CTA+.1, end=T_YANK, hit=T_COIN, lines=[(150, 56, [('LIKE', GOLD), (' = +$1', WHITE)], 0),
                                                        (204, 28, [("FOR STICK'S MILLION", WHITE)], .05)]),
    dict(start=T_NEXT, end=T_YANK, hit=T_NEXT+.15, lines=[(470, 40, [('NEXT: ', WHITE), ('THE JOB', GOLD)], 0)]),
    dict(start=DURATION-.45, end=DURATION+1, hit=DURATION+1, lines=[(186, 28, [('STICK INC. #2', WHITE)], 0),
                                                                    (124, 72, [('SIGN ', WHITE), ('HERE.', GOLD)], 0)]),
]


# ================================================================ sound

KEYS = keys()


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


def scribble(d):
    t = tt(d)
    return fade(bp(noise(d), 2500, 8000)*(.4+.6*np.abs(np.sin(2*np.pi*7*t)))*.6, .01, .03)


def rustle(d=.3):
    t = tt(d)
    return fade(bp(noise(d), 1500, 6000)*np.exp(-6*t)*.6, .005, .05)


def buzzer(d=.45):
    t = tt(d)
    return fade(np.sign(np.sin(2*np.pi*110*t))*.25+np.sign(np.sin(2*np.pi*116*t))*.25, .005, .05)


def winch(d, f0=90, f1=160):
    t = tt(d)
    f = f0+(f1-f0)*t/d
    ph = 2*np.pi*np.cumsum(f)/S.SR
    saw = 2*((ph/(2*np.pi)) % 1)-1
    tick = bp(noise(d), 2000, 5000)*(np.sin(2*np.pi*18*t) > .7)
    return fade(lp(saw, 900)*.35+tick*.35, .02, .05)


def kaching(fx, at, label):
    add(fx, click_metal(.05, 2000), at, .4, 0, label, 'foley')
    add(fx, bell_ring(.9, 2637), at+.06, .35, 0, None, 'foley')
    add(fx, bell_ring(.7, 3136), at+.1, .25, 0, None, 'foley')


def cha_down(fx, at, label):
    for i, n in enumerate((76, 72, 67)):
        add(fx, pluck(midi(n), .3, 1.), at+i*.07, .16, .2, label if i == 0 else None, 'foley')


def chain_clank(fx, at, n, vol, label):
    for i in range(n):
        add(fx, click_metal(.06, 1700+300*(i % 3)), at+i*.035, vol, -.1, label if i == 0 else None, 'foley')


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 70, .6), 0.0, .6, 0, 'hook sting: loud thump on frame 0', 'foley')
    add(fx, pluck(midi(45), .5, .4), 0.0, .3, 0, 'hook sting: low pluck', 'foley')
    add(fx, rustle(.3), 0.05, .3, -.4, 'contract paper rustle', 'foley')
    add(fx, voice(.25, 600, 760, lo=400, hi=3500), .2, .2, -.3, 'Oink: no-no squeak', 'voice')
    add(fx, voice(.25, 640, 520, lo=400, hi=3500), .6, .18, -.3, None, 'voice')
    add(fx, voice(.4, 230, 300), .35, .2, .1, 'Stick: ooh, money (greedy hum)', 'voice')
    add(fx, click_metal(.05, 2600), .9, .25, -.2, 'pen taps the signature line', 'foley')
    add(fx, scribble(T_SIGN1-T_SIGN0), T_SIGN0, .45, -.1, 'pen scribbles the signature', 'foley')
    add(fx, whoosh(.3, 500, 2500), T_SNATCH, .3, -.5, 'banker snatches the contract and the pen', 'foley')
    add(fx, whoosh(.22, 300, 1800), T_CASE-.22, .3, -.2, 'briefcase falls', 'foley')
    add(fx, clunk(.3, 120), T_CASE, .75, -.2, 'SLAM: briefcase of cash', 'foley')
    kaching(fx, T_CASE+.12, 'KA-CHING: +$1,000')
    add(fx, voice(.45, 300, 520), T_CASE+.2, .26, 0, 'Stick: WOO!', 'voice')
    add(fx, whoosh(.25, 600, 2500), T_GLS, .25, .1, 'sunglasses drop in', 'foley')
    add(fx, click_metal(.05, 3000), T_CATCH, .35, 0, 'catches the shades', 'foley')
    cha_down(fx, T_CATCH+.05, 'reverse register: -$200')
    add(fx, click_metal(.04, 2200), T_WEAR, .3, 0, 'puts the shades on', 'foley')
    add(fx, bell_ring(1.0, 3520), T_GLINT, .3, 0, 'TING: sunglasses glint', 'foley')
    for i, n in enumerate((60, 63, 67)):
        add(fx, pluck(midi(n), .6, .6), T_GLINT+i*.06, .15, 0, 'BOSS. swagger chord' if i == 0 else None, 'music')
    add(fx, whoosh(.2, 300, 1500), T_CHAIN-.2, .3, 0, 'chain drops', 'foley')
    chain_clank(fx, T_CHAIN, 6, .4, 'CLANK: heavy gold chain lands on his neck')
    add(fx, thump(.3, 60, .5), T_HEAVY, .55, 0, 'the weight folds him in half', 'foley')
    cha_down(fx, T_CHAIN+.1, 'reverse register: -$300')
    add(fx, voice(.6, 180, 140, vib=8), 5.0, .26, 0, 'Stick: strained groan', 'voice')
    add(fx, voice(.3, 200, 300), T_UP-.1, .2, 0, 'Stick: hup!', 'voice')
    add(fx, whoosh(.25, 250, 1500), T_THRONE-.22, .35, .2, 'throne falls', 'foley')
    add(fx, clunk(.4, 90), T_THRONE, .8, .2, 'BOOM: golden throne lands', 'foley')
    add(fx, thump(.35, 55, .4), T_THRONE, .55, .2, None, 'foley')
    cha_down(fx, T_THRONE+.12, 'reverse register: -$497 -> $0')
    add(fx, clunk(.2, 220), T_THRONE+.35, .3, -.3, 'empty briefcase flops open', 'foley')
    add(fx, flutter(1.2), T_THRONE+.4, .22, -.3, 'a moth flutters out of the empty case', 'foley')
    add(fx, thump(.2, 100, .3), T_SIT, .35, .2, 'sits on the throne', 'foley')
    for i, n in enumerate((60, 64, 67, 72)):
        add(fx, pluck(midi(n), .9, .7), T_CEO+i*.05, .16, 0, 'CEO fanfare chord' if i == 0 else None, 'music')
    add(fx, voice(.5, 240, 200), T_CEO+.1, .2, .2, 'Stick: ahh, satisfied', 'voice')
    add(fx, rustle(.3), T_BILL, .35, -.4, 'banker slides in the bill', 'foley')
    add(fx, buzzer(), T_OWE, .32, 0, 'error buzzer: -$1,100', 'foley')
    add(fx, voice(.35, 420, 260), T_OWE+.05, .3, .1, 'Stick: WHAT?!', 'voice')
    add(fx, whoosh(.3, 300, 1500), T_FAINT, .2, -.3, 'Oink faints', 'foley')
    add(fx, thump(.2, 110, .3), T_FAINT+.25, .45, -.3, 'thud: Oink on its back', 'foley')
    add(fx, voice(.5, 260, 170), 9.6, .2, 0, 'Stick: sigh', 'voice')
    add(fx, winch(T_G1-T_REPO+.05), T_REPO-.05, .5, 0, 'REPO winch: hook drops from the sky', 'foley')
    add(fx, click_metal(.06, 3200), T_G1, .5, 0, 'SNATCH: hook plucks the shades off his face', 'foley')
    add(fx, voice(.2, 420, 300), T_G1+.05, .26, 0, 'Stick: hey!', 'voice')
    add(fx, winch(T_G2-T_G1UP, 110, 170), T_G1UP, .4, 0, 'hook drops again', 'foley')
    chain_clank(fx, T_G2, 6, .45, 'hook yanks the gold chain over his head')
    add(fx, voice(.3, 380, 520), T_G2+.1, .26, 0, 'Stick: no no no!', 'voice')
    add(fx, winch(T_G3-T_G2UP, 100, 160), T_G2UP, .45, .2, 'hook drops for the throne', 'foley')
    add(fx, clunk(.25, 380), T_G3, .6, .2, 'CLANK: hook grabs the throne', 'foley')
    add(fx, winch(T_GONE-T_LIFT, 160, 420), T_LIFT, .6, .2, 'WHOOSH UP: throne carried off with Stick still on it', 'foley')
    add(fx, whoosh(.6, 300, 3000), T_LIFT, .5, .2, None, 'foley')
    add(fx, voice(.6, 520, 760, vib=40), T_LIFT+.05, .3, 0, 'Stick: AAAAH! (fading up)', 'voice')
    add(fx, clunk(.4, 80), T_CRASH, .8, 0, 'CRASH: throne and Stick smash into the ceiling, legs dangling', 'foley')
    add(fx, thump(.4, 50, .5), T_CRASH, .6, 0, None, 'foley')
    add(fx, bp(noise(.5), 800, 5000)*np.exp(-6*tt(.5)), T_CRASH+.02, .35, 0, 'plaster debris rains down', 'foley')
    add(fx, voice(.4, 300, 260, vib=20, lo=150, hi=900), T_CRASH+.12, .2, 0, 'Stick: muffled yell from inside the ceiling', 'voice')
    add(fx, whoosh(.25, 600, 2500), T_CTA, .25, 0, 'cut to Oink: whoosh', 'foley')
    add(fx, voice(.3, 520, 700, lo=400, hi=3500), T_CTA+.2, .18, 0, 'Oink: hopeful squeak', 'voice')
    add(fx, click_metal(.05, 1500), T_THUMB, .5, -.2, 'LIKE click', 'foley')
    add(fx, pluck(midi(84), .3, 1.), T_THUMB+.02, .25, -.2, 'like pop', 'foley')
    add(fx, bell_ring(.9, 2093), T_COIN, .45, 0, 'CLINK: coin into Oink, counter -$1,100 -> -$1,099', 'foley')
    add(fx, click_metal(.05, 1500), T_PRESS, .5, .2, 'SUBSCRIBE click', 'foley')
    add(fx, bell_ring(1.0, 1568), T_PRESS+.05, .4, .2, 'notification bell rings', 'foley')
    add(fx, thump(.2, 90, .5), T_NEXT, .35, 0, 'NEXT: THE JOB sting', 'foley')
    add(fx, whoosh(.4, 300, 2500), T_YANK, .4, -.3, 'banker hand slides the contract back in (loops into frame 0)', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    room = lp(S.RNG.normal(size=S.N), 300)
    amb += (room*.02)[:, None]
    t = np.arange(S.N)/S.SR
    hum = np.sin(2*np.pi*60*t)*.004
    amb += hum[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='office room tone with a faint light hum', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/120
    chords = [(57, 60, 64), (53, 57, 60), (55, 59, 62), (52, 55, 59)]
    t0, b = 0., 0
    stop = T_OWE-.05
    while t0 < stop:                                     # cocky bass-pluck groove while the money lasts
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .42, 0)
        add(mus, pluck(midi(c[0]-12), .4, .5), t0+beat*1.5, .3, 0)
        for i, idx in enumerate([0, 2, 1, 2]):
            at = t0+i*beat/2
            if at < stop:
                add(mus, pluck(midi(c[idx]+12), .4, 1.), at, .12, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    t0 = T_REPO
    while t0 < T_CTA-.3:                                 # low tense pulse under the repossession
        add(mus, pluck(midi(38), .5, .3), t0, .4, 0)
        add(mus, pluck(midi(39), .3, .3), t0+.25, .25, 0)
        t0 += .5
    for i, n in enumerate((72, 76, 79, 84, 79, 84, 88, 84, 88, 91)):
        add(mus, pluck(midi(n), .5, 1.), T_CTA+.1+i*.16, .15, .2*(-1)**i)
    add(mus, pad([midi(n) for n in (60, 64, 67)], DURATION-T_CTA-.1), T_CTA+.1, .35, 0)
    S.CUES.append(dict(time=T_CTA+.1, duration=DURATION-T_CTA-.1, name='CTA jingle: bright arpeggio + warm pad', layer='music'))
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: cocky pluck groove while the loan money lasts, '
                       'silence on the bill, low tense pulse under the repo hook, cheerful jingle on the subscribe '
                       'call', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261218)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)


# ================================================================ cold open: start on the disaster, rewind to the signing
# Frame 0 = Stick on his golden throne, hanging from the REPO hook, counter -$1,100 — "HOW?!". A fast rewind
# (story plays backwards) lands on "SIGN HERE." The episode ends by whipping back to the same hanging shot (loop).

from sound import add as _add  # noqa: E402

COLD, REW, WHIP = 1.1, .35, .4
OFF = COLD+REW
HANG_S = 11.80                      # story moment shown in the cold open
STORY_END = T_YANK+.05
STORY_D = DURATION
DURATION = OFF+STORY_END+WHIP

COLD_CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(186, 28, [('STICK INC. #2', WHITE)], 0),
                                                  (124, 84, [('HOW?!', GOLD)], 0)]),
    dict(start=DURATION-.3, end=DURATION+1, hit=DURATION+1, lines=[(186, 28, [('STICK INC. #2', WHITE)], 0),
                                                                   (124, 84, [('HOW?!', GOLD)], 0)]),
]


def cold_cam(st):
    hx, hy = hero(st)['head']
    return 3.0, (394, hy-4)


def cold_s(T):
    """Story time shown at episode time T in the cold open / the loop-back."""
    if T < COLD:
        return HANG_S+T*.22                           # slow motion terror
    return HANG_S-(DURATION-T)*.22


def frame(T, width=1080):
    if T < COLD or T >= DURATION-WHIP*.6:
        st = cold_s(T)
        im = story_frame(st, width, cam=cold_cam(st), titles=False, red=True)
        _draw_titles(im, T, COLD_CARDS)
        return im
    if T < OFF:                                       # rewind: the whole story runs backwards in 0.35 s
        q = (T-COLD)/REW
        st = mix(HANG_S, 0., q*q*(3-2*q))
        im = story_frame(st, width, titles=False)
        p = Painter(im)
        for k in range(7):                            # VHS rewind streaks + icon
            y = (k*151+T*2600) % 960
            p.rect((-20, y, 560, y+5), '#ffffff', a=.35)
        p.poly([(250, 470), (215, 490), (250, 510)], '#ffffff')
        p.poly([(290, 470), (255, 490), (290, 510)], '#ffffff')
        return im
    st = T-OFF
    if st < STORY_END:
        return story_frame(st, width)
    im = story_frame(STORY_END-.001, width)           # whip pan back to the hanging shot
    p = Painter(im)
    q = (T-OFF-STORY_END)/(WHIP*.4)
    p.rect((-20, -20, 560, 980), '#ffffff', a=min(.9, q))
    return im


def add(bus, mono, at, gain, pan=0., name=None, layer=None):       # story sounds play after the cold open
    _add(bus, mono, at+OFF, gain, pan, name, layer)


def rewind_sfx(d):
    t = tt(d)
    f = 2400-2000*t/d+300*np.sin(2*np.pi*31*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    return fade((np.sign(np.sin(ph))*.3+bp(noise(d), 1500, 6000)*.5)*.6, .01, .03)


_build_effects_story = build_effects


def build_effects():
    fx = _build_effects_story()
    _add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'cold-open sting on frame 0: Stick dangling from the REPO hook', 'foley')
    _add(fx, voice(1.0, 560, 720, vib=40), .02, .3, 0, 'Stick: long terrified AAAAH (slow motion)', 'voice')
    _add(fx, winch(1.0, 60, 80), 0.0, .35, .2, 'winch creaks in slow motion', 'foley')
    _add(fx, rewind_sfx(REW), COLD, .45, 0, 'tape REWIND: the story runs backwards to the signing', 'foley')
    _add(fx, whoosh(.35, 300, 3000), OFF+STORY_END, .45, 0, 'whip back to Stick on the hook (loops into frame 0)', 'foley')
    _add(fx, voice(.4, 560, 700, vib=40), DURATION-.4, .25, 0, None, 'voice')
    return fx
