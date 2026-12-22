"""Block challenge: "LAVA RISING!" - out of blocks, and the dog had them all. Original blocky 3D look rendered in code."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

import stickman.engine  # noqa: F401  (adds the engine to sys.path)
from drawing import font  # noqa: E402
import sound as S  # noqa: E402
from sound import tt, bp, lp, add, fade, noise, thump, whoosh, pluck, pad, midi, clunk, click_metal, bell_ring, pat  # noqa: E402

FPS, DURATION = 30, 10.5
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




# ------------------------------------------------------------------ story timing

B = 2.0                                   # block size
JUMPS = [1.5, 2.4, 3.3, 7.6]              # hero jumps and places a block under himself
JD = .38
T_EMPTY = 4.1                             # reaches for a block: 0 left
T_PAN = 5.2                               # camera finds the dog on its huge tower
T_TOSS0, T_TOSS1 = 6.75, 7.25             # dog tosses ONE block
T_SAFE = 8.0
T_DOG_BUILD = 9.0                         # the dog stacks another block for itself
DOG_X, DOG_Z = 7.0, -1.5
DOG_TOP0 = 22.0
DOG_BUILDS = (9.0, 9.28, 9.56)


def lava(t):
    return keys(t, [(0, 2.9), (4.4, 6.4), (6.9, 9.55), (7.6, 9.85), (8.5, 11.2), (10.5, 11.4)])


def top(t):
    """Top of the hero's pillar."""
    h = 4.
    for j in JUMPS:
        if t >= j+.16:
            h += B
    return h


def hero_y(t):
    base = 4.
    for j in JUMPS:
        if t >= j+JD:
            base += B
        elif t >= j:
            q = (t-j)/JD
            return base+B*q+1.4*math.sin(math.pi*q)
    return base


def blocks_left(t):
    return max(0, 3-sum(1 for j in JUMPS[:3] if t >= j+.16)) if t < T_TOSS1 else (1 if t < JUMPS[3]+.16 else 0)


def hero_state(t):
    y = hero_y(t)
    s = dict(x=0., z=0., y=y, yaw=math.pi, arm=(.2, .2), leg=(0., 0.), mood='shock')
    if t < 1.5:
        s['arm'] = (.5+.35*math.sin(t*30), .5-.35*math.sin(t*30))             # arms flapping, panicking
        s['y'] += .15*abs(math.sin(t*14))
    if any(j <= t < j+JD for j in JUMPS):
        s['arm'] = (-.6, -.6); s['leg'] = (.5, .5); s['mood'] = 'focus'
    elif 1.5 <= t < T_EMPTY:
        s['mood'] = 'focus' if t < 2.4 else ('sad' if t < 3.3 else 'shock'); s['arm'] = (.9, .1)
    if T_EMPTY <= t < T_PAN:
        s['arm'] = (1.2, .2); s['mood'] = 'shock'
        s['y'] += .25*abs(math.sin(t*14))                                    # hot feet hop
    if T_PAN <= t < T_TOSS0:
        s['yaw'] = math.pi-.9; s['mood'] = 'sad'
        s['y'] += .2*abs(math.sin(t*14))
    if T_TOSS0 <= t < JUMPS[3]:
        s['yaw'] = math.pi-.6; s['mood'] = 'happy'
        s['arm'] = (1.6, 1.6) if t >= T_TOSS1-.1 else (2.4, 2.4)
        s['y'] += .2*abs(math.sin(t*16))
    if t >= JUMPS[3]+JD:
        s['mood'] = 'happy' if t < T_DOG_BUILD+.2 else ('shock' if t < 9.95 else 'flat')
        s['yaw'] = math.pi if t < T_DOG_BUILD or t >= 9.95 else math.pi-.8
        s['arm'] = (2.7, 2.7) if t < 8.6 else (.2, .2)
    return s


def draw_hero(sc, t):
    s = hero_state(t)
    M = rot_y(s['yaw']); T = (s['x'], s['y'], s['z'])
    for i, sx in enumerate((-.5, .5)):
        part(sc, M, T, (sx, 1., 0), (.95, 2, .95), '#3b3f58', pivot=(sx, 2, 0), R=rot_x(s['leg'][i]))
    part(sc, M, T, (0, 3, 0), (2, 2, 1), '#27ae60')
    part(sc, M, T, (0, 3.3, -.51), (1.2, .5, .04), '#ffffff')
    for i, sx in enumerate((-1.5, 1.5)):
        part(sc, M, T, (sx, 3., 0), (.95, 2, .95), '#f2c29b', pivot=(sx, 4, 0), R=rot_x(s['arm'][i]))
    part(sc, M, T, (0, 4.65, 0), (1.3, 1.3, 1.3), '#f2c29b', decor={0: face_decor(s['mood'])})
    part(sc, M, T, (0, 5.4, .12), (1.42, .3, 1.2), '#5a3a22')
    part(sc, M, T, (0, 4.95, .62), (1.42, .9, .25), '#5a3a22')
    if T_TOSS1 <= t < JUMPS[3]+.16:                                           # holds the caught block
        part(sc, M, T, (-1.9, 5.4, -.3), (1.2, 1.2, 1.2), '#c08a4a', decor={k: plank for k in range(6)})
    return s


# ------------------------------------------------------------------ dog

def dog_top(t):
    return DOG_TOP0+B*sum(1 for b in DOG_BUILDS if t >= b+.12)


def dog_state(t):
    s = dict(x=DOG_X, y=dog_top(t), z=DOG_Z, yaw=math.pi*.9, tail=math.sin(t*14)*.6, leg=0., chew=t < T_TOSS0-.3)
    for i, b in enumerate(DOG_BUILDS):                                        # hop, block appears under it
        if b <= t < b+.26:
            q = (t-b)/.26
            s['y'] = DOG_TOP0+B*i+B*q+1.0*math.sin(math.pi*q)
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
        part(sc, M, T, (lx, .3, lz), (.28, .6, .28), '#8a5a30')
    hd = .1*math.sin(t*20) if s['chew'] else 0
    part(sc, M, T, (0, 1.45, -1.05+hd), (.85, .8, .8), '#b07a45', decor={0: dog_face})
    part(sc, M, T, (0, 1.2, -1.55+hd), (.45, .35, .35), '#e7c9a0')
    for ex in (-.38, .38):
        part(sc, M, T, (ex, 1.75, -1.0+hd), (.18, .45, .3), '#6a4424')
    part(sc, M, T, (0, 1.25, .95), (.15, .15, .6), '#8a5a30', pivot=(0, 1.2, .8), R=rot_y(s['tail'])@rot_x(-.6))
    if s['chew']:                                                             # chewing a little block
        part(sc, M, T, (0, 1.2, -1.85+hd), (.5, .5, .5), '#c08a4a')
    return s


# ------------------------------------------------------------------ world

def plank(d, poly, lw):
    for v in (.33, .66):
        a, b = bil(poly, 0, v), bil(poly, 1, v)
        d.line([a, b], fill=(120, 80, 40), width=lw)


def stone(d, poly, lw):
    a, b = bil(poly, .2, .3), bil(poly, .45, .3)
    d.line([a, b], fill=(90, 90, 100), width=lw)
    a, b = bil(poly, .55, .7), bil(poly, .85, .7)
    d.line([a, b], fill=(90, 90, 100), width=lw)


def column(sc, x, z, y0, y1, L, wood_from, color_wood='#c08a4a'):
    """Stack of blocks from y0 to y1 (block bottoms on a 2-grid); parts below the lava are skipped."""
    y = y0
    while y < y1-1e-6:
        lo, hi = y, y+B
        if hi > L+.02:
            lo2 = max(lo, L)
            wood = lo >= wood_from
            dec = {k: (plank if wood else stone) for k in range(6)}
            sc.box((B, hi-lo2, B), T=(x, (lo2+hi)/2, z), color=color_wood if wood else '#8d8d99', decor=dec)
        y += B


def draw_world(sc, t):
    L = lava(t)
    # far cave pillars for depth
    for (x, z, h, c) in ((-14, -18, 30, '#3d2b4f'), (16, -20, 34, '#3a2a4c'), (-8, -26, 40, '#33243f'),
                         (24, -10, 26, '#40304f'), (-20, -6, 24, '#45325a')):
        sc.box((5, h, 5), T=(x, L+h/2-4, z), color=c, layer=-1)
    for i in range(-8, 9):                                                    # lava surface, in tiles
        for k in range(-10, 6):
            sc.box((4, 1, 4), T=(i*4, L-.5, k*4), layer=-1,
                   color='#ff6a1a' if (i+k) % 2 else '#ff7f24', decor={4: lava_decor(t, i*7+k)})
    column(sc, 0, 0, -6, top(t), L, wood_from=4.)
    # the dog's tower: all the missing blocks
    column(sc, DOG_X, DOG_Z, -6, dog_top(t), L, wood_from=-100.)
    # the tossed block
    if T_TOSS0 <= t < T_TOSS1:
        q = (t-T_TOSS0)/(T_TOSS1-T_TOSS0)
        a = np.array((DOG_X-.5, DOG_TOP0+1.6, DOG_Z+.6)); b = np.array((1.9, hero_y(t)+5.4, .3))
        p = a+(b-a)*q; p[1] += 3.0*math.sin(math.pi*q)
        sc.box((1.2, 1.2, 1.2), M=rot_x(q*6)@rot_z(q*4), T=tuple(p), color='#c08a4a', decor={k: plank for k in range(6)})
    # bubbles
    for k in range(10):
        ph = (t*1.3+k*.37) % 1
        x = ((k*5.3) % 16)-6
        z = ((k*3.7) % 10)-4
        if abs(x) < 1.3 and abs(z) < 1.3:
            continue
        r = .25+.45*math.sin(math.pi*ph)
        sc.box((r, r*.6, r), T=(x, L+r*.2, z), color='#ffd23f', layer=-1)


def lava_decor(t, seed=0):
    def draw(d, poly, lw):
        for k in range(3):
            u = ((k+seed)*.373+.08*math.sin(t*1.7+k+seed)) % .8
            v = ((k+seed)*.511+t*.05) % .8
            quad(d, poly, u, v, u+.2, v+.12, (255, 205, 70) if (k+seed) % 2 else (200, 45, 15))
    return draw


# ------------------------------------------------------------------ camera

def cam_at(t):
    h = hero_y(t)
    ks = [
        (0.0, ((2.0, 10.2, 7.6), (0, 6.9, 0))),
        (1.25, ((2.2, 10.4, 8.2), (0, 6.9, 0))),
        (1.45, ((5.0, 9.0, 17.0), (1.0, 6.0, 0))),
        (4.0, ((5.0, 13.0, 17.0), (1.0, 10.0, 0))),
        (4.2, ((1.0, 16.6, 4.3), (0, 13.6, 0))),
        (5.1, ((1.1, 16.8, 4.5), (0, 13.7, 0))),
        (5.35, ((-3.0, 14.0, 16.0), (2.5, 14.0, 0))),
        (5.5, ((9.0, 12.0, 9.0), (7.0, 14.0, -1.5))),
        (5.85, ((10.2, 26.0, 7.0), (6.4, 23.4, -1.5))),
        (6.45, ((10.1, 26.1, 7.4), (6.4, 23.4, -1.5))),
        (6.7, ((-2.0, 20.0, 30.0), (3.5, 17.0, -.5))),
        (8.3, ((-2.0, 20.5, 30.0), (3.5, 17.5, -.5))),
        (8.9, ((-2.0, 21.0, 31.0), (3.5, 18.0, -.5))),
        (9.8, ((-2.0, 27.0, 32.0), (4.0, 23.0, -.5))),
        (9.95, ((-2.0, 27.0, 32.0), (4.0, 23.0, -.5))),
        (10.2, ((1.6, 18.2, 4.8), (0, 16.4, 0))),
        (10.5, ((1.7, 18.3, 5.2), (0, 16.4, 0))),
    ]
    pos = keys(t, [(a, v[0]) for a, v in ks]); tgt = keys(t, [(a, v[1]) for a, v in ks])
    if 1.45 <= t < 4.0:                                                       # follow the climb, tower in view
        pos = (pos[0], h+3.0, pos[2]); tgt = (tgt[0], h-.2, tgt[2])
    sh = 0.
    for at, amp in ((0., .25), (T_EMPTY, .2), (JUMPS[3]+JD, .25), (DOG_BUILDS[0]+.12, .3), (DOG_BUILDS[1]+.12, .3), (DOG_BUILDS[2]+.12, .35)):
        if at <= t < at+.4:
            sh += amp*math.sin((t-at)*50)*(1-(t-at)/.4)
    if t < 1.3:
        sh += .05*math.sin(t*40)
    return (pos[0]+sh, pos[1]+sh*.5, pos[2]), tgt


# ------------------------------------------------------------------ overlays

CAPS = [(0.0, 1.3, 'LAVA RISING!', (255, 120, 40)), (T_EMPTY+.05, T_PAN, '0 BLOCKS?!', (255, 90, 90)),
        (T_PAN+.25, T_TOSS0, 'WAIT...', (255, 255, 255)), (JUMPS[3]+JD, 8.9, 'SAVED!', (120, 255, 140)),
        (9.75, DURATION+1, 'WHO WINS?', (255, 210, 60))]


def captions(im, t):
    d = ImageDraw.Draw(im)
    W, H = im.size
    for a, b, text, col in CAPS:
        if a <= t < b:
            pop = 1+.25*max(0., 1-(t-a)/.12)
            f = font(round(H*(.066 if a == 0 else .064)*pop))
            d.text((W/2, H*.17), text, font=f, anchor='mm', fill=col, stroke_width=round(H/110), stroke_fill=INK)


def hotbar(im, t):
    if t >= 8.9:
        return
    d = ImageDraw.Draw(im)
    W, H = im.size
    n = 5; s = W*.12; x0 = W/2-n*s/2; y0 = H*.72
    for i in range(n):
        d.rectangle((x0+i*s, y0, x0+(i+1)*s, y0+s), fill=(40, 40, 50), outline=(200, 200, 210) if i else (255, 255, 255),
                    width=max(2, round(W/180)) if i else max(3, round(W/120)))
    k = blocks_left(t)
    cx, cy = x0+s/2, y0+s/2
    if k > 0:
        r = s*.28
        d.polygon([(cx, cy-r), (cx+r, cy-r*.5), (cx+r, cy+r*.5), (cx, cy+r), (cx-r, cy+r*.5), (cx-r, cy-r*.5)],
                  fill=(192, 138, 74), outline=INK)
        d.line([(cx-r, cy-r*.5), (cx, cy), (cx+r, cy-r*.5)], fill=INK, width=2); d.line([(cx, cy), (cx, cy+r)], fill=INK, width=2)
    flash = k == 0 and int(t*8) % 2 == 0
    d.text((x0+s*.82, y0+s*.8), str(k), font=font(round(s*.42)), anchor='mm',
           fill=(255, 70, 70) if k == 0 else (255, 255, 255), stroke_width=3, stroke_fill=INK)
    if flash:
        d.rectangle((x0, y0, x0+s, y0+s), outline=(255, 60, 60), width=max(3, round(W/100)))


def heat(im, t):
    """Orange glow from below plus rising sparks."""
    W, H = im.size
    arr = np.asarray(im).astype(np.float32)
    yy = np.linspace(0, 1, H)[:, None, None]
    g = np.clip((yy-.45)/.55, 0, 1)**2*.35
    arr = arr*(1-g)+np.array([255, 110, 30], np.float32)*g
    im2 = Image.fromarray(np.clip(arr, 0, 255).astype('uint8'))
    d = ImageDraw.Draw(im2)
    for k in range(22):
        ph = (t*.6+k*.13) % 1
        x = W*((k*.377+.1*math.sin(t+k)) % 1)
        y = H*(1-ph*.8)
        r = max(2, W/200)*(1-ph)+1
        d.ellipse((x-r, y-r, x+r, y+r), fill=(255, 200, 80))
    return im2


def state(t):
    return hero_state(t), dog_state(t)


def frame(t, width=1080):
    W, H = width, round(width*16/9)
    im = Image.new('RGB', (W, H), (42, 24, 52))
    pos, tgt = cam_at(t)
    cam = Cam(pos, tgt, W, H, fov=50)
    sc = Scene()
    draw_world(sc, t)
    draw_dog(sc, t)
    draw_hero(sc, t)
    render(sc, cam, im)
    im = heat(im, t)
    hotbar(im, t)
    captions(im, t)
    return im


# ------------------------------------------------------------------ sound

def sq(f, d, duty=.5, vol=1.):
    x = tt(d)
    w = np.where((x*f) % 1 < duty, 1., -1.)
    return fade(w*np.exp(-x*3)*vol, .002, .02)


def bubble():
    x = tt(.18)
    f = 180+500*x/.18
    return fade(np.sin(2*np.pi*np.cumsum(f)/S.SR)*np.exp(-x*12)*.6, .005, .03)


def build_audio(out_dir):
    S.reset(DURATION, 20261223)
    fx, amb, mus = S.bus(), S.bus(), S.bus()
    add(amb, lp(noise(DURATION), 160)*.08, 0, 1., 0, 'lava rumble', 'ambience')
    add(amb, bp(noise(DURATION), 2500, 7000)*.05, 0, 1., 0, 'lava hiss', 'ambience')
    add(fx, thump(.4, 55, .8), 0.0, .8, 0, 'hook hit on frame 0: lava rising', 'fx')
    add(fx, whoosh(.6, 80, 600), 0.0, .5, 0, 'lava surge', 'fx')
    for k in range(14):
        add(fx, bubble(), .3+k*.7, .25, .4*(-1)**k, 'lava bubbles pop' if k == 0 else None, 'fx')
    # tense chiptune pulse that speeds up
    t0, k = .4, 0
    while t0 < T_PAN:
        add(mus, sq(midi(45 if k % 2 else 52), .1, .5), t0, .16, 0)
        t0 += max(.16, .3-.012*k); k += 1
    S.CUES.append(dict(time=.4, duration=T_PAN-.4, name='tense chiptune pulse that speeds up', layer='music'))
    for i, j in enumerate(JUMPS):
        add(fx, whoosh(.2, 400, 2200), j, .35, 0, 'jump' if i == 0 else None, 'fx')
        add(fx, clunk(.12, 260), j+.16, .6, 0, 'block placed' if i == 0 else None, 'fx')
    add(fx, sq(midi(40), .25, .5), T_EMPTY, .35, 0, 'empty hotbar error beep', 'fx')
    add(fx, sq(midi(35), .35, .5), T_EMPTY+.25, .35, 0)
    for k in range(5):
        add(fx, click_metal(.03, 900), T_EMPTY+.1+k*.14, .3, .2, 'hot-feet hops' if k == 0 else None, 'fx')
    add(fx, whoosh(.35, 200, 1500), T_PAN, .4, 0, 'camera whip to the dog', 'fx')
    for k in range(5):
        add(fx, pat(.06), T_PAN+.3+k*.18, .4, .4, 'dog chews a block' if k == 0 else None, 'fx')
    bark = bp(sq(520, .1, .5), 300, 2000)
    add(fx, bark, T_TOSS0-.2, .7, .4, 'bark', 'fx')
    add(fx, whoosh(.45, 600, 3000), T_TOSS0, .45, .2, 'block tossed', 'fx')
    add(fx, clunk(.1, 300), T_TOSS1, .6, 0, 'catch', 'fx')
    for i, n in enumerate((72, 76, 79, 84)):
        add(mus, sq(midi(n), .16 if i < 3 else .5, .25), JUMPS[3]+JD+i*.1, .14, 0, 'saved jingle' if i == 0 else None, 'music')
    add(mus, pad([midi(n) for n in (60, 64, 67, 72)], 1.3), JUMPS[3]+JD+.4, .25, 0)
    for i, b in enumerate(DOG_BUILDS):
        add(fx, clunk(.15, 220+40*i), b+.12, .7, .4, 'dog stacks blocks for itself: up, up, up' if i == 0 else None, 'fx')
    add(fx, bark, 9.85, .6, .4)
    for i, n in enumerate((60, 58, 55)):
        add(mus, sq(midi(n), .25, .5), 10.0+i*.15, .12, 0, 'deadpan wah' if i == 0 else None, 'music')
    r = float(np.sqrt(np.mean((fx+amb+mus*.8)**2)))
    c = 2.6*r
    fx = c*np.tanh(fx/c)
    return S.master(fx, amb, mus, out_dir, target=-14.5)
