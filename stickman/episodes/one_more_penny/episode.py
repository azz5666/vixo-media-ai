"""Parable: "Just one more?!" — Know when enough is enough.

Frame 0 (cold open): close-up — Stick squats for a single penny, his overstuffed money sack RIPS, coins burst out.
Cut to "1 MIN EARLIER": a glitching ATM spits coins, Stick fills his sack — bigger, bigger, huge. OUT OF CASH. He
turns to go... one last penny rolls out by the storm drain. "...ONE MORE." He squats for it — RIP: every coin pours
into the drain. He is left holding one penny. Closing thought: "ENOUGH IS ENOUGH." Signature ending: cap and wink.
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
COIN, COIN_D = '#ffca28', '#c79100'

COLD = 1.0
T_FILL0, T_FILL1 = 1.4, 4.9
T_EMPTY = 5.0
T_TURN = 5.35
T_PENNY = 5.8
T_LOOK = 6.15
T_SQUAT = 6.9
T_GRAB = 7.6
T_RIP = 7.75
S_COLD = 7.8
T_MORAL = 8.55
T_WINK = 9.75
DURATION = 10.4

ATM = (352, 404, 470, 620)
SLOT = (404, 566)
DRAIN = (296, 392)
PENNY_AT = (304, 808)

H = (236, 672)
FEET = ((224, GROUND), (248, GROUND))
SQ_H = (244, 752)
SQ_FEET = ((226, GROUND), (262, GROUND))


def KF(hip, torso, hand, far, feet=FEET, head=0, facing=1):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r)*1, hip[1]+107.1*math.sin(r))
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

SACK_HAND = (214, 566)                 # far hand holds the sack over the shoulder


def keys():
    k = [(0., KF(SQ_H, -38, PENNY_AT, (226, 660), SQ_FEET, 10)),
         (COLD-.001, KF((240, 730), -60, (300, 720), (210, 640), SQ_FEET, 12))]
    k += [
        (COLD, KF(H, -88, (300, 610), SACK_HAND, FEET, -4)),                       # holds the sack open
        (T_FILL1, KF(H, -88, (300, 610), SACK_HAND, FEET, -4)),
        (T_EMPTY+.2, KF(H, -92, (286, 630), SACK_HAND, FEET, 0)),
        (T_TURN, KF(H, -92, (270, 640), SACK_HAND, FEET, 0, -1)),                  # turns to go
        (T_PENNY, KF((228, 672), -92, (196, 640), SACK_HAND, ((216, GROUND), (240, GROUND)), 0, -1)),
        (T_LOOK, KF((228, 672), -92, (196, 640), SACK_HAND, ((216, GROUND), (240, GROUND)), 0, -1)),
        (T_LOOK+.01, KF(H, -90, (270, 640), SACK_HAND, FEET, -4)),                  # looks back: a penny
        (6.5, KF(H, -86, (290, 630), SACK_HAND, FEET, -8)),
        (T_SQUAT, KF(SQ_H, -40, (320, 760), (226, 660), SQ_FEET, 6)),              # squats, the sack strains
        (T_GRAB, KF(SQ_H, -38, PENNY_AT, (226, 660), SQ_FEET, 10)),                # grabs the penny
        (T_RIP+.25, KF((240, 700), -70, (300, 700), (206, 640), SQ_FEET, 12)),
        (8.4, KF(H, -90, (276, 592), (214, 640), FEET, 0)),                         # stands, holds up the penny
        (T_WINK-.1, KF(H, -92, (276, 586), (214, 640), FEET, 2)),
        (T_WINK+.15, KF(H, -92, (276, 586), (220, 490), FEET, 0)),                  # fixes the cap
        (DURATION, KF(H, -92, (276, 588), (222, 492), FEET, -2)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (COLD, 'happy'), (2.4, 'grin'), (T_EMPTY, 'sad'), (T_TURN, 'happy'), (T_LOOK, 'grin'),
        (T_SQUAT, 'grin'), (T_RIP, 'shock'), (8.4, 'tired'), (T_WINK, 'wink')]
LOOK = [(0, (1, .8)), (COLD, (1, -.2)), (T_TURN, (1, 0)), (T_LOOK, (1, .8)), (T_SQUAT, (1, .8)),
        (T_RIP, (0, 1)), (8.4, (1, -.3)), (T_WINK, (-1, .1))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), track(t, [(0, 1), (T_TURN, -1), (T_LOOK+.01, 1)]))
    s['t'] = t if .25 < t < T_WINK else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, T_RIP, t, amount=.22)
    s = squash(s, 8.4, t, amount=.12)
    return s


def state(t):
    return hero(t)


# ================================================================ story

def sack_fill(t):
    if t < COLD:
        return 1.
    return ease(clamp((t-T_FILL0)/(T_FILL1-T_FILL0)))


def coin_flight(t):
    """Coins in the air from the slot into the sack: [(x, y)]."""
    if not (T_FILL0 <= t < T_FILL1):
        return []
    out = []
    for k in range(4):
        q = ((t-T_FILL0)*2.6+k/4) % 1
        x = mix(SLOT[0], 236, q)
        y = mix(SLOT[1], 520, q)-90*math.sin(math.pi*q)
        out.append((x, y))
    return out


def sack(p, t, s):
    if t >= T_RIP and t >= COLD:
        return torn(p, t, s)
    f = sack_fill(t)
    sx, sy = s['farhand']
    r = 18+46*f
    strain = 0.
    if t >= T_SQUAT-.3 or t < COLD:
        strain = .5+.5*math.sin(t*40)
    cx, cy = sx-6, sy+r*.8
    p.ellipse((cx-r*(1+.06*strain), cy-r*.95, cx+r*(1+.06*strain), cy+r), '#a1887f', stroke='#5d4037', width=2)
    p.line([(cx-10, cy-r*.9), (sx, sy), (cx+10, cy-r*.9)], '#5d4037', 3)
    world_text(p, (cx, cy+4), '$', 14+18*f, (255, 236, 179, 255))
    if strain > 0:                                                              # seams about to pop
        for k in range(3):
            a = -.6+k*.6
            x0, y0 = cx+r*math.cos(a+1.2), cy+r*math.sin(a+1.2)
            p.line([(x0, y0), (x0+8, y0+6)], INK, 1.5)
    if t < COLD:                                                                # cold open: bursting
        q = (t/COLD)
        burst(p, cx, cy, r, q*.6)


def burst(p, cx, cy, r, q):
    for k in range(30):
        a = k*2.39996
        sp = 90+120*((k*.618) % 1)
        x = cx+r*.3*math.cos(a)+math.cos(a)*sp*q
        y = min(GROUND-6, cy+r*.3*math.sin(a)+math.sin(a)*sp*q*.6+420*q*q)
        coin(p, x, y, 6)


def torn(p, t, s):
    sx, sy = s['farhand']
    p.poly([(sx-14, sy), (sx+10, sy), (sx+16, sy+40), (sx+2, sy+30), (sx-8, sy+46), (sx-18, sy+30)], '#a1887f',
           stroke='#5d4037', width=2)
    pour(p, t)


def pour(p, t):
    """All the coins rain down and slide into the storm drain."""
    q = t-T_RIP
    if q < 0 or q > 1.6:
        return
    for k in range(44):
        r = (k*.618) % 1
        x0 = 180+r*120
        y0 = 560+((k*.37) % 1)*120
        tt_ = q-(k % 7)*.03
        if tt_ < 0:
            continue
        y = y0+500*tt_*tt_
        x = x0
        if y > GROUND-6:                                                        # rolls to the drain
            land = math.sqrt(max(0., (GROUND-6-y0)/500))
            roll = (tt_-land)*260
            x = x0+math.copysign(min(abs(roll), abs((DRAIN[0]+DRAIN[1])/2-x0)), (DRAIN[0]+DRAIN[1])/2-x0)
            y = GROUND-6
            if abs(x-(DRAIN[0]+DRAIN[1])/2) < 4:
                continue
        coin(p, x, y, 6)


def coin(p, x, y, r=7):
    p.ellipse((x-r, y-r*.8, x+r, y+r*.8), COIN, stroke=COIN_D, width=1.2)


def penny(p, t, s):
    if T_PENNY <= t < T_GRAB:
        q = ease(clamp((t-T_PENNY)/.35))
        x = mix(SLOT[0], PENNY_AT[0], q)
        y = mix(SLOT[1], PENNY_AT[1], q)-60*math.sin(math.pi*q)
        coin(p, x, y, 5)
        if T_LOOK <= t:
            p.glow(PENNY_AT[0], PENNY_AT[1], 26, '#fff59d', .6)
    elif t >= T_GRAB or t < COLD:
        hx, hy = s['hand']
        coin(p, hx+6, hy-6, 5)
        if t >= 8.5:
            p.glow(hx+6, hy-6, 20, '#fff59d', .5)


def atm(p, t):
    x0, y0, x1, y1 = ATM
    p.rect((x0, y0, x1, y1), '#546e7a', stroke=INK, width=2, radius=6)
    p.rect((x0+14, y0+20, x1-14, y0+80), '#1b1b1b', radius=4)
    if t < COLD or T_EMPTY <= t:
        msg, col = ('OUT OF', 'CASH'), (255, 82, 82, 255)
    elif t < T_FILL1:
        msg, col = ('$$$$$$', 'ERROR'), (129, 255, 129, 255) if (t*6) % 1 < .5 else (255, 235, 59, 255)
    else:
        msg, col = ('OUT OF', 'CASH'), (255, 82, 82, 255)
    world_text(p, ((x0+x1)/2, y0+40), msg[0], 12, col)
    world_text(p, ((x0+x1)/2, y0+62), msg[1], 12, col)
    for r in range(3):
        for c in range(3):
            p.rect((x0+22+c*24, y0+96+r*16, x0+38+c*24, y0+106+r*16), '#90a4ae')
    p.rect((SLOT[0]-30, SLOT[1]-4, SLOT[0]+30, SLOT[1]+4), '#111111')
    world_text(p, ((x0+x1)/2, y1-20), 'ATM', 14, (255, 255, 255, 255))
    for (cx, cy) in coin_flight(t):
        coin(p, cx, cy)


def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#c7b39b')
    for y in range(360, GROUND, 36):
        off = 30 if (y//36) % 2 else 0
        for x in range(-40+off, 560, 60):
            p.rect((x, y, x+56, y+32), '#b89f84', stroke='#a68c70', width=1)
    p.rect((-20, GROUND, 560, 980), '#9e9e9e')
    p.rect((-20, GROUND, 560, GROUND+10), '#bdbdbd')
    p.rect((DRAIN[0], GROUND-2, DRAIN[1], GROUND+14), '#212121', radius=2)       # storm drain
    for x in range(DRAIN[0]+6, DRAIN[1], 12):
        p.line([(x, GROUND), (x, GROUND+12)], '#616161', 3)
    shell(p, 140, 842, 1.2)


CLOSE = (2.4, 276, 640)
MED = (1.5, 300, 600)
CAM = [(COLD, MED), (2.0, (1.8, 290, 600)), (3.4, (2.0, 286, 590)), (T_FILL1, (2.1, 286, 590)), (T_EMPTY, (1.8, 280, 580)), (T_PENNY, (1.5, 290, 620)),
       (T_LOOK+.1, (1.8, 296, 650)), (T_SQUAT, (2.0, 300, 700)), (T_GRAB, (2.2, 300, 690)),
       (T_RIP+.25, (2.2, 320, 730)), (8.2, (2.2, 320, 730)), (8.45, (2.2, 270, 560)), (T_WINK, (2.5, 266, 540)), (DURATION, (2.6, 266, 538))]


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
    atm(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#7a7a7a', a=.35)
    if s['facing'] < 0:
        draw_actor(im, s, z, off, halo=(199, 179, 155), strength=.7)
        sack(p, t, s)
    else:
        sack(p, t, s)
        draw_actor(im, s, z, off, halo=(199, 179, 155), strength=.7)
    penny(p, t, s)
    if 1.95 <= t < 2.2:
        q = (t-1.95)/.25
        hx, hy = s['head']
        coin(p, mix(SLOT[0], hx, q), mix(SLOT[1], hy-30, q)-50*math.sin(math.pi*q), 7)
    impact(im, (s['head'][0], s['head'][1]-34), t, 2.2, z, off, size=22)
    if t >= COLD:
        impact(im, (s['farhand'][0]-40, s['farhand'][1]-10), t, T_RIP, z, off, size=40)
        speed_lines(im, t, T_RIP, T_RIP+.5, direction=1)
    return im


SHAKES = ((2.2, 6.), (T_EMPTY, 5.), (T_RIP, 14.), (8.4, 5.))


def frame(t, width=1080):
    if t < COLD:
        st = S_COLD-.05+t*.04
        im = story_frame(T_RIP+.02+t*.3, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shakes=((T_RIP, 14.),))
    else:
        im = story_frame(t, width, shakes=SHAKES)
    pp = Painter(im)
    if COLD+.04 <= t < 1.8:
        pp.rect((60, 100, 480, 150), BRAND_O, radius=10, a=.92)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(124, 60, [('JUST ONE', WHITE)], 0),
                                                 (196, 80, [('MORE?!', GOLD)], .05)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('1 MIN EARLIER', WHITE)], 0)]),
    dict(start=T_EMPTY+.05, end=T_TURN+.3, hit=T_EMPTY+.1, lines=[(124, 64, [('ENOUGH.', WHITE)], 0)]),
    dict(start=T_LOOK+.05, end=T_RIP-.05, hit=T_LOOK+.1, lines=[(124, 64, [('...ONE ', WHITE), ('MORE.', GOLD)], 0)]),
    dict(start=T_MORAL, end=T_WINK-.05, hit=T_MORAL+.05, lines=[(124, 56, [('ENOUGH', WHITE)], 0),
                                                                (200, 76, [('IS ENOUGH.', GOLD)], .08)]),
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


def jingle(d):
    out = np.zeros(int(d*S.SR))
    rng = np.random.default_rng(5)
    for k in range(int(d*14)):
        c = click_metal(.04, 2600+int(rng.integers(0, 1800)))
        i = int(rng.random()*(len(out)-len(c)))
        out[i:i+len(c)] += c*.5
    return fade(out, .01, .05)


def rip(d=.35):
    t = tt(d)
    return fade(bp(noise(d), 800, 6000)*(1-t/d)*1.2, .002, .05)


def creak(d):
    t = tt(d)
    f = 300+80*np.sin(2*np.pi*3*t)
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.3*(np.sin(2*np.pi*9*t) > 0), .02, .05)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0: the sack rips', 'foley')
    add(fx, rip(), 0.0, .6, 0, 'RIP', 'foley')
    add(fx, jingle(COLD), 0.02, .5, .1, 'coins burst out', 'foley')
    add(fx, voice(.5, 520, 340, vib=25), .1, .26, 0, 'Stick: horrified gasp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 1 minute earlier', 'foley')
    add(fx, jingle(T_FILL1-T_FILL0), T_FILL0, .45, .3, 'the glitching ATM spits coins into the sack', 'foley')
    add(fx, voice(.6, 340, 520), 2.4, .22, 0, 'Stick: greedy giggle (wordless)', 'voice')
    add(fx, clunk(.15, 200), T_EMPTY, .5, .3, 'ATM: out of cash', 'foley')
    add(fx, click_metal(.05, 3400), T_PENNY, .5, .3, 'one last penny clinks out', 'foley')
    add(fx, click_metal(.04, 3000), T_PENNY+.35, .4, .1, None, 'foley')
    add(fx, voice(.3, 380, 460), T_LOOK+.05, .2, 0, 'Stick: ooh (wordless)', 'voice')
    add(fx, creak(T_RIP-T_SQUAT+.2), T_SQUAT-.2, .4, -.1, 'the sack seams creak', 'foley')
    add(fx, rip(), T_RIP, .8, -.1, 'RIP: the sack bursts', 'foley')
    add(fx, thump(.4, 55, .8), T_RIP, .8, 0, None, 'foley')
    add(fx, jingle(1.4), T_RIP, .7, 0, 'every coin pours into the storm drain', 'foley')
    add(fx, voice(.5, 560, 360, vib=20), T_RIP+.1, .26, 0, 'Stick: anguished wail (wordless)', 'voice')
    add(fx, voice(.7, 260, 150), 8.5, .22, 0, 'Stick: long sigh (wordless)', 'voice')
    add(fx, click_metal(.05, 3600), 8.6, .4, 0, 'the lone penny: ting', 'foley')
    add(fx, bell_ring(.9), T_WINK+.1, .3, 0, 'signature wink: ting', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 400)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='street room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/132
    chords = [(60, 64, 67), (65, 69, 72), (67, 71, 74), (60, 64, 67)]
    t0, b = COLD, 0
    while t0 < T_RIP-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .34, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_RIP-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .1, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64)], T_WINK-T_MORAL), T_MORAL, .26, 0)
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_WINK), T_WINK, .3, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: greedy bouncy plucks that stop dead at the rip; '
                       'soft minor chord under the closing thought; bright chord under the wink', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261225)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
