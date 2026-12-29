"""Untangling the lights, Part 2 (repeat of the channel's outlier tangled_lights + Biscuit's twist).

Frame 0 (rule 3a): Stick's whole face in a rage right next to a giant knot of holiday lights. "TANGLED. AGAIN."
A timer in the corner races 0:00:01 -> 2:47:00 while he pulls (tighter), shakes and spins (wrapped head to toe).
Biscuit trots in, bites the plug and runs: Stick spins like a top and unwinds. Biscuit plugs it in: a perfect garland
lights up. His timer: 0:00:03. BISCUIT WON AGAIN. Signature ending: stage.cap_fix + stick_logo, then Biscuit winks.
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
BULBS = ['#ffc531', '#e53935', '#40c4ff', '#69f0ae', '#ff7a45']

COLD = 1.0
T_PULL = 1.55
T_SHAKE = 2.15
T_SPIN0, T_SPIN1 = 2.75, 3.85
T_HOP = 4.15
T_DOG = 4.55
T_BITE = 5.3
T_RUN = 5.6
T_UNW = .8
T_PLUG = 6.75
T_WON = 7.45
T_END = 8.2
T_BWINK = 8.95
DURATION = 9.8

OUTLET = (476, 776)
H = (250, 672)
FEET = ((238, GROUND), (262, GROUND))


def KF(hip, torso, hand, far, feet=FEET, head=0, facing=1):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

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


# ================================================================ story state

def wrap(t):
    """How much of Stick is wrapped (0..1)."""
    if t < COLD:
        return 0.
    if t < T_SHAKE:
        return 0.
    if t < T_SPIN0:
        return .15*ease((t-T_SHAKE)/.4)
    if t < T_SPIN1:
        return mix(.15, 1., ease((t-T_SPIN0)/(T_SPIN1-T_SPIN0)))
    if t < T_RUN:
        return 1.
    return 1-ease(clamp((t-T_RUN)/T_UNW))


def spin_phase(t):
    if T_SPIN0 <= t < T_SPIN1:
        return (t-T_SPIN0)*14
    if T_RUN <= t < T_RUN+T_UNW:
        return -(t-T_RUN)*22
    return 0.


def lit(t):
    return t >= T_PLUG


def ball_size(t):
    if t < COLD:
        return 58
    return 46*(1-wrap(t))+(8 if T_PULL <= t < T_SHAKE else 0)


def dog_state(t):
    """x, mode, look, mood"""
    if t < T_DOG:
        return 640, 'stand', -1, 'happy'
    if t < T_BITE:
        q = ease(clamp((t-T_DOG)/.55))
        return mix(640, 336, q), 'stand', -1, 'happy'
    if t < T_RUN:
        return 336, 'stand', -1, 'smug'
    if t < T_PLUG-.2:
        q = ease(clamp((t-T_RUN)/(T_PLUG-.2-T_RUN)))
        return mix(336, 438, q), 'stand', 1, 'happy'
    if t < T_PLUG+.15:
        return 438, 'jump', 1, 'happy'
    return 420, 'sit', -1, 'wink' if T_BWINK <= t < T_BWINK+.5 else 'smug'


def dog_mouth(t):
    x, mode, look, _ = dog_state(t)
    s = 1.25
    return x+look*46*s, GROUND-46*s


# ================================================================ Stick

def keys():
    k = [(0., KF((262, 676), -94, (332, 560), (308, 570), FEET, 10)),                 # cold: the knot by his face
         (.25, KF((262, 664), -92, (338, 548), (312, 556), ((238, GROUND-8), (262, GROUND-8)), 14)),
         (COLD-.001, KF((262, 676), -94, (332, 560), (308, 570), FEET, 10)),
         (COLD, KF(H, -90, (300, 620), (284, 630), FEET, -2)),                       # holds the ball
         (T_PULL-.1, KF(H, -88, (300, 620), (284, 630), FEET, -4)),
         (T_PULL+.2, KF(H, -96, (310, 620), (196, 610), FEET, 6)),                    # pulls one end
         (T_SHAKE, KF(H, -90, (300, 600), (284, 610), FEET, 0)),
         (T_SHAKE+.15, KF(H, -90, (310, 560), (290, 570), FEET, 4)),                  # shakes it
         (T_SHAKE+.3, KF(H, -90, (300, 640), (284, 650), FEET, -4)),
         (T_SHAKE+.45, KF(H, -90, (310, 560), (290, 570), FEET, 4)),
         (T_SPIN0, KF(H, -90, (300, 600), (220, 600), FEET, 0))]
    for a0, a1 in ((T_SPIN0, T_SPIN1), (T_RUN, T_RUN+T_UNW)):
        ts = a0+.1
        i = 0
        while ts < a1:
            q = (ts-a0)/(a1-a0)
            if a0 == T_RUN:
                q = 1-q
            a = (1 if i % 2 else -1)
            fc = a if a0 == T_RUN else 1
            k.append((ts, KF(H, -90+4*a, (mix(310, 272, q), mix(600, 680, q)), (mix(206, 232, q), mix(600, 680, q)),
                             FEET, 6*a, fc)))
            ts += .13
            i += 1
    k += [
        (T_SPIN1, KF(H, -92, (272, 690), (232, 690), FEET, 0)),                      # wrapped tight
        (T_HOP-.1, KF(H, -92, (272, 690), (232, 690), FEET, -6)),
        (T_HOP+.1, KF((250, 656), -92, (272, 672), (232, 672), ((238, GROUND-16), (262, GROUND-16)), 6)),
        (T_HOP+.25, KF(H, -92, (272, 690), (232, 690), FEET, 4)),
        (T_RUN-.05, KF(H, -92, (272, 690), (232, 690), FEET, 8)),
        (T_RUN+T_UNW+.05, KF((246, 680), -84, (330, 640), (180, 640), FEET, -12)),   # dizzy, arms out
        (T_PLUG, KF((252, 680), -96, (330, 650), (180, 650), FEET, 12)),
        (T_PLUG+.3, KF(H, -90, (300, 560), (230, 560), FEET, -4)),                   # what?!
        (T_WON, KF(H, -92, (290, 600), (220, 600), FEET, 0)),
        (T_END, KF(H, -90, (272, 690), (232, 690), FEET, 0)),
        (DURATION, KF(H, -90, (272, 692), (232, 692), FEET, 0)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'rage'), (T_PULL+.2, 'shock'), (T_PULL+.45, 'rage'), (T_SPIN0, 'angry'),
        (T_SPIN1, 'panic'), (T_HOP+.3, 'cry'), (T_RUN, 'shock'), (T_RUN+T_UNW, 'tired'), (T_PLUG+.1, 'shock'),
        (T_WON, 'disgust')]
LOOK = [(0, (1, .2)), (COLD, (1, .4)), (T_PULL, (-1, 0)), (T_SPIN1, (0, 1)), (T_DOG, (1, .4)), (T_RUN, (0, 0)),
        (T_PLUG, (1, .3))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, .2, t, amount=.14)
    s = stretch(s, T_PULL+.2, t, amount=.12)
    s = stretch(s, T_HOP, t, amount=.18)
    for at in (T_SHAKE+.15, T_SHAKE+.45):
        s = squash(s, at, t, amount=.12)
    s = stretch(s, T_RUN, t, amount=.16)
    s = squash(s, T_RUN+T_UNW, t, amount=.14)
    s = stretch(s, T_PLUG+.1, t, amount=.2)
    s = squash(s, T_WON, t, amount=.12)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ the lights

def body_axis(s, u):
    f = point(s['foot'], s['farfoot'], .5)
    if u < .45:
        return point(f, s['hip'], u/.45)
    return point(s['hip'], s['shoulder'], (u-.45)/.55)


def bulbs(p, pts, t, on, step=7):
    for i in range(0, len(pts), step):
        x, y = pts[i]
        col = BULBS[(i//step) % len(BULBS)]
        p.ellipse((x-5, y-6, x+5, y+6), col, stroke=INK, width=.8)
        if on:
            p.glow(x, y, 14 if (t*4+i//step) % 3 > .6 else 9, col, .5)


def coil(p, s, t):
    w = wrap(t)
    if w <= 0:
        return
    pts = []
    n = int(140*w)+2
    ph = spin_phase(t)
    for i in range(n):
        u = i/139
        ax, ay = body_axis(s, u)
        bx, by = body_axis(s, min(1, u+.01))
        dx, dy = bx-ax, by-ay
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy/L, dx/L
        wob = 30*math.sin(u*2*math.pi*7+ph)
        pts.append((ax+nx*wob, ay+ny*wob))
    p.line(pts, '#1b5e20', 3.2)
    bulbs(p, pts, t, False)


def ball(p, t, s):
    r = ball_size(t)
    if r < 4:
        return
    hx, hy = point(s['hand'], s['farhand'], .5) if t < T_SPIN0 else s['hand']
    cx, cy = hx, hy+r*.4
    if t < COLD:
        cx, cy = 352, 548
    rng = np.random.default_rng(7)
    for k in range(16):
        a0 = rng.random()*6.28
        rr = r*(.4+.6*rng.random())
        pts = [(cx+rr*math.cos(a0+j*.35)*(1+.15*math.sin(j+t*6)), cy+rr*.8*math.sin(a0+j*.35)) for j in range(14)]
        p.line(pts, '#2e7d32', 2.6)
    if t < T_PULL:                                                                    # loose ends + the plug: TANGLED
        for (ex, ey), bend in (((cx+68, cy+92), 30), ((cx+60, cy-78), -26), ((cx-52, cy+62), 18),
                               ((cx+8, cy+112), -14)):
            p.line([(cx+(ex-cx)*.4, cy+(ey-cy)*.4), ((cx+ex)/2+bend, (cy+ey)/2-bend), (ex, ey)], '#1b5e20', 3)
            for u in (.55, .8):
                bx, by = mix(cx, ex, u)+bend*.5, mix(cy, ey, u)-bend*.5
                col = BULBS[int(u*10+ex) % 5]
                p.ellipse((bx-5, by-6, bx+5, by+6), col, stroke=INK, width=.7)
                if t < COLD:
                    p.glow(bx, by, 20, col, .6)
        px_, py_ = cx+8, cy+120                                                      # the plug, on the end of a strand
        p.rect((px_-12, py_-10, px_+10, py_+10), '#eeeeee', stroke=INK, width=1.4, radius=2)
        p.line([(px_+10, py_-5), (px_+20, py_-5)], '#bdbdbd', 3)
        p.line([(px_+10, py_+5), (px_+20, py_+5)], '#bdbdbd', 3)
    for k in range(14):
        a = k*.45+t*.5
        x, y = cx+r*.72*math.cos(a), cy+r*.58*math.sin(a*1.3)
        p.ellipse((x-5, y-6, x+5, y+6), BULBS[k % 5], stroke=INK, width=.7)
        if t < COLD:
            flash = t < .2 and k % 4 == 0
            p.glow(x, y, 26 if flash else (18 if (k+int(t*12)) % 4 else 24), '#ffffff' if flash else BULBS[k % 5], .6)
    if t >= COLD and T_PULL <= t:
        fx, fy = s['farhand']
        p.line([(cx-r*.6, cy), ((cx+fx)/2, cy+30), (fx, fy)], '#1b5e20', 3)


def plug_end(t, s):
    f = point(s['foot'], s['farfoot'], .5)
    if t < T_BITE:
        return (f[0]+70, GROUND-4)
    if t < T_PLUG:
        return dog_mouth(t)
    return (OUTLET[0]-8, OUTLET[1])


def plug(p, t, s):
    if t < T_SPIN1:
        return
    f = point(s['foot'], s['farfoot'], .5)
    end = plug_end(t, s)
    if t < T_PLUG:
        p.line([f, ((f[0]+end[0])/2, max(f[1], end[1])-2), end], '#1b5e20', 3)
    p.rect((end[0]-12, end[1]-6, end[0]+2, end[1]+6), '#eeeeee', stroke=INK, width=1)
    p.line([(end[0]+2, end[1]-3), (end[0]+8, end[1]-3)], '#9e9e9e', 2)
    p.line([(end[0]+2, end[1]+3), (end[0]+8, end[1]+3)], '#9e9e9e', 2)


def garland(p, t):
    """The perfect garland Biscuit lit: up the wall, a neat swag across."""
    if not lit(t):
        return
    q = ease(clamp((t-T_PLUG)/.35))
    pts = [(OUTLET[0]-8, OUTLET[1])]
    for i in range(1, 20):
        pts.append((mix(OUTLET[0]-8, 520, i/19), mix(OUTLET[1], 560, i/19)))
    for i in range(1, 90):
        u = i/89
        x = mix(520, 20, u)
        y = 470+70*abs(math.sin(u*math.pi*3))
        pts.append((x, y))
    pts = pts[:max(2, int(len(pts)*q))]
    p.line(pts, '#1b5e20', 4)
    for i in range(0, len(pts), 5):
        x, y = pts[i]
        col = BULBS[(i//5) % len(BULBS)]
        p.glow(x, y, 26 if (t*4+i//5) % 3 > .6 else 18, col, .7)
        p.ellipse((x-7, y-9, x+7, y+9), col, stroke=INK, width=1)


def outlet(p):
    x, y = OUTLET
    p.rect((x-4, y-18, x+20, y+18), '#f5f5f5', stroke=INK, width=1.5, radius=3)
    p.rect((x+4, y-8, x+7, y-2), INK)
    p.rect((x+4, y+2, x+7, y+8), INK)


def backdrop(p, t):
    p.rect((-20, -400, 560, GROUND), '#3949ab' if not lit(t) else '#283593')
    for x in range(-20, 560, 46):
        p.line([(x, -400), (x, GROUND)], '#3442a0', 2)
    if t >= T_PULL:
        p.rect((30, 430, 170, 560), '#1a237e', stroke='#f5f5f5', width=8)
    for k in range(9 if t >= T_PULL else 0):
        p.ellipse((44+k*14, 442+(k*41) % 100, 48+k*14, 446+(k*41) % 100), '#ffffff')
    p.rect((-20, GROUND, 560, 980), '#8d6e63')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#7b5e54', 1.2)
    shell(p, 196, 842, 1.3)


def dizzy(p, s, t):
    if not (T_RUN+T_UNW-.1 <= t < T_PLUG+.2):
        return
    hx, hy = s['head']
    for k in range(3):
        a = t*8+k*2.1
        x, y = hx+34*math.cos(a), hy-44+9*math.sin(a)
        p.ellipse((x-6, y-6, x+6, y+6), '#ffc531', stroke=INK, width=1)


CLOSE = (2.4, 292, 532)
CAM = [(COLD, (2.3, 285, 600)), (T_PULL, (2.1, 275, 600)), (T_SHAKE, (1.9, 270, 605)), (T_SHAKE+.5, (1.7, 270, 610)), (T_SPIN0, (1.7, 270, 620)),
       (T_SPIN1, (1.95, 262, 600)), (T_HOP+.3, (1.7, 280, 640)), (T_DOG+.3, (1.55, 310, 680)),
       (T_RUN+T_UNW, (1.55, 320, 680)), (T_PLUG+.1, (1.45, 315, 650)), (T_WON, (1.5, 320, 660)),
       (T_END, (1.6, 318, 640)), (T_BWINK-.3, (1.6, 318, 640)), (T_BWINK-.1, (2.4, 400, 720)), (DURATION, (2.5, 400, 724))]


def camera(t):
    if t < COLD:
        return CLOSE[0]*(1+.08*math.sin(math.pi*clamp((t-.04)/.2)))+.05*t, (CLOSE[1], CLOSE[2])
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


def timer_text(t):
    if t < COLD:
        return None
    if t < T_BITE:
        q = clamp((t-COLD)/(T_HOP-COLD))
        secs = int(1+(2*3600+47*60-1)*(q**.9))
        return 'STICK', '%d:%02d:%02d' % (secs//3600, secs//60 % 60, secs % 60)
    secs = 1+int(min(2, (t-T_BITE)/(T_PLUG-T_BITE)*3))
    return 'BISCUIT', '0:00:%02d' % secs


def draw_timer(im, t):
    tt_ = timer_text(t)
    if not tt_:
        return
    who, txt = tt_
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    sc = im.width/1080
    hit = T_BITE if who == 'BISCUIT' else COLD
    pop_ = 1+.25*max(0., 1-(t-hit)/.18)
    if t >= T_PLUG:
        pop_ = 1.25+.4*max(0., 1-(t-T_PLUG)/.2)                                        # 0:00:03 stamps in
    w, h = 330*sc*pop_, 120*sc*pop_
    cx, cy = 820*sc, 400*sc
    d.rounded_rectangle((cx-w/2, cy-h/2, cx+w/2, cy+h/2), radius=22*sc, fill=(35, 35, 43),
                        outline=(255, 197, 49) if who == 'BISCUIT' else (255, 122, 69), width=round(5*sc))
    d.text((cx, cy-30*sc*pop_), who, font=font(round(30*sc*pop_)), anchor='mm',
           fill=(255, 197, 49) if who == 'BISCUIT' else (255, 255, 255))
    d.text((cx, cy+18*sc*pop_), txt, font=font(round(54*sc*pop_)), anchor='mm', fill=(255, 255, 255))


SHAKES = ((0., 8.), (T_PULL+.2, 4.), (T_HOP+.1, 5.), (T_RUN, 6.), (T_PLUG, 8.), (T_WON, 5.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    backdrop(p, t)
    outlet(p)
    garland(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#6d4c41', a=.35)
    if t < T_SPIN0:
        draw_actor(im, s, z, off, halo=(57, 73, 171), strength=.7)
        ball(p, t, s)
    else:
        draw_actor(im, s, z, off, halo=(57, 73, 171), strength=.7)
        coil(p, s, t)
        if t < T_SPIN1:
            ball(p, t, s)
    dizzy(p, s, t)
    if .45 <= t < COLD:                                                               # Biscuit peeks in, watching
        q = ease(clamp((t-.45)/.2))
        draw_dog(p, 350, mix(780, 712, q), t, mode='peek', look=-1, mood='happy', scale=1.6)
    x, mode, look, mood = dog_state(t)
    if x < 600:
        draw_dog(p, x, GROUND, t, mode=mode, look=look, mood=mood, scale=1.25)
    plug(p, t, s)
    if lit(t) and t < T_PLUG+.4:
        qq = (t-T_PLUG)/.4
        p.glow(OUTLET[0], OUTLET[1], 40+80*qq, '#ffffff', .8*(1-qq))
    if lit(t) and t < T_PLUG+.12:                                                     # flash: the room lights up
        im.paste(Image.blend(im, Image.new('RGB', im.size, '#fff3c4'), .35*(1-(t-T_PLUG)/.12)))
    impact(im, (312, 600), t, .05, z, off, size=40, color=(255, 216, 77))
    impact(im, (300, 620), t, T_PULL+.2, z, off, size=24)
    impact(im, dog_mouth(T_BITE), t, T_BITE, z, off, size=24, color=(255, 197, 49))
    impact(im, OUTLET, t, T_PLUG, z, off, size=30, color=(255, 255, 255))
    speed_lines(im, t, T_SPIN0, T_SPIN1, direction=1)
    speed_lines(im, t, T_SHAKE, T_SHAKE+.6, direction=-1)
    speed_lines(im, t, T_RUN, T_RUN+T_UNW, direction=-1)
    draw_timer(im, t)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(118, 54, [('TANGLED. ', WHITE), ('AGAIN.', GOLD)], 0)]),
    dict(start=T_WON, end=T_END-.05, hit=T_WON+.05, lines=[(96, 44, [('BISCUIT ', GOLD), ('WON AGAIN.', WHITE)], 0)]),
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


def bark(d=.18):
    t = tt(d)
    f = 520+300*np.exp(-t*25)
    v = np.sin(2*np.pi*np.cumsum(f)/S.SR)+.4*bp(noise(d), 600, 3000)
    return fade(v*.5, .005, .06)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0', 'foley')
    add(fx, rattle(COLD), 0.0, .45, .2, 'light bulbs rattle in the knot', 'foley')
    add(fx, voice(.6, 300, 220, vib=35), .05, .26, 0, 'Stick: furious growl (wordless)', 'voice')
    add(fx, whoosh(.2, 600, 2500), T_PULL, .35, -.2, 'yank', 'foley')
    add(fx, clunk(.12, 300), T_PULL+.2, .45, 0, 'the knot tightens', 'foley')
    for k in range(8):
        add(fx, click_metal(.02, 2200), COLD+.1+k*.4, .12, .5, 'timer ticks (sped up)' if k == 0 else None, 'foley')
    add(fx, rattle(.6), T_SHAKE, .45, 0, 'shakes the ball', 'foley')
    add(fx, rattle(T_SPIN1-T_SPIN0), T_SPIN0, .45, 0, 'spinning, the wire wraps around him', 'foley')
    for k in range(5):
        add(fx, whoosh(.15, 500, 2500), T_SPIN0+k*.2, .3, (-1)**k*.3)
    add(fx, voice(.4, 520, 640), T_SPIN1, .24, 0, 'Stick: muffled mmph (wordless)', 'voice')
    add(fx, thump(.15, 120, .4), T_HOP+.1, .5, 0, 'hop', 'foley')
    add(fx, voice(.6, 420, 280, vib=20), T_HOP+.35, .22, 0, 'Stick: whimper (wordless)', 'voice')
    for k in range(4):
        add(fx, thump(.06, 300, .2), T_DOG+k*.14, .25, .4, 'Biscuit trots in' if k == 0 else None, 'foley')
    add(fx, clunk(.08, 700), T_BITE, .45, .2, 'chomp: Biscuit bites the plug', 'foley')
    add(fx, bark(), T_BITE+.1, .4, .2, 'Biscuit: bark', 'voice')
    add(fx, rattle(T_UNW), T_RUN, .5, 0, 'wire unspools', 'foley')
    for k in range(6):
        add(fx, whoosh(.13, 600, 3000), T_RUN+k*.13, .32, (-1)**k*.4, 'Stick spins like a top' if k == 0 else None,
            'foley')
    add(fx, click_metal(.05, 1500), T_PLUG, .6, .3, 'CLICK: plug in', 'foley')
    add(fx, sparkle(1.2), T_PLUG+.05, .5, 0, 'the garland lights up: shimmer', 'foley')
    add(fx, bell_ring(1.2), T_PLUG+.1, .3, 0, None, 'foley')
    add(fx, voice(.35, 600, 820), T_PLUG+.15, .24, 0, 'Stick: what?! squeak (wordless)', 'voice')
    add(fx, thump(.3, 70, .6), T_WON, .55, 0, 'BISCUIT WON AGAIN sting', 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    add(fx, bark(.12), T_BWINK, .3, .2, 'Biscuit: smug yip on the wink', 'voice')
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
    t0, b = 0., 0
    while t0 < T_HOP-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .3, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_HOP-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .1, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64)], T_PLUG-T_HOP), T_HOP, .18, 0)
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_PLUG), T_PLUG, .3, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: busy festive plucks that stop when he is wrapped, a sad chord; a '
                       'bright shimmering chord when the lights come on', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261230)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
