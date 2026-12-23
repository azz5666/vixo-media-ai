"""Stick vs the self-checkout: "UNEXPECTED ITEM?!"

Frame 0 (cold open): close-up — Stick holds his shopping bag, the kiosk screen flashes red UNEXPECTED ITEM, alarm.
Cut to "5 MIN EARLIER": he scans one banana (beep, $0.25), puts it in the bag — UNEXPECTED ITEM IN BAGGING AREA.
Takes it out — PLACE ITEM IN BAGGING AREA. In, out, in, out (speed lines), fury, he slams the kiosk — HELP IS ON
THE WAY. A store employee strolls in, taps the screen ONCE — THANK YOU! — and leaves. Stick lifts his bag to go:
UNEXPECTED ITEM REMOVED... "...SERIOUSLY?!" Signature ending: Stick fixes his cap and winks. Voice: wordless sounds.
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
from stage import K, finish_state, draw_actor, clamp_camera, keyed, shell
from punch import squash, stretch, shake, speed_lines, impact


FPS = 60
GROUND = 816
INK = '#23232b'
RED = '#e53935'
BRAND_Y, BRAND_O = '#ffc531', '#ff7a45'

COLD = 1.0
S_COLD = 9.35                     # story moment shown in the cold open (the final alarm)
T_SCAN, T_BEEP = 1.3, 1.36
T_BAG1, T_ERR1 = 2.2, 2.32
T_OUT1, T_PLACE = 2.85, 3.0
T_IN1, T_ERR2 = 3.4, 3.52
RAPID = [(3.95, 'out'), (4.3, 'in'), (4.65, 'out'), (5.0, 'in')]
T_RAISE, T_SLAM = 5.42, 5.62
T_EMP_IN, T_TAP, T_EMP_OUT = 6.3, 7.15, 7.65
T_LIFT, T_ALARM = 8.55, 8.85
T_WINK = 10.3
DURATION = 11.0

SCREEN = (334, 418, 430, 492)
SCANNER = (282, 628, 344, 640)
SCALE = (356, 640, 428, 652)
BAG_REST = (392, 640)

H = (258, 672)
FEET = ((246, GROUND), (270, GROUND))
IDLE = ((300, 642), (290, 652))
AT_SCAN = (316, 622)
AT_BAG = (392, 606)
OUT = (338, 560)


# ================================================================ helpers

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


def world_text(p, xy, text, size, fill=(40, 40, 46, 255)):
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale*p.zoom))), anchor='mm', fill=fill)


def face_at(s, fw, up):
    hx, hy = s['head']
    sx, sy = s['shoulder']
    d = math.hypot(hx-sx, hy-sy) or 1.
    ux, uy = (hx-sx)/d, (hy-sy)/d
    f = 1 if s.get('facing', 1) >= 0 else -1
    fx, fy = -uy*f, ux*f
    if fx*f < 0:
        fx, fy = -fx, -fy
    return hx+fx*fw+ux*up, hy+fy*fw+uy*up


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -92, AT_BAG, IDLE[1], FEET, 0))]
    k += [
        (COLD, KF(H, -90, (300, 600), IDLE[1], FEET, 0)),                      # banana in hand
        (T_SCAN-.05, KF(H, -84, AT_SCAN, IDLE[1], FEET, -6)),
        (T_SCAN+.25, KF(H, -84, (318, 620), IDLE[1], FEET, -6)),
        (T_BAG1, KF(H, -82, AT_BAG, IDLE[1], FEET, -4)),
        (T_ERR1+.15, KF(H, -96, (330, 596), (276, 640), FEET, 6)),             # flinch back
        (T_OUT1-.2, KF(H, -86, AT_BAG, (280, 646), FEET, -2)),
        (T_OUT1, KF(H, -88, OUT, (280, 646), FEET, 0)),
        (T_IN1-.1, KF(H, -88, OUT, (280, 646), FEET, 0)),
        (T_IN1, KF(H, -82, AT_BAG, (280, 646), FEET, -4)),
        (T_ERR2+.2, KF(H, -86, AT_BAG, (280, 646), FEET, -2)),
    ]
    for at, kind in RAPID:
        k.append((at, KF(H, -86 if kind == 'out' else -80, OUT if kind == 'out' else AT_BAG, (282, 644), FEET,
                         4 if kind == 'out' else -6)))
    k += [
        (5.2, KF(H, -86, (350, 600), (282, 644), FEET, 0)),
        (T_RAISE, KF(H, -96, (318, 470), (282, 640), FEET, 10)),                # fist up
        (T_SLAM, KF(H, -80, (312, 624), (282, 640), FEET, -10)),                # SLAM
        (T_SLAM+.3, KF(H, -84, (312, 626), (282, 640), FEET, -6)),
        (T_EMP_IN, KF(H, -92, (300, 640), (286, 648), FEET, 0)),
        (T_TAP+.1, KF(H, -94, (300, 642), (286, 650), FEET, 4)),
        (8.2, KF(H, -92, (300, 640), (286, 648), FEET, 0)),
        (T_LIFT, KF(H, -82, AT_BAG, (286, 648), FEET, -4)),                     # grabs the bag
        (T_ALARM-.05, KF(H, -88, (360, 576), (286, 648), FEET, 0)),             # lifts it
        (T_ALARM+.25, KF(H, -96, (342, 566), (280, 640), FEET, 8)),             # frozen
        (T_WINK-.12, KF(H, -94, (340, 570), (280, 640), FEET, 6)),
        (T_WINK+.12, KF(H, -92, (340, 572), (290, 478), FEET, 0)),              # fixes the cap
        (DURATION, KF(H, -92, (340, 572), (292, 482), FEET, -2)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (COLD, 'neutral'), (T_BEEP, 'happy'), (T_ERR1, 'shock'), (T_OUT1+.1, 'neutral'),
        (T_PLACE, 'tired'), (T_ERR2, 'angry'), (RAPID[0][0], 'angry'), (T_SLAM+.35, 'tired'),
        (T_EMP_IN+.3, 'neutral'), (T_TAP+.05, 'shock'), (T_EMP_OUT, 'smug'), (T_ALARM, 'shock'),
        (T_WINK, 'grin')]
LOOK = [(0, (1, -.5)), (COLD, (1, .3)), (T_ERR1, (1, -.6)), (T_EMP_IN, (1, 0)), (T_TAP, (1, -.5)),
        (T_EMP_OUT, (1, 0)), (T_ALARM, (1, -.6)), (T_WINK, (-1, .1))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_WINK else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    if t >= T_WINK+.15:
        s['expr'] = 'wink'
    s = stretch(s, T_ERR1, t)
    s = squash(s, T_SLAM, t)
    s = stretch(s, T_ALARM, t, amount=.22)
    return s


# ================================================================ employee

EH = (452, 672)


def ekeys():
    out = []
    for i in range(6):                                                         # walks in from the right
        q = i/5
        x = mix(600, EH[0], q)
        sp = 14 if i % 2 else -14
        out.append((mix(T_EMP_IN, 6.95, q), KF((x, 672), -92, (x-26, 650), (x+16, 650),
                                               ((x+10+sp, GROUND), (x-10-sp, GROUND)), 0, -1)))
    out += [
        (T_TAP-.12, KF(EH, -104, (424, 474), (466, 650), ((440, GROUND), (464, GROUND)), -4, -1)),
        (T_TAP, KF(EH, -106, (414, 460), (466, 650), ((440, GROUND), (464, GROUND)), -6, -1)),   # one tap
        (T_TAP+.25, KF(EH, -96, (424, 600), (466, 650), ((440, GROUND), (464, GROUND)), 0, -1)),
    ]
    for i in range(6):                                                         # and strolls away
        q = i/5
        x = mix(EH[0], 620, q)
        sp = 14 if i % 2 else -14
        out.append((mix(T_EMP_OUT, 8.4, q), KF((x, 672), -90, (x+20, 650), (x-14, 650),
                                               ((x-10+sp, GROUND), (x+10-sp, GROUND)), 0, 1)))
    return out


def employee(t):
    if not T_EMP_IN <= t < 8.45:
        return None
    face = -1 if t < T_EMP_OUT else 1
    s = finish_state(sample(t, EKEYS, knee_bend=1), face)
    s['t'] = t
    s['expr'] = 'neutral' if t < T_TAP+.1 else 'smug'
    s['look'] = (1, 0)
    return s


def vest(p, s):
    sx, sy = s['shoulder']
    hx, hy = s['hip']
    p.poly([(sx-16, sy+6), (sx+16, sy+6), (hx+15, hy-4), (hx-15, hy-4)], '#1e88e5', stroke=INK, width=1.5)
    p.rect((sx-9, sy+22, sx+9, sy+32), '#ffffff', stroke=INK, width=1)


def state(t):
    s = hero(t)
    employee(t)
    return s


# ================================================================ props

def screen_state(t):
    """(lines, background, text colour)."""
    green, red, amber = '#2e7d32', '#c62828', '#f9a825'
    if t < COLD:
        return ['UNEXPECTED', 'ITEM', 'REMOVED!'], red, '#ffffff'
    if t < T_BEEP:
        return ['SCAN', 'YOUR ITEM'], '#1565c0', '#ffffff'
    if t < T_ERR1:
        return ['BANANA', '$0.25'], green, '#ffffff'
    if t < T_PLACE:
        return ['UNEXPECTED', 'ITEM IN', 'BAGGING AREA'], red, '#ffffff'
    if t < T_ERR2:
        return ['PLACE ITEM', 'IN BAGGING', 'AREA'], red, '#ffffff'
    if t < RAPID[0][0]+.05:
        return ['UNEXPECTED', 'ITEM IN', 'BAGGING AREA'], red, '#ffffff'
    if t < T_SLAM:
        k = 0
        for i, (at, _kind) in enumerate(RAPID):
            if t >= at+.05:
                k = i
        if RAPID[k][1] == 'out':
            return ['PLACE ITEM', 'IN BAGGING', 'AREA'], red, '#ffffff'
        return ['UNEXPECTED', 'ITEM IN', 'BAGGING AREA'], red, '#ffffff'
    if t < T_TAP+.05:
        return ['HELP IS', 'ON THE WAY'], amber, INK
    if t < T_ALARM:
        return ['THANK YOU!', '$0.25'], green, '#ffffff'
    return ['UNEXPECTED', 'ITEM', 'REMOVED!'], red, '#ffffff'


def kiosk(p, t):
    b = 8*math.sin(math.pi*clamp((t-T_SLAM)/.3)) if T_SLAM <= t < T_SLAM+.3 else 0.
    p = Painter(p.im, p.zoom, (p.offset[0], p.offset[1]+b*p.zoom))
    p.rect((300, 640, 440, GROUND), '#90a4ae', stroke='#607d8b', width=2)          # body
    p.rect((276, 626, 350, 644), '#37474f', radius=3)                               # scanner bed
    flash = 0.
    if T_BEEP <= t < T_BEEP+.25:
        flash = 1-(t-T_BEEP)/.25
    p.rect(SCANNER, '#ef5350' if flash > 0 else '#263238', radius=2)
    if flash > 0:
        p.glow(313, 630, 40*flash, '#ff8a80', .8)
    p.rect(SCALE, '#cfd8dc', stroke='#607d8b', width=2)                             # bagging scale
    p.line([(362, 640), (362, 560)], '#78909c', 3)
    p.line([(422, 640), (422, 560)], '#78909c', 3)
    p.line([(384, 418), (384, 640)], '#607d8b', 7)                                  # screen post
    lines, bg, fg = screen_state(t)
    blink = bg == '#c62828' and (t*5) % 1 < .25
    x0, y0, x1, y1 = SCREEN
    p.rect((x0-4, y0-4, x1+4, y1+4), '#263238', radius=6)
    p.rect(SCREEN, '#ff5252' if blink else bg, radius=4)
    n = len(lines)
    for i, ln in enumerate(lines):
        world_text(p, ((x0+x1)/2, (y0+y1)/2+(i-(n-1)/2)*20), ln, 13 if len(ln) > 9 else 15,
                   (255, 255, 255, 255) if fg == '#ffffff' else (35, 35, 43, 255))
    # light pole: blinking when help is called or on alarm
    p.line([(430, 418), (430, 372)], '#607d8b', 4)
    on = (T_SLAM <= t < T_TAP or t >= T_ALARM or t < COLD) and (t*4) % 1 < .5
    p.ellipse((420, 352, 440, 374), '#ffb300' if on else '#795548', stroke=INK, width=1.5)
    if on:
        p.glow(430, 362, 50, '#ffd54f', .7)


def banana(p, x, y, ang=-20):
    a = math.radians(ang)
    pts = []
    for k in range(9):
        q = k/8
        bx, by = -22+44*q, 10*math.sin(math.pi*q)
        pts.append((x+bx*math.cos(a)-by*math.sin(a), y+bx*math.sin(a)+by*math.cos(a)))
    p.line(pts, '#fdd835', 9, caps=True)
    p.line(pts, '#f9a825', 2)
    p.ellipse((pts[0][0]-3, pts[0][1]-3, pts[0][0]+3, pts[0][1]+3), '#5d4037')


def banana_in_hand(t):
    if COLD <= t < T_BAG1+.04:
        return True
    if T_OUT1-.04 <= t < T_IN1+.04:
        return True
    for (at, kind), nxt in zip(RAPID, RAPID[1:]+[(5.2, 'in')]):
        if kind == 'out' and at-.04 <= t < nxt[0]+.04:
            return True
    return False


def bag(p, x, y):
    p.poly([(x-26, y), (x-30, y-50), (x+30, y-50), (x+26, y)], '#eceff1', stroke='#9e9e9e', width=1.5, a=.95)
    p.line([(x-18, y-50), (x-12, y-70), (x-4, y-50)], '#9e9e9e', 2)
    p.line([(x+4, y-50), (x+12, y-70), (x+18, y-50)], '#9e9e9e', 2)


def goods(p, t, s):
    lifted = t >= T_LIFT+.08 or t < COLD
    if lifted:
        hx, hy = s['hand']
        bx, by = hx+2, hy+62
    else:
        bx, by = BAG_REST
    if not banana_in_hand(t):
        banana(p, bx, by-46, -10)
    bag(p, bx, by)
    if banana_in_hand(t):
        hx, hy = s['hand']
        banana(p, hx+12, hy-4)


def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#8fa3b8')
    for x in range(-20, 560, 90):
        p.rect((x+10, 300, x+80, 340), '#a7b8c9')
    p.rect((-20, GROUND, 560, 980), '#e8e3d8')
    for x in range(-20, 560, 60):
        p.line([(x, GROUND), (x-30, 980)], '#d6cfbf', 1.4)
    shell(p, 160, 838, 1.2)


# ================================================================ camera

CLOSE = (2.5, 300, 512)
CAM = [(COLD, (1.45, 330, 600)), (2.1, (1.6, 340, 580)), (T_ERR1+.1, (2.0, 330, 540)), (2.8, (1.6, 340, 580)),
       (3.9, (1.6, 340, 580)), (4.1, (1.75, 340, 570)), (4.75, (1.95, 336, 560)), (T_RAISE, (2.1, 330, 555)), (T_SLAM, (2.25, 326, 560)),
       (6.0, (1.6, 340, 580)), (T_EMP_IN+.2, (1.45, 354, 590)), (T_EMP_OUT+.5, (1.45, 354, 590)),
       (8.3, (1.6, 340, 580)), (T_ALARM, (2.0, 340, 560)), (9.3, (2.45, 300, 530)), (T_WINK-.1, (2.5, 300, 530)),
       (DURATION, (2.5, 300, 530))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


def wink(p, s):
    ex, ey = face_at(s, 13, -4)
    p.ellipse((ex-7, ey-8, ex+7, ey+8), '#fbfbf7')
    p.line([(ex-6, ey+1), (ex, ey-3), (ex+6, ey+1)], INK, 3)


def story_frame(t, width=1080, cam=None, shake_at=()):
    z, c = clamp_camera(*(cam or camera(t)))
    off = (270-c[0]*z, 480-c[1]*z)
    for at in shake_at:
        off = shake(off, t, at)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    e = employee(t)
    backdrop(p)
    kiosk(p, t)
    if e:
        draw_actor(im, e, z, off, halo=(143, 163, 184), strength=.7, costume=vest)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#6f8296', a=.35)
    draw_actor(im, s, z, off, halo=(143, 163, 184), strength=.7)
    goods(p, t, s)
    impact(im, (318, 640), t, T_SLAM, z, off, size=40)
    impact(im, (426, 468), t, T_TAP, z, off, size=18, color=(255, 255, 255))
    impact(im, (292, 452), t, T_ALARM, z, off, size=40, color=(255, 82, 82))
    speed_lines(im, t, RAPID[0][0]-.05, T_RAISE, direction=1)
    return im


def frame(t, width=1080):
    if t < COLD:
        st = S_COLD+t*.2
        im = story_frame(st, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shake_at=(S_COLD-.3,))
        im2 = Image.new('RGB', im.size)
        im = im if t > .05 else im
    else:
        im = story_frame(t, width, shake_at=(T_ERR1, T_SLAM, T_ALARM))
    pp = Painter(im)
    if t < COLD or t >= T_ALARM:                                    # red alarm strobe on the frame edges
        if (t*5) % 1 < .5:
            for k in range(4):
                pp.line([(k*6, k*6), (540-k*6, k*6), (540-k*6, 960-k*6), (k*6, 960-k*6), (k*6, k*6)], '#ff1744', 5, .35-.07*k)
    if COLD <= t < 1.8:
        pp.rect((60, 100, 480, 150), '#ff7a45', radius=10, a=.92)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(124, 64, [('UNEXPECTED ', WHITE)], 0),
                                                 (196, 76, [('ITEM?!', GOLD)], .05)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('5 MIN EARLIER', WHITE)], 0)]),
    dict(start=T_SLAM+.05, end=6.2, hit=T_SLAM+.1, lines=[(124, 70, [('ENOUGH!', GOLD)], 0)]),
    dict(start=T_TAP+.1, end=8.2, hit=T_TAP+.15, lines=[(124, 60, [('ONE TAP.', WHITE)], 0)]),
    dict(start=T_ALARM+.25, end=T_WINK-.05, hit=T_ALARM+.3, lines=[(124, 70, [('...SERIOUSLY?!', GOLD)], 0)]),
]


KEYS = keys()
EKEYS = ekeys()


# ================================================================ sound

import sound as S  # noqa: E402
from sound import tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, click_metal, bell_ring  # noqa: E402


def voice(d, f0, f1, vib=0., lo=200, hi=2400):
    t = tt(d)
    f = f0+(f1-f0)*t/d+vib*np.sin(2*np.pi*7*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k for k in range(1, 6))
    return fade(bp(v, lo, hi)*.5, .02, .06)


def tone(f, d, vol=.5):
    t = tt(d)
    return fade(np.sin(2*np.pi*f*t)*vol, .004, .02)


def err():
    return np.concatenate([tone(392, .12), tone(311, .2)])


def alarm(d):
    t = tt(d)
    f = 900+250*np.sign(np.sin(2*np.pi*3*t))
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.4, .01, .05)


def steps(d):
    t = tt(d)
    return bp(noise(d), 150, 900)*(np.sin(2*np.pi*4*t) > .7)*.8


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0', 'foley')
    add(fx, alarm(COLD), 0.0, .35, .3, 'kiosk alarm: UNEXPECTED ITEM REMOVED', 'foley')
    add(fx, voice(.5, 520, 340, vib=25), .1, .26, 0, 'Stick: horrified gasp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 5 minutes earlier', 'foley')
    add(fx, tone(1760, .09), T_BEEP, .4, .3, 'scanner beep: banana $0.25', 'foley')
    add(fx, voice(.25, 360, 440), T_BEEP+.1, .18, 0, 'Stick: pleased hum (wordless)', 'voice')
    add(fx, err(), T_ERR1, .45, .3, 'error: unexpected item in bagging area', 'foley')
    add(fx, voice(.3, 480, 600), T_ERR1+.05, .22, 0, 'Stick: startled yelp (wordless)', 'voice')
    add(fx, err(), T_PLACE, .4, .3, 'error: place item in bagging area', 'foley')
    add(fx, err(), T_ERR2, .4, .3, None, 'foley')
    add(fx, voice(.35, 240, 200), T_ERR2+.1, .22, 0, 'Stick: annoyed growl (wordless)', 'voice')
    for i, (at, _k) in enumerate(RAPID):
        add(fx, whoosh(.15, 600, 3000), at-.05, .25, .2, 'in-out-in-out' if i == 0 else None, 'foley')
        add(fx, err(), at+.05, .3, .3)
    add(fx, voice(.4, 260, 340, vib=30), T_RAISE-.1, .26, 0, 'Stick: furious roar (wordless)', 'voice')
    add(fx, thump(.4, 55, .8), T_SLAM, .9, 0, 'SLAM on the kiosk', 'foley')
    add(fx, clunk(.2, 200), T_SLAM, .5, .2, None, 'foley')
    add(fx, tone(660, .3, .3), T_SLAM+.2, .3, .3, 'help-call chime: HELP IS ON THE WAY', 'foley')
    add(fx, steps(1.0), T_EMP_IN, .35, .5, 'employee strolls in', 'foley')
    add(fx, click_metal(.04, 2600), T_TAP, .5, .4, 'ONE tap', 'foley')
    add(fx, bell_ring(.9), T_TAP+.05, .3, .3, 'happy checkout chime: THANK YOU!', 'foley')
    add(fx, steps(.8), T_EMP_OUT, .3, .6, 'employee strolls away', 'foley')
    add(fx, voice(.3, 300, 280), T_EMP_OUT+.3, .18, 0, 'Stick: smug hmph (wordless)', 'voice')
    add(fx, alarm(T_WINK-T_ALARM), T_ALARM, .35, .3, 'alarm again: UNEXPECTED ITEM REMOVED', 'foley')
    add(fx, thump(.35, 60, .7), T_ALARM, .7, 0, 'shock hit', 'foley')
    add(fx, voice(.6, 300, 180), T_ALARM+.3, .24, 0, 'Stick: defeated groan (wordless)', 'voice')
    add(fx, bell_ring(.9), T_WINK+.15, .3, 0, 'signature wink: ting', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='store room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/124
    chords = [(60, 64, 67), (65, 69, 72), (57, 60, 64), (67, 71, 74)]
    t0, b = COLD, 0
    while t0 < T_SLAM-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .34, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_SLAM-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .1, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (62, 66, 69)], T_ALARM-T_EMP_IN), T_EMP_IN, .22, 0)
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_WINK), T_WINK, .28, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: perky store muzak that cuts at the slam; calm '
                       'elevator chord while the employee fixes it; bright chord under the wink', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261223)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
