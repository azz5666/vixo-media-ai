"""Stick vs the Christmas turkey: "CATCH IT!!"

Frame 0 (cold open): close-up — the roast turkey flies past Stick's horrified face, he lunges.
Cut to "5 MIN EARLIER": a perfect golden turkey on the platter, the dog drooling. He sharpens the knife — first cut,
the turkey slides away like soap; he grabs it. Second cut — it squirts up into the air: he juggles it (hot! hot!),
it launches; he dives full length... and misses. THUMP — it lands right in the dog's bowl. "...GOOD BOY?!" The dog
looks at Stick, then pushes ONE drumstick back to him. They share. "MERRY CHRISTMAS." Signature ending: cap and wink.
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
T_SHARP = 1.9
T_CUT1, T_SLIDE1, T_GRAB1 = 2.6, 2.7, 3.15
T_CUT2, T_POP = 3.6, 3.7
T_JUG0, T_JUG1 = 3.95, 4.85
T_LAUNCH = 4.95
S_COLD = 5.25
T_DIVE0, T_DIVE1 = 5.3, 5.75
T_LAND = 6.05
T_LOOK = 6.9
T_PUSH = 7.45
T_SHARE = 8.2
T_WINK = 9.35
DURATION = 10.0

TABLE = (290, 680, 470, GROUND)
PLATTER = (380, 676)
BOWL = (536, GROUND-2)
DOG = (612, GROUND)

H = (238, 672)
FEET = ((226, GROUND), (250, GROUND))
REST = ((280, 640), (268, 648))
LIE_H = (320, 786)
LIE_FEET = ((222, GROUND-4), (240, GROUND))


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


# ================================================================ the turkey

def jug_hand(t, which):
    """Juggling hand heights."""
    ph = (t-T_JUG0)*7
    return (300+(12 if which else -10), 560-30*max(0., math.sin(ph+(math.pi if which else 0))))


def turkey_pos(t):
    """(x, y, angle) of the turkey's centre."""
    if t < COLD:
        return turkey_pos(S_COLD+t*.15)
    if t < T_SLIDE1:
        return PLATTER[0], PLATTER[1]-22, 0.
    if t < T_GRAB1:
        q = ease((t-T_SLIDE1)/.3)
        return mix(PLATTER[0], 450, q), PLATTER[1]-22, 15*q
    if t < T_POP:
        q = ease(clamp((t-T_GRAB1)/.3))
        return mix(450, PLATTER[0], q), PLATTER[1]-22, 15*(1-q)
    if t < T_JUG0:
        q = (t-T_POP)/(T_JUG0-T_POP)
        return mix(PLATTER[0], 310, q), mix(PLATTER[1]-22, 470, q)-40*math.sin(math.pi*q), 200*q
    if t < T_LAUNCH:
        ph = (t-T_JUG0)*7
        return 306+14*math.sin(ph), 470-60*abs(math.sin(ph*.5)), 90*ph
    if t < T_LAND:
        q = (t-T_LAUNCH)/(T_LAND-T_LAUNCH)
        x = mix(306, BOWL[0], q)
        y = mix(470, BOWL[1]-24, q)-230*math.sin(math.pi*q)
        return x, y, 720*q
    return BOWL[0], BOWL[1]-24, 0.


def turkey(p, x, y, ang=0., legs=2, eaten=False):
    a = math.radians(ang)

    def R(px, py):
        return (x+px*math.cos(a)-py*math.sin(a), y+px*math.sin(a)+py*math.cos(a))
    body = [R(36*math.cos(k*math.pi/12), 22*math.sin(k*math.pi/12)) for k in range(24)]
    p.poly(body, '#d9822b', stroke='#8d4f12', width=2)
    p.poly([R(-20, -10), R(10, -18), R(26, -8), R(-6, 0)], '#f0a54a')            # shine
    for i, side in enumerate((-1, 1)[:legs]):
        b = R(side*26, -4)
        e = R(side*46, -20)
        p.line([b, e], '#c2701f', 9, caps=True)
        p.ellipse((e[0]-5, e[1]-5, e[0]+5, e[1]+5), '#fafafa', stroke=INK, width=1)


# ================================================================ Stick

def keys():
    k = [(0., KF((250, 672), -78, (340, 520), (320, 540), FEET, -6)),                 # cold: lunges for it
         (COLD-.001, KF((250, 672), -78, (340, 520), (320, 540), FEET, -6)),
         (COLD, KF(H, -92, (300, 600), REST[1], FEET, 4)),                            # ta-daa
         (T_SHARP-.1, KF(H, -90, (290, 600), (300, 640), FEET, 0)),
         (T_SHARP+.15, KF(H, -90, (310, 590), (296, 640), FEET, 0)),                  # sharpens
         (T_SHARP+.35, KF(H, -90, (290, 610), (300, 640), FEET, 0)),
         (T_CUT1-.1, KF(H, -82, (360, 640), (350, 660), FEET, -6)),
         (T_CUT1, KF(H, -80, (372, 656), (350, 662), FEET, -8)),                      # cut 1
         (T_GRAB1, KF(H, -76, (440, 650), (430, 660), FEET, -8)),                     # grabs it back
         (T_GRAB1+.3, KF(H, -82, (380, 650), (370, 660), FEET, -6)),
         (T_CUT2, KF(H, -80, (372, 656), (350, 662), FEET, -8)),                      # cut 2
         (T_JUG0, KF(H, -90, jug_hand(T_JUG0, 0), jug_hand(T_JUG0, 1), FEET, 6))]
    tj = T_JUG0+.06
    while tj < T_LAUNCH:
        k.append((tj, KF(H, -90, jug_hand(tj, 0), jug_hand(tj, 1), FEET, 6)))
        tj += .06
    k += [
        (T_LAUNCH+.05, KF((240, 680), -96, (316, 500), (300, 500), FEET, 10)),
        (T_DIVE0, KF((262, 690), -60, (380, 600), (370, 610), ((236, GROUND), (262, GROUND)), -4)),
        (T_DIVE1, KF(LIE_H, -8, (500, 770), (494, 790), LIE_FEET, -6)),                # full-length dive
        (T_LOOK, KF(LIE_H, -8, (500, 772), (494, 792), LIE_FEET, -4)),
        (T_PUSH-.2, KF(LIE_H, -12, (490, 776), (480, 796), LIE_FEET, -6)),
        (T_PUSH+.2, KF(LIE_H, -12, (470, 800), (480, 796), LIE_FEET, -6)),            # takes the drumstick
        (T_SHARE, KF((330, 760), -40, (420, 690), (400, 740), LIE_FEET, 4)),          # sits up, bites
        (T_WINK-.1, KF((330, 760), -40, (420, 692), (400, 740), LIE_FEET, 4)),
        (T_WINK+.15, KF((330, 760), -40, (420, 692), (370, 650), LIE_FEET, 2)),       # fixes the cap
        (DURATION, KF((330, 760), -40, (420, 694), (372, 652), LIE_FEET, 2)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (COLD, 'grin'), (T_SHARP, 'smug'), (T_SLIDE1, 'shock'), (T_GRAB1+.1, 'angry'),
        (T_POP, 'shock'), (T_JUG0, 'shock'), (T_LAUNCH, 'shock'), (T_LAND, 'shock'), (6.5, 'sad'),
        (T_PUSH, 'happy'), (T_SHARE, 'grin'), (T_WINK, 'wink')]
LOOK = [(0, (1, -.6)), (COLD, (1, .2)), (T_CUT1, (1, .6)), (T_JUG0, (0, -1)), (T_LAUNCH, (1, -.6)),
        (T_DIVE1, (1, .2)), (T_LOOK, (1, 0)), (T_SHARE, (1, 0)), (T_WINK, (-1, .1))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_WINK else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, T_POP, t, amount=.15)
    s = stretch(s, T_DIVE0, t, amount=.15)
    s = squash(s, T_DIVE1, t, amount=.2)
    return s


def state(t):
    return hero(t)


# ================================================================ dog

def dog(p, t):
    x, y = DOG
    C, D = '#c58b4a', '#8d5a2b'
    wag = 18*math.sin(t*16)
    eating = T_LAND <= t < T_LOOK or t < COLD
    by = y-30
    p.line([(x+26, by-4), (x+44, by-22+wag*.4)], D, 5)
    p.ellipse((x-30, by-18, x+30, by+14), C, stroke=INK, width=1.5)
    for lx in (-20, 20):
        p.line([(x+lx, by+10), (x+lx, y-2)], D, 6)
    hx, hy = x-32, by-24+(12 if eating else 0)+(3*math.sin(t*20) if eating else 0)
    p.ellipse((hx-20, hy-18, hx+20, hy+18), C, stroke=INK, width=1.5)
    p.ellipse((hx-6, hy-14, hx+8, hy+12), D)
    p.ellipse((hx-30, hy-2, hx-10, hy+14), '#e8c18f', stroke=INK, width=1)
    p.ellipse((hx-34, hy+2, hx-26, hy+8), INK)
    if eating or t >= T_PUSH:
        p.line([(hx-14, hy-8), (hx-10, hy-11), (hx-6, hy-8)], INK, 2)
    else:
        p.ellipse((hx-12, hy-10, hx-5, hy-3), INK)
    if COLD <= t < T_LAUNCH:                                                         # drool
        p.line([(hx-26, hy+14), (hx-26, hy+20+6*math.sin(t*3))], '#b3e5fc', 2)
    if t >= T_SHARE:
        for k in range(2):
            q = ((t*.8+k*.5) % 1)
            heart(p, x-40+k*30, by-70-40*q, 6, 1-q)


def heart(p, x, y, r, a):
    p.ellipse((x-r, y-r, x, y), '#e53935', a=a)
    p.ellipse((x, y-r, x+r, y), '#e53935', a=a)
    p.poly([(x-r, y-r*.4), (x+r, y-r*.4), (x, y+r)], '#e53935', a=a)


def bowl(p):
    x, y = BOWL
    p.poly([(x-34, y-20), (x+34, y-20), (x+26, y), (x-26, y)], '#e53935', stroke=INK, width=1.5)
    world_text(p, (x, y-10), 'DOG', 9, (255, 255, 255, 255))


def drumstick(p, t, s):
    if T_PUSH-.3 <= t < T_PUSH+.2:                                                   # the dog pushes it over
        q = ease(clamp((t-(T_PUSH-.3))/.4))
        x, y = mix(BOWL[0]-30, 474, q), GROUND-8
    elif t >= T_PUSH+.2:
        hx, hy = s['hand']
        x, y = hx+10, hy-4
    else:
        return
    p.line([(x-18, y+4), (x+4, y-6)], '#c2701f', 10, caps=True)
    p.ellipse((x+2, y-12, x+12, y-2), '#fafafa', stroke=INK, width=1)


def table(p):
    x0, y0, x1, y1 = TABLE
    p.rect((x0-10, y0, x1+10, y0+12), '#ffffff', stroke='#bdbdbd', width=2)           # tablecloth
    p.poly([(x0-10, y0+12), (x1+10, y0+12), (x1+4, y0+60), (x0-4, y0+60)], '#c62828')
    for lx in (x0+10, x1-10):
        p.line([(lx, y0+60), (lx, y1)], '#5d4037', 7)
    p.ellipse((PLATTER[0]-56, PLATTER[1]-8, PLATTER[0]+56, PLATTER[1]+6), '#eceff1', stroke='#9e9e9e', width=1.5)
    p.ellipse((440, 660, 452, 676), '#fff59d')                                         # candle
    p.line([(446, 660), (446, 640)], '#ffffff', 5)


def knife(p, t, s):
    if t < COLD or t >= T_JUG0:
        return
    hx, hy = s['hand']
    p.line([(hx, hy), (hx+34, hy+6)], '#cfd8dc', 4)
    p.line([(hx-10, hy-2), (hx, hy)], '#5d4037', 6)
    if T_SHARP <= t < T_SHARP+.4:
        p.glow(hx+30, hy+4, 20, '#ffffff', .8)


def backdrop(p):
    p.rect((-20, -400, 720, GROUND), '#a5352f')
    for x in range(-20, 720, 46):
        p.line([(x, 300), (x, GROUND)], '#9c312b', 2)
    p.rect((20, 360, 200, 500), '#1a237e', stroke='#f5f5f5', width=8)                  # snowy window
    for k in range(10):
        p.ellipse((34+k*16, 372+(k*41) % 120, 38+k*16, 376+(k*41) % 120), '#ffffff')
    for k in range(12):
        x = 30+k*60
        p.ellipse((x-5, 330-5, x+5, 330+5), ['#ffeb3b', '#4caf50', '#40c4ff'][k % 3])
    p.rect((-20, GROUND, 720, 980), '#8d6e63')
    for x in range(-20, 720, 70):
        p.line([(x, GROUND), (x-20, 980)], '#7b5e54', 1.2)
    shell(p, 120, 840, 1.2)


CLOSE = (2.6, 312, 470)
CAM = [(COLD, (1.45, 340, 640)), (T_SHARP, (1.7, 320, 610)), (T_CUT1, (1.9, 360, 640)), (T_GRAB1+.3, (1.7, 350, 640)),
       (T_JUG0, (1.8, 320, 580)), (T_LAUNCH, (1.5, 360, 620)), (T_DIVE1, (1.45, 420, 680)), (T_LAND+.2, (1.6, 500, 720)),
       (T_LOOK, (1.9, 520, 740)), (T_PUSH+.2, (1.7, 470, 730)), (T_SHARE, (1.75, 470, 700)), (T_WINK, (1.8, 466, 696)),
       (DURATION, (1.82, 466, 696))]


def clamp_wide(z, c):
    z = max(z, 1.3)
    hw, hh = 270/z, 480/z
    return z, (min(max(c[0], hw), 640-hw), min(max(c[1], hh), 960-hh))


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


def story_frame(t, width=1080, cam=None, shakes=()):
    z, c = clamp_wide(*(cam or camera(t)))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in shakes:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    backdrop(p)
    table(p)
    bowl(p)
    landed = t >= T_LAND and t >= COLD
    if landed:
        tx, ty, ta = turkey_pos(t)
        turkey(p, tx, ty, ta, legs=1 if t >= T_PUSH-.3 else 2)
    dog(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#6d4c41', a=.35)
    draw_actor(im, s, z, off, halo=(165, 53, 47), strength=.7)
    tx, ty, ta = turkey_pos(t)
    if not landed:
        turkey(p, tx, ty, ta)
    if T_JUG0 <= t < T_LAUNCH or (t < COLD):
        for k in range(3):                                                           # steam: hot!
            q = ((t*1.5+k/3) % 1)
            p.ellipse((tx-6+k*8-4, ty-30-40*q-4, tx-6+k*8+4, ty-30-40*q+4), '#ffffff', a=.6*(1-q))
    knife(p, t, s)
    drumstick(p, t, s)
    if t >= COLD:
        impact(im, (BOWL[0], BOWL[1]-30), t, T_LAND, z, off, size=50)
        if T_LAND <= t < T_LAND+.5:                                            # gravy splash
            q = (t-T_LAND)/.5
            for k in range(8):
                a = -math.pi+k*math.pi/7
                x = BOWL[0]+math.cos(a)*70*q
                y = BOWL[1]-30+math.sin(a)*60*q+120*q*q
                p.ellipse((x-5, y-5, x+5, y+5), '#8d4f12', a=1-q)
        impact(im, (s['hip'][0]+40, GROUND-10), t, T_DIVE1, z, off, size=36)
        speed_lines(im, t, T_JUG0, T_LAUNCH, direction=1)
        speed_lines(im, t, T_DIVE0, T_DIVE1+.1, direction=1)
    return im


SHAKES = ((T_SLIDE1, 4.), (T_DIVE1, 12.), (T_LAND, 9.))


def frame(t, width=1080):
    if t < COLD:
        im = story_frame(t, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shakes=((0., 10.),))
    else:
        im = story_frame(t, width, shakes=SHAKES)
    pp = Painter(im)
    if COLD+.04 <= t < 1.8:
        pp.rect((60, 100, 480, 150), BRAND_O, radius=10, a=.92)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(124, 84, [('CATCH IT!!', GOLD)], 0)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('5 MIN EARLIER', WHITE)], 0)]),
    dict(start=T_LAND+.15, end=T_PUSH-.3, hit=T_LAND+.2, lines=[(124, 70, [('...GOOD BOY?!', GOLD)], 0)]),
    dict(start=T_SHARE+.05, end=T_WINK-.05, hit=T_SHARE+.1, lines=[(124, 56, [('MERRY', WHITE)], 0),
                                                                  (196, 76, [('CHRISTMAS.', GOLD)], .05)]),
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


def shing(d=.35):
    t = tt(d)
    return fade(bp(noise(d), 4000, 9000)*np.exp(-t*6)*.8+np.sin(2*np.pi*3200*t)*np.exp(-t*8)*.2, .002, .05)


def squelch(d=.25):
    t = tt(d)
    f = 400-250*t/d
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.5*np.exp(-t*6)+bp(noise(d), 300, 1500)*.3, .005, .05)


def bark(f=520):
    t = tt(.12)
    w = np.sin(2*np.pi*(f+300*np.exp(-t*30))*t)
    return fade(bp(w+.3*noise(.12), 300, 2500)*.6, .005, .03)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0: the turkey is airborne', 'foley')
    add(fx, whoosh(.5, 200, 2000), 0.0, .5, 0, 'turkey whooshes past', 'foley')
    add(fx, voice(.5, 520, 700), .1, .26, 0, 'Stick: panicked yell (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 5 minutes earlier', 'foley')
    add(fx, bell_ring(.9), COLD+.05, .25, .2, 'ta-daa: the golden turkey', 'foley')
    add(fx, shing(), T_SHARP, .5, .2, 'knife sharpening: shing', 'foley')
    add(fx, shing(.25), T_SHARP+.25, .4, .2, None, 'foley')
    add(fx, squelch(), T_SLIDE1, .6, .2, 'first cut: the turkey slides away', 'foley')
    add(fx, voice(.3, 300, 240), T_GRAB1, .2, 0, 'Stick: grunt (wordless)', 'voice')
    add(fx, squelch(.2), T_POP, .7, .2, 'second cut: it squirts up', 'foley')
    tj = T_JUG0
    i = 0
    while tj < T_LAUNCH:
        add(fx, thump(.08, 160, .3), tj, .35, .2*(-1)**i, 'juggling the hot turkey' if i == 0 else None, 'foley')
        tj += .22
        i += 1
    add(fx, voice(.8, 600, 800, vib=40), T_JUG0+.05, .24, 0, 'Stick: hot-hot-hot (wordless)', 'voice')
    add(fx, whoosh(.5, 300, 2500), T_LAUNCH, .5, .2, 'launched', 'foley')
    add(fx, whoosh(.4, 150, 1500), T_DIVE0, .45, 0, 'Stick dives', 'foley')
    add(fx, thump(.4, 55, .8), T_DIVE1, .8, -.1, 'belly flop', 'foley')
    add(fx, thump(.3, 90, .6), T_LAND, .8, .3, 'THUMP: into the dog bowl', 'foley')
    add(fx, bark(), T_LAND+.2, .6, .4, 'dog: delighted bark', 'foley')
    add(fx, bp(noise(.6), 300, 1500)*.4, T_LAND+.3, .4, .4, 'dog munches', 'foley')
    add(fx, voice(.6, 260, 170), 6.5, .22, 0, 'Stick: defeated groan (wordless)', 'voice')
    add(fx, whoosh(.25, 400, 1500), T_PUSH-.3, .3, .3, 'the dog pushes a drumstick over', 'foley')
    add(fx, voice(.4, 360, 520), T_PUSH+.2, .22, 0, 'Stick: touched aww (wordless)', 'voice')
    add(fx, bark(600), T_SHARE+.2, .5, .4, None, 'foley')
    add(fx, bell_ring(.9), T_WINK+.1, .3, 0, 'signature wink: ting', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='dining room room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/124
    chords = [(60, 64, 67), (65, 69, 72), (62, 65, 69), (67, 71, 74)]
    t0, b = COLD, 0
    while t0 < T_LAND-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .32, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_LAND-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .1, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_PUSH), T_PUSH, .3, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: festive plucks that stop at the landing; warm '
                       'chord when the dog shares', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261228)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
