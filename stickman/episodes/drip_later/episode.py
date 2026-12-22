"""Притча (формат 22.12): «Just a drip» — Small problems grow if you put them off.

Frame 0 (cold open): Stick is neck-deep in a flooded kitchen, the tap spraying — "JUST A DRIP?". Rewind, "3 DAYS
EARLIER". Day 1: the tap drips; the wrench lies right next to it, Stick waves "LATER." and puts a cup under it.
Day 2: a bucket. Day 3: rubber boots and an umbrella indoors. The tap bursts, the kitchen floods to his chin. The wrench
floats by; he dives to the valve and stops everything with ONE turn ("1 TURN."). Silence, one last drip.
Closing thought: "FIX SMALL THINGS NOW." Hidden shell: on the floor by the cabinet. Stick's voice: wordless sounds.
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
COUNTER = (40, 652, 272, 816)
TIP = (196, 600)                   # tap spout
SINK = (198, 646)
VALVE = (150, 744)
WRENCH0 = (238, 644)
INK = '#23232b'
WATER, WATER_D = '#5aa9e6', '#2f7fc1'
GOLD_C = '#f4bd35'

COLD, REW = 1.3, .4
T_DAY1, T_LATER, T_CUP = 1.7, 3.2, 3.7
T_DAY2, T_BUCKET = 4.3, 5.2
T_DAY3, T_UMB, T_EXIT = 7.3, 7.9, 9.3
T_BURST, T_BACK, T_FULL = 10.3, 10.55, 12.2
T_CATCH, T_DIVE, T_TURN, T_STOP = 12.65, 12.9, 13.25, 13.45
T_UP, T_LAST, T_MORAL = 13.9, 14.25, 14.45
DURATION = 16.0
S_FLOOD = 12.3                     # story moment shown in the cold open

FA = ((328, 816), (352, 816))
H = (340, 672)
REST = ((356, 662), (324, 666))
DIVE_H = (236, 700)


def KFW(hip, torso, hand, far, feet=FA, head=0):
    return KF(hip, torso, hand, far, feet, head)


def walk(t0, t1, x0, x1):
    out, n = [], 4
    for i in range(n+1):
        q = i/n
        x = mix(x0, x1, q)
        sp = 14 if i % 2 else -14
        out.append((mix(t0, t1, q), KF((x, 672), -94, (x-30, 640), (x+6, 650), ((x-12+sp, 816), (x+12-sp, 816)), -2)))
    return out


def flail(t0, t1, hip=H):
    out, t, k = [], t0, 0
    while t < t1:
        a = k % 2
        out.append((t, KF(hip, -90, (292 if a else 300, 486 if a else 500), (384 if a else 376, 500 if a else 486),
                          FA, 12 if a else 6)))
        t += .2
        k += 1
    return out


def keys():
    k = flail(0., COLD+REW)
    k += walk(T_DAY1, 2.3, 470, 340)
    k += [
        (2.6, KF(H, -96, REST[0], REST[1], FA, -8)),                                     # looks at the drip
        (3.0, KF(H, -104, (262, 626), REST[1], FA, -12)),                                 # hand toward the wrench...
        (T_LATER, KF(H, -90, (316, 556), REST[1], FA, 4)),                               # ...waves it off: later
        (3.45, KF(H, -90, (326, 548), REST[1], FA, 6)),
        (T_CUP, KF(H, -116, (214, 628), REST[1], FA, -16)),                              # puts a cup under the drip
        (4.1, KF(H, -94, REST[0], REST[1], FA, -2)),
        (T_DAY2, KF(H, -94, (306, 620), (326, 622), FA, -4)),                            # holds a bucket
        (4.8, KF(H, -96, (300, 622), (322, 624), FA, -6)),
        (T_BUCKET, KF(H, -116, (214, 626), (232, 628), FA, -16)),
        (5.7, KF(H, -94, REST[0], REST[1], FA, -2)),
        (6.1, KF(H, -90, (316, 590), (402, 588), FA, 4)),                                # shrug at the wrench
        (6.8, KF(H, -94, REST[0], REST[1], FA, 0)),
        (T_DAY3, KF(H, -94, REST[0], REST[1], FA, 0)),
        (T_UMB, KF(H, -92, (318, 486), REST[1], FA, 2)),                                 # umbrella up, indoors
        (T_EXIT, KF(H, -92, (318, 488), REST[1], FA, 2)),
    ]
    for t_, kf_ in walk(T_EXIT+.1, T_EXIT+.7, 340, 480):
        k.append((t_, kf_))
    k += [(T_BURST, KF((480, 672), -92, (458, 640), (494, 650), ((468, 816), (492, 816)), 0))]
    k += walk(T_BACK, 10.95, 480, 340)
    k += [(11.1, KF((344, 676), -86, (300, 470), (380, 466), FA, 10))]
    k += flail(11.3, T_CATCH-.1)
    k += [
        (T_CATCH, KF(H, -92, (300, 552), (380, 496), FA, 0)),                             # catches the wrench
        (T_DIVE, KF(DIVE_H, -150, (VALVE[0]+4, VALVE[1]-6), (252, 700), ((282, 816), (304, 814)), -20)),  # dives
        (T_TURN, KF(DIVE_H, -150, (VALVE[0]+10, VALVE[1]-14), (252, 700), ((282, 816), (304, 814)), -20)),
        (T_STOP, KF(DIVE_H, -150, (VALVE[0]-2, VALVE[1]+2), (252, 700), ((282, 816), (304, 814)), -20)),
        (T_UP, KF((262, 672), -92, (238, 640), (272, 650), ((250, 816), (276, 816)), 0)),   # stands up, deadpan
        (DURATION, KF((262, 672), -92, (238, 642), (272, 652), ((250, 816), (276, 816)), -2)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (T_DAY1, 'neutral'), (2.6, 'neutral'), (T_LATER, 'smug'), (T_DAY2, 'tired'),
        (6.1, 'smug'), (T_DAY3, 'tired'), (T_UMB, 'smug'), (T_BURST, 'shock'), (T_CATCH, 'angry'),
        (T_STOP, 'shock'), (T_UP, 'tired')]
LOOK = [(0, (0, -1)), (T_DAY1, (-1, .2)), (2.6, (-1, .5)), (3.0, (-1, .7)), (T_LATER, (1, -.1)), (T_CUP, (-1, .6)),
        (T_DAY2, (-1, .4)), (6.1, (-1, .7)), (T_DAY3, (-1, .3)), (T_UMB, (0, -1)), (T_BURST, (-1, 0)),
        (11.3, (0, -1)), (T_CATCH, (-1, .4)), (T_DIVE, (-1, .8)), (T_UP, (1, 0)), (T_LAST, (-1, .3))]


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


# ================================================================ story state

def level(t):
    """Water surface (world y); GROUND = dry."""
    if t < T_DAY3+1.2:
        return GROUND
    if t < T_BURST:
        return GROUND-8
    if t < T_FULL:
        return mix(GROUND-8, 556, ease(clamp((t-T_BURST-.15)/(T_FULL-T_BURST-.15))))
    return 556


def spraying(t):
    return T_BURST <= t < T_STOP


def drops(t):
    """Falling drop positions from the tap."""
    if t < T_DAY1 or spraying(t) or (T_STOP <= t and not (T_LAST-.35 <= t < T_LAST+.05)):
        return []
    if T_STOP <= t:
        q = clamp((t-(T_LAST-.35))/.35)
        return [(TIP[0], mix(TIP[1], SINK[1]-6, q*q))]
    period = .62 if t < T_DAY2 else .24 if t < T_DAY3 else 0.
    if period == 0.:
        return None                                     # a steady stream
    q = ((t-T_DAY1) % period)/period
    return [(TIP[0], mix(TIP[1], SINK[1]-6, q*q))]


# ================================================================ props

def tap(p, t):
    p.line([(150, 652), (150, 580), (170, 560), (196, 566), (196, 592)], '#9aa1ab', 9)
    p.line([(150, 652), (150, 580), (170, 560), (196, 566), (196, 592)], '#c9ced6', 5)
    p.rect((140, 592, 160, 604), '#9aa1ab', radius=3)
    ds = drops(t)
    if ds is None:
        p.line([TIP, (TIP[0]+1, SINK[1]-4)], WATER, 5, .9)
    else:
        for x, y in ds:
            p.poly([(x, y-7), (x+4, y+2), (x, y+6), (x-4, y+2)], WATER, stroke=WATER_D, width=1)
    if spraying(t):
        for k in range(14):
            q = ((t*2.2+k/14) % 1)
            a = -math.pi/2+(k-6.5)*.12
            r = 40+300*q
            x, y = TIP[0]+r*math.cos(a), TIP[1]-30+r*math.sin(a)+260*q*q
            p.ellipse((x-6, y-6, x+6, y+6), WATER, a=.85*(1-q*.6))
        p.poly([(TIP[0]-10, TIP[1]), (TIP[0]+10, TIP[1]), (TIP[0]+24, TIP[1]-160), (TIP[0]-24, TIP[1]-160)], WATER, a=.7)


def pipe_valve(p, t):
    p.line([(150, 660), (150, GROUND)], '#8a9099', 8)
    x, y = VALVE
    ang = 0.
    if T_TURN-.1 <= t:
        ang = 300*ease(clamp((t-(T_TURN-.1))/.35))
    for k in range(4):
        a = math.radians(ang+k*90)
        p.line([(x, y), (x+12*math.cos(a), y+12*math.sin(a))], '#c62828', 4)
    p.ellipse((x-14, y-14, x+14, y+14), None if False else '#00000000', stroke='#c62828', width=3) if False else \
        p.line([(x+14*math.cos(math.radians(a*10)), y+14*math.sin(math.radians(a*10))) for a in range(37)], '#c62828', 3)


def wrench(p, x, y, ang=0., glint=0.):
    pts = [(x-26, y-3), (x+18, y-3), (x+18, y+3), (x-26, y+3)]
    p.poly(rot_pts(pts, x, y, ang), '#9aa1ab', stroke='#6a717b', width=1.2)
    head = rot_pts([(x+16, y-9), (x+30, y-9), (x+30, y-3), (x+24, y-3), (x+24, y+3), (x+30, y+3), (x+30, y+9), (x+16, y+9)],
                   x, y, ang)
    p.poly(head, '#9aa1ab', stroke='#6a717b', width=1.2)
    if glint > 0:
        p.glow(x+24, y-6, 28*glint, '#fff6c0', .8)


def wrench_now(p, t, s):
    w = level(t)
    if t < 12.35:
        g = bump_(t, 3.0, .5)+bump_(t, 6.1, .5)
        wrench(p, *WRENCH0, 0., g)
        return
    if t < T_CATCH:
        q = ease(clamp((t-12.35)/(T_CATCH-12.35)))
        hx, hy = s['hand']
        wrench(p, mix(200, hx, q), mix(w-2, hy, q), 8*math.sin(t*5))
        return
    if t < T_STOP+.2:
        hx, hy = s['hand']
        wrench(p, hx-4, hy-2, -60 if t >= T_DIVE else 0)
        return
    wrench(p, 300+10*math.sin(t*2), w-2, 10*math.sin(t*3))


def cup(p, x, y, full=False):
    p.poly([(x-10, y-22), (x+10, y-22), (x+8, y), (x-8, y)], '#f5f5f5', stroke='#c0c4c8', width=1.2)
    if full:
        p.rect((x-9, y-22, x+9, y-18), WATER)


def bucket(p, x, y, over=False):
    p.poly([(x-22, y-40), (x+22, y-40), (x+17, y), (x-17, y)], '#e57373', stroke='#b23b3b', width=1.6)
    p.line([(x-22, y-40), (x-14, y-58), (x+14, y-58), (x+22, y-40)], '#8a8f97', 2)
    p.rect((x-21, y-40, x+21, y-35), WATER)
    if over:
        p.line([(x+22, y-38), (x+40, y-30), (COUNTER[2]+4, COUNTER[1]-2), (COUNTER[2]+8, GROUND-4)], WATER, 6, .85)


def vessels(p, t, s):
    x, y = SINK
    if T_CUP-.2 <= t < T_BUCKET:
        if t < T_CUP:
            hx, hy = s['hand']
            cup(p, hx-4, hy+8)
        else:
            cup(p, x, y, full=t >= 3.95)
            if t >= T_DAY2:
                for k in range(3):
                    q = ((t*1.5+k*.33) % 1)
                    p.line([(x+10, y-20+q*20), (x+12, y-18+q*20)], WATER, 3)
    if T_DAY2 <= t < T_BURST+.2:
        if t < T_BUCKET:
            hx, hy = point(s['hand'], s['farhand'], .5)
            bucket(p, hx-4, hy+30)
        else:
            bucket(p, x+4, y, over=t >= T_DAY3)
    if T_BURST+.2 <= t:                                  # bucket floats in the flood
        w = level(t)
        if w < GROUND-30:
            bucket(p, 120+12*math.sin(t*1.7), w+14)


def puddle(p, t):
    if 6.4 <= t < T_DAY3+1.2:
        q = ease(clamp((t-6.4)/2.))
        p.ellipse((260-60*q, GROUND-4, 290+70*q, GROUND+8), WATER, a=.8)


def umbrella(p, t, s):
    if not T_UMB-.15 <= t < T_BURST:
        return
    hx, hy = s['hand']
    if t >= T_EXIT:                                       # held high over the head while he walks off
        hx, hy = s['head'][0]+6, s['head'][1]-30
    q = ease(clamp((t-(T_UMB-.15))/.2))
    p.line([(hx, hy+10), (hx, hy-70)], '#4a4a4a', 3)
    r = 70*q
    pts = [(hx+r*math.cos(a), hy-70-r*.55*math.sin(a)) for a in np.linspace(0, math.pi, 16)]
    p.poly(pts+[(hx-r, hy-70)], '#7e57c2', stroke='#4a2f8a', width=2)


def boots(p, t, s):
    if t < T_DAY3:
        return
    for f in (s['foot'], s['farfoot']):
        x, y = f
        p.rect((x-12, y-26, x+12, y+2), '#fbc02d', stroke='#c49000', width=1.5, radius=4)


def water(p, t):
    w = level(t)
    if w >= GROUND:
        return
    pts = [(x, w+4*math.sin(x/30+t*4)) for x in range(-20, 561, 20)]
    p.poly(pts+[(560, 980), (-20, 980)], WATER, a=.62)
    p.line(pts, '#ffffff', 3, .7)


def splash(p, t, s):
    if 11.3 <= t < T_CATCH and level(t) < 600:
        hx, hy = s['head']
        for k in range(5):
            q = ((t*3+k*.2) % 1)
            p.ellipse((hx-40+k*20, level(t)-20*q-4, hx-34+k*20, level(t)-20*q+2), '#ffffff', a=.8*(1-q))


def stopped_fx(p, t):
    if T_STOP <= t < T_STOP+.5:
        q = (t-T_STOP)/.5
        x, y = VALVE
        for k in range(6):
            a = k*math.pi/3
            p.line([(x+20*math.cos(a), y+20*math.sin(a)), (x+(20+24*q)*math.cos(a), y+(20+24*q)*math.sin(a))],
                   GOLD_C, 3, 1-q)


# ================================================================ set

def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#f3efe6')
    for y in range(380, 652, 30):
        p.line([(40, y), (272, y)], '#e0dccf', 1.2)
    for x in range(40, 272, 30):
        p.line([(x, 380), (x, 652)], '#e0dccf', 1.2)
    p.rect((330, 300, 500, 470), '#bfe4f4', stroke='#b08a5a', width=8)
    p.line([(415, 300), (415, 470)], '#b08a5a', 6)
    p.rect((40, 260, 272, 360), '#d8c3a0', stroke='#a88a5a', width=2)            # cupboard
    p.line([(156, 260), (156, 360)], '#a88a5a', 2)
    p.rect((-20, 800, 560, GROUND), '#ffffff', stroke='#d8cfbd', width=2)
    p.rect((-20, GROUND, 560, 980), '#cfd8dc')
    for x in range(-20, 560, 50):
        p.line([(x, GROUND), (x, 980)], '#b0bec5', 1.2)
    x0, y0, x1, y1 = COUNTER
    p.rect((x0, y0+8, x1, y1), '#d6b98c', stroke='#a88a5a', width=2)
    p.rect((x0+10, y0+20, 140, y1-10), '#e3c99f', stroke='#a88a5a', width=1.5)   # cabinet door (left)
    p.rect((x0-6, y0-4, x1+6, y0+10), '#eceff1', stroke='#9aa1ab', width=2)
    p.rect((168, y0-4, 232, y0+4), '#b0bec5')                                       # sink bowl rim


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    pp = Painter(im, z, off)
    backdrop(pp)
    shell(pp, 300, 842, 1.2)
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1226).normal(0, 1.1, (h, width, 1))
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.07*np.abs(xx)**2
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


CLOSE = (2.6, 272, 548)
MED = (1.7, 262, 610)
CAM = [(T_DAY1, MED), (2.45, MED), (2.6, (2.2, 268, 600)), (4.2, (2.2, 268, 600)), (T_DAY2, MED), (5.6, MED),
       (5.8, (2.2, 268, 600)), (7.2, (2.2, 268, 600)), (T_DAY3, MED), (T_BURST-.05, MED), (T_BURST+.1, (1.5, 250, 560)),
       (11.9, (1.5, 250, 560)), (T_FULL, CLOSE), (T_CATCH+.1, CLOSE), (T_DIVE+.05, (2.0, 220, 650)),
       (T_STOP+.3, (2.0, 220, 650)), (T_UP+.1, (2.0, 262, 600)), (DURATION, (2.05, 262, 600))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    sh = 0.
    for at, amp in ((T_BURST, 14.), (T_STOP, 5.)):
        if at <= t < at+.45:
            sh += amp*math.sin((t-at)*60)*(1-(t-at)/.45)
    if spraying(t):
        sh += 1.5*math.sin(t*50)
    return z, (x+sh, y+sh*.5)


def state(t):
    return hero(t)


def story_frame(t, width=1080, cam=None):
    z, c = clamp_camera(*(cam or camera(t)))
    zr = round(z, 3); cr = (round(c[0], 2), round(c[1], 2))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    im = static_layer(width, zr, *cr).copy()
    p = Painter(im, zr, off)
    s = hero(t)
    pipe_valve(p, t)
    tap(p, t)
    puddle(p, t)
    vessels(p, t, s)
    wrench_now(p, t, s) if t < 12.35 else None
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8a9aa6', a=.3)
    draw_actor(im, s, zr, off, halo=(246, 244, 238), strength=.7)
    boots(p, t, s)
    umbrella(p, t, s)
    water(p, t)
    if t >= 12.35:
        wrench_now(p, t, s)
    splash(p, t, s)
    stopped_fx(p, t)
    return im if im.mode == 'RGB' else im.convert('RGB')


def frame(t, width=1080):
    if t < COLD:                                         # cold open: the flood
        st = S_FLOOD+t*.15
        im = story_frame(st, width, cam=(CLOSE[0]+.05*t, (CLOSE[1], CLOSE[2])))
    elif t < T_DAY1:                                     # rewind: the story runs backwards
        q = (t-COLD)/REW
        st = mix(S_FLOOD, T_DAY1, q*q*(3-2*q))
        im = story_frame(st, width)
        p = Painter(im)
        for k in range(8):
            y = (k*131+t*2400) % 960
            p.rect((-20, y, 560, y+6), '#ffffff', a=.45)
        p.poly([(250, 470), (215, 490), (250, 510)], '#ffffff')
        p.poly([(290, 470), (255, 490), (290, 510)], '#ffffff')
    else:
        im = story_frame(t, width)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.4, hit=.05, lines=[(124, 74, [('JUST A ', WHITE), ('DRIP?', GOLD)], 0)]),
    dict(start=COLD-.35, end=T_DAY1+.55, hit=COLD+.05, lines=[(124, 46, [('3 DAYS EARLIER', WHITE)], 0)]),
    dict(start=T_DAY1+.6, end=T_LATER-.05, hit=T_DAY1+.65, lines=[(124, 60, [('DAY 1.', WHITE)], 0)]),
    dict(start=T_LATER, end=T_DAY2-.05, hit=T_LATER+.05, lines=[(124, 76, [('LATER.', GOLD)], 0)]),
    dict(start=T_DAY2+.05, end=5.6, hit=T_DAY2+.1, lines=[(124, 60, [('DAY 2.', WHITE)], 0)]),
    dict(start=T_DAY3+.05, end=8.6, hit=T_DAY3+.1, lines=[(124, 60, [('DAY 3.', WHITE)], 0)]),
    dict(start=T_TURN+.1, end=T_MORAL-.05, hit=T_TURN+.15, lines=[(124, 80, [('1 ', GOLD), ('TURN.', WHITE)], 0)]),
    dict(start=T_MORAL, end=DURATION+1, hit=T_MORAL+.05, lines=[(124, 50, [('FIX SMALL THINGS', WHITE)], 0),
                                                                (200, 76, [('NOW.', GOLD)], .1)]),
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


def plink(f=1900):
    t = tt(.25)
    return fade(np.sin(2*np.pi*f*t*(1+.4*np.exp(-30*t)))*np.exp(-14*t)*.5, .001, .05)


def rush(d, lo=300, hi=3000):
    t = tt(d)
    return fade(bp(noise(d), lo, hi)*.7, .05, .1)


def steps(d):
    t = tt(d)
    return bp(noise(d), 150, 900)*(np.sin(2*np.pi*8*t) > .6)*.8


def rewind_sfx(d):
    t = tt(d)
    f = 2400-2000*t/d+300*np.sin(2*np.pi*31*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    return fade((np.sign(np.sin(ph))*.3+bp(noise(d), 1500, 6000)*.5)*.6, .01, .03)


def squeak(d=.4):
    t = tt(d)
    f = 700+300*np.sin(2*np.pi*4*t)
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.3, .02, .05)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0: flooded kitchen', 'foley')
    add(fx, rush(COLD), 0.0, .5, -.2, 'water roars from the burst tap', 'foley')
    add(fx, voice(.5, 480, 640, vib=30), .1, .26, .1, 'Stick: panicked gargle (wordless)', 'voice')
    add(fx, rewind_sfx(REW), COLD, .45, 0, 'tape rewind: 3 days earlier', 'foley')
    t = T_DAY1+.4
    while t < T_STOP:
        if t >= T_DAY3 and t < T_BURST:
            break
        if not spraying(t):
            add(fx, plink(1800+200*((int(t*10)) % 3)), t, .35, -.3, 'drip plinks into the sink' if t < T_DAY1+.5 else None, 'foley')
        t += .62 if t < T_DAY2 else .24
    add(fx, rush(T_BURST-T_DAY3, 2000, 6000), T_DAY3, .22, -.3, 'a thin steady stream', 'foley')
    add(fx, steps(.6), T_DAY1, .4, .3, 'Stick walks in', 'foley')
    add(fx, voice(.3, 260, 300), T_LATER, .22, 0, 'Stick: dismissive hmph (wordless)', 'voice')
    add(fx, click_metal(.05, 2600), T_CUP, .4, -.3, 'cup clinks into the sink', 'foley')
    add(fx, voice(.45, 230, 180), T_DAY2+.2, .2, 0, 'Stick: tired sigh (wordless)', 'voice')
    add(fx, clunk(.25, 220), T_BUCKET, .45, -.3, 'bucket clanks into the sink', 'foley')
    add(fx, squeak(), T_DAY3+.1, .3, 0, 'rubber boots squeak', 'foley')
    add(fx, whoosh(.25, 600, 2500), T_UMB-.1, .35, 0, 'umbrella snaps open indoors', 'foley')
    add(fx, click_metal(.05, 1500), T_UMB, .35, 0, None, 'foley')
    add(fx, steps(.6), T_EXIT+.1, .35, .4, 'walks off', 'foley')
    add(fx, thump(.4, 50, .8), T_BURST, .9, -.3, 'BANG: the tap bursts', 'foley')
    add(fx, rush(T_STOP-T_BURST), T_BURST, .7, -.2, 'water gushes and floods the kitchen', 'foley')
    add(fx, steps(.4), T_BACK, .45, .3, 'Stick runs back', 'foley')
    add(fx, voice(.4, 420, 560), 11.05, .28, 0, 'Stick: shocked yelp (wordless)', 'voice')
    add(fx, voice(.8, 460, 620, vib=40), 11.5, .24, 0, 'Stick: gargling flail (wordless)', 'voice')
    add(fx, click_metal(.06, 2200), T_CATCH, .45, 0, 'grabs the floating wrench', 'foley')
    add(fx, whoosh(.3, 200, 1200), T_DIVE-.1, .4, 0, 'dives under', 'foley')
    add(fx, squeak(.35), T_TURN, .5, -.3, 'valve squeaks: one turn', 'foley')
    add(fx, clunk(.2, 300), T_STOP, .5, -.3, 'valve stops', 'foley')
    add(fx, plink(2100), T_LAST, .5, -.3, 'one last drip in the silence', 'foley')
    add(fx, voice(.6, 220, 160), T_UP+.2, .2, 0, 'Stick: deadpan groan (wordless)', 'voice')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    room = lp(S.RNG.normal(size=S.N), 300)
    amb += (room*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='kitchen room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/112
    chords = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]
    t0, b = T_DAY1, 0
    while t0 < T_BURST-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .38, 0)
        for i, idx in enumerate([0, 2, 1, 2]):
            at = t0+i*beat/2
            if at < T_BURST-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .11, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (38, 45, 50)], T_STOP-T_BURST), T_BURST, .3, 0)
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_MORAL), T_MORAL, .32, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: light plucky days that ignore the problem; low '
                       'tense drone under the flood; silence at the valve; a warm chord under the closing thought',
                       layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261223)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
