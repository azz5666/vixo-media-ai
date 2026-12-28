"""Stick inside the internet #3: "STUCK AT 99%" (shared pain: the download that freezes at 99%). Biscuit wins.

Frame 0: super close — Stick straining, both hands against the edge of a giant progress bar, a huge "99%" beside him.
The bar crawls 97, 98, 99 — and stops. Stick shoves it, kicks it (OW!), shakes the window... 100% COMPLETE! — he
celebrates — "ERROR. Try again." and the bar whooshes back to 0%. Stick flops face-down. Biscuit trots in, hops and
taps RETRY: 0 to 100% in an instant. COMPLETE. Biscuit is smug. BISCUIT WON AGAIN. No real logos or service names.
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
from dog import draw_dog


FPS = 60
GROUND = 816
INK = '#23232b'
BRAND_Y, BRAND_O = '#ffc531', '#ff7a45'
GREEN = '#43a047'

COLD = 1.0
T_STUCK = 2.0
T_PUSH = (2.4, 2.9)
T_KICK = 3.5
T_SHAKE = 4.1
T_DONE = 4.7
T_ERR = 5.4
T_FLOP = 5.95
T_DOG0 = 6.4
T_PRESS = 7.15
T_FULL = 7.75
T_WON = 7.9
T_UP = 8.4
T_END = 9.2
T_BWINK = 9.95
DURATION = 10.7

WIN = (60, 380, 490, 800)
TRACK = (90, 600, 470, 646)
RETRY = (88, 724, 208, 772)
H = (360, 684)
FEET = ((330, GROUND), (372, GROUND))
DOGX = 128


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


def progress(t):
    if t < COLD:
        return .99
    if t < T_STUCK:
        return [.97, .98, .99][min(2, int((t-COLD)/.34))]
    if t < T_DONE:
        return .99
    if t < T_ERR:
        return 1.
    if t < T_ERR+.3:
        return 1-ease((t-T_ERR)/.3)
    if t < T_PRESS:
        return 0.
    if t < T_FULL:
        return ease((t-T_PRESS)/(T_FULL-T_PRESS))
    return 1.


def edge_x(t):
    return TRACK[0]+(TRACK[2]-TRACK[0])*progress(t)


# ================================================================ Stick

UP_FEET = ((318, GROUND), (342, GROUND))
LIE_H = (272, 800)
LIE_FEET = ((184, GROUND), (204, GROUND))


def keys():
    push = KF(H, -68, (462, 612), (460, 634), FEET, -10)
    k = [(0., push), (COLD-.001, KF((356, 686), -66, (462, 610), (460, 632), FEET, -12)),
         (COLD, KF((330, 672), -90, (360, 640), (300, 650), UP_FEET, -6)),            # waits, taps foot
         (1.5, KF((330, 672), -90, (360, 640), (300, 650), ((318, GROUND-10), (342, GROUND)), -6)),
         (T_STUCK, KF((330, 672), -92, (360, 640), (300, 650), UP_FEET, -10)),
         (T_PUSH[0]-.15, KF((350, 684), -76, (440, 620), (430, 640), FEET, -8)),
         (T_PUSH[0], push), (T_PUSH[0]+.25, KF((352, 684), -72, (456, 616), (454, 636), FEET, -8)),
         (T_PUSH[1], push),
         (T_KICK-.15, KF((358, 678), -96, (330, 600), (390, 600), ((330, GROUND), (372, GROUND-40)), 0)),
         (T_KICK, KF((350, 676), -100, (320, 590), (400, 590), ((330, GROUND), (462, 640)), 4)),          # KICK
         (T_KICK+.25, KF((342, 674), -96, (300, 600), (380, 560), ((330, GROUND), (360, GROUND-30)), 10)),  # OW
         (T_SHAKE-.1, KF((360, 672), -82, (440, 560), (420, 580), ((348, GROUND), (372, GROUND)), -6)),
         (T_SHAKE, KF((364, 672), -78, (452, 552), (432, 572), ((348, GROUND), (376, GROUND)), -8)),       # shakes
         (T_SHAKE+.2, KF((356, 672), -86, (430, 566), (410, 586), ((348, GROUND), (372, GROUND)), -4)),
         (T_DONE+.1, KF((340, 666), -92, (300, 500), (390, 500), ((328, GROUND-10), (352, GROUND-10)), 10)),  # YES!
         (T_ERR-.05, KF((340, 672), -92, (302, 506), (388, 506), ((328, GROUND), (352, GROUND)), 8)),
         (T_ERR+.15, KF((340, 674), -100, (300, 520), (380, 520), ((328, GROUND), (352, GROUND)), 10)),     # NO!
         (T_FLOP-.15, KF((316, 704), -40, (400, 700), (380, 720), ((280, GROUND), (300, GROUND)), 10)),
         (T_FLOP, KF(LIE_H, -8, (424, 800), (362, 812), LIE_FEET, 6)),                 # face-down flop
         (T_UP-.25, KF(LIE_H, -8, (426, 800), (364, 812), LIE_FEET, 6)),
         (T_UP, KF((330, 672), -90, (360, 640), (300, 650), UP_FEET, 0)),
         (DURATION, KF((330, 672), -90, (360, 642), (300, 652), UP_FEET, 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'angry'), (COLD, 'neutral'), (T_STUCK, 'tired'), (T_PUSH[0], 'angry'), (T_KICK+.1, 'shock'),
        (T_SHAKE, 'angry'), (T_DONE, 'grin'), (T_ERR, 'shock'), (T_FLOP, 'sad'), (T_FULL, 'shock'), (T_UP+.2, 'tired')]
LOOK = [(0, (1, 0)), (COLD, (-1, -.6)), (T_PUSH[0], (1, .2)), (T_DONE, (-1, -.6)), (T_FULL, (-1, -.4)),
        (T_UP, (-1, .3))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = squash(s, .2, t, amount=.1)
    for at in T_PUSH:
        s = squash(s, at, t, amount=.12)
    s = stretch(s, T_KICK+.1, t, amount=.12)
    s = stretch(s, T_DONE, t, amount=.16)
    s = squash(s, T_FLOP, t, amount=.16)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ the download window

def window(p, t):
    p.rect((-20, -400, 560, GROUND), '#dfe6ee')
    for x in range(-20, 560, 40):
        p.line([(x, 300), (x, GROUND)], '#d5dde7', 1.5)
    x0, y0, x1, y1 = WIN
    p.rect((x0, y0, x1, y1), '#e9eef3', stroke='#90a4ae', width=3, radius=10)
    p.rect((x0, y0, x1, y0+40), '#37474f', radius=10)
    p.rect((x0, y0+28, x1, y0+40), '#37474f')
    for k, c in enumerate(('#ef5350', '#ffca28', '#66bb6a')):
        p.ellipse((x0+12+k*20, y0+14, x0+24+k*20, y0+26), c)
    world_text(p, ((x0+x1)/2+20, y0+20), 'Downloading...  my_game_FINAL_final.zip', 11, (230, 230, 235, 255))
    tx0, ty0, tx1, ty1 = TRACK
    p.rect((tx0, ty0, tx1, ty1), '#eceff1', stroke='#b0bec5', width=2, radius=8)
    ex = edge_x(t)
    if ex > tx0+4:
        p.rect((tx0, ty0, ex, ty1), GREEN, radius=8)
        for k in range(int((ex-tx0)/24)):                                              # stripes
            xs = tx0+k*24+(t*40) % 24
            if xs+10 < ex:
                p.line([(xs, ty1-4), (xs+10, ty0+4)], '#66bb6a', 5)
    pct = int(round(progress(t)*100))
    pop = 1.
    for at in (COLD+.34, COLD+.68, T_DONE, T_PRESS, T_FULL):
        if at <= t < at+.25:
            pop = 1+.3*(1-(t-at)/.25)
    col = (229, 57, 53, 255) if T_ERR <= t < T_PRESS else (35, 35, 43, 255)
    if COLD <= t < T_WON:
        world_text(p, (250, 530), '%d%%' % pct, 52*pop, col)
    if T_DONE <= t < T_ERR or t >= T_FULL:
        p.rect((90, 662, 290, 702), '#e8f5e9', stroke=GREEN, width=2, radius=8)
        p.line([(106, 682), (116, 692), (134, 672)], GREEN, 5)
        world_text(p, (206, 682), 'COMPLETE', 20, (46, 125, 50, 255))
    if T_ERR <= t < T_FULL:
        dx = 6*math.sin((t-T_ERR)*50)*max(0., 1-(t-T_ERR)*2)
        p.rect((90+dx, 662, 300+dx, 702), '#ffebee', stroke='#e53935', width=2, radius=8)
        world_text(p, (195+dx, 682), 'ERROR. Try again.', 17, (198, 40, 40, 255))
    if t >= T_ERR+.3:
        hit = T_PRESS-.05 <= t < T_PRESS+.15
        bx0, by0, bx1, by1 = RETRY
        p.rect((bx0, by0+(3 if hit else 0), bx1, by1), '#1565c0' if hit else '#1e88e5', stroke=INK, width=2, radius=8)
        world_text(p, ((bx0+bx1)/2, (by0+by1)/2+(3 if hit else 0)), 'RETRY', 16, (255, 255, 255, 255))
    p.rect((-20, GROUND, 560, 980), '#b0bec5')
    for x in range(-20, 560, 50):
        p.line([(x, GROUND), (x-14, 980)], '#a3b1b9', 1.2)
    shell(p, 470, GROUND+26, 1.3)


def biscuit(p, t):
    if t < T_DOG0:
        return
    q = ease(clamp((t-T_DOG0)/.5))
    x = mix(-60, DOGX, q)
    y = GROUND
    mode = 'stand' if t < T_DOG0+.5 else 'sit'
    if T_PRESS-.2 <= t < T_PRESS+.25:
        u = (t-T_PRESS+.2)/.45
        y -= 60*math.sin(math.pi*u)
        mode = 'jump'
    draw_dog(p, x, y, t, mode=mode, look=1, mood='wink' if t >= T_BWINK else 'smug', scale=1.6)


# ================================================================ overlays

def cold_overlay(im, t, s, z, off):
    """Frame 0: sweat drops on the face + a big 99% plate with an almost-full bar."""
    p = Painter(im, z, off)
    hx, hy = s['head']
    for k, (dx, dy) in enumerate(((-26, -6), (24, 4), (-18, 14))):
        yy = hy+dy+((t*1.6+k*.3) % 1)*10
        p.poly([(hx+dx, yy-6), (hx+dx+3, yy+2), (hx+dx-3, yy+2)], '#4fc3f7', stroke=INK, width=.4)
    q = Painter(im)
    q.rect((40, 760, 500, 880), '#ffffff', stroke=INK, width=4, radius=16, a=.95)
    q.rect((60, 840, 480, 864), '#eceff1', radius=8)
    q.rect((60, 840, 476, 864), GREEN, radius=8)
    q.d.text(q.p((270, 800)), '99%', font=font(round(64*q.scale)), anchor='mm', fill=(229, 57, 53, 255))


def wait_cursor(im, t):
    """Foreground: a giant spinning wait-cursor right at the camera."""
    if not ((COLD+.2 <= t < T_DONE) or (T_ERR+.3 <= t < T_PRESS)):
        return
    p = Painter(im)
    cx, cy, r = 70, 880, 70
    p.ellipse((cx-r, cy-r, cx+r, cy+r), '#ffffff', stroke=INK, width=4, a=.9)
    for k in range(12):
        a = k*math.pi/6-t*8
        shade = int(60+180*((k/12+t*1.3) % 1))
        p.line([(cx+(r-34)*math.cos(a), cy+(r-34)*math.sin(a)), (cx+(r-12)*math.cos(a), cy+(r-12)*math.sin(a))],
               (shade, shade, shade), 7)


# ================================================================ camera & frames

CLOSE = (2.6, 392, 566)
WIDE = (1.32, 312, 600)
CAM = [(COLD, (1.45, 300, 600)), (T_STUCK, (1.45, 310, 600)), (T_STUCK+.05, (2.6, 340, 560)), (T_PUSH[0]-.16, (2.7, 340, 560)),
       (T_PUSH[0]-.15, (1.7, 350, 600)), (T_KICK, (1.6, 350, 620)),
       (T_SHAKE, (1.5, 340, 600)), (T_DONE, (1.4, 300, 590)), (T_ERR, (1.5, 262, 600)), (T_FLOP, WIDE),
       (T_PRESS-.3, WIDE), (T_PRESS-.35, (1.75, 220, 660)), (T_FULL+.1, (1.8, 220, 660)), (T_WON, WIDE),
       (T_END, (1.4, 290, 640)), (T_BWINK-.02, (1.4, 290, 640)), (T_BWINK, (2.6, DOGX+30, GROUND-80)),
       (DURATION, (2.7, DOGX+30, GROUND-80))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((T_PUSH[0], 5.), (T_PUSH[1], 5.), (T_KICK, 9.), (T_SHAKE, 10.), (T_ERR, 12.), (T_FLOP, 6.))


def frame(t, width=1080):
    if t < COLD:
        h0 = hero(t)['head']
        z, c = clamp_camera(5.2+.1*t, (h0[0]-6, h0[1]+4))
        shakes = ((0., 9.),)
    else:
        z, c = clamp_camera(*camera(t))
        shakes = SHAKES
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in shakes:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    window(p, t)
    p.ellipse((s['hip'][0]-44, GROUND-6, s['hip'][0]+44, GROUND+8), '#90a4ae', a=.35)
    draw_actor(im, s, z, off, halo=(120, 132, 150), strength=1.)
    biscuit(p, t)
    if T_KICK+.05 <= t < T_KICK+.7:
        q = (t-T_KICK-.05)/.65
        world_text(p, (470, 610-20*q), 'OW!', 30*(1+.5*max(0., 1-q*5)), (255, 197, 49, round(255*min(1, (1-q)*3))),
                   stroke=2.5)
    impact(im, (edge_x(t), (TRACK[1]+TRACK[3])/2), t, T_KICK, z, off, size=30)
    impact(im, ((RETRY[0]+RETRY[2])/2, RETRY[1]), t, T_PRESS, z, off, size=24, color=(120, 200, 255))
    impact(im, (300, 520), t, T_FULL, z, off, size=40, color=(105, 240, 174))
    speed_lines(im, t, T_ERR, T_ERR+.3, direction=-1)
    speed_lines(im, t, T_PRESS, T_FULL, direction=1)
    wait_cursor(im, t)
    if t < COLD:
        cold_overlay(im, t, s, z, off)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(100, 64, [('STUCK AT', WHITE)], 0), (172, 80, [('99%...', GOLD)], .05)]),
    dict(start=T_WON, end=DURATION+1, hit=T_WON+.05, lines=[(260, 56, [('BISCUIT', GOLD)], 0),
                                                          (326, 62, [('WON AGAIN.', WHITE)], .05)]),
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
    return np.concatenate([blip(330, .12), blip(262, .25)])


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .6, .3, 'hook: Stick strains against the bar', 'foley')
    add(fx, voice(.8, 240, 300, vib=30), .05, .26, .2, 'Stick: straining grunt (wordless)', 'voice')
    for k in range(3):
        add(fx, blip(1200+120*k, .06), COLD+.34*k, .3, 0, 'progress ticks 97-98-99' if k == 0 else None, 'foley')
    add(fx, voice(.4, 300, 260), T_STUCK+.05, .18, 0, 'Stick: ...hm (wordless)', 'voice')
    for i, at in enumerate(T_PUSH):
        add(fx, thump(.2, 110, .5), at, .5, .3, 'shoves the bar' if i == 0 else None, 'foley')
        add(fx, voice(.3, 260, 320), at, .2, .2)
    add(fx, clunk(.3, 120), T_KICK, .6, .3, 'kick', 'foley')
    add(fx, voice(.35, 700, 450, vib=30), T_KICK+.05, .3, .2, 'Stick: OW! (wordless)', 'voice')
    add(fx, whoosh(.4, 300, 1500), T_SHAKE, .35, .2, 'shakes the window', 'foley')
    add(fx, bell_ring(.9), T_DONE, .4, 0, '100% COMPLETE chime', 'foley')
    add(fx, voice(.35, 420, 620), T_DONE+.05, .26, 0, 'Stick: YES! (wordless)', 'voice')
    add(fx, err(), T_ERR, .55, 0, 'ERROR', 'foley')
    add(fx, whoosh(.3, 2500, 4000)[::-1].copy(), T_ERR, .4, 0, 'bar drops to 0', 'foley')
    add(fx, voice(.5, 500, 300, vib=40), T_ERR+.1, .26, 0, 'Stick: noooo (wordless)', 'voice')
    add(fx, thump(.3, 80, .6), T_FLOP, .6, 0, 'face-down flop', 'foley')
    for k in range(4):
        add(fx, click_metal(.02, 1800+200*k), T_DOG0+.1+k*.12, .25, -.5, 'Biscuit trots in' if k == 0 else None, 'foley')
    add(fx, whoosh(.3, 800, 2400), T_PRESS-.2, .3, -.4, 'Biscuit hops', 'foley')
    add(fx, click_metal(.03, 2600), T_PRESS, .45, -.4, 'Biscuit taps RETRY', 'foley')
    add(fx, whoosh(.3, 500, 3000), T_PRESS, .35, 0, 'bar zooms to 100', 'foley')
    add(fx, bell_ring(.9), T_FULL, .45, 0, 'COMPLETE again', 'foley')
    add(fx, voice(.3, 520, 700), T_FULL+.1, .22, 0, 'Stick: whaa? (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    add(fx, bell_ring(.9, 2400), T_BWINK, .3, -.3, 'Biscuit winks', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 500)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='computer fan hum', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    t0, b = COLD, 0
    while t0 < T_ERR-.05:                                                              # waiting-room elevator loop
        add(mus, pluck(midi([67, 71, 74, 71, 69, 72, 76, 72][b % 8]), .35, .8), t0, .1, .2*(1 if b % 2 else -1))
        t0 += .25
        b += 1
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_FULL), T_FULL, .24, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: elevator-music waiting loop that stops on '
                       'ERROR; a bright chord when Biscuit wins', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261232)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
