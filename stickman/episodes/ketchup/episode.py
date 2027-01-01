"""Stick vs Everything #1 (owner 01.01 format): the KETCHUP bottle. Recipe "a fight with an object everyone knows".
NEW IN STICK'S WORLD (owner rule): a new place — a late-night DINER (booth, neon burger sign, chrome table).

Frame 0: Stick's whole, furious face right next to a giant upside-down ketchup bottle over his burger, smacking its
bottom — "JUST. ONE. DROP." Each attempt starts before the last one ends (mini-hooks at the seams): smack → shake →
squeeze (it bulges) → slam it on the table → he peers into the nozzle... SPLAT: the lot, in his face. He wipes,
stands the bottle up — it tips over by itself: pfft — ONE perfect drop lands on the burger. "PERFECT."
Signature ending: stage.cap_fix + stick_logo; "What should Stick fight next? 👇" on the last frame.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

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
KETCHUP = '#e8281e'
BRAND = ['#ffc531', '#ff7a45', '#e53935', '#40c4ff', '#69f0ae']
EP_NO = 1

COLD = 1.0
T_SMACK = (0.0, .33, .66)
T_SHAKE = (.92, 1.62)
T_SQUEEZE = (1.56, 2.3)
T_SLAM = (2.42, 2.76)
T_PEEK = 3.02              # peers into the nozzle
T_SPLAT = 3.55
T_WIPE = 4.05
T_SET = 4.6                # stands the bottle up on the table
T_TIP = 5.05               # it tips over by itself...
T_DROP = 5.3               # ...pfft: ONE drop on the burger
T_END = 6.8
DURATION = 8.0

H = (212, 676)
FEET = ((200, GROUND), (224, GROUND))
TABLE = (300, 580, 690)     # x0, x1, top y
BURGER = (320, 690)
BW, BL = 22, 44             # bottle half-width, half-length of the body
X_REST = 492               # where the shoved bottle stops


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

UP = (318, 458)            # far hand raised to smack
HIT = (318, 494)           # far hand on the bottle's bottom


def keys():
    k = []
    for at in T_SMACK:                                                                        # smack the bottom
        k.append((max(0., at-.14), KF(H, -88, (304, 590), UP, FEET, -6)))
        k.append((at, KF((214, 680), -84, (306, 596), HIT, FEET, 10)))
    k.append((T_SMACK[-1]+.14, KF(H, -88, (304, 590), UP, FEET, -4)))
    n = 0
    t = T_SHAKE[0]
    while t < T_SHAKE[1]:                                                                     # shake it like mad
        dy = -26 if n % 2 == 0 else 34
        k.append((t, KF((212, 678 if n % 2 else 672), -90, (306, 560+dy), (322, 500+dy), FEET, 8 if n % 2 else -8)))
        t += .09
        n += 1
    k += [(T_SQUEEZE[0]+.06, KF((214, 680), -86, (322, 546), (380, 546), FEET, 6)),           # SQUEEZE (bulges)
          (T_SQUEEZE[0]+.3, KF((216, 684), -84, (330, 546), (374, 546), FEET, 14)),
          (T_SQUEEZE[1]-.12, KF((216, 684), -84, (328, 546), (376, 546), FEET, 16))]
    for at in T_SLAM:                                                                          # slam it on the table
        k.append((at-.14, KF((208, 672), -94, (286, 470), (302, 470), FEET, -12)))
        k.append((at, KF((220, 686), -72, (300, 600), (316, 600), ((206, GROUND), (232, GROUND)), 12)))
    k += [(T_PEEK-.12, KF(H, -92, (320, 548), (330, 540), FEET, 0)),
          (T_PEEK+.1, KF((214, 678), -86, (330, 552), (336, 540), FEET, 8)),                  # peers into the nozzle
          (T_SPLAT-.05, KF((216, 680), -82, (328, 552), (334, 540), FEET, 12)),
          (T_SPLAT+.15, KF((196, 684), -108, (300, 470), (250, 520), ((184, GROUND), (210, GROUND)), -16)),  # SPLAT
          (T_WIPE-.15, KF(H, -96, (300, 560), (250, 580), FEET, 0)),
          (T_WIPE, KF(H, -92, (300, 580), (250, 540), FEET, 4)),                             # wipes his face
          (T_WIPE+.25, KF(H, -92, (300, 580), (240, 560), FEET, -4)),
          (T_SET-.1, KF((214, 680), -84, (400, 610), (250, 620), FEET, 6)),                  # stands it up
          (T_SET+.2, KF((218, 682), -80, (420, 620), (200, 640), FEET, 8)),                  # shoves it away
          (T_TIP, KF(H, -90, (236, 660), (200, 640), FEET, 0)),
          (T_DROP, KF(H, -88, (236, 660), (200, 640), FEET, 6)),
          (T_DROP+.5, KF(H, -90, (236, 664), (200, 640), FEET, 10)),                         # stares at it
          (T_DROP+.8, KF((212, 670), -92, (150, 540), (290, 540), FEET, -10)),               # 'SERIOUSLY?' arms up
          (T_DROP+1.15, KF((212, 672), -92, (156, 548), (284, 548), FEET, -6)),
          (T_END, KF(H, -90, (276, 630), (200, 640), FEET, 0)),
          (DURATION, KF(H, -90, (276, 632), (200, 642), FEET, 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'rage'), (T_SHAKE[0], 'rage'), (T_SQUEEZE[0]+.1, 'rage'), (T_SLAM[0], 'rage'), (T_PEEK, 'angry'),
        (T_SPLAT, 'shock'), (T_SPLAT+.3, 'disgust'), (T_SET, 'tired'), (T_DROP+.05, 'shock'), (T_DROP+.4, 'tired'), (T_DROP+.75, 'shock'), (T_DROP+1.2, 'tired')]
LOOK = [(0, (1, .3)), (T_PEEK, (1, 0)), (T_SPLAT, (0, 0)), (T_SET, (1, .5)), (T_DROP, (1, .6)), (T_END, (0, 0))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    for at in T_SMACK:
        s = squash(s, at, t, amount=.08)
    s = stretch(s, T_SQUEEZE[0]+.3, t, amount=.1)
    for at in T_SLAM:
        s = squash(s, at, t, amount=.12)
    s = stretch(s, T_SPLAT+.08, t, amount=.22)
    s = squash(s, T_DROP+.05, t, amount=.08)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ the bottle

def bottle_pose(t, s):
    """(cx, cy, angle, bulge). angle 0 = upright (nozzle up), pi = upside down."""
    hx, hy = s['hand']
    fx, fy = s['farhand']
    if t < T_SQUEEZE[0]:                                                                      # held upside down
        return hx+14, hy-52, math.pi, 1.
    if t < T_SQUEEZE[1]:                                                                      # squeezed between both hands
        q = (t-T_SQUEEZE[0])/(T_SQUEEZE[1]-T_SQUEEZE[0])
        return (hx+fx)/2, (hy+fy)/2-4, math.pi, 1+.75*math.sin(math.pi*min(1., q*1.4))*(1+.1*math.sin(t*60))
    if t < T_PEEK-.12:                                                                        # slammed (nozzle down)
        return (hx+fx)/2, (hy+fy)/2+10, math.pi, 1.
    if t < T_PEEK+.05:                                                                        # turning it round
        q = clamp((t-(T_PEEK-.12))/.17)
        return (hx+fx)/2+20*q, (hy+fy)/2, mix(math.pi, 1.5*math.pi, ease(q)), 1.
    if t < T_SPLAT+.15:                                                                       # nozzle at his eye
        return (hx+fx)/2+34, (hy+fy)/2, 1.5*math.pi, 1.
    if t < T_SET-.1:
        q = clamp((t-(T_SPLAT+.15))/.25)
        return hx+10, hy-30, mix(1.5*math.pi, 2*math.pi, ease(q)), 1.
    if t < T_TIP:                                                                             # set down... then SHOVED away
        q = clamp((t-(T_SET-.1))/.1)
        x = mix(hx+10, 400, q)
        u = clamp((t-(T_SET+.12))/(T_TIP-T_SET-.17))
        x = mix(x, X_REST, 1-(1-u)**2)
        wob = .12*math.sin(t*40)*clamp((t-(T_TIP-.15))/.05) if t > T_TIP-.15 else 0
        return x, mix(hy-30, TABLE[2]-BL, q), wob, 1.
    q = clamp((t-T_TIP)/.22)                                                                  # tips over by itself
    qq = q*q
    ang = mix(0., -math.pi/2, qq)
    # rotate round the bottom-left corner of the body
    px, py = X_REST-BW, TABLE[2]
    lx, ly = BW, -BL
    c, s_ = math.cos(ang), math.sin(ang)
    return px+lx*c-ly*s_, py+lx*s_+ly*c, ang, 1.


def _rot(cx, cy, a):
    c, s = math.cos(a), math.sin(a)
    return lambda x, y: (cx+x*c-y*s, cy+x*s+y*c)


def nozzle_tip(t, s):
    cx, cy, a, b = bottle_pose(t, s)
    return _rot(cx, cy, a)(0, -BL-36)


def draw_bottle(p, t, s):
    cx, cy, a, b = bottle_pose(t, s)
    P = _rot(cx, cy, a)
    w = BW*b
    bw = w+(b-1)*14
    body = [(-w+7, -BL), (w-7, -BL), (w, -BL+10), (bw, 0), (w, BL-8), (w-6, BL), (-w+6, BL), (-w, BL-8), (-bw, 0),
            (-w, -BL+10)]
    p.poly([P(x, y) for x, y in body], KETCHUP, stroke=INK, width=2)
    p.poly([P(x, y) for x, y in ((-w+3, -8), (w-3, -8), (w-3, 22), (-w+3, 22))], '#fff8e1', stroke=INK, width=1.2)  # label
    tx, ty = P(0, 7)
    p.ellipse((tx-8, ty-8, tx+8, ty+8), '#e53935', stroke=INK, width=1.2)                     # a tomato (no text)
    lx, ly = P(-2, -1)
    p.poly([(lx, ly), P(5, -3), P(2, 2)], '#43a047')
    p.poly([P(x, y) for x, y in ((-w+6, -30), (-w+11, -30), (-w+11, 30), (-w+6, 30))], '#ff8a80', a=.7)    # shine
    p.poly([P(x, y) for x, y in ((-15, -BL), (15, -BL), (15, -BL-18), (-15, -BL-18))], '#fafafa', stroke=INK, width=1.5)  # cap
    p.poly([P(x, y) for x, y in ((-6, -BL-18), (6, -BL-18), (2, -BL-36), (-2, -BL-36))], '#fafafa', stroke=INK, width=1.5)  # nozzle


def ketchup_splat(p, s, t):
    """The SPLAT: a jet from the nozzle, then a glossy ketchup mask; wiped into smears."""
    if t < T_SPLAT:
        return
    hx, hy = s['head']
    fx_ = hx+10
    if t < T_SPLAT+.12:                                                                       # the jet
        nx, ny = nozzle_tip(T_SPLAT, s)
        q = (t-T_SPLAT)/.12
        p.line([(nx, ny), (mix(nx, fx_, q), mix(ny, hy, q))], KETCHUP, 14)
    q = clamp((t-T_SPLAT)/.12)
    wiped = clamp((t-T_WIPE)/.3)
    if q > 0 and wiped < 1:                                                                  # the mask
        r = 28*q
        a_ = 1-wiped
        p.ellipse((fx_-r-4, hy-r+4, fx_+r, hy+r+6), KETCHUP, a=.95*a_)
        for k in range(5):
            ang = k*1.25
            rr = r*.95
            p.ellipse((fx_+rr*math.cos(ang)-9, hy+rr*math.sin(ang)-9, fx_+rr*math.cos(ang)+9, hy+rr*math.sin(ang)+9),
                      KETCHUP, a=.95*a_)
        for gx, gy, gw, gh in ((-14, -18, 14, 7), (8, -12, 9, 6), (-18, 6, 8, 5), (12, 10, 7, 5)):
            p.ellipse((fx_+gx, hy+gy, fx_+gx+gw, hy+gy+gh), '#ffffff', a=.75*a_)             # gloss: it's sauce
    if T_WIPE <= t < T_WIPE+.6:                                                              # sauce on the wiping hand
        ex, ey = s['farhand']
        a2 = 1-clamp((t-T_WIPE-.3)/.3)
        p.ellipse((ex-10, ey-7, ex+10, ey+7), KETCHUP, a=.9*a2)
        p.ellipse((ex-5, ey-4, ex, ey-1), '#ffffff', a=.7*a2)


def drop(p, t, s):
    """ONE drop: from the tipped bottle onto the burger."""
    if t < T_DROP:
        return
    nx, ny = nozzle_tip(T_DROP, s)
    bx, by = BURGER[0], BURGER[1]-46
    q = clamp((t-T_DROP)/.22)
    x = mix(nx, bx, q)
    y = mix(ny, by, q)-30*math.sin(math.pi*q)
    r = 7 if q < 1 else 9
    p.ellipse((x-r, y-r*(1.3 if q < 1 else .6), x+r, y+r*(1 if q < 1 else .6)), KETCHUP, stroke=INK, width=1)
    if q >= 1:
        p.ellipse((x-3, y-3, x, y-1), '#ffffff', a=.8)


def burger(p, t):
    bx, by = BURGER
    p.ellipse((bx-64, by-10, bx+64, by+4), '#fafafa', stroke=INK, width=1.5)                  # plate
    p.ellipse((bx-44, by-22, bx+44, by-6), '#d4a056', stroke=INK, width=1.5)                  # bottom bun
    p.rect((bx-48, by-30, bx+48, by-20), '#6d4c41', stroke=INK, width=1.5, radius=5)          # patty
    p.poly([(bx-50, by-32), (bx-30, by-38), (bx-10, by-31), (bx+10, by-38), (bx+30, by-31), (bx+50, by-36),
            (bx+46, by-30), (bx-46, by-30)], '#7cb342', stroke=INK, width=1)                  # lettuce
    p.rect((bx-44, by-44, bx+44, by-34), '#ffca28', stroke=INK, width=1)                      # cheese
    p.poly([(bx-44, by-44), (bx+44, by-44)]+[(bx+44*math.cos(a_), by-44-22*math.sin(a_)) for a_ in
           np.linspace(0, math.pi, 14)], '#e0a050', stroke=INK, width=1.5)                    # top bun
    for k in range(5):
        sx = bx-24+k*12
        p.ellipse((sx-2, by-60+(k % 2)*5, sx+2, by-56+(k % 2)*5), '#fff8e1')


# ================================================================ NEW place: a late-night diner

def diner(p, t):
    p.rect((-20, -400, 560, GROUND), '#fff3e0')
    p.rect((-20, 560, 560, 600), '#26a69a')                                                  # teal stripe
    p.rect((-20, 596, 560, 604), '#cfd8dc')
    cx, cy = 472, 452                                                                         # neon burger sign (no text)
    glow = .55+.1*math.sin(t*9)
    p.glow(cx, cy, 90, '#ff4081', .35*glow)
    p.line([(cx+60*math.cos(a_), cy-6-40*math.sin(a_)) for a_ in np.linspace(0, math.pi, 16)]+[(cx-60, cy-6), (cx+60, cy-6)],
           '#ff80ab', 5)
    p.line([(cx-62, cy+8), (cx+62, cy+8)], '#69f0ae', 5)
    p.line([(cx-56, cy+24), (cx+56, cy+24), (cx+50, cy+36), (cx-50, cy+36), (cx-56, cy+24)], '#ff80ab', 5)
    p.rect((70, 600, 250, GROUND), '#c62828', stroke=INK, width=2, radius=10)                # red booth behind him
    for x in range(86, 250, 26):
        p.line([(x, 612), (x, GROUND-10)], '#8e0000', 2)
    x0, x1, ty = TABLE                                                                         # chrome-edged table
    p.rect((x0+110, ty, x0+130, GROUND), '#b0bec5', stroke=INK, width=1.5)
    p.rect((x0+70, GROUND-10, x0+170, GROUND), '#90a4ae', stroke=INK, width=1.5)
    p.rect((x0, ty, x1, ty+18), '#b2ebf2', stroke=INK, width=2)
    p.rect((x0, ty+14, x1, ty+20), '#cfd8dc', stroke=INK, width=1)
    for k in range(int((980-GROUND)/28)+2):                                                  # checkered floor
        for j in range(22):
            if (j+k) % 2 == 0:
                p.rect((-20+j*28, GROUND+k*28, 8+j*28, GROUND+28+k*28), '#263238')
    p.rect((-20, GROUND, 560, GROUND+3), INK)
    shell(p, 262, GROUND+22, 1.3)


# ================================================================ camera & frames

CLOSE = (2.5, 266, 604)
CAM = [(COLD, (2.5, 266, 604)), (T_SHAKE[1], (2.35, 272, 605)), (T_SLAM[0]-.1, (2.15, 275, 600)),
       (T_PEEK, (2.4, 285, 560)), (T_SPLAT, (2.3, 262, 565)), (T_SPLAT+.2, (2.0, 232, 590)), (T_SET, (1.95, 305, 610)),
       (T_SET+.3, (1.5, 352, 615)), (T_DROP+.05, (1.6, 340, 620)), (T_DROP+.3, (2.7, 352, 640)), (T_DROP+.62, (2.7, 352, 640)), (T_DROP+.85, (1.6, 305, 650)),
       (T_END, (1.55, 312, 668)), (DURATION, (1.58, 312, 668))]


def camera(t):
    if t < COLD:
        z0 = CLOSE[0]*(1+.05*math.sin(math.pi*clamp((t-.02)/.2)))
        return z0, (CLOSE[1], CLOSE[2])
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = tuple((at, 6.) for at in T_SMACK)+((T_SHAKE[0]+.2, 4.), (T_SLAM[0], 10.), (T_SLAM[1], 10.), (T_SPLAT, 14.),
                                             (T_DROP+.2, 3.))


EMOJI = []


def _emoji():
    if not EMOJI:
        f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
        im = Image.new('RGBA', (140, 140), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((0, 0), '\U0001F447', font=f, embedded_color=True)
        EMOJI.append(im.crop(im.getbbox()))
    return EMOJI[0]


def badge(im, t):
    """Small '#N' badge in frame 0 (owner: Stick vs Everything numbering)."""
    if t >= COLD:
        return
    k = im.width/540
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = round(20*k), round(22*k), round(86*k), round(62*k)
    d.rounded_rectangle((x0, y0, x1, y1), radius=round(10*k), fill=(255, 197, 49), outline=(35, 35, 43), width=max(1, round(2*k)))
    f = font(round(28*k))
    txt = '#%d' % EP_NO
    tw = d.textlength(txt, font=f)
    d.text(((x0+x1-tw)/2, y0+round(2*k)), txt, font=f, fill=(35, 35, 43))


def end_question(im, t):
    """'What should Stick fight next? 👇' on the final cap/logo frame."""
    if not T_END+.2 <= t < DURATION:
        return
    k = im.width/540
    a = clamp((t-(T_END+.2))/.12)
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(round(28*k))
    lines = [('What should Stick', (255, 255, 255)), ('fight next?', (255, 197, 49))]
    y = round(70*k)
    d.rounded_rectangle((round(60*k), y-round(10*k), im.width-round(60*k), y+round(118*k)), radius=round(18*k), fill=(20, 24, 40, 200))
    for txt, col in lines:
        tw = d.textlength(txt, font=f)
        x = (im.width-tw)/2
        for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)):
            d.text((x+ox*k, y+oy*k), txt, font=f, fill=(20, 20, 30, 255))
        d.text((x, y), txt, font=f, fill=col+(255,))
        y += round(36*k)
    e = _emoji()
    s_ = round(34*k)
    e = e.resize((s_, round(s_*e.height/e.width)), Image.Resampling.LANCZOS)
    layer.alpha_composite(e, (round((im.width-e.width)/2), y+round(4*k+4*k*math.sin(t*12))))
    if a < 1:
        layer.putalpha(layer.getchannel('A').point(lambda v: round(v*a)))
    im.paste(layer, (0, 0), layer)


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in SHAKES:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    diner(p, t)
    burger(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#000000', a=.25)
    behind = t >= T_SET-.1
    if behind:
        draw_bottle(p, t, s)
    draw_actor(im, s, z, off, halo=(200, 150, 100), strength=.5)
    if not behind:
        draw_bottle(p, t, s)
    drop(p, t, s)
    ketchup_splat(p, s, t)
    if T_SQUEEZE[0]+.05 <= t < T_SQUEEZE[1]:                                                  # strain lines
        cx, cy, a_, b = bottle_pose(t, s)
        for sgn in (1,):
            for k in range(3):
                y0 = cy-20+k*14
                p.line([(cx+sgn*(BW*b+10), y0), (cx+sgn*(BW*b+24), y0-4)], INK, 2.5)
    if T_SHAKE[0] <= t < T_SHAKE[1]:                                                          # shake blur lines
        cx, cy, a_, b = bottle_pose(t, s)
        for k in range(3):
            p.line([(cx+34, cy-50+k*34), (cx+34, cy-16+k*34)], INK, 3.5)
            p.line([(cx-36-k*6, cy-50+k*34), (cx-36-k*6, cy-16+k*34)], INK, 3.5)
    for at in T_SMACK:
        impact(im, (HIT[0]+6, HIT[1]+8), t, at-.07, z, off, size=22, color=(255, 197, 49))
    for at in T_SLAM:
        impact(im, (300, TABLE[2]-6), t, at, z, off, size=40, color=(255, 225, 77))
    hx, hy = s['head']
    impact(im, (hx+12, hy), t, T_SPLAT, z, off, size=46, color=(255, 236, 150))
    impact(im, (BURGER[0], BURGER[1]-54), t, T_DROP+.22, z, off, size=18, color=(255, 197, 49))
    speed_lines(im, t, T_SPLAT, T_SPLAT+.3, direction=-1)
    _draw_titles(im, t, CARDS)
    badge(im, t)
    end_question(im, t)
    return im


CARDS = [
    dict(start=-.3, end=1.9, hit=.05, lines=[(104, 46, [('JUST. ONE. ', WHITE), ('DROP.', GOLD)], 0)]),
    dict(start=T_DROP+.3, end=T_END-.05, hit=T_DROP+.35, lines=[(124, 60, [('PERFECT.', GOLD)], 0)]),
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


def squelch(d=.5):
    t = tt(d)
    return fade(bp(noise(d), 200, 1800)*np.exp(-t*5)+np.sin(2*np.pi*(140-60*t)*t)*np.exp(-t*8)*.6, .003, .15)


def pfft(d=.18, hi=3000):
    t = tt(d)
    return fade(bp(noise(d), 500, hi)*np.exp(-t*12), .003, .05)


def plip():
    t = tt(.15)
    return fade(np.sin(2*np.pi*(900+900*np.exp(-t*30))*t)*np.exp(-t*20)*.5, .002, .04)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 60, .6), 0.0, .95, 0, 'hook hit on frame 0', 'foley')
    for i, at in enumerate(T_SMACK):
        add(fx, thump(.12, 180, .5), at, .6, .2, 'smacks the bottle bottom' if i == 0 else None, 'foley')
    add(fx, voice(.6, 240, 300, vib=30), .05, .24, 0, 'Stick: angry grunt (wordless)', 'voice')
    t0, n = T_SHAKE[0], 0
    while t0 < T_SHAKE[1]:
        add(fx, pfft(.07, 6000), t0, .3, .3*(1 if n % 2 else -1), 'shake rattle' if n == 0 else None, 'foley')
        t0 += .09
        n += 1
    add(fx, voice(.5, 200, 260, vib=50, lo=120, hi=1500), T_SQUEEZE[0]+.1, .24, 0, 'Stick: strain (wordless)', 'voice')
    add(fx, pfft(.25, 1500), T_SQUEEZE[1]-.2, .35, .2, 'squeeze: just air', 'foley')
    for i, at in enumerate(T_SLAM):
        add(fx, clunk(.15, 200), at, .75, .2, 'SLAM on the table' if i == 0 else None, 'foley')
    t = tt(.35)
    add(fx, fade(np.sin(2*np.pi*(180+40*np.sin(2*np.pi*9*t))*t)*.25, .02, .1), T_PEEK+.15, .3, 0,
        'a tiny gurgle inside', 'foley')
    add(fx, squelch(.6), T_SPLAT, .9, 0, 'SPLAT: ketchup in his face', 'foley')
    add(fx, voice(.3, 700, 500), T_SPLAT+.12, .22, 0, 'Stick: muffled yelp (wordless)', 'voice')
    add(fx, squelch(.3), T_WIPE, .3, 0, 'wipe', 'foley')
    add(fx, clunk(.1, 300), T_SET, .4, .3, 'sets the bottle down', 'foley')
    add(fx, voice(.45, 300, 240), T_SET+.05, .3, 0, 'Stick: grumpy huff (wordless)', 'voice')
    add(fx, whoosh(.25, 400, 1800), T_SET+.15, .35, .3, 'shoves it away: it slides', 'foley')
    add(fx, voice(.4, 500, 700), T_DROP+.75, .34, 0, 'Stick: seriously?! (wordless)', 'voice')
    add(fx, clunk(.12, 240), T_TIP+.22, .45, .3, 'it tips over', 'foley')
    add(fx, pfft(.15, 2500), T_DROP, .4, .2, 'pfft', 'foley')
    add(fx, plip(), T_DROP+.22, .5, .1, 'ONE drop lands on the burger', 'foley')
    add(fx, voice(.6, 330, 250), T_DROP+.5, .3, 0, 'Stick: flat sigh (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, 1.7, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    env = np.ones(S.N)
    env[int(T_PEEK*S.SR):int(T_SPLAT*S.SR)] = .15                                            # the quiet before the SPLAT
    amb += (lp(S.RNG.normal(size=S.N), 400)*.03*env)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='late-night diner hum, neon buzz', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/124
    t0, b = 0., 0
    while t0 < T_PEEK-.05:                                                                    # frantic plucks, rising
        add(mus, pluck(midi([62, 65, 69, 65][b % 4]+(b//6)*2), .25, 1.), t0, .32, .2*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    add(mus, pad([midi(n) for n in (50, 53, 57)], T_SET-T_SPLAT), T_SPLAT+.1, .3, 0)
    t0, b = T_DROP+.3, 0
    while t0 < DURATION-.3:                                                                   # cheeky plucks
        add(mus, pluck(midi([74, 69, 74, 78][b % 4]), .25, 1.), t0, .26, .3*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: frantic rising plucks, a soggy chord after the splat, '
                       'cheeky plucks after the perfect drop', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20270103)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, music_gain=1.6, target=-15.0)
