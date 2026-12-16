"""Разведчик трендов: реальные данные YouTube (Data API v3) + проверка идей, которые предлагает агент.

`collect()` — только факты: что ищем, какие короткие ролики за последние N дней набрали больше всего,
их просмотры, лайки, скорость (просмотров в сутки), каналы. Цифры никто не придумывает — они из API.
TikTok и Instagram Reels: открытого API трендов у нас нет — в отчёте это честно помечено.
Идеи пишет агент Trend Hunter (company/roles/TREND_HUNTER.md); `validate_ideas()` не пропустит идею
без ссылок-доказательств из собранных данных, если она не помечена как гипотеза.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from collections import Counter
from pathlib import Path

from company import journal, settings
from vixo import youtube

TRENDS = journal.MEMORY / "trends"
UNAVAILABLE = {
    "tiktok": "нет доступа: Research API TikTok выдаётся только после одобрения заявки",
    "instagram": "нет доступа: у Instagram нет открытого API трендов Reels",
    "retention": "нет доступа: YouTube Analytics API (удержание, досмотры) не подключён",
}
STOP = set("the a an and or of to in on for with is are you your my i it this that how what why when shorts short "
           "video videos funny animation de la el en y que".split())
IDEA_FIELDS = ("title", "potential", "relevance", "difficulty", "audience", "why")


def _age_days(published_at: str, now: dt.datetime) -> float:
    try:
        t = dt.datetime.strptime(published_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return 0.0
    return max((now - t).total_seconds() / 86400.0, 0.04)


def collect(env: dict, cfg: dict = None, http=None, now: dt.datetime = None) -> dict:
    cfg = cfg or settings.load()
    now = now or dt.datetime.now(dt.timezone.utc)
    key = (env.get("YOUTUBE_API_KEY") or "").strip()
    tcfg = cfg["trends"]
    after = (now - dt.timedelta(days=tcfg["days"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = {"date": now.strftime("%Y-%m-%d"), "taken_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "source": "YouTube Data API v3 (search.list order=viewCount, videoDuration=short ≤ 4 мин, язык %s, регион %s; videos.list)"
                     % (tcfg.get("language") or "любой", tcfg.get("region") or "любой"),
           "period_days": tcfg["days"], "unavailable": dict(UNAVAILABLE), "queries": [], "errors": [], "ideas": []}
    if not key:
        out["errors"].append("нет секрета YOUTUBE_API_KEY — данные не собраны")
        return out
    for q in tcfg["queries"][:tcfg["max_queries"]]:
        try:
            ids = youtube.search_videos(key, q, after, 15, http=http, language=tcfg.get("language", ""),
                                        region=tcfg.get("region", ""))
            stats = youtube.video_stats(key, ids, http=http)
        except youtube.YouTubeError as exc:
            out["errors"].append("%s: %s" % (q, exc))
            continue
        vids = []
        for vid, s in stats.items():
            age = _age_days(s.get("published_at", ""), now)
            vids.append({"id": vid, "url": "https://youtube.com/shorts/%s" % vid, "title": s.get("title", ""),
                         "channel_id": s.get("channel_id", ""), "published_at": s.get("published_at", ""),
                         "views": s.get("views", 0), "likes": s.get("likes", 0), "comments": s.get("comments", 0),
                         "views_per_day": int(s.get("views", 0) / age),
                         "likes_per_100": round(100.0 * s.get("likes", 0) / s["views"], 2) if s.get("views") else 0})
        vids.sort(key=lambda v: -v["views_per_day"])
        words = Counter(w for v in vids[:10] for w in set(re.findall(r"[a-zа-яё']{3,}", v["title"].lower()))
                        if w not in STOP)
        out["queries"].append({"query": q, "videos": vids[:10],
                               "median_views": sorted(v["views"] for v in vids)[len(vids) // 2] if vids else 0,
                               "top_title_words": [w for w, n in words.most_common(8) if n >= 2]})
    return out


def save(data: dict, trends: Path = TRENDS) -> Path:
    trends.mkdir(parents=True, exist_ok=True)
    p = trends / ("%s.json" % data["date"])
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p


def validate_ideas(ideas: list, data: dict) -> list:
    """Список ошибок (пустой — идеи годятся). Без выдумок: доказательства — ссылки из собранных данных."""
    known = {v["url"] for q in data.get("queries", []) for v in q.get("videos", [])}
    errs = []
    if not ideas:
        errs.append("нет ни одной идеи")
    for n, i in enumerate(ideas, 1):
        miss = [f for f in IDEA_FIELDS if not str(i.get(f, "")).strip()]
        if miss:
            errs.append("идея %d: нет полей %s" % (n, ", ".join(miss)))
        if not (isinstance(i.get("potential"), int) and 1 <= i["potential"] <= 100):
            errs.append("идея %d: potential — целое 1-100" % n)
        if i.get("difficulty") not in ("low", "medium", "high"):
            errs.append("идея %d: difficulty — low/medium/high" % n)
        ev = i.get("evidence") or []
        if not i.get("hypothesis"):
            if not ev:
                errs.append("идея %d: нет evidence (ссылок из собранных данных) — или пометьте hypothesis: true" % n)
            bad = [u for u in ev if u not in known]
            if bad:
                errs.append("идея %d: ссылок нет в собранных данных: %s" % (n, ", ".join(bad[:3])))
    return errs


def attach_ideas(ideas: list, trends: Path = TRENDS, date: str = "") -> Path:
    files = sorted(trends.glob("*.json"))
    if date:
        files = [f for f in files if f.stem == date]
    if not files:
        raise ValueError("нет собранных трендов — сначала workflow «Stickman report» (шаг «Тренды»)")
    data = json.loads(files[-1].read_text(encoding="utf-8"))
    errs = validate_ideas(ideas, data)
    if errs:
        raise ValueError("идеи не приняты:\n- " + "\n- ".join(errs))
    data["ideas"] = sorted(ideas, key=lambda i: -i["potential"])
    files[-1].write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    journal.log("trend_hunter", "ideas", trends.parent, top=data["ideas"][0]["title"], count=len(ideas))
    return files[-1]
