"""Эпизод «The First Cup» (Первая чашка): кофейня у моря, рыбак и ракушки.

Author-made B10 story: poses, props, camera, captions and sound are specific to
this episode; the silhouette, limbs and joint interpolation come from the engine.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import Painter, color, clamp, ease, mix, WHITE, GOLD
from poses import point, fast, ik
from actor import CORE, UPPER, FORE
from performance import sample
import rigs
from rigs import Walk, apron, head_cap, raincoat, knit_cap
from typography import draw_titles as _draw_titles
from stage import (bump, keyed, K, finish_state, draw_actor, cup, shell, SHELL_COLORS,
                   gull, bell, draw_sky, clamp_camera)



FPS, DURATION = 60, 33.0


CUT_B, CUT_C, CUT_D = 6.40, 12.55, 21.30


def barista_costume(p, s):
    apron(p, s)
    head_cap(p, s, '#efe2c2', depth=.36, knot='#e3d2aa', facing=s.get('facing', 1))


def fisher_costume(p, s):
    raincoat(p, s)
    knit_cap(p, s)


FEET_A = ((310, 816), (290, 816))


def shutter_y(t):
    if t < .95:
        return mix(655, 452, fast(t/.95))
    if t < 1.75:
        return 452-3*bump(t, 1.17, .2)-3*bump(t, 1.47, .2)
    if t < 2.20:
        return 452
    if t < 2.45:
        return mix(452, 472, fast((t-2.2)/.25))
    if t < 2.95:
        return 472+2.2*math.sin((t-2.45)*14)
    if t < 3.12:
        return mix(472, 402, ((t-2.95)/.17)**1.6)
    return 402+6*bump(t, 3.12, .22)


def awning_u(t):
    return 0 if t < 4.0 else min(1, ((t-4.0)/.3)**1.3)+.05*bump(t, 4.3, .25)


EXT_KEYS = [
    (0.00, K((300, 684), -86, (318, 659), (292, 659), FEET_A, -4)),
    (0.95, K((300, 672), -90, (316, 456), (292, 456), FEET_A, -8)),
    (1.08, K((300, 675), -90, (316, 456), (292, 456), FEET_A, -8)),
    (1.22, K((300, 672), -91, (316, 453), (292, 453), FEET_A, -12)),
    (1.36, K((300, 675), -90, (316, 456), (292, 456), FEET_A, -8)),
    (1.52, K((300, 672), -91, (316, 453), (292, 453), FEET_A, -12)),
    (1.68, K((300, 672), -90, (316, 456), (292, 456), FEET_A, -14)),
    (1.98, K((298, 700), -82, (330, 628), (300, 640), FEET_A, 8)),
    (2.10, K((300, 610), -90, (316, 456), (292, 456), ((318, 742), (296, 746)), -6)),
    (2.22, K((300, 628), -90, (316, 456), (292, 456), ((318, 760), (296, 764)), -6)),
    (2.45, K((301, 688), -90, (316, 476), (292, 476), ((324, 775), (302, 779)), 0)),
    (2.65, K((303, 690), -88, (316, 476), (292, 476), ((332, 768), (296, 784)), 4)),
    (2.85, K((299, 690), -91, (316, 476), (292, 476), ((316, 782), (308, 770)), -3)),
    (2.95, K((300, 690), -90, (316, 476), (292, 476), ((318, 778), (302, 778)), 0)),
    (3.10, K((300, 632), -90, (316, 420), (292, 420), ((312, 770), (294, 774)), -10)),
    (3.30, K((300, 700), -84, (335, 520), (268, 530), FEET_A, 6)),
    (3.42, K((297, 708), -96, (340, 560), (262, 560), FEET_A, 10)),
    (3.62, K((293, 690), -100, (330, 600), (255, 620), FEET_A, 6)),
    (3.92, K((296, 672), -90, (316, 662), (282, 665), FEET_A, 2)),
    (4.04, K((294, 672), -94, (322, 520), (290, 530), FEET_A, -6)),
    (4.25, K((294, 672), -94, (322, 520), (290, 530), FEET_A, -6)),
    (4.50, K((296, 672), -92, (318, 662), (284, 664), FEET_A, -16)),
    (4.78, K((298, 672), -90, (318, 610), (310, 616), FEET_A, -2)),
    (4.90, K((298, 672), -90, (322, 604), (304, 620), FEET_A, -2)),
    (5.00, K((298, 672), -90, (316, 610), (310, 614), FEET_A, -2)),
    (5.10, K((298, 672), -90, (322, 604), (304, 620), FEET_A, -2)),
    (5.20, K((298, 672), -90, (316, 610), (310, 614), FEET_A, 0)),
    (5.45, None),
]


_ra = rigs.rest_arms(1)


EXT_REST = dict(EXT_KEYS[-2][1])


EXT_KEYS[-1] = (5.45, dict(hip=(300, 672), torso=-90, arms=_ra, feet=FEET_A, head=2))


WALK_A = Walk(5.45, 300, 420, steps=3, step_time=.42, facing=1)


def barista_ext(t):
    if t >= WALK_A.t0:
        return WALK_A.state(t)
    return finish_state(sample(t, EXT_KEYS), 1)


def exterior_backdrop(p):
    draw_sky(p, '#7fb3cf', '#f6d3a4', 0, 612)
    # low sun over the sea, glowing on the horizon
    p.glow(64, 598, 120, '#ffe3a8', .55)
    p.ellipse((40, 574, 88, 622), '#fff0c8')
    p.rect((-20, 600, 175, 720), '#5c9fb4')
    p.rect((-20, 718, 175, 816), '#b9a07c')
    for y in (740, 768, 796):
        p.line([(-20, y), (175, y)], '#a08766', 1, .6)
    for i in range(7):
        y = 610+i*14
        p.line([(0, y), (172, y)], '#86bfcd', 1.2, .55)
    p.poly([(20, 604), (110, 604), (150, 718), (-10, 718)], '#fde3a6', a=.22)
    # distant headland
    p.path([('M', -20, 604), ('Q', 30, 566, 80, 590), ('Q', 120, 578, 172, 600), ('L', 172, 606), ('L', -20, 606)], '#7f9fa0')
    # building
    p.rect((172, 90, 560, 816), '#ead5ae')
    for y in range(120, 816, 34):
        p.line([(172, y), (560, y)], '#d9c093', .8, .35)
    p.rect((172, 760, 560, 816), '#bba487')
    p.rect((162, 90, 180, 816), '#d6bd92')
    # upper window
    p.rect((240, 150, 330, 262), '#7aa2ad', stroke='#8a6a4a', width=4)
    p.line([(285, 150), (285, 262)], '#8a6a4a', 3)
    p.rect((232, 262, 338, 272), '#a07d58')
    for x in (246, 266, 300, 320):
        p.ellipse((x-9, 246, x+9, 262), '#6f9a5a')
    p.rect((370, 150, 460, 262), '#7aa2ad', stroke='#8a6a4a', width=4)
    p.line([(415, 150), (415, 262)], '#8a6a4a', 3)
    # shop opening behind the shutter: window, warm interior, glass door
    p.rect((210, 400, 475, 795), '#6e5640')
    p.rect((220, 410, 358, 760), '#f2c98a')
    p.glow(290, 520, 90, '#ffd99a', .5)
    p.ellipse((282, 470, 298, 486), '#fff2d0')
    p.line([(290, 410), (290, 470)], '#5b4532', 1.5)
    p.rect((228, 640, 352, 662), '#8a603d')
    p.rect((236, 662, 344, 760), '#9c7048')
    for x in (300, 322):
        p.rect((x, 620, x+12, 640), '#f6efe2')
    p.line([(289, 410), (289, 760)], '#6e5640', 3)
    p.rect((368, 410, 466, 795), '#f0c27f', stroke='#6e5640', width=5)
    p.line([(386, 600), (386, 640)], '#d7b46a', 4)
    # street lamp and railing on the promenade
    p.line([(130, 816), (130, 470)], '#41545a', 5)
    p.path([('M', 130, 470), ('Q', 130, 448, 152, 452)], stroke='#41545a', width=4)
    p.poly([(144, 452), (162, 452), (158, 470), (148, 470)], '#41545a')
    p.ellipse((148, 466, 158, 474), '#ffe7b0')
    p.line([(-10, 726), (165, 726)], '#556a6c', 3)
    p.line([(-10, 760), (165, 760)], '#556a6c', 2)
    for x in range(0, 170, 34):
        p.line([(x, 726), (x, 816)], '#556a6c', 2.5)
    # pavement
    p.rect((-20, 816, 560, 980), '#c8b392')
    for y in (836, 864, 900, 945):
        p.line([(-20, y), (560, y)], '#a99474', 1.1, .7)
    for x in range(-200, 760, 52):
        p.line([(270+(x-270)*.62, 816), (x, 980)], '#a99474', 1, .6)
    # potted plant by the door
    p.path([('M', 488, 816), ('L', 482, 770), ('L', 520, 770), ('L', 514, 816)], '#b86e4b')
    for dx, dy in ((-14, -48), (0, -62), (14, -44), (-4, -34)):
        p.ellipse((500+dx-12, 770+dy-10, 500+dx+12, 770+dy+10), '#6b9a5e')


def exterior_dynamic(p, t):
    ys = shutter_y(t)
    # shutter slats
    p.rect((213, 402, 472, ys), '#9aa9ae')
    y = 406
    while y < ys-3:
        p.line([(213, y), (472, y)], '#7f8f95', 1.2)
        p.line([(213, y+2), (472, y+2)], '#b9c5c7', .7, .7)
        y += 9
    p.rect((210, ys-5, 475, ys+3), '#6c7b80')
    p.rect((334, ys-2, 350, ys+6), '#55636a', radius=2)
    # roll box
    p.rect((205, 382, 480, 404), '#7b8a8e', stroke='#5e6b70', width=1.5)
    # awning
    u = awning_u(t)
    p.ellipse((196, 340, 214, 362), '#c9553e')
    p.rect((205, 340, 480, 362), '#e9d9b8')
    for i in range(10):
        x = 205+i*27.5
        if i % 2 == 0:
            p.rect((x, 340, x+27.5, 362), '#d0573f')
    if u > 0:
        y1 = 362+66*u
        xa, xb = 205-14*u, 480+14*u
        p.poly([(205, 360), (480, 360), (xb, y1), (xa, y1)], '#efe0c0')
        for i in range(10):
            if i % 2 == 0:
                x0 = 205+i*27.5; x1 = x0+27.5
                p.poly([(x0, 360), (x1, 360), (xa+(xb-xa)*(i+1)/10, y1), (xa+(xb-xa)*i/10, y1)], '#d0573f')
        for i in range(10):
            xc = xa+(xb-xa)*(i+.5)/10
            p.ellipse((xc-(xb-xa)/20, y1-6, xc+(xb-xa)/20, y1+8), '#d0573f' if i % 2 == 0 else '#efe0c0')
        # cast shadow on the wall and shutter
        p.poly([(xa+10, y1+6), (xb-10, y1+6), (xb-30, y1+60*u), (xa+30, y1+60*u)], '#3a2c2a', a=.12*u)
    if 4.0 <= t < 4.9:
        # wind lines from the gust
        q = (t-4.0)/.9
        for i, yy in enumerate((330, 410, 520)):
            x = -60+700*q-i*40
            p.path([('M', x, yy), ('Q', x+40, yy-10, x+90, yy)], stroke='#fbf4e4', width=1.4, a=.55*math.sin(math.pi*q))


def exterior_foreground(p, t, s):
    # contact shadow
    hx = s['hip'][0]
    lift = max(0, min(s['foot'][1], s['farfoot'][1])-GROUND_Y)
    a = .22 if lift > -4 else .12
    p.ellipse((hx-40, 812, hx+42, 826), '#4a3c30', a=a)


GROUND_Y = 816


COUNTER_X = 338


TABLE = (222, 660)


STOOL = (156, 718)


CUP_ON_COUNTER = (515, 688)


CUP_ON_TABLE = (244, 660)


SHELL_ON_TABLE = (222, 660)


SHELL_ON_SILL = (238, 607)


DOOR = (10, 100, 468, 816)


def door_open(t):
    return max(
        ease((t-11.80)/.35)*(1-ease((t-13.30)/.5)),
        (1-(1-clamp((t-17.55)/.16))**2)*(1-ease((t-19.05)/.45)),
        ease((t-26.80)/.35)*(1-ease((t-28.55)/.45)),
    )


DOOR_EVENTS = [11.80, 13.30, 17.55, 19.05, 26.80, 28.55]


def bell_swing(t):
    v = 0
    for at in DOOR_EVENTS:
        if t > at:
            v += 26*math.sin((t-at)*17)*math.exp(-(t-at)*3.2)
    return v


def interior_backdrop(p):
    p.rect((-20, -20, 560, 816), '#ead6b0')
    # wall texture: soft vertical boards
    for x in range(0, 560, 36):
        p.line([(x, 0), (x, 700)], '#dcc398', .8, .45)
    p.rect((-20, 700, 560, 816), '#c79f74')
    p.line([(-20, 700), (560, 700)], '#a98058', 3)
    for x in range(10, 560, 48):
        p.rect((x, 712, x+38, 804), '#bf956a', stroke='#a98058', width=.8)
    # pendant lamps
    for lx in (300, 455):
        p.line([(lx, 0), (lx, 300)], '#5d4a36', 1.4)
        p.path([('M', lx-22, 322), ('Q', lx-20, 298, lx, 298), ('Q', lx+20, 298, lx+22, 322), ('L', lx-22, 322)], '#2f5f48')
        p.glow(lx, 330, 70, '#ffe2a0', .45)
        p.ellipse((lx-6, 318, lx+6, 330), '#fff3d0')
    # window with sea view
    x0, x1, y0, y1 = 132, 258, 410, 606
    p.rect((x0-6, y0-6, x1+6, y1+4), '#8a6a4a')
    for i in range(24):
        q = i/23
        ya = y0+(470-y0)*i/24
        p.rect((x0, ya, x1, ya+(470-y0)/24+1), color('#8cc0d6', '#f4dcb0', q))
    p.rect((x0, 470, x1, y1), '#4f97ae')
    for i in range(8):
        p.line([(x0, 478+i*15), (x1, 478+i*15)], '#7bb7c8', 1, .5)
    p.path([('M', x0, 472), ('Q', 160, 456, 192, 466), ('Q', 225, 458, x1, 470), ('L', x1, 472)], '#7c9a99')
    p.ellipse((222, 438, 236, 452), '#fff1c8')
    p.line([(195, y0), (195, y1)], '#8a6a4a', 4)
    p.line([(x0, 505), (x1, 505)], '#8a6a4a', 4)
    # sill and its shells
    p.rect((122, 606, 268, 618), '#a97f56', stroke='#7c5a3c', width=1)
    p.rect((126, 618, 264, 624), '#86603f')
    # upper shell shelf above the window
    p.rect((116, 372, 274, 380), '#a97f56', stroke='#7c5a3c', width=1)
    p.poly([(128, 380), (136, 380), (128, 392)], '#7c5a3c')
    p.poly([(262, 380), (254, 380), (262, 392)], '#7c5a3c')
    for i in range(13):
        x = 125+i*11.8
        shell(p, x, 371, .9, SHELL_COLORS[i % 6], kind=i % 3)
    for i in range(9):
        x = 133+i*10.4
        shell(p, x, 606, .86, SHELL_COLORS[(i+2) % 6], kind=(i+1) % 3)
    for i in range(3):
        shell(p, 251+i*0, 606, .86, SHELL_COLORS[i], kind=1) if False else None
    shell(p, 252, 606, .86, SHELL_COLORS[4], kind=1)
    # a garland of shells strung across the top of the window
    for i in range(9):
        q = i/8
        x = 136+q*118
        y = 424+18*math.sin(math.pi*q)
        if i < 8:
            nx = 136+(i+1)/8*118; ny = 424+18*math.sin(math.pi*(i+1)/8)
            p.line([(x, y), (nx, ny)], '#8a6a4a', .8)
        p.line([(x, y), (x, y+9)], '#8a6a4a', .6)
        shell(p, x, y+20, .8, SHELL_COLORS[(i+3) % 6], kind=i % 3)
    # counter shelf with jars and cups behind the barista
    p.rect((350, 470, 540, 478), '#a97f56')
    p.rect((350, 540, 540, 548), '#a97f56')
    for i, x in enumerate((362, 392, 422, 452, 482, 512)):
        p.rect((x, 448, x+20, 470), '#f2ece0' if i % 2 else '#d6e3df', stroke='#9c8f78', width=.7)
        p.rect((x, 512, x+18, 540), '#c89a62' if i % 3 else '#8f6844', stroke='#6e5640', width=.7)
    # floor
    p.rect((-20, 816, 560, 980), '#a87f58')
    for y in (832, 856, 890, 935):
        p.line([(-20, y), (560, y)], '#8f6a48', 1.2, .8)
    for x in range(-260, 820, 70):
        p.line([(270+(x-270)*.6, 816), (x, 980)], '#8f6a48', 1, .5)
    # sun patch on the floor from the window
    p.poly([(132, 606), (258, 606), (360, 900), (150, 900)], '#ffe7b2', a=.10)


def interior_door(p, t):
    x0, x1, y0, y1 = DOOR
    o = door_open(t)
    p.rect((x0-6, y0-8, x1+6, y1), '#7a5c40')
    # doorway: bright street, sea and sky outside
    p.rect((x0, y0, x1, 650), '#bfe0ea')
    p.rect((x0, 650, x1, 720), '#5c9fb4')
    p.rect((x0, 720, x1, y1), '#d8c6a4')
    if o > 0:
        p.poly([(x0, y1), (x1, y1), (x1+120*o, 980), (x0+20*o, 980)], '#fff1cf', a=.16*o)
    w = (x1-x0)*(1-.86*o)
    # the panel swings inward: it narrows and its free edge grows taller
    grow = 14*o
    p.poly([(x0, y0), (x0+w, y0-grow), (x0+w, y1+grow*.3), (x0, y1)], '#5f8a73', stroke='#3f5f4f', width=1.4)
    if w > 18:
        gx0, gx1 = x0+w*.16, x0+w*.84
        p.poly([(gx0, y0+20), (gx1, y0+20-grow*.7), (gx1, 640-grow*.4), (gx0, 640)], '#bfe0ea', stroke='#3f5f4f', width=1)
        p.ellipse((x0+w*.82-3, 650, x0+w*.82+3, 660), '#d9a944')
    bell(p, x1+3, y0+8, bell_swing(t))


def table_and_stool(p):
    x, y = TABLE
    p.rect((x-3, y+4, x+3, 816), '#6f5038')
    p.ellipse((x-24, 810, x+24, 820), '#6f5038')
    p.ellipse((x-46, y-5, x+46, y+8), '#a97f56', stroke='#7c5a3c', width=1.2)
    sx, sy = STOOL
    for dx in (-16, 16):
        p.line([(sx+dx*.6, sy), (sx+dx, 816)], '#6f5038', 3)
    p.line([(sx-15, 776), (sx+15, 776)], '#6f5038', 2.5)


def stool_seat(p):
    sx, sy = STOOL
    p.ellipse((sx-22, sy-4, sx+22, sy+7), '#b0613f', stroke='#7e452e', width=1)


def counter(p):
    p.rect((COUNTER_X, 700, 560, 834), '#7d5a3f')
    p.rect((COUNTER_X, 812, 560, 834), '#5e4330')
    for x in range(COUNTER_X+10, 560, 46):
        p.rect((x, 712, x+36, 804), '#866246', stroke='#6a4b34', width=1)
    p.rect((COUNTER_X-8, 686, 560, 702), '#b48a5d', stroke='#7c5a3c', width=1)


GRINDER = (488, 688)


POT_REST = (462, 688)


def grinder(p, t, handle):
    x, y = GRINDER
    p.rect((x-13, y-34, x+13, y), '#9a6a43', stroke='#6e4a2f', width=1)
    p.rect((x-9, y-14, x+9, y-6), '#7b5234')
    p.ellipse((x-1.5, y-11.5, x+1.5, y-8.5), '#d6b46a')
    p.path([('M', x-9, y-34), ('L', x-6, y-48), ('L', x+6, y-48), ('L', x+9, y-34)], '#b8bec0', stroke='#7f8a8e', width=.8)
    px, py = x, y-52
    p.line([(px, y-48), (px, py)], '#6d7275', 2)
    hx, hy = handle
    p.line([(px, py), (hx, hy)], '#6d7275', 2.2)
    p.ellipse((hx-3.4, hy-3.4, hx+3.4, hy+3.4), '#5a3a26')


def crank_handle(t):
    if 6.45 <= t < 9.0:
        ang = (t-6.45)*2*math.pi*1.55
    elif t >= 9.0:
        ang = (9.0-6.45)*2*math.pi*1.55
    else:
        ang = 0
    x, y = GRINDER
    return (x+13*math.cos(ang), y-52+4*math.sin(ang))


def pot_draw(p, grip, tilt, level=1.):
    """Coffee pot; `grip` is the handle point held by the hand."""
    a = math.radians(tilt)

    def tr(dx, dy):
        return grip[0]+dx*math.cos(a)-dy*math.sin(a), grip[1]+dx*math.sin(a)+dy*math.cos(a)
    p.poly([tr(6, -12), tr(26, -12), tr(29, 14), tr(3, 14)], '#d7dcdc', stroke='#7f8a8e', width=1)
    p.poly([tr(8, -16), tr(24, -16), tr(26, -12), tr(6, -12)], '#aab3b5')
    p.path([('M', *tr(6, -8)), ('Q', *tr(-6, -6), *tr(-4, 4)), ('Q', *tr(-2, 11), *tr(4, 10))], stroke='#5a3a26', width=3)
    p.path([('M', *tr(27, 8)), ('Q', *tr(40, 4), *tr(38, -10)), ('L', *tr(44, -16))], stroke='#9aa3a5', width=3)
    return tr(44, -16)


def kettle_hold_state(t):
    """Pot position: resting, then bound to the near hand between grip and release."""
    return 9.35 <= t < 11.72


def pour_tilt(t):
    return 40*ease((t-9.78)/.25)*(1-ease((t-11.15)/.2))


def interior_barista_keys():
    F = ((450, 816), (430, 816))
    rest = dict(hip=(440, 672), torso=-90, arms=rigs.rest_arms(1), feet=F, head=0)
    keys = [
        (6.40, K((440, 672), -84, crank_handle(6.40), (480, 652), F, 6)),
        # (near hand follows the crank analytically while grinding)
        (9.00, K((440, 672), -84, crank_handle(9.0), (480, 652), F, 6)),
        (9.35, K((440, 672), -86, (456, 674), (446, 668), F, 4)),
        (9.70, K((440, 672), -86, (472, 606), (446, 668), F, 2)),
        (10.40, K((442, 672), -80, (474, 606), (446, 668), F, 12)),
        (10.95, K((442, 672), -80, (474, 606), (446, 668), F, 12)),
        (11.25, K((440, 672), -86, (472, 608), (446, 668), F, 4)),
        (11.70, K((440, 672), -86, (456, 674), (446, 668), F, 4)),
        (11.95, K((438, 672), -96, (444, 672), (432, 668), F, -12)),
        (12.40, K((438, 672), -97, (444, 672), (432, 668), F, -14)),
        (13.60, K((438, 672), -96, (444, 672), (432, 668), F, -10)),
        (14.00, K((440, 672), -86, (456, 672), (444, 672), F, 4)),
        (14.45, K((444, 672), -66, (508, 684), (470, 672), F, 10)),
        (14.60, K((444, 672), -66, (508, 684), (470, 672), F, 10)),
        (14.95, K((444, 672), -88, (470, 600), (444, 668), F, 4)),
    ]
    turn = K((444, 672), -90, (414, 597), (450, 664), ((434, 816), (454, 816)), 2, -1)
    turn['arms'] = turn['arms'][:2]+rigs.rest_arms(-1)[2:]
    keys.append((15.30, turn))
    return keys, rest


BAR_KEYS, BAR_REST = interior_barista_keys()


WALK_BAR = Walk(15.30, 444, 290, steps=4, step_time=.44, facing=-1)


REST_FAR_L = tuple(round(v, 1) for v in WALK_BAR.state(WALK_BAR.end_time)['farhand'])


FB = ((280, 816), (300, 816))  # barista feet after the walk (facing left)


def bar_after_keys():
    sh = (290, 672-107.1)
    carry = (sh[0]-30, sh[1]+34)
    return [
        (WALK_BAR.end_time, K((290, 672), -90, carry, REST_FAR_L, FB, 2, -1)),
        (17.95, K((290, 672), -90, carry, REST_FAR_L, FB, 0, -1)),
        (18.14, K((298, 688), -68, (252, 612), (356, 524), FB, 14, -1)),
        (18.40, K((292, 680), -100, (262, 588), (338, 600), FB, -6, -1)),
        (18.70, K((290, 672), -90, (258, 566), (350, 562), FB, 4, -1)),
        (19.00, K((290, 672), -90, (258, 568), (348, 564), FB, 4, -1)),
        (19.35, K((290, 672), -90, carry, REST_FAR_L, FB, 2, -1)),
        (19.75, K((288, 672), -98, (262, 630), REST_FAR_L, FB, 8, -1)),
        (20.30, K((286, 672), -104, (CUP_ON_TABLE[0], CUP_ON_TABLE[1]-2), REST_FAR_L, FB, 10, -1)),
        (20.50, K((286, 672), -104, (CUP_ON_TABLE[0], CUP_ON_TABLE[1]-2), REST_FAR_L, FB, 10, -1)),
        (20.95, K((290, 672), -91, (282, 664), REST_FAR_L, FB, 2, -1)),
        (22.70, K((290, 672), -91, (282, 664), REST_FAR_L, FB, 2, -1)),
        (22.95, K((290, 673), -93, (282, 664), REST_FAR_L, FB, 14, -1)),
        (23.25, K((290, 672), -91, (282, 664), REST_FAR_L, FB, 2, -1)),
        (25.80, K((290, 672), -91, (282, 664), REST_FAR_L, FB, 2, -1)),
        (26.10, K((290, 672), -88, (282, 662), REST_FAR_L, FB, 8, -1)),
        (26.70, K((290, 672), -88, (282, 662), REST_FAR_L, FB, 6, -1)),
        (27.10, K((284, 672), -106, (SHELL_ON_TABLE[0]+3, SHELL_ON_TABLE[1]-4), REST_FAR_L, FB, 10, -1)),
        (27.35, K((284, 672), -106, (SHELL_ON_TABLE[0]+3, SHELL_ON_TABLE[1]-4), REST_FAR_L, FB, 10, -1)),
        (27.85, K((288, 672), -94, (262, 598), REST_FAR_L, FB, -4, -1)),
        (28.30, K((286, 672), -96, (SHELL_ON_SILL[0]+2, SHELL_ON_SILL[1]-5), REST_FAR_L, FB, -8, -1)),
        (28.65, K((286, 672), -96, (SHELL_ON_SILL[0]+2, SHELL_ON_SILL[1]-5), REST_FAR_L, FB, -8, -1)),
        (29.10, K((290, 672), -91, (282, 664), REST_FAR_L, FB, -4, -1)),
        (29.70, K((290, 672), -90, (298, 646), (306, 650), FB, 6, -1)),
        (30.05, K((290, 676), -90, (298, 652), (306, 656), FB, 12, -1)),
        (30.30, K((290, 670.5), -90, (298, 644), (306, 648), FB, 2, -1)),
        (30.60, K((290, 672), -90, (298, 646), (306, 650), FB, 6, -1)),
        (33.0, K((290, 672), -90, (298, 646), (306, 650), FB, 6, -1)),
    ]


BAR_AFTER = bar_after_keys()


def barista_int(t):
    if t < 15.30:
        s = sample(t, BAR_KEYS)
        if 6.40 <= t < 9.0:
            sh = s['shoulder']
            h = crank_handle(t)
            s['hand'] = h
            s['elbow'] = ik(sh, h, UPPER, FORE, 1)
        return finish_state(s, 1)
    if t < WALK_BAR.end_time:
        s = WALK_BAR.state(t)
        sh = s['shoulder']
        target = (sh[0]-30, sh[1]+34)
        s['hand'] = target
        s['elbow'] = ik(sh, target, UPPER, FORE, -1)
        return s
    return finish_state(sample(t, BAR_AFTER, knee_bend=1), -1)


WALK_F_IN = Walk(12.85, 46, 156, steps=3, step_time=.58, facing=1, hip_y=673)


FF = ((146, 816), (166, 816))


FS = ((152, 816), (174, 816))  # seated: feet on the floor in front of the stool


def fisher_keys():
    cupL = (CUP_ON_TABLE[0]-8, CUP_ON_TABLE[1]-10)
    cupR = (CUP_ON_TABLE[0]+8, CUP_ON_TABLE[1]-10)
    sipL, sipR = (196, 592), (206, 594)
    return [
        (WALK_F_IN.end_time, dict(hip=(156, 672), torso=-90, arms=rigs.rest_arms(1), feet=FF, head=4)),
        (15.20, K((156, 672), -90, (170, 672), (146, 672), FF, 8)),
        (15.55, K((150, 698), -82, (176, 690), (150, 700), FF, 10)),
        (15.85, K((152, 712), -86, (180, 706), (160, 708), FS, 6)),
        (16.20, K((152, 712), -88, (180, 706), (160, 708), FS, 0)),
        (17.60, K((152, 712), -88, (180, 706), (160, 708), FS, -4)),
        (17.85, K((150, 714), -96, (176, 704), (152, 712), FS, -16)),
        (18.60, K((150, 714), -96, (176, 704), (152, 712), FS, -12)),
        (19.10, K((152, 712), -88, (180, 706), (160, 708), FS, 2)),
        (20.55, K((152, 712), -86, (198, 666), (190, 668), FS, 6)),
        (20.95, K((152, 712), -84, cupL, cupR, FS, 8)),
        (21.60, K((152, 712), -84, cupL, cupR, FS, 8)),
        (22.20, K((152, 712), -80, sipL, sipR, FS, -6)),
        (22.55, K((152, 712), -80, sipL, sipR, FS, -12)),
        (23.25, K((152, 712), -80, sipL, sipR, FS, -12)),
        (23.70, K((152, 712), -84, cupL, cupR, FS, 6)),
        (23.95, K((152, 712), -86, (200, 664), (192, 666), FS, 4)),
        (24.30, K((152, 712), -88, (200, 664), (166, 700), FS, 0)),
        (24.55, K((152, 712), -88, (200, 664), (166, 700), FS, 0)),
        (24.95, K((152, 712), -84, (200, 664), (SHELL_ON_TABLE[0]-2, SHELL_ON_TABLE[1]-5), FS, 8)),
        (25.10, K((152, 712), -84, (200, 664), (SHELL_ON_TABLE[0]-2, SHELL_ON_TABLE[1]-5), FS, 8)),
        (25.40, K((152, 706), -80, (176, 700), (160, 704), FS, 4)),
        (25.80, K((160, 671), -86, (176, 668), (150, 672), FF, 2)),
        (26.00, K((160, 671), -84, (262, 608), (150, 672), FF, 6)),
        (26.12, K((160, 671), -84, (262, 616), (150, 672), FF, 6)),
        (26.24, K((160, 671), -84, (262, 608), (150, 672), FF, 6)),
        (26.36, K((160, 671), -84, (262, 616), (150, 672), FF, 6)),
        (26.62, dict(hip=(156, 672), torso=-90, arms=rigs.rest_arms(-1), feet=FF, head=-4)),
    ]


F_KEYS = fisher_keys()


WALK_F_OUT = Walk(26.62, 156, -84, steps=6, step_time=.46, facing=-1, hip_y=673)


def fisher(t):
    if t < WALK_F_IN.t0:
        return WALK_F_IN.state(WALK_F_IN.t0)
    if t < WALK_F_IN.end_time:
        return WALK_F_IN.state(t)
    if t < WALK_F_OUT.t0:
        facing = 1
        return finish_state(sample(t, F_KEYS), facing)
    return WALK_F_OUT.state(t)


def gull_state(t):
    if not 17.62 <= t < 19.05:
        return None
    pts = [(17.62, (30, 560)), (17.95, (190, 520)), (18.10, (292, 506)), (18.38, (420, 470)),
           (18.55, (455, 488)), (18.78, (300, 520)), (19.05, (20, 560))]
    for (a, pa), (b, pb) in zip(pts, pts[1:]):
        if t <= b:
            q = (t-a)/(b-a)
            x, y = point(pa, pb, q)
            face = 1 if pb[0] > pa[0] else -1
            return (x, y+6*math.sin(q*math.pi)), face, math.sin(t*38)
    return None


def camera(t):
    """Authored shots: returns (zoom, world centre)."""
    if t < CUT_B:
        if t < 4.0:
            return 1.38+.04*ease((t-.9)/.8)-.04*ease((t-2.9)/.4), (308, 548)
        q = ease((t-3.95)/.7)
        return mix(1.38, 1.24, q), (mix(308, 326, q), mix(548, 538, q))
    if t < CUT_C:
        # counter close-up: grinding, pouring, a bell from off-screen left
        q = ease((t-9.3)/1.2)
        return mix(1.95, 2.10, q), (mix(400, 412, q), mix(622, 618, q))
    if t < CUT_D:
        # wide: entrance, stool, the walk, the gull and the save
        q = ease((t-19.6)/.9)
        return mix(1.14, 1.30, q), (mix(270, 258, q), mix(531, 560, q))
    if t < 28.35:
        return 1.56, (228, 600)
    if t < 31.1:
        # reveal: push into the sill and shelf of shells
        q = ease((t-28.35)/1.0)
        return mix(1.56, 2.0, q), (mix(228, 200, q), mix(600, 472, q))
    q = ease((t-31.1)/1.1)
    return mix(2.0, 1.42, q), (mix(200, 228, q), mix(472, 552, q))


@lru_cache(maxsize=6)
def static_layer(kind, width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    p = Painter(im, z, off)
    (exterior_backdrop if kind == 'ext' else interior_backdrop)(p)
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(731).normal(0, 1.1, (h, width, 1))
    yy = np.linspace(0, 1, h)[:, None, None]
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.05*np.abs(xx)**2-.06*np.maximum(0, yy-.7)/.3
    arr = np.clip(arr*vign+grain, 0, 255).astype('uint8')
    return Image.fromarray(arr)


def state(t):
    """Validate all authored contacts (used before encoding)."""
    if t < CUT_B:
        return barista_ext(t)
    out = barista_int(t)
    fisher(t)
    return out


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    zr = round(z, 3); cr = (round(c[0], 2), round(c[1], 2))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    if t < CUT_B:
        im = static_layer('ext', width, zr, *cr).copy()
        p = Painter(im, zr, off)
        exterior_dynamic(p, t)
        s = barista_ext(t)
        exterior_foreground(p, t, s)
        draw_actor(im, s, zr, off, halo=(255, 236, 205), strength=.75, costume=barista_costume)
    else:
        im = static_layer('int', width, zr, *cr).copy()
        p = Painter(im, zr, off)
        interior_door(p, t)
        table_and_stool(p)
        # props sitting on the table
        if t >= 25.0 and t < 27.35:
            shell(p, SHELL_ON_TABLE[0], SHELL_ON_TABLE[1]-5, 1.0, '#f4c7b4', kind=0)
        if t >= 28.65:
            shell(p, SHELL_ON_SILL[0], SHELL_ON_SILL[1]-1, .86, '#f4c7b4', kind=0)
        sb = barista_int(t)
        sf = fisher(t) if t >= 12.0 else None
        # barista behind the counter until he has walked out from behind it
        behind = sb['hip'][0] > 318
        if behind:
            draw_actor(im, sb, zr, off, strength=.7, costume=barista_costume)
        counter(p)
        # counter-top props
        grinder(p, t, crank_handle(t))
        held_pot = kettle_hold_state(t)
        if not held_pot:
            pot_draw(p, (POT_REST[0]-8, POT_REST[1]-14), 0)
        cup_state = cup_where(t)
        if cup_state[0] == 'counter':
            cup(p, *CUP_ON_COUNTER, level=cup_level(t), steam=cup_steam(t), t=t)
        stool_seat(p)
        if sf is not None:
            p.ellipse((sf['hip'][0]-38, 811, sf['hip'][0]+40, 824), '#4a3726', a=.18)
            draw_actor(im, sf, zr, off, halo=(246, 238, 214), strength=.65, costume=fisher_costume)
        if not behind:
            p.ellipse((sb['hip'][0]-40, 811, sb['hip'][0]+40, 824), '#4a3726', a=.2)
            draw_actor(im, sb, zr, off, strength=.7, costume=barista_costume)
        # props owned by hands are drawn over the hands' actor layer
        if held_pot:
            hx, hy = sb['hand']
            tip = pot_draw(p, (hx+2, hy+2), pour_tilt(t))
            if 9.95 <= t < 11.2:
                tx, ty = tip
                ex, ey = CUP_ON_COUNTER[0], CUP_ON_COUNTER[1]-18
                p.path([('M', tx, ty), ('Q', tx+4, (ty+ey)/2-6, ex, ey)], stroke='#5a3825', width=2.2)
            p.ellipse((hx-5, hy-5, hx+5, hy+5), CORE)
        if cup_state[0] == 'barista':
            hx, hy = sb['hand']
            cup(p, hx, hy+3, tilt=cup_state[1], level=1, steam=.8, t=t)
            p.ellipse((hx-5, hy-3, hx+5, hy+6), CORE)
        elif cup_state[0] == 'table':
            cup(p, *CUP_ON_TABLE, level=1, steam=cup_steam(t), t=t)
        elif cup_state[0] == 'fisher':
            mx, my = point(sf['hand'], sf['farhand'], .5)
            cup(p, mx, my+12, level=1, steam=.6, t=t, saucer=False)
            for h in (sf['hand'], sf['farhand']):
                p.ellipse((h[0]-5, h[1]-5, h[0]+5, h[1]+5), CORE)
        if cup_state[0] == 'fisher' or (20.95 <= t < 23.7):
            pass
        # saucer stays on the table while the cup is lifted
        if cup_state[0] == 'fisher':
            p.poly([(CUP_ON_TABLE[0]-17, CUP_ON_TABLE[1]-1), (CUP_ON_TABLE[0]+17, CUP_ON_TABLE[1]-1),
                    (CUP_ON_TABLE[0]+13, CUP_ON_TABLE[1]+2), (CUP_ON_TABLE[0]-13, CUP_ON_TABLE[1]+2)], '#f1ece0', stroke='#9c8f78', width=.8)
        # shell in a hand
        if sf is not None and 24.55 <= t < 25.0:
            hx, hy = sf['farhand']
            shell(p, hx+2, hy+5, 1.0, '#f4c7b4', kind=0)
        if 27.35 <= t < 28.65:
            hx, hy = sb['hand']
            shell(p, hx-1, hy+5, .9, '#f4c7b4', kind=0)
            p.ellipse((hx-4, hy-4, hx+4, hy+3), CORE)
        g = gull_state(t)
        if g:
            (gx, gy), face, flap = g
            gull(p, gx, gy, flap, face, 1.55)
        # cool air through the open door during the gust
        if 17.55 <= t < 19.2:
            q = clamp((t-17.55)/1.6)
            for i, yy in enumerate((520, 600, 690)):
                x = 20+520*q-i*30
                p.path([('M', x, yy), ('Q', x+40, yy-12, x+95, yy)], stroke='#ffffff', width=1.5, a=.5*math.sin(math.pi*q))
    im = im if im.mode == 'RGB' else im.convert('RGB')
    _draw_titles(im, t, CARDS)
    return im


def cup_where(t):
    if t < 14.60:
        return ('counter', 0)
    if t < 20.30:
        tilt = 0
        if 17.95 <= t < 18.95:
            tilt = keyed(t, [(17.95, 0), (18.14, 30), (18.30, -24), (18.48, 12), (18.62, -5), (18.75, 0)])
        return ('barista', tilt)
    if t < 21.60:
        return ('table', 0)
    if t < 23.70:
        return ('fisher', 0)
    return ('table', 0)


def cup_level(t):
    return ease((t-10.0)/1.1)


def cup_steam(t):
    return ease((t-10.3)/.8)


# (start, end, hit, [(y, size, spans, delay)]) in native 540x960 screen space.
CARDS = [
    dict(start=.20, end=1.08, hit=.45, lines=[(150, 46, [('Opening ', WHITE), ('time.', GOLD)], 0)]),
    dict(start=1.12, end=2.12, hit=1.22, lines=[(150, 64, [('Stuck?', GOLD)], 0)]),
    dict(start=3.95, end=6.30, hit=4.62, lines=[(118, 38, [("We're", WHITE)], 0), (178, 62, [('open!', GOLD)], .55)]),
    dict(start=6.62, end=8.95, hit=7.6, lines=[(118, 38, [('Grind it', WHITE)], 0), (176, 56, [('slow.', GOLD)], .25)]),
    dict(start=9.15, end=11.70, hit=10.0, lines=[(118, 38, [('Pour it', WHITE)], 0), (176, 56, [('slower.', GOLD)], .25)]),
    dict(start=11.95, end=13.90, hit=12.6, lines=[(118, 38, [('First', WHITE)], 0), (176, 58, [('guest.', GOLD)], .2)]),
    dict(start=15.45, end=17.50, hit=17.0, lines=[(118, 38, [('Careful...', WHITE)], 0), (176, 52, [("it's ", WHITE), ('full.', GOLD)], .3)]),
    dict(start=18.78, end=20.70, hit=19.1, lines=[(118, 40, [('Not a', WHITE)], 0), (178, 64, [('drop.', GOLD)], .18)]),
    dict(start=21.95, end=24.35, hit=22.6, lines=[(118, 40, [('Smells like', WHITE)], 0), (178, 60, [('home.', GOLD)], .3)]),
    dict(start=25.95, end=27.95, hit=26.4, lines=[(118, 40, [('See you', WHITE)], 0), (178, 56, [('tomorrow.', GOLD)], .25)]),
    dict(start=29.25, end=33.2, hit=30.05, lines=[(100, 44, [('Same guest.', WHITE)], 0), (158, 56, [('Every morning.', GOLD)], .7)]),
]


# ================================================================ sound

import sound as S  # noqa: E402
from sound import (tt, bp, lp, add, clampf, pan_of, click_metal, clunk, slam, thump, step, whoosh,  # noqa: E402
                   flap, clap_soft, ceramic, bell_ring, creak, grinder_burr, pour, gull_cry, sip, scrape,
                   shell_click, pat, pluck, pad, midi)

def build_effects():
    fx = np.zeros((S.N, 2))
    ys = [shutter_y(i/400) for i in range(0, int(3.4*400))]
    # shutter slat clicks: one per 9px of travel, from the actual shutter curve
    last = ys[0]
    for i, y in enumerate(ys[1:], 1):
        if abs(y-last) >= 9:
            t = i/400
            fast = t > 2.9
            add(fx, click_metal(.05, 1700+S.RNG.uniform(-200, 200)), t, .16 if fast else .11, .1)
            last = y
    add(fx, clunk(.3, 120), 1.17, .32, .1, 'shutter stuck: push 1', 'foley')
    add(fx, clunk(.3, 115), 1.47, .34, .1, 'shutter stuck: push 2', 'foley')
    add(fx, clunk(.25, 140), 2.10, .3, .1, 'hands grab the shutter bar', 'foley')
    add(fx, creak(.3, 150, 120), 2.20, .22, .1, 'shutter sags under weight', 'foley')
    add(fx, whoosh(.25, 600, 4000), 2.95, .25, .2, 'shutter springs up', 'foley')
    add(fx, slam(), 3.12, .45, .1, 'shutter slams into the roll box', 'foley')
    add(fx, thump(.3, 85, .5), 3.30, .55, .05, 'barista lands', 'foley')
    add(fx, step('stone', 1), 3.42, .3, .02, 'stumble', 'foley')
    add(fx, whoosh(.9, 200, 1600), 3.95, .35, -.5, 'gust of sea wind', 'foley')
    add(fx, flap(.35), 4.28, .45, .1, 'awning snaps open', 'foley')
    for at in (4.90, 5.10):
        add(fx, clap_soft(), at, .22, .05, 'dusting off hands', 'foley')
    for k, (at, x) in enumerate(WALK_A.contacts):
        if at < CUT_B:
            add(fx, step('stone', k % 3), at, .26, pan_of(x), 'barista step (pavement)', 'foley')
    # interior
    add(fx, grinder_burr(2.55), 6.45, .30, .35, 'hand grinder', 'foley')
    add(fx, ceramic(.25, 1700), 9.36, .18, .3, 'pot lifted', 'foley')
    add(fx, pour(1.25), 9.95, .30, .45, 'coffee pours into the cup', 'foley')
    add(fx, ceramic(.3, 1650), 11.70, .2, .3, 'pot set down', 'foley')
    for at, kind in zip(DOOR_EVENTS, ['open', 'close', 'bang', 'close', 'open', 'close']):
        pan = -.75
        if kind == 'open':
            add(fx, creak(.45, 170, 240), at, .16, pan, 'door opens', 'foley')
        elif kind == 'close':
            add(fx, thump(.25, 100, .35), at+.4, .28, pan, 'door closes', 'foley')
        else:
            add(fx, slam(.5), at, .32, pan, 'gust bangs the door open', 'foley')
        add(fx, bell_ring(), at+.03, .22 if kind != 'bang' else .3, pan+.05, 'door bell', 'foley')
    for k, (at, x) in enumerate(WALK_F_IN.contacts):
        add(fx, step('wood', k % 3), at, .2, pan_of(x), 'fisherman step (wood)', 'foley')
    add(fx, scrape(.35), 15.55, .22, -.35, 'stool takes his weight', 'foley')
    add(fx, ceramic(.2, 2600), 14.47, .16, .5, 'cup and saucer picked up', 'foley')
    for k, (at, x) in enumerate(WALK_BAR.contacts):
        add(fx, step('wood', (k+1) % 3), at, .2, pan_of(x), 'barista step (wood)', 'foley')
    add(fx, whoosh(1.5, 200, 1500), 17.55, .34, -.6, 'wind through the door', 'foley')
    add(fx, gull_cry(.5, 1350), 17.70, .2, -.4, 'gull cry (in)', 'foley')
    add(fx, gull_cry(.45, 1500), 18.42, .18, .4, 'gull cry (turn)', 'foley')
    t = 17.65
    while t < 19.0:
        g = gull_state(t)
        if g:
            add(fx, flap(.18), t, .14, pan_of(g[0][0]))
        t += .17
    S.CUES.append(dict(time=17.65, duration=1.35, name='gull wing flaps', layer='foley'))
    for at, g in ((18.12, .14), (18.27, .12), (18.42, .1), (18.55, .07)):
        add(fx, ceramic(.12, 2900+S.RNG.uniform(-200, 200)), at, g, .05, 'cup rattles on the saucer', 'foley')
    add(fx, ceramic(.3, 2400), 20.30, .24, -.05, 'cup set on the table', 'foley')
    add(fx, sip(.55), 22.25, .16, -.3, 'sip', 'foley')
    add(fx, ceramic(.25, 2500), 23.70, .2, -.1, 'cup back on the saucer', 'foley')
    add(fx, shell_click(), 25.00, .22, -.12, 'shell set on the table', 'foley')
    add(fx, scrape(.3), 25.45, .18, -.35, 'stool scrape (stands)', 'foley')
    for at in (26.00, 26.24):
        add(fx, pat(), at, .22, 0, 'pat on the arm', 'foley')
    for k, (at, x) in enumerate(WALK_F_OUT.contacts):
        if at < 28.4:
            add(fx, step('wood', k % 3), at, .2*(1-.5*clampf((60-x)/120)), pan_of(x), 'fisherman leaves (step)', 'foley')
    add(fx, shell_click(.1), 27.35, .16, -.05, 'shell picked up', 'foley')
    add(fx, shell_click(.14), 28.62, .24, -.1, 'shell placed on the sill', 'foley')
    add(fx, step('wood', 2), 30.05, .12, .1, 'happy bounce', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    t = np.arange(S.N)/S.SR
    sea = lp(S.RNG.normal(size=S.N), 700)*(.55+.45*np.sin(2*np.pi*.11*t)**2)
    wind = bp(S.RNG.normal(size=S.N), 300, 1400)*(.5+.5*np.sin(2*np.pi*.07*t+1))
    room = lp(S.RNG.normal(size=S.N), 300)
    ext = (t < CUT_B).astype(float)
    # smooth 40 ms crossfade at the cut
    k = int(.04*S.SR); c = int(CUT_B*S.SR)
    ext[c-k:c+k] = np.linspace(1, 0, 2*k)
    door = np.array([door_open(x) for x in t[::480]])
    door = np.interp(t, t[::480], door)
    outside = ext+(1-ext)*(.18+.6*door)
    for ch, ph in ((0, 0), (1, 1.3)):
        amb[:, ch] += sea*.10*outside*(1+.1*math.sin(ph))
        amb[:, ch] += wind*.05*outside
        amb[:, ch] += room*.03*(1-ext)
    for at, g in ((1.0, .05), (5.3, .045)):
        add(amb, gull_cry(.5, 1600), at, g, -.6, 'distant gull', 'ambience')
    S.CUES.append(dict(time=0, duration=S.DUR, name='sea + wind outside; room tone inside; sea swells when the door opens', layer='ambience'))
    return amb


CHORDS = [(62, 66, 69, 74), (59, 62, 66, 71), (55, 59, 62, 67), (57, 61, 64, 69)]


BASS = [38, 35, 31, 33]


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/92

    def section(t0, t1, density, with_bass, with_pad, start_bar=0, gain=1.):
        bar = beat*4
        nb = int(math.ceil((t1-t0)/bar))
        for b in range(nb):
            c = CHORDS[(b+start_bar) % 4]
            bt = t0+b*bar
            if with_pad and bt < t1:
                add(mus, pad([midi(n) for n in c[:3]], min(bar, t1-bt)+.4), bt, .9*gain, 0)
            if with_bass and bt < t1:
                add(mus, pluck(midi(BASS[(b+start_bar) % 4]), 1.6, .4), bt, .55*gain, -.1)
                add(mus, pluck(midi(BASS[(b+start_bar) % 4]+7), .8, .4), bt+2*beat, .3*gain, -.1)
            pattern = [0, 2, 1, 3, 2, 1, 3, 2] if density > 1 else [0, None, 1, None, 2, None, 3, None]
            for i, idx in enumerate(pattern):
                at = bt+i*beat/2
                if idx is None or at >= t1:
                    continue
                pn = 1 if i % 2 else -1
                add(mus, pluck(midi(c[idx]+12), 1.1, .9), at, (.24 if i % 2 == 0 else .17)*gain, .25*pn)
    section(0.0, 6.40, 1, False, False, 0, .9)
    section(6.40, 17.55, 2, True, True, 0, 1.)
    # tension under the gull: one low held note, the band drops out
    t = tt(1.25)
    drone = np.sin(2*np.pi*midi(45)*t)*np.minimum(1, t/.1)*np.minimum(1, (1.25-t)/.3)
    add(mus, lp(drone, 500)*.06, 17.55, 1., 0)
    # resolution on "Not a drop." and the warm second half
    section(18.78, 29.25, 2, True, True, 0, .95)
    # reveal: warm swell and a rising arpeggio, then a long final chord
    add(mus, pad([midi(n) for n in (62, 66, 69, 74)], 4.0), 29.25, 1.6, 0)
    for i, n in enumerate((74, 78, 81, 86, 90)):
        add(mus, pluck(midi(n), 1.6, 1.), 29.3+i*.18, .2, -.4+.2*i)
    add(mus, pad([midi(n) for n in (50, 57, 62, 66)], 3.2), 31.3, 1.4, 0)
    for n in (50, 57, 62, 66, 69, 74):
        add(mus, pluck(midi(n), 3.0, .6), 31.3, .22, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: acoustic plucks in D major, drop-out under the gull, resolve on "Not a drop.", swell on the reveal', layer='music'))
    # fade the very end
    k = int(1.2*S.SR)
    mus[-k:] *= np.linspace(1, 0, k)[:, None]
    return mus


def build_audio(out_dir):
    """Render the episode soundtrack into out_dir; returns (mix path, lufs, true peak)."""
    S.reset(DURATION, 20261214)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    return S.master(fx, amb, mus, out_dir)
