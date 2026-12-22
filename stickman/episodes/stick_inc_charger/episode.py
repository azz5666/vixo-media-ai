"""Эпизод «Stick Inc. #6» (формат 18.12: бытовая ситуация) — When your phone is at 1%.

Hook (frame 0): close-up — Stick's panicked face and his phone, a blinking red "1%" battery. Counter -$2,436.
He runs to the outlet near the floor; the cable is 40 cm long. He can't stand up (the cable yanks him down), sits on
the floor, answers a call with his ear pressed to the wall; the plug pops out — 0%, black screen. He looks up: a 10 m
extension cord has been hanging on the wall the whole time (visible in the wide shot at 1.2 s). Facepalm.
Short CTA (~1.6 s): like = +$1, NEXT: THE ALARM, back to frame 0. Hidden shell: on the floor. Wordless voice.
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
F = -1
GROUND = 816
OUTLET = (112, 724, 138, 760)
PLUG = (125, 742)
COIL = (118, 566)
TABLE = (262, 792, 322, 816)
OINK = (292, 761)
PINK, PINK_D = '#f6a9b8', '#d9788d'
GOLD_C, GOLD_D, GOLD_L = '#f4bd35', '#b8860b', '#ffe58a'
INK = '#23232b'
RED = '#e0453a'
PATTY, PATTY_D = '#7a4a2a', '#4e2c16'
BUN, BUN_D = '#e9b46a', '#b9813c'
CABLE_LEN = 70

T_RUN, T_PLUG, T_TRY, T_YANKD, T_SIT, T_RING, T_EAR, T_POP, T_LOOK, T_FACE = \
    1.1, 1.8, 2.45, 2.7, 3.4, 3.85, 4.1, 6.0, 6.75, 7.35
T_DROP, T_BOING = 7.1, 7.38                               # the 10 m coil falls off its hook onto his head
T_CTA = 8.45
T_THUMB, T_COIN, T_PRESS, T_NEXT, T_YANK = T_CTA+.3, T_CTA+.5, T_CTA+.8, T_CTA+.7, T_CTA+1.3
DURATION = T_CTA+1.6

FA = ((316, 816), (340, 816))
H = (330, 672)
SITF = ((150, 816), (172, 812))
SITH = (214, 790)


def frame0_pose():
    return KF(H, -94, (268, 566), (286, 590), FA, -6)


def keys():
    k = [(0.0, frame0_pose()), (.35, KF(H, -95, (268, 560), (286, 586), FA, -8)),
         (.7, KF(H, -93, (270, 568), (286, 590), FA, -4)), (T_RUN-.1, KF(H, -96, (268, 564), (286, 590), FA, -6)),
         (T_RUN+.15, KF((292, 676), -102, (262, 576), (300, 604), ((276, 800), (306, 816)), -4)),
         (T_RUN+.35, KF((240, 670), -104, (210, 580), (250, 606), ((252, 816), (210, 802)), -6)),
         (T_PLUG-.1, KF((198, 748), -116, (136, 736), (162, 720), ((172, 816), (198, 816)), -14)),   # plugs in
         (T_PLUG+.25, KF((198, 750), -112, (152, 728), (166, 716), ((172, 816), (198, 816)), -10)),
         (T_TRY, KF((206, 694), -100, (164, 702), (246, 624), ((190, 816), (214, 816)), -16)),       # tries to stand
         (T_YANKD, KF((206, 702), -132, (150, 730), (246, 648), ((190, 816), (214, 816)), -32)),    # yanked down
         (3.05, KF((204, 696), -106, (158, 722), (246, 630), ((190, 816), (214, 816)), -22)),
         (T_SIT, KF(SITH, -96, (150, 730), (176, 738), SITF, -12)),                                   # sits on the floor
         (T_RING, KF(SITH, -96, (152, 728), (176, 736), SITF, -8)),
         (T_EAR, KF(SITH, -86, (176, 742), (236, 672), SITF, 6)),                             # phone to the ear
         (5.2, KF(SITH, -80, (180, 744), (244, 668), SITF, 10)),                              # leans away: taut
         (T_POP-.05, KF((220, 790), -74, (184, 744), (252, 666), SITF, 12)),
         (T_POP+.1, KF(SITH, -92, (168, 716), (244, 650), SITF, 8)),                          # plug pops: shock
         (T_LOOK, KF(SITH, -88, (170, 740), (240, 660), SITF, 26)),                           # looks up: 10 m!
         (T_DROP+.15, KF(SITH, -88, (170, 740), (240, 660), SITF, 26)),
         (T_BOING+.05, KF((214, 798), -96, (176, 750), (236, 680), SITF, -10)),             # BOING: squashed
         (T_FACE+.2, KF(SITH, -92, (174, 744), (238, 676), SITF, -4)),
         (T_CTA+.1, KF(SITH, -92, (174, 744), (238, 676), SITF, -4)),
         (T_YANK, KF(SITH, -92, (174, 744), (238, 676), SITF, -4)),
         (T_YANK+.001, frame0_pose()),
         (DURATION, frame0_pose())]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (T_PLUG+.1, 'happy'), (T_TRY, 'neutral'), (T_YANKD, 'angry'), (T_SIT, 'tired'),
        (T_RING, 'shock'), (T_EAR, 'grin'), (5.2, 'happy'), (T_POP, 'shock'), (T_LOOK, 'shock'), (T_BOING, 'tired'),
        (T_YANK+.02, 'shock')]
LOOK = [(0, (-1, .4)), (T_RUN, (-1, .6)), (T_PLUG, (-1, .8)), (T_TRY, (-1, .9)), (T_SIT, (-1, .5)),
        (T_EAR, (-1, 0)), (T_POP, (-1, .6)), (T_LOOK, (-.6, -1)), (T_BOING, (-1, .3)), (T_YANK+.02, (-1, .4))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), F)
    s['t'] = t if .25 < t < DURATION-.4 else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    return s


def KF(hip, torso, hand, far, feet=FA, head=0):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, F)


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


def rot_pts(pts, cx, cy, ang):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx+(x-cx)*ca-(y-cy)*sa, cy+(x-cx)*sa+(y-cy)*ca) for x, y in pts]


def ell(cx, cy, rx, ry, ang=0., n=28):
    pts = [(cx+rx*math.cos(2*math.pi*k/n), cy+ry*math.sin(2*math.pi*k/n)) for k in range(n)]
    return rot_pts(pts, cx, cy, ang) if ang else pts


def world_text(p, xy, text, size, fill=(40, 40, 46, 255)):
    p.d.text(p.p(xy), text, font=font(max(1, round(size*p.scale*p.zoom))), anchor='mm', fill=fill)


def bump_(t, at, w):
    q = (t-at)/w
    return math.sin(math.pi*q) if 0 < q < 1 else 0.


def face_at(s, fw, up):
    """Same face frame as stage.draw_face: fw forward, up along the neck."""
    hx, hy = s['head']
    sx, sy = s['shoulder']
    d = math.hypot(hx-sx, hy-sy) or 1.
    ux, uy = (hx-sx)/d, (hy-sy)/d
    f = 1 if s.get('facing', 1) >= 0 else -1
    fx, fy = -uy*f, ux*f
    if fx*f < 0:
        fx, fy = -fx, -fy
    return hx+fx*fw+ux*up, hy+fy*fw+uy*up


def oink(p, x, y, ang=0., mood='calm', t=0., s=1., mx=-1.):
    """Piggy bank. (x, y) = body centre, ang = rotation (180 = upside down)."""
    def tr(dx, dy):
        a = math.radians(ang)
        dx *= mx
        return x+(dx*math.cos(a)-dy*math.sin(a))*s, y+(dx*math.sin(a)+dy*math.cos(a))*s
    shake = 7*math.sin(t*34) if mood == 'shake' else 0.
    for lx in (-16, -6, 8, 18):
        p.poly([tr(lx-4, 12), tr(lx+4, 12), tr(lx+4, 22), tr(lx-4, 22)], PINK_D)
    body = [tr(26*math.cos(2*math.pi*k/30), 19*math.sin(2*math.pi*k/30)) for k in range(30)]
    p.poly(body, PINK, stroke=PINK_D, width=1.6)
    p.poly([tr(-6, -21), tr(8, -21), tr(8, -17), tr(-6, -17)], INK)               # coin slot
    hx = 27+shake                                                                  # snout on the right (faces Stick)

    def circ(dx, dy, r, c, **kw):
        p.poly(ell(*tr(dx, dy), r*s, r*s, n=16), c, **kw)
    p.poly([tr(hx+2, -8), tr(hx+9, -6), tr(hx+9, 6), tr(hx+2, 8)], '#f48ea4', stroke=PINK_D, width=1.2)
    for ny in (-3, 3):
        circ(hx+5.5, ny, 1.7, PINK_D)
    p.poly([tr(12+shake, -17), tr(4+shake, -27), tr(1+shake, -15)], '#f48ea4', stroke=PINK_D, width=1.2)   # ear
    p.line([tr(-26, -2), tr(-31, -6), tr(-30, 2), tr(-34, 0)], PINK_D, 1.6)       # tail
    ex, ey = 15+shake, -6
    if mood == 'faint':
        for d in (-1, 1):
            p.line([tr(ex-3, ey-3*d), tr(ex+3, ey+3*d)], INK, 1.8)
    else:
        r = 6.2 if mood in ('wide', 'shake') else 4.4 if mood == 'hope' else 3.2
        circ(ex, ey, r, WHITE, stroke=INK, width=1.2)
        circ(ex+1.5, ey+.5, 1.5 if mood in ('wide', 'shake') else 1.7, INK)
        if mood in ('wide', 'shake'):
            p.line([tr(ex+6, ey-10), tr(ex-3, ey-12)], INK, 1.8)              # raised brow
            circ(hx+3, 11, 2.6, INK)                                          # gasping mouth
        if mood == 'hope':
            circ(ex+.8, ey-1.9, .8, WHITE)
    if mood in ('shake', 'wide'):
        yy = 8*((t*1.7) % 1)
        circ(-4, -24+yy, 3.2, '#7cc4ef')
        circ(30, -18+yy*.7, 2.6, '#7cc4ef')
    if mood == 'shake':                                                       # "no-no-no" motion arcs
        p.line([tr(4, -32), tr(16, -40), tr(28, -32)], INK, 3)
        p.line([tr(42, -18), tr(51, -6), tr(42, 6)], INK, 3)


def oink_front(p, x, y, mood='hope', t=0., s=1.4):
    """Oink facing the camera (CTA)."""
    for lx in (-14, 14):
        p.rect((x+(lx-5)*s, y+14*s, x+(lx+5)*s, y+26*s), PINK_D, radius=2)
    p.poly(ell(x, y, 27*s, 23*s), PINK, stroke=PINK_D, width=1.8)
    for d in (-1, 1):
        p.poly([(x+d*14*s, y-17*s), (x+d*25*s, y-31*s), (x+d*25*s, y-12*s)], '#f48ea4', stroke=PINK_D, width=1.3)
    p.rect((x-7*s, y-25*s, x+7*s, y-21*s), INK, radius=1)                           # coin slot on top
    p.poly(ell(x, y+5*s, 10*s, 7.5*s), '#f48ea4', stroke=PINK_D, width=1.3)
    for d in (-1, 1):
        p.poly(ell(x+d*3.6*s, y+5*s, 1.8*s, 2.6*s, n=12), PINK_D)
    for d in (-1, 1):
        ex, ey = x+d*10*s, y-7*s
        r = 5*s
        p.poly(ell(ex, ey, r, r, n=18), WHITE, stroke=INK, width=1.2)
        p.poly(ell(ex, ey+1*s, 2.6*s, 2.6*s, n=14), INK)
        p.poly(ell(ex-1*s, ey-1*s, 1*s, 1*s, n=10), WHITE)
    if mood == 'happy':
        p.line([(x-6*s, y+15*s), (x, y+18*s), (x+6*s, y+15*s)], INK, 1.8)


# ================================================================ props


def thumb_icon(p, x, y, r, on):
    p.ellipse((x-r, y-r, x+r, y+r), '#1e88e5' if on else '#ffffff', stroke='#1565c0', width=2)
    c = '#ffffff' if on else '#1565c0'
    k = r/34
    p.rect((x-18*k, y-2*k, x-9*k, y+18*k), c, radius=2)
    p.poly([(x-6*k, y-2*k), (x+2*k, y-20*k), (x+8*k, y-18*k), (x+6*k, y-4*k), (x+17*k, y-4*k), (x+18*k, y+2*k),
            (x+14*k, y+18*k), (x-6*k, y+18*k)], c)


def cursor(p, x, y, press):
    k = .85 if press else 1.
    pts = [(x, y), (x, y+30*k), (x+8*k, y+22*k), (x+14*k, y+34*k), (x+19*k, y+31*k), (x+13*k, y+20*k), (x+24*k, y+20*k)]
    p.poly(pts, '#ffffff', stroke='#23232b', width=2)


def cta(im, t):
    if t < T_CTA+.1 or t >= T_YANK+.12:
        return
    p = Painter(im)
    q = ease(clamp((t-(T_CTA+.1))/.12))*(1-ease(clamp((t-T_YANK)/.12)))
    lx, ly = 150, 372
    liked = t >= T_THUMB+.06
    rr = 34*(1+.2*bump_(t, T_THUMB, .25))*mix(.5, 1, q)
    thumb_icon(p, lx, ly, rr, liked)
    sub_on = t >= T_PRESS+.12
    press = T_PRESS <= t < T_PRESS+.12
    bx, by, bw, bh = 330, 372, 196*mix(.5, 1, q), 58*mix(.5, 1, q)
    p.rect((bx-bw/2, by-bh/2+(3 if press else 0), bx+bw/2, by+bh/2+(3 if press else 0)),
           '#5f6368' if sub_on else '#cc0000', radius=12)
    p.d.text(p.p((bx, by+(3 if press else 0))), 'SUBSCRIBED' if sub_on else 'SUBSCRIBE',
             font=font(max(1, round(24*p.scale*mix(.5, 1, q)))), anchor='mm', fill=(255, 255, 255, 255))
    gx, gy = bx+bw/2+30, by
    ring = 18*math.sin((t-T_PRESS)*28)*math.exp(-2.5*(t-T_PRESS)) if t >= T_PRESS else 0.
    bell = rot_pts([(gx-17, gy+12), (gx-14, gy-6), (gx-7, gy-17), (gx+7, gy-17), (gx+14, gy-6), (gx+17, gy+12)],
                   gx, gy-20, ring)
    p.poly(bell, '#f4bd35', stroke='#b8860b', width=2)
    p.ellipse((gx-5, gy+10, gx+5, gy+20), '#b8860b')
    if T_CTA+.08 <= t < T_PRESS+.3:
        if t < T_THUMB:
            k = ease(clamp((t-(T_CTA+.08))/(T_THUMB-T_CTA-.08)))
            cx, cy = mix(300, lx, k), mix(560, ly, k)
        elif t < T_PRESS:
            k = ease(clamp((t-T_THUMB-.05)/(T_PRESS-T_THUMB-.05)))
            cx, cy = mix(lx, bx, k), ly
        else:
            cx, cy = bx, by
        cursor(p, cx, cy, abs(t-T_THUMB) < .08 or abs(t-T_PRESS) < .08)
    for at, (x, y) in ((T_THUMB, (lx, ly)), (T_PRESS, (bx, by))):
        if at <= t < at+.4:
            k = (t-at)/.4
            for i in range(8):
                a = i*math.pi/4
                r1, r2 = 50+30*k, 64+50*k
                p.line([(x+r1*math.cos(a), y+r1*math.sin(a)), (x+r2*math.cos(a), y+r2*math.sin(a))], '#f4bd35', 4, 1-k)


def coin_drop(p, t):
    if not T_COIN-.35 <= t < T_COIN+.05:
        return
    q = clamp((t-(T_COIN-.35))/.35)
    x, y = OINK[0], mix(OINK[1]-72, OINK[1]-34, q*q)
    p.poly(ell(x, y, 13, 13, n=20), '#f4bd35', stroke='#b8860b', width=2)
    world_text(p, (x, y), '$', 14, (150, 100, 10, 255))




def patty(p, x, y, ang=0., s=1., flat=1., bite=False, col=None):
    c, d = col or (PATTY, PATTY_D)
    p.poly(ell(x, y, 17*s*flat, 6.5*s/flat, ang, n=20), c, stroke=d, width=1.6)
    for k in (-8, 0, 8):
        a = math.radians(ang)
        px, py = x+k*s*math.cos(a), y+k*s*math.sin(a)
        p.line([(px-2*s, py-1.5*s), (px+2*s, py-1.5*s)], '#3a2010', 1.4, .7)
    if bite:
        p.poly(ell(x-15*s, y-2*s, 7*s, 6*s, n=14), '#f3e7d2')


def burger(p, x, y, s=1.):
    p.poly([(x-20*s, y+2*s), (x+20*s, y+2*s), (x+18*s, y+10*s), (x-18*s, y+10*s)], BUN, stroke=BUN_D, width=1.4)
    patty(p, x, y-2*s, 0, s*1.05)
    p.line([(x-19*s, y-7*s), (x-6*s, y-4*s), (x+6*s, y-8*s), (x+19*s, y-5*s)], '#6dbb4a', 3)
    top = [(x+20*s*math.cos(a), y-8*s-16*s*math.sin(a)) for a in np.linspace(0, math.pi, 14)]
    p.poly(top, BUN, stroke=BUN_D, width=1.4)
    for dx, dy in ((-8, -15), (2, -19), (10, -13)):
        p.ellipse((x+dx*s-1.5, y+dy*s-1, x+dx*s+1.5, y+dy*s+1), '#fff4d8')




# ================================================================ Oink / counter

def oink_state(t):
    x, y = OINK
    if t >= T_CTA and t < T_YANK+.3:
        return x, y, 0., 'front'
    mood = 'calm'
    if t < T_RUN or T_YANKD <= t < T_YANKD+.5 or T_RING <= t < T_POP:
        mood = 'shake' if t < T_RUN else 'wide'
    if T_POP <= t < T_CTA:
        q = ease(clamp((t-T_POP-.3)/.25))
        return x-4*q, y+4*q, mix(0, -180, q), 'faint'
    return x, y, 0., mood


START = -2436


def money(t):
    if t >= DURATION-.3:
        return START                                   # loop seam: same value as frame 0
    return START+1 if t >= T_COIN else START


def fmt(v):
    return ('-$' if v < 0 else '$')+f'{abs(v):,}'


def hud(im, t):
    p = Painter(im)
    cta_on = T_CTA <= t < T_YANK+.12
    v = money(t)
    sc = 1.2*(1+.12*bump_(t, T_COIN, .25)) if cta_on else .9
    w, h = 262*sc, 40*sc
    cy = 262 if cta_on else 252
    x0, y0 = 270-w/2, cy-h/2
    p.rect((x0, y0, x0+w, y0+h), '#1d2a24', a=.8, radius=20*sc)
    p.d.text(p.p((x0+20*sc, cy)), fmt(v), font=font(round(22*sc*p.scale)), anchor='lm', fill=(255, 96, 84, 255))
    p.d.text(p.p((x0+w-18*sc, cy)), '/ $1,000,000', font=font(round(17*sc*p.scale)), anchor='rm',
             fill=(244, 189, 53, 255))
    if T_COIN <= t < T_COIN+.6:
        k = (t-T_COIN)/.6
        p.d.text(p.p((x0+w-40, cy+30+16*k)), '+$1', font=font(round(32*p.scale)), anchor='mm',
                 fill=(120, 230, 120, round(255*(1-k))))


# ================================================================ props

def battery(t):
    """(text, colour, bolt, dark, ringing)."""
    if t >= T_YANK or t < T_PLUG:
        return '1%', '#e53935', False, False, False
    if t < T_POP:
        lv = 2+int(4*clamp((t-T_PLUG)/(T_POP-T_PLUG)))
        return f'{lv}%', '#e53935' if lv < 5 else '#f9a825', True, False, T_RING <= t < T_POP
    if t < T_POP+.35:
        return '0%', '#e53935', False, False, False
    return '', '#000000', False, True, False


def phone_pos(s):
    t = s.get('_T', 0.)
    if T_EAR-.1 <= t < T_YANK:
        hx, hy = s['farhand']                          # held at the back of the head: the face stays visible
        return hx+6, hy-26
    hx, hy = s['hand']
    return hx-4, hy-30


def phone(p, t, s):
    x, y = phone_pos(s)
    txt, col, bolt, dark, ring = battery(t)
    if ring:
        x += 2*math.sin(t*90)
    p.rect((x-20, y-38, x+20, y+38), '#22252c', radius=7)
    p.rect((x-16, y-32, x+16, y+30), '#0b0c10' if dark else '#eef3f8', radius=3)
    if not dark:
        blink = (int(t*4) % 2 == 0) if txt == '1%' else True
        p.rect((x-10, y-14, x+8, y+2), '#ffffff', stroke='#555a63', width=1.6, radius=2)
        p.rect((x+8, y-9, x+11, y-3), '#555a63')
        if blink:
            lv = {'1%': .08, '0%': 0.}.get(txt, .25)
            p.rect((x-8, y-12, x-8+16*max(lv, .06), y), col)
        if bolt:
            p.poly([(x+1, y-16), (x-5, y-6), (x, y-6), (x-3, y+4), (x+5, y-8), (x, y-8)], '#43a047')
        world_text(p, (x, y+14), txt, 11, (229, 57, 53, 255) if txt in ('1%', '0%') else (60, 60, 70, 255))
    if ring:
        for k in (1, 2):
            a = .6*(1-((t*3+k*.5) % 1))
            p.line([(x+24+6*k, y-20), (x+30+6*k, y-8), (x+24+6*k, y+4)], '#1e88e5', 2.5, a)
            p.line([(x-24-6*k, y-20), (x-30-6*k, y-8), (x-24-6*k, y+4)], '#1e88e5', 2.5, a)
    return x, y+38


def cable(p, t, s, end):
    ex, ey = end
    if T_RUN <= t < T_PLUG-.05:                               # dangling with the plug
        px, py = ex-10, ey+46
        p.line([(ex, ey), (ex-6, ey+24), (px, py)], '#f5f5f5', 4)
        p.rect((px-6, py, px+6, py+12), '#e8e8e8', stroke='#9aa0a6', width=1.2)
        return
    if T_PLUG-.05 <= t < T_POP:
        px, py = PLUG
        taut = T_TRY-.1 <= t < T_SIT or 5.0 <= t < T_POP
        mx, my = (px+ex)/2, (py+ey)/2+(0 if taut else 14)
        pts = [(px+(mx-px)*q*2 if q < .5 else mx+(ex-mx)*(q-.5)*2,
                py+(my-py)*q*2 if q < .5 else my+(ey-my)*(q-.5)*2) for q in np.linspace(0, 1, 9)]
        p.line(pts, '#f5f5f5', 4)
        p.rect((px-7, py-7, px+7, py+7), '#e8e8e8', stroke='#9aa0a6', width=1.2)
        if taut:
            for k in (-1, 1):
                p.line([(mx+k*10, my-8), (mx+k*16, my-14)], '#1e88e5', 2.5, .8)
        return
    if T_POP <= t < T_CTA:                                    # plug popped out, flies and lands on the floor
        q = clamp((t-T_POP)/.35)
        px, py = mix(PLUG[0], 156, q), mix(PLUG[1], 806, q)-70*math.sin(math.pi*q)
        p.line([(ex, ey), (mix(ex, px, .5), max(ey, py)+10), (px, py)], '#f5f5f5', 4)
        p.rect((px-6, py-6, px+6, py+6), '#e8e8e8', stroke='#9aa0a6', width=1.2)


def coil(p, t, s=None):
    x, y = COIL
    if T_DROP <= t < T_CTA and s is not None:
        hx, hy = s['head']
        q = clamp((t-T_DROP)/(T_BOING-T_DROP))
        x, y = mix(x, hx, q*q), mix(y, hy+6, q*q)
        if t >= T_BOING:
            k = math.exp(-6*(t-T_BOING))*math.sin((t-T_BOING)*30)
            x, y = hx, hy+10+6*k

    p.line([(x, y-58), (x, y-44)], '#6d6d6d', 4)
    for k in range(6):
        pts = ell(x, y-7, 34-k*1.5, 37-k*2, n=30)
        p.line(pts+[pts[0]], '#ff7043', 4)
    p.rect((x-26, y+18, x+26, y+40), '#ffffff', stroke='#9aa0a6', width=1.5, radius=4)
    world_text(p, (x, y+29), '10 m', 13, (40, 40, 46, 255))
    if not T_DROP <= t < T_CTA:
        p.line([(x+30, y+20), (x+46, y+92), (x+60, y+150)], '#ff7043', 4)
        p.rect((x+52, y+150, x+68, y+168), '#ffb74d', stroke='#9aa0a6', width=1.2)
    if T_LOOK <= t < T_LOOK+.7:
        g = bump_(t, T_LOOK, .7)
        p.glow(x, y, 90*g, '#fff6c0', .8)
        for k in range(8):
            a = k*math.pi/4
            p.line([(x+52*math.cos(a), y+52*math.sin(a)), (x+(52+24*g)*math.cos(a), y+(52+24*g)*math.sin(a))],
                   GOLD_C, 3, g)


def facepalm(p, t, s):
    if T_FACE <= t < T_CTA:
        hx, hy = s['hand']
        p.ellipse((hx-14, hy-12, hx+12, hy+12), '#f7f7f4', stroke='#2a2a33', width=2)


# ================================================================ set

def backdrop(p):
    p.rect((-20, -400, 560, GROUND), '#efe7d8')
    for x in range(-20, 560, 40):
        p.rect((x, -400, x+18, GROUND), '#e8dfcd')
    p.rect((250, 330, 420, 520), '#bfe4f4', stroke='#b08a5a', width=8)           # window
    p.line([(335, 330), (335, 520)], '#b08a5a', 6)
    p.rect((-20, 796, 560, GROUND), '#ffffff', stroke='#d8cfbd', width=2)        # baseboard
    p.rect((-20, GROUND, 560, 980), '#b98d62')
    for x in range(-20, 560, 60):
        p.line([(x, GROUND), (x-30, 980)], '#a87d55', 1.5)
    x0, y0, x1, y1 = OUTLET
    p.rect((x0, y0, x1, y1), '#ffffff', stroke='#9aa0a6', width=2, radius=3)
    for dy in (8, 22):
        p.rect((x0+8, y0+dy, x0+10, y0+dy+6), '#555a63')
        p.rect((x1-10, y0+dy, x1-8, y0+dy+6), '#555a63')
    x0, y0, x1, y1 = TABLE
    p.rect((x0, y0, x1, y1), '#c49a6c', stroke='#8f6b45', width=2)
    p.rect((x0-6, y0-8, x1+6, y0+6), '#d6ad7f', stroke='#8f6b45', width=2)


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    pp = Painter(im, z, off)
    backdrop(pp)
    shell(pp, 380, 846, 1.2)
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1225).normal(0, 1.1, (h, width, 1))
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.07*np.abs(xx)**2
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


C0 = (3.0, 312, 548)
CAM = [(0, C0), (T_RUN, (3.05, 312, 548)), (T_RUN+.15, (1.55, 225, 610)), (T_PLUG-.15, (1.6, 215, 615)),
       (T_PLUG+.1, (2.3, 195, 670)), (T_TRY-.05, (2.3, 195, 670)), (T_TRY+.1, (1.9, 205, 620)), (3.2, (1.9, 205, 620)),
       (T_SIT+.05, (2.3, 205, 680)), (T_EAR+.1, (2.5, 215, 670)), (T_POP-.1, (2.7, 205, 680)),
       (T_POP+.05, (2.1, 195, 660)), (T_LOOK-.05, (2.1, 195, 660)), (T_LOOK+.1, (1.9, 175, 620)),
       (T_BOING-.02, (1.9, 175, 620)), (T_BOING+.1, (2.6, 215, 660)), (T_CTA-.02, (2.7, 215, 660)),
       (T_CTA+.05, (3.0, 340, 700)), (T_YANK, (3.1, 340, 700)), (DURATION-.12, C0), (DURATION, C0)]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    sh = 0.
    for at, amp in ((0., 4.), (T_PLUG, 3.), (T_YANKD, 7.), (T_POP, 8.), (T_BOING, 10.), (T_COIN, 3.)):
        if at <= t < at+.35:
            sh += amp*math.sin((t-at)*60)*(1-(t-at)/.35)
    return z, (x+sh, y+sh*.5)


def state(t):
    return hero(t)


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    zr = round(z, 3); cr = (round(c[0], 2), round(c[1], 2))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    im = static_layer(width, zr, *cr).copy()
    p = Painter(im, zr, off)
    s = hero(t)
    s['_T'] = t
    if not T_DROP <= t < T_CTA:
        coil(p, t)
    ox, oy, oa, om = oink_state(t)
    if om == 'front':
        oink_front(p, ox, oy-4*bump_(t, T_COIN, .25), 'happy' if t >= T_COIN else 'hope', t)
    else:
        oink(p, ox, oy, oa, om, t, 1.3)
    coin_drop(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#7a5a3a', a=.3)
    draw_actor(im, s, zr, off, halo=(246, 240, 228), strength=.7)
    end = phone(p, t, s)
    cable(p, t, s, end)
    if T_DROP <= t < T_CTA:
        coil(p, t, s)
    im = im if im.mode == 'RGB' else im.convert('RGB')
    hud(im, t)
    cta(im, t)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=T_RUN-.05, hit=.05, lines=[(186, 28, [('STICK INC. #6', WHITE)], 0),
                                                   (124, 96, [('1%', '#ff5a4e'), ('.', WHITE)], 0)]),
    dict(start=T_BOING, end=T_CTA-.05, hit=T_BOING+.05, lines=[(124, 84, [('10 ', WHITE), ('m.', GOLD)], 0)]),
    dict(start=T_CTA+.05, end=T_YANK, hit=T_COIN, lines=[(150, 56, [('LIKE', GOLD), (' = +$1', WHITE)], 0)]),
    dict(start=T_NEXT, end=T_YANK+.1, hit=T_NEXT+.1, lines=[(470, 40, [('NEXT: ', WHITE), ('THE ALARM', GOLD)], 0)]),
    dict(start=DURATION-.3, end=DURATION+1, hit=DURATION+1, lines=[(186, 28, [('STICK INC. #6', WHITE)], 0),
                                                                   (124, 96, [('1%', '#ff5a4e'), ('.', WHITE)], 0)]),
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


def flutter(d=1.):
    t = tt(d)
    return fade(bp(noise(d), 200, 900)*(.5+.5*np.sign(np.sin(2*np.pi*24*t)))*.5, .05, .2)


def rustle(d=.3):
    t = tt(d)
    return fade(bp(noise(d), 1500, 6000)*np.exp(-6*t)*.6, .005, .05)


def buzzer(d=.45):
    t = tt(d)
    return fade(np.sign(np.sin(2*np.pi*110*t))*.25+np.sign(np.sin(2*np.pi*116*t))*.25, .005, .05)


def kaching(fx, at, label):
    add(fx, click_metal(.05, 2000), at, .4, 0, label, 'foley')
    add(fx, bell_ring(.9, 2637), at+.06, .35, 0, None, 'foley')
    add(fx, bell_ring(.7, 3136), at+.1, .25, 0, None, 'foley')


def cha_down(fx, at, label):
    for i, n in enumerate((76, 72, 67)):
        add(fx, pluck(midi(n), .3, 1.), at+i*.07, .16, .2, label if i == 0 else None, 'foley')




def beep(d=.09, f=1100):
    t = tt(d)
    return fade(np.sign(np.sin(2*np.pi*f*t))*.25, .003, .01)


def steps(d):
    t = tt(d)
    return bp(noise(d), 150, 900)*(np.sin(2*np.pi*9*t) > .6)*.8


def twang(d=.4, f=180):
    t = tt(d)
    return fade(np.sin(2*np.pi*f*t*(1+.3*np.exp(-8*t)))*np.exp(-6*t)*.6, .002, .05)


def ringtone(d):
    t = tt(d)
    notes = np.array([1318, 1568, 1318, 1046])
    idx = (t*8).astype(int) % 4
    return fade(np.sin(2*np.pi*notes[idx]*t)*(np.sin(2*np.pi*4*t) > -.3)*.3, .01, .05)


def buzz(d):
    t = tt(d)
    return fade(lp(np.sign(np.sin(2*np.pi*120*t)), 400)*(np.sin(2*np.pi*2.5*t) > 0)*.4, .01, .05)


def powerdown(d=.5):
    t = tt(d)
    f = 800*np.exp(-5*t)+60
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.4, .005, .1)


def slap(d=.12):
    t = tt(d)
    return fade(bp(noise(d), 800, 5000)*np.exp(-35*t), .001, .02)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 70, .6), 0.0, .6, 0, 'hook sting on frame 0', 'foley')
    for i in range(3):
        add(fx, beep(), .02+i*.25, .5, 0, 'low-battery beep: 1%' if i == 0 else None, 'foley')
    add(fx, voice(.35, 420, 560), .3, .26, 0, 'Stick: panicked whimper (wordless)', 'voice')
    add(fx, steps(.6), T_RUN, .55, -.3, 'runs to the outlet', 'foley')
    add(fx, click_metal(.05, 2400), T_PLUG-.05, .5, -.4, 'plug clicks into the outlet', 'foley')
    for i, n in enumerate((76, 83)):
        add(fx, pluck(midi(n), .3, 1.), T_PLUG+.05+i*.08, .2, -.3, 'charging chime' if i == 0 else None, 'foley')
    add(fx, voice(.3, 260, 360), T_PLUG+.15, .2, 0, 'Stick: relieved ahh (wordless)', 'voice')
    add(fx, twang(), T_YANKD-.05, .55, -.3, 'TWANG: the short cable yanks him down', 'foley')
    add(fx, voice(.3, 300, 200), T_YANKD, .25, 0, 'Stick: oof (wordless)', 'voice')
    add(fx, thump(.2, 100, .3), T_SIT, .4, -.2, 'sits down on the floor', 'foley')
    add(fx, voice(.5, 220, 180), T_SIT+.1, .18, 0, 'Stick: resigned sigh (wordless)', 'voice')
    add(fx, ringtone(T_EAR-T_RING+.3), T_RING, .35, -.3, 'phone rings', 'foley')
    add(fx, buzz(T_POP-T_RING), T_RING, .25, -.3, 'phone vibrates', 'foley')
    add(fx, voice(.8, 260, 300, vib=12, lo=200, hi=1500), T_EAR+.4, .2, -.2, 'Stick: mumbles into the phone (wordless)', 'voice')
    add(fx, click_metal(.06, 1800), T_POP, .6, -.4, 'POP: the plug falls out', 'foley')
    add(fx, powerdown(), T_POP+.3, .45, -.2, 'phone powers off: 0%', 'foley')
    add(fx, voice(.3, 420, 300), T_POP+.15, .26, 0, 'Stick: shocked gasp (wordless)', 'voice')
    add(fx, bell_ring(.9, 2637), T_LOOK, .3, -.5, 'TING: the 10 m extension cord glints on the wall', 'foley')
    add(fx, whoosh(.3, 400, 1800), T_DROP, .35, -.3, 'the 10 m coil slips off its hook', 'foley')
    add(fx, twang(.6, 110), T_BOING, .7, 0, 'BOING: the coil lands on his head', 'foley')
    add(fx, voice(.5, 230, 160), T_BOING+.2, .2, 0, 'Stick: deadpan groan (wordless)', 'voice')
    add(fx, whoosh(.25, 600, 2500), T_CTA, .25, 0, 'cut to Oink: whoosh', 'foley')
    add(fx, click_metal(.05, 1500), T_THUMB, .5, -.2, 'LIKE click', 'foley')
    add(fx, bell_ring(.9, 2093), T_COIN, .45, 0, 'CLINK: coin into Oink, +$1', 'foley')
    add(fx, click_metal(.05, 1500), T_PRESS, .4, .2, 'SUBSCRIBE click', 'foley')
    add(fx, whoosh(.3, 300, 2500), T_YANK, .4, -.3, 'whip back to frame 0 (loop)', 'foley')
    add(fx, beep(), DURATION-.08, .45, 0, None, 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    room = lp(S.RNG.normal(size=S.N), 300)
    amb += (room*.02)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/132
    chords = [(57, 60, 64), (53, 57, 60), (55, 59, 62), (52, 55, 59)]
    t0, b = 0., 0
    while t0 < T_POP-.05:
        c = chords[b % 4]
        add(mus, pluck(midi(c[0]-12), .8, .5), t0, .4, 0)
        for i, idx in enumerate([0, 2, 1, 2]):
            at = t0+i*beat/2
            if at < T_POP-.05:
                add(mus, pluck(midi(c[idx]+12), .35, 1.), at, .12, .3*(1 if i % 2 else -1))
        t0 += beat*2
        b += 1
    for i, n in enumerate((72, 76, 79, 84, 88)):
        add(mus, pluck(midi(n), .5, 1.), T_CTA+.05+i*.12, .15, .2*(-1)**i)
    S.CUES.append(dict(time=T_CTA, duration=DURATION-T_CTA, name='short CTA jingle', layer='music'))
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: nervous pluck groove until the plug pops; '
                       'silence for the 0% and the facepalm; short jingle on the call to action', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261222)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
