"""Подключение TikTok: одноразовый код из адреса после входа -> постоянный ключ (refresh token) в секрете.

Запуск — workflow «TikTok connect». Нужны секреты TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_AUTH_CODE
и GH_SECRETS_TOKEN. Результат: секрет TIKTOK_REFRESH_TOKEN, секрет TIKTOK_AUTH_CODE удаляется.
Ни код, ни токены не печатаются.
"""
from __future__ import annotations

import os
import sys

from stickman import secrets
from stickman.publish import _telegram_target
from vixo import telegram, tiktok

REDIRECT_URI = "https://azz5666.github.io/vixo-media-ai/tiktok/"


def _say(env, text):
    print(text, flush=True)
    token, chat = _telegram_target(env)
    if token is not None:
        try:
            telegram.send_message(token, chat, text)
        except (telegram.TelegramError, ValueError):
            pass


def main(env=None, http=None) -> int:
    env = dict(os.environ if env is None else env)
    key, secret = (env.get("TIKTOK_CLIENT_KEY") or "").strip(), (env.get("TIKTOK_CLIENT_SECRET") or "").strip()
    code = (env.get("TIKTOK_AUTH_CODE") or "").strip()
    need = [n for n, v in (("TIKTOK_CLIENT_KEY", key), ("TIKTOK_CLIENT_SECRET", secret),
                           ("TIKTOK_AUTH_CODE", code)) if not v]
    if need:
        print("TikTok connect: нет секретов %s - нечего делать" % ", ".join(need))
        return 0
    if not secrets.can_write(env):
        _say(env, "TikTok: нужен секрет GH_SECRETS_TOKEN, чтобы сохранить ключ (docs/TIKTOK_SETUP.md, шаг 4)")
        return 1
    try:
        data = tiktok.exchange_code(key, secret, code, env.get("TIKTOK_REDIRECT_URI") or REDIRECT_URI, http)
    except tiktok.TikTokError as exc:
        _say(env, "❌ TikTok не подключён: %s\nСкорее всего код устарел (он действует несколько минут) - "
                  "получите новый по ссылке из docs/TIKTOK_SETUP.md и сразу запустите подключение снова." % exc)
        return 1
    if not secrets.set_secret("TIKTOK_REFRESH_TOKEN", data.get("refresh_token", ""), env):
        _say(env, "TikTok: ключ получен, но GitHub не дал его сохранить (права GH_SECRETS_TOKEN: Secrets - Read and write)")
        return 1
    secrets.delete_secret("TIKTOK_AUTH_CODE", env)
    scopes = data.get("scope", "")
    _say(env, "✅ TikTok подключён. Разрешения: %s.\nСледующие ролики будут приходить в TikTok автоматически." % scopes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
