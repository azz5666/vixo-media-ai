"""Фоновая музыка для детских роликов: нежная «музыкальная шкатулка», которую фабрика синтезирует сама.

Мелодия оригинальная и собирается из случайных шагов по пентатонике, а зерно случайности берётся от темы:
одна тема даёт одну и ту же музыку. Чужих записей нет, поэтому вопросов с лицензиями нет.
Чистый Python без зависимостей: ролик на 45 секунд синтезируется за пару секунд.
"""
from __future__ import annotations

import math
import random
import zlib
from array import array
from pathlib import Path
from typing import List, Union

from vixo.narration import write_wav

SAMPLE_RATE = 24000
MAX_SECONDS = 120.0
PEAK = 0.5  # доля от полной шкалы: слышно и без клиппинга
NOTE_STEP = 0.3  # секунд между нотами
NOTE_LENGTH = 1.1  # секунд звучит одна нота (хвост наползает на следующие)
FADE_OUT = 0.6  # секунд затухания в конце
# До-мажорная пентатоника, две октавы (Гц): любые ноты вместе звучат мягко
SCALE = (262.0, 294.0, 330.0, 392.0, 440.0, 523.0, 587.0, 659.0, 784.0, 880.0)
PHRASE_NOTES = 8  # в конце фразы мелодия возвращается к «домашней» ноте


def _note(freq: float, rate: int) -> List[float]:
    """Одна нота шкатулки: чистый тон с двумя быстро гаснущими обертонами и плавным общим затуханием."""
    count = int(NOTE_LENGTH * rate)
    wave: List[float] = []
    for i in range(count):
        t = i / rate
        tone = (math.sin(2 * math.pi * freq * t)
                + 0.45 * math.sin(2 * math.pi * 2 * freq * t) * math.exp(-6 * t)
                + 0.2 * math.sin(2 * math.pi * 3 * freq * t) * math.exp(-9 * t))
        wave.append(tone * math.exp(-4.0 * t))
    return wave


def write_music_box(path: Union[str, Path], seconds: float, seed: str = "", sample_rate: int = SAMPLE_RATE) -> Path:
    """Пишет моно-WAV длиной ровно `seconds` секунд и возвращает путь."""
    if not (isinstance(seconds, (int, float)) and 0 < seconds <= MAX_SECONDS):  # NaN тоже не проходит
        raise ValueError("Недопустимая длительность музыки: %r (нужно от 0 до %d секунд)" % (seconds, MAX_SECONDS))
    total = int(math.ceil(seconds * sample_rate))
    rng = random.Random(zlib.crc32(seed.encode("utf-8")))
    cache = {}
    mix = [0.0] * total
    step = int(NOTE_STEP * sample_rate)
    index = 0
    position = 0
    count = 0
    while position < total:
        if count % PHRASE_NOTES == PHRASE_NOTES - 1:
            index = 0 if rng.random() < 0.5 else 5  # «домой»: нижняя или верхняя до
        else:
            index = min(len(SCALE) - 1, max(0, index + rng.choice((-2, -1, -1, 0, 1, 1, 2))))
        if index not in cache:
            cache[index] = _note(SCALE[index], sample_rate)
        note = cache[index]
        for j in range(min(len(note), total - position)):
            mix[position + j] += note[j]
        position += step
        count += 1
    fade = min(total, int(FADE_OUT * sample_rate))
    for j in range(fade):
        mix[total - fade + j] *= 1.0 - j / fade
    peak = max(abs(v) for v in mix) or 1.0
    scale = PEAK * 32767 / peak
    samples = array("h", (int(round(v * scale)) for v in mix))
    write_wav(path, samples, sample_rate)
    return Path(path)
