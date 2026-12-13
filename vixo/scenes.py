"""Раскадровка: по одной сцене на фразу. Границы сцен совпадают с началами фраз, поэтому паузы без картинки не бывают."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Sequence

from vixo.narration import Segment


@dataclass
class Scene:
    index: int
    start: float
    end: float
    text: str
    query: str  # запрос для поиска стокового видео (по-английски)

    @property
    def duration(self) -> float:
        return self.end - self.start


def plan_scenes(segments: Sequence[Segment], queries: Sequence[str], total: float,
                default_query: str = "cinematic mystery") -> List[Scene]:
    plan: List[Scene] = []
    previous = ""
    for i, segment in enumerate(segments):
        start = 0.0 if i == 0 else segment.start
        end = segments[i + 1].start if i + 1 < len(segments) else total
        query = (queries[i] or "").strip() if i < len(queries) else ""
        query = query or previous or default_query
        previous = query
        plan.append(Scene(i, start, end, segment.text, query))
    return plan


def frame_counts(plan: Sequence[Scene], fps: int) -> List[int]:
    """Число кадров на сцену по накопленным границам: ошибки округления не накапливаются, звук и картинка не расходятся."""
    counts: List[int] = []
    used = 0
    for scene in plan:
        frames = max(1, round(scene.end * fps) - used)
        counts.append(frames)
        used += frames
    return counts
