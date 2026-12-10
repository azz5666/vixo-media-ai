"""Минимальный клиент Telegram Bot API на стандартной библиотеке.

Важно: журналы публичного репозитория видит любой, поэтому токен и chat id
никогда не попадают в тексты ошибок и в вывод.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any, Callable, List, Optional

API = "https://api.telegram.org"
MAX_TEXT = 4096
_TOKEN_RE = re.compile(r"^\d{5,}:[A-Za-z0-9_-]{20,}$")

Http = Callable[..., Any]


class TelegramError(RuntimeError):
    """Ошибка работы с Telegram. Текст безопасен для журналов: без токена и адресов запросов."""


def default_http(url: str, payload: Optional[dict] = None, timeout: float = 20.0) -> Any:
    data, headers = None, {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:  # Telegram отвечает JSON-описанием ошибки
        try:
            return json.loads(exc.read().decode("utf-8"))
        except (OSError, ValueError):
            raise TelegramError("Telegram ответил ошибкой HTTP %d" % exc.code) from None
    except (OSError, ValueError):
        # from None: исходное исключение содержит адрес запроса, а в нём токен
        raise TelegramError("Не удалось связаться с Telegram (сеть или неверный ответ)") from None


def _call(token: Optional[str], method: str, payload: Optional[dict] = None, http: Optional[Http] = None) -> Any:
    token = (token or "").strip()
    if not _TOKEN_RE.match(token):
        raise TelegramError("TELEGRAM_BOT_TOKEN не задан или имеет неверный вид")
    response = (http or default_http)("%s/bot%s/%s" % (API, token, method), payload)
    if not isinstance(response, dict) or not response.get("ok"):
        description = response.get("description") if isinstance(response, dict) else None
        raise TelegramError("Telegram: %s" % (description or "неизвестная ошибка"))
    return response.get("result")


def get_me(token: Optional[str], http: Optional[Http] = None) -> dict:
    return _call(token, "getMe", None, http) or {}


def get_updates(token: Optional[str], http: Optional[Http] = None) -> List[dict]:
    return _call(token, "getUpdates", {"timeout": 0, "allowed_updates": ["message"]}, http) or []


def find_chat_id(updates: List[dict]) -> Optional[int]:
    """chat id последнего личного чата, в котором кто-то написал боту."""
    for item in reversed(updates):
        message = item.get("message") if isinstance(item, dict) else None
        chat = message.get("chat") if isinstance(message, dict) else None
        if isinstance(chat, dict) and chat.get("type") == "private" and isinstance(chat.get("id"), int):
            return chat["id"]
    return None


def send_message(token: Optional[str], chat_id: int, text: str, http: Optional[Http] = None) -> Any:
    if not (text or "").strip():
        raise ValueError("Текст сообщения не может быть пустым")
    if len(text) > MAX_TEXT:
        raise ValueError("Текст длиннее лимита Telegram (%d символов)" % MAX_TEXT)
    return _call(token, "sendMessage", {"chat_id": chat_id, "text": text}, http)


def hello(token: Optional[str], http: Optional[Http] = None) -> int:
    """Проверка связи: бот пишет владельцу его chat id. Возвращает chat id."""
    username = get_me(token, http).get("username", "бот")
    chat_id = find_chat_id(get_updates(token, http))
    if chat_id is None:
        raise TelegramError(
            "Никто ещё не писал боту @%s. Открой бота в Telegram, нажми Start (или отправь /start) "
            "и запусти проверку снова" % username
        )
    send_message(
        token,
        chat_id,
        "Бот @%s подключён к VIXO MEDIA AI.\nТвой chat id: %d\nСохрани его в секрет TELEGRAM_CHAT_ID." % (username, chat_id),
        http,
    )
    return chat_id
