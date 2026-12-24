"""Christmas parable: "$499... FOR THIS?!" — Simple things make the happiest gifts.

Frame 0 (cold open): close-up — Stick in shock; behind him his dog is blissfully curled in the empty cardboard box
while the $499 robot toy beeps alone on the floor. Cut to "1 HOUR EARLIER": Stick carries in a giant red gift with a
$499 tag, unwraps it (paper flies), a robot pup hops out and dances. The dog sniffs it... and jumps into the BOX
("...THE BOX?!"). The robot tries again, droops. Stick shrugs — and climbs into the box with the dog. Both blissful.
"BEST GIFT EVER." Signature ending: cap and wink from inside the box; loops back to the dog in the box.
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
BRAND_Y, BRAND_O = '#ffc531', '#ff7a45'

COLD = 1.0
T_WALK1 = 2.1
T_PLACE = 2.3
T_UNWRAP0, T_UNWRAP1 = 2.7, 3.2
T_ROBOT = 3.3
T_SNIFF = 4.4
T_JUMP0, T_JUMP1 = 4.95, 5.35
S_COLD = 5.75
T_DANCE0, T_DANCE1 = 5.9, 6.7
T_DROOP = 6.8
T_SHRUG = 7.25
T_CLIMB0, T_CLIMB1 = 7.75, 8.25
T_JOY = 8.35
T_ROBO_DIVE = 9.0
T_WINK = 9.85
DURATION = 10.5

BOX = (346, 700, 486, GROUND)          # cardboard box (open)
DOG_SIT = (512, GROUND)
DOG_IN = (446, 706)
ROBOT_OUT = (300, GROUND)

H = (236, 672)
FEET = ((224, GROUND), (248, GROUND))
IN_H = (420, 752)
IN_FEET = ((420, GROUND-18), (440, GROUND-18))


def KF(hip, torso, hand, far, feet=FEET, head=0):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, 1)


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


def world_text(p, xy, text, size, fill=(40, 40, 46, 255)):
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale*p.zoom))), anchor='mm', fill=fill)


# ================================================================ Stick

def keys():
    CH, CF = (270, 672), ((258, GROUND), (282, GROUND))
    k = [(0., KF(CH, -96, (232, 520), (304, 520), CF, 10)),                     # cold open: hands up, shock
         (COLD-.001, KF(CH, -96, (232, 520), (304, 520), CF, 10))]
    for i in range(5):                                                              # walks in carrying the gift
        q = i/4
        x = mix(120, H[0], q)
        sp = 14 if i % 2 else -14
        k.append((mix(COLD, T_WALK1, q), KF((x, 672), -90, (x+56, 600), (x+46, 610),
                                             ((x-12+sp, GROUND), (x+12-sp, GROUND)), -2)))
    k += [
        (T_PLACE, KF(H, -70, (360, 700), (350, 710), FEET, -8)),                     # sets it down
        (T_UNWRAP0, KF(H, -80, (350, 680), (340, 690), FEET, -6)),
        (2.95, KF(H, -86, (330, 560), (360, 600), FEET, 4)),                          # rips the paper off
        (T_UNWRAP1, KF(H, -88, (300, 520), (380, 600), FEET, 6)),
        (T_ROBOT+.2, KF(H, -92, (290, 560), (210, 560), FEET, 6)),                    # ta-daa
        (T_SNIFF, KF(H, -92, (290, 560), (210, 560), FEET, 4)),
        (T_JUMP1, KF(H, -96, (200, 520), (268, 520), FEET, 10)),                      # shock: the BOX?!
        (T_DANCE0, KF(H, -88, (320, 640), (300, 650), FEET, -4)),                     # pushes the robot forward
        (T_DROOP, KF(H, -92, REST_A, REST_B, FEET, 0)),
        (T_SHRUG, KF(H, -92, (204, 560), (270, 560), FEET, 6)),                       # shrug
        (7.55, KF(H, -92, REST_A, REST_B, FEET, 0)),
        (T_CLIMB0, KF((300, 680), -80, (396, 688), (350, 700), ((290, GROUND), (314, GROUND)), -4)),
        (T_CLIMB1, KF(IN_H, -92, (430, 690), (404, 690), IN_FEET, 0)),                # in the box
        (T_JOY, KF(IN_H, -94, (446, 662), (396, 688), IN_FEET, 6)),                   # hugs the dog
        (T_WINK-.1, KF(IN_H, -94, (446, 664), (396, 688), IN_FEET, 4)),
        (T_WINK+.15, KF(IN_H, -94, (446, 664), (378, 600), IN_FEET, 2)),              # fixes the cap
        (DURATION, KF(IN_H, -94, (446, 666), (380, 602), IN_FEET, 0)),
    ]
    k.sort(key=lambda x: x[0])
    return k


REST_A, REST_B = (266, 640), (254, 648)

EXPR = [(0, 'shock'), (COLD, 'happy'), (T_UNWRAP0, 'grin'), (T_SNIFF, 'happy'), (T_JUMP1, 'shock'),
        (T_DANCE0, 'angry'), (T_DROOP, 'sad'), (T_SHRUG, 'tired'), (T_CLIMB0, 'smug'), (T_JOY, 'happy'),
        (T_WINK, 'wink')]
LOOK = [(0, (1, 0)), (COLD, (1, .2)), (T_ROBOT, (1, .5)), (T_JUMP1, (1, .2)), (T_SHRUG, (-1, 0)),
        (T_CLIMB0, (1, .4)), (T_JOY, (1, 0)), (T_WINK, (-1, .1))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_WINK else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = squash(s, T_PLACE, t, amount=.12)
    s = stretch(s, T_JUMP1, t, amount=.2)
    s = squash(s, T_CLIMB1, t, amount=.18)
    return s


def state(t):
    return hero(t)


# ================================================================ dog & robot

def dog_state(t):
    """(x, y, mode): mode 'sit' (on the floor) or 'box' (only head and paws above the rim)."""
    if t < COLD:
        return DOG_IN[0], DOG_IN[1], 'box'
    if t < T_SNIFF:
        return DOG_SIT[0], DOG_SIT[1], 'sit'
    if t < T_JUMP0:
        q = ease((t-T_SNIFF)/.3)
        return mix(DOG_SIT[0], 470, q), DOG_SIT[1], 'sit'
    if t < T_JUMP1:
        q = (t-T_JUMP0)/(T_JUMP1-T_JUMP0)
        return mix(470, DOG_IN[0], q), mix(GROUND, DOG_IN[1], q)-80*math.sin(math.pi*q), 'jump'
    return DOG_IN[0]+(14 if t >= T_CLIMB1 else 0), DOG_IN[1], 'box'


def dog(p, t):
    x, y, mode = dog_state(t)
    wag = 18*math.sin(t*16)
    C, D = '#c58b4a', '#8d5a2b'
    if mode == 'box':
        hx, hy = x, y-26
        bob = 3*math.sin(t*6)
        p.ellipse((hx-22, hy-20+bob, hx+22, hy+20+bob), C, stroke=INK, width=1.5)
        p.ellipse((hx-26, hy-14+bob, hx-12, hy+10+bob), D)
        p.ellipse((hx+12, hy-14+bob, hx+26, hy+10+bob), D)
        p.ellipse((hx+8, hy-6+bob, hx+28, hy+10+bob), '#e8c18f', stroke=INK, width=1)
        p.ellipse((hx+22, hy-2+bob, hx+30, hy+4+bob), INK)
        for ex in (-6, 8):
            p.line([(hx+ex-4, hy-6+bob), (hx+ex, hy-9+bob), (hx+ex+4, hy-6+bob)], INK, 2)   # blissful closed eyes
        for px in (-14, 14):
            p.ellipse((hx+px-7, y-4, hx+px+7, y+6), C, stroke=INK, width=1)
        if t >= T_JUMP1 or t < COLD:
            for k in range(2):
                q = ((t*.8+k*.5) % 1)
                heart(p, hx-10+k*24, hy-40-40*q, 6, 1-q)
        return
    jump = mode == 'jump'
    by = y-30 if not jump else y-30
    p.line([(x+26, by-4), (x+44, by-22+wag*.4)], D, 5)                               # tail
    p.ellipse((x-30, by-18, x+30, by+14), C, stroke=INK, width=1.5)                 # body
    for lx in (-20, 20):
        p.line([(x+lx, by+10), (x+lx, y-2 if not jump else by+26)], D, 6)
    hx, hy = x-32, by-24
    p.ellipse((hx-20, hy-18, hx+20, hy+18), C, stroke=INK, width=1.5)
    p.ellipse((hx-6, hy-14, hx+8, hy+12), D)
    p.ellipse((hx-30, hy-2, hx-10, hy+14), '#e8c18f', stroke=INK, width=1)
    p.ellipse((hx-34, hy+2, hx-26, hy+8), INK)
    p.ellipse((hx-10, hy-8, hx-4, hy-2), INK)


def heart(p, x, y, r, a):
    p.ellipse((x-r, y-r, x, y), '#e53935', a=a)
    p.ellipse((x, y-r, x+r, y), '#e53935', a=a)
    p.poly([(x-r, y-r*.4), (x+r, y-r*.4), (x, y+r)], '#e53935', a=a)


def robot_state(t):
    if t < COLD:
        return ROBOT_OUT[0], ROBOT_OUT[1], 'alone'
    if t < T_ROBOT:
        return None
    if t < T_ROBOT+.35:
        q = (t-T_ROBOT)/.35
        return mix(BOX[0]+60, ROBOT_OUT[0], q), GROUND-100*math.sin(math.pi*q), 'hop'
    if t < T_DROOP:
        return ROBOT_OUT[0]+20*math.sin(t*8) if T_DANCE0 <= t < T_DANCE1 else ROBOT_OUT[0], \
            GROUND-(18*abs(math.sin(t*10)) if T_DANCE0 <= t < T_DANCE1 else 0), \
            'dance' if T_DANCE0 <= t < T_DANCE1 else 'happy'
    if t < T_ROBO_DIVE:
        return ROBOT_OUT[0], GROUND, 'alone'
    if t < T_ROBO_DIVE+.4:                                                      # the robot dives in too
        q = (t-T_ROBO_DIVE)/.4
        return mix(ROBOT_OUT[0], 372, q), mix(GROUND, 716, q)-110*math.sin(math.pi*q), 'hop'
    return 372, 698, 'box'


def robot(p, t):
    st = robot_state(t)
    if st is None:
        return
    x, y, mode = st
    if mode == 'box':                                                           # only its happy head peeks out
        hy = y-14
        p.rect((x-18, hy-16, x+18, hy+12), '#cfd8dc', stroke=INK, width=1.5, radius=5)
        p.line([(x-10, hy-2), (x-6, hy-6), (x-2, hy-2)], '#00e5ff', 2)
        p.line([(x+2, hy-2), (x+6, hy-6), (x+10, hy-2)], '#00e5ff', 2)
        p.line([(x, hy-16), (x+6, hy-34)], INK, 2)
        p.ellipse((x+2, hy-38, x+10, hy-30), '#ff5252')
        return
    droop = mode == 'alone'
    p.rect((x-24, y-50, x+24, y-12), '#90a4ae', stroke=INK, width=1.5, radius=6)
    for wx in (-14, 14):
        p.ellipse((wx+x-8, y-16, wx+x+8, y), '#37474f')
    hy = y-62 if not droop else y-56
    p.rect((x-18, hy-16, x+18, hy+12), '#cfd8dc', stroke=INK, width=1.5, radius=5)
    eye = '#00e5ff' if not droop else '#546e7a'
    p.rect((x-10, hy-6, x-2, hy+2), eye)
    p.rect((x+2, hy-6, x+10, hy+2), eye)
    ang = -.3 if not droop else 1.0
    ax, ay = x+20*math.sin(ang), hy-16-20*math.cos(ang)
    p.line([(x, hy-16), (ax, ay)], INK, 2)
    blink = (t*3) % 1 < .5
    p.ellipse((ax-4, ay-4, ax+4, ay+4), '#ff5252' if blink else '#7f0000')
    world_text(p, (x, y-30), '$499', 9, (35, 35, 43, 255))
    if mode == 'dance':
        for k in range(2):
            q = ((t*2+k*.5) % 1)
            world_text(p, (x-30+k*60, y-90-30*q), '♪', 16, (255, 197, 49, round(255*(1-q))))
    if droop and t >= T_DROOP and (t*2) % 1 < .2:
        p.line([(x+18, y-40), (x+28, y-48)], '#ffd600', 2)


def gift(p, t, s):
    if t < COLD:
        return box(p, t)
    if t < T_PLACE:
        hx, hy = s['hand']
        cx, cy = hx+46, hy+30
        p.rect((cx-70, cy-60, cx+70, cy+56), '#e53935', stroke=INK, width=2)
        p.rect((cx-8, cy-60, cx+8, cy+56), '#ffd600')
        p.rect((cx-70, cy-8, cx+70, cy+8), '#ffd600')
        tag(p, cx+52, cy+40)
        return
    box(p, t)
    if t < T_UNWRAP1:                                                                 # still wrapped (tearing)
        q = clamp((t-T_UNWRAP0)/(T_UNWRAP1-T_UNWRAP0))
        x0, y0, x1, y1 = BOX
        p.rect((x0, y0-6, x1, y1), '#e53935', stroke=INK, width=2, a=1-q*.85)
        p.rect(((x0+x1)/2-8, y0-6, (x0+x1)/2+8, y1), '#ffd600', a=1-q)
        if q < .2:
            tag(p, x1-20, y1-30)
    if T_UNWRAP0 <= t < T_UNWRAP1+.6:                                               # paper shreds fly
        q = (t-T_UNWRAP0)/.9
        for k in range(10):
            a = -2.6+k*.5
            x = 410+math.cos(a)*160*q
            y = 690+math.sin(a)*120*q+260*q*q
            p.poly([(x-8, y-5), (x+8, y-7), (x+6, y+6), (x-6, y+5)], '#e53935' if k % 2 else '#ffd600', a=1-q)


def tag(p, x, y):
    p.rect((x-22, y-12, x+22, y+12), '#ffffff', stroke=INK, width=1.2, radius=3)
    world_text(p, (x, y), '$499', 10, (198, 40, 40, 255))


def box(p, t):
    x0, y0, x1, y1 = BOX
    p.rect((x0, y0, x1, y1+10), '#c8a06a', stroke='#8d6e40', width=2)
    p.poly([(x0, y0), (x0-30, y0-26), (x0+6, y0-30), (x0+20, y0)], '#d7b27a', stroke='#8d6e40', width=1.5)
    p.poly([(x1, y0), (x1+30, y0-26), (x1-6, y0-30), (x1-20, y0)], '#d7b27a', stroke='#8d6e40', width=1.5)
    p.line([(x0+20, y0+40), (x1-20, y0+40)], '#a8844e', 1.5)
    world_text(p, ((x0+x1)/2, y0+70), 'THIS SIDE UP', 9, (120, 90, 50, 255))


def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#2e7d5b')
    for x in range(-20, 560, 46):
        p.line([(x, 300), (x, GROUND)], '#2a7353', 2)
    for k in range(9):                                                                # string of lights
        x = 30+k*60
        y = 330+12*math.sin(k)
        p.ellipse((x-5, y-5, x+5, y+5), ['#ffeb3b', '#ff5252', '#40c4ff'][k % 3])
    p.line([(0, 324), (540, 330)], '#1b5e20', 2)
    p.rect((-20, GROUND, 560, 980), '#a1887f')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#8d6e63', 1.2)
    shell(p, 160, 840, 1.2)


CLOSE = (1.9, 326, 598)
MED = (1.45, 330, 640)
CAM = [(COLD, (1.45, 250, 640)), (T_WALK1, (1.5, 300, 640)), (T_UNWRAP0, (1.8, 330, 640)),
       (T_ROBOT+.3, (1.5, 372, 660)), (T_SNIFF, (1.6, 400, 690)), (T_JUMP1, (1.7, 380, 660)),
       (T_DANCE0, (1.75, 320, 648)), (T_DROOP, (1.75, 312, 652)), (T_SHRUG, (2.0, 260, 590)),
       (T_CLIMB0, (1.5, 340, 640)), (T_JOY, (2.0, 410, 660)), (T_ROBO_DIVE, (1.9, 400, 660)), (T_WINK, (2.3, 410, 640)), (DURATION, (2.35, 408, 640))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


def story_frame(t, width=1080, cam=None, shakes=()):
    z, c = clamp_camera(*(cam or camera(t)))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in shakes:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    backdrop(p)
    inside = t >= T_CLIMB1-.1 and t >= COLD
    if not inside or robot_state(t)[2] in ('alone', 'dance', 'happy'):
        robot(p, t)
    if not inside:
        if t < COLD or t >= T_PLACE:
            box(p, t) if t < COLD else None
        dog(p, t) if dog_state(t)[2] == 'sit' else None
        gift(p, t, s) if t >= COLD else box(p, t)
        if dog_state(t)[2] in ('box', 'jump'):
            dog(p, t)
        p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#7b5e54', a=.35)
        draw_actor(im, s, z, off, halo=(46, 125, 91), strength=.7)
    else:
        draw_actor(im, s, z, off, halo=(46, 125, 91), strength=.7)
        if robot_state(t)[2] == 'box':
            robot(p, t)
        box(p, t)
        dog(p, t)
        if robot_state(t)[2] == 'hop':
            robot(p, t)
    if t >= COLD:
        impact(im, (BOX[0]+60, BOX[1]+20), t, T_JUMP1, z, off, size=40)
        impact(im, (BOX[0]+40, BOX[1]+10), t, T_CLIMB1, z, off, size=34)
        impact(im, (372, 700), t, T_ROBO_DIVE+.4, z, off, size=40)
        speed_lines(im, t, T_UNWRAP0, T_UNWRAP1, direction=1)
    return im


SHAKES = ((T_PLACE, 6.), (T_JUMP1, 8.), (T_CLIMB1, 7.), (T_ROBO_DIVE+.4, 9.))


def frame(t, width=1080):
    if t < COLD:
        im = story_frame(t, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shakes=((0., 9.),))
    else:
        im = story_frame(t, width, shakes=SHAKES)
    pp = Painter(im)
    if COLD+.04 <= t < 1.8:
        pp.rect((60, 100, 480, 150), BRAND_O, radius=10, a=.92)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(124, 60, [('$499...', WHITE)], 0),
                                                 (196, 76, [('FOR THIS?!', GOLD)], .05)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('1 HOUR EARLIER', WHITE)], 0)]),
    dict(start=T_JUMP1+.05, end=T_DROOP, hit=T_JUMP1+.1, lines=[(124, 70, [('...THE BOX?!', GOLD)], 0)]),
    dict(start=T_JOY+.1, end=T_WINK-.05, hit=T_JOY+.15, lines=[(124, 56, [('BEST GIFT', WHITE)], 0),
                                                               (196, 76, [('EVER.', GOLD)], .05)]),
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


def tone(f, d, vol=.5):
    t = tt(d)
    return fade(np.sign(np.sin(2*np.pi*f*t))*vol*.5, .004, .02)


def rip(d=.35):
    t = tt(d)
    return fade(bp(noise(d), 800, 6000)*(1-t/d)*1.1, .002, .05)


def bark(f=520):
    t = tt(.12)
    w = np.sin(2*np.pi*(f+300*np.exp(-t*30))*t)
    return fade(bp(w+.3*noise(.12), 300, 2500)*.6, .005, .03)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0', 'foley')
    for k in range(3):
        add(fx, tone(880+220*k, .08, .4), .1+k*.12, .3, .3, 'lonely robot beeps' if k == 0 else None, 'foley')
    add(fx, voice(.5, 520, 340, vib=25), .15, .26, 0, 'Stick: disbelieving gasp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 1 hour earlier', 'foley')
    add(fx, voice(.4, 340, 460), COLD+.2, .2, 0, 'Stick: proud hum (wordless)', 'voice')
    add(fx, thump(.25, 90, .5), T_PLACE, .5, .2, 'the giant gift lands', 'foley')
    add(fx, bark(), T_PLACE+.25, .45, .4, 'dog: happy bark', 'foley')
    add(fx, rip(), T_UNWRAP0+.1, .6, .2, 'wrapping paper rips', 'foley')
    add(fx, rip(.25), 2.95, .5, .2, None, 'foley')
    add(fx, bell_ring(.9), T_ROBOT, .35, .2, 'ta-daa', 'foley')
    for k in range(4):
        add(fx, tone(660+110*(k % 3), .07, .4), T_ROBOT+.4+k*.15, .3, -.2, 'robot pup beeps and boots up' if k == 0 else None, 'foley')
    add(fx, bp(noise(.3), 1500, 4000)*.3, T_SNIFF+.1, .3, .3, 'dog sniffs', 'foley')
    add(fx, whoosh(.3, 400, 2000), T_JUMP0, .4, .3, 'dog leaps', 'foley')
    add(fx, thump(.25, 110, .5), T_JUMP1, .6, .3, 'into the box', 'foley')
    add(fx, voice(.4, 480, 640), T_JUMP1+.05, .24, 0, 'Stick: what?! (wordless)', 'voice')
    for k in range(6):
        add(fx, tone(784 if k % 2 else 988, .1, .35), T_DANCE0+k*.13, .3, -.2, 'robot dance jingle' if k == 0 else None, 'foley')
    for i, f in enumerate((660, 520, 390)):
        add(fx, tone(f, .18, .4), T_DROOP+i*.18, .35, -.2, 'robot sad power-down' if i == 0 else None, 'foley')
    add(fx, voice(.5, 260, 200), T_SHRUG, .2, 0, 'Stick: shrug sigh (wordless)', 'voice')
    add(fx, thump(.25, 110, .5), T_CLIMB1, .6, .2, 'Stick plops into the box', 'foley')
    add(fx, voice(.5, 380, 520), T_JOY, .22, 0, 'Stick: blissful aww (wordless)', 'voice')
    add(fx, bark(600), T_JOY+.3, .4, .3, None, 'foley')
    add(fx, whoosh(.35, 400, 2500), T_ROBO_DIVE, .4, -.2, 'the robot dives into the box too', 'foley')
    add(fx, thump(.25, 110, .5), T_ROBO_DIVE+.4, .6, 0, None, 'foley')
    add(fx, tone(1046, .12, .4), T_ROBO_DIVE+.5, .3, 0, 'happy robot beep', 'foley')
    add(fx, bell_ring(.9), T_WINK+.1, .3, 0, 'signature wink: ting', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='living room room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/116
    chords = [(60, 64, 67), (57, 60, 64), (65, 69, 72), (67, 71, 74)]
    t0, b = COLD, 0
    while t0 < T_DROOP-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .32, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_DROOP-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .1, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_JOY), T_JOY, .3, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: cosy festive plucks; they fade with the robot; '
                       'a warm chord when Stick joins the dog in the box', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261227)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
