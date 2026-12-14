"""Публикация готового эпизода: YouTube Shorts (если заданы ключи) + отчёт в Telegram.

    python -m stickman.publish first_cup --video data/output/stickman/first_cup.mp4

Пока YouTube не подключён, видео отправляется в Telegram, чтобы ролик не потерялся.
Instagram и TikTok подключаются отдельно (см. docs/STICKMAN_AUTOPILOT.md).
"""
from __future__ import annotations

import argparse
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


def run(slug: str, video: Path, env=None, tg_http=None, yt_http=None) -> int:
    env = dict(os.environ if env is None else env)
    meta = load_meta(slug)
    token, chat = _telegram_target(env)
    published = []
    errors = []
    if youtube.configured(env):
        try:
            res = youtube.publish(env, video, meta["title"], meta["description"], meta.get("tags", []),
                                  meta.get("language", "en"), http=yt_http)
            published.append("YouTube: %s (%s)" % (res["url"], res["privacy"]))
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
            telegram.send_message(token, chat, "Новый эпизод «%s»\n%s" % (meta["title"], "\n".join(published + errors)),
                                  http=tg_http)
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


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m stickman.publish")
    ap.add_argument("slug")
    ap.add_argument("--video", required=True)
    a = ap.parse_args(argv)
    sys.exit(run(a.slug, Path(a.video)))


if __name__ == "__main__":
    main()
