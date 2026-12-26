"""Mini-game: "FIND THE DOG in 3 seconds".

Frame 0: big question + a 3-2-1 timer over a living room full of brown things (cushions, a teddy bear, boxes, a bag).
The dog is curled up on the sofa looking like one more cushion — one dark ear, a black nose, a tail tip (honestly
findable on a phone). Stick searches with a magnifying glass in all the wrong places. TIME'S UP! — the answer: zoom
on the "cushion", red circle, the dog opens one eye. Twist: Stick plops down on the sofa... right on the dog. Both jump.
"DID YOU FIND IT?" Signature ending: stage.cap_fix + stick_logo.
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


FPS = 60
GROUND = 816
INK = '#23232b'
BRAND_Y, BRAND_O = '#ffc531', '#ff7a45'

T_UP = 3.0
T_ANS = 3.35
T_SIT0, T_SIT1 = 5.3, 5.85
T_JUMP = 5.95
T_ASK = 6.6
T_END = 7.9
DURATION = 8.8

SOFA = (190, 650, 520, 790)
DOG = (404, 676)                    # the curled dog on the sofa
CUSHIONS = [(232, 680, '#a1887f'), (300, 684, '#8d6e63'), (356, 672, '#a1887f'), (462, 682, '#8d6e63')]

H = (130, 672)
FEET = ((118, GROUND), (142, GROUND))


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


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -84, (188, 600), (148, 640), FEET, -8)),                          # magnifier at the floor
         (.8, KF((138, 672), -80, (188, 560), (156, 640), ((126, GROUND), (150, GROUND)), -4)),
         (1.5, KF((134, 672), -100, (98, 520), (118, 640), ((122, GROUND), (146, GROUND)), 10, -1)),   # looks up, wrong way
         (2.3, KF((142, 672), -84, (198, 640), (156, 650), ((130, GROUND), (154, GROUND)), -10)),
         (T_UP, KF(H, -96, (98, 560), (168, 560), FEET, 8)),                          # time's up: shrug
         (T_ANS+.4, KF(H, -92, (158, 600), (118, 640), FEET, 0)),
         (4.9, KF(H, -92, (158, 600), (118, 640), FEET, 0)),
         (T_SIT0, KF((170, 672), -90, (200, 640), (150, 650), ((158, GROUND), (182, GROUND)), 0)),
         (5.55, KF((270, 672), -90, (300, 640), (250, 650), ((256, GROUND), (284, GROUND)), 0)),
         (T_SIT1-.1, KF((380, 672), -94, (420, 630), (340, 640), ((370, GROUND), (394, GROUND)), 2)),
         (T_SIT1, KF((396, 724), -90, (440, 690), (360, 700), ((452, GROUND), (472, GROUND)), 0)),   # sits on the "cushion"
         (T_JUMP, KF((402, 640), -100, (440, 520), (360, 520), ((410, GROUND-40), (428, GROUND-40)), 12)),  # YIPE
         (T_JUMP+.35, KF((330, 672), -92, (370, 600), (290, 600), ((318, GROUND), (342, GROUND)), 6)),
         (T_END, KF((330, 672), -92, (360, 630), (300, 640), ((318, GROUND), (342, GROUND)), 0)),
         (DURATION, KF((330, 672), -92, (360, 632), (300, 642), ((318, GROUND), (342, GROUND)), 0)),
    ]
    k.sort(key=lambda x: x[0])
    return k


FACING = [(0, 1), (1.5, -1), (2.3, 1)]
EXPR = [(0, 'neutral'), (.8, 'smug'), (1.5, 'neutral'), (T_UP, 'sad'), (T_ANS+.4, 'shock'), (T_SIT0, 'smug'),
        (T_JUMP, 'shock'), (T_JUMP+.4, 'grin')]
LOOK = [(0, (1, .7)), (1.5, (1, -.8)), (2.3, (1, .5)), (T_UP, (0, -1)), (T_ANS+.4, (1, .2)), (T_JUMP, (0, -1)),
        (T_JUMP+.4, (1, .2))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), track(t, FACING))
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, T_JUMP, t, amount=.22)
    s = squash(s, T_SIT1, t, amount=.12)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ room

def cushion(p, x, y, col):
    p.ellipse((x-30, y-22, x+30, y+22), col, stroke='#5d4037', width=1.5)
    p.line([(x-18, y-6), (x+16, y+8)], '#6d4c41', 1.2)
    if x == 300:
        p.ellipse((x-16, y-10, x-6, y), '#6d4c41')                                     # a dark patch: decoy


def dog(p, t):
    """Curled dog that looks like a cushion; awake after the answer."""
    x, y = DOG
    up = 0.
    if T_JUMP <= t < T_JUMP+.4:
        up = 60*math.sin(math.pi*(t-T_JUMP)/.4)
    y -= up
    C, D = '#a1887f', '#7b5e57'
    if T_JUMP <= t < T_JUMP+.5:                                                    # pops up as a clear dog
        return dog_up(p, x+70, y-20, t)
    p.ellipse((x-32, y-22, x+32, y+22), C, stroke='#5d4037', width=1.5)
    p.ellipse((x-34, y-16, x-18, y+4), D)                                             # the ear
    p.ellipse((x-38, y+4, x-30, y+10), INK)                                           # the nose
    tail = 6*math.sin(t*10) if t >= T_ANS+.5 else 0
    if T_ANS+.5 <= t < T_SIT0:
        p.ellipse((x-36, y-22-3*abs(math.sin(t*8)), x-20, y-2), D)                     # ear twitch
    p.line([(x+28, y+10), (x+40, y+2+tail)], D, 5)                                     # tail tip
    awake = t >= T_ANS+.6
    if awake:
        p.ellipse((x-24, y-6, x-16, y+2), INK)
        p.ellipse((x-22, y-5, x-20, y-3), '#ffffff')
    else:
        p.line([(x-26, y-2), (x-16, y-2)], INK, 1.6)


def dog_up(p, x, y, t):
    C, D = '#c58b4a', '#8d5a2b'
    by = y-10
    p.line([(x+26, by-4), (x+44, by-22+10*math.sin(t*30))], D, 5)
    p.ellipse((x-30, by-18, x+30, by+14), C, stroke=INK, width=1.5)
    for lx in (-20, 20):
        p.line([(x+lx, by+10), (x+lx-6, by+34)], D, 6)
    hx, hy = x-32, by-30
    p.ellipse((hx-20, hy-18, hx+20, hy+18), C, stroke=INK, width=1.5)
    p.poly([(hx-4, hy-14), (hx+6, hy-40), (hx+12, hy-12)], D)                           # ears up
    p.ellipse((hx-30, hy-2, hx-10, hy+14), '#e8c18f', stroke=INK, width=1)
    p.ellipse((hx-34, hy+2, hx-26, hy+8), INK)
    p.ellipse((hx-12, hy-12, hx-2, hy-2), '#ffffff', stroke=INK, width=1)
    p.ellipse((hx-9, hy-9, hx-5, hy-5), INK)
    world_text(p, (hx+10, hy-56), 'YIPE!', 18, (229, 57, 53, 255))


def room(p, t):
    p.rect((-20, -400, 560, GROUND), '#d7ccc8')
    for x in range(-20, 560, 40):
        p.line([(x, 300), (x, GROUND)], '#cdbfb9', 1.5)
    p.ellipse((40, 520, 90, 570), '#ffffff', stroke=INK, width=3)                      # wall clock
    a = t*2
    p.line([(65, 545), (65+16*math.sin(a), 545-16*math.cos(a))], INK, 2.5)
    p.line([(65, 545), (65+10*math.sin(a/12), 545-10*math.cos(a/12))], INK, 3.5)
    p.rect((210, 440, 340, 560), '#8d6e63', stroke='#5d4037', width=4)                 # picture of a bone
    p.rect((220, 450, 330, 550), '#efebe9')
    p.ellipse((240, 485, 260, 505), '#bcaaa4')
    p.ellipse((290, 495, 310, 515), '#bcaaa4')
    p.line([(250, 495), (300, 505)], '#bcaaa4', 10)
    p.rect((-20, GROUND, 560, 980), '#a1887f')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#8d6e63', 1.2)
    x0, y0, x1, y1 = SOFA                                                               # brown sofa
    p.rect((x0, y0-50, x1, y0+30), '#795548', stroke='#4e342e', width=2, radius=14)
    p.rect((x0-14, y0+20, x1+14, y1), '#6d4c41', stroke='#4e342e', width=2, radius=12)
    p.rect((x0-26, y0-10, x0+12, y1), '#5d4037', stroke='#4e342e', width=2, radius=10)
    p.rect((x1-12, y0-10, x1+26, y1), '#5d4037', stroke='#4e342e', width=2, radius=10)
    for cx, cy, col in CUSHIONS:
        cushion(p, cx, cy, col)
    # teddy bear on the floor, boxes, a brown bag
    tx, ty = 60, GROUND
    p.ellipse((tx-22, ty-44, tx+22, ty), '#8d6e63', stroke='#5d4037', width=1.2)
    p.ellipse((tx-16, ty-74, tx+16, ty-42), '#8d6e63', stroke='#5d4037', width=1.2)
    for ex in (-12, 12):
        p.ellipse((tx+ex-7, ty-80, tx+ex+7, ty-66), '#8d6e63', stroke='#5d4037', width=1)
    p.ellipse((tx-4, ty-62, tx+4, ty-56), INK)
    p.rect((470, 760, 530, GROUND), '#c8a06a', stroke='#8d6e40', width=1.5)
    p.rect((480, 730, 520, 762), '#c8a06a', stroke='#8d6e40', width=1.5)
    p.poly([(250, GROUND), (258, 770), (296, 770), (304, GROUND)], '#8d6e63', stroke='#5d4037', width=1.5)   # brown bag
    p.line([(264, 770), (277, 752), (290, 770)], '#5d4037', 2)
    bx, by = 500, 728                                                                   # plush with ears on the box
    p.ellipse((bx-14, by-22, bx+14, by), '#a1887f', stroke='#5d4037', width=1)
    p.ellipse((bx-16, by-28, bx-6, by-16), '#6d4c41')
    p.ellipse((bx+6, by-28, bx+16, by-16), '#6d4c41')
    shell(p, 200, 842, 1.2)


def magnifier(p, s, t):
    if t >= T_SIT0:
        return
    hx, hy = s['hand']
    f = s['facing']
    cx, cy = hx+26*f, hy-14
    p.line([(hx, hy), (cx-12*f, cy+10)], '#5d4037', 5)
    p.ellipse((cx-16, cy-16, cx+16, cy+16), '#bbdefb', stroke=INK, width=3, a=.6)


# ================================================================ overlays

def timer(im, t):
    if t >= T_ANS:
        return
    p = Painter(im)
    n = 3-int(t)
    x, y, r = 455, 250, 46
    q = t % 1
    p.ellipse((x-r, y-r, x+r, y+r), '#ffffff', stroke=INK, width=4)
    pts = [(x, y)]+[(x+(r-6)*math.sin(2*math.pi*a/40), y-(r-6)*math.cos(2*math.pi*a/40)) for a in range(int(40*q)+1)]
    if len(pts) > 2:
        p.poly(pts, '#ffcdd2')
    if t < T_UP:
        pop = 1+.25*max(0, 1-q/.15)
        world_text(p, (x, y+2), str(n), round(48*pop), (229, 57, 53, 255))
    else:
        world_text(p, (x, y+2), '0', 48, (229, 57, 53, 255))


def answer_ring(im, t, z, off):
    if not T_ANS <= t < T_SIT0+.2:
        return
    q = (t-T_ANS)
    k = im.width/540
    x, y = (DOG[0]*z+off[0])*k, (DOG[1]*z+off[1])*k
    r = (48+6*math.sin(q*12))*z*k
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse((x-r, y-r, x+r, y+r), outline=(229, 57, 53, 255), width=max(4, round(6*k)))


# ================================================================ camera & frames

WIDE = (1.3, 300, 640)
CAM = [(0., WIDE), (T_UP-.02, WIDE), (T_ANS+.3, (2.6, DOG[0], DOG[1]-20)),
       (4.8, (2.6, DOG[0], DOG[1]-20)), (5.1, (1.45, 300, 650)), (T_SIT1, (1.5, 360, 610)), (T_JUMP+.4, (1.6, 360, 600)),
       (T_END, (2.0, 340, 584)), (DURATION, (2.05, 338, 582))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((T_UP, 6.), (T_SIT1, 5.), (T_JUMP, 10.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    room(p, t)
    sitting = T_SIT1-.05 <= t < T_JUMP+.1
    if not sitting:
        dog(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8d6e63', a=.35)
    draw_actor(im, s, z, off, halo=(215, 204, 200), strength=.7)
    if sitting:
        dog(p, t)
    magnifier(p, s, t)
    answer_ring(im, t, z, off)
    impact(im, (DOG[0]-10, DOG[1]+20), t, T_JUMP, z, off, size=26)
    speed_lines(im, t, T_SIT0, T_SIT1, direction=1)
    timer(im, t)
    if T_ANS <= t < T_ANS+.25:
        Painter(im).rect((-20, -20, 560, 980), '#ffffff', a=.6*(1-(t-T_ANS)/.25))
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=T_UP, hit=.05, lines=[(124, 60, [('FIND THE', WHITE)], 0), (196, 84, [('DOG!', GOLD)], .02)]),
    dict(start=T_UP, end=T_ANS+.3, hit=T_UP+.05, lines=[(124, 70, [("TIME'S UP!", GOLD)], 0)]),
    dict(start=T_ANS+.4, end=T_SIT0, hit=T_ANS+.45, lines=[(124, 80, [('HERE!', GOLD)], 0)]),
    dict(start=T_JUMP+.05, end=T_ASK, hit=T_JUMP+.1, lines=[(124, 76, [('...OOPS.', GOLD)], 0)]),
    dict(start=T_ASK, end=DURATION+1, hit=T_ASK+.05, lines=[(124, 54, [('DID YOU', WHITE)], 0),
                                                          (196, 76, [('FIND IT?', GOLD)], .05)]),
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


def yelp():
    t = tt(.25)
    f = 900+500*np.exp(-t*12)
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.5, .005, .05)


def build_effects():
    fx = np.zeros((S.N, 2))
    for k in range(3):
        add(fx, tick(), k*1.0, .9, .3, 'timer tick 3-2-1' if k == 0 else None, 'foley')
        for j in range(1, 4):
            add(fx, tick(), k*1.0+j*.25, .35, .3)
    add(fx, thump(.3, 70, .6), 0.0, .5, 0, 'hook sting on frame 0: FIND THE DOG', 'foley')
    add(fx, voice(.4, 300, 360), .3, .18, 0, 'Stick: hmm (wordless)', 'voice')
    add(fx, buzzer(), T_UP, .6, 0, "TIME'S UP buzzer", 'foley')
    add(fx, bell_ring(.9), T_ANS+.35, .4, .2, 'answer ding: HERE!', 'foley')
    add(fx, whoosh(.25, 300, 2000), T_ANS, .35, 0, 'zoom to the answer', 'foley')
    add(fx, voice(.35, 480, 600), T_ANS+.5, .22, 0, 'Stick: ohh! (wordless)', 'voice')
    add(fx, whoosh(.3, 300, 1500), T_SIT0, .35, 0, 'Stick strolls to the sofa', 'foley')
    add(fx, thump(.25, 90, .5), T_SIT1, .6, .2, 'plops down', 'foley')
    add(fx, yelp(), T_JUMP, .7, .3, 'dog: YIPE!', 'foley')
    add(fx, voice(.35, 560, 720), T_JUMP+.02, .26, 0, 'Stick: yelp (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='living room room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    t = 0.
    while t < T_UP-.05:                                                                # tense game-show pulse
        add(mus, pluck(midi(45 if int(t*4) % 2 else 52), .3, .8), t, .22, 0)
        t += .25
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_ANS), T_ANS+.3, .26, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: game-show pulse under the timer, bright chord '
                       'for the answer', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261226)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
