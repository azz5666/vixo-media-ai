"""Experiment E2 "Series" — Part 2 (the LAST Part 2; built to stand alone), recipe "a fight with an object everyone
knows": a hissing box of fireworks. NEW IN STICK'S WORLD (owner 31.12 rule): a new effect — SLOW MOTION at the
moment of failure.

Frame 0: Stick's whole, panicking face right next to the box of fireworks he is pressing shut — every fuse hissing.
"IT'S GONNA BLOW." He stomps the fuses (hot foot!), sits on the box (it bucks him), dumps a huge snowball on it —
PSSSH, silence, relief... POP: ONE rocket shoots straight up. SLOW MOTION: it tumbles back down, right at him...
it lands in the snow beside him. Phew. Then it goes off in his face: a puff of soot. HAPPY NEW YEAR.
Signature ending: stage.cap_fix + stick_logo.
"""
import math

import numpy as np
from PIL import Image

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import Painter, clamp, ease, mix, font, WHITE, GOLD
from poses import point
from actor import UPPER, FORE
from performance import sample
from typography import draw_titles as _draw_titles
from stage import K, finish_state, draw_actor, clamp_camera, keyed, shell, cap_fix
from punch import squash, stretch, shake, speed_lines, impact


FPS = 60
GROUND = 816
INK = '#23232b'
BRAND = ['#ffc531', '#ff7a45', '#e53935', '#40c4ff', '#69f0ae']

COLD = 1.0
T_STOMP = (1.15, 1.45)
T_SIT = 1.9
T_SNOW = 2.75              # dumps the snowball: PSSSH
T_QUIET = 3.1
T_POP = 3.75               # one rocket shoots up
SLOW = (4.2, 5.4)          # slow motion: it falls back at him
T_LAND = 5.4               # lands in the snow beside him
T_PUFF = 5.9               # ...and goes off in his face
T_END = 7.0
DURATION = 8.0

H = (200, 676)
FEET = ((188, GROUND), (212, GROUND))
BOX = (262, 338)
BOXY = 700


def KF(hip, torso, hand, far, feet=FEET, head=0, facing=1):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3*facing, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, facing)


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


def hissing(t):
    return t < T_SNOW+.05 or T_POP-.25 <= t < T_POP+.1


# ================================================================ Stick

def keys():
    k = [(0., KF((204, 690), -70, (286, 662), (276, 660), FEET, 14)),                          # pressing the box shut
         (.2, KF((204, 696), -66, (288, 668), (278, 666), FEET, 18)),
         (.4, KF((204, 690), -70, (286, 662), (276, 660), FEET, 12)),
         (.6, KF((204, 696), -66, (288, 668), (278, 666), FEET, 18)),
         (COLD-.05, KF((204, 690), -70, (286, 662), (276, 660), FEET, 14))]
    for at in T_STOMP:                                                                       # slaps the fuses — hot hand!
        k.append((at-.15, KF((204, 680), -84, (250, 520), (170, 600), FEET, 0)))
        k.append((at, KF((208, 690), -72, (296, 630), (170, 610), FEET, 10)))
        k.append((at+.15, KF((200, 676), -96, (214, 470), (150, 600), FEET, -10)))
    k += [(T_SIT-.2, KF(H, -92, (240, 620), (180, 620), FEET, 0)),
          (T_SIT, KF((212, 688), -58, (286, 664), (276, 662), FEET, 24)),                       # blows on the fuses
          (T_SIT+.04, KF((212, 688), -58, (286, 664), (276, 662), FEET, 26)),
          (T_SIT+.18, KF((180, 644), -104, (110, 560), (196, 520), ((162, 780), (188, 772)), -6)),  # FLARE blasts him back
          (T_SIT+.36, KF((172, 676), -100, (120, 580), (200, 560), ((160, GROUND), (184, GROUND)), -8)),
          (T_SIT+.5, KF(H, -92, (230, 560), (170, 560), FEET, 0)),
          (T_SNOW-.3, KF(H, -92, (200, 450), (240, 450), FEET, -10)),                          # a huge snowball overhead
          (T_SNOW, KF((212, 690), -74, (290, 620), (300, 640), FEET, 10)),                       # dumps it
          (T_QUIET, KF(H, -90, (250, 640), (170, 640), FEET, 0)),
          (T_POP-.1, KF(H, -86, (250, 620), (170, 620), FEET, -6)),                              # phew
          (T_POP+.2, KF((200, 674), -90, (240, 520), (160, 520), FEET, -14)),                    # looks up
          (SLOW[0], KF((200, 674), -90, (236, 500), (164, 500), FEET, -16)),
          (T_LAND-.2, KF((196, 690), -100, (240, 560), (150, 560), FEET, 14)),                   # ducks
          (T_LAND+.3, KF(H, -88, (250, 620), (170, 630), FEET, 0)),                              # phew... again
          (T_PUFF-.05, KF(H, -86, (250, 620), (170, 630), FEET, -4)),
          (T_PUFF+.15, KF((196, 684), -100, (230, 600), (160, 600), FEET, 10)),                  # soot face
          (T_END, KF(H, -90, (250, 640), (180, 650), FEET, 0)),
          (DURATION, KF(H, -90, (250, 642), (180, 652), FEET, 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (.35, 'panic'), (T_STOMP[0], 'rage'), (T_STOMP[0]+.05, 'shock'), (T_SIT, 'determined'),
        (T_SIT+.06, 'shock'), (T_SNOW-.3, 'rage'), (T_QUIET, 'grin'), (T_POP, 'shock'), (SLOW[0], 'panic'),
        (T_LAND+.2, 'grin'), (T_PUFF, 'shock'), (T_PUFF+.3, 'tired')]
LOOK = [(0, (1, .3)), (T_STOMP[0], (1, .9)), (T_SIT, (0, 0)), (T_SNOW, (1, .5)), (T_POP, (1, -1)), (SLOW[0], (0, -1)),
        (T_LAND, (1, .5)), (T_PUFF+.3, (0, 0))]


def st_time(t):
    """Story time: slow motion (0.35x) between SLOW[0] and SLOW[1], compressed back afterwards."""
    return t


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    for at in (.2, .6):
        s = squash(s, at, t, amount=.08)
    for at in T_STOMP:
        s = stretch(s, at+.12, t, amount=.16)
    s = stretch(s, T_SIT+.12, t, amount=.18)
    s = squash(s, T_SNOW, t, amount=.14)
    s = stretch(s, T_POP+.1, t, amount=.2)
    s = squash(s, T_LAND-.1, t, amount=.14)
    s = squash(s, T_PUFF+.1, t, amount=.2)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


def box(p, t):
    x0, x1 = BOX
    hiss = hissing(t)
    jit = (8 if t < T_SNOW else 3)*math.sin(t*70) if hiss else 0
    p.rect((250, BOXY, 400, GROUND), '#78909c', stroke=INK, width=1.5)                      # the snowy wall
    p.ellipse((242, BOXY-10, 408, BOXY+8), '#ffffff')
    lift = box_lift(t)
    retract = 0.
    for k, (dx, c) in enumerate(((10, '#e53935'), (24, '#40c4ff'), (38, '#ffc531'), (52, '#69f0ae'), (66, '#ff7a45'))):
        if k == 0 and t >= T_POP:
            continue
        h = (36+(k*17) % 22)*(1-retract)+4
        x = x0+dx+jit*(1 if k % 2 else -1)
        lf = (6*math.sin(t*30+k) if hiss else 0)+box_lift(t)
        top = BOXY-36-h-lf
        p.rect((x-5, top, x+5, BOXY-36-lf), c, stroke=INK, width=1.2)
        p.rect((x-5, top+10, x+5, top+14), '#ffffff')
        p.poly([(x-6, top), (x+6, top), (x, top-12)], c, stroke=INK, width=1.2)
        base = BOXY-36-lf
        p.poly([(x-5, base-14), (x-11, base), (x-5, base)], c, stroke=INK, width=1)
        p.poly([(x+5, base-14), (x+11, base), (x+5, base)], c, stroke=INK, width=1)
        p.line([(x, base), (x+4*math.sin(k), base+6), (x-3, base+10)], INK, 1.6)
        if hiss:                                                                           # fuse sparks
            fy = BOXY-48-lf
            for j in range(6):
                a = t*30+j*1.1+k
                ln = 14+10*((j+int(t*40)) % 3)
                p.line([(x, fy), (x-ln*abs(math.cos(a))-4, fy-10-ln*.8*abs(math.sin(a)))], '#ffe082', 2.4)
            p.glow(x, fy, 40, '#ff7a45', .85)
            sm = (t*1.5+k*.2) % 1                                                           # smoke from every fuse
            p.ellipse((x-8-10*sm, fy-30-60*sm-8-10*sm, x+8+10*sm, fy-30-60*sm+8+10*sm), '#b0bec5', a=.5*(1-sm))
    if T_SIT+.05 <= t < T_SIT+.4:                                                          # the FLARE that blasts him back
        q = (t-T_SIT-.05)/.35
        p.glow((x0+x1)/2-40, BOXY-100, 150*(1-q*.5), '#ffffff', .8*(1-q)**2)
        p.glow((x0+x1)/2-20, BOXY-70, 120*(1-q*.5), '#ffc531', .95*(1-q))
        for j in range(12):
            a = math.pi+(j-5.5)*.16
            ln = 60+50*((j*7) % 3)
            p.line([((x0+x1)/2, BOXY-60), ((x0+x1)/2+ln*math.cos(a), BOXY-60+ln*.5*math.sin(a)-60-ln*.7)], '#ffe082', 3, a=1-q)
    if t < COLD:                                                                           # shake lines: it's about to go
        for sgn, xx in ((-1, x0-8), (1, x1+8)):
            for j in range(3):
                yy = BOXY-34+j*12
                p.line([(xx, yy), (xx+sgn*14, yy-3)], WHITE, 2.2)
    p.rect((x0, BOXY-40-lift, x1, BOXY-lift), '#8d6e63', stroke=INK, width=2)
    p.rect((x0, BOXY-40-lift, x1, BOXY-33-lift), '#a1887f', stroke=INK, width=1)
    cx_, cy_ = (x0+x1)/2, BOXY-18-lift                                                            # a starburst decal (no text)
    pts = []
    for k in range(16):
        r = 16 if k % 2 == 0 else 7
        a = k*math.pi/8
        pts.append((cx_+r*math.cos(a), cy_+r*math.sin(a)))
    p.poly(pts, '#e53935', stroke='#ffc531', width=1.5)



def box_lift(t):
    """The box jolts under him and bucks him off."""
    if T_SIT+.1 <= t < T_SIT+.3:
        return 14*math.sin(math.pi*(t-T_SIT-.1)/.2)
    return 0.


_HEAD = []


def puff_head():
    if not _HEAD:
        _HEAD.append(hero(T_PUFF)['head'])
    return _HEAD[0]


LAND_X = 134


def rocket_xy(t):
    """The one rocket: up out of frame, then the slow tumble down into the snow beside him."""
    if t < T_POP:
        return None
    if t < SLOW[0]:
        q = (t-T_POP)/(SLOW[0]-T_POP)
        return BOX[0]+10, mix(BOXY-60, 120, ease(q)), 0.
    if t < T_LAND:
        q = (t-SLOW[0])/(T_LAND-SLOW[0])
        return mix(96, LAND_X, q)+14*math.sin(q*9), mix(330, GROUND-20, q**1.3), q*4.712
    if t < T_PUFF-.14:
        return LAND_X, GROUND-20, 4.712
    q = clamp((t-(T_PUFF-.14))/.14)
    hx, hy = puff_head()
    qq = 1-(1-q)**2.5
    return mix(LAND_X, hx+14, q**3), mix(GROUND-20, hy+14, qq)-60*math.sin(math.pi*q), mix(4.712, 7.85, q)


def rocket(p, t):
    xy = rocket_xy(t)
    if xy is None or t >= T_PUFF:
        return
    x, y, a = xy
    ca, sa = math.cos(a), math.sin(a)

    def P(dx, dy):
        k_ = 1.8 if t < T_LAND else 1.3
        dx, dy = dx*k_, dy*k_
        return (x+dx*ca-dy*sa, y+dx*sa+dy*ca)
    p.poly([P(-7, -30), P(7, -30), P(7, 20), P(-7, 20)], '#e53935', stroke=INK, width=1.5)
    p.poly([P(-8, -30), P(8, -30), P(0, -46)], '#e53935', stroke=INK, width=1.5)
    p.rect((P(-7, -14)[0]-1, P(-7, -14)[1]-1, P(-7, -14)[0]+1, P(-7, -14)[1]+1), '#ffffff')
    if t < SLOW[0] or T_LAND <= t:                                                           # flame / fizzing fuse
        fx, fy = P(0, 26)
        p.glow(fx, fy, 24, '#ffc531', .8)
        for k in range(5):
            aa = t*40+k*1.3
            p.line([(fx, fy), (fx+12*math.cos(aa), fy+12*math.sin(aa))], '#ffc531', 2)


def snowball(p, s, t):
    if not T_SNOW-.45 <= t < T_SNOW+.3:
        return
    if t < T_SNOW:
        hx, hy = point(s['hand'], s['farhand'], .5)
        p.ellipse((hx-46, hy-80, hx+46, hy+8), '#fafafa', stroke='#cfd8dc', width=2)
    else:
        q = (t-T_SNOW)/.3
        cx = (BOX[0]+BOX[1])/2
        for k in range(8):
            a = k*.8
            r = 30+40*q
            p.ellipse((cx+r*math.cos(a)-14, BOXY-40+r*.4*math.sin(a)-14, cx+r*math.cos(a)+14, BOXY-40+r*.4*math.sin(a)+14),
                      '#fafafa', a=1-q)


def steam(p, t):
    if not T_SNOW <= t < T_SNOW+1.0:
        return
    q = (t-T_SNOW)/1.0
    cx = (BOX[0]+BOX[1])/2
    for k in range(5):
        r = 12+30*q+k*5
        p.ellipse((cx-40+k*20-r, BOXY-80-90*q-k*8-r, cx-40+k*20+r, BOXY-80-90*q-k*8+r), '#eceff1', a=.7*(1-q))


def snow_mound(p, t):
    if t < T_SNOW:
        return
    x0, x1 = BOX
    p.ellipse((x0-16, BOXY-70, x1+16, BOXY-10), '#fafafa', stroke='#cfd8dc', width=1.5)


def soot(p, s, t):
    if t < T_PUFF:
        return
    hx, hy = s['head']
    q = clamp((t-T_PUFF)/.25)
    if q < 1:                                                                                # the puff
        p.glow(hx+6, hy+12, 80*q+30, '#ffc531', .9*(1-q))
        for k in range(8):
            a = k*.8
            r = 24+70*q
            p.ellipse((hx+6+r*math.cos(a)-16, hy+r*.7*math.sin(a)-16, hx+6+r*math.cos(a)+16,
                       hy+r*.7*math.sin(a)+16), '#616161', a=.75*(1-q))
    for dx, dy, r in ((-10, 16, 7), (12, 22, 6), (22, 6, 5)):
        p.ellipse((hx+dx-r*1.8, hy+dy-r*.7, hx+dx+r*1.8, hy+dy+r*.7), '#1c1c1c', a=.65)                  # soot smudges (eyes stay clear)                                 # a sooty face
    q2 = clamp((t-T_PUFF)/.6)
    for k in range(3):
        if q2 < 1:
            p.ellipse((hx-10+k*12, hy-40-20*q2, hx-2+k*12, hy-32-20*q2), '#757575', a=.6*(1-q2))


# ================================================================ winter street (NEW place)

FLAKES = [((k*137) % 600-30, (k*251) % 1100-150, 2+(k % 3), .6+(k % 5)*.15) for k in range(90)]


def snow(p, t, wind):
    for x0, y0, r, sp in FLAKES:
        y = (y0+t*90*sp) % 1100-150
        x = (x0+t*wind*sp*60+10*math.sin(t*2+y0)) % 600-30
        if t < 1.45 or T_QUIET <= t < T_POP or T_PUFF+.25 <= t < T_END:
            py = p.p((x, y))[1]*960/p.im.height
            if 90 < py < 175:
                continue
        p.ellipse((x-r, y-r, x+r, y+r), '#ffffff', a=.85)


def wind_now(t):
    return .6


def street(p, t):
    p.rect((-20, -400, 560, GROUND), '#1a2340')
    for k in range(20):
        x, y = (k*89) % 540, 60+(k*41) % 260
        p.ellipse((x-1.2, y-1.2, x+1.2, y+1.2), '#ffffff', a=.6)
    for i, (x0, w, h, c) in enumerate(((-20, 130, 300, '#3e2f5b'), (60, 130, 290, '#2e4a62'), (430, 140, 320, '#4a3b2a'))):
        y0 = GROUND-h
        p.rect((x0, y0, x0+w, GROUND), c, stroke=INK, width=1.5)
        p.poly([(x0-8, y0+4), (x0+w+8, y0+4), (x0+w, y0-14), (x0, y0-14)], '#f5f5f5', stroke='#cfd8dc', width=1)
        for wy in (range(int(y0)+30, GROUND-60, 60) if i != 1 else ()):                     # (plain wall behind Stick)
            for wx in range(int(x0)+18, int(x0+w)-20, 42):
                p.rect((wx, wy, wx+20, wy+26), '#ffd54f', a=.8)
                p.line([(wx+10, wy), (wx+10, wy+26)], c, 2)
    # street lamp
    p.line([(470, GROUND), (470, 360)], '#37474f', 6)
    p.line([(470, 360), (430, 360)], '#37474f', 5)
    p.glow(430, 372, 90, '#ffe082', .35)
    p.poly([(418, 362), (442, 362), (436, 380), (424, 380)], '#ffe082', stroke=INK, width=1)
    # snow ground
    p.rect((-20, GROUND-6, 560, 980), '#eef3f8')
    p.ellipse((-40, GROUND-16, 200, GROUND+10), '#ffffff')
    p.ellipse((380, GROUND-14, 600, GROUND+10), '#ffffff')
    shell(p, 120, GROUND+20, 1.3)


# ================================================================ camera & frames

CLOSE = (2.45, 270, 620)
CAM = [(COLD, (2.45, 270, 620)), (T_STOMP[0]+.2, (2.2, 250, 600)), (T_SIT-.1, (1.9, 235, 600)), (T_SIT+.2, (1.75, 212, 600)), (T_SNOW-.25, (1.85, 250, 605)), (T_SNOW+.3, (1.9, 265, 610)),
       (T_POP, (1.9, 262, 610)), (T_POP+.45, (1.7, 230, 500)), (SLOW[0]+.2, (1.9, 180, 560)), (T_LAND, (1.9, 205, 640)),
       (T_PUFF, (2.2, 226, 620)), (T_PUFF+.4, (2.3, 232, 600)), (T_END, (1.95, 250, 620)), (DURATION, (2.0, 250, 620))]


def camera(t):
    if t < COLD:
        z0 = CLOSE[0]*(1+.05*math.sin(math.pi*clamp((t-.1)/.2)))
        return z0, (CLOSE[1], CLOSE[2])
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 7.), (.2, 5.), (.6, 5.), (T_STOMP[0], 6.), (T_STOMP[1], 6.), (T_SIT+.2, 7.), (T_SNOW, 9.), (T_POP, 10.),
          (T_LAND, 8.), (T_PUFF, 12.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    street(p, t)
    box(p, t)
    snow_mound(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-8, s['hip'][0]+40, GROUND+6), '#b0bec5', a=.5)
    if SLOW[0] <= t < T_LAND or T_PUFF-.14 <= t < T_PUFF:                                     # ghost trail
        for k in range(1, 5):
            g = rocket_xy(t-k*.09)
            if g and (t-k*.09) >= SLOW[0] and not (T_PUFF-.14 <= t and t-k*.09 < T_PUFF-.14):
                gx, gy, ga = g
                c_, s_ = math.cos(ga), math.sin(ga)
                p.poly([(gx+dx*c_-dy*s_, gy+dx*s_+dy*c_) for dx, dy in ((-13, -72), (13, -72), (13, 36), (-13, 36))],
                       '#ff8a80', a=.5-k*.1)
    draw_actor(im, s, z, off, halo=(40, 50, 90), strength=.8)
    for at in T_STOMP:                                                                     # hot hand: red glow + smoke
        if at <= t < at+.4:
            q = (t-at)/.4
            hx, hy = s['hand']
            p.glow(hx, hy, 26, '#ff3d00', .9*(1-q))
            p.ellipse((hx-6, hy-6, hx+6, hy+6), '#ff5252', a=1-q)
            p.ellipse((hx-10-8*q, hy-24-40*q-10, hx+10+8*q, hy-24-40*q+10), '#b0bec5', a=.6*(1-q))
    rocket(p, t)
    snowball(p, s, t)
    steam(p, t)
    soot(p, s, t)
    snow(p, t, wind_now(t))
    impact(im, ((BOX[0]+BOX[1])/2, BOXY-50), t, .05, z, off, size=30, color=(255, 122, 69))
    for at in T_STOMP:
        impact(im, (318, BOXY-40), t, at, z, off, size=30, color=(255, 122, 69))
    impact(im, ((BOX[0]+BOX[1])/2, BOXY-50), t, T_SNOW, z, off, size=40, color=(255, 255, 255))
    impact(im, (BOX[0]+10, BOXY-70), t, T_POP, z, off, size=40)
    impact(im, (LAND_X, GROUND-24), t, T_LAND, z, off, size=34, color=(255, 255, 255))
    impact(im, (puff_head()[0]+6, puff_head()[1]+14), t, T_PUFF, z, off, size=44, color=(255, 197, 49))
    speed_lines(im, t, T_POP, T_POP+.35, direction=1)
    if SLOW[0] <= t < T_LAND:                                                               # NEW: slow-motion look
        q = min(1., (t-SLOW[0])/.15, (T_LAND-t)/.15)
        tint = Image.new('RGB', im.size, '#2f6fd6')
        im.paste(Image.blend(im, tint, .26*q))
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        bar = round(60*q*im.width/1080)
        d.rectangle((0, 0, im.width, bar), fill=(0, 0, 0))
        d.rectangle((0, im.height-bar, im.width, im.height), fill=(0, 0, 0))
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD, hit=.05, lines=[(124, 46, [("IT'S GONNA ", WHITE), ('BLOW.', GOLD)], 0)]),
    dict(start=T_QUIET+.05, end=T_POP, hit=T_QUIET+.1, lines=[(124, 56, [('...PHEW.', GOLD)], 0)]),
    dict(start=T_PUFF+.3, end=T_END-.05, hit=T_PUFF+.35, lines=[(124, 44, [('HAPPY ', WHITE), ('NEW YEAR.', GOLD)], 0)]),
]


KEYS = keys()


# ================================================================ sound

import sound as S  # noqa: E402
from sound import tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, click_metal, bell_ring  # noqa: E402


def voice(d, f0, f1, vib=0., lo=200, hi=2400):
    t = tt(d)
    f = f0+(f1-f0)*t/d+vib*np.sin(2*np.pi*7*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k for k in range(1, 6))
    return fade(bp(v, lo, hi)*.5, .02, .06)


def sizzle(d):
    t = tt(d)
    return fade(bp(noise(d), 3000, 9000)*(.6+.3*np.sin(2*np.pi*13*t)), .03, .1)


def boom(d=.7, lo=50):
    t = tt(d)
    return fade(np.sin(2*np.pi*(lo+40*np.exp(-t*8))*t)*np.exp(-t*5)+bp(noise(d), 800, 5000)*np.exp(-t*4)*.4, .002, .2)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 60, .6), 0.0, .95, 0, 'hook hit on frame 0', 'foley')
    add(fx, sizzle(T_SNOW), 0.0, .4, .2, 'every fuse in the box hissing', 'foley')
    add(fx, voice(.5, 600, 800, vib=30), .05, .26, 0, 'Stick: panicked whine (wordless)', 'voice')
    for i, at in enumerate(T_STOMP):
        add(fx, thump(.12, 150, .5), at, .55, .2, 'slaps the fuses' if i == 0 else None, 'foley')
        add(fx, voice(.2, 800, 1000), at+.05, .22, 0, 'Stick: hot-hand yelp (wordless)' if i == 0 else None, 'voice')
    add(fx, whoosh(.25, 400, 2000), T_SIT, .35, .3, 'blows on the fuses', 'foley')
    add(fx, boom(.4, 90), T_SIT+.05, .55, .3, 'FLARE blasts him back', 'foley')
    add(fx, whoosh(.3, 300, 1500), T_SNOW-.15, .35, 0, 'swings the snowball', 'foley')
    t = tt(.9)
    add(fx, fade(bp(noise(.9), 1500, 6000)*np.exp(-t*3), .005, .3), T_SNOW, .6, .2, 'PSSSH: snow on the fuses', 'foley')
    add(fx, voice(.5, 380, 300), T_QUIET+.05, .2, 0, 'Stick: relieved sigh (wordless)', 'voice')
    add(fx, sizzle(.25), T_POP-.25, .35, .3, 'one fuse still hissing', 'foley')
    add(fx, boom(.5, 80), T_POP, .6, .3, 'POP: one rocket shoots up', 'foley')
    add(fx, whoosh(.5, 800, 4000), T_POP, .45, .3, None, 'foley')
    t = tt(SLOW[1]-SLOW[0])
    add(fx, fade(np.sin(2*np.pi*(700-400*t/(SLOW[1]-SLOW[0]))*t)*.3, .05, .1), SLOW[0], .35, 0,
        'slow-motion falling whistle (pitched down)', 'foley')
    add(fx, voice(.9, 260, 180, vib=10, lo=120, hi=900), SLOW[0]+.1, .24, 0, 'Stick: slow-motion "nooo" (wordless)', 'voice')
    add(fx, thump(.2, 90, .5), T_LAND, .6, 0, 'THUD: the rocket lands in the snow', 'foley')
    add(fx, voice(.4, 400, 330), T_LAND+.3, .2, 0, 'Stick: phew (wordless)', 'voice')
    add(fx, sizzle(T_PUFF-T_LAND), T_LAND, .3, 0, 'its fuse fizzes', 'foley')
    add(fx, boom(.5, 120), T_PUFF, .7, 0, 'PUFF: it goes off in his face', 'foley')
    add(fx, voice(.3, 300, 250), T_PUFF+.4, .2, 0, 'Stick: cough (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, 1.0, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    env = np.ones(S.N)
    a, b = int(T_QUIET*S.SR), int((T_POP-.02)*S.SR)
    env[a:b] = .12                                                                        # the quiet before the POP
    amb += (lp(S.RNG.normal(size=S.N), 350)*.035*env)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='winter wind and distant city', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/128
    t0, b = 0., 0
    while t0 < T_SNOW-.05:                                                                  # frantic plucks
        add(mus, pluck(midi([69, 72, 76, 72][b % 4]+(b//8)*2), .25, 1.), t0, .34, .2*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    add(mus, pad([midi(n) for n in (60, 64, 67)], T_POP-T_QUIET-.2), T_QUIET, .12, 0)
    add(mus, pad([midi(n) for n in (45, 48, 52)], SLOW[1]-SLOW[0]), SLOW[0], .45, 0)
    t0, b = T_PUFF+.3, 0
    while t0 < DURATION-.3:
        add(mus, pluck(midi([76, 79, 83, 79][b % 4]), .3, 1.), t0, .28, .2*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: frantic plucks, a relieved chord, a low slow-motion '
                       'drone, music-box plucks at the end', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20270102)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, music_gain=1.6, target=-14.5)
