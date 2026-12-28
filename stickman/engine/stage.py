"""Reusable stage pieces for B10 episodes: camera-aware actor compositing,
authored-pose helpers and common props (cup, shell, gull, bell, sky).
Native stage coordinates are 540 x 960."""
import math

from PIL import Image, ImageFilter

from drawing import Painter, color, clamp, mix
from poses import limb, fast
from actor import CORE
from performance import aimed

def bump(t, at, width=.16):
    q = (t-at)/width
    return math.sin(math.pi*q) if 0 < q < 1 else 0.


def keyed(t, keys):
    """Piecewise eased scalar track [(time, value), ...]."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            return mix(x, y, fast((t-a)/(b-a)) if b > a else 1)
    return keys[-1][1]


def K(hip, torso, hand, far, feet, head=0, facing=1):
    b = (1, 1) if facing > 0 else (-1, -1)
    return aimed(hip, torso, hand, far, feet, head=head, bend=b)


def finish_state(s, facing):
    s['facing'] = facing
    s.setdefault('foot_pitch', 0)
    s.setdefault('farfoot_pitch', 0)
    return s


def actor_layer(size, s, zoom, off):
    im = Image.new('RGBA', size)
    p = Painter(im, zoom, off)
    limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [7.45, 7.45, 6.6], CORE)
    limb(p, [s['hip'], s['farknee'], s['farfoot']], [10.6, 8.9, 7.98], CORE)
    limb(p, [s['hip'], s['knee'], s['foot']], [11.34, 9.55, 8.4], CORE)
    sign = s.get('facing', 1)
    for (x, y), pitch in ((s['farfoot'], s.get('farfoot_pitch', 0)), (s['foot'], s.get('foot_pitch', 0))):
        a = math.radians(pitch)

        def tr(dx, dy):
            return x+dx*sign*math.cos(a)-dy*math.sin(a), y+dx*sign*math.sin(a)+dy*math.cos(a)
        p.path([('M', *tr(-7, -3)), ('Q', *tr(3, -3), *tr(7, 0)), ('Q', *tr(17, 1), *tr(18, 7)),
                ('Q', *tr(18, 9), *tr(14, 9)), ('L', *tr(-7, 9)), ('Q', *tr(-11, 5), *tr(-7, -3))], CORE)
    limb(p, [s['neck'], s['shoulder'], s['hip']], [9.2, 11.0, 11.34], CORE, rounding=.18)
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    x, y = s['head']
    p.ellipse((x-35.2, y-35.2, x+35.2, y+35.2), CORE)
    return im


INK = '#23232b'
SKIN_SHADE = '#dcd8cc'
EXPRESSIONS = ('neutral', 'happy', 'grin', 'sad', 'angry', 'shock', 'sleep', 'smug', 'tired', 'wink',
               'panic', 'cry', 'rage', 'love', 'determined', 'disgust')  # second row: owner 28.12, stronger hooks


def blink_amount(t, seed=0.):
    """0 = eyes open, 1 = closed. A quick blink every ~3.3 s, phase-shifted per character."""
    if t is None:
        return 0.
    q = ((t+seed) % 3.3)/.14
    return math.sin(math.pi*q) if 0 < q < 1 else 0.


def draw_hands(p, s):
    """Round palms with a small thumb so the hands read as hands, not stumps."""
    for key, el in (('farhand', 'farelbow'), ('hand', 'elbow')):
        hx, hy = s[key]
        ex, ey = s[el]
        d = math.hypot(hx-ex, hy-ey) or 1.
        ux, uy = (hx-ex)/d, (hy-ey)/d
        cx, cy = hx+ux*2.5, hy+uy*2.5
        p.ellipse((cx-8, cy-8, cx+8, cy+8), CORE)
        # thumb on the upper side of the hand
        nx, ny = -uy, ux
        if ny > 0:
            nx, ny = -nx, -ny
        tx, ty = cx+nx*7+ux*1.5, cy+ny*7+uy*1.5
        p.ellipse((tx-3.6, ty-3.6, tx+3.6, ty+3.6), CORE)


def draw_face(p, s):
    """Eyes, brows, nose with nostrils and a mouth on the head, turned to where the actor faces.

    s['expr'] picks the expression (see EXPRESSIONS); s['t'] (seconds) enables blinking;
    s['look'] = (dx, dy) in -1..1 shifts the pupils."""
    hx, hy = s['head']
    sx, sy = s['shoulder']
    d = math.hypot(hx-sx, hy-sy) or 1.
    ux, uy = (hx-sx)/d, (hy-sy)/d                      # up along the neck
    f = 1 if s.get('facing', 1) >= 0 else -1
    fx, fy = -uy*f, ux*f                                 # forward (towards the face side)
    if fx*f < 0:
        fx, fy = -fx, -fy

    def at(fw, up):
        return hx+fx*fw+ux*up, hy+fy*fw+uy*up
    expr = s.get('expr', 'neutral')
    blink = 1. if expr == 'sleep' else blink_amount(s.get('t'), s.get('blink_seed', 0.))
    lx, ly = s.get('look', (0., 0.))
    # nose: a soft bump past the front of the head, with a nostril
    nx, ny = at(33, -10.0)
    p.ellipse((nx-6.5, ny-5.5, nx+6.5, ny+5.5), CORE)
    p.line([(nx+6.5*math.cos(k*math.pi/10), ny+5.5*math.sin(k*math.pi/10)) for k in range(-6, 7)], SKIN_SHADE, 1.1)
    ox, oy = at(33, -13.0)
    p.ellipse((ox-1.6, oy-1.3, ox+1.6, oy+1.3), '#9b958a')
    # eyes
    for fw, size in ((8, .9), (22, 1.)):
        ex, ey = at(fw, -2)
        w, h = 5.4*size, 7.4*size
        if expr in ('shock', 'panic'):
            w, h = 6.6*size, 8.8*size
        if expr == 'love':
            hx2, hy2, r = ex, ey, 5.5*size
            p.ellipse((hx2-r, hy2-r, hx2, hy2), '#e53935')
            p.ellipse((hx2, hy2-r, hx2+r, hy2), '#e53935')
            p.poly([(hx2-r, hy2-r*.45), (hx2+r, hy2-r*.45), (hx2, hy2+r)], '#e53935')
            continue
        close = max(blink, .55 if expr in ('tired', 'smug') else (.4 if expr in ('determined', 'disgust', 'rage') else 0.))
        if expr == 'wink' and fw == 22:
            close = 1.
        if close > .85:
            if expr in ('happy', 'grin', 'wink'):
                p.line([(ex-w, ey+1), (ex, ey-3), (ex+w, ey+1)], INK, 1.8)
            else:
                p.line([(ex-w, ey+1), (ex+w, ey+1)], INK, 1.8)
            continue
        hh = h*(1-close)
        p.ellipse((ex-w-1.2, ey-h-1.2, ex+w+1.2, ey+h+1.2), '#ffffff')
        px, py = ex+fx*1.2+lx*1.8, ey-hh*.15+ly*2.2
        pk = .32 if expr == 'panic' else .72  # panic: tiny pupils
        p.ellipse((px-w*pk, py-min(hh, h*.8)*(pk/.72), px+w*pk, py+min(hh, h*.8)*(pk/.72)), INK)
        p.ellipse((px+.8-1.2, py-hh*.45-1.2, px+.8+1.2, py-hh*.45+1.2), '#ffffff')
        if close > 0:
            # eyelid coming down
            p.rect((ex-w-1.5, ey-h-2, ex+w+1.5, ey-h+2*h*close), CORE)
            p.line([(ex-w-1, ey-h+2*h*close), (ex+w+1, ey-h+2*h*close)], INK, 1.4)
        # brows
        bx, by = at(fw, 9.5 if not s.get('cap') else 6.0)  # under the cap brim brows sit lower, or they vanish
        if expr in ('angry', 'rage', 'determined'):
            tilt = (4 if expr == 'rage' else 3) * (1 if fw < 15 else -1)
        elif expr in ('sad', 'tired', 'cry', 'panic'):
            tilt = (-3 if fw < 15 else 3)
        else:
            tilt = 0
        lift = 3 if expr in ('shock', 'panic') else (-1 if expr in ('angry', 'rage', 'determined') else 0)
        if expr == 'disgust':
            tilt = 3 if fw < 15 else -1
        b0 = (bx-fx*5+ux*(lift+tilt), by-fy*5+uy*(lift+tilt))
        b1 = (bx+fx*5+ux*(lift-tilt), by+fy*5+uy*(lift-tilt))
        if expr in ('angry', 'sad', 'shock', 'tired', 'smug', 'panic', 'cry', 'rage', 'determined', 'disgust'):
            p.line([b0, b1], INK, 2.4 if expr == 'rage' else 2.0)
        if expr == 'cry':  # tear streams
            tx, ty = at(fw, -8)
            p.line([(tx, ty), (tx-fx*1.5, ty+uy*-14), (tx, ty+uy*-26)], '#5ec8ff', 3.0)
    # mouth
    mx, my = at(16, -22.0)
    if expr in ('happy', 'smug', 'wink'):
        p.line([at(8, -19.0), at(16, -24.0), at(25, -19.0)], INK, 2.0)
    elif expr == 'grin':
        p.poly([at(6, -18.0), at(26, -18.0), at(22, -25.0), at(16, -27.0), at(10, -25.0)], INK)
        p.poly([at(8, -18.5), at(24, -18.5), at(22, -21.0), at(10, -21.0)], '#ffffff')
    elif expr == 'sad':
        p.line([at(9, -25.0), at(16, -20.5), at(24, -25.0)], INK, 2.0)
    elif expr == 'angry':
        p.line([at(9, -23.0), at(16, -21.0), at(23, -23.0)], INK, 2.2)
    elif expr == 'shock':
        p.ellipse((mx-4.5, my-5.5, mx+4.5, my+5.5), INK)
        p.ellipse((mx-2.2, my-1, mx+2.2, my+3.5), '#c4555a')
    elif expr == 'panic':  # wobbly open mouth
        p.line([at(8, -24.0), at(11, -21.5), at(14, -24.5), at(17, -21.5), at(20, -24.5), at(24, -22.0)], INK, 2.0)
    elif expr == 'cry':
        p.ellipse((mx-5, my-3, mx+5, my+5), INK)
        p.line([at(8, -20.0), at(16, -18.0), at(24, -20.0)], INK, 1.6)
    elif expr == 'rage':  # gritted teeth
        p.rect((mx-9, my-4, mx+9, my+4), '#ffffff')
        p.line([(mx-9, my-4), (mx+9, my-4), (mx+9, my+4), (mx-9, my+4), (mx-9, my-4)], INK, 1.8)
        p.line([(mx-9, my), (mx+9, my)], INK, 1.2)
        for k in (-4.5, 0, 4.5):
            p.line([(mx+k, my-4), (mx+k, my+4)], INK, 1.0)
    elif expr == 'love':
        p.line([at(8, -19.0), at(16, -25.0), at(25, -19.0)], INK, 2.2)
    elif expr == 'determined':
        p.line([at(9, -22.0), at(23, -22.5)], INK, 2.4)
    elif expr == 'disgust':
        p.line([at(8, -21.0), at(12, -24.0), at(16, -21.0), at(20, -24.0), at(24, -21.5)], INK, 1.9)
    elif expr == 'sleep':
        p.ellipse((mx-2.6, my-2.2, mx+2.6, my+2.2), INK)
    elif expr == 'tired':
        p.line([at(10, -22.0), at(16, -23.0), at(22, -21.0)], INK, 1.8)
    else:
        p.line([at(10, -21.5), at(16, -22.5), at(22, -21.0)], INK, 1.9)
    if expr in ('happy', 'grin', 'wink', 'love', 'rage'):
        for fw in (3, 27):
            cx, cy = at(fw, -14)
            p.ellipse((cx-4, cy-2.5, cx+4, cy+2.5), '#ff6b6b' if expr == 'rage' else '#f2a4a0', a=.7 if expr == 'rage' else .55)
    if expr in ('panic', 'determined'):  # sweat drop at the back of the head
        dx, dy = at(-8, 2)
        p.poly([(dx, dy-7), (dx-4, dy+2), (dx+4, dy+2)], '#5ec8ff')
        p.ellipse((dx-4, dy-2, dx+4, dy+6), '#5ec8ff')
    if expr == 'rage':  # anger vein
        vx, vy = at(-10, -6)
        for a1, a2 in ((0, 1), (2, 3)):
            p.line([(vx-5, vy-5+a1), (vx-1, vy-1), (vx-5, vy+3+a2)], '#e53935', 2.2)
            vx += 9


CAP_RED, CAP_DARK = '#e53935', '#c62828'


def draw_cap(p, s):
    """Фирменная красная кепка Стика козырьком назад (владелец 23.12). Включается s['cap'] = True."""
    hx, hy = s['head']
    hy -= s.get('cap_lift', 0.)
    f = s.get('facing', 1)
    p.path([('M', hx-37, hy-6), ('Q', hx-36, hy-44, hx, hy-44), ('Q', hx+36, hy-44, hx+37, hy-6), ('L', hx-37, hy-6)],
           CAP_RED, stroke=INK, width=2)
    p.poly([(hx-37*f, hy-12), (hx-66*f, hy-4), (hx-64*f, hy+2), (hx-35*f, hy-4)], CAP_DARK, stroke=INK, width=2)
    p.ellipse((hx-5, hy-48, hx+5, hy-40), CAP_DARK)


def cap_fix(s, t, at, dur=.7):
    """Фирменная концовка (владелец 25.12): Стик берётся за кепку, чуть приподнимает и поправляет, затем
    подмигивает. Вызывать на готовом состоянии героя: s = cap_fix(s, t, T_END). Звук — sound.stick_logo() в at+.25."""
    u = (t-at)/dur
    if u < 0:
        return s
    s = dict(s)
    s['cap'] = True
    hx, hy = s['head']
    f = s.get('facing', 1)
    sx, sy = s['shoulder']
    reach = min(1., u/.3) if u < 1 else max(0., 1-(u-1)/.25)
    reach = reach*reach*(3-2*reach)
    tx, ty = hx-62*f, hy-6   # козырёк сзади
    hand = (s['hand'][0]+(tx-s['hand'][0])*reach, s['hand'][1]+(ty-s['hand'][1])*reach)
    elbow_t = (sx-52*f, sy-6)
    s['elbow'] = (s['elbow'][0]+(elbow_t[0]-s['elbow'][0])*reach, s['elbow'][1]+(elbow_t[1]-s['elbow'][1])*reach)
    s['hand'] = hand
    s['cap_hand'] = reach > .5
    if .3 <= u < .7:  # приподнял и опустил
        s['cap_lift'] = 7*math.sin(math.pi*(u-.3)/.4)
    if u >= .45:
        s['expr'] = 'wink'
    return s


def draw_actor(im, s, zoom, off, halo=(246, 240, 222), strength=.7, costume=None, face=True):
    layer = actor_layer(im.size, s, zoom, off)
    lp = Painter(layer, zoom, off)
    draw_hands(lp, s)
    if costume:
        costume(lp, s)
    if face and s.get('face', True):
        draw_face(lp, s)
    if s.get('outfit'):  # друзья Стика: головной убор/очки поверх лица (friends.py)
        s['outfit'](lp, s)
    if s.get('cap'):
        draw_cap(lp, s)
        if s.get('cap_hand'):  # рука поверх козырька, когда Стик поправляет кепку
            x, y = s['hand']
            lp.ellipse((x-8, y-8, x+8, y+8), CORE, stroke='#d9d4c6', width=1)
    box = layer.getbbox()
    if not box:
        return
    k = im.width/540*zoom
    pad = round(21*k)
    box = (max(0, box[0]-pad), max(0, box[1]-pad), min(im.width, box[2]+pad), min(im.height, box[3]+pad))
    crop = layer.crop(box)
    mask = crop.getchannel('A')
    for radius, alpha in [(9, .12), (3.5, .24)]:
        glow = mask.filter(ImageFilter.GaussianBlur(radius*k)).point(lambda v: round(v*alpha*strength))
        im.paste(halo, box[:2], glow)
    im.paste(crop, box[:2], crop)


def cup(p, x, y, tilt=0, level=1., steam=0., t=0., saucer=True):
    """Cup on saucer. (x, y) is the saucer's underside centre."""
    a = math.radians(tilt)

    def tr(dx, dy):
        return x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a)
    if saucer:
        p.poly([tr(-17, -1), tr(17, -1), tr(13, 2), tr(-13, 2)], '#f1ece0', stroke='#9c8f78', width=.8)
    p.poly([tr(-10, -18), tr(10, -18), tr(8, -3), tr(-8, -3)], '#f6f1e6', stroke='#9c8f78', width=.9)
    p.path([('M', *tr(10, -15)), ('Q', *tr(17, -14), *tr(15, -9)), ('Q', *tr(13, -5), *tr(9, -6))],
           stroke='#9c8f78', width=1.6)
    if level > 0:
        # Coffee surface stays level with gravity while the cup tilts.
        cx, cy = tr(0, -16)
        w = 9
        p.poly([(cx-w, cy-tilt*.12), (cx+w, cy+tilt*.12), (cx+w*.9, cy+2+tilt*.12), (cx-w*.9, cy+2-tilt*.12)], '#5a3825')
    if steam > 0:
        bx, by = tr(0, -20)
        for i in range(3):
            ph = (t*.55+i*.33) % 1
            yy = by-8-34*ph
            xx = bx+(i-1)*5+4*math.sin(t*2.3+i*2+ph*5)
            p.path([('M', xx, yy+10), ('Q', xx+5, yy+5, xx, yy), ('Q', xx-5, yy-5, xx, yy-10)],
                   stroke='#fbf6ea', width=1.6, a=steam*.55*math.sin(math.pi*ph))


def shell(p, x, y, s=1., c='#f2c4b2', edge='#b98a78', kind=0):
    if kind % 2 == 0:  # scallop fan
        p.path([('M', x, y+2*s), ('L', x-9*s, y-6*s), ('Q', x, y-15*s, x+9*s, y-6*s), ('L', x, y+2*s)], c,
               stroke=edge, width=.6)
        for dx in (-5, -2, 2, 5):
            p.line([(x, y+1*s), (x+dx*s*1.3, y-9*s)], edge, .5, .7)
    else:  # spiral
        p.ellipse((x-7*s, y-8*s, x+7*s, y+1*s), c, stroke=edge, width=.6)
        p.path([('M', x+6*s, y-4*s), ('L', x+11*s, y-9*s), ('L', x+9*s, y-2*s)], c, stroke=edge, width=.5)
        p.path([('M', x-3*s, y-4*s), ('Q', x, y-7*s, x+3*s, y-4*s), ('Q', x, y-1*s, x-1*s, y-4*s)], stroke=edge, width=.6)


SHELL_COLORS = ['#f2c4b2', '#efe0c4', '#f4d2a6', '#e8c8c8', '#f6e6d2', '#e9b9a0']


def gull(p, x, y, flap, face=1, s=1.):
    """Small white gull; flap in [-1, 1]."""
    p.ellipse((x-14*s, y-6*s, x+14*s, y+6*s), '#fbfbf6', stroke='#8b8f8c', width=.7)
    hx = x+face*14*s
    p.ellipse((hx-6*s, y-11*s, hx+6*s, y+1*s), '#fbfbf6', stroke='#8b8f8c', width=.7)
    p.poly([(hx+face*5*s, y-6*s), (hx+face*13*s, y-4*s), (hx+face*5*s, y-2*s)], '#f0b340')
    p.ellipse((hx+face*1.5*s-1.2*s, y-7.5*s, hx+face*1.5*s+1.2*s, y-5*s), '#2a2f33')
    p.poly([(x-face*12*s, y-2*s), (x-face*24*s, y-6*s), (x-face*22*s, y+3*s)], '#c9cdc9')
    wy = y-4*s-26*s*flap
    for dx, shade in ((-3, '#c4c9c6'), (4, '#e7eae6')):
        p.path([('M', x+dx*s-8*s, y-3*s), ('Q', x+dx*s-6*s, wy, x+dx*s-face*20*s, wy-4*s*flap),
                ('L', x+dx*s+9*s, y-3*s)], shade, stroke='#8b8f8c', width=.6)


def bell(p, x, y, swing):
    a = math.radians(swing)
    p.line([(x-8, y-4), (x+4, y-4)], '#6d5a40', 2)
    bx, by = x+math.sin(a)*10, y+math.cos(a)*10
    p.line([(x, y-4), (bx, by-6)], '#6d5a40', 1)
    p.path([('M', bx-6, by+4), ('Q', bx-6, by-8, bx, by-8), ('Q', bx+6, by-8, bx+6, by+4), ('L', bx-6, by+4)],
           '#d9a944', stroke='#8f6a24', width=.7)


def draw_sky(p, top, bottom, y0, y1, bands=48):
    for i in range(bands):
        q = i/(bands-1)
        ya = y0+(y1-y0)*i/bands
        p.rect((-20, ya, 560, ya+(y1-y0)/bands+1), color(top, bottom, q))


MIN_ZOOM = 1.3   # владелец 23.12: герой крупно — не меньше половины высоты кадра на телефоне


def clamp_camera(z, c, min_zoom=None):
    z = max(z, MIN_ZOOM if min_zoom is None else min_zoom)
    hw, hh = 270/z, 480/z
    return z, (min(max(c[0], hw), 540-hw), min(max(c[1], hh), 960-hh))
