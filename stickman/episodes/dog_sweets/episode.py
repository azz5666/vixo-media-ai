"""Reply to a comment "Dogs can't have sweets!" (shared pain: hiding snacks from your dog). Biscuit wins.

Frame 0: Stick (face whole, panic) hugs the cookie jar to his chest; Biscuit rises on his hind legs right next to it,
staring at the jar. One caption: DOGS CAN'T HAVE SWEETS!
Stick hides the jar on a high shelf, dusts his hands: SAFE. — CRUNCH! Biscuit is calmly crunching a bone-shaped DOG
treat from his own box. He slides one over to Stick; Stick tastes it (disgust). He goes back for his cookies —
the shelf is too high now: jump, jump... Biscuit winks. BISCUIT WON AGAIN. Signature ending: stage.cap_fix + stick_logo.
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
COOKIE, CHIP = '#d9a35b', '#5d4037'

T_HIDE0, T_HIDE = 1.1, 1.75
T_SAFE = 2.1
T_CRUNCH = 2.65
T_TURN = 3.35
T_OFFER = 3.9
T_TASTE = 4.6
T_JUMP = (5.35, 5.85)
T_WINK = 6.35
T_WON = 6.5
T_END = 7.7
DURATION = 8.6

H = (220, 672)
FEET = ((208, GROUND), (232, GROUND))
SHELF = (120, 390, 280)              # x0, y, x1 — a high wall shelf
JAR_SHELF = (200, 388)
DOG = (372, GROUND)
DS = 1.4
BOX = (440, GROUND)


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

def keys():
    hug = KF(H, -94, (262, 612), (196, 616), FEET, 6)
    k = [(0., hug), (.3, KF((214, 672), -100, (234, 604), (176, 610), ((202, GROUND), (226, GROUND)), 10)),   # swings it away
         (.65, KF(H, -96, (252, 610), (188, 616), FEET, 8)),
         (COLD_END, KF(H, -96, (250, 610), (186, 616), FEET, 8)),
         (T_HIDE0, KF((214, 612), -92, (226, 480), (176, 500), ((204, GROUND-60), (228, GROUND-60)), -10)),     # on the stool
         (T_HIDE, KF((210, 606), -96, (206, 394), (180, 420), ((200, GROUND-64), (224, GROUND-64)), -14)),      # jar on the HIGH shelf
         (T_SAFE-.15, KF((214, 612), -92, (240, 560), (190, 580), ((204, GROUND-60), (228, GROUND-60)), 0)),
         (T_SAFE, KF(H, -90, (250, 650), (190, 650), FEET, 0)),
         (T_SAFE+.2, KF(H, -90, (246, 640), (194, 642), FEET, 0)),
         (T_CRUNCH, KF(H, -90, (250, 650), (190, 650), FEET, 0)),
         (T_TURN, KF((226, 668), -100, (190, 560), (262, 560), ((214, GROUND-4), (238, GROUND-4)), 10)),
         (T_OFFER+.2, KF((236, 672), -84, (310, 700), (200, 650), ((224, GROUND), (248, GROUND)), -6)),
         (T_TASTE-.2, KF(H, -92, (246, 572), (196, 650), FEET, 4)),                       # tastes the dog treat
         (T_TASTE, KF(H, -96, (244, 566), (186, 640), FEET, 10)),
         (T_JUMP[0]-.15, KF((214, 690), -92, (210, 540), (180, 560), FEET, -10)),
         (T_JUMP[0], KF((214, 620), -92, (206, 470), (180, 490), ((202, GROUND-70), (226, GROUND-60)), -14)),           # can't reach
         (T_JUMP[0]+.25, KF((214, 690), -92, (214, 560), (180, 570), FEET, -8)),
         (T_JUMP[1], KF((214, 620), -92, (206, 470), (180, 490), ((202, GROUND-70), (226, GROUND-60)), -14)),
         (T_JUMP[1]+.25, KF(H, -94, (240, 640), (190, 640), FEET, 4)),
         (DURATION, KF(H, -94, (240, 642), (190, 642), FEET, 4))]
    k.sort(key=lambda x: x[0])
    return k


COLD_END = 1.05
EXPR = [(0, 'panic'), (COLD_END, 'determined'), (T_SAFE, 'smug'), (T_CRUNCH, 'neutral'), (T_TURN, 'shock'),
        (T_OFFER+.2, 'neutral'), (T_TASTE, 'disgust'), (T_JUMP[0]-.1, 'determined'), (T_JUMP[1]+.2, 'tired')]
LOOK = [(0, (1, .3)), (COLD_END, (0, -1)), (T_SAFE, (0, 0)), (T_TURN, (1, .5)), (T_TASTE, (0, 0)),
        (T_JUMP[0]-.1, (-1, -1)), (T_JUMP[1]+.2, (1, .4))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, .3, t, amount=.12)
    s = stretch(s, T_TURN, t, amount=.16)
    s = squash(s, T_TASTE, t, amount=.1)
    for at in T_JUMP:
        s = squash(s, at+.25, t, amount=.12)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ kitchen & props

def cookie(p, x, y, r=10):
    p.ellipse((x-r, y-r, x+r, y+r), COOKIE, stroke='#8d5a2b', width=1.2)
    for dx, dy in ((-4, -3), (3, 2), (-2, 5), (5, -5)):
        p.ellipse((x+dx*r/12-2, y+dy*r/12-2, x+dx*r/12+2, y+dy*r/12+2), CHIP)


def jar(p, x, y, big=1., label=True):
    w, h = 34*big, 76*big
    p.rect((x-w, y-h, x+w, y), '#e3f2fd', stroke='#78909c', width=2.5, radius=10, a=.92)
    for k in range(5):
        cookie(p, x-18*big+(k % 3)*18*big, y-14*big-(k//3)*18*big, 9*big)
    p.rect((x-w-3, y-h-10*big, x+w+3, y-h+4), '#ff7043', stroke='#bf360c', width=2, radius=6)
    if label:
        p.rect((x-26*big, y-h+22*big, x+26*big, y-h+40*big), '#ffffff', radius=4)
        world_text(p, (x, y-h+31*big), 'COOKIES', 9*big, (180, 90, 60, 255))


def bone(p, x, y, r=1., ang=0.):
    c, s = math.cos(ang), math.sin(ang)

    def R(u, v):
        return x+(u*c-v*s)*r, y+(u*s+v*c)*r
    p.line([R(-10, 0), R(10, 0)], '#d7a86e', 7*r)
    for u in (-11, 11):
        for v in (-4, 4):
            cx, cy = R(u, v)
            p.ellipse((cx-4.5*r, cy-4.5*r, cx+4.5*r, cy+4.5*r), '#d7a86e', stroke='#8d5a2b', width=1)


def treat_box(p):
    x, y = BOX
    p.rect((x-34, y-60, x+34, y), '#1e88e5', stroke=INK, width=2, radius=4)
    p.rect((x-28, y-52, x+28, y-30), '#ffffff', radius=3)
    world_text(p, (x, y-41), 'DOG TREATS', 8, (30, 90, 180, 255))
    bone(p, x, y-16, .9)


def kitchen(p, t):
    p.rect((-20, -400, 560, GROUND), '#fff3e0')
    for y in range(320, GROUND-160, 40):
        p.line([(-20, y), (560, y)], '#f3e0c8', 1.5)
    for x in range(-20, 560, 40):
        p.line([(x, 320), (x, GROUND-160)], '#f3e0c8', 1.5)
    p.rect((-20, GROUND-160, 560, GROUND), '#a1887f')
    for x in range(10, 560, 120):
        p.rect((x, GROUND-140, x+100, GROUND-12), '#a1887f', stroke='#8d6e63', width=2, radius=6)
    p.rect((-20, GROUND-170, 560, GROUND-156), '#8d6e63')
    x0, y, x1 = SHELF
    p.rect((x0, y, x1, y+10), '#6d4c41')
    for bx in (x0+14, x1-14):
        p.poly([(bx, y+10), (bx+8, y+10), (bx, y+30)], '#5d4037')
    p.rect((350, 380, 480, 480), '#b3e5fc', stroke='#ffffff', width=6)
    p.rect((-20, GROUND, 560, 980), '#cfd8dc')
    for x in range(-20, 560, 60):
        p.line([(x, GROUND), (x, 980)], '#b0bec5', 1)
    shell(p, 80, GROUND+28, 1.3)


def stool(p, t):
    """The stool: under Stick while he hides the jar, then Biscuit drags it off and sits on it."""
    if t < T_CRUNCH-.3:
        x, y = 216, GROUND
    elif t < T_CRUNCH-.05:
        q = (t-T_CRUNCH+.3)/.25
        x, y = mix(216, DOG[0], q), GROUND
    else:
        x, y = DOG[0], GROUND
    p.rect((x-34, y-60, x+34, y-50), '#8d6e63', stroke='#5d4037', width=2, radius=3)
    for lx in (-26, 22):
        p.rect((x+lx, y-50, x+lx+6, y), '#6d4c41')


def biscuit(p, t):
    x, y = DOG
    if t < COLD_END:                                                                  # on hind legs at the jar
        draw_dog(p, 286, 664+3*math.sin(t*10), t+1.3, mode='peek', look=-1, mood='happy', scale=1.15)
        return
    crunching = T_CRUNCH <= t < T_TASTE+.4
    mood = 'smug' if t < T_WINK else 'wink'
    if T_OFFER <= t < T_OFFER+.4:
        mood = 'happy'
    if t >= T_CRUNCH-.05:
        y -= 58                                                                        # sits on HIS stool now
    draw_dog(p, x, y, t, mode='sit', look=-1, mood=mood, scale=DS)
    hx, hy = x-32*DS, y-52*DS
    if crunching or t >= T_WINK:
        bone(p, hx-26*DS, hy+10*DS, 1.1, .2*math.sin(t*12))


# ================================================================ camera & frames

CLOSE = (3.0, 226, 566)
CAM = [(COLD_END, (2.65, 250, 590)), (COLD_END+.01, (1.45, 250, 600)), (T_SAFE, (1.5, 250, 610)),
       (T_CRUNCH-.01, (1.5, 250, 610)), (T_CRUNCH, (2.6, DOG[0]-20, DOG[1]-80)), (T_TURN-.01, (2.7, DOG[0]-20, DOG[1]-80)),
       (T_TURN, (2.6, 236, 560)), (T_TURN+.45, (2.6, 236, 560)), (T_TURN+.46, (1.45, 300, 620)), (T_JUMP[0]-.2, (1.45, 290, 600)), (T_WINK-.01, (1.45, 260, 600)),
       (T_WINK, (2.3, DOG[0]-10, DOG[1]-80)), (T_WON+.4, (2.3, DOG[0]-10, DOG[1]-80)), (T_WON+.41, (1.45, 300, 630)),
       (DURATION, (1.5, 290, 630))]


def camera(t):
    if t < COLD_END:
        return CLOSE[0]+.08*t, (CLOSE[1], CLOSE[2])
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 8.), (.3, 5.), (T_CRUNCH, 6.), (T_TURN, 7.), (T_JUMP[0]+.25, 4.), (T_JUMP[1]+.25, 4.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    kitchen(p, t)
    if t >= T_HIDE:
        jar(p, *JAR_SHELF)
    treat_box(p)
    stool(p, t)
    biscuit(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#b0bec5', a=.4)
    draw_actor(im, s, z, off, halo=(150, 130, 110), strength=.9)
    if t < T_HIDE:                                                                     # the jar in his arms
        hx, hy = s['hand']
        fx, fy = s['farhand']
        jar(p, (hx+fx)/2, (hy+fy)/2+46, 1.0, label=t >= COLD_END)
    if T_OFFER+.1 <= t < T_TASTE+.15:                                                  # the dog treat in his hand
        bone(p, s['hand'][0], s['hand'][1], 1.)
    if T_OFFER-.2 <= t < T_OFFER+.15:                                                  # Biscuit slides one over
        q = (t-T_OFFER+.2)/.35
        bone(p, mix(DOG[0]-60, 300, q), GROUND-6, 1.)
    pops = [(T_SAFE, (JAR_SHELF[0]+70, JAR_SHELF[1]-60), 'SAFE.', (255, 197, 49)),
            (T_CRUNCH+.05, (DOG[0]-40, DOG[1]-160), 'CRUNCH!', (255, 197, 49)),
            (T_TASTE+.05, (s['head'][0]+60, s['head'][1]-50), 'BLEH!', (255, 197, 49))]
    for at, xy, word, col in pops:
        if at <= t < at+.6:
            q = (t-at)/.6
            world_text(p, (xy[0], xy[1]-16*q), word, 32*(1+.5*max(0., 1-q*5)), (*col, round(255*min(1, (1-q)*3))),
                       stroke=2.5)
    impact(im, (DOG[0]-80, DOG[1]-70), t, T_CRUNCH, z, off, size=24)
    speed_lines(im, t, T_TURN-.05, T_TURN+.15, direction=1)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD_END, hit=.05, lines=[(110, 40, [('NO SWEETS, ', WHITE), ('BISCUIT!', GOLD)], 0)]),
    dict(start=T_WON, end=DURATION+1, hit=T_WON+.05, lines=[(300, 56, [('BISCUIT', GOLD)], 0),
                                                          (366, 62, [('WON AGAIN.', WHITE)], .05)]),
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


def crunch():
    return fade(bp(noise(.22), 1500, 6000)*.6*np.exp(-tt(.22)*10), .002, .04)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .65, 0, 'hook hit on frame 0', 'foley')
    add(fx, voice(.45, 560, 700, vib=20), .05, .26, 0, 'Stick: panicked yelp (wordless)', 'voice')
    add(fx, whoosh(.3, 400, 2200), .3, .35, -.2, 'swings the jar away', 'foley')
    add(fx, whoosh(.3, 400, 2000), T_HIDE0, .3, -.3, 'reaches up', 'foley')
    add(fx, clunk(.25, 140), T_HIDE, .45, -.3, 'jar on the shelf', 'foley')
    add(fx, click_metal(.03, 2200), T_SAFE, .3, 0, 'SAFE', 'foley')
    add(fx, crunch(), T_CRUNCH, .7, .4, 'CRUNCH: Biscuit eats his dog treat', 'foley')
    add(fx, crunch(), T_CRUNCH+.3, .5, .4, None, 'foley')
    add(fx, voice(.3, 520, 700), T_TURN, .24, 0, 'Stick: huh?! (wordless)', 'voice')
    add(fx, whoosh(.25, 600, 2000), T_OFFER-.2, .25, .3, 'treat slides over', 'foley')
    add(fx, crunch(), T_TASTE, .4, 0, 'Stick bites the dog treat', 'foley')
    add(fx, voice(.4, 300, 200, vib=30), T_TASTE+.08, .26, 0, 'Stick: BLEH (wordless)', 'voice')
    for at in T_JUMP:
        add(fx, whoosh(.2, 500, 1800), at-.1, .25, -.3, 'jump', 'foley')
        add(fx, thump(.18, 110, .4), at+.25, .4, -.3, 'land', 'foley')
    add(fx, bell_ring(.9, 2400), T_WINK, .3, .3, 'Biscuit winks', 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 400)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='kitchen room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    t0, b = .2, 0
    while t0 < T_CRUNCH-.05:                                                          # sneaky pizzicato
        add(mus, pluck(midi([57, 60, 64, 60][b % 4]), .3, .8), t0, .14, 0)
        t0 += .25
        b += 1
    t0 = T_TURN
    while t0 < DURATION-.3:                                                           # smug little bounce
        add(mus, pluck(midi([67, 72, 71, 72][b % 4]), .25, 1.), t0, .11, .2)
        t0 += .25
        b += 1
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: sneaky pizzicato, then a smug bounce for '
                       'Biscuit', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261233)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
