"""Block pilot: "Wi-Fi died at the final boss". Original blocky 3D look rendered in code (flat-shaded boxes)."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import font  # noqa: E402
import sound as S  # noqa: E402
from sound import tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, click_metal, bell_ring, pat  # noqa: E402

FPS, DURATION = 30, 11.0
LIGHT = np.array([.45, .8, .55]); LIGHT /= np.linalg.norm(LIGHT)
INK = (28, 24, 40)


def ease(q):
    q = min(1., max(0., q)); return q*q*(3-2*q)


def lerp(a, b, q):
    return tuple(x+(y-x)*q for x, y in zip(a, b)) if isinstance(a, tuple) else a+(b-a)*q


def keys(t, ks):
    """ks = [(time, value), ...] eased between keys."""
    if t <= ks[0][0]:
        return ks[0][1]
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t <= t1:
            return lerp(v0, v1, ease((t-t0)/(t1-t0)))
    return ks[-1][1]


def hexc(h):
    h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ camera

class Cam:
    def __init__(self, pos, target, W, H, fov=48):
        self.c = np.array(pos, float)
        f = np.array(target, float)-self.c; f /= np.linalg.norm(f)
        r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r)
        self.f, self.r, self.u = f, r, np.cross(r, f)
        self.W, self.H = W, H
        self.focal = (H/2)/math.tan(math.radians(fov)/2)

    def proj(self, p):
        d = np.asarray(p, float)-self.c
        z = d@self.f
        if z < .1:
            return None, z
        return (self.W/2+self.focal*(d@self.r)/z, self.H/2-self.focal*(d@self.u)/z), z


def camera(t, W, H):
    if t < 2.6:
        q = t/2.6
        return Cam(lerp((2.2, 6.9, 4.2), (5.2, 6.4, 11.0), ease(q)), lerp((0, 4.0, -.6), (.2, 3.4, 0), ease(q)), W, H)
    if t < 4.2:
        q = (t-2.6)/1.6
        return Cam(lerp((1.6, 3.6, 10.5), (2.6, 2.8, 8.4), ease(q)), (5.4, 1.0, 2.8), W, H)
    if t < 6.2:
        return Cam((.5, 6.8, 15.0), (2.8, 1.8, 1.8), W, H)
    q = (t-6.2)/4.8
    return Cam(lerp((4.4, 7.0, 14.5), (3.2, 6.2, 11.8), ease(q)), (-1.1, 3.4, .6), W, H)


# ------------------------------------------------------------------ geometry

FACES = [((0, 1, 2, 3), (0, 0, -1)), ((5, 4, 7, 6), (0, 0, 1)), ((4, 0, 3, 7), (-1, 0, 0)),
         ((1, 5, 6, 2), (1, 0, 0)), ((3, 2, 6, 7), (0, 1, 0)), ((4, 5, 1, 0), (0, -1, 0))]


def rot_x(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class Scene:
    def __init__(self):
        self.faces = []      # (layer, depth_key, pts3d, color, normal, decor)
        self.lines = []

    def box(self, size, M=np.eye(3), T=(0, 0, 0), color='#888888', layer=1, decor=None):
        sx, sy, sz = (v/2 for v in size)
        local = np.array([(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
                          (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)])
        v = local@M.T+np.array(T)
        col = hexc(color) if isinstance(color, str) else color
        for k, (idx, n) in enumerate(FACES):
            nw = M@np.array(n, float)
            self.faces.append((layer, v[list(idx)], col, nw, decor[k] if decor and k in decor else None))


def part(scene, root_M, root_T, offset, size, color, pivot=(0, 0, 0), R=np.eye(3), decor=None, layer=1):
    """Box whose centre is `offset` in the character frame, rotated by R around `pivot`."""
    pv = np.array(pivot, float)
    c_local = pv+R@(np.array(offset, float)-pv)
    scene.box(size, root_M@R, root_M@c_local+np.array(root_T), color, layer, decor)


def render(scene, cam, im):
    d = ImageDraw.Draw(im)
    lw = max(1, round(cam.H/480))
    items = []
    for layer, pts, col, n, decor in scene.faces:
        ctr = pts.mean(axis=0)
        if n@(cam.c-ctr) <= 0:
            continue
        pr = [cam.proj(p) for p in pts]
        if any(p[0] is None for p in pr):
            continue
        depth = float((ctr-cam.c)@cam.f)
        items.append((layer, -depth, [p[0] for p in pr], col, n, decor))
    items.sort(key=lambda x: (x[0], x[1]))
    for layer, _, poly, col, n, decor in items:
        k = .58+.42*max(0., float(n@LIGHT))
        c = tuple(min(255, int(v*k)) for v in col)
        d.polygon(poly, fill=c, outline=INK, width=lw if layer > 0 else 1)
        if decor:
            decor(d, poly, lw)


def bil(poly, u, v):
    """Point at (u, v) in [0,1]^2 on a projected quad (p0..p3 = face corners in FACES order)."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = poly
    # FACES front order: 0=bottom-left,1=bottom-right,2=top-right,3=top-left (viewed from outside)
    bx, by = x0+(x1-x0)*u, y0+(y1-y0)*u
    tx, ty = x3+(x2-x3)*u, y3+(y2-y3)*u
    return bx+(tx-bx)*(1-v), by+(ty-by)*(1-v)


def quad(d, poly, u0, v0, u1, v1, fill, outline=None, w=1):
    pts = [bil(poly, u0, v1), bil(poly, u1, v1), bil(poly, u1, v0), bil(poly, u0, v0)]
    d.polygon(pts, fill=fill, outline=outline, width=w)


def face_decor(mood):
    def draw(d, poly, lw):
        # poly corners of the -z face, as seen from outside: (+x? ) order handled by bil; v=0 top
        if mood == 'shock':
            for u in (.28, .72):
                quad(d, poly, u-.1, .25, u+.1, .52, (255, 255, 255), INK, lw)
                quad(d, poly, u-.035, .33, u+.035, .45, INK)
            quad(d, poly, .4, .64, .6, .86, INK)
            quad(d, poly, .18, .12, .38, .17, INK); quad(d, poly, .62, .12, .82, .17, INK)
        elif mood == 'sad':
            for u in (.3, .7):
                quad(d, poly, u-.06, .34, u+.06, .46, INK)
            quad(d, poly, .34, .72, .66, .77, INK)
            quad(d, poly, .16, .26, .36, .3, INK); quad(d, poly, .64, .26, .84, .3, INK)
        elif mood == 'flat':
            for u in (.3, .7):
                quad(d, poly, u-.08, .4, u+.08, .44, INK)
            quad(d, poly, .36, .72, .64, .76, INK)
        else:  # focus / happy
            for u in (.3, .7):
                quad(d, poly, u-.06, .32, u+.06, .48, INK)
            if mood == 'happy':
                quad(d, poly, .3, .66, .7, .8, INK)
            else:
                quad(d, poly, .38, .7, .62, .75, INK)
                quad(d, poly, .17, .22, .38, .27, INK); quad(d, poly, .62, .22, .83, .27, INK)
    return draw


# ------------------------------------------------------------------ hero

P_DESK = (0., 2.1)
P_ROUTER = (4.3, 2.7)
P_BACK = (-2.7, 2.5)


def hero_state(t):
    s = dict(x=P_DESK[0], z=P_DESK[1], y=0., yaw=0., arm=(1.25, 1.25), leg=(0., 0.), mood='focus', pad=True)
    if t < 1.6:
        j = .08*math.sin(t*55)
        s['arm'] = (1.25+j, 1.25-j)
    elif t < 4.2:
        q = ease((t-1.6)/.3)
        s['yaw'] = -2.6*q; s['mood'] = 'shock'; s['arm'] = (1.25+1.2*q, 1.25+1.2*q); s['pad'] = False
    elif t < 5.4:
        q = (t-4.2)/1.2
        s['x'], s['z'] = lerp(P_DESK, P_ROUTER, ease(q))
        s['yaw'] = -math.pi/2; s['mood'] = 'shock'; s['pad'] = False
        sw = .75*math.sin(t*16)
        s['leg'] = (sw, -sw); s['arm'] = (-sw, sw); s['y'] = .15*abs(math.sin(t*16))
    elif t < 6.2:
        s['x'], s['z'] = P_ROUTER; s['yaw'] = -math.pi/2; s['pad'] = False
        pull = .25*math.sin((t-5.4)*22) if t < 5.9 else 0
        s['arm'] = (1.0+pull, 1.0+pull); s['y'] = -.3
        s['mood'] = 'shock' if t < 5.95 else 'happy'
    elif t < 6.9:
        q = (t-6.2)/.7
        s['x'], s['z'] = lerp(P_ROUTER, P_BACK, ease(q)); s['yaw'] = math.pi/2; s['mood'] = 'happy'; s['pad'] = False
        sw = .75*math.sin(t*16)
        s['leg'] = (sw, -sw); s['arm'] = (-sw, sw); s['y'] = .15*abs(math.sin(t*16))
    else:
        s['pad'] = False; s['x'], s['z'] = P_BACK
        s['yaw'] = keys(t, [(6.9, math.pi/2), (7.1, -2.45), (8.9, -2.45), (9.05, -1.2), (9.5, -1.2), (9.7, -2.45)])
        s['mood'] = 'sad' if t < 8.9 else ('shock' if t < 9.6 else 'flat')
        s['arm'] = (.1, .1)
    return s


def draw_hero(sc, t):
    s = hero_state(t)
    M = rot_y(s['yaw']); T = (s['x'], s['y'], s['z'])
    for i, sx in enumerate((-.5, .5)):
        part(sc, M, T, (sx, 1., 0), (.95, 2, .95), '#3b3f58', pivot=(sx, 2, 0), R=rot_x(s['leg'][i]))
    part(sc, M, T, (0, 3, 0), (2, 2, 1), '#2f80ed')
    part(sc, M, T, (0, 3.3, -.51), (1.2, .5, .04), '#ffffff')          # shirt stripe
    for i, sx in enumerate((-1.5, 1.5)):
        part(sc, M, T, (sx, 3., 0), (.95, 2, .95), '#f2c29b', pivot=(sx, 4, 0), R=rot_x(s['arm'][i]))
    part(sc, M, T, (0, 4.65, 0), (1.3, 1.3, 1.3), '#f2c29b', decor={0: face_decor(s['mood'])})
    part(sc, M, T, (0, 5.4, .12), (1.42, .3, 1.2), '#5a3a22')          # hair
    part(sc, M, T, (0, 4.95, .62), (1.42, .9, .25), '#5a3a22')
    if s['pad']:
        part(sc, M, T, (0, 3.75, -1.85), (1.2, .3, .6), '#222230')
    return s


# ------------------------------------------------------------------ dog

def dog_state(t):
    s = dict(x=5.7, y=0., z=3.1, yaw=math.pi*.75, chew=True, leg=0., tail=math.sin(t*14)*.5, mood='happy')
    if t < 5.6:
        s['chew'] = True
    elif t < 7.4:
        s['chew'] = False; s['x'], s['z'] = 6.4, 3.6; s['yaw'] = math.pi*.6
    elif t < 8.4:
        q = (t-7.4)/1.0
        s['chew'] = False
        s['x'], s['z'] = lerp((6.4, 3.6), (.35, .55), ease(q))
        s['y'] = keys(t, [(7.4, 0.), (7.9, 0.), (8.15, 3.6), (8.4, 2.62)])
        s['yaw'] = math.pi*.55 if q < .6 else math.pi*.9
        s['leg'] = .7*math.sin(t*18)
    else:
        s['chew'] = False; s['x'], s['y'], s['z'] = .35, 2.62, .55; s['yaw'] = math.pi*.9
        s['y'] += .12*abs(math.sin(t*9)) if 8.6 < t < 9.1 else 0
    return s


def dog_face(d, poly, lw):
    for u in (.3, .7):
        quad(d, poly, u-.08, .3, u+.08, .48, INK)
    quad(d, poly, .38, .6, .62, .78, (40, 30, 30))


def draw_dog(sc, t):
    s = dog_state(t)
    M = rot_y(s['yaw']); T = (s['x'], s['y'], s['z'])
    part(sc, M, T, (0, .9, 0), (.9, .8, 1.7), '#b07a45')
    for k, (lx, lz) in enumerate(((-.3, -.6), (.3, -.6), (-.3, .6), (.3, .6))):
        a = s['leg']*(1 if k % 3 == 0 else -1)
        part(sc, M, T, (lx, .3, lz), (.28, .6, .28), '#8a5a30', pivot=(lx, .6, lz), R=rot_x(a))
    hd = .1*math.sin(t*20) if s['chew'] else 0
    part(sc, M, T, (0, 1.45, -1.05+hd), (.85, .8, .8), '#b07a45', decor={0: dog_face})
    part(sc, M, T, (0, 1.2, -1.55+hd), (.45, .35, .35), '#e7c9a0')
    for ex in (-.38, .38):
        part(sc, M, T, (ex, 1.75, -1.0+hd), (.18, .45, .3), '#6a4424')
    part(sc, M, T, (0, 1.25, .95), (.15, .15, .6), '#8a5a30', pivot=(0, 1.2, .8), R=rot_y(s['tail'])@rot_x(-.6))
    return s


# ------------------------------------------------------------------ room & props

def screen_decor(t):
    def draw(d, poly, lw):
        poly = [poly[1], poly[0], poly[3], poly[2]]          # +z face: un-mirror
        quad(d, poly, .03, .05, .97, .95, (36, 20, 64))
        if t < 6.0:
            hp = .015
        elif t < 8.6:
            hp = 1.
        else:
            hp = max(0., 1-(t-8.6)/.4)
        frozen = 1.6 <= t < 6.0
        # boss: red block monster
        bx = .5+(.02*math.sin(t*6) if not frozen else 0)
        if hp > 0 or t < 9.0:
            quad(d, poly, bx-.16, .38, bx+.16, .82, (196, 40, 52), INK, lw)
            quad(d, poly, bx-.1, .48, bx-.03, .56, (255, 230, 80)); quad(d, poly, bx+.03, .48, bx+.1, .56, (255, 230, 80))
            quad(d, poly, bx-.09, .66, bx+.09, .7, INK)
            quad(d, poly, bx-.22, .28, bx-.14, .4, (196, 40, 52), INK, lw); quad(d, poly, bx+.14, .28, bx+.22, .4, (196, 40, 52), INK, lw)
        # HP bar
        quad(d, poly, .12, .12, .88, .2, (20, 12, 30), (250, 250, 250), lw)
        if hp > 0:
            quad(d, poly, .13, .13, .13+.74*hp, .19, (230, 40, 40) if hp < .3 else (60, 220, 90))
        # wifi icon
        ok = not frozen
        col = (80, 230, 110) if ok else (240, 60, 60)
        for i in range(3):
            quad(d, poly, .82+i*.035, .3-.04*i, .845+i*.035, .34, col)
        if frozen:
            cx, cy = bil(poly, .5, .5)
            r = abs(bil(poly, .56, .5)[0]-cx)
            for k in range(8):
                a = k*math.pi/4+t*8
                al = 255 if k == 0 else 90+20*k
                d.ellipse((cx+r*math.cos(a)-r*.18, cy+r*math.sin(a)-r*.18, cx+r*math.cos(a)+r*.18,
                           cy+r*math.sin(a)+r*.18), fill=(al, al, al))
        if t >= 9.0:
            for k in range(14):
                u, v = (k*.137+t*.3) % 1, ((k*.29+t*1.4) % 1)
                quad(d, poly, u, v, min(1, u+.03), min(1, v+.03), [(255, 210, 60), (90, 200, 255), (255, 90, 160)][k % 3])
    return draw


def draw_room(sc, t):
    for i in range(-10, 5):
        for k in range(-2, 12):
            sc.box((2, .2, 2), T=(i*2+1, -.1, k*2), color='#c9a679' if (i+k) % 2 else '#bf9b6e', layer=-1)   # floor tiles
    for i in range(-10, 5):
        for k in range(8):
            sc.box((2, 2, .2), T=(i*2+1, k*2+1, -3), color='#8fc8e8' if (i+k) % 2 else '#86bfe0', layer=-1)  # back wall
    for j in range(-2, 12):
        for k in range(8):
            sc.box((.2, 2, 2), T=(8, k*2+1, j*2), color='#a9d6ee' if (j+k) % 2 else '#a0cfe8', layer=-1)     # right wall
    sc.box((5, .4, 6), T=(4.6, .2 - .19, 3.4), color='#e0577a', layer=0)         # rug
    sc.box((5.2, .3, 2.2), T=(0, 2.45, -.1), color='#7a5236')                    # desk top
    for lx in (-2.3, 2.3):
        for lz in (-.9, .7):
            sc.box((.3, 2.3, .3), T=(lx, 1.15, lz), color='#5e3d27')
    sc.box((3.4, 2.1, .3), T=(0, 4.0, -.6), color='#26262e', decor={1: screen_decor(t)})  # monitor (+z face)
    sc.box((.4, .8, .3), T=(0, 3.0, -.7), color='#26262e')
    if not hero_state(t)['pad']:
        sc.box((1.2, .3, .6), T=(.35, 2.75, .5), color='#222230')                 # controller on desk
    # router + lights
    lit = (80, 230, 110) if t >= 5.9 else ((240, 60, 60) if int(t*6) % 2 else (90, 30, 30))
    sc.box((1.4, .5, 1.0), T=(5.2, .25, 2.0), color='#e8e8ee',
           decor={1: lambda d, poly, lw: [quad(d, poly, .15+.25*i, .35, .3+.25*i, .65, lit) for i in range(3)]})
    for ax in (-.45, .45):
        sc.box((.12, 1.0, .12), M=rot_z(.25*(1 if ax > 0 else -1)), T=(5.2+ax, 1.0, 1.7), color='#e8e8ee')


def draw_cable(im, cam, t):
    d = ImageDraw.Draw(im)
    a = (5.2, .4, 2.5)
    if t < 5.6:
        ds = dog_state(t); M = rot_y(ds['yaw'])
        b = tuple(M@np.array((0, 1.15, -1.75))+np.array((ds['x'], ds['y'], ds['z'])))
    elif t < 5.9:
        b = lerp((4.9, 1.6, 2.8), (5.2, .4, 2.55), ease((t-5.6)/.3))
    else:
        b = None
    pts = []
    if b is not None:
        for k in range(9):
            q = k/8
            p = np.array(lerp(a, b, q)); p[1] -= .5*math.sin(math.pi*q)*(1 if t < 5.6 else .3)
            pts.append(p)
        pp = [cam.proj(p)[0] for p in pts]
        if all(pp):
            d.line(pp, fill=INK, width=max(2, round(cam.H/110)), joint='curve')
            d.line(pp, fill=(40, 40, 52), width=max(1, round(cam.H/180)), joint='curve')
    if 5.9 <= t < 6.3:
        c = cam.proj((5.2, .6, 2.5))[0]
        if c:
            r = (t-5.9)*cam.H*.25
            for k in range(8):
                ang = k*math.pi/4
                d.line([(c[0]+r*.4*math.cos(ang), c[1]+r*.4*math.sin(ang)), (c[0]+r*math.cos(ang), c[1]+r*math.sin(ang))],
                       fill=(255, 230, 80), width=max(2, round(cam.H/200)))


# ------------------------------------------------------------------ captions

CAPS = [(0.0, 1.5, 'ONE HIT LEFT...', (255, 255, 255)), (1.65, 2.6, 'NO. NO. NO.', (255, 90, 90)),
        (6.95, 8.4, 'BOSS: 100%', (255, 90, 90)), (9.05, 9.5, 'VICTORY!', (255, 210, 60)),
        (9.6, 11.1, 'GOOD BOY.', (255, 210, 60))]


def captions(im, t):
    d = ImageDraw.Draw(im)
    W, H = im.size
    for a, b, text, col in CAPS:
        if a <= t < b:
            pop = 1+.25*max(0., 1-(t-a)/.12)
            f = font(round(H*.068*pop))
            d.text((W/2, H*.19), text, font=f, anchor='mm', fill=col, stroke_width=round(H/120), stroke_fill=INK)


def state(t):
    return hero_state(t), dog_state(t)


def frame(t, width=1080):
    W, H = width, round(width*16/9)
    im = Image.new('RGB', (W, H), (143, 200, 232))
    cam = camera(t, W, H)
    sc = Scene()
    draw_room(sc, t)
    draw_dog(sc, t)
    draw_hero(sc, t)
    render(sc, cam, im)
    draw_cable(im, cam, t)
    captions(im, t)
    return im


# ------------------------------------------------------------------ sound

def sq(f, d, duty=.5, vol=1.):
    x = tt(d)
    w = np.where((x*f) % 1 < duty, 1., -1.)
    return fade(w*np.exp(-x*3)*vol, .002, .02)


def build_audio(out_dir):
    S.reset(DURATION, 20261222)
    fx, amb, mus = S.bus(), S.bus(), S.bus()
    add(amb, lp(noise(DURATION), 300)*.03, 0, 1.)
    # game music until the freeze
    mel = [64, 67, 71, 72, 71, 67, 64, 62, 64, 67, 71, 74]
    for i, n in enumerate(mel):
        add(mus, sq(midi(n), .12, .25), i*.13, .12, .2*(-1)**i)
        if i % 2 == 0:
            add(mus, sq(midi(n-24), .12, .5), i*.13, .1)
    S.CUES.append(dict(time=0, duration=1.6, name='chiptune boss music', layer='music'))
    for k in range(17):
        add(fx, click_metal(.03, 2400+200*(k % 3)), .06+k*.09, .25, .3, 'button mash' if k == 0 else None, 'fx')
    add(fx, whoosh(.5, 120, 900)[::-1].copy(), 1.55, .6, 0, 'music cut', 'fx')
    for i, n in enumerate((52, 47)):
        add(fx, sq(midi(n), .22, .5), 1.62+i*.2, .3, 0, 'error beep' if i == 0 else None, 'fx')
    for k in range(10):
        add(fx, pluck(1500, .05, 1.), 2.0+k*.22, .08, .2)
    for k in range(9):
        c = bp(noise(.12), 300, 1100)
        add(fx, fade(c), 2.65+k*.17, .35, .5, 'dog chewing cable' if k == 0 else None, 'fx')
    add(fx, lp(noise(.5), 200)*np.sin(tt(.5)*2*math.pi*90), 3.2, .4, .5, 'growl', 'fx')
    for k in range(7):
        add(fx, thump(.12, 90), 4.25+k*.17, .5, .2*(-1)**k, 'footsteps' if k == 0 else None, 'fx')
    add(fx, whoosh(.3, 300, 2000), 5.45, .4, .4, 'tug', 'fx')
    add(fx, click_metal(.06, 1800), 5.9, .7, .5, 'plug in', 'fx')
    add(fx, bell_ring(.8, 1760), 5.95, .3, .5, 'connected chime', 'fx')
    for k in range(4):
        add(fx, thump(.12, 90), 6.25+k*.17, .5, -.2*(-1)**k)
    for i, n in enumerate((67, 65, 63, 58)):
        add(mus, sq(midi(n), .3 if i < 3 else .7, .5), 7.0+i*.28, .14, 0, 'sad trombone' if i == 0 else None, 'music')
    for k in range(6):
        add(fx, pat(.06), 7.45+k*.1, .4, .3)
    add(fx, whoosh(.35, 400, 2500), 7.95, .45, 0, 'dog jump', 'fx')
    add(fx, thump(.25, 70), 8.4, .8, 0, 'lands on controller', 'fx')
    for k in range(4):
        add(fx, clunk(.15, 160+30*k), 8.6+k*.1, .5, 0, 'boss hits' if k == 0 else None, 'fx')
    for i, n in enumerate((72, 76, 79, 84, 88)):
        add(mus, sq(midi(n), .18 if i < 4 else .6, .25), 9.0+i*.1, .14, 0, 'victory jingle' if i == 0 else None, 'music')
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], 1.8), 9.5, .3, 0)
    bark = sq(520, .1, .5)*1.0
    add(fx, bp(bark, 300, 2000), 9.65, .7, -.2, 'bark', 'fx')
    add(fx, bp(bark, 300, 2000), 9.85, .6, -.2)
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
