"""Stick inside the internet #2: "SKIP IN 5..." (shared pain: unskippable ads, then "Ad 2 of 2").

Frame 0 (cold open): close-up — Stick in shock next to the plate "Ad 2 of 2 · Skip in 30".
"30 SECONDS EARLIER": Stick stands inside a giant video player; his video starts — and an ad slams in: a dancing
sock mascot, BUY SOCKS!, "Skip in 5". 5-4-3-2-1: Stick crouches like a sprinter, dashes and slams SKIP AD — "Ad 2 of 2 ·
Skip in 30". He gives up and sits; the mascot throws him a pair of socks, he puts them on — ORDER PLACED. When the
skip button finally appears he waves it off and dances with the sock. THE AD WON. No real logos or service names.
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
AD_Y = '#fbc02d'

COLD = 1.0
S_HOOK = .3                         # the plate flips to 30 in the cold open
T_AD = 1.5
COUNT0 = 1.9                        # 5 at 1.9, 4 at 2.4 ... 1 at 3.9
T_SKIP = 4.4
T_SLAM = 4.85
T_AD2 = 5.05
T_SIT = 5.9
T_THROW = 6.7
T_SOCKS = 7.25
T_ORDER = 7.55
T_FAST0, T_FINAL = 7.9, 8.4         # time-lapse countdown, then the skip button finally appears
T_DANCE = 8.6
T_END = 9.6
DURATION = 10.5

BOX = (342, 716, 468, 786)          # the skip / countdown plate
COLD_BOX = (306, 600, 432, 660)     # the same plate, framed next to his face in the cold open
H = (262, 672)
FEET = ((250, GROUND), (274, GROUND))
MASCOT = (130, 610)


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


# ================================================================ Stick

C_H = (262, 672)
C_FEET = ((250, GROUND), (274, GROUND))
SIT_H = (258, 742)
SIT_FEET = ((318, GROUND), (340, GROUND))


def keys():
    D = 32

    def KS(hip, torso, hand, far, feet, head=0):
        return KF((hip[0]+D, hip[1]), torso, (hand[0]+D, hand[1]), (far[0]+D, far[1]),
                  tuple((f[0]+D, f[1]) for f in feet), head)
    F = ((218, GROUND), (242, GROUND))
    shock = KF(C_H, -100, (228, 520), (304, 520), C_FEET, 10)
    k = [(0., shock), (COLD-.001, KF(C_H, -100, (226, 516), (306, 516), C_FEET, 12)),
         (COLD, KS((230, 672), -90, (262, 640), (206, 650), F, 0)),                    # happy: watching his video
         (T_AD-.05, KS((230, 672), -90, (262, 640), (206, 650), F, 0)),
         (T_AD+.1, KS((226, 668), -100, (192, 540), (262, 540), ((214, GROUND-4), (238, GROUND-4)), 10)),
         (COUNT0, KS((230, 672), -92, (252, 660), (204, 660), F, 4)),                  # foot taps
         (2.4, KS((230, 672), -92, (254, 658), (206, 662), ((218, GROUND-10), (242, GROUND)), 4)),
         (2.9, KS((230, 672), -92, (252, 660), (204, 660), F, 4)),
         (3.4, KS((232, 712), -60, (300, 760), (250, 770), ((214, GROUND), (262, GROUND)), -10)),   # sprinter crouch
         (T_SKIP-.02, KS((236, 716), -56, (304, 762), (254, 772), ((214, GROUND), (264, GROUND)), -12)),
         (T_SKIP+.2, KF((290, 678), -66, (350, 640), (250, 660), ((270, GROUND-14), (306, GROUND)), -6)),   # dash
         (T_SLAM-.08, KF((310, 694), -52, (380, 700), (280, 660), ((294, GROUND), (334, GROUND)), -8)),
         (T_SLAM, KF((318, 700), -45, (392, 742), (290, 660), ((300, GROUND), (340, GROUND)), -10)),   # SLAM
         (T_AD2+.1, KF((292, 666), -100, (252, 520), (332, 520), ((280, GROUND-6), (304, GROUND-6)), 12)),  # AD 2 OF 2?!
         (T_SIT-.3, KF((268, 672), -92, (298, 640), (238, 650), ((256, GROUND), (280, GROUND)), 4)),
         (T_SIT, KF(SIT_H, -96, (318, 720), (218, 740), SIT_FEET, 8)),                 # sits down, defeated
         (T_THROW+.1, KF(SIT_H, -94, (328, 600), (228, 720), SIT_FEET, -6)),           # catches the socks
         (T_SOCKS-.1, KF((260, 736), -60, (328, 790), (308, 790), SIT_FEET, 8)),       # pulls them on
         (T_SOCKS+.1, KF(SIT_H, -94, (324, 700), (228, 720), SIT_FEET, 4)),
         (T_ORDER-.08, KF(SIT_H, -92, (334, 664), (224, 720), SIT_FEET, -4)),         # taps BUY NOW
         (T_ORDER+.15, KF(SIT_H, -96, (316, 690), (224, 720), SIT_FEET, 0)),
         (T_FINAL+.05, KF((262, 690), -92, (292, 650), (232, 660), ((252, GROUND), (276, GROUND)), 0)),    # stands up
         (T_DANCE-.05, KF(H, -90, (340, 600), (232, 660), FEET, 0)),                   # waves the skip off: nah
    ]
    for n in range(4):                                                                  # dances with the sock
        at = T_DANCE+.25*n
        sway = 1 if n % 2 else -1
        k.append((at, KF((262+8*sway, 676), -90+6*sway, (294+30*sway, 520), (222+30*sway, 520),
                         ((250, GROUND-(10 if sway > 0 else 0)), (274, GROUND-(0 if sway > 0 else 10))), 6*sway)))
    k += [(T_END-.15, KF(H, -90, (294, 640), (238, 650), FEET, 0)),
          (DURATION, KF(H, -90, (294, 642), (238, 652), FEET, 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'shock'), (COLD, 'happy'), (T_AD, 'shock'), (COUNT0, 'tired'), (3.4, 'angry'), (T_SLAM, 'grin'),
        (T_AD2, 'shock'), (T_SIT, 'sad'), (T_THROW+.1, 'neutral'), (T_ORDER, 'happy'), (T_FINAL, 'smug'),
        (T_DANCE, 'grin')]
LOOK = [(0, (1, 0)), (COLD, (1, -.4)), (T_AD, (-1, -.4)), (COUNT0, (1, .4)), (3.4, (1, .3)), (T_AD2, (1, 0)),
        (T_SIT, (0, .6)), (T_THROW, (-1, -.4)), (T_SOCKS, (1, 1)), (T_ORDER, (1, -.4)), (T_FINAL, (1, .2)),
        (T_DANCE, (-1, -.3))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = stretch(s, S_HOOK, t, amount=.14)
    s = stretch(s, T_AD, t, amount=.12)
    s = squash(s, T_SLAM, t, amount=.16)
    s = stretch(s, T_AD2, t, amount=.2)
    s = squash(s, T_SIT, t, amount=.12)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


def socks(p, s, t):
    if t < T_SOCKS:
        return
    for foot, knee in ((s['farfoot'], s['farknee']), (s['foot'], s['knee'])):
        a = foot
        b = (mix(foot[0], knee[0], .62), mix(foot[1], knee[1], .62))
        for k in range(4):
            q0, q1 = k/4, (k+1)/4
            p.line([(mix(a[0], b[0], q0), mix(a[1], b[1], q0)), (mix(a[0], b[0], q1), mix(a[1], b[1], q1))],
                   ['#e53935', '#ffffff', '#ffc531', '#ffffff'][k], 16)
        p.ellipse((a[0]-9, a[1]-6, a[0]+15, a[1]+8), '#e53935', stroke=INK, width=1)


# ================================================================ the video player

def mascot(p, t, at=None):
    x, y = MASCOT if at is None else at
    b = 10*math.sin(t*9)
    r = math.radians(12*math.sin(t*9))
    c, sn = math.cos(r), math.sin(r)

    def R(u, v):
        return x+u*c-v*sn, y+b+u*sn+v*c
    p.poly([R(-30, -90), R(30, -90), R(30, 20), R(70, 40), R(70, 80), R(-10, 80), R(-30, 50)], '#ffffff',
           stroke=INK, width=2.5)
    for k, col in enumerate(('#e53935', '#ffc531', '#e53935')):
        y0 = -80+k*26
        p.poly([R(-30, y0), R(30, y0), R(30, y0+12), R(-30, y0+12)], col)
    p.poly([R(-10, 50), R(70, 50), R(70, 80), R(-10, 80)], '#e53935')
    for ex in (-12, 12):
        ex_, ey_ = R(ex, -38)
        p.ellipse((ex_-7, ey_-7, ex_+7, ey_+7), '#ffffff', stroke=INK, width=1.5)
        p.ellipse((ex_-3, ey_-3, ex_+3, ey_+3), INK)
    mx, my = R(0, -18)
    p.path([('M', mx-12, my-4), ('Q', mx, my+12, mx+12, my-4)], None, stroke=INK, width=2.5)
    for side in (-1, 1):                                                                # waving arms
        sx, sy = R(30*side, -20)
        p.line([(sx, sy), (sx+30*side, sy-30-12*math.sin(t*12+side))], INK, 3)


def player(p, t, cold=False):
    p.rect((-20, -400, 560, 980), '#15161c')
    p.rect((14, 300, 526, GROUND), '#eceff1')                                          # the video area
    if t < T_AD:                                                                       # his video: a cosy title card
        p.rect((14, 300, 526, GROUND), '#b3e5fc')
        p.ellipse((380, 340, 470, 430), '#fff59d')
        for k in range(4):
            p.ellipse((40+k*120, 500+(k % 2)*20, 150+k*120, 560+(k % 2)*20), '#ffffff')
        p.rect((112, 330, 268, 356), '#ffffff', radius=4)
        world_text(p, (190, 343), 'NOW PLAYING: my video', 11, (40, 80, 120, 255))
        p.ellipse((370, 460, 450, 540), '#000000', a=.35)
        p.poly([(398, 480), (398, 520), (430, 500)], '#ffffff')
    else:                                                                               # the AD
        q = clamp((t-T_AD)/.15)
        p.rect((14, 300, 526, GROUND), '#fce4ec')
        for k in range(7):
            p.line([(14+k*80, 300), (14+k*80-120, GROUND)], '#f8bbd0', 18)
        if not cold and not (T_ORDER <= t < T_FINAL+.3) and t < T_DANCE+.6 and not (T_AD2 <= t < T_AD2+.9):
            world_text(p, (280, 440), 'BUY MORE SOCKS!' if t >= T_AD2 else 'BUY SOCKS!', 30*(.6+.4*q),
                       (233, 30, 99, 255), stroke=2)
            world_text(p, (280, 470), '*socks may not fit. or exist.', 12, (150, 100, 120, 255))
        p.rect((112, 330, 238, 356), AD_Y, radius=4)
        world_text(p, (175, 343), 'Ad 2 of 2' if t >= T_SLAM+.1 else 'Ad 1 of 2', 13, (35, 35, 43, 255))
        mascot(p, t)
        if T_THROW <= t < T_FINAL+.3:                                                    # BUY NOW button
            hit = T_ORDER-.08 <= t < T_ORDER+.12
            p.rect((300, 646, 384, 680), '#c2185b' if hit else '#e91e63', stroke=INK, width=2, radius=8)
            world_text(p, (342, 663), 'BUY NOW', 13, (255, 255, 255, 255))
    p.rect((-20, GROUND, 560, 980), '#202128')                                         # control bar = the floor
    prog = clamp((t-T_AD)/9) if t >= T_AD else clamp((t-COLD)/20)
    p.rect((14, GROUND+10, 526, GROUND+18), '#55565e', radius=4)
    p.rect((14, GROUND+10, 14+512*prog, GROUND+18), AD_Y if t >= T_AD else '#e53935', radius=4)
    p.poly([(30, GROUND+34), (30, GROUND+58), (50, GROUND+46)], '#ffffff')
    world_text(p, (100, GROUND+46), '0:0%d' % min(9, int(max(0., t-T_AD))) if t >= T_AD else '0:00', 14,
               (220, 220, 225, 255))
    shell(p, 470, GROUND+48, 1.2)


def plate(p, t, cold=False):
    """The countdown / skip plate at the right edge of the video."""
    x0, y0, x1, y1 = BOX if not cold else COLD_BOX
    if cold:
        p.rect((x0, y0-40, x0+100, y0-10), AD_Y, radius=4)
        world_text(p, (x0+50, y0-25), 'Ad 2 of 2', 13, (35, 35, 43, 255))
    if not cold and (t < T_AD or T_SLAM+.12 <= t < T_AD2):
        return
    if cold:
        n = 30
        label = 'Skip in %d' % n
    elif t < T_SKIP:
        n = max(1, 5-int((t-COUNT0)/.5)) if t >= COUNT0 else 5
        label = 'Skip in %d' % n
    elif t < T_SLAM+.12:
        label = 'SKIP AD  >|'
    elif t < T_FAST0:
        label = 'Skip in %d' % (30-int((t-T_AD2)/.5))
    elif t < T_FINAL:
        label = 'Skip in %d' % max(1, int(mix(26, 1, (t-T_FAST0)/(T_FINAL-T_FAST0))))
    else:
        label = 'SKIP AD  >|'
    hot = label.startswith('SKIP')
    p.rect((x0, y0, x1, y1), '#212121' if not hot else '#ffffff', stroke='#ffffff' if not hot else INK, width=2,
           radius=6, a=.88)
    pop = 1.
    if not hot and not cold and COUNT0 <= t < T_SKIP:
        q = ((t-COUNT0) % .5)/.5
        pop = 1+.35*max(0., 1-q*4)
    world_text(p, ((x0+x1)/2, (y0+y1)/2), label, 17*pop, (255, 255, 255, 255) if not hot else (35, 35, 43, 255))


def order_toast(p, t):
    if not T_ORDER <= t < T_FINAL+.3:
        return
    q = ease(clamp((t-T_ORDER)/.2))
    y = mix(400, 445, q)
    p.rect((120, y-28, 440, y+28), '#43a047', stroke=INK, width=2, radius=10)
    p.line([(142, y), (152, y+10), (170, y-12)], '#ffffff', 5)
    world_text(p, (295, y), 'ORDER PLACED', 22, (255, 255, 255, 255))


def flying_socks(p, t):
    if not T_THROW <= t < T_THROW+.4:
        return
    q = (t-T_THROW)/.4
    x = mix(MASCOT[0]+40, 330, q)
    y = mix(MASCOT[1]-40, 600, q)-80*math.sin(math.pi*q)
    for d in (0, 22):
        p.line([(x+d, y), (x+d, y+36)], '#e53935', 12)
        p.line([(x+d, y+36), (x+d+14, y+42)], '#e53935', 12)


def ad2_banner(im, t):
    if not T_AD2 <= t < T_AD2+.9:
        return
    p = Painter(im)
    q = (t-T_AD2)/.9
    dx = 8*math.sin(q*50)*(1-q)
    p.rect((60+dx, 150, 480+dx, 226), AD_Y, stroke=INK, width=3, radius=10)
    p.d.text(p.p((270+dx, 188)), 'AD 2 OF 2', font=font(round(44*p.scale)), anchor='mm', fill=(35, 35, 43, 255))


# ================================================================ camera & frames

CLOSE = (2.1, 320, 592)
CAM = [(COLD, (1.4, 285, 600)), (T_AD-.02, (1.4, 285, 600)), (T_AD+.05, (1.38, 285, 600)),
       (3.4, (1.45, 290, 630)), (T_SKIP, (1.5, 300, 640)), (T_SLAM, (1.7, 330, 670)), (T_AD2, (1.7, 330, 670)),
       (T_AD2+.15, (1.4, 285, 620)), (T_SIT, (1.45, 285, 640)), (T_ORDER, (1.42, 285, 620)),
       (T_FINAL, (1.42, 290, 630)), (T_DANCE, (1.4, 292, 620)), (T_END, (1.48, 292, 620)), (DURATION, (1.5, 292, 620))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((T_AD, 7.), (T_SLAM, 9.), (T_AD2, 12.), (T_SIT, 4.))


def story_frame(t, width=1080, cam=None, shakes=(), cold=False):
    z, c = clamp_camera(*(cam or camera(t)))
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in shakes:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    tw = T_AD2+.3 if cold else t
    player(p, tw, cold)
    plate(p, t, cold)
    flying_socks(p, t)
    draw_actor(im, s, z, off, halo=(236, 239, 241), strength=.7)
    socks(p, s, t)
    order_toast(p, t)
    if T_DANCE <= t < T_END:                                                            # nah
        q = (t-T_DANCE)
        if q < .6:
            world_text(p, (s['head'][0]+70, s['head'][1]-40-20*q), 'NAH.', 40, (255, 197, 49, round(255*min(1, (.6-q)*4))),
                       stroke=3)
    if t >= COLD:
        impact(im, (BOX[0]+6, BOX[1]+10), t, T_SLAM, z, off, size=24)
        speed_lines(im, t, T_SKIP, T_SLAM, direction=1)
        if T_AD <= t < T_AD+.15:
            Painter(im).rect((-20, -20, 560, 980), '#ffffff', a=.7*(1-(t-T_AD)/.15))
    else:
        impact(im, (COLD_BOX[2]-6, COLD_BOX[1]+4), t, S_HOOK, z, off, size=26)
    return im


def frame(t, width=1080):
    if t < COLD:
        im = story_frame(t, width, cam=(CLOSE[0]+.06*t, (CLOSE[1], CLOSE[2])), shakes=((S_HOOK, 12.),), cold=True)
    else:
        im = story_frame(t, width, shakes=SHAKES)
    ad2_banner(im, t)
    pp = Painter(im)
    if COLD+.04 <= t < 1.8:
        pp.rect((40, 100, 500, 150), BRAND_O, radius=10, a=.92)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=COLD-.05, hit=.05, lines=[(100, 48, [('WHEN THE AD SAYS', WHITE)], 0),
                                                 (172, 72, [('"SKIP IN 5"...', GOLD)], .05)]),
    dict(start=COLD, end=1.8, hit=COLD+.05, lines=[(124, 40, [('30 SECONDS EARLIER', WHITE)], 0)]),
    dict(start=T_DANCE+.6, end=DURATION+1, hit=T_DANCE+.65, lines=[(190, 74, [('THE AD WON.', GOLD)], 0)]),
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


def honk():
    t = tt(.35)
    return fade(np.sign(np.sin(2*np.pi*180*t))*.3*np.exp(-t*3), .005, .05)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, blip(900, .08), 0.0, .4, .3, 'hook: countdown plate', 'foley')
    add(fx, thump(.35, 60, .7), S_HOOK, .7, .3, 'the plate flips to 30', 'foley')
    add(fx, honk(), S_HOOK, .45, .3, None, 'foley')
    add(fx, voice(.5, 520, 360, vib=25), .1, .26, 0, 'Stick: gasp (wordless)', 'voice')
    add(fx, whoosh(.25, 300, 2000), COLD-.05, .4, 0, 'cut: 30 seconds earlier', 'foley')
    add(fx, voice(.3, 380, 480), COLD+.15, .2, 0, 'Stick: happy hum (wordless)', 'voice')
    add(fx, thump(.25, 90, .6), T_AD, .6, 0, 'the ad slams in', 'foley')
    add(fx, voice(.3, 420, 300), T_AD+.08, .22, 0, 'Stick: huh?! (wordless)', 'voice')
    for k in range(5):
        add(fx, blip(1000+80*k, .07), COUNT0+.5*k, .4, .4, 'countdown 5-4-3-2-1' if k == 0 else None, 'foley')
    add(fx, click_metal(.03, 1600), 2.4, .25, -.1, 'foot tap', 'foley')
    add(fx, blip(2200, .12), T_SKIP, .45, .4, 'SKIP AD appears', 'foley')
    add(fx, whoosh(.45, 400, 2600), T_SKIP, .4, .2, 'Stick dashes', 'foley')
    add(fx, thump(.25, 110, .5), T_SLAM, .65, .4, 'SLAM on SKIP', 'foley')
    add(fx, honk(), T_AD2, .5, 0, 'AD 2 OF 2 honk', 'foley')
    add(fx, thump(.35, 60, .7), T_AD2, .6, 0, None, 'foley')
    add(fx, voice(.6, 300, 420, vib=40), T_AD2+.1, .26, 0, 'Stick: noooo (wordless)', 'voice')
    add(fx, thump(.2, 100, .4), T_SIT, .45, 0, 'sits down', 'foley')
    add(fx, voice(.6, 260, 170), T_SIT+.1, .2, 0, 'Stick: defeated sigh (wordless)', 'voice')
    add(fx, whoosh(.3, 500, 2200), T_THROW, .3, -.3, 'mascot throws the socks', 'foley')
    add(fx, click_metal(.03, 2000), T_SOCKS, .3, 0, 'socks on', 'foley')
    add(fx, bell_ring(1.0), T_ORDER, .4, 0, 'ORDER PLACED chime', 'foley')
    for k in range(6):
        add(fx, blip(1400+150*k, .03), T_FAST0+k*.08, .2, .4, 'time-lapse countdown' if k == 0 else None, 'foley')
    add(fx, blip(2200, .12), T_FINAL, .4, .4, 'SKIP AD finally', 'foley')
    add(fx, voice(.3, 330, 260), T_DANCE+.05, .22, 0, 'Stick: nah (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 500)*.025)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='digital hum room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    add(mus, pad([midi(n) for n in (60, 64, 67)], T_AD-COLD), COLD, .2, 0)          # his calm video
    t0, b = T_AD, 0
    jingle = [72, 72, 79, 79, 81, 81, 79, 77, 77, 76, 76, 74, 74, 72]
    while t0 < DURATION-.3:                                                            # the cheesy sock jingle
        if not (T_SIT <= t0 < T_THROW):
            add(mus, pluck(midi(jingle[b % len(jingle)]), .22, 1.), t0, .13, .2*(1 if b % 2 else -1))
            if b % 2 == 0:
                add(mus, pluck(midi(jingle[b % len(jingle)]-24), .4, .5), t0, .2, 0)
        t0 += .2
        b += 1
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: calm pad for his video, then a cheesy sock '
                       'jingle for the ad (pauses when he sits)', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261229)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
