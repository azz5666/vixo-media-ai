"""Ежедневная сводка в Telegram: что вышло за сутки и как растут просмотры.

    python -m stickman.report            # отправить сводку и сохранить снимок статистики
    python -m stickman.report --dry-run  # только напечатать

Статистику даёт YouTube Data API по ключу YOUTUBE_API_KEY (публичные цифры: просмотры,
лайки, комментарии, подписчики). Снимок прошлого дня лежит в stickman/stats/latest.json,
по нему считается прирост. Плейбук автопилота читает этот же снимок, чтобы понимать,
какие идеи заходят.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

from stickman.publish import PUBLISHED_DIR, _telegram_target
from vixo import instagram, telegram, youtube

STATS_DIR = Path(__file__).resolve().parent / "stats"
PER_DAY = 2


def load_published(directory: Path = PUBLISHED_DIR):
    items = []
    for path in sorted(directory.glob("*.json")):
        try:
            items.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return sorted(items, key=lambda r: r.get("published_at", ""))


def _parse(ts: str):
    try:
        return dt.datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def _delta(now: int, before) -> str:
    if before is None:
        return ""
    d = now - before
    return " (+%d)" % d if d > 0 else ""


def build(published, stats, channel, previous, now: dt.datetime, api_error: str = "",
          ig_stats=None, ig_note: str = "") -> str:
    day_ago = now - dt.timedelta(hours=24)
    fresh = [r for r in published if (_parse(r.get("published_at", "")) or now) >= day_ago]
    prev_videos = (previous or {}).get("videos", {})
    lines = ["📊 Сводка за сутки · %s" % now.strftime("%d.%m.%Y")]
    status = "✅" if len(fresh) >= PER_DAY else "⚠️"
    lines.append("%s Новых роликов: %d из %d" % (status, len(fresh), PER_DAY))
    for r in fresh:
        lines.append("• «%s»\n  %s" % (r.get("title", r.get("slug")), r.get("url", "")))
    if channel:
        subs = channel.get("subscribers")
        prev_ch = (previous or {}).get("channel", {})
        lines.append("")
        lines.append("Канал «%s»" % channel.get("title", ""))
        if subs is not None:
            lines.append("Подписчики: %d%s" % (subs, _delta(subs, prev_ch.get("subscribers"))))
        # Счётчик просмотров канала YouTube обновляет с задержкой в сутки и больше (и может не учитывать
        # Shorts), поэтому показываем его, только когда он не меньше суммы по роликам.
        shorts_total = sum(v["views"] for v in stats.values()) if stats else 0
        if channel.get("views") and channel["views"] >= shorts_total:
            lines.append("Всего просмотров канала: %d%s" % (channel["views"], _delta(channel["views"], prev_ch.get("views"))))
    if api_error:
        lines.append("")
        lines.append("Статистика недоступна: %s" % api_error)
    elif stats:
        total = sum(s["views"] for s in stats.values())
        prev_total = sum(v.get("views", 0) for v in prev_videos.values()) if prev_videos else None
        lines.append("")
        lines.append("Просмотры Shorts: %d%s" % (total, _delta(total, prev_total)))
        lines.append("")
        lines.append("Ролики (по просмотрам):")
        order = sorted(published, key=lambda r: -stats.get(r.get("youtube_id"), {}).get("views", -1))
        for i, r in enumerate(order[:15], 1):
            s = stats.get(r.get("youtube_id"))
            if not s:
                lines.append("%d. %s — нет данных (ролик удалён или скрыт?)" % (i, r.get("slug")))
                continue
            p = prev_videos.get(r["youtube_id"], {})
            lines.append("%d. %s\n   👁 %d%s · 👍 %d%s · 💬 %d%s" % (
                i, s["title"][:60] or r.get("slug"),
                s["views"], _delta(s["views"], p.get("views")),
                s["likes"], _delta(s["likes"], p.get("likes")),
                s["comments"], _delta(s["comments"], p.get("comments"))))
            if s.get("privacy") and s["privacy"] != "public":
                lines.append("   ⚠️ статус: %s" % s["privacy"])
        if len(order) > 15:
            lines.append("…и ещё %d" % (len(order) - 15))
    if ig_stats:
        prev_ig = (previous or {}).get("instagram", {})
        lines.append("")
        lines.append("Instagram Reels:")
        for r in published:
            m = ig_stats.get(r.get("instagram_id"))
            if not m:
                continue
            p = prev_ig.get(r["instagram_id"], {})
            views = ("👁 %d%s · " % (m["views"], _delta(m["views"], p.get("views")))) if m.get("views") is not None else ""
            lines.append("• %s\n   %s👍 %d%s · 💬 %d%s" % (
                (r.get("title") or r.get("slug"))[:60], views,
                m["likes"], _delta(m["likes"], p.get("likes")), m["comments"], _delta(m["comments"], p.get("comments"))))
    if ig_note:
        lines.append(ig_note)
    if not published:
        lines.append("Пока нет опубликованных роликов.")
    return "\n".join(lines)[:4000]


def run(env=None, http=None, tg_http=None, dry_run=False, ig_http=None, published_dir: Path = PUBLISHED_DIR,
        stats_dir: Path = STATS_DIR, now=None) -> int:
    env = dict(os.environ if env is None else env)
    now = now or dt.datetime.now(dt.timezone.utc)
    published = load_published(published_dir)
    latest = stats_dir / "latest.json"
    try:
        previous = json.loads(latest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        previous = None
    stats, channel, api_error = {}, {}, ""
    key = (env.get("YOUTUBE_API_KEY") or "").strip()
    if not key:
        api_error = "нет секрета YOUTUBE_API_KEY (см. docs/YOUTUBE_SETUP.md, шаг 7)"
    elif published:
        try:
            stats = youtube.video_stats(key, [r.get("youtube_id") for r in published], http)
            channel_id = next((r.get("channel_id") for r in published if r.get("channel_id")), "") or \
                next((s.get("channel_id") for s in stats.values() if s.get("channel_id")), "")
            if channel_id:
                channel = youtube.channel_stats(key, channel_id, http)
        except youtube.YouTubeError as exc:
            api_error = str(exc)
    ig_stats, ig_note = {}, ""
    ig_token = (env.get("INSTAGRAM_ACCESS_TOKEN") or "").strip()
    ig_ids = [r.get("instagram_id") for r in published if r.get("instagram_id")]
    if ig_token and ig_ids:
        ig_stats = instagram.media_stats(ig_token, ig_ids, ig_http)
        if not ig_stats:
            ig_note = "\n⚠️ Instagram: статистика не получена (токен истёк? см. docs/INSTAGRAM_SETUP.md)"
    text = build(published, stats, channel, previous, now, api_error, ig_stats, ig_note)
    print(text, flush=True)
    if (stats or ig_stats) and not dry_run:
        stats_dir.mkdir(parents=True, exist_ok=True)
        snap = {"taken_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "channel": channel, "instagram": ig_stats,
                "videos": {vid: dict(s, slug=next((r["slug"] for r in published if r.get("youtube_id") == vid), ""))
                           for vid, s in stats.items()}}
        body = json.dumps(snap, ensure_ascii=False, indent=2) + "\n"
        latest.write_text(body, encoding="utf-8")
        (stats_dir / ("%s.json" % now.strftime("%Y-%m-%d"))).write_text(body, encoding="utf-8")
    if dry_run:
        return 0
    token, chat = _telegram_target(env)
    if token is None:
        print("Telegram не настроен: сводка не отправлена", flush=True)
        return 1
    try:
        telegram.send_message(token, chat, text, http=tg_http)
    except (telegram.TelegramError, ValueError) as exc:
        print("Telegram: %s" % exc, flush=True)
        return 1
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m stickman.report")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    sys.exit(run(dry_run=a.dry_run))


if __name__ == "__main__":
    main()
