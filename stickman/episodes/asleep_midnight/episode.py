"""New Year: "JUST 2 MORE MINUTES" (shared pain: falling asleep right before midnight). Biscuit wins.

Frame 0: Stick (face whole, heavy eyelids) on the couch right next to a glowing wall clock: 11:58. His head drops and he
jerks awake. He slaps his cheeks, gulps coffee — 11:59 — his eyes close by themselves... ZZZ. 12:00: fireworks in the
window. Biscuit in a party hat blows a party horn, dances on the couch and eats the party snacks; confetti; Stick sleeps
through it. 12:30: Stick wakes up in shock — Biscuit blows the horn right into his nose. BISCUIT WON AGAIN.
Signature ending: stage.cap_fix + stick_logo, then Biscuit's wink.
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
T_NOD = .22
T_SLAP = (1.25, 1.5)
T_COFFEE = 1.9
T_1159 = 2.3
T_DOZE = 2.7
T_SLEEP = 3.2
T_MID = 3.6
T_PARTY = 4.0
T_HALF = 5.6
T_WAKE = 5.9
T_HORN = 6.4
T_WON = 6.9
T_END = 8.0
T_BWINK = 8.75
DURATION = 9.6

SOFA = (100, 650, 500, 790)
CLOCK = (150, 430, 290, 490)
WINDOW = (330, 360, 480, 490)
SIT = (230, 722)
SIT_FEET = ((290, GROUND), (312, GROUND))
DOGXY = (400, 700)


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


def clock_label(t):
    if t < T_1159:
        return '11:58'
    if t < T_MID:
        return '11:59'
    if t < T_HALF:
        return '12:00'
    return '12:30'


# ================================================================ Stick

def keys():
    k = [(0., KF(SIT, -100, (262, 690), (200, 700), head=10)),                         # heavy eyelids
         (T_NOD, KF((232, 728), -118, (264, 700), (200, 706), head=30)),               # head drops
         (T_NOD+.18, KF(SIT, -92, (270, 640), (190, 650), head=-8)),                   # jerks awake
         (COLD-.001, KF(SIT, -94, (268, 660), (196, 680), head=-4))]
    for i, at in enumerate(T_SLAP):                                                     # slaps his cheeks
        k.append((at-.1, KF(SIT, -92, (300, 560), (200, 580), head=0)))
        k.append((at, KF(SIT, -92, (262, 560), (220, 576), head=8 if i == 0 else -8)))
    k += [(T_COFFEE-.1, KF(SIT, -94, (300, 640), (200, 680), head=0)),
          (T_COFFEE, KF(SIT, -96, (266, 586), (200, 680), head=-10)),                   # gulps coffee
          (T_1159, KF(SIT, -92, (290, 660), (200, 680), head=0)),
          (T_DOZE, KF(SIT, -104, (280, 690), (200, 700), head=14)),
          (T_SLEEP, KF((236, 732), -126, (270, 712), (196, 716), head=34)),             # asleep
          (T_WAKE-.05, KF((236, 732), -126, (270, 712), (196, 716), head=34)),
          (T_WAKE+.12, KF(SIT, -88, (190, 560), (280, 560), head=-12)),                  # 12:30?!
          (T_HORN, KF(SIT, -96, (268, 640), (196, 660), head=-6)),
          (T_HORN+.3, KF((228, 726), -108, (262, 680), (196, 690), head=10)),            # defeated
          (DURATION, KF((228, 726), -106, (262, 682), (196, 692), head=8))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'tired'), (T_NOD+.15, 'shock'), (COLD, 'determined'), (T_DOZE, 'tired'), (T_SLEEP, 'sleep'),
        (T_WAKE, 'panic'), (T_HORN, 'shock'), (T_HORN+.3, 'cry')]
LOOK = [(0, (1, -.3)), (T_NOD+.15, (-1, -.6)), (COLD, (1, 0)), (T_WAKE, (-1, -.6)), (T_HORN, (1, .2))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if (COLD < t < T_SLEEP or T_WAKE < t < T_END) else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = squash(s, T_NOD, t, amount=.14)
    s = stretch(s, T_NOD+.18, t, amount=.16)
    for at in T_SLAP:
        s = squash(s, at, t, amount=.08)
    s = stretch(s, T_WAKE+.1, t, amount=.2)
    s = squash(s, T_HORN, t, amount=.1)
    s = squash(s, T_SLEEP, t, amount=.14)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ room & party

def cushion(p, x, y, col):
    p.ellipse((x-34, y-24, x+34, y+24), col, stroke='#455a64', width=1.5)


def room(p, t):
    p.rect((-20, -400, 560, GROUND), '#3f4a6b')
    for x in range(-20, 560, 40):
        p.line([(x, 300), (x, GROUND)], '#3a4463', 1.5)
    x0, y0, x1, y1 = WINDOW
    p.rect((x0, y0, x1, y1), '#0b1236', stroke='#eceff1', width=6)
    if t >= T_MID:                                                                      # fireworks
        for b, (fx, fy, col) in enumerate(((370, 400, '#ffc531'), (440, 420, '#e53935'), (400, 450, '#40c4ff'))):
            q = ((t-T_MID)*1.4+b*.33) % 1
            for k in range(10):
                a = k*.63
                p.line([(fx, fy), (fx+30*q*math.cos(a), fy+30*q*math.sin(a))], col, 3, a=1-q)
    p.line([((x0+x1)/2, y0), ((x0+x1)/2, y1)], '#eceff1', 4)
    cx0, cy0, cx1, cy1 = CLOCK
    for k in range(7):                                                                 # New Year garland under the clock
        gx = cx0+4+k*19
        gy = cy1+3+3*math.sin(k*1.3)
        p.poly([(gx, gy), (gx+12, gy), (gx+6, gy+11)], ['#ffc531', '#e53935', '#40c4ff'][k % 3])
    p.rect((cx0, cy0, cx1, cy1), '#111111', stroke='#424242', width=3, radius=6)
    pop = 1.
    for at in (T_1159, T_MID, T_HALF):
        if at <= t < at+.25:
            pop = 1+.35*(1-(t-at)/.25)
    world_text(p, ((cx0+cx1)/2, (cy0+cy1)/2), clock_label(t), 30*pop, (255, 61, 0, 255))
    p.rect((-20, GROUND, 560, 980), '#6d5a52')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#5d4a44', 1.2)
    sx0, sy0, sx1, sy1 = SOFA
    p.rect((sx0, sy0-50, sx1, sy0+30), '#7e57c2', stroke='#5e35b1', width=2, radius=14)
    p.rect((sx0-14, sy0+20, sx1+14, sy1), '#673ab7', stroke='#4527a0', width=2, radius=12)
    for cx in (180, 300, 420):
        cushion(p, cx, 680, '#9575cd')
    shell(p, 470, GROUND+20, 1.3)


def snacks(p, t):
    x, y = 390, 676                                                                     # party snack plate on the couch
    p.ellipse((x-26, y-6, x+26, y+8), '#ffffff', stroke='#90a4ae', width=1.5)
    n = 5 if t < T_PARTY+.6 else (2 if t < T_HALF else 0)
    for k in range(n):
        p.ellipse((x-18+k*9, y-8, x-10+k*9, y), '#ffb300', stroke='#c79100', width=.8)


def party_hat(p, hx, hy, s=1.):
    p.poly([(hx-12*s, hy), (hx+12*s, hy), (hx, hy-34*s)], '#e53935', stroke=INK, width=1.5)
    p.line([(hx-8*s, hy-10*s), (hx+6*s, hy-14*s)], '#ffc531', 3*s)
    p.ellipse((hx-4*s, hy-40*s, hx+4*s, hy-32*s), '#ffc531')


def biscuit(p, t):
    if t < T_MID:
        x, y = DOGXY
        draw_dog(p, x, y, t, mode='sleep', look=-1, scale=1.2)
        return
    s = 1.25
    if t < T_HALF:                                                                      # party!
        bounce = abs(math.sin(t*9))*16
        x = DOGXY[0]+10*math.sin(t*4.5)
        y = DOGXY[1]-bounce
        draw_dog(p, x, y, t, mode='jump' if bounce > 4 else 'stand', look=-1, mood='happy', scale=s)
        hx, hy = x-32*s, y-30*s-24*s
    else:
        x, y = DOGXY[0]-40, DOGXY[1]
        mood = 'wink' if t >= T_BWINK else 'smug'
        draw_dog(p, x, y, t, mode='sit', look=-1, mood=mood, scale=s)
        hx, hy = x-32*s, y-22*s-30*s
    party_hat(p, hx+4, hy-14, 1.)
    horn = T_PARTY <= t < T_PARTY+.4 or T_PARTY+.9 <= t < T_PARTY+1.25 or T_HORN-.1 <= t < T_HORN+.5
    if horn:                                                                            # party horn unrolls
        ln = 30 if t < T_HORN-.1 else 90
        st = T_PARTY if t < T_PARTY+.5 else (T_PARTY+.9 if t < T_HORN-.1 else T_HORN-.1)
        q = min(1., (t-st)/.15)
        sx, sy = hx-24*s, hy+6*s
        p.line([(sx, sy), (sx-ln*q, sy-4)], '#40c4ff', 7)
        p.line([(sx, sy), (sx-ln*q, sy-4)], '#ffc531', 2)


def confetti(p, t):
    if not T_MID <= t < T_HALF+.3:
        return
    rng = np.random.default_rng(7)
    for k in range(40):
        x0 = rng.random()*540
        sp = 60+rng.random()*80
        y = 300+((t-T_MID)*sp+rng.random()*500) % 520
        x = x0+10*math.sin(t*3+k)
        p.rect((x-3, y-3, x+3, y+3), ['#ffc531', '#e53935', '#40c4ff', '#69f0ae'][k % 4])


def drool(p, s, t):
    if not (t < T_NOD+.15 or T_SLEEP <= t < T_WAKE):
        return
    hx, hy = s['head']
    q = (t*1.5) % 1
    p.line([(hx+14, hy+16), (hx+14, hy+22+10*q)], '#81d4fa', 3)
    p.ellipse((hx+11, hy+22+10*q, hx+17, hy+28+10*q), '#81d4fa')


def noisemaker(p, s, t):
    if t >= COLD+.5:
        return
    x, y = s['farhand']
    p.line([(x, y), (x+10, y-26)], '#e53935', 6)
    p.line([(x+10, y-26), (x+16, y-34)], '#ffc531', 4)


def coffee(p, s, t):
    if not COLD+.5 <= t < T_DOZE:
        return
    x, y = s['hand']
    p.rect((x-16, y-34, x+16, y+6), '#ffffff', stroke=INK, width=2)
    p.rect((x-13, y-26, x+13, y-14), '#6d4c41')
    p.d.arc([*p.p((x+12, y-24)), *p.p((x+26, y-6))], 270, 90, fill=(35, 35, 43), width=max(1, round(3*p.scale*p.zoom)))
    for k in range(2):
        p.line([(x-6+k*10, y-40-4*math.sin(t*6+k)), (x-2+k*10, y-56)], '#eceff1', 2.5)


def zzz(p, s, t):
    if not T_SLEEP <= t < T_WAKE:
        return
    hx, hy = s['head']
    for k in range(3):
        q = ((t*.8+k/3) % 1)
        world_text(p, (hx+30+20*q, hy-40-40*q), 'Z', 26+16*q, (220, 220, 255, round(255*(1-q))), stroke=1.5)


# ================================================================ camera & frames

CAM = [(COLD, (2.55, 226, 548)), (1.4, (1.5, 250, 640)), (T_1159-.02, (1.5, 250, 640)), (T_1159, (1.6, 240, 620)), (T_SLEEP, (1.65, 240, 630)),
       (T_MID-.02, (1.65, 240, 630)), (T_MID, (1.35, 300, 610)), (T_PARTY, (1.6, 340, 640)), (T_HALF-.02, (1.65, 340, 640)), (T_HALF, (1.6, 260, 620)),
       (T_HORN, (1.7, 290, 640)), (T_END, (1.55, 280, 640)), (T_BWINK-.02, (1.55, 280, 640)),
       (T_BWINK, (2.5, DOGXY[0]-40, DOGXY[1]-40)), (DURATION, (2.55, DOGXY[0]-40, DOGXY[1]-40))]


def camera(t):
    if t < COLD:
        return 2.6+.06*t, (222, 552)
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 8.), (T_NOD, 6.), (T_NOD+.18, 7.), (T_SLAP[0], 4.), (T_SLAP[1], 4.), (T_MID, 8.), (T_WAKE+.1, 9.),
          (T_HORN, 6.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    room(p, t)
    snacks(p, t)
    biscuit(p, t)
    draw_actor(im, s, z, off, halo=(110, 120, 160), strength=.9)
    coffee(p, s, t)
    drool(p, s, t)
    zzz(p, s, t)
    confetti(p, t)
    pops = [(T_SLAP[0], (s['head'][0]+50, s['head'][1]-40), 'SLAP!', (255, 197, 49)),
            (T_MID+.05, (300, 330), 'HAPPY NEW YEAR!', (255, 197, 49)),
            (T_WAKE+.1, (s['head'][0]+110, s['head'][1]-30), '12:30?!', (229, 57, 53))]
    for at, xy, word, col in pops:
        if at <= t < at+.7:
            q = (t-at)/.7
            world_text(p, (xy[0], xy[1]-16*q), word, 26*(1+.5*max(0., 1-q*5)), (*col, round(255*min(1, (1-q)*3))),
                       stroke=2.5)
    impact(im, (s['head'][0]+20, s['head'][1]), t, T_SLAP[0], z, off, size=18)
    impact(im, (s['head'][0]-30, s['head'][1]+10), t, T_HORN+.05, z, off, size=24, color=(64, 196, 255))
    impact(im, (405, 425), t, T_MID, z, off, size=40)
    impact(im, (s['head'][0]-10, s['head'][1]+20), t, T_SLEEP, z, off, size=22, color=(200, 200, 255))
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=1.45, hit=.05, lines=[(110, 40, [('JUST 2 MORE ', WHITE), ('MINUTES', GOLD)], 0)]),
    dict(start=T_WON, end=DURATION+1, hit=T_WON+.05, lines=[(790, 56, [('BISCUIT', GOLD)], 0),
                                                          (856, 62, [('WON AGAIN.', WHITE)], .05)]),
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


def horn(d=.5):
    t = tt(d)
    f = 520+40*np.sin(2*np.pi*12*t)
    return fade(np.sign(np.sin(2*np.pi*np.cumsum(f)/S.SR))*.25, .01, .06)


def slap():
    return fade(bp(noise(.06), 800, 5000)*.9, .001, .02)


def boom():
    return fade(lp(noise(.6), 900)*np.exp(-tt(.6)*6)*.9, .002, .1)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .65, 0, 'hook hit on frame 0', 'foley')
    add(fx, blip(1400, .08), 0.0, .35, -.3, 'clock tick', 'foley')
    add(fx, thump(.25, 90, .5), T_NOD, .5, 0, 'head drops', 'foley')
    add(fx, voice(.3, 520, 700), T_NOD+.18, .26, 0, 'Stick: snort awake (wordless)', 'voice')
    for at in T_SLAP:
        add(fx, slap(), at, .6, .1, 'cheek slap', 'foley')
    add(fx, voice(.4, 300, 260), T_COFFEE, .18, 0, 'Stick: gulp (wordless)', 'voice')
    add(fx, blip(1400, .08), T_1159, .35, -.3, 'clock: 11:59', 'foley')
    add(fx, voice(.8, 160, 120), T_SLEEP, .2, 0, 'Stick: snore (wordless)', 'voice')
    add(fx, boom(), T_MID, .8, .4, 'fireworks boom', 'foley')
    add(fx, boom(), T_MID+.5, .6, .5, None, 'foley')
    add(fx, boom(), T_MID+1.1, .6, .3, None, 'foley')
    add(fx, horn(.4), T_PARTY, .45, .3, 'Biscuit blows the party horn', 'foley')
    add(fx, voice(.8, 160, 120), T_PARTY+.8, .2, 0, 'Stick: snore (wordless)', 'voice')
    add(fx, blip(1400, .08), T_HALF, .35, -.3, 'clock: 12:30', 'foley')
    add(fx, voice(.4, 560, 760), T_WAKE+.1, .28, 0, 'Stick: WHAT?! (wordless)', 'voice')
    add(fx, horn(.5), T_HORN, .6, 0, 'horn in his nose', 'foley')
    add(fx, voice(.6, 400, 260, vib=20), T_HORN+.35, .22, 0, 'Stick: whimper (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    add(fx, bell_ring(.9, 2400), T_BWINK, .3, .3, 'Biscuit winks', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='quiet night room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    add(mus, pad([midi(n) for n in (60, 64, 67)], COLD+.2), 0., .12, 0)
    t0, b = COLD, 0
    while t0 < T_MID-.05:                                                              # sleepy music box
        add(mus, pluck(midi([72, 67, 64, 67][b % 4]), .5, .6), t0, .1/(1+.3*(t0 > T_DOZE)), 0)
        t0 += .3+.1*(t0 > T_DOZE)
        b += 1
    t0 = T_MID
    while t0 < T_HALF:                                                                 # party loop
        add(mus, pluck(midi([72, 76, 79, 84][b % 4]), .2, 1.), t0, .12, .2)
        if b % 2 == 0:
            add(mus, pluck(midi(48), .3, .6), t0, .2, 0)
        t0 += .15
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64)], DURATION-T_WAKE), T_WAKE, .2, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: sleepy music box, a party loop at midnight, '
                       'a sad chord at 12:30', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261236)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
