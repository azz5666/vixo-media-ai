"""Stick vs the microwave: "HOT AND FROZEN?!"

Frame 0 (cold open): close-up — Stick bites a burrito: the outside is lava (steam, fire breath), the inside clinks —
an ice cube. Cut to "5 MIN EARLIER": burrito in, 1:00, ding, bite — CRUNCH, frozen ("FROZEN."). 3:00, ding, bite —
mouth on fire, and still the ice cube clinks ("STILL FROZEN?!"). He mashes 9-9-9-9 (speed lines), the microwave
shakes and BOOMS. Soot-faced, he pulls out a charcoal burrito, bites — CLINK: still frozen ("...STILL FROZEN.").
Signature ending: Stick fixes his cap and winks. Voice: wordless sounds.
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
T_IN1, T_SET1, T_DING1 = 1.25, 1.55, 2.75
T_OUT1, T_BITE1 = 2.95, 3.3
T_IN2, T_SET2, T_DING2 = 4.3, 4.55, 5.35
T_OUT2, T_BITE2, T_CLINK2 = 5.5, 5.85, 6.25
S_COLD = 6.3                      # story moment shown in the cold open
T_IN3, T_MASH0, T_MASH1 = 7.05, 7.25, 7.95
T_BOOM = 8.35
T_OUT3, T_BITE3 = 8.95, 9.3
T_WINK = 10.35
DURATION = 11.0

MW = (300, 528, 452, 640)          # microwave box
PANEL = (300, 528, 330, 640)
WINDOW = (340, 544, 440, 626)
DISH = (390, 616)

H = (214, 672)
FEET = ((202, GROUND), (226, GROUND))
REST = ((250, 640), (238, 648))
PANEL_PT = (316, 580)
DOOR_PT = (334, 600)
MOUTH = (258, 528)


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


def bump_(t, at, w):
    q = (t-at)/w
    return math.sin(math.pi*q) if 0 < q < 1 else 0.


# ================================================================ Stick

def bite_keys(t_out, t_bite):
    return [
        (t_out-.15, KF(H, -82, DOOR_PT, REST[1], FEET, -4)),
        (t_out+.12, KF(H, -88, (262, 600), REST[1], FEET, 0)),                 # burrito out
        (t_bite-.05, KF(H, -90, MOUTH, REST[1], FEET, 2)),                     # bite
        (t_bite+.3, KF(H, -94, (264, 540), REST[1], FEET, 6)),
    ]


def keys():
    k = [(0., KF(H, -94, (264, 540), REST[1], FEET, 6))]
    k += [
        (COLD, KF(H, -88, (262, 604), REST[1], FEET, 0)),                      # holds the frozen burrito
        (T_IN1, KF(H, -80, DOOR_PT, REST[1], FEET, -4)),                       # in
        (T_SET1, KF(H, -82, PANEL_PT, REST[1], FEET, -6)),                     # 1:00
        (1.9, KF(H, -90, REST[0], REST[1], FEET, 0)),
        (T_DING1, KF(H, -90, REST[0], REST[1], FEET, 0)),
    ]
    k += bite_keys(T_OUT1, T_BITE1)
    k += [
        (3.7, KF((216, 674), -96, (258, 540), (232, 600), FEET, 8)),           # shiver
        (3.85, KF((212, 674), -96, (256, 542), (230, 600), FEET, 4)),
        (4.0, KF((216, 674), -96, (258, 540), (232, 600), FEET, 8)),
        (T_IN2, KF(H, -80, DOOR_PT, REST[1], FEET, -4)),
        (T_SET2, KF(H, -82, PANEL_PT, REST[1], FEET, -6)),
        (4.9, KF(H, -90, REST[0], REST[1], FEET, 0)),
        (T_DING2, KF(H, -90, REST[0], REST[1], FEET, 0)),
    ]
    k += bite_keys(T_OUT2, T_BITE2)
    k += [
        (T_CLINK2+.05, KF(H, -96, (262, 536), REST[1], FEET, 8)),
        (6.8, KF(H, -92, (262, 560), REST[1], FEET, 4)),
        (T_IN3, KF(H, -80, DOOR_PT, REST[1], FEET, -4)),
    ]
    tm, i = T_MASH0, 0
    while tm < T_MASH1:                                                         # mashes the buttons
        k.append((tm, KF(H, -80, (PANEL_PT[0]-2, PANEL_PT[1]-12+(10 if i % 2 else 0)), REST[1], FEET, -6)))
        tm += .09
        i += 1
    k += [
        (8.15, KF(H, -86, (290, 620), REST[1], FEET, -2)),
        (T_BOOM, KF((200, 674), -100, (232, 500), (188, 520), ((190, GROUND), (214, GROUND)), 12)),   # blown back
        (8.75, KF((204, 674), -96, (240, 560), (200, 600), ((192, GROUND), (216, GROUND)), 6)),
    ]
    k += bite_keys(T_OUT3, T_BITE3)
    k += [
        (9.9, KF(H, -94, (262, 548), REST[1], FEET, 4)),
        (T_WINK-.1, KF(H, -94, (262, 556), REST[1], FEET, 2)),
        (T_WINK+.15, KF(H, -92, (262, 560), (220, 490), FEET, 0)),              # fixes the cap
        (DURATION, KF(H, -92, (262, 562), (222, 492), FEET, -2)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (COLD, 'happy'), (T_BITE1, 'shock'), (3.6, 'sad'), (T_IN2, 'neutral'),
        (T_BITE2, 'shock'), (T_CLINK2, 'shock'), (6.6, 'angry'), (T_BOOM, 'shock'),
        (8.7, 'tired'), (T_BITE3, 'neutral'), (T_BITE3+.12, 'shock'), (9.8, 'tired'), (T_WINK, 'wink')]
LOOK = [(0, (1, .4)), (COLD, (1, .3)), (T_BITE1, (1, .5)), (3.6, (1, 0)), (T_BITE2, (1, .5)),
        (T_CLINK2, (1, .6)), (6.6, (1, .2)), (T_BOOM, (0, -1)), (8.7, (1, 0)), (T_BITE3, (1, .5)), (9.8, (1, 0)),
        (T_WINK, (-1, .1))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_WINK else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, T_BITE1, t)
    s = stretch(s, T_CLINK2, t, amount=.22)
    s = squash(s, T_BOOM+.15, t, amount=.25)
    s = stretch(s, T_BITE3+.1, t)
    return s


def state(t):
    return hero(t)


# ================================================================ story state

def burrito_where(t):
    """'hand' or 'oven' or 'none'."""
    if t < T_IN1 or T_OUT1 <= t < T_IN2 or T_OUT2 <= t < T_IN3 or t >= T_OUT3:
        return 'hand'
    return 'oven'


def heat(t):
    """0 frozen, 1 hot outside, 2 charcoal."""
    if t < T_DING1:
        return 0
    if t < T_DING2:
        return 0 if t < T_DING1 else .4
    if t < T_BOOM:
        return 1
    return 2


def running(t):
    return T_SET1 <= t < T_DING1 or T_SET2 <= t < T_DING2 or T_MASH0 <= t < T_BOOM


def timer_text(t):
    if T_SET1 <= t < T_DING1:
        r = 60*(1-(t-T_SET1)/(T_DING1-T_SET1))
        return '%d:%02d' % (r//60, r % 60)
    if T_SET2 <= t < T_DING2:
        r = 180*(1-(t-T_SET2)/(T_DING2-T_SET2))
        return '%d:%02d' % (r//60, r % 60)
    if T_MASH0 <= t < T_BOOM:
        n = min(4, 1+int((t-T_MASH0)/.18))
        return ('9'*n).rjust(4, ' ')[:2]+':'+('9'*n).rjust(4, ' ')[2:] if n > 2 else '9'*n
    if T_BOOM <= t:
        return 'ERR'
    return 'END' if T_DING1 <= t < T_OUT1+.2 or T_DING2 <= t < T_OUT2+.2 else '0:00'


# ================================================================ props

def burrito(p, x, y, h, bitten=False, ang=-10):
    """Burrito centred at (x, y); h: 0 frozen, 1 hot, 2 charcoal."""
    a = math.radians(ang)
    L, R = 44, 17

    def rot(px, py):
        return (x+px*math.cos(a)-py*math.sin(a), y+px*math.sin(a)+py*math.cos(a))
    col = '#e8d3a2' if h < .5 else ('#e9a35a' if h < 1.5 else '#2b2b2b')
    edge = '#b8955a' if h < 1.5 else '#111111'
    end = L-12 if bitten else L
    pts = [rot(-L, -R), rot(end, -R), rot(end, R), rot(-L, R)]
    p.poly(pts, col, stroke=edge, width=1.4)
    for k in (-16, -4, 8):
        if k < end-2:
            p.line([rot(k, -R), rot(k+6, R)], edge, 1.2)
    if h < .5:
        for k in range(3):
            fx, fy = rot(-20+k*14, -R-2)
            p.line([(fx-3, fy), (fx+3, fy)], '#bbdefb', 2)
    if bitten:
        cx, cy = rot(end, 0)
        p.ellipse((cx-R, cy-R, cx+R*.4, cy+R), '#c62828' if h >= .5 and h < 1.5 else ('#4e342e' if h >= 1.5 else '#d7c08a'))
        p.glow(cx-4, cy, 26, '#b3e5fc', .7)
        p.rect((cx-13, cy-11, cx+3, cy+11), '#b3e5fc', stroke='#4fc3f7', width=2)     # the ice cube core
        p.line([(cx-10, cy-7), (cx-4, cy-2)], '#ffffff', 2)
        for k in range(3):
            p.ellipse((cx+2+k*8, cy-26-k*9, cx+14+k*8, cy-16-k*9), '#e3f2fd', a=.5-.12*k)


def steam(p, x, y, t, n=4):
    for k in range(n):
        q = (t*1.2+k/n) % 1
        sx = x+8*math.sin(t*3+k*2)
        p.ellipse((sx-6-6*q, y-20-60*q, sx+6+6*q, y-8-60*q), '#ffffff', a=.55*(1-q))


def fire_breath(p, s, t, at):
    q = (t-at)/.55
    if not 0 <= q < 1:
        return
    mx, my = s['head'][0]+44, s['head'][1]-18
    for k in range(6):
        r = 8+30*q*(k+1)/6
        x = mx+60*q*(k+1)/6*2
        p.ellipse((x-r, my-r*.7, x+r, my+r*.7), ['#ff7a45', '#ffc531', '#e53935'][k % 3], a=.8*(1-q))


def ice_spark(p, x, y, t, at):
    q = (t-at)/.4
    if not 0 <= q < 1:
        return
    for k in range(6):
        a = k*math.pi/3
        p.line([(x+8*math.cos(a), y+8*math.sin(a)), (x+(10+22*q)*math.cos(a), y+(10+22*q)*math.sin(a))],
               '#4fc3f7', 2.5, 1-q)


def microwave(p, t):
    sh = 0.
    if T_MASH0 <= t < T_BOOM:
        sh = 3*math.sin(t*80)*clamp((t-T_MASH0)/.6)
    x0, y0, x1, y1 = MW
    p.rect((x0+sh, y0, x1+sh, y1), '#eceff1', stroke='#78909c', width=3, radius=6)
    p.rect((PANEL[0]+4+sh, PANEL[1]+8, PANEL[2]-2+sh, PANEL[3]-8), '#cfd8dc', radius=3)
    p.rect((PANEL[0]+6+sh, PANEL[1]+14, PANEL[2]-4+sh, PANEL[1]+32), '#1b1b1b', radius=2)
    world_text(p, ((PANEL[0]+PANEL[2])/2+sh, PANEL[1]+23), timer_text(t), 7, (129, 255, 129, 255))
    for r in range(3):
        for c in range(2):
            p.rect((PANEL[0]+7+c*10+sh, PANEL[1]+42+r*12, PANEL[0]+14+c*10+sh, PANEL[1]+48+r*12), '#90a4ae')
    wx0, wy0, wx1, wy1 = WINDOW
    lit = running(t)
    inside = '#ffcc80' if lit else '#37474f'
    if t >= T_BOOM:
        inside = '#212121'
    door_open = T_BOOM <= t < T_OUT3+.3
    p.rect((wx0+sh, wy0, wx1+sh, wy1), inside, stroke='#546e7a', width=2, radius=4)
    if lit:
        p.glow((wx0+wx1)/2+sh, (wy0+wy1)/2, 50, '#ffe0b2', .6)
    p.ellipse((DISH[0]-34+sh, DISH[1]-4, DISH[0]+34+sh, DISH[1]+6), '#b0bec5')
    if burrito_where(t) == 'oven':
        ang = (t*160) % 360 if lit else 0
        burrito(p, DISH[0]+sh+6*math.cos(math.radians(ang)), DISH[1]-12, heat(t), False, 0)
    if T_MASH0+.3 <= t < T_BOOM:
        steam(p, (wx0+wx1)/2, wy0, t, 3)
    if door_open:                                                               # door blown open, smoke
        p.poly([(x1, y0), (x1+46, y0-10), (x1+46, y1+8), (x1, y1)], '#cfd8dc', stroke='#78909c', width=2)
    if T_BOOM <= t < T_BOOM+1.6:
        q = (t-T_BOOM)/1.6
        for k in range(7):
            r = 18+50*q+k*4
            p.ellipse((376+k*8-r, 560-90*q-k*10-r*.6, 376+k*8+r, 560-90*q-k*10+r*.6), '#424242', a=.6*(1-q))


def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#f2c38b')
    for y in range(380, 640, 28):
        p.line([(280, y), (560, y)], '#e7b47a', 1.2)
    p.rect((40, 300, 220, 430), '#bfe4f4', stroke='#b08a5a', width=8)              # window
    p.line([(130, 300), (130, 430)], '#b08a5a', 6)
    p.rect((280, 640, 560, GROUND), '#8d6e63', stroke='#5d4037', width=2)            # counter
    p.rect((274, 632, 560, 646), '#d7ccc8', stroke='#a1887f', width=2)
    p.rect((-20, GROUND, 560, 980), '#c9b79c')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#b8a487', 1.2)
    shell(p, 160, 840, 1.2)


def soot(p, s, t):
    if t < T_BOOM+.05:
        return
    hx, hy = s['head']
    for k in range(9):
        a = k*2.1
        r = 28+8*((k*7) % 3)
        p.ellipse((hx+r*math.cos(a)-3, hy+r*math.sin(a)-3, hx+r*math.cos(a)+3, hy+r*math.sin(a)+3), '#424242', a=.7)


def hand_burrito(p, s, t):
    if burrito_where(t) != 'hand':
        return
    hx, hy = s['hand']
    if t < T_IN1:
        h, bitten = (1 if t < COLD else 0), t < COLD
    elif t < T_IN2:
        h, bitten = 0, t >= T_BITE1
    elif t < T_IN3:
        h, bitten = 1, t >= T_BITE2
    else:
        h, bitten = 2, t >= T_BITE3
    burrito(p, hx+18, hy-2, h, bitten, ang=190)
    if h == 1:
        steam(p, hx+18, hy-14, t, 3)


# ================================================================ camera

CLOSE = (3.0, 258, 516)
MED = (1.75, 296, 590)
CAM = [(COLD, MED), (T_DING1, MED), (T_BITE1-.15, (2.3, 262, 528)), (4.1, (2.3, 262, 528)), (T_IN2, MED),
       (T_DING2, MED), (T_BITE2-.15, (2.3, 262, 528)), (6.8, (2.3, 262, 528)), (T_IN3, MED),
       (T_MASH1, (1.9, 300, 580)), (T_BOOM+.3, (1.55, 300, 596)), (T_OUT3, MED), (T_BITE3-.1, (2.9, 258, 518)),
       (T_WINK, (2.9, 258, 518)), (DURATION, (3.0, 258, 516))]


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
    microwave(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#a08a6a', a=.35)
    draw_actor(im, s, z, off, halo=(242, 195, 139), strength=.7)
    soot(p, s, t)
    hand_burrito(p, s, t)
    fire_breath(p, s, t, T_BITE2+.12)
    hx, hy = s['hand']
    ice_spark(p, hx-2, hy, t, T_BITE1+.02)
    ice_spark(p, hx-2, hy, t, T_CLINK2)
    ice_spark(p, hx-2, hy, t, T_BITE3+.1)
    impact(im, (380, 580), t, T_BOOM, z, off, size=130, color=(255, 122, 69))
    speed_lines(im, t, T_BOOM, T_BOOM+.35, direction=-1)
    impact(im, PANEL_PT, t, T_MASH1-.05, z, off, size=24)
    speed_lines(im, t, T_MASH0, T_MASH1, direction=1)
    return im


SHAKES = ((T_BITE1, 7.), (T_CLINK2, 9.), (T_BOOM, 16.), (T_BITE3+.1, 9.))


def frame(t, width=1080):
    if t < COLD:
        st = S_COLD+t*.25
        im = story_frame(st, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shakes=((S_COLD-.05, 9.),))
    else:
        im = story_frame(t, width, shakes=SHAKES)
    pp = Painter(im)
    if T_BOOM <= t < T_BOOM+.15:                                       # white flash
        pp.rect((-20, -20, 560, 980), '#ffffff', a=.85*(1-(t-T_BOOM)/.15))
    if COLD+.04 <= t < 1.8:
        pp.rect((60, 100, 480, 150), BRAND_O, radius=10, a=.92)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(124, 60, [('HOT ', '#ff7a45'), ('AND', WHITE)], 0),
                                                 (196, 76, [('FROZEN?!', '#9be7ff')], .05)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('5 MIN EARLIER', WHITE)], 0)]),
    dict(start=T_BITE1+.1, end=4.2, hit=T_BITE1+.15, lines=[(124, 74, [('FROZEN.', '#9be7ff')], 0)]),
    dict(start=T_CLINK2+.05, end=7.0, hit=T_CLINK2+.1, lines=[(124, 64, [('STILL ', WHITE), ('FROZEN?!', '#9be7ff')], 0)]),
    dict(start=T_SET2, end=T_DING2, hit=T_SET2+.05, lines=[(124, 74, [('3:00', GOLD)], 0)]),
    dict(start=T_SET1, end=T_DING1, hit=T_SET1+.05, lines=[(124, 74, [('1:00', GOLD)], 0)]),
    dict(start=T_MASH0, end=T_BOOM, hit=T_MASH0+.05, lines=[(124, 74, [('99:99', GOLD)], 0)]),
    dict(start=T_BITE3+.15, end=T_WINK-.05, hit=T_BITE3+.2, lines=[(124, 54, [('...STILL', '#9be7ff')], 0),
                                                                  (196, 76, [('FROZEN.', '#9be7ff')], .05)]),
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


def tone(f, d, vol=.5):
    t = tt(d)
    return fade(np.sin(2*np.pi*f*t)*vol, .004, .02)


def hum(d):
    t = tt(d)
    return fade((np.sin(2*np.pi*120*t)+.4*np.sin(2*np.pi*240*t))*.3+bp(noise(d), 200, 800)*.2, .05, .1)


def crunch(d=.25):
    t = tt(d)
    return fade(bp(noise(d), 1500, 7000)*(np.random.default_rng(3).random(len(t)) > .7)*1.2, .002, .05)


def sizzle(d):
    return fade(bp(noise(d), 3000, 9000)*.5, .05, .2)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0', 'foley')
    add(fx, sizzle(COLD), 0.0, .35, .2, 'hot burrito sizzles', 'foley')
    add(fx, click_metal(.05, 3800), .02, .5, .1, 'CLINK: an ice cube inside', 'foley')
    add(fx, voice(.6, 520, 340, vib=30), .12, .26, 0, 'Stick: scalded yelp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 5 minutes earlier', 'foley')
    for i, (tin, tset, tding) in enumerate(((T_IN1, T_SET1, T_DING1), (T_IN2, T_SET2, T_DING2))):
        add(fx, clunk(.15, 260), tin, .45, .3, 'microwave door shuts' if i == 0 else None, 'foley')
        for b in range(3):
            add(fx, tone(1400, .05, .4), tset+b*.07, .3, .3, 'buttons beep' if i == 0 and b == 0 else None, 'foley')
        add(fx, hum(tding-tset), tset, .3, .3, 'microwave hum' if i == 0 else None, 'foley')
        add(fx, bell_ring(.9), tding, .35, .3, 'DING' if i == 0 else None, 'foley')
    add(fx, crunch(), T_BITE1, .7, 0, 'CRUNCH: frozen solid', 'foley')
    add(fx, click_metal(.05, 3600), T_BITE1+.02, .45, 0, None, 'foley')
    add(fx, voice(.6, 300, 360, vib=60), T_BITE1+.25, .24, 0, 'Stick: teeth-chattering shiver (wordless)', 'voice')
    add(fx, sizzle(1.0), T_OUT2, .35, .2, None, 'foley')
    add(fx, voice(.5, 600, 900, vib=20), T_BITE2+.12, .28, 0, 'Stick: hot-hot-hot howl (wordless)', 'voice')
    add(fx, whoosh(.4, 400, 3000), T_BITE2+.12, .4, 0, 'fire breath', 'foley')
    add(fx, click_metal(.06, 3800), T_CLINK2, .6, 0, 'CLINK: still an ice cube', 'foley')
    add(fx, voice(.4, 260, 200), T_CLINK2+.3, .22, 0, 'Stick: angry growl (wordless)', 'voice')
    add(fx, clunk(.15, 260), T_IN3, .45, .3, None, 'foley')
    tm, i = T_MASH0, 0
    while tm < T_MASH1:
        add(fx, tone(1400+100*(i % 3), .05, .4), tm, .3, .3, 'furious button mashing 99:99' if i == 0 else None, 'foley')
        tm += .09
        i += 1
    add(fx, hum(T_BOOM-T_MASH0), T_MASH0, .4, .3, None, 'foley')
    add(fx, thump(.5, 45, .9), T_BOOM, 1.0, 0, 'BOOM: the microwave blows', 'foley')
    add(fx, whoosh(.6, 100, 900), T_BOOM, .5, 0, None, 'foley')
    add(fx, voice(.4, 220, 180), 8.75, .2, 0, 'Stick: dazed cough (wordless)', 'voice')
    add(fx, crunch(.3), T_BITE3, .6, 0, 'charcoal crunch', 'foley')
    add(fx, click_metal(.06, 3800), T_BITE3+.1, .6, 0, 'CLINK: STILL frozen', 'foley')
    add(fx, voice(.7, 260, 150), T_BITE3+.4, .22, 0, 'Stick: defeated groan (wordless)', 'voice')
    add(fx, bell_ring(.9), T_WINK+.1, .3, 0, 'signature wink: ting', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='kitchen room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/128
    chords = [(60, 64, 67), (57, 60, 64), (62, 65, 69), (55, 59, 62)]
    t0, b = COLD, 0
    while t0 < T_BOOM-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .34, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_BOOM-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .1, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_WINK), T_WINK, .28, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: bouncy kitchen plucks that cut at the boom; '
                       'bright chord under the wink', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261224)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
