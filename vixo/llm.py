"""Клиент локальной модели через Ollama (бесплатно, без ключей)."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Callable, Optional


class LLMError(RuntimeError):
    """Модель недоступна или ответила ошибкой."""


def default_post(url: str, payload: dict, timeout: float) -> Any:
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:  # Ollama отвечает JSON с описанием ошибки
        try:
            return json.loads(exc.read().decode("utf-8"))
        except (OSError, ValueError):
            raise LLMError("Ollama ответила ошибкой HTTP %d" % exc.code) from None
    except (OSError, ValueError):
        raise LLMError("Не удалось получить ответ от Ollama: запущен ли сервер и скачана ли модель?") from None


class OllamaClient:
    def __init__(
        self,
        host: str,
        model: str,
        timeout: float = 600.0,
        temperature: float = 0.4,
        num_ctx: int = 6144,
        post: Optional[Callable[[str, dict, float], Any]] = None,
    ):
        if not host.startswith(("http://", "https://")):
            raise ValueError("Адрес Ollama должен начинаться с http:// или https://")
        self._url = host.rstrip("/") + "/api/generate"
        self._model = model
        self._timeout = timeout
        self._options = {"temperature": temperature, "num_ctx": num_ctx}
        self._post = post or default_post

    def generate_json(self, prompt: str, system: str = "") -> str:
        payload = {
            "model": self._model, "prompt": prompt, "system": system,
            "format": "json", "stream": False, "options": dict(self._options),
        }
        response = self._post(self._url, payload, self._timeout)
        if not isinstance(response, dict):
            raise LLMError("Ollama вернула непонятный ответ")
        if response.get("error"):
            raise LLMError("Ollama: %s" % response["error"])
        text = response.get("response")
        if not isinstance(text, str) or not text.strip():
            raise LLMError("Ollama вернула пустой ответ")
        return text
