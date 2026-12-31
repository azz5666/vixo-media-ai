"""January 1st, recipe "a fight with an object everyone knows" (owner's 37-video analysis): "Opening a jar be like…"

Frame 0: Stick's whole, straining face right next to a giant pickle jar, twisting the lid — "IT WON'T OPEN."
He wraps a towel round the lid — it slips and spins him round. He bangs the lid on the counter (BANG, BANG).
The trick: smack the bottom — once, twice, THREE times... the GLASS BOTTOM pops out: pickles and juice crash
onto his feet. He is left holding a lidded glass tube. "OPENED." Then the lid comes off with one tiny twist.
Biscuit (cameo) trots in for a pickle. Signature ending: stage.cap_fix + stick_logo.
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
BRAND = ['#ffc531', '#ff7a45', '#e53935', '#40c4ff', '#69f0ae']

COLD = 1.0
T_TOWEL = -9.              # (storyboard: towel scene cut)
T_SLIP = -9.
T_BANG = (1.35, 1.8)
T_SMACK = (2.45, 2.85, 3.4)
T_BREAK = 3.4              # the glass bottom pops out
T_STARE = 4.25             # looks through the lidded tube: "OPENED."
T_TWIST = 5.35             # the lid comes off with one tiny twist...
T_BONK = 6.0               # ...and lands on his cap
T_DOG = 99.                # (storyboard: dog cameo cut)
T_END = 6.6
DURATION = 8.0

H = (212, 676)
FEET = ((200, GROUND), (224, GROUND))
COUNTER = (300, 560, 690)   # x0, x1, top y
JW, JH = 92, 128            # jar body (giant)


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


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -94, (300, 600), (336, 512), FEET, 8)),                                # body hand + lid hand: twist!
         (.18, KF((212, 670), -90, (304, 596), (342, 506), ((200, GROUND-6), (224, GROUND-6)), -8)),
         (.36, KF(H, -96, (298, 602), (332, 516), FEET, 12)),
         (.54, KF((212, 670), -90, (304, 596), (342, 506), ((200, GROUND-6), (224, GROUND-6)), -8)),
         (.62, KF(H, -96, (298, 602), (332, 516), FEET, 12)),
         (.8, KF((212, 680), -96, (300, 606), (338, 514), ((200, GROUND), (234, GROUND-40)), -12)),   # leans back, foot up
         (.92, KF(H, -96, (298, 602), (332, 516), FEET, 12)),
         (COLD-.05, KF(H, -94, (300, 600), (336, 512), FEET, 8)),
         (T_BANG[0]-.15, KF(H, -86, (300, 560), (300, 540), FEET, -6)),                      # bang on the counter
         (T_BANG[0], KF((220, 684), -70, (330, 650), (320, 640), ((206, GROUND), (232, GROUND)), 10)),
         (T_BANG[1]-.15, KF(H, -86, (300, 560), (300, 540), FEET, -6)),
         (T_BANG[1], KF((220, 684), -70, (330, 650), (320, 640), ((206, GROUND), (232, GROUND)), 10)),
         (T_SMACK[0]-.2, KF(H, -92, (296, 520), (296, 660), FEET, 0))]                       # lid hand up, slap from below
    for at in T_SMACK:
        k.append((at-.12, KF(H, -92, (296, 520), (290, 690), FEET, 4)))
        k.append((at, KF((212, 672), -90, (296, 516), (300, 628), ((200, GROUND-4), (224, GROUND-4)), -6)))
    k += [(T_BREAK+.15, KF((212, 680), -94, (296, 524), (250, 640), FEET, 10)),
          (T_STARE-.1, KF(H, -92, (280, 470), (250, 640), FEET, 6)),                         # looks THROUGH the tube
          (T_TWIST-.15, KF(H, -92, (282, 472), (250, 640), FEET, 4)),
          (T_TWIST, KF(H, -92, (290, 540), (300, 470), FEET, 0)),                            # tiny twist — off
          (T_TWIST+.4, KF(H, -92, (284, 560), (300, 520), FEET, -4)),
          (T_BONK-.2, KF(H, -86, (340, 640), (300, 600), FEET, 0)),                         # puts the tube down
          (T_BONK, KF((212, 684), -94, (284, 600), (240, 620), FEET, 8)),
          (T_END, KF(H, -90, (276, 620), (200, 640), FEET, 0)),
          (DURATION, KF(H, -90, (276, 622), (200, 642), FEET, 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'rage'), (.25, 'panic'), (.55, 'rage'), (T_BANG[0], 'rage'),
        (T_SMACK[0], 'determined'), (T_BREAK, 'shock'), (T_BREAK+.4, 'panic'), (T_STARE, 'tired'), (T_TWIST+.1, 'disgust')]
LOOK = [(0, (1, -.3)), (T_BANG[0], (1, .5)), (T_SMACK[0], (1, -.4)), (T_BREAK, (0, 1)),
        (T_STARE, (1, -.3)), (T_TWIST+.3, (0, 0))]


def hero(t):
    facing = -1 if T_SLIP+.05 <= t < T_SLIP+.25 else 1
    s = finish_state(sample(t, KEYS, knee_bend=1), facing)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    for at in (.18, .54):
        s = squash(s, at, t, amount=.08)
    s = stretch(s, T_SLIP+.1, t, amount=.16)
    for at in T_BANG:
        s = squash(s, at, t, amount=.12)
    for i, at in enumerate(T_SMACK):
        s = squash(s, at, t, amount=.05 if i < 2 else .16)
    s = stretch(s, T_BREAK+.05, t, amount=.22)
    s = squash(s, T_TWIST+.05, t, amount=.1)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ the jar

def jar_pose(t, s):
    """Centre of the jar body and a scale."""
    sc = 1.15 if t < COLD else 1.
    hx, hy = s['hand']
    if t >= T_BONK:                                                                         # put down on the counter
        return 360, COUNTER[2]-10-JH/2, 1.
    if T_STARE-.1 <= t < T_TWIST-.1:                                                       # held up to his eye
        hd = s['head']
        return hd[0]+30, hd[1]+8, .8
    if T_SMACK[0]-.2 <= t:                                                                  # held by the lid
        return hx, hy+12+JH/2, 1.
    for at in T_BANG:                                                                       # slammed onto the counter
        q = min(1., 1.6*max(0., 1-abs(t-at)/.22))
        if q > 0:
            return mix(hx, 372, q), mix(hy-JH*.15, COUNTER[2]-JH/2, q), 1.
    jit = 12*math.sin(t*90)*max(0., 1-abs(t-.25)/.15)                                      # the SNAP at 0.25 s
    return hx+jit, hy-JH*sc*.15, sc


def draw_jar(p, t, s):
    cx, cy, sc = jar_pose(t, s)
    w, h = JW*sc, JH*sc
    x0, y0, x1, y1 = cx-w/2, cy-h/2, cx+w/2, cy+h/2
    broken = t >= T_BREAK
    lid_off = t >= T_TWIST+.2
    if not broken:
        p.rect((x0+3, y0+h*.18, x1-3, y1-3), '#f6d860', a=.75, radius=6)                    # brine
        for k in range(7):                                                                  # pickles (fixed layout)
            px = x0+w*(.15+.7*((k*0.37) % 1))
            py = y0+h*(.32+.58*((k*0.61) % 1))
            p.ellipse((px-7, py-15, px+7, py+15), '#558b2f', stroke=INK, width=1)
            p.ellipse((px-2, py-8, px+1, py-5), '#9ccc65')
    p.rect((x0, y0, x1, y1), '#e3f2fd', stroke=INK, width=2, radius=8, a=.35)               # glass
    p.line([(x0+8, y0+10), (x0+8, y1-12)], '#ffffff', 3)
    if not broken:
        p.rect((x0+2, y1-6, x1-2, y1), '#b3e5fc', stroke=INK, width=1.5, radius=3)          # the bottom
    if broken:                                                                              # the open bottom: a dark hole
        p.ellipse((x0+4, y1-8, x1-4, y1+6), '#fff8e1', stroke=INK, width=2, a=.5)            # the open bottom: a jagged rim
        for k in range(6):
            sx = x0+8+k*(w-16)/5
            p.poly([(sx-5, y1), (sx, y1+10+(k % 2)*6), (sx+5, y1)], '#e3f2fd', stroke=INK, width=1)
    if not lid_off:
        turn = ((t-T_TWIST)/.2*30) if T_TWIST <= t < T_TWIST+.2 else 0                     # the tiny twist
        p.rect((x0-3, y0-14*sc, x1+3, y0+2), '#ffc531', stroke=INK, width=2, radius=4)      # the (gold) lid
        for k in range(6):
            lx = x0+4+((k*(w-6)/5+turn) % (w-6))
            p.line([(lx, y0-12*sc), (lx, y0)], '#c79100', 1.5)
    if T_TOWEL <= t < T_SLIP+.2:                                                            # the towel
        p.rect((x0-10, y0-20*sc, x1+10, y0+14), '#90caf9', stroke=INK, width=1.5, radius=6)
        for k in range(3):
            p.line([(x0-8, y0-14+k*10), (x1+8, y0-14+k*10)], '#ffffff', 2)
    return (x0, y0, x1, y1)


def spill(p, t, s):
    """Pickles and brine crash down when the bottom pops out."""
    if t < T_BREAK:
        return
    cx, cy, sc = jar_pose(T_BREAK, s)
    q = clamp((t-T_BREAK)/.45)
    bot = cy+JH/2
    if q < 1:                                                                              # brine waterfall
        p.rect((cx-26, bot, cx+26, mix(bot, GROUND, q)), '#f6d860', a=.7)
    p.ellipse((cx-90*q-10, GROUND-8, cx+90*q+10, GROUND+8), '#f6d860', a=.7)                # puddle
    p.rect((cx-26, mix(bot, GROUND-6, q), cx+26, mix(bot, GROUND-6, q)+6), '#b3e5fc', stroke=INK, width=1)  # bottom disc
    for k in range(7):                                                                      # pickles bounce out
        u = clamp((t-T_BREAK-k*.03)/.5)
        px = cx-30+k*10+18*u*(1 if k % 2 else -1)
        py = mix(bot, GROUND-10, ease(u))-26*math.sin(math.pi*clamp(u*1.6-.6))
        if k == 3 and t >= T_DOG+.6:
            continue                                                                        # Biscuit got this one
        p.ellipse((px-7, py-14, px+7, py+14), '#558b2f', stroke=INK, width=1)


def lid_flying(p, t, s):
    if t < T_TWIST+.2:
        return
    cx, cy, sc = jar_pose(T_TWIST, s)
    hx, hy = s['head']
    if t < T_BONK:                                                                         # up, up... and down
        q = (t-T_TWIST-.2)/(T_BONK-T_TWIST-.2)
        lx = mix(cx, hx, q)
        ly = mix(cy-JH/2-14, hy-48, q)-180*math.sin(math.pi*q)
    else:
        lx, ly = hx, hy-48                                                                  # sits on his cap
    spin = math.cos(t*14) if t < T_BONK else 1.                                              # a ribbed lid, spinning
    hw, hh = 48, 10*abs(spin)+6
    p.rect((lx-hw, ly-hh, lx+hw, ly+hh), '#ffc531', stroke=INK, width=2, radius=4)
    for k in range(6):
        x = lx-hw+6+k*(2*hw-12)/5
        p.line([(x, ly-hh+2), (x, ly+hh-2)], '#c79100', 1.5)


# ================================================================ kitchen, Jan 1

def kitchen(p, t):
    p.rect((-20, -400, 560, GROUND), '#ffe0b2')
    for x in range(-20, 560, 60):
        p.rect((x, -400, x+30, GROUND), '#ffd59e', a=.5)
    p.rect((392, 330, 540, 500), '#90caf9', stroke='#f5f5f5', width=8)                     # window: winter morning
    for k in range(10):
        p.ellipse((404+k*12, 350+(k*29) % 130, 408+k*12, 354+(k*29) % 130), '#ffffff')
    x0, x1, ty = COUNTER
    p.rect((x0, ty, x1, GROUND), '#8d6e63', stroke=INK, width=2)
    p.rect((x0-6, ty-10, x1+6, ty+2), '#bcaaa4', stroke=INK, width=2)
    p.ellipse((x0+150, ty-40, x0+200, ty-10), '#ffffff', stroke=INK, width=1.5)              # a plate of leftovers
    p.rect((-20, GROUND, 560, 980), '#a1887f')
    shell(p, 110, GROUND+24, 1.3)


# ================================================================ camera & frames

CLOSE = (2.55, 258, 572)
CAM = [(COLD, (2.55, 258, 572)), (1.1, (2.5, 262, 580)), (T_BANG[0]-.05, (2.05, 298, 600)), (T_BANG[1]+.2, (2.0, 298, 610)),
       (T_SMACK[0]-.1, (2.1, 268, 590)), (T_BREAK-.05, (2.2, 268, 610)), (T_BREAK+.2, (1.75, 262, 640)),
       (T_STARE, (2.25, 252, 560)), (T_TWIST-.1, (2.25, 252, 560)), (T_TWIST+.2, (1.85, 270, 590)),
       (T_BONK, (2.0, 270, 580)), (T_END, (1.85, 282, 600)), (DURATION, (1.9, 282, 600))]


def camera(t):
    if t < COLD:
        z0 = CLOSE[0]*(1+.07*math.sin(math.pi*clamp((t-.18)/.2)))
        return z0, (CLOSE[1], CLOSE[2])
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 6.), (.25, 12.), (T_BANG[0], 10.), (T_BANG[1], 10.), (T_SMACK[0], 2.), (T_SMACK[1], 3.),
          (T_BREAK, 14.), (T_TWIST, 3.), (T_BONK, 7.))


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    kitchen(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#6d4c41', a=.35)
    if t >= T_DOG:                                                                         # Biscuit: one pickle, please
        dx = mix(-60, 150, ease(clamp((t-T_DOG)/.45)))
        draw_dog(p, dx, GROUND, t, mode='stand', look=1, mood='smug' if t > T_DOG+.6 else 'happy', scale=1.05)
        if t >= T_DOG+.6:
            p.ellipse((dx+44, GROUND-64, dx+70, GROUND-54), '#558b2f', stroke=INK, width=1)
    through = T_STARE-.1 <= t < T_TWIST-.1
    if not through:
        draw_jar(p, t, s)
    draw_actor(im, s, z, off, halo=(200, 150, 100), strength=.5)
    if through:
        draw_jar(p, t, s)
    spill(p, t, s)
    lid_flying(p, t, s)
    if t < 1.4:                                                                             # strain lines on his arm
        ex, ey = point(s['shoulder'], s['hand'], .45)
        for k in range(3):
            y0 = ey-14+k*10
            p.line([(ex-16, y0), (ex-8, y0+5), (ex-16, y0+10)], '#e53935', 2.5)
    cx, cy, sc = jar_pose(t, s)
    impact(im, (cx, cy-JH*sc/2-8), t, .22, z, off, size=40, color=(255, 216, 77))
    for at in T_BANG:
        impact(im, (COUNTER[0]+40, COUNTER[2]-6), t, at, z, off, size=44, color=(255, 225, 77))
    if T_BANG[1] <= t < T_BREAK:                                                            # a crack in the bottom
        bx0, by0, bx1, by1 = cx-JW/2, cy+JH/2-20, cx+JW/2, cy+JH/2
        p.line([(bx0+20, by1-24), (bx0+40, by1-36), (bx0+52, by1-26), (bx0+76, by1-40)], INK, 7)
        p.line([(bx0+20, by1-24), (bx0+40, by1-36), (bx0+52, by1-26), (bx0+76, by1-40)], '#ffffff', 4)
    impact(im, (cx-50, cy+JH/2+10), t, T_BREAK, z, off, size=40, color=(255, 255, 255))
    impact(im, (cx+40, cy-JH/2), t, T_TWIST, z, off, size=20, color=(229, 57, 53))
    impact(im, (s['head'][0], s['head'][1]-55), t, T_BONK, z, off, size=30)
    speed_lines(im, t, T_SLIP, T_SLIP+.3, direction=-1)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=1.3, hit=.05, lines=[(124, 56, [("IT WON'T ", WHITE), ('OPEN.', GOLD)], 0)]),
    dict(start=T_STARE, end=T_TWIST, hit=T_STARE+.05, lines=[(124, 62, [('...OPENED.', GOLD)], 0)]),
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


def squeak(d=.15, f=900):
    t = tt(d)
    return fade(np.sin(2*np.pi*(f+200*np.sin(2*np.pi*20*t))*t)*.3, .01, .03)


def smash():
    t = tt(.5)
    return fade(bp(noise(.5), 2500, 9000)*np.exp(-t*8)+np.sin(2*np.pi*180*t)*np.exp(-t*15)*.6, .002, .1)


def splash(d=.6):
    t = tt(d)
    return fade(bp(noise(d), 300, 2500)*np.exp(-t*4), .01, .2)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 60, .6), 0.0, .55, 0, 'hook hit on frame 0', 'foley')
    for k, at in enumerate((0.0, .18, .36, .54, .72)):
        add(fx, squeak(.12, 800+k*40), at, .35, .3, 'the lid squeaks but will not turn' if k == 0 else None, 'foley')
    add(fx, voice(.7, 260, 300, vib=40), .05, .26, 0, 'Stick: straining grunt (wordless)', 'voice')
    add(fx, squeak(.4, 600), T_TOWEL+.1, .35, .3, 'towel twist', 'foley')
    add(fx, whoosh(.3, 400, 2500), T_SLIP, .45, -.3, 'the towel slips: he spins round', 'foley')
    add(fx, voice(.3, 600, 800), T_SLIP+.05, .22, 0, 'Stick: whoa (wordless)', 'voice')
    for i, at in enumerate(T_BANG):
        add(fx, clunk(.15, 220), at, .7, .3, 'BANG on the counter' if i == 0 else None, 'foley')
    for i, at in enumerate(T_SMACK[:-1]):
        add(fx, thump(.1, 200, .3), at, .45, .2, 'smacks the bottom' if i == 0 else None, 'foley')
    add(fx, smash(), T_BREAK, .8, .2, 'CRACK: the glass bottom pops out', 'foley')
    add(fx, splash(), T_BREAK+.1, .6, .1, 'pickles and brine splash onto the floor', 'foley')
    add(fx, voice(.4, 700, 950), T_BREAK+.1, .26, 0, 'Stick: yelp (wordless)', 'voice')
    add(fx, voice(.8, 320, 220), T_STARE+.1, .2, 0, 'Stick: long defeated sigh (wordless)', 'voice')
    t = tt(.12)
    add(fx, fade(np.sin(2*np.pi*(1200+800*np.exp(-t*40))*t)*.4, .002, .04), T_TWIST, .5, .3, 'pop: the lid comes off with one tiny twist', 'foley')
    t = tt(.12)
    add(fx, fade(bp(noise(.12), 600, 2500)*.5, .005, .05), T_DOG+.6, .4, -.3, 'Biscuit crunches a pickle', 'foley')
    add(fx, whoosh(.5, 500, 2500), T_TWIST+.2, .35, .2, 'the lid whooshes up', 'foley')
    add(fx, thump(.15, 260, .4), T_BONK, .6, 0, 'BONK: the lid lands on his cap', 'foley')
    add(fx, bell_ring(.9), T_BONK+.02, .2, 0, None, 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 300)*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='quiet kitchen, morning after the party', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/116
    t0, b = 0., 0
    while t0 < T_BREAK-.05:                                                                  # tense rising plucks
        add(mus, pluck(midi([57, 60, 64, 60][b % 4]+(b//8)*2), .3, .9), t0, .17, .2*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    add(mus, pad([midi(n) for n in (55, 58, 62)], T_TWIST-T_BREAK), T_BREAK+.2, .18, 0)
    t0, b = T_TWIST, 0
    while t0 < DURATION-.3:                                                                  # cheeky plucks
        add(mus, pluck(midi([72, 67, 72, 76][b % 4]), .25, 1.), t0, .13, .3*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: tense rising plucks, a deflated chord on the crash, '
                       'cheeky plucks after the lid pops', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20270101)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
