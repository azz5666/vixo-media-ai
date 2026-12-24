"""YouTube Analytics API: досмотры и удержание по роликам.

Нужен доступ yt-analytics.readonly в YOUTUBE_REFRESH_TOKEN (см. docs/YOUTUBE_SETUP.md, шаг «Удержание»).
Токен доступа получает vixo.youtube.access_token. В тексте ошибок нет ни токена, ни адреса запроса.
"""
from __future__ import annotations

import json
import urllib.parse
from typing import Dict, List, Optional

from vixo import youtube
from vixo.youtube import Http, YouTubeError, _error_text, default_http

REPORTS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"
SUMMARY_METRICS = ("views", "estimatedMinutesWatched", "averageViewDuration", "averageViewPercentage",
                   "subscribersGained")


def _report(token: str, params: Dict[str, str], http: Optional[Http]) -> dict:
    query = urllib.parse.urlencode(params)
    status, _, data = (http or default_http)(
        "GET", REPORTS_URL + "?" + query, {"Authorization": "Bearer " + token, "Accept": "application/json"}, None)
    if status != 200:
        raise YouTubeError("YouTube Analytics не отдал отчёт (HTTP %d): %s" % (status, _error_text(data)))
    return json.loads(data.decode("utf-8"))


def _base(video_id: str, start: str, end: str) -> Dict[str, str]:
    return {"ids": "channel==MINE", "startDate": start, "endDate": end, "filters": "video==%s" % video_id}


def video_summary(token: str, video_id: str, start: str, end: str, http: Optional[Http] = None) -> dict:
    """Итоги по ролику за период: просмотры, минуты, средняя длина и доля досмотра, новые подписчики.
    Пустой словарь, если данных ещё нет (ролик слишком свежий)."""
    data = _report(token, dict(_base(video_id, start, end), metrics=",".join(SUMMARY_METRICS)), http)
    rows = data.get("rows") or []
    if not rows:
        return {}
    names = [c.get("name") for c in data.get("columnHeaders", [])]
    return dict(zip(names, rows[0]))


def retention(token: str, video_id: str, start: str, end: str, http: Optional[Http] = None) -> List[float]:
    """Кривая удержания: доля зрителей на каждом шаге времени ролика (около 100 точек от начала до конца).
    Значения выше 1.0 значат пересмотры."""
    data = _report(token, dict(_base(video_id, start, end), dimensions="elapsedVideoTimeRatio",
                               metrics="audienceWatchRatio", sort="elapsedVideoTimeRatio"), http)
    names = [c.get("name") for c in data.get("columnHeaders", [])]
    idx = names.index("audienceWatchRatio") if "audienceWatchRatio" in names else 1
    return [float(r[idx]) for r in (data.get("rows") or [])]


def granted_scopes(client_id: str, client_secret: str, refresh_token: str, http: Optional[Http] = None) -> set:
    """Какие доступы реально выдал Google для этого refresh token (по ответу на обновление)."""
    return set((youtube.refresh_tokens(client_id, client_secret, refresh_token, http).get("scope") or "").split())


def channel_probe(token: str, start: str, end: str, http: Optional[Http] = None) -> int:
    """Просмотры всего канала за период: самая дешёвая проверка, что Analytics API включён и доступ есть."""
    data = _report(token, {"ids": "channel==MINE", "startDate": start, "endDate": end, "metrics": "views"}, http)
    rows = data.get("rows") or []
    return int(rows[0][0]) if rows else 0
