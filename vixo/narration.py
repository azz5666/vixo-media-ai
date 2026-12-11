"""Озвучка по фразам: каждая фраза синтезируется отдельно, поэтому точно известно, когда она звучит.

Эти тайминги потом используются для субтитров - так они совпадают со звуком без распознавания речи.
"""
from __future__ import annotations

import math
import re
import sys
import wave
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence, Union

_SENTENCE_END = re.compile(r"(?<=[.!?…])\s+")


@dataclass
class Segment:
    text: str
    start: float  # секунды от начала дорожки
    end: float


def split_sentences(text: str) -> List[str]:
    parts = _SENTENCE_END.split(text.strip())
    return [" ".join(p.split()) for p in parts if p.strip()]


def check_speakable(sentence: str) -> None:
    """Silero не читает цифры и латиницу - лучше остановиться сразу, чем получить испорченную озвучку."""
    if re.search(r"[0-9]", sentence):
        raise ValueError("В фразе есть цифры: Silero их не читает, запиши числа словами: %r" % sentence[:80])
    if re.search(r"[A-Za-z]", sentence):
        raise ValueError("В фразе есть латиница: Silero её не читает, запиши слова по-русски: %r" % sentence[:80])


class ToneEngine:
    """Подставной «голос»: тихий тон, длительность пропорциональна длине фразы. Для тестов и проверок без нейросети."""

    sample_rate = 24000
    seconds_per_char = 0.07

    def synthesize(self, sentence: str) -> List[int]:
        count = int(round(len(sentence) * self.seconds_per_char * self.sample_rate))
        step = 2 * math.pi * 220 / self.sample_rate
        return [int(3000 * math.sin(step * i)) for i in range(count)]


def write_wav(path: Union[str, Path], samples: "array[int]", sample_rate: int) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if sys.byteorder == "big":
        samples = array("h", samples)
        samples.byteswap()
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(samples.tobytes())


def build_narration(
    sentences: Sequence[str],
    engine,
    wav_path: Union[str, Path],
    pause: float = 0.25,
    tail: float = 0.4,
) -> List[Segment]:
    """Озвучивает фразы по очереди, склеивает с паузами, пишет WAV и возвращает тайминги каждой фразы."""
    if not sentences:
        raise ValueError("Нет ни одной фразы для озвучки")
    for sentence in sentences:  # сначала проверяем все, чтобы не тратить время на синтез зря
        check_speakable(sentence)
    rate = engine.sample_rate
    samples = array("h")
    segments: List[Segment] = []
    for index, sentence in enumerate(sentences):
        start = len(samples) / rate
        samples.extend(engine.synthesize(sentence))
        segments.append(Segment(sentence, start, len(samples) / rate))
        if index < len(sentences) - 1:
            samples.extend([0] * int(round(pause * rate)))
    samples.extend([0] * int(round(tail * rate)))
    write_wav(wav_path, samples, rate)
    return segments
