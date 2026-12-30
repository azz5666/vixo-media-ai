"""Experiment E1 "Voice", New Year week: "New year, new me!" — the resolution lasts 3 minutes.

Frame 0 (rule 3a): Stick's whole, proud face; a dumbbell up; a giant cake right by his face on the counter.
He SAYS "NEW YEAR, NEW ME!" (cartoon babble synthesized in sound.py, one-line subtitle). Fireworks, 00:00.
Two curls, the third — the dumbbell drops (THUD). The cake glows; he shakes his head... then lunges. The cake vanishes.
Mouth full: "...new me starts Monday." The clock: 00:03. LASTED 3 MINUTES. Signature ending: cap_fix + stick_logo.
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

SAY1 = (0.0, 1.25)
T_BOOM = 1.4
T_CURLS = (1.75, 2.15)
T_DROP = 2.6
T_GLOW = 3.2
T_NO = 3.6
T_GRAB = 4.4
T_EAT = (4.7, 6.2)
SAY2 = (6.45, 7.75)
T_CLOCK = 7.95
T_END = 9.1
DURATION = 10.0

H = (228, 672)
FEET = ((216, GROUND), (240, GROUND))
CAKE = (324, 600)                       # centre of the cake base on the counter
DB_FLOOR = (300, GROUND-12)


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


def talking(t):
    return SAY1[0] <= t < SAY1[1] or SAY2[0] <= t < SAY2[1]


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -92, (286, 648), (196, 600), FEET, 6)),                              # proud, dumbbell in hand
         (.3, KF((228, 664), -90, (290, 626), (192, 590), ((216, GROUND-6), (240, GROUND-6)), 10)),
         (SAY1[1], KF(H, -92, (286, 648), (196, 600), FEET, 6))]
    for at in T_CURLS:                                                                    # curls
        k.append((at-.18, KF(H, -90, (290, 668), (190, 660), FEET, 0)))
        k.append((at, KF(H, -90, (296, 556), (190, 660), FEET, -6)))
    k += [(T_DROP-.25, KF(H, -88, (294, 610), (192, 660), FEET, -4)),
          (T_DROP, KF((226, 690), -100, (270, 690), (176, 700), FEET, 14)),               # drop + slump
          (T_GLOW, KF((226, 686), -98, (270, 690), (180, 700), FEET, 10)),
          (T_GLOW+.25, KF(H, -86, (276, 650), (190, 660), FEET, -6)),                     # sniff
          (T_NO, KF(H, -92, (240, 600), (200, 600), FEET, 12)),                          # no no no
          (T_NO+.2, KF(H, -92, (240, 600), (200, 600), FEET, -12)),
          (T_NO+.4, KF(H, -92, (240, 600), (200, 600), FEET, 12)),
          (T_NO+.6, KF(H, -92, (240, 600), (200, 600), FEET, -8)),
          (T_GRAB-.15, KF((222, 690), -96, (250, 660), (200, 660), FEET, 0)),
          (T_GRAB, KF((250, 672), -70, (340, 590), (330, 600), ((236, GROUND), (262, GROUND)), -8))]   # lunge
    t0 = T_EAT[0]
    i = 0
    while t0 < T_EAT[1]:                                                                  # stuffing his face
        up = i % 2 == 0
        k.append((t0, KF((250, 672), -84, (300, 560) if up else (340, 600), (320, 600) if up else (296, 556),
                         ((236, GROUND), (262, GROUND)), 6 if up else -4)))
        t0 += .18
        i += 1
    k += [(T_EAT[1]+.15, KF((246, 680), -94, (300, 650), (220, 660), ((236, GROUND), (262, GROUND)), 4)),
          (SAY2[0]+.6, KF((246, 682), -96, (292, 652), (216, 660), ((236, GROUND), (262, GROUND)), 8)),
          (T_CLOCK+.2, KF((246, 676), -90, (300, 600), (220, 610), ((236, GROUND), (262, GROUND)), -6)),
          (T_END, KF((246, 676), -90, (292, 660), (220, 664), ((236, GROUND), (262, GROUND)), 0)),
          (DURATION, KF((246, 676), -90, (292, 662), (220, 666), ((236, GROUND), (262, GROUND)), 0))]
    k.sort(key=lambda x: x[0])
    return k


BASE_EXPR = [(0, 'grin'), (.33, 'love'), (.75, 'grin'), (T_BOOM, 'happy'), (T_CURLS[1]+.1, 'determined'), (T_DROP, 'tired'), (T_GLOW, 'love'),
             (T_NO, 'determined'), (T_GRAB-.1, 'love'), (T_EAT[0], 'happy'), (SAY2[0], 'smug'), (T_CLOCK+.1, 'shock'),
             (T_CLOCK+.6, 'cry')]
LOOK = [(0, (1, 0)), (.3, (1, .3)), (T_BOOM, (-1, -.3)), (T_CURLS[0], (1, .3)), (T_GLOW, (1, .2)), (T_NO, (0, 0)), (T_GRAB, (1, .3)),
        (SAY2[0], (-1, 0)), (T_CLOCK, (-1, -.6))]


def expr(t):
    e = track(t, BASE_EXPR)
    if talking(t):                                                                        # mouth flaps with the babble
        return 'shock' if int(t/.09) % 2 else e
    return e


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = expr(t)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, .2, t, amount=.14)
    for at in T_CURLS:
        s = squash(s, at, t, amount=.08)
    s = squash(s, T_DROP, t, amount=.2)
    s = stretch(s, T_GRAB, t, amount=.16)
    s = squash(s, T_EAT[1], t, amount=.1)
    s = stretch(s, T_CLOCK+.1, t, amount=.2)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ props

def dumbbell(p, xy, ang=0.):
    x, y = xy
    ca, sa = math.cos(ang), math.sin(ang)
    a, b = (x-30*ca, y-30*sa), (x+30*ca, y+30*sa)
    p.line([a, b], '#9e9e9e', 6)
    for (cx, cy) in (a, b):
        p.ellipse((cx-15, cy-15, cx+15, cy+15), '#37474f', stroke=INK, width=1.5)


def db_pos(t, s):
    if t < T_DROP:
        return s['hand'], 0.
    q = ease(clamp((t-T_DROP+.12)/.12))
    hx, hy = s['hand']
    return (mix(hx, DB_FLOOR[0], q), mix(hy, DB_FLOOR[1], q)), .3*q


def cake_left(t):
    """Fraction of cake left."""
    if t < T_EAT[0]:
        return 1.
    return 1-ease(clamp((t-T_EAT[0])/(T_EAT[1]-T_EAT[0])))


def cake(p, t):
    x, y = CAKE
    f = cake_left(t)
    p.ellipse((x-60, y-7, x+60, y+8), '#eceff1', stroke=INK, width=1.5)          # plate
    if f > .02:
        w = 102*f
        x0 = x-51
        if T_GLOW <= t < T_GRAB or t < .8:                                           # temptation glow + sparkles
            flare = 1+.6*max(0., 1-abs(t-.33)/.12)
            p.glow(x, y-44, 95*flare, '#ffd54f', min(.95, .75*(.8+.2*math.sin(t*12))*flare))
            for k in range(3):
                a = t*3+k*2.1
                sx, sy = x+62*math.cos(a), y-50+44*math.sin(a)
                r = 7+3*math.sin(t*20+k)
                p.line([(sx-r, sy), (sx+r, sy)], '#ffffff', 2.2)
                p.line([(sx, sy-r), (sx, sy+r)], '#ffffff', 2.2)
        p.rect((x0, y-78, x0+w, y-2), '#8d5524', stroke=INK, width=1.5, radius=9)        # sponge
        p.rect((x0, y-50, x0+w, y-40), '#f8bbd0')                                         # cream layer
        p.rect((x0-2, y-88, x0+w+2, y-71), '#fff8e1', stroke=INK, width=1.5, radius=9)    # icing
        for k in range(int(5*f)+1):
            cx = x0+11+k*20
            if cx < x0+w-6:
                p.ellipse((cx-5, y-95, cx+5, y-85), '#e53935', stroke=INK, width=1)        # cherries
    for k in range(int(10*(1-f))):                                                     # crumbs
        cx, cy = x-60+k*13, y-4-(k*7) % 9
        p.ellipse((cx-3, cy-3, cx+3, cy+3), '#8d5524')


def clock_text(t):
    if t < T_DROP+.4:
        return '12:00 AM'
    if t < T_CLOCK:
        return '12:01 AM' if t < T_EAT[0] else '12:02 AM'
    return '12:03 AM'


def backdrop(p, t):
    p.rect((-20, -400, 560, GROUND), '#5c6bc0')
    for x in range(-20, 560, 40):
        p.line([(x, -400), (x, GROUND)], '#5563b8', 2)
    if t >= T_BOOM+.6 and not (SAY2[0] <= t < T_CLOCK):                               # wall clock (none in the hook)
        p.rect((172, 400, 302, 462), '#263238', stroke=WHITE, width=4, radius=10)
        big = t >= T_CLOCK
        world_text(p, (237, 431), clock_text(t), 24 if not big else 26,
                   (255, 197, 49, 255) if big else (255, 255, 255, 255))
    p.rect((318, 330, 470, 470), '#1a237e', stroke='#f5f5f5', width=8)              # window
    for t0 in (-.3, T_BOOM):                                                           # fireworks: from frame 0, then the big one
      if t0 <= t < t0+1.6:
        q = clamp((t-t0)/1.2)
        for k, col in enumerate(('#ffc531', '#ff7a45', '#e53935')):
            cx, cy = 356+k*40, 440+(k % 2)*12
            if t0 < 0:
                cx, cy = cx+24, cy+16
            r = 8+40*q
            for j in range(10):
                a = j*math.pi/5
                p.line([(cx+r*.5*math.cos(a), cy+r*.5*math.sin(a)), (cx+r*math.cos(a), cy+r*math.sin(a))], col, 3)
    p.rect((292, 600, 470, GROUND), '#8d6e63', stroke=INK, width=2)                  # counter
    p.rect((282, 592, 480, 606), '#a1887f', stroke=INK, width=2)
    p.rect((-20, GROUND, 560, 980), '#6d4c41')
    shell(p, 186, GROUND+22, 1.3)


# ================================================================ camera & frames

CLOSE = (2.6, 268, 560)
CAM = [(SAY1[1], (2.1, 285, 580)), (T_BOOM, (2.0, 280, 590)), (T_CURLS[1], (1.8, 270, 600)), (T_DROP, (1.6, 260, 620)), (T_GLOW, (1.9, 300, 600)),
       (T_GRAB, (1.8, 300, 600)), (T_EAT[1], (2.1, 300, 590)), (SAY2[1], (2.1, 290, 590)),
       (T_CLOCK, (2.5, 240, 500)), (T_CLOCK+.6, (2.4, 240, 510)), (T_END-.2, (1.7, 260, 600)), (DURATION, (1.8, 260, 600))]


def camera(t):
    if t < SAY1[1]:
        z0 = CLOSE[0]*(1+.04*math.sin(math.pi*clamp((t-.3)/.12)))                    # zoom punch on the cake flare
        q = ease(clamp((t-.85)/.4))
        return mix(z0, 2.1, q), (mix(CLOSE[1], 285, q), mix(CLOSE[2], 580, q))
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 7.), (T_BOOM, 4.), (T_DROP, 12.), (T_GRAB, 5.), (T_CLOCK, 7.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    backdrop(p, t)
    if not (T_GRAB <= t < T_EAT[1]+.3):
        cake(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#4e342e', a=.35)
    if t >= T_DROP:
        dumbbell(p, *db_pos(t, s))
    draw_actor(im, s, z, off, halo=(70, 80, 170), strength=.7)
    if t < T_DROP:
        dumbbell(p, *db_pos(t, s))
    if T_GRAB <= t < T_EAT[1]+.3:                                                     # eating: cake in front, crumbs fly
        cake(p, t)
        if t >= T_EAT[0]:
            hx, hy = s['head']
            for k in range(8):
                ph = (t*5+k*.37) % 1
                cx = hx+20+40*ph*math.cos(k*1.7)
                cy = hy+10-30*ph+60*ph*ph
                p.ellipse((cx-3, cy-3, cx+3, cy+3), '#8d5524')
    if SAY2[0]-.3 <= t < SAY2[1]+.2:                                                  # stuffed cheeks
        hx, hy = s['head']
        for dx in (-6, 18):
            p.ellipse((hx+dx-9, hy+14, hx+dx+9, hy+30), '#f8bbd0', stroke=INK, width=.8)
    if t < SAY1[1]:                                                                   # nervous sweat drop
        hx, hy = s['head']
        dy = (t*40) % 14
        p.poly([(hx-30, hy-14+dy), (hx-35, hy-2+dy), (hx-25, hy-2+dy)], '#4fc3f7', stroke=INK, width=.8)
        p.ellipse((hx-35, hy-6+dy, hx-25, hy+4+dy), '#4fc3f7', stroke=INK, width=.8)
    if T_EAT[0] <= t < T_EAT[1]+.6:                                                   # cream on his face
        hx, hy = s['head']
        p.ellipse((hx+8, hy+10, hx+22, hy+20), '#fff8e1', stroke=INK, width=.8)
    impact(im, (290, 560), t, .3, z, off, size=34, color=(255, 216, 77))
    impact(im, DB_FLOOR, t, T_DROP, z, off, size=40)
    impact(im, (CAKE[0], CAKE[1]-60), t, T_GRAB, z, off, size=30, color=(255, 122, 69))
    impact(im, (330, 400), t, T_CLOCK, z, off, size=30)
    speed_lines(im, t, T_GRAB-.1, T_GRAB+.25, direction=1)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=SAY1[1]+.15, hit=.05, lines=[(196, 46, [('"NEW YEAR, ', WHITE), ('NEW ME!"', GOLD)], 0)]),
    dict(start=T_NO, end=T_NO+.7, hit=T_NO+.05, lines=[(640, 50, [('"no... no... ', WHITE), ('NO—"', GOLD)], 0)]),
    dict(start=SAY2[0], end=SAY2[1]+.15, hit=SAY2[0]+.05, lines=[(262, 34, [('"...new me starts ', WHITE),
                                                                          ('Monday."', GOLD)], 0)]),
    dict(start=T_CLOCK+.05, end=T_END-.05, hit=T_CLOCK+.1, lines=[(118, 46, [('LASTED ', WHITE), ('3 MINUTES.', GOLD)], 0)]),
]


KEYS = keys()


# ================================================================ sound

import sound as S  # noqa: E402
from sound import tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, click_metal, bell_ring  # noqa: E402


def syllable(d, f0, f1, vowel):
    """One cartoon-babble syllable: a buzzy voice through a vowel formant (no words, no external TTS)."""
    t = tt(d)
    f = f0+(f1-f0)*t/d+18*np.sin(2*np.pi*9*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k**.8 for k in range(1, 9))
    lo, hi = {'a': (700, 1300), 'e': (450, 2100), 'i': (280, 2600), 'o': (420, 900), 'u': (300, 800)}[vowel]
    out = bp(v, lo*.7, hi*1.3)*.6+bp(v, 150, 500)*.3
    return fade(out, .012, .03)


def babble(spec, base=430):
    """spec: list of (duration, pitch factor, vowel) — one per syllable of the subtitle."""
    out = []
    for d, pf, vw in spec:
        out.append(syllable(d, base*pf, base*pf*.94, vw))
        out.append(np.zeros(int(.025*S.SR)))
    return np.concatenate(out)


LINE1 = [(.11, 1.0, 'u'), (.13, 1.1, 'i'), (.16, 1.25, 'a'),          # NEW YEAR,
         (.11, 1.05, 'u'), (.12, 1.15, 'i'), (.28, 1.45, 'e')]         # NEW ME!
LINE2 = [(.11, .8, 'u'), (.11, .82, 'i'), (.12, .8, 'a'), (.12, .78, 'e'),   # (mouth full) new me starts
         (.16, .9, 'a'), (.3, .7, 'e')]                                          # Mon-day


def munch(d=.12):
    return fade(bp(noise(d), 300, 1800)*.6, .005, .04)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 60, .6), 0.0, .6, 0, 'hook hit on frame 0', 'foley')
    add(fx, babble(LINE1), .05, .55, 0, 'Stick SAYS "New year, new me!" (synthesized cartoon babble)', 'voice')
    add(fx, whoosh(.4, 300, 2500), T_BOOM-.25, .3, .4, 'firework rises', 'foley')
    add(fx, thump(.5, 50, .8), T_BOOM, .45, .4, 'firework boom', 'foley')
    for at in T_CURLS:
        add(fx, voice_grunt(at), at, .3, 0, None, 'voice')
    add(fx, thump(.45, 55, .9), T_DROP, .9, -.2, 'THUD: the dumbbell drops', 'foley')
    add(fx, clunk(.2, 180), T_DROP+.02, .5, -.2, None, 'foley')
    add(fx, babble([(.18, .7, 'a'), (.18, .65, 'a')]), T_DROP+.2, .3, 0, 'Stick: pants (babble)', 'voice')
    add(fx, bell_ring(1.0), T_GLOW, .25, .3, 'the cake glows (angelic shimmer)', 'foley')
    add(fx, babble([(.12, 1.1, 'o'), (.14, 1.25, 'o'), (.2, 1.5, 'o')]), T_NO, .45, 0, 'Stick: "no, no, no" (babble)', 'voice')
    add(fx, whoosh(.25, 600, 3000), T_GRAB-.1, .45, .3, 'lunge', 'foley')
    t0 = T_EAT[0]
    while t0 < T_EAT[1]:
        add(fx, munch(), t0, .5, .3, 'munch' if t0 == T_EAT[0] else None, 'foley')
        t0 += .18
    add(fx, lp(babble(LINE2, base=330), 900)*1.6, SAY2[0]+.05, .5, 0, 'Stick SAYS "...new me starts Monday." (mouth full)', 'voice')
    add(fx, click_metal(.04, 1800), T_CLOCK, .5, -.3, 'clock tick', 'foley')
    add(fx, thump(.3, 70, .6), T_CLOCK, .55, 0, 'LASTED 3 MINUTES sting', 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def voice_grunt(at):
    t = tt(.18)
    f = 220+40*np.sin(2*np.pi*5*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    return fade(bp(sum(np.sin(k*ph)/k for k in range(1, 6)), 150, 1500)*.5, .01, .05)


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='living room room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/132
    t0, b = 0., 0
    while t0 < T_DROP-.05:
        add(mus, pluck(midi([60, 64, 67, 72][b % 4]), .3, .9), t0, .2, .2*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    t0, b = T_GLOW, 0
    while t0 < T_CLOCK-.05:
        add(mus, pluck(midi([65, 69, 72, 69][b % 4]), .35, .8), t0, .18, .2*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64)], DURATION-T_CLOCK), T_CLOCK, .4, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: perky workout plucks, a sweet waltz-ish loop for the '
                       'cake, a sad chord on 00:03', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261231)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
