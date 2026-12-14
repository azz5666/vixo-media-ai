"""Минимальный клиент Telegram Bot API на стандартной библиотеке.

Важно: журналы публичного репозитория видит любой, поэтому токен и chat id
никогда не попадают в тексты ошибок и в вывод.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

API = "https://api.telegram.org"
MAX_TEXT = 4096
MAX_VIDEO_BYTES = 50 * 1024 * 1024  # лимит Bot API на загрузку файла
_TOKEN_RE = re.compile(r"^\d{5,}:[A-Za-z0-9_-]{20,}$")

Http = Callable[..., Any]


class TelegramError(RuntimeError):
    """Ошибка работы с Telegram. Текст безопасен для журналов: без токена и адресов запросов."""


Files = Dict[str, Tuple[str, bytes, str]]


def _encode_multipart(fields: Dict[str, str], files: Files, boundary: Optional[str] = None) -> Tuple[bytes, str]:
    boundary = boundary or uuid.uuid4().hex
    mark = b"--" + boundary.encode("ascii")
    parts = []
    for name, value in fields.items():
        parts.append(mark + b"\r\n" + ('Content-Disposition: form-data; name="%s"\r\n\r\n' % name).encode("utf-8")
                     + str(value).encode("utf-8") + b"\r\n")
    for name, (filename, content, content_type) in files.items():
        safe_name = filename.replace('"', "_").replace("\r", "").replace("\n", "")
        head = ('Content-Disposition: form-data; name="%s"; filename="%s"\r\nContent-Type: %s\r\n\r\n'
                % (name, safe_name, content_type))
        parts.append(mark + b"\r\n" + head.encode("utf-8") + content + b"\r\n")
    parts.append(mark + b"--\r\n")
    return b"".join(parts), "multipart/form-data; boundary=%s" % boundary


def default_http(url: str, payload: Optional[dict] = None, files: Optional[Files] = None, timeout: float = 20.0) -> Any:
    data, headers = None, {}
    if files:
        data, content_type = _encode_multipart(payload or {}, files)
        headers["Content-Type"] = content_type
        timeout = max(timeout, 300.0)  # загрузка видео может занять время
    elif payload is not None:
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


def validate_token(token: Optional[str]) -> str:
    token = (token or "").strip()
    if not _TOKEN_RE.match(token):
        raise TelegramError("TELEGRAM_BOT_TOKEN не задан или имеет неверный вид")
    return token


def _call(token: Optional[str], method: str, payload: Optional[dict] = None, http: Optional[Http] = None,
          files: Optional[Files] = None) -> Any:
    token = validate_token(token)
    url = "%s/bot%s/%s" % (API, token, method)
    send = http or default_http
    response = send(url, payload) if files is None else send(url, payload, files)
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


def _send_file(token: Optional[str], chat_id: int, method: str, field: str, path: Union[str, Path],
               content_type: str, extra: Dict[str, str], http: Optional[Http]) -> Any:
    path = Path(path)
    if not path.is_file():
        raise ValueError("Файл не найден: %s" % path.name)
    if path.stat().st_size > MAX_VIDEO_BYTES:
        raise ValueError("Файл больше 50 МБ: это лимит Bot API на загрузку")
    fields = {"chat_id": str(chat_id)}
    fields.update(extra)
    return _call(token, method, fields, http, {field: (path.name, path.read_bytes(), content_type)})


def send_video(token: Optional[str], chat_id: int, path: Union[str, Path], caption: str = "",
               http: Optional[Http] = None, width: Optional[int] = None, height: Optional[int] = None,
               duration: Optional[float] = None) -> Any:
    # Без width/height Telegram сам угадывает пропорции и часто сплющивает вертикальное видео.
    extra = {"supports_streaming": "true"}
    if width and height:
        extra["width"], extra["height"] = str(int(width)), str(int(height))
    if duration:
        extra["duration"] = str(int(round(duration)))
    if caption:
        extra["caption"] = caption[:1024]
    return _send_file(token, chat_id, "sendVideo", "video", path, "video/mp4", extra, http)


def send_audio(token: Optional[str], chat_id: int, path: Union[str, Path], caption: str = "", title: str = "",
               http: Optional[Http] = None) -> Any:
    extra = {}
    if caption:
        extra["caption"] = caption[:1024]
    if title:
        extra["title"] = title[:64]
    return _send_file(token, chat_id, "sendAudio", "audio", path, "audio/mp4", extra, http)
