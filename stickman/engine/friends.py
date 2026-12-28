"""Stick's friends: recurring characters (owner 28.12). Same white stickman body; one clean signature item each,
drawn in the same flat, outlined style as Stick's cap.

    import friends
    s['outfit'] = friends.dot     # Dot
    s['outfit'] = friends.tank    # Tank

Only Stick wears the red cap; never put s['cap'] on a friend.
Dot: teal knit beanie with a cream pom-pom and a matching striped scarf. Smart and deadpan, always right.
Tank: navy bucket hat and round black sunglasses. Chill, always snacking; accidentally solves everything.
"""
from __future__ import annotations

INK = '#23232b'
TEAL, TEAL_D, CREAM = '#26a69a', '#1b7f75', '#fff3d6'
NAVY, NAVY_D = '#3f51b5', '#2c3a8c'


def dot(p, s):
    hx, hy = s['head']
    # scarf around the neck
    sx, sy = s['shoulder']
    import math
    d = math.hypot(sx-hx, sy-hy) or 1.
    nx, ny = hx+(sx-hx)*40/d, hy+(sy-hy)*40/d   # just under the chin
    f = s.get('facing', 1)
    p.rect((nx-17, ny-7, nx+17, ny+7), TEAL, stroke=INK, width=2, radius=6)
    for k in (-8, 0, 8):
        p.line([(nx+k, ny-6), (nx+k, ny+6)], TEAL_D, 3)
    p.rect((nx-f*9-6, ny+2, nx-f*9+6, ny+26), TEAL, stroke=INK, width=2, radius=4)   # scarf tail
    p.line([(nx-f*9-5, ny+21), (nx-f*9+5, ny+21)], TEAL_D, 3)
    # beanie: dome + ribbed band + pom-pom
    p.path([('M', hx-37, hy-14), ('Q', hx-38, hy-56, hx, hy-56), ('Q', hx+38, hy-56, hx+37, hy-14), ('L', hx-37, hy-14)],
           TEAL, stroke=INK, width=2)
    p.rect((hx-39, hy-24, hx+39, hy-11), TEAL_D, stroke=INK, width=2, radius=5)
    for k in range(-30, 31, 10):
        p.line([(hx+k, hy-22), (hx+k, hy-13)], TEAL, 2)
    p.ellipse((hx-11, hy-70, hx+11, hy-50), CREAM, stroke=INK, width=2)


def tank(p, s):
    hx, hy = s['head']
    f = s.get('facing', 1)
    # round sunglasses exactly over the eyes (draw_face puts them 8 and 22 px forward, 2 px below centre)
    for fw in (8, 22):
        cx, cy = hx+f*fw, hy+2
        p.ellipse((cx-9, cy-8, cx+9, cy+8), '#16161d', stroke=INK, width=2)
        p.line([(cx-4, cy-4), (cx-1, cy-6)], '#ffffff', 2)
    p.line([(hx+f*(8+8), hy), (hx+f*(22-8), hy)], INK, 2)
    # bucket hat: crown + wide brim
    p.path([('M', hx-32, hy-20), ('Q', hx-30, hy-56, hx, hy-56), ('Q', hx+30, hy-56, hx+32, hy-20), ('L', hx-32, hy-20)],
           NAVY, stroke=INK, width=2)
    p.poly([(hx-34, hy-24), (hx+34, hy-24), (hx+50, hy-12), (hx-50, hy-12)], NAVY_D, stroke=INK, width=2)
    p.line([(hx-31, hy-28), (hx+31, hy-28)], '#ffc531', 3)   # hat band
