"""Субтитры в стиле Shorts: короткие фрагменты по 2-3 слова, тайминги из озвучки."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

from vixo.narration import Segment


@dataclass
class Caption:
    start: float
    end: float
    text: str


def make_captions(segments: Sequence[Segment], words_per_chunk: int = 3) -> List[Caption]:
    """Делит каждую фразу на фрагменты; время фрагмента пропорционально длине его слов.

    Фрагменты покрывают фразу без щелей, а пауза между фразами остаётся пустой.
    """
    if words_per_chunk < 1:
        raise ValueError("words_per_chunk должно быть не меньше 1")
    captions: List[Caption] = []
    for segment in segments:
        words = segment.text.split()
        if not words:
            continue
        groups = [words[i:i + words_per_chunk] for i in range(0, len(words), words_per_chunk)]
        weights = [sum(len(word) + 2 for word in group) for group in groups]
        total = float(sum(weights))
        span = segment.end - segment.start
        cursor = segment.start
        for index, (group, weight) in enumerate(zip(groups, weights)):
            end = segment.end if index == len(groups) - 1 else cursor + span * weight / total
            captions.append(Caption(cursor, end, " ".join(group)))
            cursor = end
    return captions


def format_ass_time(seconds: float) -> str:
    centis = int(round(max(0.0, seconds) * 100))
    hours, rest = divmod(centis, 360000)
    minutes, rest = divmod(rest, 6000)
    secs, cs = divmod(rest, 100)
    return "%d:%02d:%02d.%02d" % (hours, minutes, secs, cs)


def _clean(text: str) -> str:
    # { } начинают блок команд ASS, а \ - служебный символ: из сценария они не должны попасть в разметку
    text = text.replace("\\", "").replace("{", "(").replace("}", ")")
    return text.replace("\r\n", "\\N").replace("\n", "\\N")


def to_ass(
    captions: Sequence[Caption],
    width: int,
    height: int,
    font: str = "DejaVu Sans",
    font_size: Optional[int] = None,
) -> str:
    size = font_size or max(12, round(height * 0.045))
    outline = max(1, round(size * 0.09))
    margin_side = round(width * 0.07)
    margin_bottom = round(height * 0.22)  # выше нижней зоны, которую закрывает интерфейс YouTube
    header = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: %d" % width,
        "PlayResY: %d" % height,
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,%s,%d,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,%d,0,2,%d,%d,%d,1"
        % (font, size, outline, margin_side, margin_side, margin_bottom),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    events = [
        "Dialogue: 0,%s,%s,Default,,0,0,0,,%s" % (format_ass_time(c.start), format_ass_time(c.end), _clean(c.text))
        for c in captions
    ]
    return "\n".join(header + events) + "\n"
