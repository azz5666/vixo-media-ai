"""Притча (формат 22.12): «Just milk» — Little extras add up; buy what you came for.

Frame 0 (cold open): close-up at the register, the screen reads $347.82, the receipt pours onto the floor, Stick's
face drops — "JUST MILK?". Rewind, "1 HOUR EARLIER". Stick enters the supermarket with an empty cart and a note
"MILK" — "JUST MILK.". Walking the aisle he grabs one little extra after another (chips $4.29, cookies, soda, 2 FOR 1
cereal, candy, a teddy bear, a TV "DEAL!"); the running total climbs. He passes the milk cooler while staring up at a
DEALS banner. Checkout: beep-beep-beep, $347.82, the receipt reaches the floor. Home: he opens the fridge — empty —
and finds the note: he forgot the milk. Closing thought: "BUY WHAT YOU CAME FOR." Hidden shell: under the checkout
counter. Stick's voice: wordless sounds.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import Painter, clamp, ease, mix, font, WHITE, GOLD
from poses import point
from actor import UPPER, FORE
from performance import sample
from typography import draw_titles as _draw_titles
from stage import keyed, K, finish_state, draw_actor, shell, clamp_camera


FPS = 60
F = 1
GROUND = 816
INK = '#23232b'
RED = '#e53935'
GOLD_C = '#f4bd35'

COLD, REW = 1.3, .4
T_DAY1 = 1.7                    # store entrance
T_GO = 3.2                      # starts pushing the cart
T_AISLE_END = 10.6
T_CHECK = 10.8                  # checkout
T_SCAN0, T_SCAN1 = 10.95, 12.2
T_SHOCK = 12.25
T_HOME = 13.1
T_OPEN = 13.45
T_NOTE = 14.0
T_SLUMP = 14.7
T_MORAL = 15.2
DURATION = 16.4
S_SHOCK = 12.45                 # story moment shown in the cold open

HIP_S = 190                     # Stick's hip x in the aisle (the shelves scroll past)
SPEED = 160.                    # aisle scroll speed, world px/s
HANDLE = (250, 612)
GRAB_AT = (286, 492)            # where a shelf item meets the hand

# (grab time, label, price, colour, kind, w, h, cart slot (x, bottom y))
ITEMS = [
    (3.85, 'CHIPS', 4.29, '#fbc02d', 'bag', 34, 46, (292, 702)),
    (4.65, 'COOKIES', 3.99, '#42a5f5', 'box', 40, 34, (338, 702)),
    (5.45, 'SODA', 7.49, '#e53935', 'box', 52, 34, (388, 702)),
    (6.25, 'CEREAL', 9.98, '#fb8c00', 'box', 32, 52, (306, 660)),
    (7.05, 'CANDY', 6.49, '#ec407a', 'bag', 30, 36, (356, 666)),
    (7.85, 'TEDDY', 24.99, '#a1887f', 'bear', 46, 50, (398, 664)),
    (8.75, 'TV', 249.99, '#37474f', 'tv', 96, 66, (346, 618)),
]
STORE_TOTAL = sum(i[2] for i in ITEMS)          # 307.22
FINAL = 347.82
D_MILK = 1185.                                   # milk cooler position along the aisle
D_BANNER = 1520.


def scroll(t):
    return SPEED*(clamp(t, T_GO, T_AISLE_END)-T_GO)


def scene(t):
    if t < T_CHECK:
        return 'store'
    if t < T_HOME:
        return 'check'
    return 'home'


# ================================================================ poses

def KF(hip, torso, hand, far, feet, head=0):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, F)


def feet_at(x, t, walking):
    if not walking:
        return ((x-12, GROUND), (x+12, GROUND))
    s = 15*math.sin(2*math.pi*t/.5)
    return ((x-s, GROUND), (x+s, GROUND))


def grab_hand(t):
    """Near hand in the aisle: on the cart handle, or fetching an item."""
    hx, hy = HANDLE
    for g, *_r, slot in ITEMS:
        if g-.22 <= t < g+.42:
            pts = [(g-.22, (hx, hy)), (g, GRAB_AT), (g+.22, (slot[0]-8, slot[1]-70)), (g+.42, (hx, hy))]
            for (a, p0), (b, p1) in zip(pts, pts[1:]):
                if a <= t < b:
                    q = ease((t-a)/(b-a))
                    return (mix(p0[0], p1[0], q), mix(p0[1], p1[1], q))
    return HANDLE


def keys():
    k = []
    # cold-open time is covered by the rewind (story frames); still give the actor keys from 0
    k.append((0., KF((HIP_S, 672), -86, (232, 470), (HANDLE[0]-4, HANDLE[1]+4), feet_at(HIP_S, 0, False), -6)))
    k.append((T_DAY1, KF((HIP_S, 672), -86, (232, 470), (HANDLE[0]-4, HANDLE[1]+4), feet_at(HIP_S, 0, False), -6)))
    k.append((2.9, KF((HIP_S, 672), -86, (234, 474), (HANDLE[0]-4, HANDLE[1]+4), feet_at(HIP_S, 0, False), -2)))
    k.append((T_GO, KF((HIP_S, 672), -84, HANDLE, (HANDLE[0]-4, HANDLE[1]+4), feet_at(HIP_S, 0, False), 0)))
    t = T_GO+.1
    while t < T_AISLE_END:
        look_up = 9.55 <= t < 10.55
        k.append((round(t, 3), KF((HIP_S, 672+2*abs(math.sin(2*math.pi*t/.5))), -84, grab_hand(t),
                                  (HANDLE[0]-4, HANDLE[1]+4), feet_at(HIP_S, t, True), -14 if look_up else 0)))
        t += .05
    k.append((T_AISLE_END, KF((HIP_S, 672), -84, HANDLE, (HANDLE[0]-4, HANDLE[1]+4), feet_at(HIP_S, 0, False), 0)))
    # checkout: cut, so jump the pose instantly
    C = (226, 672)
    cfeet = feet_at(C[0], 0, False)
    k += [
        (T_CHECK-.001, KF((HIP_S, 672), -84, HANDLE, (HANDLE[0]-4, HANDLE[1]+4), feet_at(HIP_S, 0, False), 0)),
        (T_CHECK, KF(C, -90, (256, 640), (202, 650), cfeet, 0)),
        (11.3, KF(C, -88, (300, 604), (202, 650), cfeet, -4)),                    # card toward the reader
        (11.9, KF(C, -88, (302, 600), (204, 650), cfeet, -6)),
        (T_SHOCK, KF(C, -97, (166, 530), (264, 522), cfeet, 8)),                  # hands to the face
        (T_SHOCK+.2, KF(C, -99, (162, 524), (266, 514), cfeet, 10)),
        (T_HOME-.001, KF(C, -98, (164, 528), (265, 518), cfeet, 8)),
    ]
    Hm = (204, 672)
    hfeet = feet_at(Hm[0], 0, False)
    k += [
        (T_HOME, KF(Hm, -90, (232, 640), (180, 650), hfeet, 0)),
        (13.3, KF(Hm, -86, (300, 600), (180, 650), hfeet, 0)),                    # fridge handle
        (T_OPEN, KF(Hm, -86, (310, 602), (180, 650), hfeet, 0)),
        (13.7, KF(Hm, -82, (240, 640), (182, 650), hfeet, -8)),                   # looks in: empty
        (T_NOTE-.1, KF(Hm, -86, (226, 600), (182, 650), hfeet, -4)),
        (T_NOTE+.1, KF(Hm, -94, (246, 470), (182, 650), hfeet, 6)),               # the note: MILK
        (T_SLUMP, KF(Hm, -94, (248, 474), (184, 652), hfeet, 6)),
        (T_SLUMP+.35, KF((Hm[0], 678), -96, (222, 672), (186, 676), hfeet, 14)),   # slump
        (DURATION, KF((Hm[0], 678), -96, (222, 674), (186, 678), hfeet, 14)),
    ]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (T_DAY1, 'happy'), (3.75, 'grin'), (4.9, 'happy'), (5.4, 'grin'), (6.6, 'happy'),
        (7.8, 'grin'), (8.7, 'grin'), (9.3, 'happy'), (T_CHECK, 'neutral'), (11.6, 'sad'), (T_SHOCK, 'shock'),
        (T_HOME, 'tired'), (13.6, 'neutral'), (T_NOTE, 'shock'), (T_SLUMP, 'sad'), (T_MORAL, 'tired')]
LOOK = [(0, (1, .2)), (T_DAY1, (1, -.4)), (T_GO, (1, 0)), (3.7, (1, -.3)), (9.55, (1, -1)), (10.55, (1, 0)),
        (T_CHECK, (1, -.3)), (T_SHOCK, (1, -.5)), (T_HOME, (1, 0)), (13.6, (1, .3)), (T_NOTE, (1, -.6)),
        (T_SLUMP, (-1, .2)), (T_MORAL, (-1, 0))]


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), F)
    s['t'] = t if .25 < t < DURATION-.4 else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    return s


def state(t):
    return hero(t)


def rot_pts(pts, cx, cy, ang):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx+(x-cx)*ca-(y-cy)*sa, cy+(x-cx)*sa+(y-cy)*ca) for x, y in pts]


def world_text(p, xy, text, size, fill=(40, 40, 46, 255)):
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale*p.zoom))), anchor='mm', fill=fill)


def bump_(t, at, w):
    q = (t-at)/w
    return math.sin(math.pi*q) if 0 < q < 1 else 0.


def money(v):
    return '$%.2f' % v


def total(t):
    """Running total shown on the HUD and the register."""
    v = 0.
    for g, _l, price, *_r in ITEMS:
        if t >= g+.12:
            v += price
    if t >= T_SCAN0:
        q = clamp((t-T_SCAN0)/(T_SCAN1-T_SCAN0))
        v = mix(STORE_TOTAL, FINAL, q)
        v = FINAL if q >= 1 else v
    return v


# ================================================================ props

def item(p, kind, colour, label, x, yb, w, h, ang=0.):
    """Item standing on its bottom centre (x, yb)."""
    cx, cy = x, yb-h/2
    if kind == 'bag':
        pts = [(x-w/2, yb), (x-w/2+3, yb-h), (x+w/2-3, yb-h), (x+w/2, yb)]
        p.poly(rot_pts(pts, cx, cy, ang), colour, stroke='#7a5a10' if colour == '#fbc02d' else '#8a2048', width=1.2)
        p.line(rot_pts([(x-w/2+3, yb-h+4), (x+w/2-3, yb-h+4)], cx, cy, ang), '#ffffff', 1.5, .7)
    elif kind == 'bear':
        r = w*.32
        for dx in (-r*.8, r*.8):
            p.ellipse((x+dx-r*.45, yb-h-2, x+dx+r*.45, yb-h+r*.7), colour, stroke='#6d4c41', width=1)
        p.ellipse((x-r, yb-h+4, x+r, yb-h+4+2*r), colour, stroke='#6d4c41', width=1.2)
        p.ellipse((x-w/2+2, yb-h*.55, x+w/2-2, yb), colour, stroke='#6d4c41', width=1.2)
        p.ellipse((x-3, yb-h+4+r*.9, x+3, yb-h+4+r*.9+4), '#3e2723')
        for dx in (-r*.4, r*.4):
            p.ellipse((x+dx-2, yb-h+4+r*.5, x+dx+2, yb-h+4+r*.5+4), '#3e2723')
        p.ellipse((x-6, yb-h*.42, x+6, yb-h*.42+6), RED)
        return
    elif kind == 'tv':
        pts = [(x-w/2, yb), (x-w/2, yb-h), (x+w/2, yb-h), (x+w/2, yb)]
        p.poly(rot_pts(pts, cx, cy, ang), '#d7ccc8', stroke='#8d6e63', width=1.5)
        scr = [(x-w/2+8, yb-h+8), (x+w/2-8, yb-h+8), (x+w/2-8, yb-14), (x-w/2+8, yb-14)]
        p.poly(rot_pts(scr, cx, cy, ang), colour, stroke='#263238', width=1)
        p.line(rot_pts([(x-w/2+14, yb-h+14), (x-w/2+30, yb-h+14)], cx, cy, ang), '#90a4ae', 2)
        world_text(p, rot_pts([(x, yb-7)], cx, cy, ang)[0], 'TV', 9, (93, 64, 55, 255))
        return
    else:
        pts = [(x-w/2, yb), (x-w/2, yb-h), (x+w/2, yb-h), (x+w/2, yb)]
        p.poly(rot_pts(pts, cx, cy, ang), colour, stroke='#3a3a44', width=1.2)
    if w >= 30:
        tx, ty = rot_pts([(cx, cy)], cx, cy, ang)[0]
        world_text(p, (tx, ty), label, 7 if len(label) > 5 else 8, (255, 255, 255, 255))


def cart(p, x0=255, y0=610, flip=False):
    x1, y1 = x0+160, y0+92
    p.poly([(x0, y0), (x1, y0), (x1-12, y1), (x0+14, y1)], '#cfd8dc', a=.35)
    for k in range(0, 9):
        xx = mix(x0, x1, k/8)
        p.line([(xx, y0), (mix(x0+14, x1-12, k/8), y1)], '#90a4ae', 1.6)
    for yy in (y0, y0+30, y0+60, y1):
        q = (yy-y0)/(y1-y0)
        p.line([(mix(x0, x0+14, q), yy), (mix(x1, x1-12, q), yy)], '#78909c', 2)
    p.line([(x0+14, y1), (x0+20, GROUND-22), (x1-16, GROUND-22), (x1-12, y1)], '#78909c', 3)
    p.line([(x0, y0), (x0-8, y0-4)], '#78909c', 3)
    p.line([(x0-10, y0-8), (x0-10, y0+8)], RED, 6)                                  # red handle
    for wx in (x0+26, x1-24):
        p.ellipse((wx-9, GROUND-18, wx+9, GROUND), '#37474f')


def cart_front(p, x0=255, y0=610):
    x1, y1 = x0+160, y0+92
    for k in range(0, 9, 2):
        xx = mix(x0, x1, k/8)
        p.line([(xx, y0), (mix(x0+14, x1-12, k/8), y1)], '#90a4ae', 1.2, .8)
    p.line([(x0, y0), (x1, y0)], '#78909c', 2.4)


def note(p, x, y, ang=-8):
    pts = rot_pts([(x-26, y-18), (x+26, y-18), (x+26, y+18), (x-26, y+18)], x, y, ang)
    p.poly(pts, '#fffde7', stroke='#c9b458', width=1.2)
    world_text(p, (x, y+1), 'MILK', 13, (198, 40, 40, 255))


def shelf_unit(p, x):
    """One 180-px shelf unit at world x (left edge)."""
    p.rect((x, 380, x+180, GROUND-14), '#eceff1', stroke='#b0bec5', width=2)
    rng = np.random.default_rng(int(abs(x)//180)+7)
    pal = ['#ef5350', '#42a5f5', '#66bb6a', '#ffca28', '#ab47bc', '#ff7043', '#26c6da', '#8d6e63']
    for sy in (505, 620, 735):
        p.rect((x+4, sy, x+176, sy+8), '#90a4ae')
        xx = x+8
        while xx < x+168:
            w = int(rng.integers(16, 30))
            h = int(rng.integers(30, 60))
            if xx+w > x+172:
                break
            p.rect((xx, sy-h, xx+w, sy), pal[int(rng.integers(0, len(pal)))], stroke='#455a64', width=.8)
            xx += w+4
    for sy in (505, 620, 735):
        tx = x+150
        p.rect((tx, sy+1, tx+24, sy+9), '#fff59d')


def milk_cooler(p, x):
    p.rect((x, 360, x+170, GROUND-14), '#e3f2fd', stroke='#78909c', width=3)
    p.rect((x+6, 404, x+164, GROUND-24), '#bbdefb', stroke='#90a4ae', width=1.5)
    p.rect((x+20, 368, x+150, 402), '#1e88e5', radius=6)
    world_text(p, (x+85, 385), 'MILK', 22, (255, 255, 255, 255))
    for sy in (520, 640, 760):
        p.rect((x+10, sy, x+160, sy+6), '#90a4ae')
        for k in range(5):
            bx = x+18+k*29
            p.poly([(bx, sy), (bx, sy-40), (bx+6, sy-52), (bx+16, sy-52), (bx+22, sy-40), (bx+22, sy)], '#ffffff',
                   stroke='#90a4ae', width=1)
            p.rect((bx+2, sy-30, bx+20, sy-18), '#42a5f5')
    p.line([(x+85, 404), (x+85, GROUND-24)], '#90a4ae', 2)
    p.glow(x+85, 380, 60, '#e3f2fd', .5)


def store_back(p, t):
    sc = scroll(t)
    p.rect((-20, -400, 560, GROUND), '#9fb4c4')
    p.rect((-20, 250, 560, 300), '#b7c7d3')
    for k in range(-1, 6):
        lx = k*120-(sc*.4) % 120
        p.rect((lx+20, 262, lx+100, 270), '#ffffff')                                 # ceiling lights
    p.rect((-20, GROUND, 560, 980), '#e8e3d8')
    for k in range(-1, 14):
        fx = k*60-sc % 60
        p.line([(fx, GROUND), (fx-30, 980)], '#d6cfbf', 1.4)
    u0 = int((sc-200)//180)
    for u in range(u0, u0+6):
        x = u*180-sc
        dx = u*180
        if D_MILK-180 < dx < D_MILK+170:
            continue
        shelf_unit(p, x)
    milk_cooler(p, D_MILK-sc)
    # shelf items not yet grabbed
    for g, label, price, colour, kind, w, h, slot in ITEMS:
        if t < g-.02:
            x = GRAB_AT[0]+SPEED*(g-max(t, T_GO))
            if -80 < x < 640:
                if kind == 'tv':
                    p.rect((x-60, 505, x+60, 520), '#8d6e63')                         # pallet display
                    p.rect((x-40, 380, x+40, 420), '#ffeb3b', stroke=RED, width=3)
                    world_text(p, (x, 400), 'DEAL!', 18, (229, 57, 53, 255))
                yb = 505 if kind != 'tv' else 505
                item(p, kind, colour, label, x, yb, w, h)
                if kind != 'tv':
                    p.rect((x-14, 507, x+14, 517), '#fff59d')
                    world_text(p, (x, 512), money(price), 6, (60, 60, 60, 255))
    mx = 390-sc                                                                    # planted: MILK is at the back
    if -200 < mx < 700:
        p.rect((mx-52, 524, mx+52, 558), '#1e88e5', stroke='#ffffff', width=2, radius=6)
        world_text(p, (mx, 541), 'MILK ->', 17, (255, 255, 255, 255))
    bx = D_BANNER-sc
    if -200 < bx < 700:                                                            # hanging DEALS banner
        p.line([(bx-60, 250), (bx-60, 385)], '#78909c', 2)
        p.line([(bx+60, 250), (bx+60, 385)], '#78909c', 2)
        p.rect((bx-80, 385, bx+80, 437), RED, radius=6)
        world_text(p, (bx, 411), 'DEALS ->', 22, (255, 255, 255, 255))
    p.rect((-20, GROUND-14, 560, GROUND), '#cfd8dc')


def cart_items(p, t, s, x_off=0, y_off=0):
    for g, label, price, colour, kind, w, h, slot in ITEMS:
        if t < g-.02:
            continue
        sx, sy = slot[0]+x_off, slot[1]+y_off
        if t < g+.22 and scene(t) == 'store':
            hx, hy = s['hand']
            item(p, kind, colour, label, hx+4, hy+h*.5, w, h, 10*math.sin((t-g)*12))
        elif t < g+.34 and scene(t) == 'store':
            q = ease(clamp((t-g-.22)/.12))
            hx, hy = s['hand']
            item(p, kind, colour, label, mix(hx+4, sx, q), mix(hy+h*.5, sy, q), w, h)
        else:
            bounce = 6*bump_(t, g+.34, .18)
            item(p, kind, colour, label, sx, sy-bounce, w, h)


def price_pops(p, t):
    for g, label, price, *_r in ITEMS:
        a = t-(g+.12)
        if 0 <= a < .7:
            y = 482-40*ease(a/.7)
            world_text(p, (330, y), '+'+money(price), 16 if price < 100 else 22,
                       (229, 57, 53, round(255*(1-clamp((a-.45)/.25)))))


def hud(im, t):
    if not (T_DAY1+.15 <= t < T_CHECK):
        return
    p = Painter(im)
    v = total(t)
    hit = max([bump_(t, g+.12, .25) for g, *_r in ITEMS] + [0.])
    s = 1+.18*hit
    w, h = 150*s, 46*s
    p.rect((270-w/2, 196-h/2, 270+w/2, 196+h/2), '#ffffff', stroke=RED if v > 50 else '#43a047', width=3, radius=10)
    world_text(p, (270, 196), money(v), round(28*s), (229, 57, 53, 255) if v > 50 else (46, 125, 50, 255))


# ---------------------------------------------------------------- checkout

def receipt_len(t):
    return 0. if t < T_SCAN0+.1 else 640*ease(clamp((t-T_SCAN0-.1)/(S_SHOCK+.4-T_SCAN0-.1)))


def check_back(p, t):
    p.rect((-20, -400, 560, GROUND), '#8fa3b8')
    for x in range(-20, 560, 90):
        p.rect((x+10, 300, x+80, 340), '#a7b8c9')
    p.rect((-20, GROUND, 560, 980), '#e8e3d8')
    p.rect((300, 640, 560, GROUND), '#90a4ae', stroke='#607d8b', width=2)          # checkout counter
    p.rect((296, 628, 560, 644), '#37474f')
    p.rect((330, 560, 400, 628), '#546e7a', stroke='#37474f', width=2)            # register body
    p.rect((336, 612, 394, 618), '#263238')                                        # printer slot
    p.line([(300, 628), (300, 456)], '#607d8b', 6)                                 # screen post
    shell(p, 404, 834, 1.3)


def register_screen(p, t):
    x0, y0, x1, y1 = 238, 402, 342, 456
    p.rect((x0, y0, x1, y1), '#212121', stroke='#607d8b', width=3, radius=6)
    v = total(t) if t >= T_SCAN0 else STORE_TOTAL
    hot = t >= T_SCAN1
    world_text(p, ((x0+x1)/2, (y0+y1)/2+2), money(v), 21, (255, 82, 82, 255) if hot else (129, 255, 129, 255))
    if T_SCAN0+.3 <= t:
        world_text(p, ((x0+x1)/2, y1+12), '+ TAX + BAGS', 8, (255, 255, 255, 255))
    if hot and (t*6) % 1 < .5:
        p.line([(x0-3, y0-3), (x1+3, y0-3), (x1+3, y1+3), (x0-3, y1+3), (x0-3, y0-3)], RED, 3)


def receipt(p, t):
    L = receipt_len(t)
    if L <= 0:
        return
    x, y = 365, 616
    pts = [(x, y)]
    seg = min(L, 190)
    pts.append((x+4*math.sin(t*9), y+seg))
    rest = L-seg
    if rest > 0:
        pts.append((x-20, GROUND-2))
        pts.append((x-20-rest, GROUND+4+6*math.sin(rest/30)))
    p.line(pts, '#ffffff', 22)
    p.line(pts, '#e0e0e0', 22, .25)
    for k in range(int(L//14)):
        d = 10+k*14
        if d < seg:
            p.line([(x-6, y+d), (x+7, y+d)], '#9e9e9e', 1.2)


def check_cart(p, t, s):
    cart(p, -150, 610)
    cart_items(p, t, s, x_off=-405, y_off=0)


# ---------------------------------------------------------------- home

def fridge_open(t):
    return ease(clamp((t-T_OPEN)/.25))


def home_back(p, t):
    p.rect((-20, -400, 560, GROUND), '#a99bc2')
    for x in range(-20, 560, 40):
        p.line([(x, 300), (x, GROUND)], '#9c8db6', 1.5)
    p.rect((-20, GROUND, 560, 980), '#c9b79c')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#b8a487', 1.2)
    # grocery haul on the floor behind Stick
    item(p, 'tv', '#37474f', 'TV', 70, GROUND, 96, 66)
    item(p, 'bear', '#a1887f', 'TEDDY', 140, GROUND-66, 46, 50)
    p.poly([(112, GROUND), (118, GROUND-58), (166, GROUND-58), (172, GROUND)], '#d7b98c', stroke='#a1887f', width=1.5)
    item(p, 'bag', '#fbc02d', 'CHIPS', 130, GROUND-50, 34, 46)
    item(p, 'box', '#e53935', 'SODA', 156, GROUND-48, 52, 34)


def fridge(p, t):
    x0, y0, x1, y1 = 300, 380, 470, GROUND
    o = fridge_open(t)
    p.rect((x0, y0, x1, y1), '#f5f5f5', stroke='#9e9e9e', width=3, radius=8)
    if o > 0:
        p.rect((x0+8, y0+8, x1-8, y1-8), '#d6ecf8', stroke='#90a4ae', width=2)
        for sy in (500, 610, 720):
            p.rect((x0+10, sy, x1-10, sy+5), '#cfd8dc')
        p.glow((x0+x1)/2, 430, 80*o, '#fff9c4', .8)
        pts = [(372, 610), (372, 560), (380, 548), (396, 548), (404, 560), (404, 610), (372, 610)]
        for i in range(6):                                                     # dashed outline: where milk should be
            p.line([pts[i], point(pts[i], pts[i+1], .6)], '#9e9e9e', 2.5)
        p.ellipse((366, 604, 410, 614), '#d6d6d6', a=.8)
        # the door swung open to the right (seen edge-on, getting narrower)
        dw = 76*o
        p.poly([(x1, y0), (x1+dw, y0-24*o), (x1+dw, y1+10*o), (x1, y1)], '#e0e0e0', stroke='#9e9e9e', width=2)
        for k in range(3):                                                    # empty door shelves
            yy = 520+k*100
            p.line([(x1+4, yy), (x1+dw-4, yy-6*o)], '#b0bec5', 3)
    else:
        p.line([(x0+16, 520), (x0+16, 600)], '#9e9e9e', 5)
        p.line([(x0, 470), (x1, 470)], '#bdbdbd', 2)


# ================================================================ camera & frames

CAMS = {
    'store': [(T_DAY1, (1.5, 300, 600)), (T_GO, (1.5, 300, 600)), (3.7, (1.6, 300, 590)), (4.4, (1.6, 300, 590)),
              (4.65, (2.1, 290, 560)), (5.3, (2.1, 290, 560)), (5.55, (1.6, 300, 590)), (6.9, (1.6, 300, 590)),
              (7.1, (2.3, 260, 540)), (7.7, (2.3, 260, 540)), (7.95, (1.6, 300, 590)), (8.6, (1.6, 300, 590)),
              (8.85, (1.35, 320, 600)), (9.2, (1.45, 310, 590)),
              (9.6, (1.45, 300, 560)), (T_CHECK, (1.45, 300, 560))],
    'check': [(T_CHECK, (1.6, 290, 590)), (11.9, (1.75, 290, 560)), (T_SHOCK, (2.8, 252, 498)),
              (T_HOME, (2.85, 252, 498))],
    'home': [(T_HOME, (1.6, 300, 600)), (13.6, (1.7, 320, 590)), (T_NOTE, (2.1, 270, 540)), (T_SLUMP, (2.1, 270, 540)),
             (T_MORAL, (2.5, 236, 540)),
             (DURATION, (1.9, 260, 580))],
}
CLOSE = (2.9, 250, 496)


def camera(t):
    ks = CAMS[scene(t)]
    z = keyed(t, [(a, v[0]) for a, v in ks])
    x = keyed(t, [(a, v[1]) for a, v in ks])
    y = keyed(t, [(a, v[2]) for a, v in ks])
    sh = 0.
    for at, amp in ((T_SHOCK, 10.), (8.75+.34, 9.), (T_NOTE, 8.)):
        if at <= t < at+.4:
            sh += amp*math.sin((t-at)*60)*(1-(t-at)/.4)
    return z, (x+sh, y+sh*.4)


@lru_cache(maxsize=2)
def grain(width):
    h = round(width*16/9)
    g = np.random.default_rng(1227).normal(0, 1.1, (h, width, 1)).astype(np.float32)
    xx = np.linspace(-1, 1, width)[None, :, None]
    return g, (1-.07*np.abs(xx)**2).astype(np.float32)


def finish(im):
    g, v = grain(im.width)
    arr = np.asarray(im).astype(np.float32)
    return Image.fromarray(np.clip(arr*v+g, 0, 255).astype('uint8'))


def story_frame(t, width=1080, cam=None):
    z, c = clamp_camera(*(cam or camera(t)))
    off = (270-c[0]*z, 480-c[1]*z)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    sc = scene(t)
    if sc == 'store':
        store_back(p, t)
        cart(p)
        cart_items(p, t, s)
        p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8a9aa6', a=.3)
        draw_actor(im, s, z, off, halo=(159, 180, 196), strength=.7)
        cart_front(p)
        if T_DAY1 <= t < T_GO+.1:
            hx, hy = s['hand']
            note(p, hx+6, hy-16)
        price_pops(p, t)
    elif sc == 'check':
        check_back(p, t)
        check_cart(p, t, s)
        p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8a9aa6', a=.3)
        draw_actor(im, s, z, off, halo=(143, 163, 184), strength=.7)
        if T_CHECK+.3 <= t < 11.95:
            hx, hy = s['hand']
            p.rect((hx-4, hy-20, hx+30, hy+2), '#1e88e5', stroke='#0d47a1', width=1.2, radius=3)   # bank card
        register_screen(p, t)
        receipt(p, t)
        if T_SHOCK <= t < T_SHOCK+.5:
            q = (t-T_SHOCK)/.5
            hx, hy = s['head']
            for k in range(8):
                a = k*math.pi/4
                p.line([(hx+50*math.cos(a), hy+50*math.sin(a)), (hx+(50+30*q)*math.cos(a), hy+(50+30*q)*math.sin(a))],
                       GOLD_C, 3, 1-q)
    else:
        home_back(p, t)
        fridge(p, t)
        p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#8a9aa6', a=.3)
        draw_actor(im, s, z, off, halo=(169, 155, 194), strength=.7)
        if t >= T_NOTE-.05:
            hx, hy = s['hand']
            note(p, hx+10, hy-18, -14 if t < T_SLUMP else 18)
    im = finish(im)
    hud(im, t)
    return im


def frame(t, width=1080):
    if t < COLD:                                         # cold open: the shock at the register
        st = S_SHOCK+t*.25
        im = story_frame(st, width, cam=(CLOSE[0]+.05*t, (CLOSE[1], CLOSE[2])))
    elif t < T_DAY1:                                     # rewind: the hour runs backwards
        q = (t-COLD)/REW
        st = mix(S_SHOCK, T_DAY1, q*q*(3-2*q))
        im = story_frame(st, width)
        p = Painter(im)
        for k in range(8):
            y = (k*131+t*2400) % 960
            p.rect((-20, y, 560, y+6), '#ffffff', a=.45)
        p.poly([(250, 470), (215, 490), (250, 510)], '#ffffff')
        p.poly([(290, 470), (255, 490), (290, 510)], '#ffffff')
    else:
        im = story_frame(t, width)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.4, hit=.05, lines=[(124, 74, [('JUST ', WHITE), ('MILK?', GOLD)], 0)]),
    dict(start=COLD-.35, end=T_DAY1+.55, hit=COLD+.05, lines=[(124, 46, [('1 HOUR EARLIER', WHITE)], 0)]),
    dict(start=T_DAY1+.6, end=T_GO, hit=T_DAY1+.65, lines=[(124, 70, [('JUST ', WHITE), ('MILK.', GOLD)], 0)]),
    dict(start=T_NOTE+.1, end=T_MORAL-.05, hit=T_NOTE+.15, lines=[(124, 54, [('FORGOT THE', WHITE)], 0),
                                                                 (196, 76, [('MILK.', GOLD)], .08)]),
    dict(start=T_MORAL, end=DURATION+1, hit=T_MORAL+.05, lines=[(124, 52, [('BUY WHAT YOU', WHITE)], 0),
                                                                (200, 76, [('CAME FOR.', GOLD)], .1)]),
]


KEYS = keys()


# ================================================================ sound

import sound as S  # noqa: E402
from sound import (tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, click_metal,  # noqa: E402
                   bell_ring)


def voice(d, f0, f1, vib=0., lo=200, hi=2400):
    t = tt(d)
    f = f0+(f1-f0)*t/d+vib*np.sin(2*np.pi*7*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k for k in range(1, 6))
    return fade(bp(v, lo, hi)*.5, .02, .06)


def beep(f=1760, d=.07):
    t = tt(d)
    return fade(np.sin(2*np.pi*f*t)*.5, .003, .01)


def printer(d):
    t = tt(d)
    return fade(bp(noise(d), 1500, 5000)*(.6+.4*np.sign(np.sin(2*np.pi*38*t)))*.5, .02, .05)


def rattle(d):
    t = tt(d)
    return fade(bp(noise(d), 400, 2500)*(.5+.5*np.abs(np.sin(2*np.pi*6*t)))*.6, .1, .2)


def rewind_sfx(d):
    t = tt(d)
    f = 2400-2000*t/d+300*np.sin(2*np.pi*31*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    return fade((np.sign(np.sin(ph))*.3+bp(noise(d), 1500, 6000)*.5)*.6, .01, .03)


def hum(d):
    t = tt(d)
    return fade((np.sin(2*np.pi*60*t)+.5*np.sin(2*np.pi*120*t))*.3, .1, .2)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.35, 60, .7), 0.0, .7, 0, 'hook sting on frame 0: the register total', 'foley')
    add(fx, bell_ring(.9), 0.0, .35, .2, 'register cha-ching', 'foley')
    add(fx, printer(COLD), 0.0, .3, .2, 'receipt printer keeps printing', 'foley')
    add(fx, voice(.5, 520, 300, vib=20), .15, .28, 0, 'Stick: horrified gasp (wordless)', 'voice')
    add(fx, rewind_sfx(REW), COLD, .45, 0, 'tape rewind: 1 hour earlier', 'foley')
    add(fx, bell_ring(.9), T_DAY1, .2, .3, 'store door chime', 'foley')
    add(fx, voice(.35, 300, 360), T_DAY1+.6, .22, 0, 'Stick: confident hum (wordless)', 'voice')
    add(fx, rattle(T_AISLE_END-T_GO), T_GO, .3, .1, 'shopping cart rattles down the aisle', 'foley')
    for i, (g, label, price, *_r) in enumerate(ITEMS):
        add(fx, whoosh(.18, 900, 3000), g-.05, .25, .2, 'grabs an item off the shelf' if i == 0 else None, 'foley')
        if label == 'TV':
            add(fx, thump(.3, 70, .6), g+.34, .8, .1, 'the TV box thuds into the cart', 'foley')
            add(fx, voice(.45, 340, 520), g+.05, .26, 0, 'Stick: delighted ooh (wordless)', 'voice')
        else:
            add(fx, clunk(.12, 500+60*i), g+.32, .35, .1, 'item drops into the cart' if i == 0 else None, 'foley')
        add(fx, click_metal(.05, 3200), g+.12, .35, .3, 'price tick: the total grows' if i == 0 else None, 'foley')
        if label in ('CHIPS', 'CEREAL', 'TEDDY'):
            add(fx, voice(.25, 380, 460), g-.15, .2, 0, 'Stick: tempted mm (wordless)' if i == 0 else None, 'voice')
    add(fx, whoosh(.25, 300, 2000), T_CHECK-.1, .4, 0, 'cut to the checkout', 'foley')
    t = T_SCAN0
    k = 0
    while t < T_SCAN1:
        add(fx, beep(), t, .3, .3, 'scanner beeps faster and faster' if k == 0 else None, 'foley')
        t += max(.07, .16-.012*k)
        k += 1
    add(fx, printer(S_SHOCK+.4-T_SCAN0), T_SCAN0+.1, .25, .3, 'the receipt prints and prints', 'foley')
    add(fx, bell_ring(.9), T_SCAN1, .4, .3, 'cha-ching: $347.82', 'foley')
    add(fx, thump(.4, 50, .8), T_SHOCK, .8, 0, 'shock hit', 'foley')
    add(fx, voice(.55, 560, 320, vib=25), T_SHOCK+.05, .3, 0, 'Stick: horrified gasp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), T_HOME-.1, .4, 0, 'cut to home', 'foley')
    add(fx, clunk(.15, 180), T_OPEN, .5, .3, 'fridge door pops open', 'foley')
    add(fx, hum(DURATION-T_OPEN), T_OPEN, .12, .3, 'empty fridge hum', 'foley')
    add(fx, voice(.3, 300, 260), 13.75, .2, 0, 'Stick: puzzled hm (wordless)', 'voice')
    add(fx, thump(.4, 55, .8), T_NOTE, .8, 0, 'hit: he forgot the milk', 'foley')
    add(fx, voice(.5, 420, 620), T_NOTE+.05, .3, 0, 'Stick: realisation yelp (wordless)', 'voice')
    add(fx, voice(.9, 260, 140), T_SLUMP+.1, .26, 0, 'Stick: long defeated groan (wordless)', 'voice')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    room = lp(S.RNG.normal(size=S.N), 300)
    amb += (room*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='store / home room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/120
    chords = [(60, 64, 67), (65, 69, 72), (62, 65, 69), (67, 71, 74)]
    t0, b = T_DAY1, 0
    while t0 < T_CHECK-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .36, 0)
        for i, idx in enumerate([0, 1, 2, 1]):
            at = t0+i*beat/2
            if at < T_CHECK-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .11, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    add(mus, pad([midi(n) for n in (38, 45, 50)], T_HOME-T_CHECK), T_CHECK, .28, 0)
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_MORAL), T_MORAL, .32, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: cheerful store muzak while the cart fills; low '
                       'tense drone at the checkout; silence at the empty fridge; a warm chord under the closing '
                       'thought', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261222)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
