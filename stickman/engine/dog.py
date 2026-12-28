"""Biscuit: Stick's dog, a recurring character (owner 28.12). One look in every episode.

    from dog import draw_dog
    draw_dog(p, x, y, t, mode='sit', look=-1, mood='smug', scale=1.)

x, y are world coordinates of the floor point under the dog; look=-1 faces left, +1 right.
mode:  'sit' | 'stand' | 'jump' | 'peek' (head and paws over an edge at y) | 'sleep'
mood:  'happy' (eyes open, tongue) | 'smug' (half-closed eyes, raised brow) | 'wink' (one eye closed) |
       'shock' (wide eyes) | 'bliss' (closed arc eyes)
Look: caramel #c58b4a body, dark-brown ear patch, cream snout, blue collar with a gold tag.
Character: Biscuit always wins. He gets the box, the couch, the last slice. He never looks guilty; he looks smug.
"""
from __future__ import annotations

import math

C, D, SNOUT, INK = '#c58b4a', '#8d5a2b', '#e8c18f', '#1d1b26'
COLLAR, TAG = '#2f6fd6', '#ffc531'


def _eyes(p, hx, hy, s, look, mood, t):
    for k, ex in enumerate((-6, 8)):
        ex = ex*look*-1
        x0, y0 = hx+ex*s, hy-6*s
        closed = mood == 'bliss' or (mood == 'wink' and k == 1) or (mood not in ('shock',) and (t % 3.7) < .1)
        if closed:
            p.line([(x0-4*s, y0), (x0, y0-3*s), (x0+4*s, y0)], INK, 2*s)
        elif mood == 'shock':
            p.ellipse((x0-5*s, y0-5*s, x0+5*s, y0+5*s), '#ffffff', stroke=INK, width=1.2*s)
            p.ellipse((x0-2*s, y0-2*s, x0+2*s, y0+2*s), INK)
        else:
            p.ellipse((x0-3*s, y0-3*s, x0+3*s, y0+3*s), INK)
            if mood == 'smug':  # heavy lid = smug
                p.line([(x0-5*s, y0-2*s), (x0+5*s, y0-1*s)], D, 2.4*s)
    if mood == 'smug':
        p.line([(hx+8*s*-look-5*s, hy-15*s), (hx+8*s*-look+5*s, hy-17*s)], INK, 1.6*s)


def _head(p, hx, hy, s, look, mood, t):
    p.ellipse((hx-20*s, hy-18*s, hx+20*s, hy+18*s), C, stroke=INK, width=1.5*s)
    ex = 2*s*-look
    p.ellipse((hx+ex-7*s, hy-14*s, hx+ex+7*s, hy+12*s), D)          # ear patch
    sx = hx+look*20*s
    p.ellipse((sx-10*s, hy-2*s, sx+10*s, hy+14*s), SNOUT, stroke=INK, width=1*s)
    nx = sx+look*6*s
    p.ellipse((nx-4*s, hy+1*s, nx+4*s, hy+7*s), INK)                   # nose
    if mood in ('happy', 'bliss'):
        p.ellipse((sx-3*s, hy+10*s, sx+3*s, hy+18*s), '#ef6f7a', stroke=INK, width=1*s)  # tongue
    elif mood in ('smug', 'wink'):
        p.line([(sx-6*s, hy+11*s), (sx+look*6*s, hy+9*s)], INK, 1.5*s)  # one-sided grin
    _eyes(p, hx+look*4*s, hy, s, look, mood, t)


def _collar(p, x, y, s, look):
    p.line([(x-10*s, y), (x+10*s, y+2*s)], COLLAR, 5*s)
    p.ellipse((x+look*2*s-4*s, y+3*s, x+look*2*s+4*s, y+11*s), TAG, stroke=INK, width=1*s)


def draw_dog(p, x, y, t=0., mode='sit', look=-1, mood='happy', scale=1.):
    s = scale
    wag = math.sin(t*16)
    if mode == 'peek':
        hx, hy = x, y-26*s+3*s*math.sin(t*6)
        _head(p, hx, hy, s, look, mood, t)
        _collar(p, hx, hy+17*s, s, look)
        for px in (-14, 14):
            p.ellipse((hx+px*s-7*s, y-4*s, hx+px*s+7*s, y+6*s), C, stroke=INK, width=1*s)
        return
    if mode == 'sleep':
        p.ellipse((x-34*s, y-24*s, x+30*s, y+2*s), C, stroke=INK, width=1.5*s)
        hx, hy = x+look*26*s, y-16*s
        p.ellipse((hx-16*s, hy-13*s, hx+16*s, hy+13*s), C, stroke=INK, width=1.5*s)
        p.ellipse((hx-5*s, hy-11*s, hx+7*s, hy+9*s), D)
        p.line([(hx+look*2*s-5*s, hy-2*s), (hx+look*2*s+4*s, hy-2*s)], INK, 1.6*s)
        _collar(p, hx-look*10*s, hy+8*s, s, look)
        return
    jump = mode == 'jump'
    stand = mode == 'stand' or jump
    by = y-(30 if stand else 22)*s
    tx = x-look*26*s
    p.line([(tx, by-4*s), (tx-look*18*s, by-22*s+wag*7*s)], D, 5*s)          # tail
    p.ellipse((x-30*s, by-18*s, x+30*s, by+14*s), C, stroke=INK, width=1.5*s)
    for lx in (-20, 20):
        foot = by+26*s if jump else y-2*s
        p.line([(x+lx*s, by+10*s), (x+lx*s, foot)], D, 6*s)
    hx, hy = x+look*32*s, by-(24 if stand else 30)*s
    _collar(p, x+look*22*s, by-10*s, s, look)
    _head(p, hx, hy, s, look, mood, t)
