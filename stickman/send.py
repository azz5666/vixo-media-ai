"""Отправляет готовые ролики владельцу в Telegram — чтобы выложить их вручную с телефона.

На каждый эпизод — два сообщения: видео с названием и отдельный текст с подписью (её удобно скопировать целиком).
python -m stickman.send first_cup dead_bulb --dir data/output/stickman
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from stickman.publish import _telegram_target, _video_size, load_meta
from vixo import instagram, telegram


def texts(meta: dict):
    caption = instagram.caption_for(meta["title"], meta.get("description", ""))
    title = caption.split("\n", 1)[0].strip()
    tiktok = caption.replace("#reels", "#fyp")
    return title, "Подпись для TikTok / Instagram (скопируйте целиком):\n\n" + tiktok


def main(argv=None, env=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="+")
    ap.add_argument("--dir", default="data/output/stickman")
    a = ap.parse_args(argv)
    env = dict(os.environ if env is None else env)
    token, chat = _telegram_target(env)
    if token is None:
        print("Telegram не настроен")
        return 1
    failed = 0
    for i, slug in enumerate(a.slugs, 1):
        meta = load_meta(slug)
        title, caption = texts(meta)
        video = Path(a.dir) / ("%s.mp4" % slug)
        width, height, duration = _video_size(video)
        try:
            telegram.send_video(token, chat, video, caption=("%d/%d · %s" % (i, len(a.slugs), title))[:1024],
                                width=width, height=height, duration=duration)
            telegram.send_message(token, chat, caption)
            print("Отправлен: %s" % slug)
        except (telegram.TelegramError, ValueError, OSError) as exc:
            failed += 1
            print("%s: %s" % (slug, exc))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
