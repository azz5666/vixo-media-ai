"""Динамика мультфильма (владелец 23.12): сплющивание/растяжение, тряска камеры, линии скорости, вспышка удара.

    from punch import squash, shake, speed_lines, impact
    s = squash(s, at=2.0, t=t)                 # герой сплющивается при приземлении/ударе в момент at
    off = shake(off, t, at=2.0)                # камера трясётся после удара
    speed_lines(im, t, start=1.5, end=2.0)     # линии скорости во время рывка
    impact(im, (x, y), t, at=2.0, zoom, off)   # звёздочка-вспышка в точке удара
"""
import math
from PIL import ImageDraw

POINTS = ('head', 'neck', 'shoulder', 'farshoulder', 'elbow', 'farelbow', 'hand', 'farhand',
          'hip', 'knee', 'farknee', 'foot', 'farfoot')


def _env(t, at, dur):
    u = (t-at)/dur
    return 0. if u < 0 or u > 1 else math.sin(math.pi*u)*(1-u)


def squash(s, at, t, amount=.22, dur=.35):
    """Сплющить по вертикали (и чуть растянуть вширь) вокруг ступней; после — лёгкий отскок."""
    e = _env(t, at, dur)
    if e == 0:
        return s
    k = amount*e
    s = dict(s)
    fx = (s['foot'][0]+s['farfoot'][0])/2
    fy = max(s['foot'][1], s['farfoot'][1])
    for n in POINTS:
        if n in s:
            x, y = s[n]
            s[n] = (fx+(x-fx)*(1+k*.6), fy+(y-fy)*(1-k))
    return s


def stretch(s, at, t, amount=.18, dur=.3):
    """Вытянуть по вертикали (прыжок, испуг)."""
    return squash(s, at, t, -amount, dur)


def shake(off, t, at, amp=9., dur=.4):
    e = _env(t, at, dur)
    if e == 0:
        return off
    return off[0]+amp*e*math.sin(t*91), off[1]+amp*e*math.cos(t*77)


def speed_lines(im, t, start, end, direction=1, n=14, color=(255, 255, 255), seed=3):
    """Горизонтальные линии скорости по кадру во время рывка (direction: 1 — вправо, -1 — влево)."""
    if not start <= t <= end:
        return
    a = math.sin(math.pi*(t-start)/(end-start))
    d = ImageDraw.Draw(im, 'RGBA')
    W, H = im.size
    for i in range(n):
        r = math.sin(i*12.9898+seed)*43758.5453 % 1
        y = H*(.1+.8*((i+.5)/n))+H*.03*math.sin(i*7+t*30)
        ln = W*(.15+.25*r)
        x = (W*(r+t*3*direction)) % (W+ln)-ln
        d.line([(x, y), (x+ln, y)], fill=(*color, round(150*a)), width=max(2, W//270))


def impact(im, p, t, at, zoom, off, size=60, color=(255, 214, 64), dur=.25):
    """Звёздочка-вспышка удара в мировой точке p."""
    e = _env(t, at, dur)
    if e == 0:
        return
    k = im.width/540
    x, y = (p[0]*zoom+off[0])*k, (p[1]*zoom+off[1])*k
    r1, r2 = size*k*zoom*(.5+e), size*k*zoom*(.5+e)*.45
    pts = [(x+(r1 if i % 2 == 0 else r2)*math.cos(i*math.pi/8), y+(r1 if i % 2 == 0 else r2)*math.sin(i*math.pi/8))
           for i in range(16)]
    ImageDraw.Draw(im, 'RGBA').polygon(pts, fill=(*color, round(230*min(1, e*2))), outline=(35, 35, 43, 255))
