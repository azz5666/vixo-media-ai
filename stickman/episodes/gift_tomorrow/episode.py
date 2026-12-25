"""Christmas parable: "NO GIFT?!" — Tomorrow comes faster than you think.

Frame 0 (cold open): close-up — Christmas morning at the door, Stick sheepishly hands his friend a sticky note: IOU.
Cut to "5 DAYS EARLIER": DEC 20 — on the couch with a controller, the phone pings BUY GIFTS!, he swipes: LATER.
DEC 21, 22, 23 — same, the snack pile grows, he sinks lower. DEC 24 — the laptop: DELIVERY: JAN 3 ("JAN 3?!").
DEC 25 — doorbell: he hands over the IOU. His friend smiles and hands him a box... inside: an IOU too ("...SAME.").
They laugh. "TOMORROW COMES FAST." Signature ending: stage.cap_fix + stick_logo.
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

COLD = 1.0
DAYS = (1.8, 2.5, 3.2, 3.9)            # DEC 20..23
T_24 = 4.6
T_LAPTOP = 4.85
T_JAN3 = 5.05
T_25 = 5.85
T_DOOR = 6.35
T_IOU1 = 6.75
S_COLD = 6.95
T_BOX = 7.35
T_OPEN = 7.75
T_LAUGH = 8.35
T_MORAL = 8.55
T_END = 9.7
DURATION = 10.5

CAL = (318, 478, 408, 568)
DOOR = (452, 548, 534, GROUND)
COUCH = (90, 690, 300, GROUND)

SIT_H = (206, 742)
SIT_FEET = ((262, GROUND), (284, GROUND))
ST_H = (372, 672)
ST_FEET = ((360, GROUND), (384, GROUND))
FR_H = (470, 672)
FR_FEET = ((458, GROUND), (482, GROUND))


def KF(hip, torso, hand, far, feet, head=0, facing=1):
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


def world_text(p, xy, text, size, fill=(40, 40, 46, 255)):
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale*p.zoom))), anchor='mm', fill=fill)


def day(t):
    if t < COLD:
        return 25
    d = 20
    for i, at in enumerate(DAYS):
        if t >= at:
            d = 20+i
    if t >= T_24:
        d = 24
    if t >= T_25:
        d = 25
    return d


# ================================================================ Stick & friend

def keys():
    k = [(0., KF(ST_H, -88, (430, 600), (350, 650), ST_FEET, -8)),
         (COLD-.001, KF(ST_H, -88, (430, 600), (350, 650), ST_FEET, -8)),
         (COLD, KF(SIT_H, -84, (250, 690), (240, 700), SIT_FEET, 0))]
    for i, at in enumerate(DAYS):
        slump = 8*i
        hip = (SIT_H[0], SIT_H[1]+slump*.5)
        k += [(at+.05, KF(hip, -84-slump*.6, (250, 690+slump*.3), (240, 700+slump*.3), SIT_FEET, 0)),
              (at+.35, KF(hip, -84-slump*.6, (250, 690+slump*.3), (240, 700+slump*.3), SIT_FEET, -4)),
              (at+.45, KF(hip, -84-slump*.6, (300, 610), (240, 700+slump*.3), SIT_FEET, 6)),    # swipe: LATER
              (at+.6, KF(hip, -84-slump*.6, (250, 690+slump*.3), (240, 700+slump*.3), SIT_FEET, 0))]
    k += [
        (T_LAPTOP, KF(SIT_H, -80, (270, 700), (256, 706), SIT_FEET, -6)),
        (T_JAN3, KF(SIT_H, -96, (230, 600), (290, 600), SIT_FEET, 10)),                    # JAN 3?!
        (T_25, KF(SIT_H, -92, (240, 650), (276, 660), SIT_FEET, 4)),
        (T_25+.15, KF((270, 680), -80, (320, 640), (300, 650), ((262, GROUND), (290, GROUND)), 0)),
        (T_DOOR, KF(ST_H, -90, (400, 640), (360, 650), ST_FEET, 0)),
        (T_IOU1, KF(ST_H, -88, (430, 600), (350, 650), ST_FEET, -8)),                      # hands over the IOU
        (T_BOX, KF(ST_H, -90, (400, 640), (360, 650), ST_FEET, -2)),
        (T_BOX+.2, KF(ST_H, -86, (420, 620), (404, 630), ST_FEET, -4)),                    # takes the box
        (T_OPEN, KF(ST_H, -90, (410, 560), (400, 620), ST_FEET, 2)),                       # holds up: IOU
        (T_LAUGH, KF(ST_H, -98, (420, 560), (340, 600), ST_FEET, 10)),                     # laughs
        (T_LAUGH+.25, KF(ST_H, -90, (420, 580), (340, 620), ST_FEET, 4)),
        (T_LAUGH+.5, KF(ST_H, -98, (420, 560), (340, 600), ST_FEET, 10)),
        (T_END, KF(ST_H, -92, (400, 620), (350, 640), ST_FEET, 0)),
        (DURATION, KF(ST_H, -92, (400, 622), (350, 642), ST_FEET, 0)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'sad'), (COLD, 'happy'), (DAYS[0]+.35, 'smug'), (DAYS[2], 'tired'), (T_LAPTOP, 'neutral'),
        (T_JAN3, 'shock'), (T_25, 'shock'), (T_IOU1, 'sad'), (T_OPEN, 'shock'), (T_LAUGH, 'grin')]
LOOK = [(0, (1, .2)), (COLD, (1, -.2)), (T_LAPTOP, (1, .6)), (T_JAN3, (0, -1)), (T_25, (1, 0)), (T_OPEN, (1, -.6)),
        (T_LAUGH, (1, 0))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, T_JAN3, t, amount=.2)
    s = stretch(s, T_OPEN, t, amount=.15)
    s = squash(s, T_LAUGH, t, amount=.1)
    s = cap_fix(s, t, T_END)
    return s


def fkeys():
    return [
        (0., KF(FR_H, -90, (420, 640), (440, 650), FR_FEET, 0, -1)),
        (T_BOX-.2, KF(FR_H, -90, (420, 640), (440, 650), FR_FEET, 0, -1)),
        (T_BOX+.1, KF(FR_H, -86, (420, 620), (440, 630), FR_FEET, -4, -1)),               # hands over his box
        (T_OPEN, KF(FR_H, -90, (440, 640), (456, 650), FR_FEET, 0, -1)),
        (T_LAUGH, KF(FR_H, -98, (420, 560), (500, 600), FR_FEET, 10, -1)),
        (T_LAUGH+.25, KF(FR_H, -90, (430, 580), (500, 620), FR_FEET, 4, -1)),
        (T_LAUGH+.5, KF(FR_H, -98, (420, 560), (500, 600), FR_FEET, 10, -1)),
        (DURATION, KF(FR_H, -92, (430, 620), (480, 640), FR_FEET, 0, -1)),
    ]


def friend(t):
    if COLD <= t < T_DOOR-.05:
        return None
    s = finish_state(sample(t, FKEYS, knee_bend=1), -1)
    s['t'] = t
    s['expr'] = 'sad' if t < COLD else ('happy' if t < T_OPEN else ('shock' if t < T_LAUGH else 'grin'))
    s['look'] = (-1, 0)
    s = squash(s, T_LAUGH, t, amount=.1)
    return s


def scarf(p, s):
    nx, ny = s['neck'] if 'neck' in s else s['shoulder']
    sx, sy = s['shoulder']
    p.rect((sx-18, sy-10, sx+18, sy+4), '#43a047', stroke=INK, width=1.2, radius=4)
    p.poly([(sx+6, sy), (sx+16, sy), (sx+20, sy+36), (sx+8, sy+38)], '#43a047', stroke=INK, width=1.2)


def state(t):
    s = hero(t)
    friend(t)
    return s


# ================================================================ props

def note(p, x, y, ang=-6, txt='IOU', col='#fff176'):
    a = math.radians(ang)
    pts = [(x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a))
           for dx, dy in ((-26, -24), (26, -24), (26, 24), (-26, 24))]
    p.poly(pts, col, stroke='#9e9e9e', width=1.2)
    world_text(p, (x, y-4), txt, 15, (198, 40, 40, 255))
    world_text(p, (x, y+13), '🎁' if False else ':)', 9, (120, 90, 40, 255))


def calendar(p, t):
    x0, y0, x1, y1 = CAL
    p.rect((x0, y0, x1, y1), '#ffffff', stroke=INK, width=2, radius=4)
    p.rect((x0, y0, x1, y0+24), '#e53935', radius=4)
    world_text(p, ((x0+x1)/2, y0+12), 'DEC', 13, (255, 255, 255, 255))
    d = day(t)
    world_text(p, ((x0+x1)/2, y0+56), str(d), 34, (229, 57, 53, 255) if d >= 24 else (35, 35, 43, 255))
    for at in DAYS+(T_24, T_25):                                                     # page flip
        if at <= t < at+.15:
            q = (t-at)/.15
            p.poly([(x0, y0+24), (x1, y0+24), (x1, y0+24+66*(1-q)), (x0, y0+24+66*(1-q))], '#f5f5f5', stroke=INK, width=1)


def couch(p):
    x0, y0, x1, y1 = COUCH
    p.rect((x0, y0-60, x1, y0+30), '#5c6bc0', stroke=INK, width=2, radius=12)
    p.rect((x0-10, y0+20, x1+10, y1-20), '#3f51b5', stroke=INK, width=2, radius=10)
    p.rect((x0-24, y0-10, x0+16, y1-20), '#303f9f', stroke=INK, width=2, radius=10)


def snacks(p, t):
    n = 0 if t < COLD else sum(1 for at in DAYS if t >= at+.2)+(1 if t >= T_24 else 0)
    for k in range(n*3):
        x = 300+(k % 4)*20+(k//4)*6
        y = GROUND-8-(k//4)*14
        p.rect((x-14, y-2, x+14, y+8), '#d7a86e', stroke='#8d6e40', width=1)
        world_text(p, (x, y+3), 'PIZZA', 4, (180, 40, 40, 255))


def phone_ping(p, t):
    for at in DAYS:
        if at+.2 <= t < at+.55:
            q = (t-at-.2)/.35
            x, y = 250, 560-10*ease(min(1, q*3))
            a = 1 if t < at+.45 else 1-(t-at-.45)/.1
            if t >= at+.45:
                x += 120*(t-at-.45)/.1                                                # swiped away
            p.rect((x-62, y-24, x+62, y+24), '#ffffff', stroke=INK, width=1.5, radius=10, a=max(0, a))
            world_text(p, (x, y), 'BUY GIFTS!', 13, (229, 57, 53, round(255*max(0, a))))


def laptop(p, t, s):
    if not (T_LAPTOP-.1 <= t < T_25+.1):
        return
    x, y = 270, 716
    p.rect((x-40, y, x+40, y+8), '#90a4ae', stroke=INK, width=1.2)
    p.poly([(x-36, y), (x+36, y), (x+30, y-52), (x-30, y-52)], '#263238', stroke=INK, width=1.2)
    if t >= T_JAN3:
        world_text(p, (x, y-34), 'DELIVERY:', 8, (255, 255, 255, 255))
        world_text(p, (x, y-18), 'JAN 3', 13, (255, 82, 82, 255))


def door(p, t):
    x0, y0, x1, y1 = DOOR
    open_ = t >= T_DOOR-.1 or t < COLD
    p.rect((x0-6, y0-6, x1+6, y1), '#795548')
    if open_:
        p.rect((x0, y0, x1, y1), '#cfe8ff')                                             # snowy outside
        for k in range(6):
            p.ellipse((x0+8+k*12, y0+20+(k*37) % 200, x0+12+k*12, y0+24+(k*37) % 200), '#ffffff')
    else:
        p.rect((x0, y0, x1, y1), '#a1887f', stroke=INK, width=1.5)
        p.ellipse((x0+8, y0+130, x0+16, y0+138), '#ffd54f')
    p.ellipse((x0+22, y0+20, x1-22, y0+60), '#2e7d32', stroke='#1b5e20', width=3)       # wreath


def friend_box(p, t, f, s):
    if f is None:
        return
    if t < T_BOX+.1 and t >= COLD:
        hx, hy = f['hand']
        box(p, hx-6, hy+20)
    elif t < T_OPEN and t >= COLD:
        hx, hy = s['farhand']
        box(p, hx+10, hy+20)
    if T_OPEN <= t < T_END:
        hx, hy = s['hand']
        note(p, hx+4, hy-30, 8, col='#b9f6ca')
        if T_OPEN <= t < T_OPEN+.3:
            p.glow(hx+4, hy-30, 40, '#fff59d', .6)


def box(p, x, y):
    p.rect((x-24, y-22, x+24, y+20), '#e53935', stroke=INK, width=1.5)
    p.rect((x-4, y-22, x+4, y+20), '#ffd600')
    p.ellipse((x-12, y-32, x, y-20), '#ffd600')
    p.ellipse((x, y-32, x+12, y-20), '#ffd600')


def stick_note(p, t, s):
    if t < COLD or T_IOU1-.1 <= t < T_BOX:
        hx, hy = s['hand']
        note(p, hx+20, hy-12, -6)
    elif T_BOX <= t and t >= COLD:
        f = friend(t)
        if f:
            hx, hy = f['farhand']
            note(p, hx-14, hy-10, 10)


def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#7e57c2')
    for x in range(-20, 560, 46):
        p.line([(x, 300), (x, GROUND)], '#7650b8', 2)
    for k in range(9):
        x = 30+k*60
        p.ellipse((x-5, 330-5, x+5, 330+5), ['#ffeb3b', '#ff5252', '#40c4ff'][k % 3])
    p.rect((-20, GROUND, 560, 980), '#8d6e63')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#7b5e54', 1.2)
    shell(p, 60, 840, 1.2)


CLOSE = (2.6, 410, 560)
CAM = [(COLD, (1.6, 250, 640)), (DAYS[0], (1.7, 260, 620)), (DAYS[3]+.6, (1.85, 250, 640)),
       (T_LAPTOP, (2.1, 250, 640)), (T_JAN3+.3, (2.1, 250, 630)), (T_25, (1.5, 330, 640)), (T_DOOR, (1.6, 410, 630)),
       (T_IOU1, (1.9, 410, 600)), (T_OPEN, (2.0, 410, 590)), (T_LAUGH, (1.7, 420, 620)), (T_END, (2.2, 400, 570)),
       (DURATION, (2.4, 404, 566))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


def story_frame(t, width=1080, cam=None, shakes=(), st=None):
    st = t if st is None else st
    z, c = clamp_camera(*(cam or camera(t)))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in shakes:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(st)
    f = friend(st)
    backdrop(p)
    calendar(p, st)
    door(p, st)
    couch(p)
    snacks(p, st)
    if f:
        draw_actor(im, f, z, off, halo=(126, 87, 194), strength=.7, costume=scarf)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#6d4c41', a=.35)
    draw_actor(im, s, z, off, halo=(126, 87, 194), strength=.7)
    laptop(p, st, s)
    phone_ping(p, st)
    friend_box(p, st, f, s)
    stick_note(p, st, s)
    if st >= COLD:
        for at in DAYS+(T_24, T_25):
            impact(im, (CAL[2]+6, CAL[1]+10), st, at, z, off, size=18)
        impact(im, (s['head'][0]+40, s['head'][1]-30), st, T_JAN3, z, off, size=34, color=(255, 82, 82))
        impact(im, (s['hand'][0]+4, s['hand'][1]-30), st, T_OPEN, z, off, size=28, color=(255, 255, 255))
        speed_lines(im, st, T_25+.1, T_DOOR, direction=1)
    return im


SHAKES = ((T_JAN3, 9.), (T_25, 6.), (T_OPEN, 6.))


def frame(t, width=1080):
    if t < COLD:
        im = story_frame(t, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shakes=((0., 6.),))
    else:
        im = story_frame(t, width, shakes=SHAKES)
    pp = Painter(im)
    if COLD+.04 <= t < 1.8:
        pp.rect((60, 100, 480, 150), BRAND_O, radius=10, a=.92)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(124, 84, [('NO GIFT?!', GOLD)], 0)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('5 DAYS EARLIER', WHITE)], 0)]),
    dict(start=DAYS[0]+.45, end=DAYS[1]-.05, hit=DAYS[0]+.5, lines=[(124, 64, [('LATER.', WHITE)], 0)]),
    dict(start=T_JAN3+.05, end=T_25-.05, hit=T_JAN3+.1, lines=[(124, 80, [('JAN 3?!', GOLD)], 0)]),
    dict(start=T_OPEN+.1, end=T_MORAL-.05, hit=T_OPEN+.15, lines=[(124, 76, [('...SAME.', GOLD)], 0)]),
    dict(start=T_MORAL, end=DURATION+1, hit=T_MORAL+.05, lines=[(124, 50, [('TOMORROW', WHITE)], 0),
                                                              (196, 64, [('COMES FAST.', GOLD)], .05)]),
]


KEYS = keys()
FKEYS = fkeys()


# ================================================================ sound

import sound as S  # noqa: E402
from sound import tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, click_metal, bell_ring  # noqa: E402


def voice(d, f0, f1, vib=0., lo=200, hi=2400):
    t = tt(d)
    f = f0+(f1-f0)*t/d+vib*np.sin(2*np.pi*7*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k for k in range(1, 6))
    return fade(bp(v, lo, hi)*.5, .02, .06)


def ping():
    t = tt(.25)
    return fade((np.sin(2*np.pi*1320*t)+.5*np.sin(2*np.pi*1980*t))*np.exp(-t*10)*.4, .002, .05)


def flip(d=.12):
    return fade(bp(noise(d), 1500, 6000)*.6, .002, .03)


def laugh(f0):
    out = np.zeros(int(.8*S.SR))
    for k in range(4):
        v = voice(.14, f0, f0*.9)
        i = int(k*.18*S.SR)
        out[i:i+len(v)] += v
    return out


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 70, .6), 0.0, .6, 0, 'hook sting on frame 0: the IOU', 'foley')
    add(fx, voice(.5, 300, 220), .15, .22, 0, 'Stick: guilty hmm (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 5 days earlier', 'foley')
    for i, at in enumerate(DAYS):
        add(fx, flip(), at, .5, .3, 'calendar page flips' if i == 0 else None, 'foley')
        add(fx, ping(), at+.2, .4, -.2, 'phone: BUY GIFTS!' if i == 0 else None, 'foley')
        add(fx, whoosh(.12, 800, 3000), at+.45, .3, .2, 'swipe: later' if i == 0 else None, 'foley')
        add(fx, voice(.2, 260, 230), at+.47, .16, 0, 'Stick: lazy meh (wordless)' if i == 0 else None, 'voice')
        for k in range(4):
            add(fx, click_metal(.02, 2200), at+.05+k*.08, .2, -.1)
    add(fx, flip(), T_24, .5, .3, None, 'foley')
    add(fx, click_metal(.04, 1500), T_LAPTOP, .4, 0, 'laptop opens', 'foley')
    add(fx, thump(.35, 60, .7), T_JAN3, .8, 0, 'JAN 3?! hit', 'foley')
    add(fx, voice(.45, 520, 700), T_JAN3+.05, .26, 0, 'Stick: panicked yelp (wordless)', 'voice')
    add(fx, flip(), T_25, .5, .3, None, 'foley')
    add(fx, bell_ring(.9), T_25+.05, .35, .4, 'doorbell: ding-dong', 'foley')
    add(fx, whoosh(.3, 300, 2000), T_25+.1, .4, .2, 'rushes to the door', 'foley')
    add(fx, clunk(.15, 220), T_DOOR-.1, .4, .4, 'door opens', 'foley')
    add(fx, voice(.4, 260, 240), T_IOU1, .2, 0, 'Stick: sheepish hehe (wordless)', 'voice')
    add(fx, bp(noise(.3), 1200, 5000)*.5, T_OPEN-.15, .4, .2, 'unwraps', 'foley')
    add(fx, thump(.25, 90, .5), T_OPEN, .6, 0, 'IOU reveal hit', 'foley')
    add(fx, laugh(420), T_LAUGH, .26, -.2, 'Stick laughs (wordless)', 'voice')
    add(fx, laugh(320), T_LAUGH+.05, .24, .3, 'friend laughs (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='living room room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/120
    chords = [(60, 64, 67), (57, 60, 64), (65, 69, 72), (67, 71, 74)]
    t0, b = COLD, 0
    while t0 < T_JAN3-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .3, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_JAN3-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .1, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64)], T_25-T_JAN3), T_JAN3, .22, 0)
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_LAUGH), T_LAUGH, .28, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: lazy festive plucks through the days; tense '
                       'chord at JAN 3; warm chord when they laugh', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261229)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
