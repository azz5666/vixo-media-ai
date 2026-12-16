"""Эпизод «Vending Kick» (Автомат со снеками): застрявший батончик и наклейка у самого пола.

Hook: the coin goes in, the snack tips forward and stops on the edge. Tap, shake, kick (it hurts);
a second snack bought to knock the first one down gets stuck behind it. He slumps — and sees the
sticker at foot level that was there from frame 0: a boot icon, "KICK HERE". One gentle toe tap:
everything drops. The change clinks out; smug, he puts it straight back in — the loop.
Hidden shell: a shell-shaped candy in the top row.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import Painter, color, clamp, ease, mix, WHITE, GOLD
from poses import point
from actor import UPPER, FORE, CORE
from performance import sample
from typography import draw_titles as _draw_titles
from stage import bump, keyed, K, finish_state, draw_actor, shell, clamp_camera


FPS, DURATION = 60, 20.4
F = -1
GROUND = 816
M = (120, 330, 330, 816)          # machine box x0, y0, x1, y1
SLOT = (305, 560)                 # coin slot
CHANGE = (306, 612)               # change cup
FLAP = (150, 730, 290, 790)       # pickup flap
STICKER = (300, 700)              # 'KICK HERE' sticker near the floor
ROWS = [430, 530, 630]            # shelf lines (snacks sit on these)
COLS = [150, 192, 234, 276]
SNACK_COLORS = ['#e04444', '#3f8fd8', '#f4bd35', '#5cb85c', '#9b59b6', '#ff8a3d']
A_POS = (192, ROWS[2])            # the snack that gets stuck (row 3)
B_POS = (192, ROWS[1])            # the second one, falls onto A and sticks too

T_SPIN_A, T_STUCK_A = -1.0, .25        # frame 0: the snack is already tipping over the edge
TAPS = (1.4, 2.05, 2.65)                # attempt 1: tap, tap, BANG
T_SHAKE0, T_SHAKE1 = -9., -8.
T_COIN2, T_SPIN_B, T_STUCK_B = 3.4, 3.8, 4.8   # attempt 2: buy another one
T_KICK, T_HOP1 = 7.6, 9.6                      # attempt 3: big kick...
SHOVES = ()
T_STUCK_C = 8.05                               # ...knocks a third snack down onto the pile
T_SLUMP, T_SEE = 9.9, 12.0
T_SHOE = 12.7                                  # compares the sticker's boot with his own shoe
T_STAND = 13.7
T_AIM = 14.9
T_TOE, T_DROP = 15.75, 15.95                   # gentle tap right on the sticker -> all three drop
T_GATHER, T_UP = 16.35, 16.85
T_POCKET = 17.15
T_CLINK = 17.3
T_COIN_PICK, T_SMUG, T_INSERT = 17.5, 17.75, 18.55
T_SPIN_N, T_STUCK_N = 18.75, 20.15
SIT = ((394, 788), ((352, 814), (366, 814)))
C_POS = (150, ROWS[0])

H = (402, 672)
FA = ((392, 816), (414, 816))


def KF(hip, torso, hand, far, feet=FA, head=0):
    r = math.radians(torso)
    sh = (hip[0]+107.1*math.cos(r), hip[1]+107.1*math.sin(r))
    fs = (sh[0]-3, sh[1]+2)

    def within(o, tgt):
        d = math.dist(o, tgt)
        lim = UPPER+FORE-1.
        return point(o, tgt, lim/d) if d > lim else tgt
    return K(hip, torso, within(sh, hand), within(fs, far), feet, head, F)


REST = ((384, 664), (414, 666))
COIN_IN = (SLOT[0]+6, SLOT[1]+2)


def keys():
    k = [
        (0.00, KF((404, 676), -84, (372, 640), (420, 650), head=12)),
        (1.0, KF(H, -90, REST[0], REST[1], head=4)),
    ]
    for i, at in enumerate(TAPS):
        k += [(at-.15, KF(H, -96, (306, 506), REST[1], head=-4)),
              (at, KF((400-2*i, 672), -97-2*i, (290-4*i, 510), REST[1], head=-4-3*i))]
    k += [
        (TAPS[2]+.25, KF(H, -90, REST[0], REST[1], head=6)),
        (T_COIN2-.3, KF(H, -92, (352, 580), REST[1], head=0)),
        (T_COIN2, KF(H, -92, COIN_IN, REST[1], head=-2)),
        (T_COIN2+.3, KF(H, -90, REST[0], REST[1], head=-6)),
        (T_STUCK_B+.1, KF((404, 676), -84, (372, 640), (420, 650), head=14)),
        (T_KICK-.5, KF((404, 672), -84, (386, 600), (430, 610), ((392, 816), (430, 770)), -8)),
        (T_KICK, KF((404, 678), -82, (420, 600), (440, 620), ((414, 816), (322, 600)), -10)),
        (T_KICK+.3, KF((404, 640), -88, (376, 600), (420, 610), ((406, 776), (420, 760)), 10)),
        (T_KICK+.7, KF((404, 668), -90, (380, 600), (420, 610), ((404, 812), (428, 770)), 8)),
        (T_KICK+1.1, KF((404, 646), -90, (380, 600), (420, 610), ((404, 786), (428, 760)), 10)),
        (T_KICK+1.5, KF((404, 668), -90, (380, 600), (420, 610), ((404, 812), (428, 770)), 8)),
        (T_HOP1, KF(H, -90, REST[0], REST[1], head=4)),
        (T_SLUMP+.5, KF((398, 730), -98, (384, 704), (408, 712), ((388, 816), (404, 816)), -14)),
        (T_SLUMP+1.0, KF(SIT[0], -96, (374, 768), (398, 772), SIT[1], -18)),
        (T_SEE, KF(SIT[0], -96, (374, 768), (398, 772), SIT[1], -12)),
        (T_SEE+.25, KF(SIT[0], -92, (374, 764), (398, 768), SIT[1], -2)),
        (T_SHOE, KF(SIT[0], -86, (374, 764), (398, 768), SIT[1], -18)),
        (T_SHOE+.45, KF(SIT[0], -86, (374, 764), (398, 768), SIT[1], -18)),
        (T_SHOE+.7, KF(SIT[0], -92, (374, 764), (398, 768), SIT[1], -2)),
        (T_STAND, KF(SIT[0], -92, (374, 764), (398, 768), SIT[1], -2)),
        (T_STAND+.4, KF((398, 730), -100, (380, 700), (408, 710), ((388, 816), (404, 816)), 0)),
        (T_STAND+.8, KF(H, -90, REST[0], REST[1], FA, 4)),
        (T_AIM, KF((406, 672), -86, (384, 640), (420, 640), ((392, 816), (STICKER[0]+44, STICKER[1]+10)), -10)),
        (T_TOE-.25, KF((406, 672), -86, (384, 640), (420, 640), ((392, 816), (STICKER[0]+48, STICKER[1]+8)), -10)),
        (T_TOE, KF((408, 674), -82, (392, 640), (428, 640), ((420, 816), (STICKER[0]+30, STICKER[1]+6)), -10)),
        (T_TOE+.2, KF(H, -90, (382, 640), (420, 640), FA, -6)),
        (T_GATHER, KF((396, 740), -140, (250, 780), (262, 786), ((392, 816), (420, 816)), -10)),
        (T_GATHER+.3, KF((396, 740), -140, (256, 774), (266, 780), ((392, 816), (420, 816)), -10)),
        (T_UP, KF(H, -90, (370, 600), (380, 610), FA, 4)),
        (T_POCKET-.2, KF(H, -90, (396, 650), (404, 652), FA, 2)),
        (T_POCKET+.1, KF(H, -90, REST[0], REST[1], FA, 2)),
        (T_COIN_PICK, KF(H, -96, (CHANGE[0]+4, CHANGE[1]), REST[1], FA, -8)),
        (T_SMUG, KF(H, -90, (360, 560), REST[1], FA, 4)),
        (T_INSERT-.3, KF(H, -90, (360, 560), REST[1], FA, 6)),
        (T_INSERT, KF(H, -92, (SLOT[0]+8, SLOT[1]-1), REST[1], FA, -2)),
        (T_INSERT+.35, KF(H, -90, REST[0], REST[1], FA, 4)),
        (T_STUCK_N-.15, KF(H, -90, REST[0], REST[1], FA, 6)),
        (DURATION, KF((404, 676), -84, (372, 640), (420, 650), head=12)),
    ]
    k.sort(key=lambda x: x[0])
    return k


KEYS = keys()

EXPR = [(0, 'shock'), (.6, 'sad'), (TAPS[0], 'neutral'), (TAPS[2], 'angry'), (T_COIN2-.3, 'smug'),
        (T_STUCK_B, 'shock'), (T_STUCK_B+.5, 'angry'), (T_STUCK_C, 'shock'), (T_KICK+.7, 'sad'),
        (T_SLUMP, 'sad'), (T_SEE, 'shock'), (T_SHOE, 'neutral'), (T_SHOE+.7, 'smug'), (T_AIM, 'smug'),
        (T_DROP, 'shock'), (T_DROP+.3, 'grin'), (T_SMUG, 'smug'), (T_INSERT+.3, 'grin'), (T_STUCK_N, 'shock')]

LOOK = [(0, (-1, -.2)), (TAPS[0], (-1, -.2)), (T_COIN2, (-1, 0)), (T_STUCK_B, (-1, -.2)), (T_KICK, (-1, -.3)),
        (T_STUCK_C, (-1, -.5)), (T_KICK+.7, (.3, -.6)), (T_SLUMP, (-.4, 1)), (T_SEE, (-1, .3)),
        (T_SHOE, (1, 1)), (T_SHOE+.7, (-1, .3)), (T_AIM, (-1, 1)), (T_DROP, (-1, .2)), (T_UP, (1, 0)),
        (T_COIN_PICK, (-1, .4)), (T_SMUG, (1, -.1)), (T_INSERT-.3, (-1, -.2)), (T_STUCK_N-.4, (-1, .2))]


def track(t, ks):
    v = ks[0][1]
    for at, x in ks:
        if t >= at:
            v = x
    return v


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), F)
    s['t'] = t
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    return s


# ================================================================ machine

def machine_shake(t):
    if T_SHAKE0 <= t < T_SHAKE1:
        return 3.5*math.sin((t-T_SHAKE0)*14.3)
    for at in SHOVES:
        if at <= t < at+.35:
            return 4*math.sin((t-at)*40)*(1-(t-at)/.35)
    if T_KICK <= t < T_KICK+.3:
        return 2*math.sin((t-T_KICK)*60)*(1-(t-T_KICK)/.3)
    if T_DROP <= t < T_DROP+.4:
        return 2.5*math.sin((t-T_DROP)*50)*(1-(t-T_DROP)/.4)
    return 0.


def snack(p, x, y, c, ang=0., s=1.):
    """A snack bag standing on a shelf; (x, y) = bottom centre."""
    a = math.radians(ang)
    def tr(dx, dy):
        return x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a)
    w, h = 13*s, 44*s
    p.poly([tr(-w, 0), tr(w, 0), tr(w-1, -h), tr(-w+1, -h)], c, stroke=color(c, '#000000', .35), width=1)
    p.poly([tr(-w+1, -h), tr(w-1, -h), tr(w-3, -h-4), tr(-w+3, -h-4)], color(c, '#000000', .25))
    cx, cy = tr(0, -21)
    p.ellipse((cx-5*s, cy-5*s, cx+5*s, cy+5*s), '#ffffff', a=.8)


def spiral(p, x, y, turn=0.):
    for k in range(5):
        xx = x-14+k*7+3*math.sin(turn+k)
        p.line([(xx, y+2), (xx+4, y-6)], '#b9c2c8', 1.4)


def snack_state(t, which):
    """Returns (x, y, angle) of snack A or B, or None when it is in the pile/hands."""
    if which == 'N':
        if t < T_SPIN_N:
            return None
        q = clamp((t-T_SPIN_N)/(T_STUCK_N-.35-T_SPIN_N))
        u = clamp((t-(T_STUCK_N-.35))/.35)
        return A_POS[0]+16*q+6*u, A_POS[1]-2*u, 38*ease(u)
    if which == 'C':
        if t < T_STUCK_C-.4:
            return C_POS[0], C_POS[1], 0.
        if t < T_DROP:
            q = clamp((t-(T_STUCK_C-.4))/.4)
            return mix(C_POS[0], A_POS[0]+14, q), mix(C_POS[1], A_POS[1]-70, q*q), 70*ease(q)
        q = clamp((t-T_DROP-.08)/.55)
        if q < 1:
            return mix(A_POS[0]+14, 240, q), mix(A_POS[1]-70, FLAP[3]-4, q*q), mix(70, 90, q)
        return None
    base = A_POS if which == 'A' else B_POS
    spin, stuck = (T_SPIN_A, T_STUCK_A) if which == 'A' else (T_SPIN_B, T_STUCK_B)
    if t < spin:
        return (base[0], base[1], 0.) if which == 'A' else None
    if t < stuck-.35:
        q = (t-spin)/(stuck-.35-spin)
        return base[0]+16*q, base[1], 0.
    if which == 'A':
        if t < T_DROP:
            wob = 2*math.sin(t*20)*(bump(t, TAPS[0], .3)+bump(t, TAPS[1], .3)+bump(t, TAPS[2], .3))
            if T_SHAKE0 <= t < T_SHAKE1:
                wob += 9*math.sin((t-T_SHAKE0)*14.3)
            q = clamp((t-(stuck-.35))/.35)
            return base[0]+16+6*q, base[1]-2*q, 38*ease(q)+wob
    else:
        if t < T_DROP:
            q = clamp((t-(stuck-.35))/.35)
            # falls off its shelf and jams on top of A
            x = mix(base[0]+16, A_POS[0]+18, q)
            y = mix(base[1], A_POS[1]-38, q*q)
            return x, y, -50*ease(q)
    q = clamp((t-T_DROP)/.55)
    if q < 1:
        start = snack_state(T_DROP-.001, which)
        dest = (190+(0 if which == 'A' else 32), FLAP[3]-4)
        return mix(start[0], dest[0], q), mix(start[1], dest[1], q*q), mix(start[2], 90, q)
    return None


BONUS = []


def draw_machine(p, t):
    dx = machine_shake(t)
    x0, y0, x1, y1 = M
    p.rect((x0+dx, y0, x1+dx, y1), '#c8363a', stroke='#8d2023', width=2, radius=6)
    p.rect((x0+12+dx, y0+20, x1-56+dx, y1-110), '#bfe4f4', stroke='#8d2023', width=2)
    # back wall of the display, shelves, spirals, snacks
    p.rect((x0+14+dx, y0+22, x1-58+dx, y1-112), '#e8f4fa')
    for i, ry in enumerate(ROWS):
        p.line([(x0+14+dx, ry+2), (x1-58+dx, ry+2)], '#9aa6ad', 2)
        for j, cx in enumerate(COLS):
            spiral(p, cx+dx, ry, t*8 if (i == 2 and j == 1 and (T_SPIN_A <= t < T_STUCK_A or T_SPIN_N <= t < T_STUCK_N)) or
                   (i == 1 and j == 1 and T_SPIN_B <= t < T_STUCK_B) else 0.)
            gone = (i == 2 and j == 1) or (i == 1 and j == 1 and t >= T_STUCK_B-.35) or (i == 0 and j == 0 and t >= T_STUCK_C-.4)
            for bx, by, c, d in BONUS:
                if bx == cx and by == ry and t >= T_DROP+d:
                    gone = True
            if i == 0 and j == 3:
                shell(p, cx+dx, ry-4, 1.4, '#f4c7b4', kind=0)
                continue
            if not gone:
                snack(p, cx+dx, ry, SNACK_COLORS[(i*4+j) % 6])
    # the two troublemakers
    for which, c in (('A', '#f4bd35'), ('B', '#ff8a3d'), ('C', '#e04444')):
        st = snack_state(t, which)
        if st and t < T_DROP+.7:
            snack(p, st[0]+dx, st[1], c, st[2])
    st = snack_state(t, 'N')
    if st:
        snack(p, st[0]+dx, st[1], '#5cb85c', st[2])
    for bx, by, c, d in BONUS:
        q = clamp((t-T_DROP-d)/.5)
        if 0 < q < 1:
            snack(p, bx+dx, mix(by, FLAP[3]-4, q*q), c, 80*q)
    # glass glare
    p.poly([(x0+30+dx, y0+22), (x0+60+dx, y0+22), (x0+20+dx, y1-112), (x0+14+dx, y1-112)], '#ffffff', a=.25)
    # side panel: coin slot, buttons, change cup
    p.rect((x1-50+dx, y0+180, x1-12+dx, y0+300), '#2b2f36', radius=4)
    p.rect((SLOT[0]-3+dx, SLOT[1]-10, SLOT[0]+3+dx, SLOT[1]+10), '#111111')
    for k in range(3):
        for j in range(2):
            p.ellipse((x1-44+j*16+dx, y0+196+k*14, x1-34+j*16+dx, y0+206+k*14), '#d9dde0')
    p.rect((CHANGE[0]-12+dx, CHANGE[1]-6, CHANGE[0]+12+dx, CHANGE[1]+8), '#111111', radius=3)
    # pickup flap
    p.rect((FLAP[0]+dx, FLAP[1], FLAP[2]+dx, FLAP[3]), '#2b2f36', radius=4)
    p.rect((FLAP[0]+6+dx, FLAP[1]+6, FLAP[2]-6+dx, FLAP[1]+26), '#41464f', radius=3)
    # the sticker: a big boot with motion lines and an arrow (readable without words)
    sx, sy = STICKER
    p.rect((sx-28+dx, sy-22, sx+20+dx, sy+26), '#f4bd35', stroke='#8d6a14', width=1.5, radius=3)
    from drawing import font
    p.d.text(p.p((sx-2+dx, sy+19)), 'KICK', font=font(max(1, round(9*p.scale*p.zoom))), anchor='mm', fill=(43, 47, 54, 255))
    p.poly([(sx-14+dx, sy-14), (sx-4+dx, sy-14), (sx-4+dx, sy-2), (sx+10+dx, sy+2), (sx+10+dx, sy+10), (sx-14+dx, sy+10)], '#2b2f36')
    for k in range(3):
        p.line([(sx-24+dx, sy-10+k*7), (sx-18+dx, sy-10+k*7)], '#2b2f36', 1.6)
    p.poly([(sx+12+dx, sy-12), (sx+16+dx, sy-6), (sx+12+dx, sy)], '#c8363a')
    # snacks lying in the flap after the drop
    if t >= T_DROP+.7 and t < T_GATHER+.3:
        for i, c in enumerate(['#f4bd35', '#ff8a3d', '#e04444']):
            snack(p, 186+i*30+dx, FLAP[3]-4, c, 90)


def coin(p, x, y, a=1.):
    p.ellipse((x-5, y-5, x+5, y+5), '#f4d35e', stroke='#a8861c', width=1, a=a)


def draw_coins(p, t, s):
    if T_COIN2-.5 <= t < T_COIN2+.05:
        x, y = s['hand']
        coin(p, x-6, y-1)
    if T_CLINK <= t < T_COIN_PICK:
        q = clamp((t-T_CLINK)/.2)
        coin(p, CHANGE[0], mix(CHANGE[1]-30, CHANGE[1], q))
    if T_COIN_PICK <= t < T_INSERT+.05:
        x, y = s['hand']
        coin(p, x-6, y-1)


def armful(p, t, s):
    if T_GATHER+.3 <= t < T_POCKET+.1:
        a, b = s['hand'], s['farhand']
        c = point(a, b, .5)
        k = 1-clamp((t-T_POCKET+.15)/.25)
        for i, col in enumerate(['#f4bd35', '#ff8a3d', '#e04444']):
            snack(p, c[0]-12+i*12, c[1]+20-(i % 2)*5, col, -8+i*10, .85*k+.01)
        p.ellipse((a[0]-6, a[1]-6, a[0]+6, a[1]+6), CORE)


# ================================================================ set

def backdrop(p):
    p.rect((-20, -20, 560, GROUND), '#d9d2c6')
    for x in range(-20, 560, 60):
        p.rect((x, -20, x+2, GROUND), '#cbc3b5')
    p.rect((-20, 300, 560, 312), '#b7ada0')
    # station-style sign and a poster
    p.rect((380, 200, 520, 250), '#2f6f9f', radius=6)
    p.rect((396, 214, 504, 222), '#e8f1f7')
    p.rect((396, 228, 470, 236), '#e8f1f7')
    p.rect((400, 340, 500, 470), '#f3ead8', stroke='#a89d8c', width=2)
    p.ellipse((430, 360, 470, 400), '#f4bd35')
    p.rect((416, 420, 484, 428), '#c8363a')
    p.rect((416, 436, 470, 444), '#c8363a')
    # floor
    p.rect((-20, GROUND, 560, 980), '#8e8a84')
    for y in (836, 870, 920):
        p.line([(-20, y), (560, y)], '#7f7b76', 1.2)
    p.ellipse((110, GROUND-6, 340, GROUND+8), '#6f6b66', a=.5)


@lru_cache(maxsize=6)
def static_layer(width, z, cx, cy):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#000000')
    off = (270-cx*z, 480-cy*z)
    backdrop(Painter(im, z, off))
    arr = np.asarray(im).astype(np.float32)
    grain = np.random.default_rng(1218).normal(0, 1.1, (h, width, 1))
    xx = np.linspace(-1, 1, width)[None, :, None]
    vign = 1-.07*np.abs(xx)**2
    return Image.fromarray(np.clip(arr*vign+grain, 0, 255).astype('uint8'))


CAM = [(0, (1.9, 322, 610)), (1.0, (1.52, 316, 594)), (T_SEE-.1, (1.52, 316, 594)), (T_SEE+.3, (1.95, 330, 660)),
       (T_STAND+.4, (1.95, 330, 660)), (T_STAND+.9, (1.52, 316, 594)), (T_STUCK_N-.7, (1.52, 316, 594)),
       (DURATION, (1.9, 322, 610))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    sh = 0.
    for at, amp in ((T_KICK, 3.), (T_DROP, 3.)):
        if at <= t < at+.3:
            sh += amp*math.sin((t-at)*70)*(1-(t-at)/.3)
    return z, (x+sh, y)


def state(t):
    s = hero(t)
    snack_state(t, 'A'); snack_state(t, 'B')
    return s


def frame(t, width=1080):
    z, c = clamp_camera(*camera(t))
    zr = round(z, 3); cr = (round(c[0], 2), round(c[1], 2))
    off = (270-cr[0]*zr, 480-cr[1]*zr)
    im = static_layer(width, zr, *cr).copy()
    p = Painter(im, zr, off)
    draw_machine(p, t)
    s = hero(t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#6f6b66', a=.35)
    draw_actor(im, s, zr, off, halo=(250, 244, 232), strength=.7)
    draw_coins(p, t, s)
    armful(p, t, s)
    if .6 <= t < 1.0 or T_KICK <= t < T_KICK+.4:
        q = ((t-.6)/.4) if t < 1.0 else (t-T_KICK)/.4
        cx, cy = STICKER
        p.line([(cx-20+40*q, cy-18), (cx-10+40*q, cy+18)], '#ffffff', 3, .7*math.sin(math.pi*q))
    if T_SEE+.3 <= t < T_TOE-.3:
        q = ((t-T_SEE-.4)*1.8) % 1
        r = 18+12*q
        cx, cy = STICKER
        p.line([(cx+r*math.cos(k*math.pi/12), cy+r*math.sin(k*math.pi/12)) for k in range(25)], GOLD, 2.4, 1-q)
    im = im if im.mode == 'RGB' else im.convert('RGB')
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=.05, end=1.25, hit=.2, lines=[(118, 66, [('Stuck.', GOLD)], 0)]),
    dict(start=T_STUCK_B+.05, end=T_STUCK_B+1.2, hit=T_STUCK_B+.25, lines=[(118, 60, [('Seriously?', GOLD)], 0)]),
    dict(start=T_STUCK_C+.05, end=T_STUCK_C+1.25, hit=T_STUCK_C+.25, lines=[(118, 66, [('THREE?!', GOLD)], 0)]),
    dict(start=T_SMUG, end=T_INSERT+.2, hit=T_SMUG+.15, lines=[(118, 60, [('One ', WHITE), ('more.', GOLD)], 0)]),
]


# ================================================================ sound

import sound as S  # noqa: E402
from sound import (tt, bp, lp, hp, add, fade, noise, thump, whoosh, pat, pluck, pad, midi, click_metal, clunk, step)  # noqa: E402


def whirr(d):
    t = tt(d)
    return fade((np.sign(np.sin(2*np.pi*60*t))*.3+bp(noise(d), 200, 900)*.6)*(.7+.3*np.sin(2*np.pi*4*t)), .03, .05)


def clatter(d=.9):
    x = np.zeros(int(d*S.SR))
    for k in range(9):
        at = S.RNG.uniform(0, d*.7)
        th = thump(.2, S.RNG.uniform(120, 260), .6)
        s = int(at*S.SR)
        x[s:s+len(th)] += th[:len(x)-s]*S.RNG.uniform(.4, 1)
    return fade(x, .001, .1)


def coin_clink(d=.3):
    t = tt(d)
    return fade(sum(a*np.sin(2*np.pi*f*t)*np.exp(-12*t) for f, a in ((3200, 1), (4870, .5), (6900, .3)))*.4, .001, .05)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, clunk(.2, 260), 0.0, .35, -.3, 'snack tips... and stops (frame 0)', 'foley')
    add(fx, pluck(midi(50), .6, .3), 0.0, .22, 0, 'hook sting: stuck', 'foley')
    add(fx, pluck(midi(84), .3, 1.), .62, .06, -.3, 'tiny glint on the sticker', 'foley')
    for i, at in enumerate(TAPS):
        add(fx, click_metal(.05, 2600+i*300) if i < 2 else thump(.25, 140, .7), at, .3+.15*i, -.3, 'tap on the glass' if i < 2 else 'knuckle BANG', 'foley')
    add(fx, coin_clink(), T_COIN2, .3, -.2, 'second coin', 'foley')
    add(fx, whirr(T_STUCK_B-T_SPIN_B), T_SPIN_B, .3, -.3, 'spiral turns', 'foley')
    add(fx, clunk(.25, 230), T_STUCK_B, .35, -.3, 'second snack jams on the first', 'foley')
    add(fx, pluck(midi(46), .7, .3), T_STUCK_B+.03, .2, 0, 'sting: seriously', 'foley')
    add(fx, whoosh(.4, 300, 2500), T_KICK-.25, .35, -.2, 'big kick', 'foley')
    add(fx, clunk(.4, 90), T_KICK, .55, -.3, 'kick hits the glass (nothing)', 'foley')
    add(fx, pluck(midi(40), .5, .2), T_KICK+.05, .2, 0, 'ouch sting', 'foley')
    for at in (T_KICK+.45, T_KICK+.95):
        add(fx, step('stone', 1), at, .3, .1, 'hopping on one foot', 'foley')
    for i, at in enumerate(SHOVES):
        add(fx, thump(.25, 100, .5), at, .4+.1*i, -.3, 'shoulder shove' if i == 0 else None, 'foley')
    add(fx, clunk(.25, 300), T_STUCK_C, .4, -.3, 'third snack jams on top', 'foley')
    add(fx, pluck(midi(43), .8, .3), T_STUCK_C+.03, .22, 0, 'sting: three', 'foley')
    add(fx, thump(.3, 80, .2), T_SLUMP+1.0, .3, -.1, 'slides down onto the floor', 'foley')
    add(fx, pluck(midi(79), .5, 1.), T_SEE+.3, .18, -.2, 'ding: the sticker', 'foley')
    add(fx, thump(.13, 420, .5), T_TOE, .4, -.2, 'gentle tok on the sticker', 'foley')
    add(fx, clatter(.7), T_DROP, .5, -.3, 'all three snacks drop', 'foley')
    add(fx, pat(.1), T_POCKET, .3, .1, 'snacks into the pocket', 'foley')
    for i, n in enumerate((72, 76, 79, 84)):
        add(fx, pluck(midi(n), .6, 1.), T_DROP+.1+i*.08, .15, -.2, 'jackpot arpeggio' if i == 0 else None, 'foley')
    add(fx, coin_clink(), T_CLINK, .35, -.2, 'change clinks out', 'foley')
    add(fx, pluck(midi(76), .4, 1.), T_SMUG, .14, .1, 'smug ding', 'foley')
    add(fx, coin_clink(), T_INSERT, .3, -.2, 'coin back in', 'foley')
    add(fx, whirr(T_STUCK_N-T_SPIN_N), T_SPIN_N, .3, -.3, 'spiral turns', 'foley')
    add(fx, pluck(midi(55), .4, .5), T_STUCK_N-.5, .12, 0, 'uh-oh', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    room = lp(S.RNG.normal(size=S.N), 300)
    hum = np.sin(2*np.pi*55*np.arange(S.N)/S.SR)*.02
    amb += (room*.03+hum)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='hallway tone + machine hum', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/118
    chords = [(57, 60, 64), (53, 57, 60), (55, 59, 62), (52, 56, 59)]
    def section(t0, t1, gain, ch):
        bar = beat*4
        b = 0
        while t0+b*bar < t1:
            c = ch[b % 4]
            bt = t0+b*bar
            add(mus, pad([midi(n) for n in c], min(bar, t1-bt)+.2), bt, .5*gain, 0)
            add(mus, pluck(midi(c[0]-12), 1.0, .4), bt, .4*gain, -.1)
            for i, idx in enumerate([0, 2, 1, 2, 0, 2, 1, 2]):
                at = bt+i*beat/2
                if at < t1:
                    add(mus, pluck(midi(c[idx]+12), .6, 1.), at, (.16 if i % 2 == 0 else .11)*gain, .3*(1 if i % 2 else -1))
            b += 1
    section(0, T_SLUMP+.6, .9, chords)
    add(mus, pad([midi(n) for n in (45, 52, 57)], T_TOE-T_SLUMP-.6), T_SLUMP+.6, .9, 0)
    section(T_DROP, T_STUCK_N-.6, 1., [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)])
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: plucky minor groove, sad pad while he slumps, bright major on the jackpot', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261218)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
