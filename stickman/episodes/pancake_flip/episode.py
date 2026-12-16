"""Эпизод «Pancake Flip» (Блин на потолке): три переворота и блин, который ждал своего часа.

Hook: the first flip folds the pancake into a taco. The second flip is too strong — the pancake
sticks to the ceiling and stays there (in plain sight for the rest of the video). The third flip
is perfect, a stack of pancakes grows, syrup, butter... and just as he lifts the fork, the ceiling
pancake peels off and lands exactly on top of the stack. He looks up, then at us: "As planned."
Hidden shell: a shell magnet on the fridge.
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
from typography import draw_titles as _draw_titles
from stage import bump, keyed, K, finish_state, draw_actor, shell, clamp_camera


F = 1
TABLE_Y, TABLE_FRONT = 648, 664
CEIL_Y = 344
PLATE = (432, TABLE_Y)
PAN_OFF = 44            # pan centre is this far right of the hand holding the handle
GRIP_REST = (318, 634)
H = (285, 672)

# timeline: the ceiling flip IS the hook; then taco, then perfect; three cocky tricks;
# the ceiling pancake sags twice (rule of three) and falls on the third time.
FPS, DURATION = 60, 17.6
T2, T2_HIT = -0.12, 0.30          # frame 0: the pancake is already rocketing up
T_SHRUG = 2.0
T_POURA = 2.35
T1, T1_LAND = 3.95, 4.5           # taco
T_SHAKE = 4.9
T3, T3_LAND = 6.15, 6.85          # perfect
T_SLIDE1 = 7.35
TRICKS = [(7.85, 'nolook'), (9.2, 'blind'), (10.55, 'sky')]
T_SYRUP = 12.05
T_BUTTER = 12.95
TEASE1 = 8.75
TEASE2, T_GLANCE = 13.35, 13.75
T_NAPKIN = 14.3
T_FORK = 14.75
T_PEEL, T_FALL, T_LANDSTACK = 15.05, 16.0, 16.35
T_WINK = T_LANDSTACK+.08
T_FLICK = 17.15     # he flicks the top pancake up with the fork: the loop back to frame 0


def KF(hip, torso, hand, far, head=0):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    fy = min(816, hip[1]+145)
    return K(hip, torso, within(sh, hand), within(fs, far), ((hip[0]+10, fy), (hip[0]-12, fy)), head, F)


FAR_REST = (300, 640)
BOWL_POUR = (372, 590)
OVER_PLATE = (PLATE[0]-PAN_OFF-6, 616)


def flip_keys(t0, big=False):
    """Wind-up, flick, catch for a flip starting at t0 (flick at t0)."""
    up = (330, 560) if big else (330, 590)
    return [
        (t0-.25, KF(H, -84, (316, 640), FAR_REST, 6)),
        (t0, KF((285, 668), -90, up, FAR_REST, -8 if big else -2)),
        (t0+.2, KF(H, -86, (320, 628), FAR_REST, -10 if big else -6)),
    ]


def cycle_keys(c, kind):
    k = [
        (c, KF(H, -82, (318, 634), (360, 600), 8)),
        (c+.15, KF(H, -82, (318, 634), BOWL_POUR, 10)),
        (c+.45, KF(H, -84, (318, 634), FAR_REST, 6)),
    ]
    k += flip_keys(c+.65, big=(kind == 'sky'))
    k += [
        (c+1.15, KF(H, -80, OVER_PLATE, FAR_REST, 10)),
        (c+1.3, KF(H, -80, OVER_PLATE, FAR_REST, 10)),
    ]
    return k


def keys():
    k = [
        (0.00, KF((285, 668), -90, (330, 560), FAR_REST, -10)),
        (0.32, KF((281, 676), -100, (316, 630), (300, 610), -18)),
        (0.9, KF(H, -92, (326, 610), (310, 600), -18)),
        (T_SHRUG-.2, KF(H, -92, (326, 612), (310, 600), -18)),
        (T_SHRUG, KF((285, 668), -90, (322, 626), (262, 590), 4)),
        (T_SHRUG+.25, KF(H, -86, (318, 634), FAR_REST, 6)),
        (T_POURA, KF(H, -82, (318, 634), (360, 600), 8)),
        (T_POURA+.25, KF(H, -82, (318, 634), BOWL_POUR, 10)),
        (T_POURA+1.0, KF(H, -82, (318, 634), BOWL_POUR, 10)),
        (T_POURA+1.25, KF(H, -86, (318, 634), FAR_REST, 6)),
    ]
    k += flip_keys(T1)
    k += [(T1_LAND+.1, KF((285, 674), -84, (318, 636), FAR_REST, 8)), (T_SHAKE, KF(H, -84, (318, 634), FAR_REST, 6))]
    for i in range(6):
        k.append((T_SHAKE+.1+i*.11, KF(H, -84, (318+(6 if i % 2 == 0 else -6), 634), FAR_REST, 6)))
    k += flip_keys(T3)
    k += [
        (T3_LAND+.2, KF(H, -86, (318, 634), FAR_REST, 4)),
        (T_SLIDE1-.2, KF(H, -80, OVER_PLATE, FAR_REST, 10)),
        (T_SLIDE1+.1, KF(H, -80, OVER_PLATE, FAR_REST, 10)),
    ]
    for c, kind in TRICKS:
        k += cycle_keys(c, kind)
    k += [
        (T_SYRUP-.15, KF(H, -86, GRIP_REST, FAR_REST, 6)),
        (T_SYRUP+.1, KF(H, -80, GRIP_REST, (420, 560), 10)),
        (T_SYRUP+.85, KF(H, -80, GRIP_REST, (430, 556), 10)),
        (T_SYRUP+1.05, KF(H, -86, GRIP_REST, FAR_REST, 6)),
        # glance up: nothing there (it snapped back)
        (T_GLANCE, KF(H, -94, GRIP_REST, FAR_REST, -18)),
        (T_GLANCE+.45, KF(H, -94, GRIP_REST, FAR_REST, -18)),
        (T_GLANCE+.7, KF((285, 668), -90, GRIP_REST, (262, 594), 4)),
        (T_NAPKIN-.1, KF(H, -88, GRIP_REST, FAR_REST, 4)),
        (T_NAPKIN+.2, KF(H, -88, (318, 604), (312, 560), 4)),
        (T_NAPKIN+.5, KF(H, -88, (318, 604), (316, 566), 4)),
        (T_FORK, KF(H, -88, (330, 600), (350, 540), 0)),
        (T_PEEL, KF((289, 671), -80, (330, 600), (362, 560), 10)),
        (T_LANDSTACK, KF((289, 671), -80, (330, 600), (364, 558), 10)),
        (T_LANDSTACK+.12, KF(H, -90, (330, 604), (344, 556), -4)),
        (T_FLICK-.2, KF(H, -82, (330, 604), (404, 604), 6)),
        (T_FLICK, KF((285, 668), -88, (330, 604), (372, 520), -10)),
        (DURATION, KF((285, 668), -88, (330, 604), (370, 516), -12)),
    ]
    k.sort(key=lambda x: x[0])
    return k


KEYS = keys()

EXPR = [(0, 'shock'), (T2_HIT+.6, 'tired'), (T_POURA, 'neutral'), (T1-.2, 'angry'), (T1_LAND, 'shock'),
        (T1_LAND+.35, 'sad'), (T_SHAKE, 'angry'), (T3_LAND, 'happy'), (TRICKS[0][0]+.5, 'smug'),
        (TRICKS[1][0]+.5, 'sleep'), (TRICKS[1][0]+1.1, 'grin'), (TRICKS[2][0]+.6, 'grin'),
        (TRICKS[2][0]+.9, 'shock'), (TRICKS[2][0]+1.2, 'grin'), (T_SYRUP, 'happy'), (T_GLANCE, 'neutral'),
        (T_GLANCE+.7, 'tired'), (T_NAPKIN, 'grin'), (T_FORK+.5, 'shock'), (T_LANDSTACK, 'shock'), (T_WINK, 'smug'), (T_FLICK-.2, 'grin'), (T_FLICK+.1, 'shock')]

LOOK = [(0, (.4, -1)), (T_SHRUG, (1, 0)), (T_POURA, (.8, .6)), (T1, (.6, -.8)), (T1_LAND, (.8, .6)),
        (T3, (.6, -.8)), (T3_LAND, (.8, .6)), (TRICKS[0][0]+.5, (1, -.1)), (TRICKS[0][0]+1.2, (.8, .6)),
        (TRICKS[2][0]+.65, (.5, -1)), (TRICKS[2][0]+1.1, (.8, .6)), (T_SYRUP, (1, .4)), (T_GLANCE, (.5, -1)),
        (T_GLANCE+.7, (1, 0)), (T_FORK, (1, .5)), (T_LANDSTACK, (1, .3)), (T_WINK, (1, -.1)), (T_FLICK, (.4, -1))]


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=-1), F)
    s['t'] = t
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    if t >= T_WINK+.2:
        # a wink: force a blink-length closed eye by seeding the blink at the right moment
        s['blink_seed'] = 0.
    return s


# ================================================================ pan and pancakes

def pan_pose(t, s):
    """(centre, tilt deg) of the pan held by the near hand."""
    hx, hy = s['hand']
    tilt = 0.
    for at in [T1, T2, T3]+[c+.65 for c, _ in TRICKS]:
        tilt += -14*bump(t, at-.15, .4)
    for at in [T_SLIDE1]+[c+1.15 for c, _ in TRICKS]:
        tilt += 24*bump(t, at-.2, .55)
    a = math.radians(tilt)
    return (hx+PAN_OFF*math.cos(a), hy+2+PAN_OFF*math.sin(a)), tilt


def draw_pan(p, c, tilt):
    a = math.radians(tilt)
    def tr(dx, dy):
        return c[0]+dx*math.cos(a)-dy*math.sin(a), c[1]+dx*math.sin(a)+dy*math.cos(a)
    p.poly([tr(-28, -4), tr(28, -4), tr(24, 5), tr(-24, 5)], '#2c2f36')
    p.poly([tr(-26, -5), tr(26, -5), tr(26, -3), tr(-26, -3)], '#4a4f59')
    p.line([tr(-28, 0), tr(-PAN_OFF-4, 1)], '#5a3a26', 4.5)


def pancake(p, x, y, w=1., fold=0., ang=0., cooked=1., squash=1.):
    """Side-view pancake: a flat golden lens; fold 0..1 turns it into a taco."""
    a = math.radians(ang)
    c = color('#f2e1a8', '#d9a24e', cooked)
    edge = color('#e8cf8a', '#b7792e', cooked)
    if fold > .5:
        r = 19*w
        pts = [(x+r*math.cos(q+a), y-r*.9*math.sin(q+a)*(1 if True else 1)) for q in np.linspace(0, math.pi, 16)]
        p.poly(pts, c, stroke=edge, width=1.4)
        p.line([pts[0], pts[-1]], edge, 2)
        p.path([('M', x-r*.6, y-r*.25), ('Q', x, y-r*.55, x+r*.6, y-r*.25)], stroke=edge, width=1.2)
        return
    rx, ry = 22*w*(1-.45*fold), (4.2+10*fold)*squash
    pts = []
    for k in range(20):
        q = 2*math.pi*k/20
        px, py = rx*math.cos(q), ry*math.sin(q)
        if fold > 0 and py < 0:
            py *= 1-.6*fold
        pts.append((x+px*math.cos(a)-py*math.sin(a), y+px*math.sin(a)+py*math.cos(a)))
    p.poly(pts, c, stroke=edge, width=1)
    if cooked > .5 and fold < .3:
        for dx in (-9, 2, 10):
            p.ellipse((x+dx-2, y-1.2, x+dx+2, y+1.2), edge, a=.6)


def flight(t, t0, start, end, height, spin):
    """Pancake flight from start to end over [t0, t0+dur] with an apex `height` above."""
    pass


def in_pan(p, s, t, w=1., cooked=1., fold=0.):
    (cx, cy), tilt = pan_pose(t, s)
    pancake(p, cx, cy-6, w, fold, tilt, cooked)


def stack_count(t):
    n = 0
    for at in [T_SLIDE1]+[c+1.15 for c, _ in TRICKS]:
        if t >= at+.12:
            n += 1
    return n


def draw_plate_stack(p, t):
    x, y = PLATE
    p.ellipse((x-34, y-4, x+34, y+4), '#f4f1ea', stroke='#b9b2a3', width=1)
    n = stack_count(t)
    for i in range(n):
        pancake(p, x+(i % 2)*1.5-.7, y-6-i*7, 1.05, 0, 0, 1)
    top = y-6-n*7
    if t >= T_SYRUP+.2:
        q = clamp((t-T_SYRUP-.2)/.7)
        p.ellipse((x-20*q-2, top-2, x+20*q+2, top+5), '#a65a1c', a=.9)
        for k, dx in enumerate((-18, -6, 9, 19)):
            L = 6+(n*7)*clamp((t-T_SYRUP-.4-k*.12)/1.0)*.8
            if L > 6:
                p.line([(x+dx, top+3), (x+dx*1.02, top+3+L)], '#a65a1c', 3, .9)
    if T_BUTTER <= t < T_LANDSTACK:
        z = 1+.4*bump(t, T_BUTTER, .2)
        p.rect((x-6*z, top-9*z, x+6*z, top-1), '#ffe27a', stroke='#e2b93c', width=1)
    if T_FLICK <= t:
        q = (t-T_FLICK)/(DURATION-T_FLICK)
        pancake(p, x-8*q, mix(top-6, 492, 1-(1-q)**2), 1.2, 0, 200*q, 1)
    elif t >= T_LANDSTACK:
        q = clamp((t-T_LANDSTACK)/.15)
        sq = 1-.35*bump(t, T_LANDSTACK, .22)
        pancake(p, x, top-9+3*q, 1.12, 0, 0, 1, sq)
        if t < T_LANDSTACK+.5:
            u = (t-T_LANDSTACK)/.5
            for k in range(8):
                a = -math.pi*(.1+.8*k/7)
                r = 10+30*u
                p.ellipse((x+math.cos(a)*r*1.4-2, top-12+math.sin(a)*r-2+30*u*u,
                           x+math.cos(a)*r*1.4+2, top-12+math.sin(a)*r+2+30*u*u), '#a65a1c', a=1-u)


def sag(t):
    """How far one edge of the ceiling pancake hangs down: two teases, the near-miss wobble, then the peel."""
    v = 0.
    if TEASE2 <= t < T_GLANCE-.02:
        v = max(v, 26*ease((t-TEASE2)/.3))
    elif T_GLANCE-.02 <= t < T_GLANCE+.1:
        v = max(v, 26*(1-ease((t-T_GLANCE+.02)/.08)))
    c = TRICKS[2][0]+.65+.3
    v = max(v, 8*bump(t, c, .5))
    if t >= T_PEEL:
        v = max(v, 34*ease((t-T_PEEL)/(T_FALL-T_PEEL)))
    return v


def ceiling_pancake(p, t):
    if t < T2_HIT or t >= T_LANDSTACK:
        return
    x = PLATE[0]
    if t < T2_HIT+.45:
        u = (t-T2_HIT)/.45
        for k in range(9):
            a = math.pi*(.1+.8*k/8)
            r = 8+46*u
            p.ellipse((x+math.cos(a)*r*1.5-2.5, CEIL_Y+6+math.sin(a)*r*.7+60*u*u-2.5, x+math.cos(a)*r*1.5+2.5, CEIL_Y+6+math.sin(a)*r*.7+60*u*u+2.5), '#e8c272', a=1-u)
    if t < T_FALL:
        sq = 1-.4*bump(t, T2_HIT, .2)
        h = sag(t)
        p.poly([(x-32/sq, CEIL_Y), (x+32/sq, CEIL_Y), (x+27, CEIL_Y+9), (x-27+h*1.1, CEIL_Y+9+h*1.2)], '#d9a24e', stroke='#b7792e', width=1.2)
        for dx in (-14, 0, 12):
            p.ellipse((x+dx-2.5, CEIL_Y+3, x+dx+2.5, CEIL_Y+6), '#b7792e', a=.6)
        p.ellipse((x+8, CEIL_Y+7, x+13, CEIL_Y+14+2*math.sin(t)), '#d9a24e')
        return
    q = (t-T_FALL)/(T_LANDSTACK-T_FALL)
    top = PLATE[1]-6-stack_count(t)*7-9
    y = mix(CEIL_Y+20, top, q*q)
    pancake(p, x, y, 1.1, 0, 25*(1-q)*math.sin(q*6), 1)


def draw_flying(p, t, s):
    """The pancake currently in the pan or in the air."""
    pc, tilt = pan_pose(t, s)
    if t < T2_HIT:
        q = (t-T2)/(T2_HIT-T2)
        pancake(p, mix(pc[0], PLATE[0], q), mix(pc[1]-6, CEIL_Y+4, 1-(1-q)**2), 1.25, 0, 20*q, .95)
        return
    if t < T_POURA:
        return
    # batch A: poured, flipped into a taco, shaken flat, flipped perfectly, slid onto the plate
    if t < T_SLIDE1+.12:
        if t < T1:
            in_pan(p, s, t, .3+.7*ease((t-T_POURA-.2)/.8), clamp((t-T_POURA)/1.4))
            bubbles(p, t, s)
        elif t < T1_LAND:
            q = (t-T1)/(T1_LAND-T1)
            pancake(p, pc[0], pc[1]-10-34*math.sin(math.pi*q), 1.1, min(1, .55+q), -30*q, .9)
        elif t < T3:
            fold = 1-ease((t-T_SHAKE-.1)/.6)
            in_pan(p, s, t, 1, .9, fold)
        elif t < T3_LAND:
            q = (t-T3)/(T3_LAND-T3)
            pancake(p, pc[0], pc[1]-6-70*math.sin(math.pi*q), 1, 0, -360*ease(q), 1)
        elif t < T_SLIDE1:
            in_pan(p, s, t, 1, 1)
        else:
            slide_to_plate(p, t, s, T_SLIDE1)
        return
    for c, kind in TRICKS:
        flick, land, slide = c+.65, c+1.05, c+1.15
        if c <= t < slide+.12:
            if t < flick:
                in_pan(p, s, t, .3+.7*ease((t-c-.15)/.3), clamp((t-c)/1.0))
                bubbles(p, t, s)
            elif t < land:
                q = (t-flick)/(land-flick)
                h = {'nolook': 55, 'blind': 60, 'sky': 250}[kind]
                spin = {'nolook': -360, 'blind': -360, 'sky': -720}[kind]
                pancake(p, pc[0], pc[1]-6-h*math.sin(math.pi*q), 1, 0, spin*ease(q), 1)
            elif t < slide:
                in_pan(p, s, t, 1, 1)
            else:
                slide_to_plate(p, t, s, slide)
            return


def bubbles(p, t, s):
    (cx, cy), _ = pan_pose(t, s)
    for k in range(3):
        ph = (t*2+k/3) % 1
        p.ellipse((cx-12+k*10-1.4, cy-8-ph*2-1.4, cx-12+k*10+1.4, cy-8-ph*2+1.4), '#fff4d6', a=1-ph)


def slide_to_plate(p, t, s, slide):
    q = (t-slide)/.12
    (cx, cy), _ = pan_pose(t, s)
    top = PLATE[1]-6-stack_count(slide-.01)*7
    pancake(p, mix(cx, PLATE[0], q), mix(cy-6, top-7, q), 1, 0, 20*(1-q), 1)


def pour_stream(p, t, s):
    for pour in [T_POURA]+[c for c, _ in TRICKS]:
        dur = .9 if pour == T_POURA else .3
        if pour+.15 <= t < pour+.15+dur:
            h = s['farhand']
            (cx, cy), _ = pan_pose(t, s)
            p.line([(h[0]+8, h[1]+6), (cx, cy-6)], '#f4e7bf', 3.5, .95)
    if T_SYRUP+.1 <= t < T_SYRUP+.9:
        h = s['farhand']
        top = PLATE[1]-6-stack_count(t)*7
        p.line([(h[0]+4, h[1]+18), (PLATE[0], top)], '#a65a1c', 2.6, .95)


def bowl(p, t, s):
    held = any(pour <= t < pour+(1.25 if pour == T_POURA else .45) for pour in [T_POURA]+[c for c, _ in TRICKS])
    if held:
        h = s['farhand']
        a = math.radians(55)
        cx, cy = h[0]+2, h[1]+4
        pts = [(cx+16*math.cos(q+a)*1.0, cy+9*math.sin(q+a)) for q in np.linspace(0, math.pi, 12)]
        p.poly(pts, '#e8eef2', stroke='#9fb0b6', width=1)
        p.ellipse((h[0]-5, h[1]-5, h[0]+5, h[1]+5), CORE)
    else:
        x, y = 246, TABLE_Y
        p.path([('M', x-18, y-16), ('Q', x-16, y, x, y), ('Q', x+16, y, x+18, y-16), ('L', x-18, y-16)], '#e8eef2', stroke='#9fb0b6', width=1)
        p.ellipse((x-17, y-19, x+17, y-13), '#f4e7bf')


def syrup_bottle(p, t, s):
    if T_SYRUP-.05 <= t < T_SYRUP+1.05:
        h = s['farhand']
        p.poly([(h[0]-6, h[1]-14), (h[0]+6, h[1]-14), (h[0]+5, h[1]+12), (h[0]-5, h[1]+12)], '#a65a1c')
        p.poly([(h[0]-2, h[1]+12), (h[0]+2, h[1]+12), (h[0]+1, h[1]+18), (h[0]-1, h[1]+18)], '#e04444')
        p.ellipse((h[0]-5, h[1]-5, h[0]+5, h[1]+5), CORE)
    else:
        x, y = 486, TABLE_Y
        p.poly([(x-6, y-28), (x+6, y-28), (x+7, y), (x-7, y)], '#a65a1c')
        p.rect((x-2, y-34, x+2, y-28), '#e04444')


def napkin(p, t, s):
    if t >= T_NAPKIN+.3:
        n, sh = s['neck'], s['shoulder']
        c = point(n, sh, .6)
        p.poly([(c[0]-12, c[1]-4), (c[0]+14, c[1]-2), (c[0]+3, c[1]+24)], '#ffffff', stroke='#c9cfd4', width=1)
        p.line([(c[0]-8, c[1]+2), (c[0]+8, c[1]+3)], '#e04444', 1.5)


def fork(p, t, s):
    if t >= T_FORK-.3:
        h = s['farhand']
        p.line([(h[0], h[1]+10), (h[0]+2, h[1]-24)], '#c9cfd4', 2.4)
        for dx in (-3, 0, 3):
            p.line([(h[0]+2+dx, h[1]-24), (h[0]+2+dx, h[1]-32)], '#c9cfd4', 1.4)
        p.ellipse((h[0]-5, h[1]-5, h[0]+5, h[1]+5), CORE)


# ================================================================ kitchen

def backdrop(p):
    p.rect((-20, -20, 560, CEIL_Y), '#f3efe6')
    p.rect((-20, CEIL_Y-6, 560, CEIL_Y), '#d8d1c2')
    p.rect((-20, CEIL_Y, 560, 820), '#cfe3df')
    for y in range(CEIL_Y+14, 820, 28):
        p.line([(-20, y), (560, y)], '#b9d2cd', 1)
        for x in range(-20 + (0 if (y//28) % 2 else 14), 560, 28):
            p.line([(x, y), (x, y+28)], '#b9d2cd', 1)
    # ceiling lamp
    p.line([(300, CEIL_Y-40), (300, CEIL_Y)], '#6b6b6b', 1.5)
    p.glow(300, CEIL_Y+30, 90, '#fff1c4', .35)
    # window
    p.rect((240, 396, 330, 500), '#8fc3e6', stroke='#ffffff', width=5)
    p.line([(285, 396), (285, 500)], '#ffffff', 4)
    p.ellipse((300, 410, 320, 430), '#fff6cf')
    # fridge with the shell magnet
    p.rect((110, 380, 232, 820), '#e9edf0', stroke='#b7c0c6', width=2)
    p.line([(110, 520), (232, 520)], '#b7c0c6', 2)
    p.rect((214, 410, 222, 480), '#b7c0c6')
    p.rect((214, 540, 222, 620), '#b7c0c6')
    shell(p, 160, 470, 1.4, '#f4c7b4', kind=0)
    p.rect((128, 400, 150, 426), '#fff7a8')
    # cupboard on the right
    p.rect((480, 380, 560, 500), '#c99a62', stroke='#8b6a40', width=2)
    p.ellipse((486, 436, 492, 444), '#8b6a40')


def counter(p):
    p.poly([(100, TABLE_Y), (560, TABLE_Y), (560, TABLE_FRONT), (96, TABLE_FRONT)], '#e8e2d6')
    p.line([(100, TABLE_Y), (560, TABLE_Y)], '#ffffff', 2)
    p.rect((96, TABLE_FRONT, 560, 840), '#7a9cb8')
    for x in (200, 330, 460):
        p.rect((x-50, TABLE_FRONT+16, x+50, 820), '#86a8c4', stroke='#6a8ba6', width=1.5)
        p.rect((x-14, TABLE_FRONT+26, x+14, TABLE_FRONT+31), '#d6dde2')
    p.rect((-20, 840, 560, 980), '#b9a58a')
    # hob ring under the pan area
    p.ellipse((332, TABLE_Y-1, 390, TABLE_Y+5), '#3a3d44')


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    backdrop(Painter(im, z, off))
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1217).normal(0, 1.1, (h, width, 1))
    xx = np.linspace(-1, 1, width)[None, :, None]
    yy = np.linspace(0, 1, h)[:, None, None]
    vign = 1-.07*np.abs(xx)**2-.05*np.maximum(0, yy-.7)/.3
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


CAM = [(0, (2.15, 346, 550)), (DURATION, (2.15, 346, 550))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    sh = 0.
    for at, amp in ((T2_HIT, 3.), (T_LANDSTACK, 3.5)):
        if at <= t < at+.3:
            sh += amp*math.sin((t-at)*70)*(1-(t-at)/.3)
    return z, (x, y+sh)


def state(t):
    return hero(t)


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    zr = round(z, 3); cr = (round(c[0], 2), round(c[1], 2))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    im = static_layer(width, zr, *cr).copy()
    p = Painter(im, zr, off)
    ceiling_pancake(p, t)
    s = hero(t)
    draw_actor(im, s, zr, off, halo=(255, 246, 228), strength=.7)
    counter(p)
    draw_plate_stack(p, t)
    bowl(p, t, s)
    syrup_bottle(p, t, s)
    pc, tilt = pan_pose(t, s)
    draw_pan(p, pc, tilt)
    draw_flying(p, t, s)
    pour_stream(p, t, s)
    ceiling_pancake(p, t) if t >= T_FALL else None
    napkin(p, t, s)
    fork(p, t, s)
    im = im if im.mode == 'RGB' else im.convert('RGB')
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=T2_HIT+.02, end=T_SHRUG+.2, hit=T2_HIT+.15, lines=[(150, 62, [('Too ', WHITE), ('much.', GOLD)], 0)]),
    dict(start=T1_LAND+.02, end=T_SHAKE+.6, hit=T1_LAND+.15, lines=[(150, 62, [('Nope.', WHITE)], 0)]),
    dict(start=T3_LAND+.05, end=T_SLIDE1+.4, hit=T3_LAND+.2, lines=[(150, 66, [('Perfect!', GOLD)], 0)]),
    dict(start=T_WINK, end=T_FLICK, hit=T_WINK+.15, lines=[(150, 64, [('As ', WHITE), ('planned.', GOLD)], 0)]),
]


# ================================================================ sound

import sound as S  # noqa: E402
from sound import (tt, bp, lp, hp, add, fade, noise, thump, whoosh, pat, pluck, pad, midi, ceramic, clap_soft)  # noqa: E402


def sizzle(d):
    t = tt(d)
    x = bp(noise(d), 2500, 9000)*(.6+.4*np.abs(np.sin(2*np.pi*3.1*t)))
    cr = np.zeros_like(t)
    for k in range(int(d*30)):
        s = int(S.RNG.uniform(0, d)*S.SR); e = min(len(t), s+int(.004*S.SR))
        cr[s:e] += S.RNG.uniform(.3, 1)
    return fade(x*.5+hp(cr*S.RNG.normal(size=len(t)), 3000)*.6, .2, .3)


def plop(d=.18):
    t = tt(d)
    return fade(lp(noise(d), 1200)*np.exp(-30*t)+np.sin(2*np.pi*(180-200*t)*t)*np.exp(-25*t)*.6, .001, .03)


def splat(d=.3):
    t = tt(d)
    return fade(lp(noise(d), 2200)*np.exp(-16*t)+np.sin(2*np.pi*110*t)*np.exp(-20*t)*.5, .001, .05)


def boing(d=.35):
    t = tt(d)
    f = 320+240*np.exp(-6*t)*np.sin(2*np.pi*13*t)
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*np.exp(-5*t)*.6, .002, .06)


def peel(d=1.0):
    t = tt(d)
    return fade(bp(noise(d), 600, 3000)*(.4+.6*np.abs(np.sin(2*np.pi*6*t)))*np.linspace(.2, 1, len(t))*.6, .05, .05)


def pour_s(d):
    t = tt(d)
    return fade(lp(noise(d), 900)*.6+bp(noise(d), 300, 1500)*.3, .03, .08)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, sizzle(DURATION), 0, .12, .2, 'pan sizzling', 'foley')
    add(fx, whoosh(.25, 400, 3500), 0, .35, .2, 'flip way too hard (in motion at frame 0)', 'foley')
    add(fx, pluck(midi(57), .4, .8), 0.0, .16, 0, 'hook sting', 'foley')
    add(fx, splat(), T2_HIT, .38, .3, 'pancake slaps onto the ceiling', 'foley')
    add(fx, pluck(midi(48), .7, .3), T2_HIT+.05, .18, 0, 'sting: stuck', 'foley')
    add(fx, clap_soft(), T_SHRUG, .15, .1, 'shrug', 'foley')
    add(fx, pour_s(.9), T_POURA+.2, .3, .25, 'batter pours', 'foley')
    add(fx, whoosh(.3, 400, 2500), T1-.05, .3, .2, 'flip', 'foley')
    add(fx, plop(), T1_LAND, .32, .2, 'lands folded: taco', 'foley')
    add(fx, pluck(midi(52), .5, .3), T1_LAND+.05, .16, 0, 'sting: taco', 'foley')
    for i in range(6):
        add(fx, pat(.06), T_SHAKE+.1+i*.11, .22, .2, 'shaking the pan' if i == 0 else None, 'foley')
    add(fx, whoosh(.3, 400, 2500), T3-.05, .3, .2, 'flip', 'foley')
    add(fx, plop(), T3_LAND, .32, .2, 'perfect landing', 'foley')
    add(fx, pluck(midi(76), .6, 1.), T3_LAND+.02, .16, .1, 'sting: perfect', 'foley')
    for k, (c, kind) in enumerate(TRICKS):
        add(fx, pour_s(.3), c+.15, .25, .25, 'batter pours', 'foley')
        add(fx, whoosh(.45 if kind == 'sky' else .3, 300, 3000), c+.6, .3, .2, 'trick flip: '+kind, 'foley')
        add(fx, plop(.12), c+1.05, .26, .2, 'lands in the pan', 'foley')
        add(fx, plop(.12), c+1.27, .28, .4, 'onto the stack', 'foley')
        add(fx, pluck(midi(74+2*k), .4, 1.), c+1.27, .1, .4, 'stack grows', 'foley')
    add(fx, plop(.12), T_SLIDE1+.12, .28, .4, 'onto the stack', 'foley')
    add(fx, peel(.4), TRICKS[2][0]+.95, .2, .4, 'sky-high flip nearly hits it: wobble', 'foley')
    add(fx, peel(.4), TEASE2, .26, .4, 'sags further...', 'foley')
    add(fx, splat(.08), T_GLANCE-.02, .16, .4, '...snaps back just as he looks up', 'foley')
    t = tt(.8)
    add(fx, fade(lp(noise(.8), 700)*(.5+.5*np.sin(2*np.pi*5*t)), .05, .1), T_SYRUP+.15, .26, .4, 'syrup squeeze', 'foley')
    add(fx, boing(), T_BUTTER, .3, .4, 'butter pops on top', 'foley')
    add(fx, bp(noise(.3), 600, 3000)*np.hanning(int(.3*S.SR))*.4, T_NAPKIN+.25, .25, .1, 'napkin tucked in', 'foley')
    add(fx, ceramic(.2, 3800), T_FORK, .18, .2, 'fork raised', 'foley')
    add(fx, peel(T_FALL-T_PEEL), T_PEEL, .26, .4, 'it peels for real', 'foley')
    add(fx, whoosh(.35, 300, 2000), T_FALL, .3, .4, 'it falls', 'foley')
    add(fx, splat(.35), T_LANDSTACK, .38, .4, 'lands exactly on the stack', 'foley')
    add(fx, pluck(midi(84), .8, 1.), T_LANDSTACK+.02, .16, .3, 'sting: bullseye', 'foley')
    add(fx, pluck(midi(79), .4, 1.), T_WINK, .16, .2, 'smug ding', 'foley')
    add(fx, whoosh(.45, 400, 3500), T_FLICK-.02, .35, .3, 'flicks the top pancake up: loops into the first frame', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    room = lp(S.RNG.normal(size=S.N), 400)
    amb += room[:, None]*.025
    S.CUES.append(dict(time=0, duration=S.DUR, name='kitchen room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/124
    chords = [(62, 66, 69), (59, 62, 66), (55, 59, 62), (57, 61, 64)]
    def section(t0, t1, gain):
        bar = beat*4
        b = 0
        while t0+b*bar < t1:
            c = chords[b % 4]
            bt = t0+b*bar
            add(mus, pad([midi(n) for n in c], min(bar, t1-bt)+.2), bt, .55*gain, 0)
            add(mus, pluck(midi(c[0]-12), 1.0, .4), bt, .45*gain, -.1)
            for i, idx in enumerate([0, 2, 1, 2, 0, 2, 1, 2]):
                at = bt+i*beat/2
                if at < t1:
                    add(mus, pluck(midi(c[idx]+12), .7, 1.), at, (.18 if i % 2 == 0 else .12)*gain, .3*(1 if i % 2 else -1))
            b += 1
    section(0, T_PEEL, .9)
    t = tt(T_LANDSTACK-T_PEEL)
    add(mus, lp(np.sin(2*np.pi*midi(45)*t)*np.minimum(1, t/.1), 400)*.07, T_PEEL, 1., 0)
    add(mus, pad([midi(n) for n in (62, 66, 69, 74)], 2.0), T_LANDSTACK, 1.2, 0)
    for i, n in enumerate((74, 78, 81, 86)):
        add(mus, pluck(midi(n), 1.0, 1.), T_LANDSTACK+.05+i*.09, .16, -.3+.2*i)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: bouncy plucks in D, drops out while the ceiling pancake peels, bright chord on the landing', layer='music'))
    k = int(.8*S.SR)
    mus[-k:] *= np.linspace(1, 0, k)[:, None]
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261217)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    # soft-limit the transients so the mastered mix keeps its true peak under -1 dBTP
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir)
