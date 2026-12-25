"""Parable, Part 2 of "the_box": "BIGGER = BETTER?!" — Bigger isn't always better.

Frame 0 (cold open): close-up — a GIANT gift box slams down over Stick; next to him the dog is blissful in a tiny box.
Cut to "THE NEXT DAY": having learned the dog loves boxes, Stick shoves in a box taller than himself (speed lines),
it thuds into place, "XXL" pops. Dog's-eye view: the box towers over the dog. The dog sniffs it... trots to the
TINY box the bow came in and squeezes in ("...THAT ONE?!"). Stick lifts the giant box to show it off — it slams down
over him. His head pops out of the top. Both in their boxes, both happy. "BIGGER ISN'T BETTER."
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
BRAND_Y, BRAND_O = '#ffc531', '#ff7a45'

COLD = 1.0
T_PUSH1 = 2.6
T_XXL = 2.7
T_TADA = 3.0
T_DOGEYE0, T_DOGEYE1 = 3.4, 4.3
T_SNIFF = 4.4
T_TROT0, T_TROT1 = 4.65, 5.05
T_HOPIN = 5.2
T_LIFT0, T_LIFT1 = 6.1, 6.55
T_SLAM = 6.75
S_COLD = 6.8
T_POP = 7.3
T_MORAL = 7.85
T_END = 9.15
DURATION = 10.1

BOX_W, BOX_H = 200, 230
BOX_HOME = 236                      # centre x of the giant box once it is placed
TINY = (374, GROUND)                # tiny bow box (centre bottom)
DOG_SIT = (430, GROUND)

H = (140, 672)
FEET = ((128, GROUND), (152, GROUND))
IN_H = (190, 672)
IN_FEET = ((178, GROUND), (202, GROUND))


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


# ================================================================ the giant box

def box_state(t):
    """(centre x, bottom y, over_stick)."""
    if t < COLD:
        return box_state(S_COLD+t*.2)
    if t < T_PUSH1:
        q = ease((t-COLD)/(T_PUSH1-COLD))
        return mix(-60, BOX_HOME, q), GROUND, False
    if t < T_LIFT0:
        return BOX_HOME, GROUND, False
    if t < T_LIFT1:
        q = ease((t-T_LIFT0)/(T_LIFT1-T_LIFT0))
        return mix(BOX_HOME, IN_H[0], q), GROUND-170*q, False
    if t < T_SLAM:
        q = (t-T_LIFT1)/(T_SLAM-T_LIFT1)
        return IN_H[0], GROUND-170*(1-q*q), False
    return IN_H[0], GROUND, True


def giant_box(p, t, front=True):
    cx, by, over = box_state(t)
    x0, x1, y0 = cx-BOX_W/2, cx+BOX_W/2, by-BOX_H
    if not front:
        p.rect((x0, y0, x1, by), '#a47c48')                                         # inside back wall
        return
    if over:                                                                          # open top: flaps
        p.poly([(x0, y0), (x0-36, y0-30), (x0+10, y0-34), (x0+30, y0)], '#d7b27a', stroke='#8d6e40', width=1.5)
        p.poly([(x1, y0), (x1+36, y0-30), (x1-10, y0-34), (x1-30, y0)], '#d7b27a', stroke='#8d6e40', width=1.5)
    p.rect((x0, y0, x1, by+12 if over else by), '#c8a06a', stroke='#8d6e40', width=2.5)
    p.line([(x0+16, y0+60), (x1-16, y0+60)], '#a8844e', 1.5)
    world_text(p, (cx, y0+130), 'XXL', 40, (139, 94, 52, 255))
    if not over:                                                                      # the bow on top
        p.rect((cx-8, y0, cx+8, by), '#e53935')
        p.ellipse((cx-34, y0-26, cx-2, y0+2), '#e53935', stroke=INK, width=1.5)
        p.ellipse((cx+2, y0-26, cx+34, y0+2), '#e53935', stroke=INK, width=1.5)


def tiny_box(p):
    x, y = TINY
    p.rect((x-26, y-30, x+26, y), '#e53935', stroke=INK, width=1.5)
    p.rect((x-4, y-30, x+4, y), '#ffd600')


# ================================================================ dog

def dog_state(t):
    if t < COLD or t >= T_HOPIN:
        return TINY[0], TINY[1]-24, 'box'
    if t < T_TROT0:
        return DOG_SIT[0], DOG_SIT[1], 'sit'
    if t < T_TROT1:
        q = ease((t-T_TROT0)/(T_TROT1-T_TROT0))
        return mix(DOG_SIT[0], TINY[0]+60, q), GROUND, 'sit'
    q = (t-T_TROT1)/(T_HOPIN-T_TROT1)
    return mix(TINY[0]+60, TINY[0], q), mix(GROUND, TINY[1]-24, q)-60*math.sin(math.pi*q), 'jump'


def heart(p, x, y, r, a):
    p.ellipse((x-r, y-r, x, y), '#e53935', a=a)
    p.ellipse((x, y-r, x+r, y), '#e53935', a=a)
    p.poly([(x-r, y-r*.4), (x+r, y-r*.4), (x, y+r)], '#e53935', a=a)


def dog(p, t):
    x, y, mode = dog_state(t)
    C, D = '#c58b4a', '#8d5a2b'
    if mode == 'box':
        hx, hy = x, y-22
        bob = 3*math.sin(t*6)
        p.ellipse((hx-22, hy-20+bob, hx+22, hy+20+bob), C, stroke=INK, width=1.5)
        p.ellipse((hx-26, hy-14+bob, hx-12, hy+10+bob), D)
        p.ellipse((hx+12, hy-14+bob, hx+26, hy+10+bob), D)
        p.ellipse((hx-28, hy-6+bob, hx-8, hy+10+bob), '#e8c18f', stroke=INK, width=1)
        p.ellipse((hx-30, hy-2+bob, hx-22, hy+4+bob), INK)
        for ex in (-6, 8):
            p.line([(hx+ex-4, hy-6+bob), (hx+ex, hy-9+bob), (hx+ex+4, hy-6+bob)], INK, 2)
        for px in (-12, 12):
            p.ellipse((hx+px-7, TINY[1]-36, hx+px+7, TINY[1]-26), C, stroke=INK, width=1)
        p.line([(hx+22, TINY[1]-30), (hx+40, TINY[1]-52+8*math.sin(t*16))], D, 5)      # tail sticks out
        for k in range(2):
            q = ((t*.8+k*.5) % 1)
            heart(p, hx-10+k*24, hy-40-40*q, 6, 1-q)
        return
    wag = 18*math.sin(t*16)
    by = y-30
    p.line([(x+26, by-4), (x+44, by-22+wag*.4)], D, 5)
    p.ellipse((x-30, by-18, x+30, by+14), C, stroke=INK, width=1.5)
    for lx in (-20, 20):
        p.line([(x+lx, by+10), (x+lx, y-2 if mode != 'jump' else by+26)], D, 6)
    look_up = T_DOGEYE0 <= t < T_SNIFF
    hx, hy = x-32, by-24-(6 if look_up else 0)
    p.ellipse((hx-20, hy-18, hx+20, hy+18), C, stroke=INK, width=1.5)
    p.ellipse((hx-6, hy-14, hx+8, hy+12), D)
    p.ellipse((hx-30, hy-2-(6 if look_up else 0), hx-10, hy+14-(6 if look_up else 0)), '#e8c18f', stroke=INK, width=1)
    p.ellipse((hx-34, hy+2-(6 if look_up else 0), hx-26, hy+8-(6 if look_up else 0)), INK)
    p.ellipse((hx-10, hy-10, hx-4, hy-4), INK)


# ================================================================ Stick

def keys():
    k = [(0., KF(IN_H, -94, (150, 560), (230, 560), IN_FEET, 8)),
         (COLD-.001, KF(IN_H, -94, (150, 560), (230, 560), IN_FEET, 8))]
    for i in range(6):                                                                 # shoves the giant box in
        q = i/5
        bx = mix(-60, BOX_HOME, ease(q))-BOX_W/2
        hip = (bx-30, 682)
        sp = 14 if i % 2 else -14
        k.append((mix(COLD, T_PUSH1, q), KF(hip, -60, (bx+4, 660), (bx, 680),
                                             ((hip[0]-36+sp, GROUND), (hip[0]-12-sp, GROUND)), -6)))
    k += [
        (T_PUSH1+.2, KF((176, 672), -88, (196, 650), (186, 660), ((164, GROUND), (188, GROUND)), 0)),
        (T_TADA, KF(H, -94, (100, 520), (190, 520), FEET, 8)),                         # ta-daa
        (T_SNIFF, KF(H, -92, (110, 560), (180, 560), FEET, 4)),
        (T_HOPIN+.1, KF(H, -96, (100, 520), (184, 520), FEET, 10)),                    # ...that one?!
        (T_LIFT0-.2, KF(H, -88, (176, 640), (170, 650), FEET, -4)),
        (T_LIFT0, KF(H, -84, (196, 620), (186, 630), FEET, -6)),
        (T_LIFT1, KF(H, -96, (150, 470), (130, 470), FEET, -12)),                      # lifts it overhead
        (T_SLAM, KF(IN_H, -92, (230, 600), (150, 600), IN_FEET, 6)),
        (T_POP, KF(IN_H, -92, (240, 560), (140, 560), IN_FEET, 4)),                       # head pops out
        (T_END, KF(IN_H, -92, (236, 580), (144, 580), IN_FEET, 0)),
        (DURATION, KF(IN_H, -92, (236, 582), (144, 582), IN_FEET, 0)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (COLD, 'angry'), (T_PUSH1+.2, 'happy'), (T_TADA, 'grin'), (T_SNIFF, 'happy'),
        (T_HOPIN, 'shock'), (T_LIFT0, 'smug'), (T_LIFT1, 'shock'), (T_POP, 'tired'), (T_MORAL, 'happy')]
LOOK = [(0, (0, -1)), (COLD, (1, 0)), (T_TADA, (1, -.2)), (T_SNIFF, (1, .5)), (T_HOPIN, (1, .4)), (T_LIFT1, (0, -1)),
        (T_POP, (1, .3))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = squash(s, T_PUSH1, t, amount=.15)
    s = stretch(s, T_TADA, t, amount=.12)
    s = stretch(s, T_HOPIN+.1, t, amount=.15)
    s = squash(s, T_SLAM, t, amount=.25)
    s = stretch(s, T_POP, t, amount=.15)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ set & camera

def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#2e7d5b')
    for x in range(-20, 560, 46):
        p.line([(x, 300), (x, GROUND)], '#2a7353', 2)
    for k in range(9):
        x = 30+k*60
        p.ellipse((x-5, 330-5, x+5, 330+5), ['#ffeb3b', '#ff5252', '#40c4ff'][k % 3])
    p.rect((400, 500, 500, 580), '#fff8e1', stroke='#8d6e63', width=4)                  # wall photo: Part 1
    world_text(p, (450, 525), 'PART 1', 11, (120, 90, 60, 255))
    p.rect((425, 538, 475, 570), '#c8a06a', stroke='#8d6e40', width=1)
    p.rect((-20, GROUND, 560, 980), '#a1887f')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#8d6e63', 1.2)
    shell(p, 60, 840, 1.2)


CLOSE = (1.75, 252, 612)
DOGEYE = (2.1, 320, 730)
CAM = [(COLD, (1.45, 220, 640)), (T_PUSH1, (1.5, 260, 630)), (T_XXL+.1, (1.9, 280, 640)), (T_TADA, (1.5, 290, 630)),
       (T_DOGEYE0-.05, (1.5, 290, 630)), (T_DOGEYE0, DOGEYE), (T_DOGEYE1, (2.2, 320, 736)), (T_DOGEYE1+.01, (1.5, 360, 650)),
       (T_HOPIN, (1.6, 380, 660)), (T_LIFT0, (1.5, 300, 630)), (T_SLAM, (1.6, 280, 640)), (T_POP, (1.8, 256, 612)),
       (8.25, (1.8, 256, 612)), (8.4, (2.8, 374, 770)), (8.85, (2.8, 374, 770)), (9.0, (1.8, 256, 612)), (DURATION, (1.85, 256, 612))]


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
    over = box_state(t)[2]
    tiny_box(p)
    if dog_state(t)[2] == 'box':
        dog(p, t)
    else:
        dog(p, t) if t < T_DOGEYE0 or t >= T_DOGEYE1 else None
    if over:
        giant_box(p, t, front=False)
        draw_actor(im, s, z, off, halo=(46, 125, 91), strength=.7)
        giant_box(p, t)
        world_text(p, (s['head'][0], s['head'][1]-80), '', 1)
    else:
        p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#7b5e54', a=.35)
        draw_actor(im, s, z, off, halo=(46, 125, 91), strength=.7)
        giant_box(p, t)
    if T_DOGEYE0 <= t < T_DOGEYE1 and dog_state(t)[2] != 'box':                       # dog in the foreground
        dog(p, t)
    if T_XXL <= t < T_XXL+.5 and t >= COLD:                                             # XXL pop
        q = (t-T_XXL)/.5
        cx, by, _ = box_state(t)
        world_text(p, (cx+80, by-BOX_H-40-30*q), 'XXL!', 22+14*math.sin(math.pi*min(1, q*2)),
                   (255, 197, 49, round(255*(1-q))))
    if t >= COLD:
        impact(im, (BOX_HOME-BOX_W/2, 700), t, T_PUSH1, z, off, size=40)
        impact(im, (IN_H[0]+110, GROUND-30), t, T_SLAM, z, off, size=50)
        impact(im, (TINY[0]+40, TINY[1]-50), t, T_HOPIN, z, off, size=18)
        speed_lines(im, t, COLD, T_PUSH1, direction=1)
    if t < 1.4:                                                                          # foreground ribbon
        p2 = Painter(im)
        p2.ellipse((-40, 860, 40, 940), '#e53935', stroke=INK, width=2)
        p2.ellipse((20, 880, 90, 950), '#e53935', stroke=INK, width=2)
    return im


SHAKES = ((T_PUSH1, 8.), (T_SLAM, 14.), (T_HOPIN, 4.))


def frame(t, width=1080):
    if t < COLD:
        im = story_frame(t, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shakes=((S_COLD-.05, 12.),))
    else:
        im = story_frame(t, width, shakes=SHAKES)
    pp = Painter(im)
    if COLD+.04 <= t < 1.8:
        pp.rect((60, 100, 480, 150), BRAND_O, radius=10, a=.92)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(124, 60, [('BIGGER =', WHITE)], 0),
                                                 (196, 76, [('BETTER?!', GOLD)], .05)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('THAT MORNING', WHITE)], 0)]),
    dict(start=T_HOPIN+.1, end=T_LIFT0, hit=T_HOPIN+.15, lines=[(124, 70, [('...THAT ONE?!', GOLD)], 0)]),
    dict(start=T_MORAL, end=DURATION+1, hit=T_MORAL+.05, lines=[(124, 52, [("BIGGER ISN'T", WHITE)], 0),
                                                                (196, 70, [('BETTER.', GOLD)], .05)]),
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


def scrape(d):
    t = tt(d)
    return fade(bp(noise(d), 200, 1200)*(.6+.4*np.sin(2*np.pi*5*t))*.6, .05, .1)


def bark(f=520):
    t = tt(.12)
    w = np.sin(2*np.pi*(f+300*np.exp(-t*30))*t)
    return fade(bp(w+.3*noise(.12), 300, 2500)*.6, .005, .03)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.45, 50, .8), 0.0, .8, 0, 'hook sting on frame 0: the giant box slams down', 'foley')
    add(fx, voice(.4, 480, 620), .1, .24, 0, 'Stick: muffled yelp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: the next day', 'foley')
    add(fx, scrape(T_PUSH1-COLD), COLD, .5, -.2, 'cardboard scraping across the floor', 'foley')
    add(fx, voice(.8, 240, 300, vib=20), COLD+.2, .22, 0, 'Stick: straining grunt (wordless)', 'voice')
    add(fx, thump(.35, 70, .7), T_PUSH1, .8, 0, 'THUD: in place', 'foley')
    add(fx, click_metal(.05, 3200), T_XXL, .45, .3, 'XXL pop', 'foley')
    add(fx, bell_ring(.9), T_TADA, .3, 0, 'ta-daa', 'foley')
    add(fx, bark(), T_DOGEYE0+.2, .5, .4, 'dog: unsure woof', 'foley')
    add(fx, bp(noise(.3), 1500, 4000)*.3, T_SNIFF, .3, .3, 'dog sniffs', 'foley')
    add(fx, whoosh(.25, 400, 2000), T_TROT1, .4, .4, 'dog hops', 'foley')
    add(fx, thump(.15, 140, .4), T_HOPIN, .5, .4, 'squeezes into the tiny box', 'foley')
    add(fx, voice(.4, 480, 640), T_HOPIN+.1, .24, 0, 'Stick: what?! (wordless)', 'voice')
    add(fx, voice(.5, 260, 320), T_LIFT0, .22, 0, 'Stick: heave (wordless)', 'voice')
    add(fx, whoosh(.3, 200, 1500), T_LIFT1, .45, 0, 'the box drops', 'foley')
    add(fx, thump(.45, 50, .8), T_SLAM, .9, 0, 'SLAM: over Stick', 'foley')
    add(fx, bp(noise(.25), 800, 3000)*.4, T_POP-.1, .4, 0, 'pops out through the flaps', 'foley')
    add(fx, voice(.5, 360, 480), T_POP+.2, .22, 0, 'Stick: content sigh (wordless)', 'voice')
    add(fx, bark(600), T_MORAL+.2, .4, .4, None, 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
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
    while t0 < T_SLAM-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .3, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_SLAM-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .1, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_POP), T_POP, .28, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: the_box theme again (Part 2), stops at the slam; '
                       'warm chord when both sit in their boxes', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261231)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
