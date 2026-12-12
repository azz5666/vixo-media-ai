"""Источник фактов: статья русской Википедии (текст CC BY-SA - при публикации указываем источник)."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional

API = "https://ru.wikipedia.org/w/api.php"
USER_AGENT = "VIXO-MEDIA-AI/0.1 (https://github.com/azz5666/vixo-media-ai; educational project)"


class WikiError(RuntimeError):
    """Статью не удалось получить."""


@dataclass
class Article:
    title: str
    url: str
    text: str


def default_get_json(url: str, headers: Optional[Dict[str, str]] = None, timeout: float = 30.0) -> Any:
    request = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (OSError, ValueError):
        raise WikiError("Не удалось получить данные из Википедии (сеть или неверный ответ)") from None


def cut_at_paragraph(text: str, limit: int) -> str:
    """Обрезает текст по границе абзаца, а если абзацев нет - по концу предложения."""
    if len(text) <= limit:
        return text
    window = text[:limit]
    idx = window.rfind("\n\n")
    if idx >= limit * 0.4:
        return window[:idx].rstrip()
    idx = max(window.rfind(". "), window.rfind("! "), window.rfind("? "))
    if idx > 0:
        return window[:idx + 1]
    return window.rstrip()


def fetch_article(
    topic: str,
    max_chars: int = 4500,
    get_json: Optional[Callable[..., Any]] = None,
) -> Article:
    topic = (topic or "").strip()
    if not topic:
        raise ValueError("Тема не может быть пустой")
    params = {
        "action": "query", "format": "json", "generator": "search", "gsrsearch": topic, "gsrlimit": 1,
        "prop": "extracts|info", "explaintext": 1, "exlimit": 1, "inprop": "url", "redirects": 1,
    }
    url = API + "?" + urllib.parse.urlencode(params)
    data = (get_json or default_get_json)(url, {"User-Agent": USER_AGENT})
    pages = (data or {}).get("query", {}).get("pages", {})
    if not pages:
        raise WikiError("Статья по теме %r не найдена в русской Википедии" % topic)
    page = sorted(pages.values(), key=lambda p: p.get("index", 0))[0]
    text = (page.get("extract") or "").strip()
    if not text:
        raise WikiError("Статья %r пуста" % page.get("title", topic))
    return Article(page.get("title", topic), page.get("fullurl", ""), cut_at_paragraph(text, max_chars))
