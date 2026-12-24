"""Stick vs the Christmas tree: "TIMBER?!"

Frame 0 (cold open): close-up — the fully decorated, glowing tree is falling straight onto Stick.
Cut to "10 MIN EARLIER": he puts the star on top — the tree leans left; he shoves it straight. A red ball — it leans
right. Balls left and right, faster and faster, the tree wobbles (speed lines)... and settles. "PERFECT." Lights on,
it glows, he steps back proud. Then he notices the star is a tiny bit crooked. "...JUST A TINY FIX." One tap —
creak — TIMBER: the tree crashes onto him. Pinned under it, lights blinking, star on his cap: "...PERFECT."
Signature ending: cap and wink. Voice: wordless sounds.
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
T_STAR = 1.75
T_PUSH1 = 2.75
T_BALL1, T_PUSH2 = 3.25, 3.95
RAPID = (4.45, 4.65, 4.85, 5.05)
T_SETTLE = 5.75
T_LIGHTS = 6.2
T_BACK = 6.5
T_NOTICE = 7.3
T_TAP = 7.95
T_FALL0, T_FALL1 = 8.15, 8.6
S_COLD = 8.38
T_PINNED = 8.7
T_WINK = 9.45
DURATION = 10.05

BASE = (340, 806)
H = (268, 672)
FEET = ((256, GROUND), (280, GROUND))
REST = ((300, 640), (288, 648))
SIT_H = (236, 784)
SIT_FEET = ((316, GROUND-4), (336, GROUND-4))

TIERS = [((-96, -24), (96, -24), (0, -132)), ((-76, -110), (76, -110), (0, -212)), ((-56, -192), (56, -192), (0, -262))]
STAR = (0, -270)
ORNAMENTS = [(T_BALL1, (-28, -150), '#e53935'), (RAPID[0], (14, -200), '#1e88e5'), (RAPID[1], (-40, -186), '#fdd835'),
             (RAPID[2], (24, -160), '#8e24aa'), (RAPID[3], (-16, -228), '#43a047')]
LIGHTS = [(-70, -40), (-30, -60), (20, -50), (60, -36), (-52, -120), (-10, -138), (36, -126), (-36, -200),
          (10, -214), (30, -232), (-80, -30), (78, -30)]


# ================================================================ helpers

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


# ================================================================ the tree

def tilt(t):
    """Tree angle in degrees (negative = leans left, toward Stick)."""
    if t < COLD:
        return tilt(S_COLD+t*.12)
    if t >= T_FALL0:
        q = clamp((t-T_FALL0)/(T_FALL1-T_FALL0))
        a = -78*q*q
        if t > T_FALL1:
            a = -78+3*math.sin((t-T_FALL1)*30)*math.exp(-(t-T_FALL1)*8)
        return a
    ks = [(COLD, 0), (T_STAR+.2, 0), (T_STAR+.5, -14), (T_PUSH1-.1, -14), (T_PUSH1+.1, 0), (T_BALL1+.2, 0),
          (T_BALL1+.45, 13), (T_PUSH2-.1, 13), (T_PUSH2+.1, 0)]
    a = keyed(t, ks)
    if RAPID[0] <= t < T_SETTLE:
        a += 10*math.sin((t-RAPID[0])*14)*(1-(t-RAPID[0])/(T_SETTLE-RAPID[0]))
    if T_TAP <= t < T_FALL0:
        a += -3*math.sin((t-T_TAP)*40)
    return a


def to_world(t, lp):
    a = math.radians(tilt(t))
    x, y = lp[0]*1.2, lp[1]*1.2
    return BASE[0]+x*math.cos(a)-y*math.sin(a), BASE[1]+x*math.sin(a)+y*math.cos(a)


def upright(lp):
    return BASE[0]+lp[0]*1.2, BASE[1]+lp[1]*1.2


def tree(p, t):
    W = lambda lp: to_world(t, lp)  # noqa: E731
    p.poly([W((-34, 0)), W((34, 0)), W((28, -14)), W((-28, -14))], '#b71c1c', stroke=INK, width=1.5)
    p.poly([W((-10, -12)), W((10, -12)), W((10, -30)), W((-10, -30))], '#6d4c41', stroke=INK, width=1.2)
    for i, tri in enumerate(TIERS):
        p.poly([W(v) for v in tri], ['#2e7d32', '#388e3c', '#43a047'][i], stroke='#1b5e20', width=2)
    on = t >= T_LIGHTS or t < COLD
    for k, lp in enumerate(LIGHTS):
        x, y = W(lp)
        col = ['#ffeb3b', '#ff5252', '#40c4ff', '#ff80ab'][k % 4]
        blink = on and (t >= T_PINNED and (t*4+k) % 2 < 1 or t < T_PINNED or t < COLD)
        p.ellipse((x-4, y-4, x+4, y+4), col if blink else '#5d4037')
        if blink and on:
            p.glow(x, y, 14, col, .55)
    for at, lp, col in ORNAMENTS:
        if t >= at+.05 or t < COLD:
            x, y = W(lp)
            p.line([W((lp[0], lp[1]-12)), (x, y-6)], '#9e9e9e', 1.2)
            p.ellipse((x-11, y-11, x+11, y+11), col, stroke=INK, width=1.2)
            p.ellipse((x-5, y-6, x-1, y-2), '#ffffff', a=.7)


def star_pos(t, s):
    if t < COLD or t >= T_PINNED:
        hx, hy = s['head']
        return hx-4, hy-46, -20
    if t < T_STAR:
        hx, hy = s['hand']
        return hx+8, hy-8, 0
    a = tilt(t)
    if T_NOTICE <= t < T_TAP:
        a += 30                                                                 # the crooked star
    if T_FALL0 <= t < T_PINNED:
        q = (t-T_FALL0)/(T_PINNED-T_FALL0)
        x, y = to_world(t, STAR)
        hx, hy = s['head']
        return mix(x, hx-4, q), mix(y, hy-46, q)-40*math.sin(math.pi*q), a
    x, y = to_world(t, STAR)
    return x, y, a + (30 if T_NOTICE <= t < T_TAP else 0)


def star(p, x, y, ang=0., glow=False):
    pts = []
    for k in range(10):
        r = 16 if k % 2 == 0 else 7
        a = math.radians(ang-90+k*36)
        pts.append((x+r*math.cos(a), y+r*math.sin(a)))
    p.poly(pts, '#ffd600', stroke='#c79100', width=1.5)
    if glow:
        p.glow(x, y, 30, '#fff59d', .6)


def ornament_in_hand(t):
    for at, lp, col in ORNAMENTS:
        if at-.35 <= t < at+.05:
            return col
    return None


# ================================================================ Stick

def keys():
    k = [(0., KF(SIT_H, -112, (300, 760), (200, 740), SIT_FEET, 10)),
         (COLD-.001, KF(SIT_H, -112, (300, 760), (200, 740), SIT_FEET, 10)),
         (COLD, KF(H, -90, (300, 600), REST[1], FEET, 0)),
         (T_STAR-.1, KF(H, -86, upright(STAR), REST[1], FEET, -10)),                  # star on top
         (T_STAR+.25, KF(H, -90, REST[0], REST[1], FEET, 0)),
         (T_PUSH1-.2, KF(H, -80, (318, 610), (306, 620), FEET, -4)),
         (T_PUSH1, KF(H, -76, (330, 606), (318, 616), FEET, -6)),                       # shove it straight
         (T_PUSH1+.3, KF(H, -90, REST[0], REST[1], FEET, 0))]
    for at, lp, col in ORNAMENTS:
        x, y = upright(lp)
        k.append((at-.3, KF(H, -88, (300, 610), REST[1], FEET, -4)))
        k.append((at, KF(H, -84, (x, y), REST[1], FEET, -6)))
    k += [
        (T_PUSH2-.2, KF(H, -80, (322, 600), (310, 612), FEET, -4)),
        (T_PUSH2, KF(H, -76, (332, 600), (318, 612), FEET, -6)),
        (T_SETTLE, KF(H, -92, REST[0], REST[1], FEET, 0)),
        (T_LIGHTS-.15, KF(H, -82, (330, 700), REST[1], FEET, -8)),                      # plugs the lights
        (T_LIGHTS+.1, KF(H, -90, REST[0], REST[1], FEET, 0)),
        (T_BACK, KF((236, 672), -94, (204, 600), (264, 600), ((224, GROUND), (248, GROUND)), 4)),    # proud
        (T_NOTICE, KF((236, 672), -92, (204, 600), (264, 600), ((224, GROUND), (248, GROUND)), -6)),
        (T_TAP-.25, KF(H, -86, (320, 576), REST[1], FEET, -8)),
        (T_TAP, KF(H, -84, upright(STAR), REST[1], FEET, -10)),                     # one tiny tap
        (T_FALL0+.1, KF(H, -100, (300, 500), (250, 500), FEET, 12)),                    # arms up
        (T_PINNED, KF(SIT_H, -112, (300, 760), (200, 740), SIT_FEET, 10)),              # pinned
        (T_WINK-.1, KF(SIT_H, -112, (300, 760), (200, 740), SIT_FEET, 8)),
        (T_WINK+.15, KF(SIT_H, -110, (300, 760), (214, 650), SIT_FEET, 6)),
        (DURATION, KF(SIT_H, -110, (300, 760), (216, 652), SIT_FEET, 4)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (COLD, 'happy'), (T_STAR+.5, 'shock'), (T_PUSH1+.1, 'neutral'), (T_BALL1+.45, 'angry'),
        (RAPID[0], 'angry'), (T_SETTLE, 'happy'), (T_LIGHTS+.1, 'grin'), (T_NOTICE, 'smug'), (T_TAP, 'neutral'),
        (T_FALL0, 'shock'), (T_PINNED+.3, 'tired'), (T_WINK, 'wink')]
LOOK = [(0, (0, -1)), (COLD, (1, -.4)), (T_STAR+.5, (1, -.6)), (T_SETTLE, (1, -.3)), (T_NOTICE, (1, -.8)),
        (T_FALL0, (0, -1)), (T_PINNED+.3, (1, 0)), (T_WINK, (-1, .1))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_WINK else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, T_STAR-.1, t, amount=.12)
    s = squash(s, T_PUSH1, t, amount=.12)
    s = stretch(s, T_FALL0+.05, t, amount=.2)
    s = squash(s, T_PINNED, t, amount=.22)
    return s


def state(t):
    return hero(t)


# ================================================================ set

def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#5c6bc0')
    for x in range(-20, 560, 46):
        p.line([(x, 300), (x, GROUND)], '#5363b5', 2)
    p.rect((40, 380, 190, 520), '#1a237e', stroke='#f5f5f5', width=8)                 # night window
    p.line([(115, 380), (115, 520)], '#f5f5f5', 5)
    for k in range(8):
        p.ellipse((52+k*17, 392+(k*37) % 110, 56+k*17, 396+(k*37) % 110), '#ffffff')
    p.rect((-20, GROUND, 560, 980), '#8d6e63')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#7b5e54', 1.2)
    p.rect((420, 770, 500, GROUND), '#c62828', stroke=INK, width=1.5)               # gift box
    p.line([(460, 770), (460, GROUND)], '#ffd600', 5)
    shell(p, 150, 840, 1.2)


CLOSE = (2.6, 246, 668)
MED = (1.45, 320, 620)
CAM = [(COLD, MED), (T_STAR, (1.6, 310, 590)), (T_PUSH2+.3, (1.6, 310, 600)), (RAPID[0], (1.75, 310, 610)),
       (T_SETTLE, (1.5, 320, 620)), (T_BACK, (1.45, 320, 620)), (T_NOTICE, (2.0, 320, 560)), (T_NOTICE+.3, (2.7, 326, 500)),
       (T_TAP+.15, (2.7, 326, 500)), (T_FALL0+.1, (1.5, 300, 650)), (T_PINNED+.2, (1.9, 260, 700)),
       (T_WINK, (2.3, 236, 690)), (DURATION, (2.4, 232, 688))]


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
    falling = t < COLD or t >= T_FALL0
    if not falling:
        tree(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#6d4c41', a=.35)
    draw_actor(im, s, z, off, halo=(92, 107, 192), strength=.7)
    if falling:
        tree(p, t)
    col = ornament_in_hand(t)
    if col and t >= COLD:
        hx, hy = s['hand']
        p.ellipse((hx-9, hy-2, hx+9, hy+16), col, stroke=INK, width=1.2)
    sx, sy, sa = star_pos(t, s)
    star(p, sx, sy, sa, glow=t >= T_LIGHTS or t < COLD)
    if T_LIGHTS <= t < T_LIGHTS+.5:
        p.glow(BASE[0], BASE[1]-130, 160*(1-(t-T_LIGHTS)/.5), '#fff59d', .5)
    if T_FALL1 <= t < T_FALL1+.7:                                     # ornaments fly apart
        q = (t-T_FALL1)/.7
        for k, (at, lp, col) in enumerate(ORNAMENTS):
            a = -2.4+k*.55
            x = 240+math.cos(a)*220*q
            y = 740+math.sin(a)*160*q+300*q*q
            p.ellipse((x-9, y-9, x+9, y+9), col, stroke=INK, width=1.2)
    if t >= COLD:
        impact(im, (s['head'][0]+80, s['head'][1]+90), t, T_FALL1, z, off, size=50)
        speed_lines(im, t, RAPID[0], T_SETTLE-.2, direction=1)
    return im


SHAKES = ((T_STAR+.5, 5.), (T_PUSH1, 5.), (T_BALL1+.45, 5.), (T_PUSH2, 5.), (T_FALL1, 16.))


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
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(124, 84, [('TIMBER?!', GOLD)], 0)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('10 MIN EARLIER', WHITE)], 0)]),
    dict(start=T_SETTLE+.05, end=T_BACK+.6, hit=T_SETTLE+.1, lines=[(124, 74, [('PERFECT.', GOLD)], 0)]),
    dict(start=T_NOTICE+.1, end=T_FALL0, hit=T_NOTICE+.15, lines=[(124, 52, [('...ONE TINY', WHITE)], 0),
                                                                   (196, 70, [('FIX.', GOLD)], .05)]),
    dict(start=T_PINNED+.35, end=T_WINK-.05, hit=T_PINNED+.4, lines=[(124, 70, [('...PERFECT.', GOLD)], 0)]),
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


def creak(d):
    t = tt(d)
    f = 180+60*np.sin(2*np.pi*2.5*t)
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.35*(np.sin(2*np.pi*11*t) > -.2), .02, .05)


def rustle(d):
    return fade(bp(noise(d), 1500, 6000)*.5, .02, .08)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0: the tree is falling', 'foley')
    add(fx, rustle(COLD), 0.0, .4, .2, 'branches whoosh down', 'foley')
    add(fx, voice(.5, 520, 340, vib=25), .1, .26, 0, 'Stick: horrified yelp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 10 minutes earlier', 'foley')
    add(fx, click_metal(.05, 3200), T_STAR, .4, .2, 'star clicks on top', 'foley')
    add(fx, creak(.4), T_STAR+.2, .4, .2, 'the tree creaks and leans', 'foley')
    add(fx, voice(.3, 300, 240), T_PUSH1-.15, .2, 0, 'Stick: effort grunt (wordless)', 'voice')
    add(fx, thump(.2, 120, .4), T_PUSH1, .4, .2, 'shoves it straight', 'foley')
    add(fx, click_metal(.04, 2800), T_BALL1, .35, .2, 'ornament on', 'foley')
    add(fx, creak(.4), T_BALL1+.2, .4, .2, None, 'foley')
    add(fx, thump(.2, 120, .4), T_PUSH2, .4, .2, None, 'foley')
    for i, at in enumerate(RAPID):
        add(fx, click_metal(.04, 2600+200*i), at, .35, .2*(-1)**i, 'ornaments left-right-left-right' if i == 0 else None, 'foley')
    add(fx, rustle(T_SETTLE-RAPID[0]), RAPID[0], .3, 0, 'the tree wobbles', 'foley')
    add(fx, bell_ring(.9), T_SETTLE, .3, .2, 'settles: perfect', 'foley')
    add(fx, click_metal(.05, 1500), T_LIGHTS-.05, .4, .3, 'plug in', 'foley')
    add(fx, bell_ring(1.2), T_LIGHTS, .4, 0, 'lights on: magical shimmer', 'foley')
    add(fx, voice(.4, 340, 520), T_LIGHTS+.2, .22, 0, 'Stick: proud aah (wordless)', 'voice')
    add(fx, voice(.3, 300, 280), T_NOTICE+.1, .18, 0, 'Stick: hmm (wordless)', 'voice')
    add(fx, click_metal(.03, 3600), T_TAP, .4, .2, 'one tiny tap', 'foley')
    add(fx, creak(T_FALL0-T_TAP+.3), T_TAP+.05, .5, .1, 'CREAK', 'foley')
    add(fx, whoosh(.45, 150, 1500), T_FALL0, .5, 0, 'TIMBER', 'foley')
    add(fx, voice(.4, 560, 700), T_FALL0+.05, .26, 0, 'Stick: scream (wordless)', 'voice')
    add(fx, thump(.5, 45, .9), T_FALL1, 1.0, 0, 'CRASH', 'foley')
    for k in range(6):
        add(fx, click_metal(.04, 2400+300*k), T_FALL1+.05+k*.06, .35, .3*(-1)**k, 'ornaments tinkle' if k == 0 else None, 'foley')
    add(fx, voice(.7, 260, 150), T_PINNED+.5, .22, 0, 'Stick: muffled groan (wordless)', 'voice')
    add(fx, bell_ring(.9), T_WINK+.1, .3, 0, 'signature wink: ting', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='living room room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/120
    mel = [72, 72, 72, 72, 72, 72, 72, 76, 69, 71, 72]          # an original bell-like phrase
    chords = [(60, 64, 67), (65, 69, 72), (67, 71, 74), (60, 64, 67)]
    t0, b = COLD, 0
    while t0 < T_FALL0-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .32, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_FALL0-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .1, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64)], T_WINK-T_PINNED), T_PINNED, .22, 0)
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_WINK), T_WINK, .3, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: cosy festive plucks that stop dead at the crash; '
                       'soft chord while he is pinned; bright chord under the wink', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261226)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
