"""Reserve: "STARTING JANUARY 1ST!" (shared pain: putting everything off until January 1st). Biscuit wins.

Frame 0: Stick (face whole, determined-panic) clutches a long "2027 GOALS" list right next to his face.
Dec 29, 30, 31: the calendar tears away while Stick lies on the couch with chips. JAN 1 — fireworks, 6:00 alarm: Stick
springs up in a headband, jogs in place, opens the door — a blizzard blasts him back. He slaps a sticky note on the
calendar: FEB 1. Biscuit trots in with his leash in his mouth... and drags Stick out into the snow. Biscuit bounces in
the snow, Stick climbs out of the snowdrift. BISCUIT WON AGAIN. Signature ending: stage.cap_fix + stick_logo.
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
DAYS = [(1.0, 'DEC', '29'), (1.7, 'DEC', '30'), (2.4, 'DEC', '31'), (3.1, 'JAN', '1')]
T_JAN = 3.1
T_JOG0, T_JOG1 = 3.4, 4.1
T_DOOR = 4.25
T_SLAM = 4.85
T_NOTE = 5.3
T_DOG0 = 5.85
T_DRAG = 6.6
T_OUT = 7.0
T_STANDUP = 7.9
T_WON = 7.3
T_END = 8.5
DURATION = 9.4

DOOR = (24, 560, 118, GROUND)
CAL = (236, 468, 316, 560)
SOFA = (260, 680, 520, 800)
SIT = (390, 724)
SIT_FEET = ((448, GROUND), (470, GROUND))
H = (300, 672)
FEET = ((288, GROUND), (312, GROUND))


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

LIE_H = (150, 800)
LIE_FEET = ((240, GROUND), (260, GROUND))


def keys():
    k = [(0., KF(SIT, -112, (410, 566), (330, 640), SIT_FEET, 8)),                   # sprawled, list up, chips
         (.3, KF((398, 700), -100, (412, 524), (334, 604), SIT_FEET, -6)),             # jolts up: DEC 31?!
         (.6, KF(SIT, -108, (408, 556), (330, 636), SIT_FEET, -4)),
         (COLD-.001, KF(SIT, -110, (410, 560), (330, 640), SIT_FEET, -2))]
    lazy = KF(SIT, -112, (430, 690), (350, 700), SIT_FEET, 10)                         # sprawled on the couch
    k += [(COLD, lazy), (1.35, KF(SIT, -110, (420, 640), (350, 700), SIT_FEET, 6)),     # chips
          (1.7, lazy), (2.05, KF(SIT, -110, (420, 640), (350, 700), SIT_FEET, 6)), (2.4, lazy),
          (2.75, KF(SIT, -110, (420, 640), (350, 700), SIT_FEET, 6)), (T_JAN-.05, lazy),
          (T_JAN+.2, KF((300, 668), -92, (250, 520), (350, 520), ((288, GROUND-14), (312, GROUND-14)), 0))]   # springs up
    for n in range(6):                                                                  # jogs in place
        at = T_JOG0+n*.12
        up = n % 2
        k.append((at, KF((300, 674), -88, (340-30*up, 620), (260+30*up, 620),
                         ((288, GROUND-(24 if up else 0)), (312, GROUND-(0 if up else 24))), -4)))
    k += [(T_DOOR-.1, KF((170, 672), -96, (120, 640), (200, 650), ((158, GROUND), (182, GROUND)), 0, -1)),
          (T_DOOR+.15, KF((190, 680), -110, (150, 560), (240, 560), ((172, GROUND), (200, GROUND)), 12, -1)),  # blasted
          (T_SLAM-.1, KF((170, 676), -84, (112, 640), (200, 650), ((158, GROUND), (182, GROUND)), -6, -1)),
          (T_SLAM, KF((160, 676), -80, (104, 640), (200, 650), ((150, GROUND), (174, GROUND)), -8, -1)),       # slams
          (T_NOTE-.15, KF((236, 672), -96, (210, 470), (260, 650), ((224, GROUND), (248, GROUND)), -10)),
          (T_NOTE, KF((232, 668), -98, (200, 446), (256, 650), ((220, GROUND-8), (244, GROUND-8)), -12)),       # FEB 1
          (T_NOTE+.3, KF(H, -92, (330, 640), (270, 650), FEET, 4)),
          (T_DOG0+.4, KF(H, -92, (330, 640), (240, 690), FEET, 8)),
          (T_DRAG-.05, KF(H, -96, (330, 640), (220, 700), FEET, 10)),
          (T_DRAG+.2, KF((220, 690), -50, (300, 650), (120, 720), ((240, GROUND), (290, GROUND-30)), 10)),     # yanked
          (T_OUT, KF(LIE_H, -172, (40, 800), (100, 812), LIE_FEET, 6)),                  # face-down in the snow
          (T_STANDUP-.2, KF(LIE_H, -172, (40, 800), (100, 812), LIE_FEET, 6)),
          (T_STANDUP+.2, KF((130, 672), -90, (160, 640), (100, 650), ((118, GROUND), (142, GROUND)), 0)),
          (DURATION, KF((130, 672), -90, (160, 642), (100, 652), ((118, GROUND), (142, GROUND)), 0))]
    k.sort(key=lambda x: x[0])
    return k


FACING = [(0, 1), (T_DOOR-.2, -1), (T_NOTE-.2, 1), (T_DRAG, -1), (T_STANDUP, 1)]
EXPR = [(0, 'panic'), (COLD, 'happy'), (2.4, 'smug'), (T_JAN, 'shock'), (T_JOG0, 'determined'), (T_DOOR, 'panic'),
        (T_NOTE, 'smug'), (T_DOG0+.3, 'tired'), (T_DRAG, 'panic'), (T_STANDUP, 'tired')]
LOOK = [(0, (1, -.3)), (.3, (-1, -.2)), (COLD, (0, 0)), (T_JAN, (-1, -.8)), (T_DOOR, (-1, 0)), (T_NOTE, (0, -1)), (T_DOG0, (-1, .5)),
        (T_STANDUP, (1, .2))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), track(t, FACING))
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, .3, t, amount=.2)
    s = stretch(s, T_JAN+.1, t, amount=.16)
    s = squash(s, T_DOOR+.15, t, amount=.16)
    s = squash(s, T_SLAM, t, amount=.1)
    s = stretch(s, T_DRAG, t, amount=.18)
    s = squash(s, T_OUT, t, amount=.14)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ room

CAL2 = (140, 380, 250, 490)                  # where the calendar hangs in the wide shots (clear of his head)


def calendar(p, t):
    x0, y0, x1, y1 = CAL if t < COLD else CAL2
    m, d = 'DEC', '29'
    for at, mm, dd in DAYS:
        if t >= at or t < COLD:
            m, d = mm, dd
    if t < COLD:
        m, d = 'DEC', '31'
    p.rect((x0, y0, x1, y1), '#ffffff', stroke=INK, width=2.5, radius=4)
    p.rect((x0, y0, x1, y0+26), '#e53935', radius=4)
    world_text(p, ((x0+x1)/2, y0+13), m, 15, (255, 255, 255, 255))
    pop = 1.
    for at, _, _ in DAYS[1:]:
        if at <= t < at+.25:
            pop = 1+.35*(1-(t-at)/.25)
    world_text(p, ((x0+x1)/2, y0+62), d, 40*pop, (35, 35, 43, 255))
    for at, _, _ in DAYS[1:]:                                                          # torn page flies off
        if at <= t < at+.35:
            q = (t-at)/.35
            p.rect((x0+60*q, y0+26-40*q, x1+60*q, y1-40*q), '#ffffff', stroke='#bdbdbd', width=1.5, a=1-q)
    if t >= T_NOTE:                                                                    # sticky note: FEB 1
        q = clamp((t-T_NOTE)/.12)
        p.rect((x0+6, y0+30, x1-6, y1-6), '#fff176', stroke='#f9a825', width=2, a=q)
        world_text(p, ((x0+x1)/2, y0+66), 'FEB 1', 26, (35, 35, 43, round(255*q)))


def door(p, t):
    x0, y0, x1, y1 = DOOR
    opening = T_DOOR <= t < T_SLAM or t >= T_DRAG
    p.rect((x0-8, y0-8, x1+8, y1), '#6d4c41')
    if opening:
        p.rect((x0, y0, x1, y1), '#e3f2fd')
        rng = np.random.default_rng(int(t*30))
        for _ in range(40):
            x = x0+rng.random()*(x1-x0)
            y = y0+rng.random()*(y1-y0)
            p.ellipse((x-3, y-3, x+3, y+3), '#ffffff', stroke='#cfd8dc', width=.5)
        p.rect((x1-6, y0, x1+30, y1), '#8d6e63', stroke='#5d4037', width=2)            # door swung open
    else:
        p.rect((x0, y0, x1, y1), '#8d6e63', stroke='#5d4037', width=2)
        p.ellipse((x1-22, (y0+y1)/2-6, x1-10, (y0+y1)/2+6), '#ffc531')


def snow_blast(p, t):
    if not (T_DOOR <= t < T_SLAM or t >= T_DRAG):
        return
    rng = np.random.default_rng(int(t*24))
    for _ in range(60):
        x = DOOR[1]*0+rng.random()*420+DOOR[2]
        y = DOOR[1]+rng.random()*(GROUND-DOOR[1])
        p.line([(x, y), (x+18, y+2)], '#ffffff', 2.5)


def snowdrift(p, t):
    if t < T_OUT-.1:
        return
    p.ellipse((10, GROUND-46, 170, GROUND+20), '#ffffff', stroke='#cfd8dc', width=2)


def room(p, t):
    p.rect((-20, -400, 560, GROUND), '#c5cae9')
    for x in range(-20, 560, 40):
        p.line([(x, 300), (x, GROUND)], '#bcc1e0', 1.5)
    p.rect((390, 380, 500, 480), '#1a237e' if t < T_JAN else '#cfd8dc', stroke='#ffffff', width=6)   # window
    if T_JAN <= t < T_JAN+.6:                                                           # fireworks
        q = (t-T_JAN)/.6
        for k in range(10):
            a = k*.63
            p.line([(445, 430), (445+70*q*math.cos(a), 430+70*q*math.sin(a))],
                   ['#ffc531', '#e53935', '#40c4ff'][k % 3], 5, a=1-q)
    calendar(p, t)
    door(p, t)
    p.rect((-20, GROUND, 560, 980), '#8d6e63')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#7b5e54', 1.2)
    x0, y0, x1, y1 = SOFA
    p.rect((x0, y0-50, x1, y0+30), '#5c6bc0', stroke='#3949ab', width=2, radius=14)
    p.rect((x0-14, y0+20, x1+14, y1), '#3f51b5', stroke='#283593', width=2, radius=12)
    shell(p, 470, GROUND+26, 1.3)


def goals_list(p, s, t):
    """The 2027 GOALS list: big at his face in the cold open, on his lap later."""
    if t < COLD:
        x, y = s['hand']
        w, h = 70, 110
        p.rect((x-10, y-90, x+w, y-90+h), '#ffffff', stroke=INK, width=2.5, radius=4)
        p.rect((x+14, y-98, x+46, y-86), '#8d6e63', radius=3)
        world_text(p, (x+30, y-74), '2027 GOALS', 9, (229, 57, 53, 255))
        for k, item in enumerate(('GYM', 'SALAD', 'SLEEP')):
            yy = y-56+k*17
            p.rect((x-2, yy-5, x+8, yy+5), '#ffffff', stroke=INK, width=1.2)
            world_text(p, (x+34, yy), item, 9, (35, 35, 43, 255))
        for bx, by, r in ((x+46, y-36, 9), (x+10, y-4, 7), (x+52, y+6, 5)):              # chip-grease stains
            p.ellipse((bx-r, by-r*.8, bx+r, by+r*.8), '#ffb300', a=.55)
    elif t < T_JAN:
        x, y = SIT[0]-10, SIT[1]-18
        p.rect((x-16, y-20, x+16, y+20), '#ffffff', stroke=INK, width=1.5, radius=2)


def chips(p, t, s=None):
    if not t < T_JAN:
        return
    if s is not None and t < COLD:
        x, y = s['farhand'][0]-6, s['farhand'][1]+6                                     # the bag in his hand
    else:
        x, y = SIT[0]+50, SIT[1]-10
    p.poly([(x-18, y-26), (x+18, y-26), (x+15, y+22), (x-15, y+22)], '#ffb300', stroke=INK, width=1.5)
    p.line([(x-18, y-26), (x-12, y-30), (x-6, y-26), (x, y-30), (x+6, y-26), (x+12, y-30), (x+18, y-26)], INK, 1.5)
    world_text(p, (x, y-6), 'CHIPS', 7, (180, 40, 40, 255))
    for cx in (-8, 6):
        p.ellipse((x+cx-5, y-34, x+cx+5, y-26), '#ffe082', stroke='#c79100', width=.8)


def biscuit(p, t):
    if t < T_DOG0:
        return
    if t < T_DRAG:
        q = ease(clamp((t-T_DOG0)/.5))
        x = mix(560, 250, q)
        draw_dog(p, x, GROUND, t, mode='stand' if q < 1 else 'sit', look=-1, mood='happy', scale=1.35)
        hx, hy = x-32*1.35, GROUND-52*1.35+(10 if q < 1 else 0)
        p.line([(hx-26, hy+10), (hx-60, hy+40), (hx-70, hy+70)], '#e53935', 3)              # leash in his mouth
        return
    if t < T_OUT:
        q = (t-T_DRAG)/(T_OUT-T_DRAG)
        draw_dog(p, mix(250, 60, q), GROUND, t, mode='jump', look=-1, mood='happy', scale=1.35)
        return
    bounce = abs(math.sin(t*7))*28
    draw_dog(p, 280, GROUND-bounce, t, mode='jump' if bounce > 4 else 'stand', look=-1,
             mood='wink' if t >= T_END+.75 else 'happy', scale=1.35)


# ================================================================ camera & frames

CAM = [(COLD, (1.45, 360, 610)), (T_JAN-.02, (1.5, 370, 610)), (T_JAN, (1.45, 300, 600)), (T_DOOR-.15, (1.45, 230, 620)),
       (T_SLAM, (1.5, 200, 630)), (T_NOTE-.2, (1.6, 230, 540)), (T_NOTE+.4, (1.6, 230, 540)), (T_DOG0+.3, (1.4, 260, 620)),
       (T_DRAG, (1.4, 220, 630)), (T_OUT, (1.45, 180, 640)), (T_END, (1.45, 200, 630)), (T_END+.73, (1.45, 200, 630)),
       (T_END+.75, (2.4, 262, GROUND-90)), (DURATION, (2.45, 262, GROUND-90))]


def camera(t):
    if t < COLD:
        z = 2.18+.05*t+(.08*max(0., 1-abs(t-.32)*6))                              # zoom-punch on the jolt
        return z, (352, 552)
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 8.), (.3, 11.), (T_JAN, 6.), (T_DOOR, 10.), (T_SLAM, 8.), (T_DRAG, 9.), (T_OUT, 8.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    room(p, t)
    if t >= COLD:
        chips(p, t)
    biscuit(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#6d4c41', a=.3)
    draw_actor(im, s, z, off, halo=(140, 140, 180), strength=.9)
    if T_JAN+.1 <= t < T_END:                                                          # sports headband
        hx, hy = s['head']
        p.line([(hx-22, hy-6), (hx+22, hy-10)], '#00bcd4', 6)
    goals_list(p, s, t)
    if t < COLD:
        chips(p, t, s)
    snowdrift(p, t)
    snow_blast(p, t)
    pops = [(T_JAN+.1, (400, 520), '6:00!', (255, 197, 49)), (T_NOTE+.05, ((CAL2[0]+CAL2[2])/2, CAL2[1]-30), 'FEB 1ST!', (255, 197, 49))]
    for at, xy, word, col in pops:
        if at <= t < at+.6:
            q = (t-at)/.6
            world_text(p, (xy[0], xy[1]-16*q), word, 24*(1+.5*max(0., 1-q*5)), (*col, round(255*min(1, (1-q)*3))),
                       stroke=2.5)
    impact(im, ((DOOR[0]+DOOR[2])/2+40, 640), t, T_SLAM, z, off, size=26)
    impact(im, (70, GROUND-30), t, T_OUT, z, off, size=30, color=(255, 255, 255))
    speed_lines(im, t, T_JOG0, T_JOG1, direction=1)
    speed_lines(im, t, T_DRAG, T_OUT, direction=-1)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(110, 38, [('STARTING ', WHITE), ('JANUARY 1ST!', GOLD)], 0)]),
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


def rip():
    return fade(bp(noise(.18), 1200, 5000)*.5*np.linspace(1, .2, int(.18*S.SR)), .002, .03)


def wind(d):
    return fade(bp(noise(d), 300, 1800)*.6, .05, .1)


def alarm(d):
    t = tt(d)
    on = (np.sin(2*np.pi*4*t) > 0).astype(float)
    return fade(np.sin(2*np.pi*2400*t)*on*.3, .005, .05)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .65, 0, 'hook hit on frame 0', 'foley')
    add(fx, voice(.4, 600, 760, vib=30), .05, .26, 0, 'Stick: panicked gasp (wordless)', 'voice')
    add(fx, whoosh(.25, 500, 2200), .3, .3, .2, 'jolts at DEC 31', 'foley')
    add(fx, thump(.25, 90, .5), .3, .5, 0, 'jolt hit', 'foley')
    for i, (at, _, _) in enumerate(DAYS[1:]):
        add(fx, rip(), at, .45, -.1, 'calendar page rips' if i == 0 else None, 'foley')
    for k in range(3):
        add(fx, clunk(.08, 300), COLD+.35+k*.7, .25, .3, 'chips crunch' if k == 0 else None, 'foley')
    add(fx, thump(.3, 90, .6), T_JAN, .5, .3, 'fireworks pop', 'foley')
    add(fx, alarm(.5), T_JAN+.05, .35, .3, '6:00 alarm', 'foley')
    for n in range(6):
        add(fx, click_metal(.02, 1400), T_JOG0+n*.12, .2, 0, 'jogging steps' if n == 0 else None, 'foley')
    add(fx, wind(.6), T_DOOR, .6, -.5, 'blizzard blast', 'foley')
    add(fx, voice(.4, 700, 450, vib=30), T_DOOR+.05, .26, -.2, 'Stick: AAA (wordless)', 'voice')
    add(fx, clunk(.3, 100), T_SLAM, .6, -.5, 'door slam', 'foley')
    add(fx, click_metal(.03, 1800), T_NOTE, .35, 0, 'sticky note slap', 'foley')
    add(fx, voice(.3, 420, 360), T_DOG0+.5, .2, .2, 'Stick: nope (wordless)', 'voice')
    add(fx, wind(.6), T_DRAG, .55, -.5, 'door bursts open', 'foley')
    add(fx, voice(.4, 600, 800), T_DRAG+.05, .26, -.3, 'Stick: whoa! (wordless)', 'voice')
    add(fx, thump(.3, 70, .6), T_OUT, .55, -.5, 'into the snowdrift', 'foley')
    add(fx, bell_ring(.9, 2400), T_END+.75, .3, -.2, 'Biscuit winks', 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 400)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='room tone, winter wind outside', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    t0, b = COLD, 0
    while t0 < T_DOOR-.05:
        add(mus, pluck(midi([60, 64, 67, 72, 67, 64][b % 6]), .3, .8), t0, .11, 0)
        t0 += .23
        b += 1
    t0 = T_DOG0
    while t0 < DURATION-.3:
        add(mus, pluck(midi([72, 76, 79, 76][b % 4]), .25, 1.), t0, .1, .2)
        t0 += .2
        b += 1
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: lazy holiday pluck, then a happy walkies bounce '
                       'for Biscuit', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261234)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
