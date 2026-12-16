"""Эпизод «Stick vs Ketchup #1» (Последняя капля): формат v2 — крупный кадр 0, 10 с, нарастающие провалы.

Hook (frame 0): close-up, Stick angrily squeezes an upside-down ketchup bottle over a plate of fries.
"LAST DROP." Squeeze: only a sad pfft. Shake: nothing. He peeks into the nozzle and squeezes —
SPLAT, right in the face. He slams the bottle on the floor and jumps on it: KABOOM, the whole kitchen
turns red... except the plate, which stays spotless. Silence. One drop slides off the lamp and lands
exactly on one fry. "Perfect."
Hidden shell: on the spice shelf.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import Painter, color, clamp, ease, mix, WHITE, GOLD
from poses import point
from actor import UPPER, FORE
from performance import sample
from typography import draw_titles as _draw_titles
from stage import keyed, K, finish_state, draw_actor, shell, clamp_camera


FPS, DURATION = 60, 10.2
F = -1
GROUND = 816
COUNTER = (40, 652, 344, 816)
PLATE = (288, 646)                 # plate centre on the counter
FRY = (300, 634)                   # the fry that gets the last drop
LAMP = (300, 300)                  # lamp shade bottom (the drop falls from here)
RED = '#d62d20'
RED_D = '#9e1d14'

T_PFFT = (.32, .78)
T_SHAKE0, T_SHAKE1 = 1.05, 2.2
T_PEEK, T_SPLAT = 2.45, 3.15
T_THROW, T_LAND_B = 4.0, 4.35      # bottle hits the floor
T_CROUCH, T_APEX, T_STOMP = 4.55, 4.95, 5.25
T_STILL = 5.9
T_DRIP0, T_DRIP1 = 7.0, 7.6       # drop leaves the lamp / hits the fry
T_GRIN, T_PICK, T_BITE = 7.85, 8.2, 8.65
T_SNAP, T_CRASH = 9.05, 9.5        # the ketchup-heavy lamp snaps off and lands on his head
BOTTLE_FLOOR = (336, 806)

H = (410, 672)
FA = ((398, 816), (420, 816))


def KF(hip, torso, hand, far, feet=FA, head=0):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, F)


SQ = ((322, 586), (334, 594))          # both hands on the bottle over the plate
PEEK = ((356, 520), (362, 528))


def keys():
    k = [(0.0, KF((408, 670), -96, SQ[0], SQ[1], head=-14)),
         (.32, KF((406, 672), -98, (320, 590), (332, 598), head=-16)),
         (.55, KF((408, 670), -96, SQ[0], SQ[1], head=-14)),
         (.78, KF((406, 672), -98, (320, 590), (332, 598), head=-16)),
         (T_SHAKE0-.1, KF((408, 670), -96, (322, 580), (334, 588), head=-10))]
    t, up = T_SHAKE0, True
    while t < T_SHAKE1:
        dy = -22 if up else 16
        k.append((t, KF((408+(2 if up else -2), 670), -94 if up else -97, (322, 576+dy), (334, 584+dy), head=-6 if up else -12)))
        t += .115
        up = not up
    k += [
        (T_SHAKE1+.15, KF(H, -92, (330, 590), (340, 596), head=-4)),
        (T_PEEK, KF(H, -90, PEEK[0], PEEK[1], head=-2)),
        (T_SPLAT-.12, KF(H, -90, (352, 522), (358, 530), head=-2)),
        (T_SPLAT, KF((416, 674), -84, (350, 524), (356, 532), head=14)),
        (T_SPLAT+.35, KF((418, 676), -82, (362, 560), (370, 566), head=10)),
        (T_THROW-.25, KF(H, -96, (370, 470), (386, 480), head=-6)),
        (T_THROW, KF((404, 676), -100, (340, 640), (360, 640), head=-14)),
        (T_THROW+.3, KF(H, -92, (360, 640), (448, 640), head=-14)),
        (T_CROUCH, KF((396, 712), -98, (340, 640), (452, 640), ((380, 816), (408, 816)), -16)),
        (T_APEX, KF((372, 590), -92, (300, 520), (440, 520), ((350, 712), (380, 716)), -10)),
        (T_STOMP, KF((352, 690), -96, (290, 600), (420, 600), ((330, BOTTLE_FLOOR[1]), (352, BOTTLE_FLOOR[1])), -18)),
        (T_STOMP+.3, KF((352, 672), -90, (300, 620), (410, 620), ((330, 816), (352, 816)), -4)),
        (T_STILL-.15, KF((372, 664), -90, (330, 640), (400, 640), ((362, 790), (384, 796)), 0)),
        (T_STILL+.1, KF((396, 672), -90, (360, 650), (420, 652), ((384, 816), (408, 816)), 4)),
        (T_DRIP0, KF((396, 672), -92, (360, 650), (420, 652), ((384, 816), (408, 816)), -16)),
        (T_DRIP1, KF((396, 672), -94, (360, 650), (420, 652), ((384, 816), (408, 816)), -20)),
        (T_GRIN, KF((396, 672), -92, (360, 650), (420, 652), ((384, 816), (408, 816)), -8)),
        (T_PICK, KF((396, 672), -96, (FRY[0]+14, FRY[1]+2), (420, 652), ((384, 816), (408, 816)), -14)),
        (T_BITE-.2, KF((396, 672), -90, (362, 542), (420, 652), ((384, 816), (408, 816)), 2)),
        (T_SNAP, KF((396, 672), -88, (366, 548), (420, 652), ((384, 816), (408, 816)), -16)),
        (T_CRASH, KF((396, 676), -88, (366, 552), (420, 652), ((384, 816), (408, 816)), -16)),
        (T_CRASH+.12, KF((398, 712), -96, (372, 610), (436, 640), ((380, 816), (414, 816)), 10)),
        (DURATION, KF((398, 704), -94, (372, 604), (436, 636), ((380, 816), (414, 816)), 8)),
    ]
    k.sort(key=lambda x: x[0])
    return k


KEYS = keys()

EXPR = [(0, 'angry'), (T_PFFT[0]+.1, 'sad'), (T_SHAKE0, 'angry'), (T_PEEK, 'neutral'), (T_SPLAT, 'shock'),
        (T_SPLAT+.5, 'angry'), (T_APEX, 'angry'), (T_STOMP, 'shock'), (T_STILL, 'sad'), (T_DRIP1, 'shock'),
        (T_GRIN, 'grin'), (T_BITE, 'happy'), (T_SNAP+.05, 'shock'), (T_CRASH+.1, 'tired')]
LOOK = [(0, (-1, .6)), (T_SHAKE0, (-1, .4)), (T_PEEK, (-1, 0)), (T_SPLAT+.4, (1, 0)), (T_THROW, (-1, .7)),
        (T_STOMP, (0, 1)), (T_STILL, (-1, .2)), (T_DRIP0, (-1, -1)), (T_DRIP0+.35, (-1, .6)), (T_GRIN, (1, -.1)),
        (T_PICK, (-1, .4)), (T_BITE-.2, (-1, 0)), (T_SNAP+.05, (-.4, -1)), (T_CRASH+.1, (1, .2))]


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


# ================================================================ props

def bottle(p, x, y, ang, sq=0., s=1.35):
    """Squeeze bottle; (x, y) = grip centre, ang = nozzle direction in degrees (90 = straight down)."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)          # towards the nozzle
    vx, vy = -uy, ux

    def tr(u, v):
        return x+(u*ux+v*vx)*s, y+(u*uy+v*vy)*s
    w = 15*(1+.28*sq)
    body = [tr(-30, -w*.92), tr(14, -w), tr(22, -w*.7), tr(22, w*.7), tr(14, w), tr(-30, w*.92), tr(-34, 0)]
    p.poly(body, RED, stroke=RED_D, width=1.5)
    p.poly([tr(-20, -w*.55), tr(6, -w*.6), tr(6, w*.6), tr(-20, w*.55)], '#f6f1e6')
    p.poly([tr(-14, -w*.25), tr(0, -w*.3), tr(0, w*.3), tr(-14, w*.25)], '#58a05a')
    p.poly([tr(22, -9), tr(30, -8), tr(30, 8), tr(22, 9)], WHITE, stroke='#99aaaa', width=1)
    p.poly([tr(30, -3), tr(40, -1.5), tr(40, 1.5), tr(30, 3)], WHITE, stroke='#99aaaa', width=1)
    p.line([tr(-26, -w*.6), tr(8, -w*.7)], '#ffffff', 2, .35)
    return tr(41, 0)


def blob(p, x, y, r, c=RED, a=1., seed=0):
    rng = np.random.default_rng(seed)
    pts = []
    for k in range(22):
        ang = 2*math.pi*k/22
        rr = r*(.85+.3*rng.random())
        pts.append((x+rr*math.cos(ang), y+rr*math.sin(ang)))
    p.poly(pts, c, a=a)
    if r > 6:
        p.ellipse((x-r*.45, y-r*.5, x-r*.1, y-r*.25), '#ff8f80', a=.75*a)
    for k in range(int(rng.integers(2, 5))):
        ang = rng.random()*2*math.pi
        d = r*(1.3+rng.random()*.6)
        rr = r*(.15+.15*rng.random())
        p.ellipse((x+d*math.cos(ang)-rr, y+d*math.sin(ang)-rr, x+d*math.cos(ang)+rr, y+d*math.sin(ang)+rr), c, a=a)


def fries(p, red_fry=0.):
    px, py = PLATE
    p.ellipse((px-58, py-10, px+58, py+10), '#e9eef0', stroke='#b6c0c5', width=1.5)
    p.ellipse((px-44, py-6, px+44, py+6), '#f7fafb')
    rng = np.random.default_rng(7)
    for k in range(9):
        x = px-30+k*7.5
        ang = rng.uniform(-30, 30)
        a = math.radians(ang-90)
        L = rng.uniform(26, 36)
        p.line([(x, py-2), (x+L*math.cos(a), py-2+L*math.sin(a))], '#e8b33c', 6)
        p.line([(x, py-2), (x+L*math.cos(a), py-2+L*math.sin(a))], '#f6cf5c', 3.5)
    fx, fy = FRY
    p.line([(fx, fy+10), (fx+4, fy-22)], '#e8b33c', 7)
    p.line([(fx, fy+10), (fx+4, fy-22)], '#f8d566', 4)
    if red_fry > 0:
        p.ellipse((fx+4-6*red_fry, fy-26-5*red_fry, fx+4+6*red_fry, fy-26+5*red_fry), RED)


def lamp_pos(t, s=None):
    if t < T_SNAP:
        sw = 4*math.sin((t-8.7)*14) if t > 8.7 else 0.
        return LAMP[0]+sw, LAMP[1], 0.
    hx, hy = s['head'] if s else (390, 500)
    if t < T_CRASH:
        q = (t-T_SNAP)/(T_CRASH-T_SNAP)
        return mix(LAMP[0], hx, q), mix(LAMP[1], hy-30, q*q), 25*q
    return hx+2, hy-30, 12.


def lamp(p, t, s=None):
    x, y, rot = lamp_pos(t, s)
    if t < T_SNAP:
        p.line([(x, -40), (x, y-70)], '#55575c', 2)
        p.line([(x, y-70), (x+3, y-62), (x-1, y-56), (x, y-40)], '#55575c', 1.2)
        p.line([(x+1, y-64), (x+7, y-60)], '#c8a060', 1)
        p.line([(x, y-58), (x-6, y-55)], '#c8a060', 1)
    else:
        p.line([(LAMP[0], -40), (LAMP[0]+6*math.sin(t*9), LAMP[1]-60)], '#55575c', 2)
    if rot:
        a = math.radians(rot)
        def tr(dx, dy):
            return x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a)
        p.poly([tr(-40, 0), tr(-18, -42), tr(18, -42), tr(40, 0)], '#3b6e8f')
        p.poly([tr(-40, 0), tr(-28, -24), tr(-4, -30), tr(30, -14), tr(40, 0)], RED, a=.95)
        return
    p.poly([(x-40, y), (x-18, y-42), (x+18, y-42), (x+40, y)], '#3b6e8f')
    if t >= T_STOMP:
        p.poly([(x-40, y), (x-28, y-24), (x-4, y-30), (x+30, y-14), (x+40, y)], RED, a=.95)
        for i, dx in enumerate((-30, -12, 8, 26)):
            hang = 6+5*math.sin(i*2.1)+(8 if dx == 8 and t < T_DRIP0 else 0)
            p.ellipse((x+dx-4, y-2, x+dx+4, y+hang), RED)


def drip(p, t):
    if t < T_DRIP0-.6:
        return
    x = LAMP[0]+8
    if t < T_DRIP0:
        q = clamp((t-(T_DRIP0-.6))/.6)
        r = mix(3, 6, q)
        p.ellipse((x-r, LAMP[1]+6, x+r, LAMP[1]+8+r*2.2*(1+q)), RED)
        return
    if t < T_DRIP1:
        q = clamp((t-T_DRIP0)/(T_DRIP1-T_DRIP0))
        y = mix(LAMP[1]+16, FRY[1]-26, q*q)
        xx = mix(x, FRY[0]+4, q)
        p.ellipse((xx-6, y-9, xx+6, y+7), RED)
        p.ellipse((xx-3, y-6, xx, y-2), '#ff8a7a', a=.8)


def face_splat(p, s, t):
    if t < T_SPLAT:
        return
    hx, hy = s['head']
    q = clamp((t-T_SPLAT)/.12)
    blob(p, hx-12, hy-22, 14*q, seed=3)



SPLATS = [(x, y, r, i) for i, (x, y, r) in enumerate([
    (60, 420, 60), (150, 300, 50), (430, 330, 70), (500, 520, 55), (90, 580, 48), (380, 470, 44),
    (200, 470, 40), (300, 380, 46), (480, 720, 50), (130, 740, 55), (40, 240, 40), (520, 220, 46),
    (330, 560, 26), (170, 620, 30), (420, 760, 36), (260, 760, 42)])]


def kitchen_red(p, t):
    if t < T_STOMP:
        return
    q = clamp((t-T_STOMP)/.18)
    for x, y, r, i in SPLATS:
        if math.dist((x, y), PLATE) < 90 or abs(x-LAMP[0]) < 70 and LAMP[1] < y < PLATE[1]:
            continue
        cx, cy = mix(BOTTLE_FLOOR[0], x, ease(q)), mix(BOTTLE_FLOOR[1], y, ease(q))
        blob(p, cx, cy, .62*r*q, seed=20+i)
        if t > T_STOMP+.3:
            d = clamp((t-T_STOMP-.3)/2.)
            p.line([(x-r*.12, y+r*.35), (x-r*.12, y+r*.35+26*d)], RED, 5)


def flying(p, t):
    if not T_STOMP <= t < T_STOMP+.6:
        return
    q = (t-T_STOMP)/.6
    rng = np.random.default_rng(11)
    for k in range(22):
        ang = rng.uniform(-math.pi, 0)
        v = rng.uniform(300, 900)
        x = BOTTLE_FLOOR[0]+v*q*math.cos(ang)
        y = BOTTLE_FLOOR[1]+v*q*math.sin(ang)+600*q*q
        r = rng.uniform(5, 12)*(1-q*.5)
        p.ellipse((x-r, y-r, x+r, y+r), RED)


def crash_burst(p, t, s):
    if not T_CRASH <= t < T_CRASH+.55:
        return
    q = (t-T_CRASH)/.55
    hx, hy = s['head']
    rng = np.random.default_rng(13)
    for k in range(18):
        ang = rng.uniform(-math.pi, 0)
        v = rng.uniform(250, 600)
        x = hx+v*q*math.cos(ang)
        y = hy-30+v*q*math.sin(ang)+700*q*q
        r = rng.uniform(5, 11)*(1-q*.4)
        p.ellipse((x-r, y-r, x+r, y+r), RED)
    for k in range(6):
        a = math.pi*(k/5)+math.pi
        r1, r2 = 40+60*q, 55+90*q
        p.line([(hx+r1*math.cos(a), hy-30+r1*math.sin(a)), (hx+r2*math.cos(a), hy-30+r2*math.sin(a))], '#ffffff', 4, 1-q)


def body_red(p, s, t):
    if t < T_STOMP:
        return
    q = clamp((t-T_STOMP)/.15)
    for i, key in enumerate(('hip', 'knee', 'farknee', 'shoulder', 'elbow', 'farelbow')):
        x, y = s[key]
        blob(p, x+4*math.sin(i), y, 8*q, seed=40+i)
    hx, hy = s['head']
    blob(p, hx+18, hy-26, 9*q, seed=50)


def bottle_now(p, t, s):
    if t < T_THROW:
        a, b = s['hand'], s['farhand']
        gx, gy = point(a, b, .5)
        if t < T_SHAKE1+.15:
            ang = 96+(10*math.sin(t*27) if T_SHAKE0 <= t < T_SHAKE1 else 0)
            sq = max(math.exp(-((t-x)/.12)**2) for x in T_PFFT)
            gy += 26
        elif t < T_PEEK:
            q = ease(clamp((t-(T_SHAKE1+.15))/(T_PEEK-T_SHAKE1-.15)))
            ang, sq = mix(96, 8, q), 0.
        else:
            ang = 8
            sq = math.exp(-((t-T_SPLAT)/.1)**2)
        if t >= T_SPLAT+.35:
            ang = mix(8, -70, clamp((t-T_SPLAT-.35)/.3))
        if t < T_SHAKE0:
            gx += 1.6*math.sin(t*71)
            ang += 2*math.sin(t*53)
        tip = bottle(p, gx, gy, ang, sq)
        if t < T_SHAKE0:
            hx, hy = s['head']
            for k, (dx, dy) in enumerate(((32, 2), (37, 20))):
                yy = hy+dy+8*((t*1.3+k*.5) % 1)
                p.ellipse((hx+dx-3, yy-5, hx+dx+3, yy+4), '#7cc4ef')
        if t < T_SHAKE0:
            wob = 1.5*math.sin(t*9)
            p.ellipse((tip[0]-4, tip[1]-1, tip[0]+4, tip[1]+9+wob), RED)
        if T_PEEK <= t < T_SPLAT+.4 and t >= T_SPLAT-.02:
            pass
        return
    if t < T_LAND_B:
        q = clamp((t-T_THROW)/(T_LAND_B-T_THROW))
        a = s['hand']
        x = mix(a[0], BOTTLE_FLOOR[0], q)
        y = mix(a[1], BOTTLE_FLOOR[1], q*q)
        bottle(p, x, y, mix(-70, 180, q))
        return
    if t < T_STOMP:
        bottle(p, BOTTLE_FLOOR[0], BOTTLE_FLOOR[1]-2, 180)
        return
    # flattened
    x, y = BOTTLE_FLOOR
    p.poly([(x-40, y+8), (x+34, y+8), (x+30, y+2), (x-36, y+1)], RED, stroke=RED_D, width=1.5)


def splat_jet(p, t):
    if T_SPLAT-.03 <= t < T_SPLAT+.08:
        q = clamp((t-T_SPLAT+.03)/.11)
        p.line([(372, 522), (mix(372, 400, q), 516)], RED, 10)


# ================================================================ set

def backdrop(p):
    p.rect((-20, -20, 560, GROUND), '#f2e6cf')
    for y in range(40, GROUND, 52):
        p.line([(-20, y), (560, y)], '#e8dabd', 1.2)
    for x in range(-20, 560, 52):
        p.line([(x, 440), (x, 650)], '#e8dabd', 1)
    # window
    p.rect((350, 120, 510, 300), '#bfe4f4', stroke='#c9b48d', width=5)
    p.line([(430, 120), (430, 300)], '#c9b48d', 4)
    p.line([(350, 210), (510, 210)], '#c9b48d', 4)
    # spice shelf with the hidden shell
    p.rect((40, 420, 200, 430), '#a77b4e')
    for i, c in enumerate(('#c8363a', '#f4bd35', '#5cb85c')):
        p.rect((52+i*30, 390, 72+i*30, 420), c, radius=3)
    shell(p, 160, 416, 1.2)
    # counter
    x0, y0, x1, y1 = COUNTER
    p.rect((x0, y0, x1, y1), '#5f8fb0', stroke='#466e88', width=2)
    p.rect((x0-6, y0-8, x1+6, y0+4), '#efe9de', stroke='#c8bfae', width=1.5)
    for xx in (x0+70, x0+170):
        p.rect((xx-4, y0+40, xx+4, y0+60), '#d8d2c6', radius=3)
    p.line([(x0+138, y0+14), (x0+138, y1)], '#466e88', 2)
    p.rect((-20, GROUND, 560, 980), '#b98f64')
    for y in (840, 880, 930):
        p.line([(-20, y), (560, y)], '#a67e55', 1.2)


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    backdrop(Painter(im, z, off))
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1219).normal(0, 1.1, (h, width, 1))
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.07*np.abs(xx)**2
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


CAM = [(0, (5.0, 368, 556)), (.35, (4.6, 364, 562)), (.95, (2.1, 340, 478)), (T_SHAKE1, (2.1, 340, 482)), (T_PEEK, (3.3, 396, 524)),
       (T_SPLAT+.6, (3.3, 396, 524)), (T_THROW+.15, (1.55, 300, 600)), (T_STILL+.4, (1.55, 300, 600)),
       (T_STILL+.6, (1.55, 300, 600)), (T_DRIP0-.3, (2.2, 330, 450)), (T_DRIP1+.1, (2.8, 330, 590)), (T_GRIN, (2.5, 350, 580)),
       (T_SNAP-.05, (2.5, 350, 580)), (T_SNAP+.2, (2.0, 345, 500)), (DURATION, (2.3, 380, 560))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    sh = 0.
    for at, amp in ((T_SPLAT, 4.), (T_STOMP, 12.), (T_CRASH, 14.)):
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
    if t < T_SNAP:
        lamp(p, t)
    kitchen_red(p, t)
    fries(p, clamp((t-T_DRIP1)/.08) if t < T_PICK else 0.)
    s = hero(t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8a6a48', a=.35)
    if t >= T_THROW:
        bottle_now(p, t, s)
    draw_actor(im, s, zr, off, halo=(250, 244, 232), strength=.7)
    body_red(p, s, t)
    face_splat(p, s, t)
    if t < T_THROW:
        bottle_now(p, t, s)
    splat_jet(p, t)
    drip(p, t)
    flying(p, t)
    if t >= T_SNAP:
        lamp(p, t, s)
    crash_burst(p, t, s)
    if T_PICK <= t:
        a = s['hand']
        p.line([(a[0]-2, a[1]+6), (a[0]+2, a[1]-24)], '#e8b33c', 7)
        p.line([(a[0]-2, a[1]+6), (a[0]+2, a[1]-24)], '#f8d566', 4)
        if t < T_BITE:
            p.ellipse((a[0]-4, a[1]-30, a[0]+8, a[1]-20), RED)
    if T_PFFT[0] <= t < T_PFFT[0]+.3 or T_PFFT[1] <= t < T_PFFT[1]+.3:
        q = ((t-T_PFFT[0]) if t < T_PFFT[1] else (t-T_PFFT[1]))/.3
        a, b = s['hand'], s['farhand']
        gx, gy = point(a, b, .5)
        for k in range(3):
            p.ellipse((gx-4+k*5-3, gy+70+18*q+k*4-3, gx-4+k*5+3, gy+70+18*q+k*4+3), '#ffffff', a=.7*(1-q))
    if T_CRASH <= t < T_CRASH+.08:
        p.rect((-20, -20, 560, 980), '#ffffff', a=.4*(1-(t-T_CRASH)/.08))
    if T_STOMP <= t < T_STOMP+.12:
        p.rect((-20, -20, 560, 980), '#ffffff', a=.25*(1-(t-T_STOMP)/.12))
    im = im if im.mode == 'RGB' else im.convert('RGB')
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=1.0, hit=.05, lines=[(196, 30, [('STICK vs KETCHUP #1', WHITE)], 0), (126, 74, [('LAST ', WHITE), ('DROP.', GOLD)], 0)]),
    dict(start=T_SPLAT+.15, end=T_SPLAT+1.1, hit=T_SPLAT+.3, lines=[(126, 74, [('NOPE.', GOLD)], 0)]),
    dict(start=T_APEX-.2, end=T_STOMP, hit=T_APEX, lines=[(126, 70, [('FINE.', GOLD)], 0)]),
    dict(start=T_BITE-.3, end=T_SNAP+.1, hit=T_BITE, lines=[(126, 74, [('Perfect.', GOLD)], 0)]),
]


# ================================================================ sound

import sound as S  # noqa: E402
from sound import (tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, step, pat, click_metal)  # noqa: E402


def pfft(d=.28):
    t = tt(d)
    return fade(bp(noise(d), 300, 1400)*(.6+.4*np.sin(2*np.pi*31*t))*np.exp(-5*t), .005, .06)


def splat(d=.35):
    t = tt(d)
    return fade(lp(noise(d), 900)*np.exp(-11*t)*1.4+np.sin(2*np.pi*80*t)*np.exp(-14*t), .001, .08)


def boom(d=1.4):
    t = tt(d)
    low = np.sin(2*np.pi*(50+40*np.exp(-6*t))*t)*np.exp(-2.6*t)
    return fade(low*1.2+lp(noise(d), 1600)*np.exp(-3.5*t)*1.1, .001, .3)


def rattle(d):
    x = np.zeros(int(d*S.SR))
    t0 = 0.
    while t0 < d-.05:
        th = bp(noise(.06), 600, 3500)*np.exp(-60*tt(.06))
        s = int(t0*S.SR)
        x[s:s+len(th)] += th[:len(x)-s]
        t0 += .115
    return x


def plink(d=.6):
    t = tt(d)
    return fade(np.sin(2*np.pi*(1500-500*np.exp(-30*t))*t)*np.exp(-9*t)*.6, .001, .05)


def voice(d, f0, f1, vib=0.):
    """Wordless hero grunt: a hummed vowel with a pitch glide."""
    t = tt(d)
    f = f0+(f1-f0)*t/d+vib*np.sin(2*np.pi*7*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k for k in range(1, 6))
    return fade(bp(v, 200, 2400)*.5, .02, .06)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 70, .6), 0.0, .55, 0, 'hook sting: loud thump on frame 0', 'foley')
    add(fx, pluck(midi(45), .5, .4), 0.0, .3, 0, 'hook sting: low pluck', 'foley')
    add(fx, voice(.5, 180, 230), .02, .28, -.1, 'Stick strains: hnnngh', 'voice')
    for at in T_PFFT:
        add(fx, pfft(), at, .55, -.2, 'empty bottle: pfft', 'foley')
    add(fx, voice(.35, 200, 140), T_PFFT[1]+.3, .25, -.1, 'Stick: hmph', 'voice')
    add(fx, rattle(T_SHAKE1-T_SHAKE0), T_SHAKE0, .5, -.2, 'violent shaking', 'foley')
    add(fx, voice(.9, 170, 200, 25), T_SHAKE0+.1, .22, -.1, 'Stick: grrr', 'voice')
    add(fx, voice(.25, 260, 300), T_PEEK+.1, .2, 0, 'Stick: hm?', 'voice')
    add(fx, splat(), T_SPLAT, .8, .1, 'SPLAT in the face', 'foley')
    add(fx, voice(.4, 420, 250), T_SPLAT+.05, .3, .1, 'Stick: AH!', 'voice')
    add(fx, whoosh(.3, 300, 2500), T_THROW-.2, .4, -.1, 'throws the bottle down', 'foley')
    add(fx, clunk(.25, 180), T_LAND_B, .45, -.1, 'bottle hits the floor', 'foley')
    add(fx, whoosh(.4, 200, 1800), T_CROUCH+.1, .35, -.1, 'jump', 'foley')
    add(fx, voice(.4, 180, 320), T_CROUCH+.15, .3, -.1, 'Stick: HYAA', 'voice')
    add(fx, boom(), T_STOMP, 1.0, 0, 'KABOOM: the bottle explodes', 'foley')
    add(fx, splat(.5), T_STOMP+.05, .7, -.4, 'ketchup hits the walls (L)', 'foley')
    add(fx, splat(.5), T_STOMP+.11, .7, .4, 'ketchup hits the walls (R)', 'foley')
    for i in range(5):
        add(fx, splat(.2), T_STOMP+.4+i*.17, .18, (-1)**i*.4, 'dripping' if i == 0 else None, 'foley')
    add(fx, pluck(midi(84), .3, 1.), T_DRIP0, .12, 0, 'drop lets go of the lamp', 'foley')
    add(fx, whoosh(.5, 900, 3000), T_DRIP0+.05, .12, 0, 'drop falls', 'foley')
    add(fx, plink(), T_DRIP1, .7, 0, 'PLINK: lands exactly on the fry', 'foley')
    add(fx, voice(.5, 220, 330), T_GRIN-.05, .25, 0, 'Stick: ohhh', 'voice')
    add(fx, pat(.1), T_PICK, .3, 0, 'picks up the fry', 'foley')
    add(fx, thump(.12, 600, .8), T_BITE, .35, 0, 'crunch', 'foley')
    for i, n in enumerate((72, 76, 79, 84)):
        add(fx, pluck(midi(n), .6, 1.), T_BITE+.05+i*.07, .14, 0, 'perfect arpeggio' if i == 0 else None, 'foley')
    add(fx, click_metal(.08, 1800), T_SNAP, .5, -.1, 'SNAP: the lamp cord breaks', 'foley')
    add(fx, whoosh(.45, 300, 2200), T_SNAP+.05, .4, 0, 'lamp falls', 'foley')
    add(fx, voice(.3, 300, 420), T_SNAP+.1, .25, 0, 'Stick: uh-', 'voice')
    add(fx, clunk(.5, 120), T_CRASH, .9, 0, 'BONK: lamp lands on his head', 'foley')
    add(fx, boom(.9), T_CRASH, .7, 0, 'crash boom', 'foley')
    add(fx, splat(.5), T_CRASH+.03, .8, 0, 'SPLASH: the ketchup from the lamp', 'foley')
    for i, n in enumerate((55, 54, 53, 52)):
        add(fx, pluck(midi(n), .3, .4), T_CRASH+.2+i*.09, .2, 0, 'wah-wah' if i == 0 else None, 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    room = lp(S.RNG.normal(size=S.N), 300)
    amb += (room*.025)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='kitchen room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/128
    chords = [(57, 60, 64), (55, 59, 62), (53, 57, 60), (52, 56, 59)]
    t0, b = 0., 0
    while t0 < T_STOMP-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .45, 0)
        for i, idx in enumerate([0, 2, 1, 2]):
            at = t0+i*beat/2
            if at < T_STOMP-.05:
                add(mus, pluck(midi(c[idx]+12), .4, 1.), at, .14, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (48, 55, 60)], T_CRASH-T_GRIN), T_GRIN, .5, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: tense plucky groove until the KABOOM, silence, warm pad on "Perfect."', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261219)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
