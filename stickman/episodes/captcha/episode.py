"""Stick inside the internet #1: "I'M NOT A ROBOT!"

Frame 0 (cold open): close-up — Stick in shock under a flashing red "ROBOT DETECTED" banner.
Cut to "1 MIN EARLIER": Stick stands inside a giant browser window. He slams a door-sized "I'm not a robot" checkbox,
a spinner spins, a 3x3 grid: "Select all squares with TRAFFIC LIGHTS" — he taps tiles — TRY AGAIN. Bicycles: taps
everything (speed lines) — TRY AGAIN. Then: "Select all squares with A ROBOT" — every tile shows HIS face ("...WAIT.")
— ROBOT DETECTED. The dog trots in, puts one paw on the checkbox: VERIFIED HUMAN ("...GOOD BOY.").
Signature ending: stage.cap_fix + stick_logo. No real logos or service names.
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
BRAND_Y, BRAND_O = '#ffc531', '#ff7a45'

COLD = 1.0
T_CHECK = 1.7
T_GRID1 = 2.4
TAPS1 = (2.75, 3.05, 3.35)
T_FAIL1 = 3.7
T_GRID2 = 4.1
T_FAST0, T_FAST1 = 4.3, 5.1
T_FAIL2 = 5.25
T_GRID3 = 5.7
T_WAIT = 6.05
T_ROBOT = 6.6
S_COLD = 6.85
T_DOG0, T_PAW = 7.2, 7.75
T_OK = 7.85
T_FACE0, T_FACE1 = T_OK+.35, T_OK+1.25
T_END = 9.6
DURATION = 10.5

GRID = (156, 420, 396, 660)        # 3x3 tiles, 80 px
CHECK = (420, 690, 500, 770)       # the giant checkbox
H = (276, 672)
FEET = ((264, GROUND), (288, GROUND))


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


def tile_c(i, j):
    x0, y0 = GRID[0], GRID[1]
    return x0+40+i*80, y0+40+j*80


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -98, (240, 520), (310, 520), FEET, 10)),
         (COLD-.001, KF(H, -98, (240, 520), (310, 520), FEET, 10)),
         (COLD, KF((330, 672), -88, (360, 640), (340, 650), ((318, GROUND), (342, GROUND)), 0)),
         (T_CHECK-.2, KF((370, 668), -80, (430, 640), (410, 650), ((360, GROUND-4), (384, GROUND-4)), -6)),
         (T_CHECK, KF((370, 672), -76, (452, 712), (440, 720), ((358, GROUND), (382, GROUND)), -10)),   # SLAM the box
         (T_CHECK+.3, KF((330, 672), -88, (360, 640), (340, 650), ((318, GROUND), (342, GROUND)), 0)),
         (T_GRID1, KF(H, -92, (300, 640), (260, 650), FEET, -6))]
    for (at, (i, j)) in zip(TAPS1, ((0, 0), (2, 1), (1, 2))):
        k.append((at-.12, KF(H, -90, (300, 620), (260, 640), FEET, -6)))
        k.append((at, KF(H, -90, tile_c(i, j), (260, 640), FEET, -8)))
    k += [(T_FAIL1, KF(H, -96, (240, 560), (310, 560), FEET, 6)),
          (T_GRID2, KF(H, -90, (300, 620), (260, 640), FEET, -6))]
    tf, n = T_FAST0, 0
    while tf < T_FAST1:
        i, j = n % 3, (n*2) % 3
        k.append((tf, KF((276+(i-1)*14, 672), -90, tile_c(i, j), tile_c(2-i, j), ((264+(i-1)*14, GROUND), (288+(i-1)*14, GROUND)), -6)))
        tf += .1
        n += 1
    k += [(T_FAIL2, KF(H, -100, (230, 520), (320, 520), FEET, 10)),                     # TRY AGAIN, fists up
          (T_GRID3, KF(H, -92, (300, 620), (260, 650), FEET, -4)),
          (T_WAIT, KF(H, -90, (290, 600), (262, 650), FEET, -2)),
          (T_ROBOT, KF(H, -98, (240, 520), (310, 520), FEET, 10)),                       # ROBOT DETECTED
          (T_DOG0, KF(H, -98, (240, 520), (310, 520), FEET, 10)),
          (T_OK-.05, KF(H, -98, (240, 525), (310, 525), FEET, 10)),
          (T_OK+.25, KF(H, -95, (250, 600), (300, 610), FEET, 4)),
          (T_FACE1, KF(H, -95, (254, 640), (300, 640), FEET, 2)),
          (T_END, KF(H, -92, (300, 640), (250, 650), FEET, 0)),
          (DURATION, KF(H, -92, (300, 642), (250, 652), FEET, 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (COLD, 'happy'), (T_CHECK, 'smug'), (T_GRID1, 'neutral'), (T_FAIL1, 'angry'),
        (T_GRID2, 'angry'), (T_FAIL2, 'angry'), (T_GRID3, 'neutral'), (T_WAIT, 'shock'), (T_ROBOT, 'shock'),
        (T_OK, 'shock'), (T_FACE0+.3, 'tired'), (T_END-.4, 'sad')]
LOOK = [(0, (0, -1)), (COLD, (1, 0)), (T_GRID1, (1, -.6)), (T_FAIL1, (1, -.8)), (T_GRID3, (1, -.6)), (T_ROBOT, (0, -1)),
        (T_DOG0, (1, .5)), (T_OK, (1, .2)), (T_FACE0, (0, -.2)), (T_FACE1, (1, .2))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = squash(s, T_CHECK, t, amount=.15)
    s = stretch(s, T_FAIL1, t, amount=.12)
    s = stretch(s, T_FAIL2, t, amount=.16)
    s = stretch(s, T_ROBOT, t, amount=.2)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ the internet

def mini_face(p, cx, cy, r=24):
    """Stick's own face on a tile (with the red cap)."""
    p.ellipse((cx-r, cy-r+4, cx+r, cy+r+4), '#fbfbf7', stroke=INK, width=1.5)
    p.path([('M', cx-r, cy), ('Q', cx-r, cy-r-6, cx, cy-r-6), ('Q', cx+r, cy-r-6, cx+r, cy), ('L', cx-r, cy)],
           '#e53935', stroke=INK, width=1.2)
    p.poly([(cx-r, cy-4), (cx-r-16, cy+2), (cx-r-15, cy+6), (cx-r+1, cy+1)], '#c62828')
    for ex in (-7, 7):
        p.ellipse((cx+ex-3, cy+4, cx+ex+3, cy+12), INK)
    p.line([(cx-6, cy+18), (cx+6, cy+18)], INK, 1.5)


def traffic_light(p, cx, cy):
    p.rect((cx-10, cy-24, cx+10, cy+24), '#37474f', radius=4)
    for k, c in enumerate(('#e53935', '#fdd835', '#43a047')):
        p.ellipse((cx-6, cy-20+k*14, cx+6, cy-8+k*14), c)


def bicycle(p, cx, cy):
    p.ellipse((cx-26, cy, cx-6, cy+20), '#00000000' if False else '#eceff1', stroke=INK, width=2)
    p.ellipse((cx+6, cy, cx+26, cy+20), '#eceff1', stroke=INK, width=2)
    p.line([(cx-16, cy+10), (cx-2, cy-8), (cx+16, cy+10), (cx, cy+10), (cx-16, cy+10)], INK, 2)


TL = {(0, 0), (2, 1), (1, 2)}
BI = {(1, 0), (0, 2), (2, 2)}


def grid(p, t):
    if not (T_GRID1 <= t < T_OK+.2) and t >= COLD:
        return
    x0, y0, x1, y1 = GRID
    p.rect((x0-14, y0-74, x1+14, y1+60), '#ffffff', stroke='#90a4ae', width=3, radius=8)
    p.rect((x0-10, y0-70, x1+10, y0-10), '#1e88e5', radius=6)
    if t < T_GRID2 and t >= COLD:
        q1, q2 = 'Select all squares with', 'TRAFFIC LIGHTS'
    elif t < T_GRID3 and t >= COLD:
        q1, q2 = 'Select all squares with', 'BICYCLES'
    else:
        q1, q2 = 'Select all squares with', 'A ROBOT'
    world_text(p, ((x0+x1)/2, y0-52), q1, 11, (255, 255, 255, 255))
    world_text(p, ((x0+x1)/2, y0-30), q2, 17, (255, 255, 255, 255))
    robot_round = t >= T_GRID3 or t < COLD
    for i in range(3):
        for j in range(3):
            cx, cy = tile_c(i, j)
            sel = False
            if T_GRID1 <= t < T_GRID2:
                sel = any(t >= at for at, ij in zip(TAPS1, ((0, 0), (2, 1), (1, 2))) if ij == (i, j))
            if T_GRID2 <= t < T_GRID3:
                sel = t >= T_FAST0+.1*((i+3*j) % 8)
            p.rect((cx-38, cy-38, cx+38, cy+38), '#bbdefb' if sel else '#cfd8dc', stroke='#ffffff', width=3)
            if robot_round:
                mini_face(p, cx, cy-4)
            elif t < T_GRID2:
                if (i, j) in TL:
                    traffic_light(p, cx, cy)
                else:
                    p.rect((cx-22, cy-6, cx+22, cy+20), '#90a4ae')                     # a building
            else:
                if (i, j) in BI:
                    bicycle(p, cx, cy-8)
                else:
                    p.rect((cx-20, cy-4, cx+20, cy+18), '#a5d6a7')                     # a bush
            if sel:
                p.ellipse((cx+18, cy-34, cx+34, cy-18), '#1e88e5')
    p.rect((x1-80, y1+14, x1+6, y1+48), '#1e88e5', radius=4)
    world_text(p, (x1-37, y1+31), 'VERIFY', 12, (255, 255, 255, 255))


def try_again(p, t):
    """TRY AGAIN. plate over the grid header, drawn ABOVE Stick (pop + shake); the second one is bigger and
    the whole window flashes red."""
    x0, y0, x1, y1 = GRID
    for n, at in enumerate((T_FAIL1, T_FAIL2)):
        if at <= t < at+.45:
            q = (t-at)/.45
            dx = (8+6*n)*math.sin(q*40)*(1-q)
            pop = 1+.25*max(0., 1-q*5)+.12*n
            cx, cy = (x0+x1)/2+dx, y0-40
            hw, hh = (x1-x0)/2*pop*(.95+.12*n), 34*pop
            if n:
                p.rect((x0-14, y0-74, x1+14, y1+60), '#e53935', a=.28*(1-q))
            p.rect((cx-hw, cy-hh, cx+hw, cy+hh), '#e53935', stroke=INK, width=2, radius=8)
            world_text(p, (cx, cy), 'TRY AGAIN.', round(26*pop), (255, 255, 255, 255))


def checkbox(p, t):
    x0, y0, x1, y1 = CHECK
    p.rect((x0-170, y0-14, x1+16, y1+14), '#f5f5f5', stroke='#bdbdbd', width=2, radius=6)
    world_text(p, (x0-80, (y0+y1)/2), "I'm not a robot", 17, (60, 60, 60, 255))
    p.rect((x0, y0, x1, y1), '#ffffff', stroke='#757575', width=3, radius=4)
    if T_CHECK+.05 <= t < T_GRID1:                                                       # spinner
        a = (t-T_CHECK)*12
        cx, cy = (x0+x1)/2, (y0+y1)/2
        p.line([(cx+24*math.cos(a+k*.2), cy+24*math.sin(a+k*.2)) for k in range(18)], '#1e88e5', 6)
    if t >= T_OK:
        cx, cy = (x0+x1)/2, (y0+y1)/2
        p.line([(cx-24, cy), (cx-6, cy+20), (cx+28, cy-24)], '#2e7d32', 12)


def screen_text(p, xy, text, size, fill=(255, 255, 255, 255)):
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale))), anchor='mm', fill=fill)


def banner(im, t):
    """ROBOT DETECTED: screen-space plate, 40 px margins, flashing + shaking."""
    if not (T_ROBOT <= t < T_OK or t < COLD):
        return
    p = Painter(im)
    on = (t*5) % 1 < .6
    dx = 4*math.sin(t*70)
    y = 742 if t < COLD else 760
    p.rect((40+dx, y-38, 500+dx, y+38), '#e53935' if on else '#b71c1c', stroke=INK, width=3, radius=10)
    screen_text(p, (270+dx, y), 'ROBOT DETECTED', 38)


def ok_banner(im, t):
    """VERIFIED HUMAN: screen-space plate with a vector tick (no glyphs); confetti flies away from the text."""
    if t < T_OK:
        return
    p = Painter(im)
    y = 790
    q = t-T_OK
    if q < .9:
        for k in range(18):
            a = -math.pi*(.1+.8*k/17)
            x = 270+math.cos(a)*330*q
            yy = y-50+math.sin(a)*300*q+260*q*q
            p.rect((x-5, yy-5, x+5, yy+5), ['#ffeb3b', '#e53935', '#40c4ff', '#69f0ae'][k % 4])
    p.rect((40, y-36, 500, y+36), '#43a047', stroke=INK, width=3, radius=10)
    p.line([(78, y), (92, y+14), (118, y-16)], '#ffffff', 7)
    screen_text(p, (300, y), 'VERIFIED HUMAN', 36)


def dog(p, t):
    if t < T_DOG0 or t < COLD:
        return
    q = ease(clamp((t-T_DOG0)/.5))
    x = mix(600, 466, q)
    y = GROUND
    C, D = '#c58b4a', '#8d5a2b'
    by = y-30
    p.line([(x+26, by-4), (x+44, by-22+10*math.sin(t*16))], D, 5)
    p.ellipse((x-30, by-18, x+30, by+14), C, stroke=INK, width=1.5)
    paw_up = T_PAW-.2 <= t
    p.line([(x+20, by+10), (x+20, y-2)], D, 6)
    if paw_up:
        tip = (CHECK[0]+38, (CHECK[1]+CHECK[3])/2+6) if t < T_PAW+.7 else (x-20, y-2)
        p.line([(x-20, by+10), tip], D, 6)
        p.ellipse((tip[0]-7, tip[1]-6, tip[0]+7, tip[1]+6), D)
    else:
        p.line([(x-20, by+10), (x-20, y-2)], D, 6)
    hx, hy = x-32, by-24
    p.ellipse((hx-20, hy-18, hx+20, hy+18), C, stroke=INK, width=1.5)
    p.ellipse((hx-6, hy-14, hx+8, hy+12), D)
    p.ellipse((hx-30, hy-2, hx-10, hy+14), '#e8c18f', stroke=INK, width=1)
    p.ellipse((hx-34, hy+2, hx-26, hy+8), INK)
    p.ellipse((hx-10, hy-8, hx-4, hy-2), INK)


def browser(p):
    p.rect((-20, -400, 560, 980), '#eceff1')
    p.rect((10, 250, 530, 300), '#cfd8dc', stroke='#90a4ae', width=2, radius=8)          # tab + address bar
    for k, c in enumerate(('#ef5350', '#ffca28', '#66bb6a')):
        p.ellipse((24+k*20, 268, 36+k*20, 280), c)
    p.rect((90, 262, 500, 288), '#ffffff', radius=10)
    world_text(p, (295, 275), 'https://www.totally-normal-site.web', 11, (120, 120, 120, 255))
    p.rect((-20, GROUND, 560, 980), '#b0bec5')
    for x in range(-20, 560, 40):
        p.line([(x, GROUND), (x, 980)], '#a0aeb5', 1)
    shell(p, 214, GROUND+10, 1.6)


# ================================================================ camera & frames

CLOSE = (2.9, 276, 545)
CAM = [(COLD, (1.45, 330, 640)), (T_CHECK, (1.6, 380, 660)), (T_GRID1, (1.35, 276, 560)), (T_FAIL1, (1.45, 276, 560)),
       (T_GRID2, (1.35, 276, 560)), (T_FAST1, (1.6, 276, 560)), (T_GRID3, (1.4, 276, 560)),
       (T_WAIT, (2.6, 276, 470)), (T_ROBOT-.05, (2.6, 276, 470)), (T_ROBOT+.1, (1.6, 276, 520)),
       (T_DOG0+.3, (1.5, 370, 640)), (T_PAW-.3, (1.5, 370, 640)), (T_PAW-.26, (2.4, 440, 720)),   # paw insert
       (T_FACE0-.04, (2.45, 440, 720)), (T_FACE0, (2.7, 262, 540)), (T_FACE1-.04, (2.8, 262, 540)),  # dumbfounded face
       (T_FACE1, (1.6, 362, 640)), (T_END, (1.6, 366, 640)), (DURATION, (1.65, 366, 640))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((T_CHECK, 6.), (T_FAIL1, 6.), (T_FAIL2, 11.), (T_ROBOT, 10.), (T_PAW, 7.), (T_OK, 5.))


def story_frame(t, width=1080, cam=None, shakes=()):
    z, c = clamp_camera(*(cam or camera(t)))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in shakes:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    browser(p)
    checkbox(p, t)
    grid(p, t)
    dog(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#90a4ae', a=.35)
    draw_actor(im, s, z, off, halo=(236, 239, 241), strength=.7)
    if t >= COLD:
        try_again(p, t)
    if t >= COLD:
        impact(im, ((CHECK[0]+CHECK[2])/2, CHECK[1]), t, T_CHECK, z, off, size=34)
        impact(im, ((CHECK[0]+CHECK[2])/2, CHECK[1]), t, T_PAW, z, off, size=30, color=(105, 240, 174))
        speed_lines(im, t, T_FAST0, T_FAST1, direction=1)
    return im


def frame(t, width=1080):
    if t < COLD:
        im = story_frame(t, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shakes=((0., 9.),))
    else:
        im = story_frame(t, width, shakes=SHAKES)
    pp = Painter(im)
    if COLD+.04 <= t < 1.8:
        pp.rect((60, 100, 480, 150), BRAND_O, radius=10, a=.92)
    banner(im, t)
    ok_banner(im, t)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(92, 56, [("I'M NOT", WHITE)], 0), (158, 72, [('A ROBOT!', GOLD)], .05)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('1 MIN EARLIER', WHITE)], 0)]),
    dict(start=T_WAIT+.05, end=T_ROBOT, hit=T_WAIT+.1, lines=[(124, 74, [('...WAIT.', GOLD)], 0)]),
    dict(start=T_OK+.15, end=T_FACE1, hit=T_OK+.2, lines=[(124, 70, [('...GOOD BOY.', GOLD)], 0)]),
    dict(start=T_FACE1, end=DURATION+1, hit=T_FACE1+.05, lines=[(110, 44, [('HOW MANY DID', WHITE)], 0),
                                                                 (166, 52, [('YOU', GOLD), (' FAIL TODAY?', WHITE)], .05)]),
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


def blip(f=1500, d=.06):
    t = tt(d)
    return fade(np.sin(2*np.pi*f*t)*.5, .003, .02)


def err():
    return np.concatenate([blip(330, .12), blip(262, .2)])


def alarm(d):
    t = tt(d)
    f = 900+250*np.sign(np.sin(2*np.pi*3*t))
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.35, .01, .05)


def bark(f=520):
    t = tt(.12)
    w = np.sin(2*np.pi*(f+300*np.exp(-t*30))*t)
    return fade(bp(w+.3*noise(.12), 300, 2500)*.6, .005, .03)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0: ROBOT DETECTED', 'foley')
    add(fx, alarm(COLD), 0.0, .3, .2, 'alarm', 'foley')
    add(fx, voice(.5, 520, 360, vib=25), .1, .26, 0, 'Stick: indignant gasp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 1 minute earlier', 'foley')
    add(fx, thump(.25, 110, .5), T_CHECK, .6, .3, 'SLAM on the giant checkbox', 'foley')
    for k in range(4):
        add(fx, blip(1200+100*k, .04), T_CHECK+.1+k*.15, .25, .3, 'spinner' if k == 0 else None, 'foley')
    add(fx, blip(1800, .08), T_GRID1, .35, 0, 'the grid pops up', 'foley')
    for i, at in enumerate(TAPS1):
        add(fx, click_metal(.03, 2600), at, .35, .1, 'tile taps' if i == 0 else None, 'foley')
    add(fx, err(), T_FAIL1, .5, 0, 'TRY AGAIN', 'foley')
    add(fx, voice(.35, 260, 200), T_FAIL1+.1, .22, 0, 'Stick: growl (wordless)', 'voice')
    tf = T_FAST0
    while tf < T_FAST1:
        add(fx, click_metal(.02, 2400+int(400*((tf*10) % 3))), tf, .3, .1)
        tf += .1
    add(fx, whoosh(.8, 500, 3000), T_FAST0, .3, 0, 'frantic tapping', 'foley')
    add(fx, err(), T_FAIL2, .55, 0, 'TRY AGAIN again', 'foley')
    add(fx, voice(.5, 300, 420, vib=40), T_FAIL2+.1, .26, 0, 'Stick: furious roar (wordless)', 'voice')
    add(fx, blip(1800, .08), T_GRID3, .35, 0, None, 'foley')
    add(fx, voice(.3, 300, 280), T_WAIT+.1, .2, 0, 'Stick: ...huh? (wordless)', 'voice')
    add(fx, alarm(T_OK-T_ROBOT), T_ROBOT, .4, 0, 'ROBOT DETECTED alarm', 'foley')
    add(fx, thump(.35, 60, .7), T_ROBOT, .7, 0, None, 'foley')
    add(fx, bark(), T_DOG0+.3, .5, .4, 'dog trots in: woof', 'foley')
    add(fx, click_metal(.04, 2000), T_PAW, .5, .4, 'paw on the checkbox', 'foley')
    add(fx, bell_ring(1.0), T_OK, .45, 0, 'VERIFIED HUMAN chime', 'foley')
    add(fx, voice(.6, 260, 170), T_OK+.3, .22, 0, 'Stick: defeated groan (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 500)*.015)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='digital hum room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/132
    t0, b = COLD, 0
    notes = [64, 67, 71, 67, 62, 66, 69, 66]
    while t0 < T_ROBOT-.05:
        add(mus, pluck(midi(notes[b % 8]), .3, 1.), t0, .12, .2*(1 if b % 2 else -1))
        if b % 2 == 0:
            add(mus, pluck(midi(notes[b % 8]-24), .6, .5), t0, .25, 0)
        t0 += beat/2
        b += 1
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_OK), T_OK, .28, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: bleepy chip pulse inside the browser, stops at '
                       'ROBOT DETECTED; bright chord on VERIFIED HUMAN', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261227)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
