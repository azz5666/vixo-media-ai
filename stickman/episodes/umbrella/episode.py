"""Stick vs Everything #2: the UMBRELLA. Experiment E3 "Interactive" (owner experiment week): "guess what happens next" —
a freeze-frame question with a 3-2-1 countdown, the answer right after (calls for a rewatch).

Frame 0: Stick's whole, furious face right under an umbrella the wind has flipped inside out — "STUPID. UMBRELLA."
He snaps it back — it flips again; the wind drags him along on his heels; he closes it — it POPS open in his face;
a gust LIFTS him off the ground... FREEZE: "WHAT HAPPENS NEXT? 🤔 3·2·1". Answer: the wind just stops — he drops
into a puddle (SPLASH), the rain stops, the sun comes out... and the water inside the umbrella pours onto his head.
"OF COURSE." Signature ending: stage.cap_fix + stick_logo; "What should Stick fight next? 👇" on the last frame.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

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
EP_NO = 2
CANOPY = '#ffc531'

# ---- story time (the freeze is inserted in real time) ----
TF = 2.95                  # freeze starts (real and story)
FREEZE = 2.0               # seconds of freeze
T_FLIP = (0.0, .78)        # inside out
T_SNAP = .4                # snaps it back
T_DRAG = (1.0, 1.8)        # dragged along on his heels
T_CLOSE = 1.82
T_POP = 2.02                # pops open in his face
T_LIFT = 2.42              # a gust lifts him
S_FALL = 3.0               # (story) the wind stops
S_SPLASH = 3.25            # (story) into the puddle
S_SUN = 3.8                # (story) rain stops, sun
S_POUR = 4.9               # (story) the umbrella water pours on him
T_END = 8.8                # (real)
DURATION = 10.0


def st(t):
    if t < TF:
        return t
    if t < TF+FREEZE:
        return TF
    return t-FREEZE


def real(s_):
    return s_+FREEZE


H = (212, 676)
FEET = ((200, GROUND), (224, GROUND))
PUDDLE = (286, GROUND)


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


# ================================================================ Stick (keys in STORY time)

def keys():
    k = [(0., KF((214, 680), -80, (256, 592), (248, 602), FEET, 10)),                          # wrestling it
         (.2, KF((216, 684), -76, (262, 598), (254, 606), FEET, 14)),
         (T_SNAP, KF((210, 672), -92, (248, 568), (240, 578), FEET, -8)),                       # SNAP back
         (.6, KF((214, 680), -82, (254, 586), (246, 596), FEET, 8)),
         (T_FLIP[1], KF((216, 684), -76, (262, 598), (254, 606), FEET, 14)),
         (T_DRAG[0], KF((226, 688), -100, (290, 570), (284, 576), ((214, GROUND), (240, GROUND)), -10)),   # dragged
         (T_DRAG[0]+.4, KF((244, 690), -106, (312, 570), (306, 576), ((240, GROUND), (266, GROUND)), -12)),
         (T_DRAG[1], KF((268, 690), -104, (336, 570), (330, 576), ((264, GROUND), (290, GROUND)), -10)),
         (T_CLOSE, KF((268, 680), -92, (300, 560), (310, 520), ((262, GROUND), (286, GROUND)), 0)),          # closes it
         (T_POP-.05, KF((268, 682), -88, (306, 580), (316, 540), ((262, GROUND), (286, GROUND)), 6)),
         (T_POP+.12, KF((256, 684), -106, (300, 560), (230, 520), ((252, GROUND), (280, GROUND)), -14)),      # POP in face
         (T_LIFT-.1, KF((268, 680), -90, (290, 500), (300, 500), ((262, GROUND), (286, GROUND)), -6)),
         (TF, KF((280, 530), -90, (300, 380), (310, 380), ((270, 664), (292, 660)), -10)),                   # LIFTED
         (S_FALL, KF((280, 530), -90, (300, 380), (310, 380), ((270, 664), (292, 660)), -10)),
         (S_SPLASH, KF((282, 748), -80, (340, 660), (230, 640), ((330, GROUND-4), (350, GROUND-4)), 14)),     # SPLASH: on his butt
         (S_SPLASH+.3, KF((282, 744), -84, (344, 650), (230, 640), ((330, GROUND-4), (350, GROUND-4)), 6)),
         (S_SPLASH+.5, KF((280, 676), -90, (346, 630), (230, 600), ((268, GROUND), (292, GROUND)), 4)),
         (S_SUN, KF((280, 676), -92, (346, 630), (240, 610), ((268, GROUND), (292, GROUND)), -14)),          # glares up
         (S_POUR-.3, KF((280, 676), -90, (332, 520), (250, 610), ((268, GROUND), (292, GROUND)), -6)),       # lifts umbrella
         (S_POUR, KF((280, 684), -88, (318, 500), (250, 610), ((268, GROUND), (292, GROUND)), 10)),
         (S_POUR+.45, KF((280, 676), -90, (346, 660), (246, 620), ((268, GROUND), (292, GROUND)), 0)),     # drops it
         (S_POUR+.7, KF((280, 676), -90, (320, 640), (240, 640), ((268, GROUND), (292, GROUND)), 0)),
         (S_POUR+1.0, KF((280, 670), -90, (330, 600), (230, 600), ((268, GROUND), (292, GROUND)), -6)),    # shakes off
         (S_POUR+1.15, KF((280, 676), -90, (320, 620), (240, 620), ((268, GROUND), (292, GROUND)), 6)),
         (S_POUR+1.3, KF((280, 670), -90, (330, 600), (230, 600), ((268, GROUND), (292, GROUND)), -6)),
         (T_END-FREEZE, KF((280, 676), -90, (316, 640), (246, 640), ((268, GROUND), (292, GROUND)), 0)),
         (DURATION, KF((280, 676), -90, (316, 642), (246, 642), ((268, GROUND), (292, GROUND)), 0))]
    k.sort(key=lambda x: x[0])
    return k


EXPR = [(0, 'rage'), (T_SNAP, 'determined'), (T_FLIP[1], 'rage'), (T_DRAG[0], 'panic'), (T_CLOSE, 'determined'),
        (T_POP, 'shock'), (T_LIFT, 'panic'), (S_SPLASH, 'shock'), (S_SPLASH+.3, 'tired'), (S_SUN, 'angry'),
        (S_POUR, 'shock'), (S_POUR+.4, 'tired')]
LOOK = [(0, (1, -.5)), (T_DRAG[0], (1, -.3)), (T_POP, (0, 0)), (T_LIFT, (0, 1)), (S_SPLASH, (0, 0)), (S_SUN, (1, -1)),
        (S_POUR+.4, (0, 0))]


def hero(t):
    u = st(t)
    s = finish_state(sample(u, KEYS, knee_bend=1), 1)
    s['t'] = t if .25 < t < T_END else 0.
    s['expr'] = track(u, EXPR)
    s['look'] = track(u, LOOK)
    s['cap'] = True
    for at in T_FLIP:
        s = squash(s, at, u, amount=.1)
    s = stretch(s, T_SNAP, u, amount=.1)
    s = squash(s, T_POP+.05, u, amount=.14)
    s = stretch(s, T_LIFT+.1, u, amount=.16)
    s = squash(s, S_SPLASH, u, amount=.2)
    s = squash(s, S_POUR+.05, u, amount=.16)
    s = cap_fix(s, t, T_END)
    return s


def state(t):
    return hero(t)


# ================================================================ the umbrella

def umb_state(u):
    """(open: 1 open / -1 inside out / 0 closed, tilt in rad: 0 = straight up)."""
    if u < T_SNAP-.05:
        return -1., 1.0
    if u < T_SNAP+.08:
        return mix(-1., 1., clamp((u-(T_SNAP-.05))/.13)), .8
    if u < T_FLIP[1]-.05:
        return 1., .8
    if u < T_FLIP[1]+.05:
        return mix(1., -1., clamp((u-(T_FLIP[1]-.05))/.1)), 1.0
    if u < T_DRAG[1]:
        return -1., .7
    if u < T_CLOSE:
        return mix(-1., 0., clamp((u-T_DRAG[1])/.1)), .3
    if u < T_POP:
        return 0., -.2
    if u < T_POP+.08:                                                                          # POP
        return mix(0., 1., clamp((u-T_POP)/.08)), -1.1
    if u < T_POP+.3:                                                                           # held: canopy in his face
        return 1., -1.1
    if u < T_LIFT-.1:
        return 1., mix(-1.1, -.5, clamp((u-(T_POP+.3))/.1))
    if u < S_SPLASH-.05:
        return 1., mix(-.5, 0., clamp((u-(T_LIFT-.1))/.2))
    if u < S_SPLASH+.1:                                                                        # flips as he lands
        return mix(1., -1., clamp((u-(S_SPLASH-.05))/.15)), mix(0., .9, clamp((u-(S_SPLASH-.05))/.15))
    if u < S_POUR-.3:
        return -1., .9
    if u < S_POUR+.3:                                                                         # tipped over his head: POUR
        return -1., mix(.9, -1.4, clamp((u-(S_POUR-.3))/.3))
    return -1., mix(-1.4, 1.3, clamp((u-(S_POUR+.3))/.12))


def draw_umbrella(p, s, t):
    u = st(t)
    hx, hy = point(s['hand'], s['farhand'], .5)
    k, a = umb_state(u)
    if u >= S_POUR+.45:                                                                        # he drops it: it lies on the ground
        q = clamp((u-(S_POUR+.45))/.15)
        hx, hy = mix(hx, 372, q), mix(hy, GROUND-30, q)
        a = mix(a, 1.25, q)
        k = mix(k, 1., q)
    L = 92
    ca, sa = math.sin(a), -math.cos(a)                                                         # shaft direction
    tx, ty = hx+L*ca, hy+L*sa
    nx, ny = -sa, ca                                                                           # canopy across
    p.line([(hx, hy+10), (tx, ty)], '#37474f', 4)
    p.line([(hx, hy+10), (hx-6, hy+22), (hx-14, hy+20)], '#37474f', 4)                          # J handle
    if abs(k) < .12:                                                                           # closed
        p.poly([(tx-6*nx, ty-6*ny), (tx+6*nx, ty+6*ny), (tx-50*ca, ty-50*sa)], CANOPY, stroke=INK, width=1.5)
        return (tx, ty, k)
    r = 74*min(1., abs(k)*1.2+.2)
    depth = 38*k
    pts = []
    for i in range(17):
        th = math.pi*i/16
        cx_, cy_ = r*math.cos(th), depth*math.sin(th)
        pts.append((tx+cx_*nx+cy_*ca-12*ca*(1 if k > 0 else -1)*0, ty+cx_*ny+cy_*sa))
    rim = [pts[0]]
    for i in range(6):                                                                         # scalloped rim
        th0, th1 = math.pi*i/6, math.pi*(i+1)/6
        mx = (math.cos(th0)+math.cos(th1))/2*r
        rim.append((tx+mx*nx-10*ca*(1 if k > 0 else -1), ty+mx*ny-10*sa*(1 if k > 0 else -1)))
        rim.append((tx+math.cos(th1)*r*nx, ty+math.cos(th1)*r*ny))
    poly = pts+rim[::-1]
    p.poly(poly, CANOPY, stroke=INK, width=2)
    for i in range(1, 6):                                                                      # ribs
        th = math.pi*i/6
        p.line([(tx, ty)] if False else [(tx+r*math.cos(th)*nx, ty+r*math.cos(th)*ny),
               (tx+r*math.cos(th)*nx+depth*math.sin(th)*ca, ty+r*math.cos(th)*ny+depth*math.sin(th)*sa)], '#c79100', 1.5)
    p.ellipse((tx+depth*ca-3, ty+depth*sa-3, tx+depth*ca+3, ty+depth*sa+3), '#37474f')
    if k < -.5 and u >= S_SPLASH-.3 and u < S_POUR:                                           # water pooled in the cup
        p.ellipse((tx+depth*.4*ca-r*.6, ty+depth*.4*sa-8, tx+depth*.4*ca+r*.6, ty+depth*.4*sa+8), '#64b5f6', a=.85)
    return (tx, ty, k)


def pour(p, s, t, tip):
    u = st(t)
    if not S_POUR <= u < S_POUR+.42:
        return
    q = (u-S_POUR)/.42
    hx, hy = s['head']
    top = tip[1]
    for k in range(5):
        x = mix(tip[0], hx, .6)-20+k*10
        p.line([(x, top+20*q), (x+3*math.sin(t*30+k), hy-10)], '#64b5f6', 13, a=1-q*.5)
    for k in range(8):
        a_ = k*.8
        r = 30+50*q
        p.ellipse((hx+r*math.cos(a_)-5, hy-10+r*.5*math.sin(a_)-5, hx+r*math.cos(a_)+5, hy-10+r*.5*math.sin(a_)+5),
                  '#90caf9', a=1-q)


def splash(p, t):
    u = st(t)
    px, py = PUDDLE
    p.ellipse((px-80, py-8, px+80, py+10), '#4f83a8', a=.8)                                    # the puddle
    if S_SPLASH <= u < S_SPLASH+.5:
        q = (u-S_SPLASH)/.5
        for k in range(12):
            a_ = math.pi+k*math.pi/11
            r = 30+110*q
            x = px+r*math.cos(a_)
            y = py-10+r*.9*math.sin(a_)+160*q*q
            p.ellipse((x-6, y-8, x+6, y+8), '#90caf9', stroke='#4f83a8', width=1, a=1-q)


# ================================================================ rainy street

DROPS = [((k*137) % 620-40, (k*251) % 1100-150, .8+(k % 5)*.1) for k in range(110)]


def raining(u):
    return u < S_SUN


def rain(p, t):
    u = st(t)
    if not raining(u):
        return
    wind = 0. if u >= S_FALL else 1.
    for x0, y0, sp in DROPS:
        y = (y0+u*900*sp) % 1100-150
        x = (x0+u*wind*300*sp) % 620-40
        p.line([(x, y), (x-10*wind-1, y+26)], '#cfe8ff', 2, a=.7)


def street(p, t):
    u = st(t)
    sun = clamp((u-S_SUN)/.4)
    top = '#90a4ae'
    p.rect((-20, -400, 560, GROUND), top)
    if sun > 0:
        p.rect((-20, -400, 560, GROUND), '#81d4fa', a=sun)
        p.glow(400, 400, 160, '#fff59d', .8*sun)
        for k in range(10):
            a_ = k*math.pi/5+u
            p.line([(400+44*math.cos(a_), 400+44*math.sin(a_)), (400+70*math.cos(a_), 400+70*math.sin(a_))], '#ffee58', 5, a=sun)
        p.ellipse((370, 370, 430, 430), '#ffee58', stroke='#f9a825', width=2, a=sun)
    for i, (x0, w, h, c) in enumerate(((-20, 130, 300, '#5d4f7a'), (100, 150, 250, '#4e7090'), (430, 140, 320, '#6d5a44'))):
        y0 = GROUND-h
        p.rect((x0, y0, x0+w, GROUND), c, stroke=INK, width=1.5)
        p.rect((x0-6, y0-8, x0+w+6, y0+4), '#37474f', stroke=INK, width=1)
        if i != 1:
            for wy in range(int(y0)+30, GROUND-60, 60):
                for wx in range(int(x0)+18, int(x0+w)-20, 42):
                    p.rect((wx, wy, wx+20, wy+26), '#b3e5fc', a=.8)
    p.rect((-20, GROUND-4, 560, 980), '#607d8b')                                               # wet pavement
    p.rect((-20, GROUND-4, 560, GROUND+2), '#455a64')
    for x in range(-20, 560, 70):
        p.line([(x, GROUND+30), (x+30, GROUND+30)], '#90a4ae', 2, a=.6)
    shell(p, 236, GROUND+24, 1.3)


# ================================================================ camera & frames

CLOSE = (2.1, 270, 588)
CAM = [(COLD := 1.0, (2.1, 270, 588)), (T_DRAG[0]+.3, (1.85, 285, 595)), (T_DRAG[1], (1.85, 310, 598)), (T_POP, (2.3, 290, 590)),
       (T_LIFT, (1.6, 290, 540)), (TF, (1.25, 290, 482)), (TF+FREEZE-.05, (1.3, 288, 478)),
       (real(S_SPLASH), (1.8, 285, 620)), (real(S_SUN), (1.75, 300, 600)), (real(S_POUR), (2.0, 285, 600)),
       (T_END, (1.9, 290, 620)), (DURATION, (1.95, 290, 620))]


def camera(t):
    if t < COLD:
        z0 = CLOSE[0]*(1+.05*math.sin(math.pi*clamp((t-.02)/.2)))
        return z0, (CLOSE[1], CLOSE[2])
    z = keyed(t, [(a, v[0]) for a, v in CAM])
    x = keyed(t, [(a, v[1]) for a, v in CAM])
    y = keyed(t, [(a, v[2]) for a, v in CAM])
    return z, (x, y)


SHAKES = ((0., 7.), (T_SNAP, 4.), (T_FLIP[1], 6.), (T_POP, 9.), (T_LIFT, 6.), (real(S_SPLASH), 12.), (real(S_POUR), 8.))


EMOJI = {}


def _emoji(ch):
    if ch not in EMOJI:
        f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
        im = Image.new('RGBA', (140, 140), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((0, 0), ch, font=f, embedded_color=True)
        EMOJI[ch] = im.crop(im.getbbox())
    return EMOJI[ch]


def _outlined(d, xy, txt, f, col, k):
    x, y = xy
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2), (-2, 2)):
        d.text((x+ox*k, y+oy*k), txt, font=f, fill=(20, 20, 30, 255))
    d.text((x, y), txt, font=f, fill=col+(255,))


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


def freeze_question(im, t):
    """E3: the freeze-frame question with a 3-2-1 countdown."""
    if not TF+.05 <= t < TF+FREEZE:
        return
    k = im.width/540
    q = t-TF
    dim = Image.new('RGB', im.size, (20, 24, 40))
    im.paste(Image.blend(im, dim, .35*clamp(q/.15)))
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(round(40*k))
    for i, (txt, col) in enumerate((('WHAT HAPPENS', (255, 255, 255)), ('NEXT?', (255, 197, 49)))):
        tw = d.textlength(txt, font=f)
        _outlined(d, ((im.width-tw)/2-(18*k if i else 0), round((56+i*48)*k)), txt, f, col, k)
    e = _emoji('\U0001F914')
    s_ = round(44*k)
    e = e.resize((s_, s_), Image.Resampling.LANCZOS)
    tw = d.textlength('NEXT?', font=f)
    layer.alpha_composite(e, (round((im.width+tw)/2-4*k), round(106*k)))
    n = 3-min(2, int((q-.2)/.58)) if q >= .2 else None                                          # 3 · 2 · 1
    if n:
        ph = ((q-.2) % .58)/.58
        fn = font(round((120-40*ph)*k))
        txt = str(n)
        tw = d.textlength(txt, font=fn)
        _outlined(d, ((im.width-tw)/2+round(150*k), round(330*k)), txt, fn, (255, 255, 255), k)
    im.paste(layer, (0, 0), layer)


def end_question(im, t):
    """'What should Stick fight next? 👇' on the final cap/logo frame."""
    if not T_END+.12 <= t < DURATION:
        return
    k = im.width/540
    a = clamp((t-(T_END+.12))/.08)
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(round(28*k))
    y = round(70*k)
    d.rounded_rectangle((round(60*k), y-round(10*k), im.width-round(60*k), y+round(128*k)), radius=round(18*k), fill=(20, 24, 40, 200))
    for txt, col in (('What should Stick', (255, 255, 255)), ('fight next?', (255, 197, 49))):
        tw = d.textlength(txt, font=f)
        _outlined(d, ((im.width-tw)/2, y), txt, f, col, k)
        y += round(36*k)
    e = _emoji('\U0001F447')
    s_ = round(44*k)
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
    u = st(t)
    street(p, t)
    splash(p, t)
    p.ellipse((s['hip'][0]-40, GROUND-6, s['hip'][0]+40, GROUND+8), '#000000', a=.2)
    draw_actor(im, s, z, off, halo=(200, 210, 230), strength=.5)
    tip = draw_umbrella(p, s, t)
    pour(p, s, t, tip)
    if S_POUR+.3 <= st(t) < T_END-FREEZE:                                                     # dripping wet
        hx, hy = s['head']
        for k in range(4):
            ph = (st(t)*1.6+k*.27) % 1
            dx = -24+k*16
            p.ellipse((hx+dx-3, hy+24+60*ph-4, hx+dx+3, hy+24+60*ph+4), '#64b5f6', a=1-ph)
    if S_POUR+.9 <= st(t) < S_POUR+1.5:                                                        # shaking the water off
        q = ((st(t)-S_POUR-.9) % .3)/.3
        hx, hy = s['head']
        for k in range(8):
            a_ = k*.78
            r = 40+40*q
            p.ellipse((hx+r*math.cos(a_)-4, hy+30+r*math.sin(a_)-4, hx+r*math.cos(a_)+4, hy+30+r*math.sin(a_)+4), '#90caf9', a=1-q)
    rain(p, t)
    if T_DRAG[0] <= u < T_DRAG[1]:                                                            # skidding heels
        for k in range(3):
            fx, fy = s['foot']
            p.line([(fx-20-k*16, fy-4-k*3), (fx-60-k*16, fy-4-k*3)], WHITE, 3)
    if T_LIFT <= u < S_FALL:                                                                  # the gust
        for k in range(4):
            y0 = 420+k*60
            p.line([(60, y0), (200, y0-10)], WHITE, 3, a=.7)
    impact(im, (tip[0], tip[1]), t, .0-.07, z, off, size=30, color=(255, 197, 49))
    impact(im, (tip[0], tip[1]), t, T_FLIP[1], z, off, size=28, color=(255, 197, 49))
    impact(im, s['head'], t, T_POP, z, off, size=40, color=(255, 197, 49))
    impact(im, PUDDLE, t, real(S_SPLASH), z, off, size=46, color=(144, 202, 249))
    impact(im, (s['head'][0], s['head'][1]-40), t, real(S_POUR), z, off, size=34, color=(144, 202, 249))
    if TF <= t < TF+FREEZE:                                                                   # the freeze
        pass
    _draw_titles(im, t, CARDS)
    badge(im, t)
    freeze_question(im, t)
    end_question(im, t)
    return im


CARDS = [
    dict(start=-.3, end=1.6, hit=.05, lines=[(104, 46, [('STUPID. ', WHITE), ('UMBRELLA.', GOLD)], 0)]),
    dict(start=real(S_POUR)+.25, end=T_END-.05, hit=real(S_POUR)+.3, lines=[(124, 60, [('OF COURSE.', GOLD)], 0)]),
]


KEYS = keys()


# ================================================================ sound (REAL time)

import sound as S  # noqa: E402
from sound import tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, click_metal, bell_ring  # noqa: E402


def voice(d, f0, f1, vib=0., lo=200, hi=2400):
    t = tt(d)
    f = f0+(f1-f0)*t/d+vib*np.sin(2*np.pi*7*t)
    ph = 2*np.pi*np.cumsum(f)/S.SR
    v = sum(np.sin(k*ph)/k for k in range(1, 6))
    return fade(bp(v, lo, hi)*.5, .02, .06)


def flap(d=.15):
    t = tt(d)
    return fade(bp(noise(d), 300, 3000)*np.exp(-t*25), .002, .05)


def water(d=.6, lo=300, hi=3000):
    t = tt(d)
    return fade(bp(noise(d), lo, hi)*np.exp(-t*4), .01, .2)


def tick():
    t = tt(.08)
    return fade(np.sin(2*np.pi*1500*t)*np.exp(-t*60), .001, .02)


def build_effects():
    fx = np.zeros((S.N, 2))
    add(fx, thump(.3, 60, .6), 0.0, .95, 0, 'hook hit on frame 0', 'foley')
    add(fx, flap(.2), 0.0, .7, .2, 'the umbrella flips inside out', 'foley')
    add(fx, voice(.5, 260, 320, vib=30), .05, .24, 0, 'Stick: angry grunt (wordless)', 'voice')
    add(fx, flap(.12), T_SNAP, .6, .2, 'snap back', 'foley')
    add(fx, flap(.2), T_FLIP[1], .7, .2, 'flips again', 'foley')
    t = tt(T_DRAG[1]-T_DRAG[0])
    add(fx, fade(bp(noise(T_DRAG[1]-T_DRAG[0]), 1500, 5000)*.5, .05, .1), T_DRAG[0], .4, .3, 'heels skid on the wet pavement', 'foley')
    add(fx, voice(.6, 600, 800, vib=40), T_DRAG[0]+.05, .24, 0, 'Stick: whoa-whoa (wordless)', 'voice')
    add(fx, click_metal(), T_CLOSE, .5, .2, 'clicks it shut', 'foley')
    add(fx, flap(.25), T_POP, .9, 0, 'POP: it opens in his face', 'foley')
    add(fx, whoosh(.6, 200, 1500), T_LIFT, .6, 0, 'the gust lifts him', 'foley')
    add(fx, voice(.4, 700, 1000), T_LIFT+.1, .24, 0, 'Stick: yelp (wordless)', 'voice')
    for i in range(3):
        add(fx, tick(), TF+.2+i*.58, .6, 0, 'countdown tick' if i == 0 else None, 'foley')
    add(fx, whoosh(.3, 300, 1500), real(S_FALL), .4, 0, 'the wind just stops: he drops', 'foley')
    add(fx, water(.7, 200, 2500), real(S_SPLASH), .9, 0, 'SPLASH into the puddle', 'foley')
    add(fx, voice(.5, 330, 250), real(S_SPLASH)+.35, .22, 0, 'Stick: soggy groan (wordless)', 'voice')
    add(fx, bell_ring(1.2), real(S_SUN), .12, .3, 'the sun comes out (a cheeky ding)', 'foley')
    add(fx, water(.6, 400, 4000), real(S_POUR), .8, 0, 'SPLOOSH: the umbrella water pours onto his head', 'foley')
    add(fx, voice(.6, 300, 220), real(S_POUR)+.5, .3, 0, 'Stick: flat sigh (wordless)', 'voice')
    add(fx, S.stick_logo(), T_END+.25, 1.7, 0, 'logo', 'foley')
    return fx


def build_ambience():
    amb = np.zeros((S.N, 2))
    env = np.ones(S.N)
    a0, a1 = int(TF*S.SR), int((TF+FREEZE)*S.SR)
    env[a0:a1] = .15                                                                          # the freeze: rain hushed
    env[int(real(S_SUN)*S.SR):] = .2                                                          # rain stops
    amb += (bp(S.RNG.normal(size=S.N), 800, 6000)*.05*env)[:, None]
    amb += (lp(S.RNG.normal(size=S.N), 300)*.03)[:, None]
    S.CUES.append(dict(time=0, duration=S.DUR, name='rain and wind on a city street; hushed during the freeze', layer='ambience'))
    return amb


def build_music():
    mus = np.zeros((S.N, 2))
    beat = 60/126
    t0, b = 0., 0
    while t0 < TF-.05:                                                                         # frantic plucks
        add(mus, pluck(midi([64, 67, 71, 67][b % 4]+(b//6)*2), .25, 1.), t0, .3, .2*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    add(mus, pad([midi(n) for n in (57, 60, 64)], FREEZE), TF, .4, 0)                           # suspense drone
    t0, b = real(S_SUN), 0
    while t0 < DURATION-.3:                                                                    # cheeky plucks
        add(mus, pluck(midi([76, 72, 76, 79][b % 4]), .25, 1.), t0, .26, .3*(1 if b % 2 else -1))
        t0 += beat/2
        b += 1
    S.CUES.append(dict(time=0, duration=S.DUR, name='original score: frantic plucks, a suspense drone under the freeze '
                       'question, cheeky plucks in the sunshine', layer='music'))
    return mus


def build_audio(out_dir):
    S.reset(DURATION, 20270104)
    fx, amb, mus = build_effects(), build_ambience(), build_music()
    r = float(np.sqrt(np.mean((fx+amb+mus)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, music_gain=1.6, target=-15.0)
