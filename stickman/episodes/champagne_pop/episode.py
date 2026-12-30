"""Hero video, New Year's Eve (owner 30.12 + the 37-video analysis): "Opening champagne at midnight be like…"

Recipe: one object the whole world knows (a champagne bottle), Stick big and whole fighting it from frame 0,
escalation, a surprising but physically clear finale.
Frame 0: Stick's whole, straining face right next to the giant bottle — "IT WON'T POP." He twists, wedges it between
his knees and yanks, bites the cork... Midnight. Fireworks. He gives up and sets the bottle down — POP! The cork
ricochets off the lamp, the clock and his cap, the foam geysers all over him, and the cork drops right into his
open mouth. Biscuit (a small cameo) laps up the foam. Signature ending: stage.cap_fix + stick_logo.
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
from dog import draw_dog


FPS = 60
GROUND = 816
INK = '#23232b'
BRAND = ['#ffc531', '#ff7a45', '#e53935', '#40c4ff', '#69f0ae']

COLD = 1.0
T_TWIST = ()                # (storyboard: the twist scene repeated the hook — cut)
T_KNEES = 1.15
T_BITE = 1.85
T_MID = 2.55                # midnight: fireworks outside
T_GIVEUP = 2.95
T_SET = 3.2
T_POP = 3.95
HITS = (4.2, 4.45)          # lamp, his cap
T_FOAM = (4.35, 5.4)
T_GULP = 5.0                # cork drops into his mouth
T_WON = 5.45
T_DOG = 5.6                 # Biscuit runs in for the foam (first appearance)
T_END = 7.1
DURATION = 8.0

H = (220, 672)
FEET = ((208, GROUND), (232, GROUND))
TABLE = (310, 470, 700)     # x0, x1, top y
BOTTLE_SET = (372, 700)     # bottom centre of the bottle on the table
LAMP = (300, 320)
CLOCK = (194, 448)


def KF(hip, torso, hand, far, feet=FEET, head=0, facing=1):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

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


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -94, (300, 612), (282, 490), FEET, 10)),                              # body hand + cork hand
         (.15, KF((220, 664), -88, (304, 606), (286, 482), ((208, GROUND-6), (232, GROUND-6)), -8)),
         (.3, KF(H, -96, (298, 614), (280, 494), FEET, 12)),
         (.45, KF((220, 664), -88, (304, 606), (286, 482), ((208, GROUND-6), (232, GROUND-6)), -8)),
         (.6, KF(H, -96, (298, 614), (280, 494), FEET, 12)),
         (COLD-.05, KF(H, -94, (300, 612), (282, 490), FEET, 10))]
    for i, at in enumerate(T_TWIST):                                                      # twist, twist, twist
        k.append((at-.1, KF(H, -92, (300, 604), (290, 498), FEET, 4)))
        k.append((at, KF(H, -88, (300, 606), (316, 502), FEET, -6)))
    k += [(T_KNEES-.12, KF(H, -94, (300, 612), (282, 490), FEET, 10)),                    # (still the hook grip)
          (T_KNEES, KF((228, 712), -100, (292, 654), (290, 642), ((206, GROUND), (240, GROUND)), -8)),   # bottle on the floor: heave!
          (T_KNEES+.25, KF((222, 716), -106, (292, 650), (290, 638), ((202, GROUND), (240, GROUND)), -12)),
          (T_KNEES+.45, KF((228, 712), -100, (292, 654), (290, 642), ((206, GROUND), (240, GROUND)), -8)),
          (T_BITE-.15, KF(H, -92, (262, 660), (230, 660), FEET, 0)),
          (T_BITE, KF(H, -96, (248, 640), (226, 650), FEET, 10)),                          # bites the cork
          (T_BITE+.3, KF((220, 664), -88, (250, 628), (228, 640), ((208, GROUND-6), (232, GROUND-6)), -8)),
          (T_MID, KF(H, -94, (248, 640), (226, 650), FEET, 6)),
          (T_GIVEUP, KF((222, 690), -100, (280, 620), (230, 650), FEET, 14)),               # gives up
          (T_SET, KF((236, 680), -70, (360, 640), (320, 660), ((222, GROUND), (248, GROUND)), 6)),   # sets it down
          (T_SET+.29, KF((214, 690), -104, (250, 690), (190, 690), FEET, 16)),
          (T_SET+.3, KF((214, 690), -76, (178, 690), (238, 690), FEET, 16, -1)),          # back to the bottle, slumps
          (T_POP, KF((214, 692), -76, (178, 692), (238, 692), FEET, 16, -1)),
          (T_POP+.01, KF((214, 692), -104, (250, 692), (190, 692), FEET, 16)),
          (T_POP+.2, KF((220, 660), -84, (290, 560), (170, 560), ((208, GROUND-12), (232, GROUND-12)), -10)),  # jumps
          (HITS[1], KF((220, 690), -96, (270, 600), (190, 600), FEET, 12)),                # bonk on the cap
          (T_FOAM[0]+.2, KF((220, 684), -90, (290, 560), (160, 560), FEET, -6)),           # soaked, arms out
          (T_GULP, KF((220, 676), -88, (290, 570), (160, 570), FEET, -12)),               # gulp
          (T_WON, KF((220, 682), -92, (280, 640), (170, 640), FEET, 0)),
          (T_END, KF(H, -90, (276, 650), (190, 660), FEET, 0)),
          (DURATION, KF(H, -90, (276, 652), (190, 662), FEET, 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'rage'), (.78, 'panic'), (1.02, 'rage'), (T_KNEES, 'rage'), (T_BITE, 'rage'),
        (T_MID, 'shock'), (T_GIVEUP, 'tired'), (T_POP, 'shock'), (HITS[1], 'panic'), (T_FOAM[0]+.2, 'shock'),
        (T_GULP+.1, 'disgust'), (T_WON, 'tired')]
LOOK = [(0, (1, .2)), (T_MID, (1, -.5)), (T_SET+.3, (-1, 0)), (T_POP, (1, -.4)), (T_FOAM[0], (1, 0)),
        (T_GULP, (0, -.4)), (T_WON, (1, 0))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), -1 if T_SET+.3 <= t < T_POP else 1)     # back to the bottle
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    for at in (0.05, .35):
        s = squash(s, at, t, amount=.1)
    for at in T_TWIST:
        s = squash(s, at, t, amount=.07)
    s = stretch(s, T_KNEES+.25, t, amount=.14)
    s = stretch(s, T_BITE, t, amount=.1)
    s = squash(s, T_GIVEUP, t, amount=.12)
    s = stretch(s, T_POP+.2, t, amount=.22)
    s = squash(s, HITS[1], t, amount=.18)
    s = stretch(s, T_GULP, t, amount=.16)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ the bottle, cork and foam

def bottle_pose(t, s):
    """(x, y_bottom, angle) — angle 0 = upright."""
    if t >= T_SET:
        q = ease(clamp((t-T_SET)/.25))
        hx, hy = s['hand']
        if q < 1:
            return mix(hx, BOTTLE_SET[0], q), mix(hy+60, BOTTLE_SET[1], q), 0.
        wob = .06*math.sin((t-T_POP)*40)*max(0., 1-(t-T_POP)/.5) if t >= T_POP else 0.
        return BOTTLE_SET[0], BOTTLE_SET[1], wob
    hx, hy = s['hand']                                                                      # the near hand grips the body
    if T_KNEES-.04 <= t < T_BITE-.15:                                                       # standing on the floor
        return 292, GROUND, .04*math.sin(t*60)
    if T_BITE-.15 <= t < T_BITE:                                                            # brought up to his teeth
        q = ease((t-(T_BITE-.15))/.15)
        return mix(292, hx, q), mix(GROUND, hy+60, q), 0.
    sc = 1.25 if t < COLD else 1.
    if t < 1.6:
        return hx+6*math.sin(t*95), hy+60*sc, -.1+.04*math.sin(t*50)                       # tilted, vibrating
    return hx, hy+60*sc, 0.


def cork_xy(t):
    """The cork's flight after the POP: bottle -> lamp -> clock -> cap -> up -> into the mouth."""
    pts = [(T_POP, (BOTTLE_SET[0], BOTTLE_SET[1]-150)), (HITS[0], LAMP), (HITS[1], (232, 470)),
           (T_GULP-.25, (262, 300)), (T_GULP, (240, 520))]
    for (t0, a), (t1, b) in zip(pts, pts[1:]):
        if t0 <= t < t1:
            q = (t-t0)/(t1-t0)
            if t0 >= HITS[1]:
                q = ease(q)
            return mix(a[0], b[0], q), mix(a[1], b[1], q)
    return None


def draw_bottle(p, t, s, scale=1.):
    x, yb, ang = bottle_pose(t, s)
    sc = scale
    ca, sa = math.cos(ang), math.sin(ang)

    def P(dx, dy):                                                                         # local -> world (dy up negative)
        return (x+dx*sc*ca-dy*sc*sa, yb+dx*sc*sa+dy*sc*ca)
    body = [P(-24, 0), P(24, 0), P(24, -82), P(10, -112), P(10, -146), P(-10, -146), P(-10, -112), P(-24, -82)]
    p.poly(body, '#1b5e20', stroke=INK, width=2)
    p.poly([P(-20, -20), P(20, -20), P(20, -62), P(-20, -62)], '#fff8e1', stroke=INK, width=1)     # label (no text)
    p.ellipse((P(0, -41)[0]-9*sc, P(0, -41)[1]-9*sc, P(0, -41)[0]+9*sc, P(0, -41)[1]+9*sc), '#ffc531', stroke=INK, width=1)
    p.poly([P(-11, -118), P(11, -118), P(11, -150), P(-11, -150)], '#ffc531', stroke=INK, width=1.5)  # foil
    popped = t >= T_POP
    if not popped:
        rise = sum(10*max(0., 1-abs(t-at)/.08) for at in (.3, .8, 1.4, 4.6))               # it almost goes...
        p.poly([P(-9, -150-rise), P(9, -150-rise), P(10, -168-rise), P(-10, -168-rise)], '#d7b98e', stroke=INK, width=1.5)
        p.line([P(-10, -156-rise), P(10, -164-rise)], '#bdbdbd', 1.5)
        p.line([P(10, -156-rise), P(-10, -164-rise)], '#bdbdbd', 1.5)
        if .3 <= t < T_SET:                                                                 # foam leaking at the neck
            g = min(1., (t-.3)/1.)
            for dx, dy, r in ((10, -148, 5), (14, -142, 4), (6, -144, 4)):
                b = P(dx, dy)
                p.ellipse((b[0]-r*g-2, b[1]-r*g-2, b[0]+r*g+2, b[1]+r*g+2), '#fffde7')
            d = P(13, -136+14*g)
            p.line([P(13, -140), d], '#fffde7', 3)
    if t < COLD:                                                                            # strain glints
        for k in range(3):
            g = P(0, -170)
            a = t*6+k*2.1
            p.line([(g[0]+18*math.cos(a), g[1]+18*math.sin(a)), (g[0]+28*math.cos(a), g[1]+28*math.sin(a))], '#ffffff', 2.5)
    return P(0, -150)


def cork(p, t):
    xy = cork_xy(t)
    if xy is None:
        return
    for k in range(1, 7):                                                                  # a trail behind it
        tr = cork_xy(t-k*.025)
        if tr:
            p.ellipse((tr[0]-9+k, tr[1]-9+k, tr[0]+9-k, tr[1]+9-k), '#fff8e1', a=.5-k*.07)
    x, y = xy
    a = t*25
    pts = [(x+18*math.cos(a+k*math.pi/2), y+13*math.sin(a+k*math.pi/2)) for k in range(4)]
    p.poly(pts, '#d7b98e', stroke=INK, width=2)


def foam(p, t, mouth, s):
    if not T_FOAM[0] <= t < T_FOAM[1]+.5:
        return
    hx, hy = s['head']
    q = clamp((t-T_FOAM[0])/(T_FOAM[1]-T_FOAM[0]))
    fade_ = 1-clamp((t-T_FOAM[1])/.5)
    for k in range(60):                                                                    # a geyser of foam onto Stick
        u = ((t*2.2+k*.017) % 1)
        x = mix(mouth[0], hx+10, u)+8*math.sin(k*2.3)
        y = mix(mouth[1], hy-10, u)-150*math.sin(math.pi*u)
        r = 9+6*abs(math.sin(k*1.7))
        p.ellipse((x-r, y-r, x+r, y+r), '#fffde7', stroke='#e0e0e0', width=.8, a=.95*fade_)
    if q > .3:                                                                              # foam on his head/body
        for k in range(9):
            bx, by = hx-24+k*6, hy-30+(k % 3)*5
            p.ellipse((bx-7, by-6, bx+7, by+6), '#fffde7', stroke='#e0e0e0', width=.8, a=min(1, (q-.3)*3))


def puddle(p, t, s):
    if t < T_FOAM[0]+.3:
        return
    q = ease(clamp((t-T_FOAM[0]-.3)/.8))
    x = s['hip'][0]
    p.ellipse((x-60*q-10, GROUND-5, x+70*q+10, GROUND+9), '#fffde7', stroke='#e0e0e0', width=1, a=.9)


# ================================================================ room

def room(p, t):
    p.rect((-20, -400, 560, GROUND), '#3f51b5')
    for x in range(-20, 560, 44):
        p.line([(x, -400), (x, GROUND)], '#3a4aad', 2)
    p.rect((340, 360, 520, 560), '#0d1330', stroke='#f5f5f5', width=8)                     # window
    for t0, fx, fy, cols in ((-.2, 362, 440, ('#ffc531', '#ff3ea5')),):
        if t0 <= t < t0+1.6 and t < T_MID:                                                  # early fireworks in the window
            q = (t-t0)/1.6
            r = 10+18*ease(clamp(q*1.6))
            p.glow(fx, fy, 30, cols[0], .5*(1-q))
            for j in range(10):
                a = j*math.pi/5
                p.line([(fx+r*.4*math.cos(a), fy+r*.4*math.sin(a)), (fx+r*math.cos(a), fy+r*math.sin(a))], cols[j % 2], 2.5, a=1-q*.8)
    if t >= T_WON:                                                                          # the celebration goes on
        for k in range(5):
            t0 = T_WON+k*.45
            if t0 <= t < t0+1.3:
                q = (t-t0)/1.3
                cx, cy, c = 370+(k*47) % 120, 400+(k*61) % 140, k % 5
                r = 10+38*ease(clamp(q*1.5))
                for j in range(12):
                    a = j*math.pi/6
                    p.line([(cx+r*.55*math.cos(a), cy+r*.55*math.sin(a)), (cx+r*math.cos(a), cy+r*math.sin(a))], BRAND[c], 2.5, a=1-q)
    if t >= T_MID:
        if t < T_MID+.2:
            p.glow(430, 460, 160, '#ffd23f', .6*(1-(t-T_MID)/.2))
        for k, (cx, cy, c) in enumerate(((380, 420, 0), (450, 470, 2), (410, 500, 3), (460, 400, 1), (400, 450, 4))):
            t0 = T_MID+k*.3
            if t0 <= t < t0+1.4:
                q = (t-t0)/1.4
                r = 10+40*ease(clamp(q*1.5))
                if q < .1:
                    p.glow(cx, cy, 60, BRAND[c], .6)
                for j in range(12):
                    a = j*math.pi/6
                    p.line([(cx+r*.55*math.cos(a), cy+r*.55*math.sin(a)+20*q*q),
                            (cx+r*math.cos(a), cy+r*math.sin(a)+20*q*q)], BRAND[c], 2.5, a=1-q)
    else:
        for k in range(6):
            p.ellipse((365+k*25, 380+(k*37) % 150, 368+k*25, 383+(k*37) % 150), '#ffffff')
    # wall clock (analog, no text): 11:59 -> 12:00, knocked crooked by the cork
    cx, cy = CLOCK
    tilt = 0.
    p.ellipse((cx-24, cy-24, cx+24, cy+24), '#fafafa', stroke='#e53935' if t < .3 else INK, width=3)
    for k in range(12):
        a = k*math.pi/6+tilt
        p.line([(cx+17*math.sin(a), cy-17*math.cos(a)), (cx+21*math.sin(a), cy-21*math.cos(a))], INK, 2)
    mins = 59+clamp((t-(T_MID-.3))/.3) if t < T_MID else 60
    am = mins/60*2*math.pi+tilt
    ah = (11+mins/60)/12*2*math.pi+tilt
    p.line([(cx, cy), (cx+18*math.sin(am), cy-18*math.cos(am))], INK, 3.5)
    p.line([(cx, cy), (cx+11*math.sin(ah), cy-11*math.cos(ah))], INK, 5)
    secs = 50+10*clamp(t/(T_MID-.05)) if t < T_MID else 60                                  # the red second hand runs out
    asec = secs/60*2*math.pi+tilt
    p.line([(cx, cy), (cx+20*math.sin(asec), cy-20*math.cos(asec))], '#e53935', 2)
    # ceiling lamp, swings when hit
    sw = .5*math.sin((t-HITS[0])*9)*math.exp(-(t-HITS[0])*1.8) if t >= HITS[0] else 0.
    lx, ly = LAMP[0]+80*math.sin(sw), -100+(LAMP[1]+100)*math.cos(sw)
    p.line([(LAMP[0], -100), (lx, ly)], INK, 2)
    p.poly([(lx-26, ly+14), (lx+26, ly+14), (lx+12, ly-6), (lx-12, ly-6)], '#ffc531', stroke=INK, width=1.5)
    p.glow(lx, ly+20, 50, '#fff59d', .35)
    # streamers
    for k in range(5):
        x0 = k*120-20
        p.line([(x0+mix(0, 60, j/8)+0, 290+12*math.sin(j*1.1+k)) for j in range(9)], BRAND[k], 3)
    # table
    x0, x1, ty = TABLE
    p.rect((x0, ty, x1, ty+12), '#8d6e63', stroke=INK, width=2)
    p.line([(x0+12, ty+12), (x0+12, GROUND)], '#6d4c41', 6)
    p.line([(x1-12, ty+12), (x1-12, GROUND)], '#6d4c41', 6)
    p.rect((-20, GROUND, 560, 980), '#795548')
    shell(p, 120, GROUND+22, 1.3)


# ================================================================ camera & frames

CLOSE = (2.4, 264, 552)
CAM = [(COLD, (2.4, 264, 552)), (T_KNEES-.05, (2.3, 256, 630)), (T_BITE-.1, (2.3, 258, 612)),
       (T_BITE, (2.7, 262, 540)), (T_MID-.05, (2.7, 262, 540)), (T_MID+.15, (1.9, 300, 560)), (T_SET, (1.85, 300, 590)),
       (T_POP-.2, (1.85, 300, 590)), (T_POP+.1, (1.55, 290, 520)), (HITS[1]+.1, (1.6, 280, 540)),
       (T_GULP-.2, (2.0, 250, 520)), (T_GULP, (2.6, 244, 520)), (T_WON, (2.4, 248, 540)), (T_DOG+.3, (1.7, 250, 620)),
       (T_END, (1.7, 260, 610)), (DURATION, (1.8, 260, 610))]


def camera(t):
    if t < COLD:
        z0 = CLOSE[0]*(1+.08*math.sin(math.pi*clamp((t-.12)/.2)))
        return z0, (CLOSE[1], CLOSE[2])
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 7.), (.35, 5.), (T_KNEES+.25, 4.), (T_MID, 4.), (T_POP, 14.), (HITS[0], 5.), (HITS[1], 5.),
          (HITS[1], 9.), (T_GULP, 6.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    room(p, t)
    if t >= T_DOG:                                                                          # Biscuit runs in for the foam
        dx = mix(-60, 140, ease(clamp((t-T_DOG)/.4)))
        draw_dog(p, dx, GROUND, t, mode='stand', look=1, mood='bliss' if t < T_END else 'smug', scale=1.1)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#5d4037', a=.4)
    puddle(p, t, s)
    held = t < T_SET
    mouth = draw_bottle(p, t, s, scale=1.25 if t < COLD else 1.)                           # his hands grip it on top
    draw_actor(im, s, z, off, halo=(60, 70, 160), strength=.7)
    if t < .1 and mouth:                                                                    # flash at the cork on the thump
        p.glow(mouth[0], mouth[1]-40, 44, '#ffd36b', .45)
    if t < 1.6:                                                                             # strain lines on his arm
        ex, ey = point(s['shoulder'], s['hand'], .45)
        for k in range(3):
            y0 = ey-14+k*10
            p.line([(ex-16, y0), (ex-8, y0+5), (ex-16, y0+10)], '#e53935', 2.5)
    cork(p, t)
    foam(p, t, mouth, s)
    if t >= T_GULP:                                                                        # the cork, stuck in his mouth
        hx, hy = s['head']
        p.poly([(hx+12, hy+8), (hx+38, hy+4), (hx+40, hy+26), (hx+14, hy+28)], '#d7b98e', stroke=INK, width=2)
        p.line([(hx+20, hy+10), (hx+20, hy+26)], '#a1887f', 1.5)
    impact(im, (296, 505), t, .02, z, off, size=40, color=(255, 216, 77), dur=.28)
    impact(im, (BOTTLE_SET[0], BOTTLE_SET[1]-160), t, T_POP, z, off, size=50, color=(255, 255, 255))
    impact(im, LAMP, t, HITS[0], z, off, size=26)
    impact(im, (232, 460), t, HITS[1], z, off, size=34, color=(229, 57, 53))
    impact(im, (250, 520), t, T_GULP, z, off, size=28, color=(255, 197, 49))
    speed_lines(im, t, T_POP, T_POP+.35, direction=-1)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=.76, hit=.05, lines=[(124, 54, [("IT WON'T ", WHITE), ('POP.', GOLD)], 0)]),
    dict(start=T_MID, end=T_SET+.1, hit=T_MID+.05, lines=[(150, 96, [('00:00', GOLD)], 0)]),
    dict(start=T_WON, end=T_END-.05, hit=T_WON+.05, lines=[(132, 50, [('HAPPY ', WHITE), ('NEW YEAR.', GOLD)], 0)]),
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


def creak(d=.2, f=300):
    t = tt(d)
    return fade(bp(noise(d), f, f*3)*(.6+.4*np.sin(2*np.pi*35*t)), .01, .04)


def pop_sound():
    t = tt(.25)
    burst = bp(noise(.25), 600, 5000)*np.exp(-t*35)
    body = np.sin(2*np.pi*(180+400*np.exp(-t*60))*t)*np.exp(-t*20)
    return fade(burst*1.2+body, .001, .05)


def fizz(d):
    t = tt(d)
    return fade(bp(noise(d), 2500, 9000)*(.5+.3*np.sin(2*np.pi*3*t)), .05, .3)


def boom(d=.7, lo=50):
    t = tt(d)
    return fade(np.sin(2*np.pi*(lo+40*np.exp(-t*8))*t)*np.exp(-t*5)+bp(noise(d), 800, 5000)*np.exp(-t*4)*.4, .002, .2)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 60, .6), 0.0, .6, 0, 'hook hit on frame 0', 'foley')
    add(fx, creak(.5, 260), 0.0, .45, .2, 'the cork creaks but will not move', 'foley')
    add(fx, voice(.7, 260, 300, vib=40), .05, .26, 0, 'Stick: straining grunt (wordless)', 'voice')
    for i, at in enumerate(T_TWIST):
        add(fx, creak(.15, 400+i*80), at, .4, .2, 'twist' if i == 0 else None, 'foley')
    add(fx, voice(.5, 220, 280, vib=30), T_KNEES, .24, 0, 'Stick: heave (wordless)', 'voice')
    add(fx, creak(.4, 220), T_KNEES+.1, .4, 0, None, 'foley')
    add(fx, clunk(.08, 900), T_BITE, .4, 0, 'teeth on the cork', 'foley')
    add(fx, voice(.4, 300, 340, vib=50), T_BITE+.05, .22, 0, 'Stick: muffled growl (wordless)', 'voice')
    for k in range(4):
        add(fx, boom(.7, 45+k*5), T_MID+k*.35, .3, .5, 'midnight fireworks outside' if k == 0 else None, 'foley')
    add(fx, bell_ring(1.2), T_MID, .25, -.3, 'clock strikes midnight', 'foley')
    add(fx, voice(.8, 320, 200), T_GIVEUP, .2, 0, 'Stick: defeated sigh (wordless)', 'voice')
    add(fx, clunk(.1, 300), T_SET+.2, .4, .3, 'sets the bottle on the table', 'foley')
    add(fx, creak(.15, 500), T_POP-.25, .3, .3, 'the cork trembles behind his back', 'foley')
    add(fx, pop_sound(), T_POP, .95, .3, 'POP! the cork fires by itself', 'foley')
    add(fx, voice(.3, 700, 950), T_POP+.1, .26, 0, 'Stick: yelp (wordless)', 'voice')
    add(fx, click_metal(.05, 1400), HITS[0], .5, .3, 'cork hits the lamp', 'foley')
    add(fx, thump(.15, 160, .5), HITS[1], .6, 0, 'BONK on his cap', 'foley')
    add(fx, fizz(T_FOAM[1]-T_FOAM[0]), T_FOAM[0], .55, .1, 'foam geysers over him', 'foley')
    t = tt(.2)
    add(fx, fade(np.sin(2*np.pi*(500-300*t/.2)*t)*.5, .005, .05), T_GULP, .55, 0, 'GULP: the cork drops into his mouth', 'foley')
    add(fx, voice(.5, 400, 260), T_GULP+.3, .2, 0, 'Stick: muffled mmph (wordless)', 'voice')
    t = tt(.15)
    for k in range(4):
        add(fx, fade(bp(noise(.1), 300, 1500)*.4, .01, .04), T_DOG+.45+k*.18, .3, -.4, 'Biscuit laps the foam' if k == 0 else None, 'foley')
    add(fx, thump(.6, 60, .8), T_WON, .6, 0, 'HAPPY NEW YEAR sting', 'foley')
    add(fx, bell_ring(1.4), T_WON+.05, .3, .2, None, 'foley')
    for k in range(4):
        add(fx, boom(.6, 55), T_WON+k*.45, .18, .5, 'celebration fireworks outside' if k == 0 else None, 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 400)*.025)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='party room tone, distant crowd', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/132
    t0, b = 0., 0
    while t0 < T_MID-.05:                                                                  # tense countdown plucks
        add(mus, pluck(midi([57, 60, 64, 60][b % 4]+(b//8)*2), .3, .9), t0, .18, .2*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], T_GIVEUP-T_MID+.3), T_MID, .25, 0)
    add(mus, pad([midi(n) for n in (57, 60, 64)], T_POP-T_GIVEUP), T_GIVEUP+.1, .16, 0)
    t0, b = T_FOAM[0], 0
    while t0 < DURATION-.3:                                                                 # bubbly party plucks
        add(mus, pluck(midi([72, 76, 79, 76][b % 4]), .25, 1.), t0, .14, .3*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: rising countdown plucks, a midnight chord, a sad '
                       'chord on the give-up, bubbly party plucks after the POP', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261233)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
