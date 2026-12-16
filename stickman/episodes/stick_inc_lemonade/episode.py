"""Эпизод «Stick Inc. #1» (лимонад): пилот мини-сериала про путь Stick к $1,000,000.

Hook (frame 0): close-up, Stick shakes his upside-down piggy bank Oink — empty, a moth flies out. "BROKE."
Big idea: a lemonade stand ("LEMONADE $1"), lemons cost $3 (counter -> -$3). Lemon squirts in his eye,
the whole sugar bag falls in, "PERFECT." He waits in the heat and drinks it all: sip, cup, the whole jug
(Oink reacts harder each time). First customer: "ONE, PLEASE." — the jug is empty. The coin leaves,
"PROFIT: -$3", Oink faints, and Stick's giant BURP blows the sign away. CTA: Oink, a coin into the slot,
"LIKE = +$1 FOR STICK'S MILLION", SUBSCRIBE, "NEXT: THE LOAN".
Hidden shell: on the sidewalk under the stand.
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


FPS, DURATION = 60, 16.5
F = -1
GROUND = 816
STAND = (70, 652, 322, 816)
JUG = (226, 652)                  # jug base centre on the stand
CUP = (272, 652)
OINK = (104, 621)                 # Oink resting centre (on the stand, left end — watches everything)
LEMONS = (172, 652)
SIGN = (150, 680, 300, 744)
PINK, PINK_D = '#f6a9b8', '#d9788d'
LEMON, LEMON_D = '#f7dc3e', '#d9b520'
INK = '#23232b'
RED = '#e0453a'

T_MOTH = 0.0
T_IDEA = 1.5
T_STAND, T_SIGN, T_BAG = 1.95, 2.25, 2.45
T_SQ0, T_SQUIRT, T_HOP = 2.6, 3.0, 3.4
T_SUG0, T_DUMP, T_GASP = 3.85, 4.5, 4.75
T_CUP, T_TASTE, T_PERFECT = 5.25, 5.6, 5.85
T_SIP1, T_SIP2 = 6.75, 7.75
T_CHUG0, T_CHUG1, T_CHUG2 = 8.7, 9.0, 9.55
T_HAND, T_TIP, T_EMPTY = 9.9, 10.45, 10.7
T_LEAVE, T_FAINT = 11.2, 11.6
T_HIC, T_WIND, T_BURP = 12.05, 12.4, 12.6
T_CTA, T_THUMB, T_COIN, T_PRESS, T_NEXT, T_YANK = 13.3, 13.95, 14.15, 14.8, 15.15, 16.1

FA = ((360, 816), (384, 816))
FH = ((380, 816), (404, 816))
H = (372, 672)
REST = ((392, 662), (360, 666))


def KF(hip, torso, hand, far, feet=FA, head=0):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, F)


def keys():
    hp = (392, 672)
    k = [(0.0, KF(hp, -94, (300, 506), (314, 500), FH, -10))]
    t, up = .12, True
    while t < 1.35:
        dy = -16 if up else 12
        k.append((t, KF(hp, -92 if up else -96, (300, 506+dy), (314, 500+dy), FH, -8 if up else -13)))
        t += .12
        up = not up
    sip = lambda a, b, back: [
        (a, KF(H, -100, (CUP[0]+8, CUP[1]-18), REST[1], FA, -8)),
        (a+.25, KF(H, -90, (350, 536), REST[1], FA, 10)),
        (b, KF(H, -88, (350, 534), REST[1], FA, 16)),
        (back, KF(H, -100, (CUP[0]+8, CUP[1]-18), REST[1], FA, -6)),
        (back+.2, KF(H, -92, REST[0], REST[1], FA, -2))]
    k += [
        (1.4, KF(hp, -92, (350, 560), (364, 556), FH, -4)),
        (T_IDEA, KF(hp, -90, (396, 456), (352, 590), FH, -6)),
        (1.85, KF(hp, -90, (396, 456), (352, 590), FH, -6)),
        (2.0, KF((380, 672), -100, (290, 590), (352, 600), ((368, 816), (392, 816)), -12)),
        (2.2, KF(H, -92, REST[0], REST[1], FA, -4)),
        (2.45, KF(H, -92, REST[0], REST[1], FA, -8)),
        (T_SQ0, KF(H, -112, (234, 566), (246, 560), FA, -14)),
        (2.8, KF(H, -112, (236, 568), (244, 562), FA, -14)),
        (T_SQUIRT-.05, KF(H, -112, (234, 566), (246, 560), FA, -14)),
        (T_SQUIRT+.08, KF((380, 674), -84, (358, 516), (446, 528), FA, 10)),
        (T_HOP-.12, KF((382, 690), -88, (360, 518), (440, 540), ((372, 816), (396, 816)), 6)),
        (T_HOP, KF((386, 652), -90, (362, 516), (448, 520), ((376, 790), (398, 784)), 4)),
        (T_HOP+.18, KF(H, -90, (360, 520), (430, 560), FA, 2)),
        (T_SUG0, KF(H, -108, (240, 536), (254, 546), FA, -12)),
        (4.2, KF(H, -108, (238, 540), (252, 550), FA, -14)),
        (T_DUMP, KF(H, -110, (244, 552), (256, 560), FA, -16)),
        (T_GASP, KF((376, 674), -86, (330, 472), (348, 466), FA, 6)),
        (5.05, KF(H, -90, (340, 480), (356, 474), FA, 2)),
        (T_CUP, KF(H, -100, (CUP[0]+8, CUP[1]-18), REST[1], FA, -8)),
        (T_TASTE, KF(H, -90, (350, 536), REST[1], FA, 12)),
        (T_PERFECT, KF(H, -90, (336, 590), (416, 560), FA, 0)),
        (6.25, KF(H, -100, (CUP[0]+8, CUP[1]-18), REST[1], FA, -4)),
        (6.45, KF(H, -92, REST[0], REST[1], FA, -2)),
    ]
    k += sip(T_SIP1-.15, T_SIP1+.25, T_SIP1+.45)
    k += sip(T_SIP2-.15, T_SIP2+.45, T_SIP2+.7)
    jl, jr = (JUG[0]+16, JUG[1]-44), (JUG[0]+2, JUG[1]-38)
    k += [
        (T_CHUG0, KF(H, -110, jl, jr, FA, -10)),
        (T_CHUG1, KF(H, -88, (348, 522), (336, 528), FA, 24)),
        (T_CHUG2, KF(H, -86, (350, 518), (338, 524), FA, 30)),
        (9.75, KF(H, -110, jl, jr, FA, -8)),
        (9.95, KF(H, -92, REST[0], REST[1], FA, -4)),
        (10.2, KF(H, -110, jl, jr, FA, -8)),
        (T_TIP, KF(H, -104, (276, 572), (262, 578), FA, -12)),
        (T_EMPTY, KF(H, -92, (330, 604), (318, 610), FA, -14)),
        (11.05, KF(H, -92, (330, 606), (318, 612), FA, -16)),
        (11.3, KF(H, -110, jl, jr, FA, -8)),
        (11.5, KF(H, -90, REST[0], REST[1], FA, 0)),
        (T_HIC-.08, KF(H, -90, (384, 640), (362, 646), FA, 2)),
        (T_HIC+.05, KF((372, 664), -90, (384, 630), (362, 636), ((360, 808), (384, 806)), 6)),
        (T_HIC+.2, KF(H, -90, (384, 640), (362, 646), FA, 2)),
        (T_WIND, KF((376, 672), -82, (390, 632), (368, 640), FA, 18)),
        (T_BURP, KF((380, 674), -100, (430, 612), (446, 640), FA, -16)),
        (T_BURP+.35, KF((380, 674), -98, (432, 616), (446, 640), FA, -14)),
        (13.1, KF(H, -90, REST[0], REST[1], FA, 4)),
        (DURATION, KF(H, -90, REST[0], REST[1], FA, 2)),
    ]
    k.sort(key=lambda x: x[0])
    return k


KEYS = keys()

EXPR = [(0, 'shock'), (.6, 'sad'), (T_IDEA-.05, 'grin'), (2.2, 'smug'), (T_SQ0, 'angry'), (T_SQUIRT, 'shock'),
        (T_SQUIRT+.35, 'angry'), (T_SUG0, 'neutral'), (T_DUMP, 'shock'), (5.1, 'sad'), (T_TASTE+.15, 'happy'),
        (T_PERFECT, 'grin'), (6.45, 'tired'), (T_SIP1+.05, 'happy'), (T_SIP1+.5, 'tired'), (T_SIP2+.1, 'happy'),
        (T_SIP2+.8, 'tired'), (T_CHUG1, 'happy'), (9.8, 'smug'), (T_HAND+.1, 'grin'), (T_EMPTY, 'shock'),
        (T_LEAVE+.1, 'sad'), (T_HIC, 'shock'), (T_WIND, 'neutral'), (T_BURP, 'shock'), (13.1, 'tired')]
LOOK = [(0, (-1, .2)), (T_IDEA, (0, -1)), (2.0, (-1, .6)), (T_SQ0, (-1, .5)), (T_SQUIRT, (1, 0)),
        (T_SUG0, (-1, .5)), (T_GASP, (-1, 0)), (T_TASTE, (-1, 0)), (T_PERFECT, (1, -.2)), (6.45, (-1, .1)),
        (T_CHUG1, (0, -1)), (9.8, (-1, .2)), (T_HAND, (-1, .3)), (T_TIP, (-1, .6)), (T_EMPTY, (-1, .2)),
        (T_LEAVE, (-1, .3)), (T_FAINT, (-1, .6)), (T_BURP, (-1, 0)), (13.1, (-1, .3))]


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), F)
    s['t'] = t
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
    hx = -27+shake
    p.poly([tr(hx-2, -8), tr(hx-9, -6), tr(hx-9, 6), tr(hx-2, 8)], '#f48ea4', stroke=PINK_D, width=1.2)
    def circ(dx, dy, r, c, **kw):
        p.poly(ell(*tr(dx, dy), r*s, r*s, n=16), c, **kw)
    for ny in (-3, 3):
        circ(hx-5.5, ny, 1.7, PINK_D)
    p.poly([tr(-12+shake, -17), tr(-4+shake, -27), tr(-1+shake, -15)], '#f48ea4', stroke=PINK_D, width=1.2)  # ear
    p.line([tr(26, -2), tr(31, -6), tr(30, 2), tr(34, 0)], PINK_D, 1.6)            # tail
    ex, ey = -15+shake, -6
    if mood in ('faint',):
        for d in (-1, 1):
            p.line([tr(ex-3, ey-3*d), tr(ex+3, ey+3*d)], INK, 1.8)
    elif mood in ('cover', 'squint'):
        p.line([tr(ex-4, ey), tr(ex+3, ey+1)], INK, 2)
        if mood == 'cover':
            p.line([tr(-8, 10), tr(ex+1, ey+3)], PINK_D, 7)                  # front leg raised to the eyes
            circ(ex+1, ey+1, 6, PINK_D)                                       # hoof over the eyes
            p.line([tr(ex+1, ey-4), tr(ex+1, ey+5)], PINK, 1.4)
    else:
        r = 6.2 if mood in ('wide', 'shake') else 4.4 if mood == 'hope' else 3.2
        circ(ex, ey, r, WHITE, stroke=INK, width=1.2)
        circ(ex-1.5, ey+.5, 1.5 if mood in ('wide', 'shake') else 1.7, INK)
        if mood in ('wide', 'shake'):
            p.line([tr(ex-6, ey-10), tr(ex+3, ey-12)], INK, 1.8)              # raised brow
            circ(hx-3, 11, 2.6, INK)                                          # gasping mouth
        if mood == 'hope':
            circ(ex-.8, ey-1.9, .8, WHITE)
    if mood in ('shake', 'wide', 'cover'):
        yy = 8*((t*1.7) % 1)
        circ(4, -24+yy, 3.2, '#7cc4ef')
        circ(-30, -18+yy*.7, 2.6, '#7cc4ef')
    if mood == 'shake':                                                       # "no-no-no" motion arcs
        for d in (-1, 1):
            p.line([tr(-38+d*2, -16), tr(-46, -6), tr(-38+d*2, 6)] if d < 0 else [tr(-6, -30), tr(4, -36), tr(14, -30)],
                   INK, 1.5, .7)


def oink_state(t, s):
    """(x, y, ang, mood) of Oink at time t."""
    if t < 1.4:
        a, b = s['hand'], s['farhand']
        gx, gy = point(a, b, .5)
        return gx+2, gy+16, 180., 'squint'
    if t < 1.92:                                   # held in the far hand only — the face stays clear
        fx, fy = s['farhand']
        q = clamp((t-1.4)/.12)
        return fx-6, fy+16, mix(180, 0, ease(q)), 'calm'
    if t < 2.15:
        q = ease((t-1.92)/.23)
        return mix(330, OINK[0], q), mix(600, OINK[1], q)-90*math.sin(math.pi*q), 0., 'wide'
    x, y = OINK
    if t < T_FAINT:
        mood, hop = 'calm', 0.
        if T_SQUIRT <= t < T_SQUIRT+.6 or T_DUMP <= t < T_DUMP+.6:
            mood = 'wide'
        if T_SIP1 <= t < T_SIP1+.9:
            mood, hop = 'wide', -10*bump_(t, T_SIP1+.1, .3)
        if T_SIP2 <= t < T_SIP2+1.0:
            mood = 'shake'
        if T_CHUG0+.1 <= t < 9.9:
            mood = 'cover'
        if T_HAND <= t:
            mood = 'hope'
        if T_EMPTY <= t:
            mood = 'wide'
        return x, y+hop, 0., mood
    if t < T_CTA:
        q = ease(clamp((t-T_FAINT)/.25))
        return x+4*q, y+4*q, mix(0, 180, q), 'faint'              # on its back, legs up
    return x, y, 0., 'front'


# ================================================================ props

def jug(p, cx, cy, level, ang=0.):
    """Glass pitcher: (cx, cy) = centre, 76 tall. Tilted far, the juice runs to the spout."""
    body = [(cx-22, cy-36), (cx+18, cy-36), (cx+24, cy+38), (cx-26, cy+38)]
    if level > 0:
        if abs(ang) < 50:
            top = mix(cy+38, cy-30, level)
            f = clamp((top-(cy-36))/74)
            fill = [(mix(cx-22, cx-26, f), top), (mix(cx+18, cx+24, f), top), (cx+24, cy+38), (cx-26, cy+38)]
        else:
            bot = mix(cy-36, cy+38, clamp(level*1.1))
            f = clamp((bot-(cy-36))/74)
            fill = [(cx-22, cy-36), (cx+18, cy-36), (mix(cx+18, cx+24, f), bot), (mix(cx-22, cx-26, f), bot)]
        p.poly(rot_pts(fill, cx, cy, ang), LEMON, a=.92)
    p.poly(rot_pts(body, cx, cy, ang), '#dff3fb', stroke='#8fb6c4', width=2, a=.45)
    p.line(rot_pts([(cx-22, cy-36), (cx-30, cy-42)], cx, cy, ang), '#8fb6c4', 2.5)        # spout
    p.line(rot_pts([(cx+19, cy-28), (cx+34, cy-22), (cx+34, cy+16), (cx+23, cy+22)], cx, cy, ang), '#8fb6c4', 4)
    p.line(rot_pts([(cx-16, cy-26), (cx-18, cy+26)], cx, cy, ang), '#ffffff', 3, .6)


def cup(p, cx, cy, full=0., ang=0.):
    pts = [(cx-9, cy-14), (cx+9, cy-14), (cx+7, cy+12), (cx-7, cy+12)]
    p.poly(rot_pts(pts, cx, cy, ang), '#f5f5f5', stroke='#c0c4c8', width=1.2)
    p.poly(rot_pts([(cx-8.6, cy-6), (cx+8.6, cy-6), (cx+8, cy-1), (cx-8, cy-1)], cx, cy, ang), '#f06d5b')
    if full > 0:
        p.poly(rot_pts([(cx-8, cy-13+4*(1-full)), (cx+8, cy-13+4*(1-full)), (cx+8, cy-11), (cx-8, cy-11)], cx, cy, ang),
               LEMON)


def lemon(p, x, y, r=11, ang=0.):
    p.poly(ell(x, y, r, r*.75, ang), LEMON, stroke=LEMON_D, width=1.2)
    p.poly(rot_pts([(x-r-4, y-1), (x-r, y-3), (x-r, y+3)], x, y, ang), LEMON_D)


def lemon_bag(p, t):
    if t < T_BAG-.25:
        return
    q = clamp((t-(T_BAG-.25))/.25)
    x, y = LEMONS[0], mix(LEMONS[1]-300, LEMONS[1], q*q)
    if t >= T_BURP+.05:                       # the burp blows the bag away too
        k = clamp((t-T_BURP-.05)/.6)
        if k >= 1:
            return
        x, y = x+260*k, y-560*k+150*k*k
    p.poly([(x-26, y), (x-22, y-34), (x+22, y-34), (x+26, y)], '#c79a5f', stroke='#9c7442', width=1.5)
    for dx, dy in ((-12, -38), (2, -42), (14, -37)):
        lemon(p, x+dx, y+dy, 10)
    world_text(p, (x, y-15), '$3', 13, (90, 60, 30, 255))


@lru_cache(maxsize=8)
def sign_sprite(px_w):
    w, h = px_w, round(px_w*.42)
    im = Image.new('RGBA', (w, h))
    p = Painter(im)
    p.scale = 1
    p.d.rounded_rectangle((0, 0, w-1, h-1), radius=round(h*.12), fill=(255, 248, 225, 255),
                          outline=(196, 150, 70, 255), width=max(2, round(w*.02)))
    p.d.text((w/2, h*.34), 'LEMONADE', font=font(round(h*.3)), anchor='mm', fill=(220, 160, 20, 255))
    p.d.text((w/2, h*.74), '$1', font=font(round(h*.36)), anchor='mm', fill=(214, 64, 52, 255))
    return im


def sign(p, im, t):
    if t < T_SIGN-.2:
        return
    x0, y0, x1, y1 = SIGN
    cx, cy, ang = (x0+x1)/2, (y0+y1)/2, 0.
    if t < T_SIGN:
        q = clamp((t-(T_SIGN-.2))/.2)
        cy = mix(cy-420, cy, q*q)
    elif t >= T_BURP:
        q = clamp((t-T_BURP)/.75)
        cx, cy, ang = cx+300*q, cy-620*q+120*q*q, 540*q
        if q >= 1:
            return
    elif t < T_SIGN+.15:
        cy += 6*math.sin((t-T_SIGN)*40)*(1-(t-T_SIGN)/.15)
    wpx = max(8, round((x1-x0)*p.scale*p.zoom))
    spr = sign_sprite(wpx)
    if ang:
        spr = spr.rotate(ang, expand=True, resample=Image.Resampling.BICUBIC)
    px, py = p.p((cx, cy))
    im.paste(spr, (round(px-spr.width/2), round(py-spr.height/2)), spr)


def bulb(p, t, s):
    if not T_IDEA-.05 <= t < 2.1:
        return
    hx, hy = s['head']
    q = clamp((t-(T_IDEA-.05))/.08)
    x, y = hx-8, hy-78
    p.glow(x, y, 46*q, '#fff3a0', .8)
    p.ellipse((x-13*q, y-15*q, x+13*q, y+11*q), '#ffe55c', stroke='#d2a900', width=1.5)
    p.rect((x-6, y+10*q, x+6, y+18*q), '#9aa0a6')
    for k in range(7):
        a = math.pi+k*math.pi/6
        p.line([(x+22*math.cos(a), y+22*math.sin(a)), (x+32*q*math.cos(a), y+32*q*math.sin(a))], '#f4bd35', 3)


def moth(p, t, s):
    if not T_MOTH <= t < 1.6:
        return
    a, b = s['hand'], s['farhand']
    gx, gy = point(a, b, .5)
    q = .12+(t-T_MOTH)/1.6*.88
    x = gx+2+120*q+14*math.sin(q*9)
    y = gy+40-180*q+10*math.sin(q*13)
    fl = abs(math.sin(t*38))
    p.poly([(x, y), (x-12, y-10*fl-2), (x-14, y+4)], '#9b958c')
    p.poly([(x, y), (x+12, y-10*fl-2), (x+14, y+4)], '#aaa49a')
    p.ellipse((x-2.5, y-3, x+2.5, y+6), '#6f6a62')


def squirt(p, t, s):
    if not T_SQUIRT-.04 <= t < T_SQUIRT+.3:
        return
    q = clamp((t-T_SQUIRT+.04)/.1)
    a, b = s['hand'], s['farhand']
    gx, gy = point(a, b, .5) if t < T_SQUIRT+.06 else (240, 562)
    hx, hy = s['head']
    ex, ey = hx-14, hy-4
    if t < T_SQUIRT+.14:
        p.line([(gx+4, gy-8), (mix(gx+4, ex, q), mix(gy-8, ey, q)-22*math.sin(math.pi*q))], '#ffe14a', 9)
    if t >= T_SQUIRT:
        k2 = clamp((t-T_SQUIRT)/.3)
        p.poly(ell(ex, ey, 13, 11), '#ffe14a', a=1-k2*.6)
        for k in range(7):
            ang = -2.8+k*.45
            d = 18+14*k2
            p.ellipse((ex+d*math.cos(ang)-4, ey+d*math.sin(ang)-4, ex+d*math.cos(ang)+4, ey+d*math.sin(ang)+4),
                      '#ffe14a', a=1-k2*.7)


def sugar(p, t, s):
    jx, jy = JUG[0], JUG[1]-38
    if T_SUG0 <= t < T_DUMP:
        a, b = s['hand'], s['farhand']
        gx, gy = point(a, b, .5)
        tilt = mix(0, -70, ease(clamp((t-T_SUG0)/.35)))
        bag = [(gx-14, gy-22), (gx+14, gy-22), (gx+16, gy+18), (gx-16, gy+18)]
        p.poly(rot_pts(bag, gx, gy, tilt), '#f2efe6', stroke='#b9b2a2', width=1.3)
        if t > T_SUG0+.3:
            for k in range(12):
                yy = gy+((t*4+k/12) % 1)*(jy-40-gy)
                p.ellipse((jx+10-2+2*math.sin(k), yy-2, jx+10+2+2*math.sin(k), yy+2), '#ffffff')
    if t >= T_DUMP and t < 6.3:
        q = clamp((t-T_DUMP)/.25)
        heap = min(1., q)*clamp((6.3-t)/.35)                     # stirred in before the waiting
        if heap > 0:
            p.poly(ell(jx-2, jy-40, 34*heap, 22*heap), '#fbfbf8', stroke='#e1ddd2', width=1.4)
            p.ellipse((jx-14, jy-56, jx-4, jy-50), '#ffffff', a=heap)
        if q < 1:
            by = mix(jy-150, jy-48, q*q)
            p.poly(rot_pts([(jx-14, by-22), (jx+14, by-22), (jx+16, by+18), (jx-16, by+18)], jx, by, 180*q),
                   '#f2efe6', stroke='#b9b2a2', width=1.3)


def jug_level(t):
    lv = 0. if t < T_SQUIRT else .35 if t < T_DUMP else .78
    if t >= T_SIP1:
        lv -= .08
    if t >= T_SIP2:
        lv -= .12
    if t >= T_CHUG1:
        lv *= 1-clamp((t-T_CHUG1)/(T_CHUG2-T_CHUG1))
    return max(lv, 0.)


def jug_now(p, t, s):
    held = (T_CHUG0+.05 <= t < 9.72) or (10.25 <= t < 11.28)
    if not held:
        jug(p, JUG[0], JUG[1]-38, jug_level(t))
        return
    a, b = s['hand'], s['farhand']
    gx, gy = point(a, b, .5)
    if t < 9.72:
        ang = mix(0, 118, ease(clamp((t-T_CHUG0)/.35)))
        if t > 9.5:
            ang = mix(118, 0, ease(clamp((t-9.5)/.2)))
        jug(p, gx-10, gy+6, jug_level(t), ang)
    else:
        ang = 0.
        if t < T_EMPTY:
            ang = mix(0, -100, ease(clamp((t-10.25)/.25)))
        elif t < 11.05:
            ang = mix(-100, -20, ease(clamp((t-T_EMPTY)/.2)))
        jx, jy = gx-16, gy+10
        jug(p, jx, jy, 0., ang)
        if T_TIP+.05 <= t < T_EMPTY+.35:                       # one big lonely drop
            q = clamp((t-T_TIP-.05)/.5)
            sx, sy = rot_pts([(jx-30, jy-42)], jx, jy, mix(-100, -60, q))[0]
            dy = 90*q*q
            p.poly(ell(sx, sy+dy, 5, 7, n=16), LEMON, stroke=LEMON_D, width=1)
            p.ellipse((sx-2.5, sy+dy-4, sx-.5, sy+dy-1), '#fff6b0')


def cup_now(p, t, s):
    if T_BURP <= t:
        q = clamp((t-T_BURP)/.6)
        if q < 1:
            cup(p, CUP[0]+200*q, CUP[1]-14-520*q+200*q*q, 0., 720*q)
        return
    sips = ((T_CUP, 6.25), (T_SIP1-.15, T_SIP1+.45), (T_SIP2-.15, T_SIP2+.7))
    for a, b in sips:
        if a+.03 <= t < b:
            hx, hy = s['hand']
            ang = 0.
            if t > a+.2:
                ang = -80 if b-t > .2 else mix(-80, 0, (.2-(b-t))/.2)
            cup(p, hx-4, hy-2, 1. if t < a+.35 else 0., ang)
            return
    cup(p, CUP[0], CUP[1]-13, 0.)


def lemon_held(p, t, s):
    if T_SQ0-.05 <= t < T_SQUIRT+.1:
        a, b = s['hand'], s['farhand']
        gx, gy = point(a, b, .5)
        sq = .75+.1*math.sin(t*30) if t > T_SQ0+.1 else 1.
        p.poly(ell(gx-2, gy+4, 12, 9*sq, -20), LEMON, stroke=LEMON_D, width=1.2)


def customer(p, im, t):
    if not T_HAND-.15 <= t < T_LEAVE+.35:
        return
    if t < T_HAND:
        q = ease(clamp((t-(T_HAND-.15))/.15))
    elif t < T_LEAVE:
        q = 1.
    else:
        q = 1-ease(clamp((t-T_LEAVE)/.3))
    x = mix(-60, 150, q)
    y = 548+5*math.sin(t*3)
    p.line([(-80, y+30), (x-40, y+6)], '#2d5d9f', 22, caps=True)                 # sleeve
    p.line([(-80, y+30), (x-40, y+6)], '#3f78c4', 17, caps=True)
    p.line([(x-40, y+6), (x-6, y)], '#2a2a33', 15, caps=True)
    p.line([(x-40, y+6), (x-6, y)], '#f7f7f4', 10, caps=True)
    p.ellipse((x-11, y-10, x+9, y+10), '#f7f7f4', stroke='#2a2a33', width=2)
    for k in range(3):
        p.line([(x+4, y-6+k*5), (x+11, y-6+k*5)], '#2a2a33', 1.5)
    p.ellipse((x+4, y-30, x+26, y-8), '#f4bd35', stroke='#b8860b', width=2)
    world_text(p, (x+15, y-19), '$', 13, (150, 100, 10, 255))


def sweat(p, t, s):
    if not (6.45 <= t < T_CHUG0 or T_EMPTY <= t < 11.9):
        return
    hx, hy = s['head']
    for k, (dx, dy) in enumerate(((30, -2), (34, 18), (-26, 8))):
        yy = hy+dy+10*((t*1.2+k*.37) % 1)
        p.ellipse((hx+dx-3, yy-5, hx+dx+3, yy+4), '#7cc4ef')


def burp_wave(p, t, s):
    if not T_BURP <= t < T_BURP+.7:
        return
    q = (t-T_BURP)/.7
    hx, hy = s['head']
    mx, my = hx-26, hy+12
    p.poly(ell(mx+4, my, 11, 14), INK)                            # wide-open mouth
    p.poly(ell(mx+4, my+6, 7, 5), '#e36a6a')
    for k in range(3):
        r = 24+300*clamp(q-k*.1)
        if r <= 26:
            continue
        pts = [(mx-r*math.cos(a), my+r*math.sin(a)*.85) for a in np.linspace(-1.0, 1.0, 18)]
        p.line(pts, '#b9e0a8', 11-2*k, a=.75*(1-q))
        p.line(pts, '#ffffff', 3, a=.6*(1-q))


def hud(im, t):
    """Series counter, screen space (safe zone: top middle). Big in the CTA, ticks -$3 -> -$2 on the like."""
    p = Painter(im)
    cta_on = t >= T_CTA
    neg3 = t >= T_BAG
    val = '-$3' if neg3 else '$0'
    if t >= T_COIN:
        val = '-$2'
    flash = (T_BAG <= t < T_BAG+.4) or (T_LEAVE+.1 <= t < T_LEAVE+1.0 and int((t-T_LEAVE-.1)/.15) % 2 == 0)
    sc = 1.15 if flash and t > T_LEAVE else 1.
    if cta_on:
        sc = 1.25*(1+.12*bump_(t, T_COIN, .25))
    w, h = 236*sc, 40*sc
    cy = 262 if cta_on else 256
    x0, y0 = 270-w/2, cy-h/2
    bg = '#c62828' if flash else '#1d2a24'
    p.rect((x0, y0, x0+w, y0+h), bg, a=.85, radius=20*sc)
    col = (255, 255, 255, 255) if flash else ((255, 96, 84, 255) if neg3 else (255, 255, 255, 255))
    p.d.text(p.p((x0+20*sc, cy)), val, font=font(round(22*sc*p.scale)), anchor='lm', fill=col)
    p.d.text(p.p((x0+w-18*sc, cy)), '/ $1,000,000', font=font(round(17*sc*p.scale)), anchor='rm',
             fill=(244, 189, 53, 255))
    if T_COIN <= t < T_COIN+.8:                                  # "+$1" floats up from the counter
        k = (t-T_COIN)/.8
        p.d.text(p.p((x0+w+34, cy-14*k)), '+$1', font=font(round(40*p.scale)), anchor='mm',
                 fill=(120, 230, 120, round(255*(1-k))))


def cta(im, t):
    if t < T_CTA+.15:
        return
    p = Painter(im)
    q = ease(clamp((t-(T_CTA+.15))/.15))
    # like button (left) and SUBSCRIBE (right) on one row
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
    gx, gy = bx+bw/2+30, by                                       # bell, 48 px
    ring = 18*math.sin((t-T_PRESS)*28)*math.exp(-2.5*(t-T_PRESS)) if t >= T_PRESS else 0.
    bell = rot_pts([(gx-17, gy+12), (gx-14, gy-6), (gx-7, gy-17), (gx+7, gy-17), (gx+14, gy-6), (gx+17, gy+12)],
                   gx, gy-20, ring)
    p.poly(bell, '#f4bd35', stroke='#b8860b', width=2)
    p.ellipse((gx-5, gy+10, gx+5, gy+20), '#b8860b')
    # cursor: comes in, presses LIKE, then SUBSCRIBE, then leaves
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
    x, y = OINK[0], mix(OINK[1]-105, OINK[1]-34, q*q)
    p.poly(ell(x, y, 13, 13, n=20), '#f4bd35', stroke='#b8860b', width=2)
    world_text(p, (x, y), '$', 14, (150, 100, 10, 255))


# ================================================================ set

def backdrop(p):
    p.rect((-20, -20, 560, GROUND), '#9fd6f2')
    p.rect((-20, 380, 560, GROUND), '#bfe6f7')
    # sun
    p.ellipse((380, 40, 500, 160), '#ffe680')
    p.ellipse((395, 55, 485, 145), '#fff2a8')
    # houses
    p.rect((-20, 430, 120, 720), '#f2c89a', stroke='#d9a978', width=2)
    p.poly([(-30, 430), (50, 360), (130, 430)], '#c9604c')
    p.rect((20, 500, 70, 560), '#bfe4f4', stroke='#d9a978', width=3)
    p.rect((400, 470, 560, 720), '#cfe0b8', stroke='#a9bf8c', width=2)
    p.poly([(390, 470), (480, 400), (570, 470)], '#7b8fa6')
    p.rect((440, 520, 490, 580), '#bfe4f4', stroke='#a9bf8c', width=3)
    # fence
    p.rect((-20, 690, 560, 700), '#ffffff', a=.9)
    for x in range(-10, 560, 28):
        p.poly([(x, 742), (x, 668), (x+8, 658), (x+16, 668), (x+16, 742)], '#ffffff', stroke='#d6d0c4', width=1)
    p.rect((-20, 742, 560, GROUND), '#8ccf6a')
    # sidewalk
    p.rect((-20, GROUND, 560, 980), '#d9d3c7')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#c4bdb0', 1.5)


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    backdrop(Painter(im, z, off))
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1220).normal(0, 1.1, (h, width, 1))
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.07*np.abs(xx)**2
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


def heat(p, t):
    if not 6.4 <= t < T_HAND:
        return
    for k in range(4):
        x = 90+k*70
        y = 380-((t*40+k*30) % 120)
        pts = [(x+6*math.sin((y+i*8)/9+t*5), y+i*8) for i in range(8)]
        p.line(pts, '#ffffff', 2, .35)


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
        if mood == 'faint':
            p.line([(ex-3*s, ey-3*s), (ex+3*s, ey+3*s)], INK, 2)
            p.line([(ex-3*s, ey+3*s), (ex+3*s, ey-3*s)], INK, 2)
            continue
        r = 5*s
        p.poly(ell(ex, ey, r, r, n=18), WHITE, stroke=INK, width=1.2)
        p.poly(ell(ex, ey+1*s, 2.6*s, 2.6*s, n=14), INK)
        p.poly(ell(ex-1*s, ey-1*s, 1*s, 1*s, n=10), WHITE)
    if mood == 'happy':
        p.line([(x-6*s, y+15*s), (x, y+18*s), (x+6*s, y+15*s)], INK, 1.8)


def bump_(t, at, w):
    q = (t-at)/w
    return math.sin(math.pi*q) if 0 < q < 1 else 0.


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


def yank(p, t):
    """Loop: Stick's hand grabs Oink and flips it upside down — back to frame 0."""
    if t < T_YANK:
        return None
    q = clamp((t-T_YANK)/(DURATION-T_YANK))
    x, y = OINK[0]+40*q, OINK[1]-170*ease(q)
    hx, hy = x+70-30*q, y-24
    p.line([(hx+200, hy-60), (hx+20, hy)], '#2a2a33', 16, caps=True)
    p.line([(hx+200, hy-60), (hx+20, hy)], '#f7f7f4', 11, caps=True)
    return x, y, 180*ease(q)


def stand(p, t):
    """The stand appears with the BIG IDEA (not before)."""
    if t < T_STAND:
        return
    k = clamp((t-T_STAND)/.16)
    k = 1-(1-k)**3
    x0, y0, x1, y1 = STAND
    def Y(y):
        return y1-(y1-y)*k
    p.rect((x0, Y(y0), x1, y1), '#e8b36a', stroke='#b98244', width=2)
    for xx in range(x0+18, x1, 36):
        p.line([(xx, Y(y0+6)), (xx, y1)], '#d39c55', 2)
    p.rect((x0-8, Y(y0-10), x1+8, Y(y0+4)), '#f6d39b', stroke='#b98244', width=2)
    for xx in (x0+4, x1-10):
        p.rect((xx, Y(412), xx+6, Y(y0-10)), '#b98244')
    for i in range(7):
        xa = x0-12+i*(x1-x0+24)/7
        xb = xa+(x1-x0+24)/7
        c = '#f04f5a' if i % 2 == 0 else '#ffffff'
        p.poly([(xa, Y(404)), (xb, Y(404)), (xb, Y(440)), (xa, Y(440))], c)
        p.ellipse((xa, Y(426), xb, max(Y(452), Y(426)+1)), c)
    p.rect((x0-12, Y(396), x1+12, Y(406)), '#d63a46')


def shell_fall(p, t, s):
    """The only thing in the piggy bank: a shell (channel signature) — falls out with the moth."""
    if t < .15:
        a, b = s['hand'], s['farhand']
        gx, gy = point(a, b, .5)
        shell(p, gx+6, gy-6, 1.1)
        return
    a, b = s['hand'], s['farhand']
    gx, gy = point(a, b, .5) if t < .9 else (300, 500)
    q = clamp((t-.15)/.55)
    x, y = mix(310, 300, q), mix(506, 830, q*q)
    if t < .7:
        shell(p, x, y, 1.1)
    else:
        shell(p, 300, 830, 1.1)


CAM = [(0, (4.0, 346, 514)), (1.35, (4.2, 344, 512)), (T_IDEA, (2.6, 372, 492)), (1.9, (2.6, 372, 498)),
       (2.12, (1.5, 238, 600)), (2.6, (1.5, 238, 600)), (T_SQ0+.15, (2.0, 272, 576)), (T_SQUIRT+.1, (2.2, 318, 552)),
       (T_HOP+.3, (2.1, 300, 562)), (T_SUG0+.1, (2.0, 270, 566)), (T_GASP, (2.1, 296, 560)), (T_CUP, (2.0, 286, 580)),
       (T_PERFECT, (2.7, 340, 540)), (6.3, (2.7, 340, 540)), (6.5, (1.5, 236, 596)), (6.62, (1.5, 236, 596)),
       (6.85, (2.6, 340, 540)), (7.15, (2.6, 340, 540)), (7.3, (3.2, 100, 600)), (7.55, (3.2, 100, 600)),
       (7.75, (2.8, 350, 525)), (8.3, (2.8, 350, 525)), (8.45, (3.2, 100, 600)), (8.65, (3.2, 100, 600)),
       (8.8, (2.2, 300, 560)), (9.4, (2.2, 300, 560)), (9.55, (3.2, 100, 600)), (9.75, (3.2, 100, 600)),
       (T_HAND, (1.45, 236, 596)), (T_TIP, (1.6, 262, 590)), (T_EMPTY+.05, (2.4, 316, 566)), (11.1, (2.4, 316, 566)),
       (T_LEAVE+.25, (1.5, 236, 600)), (12.2, (1.5, 236, 600)), (T_WIND, (2.6, 330, 545)), (13.0, (2.6, 330, 545)),
       (T_CTA+.25, (3.0, 104, 565)), (DURATION, (3.1, 104, 566))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    sh = 0.
    for at, amp in ((T_SIGN, 7.), (T_SQUIRT, 5.), (T_DUMP+.25, 5.), (T_FAINT+.25, 5.), (T_BURP, 16.), (T_COIN, 3.)):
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
    heat(p, t)
    s = hero(t)
    stand(p, t)
    if t < 1.0:
        shell_fall(p, t, s)
    elif t < T_CTA:
        shell(p, 300, 830, 1.1)
    lemon_bag(p, t)
    sign(p, im, t)
    if t >= 1.92:
        ox, oy, oa, om = oink_state(t, s)
        if om != 'front':
            oink(p, ox, oy, oa, om, t, 1.4 if t >= 2.15 else 1.)
        else:
            yk = yank(p, t)
            if yk:
                oink(p, yk[0], yk[1], yk[2], 'wide', t, 1.4)
            else:
                oink_front(p, ox, oy-4*bump_(t, T_COIN, .25), 'happy' if t >= T_COIN else 'hope', t)
    coin_drop(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8a7a60', a=.3)
    held_jug = (T_CHUG0+.05 <= t < 9.72) or (10.25 <= t < 11.28)
    if not held_jug:
        jug_now(p, t, s)
    if t >= T_DUMP:
        sugar(p, t, s)
    customer(p, im, t)
    draw_actor(im, s, zr, off, halo=(240, 248, 250), strength=.7)
    sweat(p, t, s)
    if held_jug:
        jug_now(p, t, s)
    cup_now(p, t, s)
    lemon_held(p, t, s)
    if t < T_DUMP:
        sugar(p, t, s)
    squirt(p, t, s)
    if t < 1.92:
        ox, oy, oa, om = oink_state(t, s)
        oink(p, ox, oy, oa, om, t)
    moth(p, t, s)
    bulb(p, t, s)
    burp_wave(p, t, s)
    if T_BURP <= t < T_BURP+.1:
        p.rect((-20, -20, 560, 980), '#ffffff', a=.3*(1-(t-T_BURP)/.1))
    im = im if im.mode == 'RGB' else im.convert('RGB')
    hud(im, t)
    cta(im, t)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=1.4, hit=.05, lines=[(186, 28, [('STICK INC. #1', WHITE)], 0), (124, 74, [('BROKE.', GOLD)], 0)]),
    dict(start=T_IDEA, end=2.5, hit=T_IDEA+.1, lines=[(124, 62, [('BIG ', WHITE), ('IDEA.', GOLD)], 0)]),
    dict(start=T_PERFECT-.1, end=6.45, hit=T_PERFECT, lines=[(124, 70, [('PERFECT.', GOLD)], 0)]),
    dict(start=T_HAND+.05, end=T_EMPTY+.3, hit=T_HAND+.2, lines=[(124, 62, [('ONE, PLEASE.', WHITE)], 0)]),
    dict(start=T_LEAVE+.1, end=T_WIND+.05, hit=T_LEAVE+.2, lines=[(124, 60, [('PROFIT: ', WHITE), ('-$3', '#ff6054')], 0)]),
    dict(start=T_BURP, end=13.2, hit=T_BURP+.05, lines=[(124, 84, [('BUUURP!', GOLD)], 0)]),
    dict(start=T_CTA+.1, end=T_YANK, hit=T_COIN, lines=[(150, 56, [('LIKE', GOLD), (' = +$1', WHITE)], 0),
                                                        (204, 28, [("FOR STICK'S MILLION", WHITE)], .05)]),
    dict(start=T_NEXT, end=T_YANK, hit=T_NEXT+.15, lines=[(470, 40, [('NEXT: ', WHITE), ('THE LOAN', GOLD)], 0)]),
]


# ================================================================ sound

import sound as S  # noqa: E402
from sound import (tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, pat, click_metal,  # noqa: E402
                   bell_ring)


def voice(d, f0, f1, vib=0., lo=200, hi=2400):
    t = tt(d)
    f = f0+(f1-f0)*t/d+vib*np.sin(2*np.pi*7*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k for k in range(1, 6))
    return fade(bp(v, lo, hi)*.5, .02, .06)


def hollow(d=.09):
    t = tt(d)
    return fade(np.sin(2*np.pi*340*t)*np.exp(-40*t)+bp(noise(d), 500, 1500)*np.exp(-50*t)*.5, .001, .02)


def flutter(d=1.):
    t = tt(d)
    return fade(bp(noise(d), 200, 900)*(.5+.5*np.sign(np.sin(2*np.pi*24*t)))*.5, .05, .2)


def squish(d=.25):
    t = tt(d)
    return fade(bp(noise(d), 1200, 5000)*np.exp(-12*t), .002, .05)


def pour(d):
    t = tt(d)
    return fade(bp(noise(d), 2500, 7000)*(.6+.4*np.sin(2*np.pi*13*t))*.5, .05, .1)


def slurp(d=.4):
    t = tt(d)
    return fade(bp(noise(d), 600, 2600)*(.5+.5*np.sin(2*np.pi*(9+20*t)*t))*.7, .02, .06)


def glug(d=.14, f=160):
    t = tt(d)
    return fade(np.sin(2*np.pi*(f+260*t)*t)*np.exp(-14*t), .003, .03)


def buzzer(d=.45):
    t = tt(d)
    return fade(np.sign(np.sin(2*np.pi*110*t))*.25+np.sign(np.sin(2*np.pi*116*t))*.25, .005, .05)


def burp(d=.85):
    t = tt(d)
    f = 62+18*np.sin(2*np.pi*3*t)+10*np.exp(-4*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k**.7 for k in range(1, 14))
    rough = 1+.6*bp(noise(d), 20, 60)/ (np.max(np.abs(bp(noise(d), 20, 60)))+1e-9)
    return fade(bp(v*rough, 60, 1800)*np.exp(-.8*t)*.9, .01, .18)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 70, .6), 0.0, .6, 0, 'hook sting: loud thump on frame 0', 'foley')
    add(fx, pluck(midi(45), .5, .4), 0.0, .3, 0, 'hook sting: low pluck', 'foley')
    for i, at in enumerate(np.arange(.12, 1.35, .24)):
        add(fx, hollow(), at, .45, -.1, 'empty piggy bank: hollow tok' if i == 0 else None, 'foley')
    add(fx, flutter(1.0), T_MOTH, .25, .2, 'moth flutters out of the slot', 'foley')
    add(fx, voice(.6, 260, 170), .75, .25, 0, 'Stick: sad sigh', 'voice')
    add(fx, bell_ring(.8, 1760), T_IDEA, .25, 0, 'DING: idea', 'foley')
    add(fx, voice(.3, 220, 330), T_IDEA+.1, .22, 0, 'Stick: ooh!', 'voice')
    add(fx, whoosh(.25, 300, 2000), T_SIGN-.2, .35, -.2, 'sign falls', 'foley')
    add(fx, clunk(.3, 150), T_SIGN, .7, -.1, 'SLAM: LEMONADE $1 sign lands', 'foley')
    add(fx, thump(.25, 90, .4), T_BAG, .55, -.4, 'bag of lemons thuds down', 'foley')
    for i, n in enumerate((76, 72, 67)):
        add(fx, pluck(midi(n), .3, 1.), T_BAG+.05+i*.08, .16, .2, 'reverse cash register: -$3' if i == 0 else None, 'foley')
    add(fx, squish(.35), T_SQ0+.1, .3, -.2, 'lemon squeeze', 'foley')
    add(fx, squish(.15), T_SQUIRT, .6, .1, 'PSSHT: juice squirts', 'foley')
    add(fx, voice(.35, 440, 260), T_SQUIRT+.06, .32, .1, 'Stick: AH! (eye)', 'voice')
    add(fx, thump(.15, 120, .3), T_HOP+.18, .3, 0, 'lands from the hop', 'foley')
    add(fx, pour(T_DUMP-T_SUG0-.3), T_SUG0+.3, .35, -.1, 'sugar pours', 'foley')
    add(fx, thump(.3, 80, .2), T_DUMP+.22, .6, -.1, 'FWUMP: whole sugar bag falls in', 'foley')
    add(fx, voice(.3, 300, 420), T_GASP-.05, .25, 0, 'Stick: gasp', 'voice')
    add(fx, click_metal(.05, 2400), T_CUP+.05, .25, -.1, 'picks up the cup', 'foley')
    add(fx, slurp(.35), T_TASTE, .4, 0, 'slurp', 'foley')
    for i, n in enumerate((72, 76, 79, 84)):
        add(fx, pluck(midi(n), .6, 1.), T_PERFECT+i*.07, .14, 0, 'perfect arpeggio' if i == 0 else None, 'foley')
    add(fx, voice(.5, 220, 330), T_PERFECT, .22, 0, 'Stick: mmm!', 'voice')
    add(fx, slurp(.3), T_SIP1+.12, .35, 0, 'sip', 'foley')
    add(fx, slurp(.6), T_SIP2+.1, .4, 0, 'bigger slurp', 'foley')
    for i in range(9):
        add(fx, glug(.2, 140+10*(i % 3)), T_CHUG1+i*.065, .5, 0, 'GLUG GLUG: chugs the whole jug (0.6 s)' if i == 0 else None, 'foley')
    add(fx, voice(.4, 200, 160), T_CHUG2+.1, .2, 0, 'Stick: ahh', 'voice')
    add(fx, click_metal(.06, 2600), T_HAND+.05, .35, -.5, 'customer coin jingle', 'foley')
    add(fx, click_metal(.06, 3100), T_HAND+.13, .25, -.5, None, 'foley')
    add(fx, voice(.3, 260, 360), T_HAND+.2, .22, 0, 'Stick: oh! a customer', 'voice')
    add(fx, pluck(midi(88), .5, 1.), T_TIP+.3, .35, 0, 'PLINK: one last drop', 'foley')
    add(fx, voice(.3, 380, 300), T_EMPTY+.05, .25, 0, 'Stick: uh-oh', 'voice')
    add(fx, whoosh(.3, 400, 1800), T_LEAVE, .25, -.5, 'customer takes the coin back', 'foley')
    add(fx, buzzer(), T_LEAVE+.1, .3, 0, 'error buzzer: PROFIT -$3', 'foley')
    add(fx, whoosh(.3, 300, 1500), T_FAINT, .2, .2, 'Oink faints', 'foley')
    add(fx, thump(.2, 110, .3), T_FAINT+.25, .45, .2, 'thud: Oink on its back', 'foley')
    add(fx, voice(.12, 500, 640), T_HIC, .3, 0, 'Stick: hic!', 'voice')
    add(fx, burp(.85), T_BURP, 1.0, 0, 'BUUURP: giant burp', 'voice')
    add(fx, thump(.5, 55, .5), T_BURP, .6, 0, 'burp boom', 'foley')
    add(fx, whoosh(.6, 300, 3000), T_BURP+.05, .45, -.4, 'sign and cup fly away', 'foley')
    add(fx, clunk(.3, 160), T_BURP+.72, .25, -.7, 'sign lands far away', 'foley')
    add(fx, whoosh(.25, 600, 2500), T_CTA, .25, 0, 'cut to Oink: whoosh', 'foley')
    add(fx, voice(.3, 520, 700, lo=400, hi=3500), T_CTA+.2, .18, 0, 'Oink: hopeful squeak', 'voice')
    add(fx, click_metal(.05, 1500), T_THUMB, .5, -.2, 'LIKE click', 'foley')
    add(fx, pluck(midi(84), .3, 1.), T_THUMB+.02, .25, -.2, 'like pop', 'foley')
    add(fx, bell_ring(.9, 2093), T_COIN, .45, 0, 'CLINK: coin into Oink, counter -$3 -> -$2', 'foley')
    add(fx, click_metal(.05, 1500), T_PRESS, .5, .2, 'SUBSCRIBE click', 'foley')
    add(fx, bell_ring(1.0, 1568), T_PRESS+.05, .4, .2, 'notification bell rings', 'foley')
    add(fx, thump(.2, 90, .5), T_NEXT, .35, 0, 'NEXT: THE LOAN sting', 'foley')
    add(fx, whoosh(.4, 300, 2500), T_YANK, .45, .3, 'Stick snatches Oink again (loops into frame 0)', 'foley')
    add(fx, whoosh(.25, 600, 2500), T_CTA, .25, 0, 'Oink hops up', 'foley')
    add(fx, bell_ring(.9, 2093), T_COIN, .4, 0, 'CLINK: coin into Oink', 'foley')
    add(fx, click_metal(.05, 1500), T_PRESS, .5, 0, 'subscribe button click', 'foley')
    add(fx, bell_ring(1.0, 1568), T_PRESS+.05, .35, .1, 'notification bell', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    street = lp(S.RNG.normal(size=S.N), 400)
    amb += (street*.02)[:, None]
    t = np.arange(S.N)/S.SR
    cic = bp(S.RNG.normal(size=S.N), 4500, 7000)*(.5+.5*np.sin(2*np.pi*11*t))*.02
    env = np.clip((t-6.3)/.4, 0, 1)*np.clip((T_HAND-t)/.3, 0, 1)
    amb += (cic*env)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='summer street tone; cicadas while he waits in the heat', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/124
    chords = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]
    t0, b = 0., 0
    stop = T_EMPTY-.05
    while t0 < stop:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .42, 0)
        for i, idx in enumerate([0, 2, 1, 2]):
            at = t0+i*beat/2
            if at < stop:
                add(mus, pluck(midi(c[idx]+12), .4, 1.), at, .13, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    for i, n in enumerate((72, 76, 79, 84, 79, 84, 88, 84, 88, 91)):
        add(mus, pluck(midi(n), .5, 1.), T_CTA+.1+i*.16, .15, .2*(-1)**i)
    add(mus, pad([midi(n) for n in (60, 64, 67)], DURATION-T_CTA-.1), T_CTA+.1, .35, 0)
    S.CUES.append(dict(time=T_CTA+.1, duration=DURATION-T_CTA-.1, name='CTA jingle: bright arpeggio + warm pad', layer='music'))
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: sunny plucky groove until the empty jug, silence, '
                       'cheerful jingle on the subscribe call', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261217)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
