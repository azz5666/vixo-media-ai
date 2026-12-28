"""Reserve: "1 BAR LEFT..." (shared pain: the Wi-Fi drops to one bar). Biscuit wins.

Frame 0: Stick (face whole, panic) holds his phone up high, right next to his face: one Wi-Fi bar and a spinning
buffering wheel. One caption: ONE BAR LEFT...
He walks the room with the phone in the air: 1 bar, 0 bars, climbs a chair: NO SIGNAL. A happy video sound — Biscuit
lies on his bed right next to the router, watching dog videos on a tablet: FULL bars. Stick tiptoes onto the bed: FULL!
Biscuit stretches and shoves him off with his paws. 1 bar again. BISCUIT WON AGAIN. Signature ending: cap_fix + logo.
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

COLD = 1.0
T_WALK = (1.0, 1.5)
T_CHAIR = 2.0
T_NOSIG = 2.25
T_HEAR = 2.7
T_TIPTOE = 3.3
T_FULL = 3.9
T_SHOVE = 4.55
T_LAND = 4.8
T_REACH = 5.4
T_PAW = 6.0
T_WON = 6.4
T_END = 7.6
T_BWINK = 8.35
DURATION = 9.2

H = (170, 672)
FEET = ((158, GROUND), (182, GROUND))
CHAIR = (140, GROUND)
BED = (410, GROUND)
ROUTER = (500, 700)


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


def bars(t):
    if t < COLD:
        return 1
    if t < T_WALK[1]:
        return 1
    if t < T_CHAIR:
        return 0
    if t < T_TIPTOE+.4:
        return 0 if t < T_HEAR else 1
    if t < T_SHOVE+.2:
        return 4
    return 1


# ================================================================ Stick

LIE_H = (300, 800)
LIE_FEET = ((210, GROUND), (230, GROUND))


def keys():
    up = KF(H, -92, (236, 520), (140, 620), FEET, -8)
    k = [(0., up), (.3, KF((174, 668), -96, (230, 488), (140, 600), ((162, GROUND-8), (186, GROUND-8)), -12)),   # stretches up
         (.65, KF(H, -92, (234, 514), (140, 620), FEET, -8)), (COLD-.001, KF(H, -92, (236, 510), (140, 620), FEET, -8))]
    for n, at in enumerate((1.0, 1.25, 1.5, 1.75)):                                    # walks around, phone up
        x = 170+30*n
        k.append((at, KF((x, 672), -92, (x+64, 500), (x-30, 620), ((x-12, GROUND-(10 if n % 2 else 0)),
                                                                   (x+12, GROUND-(0 if n % 2 else 10))), -8)))
    k += [(T_CHAIR-.1, KF((180, 640), -90, (230, 520), (130, 600), ((166, GROUND-50), (190, GROUND-50)), -6)),
          (T_CHAIR, KF((150, 612), -92, (210, 430), (110, 560), ((138, GROUND-60), (162, GROUND-60)), -12)),        # on the chair
          (T_NOSIG+.1, KF((150, 616), -96, (200, 440), (110, 560), ((138, GROUND-60), (162, GROUND-60)), 8)),
          (T_HEAR, KF((150, 612), -90, (190, 560), (120, 580), ((138, GROUND-60), (162, GROUND-60)), 0)),
          (T_TIPTOE-.2, KF((230, 672), -92, (260, 600), (200, 620), ((218, GROUND-6), (242, GROUND)), 0)),
          (T_TIPTOE, KF((300, 672), -92, (330, 600), (270, 620), ((288, GROUND), (312, GROUND-6)), 0)),
          (T_FULL-.15, KF((362, 712), -94, (400, 600), (330, 650), ((342, GROUND), (376, GROUND)), 4)),          # on the bed edge
          (T_FULL, KF((366, 708), -100, (400, 520), (320, 560), ((342, GROUND), (376, GROUND)), 8)),           # FULL!
          (T_SHOVE, KF((366, 708), -100, (400, 524), (320, 560), ((342, GROUND), (376, GROUND)), 8)),
          (T_SHOVE+.12, KF((330, 720), -120, (260, 620), (360, 600), ((330, GROUND-30), (360, GROUND-10)), 10)),   # shoved
          (T_LAND, KF(LIE_H, -172, (194, 800), (250, 812), LIE_FEET, 6)),                   # tumbles on the floor
          (T_REACH-.2, KF(LIE_H, -172, (196, 800), (252, 812), LIE_FEET, 6)),
          (T_REACH, KF(LIE_H, -175, (196, 806), (252, 812), LIE_FEET, 4)),
          (T_PAW+.4, KF(LIE_H, -175, (196, 806), (252, 812), LIE_FEET, 4)),
          (T_PAW+.8, KF((250, 672), -90, (300, 560), (220, 650), ((238, GROUND), (262, GROUND)), 0)),          # 1 bar again
          (T_END-.2, KF((250, 672), -90, (300, 556), (220, 650), ((238, GROUND), (262, GROUND)), 0)),
          (DURATION, KF((250, 672), -90, (300, 560), (220, 652), ((238, GROUND), (262, GROUND)), 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'panic'), (COLD+.3, 'determined'), (T_NOSIG, 'rage'), (T_HEAR, 'neutral'), (T_TIPTOE, 'smug'),
        (T_FULL, 'love'), (T_SHOVE+.1, 'shock'), (T_LAND, 'sad'), (T_PAW+.8, 'tired')]
LOOK = [(0, (1, -1)), (COLD, (1, -1)), (T_HEAR, (1, .4)), (T_FULL, (1, -1)), (T_LAND, (1, 0)), (T_PAW+.8, (1, .3))]
FACING = [(0, 1), (T_LAND, -1), (T_PAW+.8, 1)]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), track(t, FACING))
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, .3, t, amount=.14)
    s = squash(s, T_CHAIR, t, amount=.1)
    s = stretch(s, T_NOSIG, t, amount=.12)
    s = stretch(s, T_FULL, t, amount=.14)
    s = squash(s, T_LAND, t, amount=.16)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ props

def wifi_icon(p, x, y, n, size=1., col='#23232b'):
    for k in range(4):
        r = (6+k*6)*size
        c = col if k < max(1, n) and (k < n or n > 0) else '#cfd8dc'
        if k >= n:
            c = '#cfd8dc'
        p.d.arc([*p.p((x-r, y-r)), *p.p((x+r, y+r))], 225, 315, fill=c, width=max(1, round(3*size*p.scale*p.zoom)))
    p.ellipse((x-2*size, y-2*size, x+2*size, y+2*size), col if n > 0 else '#cfd8dc')


def phone(p, s, t, big=False):
    x, y = s['hand']
    w, h = (46, 80) if big else (16, 28)
    p.rect((x-w/2, y-h-4, x+w/2, y+4), '#263238', radius=4)
    p.rect((x-w/2+2, y-h-1, x+w/2-2, y+1), '#e3f2fd', radius=3)
    n = bars(t)
    wifi_icon(p, x, y-h*.55, n, size=1.4 if big else .5, col='#1e88e5' if n >= 3 else '#e53935')
    if n <= 1:                                                                          # buffering wheel
        cx, cy = x, y-h*.2
        for k in range(8):
            a = k*math.pi/4-t*8
            r0, r1 = (6, 12) if big else (2, 4)
            p.line([(cx+r0*math.cos(a), cy+r0*math.sin(a)), (cx+r1*math.cos(a), cy+r1*math.sin(a))],
                   (int(80+170*k/8),)*3, 1.6 if big else 1)


def chair(p):
    x, y = CHAIR
    p.rect((x-30, y-60, x+30, y-50), '#8d6e63', stroke='#5d4037', width=2)
    p.rect((x+22, y-130, x+30, y-50), '#8d6e63', stroke='#5d4037', width=2)
    for lx in (-26, 20):
        p.rect((x+lx, y-50, x+lx+6, y), '#6d4c41')


def router(p, t):
    x, y = ROUTER
    p.rect((x-50, y+20, x+30, y+116), '#a1887f', stroke='#6d4c41', width=2)            # side table
    p.rect((x-40, y-6, x+20, y+20), '#37474f', radius=4)
    for ax in (-32, 12):
        p.line([(x+ax, y-6), (x+ax-4, y-40)], '#37474f', 3)
    for k in range(3):
        on = int(t*6+k) % 3 != 0
        p.ellipse((x-30+k*12, y+4, x-24+k*12, y+10), '#76ff03' if on else '#33691e')
    for k in range(3):                                                                  # signal waves
        q = ((t*.9+k/3) % 1)
        r = 20+40*q
        p.d.arc([*p.p((x-10-r, y-20-r)), *p.p((x-10+r, y-20+r))], 200, 340,
                fill=(30, 136, 229, round(200*(1-q))), width=max(1, round(2*p.scale*p.zoom)))


def bed_and_biscuit(p, t):
    x, y = BED
    p.ellipse((x-80, y-30, x+80, y+10), '#5c6bc0', stroke='#3949ab', width=2)
    p.ellipse((x-64, y-26, x+64, y+2), '#9fa8da')
    p.ellipse((x+34, y-44, x+84, y-20), '#c5cae9', stroke='#3949ab', width=1.5)                 # pillow
    shoving = T_SHOVE <= t < T_SHOVE+.35
    mood = 'wink' if t >= T_BWINK else ('happy' if shoving else ('bliss' if T_HEAR <= t < T_FULL else 'smug'))
    if T_PAW <= t < T_PAW+.6:
        mood = 'smug'
    draw_dog(p, x+20, y-8, t, mode='stand' if shoving else 'sit', look=-1, mood=mood, scale=1.3)
    tx, ty = x-60, y-14                                                                 # the tablet in front of him: full bars
    p.rect((tx-16, ty-40, tx+30, ty), '#263238', radius=4)
    p.rect((tx-13, ty-37, tx+27, ty-3), '#fff3e0', radius=3)
    wifi_icon(p, tx+7, ty-14, 4, .55, '#1e88e5')
    p.poly([(tx+2, ty-30), (tx+2, ty-18), (tx+12, ty-24)], '#e53935')


def room(p, t):
    p.rect((-20, -400, 560, GROUND), '#e8eaf6')
    for x in range(-20, 560, 40):
        p.line([(x, 300), (x, GROUND)], '#dfe2f1', 1.5)
    p.rect((240, 400, 360, 500), '#b3e5fc', stroke='#ffffff', width=6)
    p.rect((-20, GROUND, 560, 980), '#a1887f')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#8d6e63', 1.2)
    shell(p, 60, GROUND+26, 1.3)


# ================================================================ camera & frames

CAM = [(COLD, (1.45, 230, 600)), (T_CHAIR, (1.5, 200, 570)), (T_HEAR-.02, (1.5, 200, 570)), (T_HEAR, (2.4, BED[0]+30, BED[1]-80)),
       (T_TIPTOE-.25, (2.45, BED[0]+30, BED[1]-80)), (T_TIPTOE-.24, (1.45, 330, 620)), (T_FULL-.06, (1.6, 370, 620)), (T_FULL-.05, (2.6, 400, 520)), (T_FULL+.5, (2.6, 400, 520)), (T_FULL+.51, (1.5, 370, 620)),
       (T_LAND, (1.4, 300, 640)), (T_PAW-.12, (1.45, 300, 650)), (T_PAW-.1, (3.0, 300, GROUND-40)), (T_PAW+.5, (3.0, 290, GROUND-40)), (T_PAW+.51, (1.35, 330, 630)), (T_END, (1.45, 330, 640)), (T_BWINK-.02, (1.45, 330, 640)),
       (T_BWINK, (2.5, BED[0]+10, BED[1]-80)), (DURATION, (2.55, BED[0]+10, BED[1]-80))]


def camera(t):
    if t < COLD:
        return 2.35+.06*t, (190, 540)
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 8.), (.3, 6.), (T_NOSIG, 8.), (T_SHOVE+.1, 9.), (T_LAND, 9.), (T_PAW, 5.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    room(p, t)
    chair(p)
    router(p, t)
    bed_and_biscuit(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8d6e63', a=.3)
    draw_actor(im, s, z, off, halo=(150, 150, 190), strength=.9)
    if t < T_LAND or t >= T_PAW+.8:
        phone(p, s, t, big=t < COLD or T_FULL-.05 <= t < T_FULL+.5)
    if T_LAND <= t < T_PAW+.8:                                                          # phone on the floor, then pawed away
        q = clamp((t-T_PAW)/.3)
        px = mix(330, 250, q)
        p.rect((px-14, GROUND-26, px+14, GROUND), '#263238', radius=3)
        p.rect((px-12, GROUND-24, px+12, GROUND-2), '#e3f2fd', radius=2)
        wifi_icon(p, px, GROUND-12, 1, .4, '#e53935')
        if T_PAW-.1 <= t < T_PAW+.5:                                                    # Biscuit's paw
            p.ellipse((px+10, GROUND-18, px+34, GROUND-2), '#c58b4a', stroke=INK, width=1.2)
    pops = [(T_NOSIG, (s['head'][0]+50, s['head'][1]-60), 'NO SIGNAL!', (229, 57, 53)),
            (T_FULL+.05, (s['head'][0]+40, s['head'][1]-70), 'FULL!', (67, 160, 71))]
    for at, xy, word, col in pops:
        if at <= t < at+.6:
            q = (t-at)/.6
            world_text(p, (xy[0], xy[1]-16*q), word, 26*(1+.5*max(0., 1-q*5)), (*col, round(255*min(1, (1-q)*3))),
                       stroke=2.5)
    impact(im, (s['hip'][0]-40, GROUND-30), t, T_LAND, z, off, size=40)
    impact(im, (s['hip'][0], s['hip'][1]-40), t, T_SHOVE+.1, z, off, size=30)
    impact(im, (BED[0]-50, BED[1]-50), t, T_SHOVE+.1, z, off, size=24)
    speed_lines(im, t, T_SHOVE, T_LAND, direction=-1)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(110, 54, [('ONE BAR ', WHITE), ('LEFT...', GOLD)], 0)]),
    dict(start=T_WON, end=DURATION+1, hit=T_WON+.05, lines=[(110, 56, [('BISCUIT', GOLD)], 0),
                                                          (176, 62, [('WON AGAIN.', WHITE)], .05)]),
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


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .65, 0, 'hook hit on frame 0', 'foley')
    add(fx, err(), 0.0, .45, 0, 'error bonk (audible on phones)', 'foley')
    add(fx, voice(.45, 560, 720, vib=25), .05, .26, 0, 'Stick: panicked whine (wordless)', 'voice')
    add(fx, whoosh(.25, 500, 2200), .3, .3, -.2, 'stretches the phone up', 'foley')
    for n in range(4):
        add(fx, click_metal(.02, 1500), 1.0+.25*n, .2, -.3, 'footsteps' if n == 0 else None, 'foley')
    add(fx, clunk(.2, 140), T_CHAIR, .45, -.4, 'climbs the chair', 'foley')
    add(fx, err(), T_NOSIG, .5, 0, 'NO SIGNAL', 'foley')
    add(fx, voice(.4, 300, 220, vib=30), T_NOSIG+.05, .24, 0, 'Stick: angry growl (wordless)', 'voice')
    for k in range(4):
        add(fx, blip(900+120*(k % 2), .1), T_HEAR+k*.15, .2, .4, 'dog video playing on the tablet' if k == 0 else None, 'foley')
    add(fx, bell_ring(.9), T_FULL, .4, .3, 'FULL bars chime', 'foley')
    add(fx, voice(.35, 520, 700), T_FULL+.05, .24, 0, 'Stick: yay (wordless)', 'voice')
    add(fx, whoosh(.3, 400, 1800), T_SHOVE, .35, .3, 'Biscuit shoves him off', 'foley')
    add(fx, thump(.3, 80, .6), T_LAND, .6, 0, 'tumbles to the floor', 'foley')
    add(fx, voice(.4, 600, 380), T_LAND+.05, .24, 0, 'Stick: oof (wordless)', 'voice')
    add(fx, click_metal(.03, 2000), T_PAW, .35, .2, 'paw pushes the phone away', 'foley')
    add(fx, blip(1800, .1), T_WON, .3, 0, 'caption pop', 'foley')
    add(fx, err(), T_PAW+.9, .3, 0, '1 bar again', 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    add(fx, bell_ring(.9, 2400), T_BWINK, .3, .3, 'Biscuit winks', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 400)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='room tone + router hum', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    t0, b = .2, 0
    while t0 < T_HEAR-.05:
        add(mus, pluck(midi([62, 65, 69, 65][b % 4]), .3, .8), t0, .12, 0)
        t0 += .25
        b += 1
    t0 = T_HEAR
    while t0 < DURATION-.3:
        add(mus, pluck(midi([72, 76, 79, 76][b % 4]), .25, 1.), t0, .1, .2)
        t0 += .2
        b += 1
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: anxious pluck, then a smug bounce by the router',
                       layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261235)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
