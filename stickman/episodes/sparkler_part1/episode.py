"""Experiment E2 "Series" — Part 1 (owner experiment week), New Year's Eve, recipe "a fight with an object everyone
knows". NEW IN STICK'S WORLD (owner 31.12): a new place — a snowy winter street with falling snow.

Frame 0: Stick's whole, furious face, a sparkler and a lighter right by it — the flame dies in a gust of snow.
"IT WON'T LIGHT." He cups his hands — a snowflake lands on the flame. He turns his back to the wind — a load of
snow slides off the roof onto his cap. Finally: SSSS — it lights! He beams... a spark drops into the box of
fireworks at his feet. Every fuse starts hissing, the rockets shake... FREEZE: PART 2 TOMORROW.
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


FPS = 60
GROUND = 816
INK = '#23232b'
BRAND = ['#ffc531', '#ff7a45', '#e53935', '#40c4ff', '#69f0ae']

COLD = 1.0
T_GUST = .35                # frame-0 beat: the flame dies
T_CUP = 1.2                 # cups his hands — a snowflake lands on the flame
T_FLAKE = 1.65
T_TURN = 2.05               # turns his back to the wind
T_SLIDE = 2.6               # snow slides off the roof onto him
T_LIT = 3.4                 # SSSS — lit!
T_DROP = 4.1                # a spark falls into the box
T_FUSES = 4.75              # every fuse starts hissing (the spark falls in slow motion first)
T_FREEZE = 5.6              # freeze frame: PART 2 TOMORROW
T_UNFREEZE = 6.95
T_END = 7.05
DURATION = 8.0

H = (210, 672)
FEET = ((198, GROUND), (222, GROUND))
BOX = (300, 376)            # x0, x1 of the fireworks box, on a snowy wall
BOXY = 730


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


def ft(t):
    """Story time: frozen during the freeze frame."""
    if T_FREEZE <= t < T_UNFREEZE:
        return T_FREEZE
    return t


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -92, (324, 474), (268, 524), FEET, 8)),                               # lighter + sparkler by his face
         (.2, KF((210, 666), -90, (326, 468), (270, 518), ((198, GROUND-6), (222, GROUND-6)), 12)),
         (T_GUST+.1, KF(H, -92, (322, 482), (268, 524), FEET, 2)),
         (.7, KF(H, -88, (318, 470), (268, 520), FEET, -8)),
         (.85, KF(H, -94, (326, 478), (268, 526), FEET, 10)),
         (COLD-.05, KF(H, -92, (324, 474), (268, 524), FEET, 8)),
         (T_CUP, KF(H, -88, (276, 520), (296, 500), FEET, 14)),                            # cups his hands
         (T_FLAKE+.1, KF((210, 680), -94, (270, 540), (290, 512), FEET, 18)),
         (T_TURN-.1, KF(H, -92, (276, 540), (292, 500), FEET, 6)),
         (T_TURN+.1, KF((214, 690), -78, (160, 560), (150, 520), FEET, 22, -1)),             # back to the wind, hunched
         (T_SLIDE, KF((214, 690), -78, (160, 562), (150, 522), FEET, 22, -1)),
         (T_SLIDE+.2, KF((214, 708), -70, (170, 600), (150, 560), ((202, GROUND), (226, GROUND)), 26, -1)),  # buried
         (T_LIT-.3, KF((214, 700), -76, (162, 560), (150, 520), FEET, 20, -1)),
         (T_LIT-.05, KF((214, 700), -76, (162, 560), (150, 520), FEET, 20, -1)),
         (T_LIT, KF(H, -90, (276, 560), (300, 430), FEET, -10)),                           # it's lit! holds it up
         (T_DROP, KF(H, -88, (276, 560), (304, 420), FEET, -14)),
         (T_DROP+.25, KF((210, 680), -96, (270, 570), (300, 450), FEET, 16)),               # looks down
         (T_FUSES+.3, KF((206, 676), -100, (240, 520), (180, 520), ((194, GROUND), (222, GROUND)), 4)),  # recoils
         (T_FREEZE, KF((200, 668), -102, (236, 500), (170, 500), ((188, GROUND-6), (220, GROUND-6)), -6)),
         (T_UNFREEZE+.2, KF(H, -96, (250, 560), (300, 560), FEET, 0)),
         (T_END, KF(H, -90, (260, 620), (310, 580), FEET, 0)),
         (DURATION, KF(H, -90, (260, 622), (312, 582), FEET, 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'rage'), (T_GUST, 'shock'), (T_GUST+.25, 'rage'), (T_CUP, 'determined'), (T_FLAKE, 'shock'),
        (T_FLAKE+.2, 'cry'), (T_TURN, 'determined'), (T_SLIDE, 'shock'), (T_SLIDE+.3, 'tired'), (T_LIT, 'grin'),
        (T_DROP+.2, 'shock'), (T_FUSES, 'panic'), (T_UNFREEZE, 'panic')]
LOOK = [(0, (1, -.3)), (T_TURN, (-1, 0)), (T_SLIDE, (0, -1)), (T_LIT, (1, -.8)), (T_DROP, (1, .8)),
        (T_FUSES, (1, .6)), (T_UNFREEZE, (1, 0))]


def hero(t):
    t = ft(t)
    facing = -1 if T_TURN <= t < T_LIT else 1
    s = finish_state(sample(t, KEYS, knee_bend=1), facing)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, .15, t, amount=.12)
    s = squash(s, T_FLAKE, t, amount=.14)
    s = squash(s, T_SLIDE+.05, t, amount=.25)
    s = stretch(s, T_LIT, t, amount=.18)
    s = stretch(s, T_FUSES, t, amount=.2)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ props

def lighter_flame(t):
    """0..1 flame size."""
    if t < .15:                                                                             # flick... flick...
        return 0.
    if t < T_GUST:
        return .9+.2*math.sin(t*40)
    if t < T_CUP-.1:
        return 0.
    if t < T_FLAKE:
        return .7+.2*math.sin(t*40)
    if t < T_TURN+.15:
        return 0.
    if t < T_SLIDE:
        return .7+.2*math.sin(t*40)
    if T_LIT-.3 <= t < T_LIT:
        return .8
    return 0.


def tip(s, t):
    """The sparkler's burning tip."""
    fx, fy = s['farhand']
    if T_TURN <= t < T_LIT:
        return fx-40, fy-90
    return fx+44, fy-62


def sparkler(p, s, t):
    fx, fy = s['farhand']
    tx, ty = tip(s, t)
    p.line([(fx, fy), (tx, ty)], '#9e9e9e', 4)
    p.line([(mix(fx, tx, .3), mix(fy, ty, .3)), (tx, ty)], '#757575', 11)              # the coating
    for k in range(7):
        u = .35+k*.09
        x, y = mix(fx, tx, u), mix(fy, ty, u)
        p.ellipse((x-3, y-3, x+3, y+3), '#9e9e9e')
    if t >= T_LIT:
        p.glow(tx, ty, 90, '#fff59d', .85)
        rng = np.random.default_rng(int(t*60))
        for k in range(22):
            a = rng.random()*6.28
            r = 14+rng.random()*46
            p.line([(tx+r*.3*math.cos(a), ty+r*.3*math.sin(a)), (tx+r*math.cos(a), ty+r*math.sin(a))],
                   '#fffde7' if k % 2 else '#ffc531', 2)


def lighter(p, s, t):
    hx, hy = s['hand']
    p.rect((hx-7, hy-14, hx+7, hy+6), '#e53935', stroke=INK, width=1.5, radius=3)
    p.rect((hx-5, hy-20, hx+5, hy-14), '#bdbdbd', stroke=INK, width=1)
    f = lighter_flame(t)
    if t < .15:                                                                             # flint sparks at the tip
        tx, ty = tip(s, t)
        for k in range(5):
            a = t*80+k*1.3
            p.line([(tx, ty+6), (tx+14*math.cos(a), ty+6+14*math.sin(a))], '#ffc531', 2)
    if T_GUST <= t < T_GUST+.6:                                                             # smoke from the dead flame
        tx, ty = tip(s, t)
        q = (t-T_GUST)/.6
        for k in range(3):
            r = 8+20*q+k*4
            p.ellipse((tx-r+k*8+10+40*q, ty+4-k*3-r, tx+r+k*8+10+40*q, ty+4-k*3+r), '#b0bec5', a=.6*(1-q))
    if f > 0:
        tx, ty = tip(s, t)
        fx, fy = tx, ty+4
        p.glow(fx, fy, 26*f, '#ffb74d', .6)
        p.poly([(fx-6*f, fy+6), (fx+6*f, fy+6), (fx, fy-22*f)], '#ffc531', stroke='#ff7a45', width=1)


def box(p, t):
    x0, x1 = BOX
    hiss = t >= T_FUSES
    jit = 8*math.sin(t*70) if hiss else 0
    p.rect((280, BOXY, 400, GROUND), '#78909c', stroke=INK, width=1.5)                      # the snowy wall
    p.ellipse((272, BOXY-10, 408, BOXY+8), '#ffffff')
    for k, (dx, c) in enumerate(((10, '#e53935'), (24, '#40c4ff'), (38, '#ffc531'), (52, '#69f0ae'), (66, '#ff7a45'))):
        h = 46+(k*17) % 26
        x = x0+dx+jit*(1 if k % 2 else -1)
        lift = 6*math.sin(t*30+k) if hiss else 0
        top = BOXY-36-h-lift
        p.rect((x-5, top, x+5, BOXY-36-lift), c, stroke=INK, width=1.2)
        p.rect((x-5, top+10, x+5, top+14), '#ffffff')
        p.poly([(x-6, top), (x+6, top), (x, top-12)], c, stroke=INK, width=1.2)
        base = BOXY-36-lift
        p.poly([(x-5, base-14), (x-11, base), (x-5, base)], c, stroke=INK, width=1)
        p.poly([(x+5, base-14), (x+11, base), (x+5, base)], c, stroke=INK, width=1)
        p.line([(x, base), (x+4*math.sin(k), base+6), (x-3, base+10)], INK, 1.6)
        if hiss:                                                                           # fuse sparks
            fy = BOXY-48-lift
            for j in range(4):
                a = t*30+j*1.6+k
                p.line([(x, fy), (x+8*math.cos(a), fy+6+6*math.sin(a))], '#ffc531', 1.8)
            p.glow(x, fy, 26, '#ff7a45', .7)
            sm = (t*1.5+k*.2) % 1                                                           # smoke from every fuse
            p.ellipse((x-8-10*sm, fy-30-60*sm-8-10*sm, x+8+10*sm, fy-30-60*sm+8+10*sm), '#b0bec5', a=.5*(1-sm))
    p.rect((x0, BOXY-40, x1, BOXY), '#8d6e63', stroke=INK, width=2)
    p.rect((x0, BOXY-40, x1, BOXY-33), '#a1887f', stroke=INK, width=1)
    cx_, cy_ = (x0+x1)/2, BOXY-18                                                            # a starburst decal (no text)
    pts = []
    for k in range(16):
        r = 16 if k % 2 == 0 else 7
        a = k*math.pi/8
        pts.append((cx_+r*math.cos(a), cy_+r*math.sin(a)))
    p.poly(pts, '#e53935', stroke='#ffc531', width=1.5)


def falling_spark(p, s, t):
    if not T_DROP <= t < T_FUSES+.05:
        return
    q = clamp((t-T_DROP)/(T_FUSES-T_DROP))
    tx, ty = tip(s, T_DROP)
    x = mix(tx, (BOX[0]+BOX[1])/2, q)
    y = mix(ty, BOXY-50, q*q)
    for k in range(1, 6):                                                                   # a glowing trail
        qq = max(0., q-k*.04)
        p.ellipse((mix(tx, (BOX[0]+BOX[1])/2, qq)-6+k, mix(ty, BOXY-50, qq*qq)-6+k,
                   mix(tx, (BOX[0]+BOX[1])/2, qq)+6-k, mix(ty, BOXY-50, qq*qq)+6-k), '#ffc531', a=.6-k*.1)
    p.glow(x, y, 42, '#ffc531', .9)
    p.ellipse((x-9, y-9, x+9, y+9), '#fffde7', stroke='#ff7a45', width=2)


# ================================================================ winter street (NEW place)

FLAKES = [((k*137) % 600-30, (k*251) % 1100-150, 2+(k % 3), .6+(k % 5)*.15) for k in range(90)]


def snow(p, t, wind):
    for x0, y0, r, sp in FLAKES:
        y = (y0+t*90*sp) % 1100-150
        x = (x0+t*wind*sp*60+10*math.sin(t*2+y0)) % 600-30
        if t < 1.45:
            py = p.p((x, y))[1]*960/p.im.height
            if 90 < py < 175:
                continue
        p.ellipse((x-r, y-r, x+r, y+r), '#ffffff', a=.85)


def wind_now(t):
    if t < T_GUST+.4:
        return 2.5 if t >= T_GUST-.1 else .6
    if T_TURN <= t < T_SLIDE:
        return -1.5
    return .6


def street(p, t):
    p.rect((-20, -400, 560, GROUND), '#1a2340')
    for k in range(20):
        x, y = (k*89) % 540, 60+(k*41) % 260
        p.ellipse((x-1.2, y-1.2, x+1.2, y+1.2), '#ffffff', a=.6)
    for i, (x0, w, h, c) in enumerate(((-20, 130, 300, '#3e2f5b'), (100, 160, 470, '#2e4a62'), (430, 140, 320, '#4a3b2a'))):
        y0 = GROUND-h
        p.rect((x0, y0, x0+w, GROUND), c, stroke=INK, width=1.5)
        p.poly([(x0-8, y0+4), (x0+w+8, y0+4), (x0+w, y0-14), (x0, y0-14)], '#f5f5f5', stroke='#cfd8dc', width=1)
        for wy in (range(int(y0)+30, GROUND-60, 60) if i != 1 else ()):                     # (plain wall behind Stick)
            for wx in range(int(x0)+18, int(x0+w)-20, 42):
                p.rect((wx, wy, wx+20, wy+26), '#ffd54f', a=.8)
                p.line([(wx+10, wy), (wx+10, wy+26)], c, 2)
    # the awning above Stick, with its load of snow
    ax0, ax1, ay = 120, 260, 404
    if t < 1.4:                                                                             # (kept out of the hook)
        ax0 = ax1 = None
    if ax0 is None:
        pass
    else:
      p.rect((ax0, ay, ax1, ay+14), '#c62828', stroke=INK, width=1.5)
      for k in range(8):
        p.rect((ax0+k*20, ay, ax0+k*20+10, ay+14), '#ffffff', a=.7)
      if t < T_SLIDE:
        p.ellipse((ax0-6, ay-26, ax1+6, ay+6), '#fafafa', stroke='#cfd8dc', width=1.5)
    # street lamp
    p.line([(470, GROUND), (470, 360)], '#37474f', 6)
    p.line([(470, 360), (430, 360)], '#37474f', 5)
    p.glow(430, 372, 90, '#ffe082', .35)
    p.poly([(418, 362), (442, 362), (436, 380), (424, 380)], '#ffe082', stroke=INK, width=1)
    # snow ground
    p.rect((-20, GROUND-6, 560, 980), '#eef3f8')
    p.ellipse((-40, GROUND-16, 200, GROUND+10), '#ffffff')
    p.ellipse((380, GROUND-14, 600, GROUND+10), '#ffffff')
    shell(p, 120, GROUND+20, 1.3)


def snow_dump(p, s, t):
    """The snow from the awning: falls on him, stays on his cap."""
    if t < T_SLIDE:
        return
    hx, hy = s['head']
    q = ease(clamp((t-T_SLIDE)/.2))
    if q < 1:
        y = mix(404, hy-40, q)
        p.ellipse((hx-60, y-20, hx+60, y+20), '#fafafa', stroke='#cfd8dc', width=1.5)
    elif t < T_LIT+.4:
        p.ellipse((hx-40, hy-70, hx+40, hy-34), '#fafafa', stroke='#cfd8dc', width=1.5)    # a snow hat on his cap
        p.ellipse((hx-26, hy-90, hx+22, hy-58), '#fafafa', stroke='#cfd8dc', width=1.5)


# ================================================================ camera & frames

CLOSE = (2.3, 272, 560)
CAM = [(COLD, (2.3, 272, 560)), (T_CUP, (2.3, 266, 550)), (T_TURN-.05, (2.3, 262, 540)), (T_TURN+.15, (1.9, 240, 560)),
       (T_SLIDE+.3, (1.9, 240, 560)), (T_LIT-.1, (2.0, 250, 540)), (T_LIT+.2, (1.8, 270, 540)),
       (T_DROP+.1, (1.8, 300, 620)), (T_FUSES-.05, (2.2, 320, 660)), (T_FUSES+.3, (1.9, 300, 660)),
       (T_FREEZE, (1.75, 256, 640)), (T_UNFREEZE, (1.8, 256, 640)), (T_UNFREEZE+.3, (1.7, 260, 620)), (DURATION, (1.75, 260, 620))]


def camera(t):
    if t < COLD:
        z0 = CLOSE[0]*(1+.03*math.sin(math.pi*clamp((t-.3)/.2)))
        return z0, (CLOSE[1], CLOSE[2])
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 5.), (T_GUST, 2.5), (T_FLAKE, 4.), (T_SLIDE+.05, 12.), (T_LIT, 5.), (T_FUSES, 9.))


def frame(t, width=1080):
    st = ft(t)
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, st, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    street(p, st)
    box(p, st)
    p.ellipse((s['hip'][0]-40, GROUND-8, s['hip'][0]+40, GROUND+6), '#b0bec5', a=.5)
    draw_actor(im, s, z, off, halo=(40, 50, 90), strength=.8)
    lighter(p, s, st)
    sparkler(p, s, st)
    snow_dump(p, s, st)
    if T_FLAKE-.25 <= st < T_FLAKE:                                                        # the one snowflake
        tx, ty = tip(s, st)
        q = (st-(T_FLAKE-.25))/.25
        x, y = tx+10-10*q, ty-80+80*q
        for k in range(6):                                                                  # a big snowflake crystal
            a = k*math.pi/3+t*2
            p.line([(x, y), (x+16*math.cos(a), y+16*math.sin(a))], '#ffffff', 3)
            p.line([(x+9*math.cos(a), y+9*math.sin(a)), (x+9*math.cos(a)+5*math.cos(a+1), y+9*math.sin(a)+5*math.sin(a+1))], '#ffffff', 2)
        p.ellipse((x-4, y-4, x+4, y+4), '#e3f2fd', stroke='#90caf9', width=1)
    falling_spark(p, s, st)
    snow(p, st, wind_now(st))
    impact(im, tip(s, .15), st, .15, z, off, size=16, color=(255, 216, 77))
    impact(im, tip(s, T_FLAKE), st, T_FLAKE, z, off, size=40, color=(144, 202, 249))
    impact(im, (s['head'][0], s['head'][1]-40), st, T_SLIDE+.05, z, off, size=40, color=(255, 255, 255))
    impact(im, tip(s, T_LIT), st, T_LIT, z, off, size=34)
    impact(im, ((BOX[0]+BOX[1])/2, BOXY-60), st, T_FUSES, z, off, size=40, color=(255, 122, 69))
    if T_GUST-.05 <= st < T_GUST+.35:                                                        # the gust: thick white swooshes
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        sc = im.width/1080
        q = (st-(T_GUST-.05))/.4
        for k in range(4):
            y = (380+k*90)*sc
            x1 = (1180-1400*q-k*60)*sc
            d.arc((x1, y-60*sc, x1+520*sc, y+60*sc), 200, 340, fill=(255, 255, 255), width=round(22*sc))
    if T_FREEZE <= t < T_UNFREEZE:                                                         # freeze frame: dim + border
        q = clamp((t-T_FREEZE)/.15)
        dim = Image.new('RGB', im.size, '#0b0f1c')
        im.paste(Image.blend(im, dim, .35*q))
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=1.4, hit=.05, lines=[(124, 56, [("IT WON'T ", WHITE), ('LIGHT.', GOLD)], 0)]),
    dict(start=T_LIT+.05, end=T_DROP, hit=T_LIT+.1, lines=[(124, 60, [('FINALLY!', GOLD)], 0)]),
    dict(start=T_FREEZE+.05, end=T_UNFREEZE, hit=T_FREEZE+.1, lines=[(150, 66, [('PART 2', GOLD)], 0),
                                                                    (230, 50, [('TOMORROW', WHITE)], .08)]),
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


def flick():
    return click_metal(.03, 2200)+fade(bp(noise(.06), 2000, 6000)*.4, .002, .03)[:int(.03*S.SR)]


def gust(d):
    t = tt(d)
    return fade(bp(noise(d), 200, 1200)*(.4+.6*np.sin(np.pi*t/d)), .05, .1)


def sizzle(d):
    t = tt(d)
    return fade(bp(noise(d), 3000, 9000)*(.6+.3*np.sin(2*np.pi*13*t)), .03, .1)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 60, .6), 0.0, .55, 0, 'hook hit on frame 0', 'foley')
    add(fx, flick(), 0.0, .5, .3, 'lighter flick', 'foley')
    add(fx, voice(.4, 260, 300, vib=40), .05, .24, 0, 'Stick: furious grunt (wordless)', 'voice')
    add(fx, gust(.6), T_GUST-.1, .5, -.4, 'a gust of snowy wind blows the flame out', 'foley')
    for at in (T_CUP, T_CUP+.15):
        add(fx, flick(), at, .45, .3, None, 'foley')
    t = tt(.15)
    add(fx, fade(bp(noise(.15), 1500, 5000)*np.exp(-t*20), .002, .05), T_FLAKE, .4, .2, 'pfft: a snowflake kills the flame', 'foley')
    add(fx, voice(.5, 500, 380, vib=20), T_FLAKE+.1, .22, 0, 'Stick: whimper (wordless)', 'voice')
    add(fx, whoosh(.25, 400, 1600), T_TURN-.05, .3, 0, 'turns his back to the wind', 'foley')
    add(fx, gust(.5), T_TURN+.1, .35, .4, None, 'foley')
    add(fx, whoosh(.2, 300, 1200), T_SLIDE-.15, .3, 0, 'snow slides off the awning', 'foley')
    add(fx, thump(.35, 70, .7), T_SLIDE+.05, .8, 0, 'FLUMP: snow lands on him', 'foley')
    add(fx, flick(), T_LIT-.3, .45, .3, None, 'foley')
    add(fx, sizzle(T_DROP-T_LIT+.3), T_LIT, .45, .2, 'SSSS: the sparkler lights', 'foley')
    add(fx, voice(.35, 420, 640), T_LIT+.1, .24, 0, 'Stick: yes! (wordless)', 'voice')
    add(fx, bell_ring(1.0), T_LIT+.05, .2, .3, None, 'foley')
    t = tt(.35)
    t = tt(.6)
    add(fx, fade(np.sin(2*np.pi*(1800-1200*t/.6)*t)*.3, .005, .05), T_DROP, .4, .2, 'a spark falls in slow motion (whistle)', 'foley')
    add(fx, fade(bp(noise(.2), 2000, 7000)*.5, .005, .08), T_FUSES-.05, .45, .3, 'tss: the spark lands in the box', 'foley')
    add(fx, sizzle(T_FREEZE-T_FUSES), T_FUSES, .6, .3, 'every fuse in the box starts hissing', 'foley')
    add(fx, sizzle(DURATION-T_UNFREEZE), T_UNFREEZE, .5, .3, 'the fuses are still hissing', 'foley')
    add(fx, voice(.4, 700, 950), T_FUSES+.1, .26, 0, 'Stick: panicked squeak (wordless)', 'voice')
    add(fx, thump(.5, 50, .9), T_FREEZE, .7, 0, 'FREEZE: PART 2 TOMORROW sting', 'foley')
    add(fx, bell_ring(1.4), T_FREEZE+.05, .3, 0, None, 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 350)*.035)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='winter wind and distant city', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/120
    t0, b = 0., 0
    while t0 < T_FREEZE-.05:                                                               # music-box winter plucks
        add(mus, pluck(midi([76, 79, 83, 79, 74, 79][b % 6]+(2 if t0 > T_LIT else 0)), .3, 1.), t0, .15,
            .2*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64, 67)], T_UNFREEZE-T_FREEZE), T_FREEZE, .3, 0)
    add(mus, pad([midi(n) for n in (60, 64, 67)], DURATION-T_UNFREEZE), T_UNFREEZE, .18, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: music-box winter plucks, a cliffhanger chord on the '
                       'freeze', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261234)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
