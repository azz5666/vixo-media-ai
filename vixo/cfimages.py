"""Картинки через Cloudflare Workers AI (модель FLUX.1 schnell): бесплатный дневной лимит 10 000 «нейронов», карта не нужна.

Одна картинка стоит порядка 60 нейронов, то есть в день бесплатно выходит около 170 картинок.
Токен передаётся только в заголовке и вырезается из текстов ошибок.
"""
from __future__ import annotations

import base64
import binascii
import json
import re
import time
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, Optional, Tuple

URL = "https://api.cloudflare.com/client/v4/accounts/%s/ai/run/@cf/black-forest-labs/flux-1-schnell"
_ACCOUNT = re.compile(r"^[0-9a-f]{32}$")
_TOKEN = re.compile(r"^[A-Za-z0-9_-]{40,}$")  # настоящие токены Cloudflare: от 40 знаков, без пробелов
_MIN_IMAGE_BYTES = 2000


class ImageError(RuntimeError):
    """Картинку получить не удалось."""


class ImageAuthError(ImageError):
    """Нет доступа: неверные ключи, повторять бессмысленно."""


class ImageRateLimitError(ImageError):
    """Исчерпан бесплатный дневной лимит."""


def default_post(url: str, payload: dict, headers: Dict[str, str], timeout: float) -> Tuple[int, Any]:
    all_headers = {"Content-Type": "application/json"}
    all_headers.update(headers)
    request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=all_headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read().decode("utf-8"))
        except (OSError, ValueError):
            return exc.code, {}
    except (OSError, ValueError):
        return 0, {}  # нет связи или неверный ответ: считаем временным сбоем


def normalize_account_id(value: Optional[str]) -> Optional[str]:
    """Account ID из того, что вставили: чистый ID, с пробелами, в верхнем регистре или ссылкой из адресной строки."""
    strays = " \t\r\n/\\\"'<>.,;:"  # лишнее по краям при копировании из адресной строки
    text = (value or "").strip(strays).lower()
    if "cloudflare.com/" in text:
        text = text.split("cloudflare.com/", 1)[1].split("/", 1)[0].split("?", 1)[0]
    return text if _ACCOUNT.match(text) else None


def normalize_token(value: Optional[str]) -> Optional[str]:
    """Токен из того, что вставили: без пробелов, кавычек и приставки Bearer. Не похожее на токен - None."""
    text = (value or "").strip(" \t\r\n\"'")
    if text.lower().startswith("bearer"):
        text = text[6:].strip(" \t\r\n\"'")
    return text if _TOKEN.match(text) else None


def _first_error(data: Any) -> str:
    errors = data.get("errors") if isinstance(data, dict) else None
    if isinstance(errors, list) and errors and isinstance(errors[0], dict):
        return str(errors[0].get("message", ""))[:200]
    return ""


def _decode(data: Any) -> bytes:
    if not isinstance(data, dict) or data.get("success") is False:
        raise ImageError("Cloudflare не вернул картинку: %s" % (_first_error(data) or "неизвестная ошибка"))
    encoded = (data.get("result") or {}).get("image")
    if not isinstance(encoded, str) or not encoded:
        raise ImageError("В ответе Cloudflare нет картинки")
    try:
        image = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        raise ImageError("Ответ Cloudflare не удалось расшифровать") from None
    is_jpeg = image.startswith(b"\xff\xd8\xff")
    is_png = image.startswith(b"\x89PNG\r\n\x1a\n")
    if len(image) < _MIN_IMAGE_BYTES or not (is_jpeg or is_png):
        raise ImageError("Ответ Cloudflare не похож на картинку")
    return image


def generate_image(
    prompt: str,
    account_id: Optional[str],
    token: Optional[str],
    steps: int = 4,
    post: Optional[Callable[[str, dict, Dict[str, str], float], Tuple[int, Any]]] = None,
    timeout: float = 120.0,
    retry_delays: Tuple[float, ...] = (2.0, 6.0),
    sleep: Callable[[float], None] = time.sleep,
) -> bytes:
    pasted_length = len((account_id or "").strip())
    account_id = normalize_account_id(account_id)
    pasted_token_length = len((token or "").strip())
    token = normalize_token(token)
    if account_id is None:
        raise ImageAuthError("CLOUDFLARE_ACCOUNT_ID не задан или неверен: получено %d знаков, нужно ровно 32 "
                             "(цифры и буквы a-f)" % pasted_length)
    if token is None:
        raise ImageAuthError("CLOUDFLARE_API_TOKEN не задан или неверен: получено %d знаков; токен - один набор букв, "
                             "цифр, _ и - длиной от 40 знаков, без пробелов" % pasted_token_length)

    def clean(text: str) -> str:
        return text.replace(token, "***")

    # Cloudflare принимает у этой модели только prompt и steps: любое другое поле (был seed) даёт HTTP 400
    payload: Dict[str, Any] = {"prompt": prompt, "steps": steps}
    headers = {"Authorization": "Bearer " + token}
    send = post or default_post
    last = ""
    for attempt in range(len(retry_delays) + 1):
        status, data = send(URL % account_id, payload, headers, timeout)
        if status == 200:
            return _decode(data)
        if status in (401, 403):
            raise ImageAuthError("Cloudflare отклонил токен или у токена нет прав Workers AI (HTTP %d)" % status)
        if status == 429:
            raise ImageRateLimitError("Исчерпан бесплатный дневной лимит Cloudflare Workers AI (HTTP 429)")
        if status == 0 or status >= 500:
            last = "HTTP %d" % status if status else "нет связи"
            if attempt < len(retry_delays):
                sleep(retry_delays[attempt])
            continue
        raise ImageError(clean("Cloudflare отклонил запрос (HTTP %d): %s" % (status, _first_error(data))))
    raise ImageError("Cloudflare не ответил (%s) после %d попыток" % (last, len(retry_delays) + 1))
