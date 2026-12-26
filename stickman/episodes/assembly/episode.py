"""Stick vs the flat-pack shelf: "1 SCREW LEFT?!"

Frame 0 (cold open): close-up — Stick stares at one tiny golden screw in his fingers while the shelf behind him folds
flat with a crash. Cut to "1 HOUR EARLIER": split-screen — left INSTRUCTIONS (a tidy diagram, step 1-2-3), right ME:
boards upside down, the hammer hits his thumb (OW!), a crooked but standing shelf (DONE!). One screw is left on the
floor (+1?). He shrugs and puts it on top of the shelf. The shelf wobbles and folds flat under the weight of one screw;
the screw bounces back into his hand. The dog has been sitting in the empty shelf box all along and wags.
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
BRAND_Y, BRAND_O = '#ffc531', '#ff7a45'
WOOD, WOOD_D = '#e0b07a', '#8d6e40'

COLD = 1.0
S_HOOK = .4                         # shelf lands in the cold open
T_STEP2, T_STEP3 = 2.0, 3.0
T_HAM = (2.15, 2.38)
T_OW = 2.6
T_DONE = 3.45
T_SPLIT_END = 4.2
T_GLINT = 4.4
T_ZOOM0, T_ZOOM1 = 4.6, 5.15
T_PICK = 5.5
T_LOOK = 5.85
T_SHRUG = 6.1
T_PLACE = 6.45
T_WOB0 = 6.9
T_FALL0, T_FALL = 7.35, 7.75
T_CATCH = 8.05
T_DOG = 8.15
T_END = 8.85
DURATION = 9.75

SH_X, SH_W, SH_H = 270, 80, 200     # the shelf (bottom-left x, width, height)
SCREW_FLOOR = (255, GROUND-3)
BOX = (404, 484)                    # the empty shelf box with the dog
H = (215, 672)
FEET = ((203, GROUND), (227, GROUND))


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


def screen_text(p, xy, text, size, fill=(40, 40, 46, 255)):
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale))), anchor='mm', fill=fill)


# ================================================================ the shelf

def shear(t):
    """Shear angle (degrees) of the assembled shelf: 0 = upright, 55 = folded flat."""
    if t < COLD:
        return mix(14, 55, ease(clamp(t/S_HOOK))**2)
    if t < T_WOB0:
        return 3.
    if t < T_FALL0:
        q = (t-T_WOB0)/(T_FALL0-T_WOB0)
        return 3+7*q*math.sin(q*26)
    q = clamp((t-T_FALL0)/(T_FALL-T_FALL0))
    return mix(3, 55, q*q)


def shelf_pts(a, frac):
    """Left/right points of a horizontal board at height fraction frac."""
    r = math.radians(a)
    dx, dy = -SH_H*frac*math.sin(r), SH_H*frac*math.cos(r)
    return (SH_X+dx, GROUND-dy), (SH_X+SH_W+dx, GROUND-dy)


def board(p, a, b, w=9):
    p.line([a, b], WOOD_D, w+3)
    p.line([a, b], WOOD, w)


def shelf(p, t):
    if COLD <= t < T_STEP2:                                                            # a pile of parts
        for k, (x0, y0, x1, y1) in enumerate(((272, GROUND-6, 352, GROUND-8), (280, GROUND-16, 346, GROUND-14),
                                              (286, GROUND-25, 360, GROUND-30), (270, GROUND-34, 340, GROUND-36))):
            board(p, (x0, y0), (x1, y1), 8)
        for k in range(5):
            p.ellipse((300+k*8, GROUND-4, 304+k*8, GROUND), '#9e9e9e')
        return
    a = shear(t) if not (T_STEP2 <= t < T_STEP3) else 4.
    levels = (.04, .5, 1.) if t >= T_STEP3 or t < COLD else (.04, .5)
    top = 1. if t >= T_STEP3 or t < COLD else .62
    bl, br = shelf_pts(a, 0)
    tl, tr = shelf_pts(a, top)
    board(p, bl, tl, 8)
    board(p, br, tr, 8)
    for f in levels:
        l, r = shelf_pts(a, f)
        board(p, (l[0]-4, l[1]), (r[0]+4, r[1]), 7)
    if T_STEP2 <= t < T_STEP3:                                                         # the top board still on the floor
        board(p, (300, GROUND-5), (372, GROUND-7), 7)


def screw_pos(t, s):
    if t < COLD:
        return s['hand'], -40
    if t < T_SPLIT_END:
        return None, 0
    if t < T_PICK:
        return SCREW_FLOOR, 75
    if t < T_PLACE:
        return s['hand'], -40
    if t < T_FALL:
        l, r = shelf_pts(shear(t), 1.)
        return (mix(l[0], r[0], .4), l[1]-8), 80
    if t < T_CATCH:
        l, r = shelf_pts(55, 1.)
        a = (mix(l[0], r[0], .4), l[1]-8)
        q = (t-T_FALL)/(T_CATCH-T_FALL)
        b = s['hand']
        return (mix(a[0], b[0], q), mix(a[1], b[1], q)-170*math.sin(math.pi*q)), 80+720*q
    return s['hand'], -40


def screw(p, xy, ang, glint=0.):
    x, y = xy
    r = math.radians(ang)
    c, sn = math.cos(r), math.sin(r)

    def R(u, v):
        u, v = u*1.6, v*1.6
        return x+u*c-v*sn, y+u*sn+v*c
    p.poly([R(-3, -2), R(3, -2), R(2.2, 12), R(0, 16), R(-2.2, 12)], '#ffc531', stroke=INK, width=.8)
    for k in range(4):
        p.line([R(-3, 1+k*3), R(3, 3+k*3)], '#b8860b', .7)
    p.poly([R(-6, -2), R(6, -2), R(5, -6), R(-5, -6)], '#ffd54f', stroke=INK, width=.8)
    if glint > 0:
        for k in range(4):
            aa = k*math.pi/2+.4
            p.line([(x+6*math.cos(aa), y-4+6*math.sin(aa)), (x+(6+18*glint)*math.cos(aa), y-4+(6+18*glint)*math.sin(aa))],
                   '#fff59d', 2.5)


# ================================================================ the dog in the box

def heart(p, x, y, r, a):
    p.ellipse((x-r, y-r, x, y), '#e53935', a=a)
    p.ellipse((x, y-r, x+r, y), '#e53935', a=a)
    p.poly([(x-r, y-r*.4), (x+r, y-r*.4), (x, y+r)], '#e53935', a=a)


def dog_box(p, t):
    x0, x1 = BOX
    C, D = '#c58b4a', '#8d5a2b'
    hx, hy = (x0+x1)/2, GROUND-84
    happy = t >= T_DOG
    wag = (14 if happy else 5)*math.sin(t*(18 if happy else 6))
    p.line([(x1-10, GROUND-70), (x1+12, GROUND-98+wag)], D, 5)                        # tail sticks out
    bob = 3*math.sin(t*6)
    p.ellipse((hx-22, hy-20+bob, hx+22, hy+20+bob), C, stroke=INK, width=1.5)
    p.ellipse((hx-26, hy-14+bob, hx-12, hy+10+bob), D)
    p.ellipse((hx+12, hy-14+bob, hx+26, hy+10+bob), D)
    p.ellipse((hx-10, hy-2+bob, hx+10, hy+14+bob), '#e8c18f', stroke=INK, width=1)
    p.ellipse((hx-4, hy+1+bob, hx+4, hy+7+bob), INK)
    for ex in (-9, 9):
        if happy:
            p.line([(ex+hx-4, hy-6+bob), (ex+hx, hy-10+bob), (ex+hx+4, hy-6+bob)], INK, 2)
        else:
            p.ellipse((hx+ex-3, hy-9+bob, hx+ex+3, hy-3+bob), INK)
    p.rect((x0, GROUND-74, x1, GROUND), '#c8a06a', stroke='#8d6e40', width=2)
    p.poly([(x0, GROUND-74), (x0-18, GROUND-96), (x0+6, GROUND-80)], '#b38b55', stroke='#8d6e40', width=1.5)
    p.poly([(x1, GROUND-74), (x1+18, GROUND-96), (x1-6, GROUND-80)], '#b38b55', stroke='#8d6e40', width=1.5)
    for k, f in enumerate((.25, .6)):                                                   # printed shelf icon
        p.line([(x0+24, GROUND-62+44*f), (x1-24, GROUND-62+44*f)], '#8d6e40', 2)
    p.line([(x0+24, GROUND-62), (x0+24, GROUND-18)], '#8d6e40', 2)
    p.line([(x1-24, GROUND-62), (x1-24, GROUND-18)], '#8d6e40', 2)
    if happy:
        for k in range(2):
            q = ((t*.8+k*.5) % 1)
            heart(p, hx-10+k*24, hy-40-40*q, 6, 1-q)


# ================================================================ Stick

def keys():
    hold = KF(H, -96, (262, 532), (180, 600), FEET, 8)
    k = [(0., hold), (COLD-.001, hold),
         (COLD, KF(H, -92, (190, 472), (250, 470), FEET, -8)),                         # board over his head, confused
         (1.5, KF((219, 672), -88, (196, 468), (256, 472), ((207, GROUND), (231, GROUND)), 6)),
         (T_STEP2-.05, KF(H, -90, (196, 470), (252, 470), FEET, 0)),
         (T_STEP2+.08, KF(H, -72, (272, 600), (290, 668), FEET, -4))]
    for at in T_HAM:                                                                    # hammering
        k.append((at-.1, KF(H, -72, (268, 580), (290, 668), FEET, -4)))
        k.append((at, KF(H, -72, (286, 660), (290, 668), FEET, -6)))
    k += [(T_OW-.12, KF(H, -72, (262, 570), (288, 668), FEET, -4)),
          (T_OW, KF(H, -72, (288, 664), (288, 668), FEET, -8)),                         # hits his thumb
          (T_OW+.15, KF((215, 664), -96, (238, 610), (236, 500), ((203, GROUND-10), (227, GROUND-6)), 10)),
          (T_OW+.3, KF(H, -96, (238, 612), (244, 496), FEET, 10)),
          (T_STEP3-.05, KF(H, -92, (238, 640), (240, 520), FEET, 4)),
          (T_DONE-.15, KF((215, 664), -90, (240, 662), (190, 662), ((203, GROUND-8), (227, GROUND-8)), 0)),
          (T_DONE, KF(H, -90, (240, 662), (190, 662), FEET, -4)),                       # proud, hands on hips
          (T_GLINT, KF(H, -90, (240, 662), (190, 662), FEET, -4)),
          (T_GLINT+.25, KF(H, -86, (244, 664), (194, 662), FEET, 14)),                 # looks down at the screw
          (T_PICK-.2, KF((205, 730), -30, (282, 760), (250, 770), ((193, GROUND), (219, GROUND)), 16)),
          (T_PICK, KF((200, 745), -15, SCREW_FLOOR, (262, 800), ((188, GROUND), (214, GROUND)), 18)),
          (T_PICK+.25, KF(H, -88, (262, 560), (200, 640), FEET, 0)),
          (T_LOOK, KF(H, -92, (262, 528), (200, 640), FEET, -10)),                      # holds it up: hm?
          (T_SHRUG, KF(H, -90, (290, 556), (150, 556), FEET, 6)),                       # shrug
          (T_SHRUG+.2, KF(H, -90, (292, 552), (148, 552), FEET, 6)),
          (T_PLACE-.15, KF(H, -82, (290, 600), (200, 640), FEET, -6)),
          (T_PLACE, KF(H, -80, (304, 610), (204, 640), FEET, -8)),                      # puts it on the shelf
          (T_PLACE+.3, KF((205, 672), -90, (230, 662), (182, 662), ((193, GROUND), (217, GROUND)), -2)),
          (T_WOB0, KF((205, 672), -90, (230, 662), (182, 662), ((193, GROUND), (217, GROUND)), -2)),
          (T_FALL0-.05, KF((205, 672), -94, (232, 650), (186, 650), ((193, GROUND), (217, GROUND)), 4)),
          (T_FALL0+.1, KF((200, 668), -100, (160, 500), (250, 500), ((188, GROUND-4), (212, GROUND-4)), 10)),
          (T_FALL, KF((200, 672), -100, (158, 500), (248, 500), ((188, GROUND), (212, GROUND)), 10)),
          (T_CATCH-.1, KF(H, -96, (250, 560), (190, 600), FEET, 6)),
          (T_CATCH, KF(H, -96, (262, 532), (180, 600), FEET, 8)),                       # catches it — frame 0 pose
          (T_DOG+.2, KF(H, -94, (256, 540), (180, 610), FEET, 4)),
          (T_END-.15, KF(H, -92, (236, 640), (190, 640), FEET, 2)),
          (DURATION, KF(H, -92, (236, 642), (190, 642), FEET, 2))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (COLD, 'neutral'), (T_STEP2, 'smug'), (T_OW, 'shock'), (T_OW+.3, 'angry'), (T_STEP3, 'neutral'),
        (T_DONE, 'grin'), (T_GLINT+.2, 'neutral'), (T_LOOK, 'smug'), (T_SHRUG, 'happy'), (T_PLACE+.3, 'grin'),
        (T_WOB0+.1, 'neutral'), (T_FALL0, 'shock'), (T_CATCH+.2, 'tired'), (T_DOG+.2, 'sad')]
LOOK = [(0, (1, -.4)), (COLD, (0, -1)), (T_STEP2, (1, .6)), (T_OW, (1, .5)), (T_OW+.2, (0, -.5)), (T_DONE, (0, 0)),
        (T_GLINT+.2, (1, 1)), (T_LOOK, (1, -.4)), (T_SHRUG, (0, 0)), (T_PLACE-.2, (1, -.3)), (T_FALL0, (1, 0)),
        (T_CATCH, (1, -.4)), (T_DOG, (1, .3))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, S_HOOK, t, amount=.16)
    s = squash(s, T_OW, t, amount=.18)
    s = squash(s, T_DONE, t, amount=.1)
    s = stretch(s, T_FALL0, t, amount=.2)
    s = squash(s, T_FALL, t, amount=.1)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ room & split-screen

def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#5d7fa3')
    for y in range(300, GROUND, 52):
        p.line([(-20, y), (560, y)], '#56779a', 2)
    p.rect((380, 420, 500, 540), '#dceefb', stroke='#f5f5f5', width=6)                  # window, snowy
    p.line([(440, 420), (440, 540)], '#f5f5f5', 4)
    p.line([(380, 480), (500, 480)], '#f5f5f5', 4)
    for k in range(7):
        p.ellipse((390+k*16, 430+(k*37) % 90, 394+k*16, 434+(k*37) % 90), '#ffffff')
    p.rect((-20, GROUND, 560, 980), '#a1887f')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND), (x-20, 980)], '#8d6e63', 1.2)
    shell(p, 160, GROUND+12, 1.5)


def manual(im, t):
    """Left half: the tidy instruction sheet (screen space)."""
    p = Painter(im)
    p.rect((0, 0, 262, 960), '#fffdf3')
    p.rect((14, 196, 248, 246), INK, radius=8)
    screen_text(p, (131, 221), 'INSTRUCTIONS', 24, (255, 255, 255, 255))
    step = 1 if t < T_STEP2 else 2 if t < T_STEP3 else 3
    p.ellipse((22, 270, 82, 330), BRAND_Y, stroke=INK, width=3)
    screen_text(p, (52, 300), str(step), 34, (35, 35, 43, 255))
    ink = (60, 60, 70, 255)

    def man(x, y, arm):
        p.ellipse((x-14, y-110, x+14, y-82), '#ffffff', stroke=ink, width=3)
        p.line([(x, y-82), (x, y-30)], ink, 3)
        p.line([(x, y-30), (x-14, y)], ink, 3)
        p.line([(x, y-30), (x+14, y)], ink, 3)
        p.line([(x, y-70), arm], ink, 3)
        p.line([(x-6, y-94), (x-4, y-94)], ink, 3)
        p.line([(x+4, y-94), (x+6, y-94)], ink, 3)
        p.path([('M', x-6, y-89), ('Q', x, y-84, x+6, y-89)], None, stroke=ink, width=2)
    def outline(p, b, c):
        x0, y0, x1, y1 = b
        p.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], c, 3)
    base = 640
    if step == 1:
        man(80, base, (130, base-70))
        p.rect((132, base-150, 146, base), '#ffffff', stroke=ink, width=3)
        p.rect((190, base-150, 204, base), '#ffffff', stroke=ink, width=3)
        p.line([(150, base-90), (186, base-90)], ink, 2)
        p.poly([(186, base-96), (196, base-90), (186, base-84)], ink)
    elif step == 2:
        man(70, base, (140, base-80))
        outline(p, (150, base-160, 230, base), ink)
        p.line([(150, base-80), (230, base-80)], ink, 3)
        p.line([(118, base-80), (146, base-80)], ink, 4)                               # screwdriver
        p.ellipse((150, base-86, 162, base-74), '#ffffff', stroke=ink, width=2)
        screen_text(p, (190, base-190), 'x4', 26, ink)
    else:
        man(66, base, (100, base-60))
        outline(p, (140, base-200, 230, base), ink)
        for f in (.33, .66):
            p.line([(140, base-200*f), (230, base-200*f)], ink, 3)
        p.ellipse((168, base-260, 204, base-224), '#c8e6c9', stroke='#2e7d32', width=3)
        p.line([(176, base-242), (184, base-234), (197, base-250)], '#2e7d32', 4)
    for k in range(3):                                                                  # step dots
        p.ellipse((96+k*26, 860, 110+k*26, 874), INK if k < step else '#cfd8dc')
    p.rect((262, 0, 270, 960), INK)
    p.rect((290, 196, 376, 246), BRAND_O, radius=8)
    screen_text(p, (333, 221), 'ME', 26, (255, 255, 255, 255))


def pop_word(p, t, at, xy, word, color, dur=.55, size=22):
    if not at <= t < at+dur:
        return
    q = (t-at)/dur
    sz = size*(1+.6*max(0., 1-q*4))
    a = 1 if q < .7 else (1-q)/.3
    world_text(p, (xy[0], xy[1]-20*q), word, sz, (*color, round(255*a)), stroke=2.5)


# ================================================================ camera & frames

CLOSE = (1.65, 255, 610)
SPLIT = (1.3, 207, 600)
CAM = [(COLD, SPLIT), (T_SPLIT_END-.01, SPLIT), (T_SPLIT_END, (1.45, 285, 640)), (T_ZOOM0-.03, (1.5, 280, 650)),
       (T_ZOOM0, (2.0, 240, 690)), (T_ZOOM1, (2.15, 242, 695)), (T_ZOOM1+.01, (1.5, 270, 650)),
       (T_PLACE, (1.5, 270, 640)), (T_WOB0-.05, (1.5, 275, 640)), (T_WOB0, (2.3, 300, 640)),   # zoom on the screw
       (T_FALL0-.02, (2.5, 300, 640)), (T_FALL0, (1.4, 290, 640)), (T_END, (1.42, 290, 632)), (DURATION, (1.48, 290, 630))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((T_OW, 7.), (T_DONE, 4.), (T_FALL, 14.))


def story_frame(t, width=1080, cam=None, shakes=()):
    z, c = clamp_camera(*(cam or camera(t)))
    off = (270-c[0]*z, 480-c[1]*z)
    if COLD <= t < T_SPLIT_END and cam is None:
        # split-screen: the left half is covered by the instruction sheet, so the world is shifted right on purpose
        # (only the covered left edge of the world goes off-screen); Stick sits in the middle of the ME half.
        z = 1.3
        off = (328-H[0]*z, 480-600*z)
    for at, amp in shakes:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    backdrop(p)
    dog_box(p, t)
    shelf(p, t)
    sp, ang = screw_pos(t, s)
    behind = T_PICK <= t < T_PLACE or t < COLD or t >= T_CATCH
    if sp is None:
        pass
    elif not behind:
        screw(p, sp, ang, glint=max(0., 1-abs(t-T_GLINT-.1)*4) if T_GLINT <= t < T_PICK else 0.)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#6d4c41', a=.3)
    draw_actor(im, s, z, off, halo=(93, 127, 163), strength=.7)
    if behind:
        screw(p, sp, ang)
    if COLD <= t < T_STEP2:                                                             # the board, upside down
        board(p, s['hand'], s['farhand'], 8)
    if T_STEP2 <= t < T_OW+.04:                                                         # hammer
        hx, hy = s['hand']
        p.line([(hx, hy), (hx-4, hy-30)], '#6d4c41', 5)
        p.rect((hx-16, hy-40, hx+8, hy-28), '#78909c', stroke=INK, width=1)
    if t >= COLD:
        pop_word(p, t, T_OW, (s['farhand'][0]+34, s['farhand'][1]-34), 'OW!', (255, 197, 49), dur=.7, size=34)
        pop_word(p, t, T_DONE, (SH_X+40, GROUND-SH_H-40), 'DONE!', (255, 197, 49), dur=.7, size=24)
        if T_ZOOM0 <= t < T_ZOOM1:
            q = (t-T_ZOOM0)/(T_ZOOM1-T_ZOOM0)
            world_text(p, (SCREW_FLOOR[0]+34, SCREW_FLOOR[1]-44), '+1?', 24*(1+.5*max(0., 1-q*5)), (255, 197, 49, 255), stroke=2)
        impact(im, (SCREW_FLOOR[0]+30, SCREW_FLOOR[1]-6), t, T_OW, z, off, size=26)
        impact(im, (SH_X-175, GROUND-24), t, T_FALL, z, off, size=44)
        speed_lines(im, t, T_STEP2+.05, T_OW, direction=1)
    else:
        impact(im, (SH_X-175, GROUND-24), t, S_HOOK, z, off, size=44)
    return im


def frame(t, width=1080):
    if t < COLD:
        im = story_frame(t, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shakes=((S_HOOK, 12.),))
    else:
        im = story_frame(t, width, shakes=SHAKES)
        if t < T_SPLIT_END:
            manual(im, t)
    pp = Painter(im)
    if COLD+.04 <= t < 1.8:
        pp.rect((60, 100, 480, 150), BRAND_O, radius=10, a=.92)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(100, 60, [('1 SCREW', WHITE)], 0), (170, 76, [('LEFT?!', GOLD)], .05)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 46, [('1 HOUR EARLIER', WHITE)], 0)]),
    dict(start=T_CATCH+.1, end=DURATION+1, hit=T_CATCH+.15, lines=[(96, 44, [('WHERE DOES THE', WHITE)], 0),
                                                                   (156, 54, [('EXTRA SCREW ', GOLD), ('GO?', WHITE)], .05)]),
]


KEYS = keys()


# ================================================================ sound

import sound as S  # noqa: E402
from sound import tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, click_metal, creak  # noqa: E402


def voice(d, f0, f1, vib=0., lo=200, hi=2400):
    t = tt(d)
    f = f0+(f1-f0)*t/d+vib*np.sin(2*np.pi*7*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k for k in range(1, 6))
    return fade(bp(v, lo, hi)*.5, .02, .06)


def knock(f=180):
    return fade(bp(noise(.08), f, f*6)*.8+clunk(.08, f)*.6, .002, .03)


def crash():
    return fade(lp(noise(.7), 1800)*np.exp(-tt(.7)*5)*.9, .002, .1)


def blip(f=1500, d=.06):
    t = tt(d)
    return fade(np.sin(2*np.pi*f*t)*.5, .003, .02)


def yip():
    t = tt(.14)
    w = np.sin(2*np.pi*(700+400*np.exp(-t*25))*t)
    return fade(bp(w+.2*noise(.14), 400, 3000)*.6, .005, .03)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, creak(.35, 160, 90), 0.0, .5, .3, 'hook: the shelf folds behind him', 'foley')
    add(fx, crash(), S_HOOK, .8, .3, 'shelf crashes flat', 'foley')
    add(fx, thump(.3, 70, .6), S_HOOK, .7, .2, None, 'foley')
    add(fx, voice(.45, 540, 380, vib=20), .1, .24, 0, 'Stick: gasp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 1 hour earlier', 'foley')
    for k, at in enumerate((COLD+.1, 1.35, 1.7)):
        add(fx, knock(140+30*k), at, .4, .3, 'boards clack' if k == 0 else None, 'foley')
    add(fx, blip(1200, .05), T_STEP2, .3, -.5, 'instruction page turn', 'foley')
    add(fx, blip(1400, .05), T_STEP3, .3, -.5, None, 'foley')
    for i, at in enumerate(T_HAM):
        add(fx, knock(320), at, .55, .2, 'hammer knocks' if i == 0 else None, 'foley')
    add(fx, thump(.2, 120, .5), T_OW, .6, .2, 'hammer hits his thumb', 'foley')
    add(fx, voice(.4, 700, 420, vib=30), T_OW+.03, .3, 0, 'Stick: OW! (wordless yelp)', 'voice')
    add(fx, pluck(midi(79), .5, 1.), T_DONE, .3, 0, 'DONE! ding', 'foley')
    add(fx, voice(.3, 380, 520), T_DONE+.05, .2, 0, 'Stick: proud hum (wordless)', 'voice')
    add(fx, blip(3200, .12), T_GLINT+.05, .3, -.2, 'screw glint', 'foley')
    add(fx, whoosh(.3, 400, 2600), T_ZOOM0-.1, .35, 0, 'zoom on the screw', 'foley')
    add(fx, click_metal(.04, 2400), T_PICK, .4, 0, 'picks up the screw', 'foley')
    add(fx, voice(.3, 300, 360), T_LOOK, .2, 0, 'Stick: hm? (wordless)', 'voice')
    add(fx, voice(.35, 420, 300), T_SHRUG, .2, 0, 'Stick: meh (wordless shrug)', 'voice')
    add(fx, click_metal(.03, 3000), T_PLACE, .45, .2, 'tink: screw on the shelf', 'foley')
    add(fx, creak(T_FALL0-T_WOB0, 120, 220), T_WOB0, .55, .3, 'the shelf creaks', 'foley')
    add(fx, crash(), T_FALL, .9, .3, 'shelf folds flat', 'foley')
    add(fx, thump(.35, 60, .7), T_FALL, .75, .3, None, 'foley')
    add(fx, click_metal(.05, 2800), T_CATCH, .45, 0, 'screw lands back in his hand', 'foley')
    add(fx, yip(), T_DOG+.05, .45, -.4, 'dog: happy yip', 'foley')
    add(fx, voice(.6, 260, 170), T_DOG+.3, .22, 0, 'Stick: defeated sigh (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 400)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='quiet room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/120
    t0, b = COLD, 0
    notes = [60, 64, 67, 64, 62, 65, 69, 65]
    while t0 < T_WOB0-.05:
        add(mus, pluck(midi(notes[b % 8]+12), .3, .9), t0, .12, .2*(1 if b % 2 else -1))
        if b % 2 == 0:
            add(mus, pluck(midi(notes[b % 8]-12), .6, .5), t0, .22, 0)
        t0 += beat/2
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64, 69)], DURATION-T_CATCH), T_CATCH, .25, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: perky DIY pluck loop, stops when the shelf '
                       'creaks; soft minor chord after the crash', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261228)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
