"""Клиент локальной модели через Ollama (бесплатно, без ключей)."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Sequence


class LLMError(RuntimeError):
    """Модель недоступна или ответила ошибкой."""


def default_post(url: str, payload: dict, timeout: float, headers: Optional[Dict[str, str]] = None,
                 service: str = "Ollama") -> Any:
    all_headers = {"Content-Type": "application/json"}
    all_headers.update(headers or {})
    request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=all_headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:  # сервис отвечает JSON с описанием ошибки
        try:
            return json.loads(exc.read().decode("utf-8"))
        except (OSError, ValueError):
            raise LLMError("%s ответила ошибкой HTTP %d" % (service, exc.code)) from None
    except (OSError, ValueError):
        # from None: исходное исключение может содержать адрес запроса
        if service == "Ollama":
            raise LLMError("Не удалось получить ответ от Ollama: запущен ли сервер и скачана ли модель?") from None
        raise LLMError("Не удалось связаться с %s (сеть или неверный ответ)" % service) from None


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
        self.label = model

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


# ---------- Gemini (бесплатный тариф Google AI Studio) ----------

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
# Порядок: сначала те, у кого есть бесплатные квоты по документации Google, потом более новая «лёгкая» модель
DEFAULT_GEMINI_MODELS = ("gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-3.5-flash-lite")
_MODEL_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_FALLBACK_CODES = {404, 408, 429, 500, 502, 503, 504}  # модель недоступна или перегружена: пробуем следующую


def _gemini_post(url: str, payload: dict, timeout: float, headers: Dict[str, str]) -> Any:
    return default_post(url, payload, timeout, headers, service="Gemini")


def _extract_text(response: Any) -> Optional[str]:
    candidates = response.get("candidates") if isinstance(response, dict) else None
    if not candidates or not isinstance(candidates, list):
        return None
    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and not p.get("thought"))
    return text if text.strip() else None


class GeminiClient:
    """Клиент Gemini API. Ключ передаётся только в заголовке и вырезается из текстов ошибок."""

    def __init__(
        self,
        api_key: str,
        models: Sequence[str],
        timeout: float = 120.0,
        temperature: float = 0.4,
        post: Optional[Callable[[str, dict, float, Dict[str, str]], Any]] = None,
    ):
        if not (api_key or "").strip():
            raise LLMError("GEMINI_API_KEY не задан")
        names = [m.strip() for m in models if m and m.strip()]
        if not names:
            raise ValueError("Нужна хотя бы одна модель Gemini")
        for name in names:
            if not _MODEL_NAME.match(name):
                raise ValueError("Недопустимое имя модели: %r" % name)
        self._key = api_key.strip()
        self._models = names
        self._timeout = timeout
        self._temperature = temperature
        self._post = post or _gemini_post
        self.label = ", ".join(names)  # после успешного ответа - имя модели, которая ответила

    def _clean(self, text: str) -> str:
        return text.replace(self._key, "***")

    def generate_json(self, prompt: str, system: str = "") -> str:
        payload: Dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": self._temperature, "responseMimeType": "application/json"},
        }
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        headers = {"x-goog-api-key": self._key}
        failures: List[str] = []
        for model in self._models:
            response = self._post(GEMINI_URL % model, payload, self._timeout, headers)
            if isinstance(response, dict) and response.get("error"):
                error = response["error"] if isinstance(response["error"], dict) else {}
                code, status = error.get("code"), error.get("status", "")
                if code in _FALLBACK_CODES:
                    failures.append("%s: %s %s" % (model, code, status))
                    continue
                raise LLMError(self._clean("Gemini отклонила запрос (%s %s): %s"
                                           % (code, status, str(error.get("message", ""))[:200])))
            text = _extract_text(response)
            if text is None:
                failures.append("%s: пустой или заблокированный ответ" % model)
                continue
            self.label = model
            return text
        raise LLMError(self._clean("Ни одна модель Gemini не ответила: " + "; ".join(failures)))
