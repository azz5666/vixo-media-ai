"""Цикл роста: считаем по снимку статистики, что работает, до того как совет начнёт спорить.

Ролик набирает почти всё в первые часы, поэтому «молодые» (младше суток) в сравнение не берём.
"""
from __future__ import annotations

import datetime as dt
import statistics
from typing import Optional


def _ts(value: str) -> Optional[dt.datetime]:
    try:
        return dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def _median(values) -> Optional[float]:
    values = list(values)
    if not values:
        return None
    m = statistics.median(values)
    return int(m) if float(m).is_integer() else m


def analyze(stats: dict, min_age_h: float = 24.0, outlier_x: float = 2.0, recent_n: int = 6) -> dict:
    taken = _ts(stats.get("taken_at", ""))
    rows = []
    for vid, v in (stats.get("videos") or {}).items():
        published = _ts(v.get("published_at", ""))
        age = (taken - published).total_seconds() / 3600 if taken and published else None
        views, likes = int(v.get("views") or 0), int(v.get("likes") or 0)
        rows.append({
            "slug": v.get("slug") or vid, "published_at": v.get("published_at", ""), "views": views,
            "likes": likes, "comments": int(v.get("comments") or 0),
            "age_h": None if age is None else round(age, 1),
            "likes_per_100": round(likes * 100 / views, 2) if views else 0.0,
            "mature": age is not None and age >= min_age_h,
        })
    rows.sort(key=lambda r: r["published_at"])
    mature = [r for r in rows if r["mature"]]
    baseline = _median(r["views"] for r in mature)
    outliers = [r["slug"] for r in mature if baseline and r["views"] >= outlier_x * baseline]
    recent, previous = mature[-recent_n:], mature[:-recent_n]
    rec_med, prev_med = _median(r["views"] for r in recent), _median(r["views"] for r in previous)
    ratio = round(rec_med / prev_med, 2) if rec_med is not None and prev_med else None
    best = max(mature, key=lambda r: r["views"])["slug"] if mature else None
    return {
        "taken_at": stats.get("taken_at", ""), "videos": rows, "baseline_views": baseline,
        "outliers": outliers, "best": best,
        "immature": [r["slug"] for r in rows if not r["mature"]],
        "trend": {"recent": rec_med, "previous": prev_med, "ratio": ratio},
    }


_CHECKPOINTS = (("10%", 0.10), ("25%", 0.25), ("50%", 0.50), ("75%", 0.75), ("100%", 1.00))


def retention_summary(analytics: dict) -> dict:
    """Кратко по каждому ролику из stickman/stats/analytics.json: доля досмотра, подписчики на 1000 просмотров
    и доля зрителей, оставшихся к 10/25/50/75/100 % длины. Значения выше 1.0 — пересмотры."""
    out = {}
    for vid, v in ((analytics or {}).get("videos") or {}).items():
        curve = v.get("retention") or []
        at = {}
        if curve:
            for label, share in _CHECKPOINTS:
                at[label] = round(curve[max(0, min(len(curve) - 1, round(share * len(curve)) - 1))], 3)
        views = v.get("views") or 0
        out[v.get("slug") or vid] = {
            "avg_view_pct": v.get("avg_view_pct"),
            "avg_view_s": v.get("avg_view_s"),
            "subs_per_1000_views": round(v.get("subs_gained", 0) / views * 1000, 2) if views else None,
            "rewatch": (v.get("avg_view_pct") or 0) > 100,
            "at": at,
        }
    return out
