"""Stick's friends: recurring characters (owner 28.12). Same white stickman body, told apart by one big detail.

    from friends import dot, tank
    draw_actor(im, s, zoom, off, costume=dot)     # Dot
    draw_actor(im, s, zoom, off, costume=tank)    # Tank

Only Stick wears the red cap; never put s['cap'] on a friend.
Dot: orange bow and ponytail. Smart and deadpan, always right; she sighs, Stick tries anyway.
Tank: big green headphones. Chill and always snacking; accidentally solves everything.
"""
from __future__ import annotations

import math

INK = '#23232b'
DOT_O, DOT_O2 = '#ff7a45', '#e85d2a'
TANK_G, TANK_G2 = '#2e9e5b', '#1f7a43'


def _frame(s):
    hx, hy = s['head']
    sx, sy = s['shoulder']
    d = math.hypot(hx-sx, hy-sy) or 1.
    ux, uy = (hx-sx)/d, (hy-sy)/d
    f = 1 if s.get('facing', 1) >= 0 else -1
    fx, fy = -uy*f, ux*f
    if fx*f < 0:
        fx, fy = -fx, -fy

    def at(fw, up):
        return hx+fx*fw+ux*up, hy+fy*fw+uy*up
    return at, f


def dot(p, s):
    at, f = _frame(s)
    # ponytail at the back of the head, swinging with time
    sw = 4*math.sin((s.get('t') or 0)*5)
    tx, ty = at(-34, 14)
    p.ellipse((tx-10+sw, ty-8, tx+10+sw, ty+24), DOT_O2, stroke=INK, width=1.4)
    p.ellipse((tx-7+sw*1.4, ty+14, tx+7+sw*1.4, ty+38), DOT_O2, stroke=INK, width=1.4)
    # bow on top
    bx, by = at(-10, 34)
    p.poly([(bx, by), (bx-16, by-10), (bx-16, by+10)], DOT_O, stroke=INK, width=1.4)
    p.poly([(bx, by), (bx+16, by-10), (bx+16, by+10)], DOT_O, stroke=INK, width=1.4)
    p.ellipse((bx-5, by-5, bx+5, by+5), DOT_O2, stroke=INK, width=1.2)
    # lashes on the front eye
    ex, ey = at(22, 8)
    p.line([(ex-2, ey), (ex+3, ey+5)], INK, 1.6)
    p.line([(ex+3, ey-1), (ex+8, ey+3)], INK, 1.6)


def tank(p, s):
    at, f = _frame(s)
    # headphones: band over the head and a cup on the ear
    pts = [at(36*math.cos(a), 36*math.sin(a)+2) for a in [math.radians(x) for x in range(200, -21, -10)]]
    p.line(pts, TANK_G2, 6)
    cx, cy = at(-6, 0)
    p.ellipse((cx-12, cy-15, cx+12, cy+15), TANK_G, stroke=INK, width=1.6)
    p.ellipse((cx-6, cy-8, cx+6, cy+8), TANK_G2)
