"""Выгрузка удержания и досмотров по роликам канала в stickman/stats/analytics.json.

    python -m stickman.analytics            # по снимку stickman/stats/latest.json
    python -m stickman.analytics --stats X --out Y

Нужны секреты YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN (токен с доступом
yt-analytics.readonly). Результат читает совет директоров (company/board.py -> growth.json, ключ retention).
Данные Analytics приходят с задержкой около двух суток: у совсем свежих роликов отчёт пустой, они пропускаются.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Dict, Optional

from vixo import yt_analytics, youtube
from vixo.youtube import Http, YouTubeError

STATS_DIR = Path(__file__).resolve().parent / "stats"


def _start_date(published_at: str, today: str) -> str:
    day = (published_at or "")[:10]
    if len(day) != 10 or day > today:
        return today
    return day


def collect(env: Dict[str, str], stats_path: Path, out_path: Path, today: Optional[str] = None,
            http: Optional[Http] = None) -> dict:
    stats = json.loads(Path(stats_path).read_text(encoding="utf-8"))
    today = today or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    token = youtube.access_token(env.get("YOUTUBE_CLIENT_ID", ""), env.get("YOUTUBE_CLIENT_SECRET", ""),
                                 env.get("YOUTUBE_REFRESH_TOKEN", ""), http)
    videos, errors, empty = {}, {}, 0
    for vid, meta in (stats.get("videos") or {}).items():
        if meta.get("privacy", "public") != "public":
            continue
        start = _start_date(meta.get("published_at", ""), today)
        try:
            summary = yt_analytics.video_summary(token, vid, start, today, http)
            if not summary:
                empty += 1
                continue
            curve = yt_analytics.retention(token, vid, start, today, http)
        except YouTubeError as exc:
            errors[vid] = str(exc)
            continue
        videos[vid] = {
            "slug": meta.get("slug", ""),
            "views": int(summary.get("views", 0) or 0),
            "minutes_watched": summary.get("estimatedMinutesWatched", 0),
            "avg_view_s": summary.get("averageViewDuration", 0),
            "avg_view_pct": summary.get("averageViewPercentage", 0),
            "subs_gained": int(summary.get("subscribersGained", 0) or 0),
            "retention": [round(x, 4) for x in curve],
        }
    out = {"taken_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "videos": videos, "errors": errors}
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"ok": len(videos), "failed": len(errors), "empty": empty}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stats", default=str(STATS_DIR / "latest.json"))
    ap.add_argument("--out", default=str(STATS_DIR / "analytics.json"))
    a = ap.parse_args(argv)
    env = dict(os.environ)
    if not youtube.configured(env):
        print("Нет секретов: нужны YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN.")
        return 1
    if not Path(a.stats).exists():
        print("Нет снимка статистики: %s" % a.stats)
        return 1
    try:
        res = collect(env, Path(a.stats), Path(a.out))
    except YouTubeError as exc:
        print("Удержание не выгружено: %s" % exc)
        return 1
    print("Удержание: роликов %(ok)d, без данных %(empty)d, ошибок %(failed)d." % res)
    return 0 if res["ok"] or not res["failed"] else 1


if __name__ == "__main__":
    sys.exit(main())
