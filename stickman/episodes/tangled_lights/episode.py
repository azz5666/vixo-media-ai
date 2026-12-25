"""Stick vs the tangled Christmas lights: "JUST UNTANGLE?!"

Frame 0 (cold open): close-up — Stick mid-struggle, the string of lights coiling around him.
Cut to "5 MIN EARLIER": a giant tangled ball of lights. He pulls one end — the knot tightens. He shakes it — it loops
his arm. He spins to unwind it — it wraps him head to toe (speed lines). He hops, topples (THUD). Wriggling on the
floor, the plug end slides into the wall socket — CLICK: every bulb lights up. He stands, glowing like a perfect
Christmas tree. "...NAILED IT." Signature ending: stage.cap_fix + stick_logo.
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
BULBS = ['#ffeb3b', '#ff5252', '#40c4ff', '#69f0ae', '#ff80ab']

COLD = 1.0
T_PULL = 1.9
T_SHAKE = 2.6
T_SPIN0, T_SPIN1 = 3.3, 4.5
S_COLD = 4.3
T_HOP = 4.7
T_FALL = 5.2
T_PLUG = 6.3
T_STAND = 6.9
T_STAR = 7.65
T_END = 8.5
DURATION = 9.4

OUTLET = (476, 776)
H = (250, 672)
FEET = ((238, GROUND), (262, GROUND))
LIE_H = (350, 792)
LIE_FEET = ((442, GROUND-2), (460, GROUND))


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


# ================================================================ story state

def wrap(t):
    """How much of Stick is wrapped (0..1)."""
    if t < COLD:
        return wrap(S_COLD+t*.3)
    if t < T_SHAKE:
        return 0.
    if t < T_SPIN0:
        return .15*ease((t-T_SHAKE)/.4)
    if t < T_SPIN1:
        return mix(.15, 1., ease((t-T_SPIN0)/(T_SPIN1-T_SPIN0)))
    return 1.


def lit(t):
    return t >= T_PLUG and t >= COLD


def ball_size(t):
    if t < COLD:
        return ball_size(S_COLD)
    return 46*(1-wrap(t))+(8 if T_PULL <= t < T_SHAKE else 0)


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -94, (300, 600), (220, 610), FEET, 8)),
         (COLD-.001, KF(H, -94, (300, 600), (220, 610), FEET, 8)),
         (COLD, KF(H, -90, (300, 620), (284, 630), FEET, -2)),                       # holds the ball
         (T_PULL-.1, KF(H, -88, (300, 620), (284, 630), FEET, -4)),
         (T_PULL+.2, KF(H, -96, (310, 620), (196, 610), FEET, 6)),                    # pulls one end
         (T_SHAKE, KF(H, -90, (300, 600), (284, 610), FEET, 0)),
         (T_SHAKE+.15, KF(H, -90, (310, 560), (290, 570), FEET, 4)),                  # shakes it
         (T_SHAKE+.3, KF(H, -90, (300, 640), (284, 650), FEET, -4)),
         (T_SHAKE+.45, KF(H, -90, (310, 560), (290, 570), FEET, 4)),
         (T_SPIN0, KF(H, -90, (300, 600), (220, 600), FEET, 0))]
    ts = T_SPIN0+.1
    i = 0
    while ts < T_SPIN1:                                                               # spins: arms pinned closer each turn
        q = (ts-T_SPIN0)/(T_SPIN1-T_SPIN0)
        a = (1 if i % 2 else -1)
        k.append((ts, KF(H, -90+3*a, (mix(310, 272, q), mix(600, 680, q)), (mix(206, 232, q), mix(600, 680, q)),
                         FEET, 4*a)))
        ts += .15
        i += 1
    k += [
        (T_SPIN1, KF(H, -92, (272, 690), (232, 690), FEET, 0)),                      # wrapped tight
        (T_HOP-.1, KF(H, -92, (272, 690), (232, 690), FEET, -6)),
        (T_HOP+.1, KF((250, 656), -92, (272, 672), (232, 672), ((238, GROUND-16), (262, GROUND-16)), 6)),             # hop
        (T_HOP+.25, KF(H, -96, (270, 690), (230, 690), FEET, 10)),
        (T_FALL-.05, KF((280, 690), -120, (250, 690), (230, 700), ((270, GROUND), (296, GROUND)), 12)),
        (T_FALL, KF(LIE_H, -178, (280, 800), (270, 806), LIE_FEET, 6)),              # THUD, on his back
        (T_PLUG-.4, KF(LIE_H, -176, (278, 798), (268, 804), LIE_FEET, 2)),
        (T_PLUG-.2, KF((356, 792), -178, (282, 800), (272, 806), ((454, GROUND-2), (470, GROUND)), 6)),   # wriggle
        (T_PLUG, KF(LIE_H, -178, (280, 800), (270, 806), LIE_FEET, 4)),
        (T_STAND-.15, KF((280, 740), -120, (250, 720), (240, 730), ((300, GROUND), (324, GROUND)), 0)),
        (T_STAND, KF(H, -90, (272, 690), (232, 690), FEET, 0)),                      # stands, glowing
        (7.3, KF(H, -86, (276, 686), (236, 686), FEET, -6)),
        (T_END, KF(H, -90, (272, 690), (232, 690), FEET, 0)),
        (DURATION, KF(H, -90, (272, 692), (232, 692), FEET, 0)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (COLD, 'happy'), (T_PULL+.2, 'shock'), (T_SHAKE, 'angry'), (T_SPIN0, 'angry'),
        (T_SPIN1, 'shock'), (T_FALL, 'tired'), (T_PLUG, 'shock'), (T_STAND, 'grin'), (7.6, 'smug')]
LOOK = [(0, (1, .2)), (COLD, (1, .4)), (T_PULL, (-1, 0)), (T_SPIN1, (0, 1)), (T_FALL, (0, -1)), (T_PLUG, (1, .5)),
        (T_STAND, (1, 0))]


def hero(t):
    face = 1
    s = finish_state(sample(t, KEYS, knee_bend=1), face)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, T_PULL+.2, t, amount=.12)
    s = stretch(s, T_HOP, t, amount=.18)
    s = squash(s, T_FALL, t, amount=.25)
    s = stretch(s, T_PLUG, t, amount=.15)
    s = squash(s, T_STAND, t, amount=.12)
    s = squash(s, T_STAR, t, amount=.15)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ the lights

def body_axis(s, u):
    """Point along the body: u=0 between the feet, .45 at the hip, 1 at the shoulder."""
    f = point(s['foot'], s['farfoot'], .5)
    if u < .45:
        return point(f, s['hip'], u/.45)
    return point(s['hip'], s['shoulder'], (u-.45)/.55)


def coil(p, s, t):
    w = wrap(t)
    if w <= 0:
        return
    on = lit(t)
    pts = []
    n = int(140*w)+2
    for i in range(n):
        u = i/139
        ax, ay = body_axis(s, u)
        bx, by = body_axis(s, min(1, u+.01))
        dx, dy = bx-ax, by-ay
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy/L, dx/L
        wob = 30*math.sin(u*2*math.pi*7)
        pts.append((ax+nx*wob, ay+ny*wob))
    p.line(pts, '#1b5e20', 3.2)
    for i in range(0, len(pts), 7):
        x, y = pts[i]
        col = BULBS[(i//7) % len(BULBS)]
        blink = on and ((t*4+i//7) % 3 > .6)
        p.ellipse((x-5, y-6, x+5, y+6), col, stroke=INK, width=.8)
        if on and not blink:
            p.glow(x, y, 9, col, .35)
        if blink:
            p.glow(x, y, 16, col, .6)


def ball(p, t, s):
    r = ball_size(t)
    if r < 4:
        return
    hx, hy = point(s['hand'], s['farhand'], .5) if t < T_SPIN0 or t < COLD else s['hand']
    cx, cy = hx, hy+r*.4
    rng = np.random.default_rng(7)
    for k in range(14):
        a0 = rng.random()*6.28
        rr = r*(.4+.6*rng.random())
        pts = [(cx+rr*math.cos(a0+j*.35)*(1+.15*math.sin(j+t*6)), cy+rr*.8*math.sin(a0+j*.35)) for j in range(14)]
        p.line(pts, '#2e7d32', 2.4)
    for k in range(12):
        a = k*.52+t*.5
        x, y = cx+r*.7*math.cos(a), cy+r*.55*math.sin(a*1.3)
        p.ellipse((x-4, y-5, x+4, y+5), BULBS[k % 5], stroke=INK, width=.6)
    if t >= COLD and T_PULL <= t:                                                     # the loose end to his far hand
        fx, fy = s['farhand']
        p.line([(cx-r*.6, cy), ((cx+fx)/2, cy+30), (fx, fy)], '#1b5e20', 3)


def plug(p, t, s):
    if t < COLD:
        return
    f = point(s['foot'], s['farfoot'], .5)
    if t < T_FALL:
        end = (f[0]+60, GROUND-4)
    elif t < T_PLUG:
        q = ease(clamp((t-(T_PLUG-.5))/.5))
        end = (mix(f[0]+10, OUTLET[0]-10, q), mix(GROUND-4, OUTLET[1], q))
    else:
        end = (OUTLET[0]-8, OUTLET[1])
    if wrap(t) <= 0 and t < T_FALL:
        return
    p.line([f, ((f[0]+end[0])/2, GROUND-2), end], '#1b5e20', 3)
    p.rect((end[0]-12, end[1]-6, end[0]+2, end[1]+6), '#eeeeee', stroke=INK, width=1)
    p.line([(end[0]+2, end[1]-3), (end[0]+8, end[1]-3)], '#9e9e9e', 2)
    p.line([(end[0]+2, end[1]+3), (end[0]+8, end[1]+3)], '#9e9e9e', 2)


def outlet(p):
    x, y = OUTLET
    p.rect((x-4, y-18, x+20, y+18), '#f5f5f5', stroke=INK, width=1.5, radius=3)
    p.rect((x+4, y-8, x+7, y-2), INK)
    p.rect((x+4, y+2, x+7, y+8), INK)


def backdrop(p, t):
    p.rect((-20, -400, 560, GROUND), '#3949ab' if not lit(t) else '#283593')
    for x in range(-20, 560, 46):
        p.line([(x, 300), (x, GROUND)], '#3442a0', 2)
    p.rect((30, 360, 190, 500), '#1a237e', stroke='#f5f5f5', width=8)
    for k in range(9):
        p.ellipse((44+k*16, 372+(k*41) % 120, 48+k*16, 376+(k*41) % 120), '#ffffff')
    p.rect((-20, GROUND, 560, 980), '#8d6e63')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#7b5e54', 1.2)
    shell(p, 110, 840, 1.2)


CLOSE = (2.5, 262, 560)
CAM = [(COLD, (1.6, 270, 620)), (T_PULL, (1.9, 262, 600)), (T_SHAKE+.5, (1.7, 270, 610)), (T_SPIN0, (1.7, 270, 620)),
       (T_SPIN1, (2.0, 262, 600)), (T_FALL, (1.4, 300, 700)), (T_PLUG-.5, (1.45, 300, 710)), (T_PLUG+.1, (1.5, 310, 710)),
       (T_STAND+.2, (1.6, 270, 620)), (T_END, (2.0, 262, 590)), (DURATION, (2.1, 262, 586))]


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
    backdrop(p, t)
    outlet(p)
    if lit(t):
        p.glow(s['hip'][0], s['hip'][1]-60, 170, '#fff59d', .35)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#6d4c41', a=.35)
    draw_actor(im, s, z, off, halo=(57, 73, 171), strength=.7)
    coil(p, s, t)
    if t < T_SPIN1 or t < COLD:
        ball(p, t, s)
    plug(p, t, s)
    if t >= T_STAR-.35 and t >= COLD:                                          # tree-topper star drops on his cap
        q = ease(clamp((t-(T_STAR-.35))/.35))
        hx, hy = s['head']
        sx, sy = hx-2, mix(hy-300, hy-50, q*q)
        pts = []
        for k in range(10):
            r = 18 if k % 2 == 0 else 8
            a = math.radians(-90+k*36)
            pts.append((sx+r*math.cos(a), sy+r*math.sin(a)))
        p.poly(pts, '#ffd600', stroke='#c79100', width=1.5)
        p.glow(sx, sy, 30, '#fff59d', .6)
    if lit(t) and t < T_PLUG+.4:
        q = (t-T_PLUG)/.4
        p.glow(OUTLET[0], OUTLET[1], 40+80*q, '#ffffff', .8*(1-q))
    if t >= COLD:
        impact(im, (s['hip'][0]-40, GROUND-10), t, T_FALL, z, off, size=44)
        impact(im, OUTLET, t, T_PLUG, z, off, size=26, color=(255, 255, 255))
        impact(im, (s['head'][0], s['head'][1]-50), t, T_STAR, z, off, size=30)
        speed_lines(im, t, T_SPIN0, T_SPIN1, direction=1)
    return im


SHAKES = ((T_PULL+.2, 4.), (T_FALL, 12.), (T_PLUG, 6.), (T_STAR, 6.))


def frame(t, width=1080):
    if t < COLD:
        im = story_frame(t, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shakes=((0., 8.),))
        speed_lines(im, t, 0., COLD, direction=1)
    else:
        im = story_frame(t, width, shakes=SHAKES)
    pp = Painter(im)
    if COLD+.04 <= t < 1.8:
        pp.rect((60, 100, 480, 150), BRAND_O, radius=10, a=.92)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(124, 56, [('JUST', WHITE)], 0),
                                                 (196, 76, [('UNTANGLE?!', GOLD)], .05)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('5 MIN EARLIER', WHITE)], 0)]),
    dict(start=T_PULL+.2, end=T_SHAKE, hit=T_PULL+.25, lines=[(124, 64, [('TIGHTER?!', GOLD)], 0)]),
    dict(start=T_SPIN0+.1, end=T_SPIN1, hit=T_SPIN0+.15, lines=[(124, 66, [('SPIN IT?', WHITE)], 0)]),
    dict(start=T_STAR+.15, end=DURATION+1, hit=T_STAR+.2, lines=[(124, 72, [("I'M THE TREE.", GOLD)], 0)]),
    dict(start=T_STAND+.1, end=T_STAR+.1, hit=T_STAND+.15, lines=[(124, 72, [('...NAILED IT.', GOLD)], 0)]),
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


def rattle(d):
    t = tt(d)
    return fade(bp(noise(d), 2000, 7000)*(.5+.5*np.abs(np.sin(2*np.pi*9*t)))*.6, .02, .05)


def sparkle(d=1.0):
    out = np.zeros(int(d*S.SR))
    rng = np.random.default_rng(4)
    for k in range(18):
        c = click_metal(.03, 2800+int(rng.integers(0, 2400)))
        i = int(rng.random()*(len(out)-len(c)))
        out[i:i+len(c)] += c*.4
    return fade(out, .01, .1)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0', 'foley')
    add(fx, rattle(COLD), 0.0, .4, .2, 'light bulbs rattle as the wire coils', 'foley')
    add(fx, voice(.6, 480, 620, vib=30), .1, .26, 0, 'Stick: struggling yelp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 5 minutes earlier', 'foley')
    add(fx, voice(.3, 340, 420), COLD+.2, .2, 0, 'Stick: confident hum (wordless)', 'voice')
    add(fx, whoosh(.2, 600, 2500), T_PULL, .35, -.2, 'yank', 'foley')
    add(fx, clunk(.12, 300), T_PULL+.2, .4, 0, 'the knot tightens', 'foley')
    add(fx, rattle(.6), T_SHAKE, .45, 0, 'shakes the ball', 'foley')
    add(fx, voice(.4, 260, 200), T_SHAKE+.1, .22, 0, 'Stick: frustrated growl (wordless)', 'voice')
    add(fx, rattle(T_SPIN1-T_SPIN0), T_SPIN0, .45, 0, 'spinning, the wire wraps around him', 'foley')
    for k in range(6):
        add(fx, whoosh(.15, 500, 2500), T_SPIN0+k*.2, .3, (-1)**k*.3)
    add(fx, voice(.4, 520, 640), T_SPIN1, .24, 0, 'Stick: muffled mmph (wordless)', 'voice')
    add(fx, thump(.15, 120, .4), T_HOP+.1, .5, 0, 'hop', 'foley')
    add(fx, thump(.4, 55, .8), T_FALL, .8, 0, 'THUD: topples over', 'foley')
    add(fx, rattle(.4), T_PLUG-.4, .3, .3, 'wriggles', 'foley')
    add(fx, click_metal(.05, 1500), T_PLUG, .6, .3, 'CLICK: plug in', 'foley')
    add(fx, sparkle(1.2), T_PLUG+.05, .5, 0, 'every bulb lights up: shimmer', 'foley')
    add(fx, bell_ring(1.2), T_PLUG+.1, .3, 0, None, 'foley')
    add(fx, voice(.5, 360, 520), T_STAND+.1, .22, 0, 'Stick: proud ta-daa (wordless)', 'voice')
    add(fx, whoosh(.3, 400, 2000)[::-1].copy(), T_STAR-.3, .35, 0, 'a star drops from above', 'foley')
    add(fx, bell_ring(.9), T_STAR, .4, 0, 'BONK-ting: the star lands on his cap', 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='living room room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/128
    chords = [(60, 64, 67), (65, 69, 72), (57, 60, 64), (67, 71, 74)]
    t0, b = COLD, 0
    while t0 < T_FALL-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .3, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_FALL-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .1, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_PLUG), T_PLUG, .3, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: busy festive plucks that stop at the fall; a '
                       'bright shimmering chord when the lights come on', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261230)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
