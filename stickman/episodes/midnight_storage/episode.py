"""Hero video, New Year's Eve (owner 30.12): "STORAGE FULL?!" at midnight.

Frame 0 (rule 3a): Stick's whole face in panic next to his big phone — a red, full storage bar and a "!" —
with midnight fireworks blazing behind. He swipes photos away like mad (cat, pizza, blurry selfie...), the bar
drains to green, he hits REC... the last firework fizzles into smoke. He pockets the phone — and the GRAND FINALE
explodes. He yanks the phone back up: empty battery, black screen. Biscuit watched the whole show in bliss.
BISCUIT WON AGAIN. Signature ending: stage.cap_fix + stick_logo, then Biscuit winks.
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
T_SWIPES = (1.15, 1.5, 1.85, 2.2, 2.55)
T_REC = 3.0
T_FIZZLE = 3.35
T_POCKET = 4.1
T_FINALE = 4.7
T_DOGCUT = (5.05, 5.6)                  # reaction cut: Biscuit in bliss at the finale's peak
T_GRAB = 5.75
T_DEAD = 6.45
T_WON = 7.15
T_END = 8.6
T_BWINK = 9.35
DURATION = 10.2

H = (234, 672)
FEET = ((222, GROUND), (246, GROUND))
DOG = (398, GROUND)


def KF(hip, torso, hand, far, feet=FEET, head=0):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, 1)


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -92, (316, 590), (190, 600), FEET, 8)),                               # phone up by his face
         (.22, KF((234, 662), -90, (318, 578), (186, 590), ((222, GROUND-8), (246, GROUND-8)), 12)),
         (COLD-.05, KF(H, -92, (316, 586), (190, 600), FEET, 8))]
    for i, at in enumerate(T_SWIPES):                                                    # swipe, swipe, swipe
        k.append((at-.12, KF(H, -90, (314, 540), (300, 560), FEET, 2)))
        k.append((at, KF(H, -92, (314, 540), (230, 548), FEET, -4 if i % 2 else 4)))
    k += [(T_REC-.15, KF(H, -88, (314, 520), (290, 540), FEET, 0)),
          (T_REC, KF(H, -86, (324, 470), (300, 480), FEET, -10)),                        # REC, phone high
          (T_FIZZLE+.3, KF(H, -88, (324, 474), (300, 484), FEET, -8)),
          (T_POCKET-.35, KF((234, 680), -96, (314, 520), (200, 620), FEET, 10)),          # sigh
          (T_POCKET, KF((234, 682), -98, (258, 660), (196, 650), FEET, 14)),              # pockets it
          (T_FINALE, KF((234, 682), -98, (260, 662), (196, 652), FEET, 10)),
          (T_FINALE+.15, KF((234, 660), -86, (264, 600), (180, 600), ((222, GROUND-10), (246, GROUND-10)), -14)),
          (T_GRAB, KF(H, -86, (326, 470), (300, 480), FEET, -10)),                       # phone back up!
          (T_DEAD, KF(H, -88, (322, 480), (298, 490), FEET, -6)),
          (T_DEAD+.4, KF((234, 690), -104, (284, 680), (210, 640), FEET, 16)),            # slump, phone hangs low
          (T_WON, KF((234, 690), -104, (282, 684), (210, 642), FEET, 16)),
          (T_END, KF(H, -90, (294, 640), (200, 650), FEET, 0)),
          (DURATION, KF(H, -90, (294, 642), (200, 652), FEET, 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (.45, 'panic'), (COLD+.05, 'determined'), (T_SWIPES[3], 'rage'), (T_REC, 'grin'), (T_FIZZLE+.1, 'shock'),
        (T_FIZZLE+.5, 'tired'), (T_FINALE, 'shock'), (T_GRAB+.1, 'determined'), (T_DEAD, 'shock'), (T_DEAD+.3, 'cry')]
LOOK = [(0, (0, 0)), (.5, (1, -.2)), (COLD, (1, .2)), (T_REC, (1, -.8)), (T_POCKET, (0, .6)), (T_FINALE, (1, -.8)), (T_DEAD, (1, .2)),
        (T_WON, (1, 0))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, .2, t, amount=.14)
    for at in T_SWIPES:
        s = squash(s, at, t, amount=.06)
    s = stretch(s, T_REC, t, amount=.1)
    s = squash(s, T_FIZZLE+.4, t, amount=.12)
    s = stretch(s, T_FINALE+.15, t, amount=.2)
    s = squash(s, T_DEAD+.35, t, amount=.14)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ fireworks & city

def burst(p, cx, cy, t0, t, col, R=80, n=16, life=1.3):
    if t0 < 0 and cx == 330:
        R, n, life = 88, 24, 1.8
    """One firework: a rising trail, then sparks flying out with gravity and fading."""
    if t < t0-.35 or t > t0+life:
        return
    if t < t0:                                                                           # the rocket trail
        q = (t-(t0-.35))/.35
        y = mix(cy+260, cy, ease(q))
        p.line([(cx, y), (cx, y+40)], '#fff3c4', 2.4, a=.8)
        return
    q = (t-t0)/life
    a = max(0., 1-q)**1.3
    if q < .12:
        p.glow(cx, cy, R*1.6, col, .7*(1-q/.12))
    if R >= 88 and q < .5:                                                                 # the hero bloom: white core
        p.glow(cx, cy, R*.9, '#ffffff', .5*(1-q*2))
        p.glow(cx, cy, R*1.3, '#ffd23f', .55*(1-q*2))
        p.glow(cx, cy, R*.6, '#fffbe6', .9*(1-q*2))
        p.glow(cx, cy, R*1.8, '#fff1b8', .4*(1-q*2))
    for j in range(n):
        ang = j*2*math.pi/n
        r = R*ease(clamp(q*1.6))
        x = cx+r*math.cos(ang)
        y = cy+r*math.sin(ang)+60*q*q
        x2 = cx+r*.72*math.cos(ang)
        y2 = cy+r*.72*math.sin(ang)+60*q*q
        p.line([(x2, y2), (x, y)], col, 3, a=a)
        if q > .3 and j % 2:
            p.ellipse((x-2.5, y-2.5, x+2.5, y+2.5), '#ffffff', a=a)


SHOW = [(-.6, 330, 486, 0), (-.5, 170, 400, 2), (-.15, 380, 380, 1), (.3, 260, 330, 2), (.7, 120, 300, 3), (1.1, 420, 280, 4),
        (1.6, 300, 200, 0), (2.05, 160, 150, 1)]
FINALE = [(T_FINALE, 270, 200, 0, 120), (T_FINALE+.12, 120, 150, 2, 100), (T_FINALE+.2, 430, 160, 3, 100),
          (T_FINALE+.35, 200, 300, 4, 90), (T_FINALE+.45, 360, 300, 1, 90), (T_FINALE+.6, 270, 110, 2, 110),
          (T_FINALE+.8, 110, 260, 0, 80), (T_FINALE+.9, 440, 250, 4, 80), (T_FINALE+1.1, 280, 210, 3, 120)]


def sky(p, t):
    bright = 0.
    for t0, *_ in SHOW:
        if t0 <= t < t0+.25:
            bright = max(bright, 1-(t-t0)/.25)
    for t0, *_ in FINALE:
        if t0 <= t < t0+.3:
            bright = max(bright, 1-(t-t0)/.3)
    top = (int(mix(16, 60, bright*.5)), int(mix(20, 50, bright*.5)), int(mix(56, 110, bright*.5)))
    p.rect((-20, -400, 560, GROUND), '#%02x%02x%02x' % top)
    for k in range(26):
        x, y = (k*97) % 540, 40+(k*53) % 380
        tw = .5+.5*math.sin(t*3+k)
        p.ellipse((x-1.5, y-1.5, x+1.5, y+1.5), '#ffffff', a=.4+.5*tw)
    p.ellipse((440, 60, 500, 120), '#fff8e1', a=.9)                                       # moon
    for t0, x, y, c in SHOW:
        burst(p, x, y, t0, t, BRAND[c], R=78)
    if T_FIZZLE <= t < T_FIZZLE+1.4:                                                       # the sad fizzle + smoke
        q = (t-T_FIZZLE)/1.4
        if q < .25:
            for j in range(5):
                ang = j*1.26
                p.line([(300, 300), (300+16*math.cos(ang)*q*4, 300+16*math.sin(ang)*q*4)], '#bdbdbd', 2)
        for j in range(4):
            r = 18+40*q+j*6
            p.ellipse((280+j*12-r, 290-30*q-r*.6, 280+j*12+r, 290-30*q+r*.6), '#9e9e9e', a=.35*(1-q))
    for t0, x, y, c, R in FINALE:
        burst(p, x, y, t0, t, BRAND[c], R=R, n=20, life=1.6)
    for i, (x0, w, h) in enumerate(((-20, 90, 210), (70, 70, 150), (140, 100, 250), (240, 80, 180), (320, 110, 230),
                                    (430, 120, 170))):                                     # skyline
        y0 = 720-h
        p.rect((x0, y0, x0+w, 760), '#151a33')
        for wy in range(int(y0)+14, 740, 26):
            for wx in range(int(x0)+10, int(x0+w)-10, 22):
                if (wx*7+wy*3+i) % 5 < 2:
                    p.rect((wx, wy, wx+8, wy+12), '#ffd54f', a=.4)
    p.rect((-20, 760, 560, GROUND), '#2b2f4a')                                             # balcony wall
    p.rect((-20, 700, 560, 708), '#cfd8dc', stroke=INK, width=1)                           # rail
    for x in range(-10, 560, 34):
        p.line([(x, 708), (x, 760)], '#b0bec5', 3)
    p.rect((-20, GROUND, 560, 980), '#37474f')
    shell(p, 120, GROUND+22, 1.3)


# ================================================================ the phone

def phone_state(t):
    if t < T_SWIPES[0]-.02:
        return 'full', 1.
    if t < T_SWIPES[-1]+.12:
        n = sum(1 for at in T_SWIPES if t >= at)
        return 'deleting', 1-n*.17
    if t < T_REC:
        return 'clean', 1.
    if t < T_POCKET:
        return 'rec', 0.
    if t < T_GRAB+.05:
        return 'pocket', 0.
    if t < T_DEAD:
        return 'battery', 0.
    return 'off', 0.


def phone(p, s, t):
    st, lvl = phone_state(t)
    if st == 'pocket' or t >= T_END-.2 or T_DOGCUT[0] <= t < T_DOGCUT[1]:
        return
    hx, hy = s['hand']
    big = 1+.25*(1-ease(clamp((t-1.1)/.4)))
    w, h = 64*big, 112*big
    x0, y0 = hx-w/2+6, hy-h+16
    p.rect((x0, y0, x0+w, y0+h), '#212121', stroke=INK, width=2, radius=10)
    sx0, sy0, sx1, sy1 = x0+5, y0+9, x0+w-5, y0+h-9
    if st == 'off':
        p.rect((sx0, sy0, sx1, sy1), '#050505', radius=6)
        return
    if t < .45:                                                                        # red alarm glow on the error beep
        p.glow((x0+x0+w)/2, (y0+y0+h)/2, 90*big, '#e53935', .75*(1-t/.45))
    p.rect((sx0, sy0, sx1, sy1), '#f5f5f5' if st in ('full', 'deleting', 'clean') else '#1e2a4a', radius=6)
    cx = (sx0+sx1)/2
    if st == 'clean':                                                                       # all clear: green + check
        p.rect((sx0+6, sy0+18, sx1-6, sy0+34), '#69f0ae', stroke=INK, width=1, radius=5)
        p.ellipse((cx-18, sy0+48, cx+18, sy0+84), '#2e7d32')
        p.line([(cx-9, sy0+66), (cx-2, sy0+74), (cx+10, sy0+57)], '#ffffff', 4)
    if st in ('full', 'deleting'):                                                          # storage bar + "!"
        col = '#e53935' if lvl > .6 else ('#ffc531' if lvl > .3 else '#69f0ae')
        bw = sx1-sx0-12
        p.rect((sx0+6, sy0+18, sx1-6, sy0+34), '#b0bec5', radius=5)
        p.rect((sx0+6, sy0+18, sx0+6+bw*max(.05, lvl), sy0+34), col, radius=5)
        if st == 'full':                                                                 # the bar bursts out of the phone
            p.rect((sx1-10, sy0+19, x0+w+22, sy0+33), col, stroke=INK, width=1, radius=4)
            for k in range(3):
                p.line([(x0+w+24, sy0+26), (x0+w+34+k*3, sy0+14+k*12)], '#ffc531', 2.2)
        if st == 'full' or lvl > .6:
            r = 15*big
            pulse = 1+.15*math.sin(t*14)
            p.ellipse((cx-r*pulse, sy0+62-r*pulse, cx+r*pulse, sy0+62+r*pulse), '#e53935', stroke=WHITE, width=2)
            p.d.text(p.p((cx, sy0+62)), '!', font=font(max(1, round(22*big*p.scale*p.zoom))), anchor='mm',
                     fill=(255, 255, 255))
        else:
            for k in range(3):                                                             # thumbnails left
                p.rect((sx0+6+k*16, sy0+50, sx0+18+k*16, sy0+64), '#90a4ae', radius=2)
    if st == 'full':                                                                     # photos spill out of the phone
        for k, kind in enumerate(('cat', 'pizza', 'selfie')):
            photo(p, kind, x0+w-10+k*7, y0+70+k*24+3*math.sin(t*9+k), .2+.16*k, .6)
    elif st == 'rec':
        on = (t*3) % 1 < .6
        r = 10
        p.ellipse((cx-r-2, sy1-16-r-2, cx+r+2, sy1-16+r+2), '#ffffff')
        p.ellipse((cx-r, sy1-16-r, cx+r, sy1-16+r), '#e53935' if on else '#b71c1c')
        p.rect((sx0+4, sy0+6, sx1-4, sy0+56), '#0d1330', radius=4)                         # viewfinder: the sky
        if t < T_FIZZLE+.15:
            for j in range(8):
                a = j*math.pi/4
                p.line([(cx+5*math.cos(a), sy0+30+5*math.sin(a)), (cx+15*math.cos(a), sy0+30+15*math.sin(a))], '#ffc531', 2)
        else:
            q = clamp((t-T_FIZZLE-.15)/.8)
            for j in range(3):
                r = 7+10*q+j*3
                p.ellipse((cx-14+j*10-r*.5, sy0+34-8*q-r*.4, cx-14+j*10+r*.5, sy0+34-8*q+r*.4), '#9e9e9e', a=.7*(1-q*.5))
    elif st == 'battery':
        flick = (t*8) % 1 < .55
        col = '#e53935' if flick else '#7f0000'
        p.rect((sx0, sy0, sx1, sy1), '#000000', radius=6)
        p.rect((cx-24, sy0+30, cx+20, sy0+58), '#000000', stroke=col, width=3.5, radius=4)
        p.rect((cx+20, sy0+38, cx+26, sy0+50), col)
        p.rect((cx-20, sy0+34, cx-15, sy0+54), col)
        if flick:
            p.glow(cx, sy0+44, 40, '#e53935', .5)


PHOTOS = ['cat', 'pizza', 'selfie', 'sunset', 'meme']


def photo(p, kind, x, y, ang, sc=1.):
    w, h = 46*sc, 56*sc
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(x+dx*ca-dy*sa, y+dx*sa+dy*ca) for dx, dy in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
    p.poly(pts, '#ffffff', stroke=INK, width=1.2)
    c = {'cat': '#ffb74d', 'pizza': '#ffca28', 'selfie': '#bcaaa4', 'sunset': '#ff7043', 'meme': '#90caf9'}[kind]
    def rp(dx, dy):
        return (x+dx*sc*ca-dy*sc*sa, y+dx*sc*sa+dy*sc*ca)
    if kind == 'pizza':                                                                    # a slice with pepperoni
        p.poly([rp(-15, -16), rp(15, -16), rp(0, 18)], '#ffca28', stroke='#a1887f', width=1.2)
        p.line([rp(-15, -16), rp(15, -16)], '#a1887f', 4)
        for dx, dy in ((-5, -8), (5, -6), (0, 4)):
            q = rp(dx, dy)
            p.ellipse((q[0]-3*sc, q[1]-3*sc, q[0]+3*sc, q[1]+3*sc), '#e53935')
        return
    if kind == 'selfie':                                                                   # tiny Stick with his red cap
        q = rp(0, 2)
        p.ellipse((q[0]-11*sc, q[1]-11*sc, q[0]+11*sc, q[1]+11*sc), '#fafafa', stroke=INK, width=1)
        c1 = rp(0, -8)
        p.ellipse((c1[0]-12*sc, c1[1]-7*sc, c1[0]+12*sc, c1[1]+5*sc), '#e53935')
        for dx in (-4, 4):
            e = rp(dx, 2)
            p.ellipse((e[0]-1.6*sc, e[1]-1.6*sc, e[0]+1.6*sc, e[1]+1.6*sc), INK)
        return
    p.ellipse((x-14*sc, y-16*sc, x+14*sc, y+12*sc), c)
    if kind == 'cat':
        p.poly([rp(-12, -10), rp(-8, -22), rp(-3, -12)], c)
        p.poly([rp(12, -10), rp(8, -22), rp(3, -12)], c)
        for dx in (-5, 5):
            e = rp(dx, -3)
            p.ellipse((e[0]-2*sc, e[1]-2*sc, e[0]+2*sc, e[1]+2*sc), INK)


def flying_photos(p, t):
    for i, at in enumerate(T_SWIPES):
        if not at-.02 <= t < at+.6:
            continue
        q = (t-at)/.6
        x = mix(300, -60, ease(q))
        y = mix(470, 380-40*i % 120, q)-120*q*(1-q)
        photo(p, PHOTOS[i], x, y, -q*4*(1 if i % 2 else -1), 1.1)


# ================================================================ camera & frames

CLOSE = (2.3, 292, 556)
CAM = [(COLD, (2.53, 292, 556)), (1.2, (2.53, 292, 556)), (1.55, (2.2, 276, 556)), (T_SWIPES[-1], (2.0, 276, 560)), (T_REC, (1.9, 290, 440)), (T_FIZZLE+.6, (1.9, 290, 440)),
       (T_POCKET, (1.7, 270, 560)), (T_FINALE, (1.7, 270, 560)), (T_FINALE+.25, (1.35, 280, 470)),
       (T_DOGCUT[1], (1.35, 280, 470)), (T_GRAB, (2.0, 300, 480)), (T_DEAD, (2.05, 300, 500)),
       (T_DEAD+.4, (1.7, 310, 620)),
       (T_WON-.1, (1.5, 316, 640)), (T_END, (1.6, 320, 640)), (T_BWINK-.7, (1.6, 320, 640)),
       (T_BWINK-.05, (2.4, 400, 736)), (DURATION, (2.5, 410, 744))]


def camera(t):
    if T_DOGCUT[0] <= t < T_DOGCUT[1]:                                                    # reaction cut on Biscuit
        q = (t-T_DOGCUT[0])/(T_DOGCUT[1]-T_DOGCUT[0])
        return 2.4+.15*q, (DOG[0]-10, DOG[1]-90)
    if t < COLD:
        z0 = CLOSE[0]*(1+.1*ease(clamp((t-.08)/.2)))                                 # push-in on the BOOM, held
        return z0, (CLOSE[1], CLOSE[2])
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 8.), (T_SWIPES[2], 3.), (T_FIZZLE, 3.), (T_FINALE, 12.), (T_FINALE+.6, 6.), (T_DEAD, 7.))


def dog_mood(t):
    if T_BWINK <= t < T_BWINK+.5:
        return 'wink'
    if T_FINALE <= t < T_WON:
        return 'bliss'
    if t >= T_WON:
        return 'smug'
    return 'happy'


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    sky(p, t)
    if t >= 1.8:
        draw_dog(p, DOG[0], DOG[1], t, mode='sit', look=-1, mood=dog_mood(t), scale=1.3)
        if T_FINALE <= t < T_WON+.5:                                                       # fireworks in his eyes
            for dx in (-44, -30):
                p.glow(DOG[0]+dx, DOG[1]-74, 12, BRAND[int(t*6) % 5], .8)
            for k in range(3):                                                             # little hearts
                ph = (t*1.2+k*.33) % 1
                hx, hy = DOG[0]-20+k*18, DOG[1]-100-60*ph
                hs = 6
                p.ellipse((hx-hs, hy-hs, hx, hy), '#e53935', a=1-ph)
                p.ellipse((hx, hy-hs, hx+hs, hy), '#e53935', a=1-ph)
                p.poly([(hx-hs, hy-hs/2), (hx+hs, hy-hs/2), (hx, hy+hs)], '#e53935', a=1-ph)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#263238', a=.4)
    draw_actor(im, s, z, off, halo=(40, 50, 100), strength=.8)
    phone(p, s, t)
    flying_photos(p, t)
    impact(im, (340, 500), t, .06, z, off, size=28, color=(255, 216, 77))
    impact(im, (300, 470), t, T_REC, z, off, size=26, color=(229, 57, 53))
    impact(im, (270, 220), t, T_FINALE, z, off, size=60, color=(255, 197, 49))
    impact(im, (310, 420), t, T_DEAD, z, off, size=30, color=(229, 57, 53))
    speed_lines(im, t, T_SWIPES[0]-.05, T_SWIPES[-1]+.2, direction=-1)
    speed_lines(im, t, T_GRAB-.15, T_GRAB+.1, direction=1)
    if T_FINALE <= t < T_FINALE+.3:                                                       # the finale lights up the night
        from PIL import ImageChops
        k = 1-(t-T_FINALE)/.3
        im.paste(ImageChops.screen(im, Image.new('RGB', im.size, (int(150*k), int(110*k), int(40*k)))))
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(132, 60, [('STORAGE ', WHITE), ('FULL?!', GOLD)], 0)]),
    dict(start=T_WON, end=T_END-.05, hit=T_WON+.05, lines=[(132, 46, [('BISCUIT ', GOLD), ('WON AGAIN.', WHITE)], 0)]),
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


def boom(d=.9, lo=40):
    t = tt(d)
    body = np.sin(2*np.pi*(lo+40*np.exp(-t*8))*t)*np.exp(-t*5)
    crack = bp(noise(d), 800, 6000)*np.exp(-t*3)*.5
    return fade(body*.9+crack, .002, .2)


def crackle(d=1.):
    out = np.zeros(int(d*S.SR))
    rng = np.random.default_rng(9)
    for k in range(30):
        c = click_metal(.015, 1500+int(rng.integers(0, 4000)))
        i = int(rng.random()*(len(out)-len(c)))
        out[i:i+len(c)] += c*.5
    return fade(out, .01, .2)


def error_beep():
    t = tt(.22)
    return fade(np.sin(2*np.pi*(440-180*t/.22)*t)*.5, .005, .05)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, boom(), 0.0, .6, .3, 'firework BOOM on frame 0', 'foley')
    add(fx, error_beep(), .02, .5, .2, 'STORAGE FULL error beep', 'foley')
    add(fx, voice(.5, 600, 820, vib=30), .1, .26, 0, 'Stick: panicked yelp (wordless)', 'voice')
    for t0, x, y, c in SHOW:
        if 0 < t0 < DURATION:
            add(fx, boom(.7, 50), t0, .3, (x-270)/300, None, 'foley')
            add(fx, crackle(.8), t0+.1, .15, (x-270)/300, None, 'foley')
    for i, at in enumerate(T_SWIPES):
        add(fx, whoosh(.18, 900+i*250, 3500+i*300), at-.04, .6, -.3+i*.15, 'swipe %d: photo deleted' % (i+1), 'foley')
        add(fx, click_metal(.02, 2400), at, .25, -.2, None, 'foley')
    add(fx, voice(.3, 300, 240), T_SWIPES[3], .2, 0, 'Stick: frantic grunt (wordless)', 'voice')
    add(fx, click_metal(.04, 1600), T_REC, .5, .2, 'REC tap', 'foley')
    add(fx, voice(.3, 420, 600), T_REC+.05, .2, 0, 'Stick: yes! (wordless)', 'voice')
    t = tt(.5)
    add(fx, fade(np.sin(2*np.pi*(900-700*t/.5)*t)*.4, .01, .2), T_FIZZLE, .45, 0, 'the last firework fizzles (sad whistle)', 'foley')
    add(fx, voice(.6, 300, 220), T_POCKET-.3, .2, 0, 'Stick: long sigh (wordless)', 'voice')
    for i, (t0, x, y, c, R) in enumerate(FINALE):
        add(fx, boom(1.0, 38), t0, .7 if i == 0 else .4, (x-270)/300, 'GRAND FINALE booms' if i == 0 else None, 'foley')
    add(fx, crackle(1.6), T_FINALE+.2, .35, 0, 'finale crackle', 'foley')
    add(fx, voice(.3, 700, 900), T_FINALE+.1, .26, 0, 'Stick: gasp (wordless)', 'voice')
    add(fx, whoosh(.2, 600, 3000), T_GRAB-.12, .4, .2, 'yanks the phone up', 'foley')
    add(fx, error_beep(), T_GRAB+.15, .45, .2, 'battery beep-beep', 'foley')
    add(fx, error_beep(), T_GRAB+.45, .45, .2, None, 'foley')
    add(fx, thump(.2, 90, .5), T_DEAD, .55, .2, 'screen goes black', 'foley')
    add(fx, voice(.8, 420, 250, vib=25), T_DEAD+.3, .22, 0, 'Stick: whimper (wordless)', 'voice')
    add(fx, thump(.6, 60, .8), T_WON, .6, 0, 'BISCUIT WON AGAIN sting', 'foley')
    add(fx, bell_ring(1.2), T_WON+.05, .25, .3, None, 'foley')
    add(fx, voice(.35, 380, 300), T_WON+.7, .2, 0, 'Stick: sniffle (wordless)', 'voice')
    add(fx, boom(.8, 60), T_WON+.4, .18, .6, 'one last distant firework', 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    t = tt(.12)
    add(fx, fade(np.sin(2*np.pi*(700+500*np.exp(-t*30))*t)*.4, .005, .04), T_BWINK, .35, .3, 'Biscuit: smug yip on the wink', 'voice')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 400)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='night city crowd murmur', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/128
    chords = [(60, 64, 67), (65, 69, 72), (67, 71, 74), (60, 64, 67)]
    t0, b = 0., 0
    while t0 < T_FIZZLE-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .7, .5), t0, .22, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_FIZZLE-.05:
                add(mus, pluck(midi(c[idx]+12), .3, 1.), at, .12, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64)], T_FINALE-T_FIZZLE), T_FIZZLE+.1, .15, 0)
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], T_DEAD-T_FINALE), T_FINALE, .32, 0)
    add(mus, pad([midi(n) for n in (55, 58, 62)], DURATION-T_DEAD), T_DEAD, .2, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: festive countdown plucks, a deflated chord on the '
                       'fizzle, a big bright chord on the finale, a sad minor chord when the phone dies', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261232)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
