"""Large semantic B10 phrase cards: finite entrance, one event-linked emphasis, settle.

Each episode supplies its own CARDS list:
  dict(start, end, hit, lines=[(y, size, [(text, color), ...], delay), ...])
y and size are native 540x960 screen coordinates.
"""
import math
from PIL import Image
from drawing import Painter, clamp, ease, mix, text_sprite


def title_transform(t, card, line):
    start, end = card['start'], card['end']
    age = t-start-line[3]
    if age < 0 or t >= end:
        return None
    enter = clamp(age/.23)
    if age < .115:
        z = mix(.88, 1.055, 1-(1-clamp(age/.115))**3)
    else:
        z = mix(1.055, 1, ease((age-.115)/.16))
    alpha = ease(age/.075)*(1-ease((t-(end-.12))/.12))
    pulse = clamp((t-card['hit'])/.32)
    if line is card['lines'][-1] and 0 < pulse < 1:
        z *= 1+.06*math.sin(math.pi*pulse)**2
    return z, 14*(1-enter)**3-6*ease((t-(end-.12))/.12), alpha


def draw_titles(im, t, cards):
    p = Painter(im)
    for card in cards:
        if not card['start'] <= t < card['end']:
            continue
        for line in card['lines']:
            tr = title_transform(t, card, line)
            if tr is None:
                continue
            y, size, spans, _ = line
            z, dy, alpha = tr
            src = text_sprite(tuple(spans), round(size*p.scale), True)
            src = src.resize((max(1, round(src.width*z)), max(1, round(src.height*z))), Image.Resampling.LANCZOS)
            if alpha < .999:
                src = src.copy(); src.putalpha(src.getchannel('A').point(lambda v: round(v*alpha)))
            x, yy = p.p((270, y+dy))
            im.paste(src, (round(x-src.width/2), round(yy-src.height/2)), src)
