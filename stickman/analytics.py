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
UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
ANALYTICS_SCOPE = "https://www.googleapis.com/auth/yt-analytics.readonly"
SECRETS = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")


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


def _shape_problems(env: Dict[str, str]) -> list:
    """Что не так с видом секретов (значения не раскрываются, только вид)."""
    cid = env["YOUTUBE_CLIENT_ID"].strip()
    secret = env["YOUTUBE_CLIENT_SECRET"].strip()
    token = env["YOUTUBE_REFRESH_TOKEN"].strip()
    out = []
    if not cid.endswith(".apps.googleusercontent.com"):
        what = "это Client secret (начинается с GOCSPX-)" if cid.startswith("GOCSPX-") else \
            "это Refresh token (начинается с 1//)" if cid.startswith("1//") else "он должен заканчиваться на .apps.googleusercontent.com"
        out.append("YOUTUBE_CLIENT_ID не похож на Client ID: %s." % what)
    if not secret.startswith("GOCSPX-"):
        out.append("YOUTUBE_CLIENT_SECRET не похож на Client secret: он начинается с GOCSPX-.")
    if not token.startswith("1//"):
        out.append("YOUTUBE_REFRESH_TOKEN не похож на Refresh token: он начинается с 1//.")
    return out


def _refresh_failure_hints(error_text: str, env: Dict[str, str]) -> list:
    if "invalid_client" in error_text:
        problems = _shape_problems(env)
        if problems:
            return problems + ["Исправьте эти секреты в GitHub (Settings → Secrets and variables → Actions)."]
        return ["Google не нашёл OAuth-клиент: три секрета похожи на правильные, но YOUTUBE_CLIENT_ID начинается с %s. "
                "Сравните это начало с Client ID, который вы вводили в oauthplayground (Use your own OAuth credentials), "
                "и вставьте в YOUTUBE_CLIENT_ID именно его; YOUTUBE_CLIENT_SECRET нужен от того же клиента."
                % env["YOUTUBE_CLIENT_ID"].strip()[:6]]
    if "invalid_grant" in error_text:
        return ["Refresh token отозван, просрочен или получен для другого клиента: получите новый в oauthplayground "
                "и обновите YOUTUBE_REFRESH_TOKEN."]
    return _shape_problems(env) or ["Проверьте три секрета YOUTUBE_* в GitHub."]


def check(env: Dict[str, str], today: Optional[str] = None, http: Optional[Http] = None):
    """Проверка доступа без записи файлов: (всё ли хорошо, строки отчёта). Секреты в отчёт не попадают."""
    missing = [k for k in SECRETS if not (env.get(k) or "").strip()]
    if missing:
        return False, ["YouTube: не заданы секреты %s." % ", ".join(missing)]
    try:
        tokens = youtube.refresh_tokens(env["YOUTUBE_CLIENT_ID"], env["YOUTUBE_CLIENT_SECRET"],
                                        env["YOUTUBE_REFRESH_TOKEN"], http)
    except YouTubeError as exc:
        return False, ["YouTube: Google не выдал доступ: %s" % exc] + _refresh_failure_hints(str(exc), env)
    ok = True
    scopes = set((tokens.get("scope") or "").split())
    known = "scope" in tokens
    has_up, has_an = UPLOAD_SCOPE in scopes, ANALYTICS_SCOPE in scopes
    if known:
        lines = ["YOUTUBE_REFRESH_TOKEN: Google выдал доступ. Загрузка видео (youtube.upload): %s. "
                 "Удержание зрителей (yt-analytics.readonly): %s." % ("да" if has_up else "НЕТ", "да" if has_an else "НЕТ")]
        if not has_up:
            ok = False
            lines.append("Нет доступа youtube.upload: получите Refresh token заново, указав оба доступа, и обновите секрет.")
        if not has_an:
            ok = False
            lines.append("Нет доступа yt-analytics.readonly: получите Refresh token заново в oauthplayground "
                         "с двумя доступами (youtube.upload и yt-analytics.readonly) и обновите YOUTUBE_REFRESH_TOKEN.")
    else:
        lines = ["YOUTUBE_REFRESH_TOKEN: Google выдал доступ, но не назвал разрешения; проверяю отчётом."]
    if known and not has_an:
        return ok, lines
    day = dt.datetime.strptime(today, "%Y-%m-%d") if today else dt.datetime.now(dt.timezone.utc)
    end, start = day.strftime("%Y-%m-%d"), (day - dt.timedelta(days=7)).strftime("%Y-%m-%d")
    try:
        views = yt_analytics.channel_probe(tokens["access_token"], start, end, http)
        lines.append("YouTube Analytics отвечает: просмотры канала за 7 дней — %d. Удержание зрителей будет выгружаться." % views)
    except YouTubeError as exc:
        ok = False
        text = str(exc)
        if "accessNotConfigured" in text or "has not been used" in text or "is disabled" in text:
            lines.append("YouTube Analytics API не включён в Google Cloud: откройте "
                         "console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com в том же проекте, "
                         "где ключ YouTube, и нажмите Enable.")
        else:
            lines.append("YouTube Analytics не отдал отчёт: %s" % text)
    return ok, lines


def _default_http():
    return youtube.default_http


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stats", default=str(STATS_DIR / "latest.json"))
    ap.add_argument("--out", default=str(STATS_DIR / "analytics.json"))
    ap.add_argument("--check", action="store_true", help="только проверить доступ, ничего не записывать")
    a = ap.parse_args(argv)
    env = dict(os.environ)
    if a.check:
        ok, lines = check(env, http=_default_http())
        print("\n".join(lines))
        return 0 if ok else 1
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
