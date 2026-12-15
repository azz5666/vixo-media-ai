"""Публикация готового эпизода: YouTube Shorts (если заданы ключи) + отчёт в Telegram.

    python -m stickman.publish first_cup --video data/output/stickman/first_cup.mp4

Пока YouTube не подключён, видео отправляется в Telegram, чтобы ролик не потерялся.
Instagram и TikTok подключаются отдельно (см. docs/STICKMAN_AUTOPILOT.md).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

from stickman.build import load_meta
from vixo import telegram, youtube


def _telegram_target(env):
    token = (env.get("TELEGRAM_BOT_TOKEN") or "").strip()
    chat = (env.get("TELEGRAM_CHAT_ID") or "").strip()
    if not token or not chat.lstrip("-").isdigit():
        return None, None
    return token, int(chat)


def _video_size(video):
    """Размер и длительность для Telegram; без ffprobe - стандарт Shorts 1080x1920."""
    try:
        from stickman.build import probe
        info = probe(Path(video))
        v = next(st for st in info["streams"] if st.get("codec_type") == "video")
        return int(v["width"]), int(v["height"]), float(info["format"]["duration"])
    except Exception:
        return 1080, 1920, None


PUBLISHED_DIR = Path(__file__).resolve().parent / "published"


def record(slug: str, meta: dict, res: dict, out_dir: Path = PUBLISHED_DIR) -> Path:
    """Журнал публикаций: по нему ежедневный отчёт собирает статистику."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / ("%s.json" % slug)
    data = {"slug": slug, "title": meta["title"], "idea": meta.get("idea", ""),
            "youtube_id": res["id"], "url": res["url"], "privacy": res["privacy"],
            "channel_id": res.get("channel_id", ""),
            "published_at": res.get("published_at") or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def report_text(meta: dict, lines) -> str:
    text = ["✅ Новый ролик опубликован", "«%s»" % meta["title"]]
    if meta.get("idea"):
        text.append("Идея: %s" % meta["idea"])
    if meta.get("duration"):
        text.append("Длительность: %s с" % meta["duration"])
    prod = meta.get("producer") or {}
    if prod.get("score"):
        text.append("Оценка продюсера: %s/10 (кругов приёмки: %s)" % (prod["score"], prod.get("rounds", 1)))
    if prod.get("rewatch"):
        text.append("Пересмотр: %s" % prod["rewatch"])
    text.append("")
    text.extend(lines)
    text.append("")
    text.append("Просмотры и лайки придут в ежедневной сводке.")
    return "\n".join(text)[:4000]


def run(slug: str, video: Path, env=None, tg_http=None, yt_http=None, published_dir: Path = PUBLISHED_DIR) -> int:
    env = dict(os.environ if env is None else env)
    meta = load_meta(slug)
    token, chat = _telegram_target(env)
    published = []
    errors = []
    already = published_dir / ("%s.json" % slug)
    if already.exists():
        # Повторный запуск не должен плодить дубликаты на канале.
        rec = json.loads(already.read_text(encoding="utf-8"))
        print("Уже опубликован: %s - повторно не загружаю" % rec.get("url"), flush=True)
        return 0
    prod = meta.get("producer") or {}
    if prod.get("passed") is False and not prod.get("owner_override"):
        # Продюсер не принял ролик: на канал он не идёт, если владелец сам не велел выложить
        # (owner_override: true — только по прямой команде владельца «публикуй <slug>»).
        print("Продюсер не принял ролик (%s/10) - не публикую" % meta["producer"].get("score"), flush=True)
        if token is not None:
            telegram.send_message(token, chat, "⛔ «%s» не опубликован: не прошёл приёмку продюсера (%s/10)."
                                  % (meta["title"], meta["producer"].get("score")), http=tg_http)
        return 1
    if youtube.configured(env):
        try:
            res = youtube.publish(env, video, meta["title"], meta["description"], meta.get("tags", []),
                                  meta.get("language", "en"), http=yt_http)
            published.append("YouTube: %s (%s)" % (res["url"], res["privacy"]))
            record(slug, meta, res, published_dir)
            if res["privacy"] != "public":
                published.append("YouTube оставил ролик приватным: приложению Google нужна проверка (аудит), "
                                 "см. docs/YOUTUBE_SETUP.md")
        except (youtube.YouTubeError, ValueError) as exc:
            errors.append("YouTube: %s" % exc)
    else:
        missing = [k for k in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN") if not (env.get(k) or "").strip()]
        errors.append("YouTube не подключён, нет секретов: " + ", ".join(missing))
    for line in published + errors:
        print(line, flush=True)
    if token is None:
        print("Telegram не настроен: отчёт не отправлен", flush=True)
        return 0 if published else 1
    try:
        if published:
            telegram.send_message(token, chat, report_text(meta, published + errors), http=tg_http)
        else:
            caption = ("Эпизод «%s» готов, но не опубликован.\n%s" % (meta["title"], "\n".join(errors)))[:1024]
            width, height, duration = _video_size(video)
            telegram.send_video(token, chat, video, caption=caption, http=tg_http,
                                width=width, height=height, duration=duration)
    except (telegram.TelegramError, ValueError) as exc:
        print("Telegram: %s" % exc, flush=True)
        return 1
    # Нет площадки - но ролик дошёл до владельца: это не ошибка конвейера.
    return 0


def preview(slug: str, video: Path, env=None, tg_http=None) -> int:
    """Показать эпизод владельцу без публикации: видео + разбор продюсера (REVIEW.md) в Telegram."""
    env = dict(os.environ if env is None else env)
    meta = load_meta(slug)
    token, chat = _telegram_target(env)
    if token is None:
        print("Telegram не настроен", flush=True)
        return 1
    prod = meta.get("producer") or {}
    head = ["👀 Пробный ролик (не опубликован)", "«%s»" % meta["title"]]
    if meta.get("duration"):
        head.append("Длительность: %s с" % meta["duration"])
    if prod.get("score"):
        head.append("Оценка продюсера: %s/10, кругов приёмки: %s" % (prod["score"], prod.get("rounds", 1)))
    if prod.get("passed") is False:
        head.append("❌ Приёмку продюсера не прошёл — публиковать не рекомендую")
    elif prod.get("passed"):
        head.append("✅ Приёмку продюсера прошёл")
    if prod.get("rewatch"):
        head.append("Пересмотр: %s" % prod["rewatch"])
    review_path = Path(__file__).resolve().parent / "episodes" / slug / "REVIEW.md"
    review = review_path.read_text(encoding="utf-8").strip() if review_path.is_file() else ""
    try:
        width, height, duration = _video_size(video)
        telegram.send_video(token, chat, video, caption="\n".join(head)[:1024], http=tg_http,
                            width=width, height=height, duration=duration)
        chunks = [review[i:i + 3900] for i in range(0, len(review), 3900)] or []
        for i, chunk in enumerate(chunks[:4]):
            telegram.send_message(token, chat, ("🎬 Разбор продюсера\n\n" if i == 0 else "") + chunk, http=tg_http)
        telegram.send_message(token, chat, "Чтобы выложить этот ролик на YouTube, напишите Claude: «публикуй %s»." % slug,
                              http=tg_http)
    except (telegram.TelegramError, ValueError) as exc:
        print("Telegram: %s" % exc, flush=True)
        return 1
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m stickman.publish")
    ap.add_argument("slug")
    ap.add_argument("--video", required=True)
    ap.add_argument("--preview", action="store_true", help="только показать в Telegram, не публиковать")
    a = ap.parse_args(argv)
    sys.exit(preview(a.slug, Path(a.video)) if a.preview else run(a.slug, Path(a.video)))


if __name__ == "__main__":
    main()
