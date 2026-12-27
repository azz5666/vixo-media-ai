"""Mini-game: "FIND THE REMOTE in 3 seconds" (shared pain: you can never find the TV remote).

Frame 0: big question + a 3-2-1 timer over a living room full of dark rectangles (phone, book, game controller,
chocolate bar). The real remote honestly sticks out between two sofa cushions — black edge + red power button. Stick
searches with a magnifying glass in all the wrong places. TIME'S UP! — zoom + red ring on the remote. Twist: Stick
gives up, flops onto the sofa... right on the remote: the TV clicks on. He pulls it out from under himself: FOUND IT.
The sleeping dog wakes up and watches TV. Signature ending: stage.cap_fix + stick_logo.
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

T_THROW = .2
T_UP = 3.0
T_ANS = 3.35
T_SIT0, T_SIT1 = 5.1, 5.65
T_CLICK = 5.72
T_PULL = 6.35
T_ASK = 6.9
T_END = 8.0
DURATION = 8.9

SOFA = (190, 650, 520, 790)
REMOTE = (414, 696)                 # in the gap between the 3rd and 4th cushion
CUSHIONS = [(232, 680, '#90a4ae'), (296, 684, '#78909c'), (364, 680, '#90a4ae'), (462, 682, '#78909c')]
TV = (290, 404, 430, 486)
DOGXY = (262, GROUND)
SIT = (414, 722)
SIT_FEET = ((466, GROUND), (488, GROUND))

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


def world_text(p, xy, text, size, fill=(40, 40, 46, 255), stroke=0):
    sw = round(stroke*p.scale*p.zoom)
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale*p.zoom))), anchor='mm', fill=fill,
             stroke_width=sw, stroke_fill=(35, 35, 43, fill[3]) if sw else None)


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -84, (196, 610), (160, 640), FEET, -8)),
         (T_THROW, KF((134, 668), -100, (110, 500), (150, 520), ((122, GROUND-4), (146, GROUND-4)), 8)),   # throws a cushion
         (.8, KF((138, 672), -80, (188, 560), (156, 640), ((126, GROUND), (150, GROUND)), -4)),
         (1.5, KF((134, 672), -100, (98, 520), (118, 640), ((122, GROUND), (146, GROUND)), 10, -1)),   # looks up, wrong way
         (2.3, KF((142, 672), -84, (198, 640), (156, 650), ((130, GROUND), (154, GROUND)), -10)),
         (T_UP, KF(H, -96, (98, 560), (168, 560), FEET, 8)),                          # time's up: shrug
         (T_ANS+.4, KF(H, -92, (158, 600), (118, 640), FEET, 0)),
         (4.8, KF(H, -92, (158, 600), (118, 640), FEET, 0)),
         (T_SIT0, KF((170, 672), -90, (200, 640), (150, 650), ((158, GROUND), (182, GROUND)), 0)),
         (5.4, KF((300, 672), -90, (330, 640), (280, 650), ((288, GROUND), (312, GROUND)), 0)),
         (T_SIT1-.12, KF((408, 676), -84, (450, 640), (370, 640), ((410, GROUND), (434, GROUND)), 4)),
         (T_SIT1, KF(SIT, -104, (470, 700), (360, 700), SIT_FEET, 0)),                # falls back onto the remote
         (T_CLICK+.12, KF((414, 708), -108, (470, 620), (360, 620), SIT_FEET, 12)),   # TV! jumps a little
         (T_PULL-.25, KF(SIT, -96, (466, 690), (380, 742), SIT_FEET, 8)),             # feels under himself
         (T_PULL+.15, KF(SIT, -94, (466, 690), (342, 590), SIT_FEET, -4)),            # FOUND IT (far hand)
         (T_END-.2, KF(SIT, -92, (462, 694), (352, 650), SIT_FEET, 0)),
         (DURATION, KF(SIT, -92, (462, 696), (352, 652), SIT_FEET, 0)),
    ]
    k.sort(key=lambda x: x[0])
    return k


FACING = [(0, 1), (1.5, -1), (2.3, 1)]
EXPR = [(0, 'angry'), (.8, 'smug'), (1.5, 'neutral'), (T_UP, 'sad'), (T_ANS+.4, 'shock'), (T_SIT0, 'tired'),
        (T_CLICK, 'shock'), (T_PULL+.15, 'tired'), (T_PULL+.6, 'smug')]
LOOK = [(0, (1, .7)), (1.5, (1, -.8)), (2.3, (1, .5)), (T_UP, (0, -1)), (T_ANS+.4, (1, .2)), (T_SIT0, (1, 0)),
        (T_CLICK, (-1, -.6)), (T_PULL+.15, (1, -.2)), (T_PULL+.6, (0, 0))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), track(t, FACING))
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = squash(s, T_THROW, t, amount=.14)
    s = stretch(s, T_CLICK, t, amount=.16)
    s = squash(s, T_SIT1, t, amount=.14)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ room

def cushion(p, x, y, col):
    p.ellipse((x-34, y-24, x+34, y+24), col, stroke='#455a64', width=1.5)
    p.line([(x-18, y-6), (x+16, y+8)], '#607d8b', 1.2)


def remote(p, xy, ang=-12., big=1.):
    x, y = xy
    r = math.radians(ang)
    c, sn = math.cos(r), math.sin(r)

    def R(u, v):
        return x+u*c*big-v*sn*big, y+u*sn*big+v*c*big
    p.poly([R(-20, -6), R(20, -6), R(20, 6), R(-20, 6)], '#212121', stroke='#000000', width=1)
    cx, cy = R(-13, 0)
    p.ellipse((cx-2.6*big, cy-2.6*big, cx+2.6*big, cy+2.6*big), '#d32f2f')
    for k in range(3):
        bx, by = R(-2+k*6, 0)
        p.ellipse((bx-1.6*big, by-1.6*big, bx+1.6*big, by+1.6*big), '#9e9e9e')


def dog(p, t):
    """Sleeping dog on the floor; wakes up when the TV clicks on and watches it, wagging."""
    x, y = DOGXY
    C, D = '#c58b4a', '#8d5a2b'
    awake = t >= T_CLICK+.1
    wag = 14*math.sin(t*16) if awake else 0
    p.line([(x+30, y-12), (x+48, y-20+wag*.5)], D, 5)
    p.ellipse((x-34, y-30, x+34, y), C, stroke=INK, width=1.5)
    hx, hy = x-34, y-24-(8 if awake else 0)
    p.ellipse((hx-18, hy-16, hx+18, hy+16), C, stroke=INK, width=1.5)
    p.ellipse((hx-4, hy-14, hx+10, hy+10), D)
    p.ellipse((hx-28, hy-2, hx-8, hy+12), '#e8c18f', stroke=INK, width=1)
    p.ellipse((hx-31, hy+1, hx-24, hy+7), INK)
    if awake:
        p.ellipse((hx-12, hy-9, hx-4, hy-1), INK)
    else:
        p.line([(hx-13, hy-4), (hx-4, hy-4)], INK, 1.6)
        q = (t*.7) % 1
        world_text(p, (hx+4+10*q, hy-30-20*q), 'z', 12+6*q, (90, 90, 110, round(255*(1-q))))


def tv(p, t):
    x0, y0, x1, y1 = TV
    p.rect((x0-6, y0-6, x1+6, y1+6), '#263238', radius=6)
    if t < T_CLICK:
        p.rect((x0, y0, x1, y1), '#101418')
        p.line([(x0+10, y0+10), (x0+40, y0+24)], '#37474f', 3)                         # glare
        return
    q = t-T_CLICK
    if q < .12:
        p.rect((x0, y0, x1, y1), '#ffffff')
        return
    cols = ['#ffeb3b', '#00e5ff', '#76ff03', '#ff4081', '#e53935', '#2979ff']
    w = (x1-x0)/6
    for k, c in enumerate(cols):
        p.rect((x0+k*w, y0, x0+(k+1)*w, y1-22), c)
    p.rect((x0, y1-22, x1, y1), '#212121')
    world_text(p, ((x0+x1)/2, y1-11), 'DOG TV', 11, (255, 255, 255, 255))


def room(p, t):
    p.rect((-20, -400, 560, GROUND), '#d7ccc8')
    for x in range(-20, 560, 40):
        p.line([(x, 300), (x, GROUND)], '#cdbfb9', 1.5)
    tv(p, t)
    p.rect((-20, GROUND, 560, 980), '#a1887f')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#8d6e63', 1.2)
    x0, y0, x1, y1 = SOFA                                                               # grey-blue sofa
    p.rect((x0, y0-50, x1, y0+30), '#546e7a', stroke='#37474f', width=2, radius=14)
    p.rect((x0-14, y0+20, x1+14, y1), '#455a64', stroke='#37474f', width=2, radius=12)
    p.rect((x0-26, y0-10, x0+12, y1), '#37474f', stroke='#263238', width=2, radius=10)
    p.rect((x1-12, y0-10, x1+26, y1), '#37474f', stroke='#263238', width=2, radius=10)
    p.rect((x1-14, y0-26, x1+22, y0-12), '#212121')                                     # decoy: a black book on the arm
    p.rect((x1-10, y0-24, x1-6, y0-14), '#c62828')
    for cx, cy, col in CUSHIONS[:3]:
        cushion(p, cx, cy, col)
    p.rect((254, 690, 280, 704), '#212121', radius=2)                                   # decoy: phone between cushions
    p.ellipse((257, 693, 262, 698), '#c62828')
    p.rect((318, 702, 350, 712), '#3e2723', radius=1)                                   # decoy: chocolate bar
    p.rect((326, 702, 334, 712), '#c62828')
    p.rect((190, 668, 214, 682), '#263238', radius=3)                                   # decoy: glasses case on the arm
    if t < T_SIT1:
        remote(p, REMOTE, -14)
    for cx, cy, col in CUSHIONS[3:]:
        cushion(p, cx, cy, col)
    p.rect((240, GROUND-6, 272, GROUND), '#263238', radius=2)                          # decoy: phone
    p.rect((244, GROUND-5, 268, GROUND-2), '#455a64')
    gx, gy = 330, GROUND-10                                                             # decoy: game controller
    p.ellipse((gx-18, gy-8, gx-2, gy+8), '#212121')
    p.ellipse((gx+2, gy-8, gx+18, gy+8), '#212121')
    p.rect((gx-10, gy-7, gx+10, gy+5), '#212121')
    p.ellipse((gx+8, gy-4, gx+12, gy), '#c62828')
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
    if t >= T_UP:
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
    x, y = (REMOTE[0]*z+off[0])*k, (REMOTE[1]*z+off[1])*k
    r = (34+5*math.sin(q*12))*z*k
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse((x-r, y-r, x+r, y+r), outline=(229, 57, 53, 255), width=max(4, round(6*k)))


def popcorn(im, t):
    """Foreground: a popcorn bowl right at the camera during the puzzle."""
    if t >= T_UP:
        return
    p = Painter(im)
    p.poly([(-30, 860), (170, 860), (140, 990), (0, 990)], '#ffffff', stroke=INK, width=3)
    for k in range(4):
        x = -10+k*44
        p.poly([(x, 862), (x+20, 862), (x+12, 990), (x-4, 990)], '#e53935')
    for k in range(11):
        x, y = -14+k*17, 846+((k*37) % 22)
        p.ellipse((x-12, y-10, x+12, y+10), '#fff3c4', stroke='#d4b25a', width=1.5)


# ================================================================ camera & frames

WIDE = (1.3, 268, 640)
CAM = [(0., WIDE), (T_UP-.02, WIDE), (T_ANS+.3, (2.7, REMOTE[0], REMOTE[1]-10)),
       (4.75, (2.75, REMOTE[0], REMOTE[1]-10)), (4.76, (1.45, 300, 600)), (T_SIT1, (1.45, 340, 585)),
       (T_PULL-.05, (1.5, 360, 590)), (T_PULL+.2, (1.5, 360, 575)), (T_END, (1.5, 350, 570)), (DURATION, (1.52, 350, 570))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((T_THROW, 7.), (T_UP, 6.), (T_SIT1, 6.), (T_CLICK, 8.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    room(p, t)
    dog(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8d6e63', a=.35)
    draw_actor(im, s, z, off, halo=(215, 204, 200), strength=.7)
    magnifier(p, s, t)
    if T_SIT1 <= t < T_PULL-.1:                                                         # sticks out from under him
        remote(p, (SIT[0]-30, SIT[1]+18), 8, 1.1)
    if t >= T_PULL-.1:                                                                   # FOUND IT: remote in hand
        remote(p, (s['farhand'][0]-6, s['farhand'][1]-8), -60, 1.25)
    if T_CLICK <= t < T_CLICK+.7:
        q = (t-T_CLICK)/.7
        world_text(p, ((TV[0]+TV[2])/2, TV[1]-22-16*q), 'CLICK!', 30*(1+.6*max(0., 1-q*5)), (255, 197, 49, round(255*min(1, (1-q)*3))), stroke=2.5)
    answer_ring(im, t, z, off)
    impact(im, (SIT[0]-10, SIT[1]+10), t, T_SIT1, z, off, size=28)
    impact(im, ((TV[0]+TV[2])/2, (TV[1]+TV[3])/2), t, T_CLICK, z, off, size=40, color=(255, 255, 255))
    speed_lines(im, t, T_SIT0, T_SIT1, direction=1)
    popcorn(im, t)
    if t < T_THROW+.45:                                                                  # a cushion flies AT the camera
        q = clamp((t+.05)/(T_THROW+.5))
        pp = Painter(im)
        r = mix(40, 240, q*q)
        cx, cy = mix(150, 80, q), mix(560, 700, q)
        pp.ellipse((cx-r*1.4, cy-r, cx+r*1.4, cy+r), '#78909c', stroke='#455a64', width=4, a=1 if q < .85 else (1-q)/.15)
    timer(im, t)
    if T_ANS <= t < T_ANS+.25:
        Painter(im).rect((-20, -20, 560, 980), '#ffffff', a=.6*(1-(t-T_ANS)/.25))
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=T_UP, hit=.05, lines=[(104, 34, [('WHEN YOU LOSE THE REMOTE...', WHITE)], 0), (168, 74, [('FIND IT', GOLD), (' IN 3!', WHITE)], .02)]),
    dict(start=T_UP, end=T_ANS+.3, hit=T_UP+.05, lines=[(124, 70, [("TIME'S UP!", GOLD)], 0)]),
    dict(start=T_ANS+.4, end=T_SIT0, hit=T_ANS+.45, lines=[(124, 80, [('HERE!', GOLD)], 0)]),
    dict(start=T_PULL+.1, end=T_ASK, hit=T_PULL+.15, lines=[(124, 72, [('...FOUND IT.', GOLD)], 0)]),
    dict(start=T_ASK, end=DURATION+1, hit=T_ASK+.05, lines=[(110, 50, [('DID YOU', WHITE)], 0),
                                                          (176, 70, [('FIND IT?', GOLD)], .05)]),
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


def tv_on():
    t = tt(.5)
    return fade(hp_noise(.5)*np.exp(-t*6)*.5+np.sin(2*np.pi*15600*t)*.05, .002, .1)


def hp_noise(d):
    return bp(noise(d), 1500, 7000)


def build_effects():
    fx = np.zeros((S.N, 2))
    for k in range(3):
        add(fx, tick(), k*1.0, .9, .3, 'timer tick 3-2-1' if k == 0 else None, 'foley')
        for j in range(1, 4):
            add(fx, tick(), k*1.0+j*.25, .35, .3)
    add(fx, thump(.3, 70, .6), 0.0, .5, 0, 'hook sting on frame 0: FIND THE REMOTE', 'foley')
    add(fx, whoosh(.3, 300, 1800), T_THROW, .35, -.3, 'Stick throws a cushion', 'foley')
    add(fx, voice(.35, 260, 200), T_THROW+.05, .2, 0, 'Stick: angry grunt (wordless)', 'voice')
    add(fx, voice(.4, 300, 360), 1.2, .16, 0, 'Stick: hmm (wordless)', 'voice')
    add(fx, buzzer(), T_UP, .38, 0, "TIME'S UP buzzer", 'foley')
    add(fx, whoosh(.25, 300, 2000), T_ANS, .35, 0, 'zoom to the answer', 'foley')
    add(fx, bell_ring(.9), T_ANS+.35, .4, .2, 'answer ding: HERE!', 'foley')
    add(fx, voice(.5, 420, 260), T_SIT0, .2, 0, 'Stick: tired sigh (wordless)', 'voice')
    add(fx, thump(.25, 90, .5), T_SIT1, .6, .2, 'flops onto the sofa', 'foley')
    add(fx, click_metal(.03, 2600), T_CLICK-.03, .5, -.2, 'click: he sat on the remote', 'foley')
    add(fx, tv_on(), T_CLICK, .5, -.4, 'TV turns on', 'foley')
    add(fx, voice(.3, 560, 700), T_CLICK+.04, .24, 0, 'Stick: startled yelp (wordless)', 'voice')
    add(fx, voice(.5, 300, 240), T_PULL+.1, .2, 0, 'Stick: ...really? (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.032)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='living room room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    t = 0.
    while t < T_UP-.05:                                                                # tense game-show pulse
        add(mus, pluck(midi(45 if int(t*4) % 2 else 52), .3, .8), t, .22, 0)
        t += .25
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], T_SIT0-T_ANS), T_ANS+.3, .24, 0)
    t = T_CLICK+.15
    while t < DURATION-.3:                                                             # cheesy TV jingle
        add(mus, pluck(midi([72, 76, 79, 76][int((t-T_CLICK)*4) % 4]), .25, 1.), t, .1, -.3)
        t += .25
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: game-show pulse under the timer, bright chord '
                       'for the answer, a cheesy TV jingle after the click', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261227)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
