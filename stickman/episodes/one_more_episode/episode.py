"""Parable: "JUST ONE MORE EPISODE..." (shared pain: binge-watching until 4 AM).

The camera IS the TV: we watch Stick from the screen, with the player UI over the frame.
Frame 0 (cold open): super close — zombie Stick in the blue screen light, the wall clock says 4:00 AM, "Next episode in 5".
11:00 PM: fresh Stick with popcorn presses "one more". The clock jumps 12, 1, 2, 3 — every round he slides lower, the
popcorn runs out, the dog falls asleep and the TV-camera creeps closer. 4:00 AM: ARE YOU STILL WATCHING? — YES.
6:00 AM: the alarm, sunrise; Stick gets up like a zombie... "Next episode in 5" — and he slowly sits back down.
ONE MORE IS NEVER ONE. Signature ending: stage.cap_fix + stick_logo.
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
S_HOOK = .3
ROUNDS = [(1.0, '11:00 PM'), (2.0, '12:00 AM'), (3.0, '1:00 AM'), (3.9, '2:00 AM'), (4.8, '3:00 AM')]
T_4AM = 5.7
T_STILL = 5.95
T_YES = 6.55
T_ALARM = 7.1
T_STAND = 7.4
T_MORAL = 7.75
T_NEXT = 8.15
T_SITBACK = 8.65
T_END = 9.45
DURATION = 10.35

SOFA = (130, 650, 460, 790)
CLOCK = (196, 470, 304, 512)
WINDOW = (336, 380, 456, 500)
SIT_FEET = ((352, GROUND), (374, GROUND))


def KF(hip, torso, hand, far, feet=SIT_FEET, head=0, facing=1):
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


def screen_text(p, xy, text, size, fill=(255, 255, 255, 255)):
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale))), anchor='mm', fill=fill)


def hour(t):
    """Index of the current round (0 = 11 PM ... 4 = 3 AM, 5 = 4 AM, 6 = 6 AM)."""
    if t < COLD:
        return 5
    if t >= T_ALARM:
        return 6
    if t >= T_4AM:
        return 5
    return max(i for i, (at, _) in enumerate(ROUNDS) if t >= at)


# ================================================================ Stick

def slump(l):
    """Sitting pose by tiredness level 0..5: lower and further back each round."""
    hip = (296+3*l, 720+4*l)
    return hip, -92-5*l


def keys():
    k = []
    hip, tor = slump(5)
    k += [(0., KF(hip, tor, (250, 720), (372, 650), head=14)),                          # zombie, remote at the TV
          (COLD-.001, KF(hip, tor, (250, 722), (374, 648), head=16))]
    for i, (at, _) in enumerate(ROUNDS):
        hip, tor = slump(i)
        lap = (330, 700+2*i)
        k += [(at, KF(hip, tor, (230, 704), lap, head=6*i-4)),
              (at+.42, KF(hip, tor, (232, 704), (362, 660), head=6*i-6)),               # aims the remote at us
              (at+.55, KF(hip, tor, (232, 704), (372, 650), head=6*i-8)),               # click: one more
              (at+.8, KF(hip, tor, (230, 706), lap, head=6*i-4))]
    hip, tor = slump(5)
    k += [(T_4AM, KF(hip, tor, (240, 716), (332, 712), head=14)),
          (T_YES-.15, KF(hip, tor, (240, 716), (360, 660), head=12)),
          (T_YES, KF(hip, tor, (240, 716), (374, 648), head=10)),                       # YES (trembling)
          (T_YES+.3, KF(hip, tor, (240, 716), (332, 712), head=14)),
          (T_ALARM-.02, KF(hip, tor, (240, 716), (332, 712), head=16)),
          (T_ALARM+.12, KF((316, 700), -100, (240, 600), (360, 600), head=0)),          # jolts awake
          (T_STAND, KF((300, 672), -88, (350, 610), (340, 622), ((288, GROUND), (312, GROUND)), 8)),   # zombie up
          (T_NEXT, KF((300, 672), -90, (352, 612), (342, 624), ((288, GROUND), (312, GROUND)), 8)),
          (T_NEXT+.25, KF((302, 674), -86, (340, 640), (346, 630), ((288, GROUND), (312, GROUND)), 14)),
          (T_SITBACK, KF(slump(5)[0], slump(5)[1], (250, 720), (334, 712), head=12)),  # ...sits back down
          (DURATION, KF(slump(5)[0], slump(5)[1], (250, 722), (334, 714), head=12))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'tired'), (COLD, 'happy'), (2.0, 'smug'), (3.0, 'neutral'), (3.9, 'tired'), (T_4AM, 'tired'),
        (T_ALARM, 'shock'), (T_STAND, 'tired'), (T_NEXT+.1, 'neutral'), (T_SITBACK, 'tired')]
LOOK = [(0, (0, 0)), (COLD, (0, 0)), (T_ALARM, (-1, -.6)), (T_STAND, (0, 0))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if (.25 < t < T_END and t >= COLD) else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, S_HOOK, t, amount=.1)
    for at, _ in ROUNDS:
        s = squash(s, at+.55, t, amount=.12)
    s = squash(s, T_YES, t, amount=.08)
    s = stretch(s, T_ALARM, t, amount=.2)
    s = squash(s, T_SITBACK, t, amount=.12)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


def remote(p, xy):
    x, y = xy
    p.poly([(x-6, y-16), (x+6, y-18), (x+8, y+14), (x-4, y+16)], '#212121', stroke='#000000', width=1)
    p.ellipse((x-2, y-12, x+4, y-6), '#e53935')


# ================================================================ room

def cushion(p, x, y, col):
    p.ellipse((x-34, y-24, x+34, y+24), col, stroke='#455a64', width=1.5)


def sky(t):
    h = hour(t)
    if h == 6:
        return '#ffb74d', '#ffe0b2'
    if h == 5:
        return '#1a237e', '#283593'
    return '#0b1236', '#121a45'


def room(p, t):
    p.rect((-20, -400, 560, GROUND), '#8d9bb5')
    for x in range(-20, 560, 40):
        p.line([(x, 300), (x, GROUND)], '#8494af', 1.5)
    x0, y0, x1, y1 = WINDOW
    top, bot = sky(t)
    p.rect((x0, y0, x1, y1), bot, stroke='#eceff1', width=6)
    p.rect((x0+3, y0+3, x1-3, (y0+y1)/2), top)
    if hour(t) == 6:
        p.ellipse((x0+40, y1-40, x0+90, y1+10), '#fff176')
    else:
        for k in range(6):
            p.ellipse((x0+12+k*19, y0+14+(k*29) % 80, x0+15+k*19, y0+17+(k*29) % 80), '#ffffff')
        p.ellipse((x1-40, y0+16, x1-16, y0+40), '#fff9c4')
    p.line([((x0+x1)/2, y0), ((x0+x1)/2, y1)], '#eceff1', 4)
    cx0, cy0, cx1, cy1 = CLOCK                                                         # LED wall clock
    p.rect((cx0, cy0, cx1, cy1), '#111111', stroke='#424242', width=3, radius=6)
    label = '6:00 AM' if hour(t) == 6 else '4:00 AM' if hour(t) == 5 else ROUNDS[hour(t)][1]
    pop = 1.
    for at in [a for a, _ in ROUNDS[1:]]+[T_4AM, T_ALARM]:
        if at <= t < at+.25:
            pop = 1+.3*(1-(t-at)/.25)
    world_text(p, ((cx0+cx1)/2, (cy0+cy1)/2), label, 20*pop, (255, 61, 0, 255))
    if T_ALARM <= t < T_ALARM+.8 and int((t-T_ALARM)*8) % 2 == 0:
        world_text(p, ((cx0+cx1)/2, cy0-44), 'BEEP BEEP!', 26, (255, 197, 49, 255), stroke=2.5)
    p.rect((-20, GROUND, 560, 980), '#6d5a52')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#5d4a44', 1.2)
    sx0, sy0, sx1, sy1 = SOFA
    p.rect((sx0, sy0-50, sx1, sy0+30), '#546e7a', stroke='#37474f', width=2, radius=14)
    p.rect((sx0-14, sy0+20, sx1+14, sy1), '#455a64', stroke='#37474f', width=2, radius=12)
    p.rect((sx0-26, sy0-10, sx0+12, sy1), '#37474f', stroke='#263238', width=2, radius=10)
    p.rect((sx1-12, sy0-10, sx1+26, sy1), '#37474f', stroke='#263238', width=2, radius=10)
    for cx, col in ((176, '#90a4ae'), (296, '#78909c'), (412, '#90a4ae')):
        cushion(p, cx, 680, col)
    shell(p, 470, GROUND+20, 1.3)


def popcorn(p, t):
    n = max(0, 12-3*hour(t)) if t >= COLD else 0
    bx, by = 196, 700
    for k in range(n):
        x, y = bx-22+(k*13) % 44, by-20-(k*7) % 16
        p.ellipse((x-7, y-6, x+7, y+6), '#fff3c4', stroke='#d4b25a', width=1)
    p.poly([(bx-30, by-10), (bx+30, by-10), (bx+20, by+22), (bx-20, by+22)], '#ffffff', stroke=INK, width=2)
    for k in range(3):
        x = bx-22+k*20
        p.poly([(x, by-10), (x+10, by-10), (x+7, by+22), (x+1, by+22)], '#e53935')


def dog(p, t):
    x, y = 420, 690
    C, D = '#c58b4a', '#8d5a2b'
    asleep = 3.0 <= t < T_ALARM or t < COLD
    p.ellipse((x-34, y-22, x+30, y+14), C, stroke=INK, width=1.5)
    hx, hy = x-26, y-18 - (10 if T_ALARM <= t < T_ALARM+1. else 0)
    p.ellipse((hx-18, hy-16, hx+18, hy+16), C, stroke=INK, width=1.5)
    p.ellipse((hx-2, hy-14, hx+12, hy+10), D)
    p.ellipse((hx-26, hy-2, hx-8, hy+12), '#e8c18f', stroke=INK, width=1)
    p.ellipse((hx-29, hy+1, hx-22, hy+7), INK)
    if asleep:
        p.line([(hx-12, hy-4), (hx-3, hy-4)], INK, 1.6)
        q = (t*.7) % 1
        world_text(p, (hx+10+10*q, hy-30-20*q), 'z', 12+6*q, (230, 230, 255, round(255*(1-q))))
    else:
        p.ellipse((hx-12, hy-9, hx-4, hy-1), INK)


# ================================================================ TV UI (the camera is the TV)

def night_tint(im, t):
    p = Painter(im)
    h = hour(t)
    if h == 6 and t >= T_SITBACK:
        q = clamp((t-T_SITBACK)/.6)
        p.rect((-20, -20, 560, 980), '#0d1b4a', a=.25*q)
    elif h == 6:
        p.rect((-20, -20, 560, 980), '#ff9800', a=.1)
    else:
        p.rect((-20, -20, 560, 980), '#0d1b4a', a=.18+.05*min(h, 5))


def tv_frame(im):
    """Thin TV bezel around the frame: we are looking out of the screen."""
    p = Painter(im)
    p.rect((0, 0, 540, 10), '#111111')
    p.rect((0, 950, 540, 960), '#111111')
    p.rect((0, 0, 10, 960), '#111111')
    p.rect((530, 0, 540, 960), '#111111')
    p.rect((12, 12, 74, 34), '#e53935', radius=4)
    screen_text(p, (43, 23), 'LIVE', 14)


def next_card(im, t):
    p = Painter(im)
    starts = [at+.2 for at, _ in ROUNDS]+[T_NEXT]
    if t < COLD:
        starts = [-1.]
    for st in starts:
        end = st+.45 if st != T_NEXT else DURATION+1
        if st == -1.:
            end = COLD
        if not st <= t < end:
            continue
        q = clamp((t-max(st, 0))/(.8 if st == T_NEXT else .35))
        n = max(1, 5-int(q*2)) if st != T_NEXT else max(1, 5-int((t-T_NEXT)*1.5))
        p.rect((50, 682, 490, 756), '#000000', radius=12, a=.75)
        p.rect((50, 746, 50+440*q, 756), BRAND_Y, radius=4)
        p.rect((60, 692, 128, 736), '#424242', radius=6)
        p.poly([(84, 702), (84, 726), (106, 714)], '#ffffff')
        screen_text(p, (300, 714), 'Next episode in %d' % n, 30)


def still_dialog(im, t):
    if not T_STILL <= t < T_YES+.35:
        return
    p = Painter(im)
    q = ease(clamp((t-T_STILL)/.15))
    p.rect((-20, -20, 560, 980), '#000000', a=.15*q)
    y0 = mix(250, 230, q)
    p.rect((70, y0, 470, y0+190), '#ffffff', stroke=INK, width=3, radius=14, a=q)
    screen_text(p, (270, y0+50), 'ARE YOU STILL', 30, (35, 35, 43, round(255*q)))
    screen_text(p, (270, y0+88), 'WATCHING?', 34, (35, 35, 43, round(255*q)))
    hit = t >= T_YES
    p.rect((100, y0+120, 250, y0+170), '#c62828' if hit else '#e53935', radius=10, a=q)
    screen_text(p, (175, y0+145), 'YES', 26, (255, 255, 255, round(255*q)))
    if T_YES <= t < T_YES+.15:
        p.rect((90, y0+110, 260, y0+180), '#ffffff', a=.8)
    p.rect((290, y0+120, 440, y0+170), '#bdbdbd', radius=10, a=q)
    screen_text(p, (365, y0+145), 'NO', 26, (90, 90, 90, round(255*q)))


# ================================================================ camera & frames

CLOSE = (2.75, 290, 556)
CAM = []
for i, (at, _) in enumerate(ROUNDS):                                                  # jump-cut closer each round
    v = (1.4+.17*i, 296+2*i, 616-4*i)
    if CAM:
        CAM.append((at-.01, CAM[-1][1]))
    CAM.append((at, v))
    CAM.append((at+.9, (v[0]+.03, v[1], v[2])))
CAM += [(T_4AM-.01, CAM[-1][1]), (T_4AM, (2.05, 302, 612)), (T_ALARM-.01, (2.1, 302, 612)),
        (T_ALARM, (1.45, 290, 622)), (T_NEXT, (1.5, 292, 625)), (T_SITBACK, (1.75, 298, 615)),
        (T_END, (1.85, 300, 612)), (DURATION, (1.9, 300, 612))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = tuple((at+.55, 4.) for at, _ in ROUNDS)+((T_YES, 5.), (T_ALARM, 12.), (T_SITBACK, 6.))


def frame(t, width=1080):
    if t < COLD:
        z, c = clamp_camera(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2]))
        shakes = ((S_HOOK, 10.),)
    else:
        z, c = clamp_camera(*camera(t))
        shakes = SHAKES
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in shakes:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    room(p, t)
    popcorn(p, t)
    dog(p, t)
    draw_actor(im, s, z, off, halo=(141, 155, 181), strength=.7)
    remote(p, s['farhand'])
    if t < COLD:
        impact(im, (s['farhand'][0]+10, s['farhand'][1]-20), t, S_HOOK, z, off, size=22, color=(120, 200, 255))
    else:
        impact(im, (CLOCK[2]+10, CLOCK[1]-10), t, T_ALARM, z, off, size=26)
        speed_lines(im, t, T_ALARM, T_ALARM+.25, direction=-1)
    night_tint(im, t)
    tv_frame(im)
    next_card(im, t)
    still_dialog(im, t)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(104, 54, [('JUST ONE MORE', WHITE)], 0),
                                                 (172, 70, [('EPISODE...', GOLD)], .05)]),
    dict(start=T_MORAL, end=T_SITBACK+.4, hit=T_MORAL+.05, lines=[(110, 52, [('ONE MORE IS', WHITE)], 0),
                                                                  (176, 70, [('NEVER ONE.', GOLD)], .05)]),
    dict(start=T_SITBACK+.4, end=DURATION+1, hit=T_SITBACK+.45, lines=[(110, 46, [('WHAT TIME DID', WHITE)], 0),
                                                                       (172, 60, [('YOU', GOLD), (' SLEEP?', WHITE)], .05)]),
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


def alarm(d):
    t = tt(d)
    on = (np.sin(2*np.pi*4*t) > 0).astype(float)
    return fade(np.sin(2*np.pi*2400*t)*on*.35, .005, .05)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, blip(700, .2), 0.0, .45, 0, 'hook: autoplay ding', 'foley')
    add(fx, thump(.3, 70, .6), S_HOOK, .55, 0, 'autoplay starts', 'foley')
    add(fx, voice(.6, 220, 170), .15, .2, 0, 'Stick: zombie groan (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .35, 0, 'cut: 11 PM', 'foley')
    for i, (at, _) in enumerate(ROUNDS):
        if i:
            add(fx, whoosh(.18, 600, 2600), at-.05, .25, 0, 'time jump' if i == 1 else None, 'foley')
        add(fx, blip(900, .12), at+.2, .3, 0, 'Next episode card' if i == 0 else None, 'foley')
        add(fx, click_metal(.03, 2600), at+.55, .45, .2, 'remote click: one more' if i == 0 else None, 'foley')
    add(fx, voice(.3, 420, 520), COLD+.6, .2, 0, 'Stick: happy hum (wordless)', 'voice')
    add(fx, voice(.4, 300, 240), 3.9+.6, .18, 0, 'Stick: tired mumble (wordless)', 'voice')
    add(fx, blip(600, .3), T_STILL, .4, 0, 'ARE YOU STILL WATCHING?', 'foley')
    add(fx, click_metal(.03, 2200), T_YES, .45, .2, 'YES', 'foley')
    add(fx, alarm(.8), T_ALARM, .45, -.3, 'morning alarm', 'foley')
    add(fx, voice(.3, 560, 720), T_ALARM+.05, .24, 0, 'Stick: startled yelp (wordless)', 'voice')
    add(fx, blip(900, .12), T_NEXT, .35, 0, 'Next episode again', 'foley')
    add(fx, thump(.25, 90, .5), T_SITBACK, .5, 0, 'sits back down', 'foley')
    add(fx, voice(.5, 300, 240), T_SITBACK+.05, .18, 0, 'Stick: ...okay, one more (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='night room tone + TV hum', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    t0, b = COLD, 0
    notes = [57, 60, 64, 60]
    while t0 < T_ALARM-.05:                                                            # slow lullaby-like loop
        slow = 1+.15*hour(t0)
        add(mus, pluck(midi(notes[b % 4]+12), .5, .7), t0, .12/slow, 0)
        t0 += .25*slow
        b += 1
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_ALARM), T_ALARM+.3, .2, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: a lullaby loop that slows down each hour; '
                       'a morning chord after the alarm', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261230)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
