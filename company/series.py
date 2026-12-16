"""Сериал Stick Inc.: счётчик «путь к $1 000 000».

Правило (решение владельца 17.12): каждый лайк прошлой серии = +$1 Стику.
Стартовое значение счётчика серии N = counter_end серии N-1 + реальные лайки серии N-1
(из последнего снимка статистики stickman/stats/latest.json). Ничего не выдумываем:
нет снимка или лайков — считаем 0 и пишем это в пояснении.
"""
from __future__ import annotations

import json
from pathlib import Path

from company.settings import ROOT

EPISODES = ROOT / "stickman" / "episodes"
STATS = ROOT / "stickman" / "stats" / "latest.json"
SERIES = "Stick Inc."


def _episodes(episodes: Path, name: str):
    out = []
    for f in Path(episodes).glob("*/episode.json"):
        try:
            m = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        s = m.get("series") or {}
        if s.get("name") == name and isinstance(s.get("episode"), int):
            out.append((s["episode"], m))
    return sorted(out, key=lambda x: x[0])


def _likes(slug: str, stats: Path):
    try:
        snap = json.loads(Path(stats).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None, ""
    for v in (snap.get("videos") or {}).values():
        if v.get("slug") == slug:
            return v.get("likes"), snap.get("taken_at", "")
    return None, snap.get("taken_at", "")


def next_episode(name: str = SERIES, episodes: Path = EPISODES, stats: Path = STATS) -> dict:
    """Номер следующей серии и стартовое значение счётчика (с пояснением)."""
    eps = _episodes(episodes, name)
    if not eps:
        return {"series": name, "episode": 1, "counter_start": 0, "why": "первая серия"}
    n, last = eps[-1]
    s = last["series"]
    end = int(s.get("counter_end", 0))
    likes, taken = _likes(last.get("slug", ""), stats)
    add = int(likes) if isinstance(likes, int) and likes > 0 else 0
    why = ("серия %d закончилась на %s$%d; лайков у неё %s (снимок %s) → +$%d"
           % (n, "-" if end < 0 else "", abs(end), likes if likes is not None else "нет данных", taken or "—", add))
    return {"series": name, "episode": n + 1, "previous": last.get("slug", ""), "previous_end": end,
            "likes": likes, "stats_taken_at": taken, "counter_start": end + add,
            "next_title_hint": s.get("next", ""), "why": why}


def money(v: int) -> str:
    """-3 → '-$3', 1234 → '$1,234' (как на счётчике)."""
    return ("-" if v < 0 else "") + "$" + format(abs(int(v)), ",")
