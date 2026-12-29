"""Stick inside the internet #4, New Year: "00:01. NOT DELIVERED." (shared pain: the Happy New Year text won't send).

Frame 0: Stick (face whole, panic) right next to his giant chat bubble HAPPY NEW YEAR! LOVE YOU with a red "!".
Inside a giant messenger (no logos) he hits RETRY — spinner — "!" again. He lifts the bubble over his head and jumps
towards the signal icon: 1 bar... 3 bars — WHOOSH, Delivered. He celebrates. The camera rises to the chat header:
WORK TEAM (47) (it was in tiny letters there all along). Replies pour in: ok / lol / love you too?? / who is this.
Last reply: BOSS — see you Monday :). Signature ending: stage.cap_fix + stick_logo.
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
BLUE = '#1e88e5'

COLD = 1.0
T_RETRY = (1.2, 1.75)
T_LIFT = 2.3
T_JUMP = (2.75, 3.25)
T_SEND = 3.55
T_YES = 3.85
T_HEADER = 4.5
T_REPLIES = (5.1, 5.55, 6.0, 6.45)
T_BOSS = 7.1
T_WON = 7.9
T_END = 9.2
DURATION = 10.1
SX = 110                             # Stick steps right while the camera is on the chat header

BUBBLE = (252, 630, 432, 708)        # his message bubble (x0, y0, x1, y1) at rest
H = (180, 672)
FEET = ((168, GROUND), (192, GROUND))
FEETR = ((168+SX, GROUND), (192+SX, GROUND))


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


def world_text(p, xy, text, size, fill=(40, 40, 46, 255), stroke=0, anchor='mm'):
    sw = round(stroke*p.scale*p.zoom)
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale*p.zoom))), anchor=anchor, fill=fill,
             stroke_width=sw, stroke_fill=(35, 35, 43, fill[3]) if sw else None)


def bars(t):
    if t < T_JUMP[0]:
        return 1
    if t < T_JUMP[1]:
        return 2
    return 3


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -96, (222, 500), (224, 540), FEET, 8)),                           # grabs the bubble by his face
         (.2, KF((180, 658), -94, (218, 494), (220, 532), ((168, GROUND-14), (192, GROUND-14)), 12)),   # jolt
         (.5, KF(H, -96, (222, 500), (224, 540), FEET, 8)), (COLD-.001, KF(H, -96, (222, 502), (224, 542), FEET, 8))]
    for at in T_RETRY:                                                                  # taps RETRY
        k.append((at-.12, KF(H, -90, (260, 660), (140, 650), FEET, 0)))
        k.append((at, KF((186, 676), -78, (300, 745), (140, 660), ((174, GROUND), (198, GROUND)), -6)))
    k += [(T_LIFT-.15, KF(H, -90, (250, 650), (170, 650), FEET, 0)),
          (T_LIFT, KF(H, -92, (240, 480), (160, 480), FEET, -10)),                      # bubble over his head
          (T_JUMP[0]-.12, KF((180, 700), -92, (240, 500), (160, 500), FEET, -10)),
          (T_JUMP[0], KF((180, 600), -92, (240, 400), (160, 400), ((168, GROUND-80), (192, GROUND-70)), -14)),
          (T_JUMP[0]+.25, KF((180, 700), -92, (240, 500), (160, 500), FEET, -10)),
          (T_JUMP[1], KF((180, 590), -92, (240, 390), (160, 390), ((168, GROUND-90), (192, GROUND-80)), -16)),
          (T_SEND, KF((180, 640), -92, (250, 380), (150, 380), ((168, GROUND-30), (192, GROUND-30)), -14)),
          (T_YES, KF(H, -92, (250, 500), (110, 500), FEET, 10)),                       # YES!
          (T_HEADER, KF(H, -92, (250, 504), (110, 504), FEET, 10)),
          (T_HEADER+.25, KF((182+SX, 674), -100, (150+SX, 540), (220+SX, 540), ((170+SX, GROUND-4), (194+SX, GROUND-4)), 12)),
          (T_REPLIES[2], KF((180+SX, 676), -96, (160+SX, 560), (210+SX, 560), FEETR, 14)),
          (T_BOSS, KF((180+SX, 677), -98, (170+SX, 520), (200+SX, 520), FEETR, 16)),    # the boss replied
          (T_WON, KF((178+SX, 690), -104, (200+SX, 640), (150+SX, 650), FEETR, 12)),
          (DURATION, KF((178+SX, 690), -104, (200+SX, 642), (150+SX, 652), FEETR, 12))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (.6, 'panic'), (COLD+.1, 'determined'), (T_RETRY[1]+.1, 'rage'), (T_LIFT, 'determined'), (T_YES, 'grin'),
        (T_HEADER+.2, 'shock'), (T_REPLIES[1], 'panic'), (T_REPLIES[3], 'disgust'), (T_BOSS+.05, 'shock'), (T_BOSS+.5, 'cry')]
LOOK = [(0, (1, 0)), (COLD, (1, .3)), (T_LIFT, (0, -1)), (T_YES, (0, -1)), (T_HEADER, (0, -1)), (T_REPLIES[0], (-1, -.3)),
        (T_WON, (0, 0))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, .3, t, amount=.14)
    for at in T_RETRY:
        s = squash(s, at, t, amount=.08)
    for at in T_JUMP:
        s = stretch(s, at, t, amount=.12)
    s = stretch(s, T_YES, t, amount=.14)
    s = stretch(s, T_HEADER+.2, t, amount=.18)
    s = stretch(s, T_BOSS+.05, t, amount=.2)
    s = squash(s, T_WON, t, amount=.1)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ the messenger

def bubble_rect(t, s):
    if t < COLD:                                                                        # held right by his face
        dx = 6*math.sin(t*60)*max(0., 1-abs(t-.2)*5)
        return 228+dx, 474, 384+dx, 546
    x0, y0, x1, y1 = BUBBLE
    if T_LIFT-.1 <= t < T_SEND:                                                         # carried over his head
        hx = (s['hand'][0]+s['farhand'][0])/2
        hy = min(s['hand'][1], s['farhand'][1])
        return hx-100, hy-80, hx+100, hy
    if T_SEND <= t:                                                                     # shot up into the chat
        q = ease(clamp((t-T_SEND)/.3))
        return mix(230, 248, q), mix(300, 376, q)-60*(1-q), mix(430, 428, q), mix(380, 446, q)-60*(1-q)
    return x0, y0, x1, y1


def my_bubble(p, t, s):
    x0, y0, x1, y1 = bubble_rect(t, s)
    p.rect((x0, y0, x1, y1), BLUE, radius=16)
    fs = 14 if (x1-x0) < 180 else 16
    world_text(p, ((x0+x1)/2, (y0+y1)/2-12), 'HAPPY NEW YEAR!', fs, (255, 255, 255, 255))
    world_text(p, ((x0+x1)/2, (y0+y1)/2+14), 'LOVE YOU', fs, (255, 255, 255, 255))
    if COLD <= t < T_LIFT-.1:                                                   # the RETRY button he keeps tapping
        pr = min([abs(t-at) for at in T_RETRY])
        k = .1*max(0., 1-pr/.12)
        bx0, by0, bx1, by1 = 290, 724, 394, 760
        cx_, cy_ = (bx0+bx1)/2, (by0+by1)/2
        p.rect((cx_-(cx_-bx0)*(1+k), cy_-(cy_-by0)*(1-k*2), cx_+(bx1-cx_)*(1+k), cy_+(by1-cy_)*(1-k*2)),
               '#ff7a45', radius=12, stroke='#ffffff', width=2)
        world_text(p, (cx_, cy_), 'RETRY', 17, (255, 255, 255, 255))
    if t < T_SEND:
        spinning = any(at <= t < at+.4 for at in T_RETRY) or T_JUMP[1] <= t < T_SEND
        cx, cy = (x1-6, y0-14) if t < COLD else (x0-22, (y0+y1)/2)
        if spinning:
            for k in range(8):
                a = k*math.pi/4-t*9
                p.line([(cx+6*math.cos(a), cy+6*math.sin(a)), (cx+12*math.cos(a), cy+12*math.sin(a))],
                       (int(90+160*k/8),)*3, 2.5)
        else:
            r = 22 if t < COLD else 14
            p.ellipse((cx-r, cy-r, cx+r, cy+r), '#e53935', stroke='#ffffff', width=2)
            world_text(p, (cx, cy), '!', 30 if t < COLD else 20, (255, 255, 255, 255))
            if COLD <= t < T_LIFT-.1:                                                   # no second text in frame 0
                world_text(p, ((x0+x1)/2, y1+12), 'Not delivered', 11, (229, 57, 53, 255))
    else:
        world_text(p, (x1-34, y1+12), 'Delivered', 10, (176, 190, 197, 255))
        p.line([(x1-8, y1+12), (x1-4, y1+16), (x1+2, y1+8)], BLUE, 2)


def replies(p, t):
    msgs = [('ok', 372, 18), ('lol', 426, 18), ('love you too??', 480, 18), ('who is this', 538, 22),
            ('see you Monday :)', 608, 20)]
    for i, ((txt, y, fs), at) in enumerate(zip(msgs, T_REPLIES+(T_BOSS,))):
        if t < at:
            continue
        q = ease(clamp((t-at)/.16))
        pop_ = 1+.25*math.sin(math.pi*clamp((t-at)/.22))
        w = (26+len(txt)*fs*.58)*pop_
        h = (fs+22)*pop_
        x0 = mix(-w, 62, q)
        boss = i == 4
        if boss:
            world_text(p, (x0+8, y-12), 'BOSS', 13, (255, 122, 69, 255), anchor='lm')
        p.rect((x0, y, x0+w, y+h), '#5d4037' if boss else '#37474f', radius=14,
               stroke='#ffc531' if boss else None, width=2 if boss else 0)
        world_text(p, (x0+w/2, y+h/2), txt, fs*pop_, (255, 255, 255, 255))


def messenger(p, t):
    p.rect((-20, -400, 560, GROUND), '#1c2333')
    p.rect((-20, 280, 560, 312), '#263238')                                             # status bar
    world_text(p, (60, 296), '00:01', 13, (255, 255, 255, 255))
    for k in range(4):
        h = 6+k*5
        on = k < bars(t)
        p.rect((470+k*10, 304-h, 476+k*10, 304), '#ffffff' if on else '#546e7a')
    p.rect((-20, 312, 560, 362), '#263043', stroke='#37474f', width=1)                  # chat header
    p.line([(30, 337), (22, 345), (30, 353)], '#546e7a', 3)
    p.ellipse((44, 322, 74, 352), '#90a4ae')
    header_big = t >= T_HEADER
    if t >= COLD:                                                                       # hidden in the hook frame
        world_text(p, (88, 337), 'WORK TEAM (47)', 22 if header_big else 12, (236, 239, 241, 255), anchor='lm')
    for k, (y, w) in enumerate(((390, 160), (450, 120))):                               # older grey messages
        if t < T_REPLIES[0]:
            p.rect((30, y, 30+w, y+40), '#37474f', radius=14)
            p.rect((44, y+15, 20+w, y+25), '#546e7a', radius=4)
    p.rect((-20, GROUND, 560, 980), '#263043')                                          # keyboard = the floor
    for r in range(3):
        for c in range(10):
            p.rect((14+c*52, GROUND+14+r*44, 58+c*52, GROUND+50+r*44), '#37474f', radius=6)
    shell(p, 470, GROUND-6, 1.2)


def signal_icon(im, t):
    """Big screen-space signal meter while he climbs towards the network."""
    if not (T_LIFT-.1 <= t < T_SEND+.5):
        return
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    sc = im.width/1080
    a = ease(clamp((t-(T_LIFT-.1))/.15))*(1-ease(clamp((t-T_SEND-.3)/.2)))
    if a <= 0:
        return
    x0, base = 800*sc, 520*sc
    d.rounded_rectangle((x0-24*sc, base-196*sc, x0+232*sc, base+24*sc), radius=28*sc, fill=(35, 35, 43))
    n = bars(t)
    for k in range(4):
        pop_ = 0.
        for j, at in enumerate((T_JUMP[0], T_JUMP[1])):
            if k == j+1:
                pop_ = .35*max(0., 1-abs(t-at)/.15)
        h = (50+k*42)*sc*(1+pop_)
        w = 40*sc
        bx = x0+k*54*sc
        on = k < n if t < T_SEND else True
        d.rounded_rectangle((bx, base-h, bx+w, base), radius=8*sc,
                            fill=(255, 197, 49) if on else (84, 110, 122))


# ================================================================ camera & frames

CAM = [(COLD, (1.45, 280, 640)), (T_LIFT, (1.4, 280, 600)), (T_JUMP[1], (1.35, 280, 560)), (T_SEND, (1.35, 290, 540)),
       (T_HEADER-.02, (1.35, 290, 540)), (T_HEADER, (1.8, 200, 420)), (T_HEADER+.45, (1.8, 200, 420)),
       (T_HEADER+.46, (1.35, 250, 540)), (T_BOSS, (1.35, 250, 540)), (T_BOSS+.15, (1.5, 230, 560)),
       (T_END, (1.45, 240, 580)), (DURATION, (1.45, 240, 590))]


def camera(t):
    if t < COLD:
        return 1.9+.05*t, (266, 566)
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 8.), (T_BOSS, 9.), (T_RETRY[0]+.4, 5.), (T_RETRY[1]+.4, 7.), (T_SEND, 6.), (T_HEADER, 10.), (T_REPLIES[2], 5.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    messenger(p, t)
    carried = T_LIFT-.1 <= t < T_SEND or t < COLD
    if not carried:
        my_bubble(p, t, s)
    draw_actor(im, s, z, off, halo=(40, 50, 70), strength=.8)
    if carried:
        my_bubble(p, t, s)
    replies(p, t)
    signal_icon(im, t)
    if T_SEND <= t < T_SEND+.4:
        speed_lines(im, t, T_SEND, T_SEND+.3, direction=1)
    impact(im, (BUBBLE[0]-22, (BUBBLE[1]+BUBBLE[3])/2), t, T_RETRY[1]+.4, z, off, size=24)
    impact(im, (88, 337), t, T_HEADER, z, off, size=26)
    impact(im, (378, 460), t, .12, z, off, size=26)                                    # punch in the first 0.5 s
    impact(im, (300, 600), t, T_BOSS+.05, z, off, size=28, color=(255, 197, 49))
    impact(im, (290, 440), t, T_SEND+.3, z, off, size=30, color=(100, 181, 246))
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(110, 52, [('00:01. ', WHITE), ('NOT SENT.', GOLD)], 0)]),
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


def pop():
    return fade(np.sin(2*np.pi*(900+600*np.exp(-tt(.08)*40))*tt(.08))*.5, .002, .03)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .6, 0, 'hook hit on frame 0', 'foley')
    add(fx, err(), 0.0, .5, .2, 'NOT DELIVERED error', 'foley')
    add(fx, voice(.45, 560, 720, vib=25), .05, .26, 0, 'Stick: panicked whine (wordless)', 'voice')
    for i, at in enumerate(T_RETRY):
        add(fx, click_metal(.03, 2600), at, .4, .2, 'taps RETRY' if i == 0 else None, 'foley')
        add(fx, err(), at+.4, .45, .2, None, 'foley')
    add(fx, voice(.4, 300, 220, vib=30), T_RETRY[1]+.45, .24, 0, 'Stick: angry growl (wordless)', 'voice')
    for at in T_JUMP:
        add(fx, whoosh(.2, 500, 1800), at-.1, .25, 0, 'jump', 'foley')
        add(fx, blip(1600, .05), at, .25, .4, 'signal bar up', 'foley')
    add(fx, whoosh(.35, 500, 3000), T_SEND, .45, 0, 'WHOOSH: message sent', 'foley')
    add(fx, blip(2200, .1), T_SEND+.3, .4, 0, 'delivered ding', 'foley')
    add(fx, voice(.35, 420, 620), T_YES, .26, 0, 'Stick: YES! (wordless)', 'voice')
    add(fx, thump(.3, 70, .6), T_HEADER, .6, 0, 'WORK TEAM reveal sting', 'foley')
    add(fx, voice(.4, 600, 800), T_HEADER+.05, .26, 0, 'Stick: gasp (wordless)', 'voice')
    for i, at in enumerate(T_REPLIES):
        add(fx, pop(), at, .45, -.3, 'reply pops' if i == 0 else None, 'foley')
    add(fx, pop(), T_BOSS, .55, -.3, 'BOSS reply pop', 'foley')
    add(fx, thump(.3, 55, .7), T_BOSS+.05, .5, 0, 'boss sting', 'foley')
    add(fx, voice(.5, 700, 900, vib=30), T_BOSS+.1, .26, 0, 'Stick: shocked squeak (wordless)', 'voice')
    add(fx, voice(.7, 420, 260, vib=20), T_REPLIES[3]+.1, .22, 0, 'Stick: whimper (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 500)*.025)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='digital hum room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    t0, b = 0., 0
    while t0 < T_HEADER-.05:
        add(mus, pluck(midi([67, 71, 74, 71][b % 4]), .25, .9), t0, .11, .2*(1 if b % 2 else -1))
        t0 += .22
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64)], DURATION-T_HEADER), T_HEADER+.1, .22, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: hopeful bleepy pulse, a sad chord on WORK TEAM',
                       layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261238)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
