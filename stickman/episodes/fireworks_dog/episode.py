"""Mini-game, New Year: "WHERE'S BISCUIT?!" (shared pain: fireworks scare your dog). Biscuit wins.

Frame 0: Stick (face whole, panic) with a flashlight, a big firework bursting in the window right next to him; question
+ 3-2-1 timer. The dark room is full of brown decoys (a cushion, a teddy bear, a scarf). Honest answer: a tail tip and an
ear stick out of the laundry basket. TIME'S UP — red ring. Twist: Stick lifts the laundry — Biscuit isn't scared at all:
earmuffs on, popcorn, smug. A new BOOM — Stick shrieks and jumps into the basket next to him. BISCUIT WON AGAIN.
Signature ending: stage.cap_fix + stick_logo, then Biscuit's wink.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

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

T_CUT = .6
T_UP = 3.0
T_ANS = 3.3
T_WALK = 4.7
T_LIFT = 5.5
T_BOOM = 6.2
T_JUMP = 6.45
T_WON = 6.9
T_END = 7.9
T_BWINK = 8.65
DURATION = 9.5

BASKET = (150, GROUND)              # centre-bottom of the laundry basket
WINDOW = (300, 360, 470, 500)
H = (380, 672)
FEET = ((368, GROUND), (392, GROUND))
BOOMS = [(-.08, (400, 420), '#fff176'), (1.4, (430, 440), '#e53935'), (2.4, (330, 420), '#40c4ff'),
         (T_BOOM, (400, 420), '#ffeb3b')]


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


def world_text(p, xy, text, size, fill=(40, 40, 46, 255), stroke=0):
    sw = round(stroke*p.scale*p.zoom)
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale*p.zoom))), anchor='mm', fill=fill,
             stroke_width=sw, stroke_fill=(35, 35, 43, fill[3]) if sw else None)


# ================================================================ Stick

IN_H = (126, 792)
IN_FEET = ((116, GROUND), (138, GROUND))


def keys():
    k = [(0., KF((384, 660), -104, (350, 526), (412, 520), ((372, GROUND-16), (396, GROUND-16)), 12, -1)),   # jumps, hands to head
         (.3, KF((384, 676), -96, (300, 620), (430, 620), FEET, 6, -1)),
         (T_CUT, KF(H, -92, (300, 640), (420, 640), FEET, 0, -1)),                      # sweeps the flashlight
         (1.4, KF((370, 672), -102, (290, 600), (420, 620), ((358, GROUND), (382, GROUND)), 12, -1)),
         (2.2, KF((360, 672), -88, (270, 690), (410, 640), ((348, GROUND), (372, GROUND)), -6, -1)),
         (T_UP, KF(H, -96, (330, 560), (430, 560), FEET, 8, -1)),                       # shrug
         (T_WALK, KF(H, -92, (320, 640), (420, 650), FEET, 0, -1)),
         (T_LIFT-.3, KF((250, 672), -92, (210, 640), (300, 650), ((238, GROUND), (262, GROUND)), 0, -1)),
         (T_LIFT, KF((236, 690), -70, (170, 690), (200, 700), ((224, GROUND), (250, GROUND)), 4, -1)),   # lifts the laundry
         (T_LIFT+.3, KF((240, 676), -96, (190, 600), (290, 620), ((228, GROUND), (252, GROUND)), 6, -1)),
         (T_BOOM, KF((240, 676), -96, (192, 600), (290, 620), ((228, GROUND), (252, GROUND)), 6, -1)),
         (T_BOOM+.12, KF((236, 650), -100, (180, 500), (290, 500), ((224, GROUND-20), (250, GROUND-20)), 12, -1)),  # EEK
         (T_JUMP, KF((190, 700), -96, (150, 600), (230, 600), ((180, GROUND-60), (204, GROUND-50)), 10, -1)),
         (T_JUMP+.25, KF(IN_H, -96, (96, 700), (156, 700), IN_FEET, 8, -1)),            # in the basket
         (DURATION, KF(IN_H, -96, (96, 702), (156, 702), IN_FEET, 8, -1))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'panic'), (1.25, 'determined'), (T_UP, 'sad'), (T_ANS+.3, 'shock'), (T_WALK, 'determined'),
        (T_LIFT+.1, 'shock'), (T_BOOM, 'panic'), (T_JUMP+.3, 'cry')]
LOOK = [(0, (1, -.6)), (T_CUT, (-1, .3)), (T_UP, (0, -1)), (T_LIFT, (-1, .6)), (T_BOOM, (1, -.8)), (T_JUMP+.3, (1, 0))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), -1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, 0.05, t, amount=.16)
    s = squash(s, T_LIFT, t, amount=.14)
    s = stretch(s, T_BOOM+.1, t, amount=.2)
    s = squash(s, T_JUMP+.25, t, amount=.14)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ room

def boom_light(t):
    best = 0.
    for at, _, _ in BOOMS:
        if max(at, 0) <= t < at+.5:
            best = max(best, 1-(t-at)/.5)
    return best


def room(p, t):
    p.rect((-20, -400, 560, GROUND), '#1f2a48')
    for x in range(-20, 560, 40):
        p.line([(x, 300), (x, GROUND)], '#1c2642', 1.5)
    x0, y0, x1, y1 = WINDOW
    p.rect((x0, y0, x1, y1), '#060b24', stroke='#cfd8dc', width=6)
    for at, (fx, fy), col in BOOMS:
        if at <= t < at+.9:
            q = (t-at)/.9
            big = at < .5
            for k in range(14):
                a = k*.45
                r = (40+110*min(1., q*3)) if big else (70*q if at != T_BOOM else 90*q)
                p.line([(fx, fy), (fx+r*math.cos(a), fy+r*math.sin(a))], col, 8 if big else 4, a=(1-q*.6) if big else 1-q)
            p.ellipse((fx-14, fy-14, fx+14, fy+14) if big else (fx-8, fy-8, fx+8, fy+8), '#ffffff', a=1-q*.5)
    p.line([((x0+x1)/2, y0), ((x0+x1)/2, y1)], '#cfd8dc', 4)
    p.rect((-20, GROUND, 560, 980), '#3e2f2a')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#35281f', 1.2)
    p.rect((240, 640, 520, 780), '#37474f', stroke='#263238', width=2, radius=14)           # couch
    p.rect((228, 700, 532, 810), '#2f3d44', stroke='#263238', width=2, radius=12)
    p.ellipse((300, 670, 360, 712), '#8d6e63', stroke='#5d4037', width=1.5)                 # decoy: brown cushion
    p.line([(470, 706), (480, 760), (472, 800)], '#8d6e63', 9)                              # decoy: brown scarf, tail-like
    tx, ty = 450, GROUND                                                                     # decoy: teddy bear
    p.ellipse((tx-18, ty-36, tx+18, ty), '#8d6e63', stroke='#5d4037', width=1.2)
    p.ellipse((tx-14, ty-62, tx+14, ty-34), '#8d6e63', stroke='#5d4037', width=1.2)
    for ex in (-10, 10):
        p.ellipse((tx+ex-6, ty-68, tx+ex+6, ty-56), '#8d6e63', stroke='#5d4037', width=1)
    shell(p, 300, GROUND+26, 1.3)


def basket(p, t, front=True):
    x, y = BASKET
    if not front:
        p.rect((x-52, y-80, x+52, y), '#a1887f', stroke='#6d4c41', width=2, radius=6)
        return
    lifted = t >= T_LIFT
    cols = ('#90caf9', '#f48fb1', '#fff59d', '#a5d6a7')
    if not lifted:                                                                          # laundry on top
        for k, col in enumerate(cols):
            p.ellipse((x-48+k*22, y-96, x-12+k*22, y-68), col, stroke='#546e7a', width=1)
        p.line([(x+46, y-84), (x+62, y-104+4*math.sin(t*6))], '#8d5a2b', 6)                # honest clue: tail tip
        p.ellipse((x-44, y-100, x-18, y-70), '#8d5a2b', stroke=INK, width=1)               # honest clue: ear
    elif t < T_LIFT+.4:                                                                     # laundry flies up
        q = (t-T_LIFT)/.4
        for k, col in enumerate(cols):
            cx, cy = x-30+k*22+(k-1.5)*40*q, y-82-160*q+200*q*q
            p.ellipse((cx-18, cy-14, cx+18, cy+14), col, stroke='#546e7a', width=1)
    p.rect((x-52, y-70, x+52, y), '#bcaaa4', stroke='#6d4c41', width=2, radius=6)
    for k in range(5):
        p.line([(x-44+k*22, y-66), (x-44+k*22, y-4)], '#8d6e63', 1.5)


def biscuit(p, t):
    if t < T_LIFT:
        return
    x, y = BASKET
    s = 1.2
    mood = 'wink' if t >= T_BWINK else 'smug'
    draw_dog(p, x+34, y-72, t, mode='peek', look=-1, mood=mood, scale=s)
    hx, hy = x+34, y-72-26*s
    p.d.arc([*p.p((hx-22, hy-26)), *p.p((hx+22, hy+10))], 180, 360, fill=(229, 57, 53), width=max(1, round(4*p.scale*p.zoom)))
    for ex in (-22, 22):                                                                     # earmuffs
        p.ellipse((hx+ex-8, hy-8, hx+ex+8, hy+8), '#e53935', stroke=INK, width=1.2)
    px, py = hx+30, hy+22                                                                    # popcorn bucket
    p.poly([(px-10, py-12), (px+10, py-12), (px+7, py+10), (px-7, py+10)], '#ffffff', stroke=INK, width=1)
    for k in range(3):
        p.ellipse((px-9+k*6, py-18, px-3+k*6, py-12), '#fff3c4')


def flashlight(p, s, t):
    if t >= T_LIFT or t < .3:
        return
    hx, hy = s['hand']
    f = s['facing']
    tip = (hx+16*f, hy-4)
    p.line([(hx, hy), tip], '#455a64', 6)
    ang = math.radians(205+12*math.sin(t*2.2)) if f < 0 else math.radians(30)
    L = 220
    a1, a2 = ang-.18, ang+.18
    p.poly([tip, (tip[0]+L*math.cos(a1), tip[1]+L*math.sin(a1)+80), (tip[0]+L*math.cos(a2), tip[1]+L*math.sin(a2)+120)],
           '#fff59d', a=.22)


# ================================================================ overlays

def timer(im, t):
    if t >= T_UP:
        return
    p = Painter(im)
    n = 3-int(t)
    x, y, r = 455, 262, 44
    q = t % 1
    p.ellipse((x-r, y-r, x+r, y+r), '#ffffff', stroke=INK, width=4)
    pts = [(x, y)]+[(x+(r-6)*math.sin(2*math.pi*a/40), y-(r-6)*math.cos(2*math.pi*a/40)) for a in range(int(40*q)+1)]
    if len(pts) > 2:
        p.poly(pts, '#ffcdd2')
    pop = 1+.25*max(0, 1-q/.15)
    p.d.text(p.p((x, y+2)), str(n), font=font(round(46*pop*p.scale)), anchor='mm', fill=(229, 57, 53, 255))


def ring(im, t, z, off):
    if not T_ANS <= t < T_WALK+.3:
        return
    k = im.width/540
    x, y = ((BASKET[0]+10)*z+off[0])*k, ((BASKET[1]-70)*z+off[1])*k
    r = (62+5*math.sin(t*12))*z*k
    ImageDraw.Draw(im, 'RGBA').ellipse((x-r, y-r, x+r, y+r), outline=(229, 57, 53, 255), width=max(4, round(6*k)))


# ================================================================ camera & frames

WIDE = (1.3, 270, 640)
CAM = [(0., (2.6, 380, 500)), (T_CUT-.02, (2.65, 380, 500)), (T_CUT, WIDE), (T_UP, WIDE),
       (T_ANS+.2, (2.4, BASKET[0]+10, BASKET[1]-80)), (T_WALK-.1, (2.45, BASKET[0]+10, BASKET[1]-80)),
       (T_WALK, (1.45, 250, 640)), (T_LIFT+.1, (1.8, 200, 690)), (T_LIFT+.25, (2.7, BASKET[0]+40, BASKET[1]-110)), (T_BOOM-.05, (2.7, BASKET[0]+40, BASKET[1]-110)), (T_BOOM, (1.8, 200, 690)), (T_JUMP, (1.5, 220, 650)),
       (T_END, (1.6, 200, 670)), (T_BWINK-.02, (1.6, 200, 670)), (T_BWINK, (2.6, BASKET[0]+44, BASKET[1]-110)),
       (DURATION, (2.65, BASKET[0]+44, BASKET[1]-110))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 10.), (1.4, 4.), (2.4, 4.), (T_UP, 6.), (T_LIFT, 5.), (T_BOOM, 14.), (T_JUMP+.25, 8.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    room(p, t)
    basket(p, t, front=False)
    biscuit(p, t)
    in_basket = t >= T_JUMP+.1
    if not in_basket:
        basket(p, t)
    draw_actor(im, s, z, off, halo=(90, 100, 140), strength=.9)
    if in_basket:
        basket(p, t)
    flashlight(p, s, t)
    light = boom_light(t)
    if light > 0:
        Painter(im).rect((-20, -20, 560, 980), '#fff8e1', a=.22*light)
    ring(im, t, z, off)
    if T_BOOM <= t < T_BOOM+.7:
        q = (t-T_BOOM)/.7
        world_text(p, (300, 540-16*q), 'BOOM!', 34*(1+.5*max(0., 1-q*5)), (255, 197, 49, round(255*min(1, (1-q)*3))),
                   stroke=3)
    impact(im, (300, 470), t, 0., z, off, size=34)
    impact(im, (BASKET[0], BASKET[1]-60), t, T_JUMP+.25, z, off, size=30)
    speed_lines(im, t, T_BOOM+.1, T_JUMP+.2, direction=-1)
    timer(im, t)
    if T_ANS <= t < T_ANS+.2:
        Painter(im).rect((-20, -20, 560, 980), '#ffffff', a=.5*(1-(t-T_ANS)/.2))
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=T_UP, hit=.05, lines=[(110, 54, [("WHERE'S ", WHITE), ('BISCUIT?!', GOLD)], 0)]),
    dict(start=T_UP, end=T_ANS+.3, hit=T_UP+.05, lines=[(124, 70, [("TIME'S UP!", GOLD)], 0)]),
    dict(start=T_ANS+.35, end=T_WALK, hit=T_ANS+.4, lines=[(124, 80, [('HERE!', GOLD)], 0)]),
    dict(start=T_WON, end=DURATION+1, hit=T_WON+.05, lines=[(790, 56, [('BISCUIT', GOLD)], 0),
                                                          (856, 62, [('WON AGAIN.', WHITE)], .05)]),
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


def tick():
    t = tt(.06)
    return fade(np.sin(2*np.pi*2000*t)*np.exp(-t*60)*.7, .001, .02)


def buzzer(d=.45):
    t = tt(d)
    return fade(np.sign(np.sin(2*np.pi*140*t))*.35, .01, .05)


def boom(d=.8):
    return fade(lp(noise(d), 900)*np.exp(-tt(d)*5)*.9, .002, .1)


def crackle(d=.6):
    return fade(bp(noise(d), 2500, 8000)*(np.random.default_rng(3).random(int(d*S.SR)) > .97)*1.5, .002, .1)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, boom(), 0.0, .9, .4, 'hook hit on frame 0: firework BOOM', 'foley')
    add(fx, fade(bp(noise(.05), 2000, 6000)*1.2, .001, .02), 0.0, .7, .4, 'firework crack (audible on phones)', 'foley')
    add(fx, crackle(), .15, .4, .4, None, 'foley')
    add(fx, voice(.4, 600, 760, vib=30), .05, .26, -.2, 'Stick: panicked yelp (wordless)', 'voice')
    for k in range(3):
        add(fx, tick(), k*1.0, .8, .3, 'timer tick 3-2-1' if k == 0 else None, 'foley')
        for j in range(1, 4):
            add(fx, tick(), k*1.0+j*.25, .3, .3)
    add(fx, boom(.6), 1.4, .5, .5, 'distant fireworks', 'foley')
    add(fx, boom(.6), 2.4, .5, .3, None, 'foley')
    add(fx, buzzer(), T_UP, .38, 0, "TIME'S UP buzzer", 'foley')
    add(fx, whoosh(.25, 300, 2000), T_ANS, .35, 0, 'zoom to the answer', 'foley')
    add(fx, bell_ring(.9), T_ANS+.35, .35, 0, 'answer ding: HERE!', 'foley')
    add(fx, whoosh(.3, 400, 1800), T_LIFT, .3, -.3, 'lifts the laundry', 'foley')
    add(fx, clunk(.1, 300), T_LIFT+.2, .3, -.3, 'popcorn crunch', 'foley')
    add(fx, boom(1.0), T_BOOM, .95, .4, 'BIG BOOM', 'foley')
    add(fx, voice(.4, 800, 1000, vib=40), T_BOOM+.05, .3, 0, 'Stick: EEK (wordless)', 'voice')
    add(fx, thump(.25, 90, .5), T_JUMP+.25, .55, -.3, 'jumps into the basket', 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    add(fx, bell_ring(.9, 2400), T_BWINK, .3, -.3, 'Biscuit winks', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='night room tone, fireworks outside', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    t = 0.
    while t < T_UP-.05:                                                                # tense pulse under the timer
        add(mus, pluck(midi(45 if int(t*4) % 2 else 52), .3, .8), t, .2, 0)
        t += .25
    t = T_UP
    while t < T_LIFT-.05:                                                              # suspense on the answer
        add(mus, pluck(midi([52, 55][int(t*2) % 2]), .4, .6), t, .18, 0)
        t += .5
    t = T_LIFT
    while t < DURATION-.3:                                                             # smug cosy bounce
        add(mus, pluck(midi([72, 76, 79, 76][int((t-T_LIFT)*4) % 4]), .25, 1.), t, .1, .2)
        t += .25
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: tense pulse under the timer, then a smug cosy '
                       'bounce for Biscuit in earmuffs', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261237)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
