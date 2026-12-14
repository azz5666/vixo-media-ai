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


def draw_actor(im, s, zoom, off, halo=(246, 240, 222), strength=.7, costume=None):
    layer = actor_layer(im.size, s, zoom, off)
    if costume:
        costume(Painter(layer, zoom, off), s)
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


def clamp_camera(z, c):
    hw, hh = 270/z, 480/z
    return z, (min(max(c[0], hw), 540-hw), min(max(c[1], hh), 960-hh))
