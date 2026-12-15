"""Эпизод «Domino Wall»: чих, 70 домино по трём полкам — и последнее падает ему на голову.

Hook: he is crouched over the very first domino of a wall-sized chain... and SNEEZES. It goes.
The rainbow wave runs the floor, a ruler-seesaw launches a ball up to the top shelf, the chain
zig-zags down three shelves (mesmerizing wide shot). Rule of three: it climbs (WHOA), it stalls
(he throws a spare domino — YES!), it reaches the last, biggest domino... right above his head.
It teeters, swings down like a trapdoor — BONK. Dazed, stars, thumbs up: "Worth it." Falls flat.
Hidden shell: one of the floor dominoes is a seashell; it topples with the others.
"""
import colorsys
import math
from functools import lru_cache

import numpy as np
from PIL import Image

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import Painter, color, clamp, ease, mix, WHITE, GOLD
from actor import CORE, TORSO, UPPER, FORE
from poses import point
from performance import sample
from typography import draw_titles as _draw_titles
from stage import keyed, K, finish_state, draw_actor, shell, clamp_camera

FPS = 60
F = 1

# ================================================================ set geometry

FLOOR = 825.
SHELVES = {           # board top y, x0, x1
    'S1': (170., 60., 500.),
    'S2': (300., 30., 500.),
    'S3': (430., 78., 500.),
}
HIP = (60., 673.)
FEET = ((73., 816.), (47., 816.))
BOX_X = (110., 146.)          # box with spare dominoes on the floor
SEESAW_PIVOT = (497., 813.)
RULER = 66.
BALL_R = 8.
TS = .30                      # fall time scale (s) for a 30-unit domino
G = 1900.                     # gravity, units/s^2


def hue(i, n):
    r, g, b = colorsys.hsv_to_rgb((.02+.86*i/n) % 1, .62, .93)
    return '#%02x%02x%02x' % (round(r*255), round(g*255), round(b*255))


class Dom:
    def __init__(self, seg, x, base, h, d):
        self.seg, self.x, self.base, self.h, self.d = seg, x, base, h, d
        self.w = max(5., .2*h)
        self.t0 = None          # time it starts to fall
        self.T = (TS if seg == 'F' else TS*.6)*math.sqrt(h/30.)
        self.next = None
        self.phi = 0.           # contact angle with the next domino (deg)
        self.rest = 86.
        self.kind = 'dom'
        self.col = '#ffffff'

    def pivot(self):
        return (self.x+self.d*self.w/2, self.base)

    def free(self, t):
        if self.t0 is None or t < self.t0:
            return 0.
        q = (t-self.t0)/self.T
        return min(self.rest, 90*q*q)

    def contact_time(self):
        return self.t0+self.T*math.sqrt(self.phi/90.)


def row(seg, x0, x1, h0, h1, d, gap=.58):
    """Dominoes from x0 towards x1 (falling in direction d), heights growing h0 -> h1."""
    base = FLOOR if seg == 'F' else SHELVES[seg][0]
    out = []
    x = x0
    n = 0
    while (x1-x)*d > 0:
        q = clamp((x-x0)/(x1-x0))
        h = mix(h0, h1, q)
        out.append(Dom(seg, x, base, h, d))
        x += d*gap*h
        n += 1
    return out


def link(doms):
    for a, b in zip(doms, doms[1:]):
        a.next = b
        g = abs(b.x-a.x)-(a.w+b.w)/2
        a.phi = math.degrees(math.asin(clamp(g/a.h, 0, .99)))


# --- the chain
FLOOR_ROW = row('F', 196., 448., 34., 40., 1)
S1_ROW = row('S1', 468., 72., 30., 38., -1)
S2_ROW = row('S2', 58., 482., 34., 44., 1)
S3_ROW = row('S3', 482., 104., 40., 54., -1)
FINAL = Dom('S3', 78.+6, 430., 66., -1)      # the last, biggest one at the left edge
S3_ROW.append(FINAL)
for r in (FLOOR_ROW, S1_ROW, S2_ROW, S3_ROW):
    link(r)
ALL = FLOOR_ROW+S1_ROW+S2_ROW+S3_ROW
for i, dm in enumerate(ALL):
    dm.col = hue(i, len(ALL))
SHELL_DOM = min(FLOOR_ROW, key=lambda d: abs(d.x-462))   # ends up right by his nose
SHELL_DOM.kind = 'shell'
STALL = 6                     # S3_ROW[STALL] leans on S3_ROW[STALL+1], which only wobbles

# ================================================================ timeline

T_INHALE, T_SNEEZE = 0.0, .55
FLOOR_ROW[0].t0 = T_SNEEZE+.06


HOLDS = {}                    # domino -> (contact time, go time): it wobbles, then falls


def run(rowd, i0=0, holds=None):
    for i, a in enumerate(rowd[i0:-1], i0):
        if a.next.t0 is None:
            tc = a.contact_time()
            delay = (holds or {}).get(i+1, 0.)
            a.next.t0 = tc+delay
            if delay:
                HOLDS[a.next] = (tc, tc+delay)


run(FLOOR_ROW)
LASTF = FLOOR_ROW[-1]
T_SEESAW = LASTF.t0+LASTF.T*math.sqrt(30/90.)
LASTF.rest = 30.
T_LAUNCH = T_SEESAW+.08
BALL0 = (SEESAW_PIVOT[0]+RULER/2-5, FLOOR-BALL_R-4)
BALL_PEAK_Y = SHELVES['S1'][0]-70
_up = math.sqrt(2*(BALL0[1]-BALL_PEAK_Y)/G)
_down = math.sqrt(2*(SHELVES['S1'][0]-BALL_R-BALL_PEAK_Y)/G)
T_BALL_LAND = T_LAUNCH+_up+_down
BALL_LAND_X = 488.
S1_ROW[0].t0 = T_BALL_LAND+(BALL_LAND_X-BALL_R-(S1_ROW[0].x+S1_ROW[0].w/2))/90.
run(S1_ROW, holds={10: .6})
NEAR1 = HOLDS[S1_ROW[10]]


def drop_time(upper, lower_board):
    """Last domino of a shelf: falls over the edge, then drops onto the shelf below."""
    t_edge = upper.t0+upper.T
    fall = math.sqrt(2*(SHELVES[lower_board][0]-60-upper.base)/G)
    return t_edge, t_edge+fall


S1_ROW[-1].rest = 112.
T_S1_EDGE, S2_ROW[0].t0 = drop_time(S1_ROW[-1], 'S2')
run(S2_ROW, holds={9: .85})
NEAR2 = HOLDS[S2_ROW[9]]
S2_ROW[-1].rest = 112.
T_S2_EDGE, S3_ROW[0].t0 = drop_time(S2_ROW[-1], 'S3')
for a in S3_ROW[:STALL]:
    a.next.t0 = a.contact_time()
T_STALL = S3_ROW[STALL].contact_time()
T_PICK = T_STALL+1.15
T_WIND = T_PICK+.75
T_REL = T_WIND+.35
T_HIT = T_REL+.42
S3_ROW[STALL+1].t0 = T_HIT
run(S3_ROW, STALL+1)
T_TEETER = S3_ROW[-2].contact_time()
FINAL.t0 = None
T_TIP = T_TEETER+1.45
T_BONK = T_TIP+.5
T_DAZE1 = T_BONK+1.35
T_THUMB = T_DAZE1
T_FALL = T_THUMB+1.25
T_SNIFF = T_FALL+.62           # lying by the shell... "Ah..." — and the loop starts over
DURATION = round(T_FALL+1.15, 2)
STALL_D = S3_ROW[STALL]
STALL_N = S3_ROW[STALL+1]


def angle(dm, t):
    """Current lean angle of a domino (deg from vertical, towards its direction)."""
    if dm is FINAL:
        return final_angle(t)
    if dm in HOLDS and t < dm.t0:
        tc, _ = HOLDS[dm]
        q = t-tc
        return 13*math.exp(-1.2*q)*abs(math.sin(q*9)) if q > 0 else 0.
    if dm is STALL_N and t < T_HIT:
        q = t-T_STALL
        return 4.5*math.exp(-3*q)*abs(math.sin(q*9)) if q > 0 else 0.
    a = dm.free(t)
    nx = dm.next
    if nx is not None and dm.t0 is not None and t >= dm.t0:
        if nx is FINAL:
            cap = dm.phi+.25*final_angle(t) if t < T_TIP+.15 else 86.
        elif nx is STALL_N and t < T_HIT:
            cap = dm.phi+angle(nx, t)
        else:
            cap = dm.phi+.82*angle(nx, t)
        a = min(a, max(dm.phi, cap))
    return a


def final_angle(t):
    """The last domino: teeters on the edge, then swings down over it like a trapdoor."""
    if t < T_TEETER:
        return 0.
    if t < T_TIP:
        q = t-T_TEETER
        return 9*abs(math.sin(q*6.2))*(1-.35*q/1.45)+q*2
    q = t-T_TIP
    a = 12+190*q*q/.25          # swing down past horizontal
    if t < T_BONK:
        return min(a, 162)
    q = t-T_BONK
    return 162-14*math.exp(-6*q)*math.sin(q*18)


def final_pose(t):
    """(pivot, angle, alpha, offset) for the final domino; after the bonk it slides off and drops."""
    a = final_angle(t)
    if t < T_BONK+.55:
        return a, (0., 0.)
    q = t-(T_BONK+.55)
    return a+300*q, (-40*q, .5*G*q*q)


# ================================================================ hero

def KS(hip, torso, hand, far, head=0):
    """Authored key with planted feet; hand targets are pulled into reach."""
    r = math.radians(torso)
    sh = (hip[0]+TORSO*math.cos(r), hip[1]+TORSO*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), FEET, head, F)


CROUCH = (60., 760.)
STAND = HIP
REST = KS(STAND, -90, (68, 660), (52, 662), 0)
LOOKUP = KS(STAND, -92, (72, 662), (54, 662), -18)
HANDS_HEAD = KS(STAND, -90, (82, 496), (40, 498), 0)
CHEER = KS(STAND, -92, (108, 470), (24, 474), -14)


def keys():
    k = [
        # crouched over the first domino, nose tickles, head tilts back...
        (0.00, KS(CROUCH, -52, (196, 760), (150, 780), 6)),
        (0.30, KS((58, 756), -64, (150, 700), (150, 780), -16)),
        (T_SNEEZE-.08, KS((56, 754), -70, (148, 690), (146, 782), -26)),
        # ACHOO — head snaps down towards the domino
        (T_SNEEZE, KS((62, 762), -42, (196, 772), (172, 786), 18)),
        (T_SNEEZE+.25, KS((62, 762), -44, (192, 768), (170, 784), 12)),
        # NO NO NO — springs up, hands on the head
        (T_SNEEZE+.55, HANDS_HEAD),
        (T_SNEEZE+.75, KS(STAND, -88, (84, 494), (42, 496), 4)),
        (T_SNEEZE+.95, HANDS_HEAD),
        (T_SNEEZE+1.15, KS(STAND, -88, (84, 494), (42, 496), 4)),
        (T_SEESAW-.15, KS(STAND, -90, (88, 600), (44, 604), 2)),
        # the ball shoots up — follows it with the head, arms rise in wonder
        (T_LAUNCH+.25, KS(STAND, -93, (110, 560), (20, 566), -20)),
        (T_BALL_LAND, CHEER),
        (T_BALL_LAND+.4, KS(STAND, -92, (104, 482), (28, 480), -16)),
        (T_BALL_LAND+.8, CHEER),
        (T_BALL_LAND+1.4, LOOKUP),
        (NEAR1[0]+.1, HANDS_HEAD),
        (NEAR1[1]+.15, HANDS_HEAD),
        (NEAR1[1]+.45, CHEER),
        (NEAR1[1]+.9, LOOKUP),
        (NEAR2[0]+.1, KS(STAND, -90, (86, 560), (36, 560), -12)),
        (NEAR2[1]+.1, KS(STAND, -90, (86, 556), (36, 556), -12)),
        (NEAR2[1]+.4, CHEER),
        (NEAR2[1]+.8, LOOKUP),
        (T_S2_EDGE-.2, LOOKUP),
        (T_S2_EDGE+.3, KS(STAND, -91, (100, 520), (30, 600), -14)),
        (S3_ROW[STALL].t0, KS(STAND, -91, (100, 520), (30, 600), -14)),
        # it stalls: points, shrugs
        (T_STALL+.35, KS(STAND, -91, (124, 486), (40, 620), -16)),
        (T_STALL+.8, KS(STAND, -90, (104, 590), (20, 592), -6)),
        # grabs a spare domino from the box
        (T_PICK-.2, KS(CROUCH, -45, (130, 788), (110, 752), 8)),
        (T_PICK, KS(CROUCH, -45, (128, 792), (108, 754), 8)),
        (T_WIND-.25, KS(STAND, -92, (96, 560), (40, 640), -10)),
        # wind up and throw
        (T_WIND, KS(STAND, -100, (20, 500), (100, 580), -12)),
        (T_REL, KS(STAND, -82, (140, 478), (40, 640), -16)),
        (T_REL+.3, KS(STAND, -84, (130, 500), (44, 640), -16)),
        (T_HIT+.15, CHEER),
        (T_HIT+.45, KS(STAND, -92, (104, 482), (28, 480), -16)),
        (T_HIT+.75, CHEER),
        (T_TEETER-.3, LOOKUP),
        # the last one teeters right above his head
        (T_TEETER+.2, KS(STAND, -91, (96, 600), (34, 600), -24)),
        (T_TIP, KS(STAND, -91, (96, 600), (34, 600), -24)),
        (T_BONK, KS((60, 680), -86, (100, 610), (30, 610), 10)),
    ]
    # dazed wobble
    t = T_BONK+.2
    i = 0
    while t < T_DAZE1-.1:
        tilt = 6 if i % 2 == 0 else -6
        k.append((t, KS((60+tilt*.6, 675), -90+tilt, (86+tilt, 650), (40+tilt, 652), -tilt*1.4)))
        t += .3
        i += 1
    k += [
        # thumbs up
        (T_THUMB+.25, KS(STAND, -91, (104, 520), (46, 650), -4)),
        (T_FALL, KS(STAND, -91, (104, 520), (46, 650), -4)),
        (T_FALL+.15, KS(STAND, -90, (68, 662), (52, 662), 0)),
        (DURATION, KS(STAND, -90, (68, 662), (52, 662), 0)),
    ]
    return k


KEYS = keys()

EXPR0 = [(0, 'tired'), (T_SNEEZE-.08, 'shock'), (T_SNEEZE, 'sleep'), (T_SNEEZE+.3, 'shock'),
        (T_SEESAW-.1, 'sad'), (T_LAUNCH+.1, 'shock'), (T_BALL_LAND, 'grin'), (T_BALL_LAND+1.4, 'happy'),
        (T_STALL+.3, 'sad'), (T_STALL+.8, 'angry'), (T_WIND, 'smug'), (T_HIT, 'grin'),
        (T_TEETER, 'shock'), (T_BONK, 'sleep'), (T_BONK+.35, 'tired'), (T_THUMB+.2, 'happy'),
        (T_FALL, 'sleep'), (NEAR1[0]+.1, 'shock'), (NEAR1[1]+.2, 'grin'), (NEAR1[1]+.9, 'happy'),
        (NEAR2[0]+.1, 'sad'), (NEAR2[1]+.15, 'grin'), (NEAR2[1]+.8, 'happy')]
EXPR = sorted(EXPR0, key=lambda e: e[0])

LOOK = [(0, (.8, .9)), (T_SNEEZE+.3, (1, .5)), (T_LAUNCH, (1, -.6)), (T_BALL_LAND, (.6, -1)),
        (T_S1_EDGE, (-.6, -1)), (T_S2_EDGE, (.8, -1)), (T_STALL, (1, -.8)), (T_PICK-.2, (1, .8)),
        (T_WIND, (1, -.8)), (T_TEETER, (0, -1)), (T_BONK, (0, 0)), (T_THUMB+.2, (-.3, 0))]


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


PIVOT = (FEET[0][0]+18, FLOOR)


def rotate_state(s, deg, pivot):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    px, py = pivot
    for k, v in list(s.items()):
        if isinstance(v, tuple) and len(v) == 2 and all(isinstance(c, float) for c in v):
            dx, dy = v[0]-px, v[1]-py
            s[k] = (px+dx*ca-dy*sa, py+dx*sa+dy*ca)
    s['foot_pitch'] = s.get('foot_pitch', 0)+deg
    s['farfoot_pitch'] = s.get('farfoot_pitch', 0)+deg
    return s


def fall_angle(t):
    """Stiff as a plank: tips forward and lands flat."""
    if t < T_FALL:
        return 0.
    q = (t-T_FALL)/.55
    if q < 1:
        return 84*q*q
    q = t-T_FALL-.55
    return 84-3*math.exp(-8*q)*math.sin(q*22)


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=-1), F)
    s = {k: (tuple(float(c) for c in v) if isinstance(v, tuple) and len(v) == 2 else v) for k, v in s.items()}
    s['t'] = t
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    fa = fall_angle(t)
    if fa:
        rotate_state(s, fa, PIVOT)
    return s


# ================================================================ props

WOOD, WOOD_DARK = '#9a6a45', '#6f4a2f'


def draw_dom(p, dm, a, off=(0., 0.)):
    px, py = dm.pivot()
    px += off[0]
    py += off[1]
    r = math.radians(a)*dm.d
    ca, sa = math.cos(r), math.sin(r)

    def tr(x, y):          # local: x along the fall direction (back = -w), y up (negative)
        x *= dm.d
        return px+x*ca-y*sa, py+x*sa+y*ca
    if dm.kind == 'shell':
        cx, cy = tr(-dm.w/2, -dm.h*.42)
        shell(p, cx, cy+8, 1.1, '#f6cbb7', kind=0)
        return
    pts = [tr(-dm.w, 0), tr(0, 0), tr(0, -dm.h), tr(-dm.w, -dm.h)]
    p.poly(pts, dm.col, stroke=color(dm.col, '#000000', .35), width=1.1)
    p.line([tr(-dm.w*.25, -2), tr(-dm.w*.25, -dm.h+2)], '#ffffff', 1.2, .45)
    mx, my = tr(-dm.w/2, -dm.h/2)
    p.line([tr(-dm.w+.5, -dm.h/2), tr(-.5, -dm.h/2)], color(dm.col, '#000000', .3), 1, .7)


def dom_offset(dm, t):
    """Edge dominoes slide off and drop to the shelf below; returns (angle, offset)."""
    a = angle(dm, t)
    if dm in (S1_ROW[-1], S2_ROW[-1]) and dm.t0 is not None and t > dm.t0+dm.T:
        lower = 'S2' if dm is S1_ROW[-1] else 'S3'
        q = t-(dm.t0+dm.T)
        drop = SHELVES[lower][0]-dm.base
        y = min(drop, .5*G*q*q)
        return min(170, 112+200*q), (dm.d*(6+20*min(q, .3)), y)
    if dm is FINAL:
        return final_pose(t)
    return a, (0., 0.)


def draw_shelf(p, key):
    y, x0, x1 = SHELVES[key]
    p.rect((x0, y, x1, y+11), WOOD, stroke=WOOD_DARK, width=1.2)
    p.line([(x0+2, y+2), (x1-2, y+2)], '#c08d60', 1.2, .8)
    for bx in (x0+40, x1-40):
        p.poly([(bx-3, y+11), (bx+3, y+11), (bx+3, y+34), (bx-20*(1 if bx < 270 else -1), y+11)], WOOD_DARK)


def backdrop(p):
    for i in range(40):
        q = i/39
        p.rect((-20, -20+i*22, 560, -20+(i+1)*22+1), color('#2c3b55', '#e2b98b', q**1.4))
    for x in range(-20, 560, 34):
        p.rect((x, -20, x+3, FLOOR), '#000000', a=.05)
    p.glow(270, 120, 260, '#ffd9a0', .35)
    # floor
    p.rect((-20, FLOOR, 560, 980), '#8a5a3a')
    for y in (FLOOR+22, FLOOR+52, FLOOR+90):
        p.line([(-20, y), (560, y)], '#74492d', 1.4, .8)
    p.line([(-20, FLOOR), (560, FLOOR)], '#b07a50', 2)
    # skirting board
    p.rect((-20, FLOOR-14, 560, FLOOR), '#d9c3a2')
    for k in SHELVES:
        draw_shelf(p, k)
    # shelf decor at the free ends
    p.rect((508, 130, 526, 170), '#b06b47')
    for dx, dy in ((-8, -10), (0, -18), (8, -8)):
        p.ellipse((517+dx-8, 130+dy-6, 517+dx+8, 130+dy+6), '#5f9a5c')
    for i, (w, h, c) in enumerate(((10, 46, '#3f6e9c'), (8, 40, '#c64a44'), (12, 50, '#e1b85a'))):
        x = 4+sum(v[0] for v in ((10,), (8,), (12,))[:i])
        p.rect((x, 300-h, x+w, 300), c, stroke='#00000033', width=1)


def seesaw(p, t):
    """Ruler on a little wooden block; ball on the low end until the last floor domino hits."""
    px, py = SEESAW_PIVOT
    p.poly([(px-9, FLOOR), (px+9, FLOOR), (px, py)], WOOD_DARK)
    tilt = 17 if t < T_SEESAW else (17-34*ease(clamp((t-T_SEESAW)/.08)))
    r = math.radians(tilt)
    dx, dy = RULER/2*math.cos(r), RULER/2*math.sin(r)
    a, b = (px-dx, py-dy-2), (px+dx, py+dy-2)
    p.line([a, b], '#e7d27a', 5)
    for k in range(1, 8):
        q = k/8
        x, y = mix(a[0], b[0], q), mix(a[1], b[1], q)
        p.line([(x, y-2), (x, y+1)], '#7b6a2f', 1, .8)


def ball_pos(t):
    if t < T_LAUNCH:
        return BALL0
    q = t-T_LAUNCH
    vy = math.sqrt(2*G*(BALL0[1]-BALL_PEAK_Y))
    if t < T_BALL_LAND:
        x = mix(BALL0[0], BALL_LAND_X+18, clamp(q/(_up+_down)))
        x = BALL0[0]+16+(BALL_LAND_X-BALL0[0]-16)*clamp((q-_up)/_down) if q > _up else BALL0[0]+16*q/_up
        return (x, BALL0[1]-vy*q+.5*G*q*q)
    q = t-T_BALL_LAND
    y = SHELVES['S1'][0]-BALL_R
    x = BALL_LAND_X-90*q
    stop = S1_ROW[0].x+S1_ROW[0].w/2+BALL_R+1
    return (max(x, stop), y)


def draw_ball(p, t):
    x, y = ball_pos(t)
    if T_LAUNCH < t < T_BALL_LAND:
        q = t-T_LAUNCH
        for k in range(1, 5):
            bx, by = ball_pos(t-k*.025)
            p.ellipse((bx-BALL_R*.8, by-BALL_R*.8, bx+BALL_R*.8, by+BALL_R*.8), '#ff9a3c', a=.18*(5-k)/4)
    p.ellipse((x-BALL_R, y-BALL_R, x+BALL_R, y+BALL_R), '#f0812e', stroke='#a8501a', width=1.2)
    p.ellipse((x-3.5, y-5, x+.5, y-1.5), '#ffd2a0', a=.8)


def spare_box(p):
    x0, x1 = BOX_X
    p.rect((x0, FLOOR-24, x1, FLOOR), '#c4a06a', stroke='#8b6a40', width=1.2)
    for i, c in enumerate(('#e05a5a', '#e9b44c', '#5aa9e0', '#7bc47f')):
        x = x0+5+i*8
        p.rect((x, FLOOR-34+(i % 2)*3, x+5, FLOOR-20), c, stroke='#00000044', width=1)


def spare_in_flight(t):
    """Thrown spare domino: hand -> the stalled domino, spinning."""
    if not (T_REL <= t < T_HIT):
        return None
    q = (t-T_REL)/(T_HIT-T_REL)
    a = (148., 470.)
    nx = STALL_N
    b = (nx.x-nx.d*nx.w, nx.base-nx.h*.75)
    x = mix(a[0], b[0], q)
    y = mix(a[1], b[1], q)-90*math.sin(math.pi*q)
    return x, y, q*720


def draw_spare(p, t, s):
    if T_PICK <= t < T_REL:
        hx, hy = s['hand']
        p.rect((hx-3, hy-16, hx+3, hy+2), '#7bc47f', stroke='#00000055', width=1)
    f = spare_in_flight(t)
    if f:
        x, y, rot = f
        r = math.radians(rot)
        pts = [(x+dx*math.cos(r)-dy*math.sin(r), y+dx*math.sin(r)+dy*math.cos(r))
               for dx, dy in ((-3, -9), (3, -9), (3, 9), (-3, 9))]
        p.poly(pts, '#7bc47f', stroke='#00000055', width=1)
    if T_HIT <= t < T_HIT+3:
        nx = STALL_N
        q = t-T_HIT
        x = nx.x-nx.d*12-30*q
        y = min(nx.base-4, nx.base-nx.h*.75+.5*G*q*q)
        p.rect((x-9, y-3, x+9, y+3), '#7bc47f', stroke='#00000055', width=1)


def sneeze_gust(p, t):
    q = (t-T_SNEEZE)/.35
    if not 0 <= q < 1:
        return
    for k in range(4):
        y0 = 690+k*9
        pts = [(150+q*60+i*8, y0+i*(5+k*2)+q*40) for i in range(6)]
        p.line(pts, '#ffffff', 2.2, (1-q)*.8)
    for k in range(5):
        x = 160+k*11+q*70
        y = 700+k*13+q*60
        p.ellipse((x-1.8, y-1.8, x+1.8, y+1.8), '#cfe8ff', a=1-q)


def stars(p, t, s):
    if not (T_BONK < t < T_DAZE1+.3):
        return
    hx, hy = s['head']
    a = 1-clamp((t-T_DAZE1)/.3)
    for k in range(3):
        ang = t*6+k*2.094
        x = hx+40*math.cos(ang)
        y = hy-44+9*math.sin(ang)
        pts = []
        for i in range(10):
            r = 7 if i % 2 == 0 else 3
            q = i*math.pi/5-math.pi/2
            pts.append((x+r*math.cos(q), y+r*math.sin(q)))
        p.poly(pts, '#ffd447', stroke='#b98a1a', width=1, a=a)


def bonk_fx(p, t, s):
    q = (t-T_BONK)/.25
    if 0 <= q < 1:
        hx, hy = s['head']
        for k in range(7):
            ang = -math.pi/2+(k-3)*.42
            r0, r1 = 40+q*10, 54+q*18
            p.line([(hx+r0*math.cos(ang), hy-6+r0*math.sin(ang)),
                    (hx+r1*math.cos(ang), hy-6+r1*math.sin(ang))], '#ffffff', 2.6, 1-q)


def thumb(p, t, s):
    if t < T_THUMB+.18:
        return
    hx, hy = s['hand']
    a = clamp((t-T_THUMB-.18)/.08)
    if t >= T_FALL:
        return
    p.rect((hx-3.4, hy-19, hx+3.4, hy-4), CORE, radius=3.4, a=a)


# ================================================================ camera, frame

def wave_x(rowd, t):
    x = rowd[0].x
    for dm in rowd:
        if dm.t0 is not None and dm.t0 <= t:
            x = dm.x
    return x


def cam_keys():
    k = [
        (0.0, (2.35, 150, 690)),
        (T_SNEEZE+.3, (2.35, 160, 700)),
        (T_SNEEZE+.75, (1.3, 205, 640)),
        (T_SEESAW-.25, (1.3, 225, 640)),
        (T_SEESAW+.15, (1.0, 270, 480)),
        (T_BALL_LAND+.3, (1.0, 270, 480)),
    ]
    cut = .001
    close = (2.0, 135, 560)

    def follow(rowd, y, t0, t1, z=1.7):
        t = t0
        while t < t1:
            k.append((t, (z, max(262, wave_x(rowd, t)+rowd[0].d*25), y)))
            t += .25
        k.append((t1, (z, max(262, wave_x(rowd, t1)+rowd[0].d*25), y)))
    follow(S1_ROW, 235, T_BALL_LAND+.3+cut, NEAR1[0]+.1)
    k.extend([(NEAR1[0]+.1+cut, close), (NEAR1[1]+.35, close)])
    follow(S1_ROW, 235, NEAR1[1]+.35+cut, T_S1_EDGE-.1)
    k.extend([(T_S1_EDGE-.1+cut, (1.45, 170, 300)), (S2_ROW[0].t0+.25, (1.45, 170, 300))])
    follow(S2_ROW, 365, S2_ROW[0].t0+.25+cut, NEAR2[0]+.1)
    k.extend([(NEAR2[0]+.1+cut, close), (NEAR2[1]+.35, close)])
    follow(S2_ROW, 365, NEAR2[1]+.35+cut, T_S2_EDGE-.1)
    k.extend([
        (T_S2_EDGE-.1+cut, (1.45, 380, 430)),
        (S3_ROW[0].t0+.3, (1.4, 360, 470)),
        (S3_ROW[STALL].t0, (1.3, 212, 560)),
        (T_HIT+.6, (1.3, 212, 560)),
        (T_TEETER-.6, (1.3, 220, 540)),
        (T_TEETER+.3, (1.8, 150, 560)),
        (T_BONK, (1.9, 142, 560)),
        (T_THUMB, (1.95, 139, 560)),
        (T_FALL, (2.0, 160, 600)),
        (T_FALL+.55, (1.8, 330, 700)),
        (DURATION, (1.9, 360, 720)),
    ])
    return k


CAM = cam_keys()


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    shake = 0.
    for at, amp in ((T_SNEEZE, 3.), (T_BONK, 4.), (T_FALL+.55, 4.5)):
        if at <= t < at+.3:
            shake += amp*math.sin((t-at)*70)*(1-(t-at)/.3)
    return z, (x+shake, y)


@lru_cache(maxsize=4)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    backdrop(Painter(im, z, off))
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1217).normal(0, 1.1, (h, width, 1))
    xx = np.linspace(-1, 1, width)[None, :, None]
    return Image.fromarray(np.clip(arr*(1-.07*xx**2)+grain, 0, 255).astype('uint8'))


def state(t):
    s = hero(t)
    for dm in ALL:
        dom_offset(dm, t)
    return s


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    zr = round(z, 2)
    cr = (round(c[0]), round(c[1]))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    im = static_layer(width, zr, *cr).copy()
    p = Painter(im, zr, off)
    spare_box(p)
    seesaw(p, t)
    for dm in ALL:
        a, o = dom_offset(dm, t)
        draw_dom(p, dm, a, o)
    draw_ball(p, t)
    s = hero(t)
    draw_actor(im, s, zr, off, halo=(255, 236, 206), strength=.7)
    p = Painter(im, zr, off)
    thumb(p, t, s)
    draw_spare(p, t, s)
    sneeze_gust(p, t)
    stars(p, t, s)
    bonk_fx(p, t, s)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=.05, end=T_SNEEZE, hit=.3, lines=[(150, 62, [('Ah… ', WHITE), ('AH…', GOLD)], 0)]),
    dict(start=T_SNEEZE+.3, end=T_SNEEZE+1.6, hit=T_SNEEZE+.5, lines=[(330, 76, [('NOOO!', GOLD)], 0)]),
    dict(start=T_LAUNCH+.15, end=T_BALL_LAND+.3, hit=T_BALL_LAND, lines=[(72, 72, [('WHOA.', GOLD)], 0)]),
    dict(start=T_STALL+.4, end=T_REL, hit=T_STALL+.8, lines=[(520, 62, [('Come ', WHITE), ('on…', GOLD)], 0)]),
    dict(start=T_HIT+.05, end=T_HIT+1.1, hit=T_HIT+.2, lines=[(520, 76, [('YES!', GOLD)], 0)]),
    dict(start=T_TEETER+.25, end=T_TIP+.1, hit=T_TEETER+.6, lines=[(70, 66, [('Uh-oh.', GOLD)], 0)]),
    dict(start=T_THUMB+.3, end=T_FALL+.1, hit=T_THUMB+.6, lines=[(140, 66, [('Worth it.', GOLD)], 0)]),
    dict(start=T_SNIFF, end=DURATION+.2, hit=T_SNIFF+.3, lines=[(150, 62, [('Ah… ', WHITE)], 0)]),
]

# ================================================================ sound

import sound as S  # noqa: E402
from sound import tt, bp, lp, hp, add, fade, noise, click_metal, thump, whoosh, pat, pluck, pad, midi  # noqa: E402

PENTA = [0, 2, 4, 7, 9]


def note(i, base):
    return base+PENTA[i % 5]+12*(i//5)


def wood_click(d=.05, f=2400):
    t = tt(d)
    return fade(bp(noise(d), f*.6, f*2.2)*np.exp(-90*t)+np.sin(2*np.pi*f*t)*np.exp(-70*t)*.3, .0005, .01)


def mallet(f, d=.5):
    t = tt(d)
    x = np.sin(2*np.pi*f*t)*np.exp(-7*t)+.35*np.sin(2*np.pi*f*4*t)*np.exp(-20*t)
    return fade(x*.5, .001, .05)


def sneeze(d=.5):
    t = tt(d)
    burst = bp(noise(d), 500, 6000)*np.exp(-9*t)*np.minimum(1, t/.01)
    return fade(burst+np.sin(2*np.pi*180*t)*np.exp(-25*t)*.6, .001, .06)


def inhale(d):
    t = tt(d)
    return fade(bp(noise(d), 800, 3500)*(t/d)**1.5*.6, .02, .01)


def whistle_trill(d):
    t = tt(d)
    f = 1800+500*np.sin(2*np.pi*7*t)
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.25, .02, .1)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, inhale(T_SNEEZE), 0.0, .55, -.2, 'inhale before the sneeze', 'foley')
    add(fx, sneeze(), T_SNEEZE, .7, 0, 'ACHOO (non-verbal burst)', 'foley')
    add(fx, inhale(DURATION-T_SNIFF+.1), T_SNIFF, .45, .2, 'inhale again by the shell: loops into the opening sneeze', 'foley')
    for tc, tg in (NEAR1, NEAR2):
        for k in range(int((tg-tc)/.16)):
            add(fx, wood_click(.03, 2200), tc+.08+k*.16, .15, 0, 'near-stall wobble' if k == 0 else None, 'foley')
    bases = {'F': 60, 'S1': 72, 'S2': 67, 'S3': 69}
    for row_ in (FLOOR_ROW, S1_ROW, S2_ROW, S3_ROW):
        for i, dm in enumerate(row_):
            if dm.t0 is None or dm is FINAL:
                continue
            at = dm.contact_time() if dm.next is not None else dm.t0+dm.T*.7
            pan = S.pan_of(dm.x)
            add(fx, wood_click(), at, .35, pan, 'domino clicks (each one a rising marimba note)' if i == 0 and dm.seg == 'F' else None, 'foley')
            add(fx, mallet(midi(note(i % 10, bases[dm.seg]))), at, .16, pan)
    add(fx, wood_click(.06, 1500), T_SEESAW, .6, .7, 'ruler seesaw flips', 'foley')
    add(fx, whoosh(.8, 300, 3500), T_LAUNCH, .55, .7, 'ball launched to the top shelf', 'foley')
    add(fx, thump(.15, 260, .5), T_BALL_LAND, .3, .6, 'ball lands on the shelf', 'foley')
    add(fx, wood_click(.06, 1800), T_STALL, .4, 0, 'stall: the chain stops', 'foley')
    add(fx, wood_click(.04, 2000), T_STALL+.12, .2, 0)
    add(fx, pat(.1), T_PICK, .3, -.5, 'picks a spare domino', 'foley')
    add(fx, whoosh(.45, 400, 3000), T_REL, .45, -.2, 'throw', 'foley')
    add(fx, wood_click(.06, 2600), T_HIT, .6, 0, 'spare hits the stalled domino', 'foley')
    for k in range(6):
        add(fx, wood_click(.04, 1500+300*(k % 2)), T_TEETER+k*.25, .25, -.6, 'last domino teeters (tick-tock)' if k == 0 else None, 'foley')
    add(fx, whoosh(.4, 200, 1800), T_TIP, .35, -.6, 'it swings down', 'foley')
    t = tt(.35)
    bonk = np.sin(2*np.pi*np.cumsum(520*np.exp(-4*t))/S.SR)*np.exp(-7*t)
    add(fx, fade(bonk*.7, .001, .05), T_BONK, .8, -.6, 'BONK', 'foley')
    add(fx, thump(.2, 140, .5), T_BONK, .5, -.6)
    add(fx, whistle_trill(1.2), T_BONK+.15, .25, -.5, 'cartoon dizzy trill', 'foley')
    add(fx, mallet(midi(84), .6), T_THUMB+.2, .3, -.3, 'ding: thumbs up', 'foley')
    add(fx, whoosh(.5, 200, 1500), T_FALL, .35, 0, 'falls stiff as a plank', 'foley')
    add(fx, thump(.35, 90, .4), T_FALL+.55, .9, 0, 'thud on the floor', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    room = lp(S.RNG.normal(size=S.N), 300)
    for ch in (0, 1):
        amb[:, ch] += room*.03
    S.CUES.append(dict(time=0, duration=S.DUR, name='quiet room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    chords = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]
    bar = 2.0
    b = 0
    t0 = T_SNEEZE+.1
    while t0+b*bar < DURATION:
        bt = t0+b*bar
        quiet = T_STALL-.1 <= bt < T_HIT
        if not quiet and bt < T_TEETER:
            c = chords[b % 4]
            add(mus, pad([midi(n) for n in c], bar+.3), bt, .55, 0)
            add(mus, pluck(midi(c[0]-12), 1.4, .4), bt, .35, -.1)
        b += 1
    # a low suspense drone under the stall and under the teeter
    for a0, a1 in ((T_STALL, T_HIT), (T_TEETER, T_BONK)):
        t = tt(a1-a0)
        drone = np.sin(2*np.pi*midi(43)*t)*np.minimum(1, t/.2)*np.minimum(1, (a1-a0-t)/.1)
        add(mus, lp(drone, 400)*.09, a0, 1., 0)
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_THUMB), T_THUMB, .5, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='soft pad loop; stops on the stall and the teeter; warm chord on thumbs up', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261217)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    return S.master(fx, amb, mus, out_dir)
