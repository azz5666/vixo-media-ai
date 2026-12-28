"""Mini-game: "WHO ATE THE LAST COOKIE?" (shared pain: someone always eats the last cookie). Biscuit's twist.

Frame 0: "WHEN SOMEONE EATS THE LAST COOKIE..." + WHO DID IT? + a 3-2-1 timer. Kitchen, an empty cookie jar; Stick shakes it
(he has a milk moustache — a decoy). Biscuit sits politely, smug. Honest clues findable on a phone: crumbs on Biscuit's
snout, a crumb trail from the jar to him, half a cookie behind his tail. TIME'S UP — split-screen EVIDENCE #1 / #2.
Twist: Stick points: BISCUIT! — puppy eyes — Stick melts and hands him a cookie from his secret stash. Biscuit winks.
BISCUIT WON AGAIN. Signature ending: stage.cap_fix + stick_logo.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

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
BRAND_Y, BRAND_O = '#ffc531', '#ff7a45'
COOKIE, CHIP = '#d9a35b', '#5d4037'

T_SHAKE = .25
T_UP = 3.0
T_ANS = 3.3
T_SPLIT1 = 4.35
T_POINT = 4.95
T_EYES = 5.5
T_MELT = 5.95
T_GIVE = 6.45
T_WINK = 6.95
T_WON = 7.1
T_END = 8.1
DURATION = 9.0

DOG = (402, GROUND)
DS = 1.35                            # Biscuit's scale
H = (170, 672)
FEET = ((158, GROUND), (182, GROUND))
JAR = (70, 588)                     # bottom-centre of the jar on the counter
COUNTER_Y = 600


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


def snout():
    """Biscuit's snout (sitting, looking left) in world coordinates."""
    hx, hy = DOG[0]-32*DS, DOG[1]-52*DS
    return hx-20*DS, hy+6*DS


def tail_cookie():
    return DOG[0]+36*DS, DOG[1]-8


# ================================================================ Stick

def keys():
    k = [(0., KF(H, -90, (220, 520), (130, 600), FEET, -6)),                         # holds the jar up
         (T_SHAKE, KF(H, -92, (224, 500), (128, 600), FEET, -10)),                    # shakes it: empty!
         (.5, KF(H, -90, (220, 516), (130, 600), FEET, -4)),
         (.75, KF(H, -92, (224, 504), (128, 600), FEET, -10)),
         (1.1, KF(H, -90, (222, 560), (130, 610), FEET, 4)),
         (1.8, KF((176, 672), -96, (150, 580), (120, 620), ((164, GROUND), (188, GROUND)), 8, -1)),   # looks left
         (2.5, KF(H, -88, (232, 620), (140, 640), FEET, -6)),
         (T_UP, KF(H, -96, (128, 560), (204, 560), FEET, 8)),                         # shrug
         (T_POINT-.15, KF((200, 672), -90, (240, 620), (150, 640), ((188, GROUND), (212, GROUND)), 0)),
         (T_POINT, KF((214, 672), -84, (316, 580), (170, 660), ((202, GROUND), (226, GROUND)), -4)),   # BISCUIT!
         (T_EYES, KF((214, 672), -86, (312, 590), (170, 660), ((202, GROUND), (226, GROUND)), -2)),
         (T_MELT, KF((214, 678), -94, (252, 640), (180, 640), ((202, GROUND), (226, GROUND)), 10)),    # melts
         (T_GIVE-.35, KF((214, 674), -90, (150, 700), (190, 660), ((202, GROUND), (226, GROUND)), 2)),  # secret stash
         (T_GIVE, KF((226, 690), -72, (318, 700), (190, 660), ((210, GROUND), (238, GROUND)), -8)),    # hands it over
         (T_WINK, KF((214, 672), -90, (250, 650), (180, 650), ((202, GROUND), (226, GROUND)), 0)),
         (DURATION, KF((214, 672), -90, (250, 652), (180, 652), ((202, GROUND), (226, GROUND)), 0))]
    k.sort(key=lambda x: x[0])
    return k


FACING = [(0, 1), (1.8, -1), (2.5, 1)]
EXPR = [(0, 'shock'), (1.1, 'angry'), (1.8, 'neutral'), (T_UP, 'sad'), (T_ANS, 'shock'), (T_POINT, 'angry'),
        (T_MELT, 'happy'), (T_WINK, 'tired')]
LOOK = [(0, (0, -1)), (1.1, (1, .3)), (1.8, (-1, 0)), (2.5, (1, .5)), (T_UP, (0, -1)), (T_POINT, (1, .5)),
        (T_MELT, (1, .6)), (T_WINK, (0, 0))]


def hero(t):
    s = finish_state(sample(t, KEYS, knee_bend=1), track(t, FACING))
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(t, EXPR)
    s['look'] = track(t, LOOK)
    s['cap'] = True
    s = squash(s, T_SHAKE, t, amount=.14)
    s = stretch(s, T_POINT, t, amount=.12)
    s = squash(s, T_MELT, t, amount=.12)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ kitchen

def cookie(p, x, y, r=12, half=False):
    if half:
        p.path([('M', x-r, y), ('Q', x-r, y-r*1.4, x, y-r), ('Q', x+r*.3, y, x, y+r), ('Q', x-r, y+r*1.2, x-r, y)],
               COOKIE, stroke='#8d5a2b', width=1.2)
    else:
        p.ellipse((x-r, y-r, x+r, y+r), COOKIE, stroke='#8d5a2b', width=1.2)
    for dx, dy in ((-4, -3), (3, 2), (-2, 5), (5, -5)):
        if half and dx > 0:
            continue
        p.ellipse((x+dx*r/12-2, y+dy*r/12-2, x+dx*r/12+2, y+dy*r/12+2), CHIP)


def jar(p, t, held=None):
    x, y = JAR if held is None else held
    p.rect((x-30, y-70, x+30, y), '#e3f2fd', stroke='#90a4ae', width=2.5, radius=10, a=.85)
    p.rect((x-24, y-12, x+24, y-4), '#e0c08a', a=.6)                                   # crumbs at the bottom
    p.rect((x-26, y-48, x+26, y-26), '#ffffff', radius=4)
    world_text(p, (x, y-37), 'COOKIES', 9, (180, 90, 60, 255))


def kitchen(p, t):
    p.rect((-20, -400, 560, GROUND), '#fff3e0')
    for y in range(320, COUNTER_Y, 40):                                                # tiles
        p.line([(-20, y), (560, y)], '#f3e0c8', 1.5)
    for x in range(-20, 560, 40):
        p.line([(x, 320), (x, COUNTER_Y)], '#f3e0c8', 1.5)
    p.rect((-20, 300, 560, 320), '#d7ccc8')
    p.rect((300, 360, 450, 470), '#b3e5fc', stroke='#ffffff', width=6)                 # window
    p.line([(375, 360), (375, 470)], '#ffffff', 4)
    p.rect((-20, COUNTER_Y, 560, COUNTER_Y+18), '#8d6e63')                             # counter top
    p.rect((-20, COUNTER_Y+18, 560, GROUND), '#a1887f')
    for x in range(40, 560, 120):
        p.rect((x, COUNTER_Y+40, x+100, GROUND-20), '#a1887f', stroke='#8d6e63', width=2, radius=6)
        p.ellipse((x+44, COUNTER_Y+60, x+56, COUNTER_Y+72), '#6d4c41')
    p.rect((-20, GROUND, 560, 980), '#cfd8dc')
    for x in range(-20, 560, 60):
        p.line([(x, GROUND), (x, 980)], '#b0bec5', 1)
    p.ellipse((80, COUNTER_Y-14, 130, COUNTER_Y-2), '#ffffff', stroke='#90a4ae', width=1.5)   # plate
    if t < 0 or t >= T_UP:
        jar(p, t)
    for k in range(9):                                                                  # crumb trail to Biscuit
        x = mix(300, DOG[0]-30, k/8)
        p.ellipse((x-2.5, GROUND+8+(k % 3)*3-2.5, x+2.5, GROUND+8+(k % 3)*3+2.5), '#c89650')
    shell(p, 470, GROUND+30, 1.3)


def crumbs_on_snout(p):
    sx, sy = snout()
    for dx, dy in ((-6, 10), (2, 14), (-10, 4), (6, 8), (-2, 18)):
        p.ellipse((sx+dx-3, sy+dy-3, sx+dx+3, sy+dy+3), '#b07a3a')


def milk_glass(p, s):
    x, y = s['farhand']
    p.rect((x-9, y-30, x+9, y+4), '#ffffff', stroke='#90a4ae', width=1.5)
    p.rect((x-7, y-22, x+7, y+2), '#fafafa')


def milk_moustache(p, s):
    hx, hy = s['head']
    f = s['facing']
    p.ellipse((hx+f*10-13, hy+9, hx+f*10+13, hy+18), '#ffffff', stroke='#90a4ae', width=1.5)


def biscuit_mood(t):
    if T_EYES <= t < T_MELT+.3:
        return 'happy'
    if t >= T_WINK:
        return 'wink'
    if T_ANS <= t < T_POINT:
        return 'smug'
    return 'smug'


def puppy_eyes(p, t):
    if not T_EYES <= t < T_MELT+.3:
        return
    hx, hy = DOG[0]-32*DS-4*DS, DOG[1]-52*DS-3*DS
    for ex in (-9, 7):
        x = hx+ex*DS
        p.ellipse((x-7*DS, hy-8*DS, x+7*DS, hy+6*DS), '#ffffff', stroke='#1d1b26', width=1.5)
        p.ellipse((x-5*DS, hy-5*DS, x+5*DS, hy+5*DS), '#1d1b26')
        p.ellipse((x-3*DS, hy-4*DS, x, hy-1*DS), '#ffffff')
        p.line([(x-7*DS, hy-13*DS), (x+5*DS, hy-16*DS)], '#1d1b26', 2)                  # raised brows


def hearts(p, t):
    if not T_EYES <= t < T_GIVE:
        return
    for k in range(3):
        q = ((t-T_EYES)*1.2+k*.33) % 1
        x, y = DOG[0]-50+k*36, DOG[1]-130-50*q
        r = 13
        a = 1-q
        p.ellipse((x-r, y-r, x, y), '#e53935', a=a)
        p.ellipse((x, y-r, x+r, y), '#e53935', a=a)
        p.poly([(x-r, y-r*.4), (x+r, y-r*.4), (x, y+r)], '#e53935', a=a)


# ================================================================ overlays

def timer(im, t):
    if t >= T_UP:
        return
    p = Painter(im)
    n = 3-int(t)
    x, y, r = 455, 262, 44
    q = t % 1
    p.ellipse((x-r, y-r, x+r, y+r), '#ffffff', stroke=INK, width=4)
    pts = [(x, y)]+[(x+(r-6)*math.sin(2*math.pi*a/40), y-(r-6)*math.cos(2*math.pi*a/40)) for a in range(int(40*q)+1)]
    if len(pts) > 2:
        p.poly(pts, '#ffcdd2')
    pop = 1+.25*max(0, 1-q/.15)
    p.d.text(p.p((x, y+2)), str(n), font=font(round(46*pop*p.scale)), anchor='mm', fill=(229, 57, 53, 255))


def ring(im, xy, t, z, off, r0=30):
    k = im.width/540
    x, y = (xy[0]*z+off[0])*k, (xy[1]*z+off[1])*k
    r = (r0+4*math.sin(t*12))*z*k
    ImageDraw.Draw(im, 'RGBA').ellipse((x-r, y-r, x+r, y+r), outline=(229, 57, 53, 255), width=max(4, round(6*k)))


# ================================================================ camera & frames

WIDE = (1.3, 280, 640)
CLOSE0 = (2.5, 205, 556)
CAM = [(0., CLOSE0), (.55, (2.6, 205, 556)), (.56, WIDE), (T_UP, WIDE), (T_SPLIT1+.01, (1.45, 300, 650)), (T_POINT, (1.5, 300, 660)),
       (T_EYES-.02, (1.5, 300, 660)), (T_EYES, (2.4, DOG[0]-10, DOG[1]-70)), (T_MELT-.02, (2.45, DOG[0]-10, DOG[1]-70)),
       (T_MELT, (1.5, 300, 660)), (T_WINK-.02, (1.5, 300, 660)), (T_WINK, (2.0, DOG[0]-30, DOG[1]-70)),
       (T_WON, (1.55, 300, 650)), (DURATION, (1.6, 300, 648))]


def camera(t):
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((T_SHAKE, 7.), (T_SHAKE+.5, 5.), (T_UP, 6.), (T_POINT, 6.))


def scene(t, width, cam, shakes=()):
    z, c = clamp_camera(*cam)
    off = (270-c[0]*z, 480-c[1]*z)
    for at, amp in shakes:
        off = shake(off, t, at, amp)
    im = Image.new('RGB', (width, round(width*16/9)), '#000000')
    p = Painter(im, z, off)
    s = hero(t)
    kitchen(p, t)
    cx, cy = tail_cookie()
    if t < T_GIVE:
        cookie(p, cx, cy, 12, half=True)                                                # behind his tail
    draw_dog(p, DOG[0], DOG[1], t, mode='sit', look=-1, mood=biscuit_mood(t), scale=DS)
    if t < T_GIVE+.2:
        crumbs_on_snout(p)
    puppy_eyes(p, t)
    hearts(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#b0bec5', a=.4)
    draw_actor(im, s, z, off, halo=(255, 243, 224), strength=.7)
    if t < T_UP:
        jar(p, t, held=(s['hand'][0]+34, s['hand'][1]+40))
    milk_glass(p, s) if t < T_POINT-.2 else None
    milk_moustache(p, s)
    if T_GIVE-.35 <= t < T_GIVE+.25:                                                    # the secret cookie
        hx, hy = s['hand']
        p.ellipse((hx-30, hy-30, hx+30, hy+30), '#fff59d', a=.6)
        cookie(p, hx, hy, 20)
        if t < T_GIVE-.1:
            for k in range(4):
                a = k*math.pi/2+t*6
                p.line([(hx+26*math.cos(a), hy+26*math.sin(a)), (hx+40*math.cos(a), hy+40*math.sin(a))], '#ffc531', 3)
    if T_GIVE+.25 <= t:                                                                 # Biscuit holds it
        sx, sy = snout()
        cookie(p, sx-4, sy+12, 15)
    if T_POINT <= t < T_EYES-.02:
        q = (t-T_POINT)/.7
        world_text(p, (s['hand'][0]+10, s['hand'][1]-40-14*q), 'BISCUIT!', 26*(1+.5*max(0., 1-q*5)),
                   (255, 197, 49, round(255*min(1, (1-q)*3))), stroke=2.5)
    if T_ANS <= t < T_ANS+.25:
        Painter(im).rect((-20, -20, 560, 980), '#ffffff', a=.6*(1-(t-T_ANS)/.25))
    impact(im, (JAR[0]-40, 520), t, T_SHAKE, z, off, size=22)
    impact(im, (snout()[0]-6, snout()[1]+10), t, T_GIVE+.25, z, off, size=18)
    return im, z, off


def evidence(t, width):
    """Split-screen EVIDENCE #1 (crumbs on the snout) / #2 (cookie behind the tail)."""
    sx, sy = snout()
    cx, cy = tail_cookie()
    z = 3.6
    a, za, oa = scene(t, width, (z, (sx+10, sy+240/z)))       # target in the middle of the top half
    b, zb, ob = scene(t, width, (z, (cx-10, cy-240/z)))       # target in the middle of the bottom half
    ring(a, (sx-2, sy+9), t, za, oa, 20)
    ring(b, (cx, cy), t, zb, ob, 18)
    im = a.copy()
    h = im.height
    im.paste(b.crop((0, h//2, im.width, h)), (0, h//2))
    p = Painter(im)
    p.rect((-20, 474, 560, 486), INK)
    for y, label in ((60, 'EVIDENCE #1'), (540, 'EVIDENCE #2')):
        p.rect((150, y-24, 390, y+24), INK, radius=8)
        p.d.text(p.p((270, y)), label, font=font(round(28*p.scale)), anchor='mm', fill=(255, 197, 49, 255))
    return im


def frame(t, width=1080):
    if T_ANS <= t < T_SPLIT1:
        im = evidence(t, width)
    else:
        im, _, _ = scene(t, width, camera(t), SHAKES)
    timer(im, t)
    _draw_titles(im, t, CARDS)
    return im


CARDS = [
    dict(start=-.3, end=T_UP, hit=.05, lines=[(96, 50, [('WHO ATE THE', WHITE)], 0),
                                              (164, 62, [('LAST COOKIE?!', GOLD)], .02)]),
    dict(start=T_UP, end=T_ANS, hit=T_UP+.05, lines=[(124, 70, [("TIME'S UP!", GOLD)], 0)]),
    dict(start=T_WINK, end=DURATION+1, hit=T_WINK+.05, lines=[(110, 56, [('BISCUIT', GOLD)], 0),
                                                          (176, 62, [('WON AGAIN.', WHITE)], .05)]),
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


def tick():
    t = tt(.06)
    return fade(np.sin(2*np.pi*2000*t)*np.exp(-t*60)*.7, .001, .02)


def buzzer(d=.45):
    t = tt(d)
    return fade(np.sign(np.sin(2*np.pi*140*t))*.35, .01, .05)


def rattle(d=.3):
    return fade(bp(noise(d), 2000, 7000)*.5*(np.sin(2*np.pi*14*tt(d)) > 0), .005, .05)


def whimper():
    t = tt(.5)
    f = 900+250*np.sin(2*np.pi*3*t)
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*.35, .03, .1)


def crunch():
    return fade(bp(noise(.18), 1500, 6000)*.6*np.exp(-tt(.18)*12), .002, .04)


def build_effects():
    fx = np.zeros((S.N, 2))
    for k in range(3):
        add(fx, tick(), k*1.0, .9, .3, 'timer tick 3-2-1' if k == 0 else None, 'foley')
        for j in range(1, 4):
            add(fx, tick(), k*1.0+j*.25, .3, .3)
    add(fx, thump(.3, 70, .6), 0.0, .5, 0, 'hook sting on frame 0: WHO DID IT?', 'foley')
    add(fx, rattle(), T_SHAKE, .45, -.2, 'empty jar rattle', 'foley')
    add(fx, rattle(), T_SHAKE+.5, .35, -.2, None, 'foley')
    add(fx, voice(.4, 480, 320, vib=20), .3, .2, 0, 'Stick: gasp (wordless)', 'voice')
    add(fx, buzzer(), T_UP, .38, 0, "TIME'S UP buzzer", 'foley')
    add(fx, whoosh(.25, 300, 2000), T_ANS, .35, 0, 'split-screen evidence', 'foley')
    add(fx, bell_ring(.9), T_ANS+.25, .35, 0, 'evidence ding', 'foley')
    add(fx, voice(.3, 320, 520), T_POINT, .26, 0, 'Stick: BISCUIT! (wordless)', 'voice')
    add(fx, whimper(), T_EYES, .4, .3, 'Biscuit: puppy whimper', 'foley')
    add(fx, voice(.5, 520, 380), T_MELT, .2, 0, 'Stick: awww (wordless)', 'voice')
    add(fx, crunch(), T_GIVE+.3, .55, .3, 'Biscuit crunches the cookie', 'foley')
    add(fx, bell_ring(.9, 2200), T_WINK, .3, .3, 'wink ping', 'foley')
    add(fx, S.stick_logo(), T_END+.25, .5, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    amb += (lp(S.RNG.normal(size=S.N), 400)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='kitchen room tone', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    t = 0.
    while t < T_UP-.05:                                                                # detective pizzicato pulse
        add(mus, pluck(midi([45, 48, 52, 51][int(t*4) % 4]), .3, .8), t, .22, 0)
        t += .25
    t = T_UP
    while t < T_EYES-.05:                                                              # suspense pulse on the answer
        add(mus, pluck(midi([52, 55][int(t*2) % 2]), .4, .6), t, .18, 0)
        t += .5
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], DURATION-T_EYES), T_EYES, .24, 0)
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: detective pizzicato under the timer, a warm '
                       'chord for the puppy eyes', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20261231)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
