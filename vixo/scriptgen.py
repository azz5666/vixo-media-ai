"""Сценарий ролика по статье-источнику: генерация моделью, проверка фактов по цитатам, повтор с обратной связью.

Что проверка гарантирует: каждое утверждение сценария привязано к цитате, которая реально есть в тексте источника.
Чего НЕ гарантирует: что сам источник верен и что модель правильно поняла цитату. Поэтому в режиме
manual_approval готовый ролик перед публикацией показывается человеку.
"""
from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass
from typing import Callable, List, Optional

from vixo.narration import check_speakable
from vixo.wiki import Article


class ScriptError(RuntimeError):
    """Не удалось получить подходящий сценарий."""


@dataclass
class Claim:
    fact: str
    quote: str


@dataclass
class Script:
    title: str
    sentences: List[str]
    claims: List[Claim]


@dataclass
class GenResult:
    script: Script
    attempts: int
    verified: int
    total: int


# ---------- сверка цитат ----------

def _norm(text: str) -> str:
    text = text.lower().replace("ё", "е")
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


def quote_supported(source: str, quote: str, min_chars: int = 20, min_ratio: float = 0.8) -> bool:
    """Цитата найдена в источнике, если её самый длинный совпадающий кусок покрывает не менее 80% цитаты.

    Регистр, пунктуация и пробелы не важны; короткие цитаты (меньше 20 знаков) ничего не доказывают.
    """
    needle = _norm(quote)
    if len(needle) < min_chars:
        return False
    haystack = _norm(source)
    match = difflib.SequenceMatcher(None, haystack, needle, autojunk=False).find_longest_match(
        0, len(haystack), 0, len(needle)
    )
    return match.size / len(needle) >= min_ratio


# ---------- разбор и проверка ----------

def parse_script(raw: str) -> Script:
    text = raw.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.S)
    if fenced:
        text = fenced.group(1)
    try:
        data = json.loads(text)
    except ValueError:
        raise ScriptError("Ответ модели не является корректным JSON") from None
    if not isinstance(data, dict):
        raise ScriptError("Ответ модели должен быть JSON-объектом")
    sentences = data.get("sentences")
    if not isinstance(sentences, list) or not sentences or not all(isinstance(s, str) and s.strip() for s in sentences):
        raise ScriptError("В ответе нет списка фраз sentences")
    raw_claims = data.get("claims", [])
    if not isinstance(raw_claims, list):
        raise ScriptError("claims должен быть списком")
    claims = [
        Claim(item["fact"].strip(), item["quote"].strip())
        for item in raw_claims
        if isinstance(item, dict) and isinstance(item.get("fact"), str) and isinstance(item.get("quote"), str)
    ]
    title = data.get("title")
    return Script(
        title.strip() if isinstance(title, str) and title.strip() else "Без названия",
        [" ".join(s.split()) for s in sentences],
        claims,
    )


def validate_script(script: Script, source: str, min_words: int, max_words: int, min_ratio: float) -> List[str]:
    problems: List[str] = []
    words = len(" ".join(script.sentences).split())
    if not min_words <= words <= max_words:
        problems.append("Слов в сценарии %d, нужно от %d до %d" % (words, min_words, max_words))
    for sentence in script.sentences:
        try:
            check_speakable(sentence)
        except ValueError as exc:
            if str(exc) not in problems:
                problems.append(str(exc))
    if not script.claims:
        problems.append("Нет ни одного факта в списке claims: каждый факт ролика должен иметь цитату из источника")
    else:
        unsupported = [c for c in script.claims if not quote_supported(source, c.quote)]
        supported = len(script.claims) - len(unsupported)
        if supported / len(script.claims) < min_ratio:
            problems.append(
                "Цитаты не найдены в источнике (подтверждено %d из %d), убери или исправь факты: %s"
                % (supported, len(script.claims), "; ".join(c.fact for c in unsupported[:3]))
            )
    return problems


# ---------- запрос к модели ----------

def build_prompt(article: Article, min_words: int, max_words: int, problems: Optional[List[str]] = None) -> str:
    prompt = (
        "Ты сценарист коротких вертикальных видео (YouTube Shorts) на русском языке.\n"
        "Напиши сценарий ролика ТОЛЬКО по фактам из ИСТОЧНИКА ниже. Ничего не выдумывай и не добавляй от себя.\n\n"
        "Требования:\n"
        "- Тема: %(title)s.\n"
        "- Во всех фразах вместе от %(min)d до %(max)d слов, это примерно %(smin)d-%(smax)d фраз (ролик 35-55 секунд). "
        "Короткий сценарий не подходит.\n"
        "- Первая фраза - зацепка, которая вызывает интерес, но не обманывает.\n"
        "- Короткие разговорные фразы по 6-15 слов, каждая заканчивается точкой, вопросительным или восклицательным знаком.\n"
        "- Числа, годы и названия пиши словами по-русски, без арабских цифр и латиницы. Римские цифры тоже пиши "
        "словами (например: шестнадцатый век, тысяча девятьсот двадцатый год).\n"
        "- Без эмодзи, хэштегов и призывов подписаться.\n"
        "- В поле claims перечисли 4-8 главных фактов ролика. Для каждого в поле quote дословно скопируй из "
        "ИСТОЧНИКА фрагмент (25-200 знаков), на котором факт основан: копируй его символ в символ, без изменений. "
        "Если подходящего фрагмента в ИСТОЧНИКЕ нет, не используй этот факт.\n\n"
        "Ответь одним JSON-объектом строго такого вида:\n"
        '{"title": "короткий заголовок", "sentences": ["фраза 1", "фраза 2"], '
        '"claims": [{"fact": "факт своими словами", "quote": "дословная цитата из источника"}]}\n\n'
        "ИСТОЧНИК (%(url)s):\n%(text)s\n"
    ) % {"title": article.title, "min": min_words, "max": max_words, "url": article.url, "text": article.text,
         "smin": max(1, min_words // 8), "smax": max(2, max_words // 7)}
    if problems:
        prompt += "\nИсправь ошибки прошлой попытки:\n" + "\n".join("- " + p for p in problems) + "\n"
    return prompt


def generate_script(
    article: Article,
    llm: Callable[[str], str],
    min_words: int,
    max_words: int,
    min_ratio: float,
    max_attempts: int = 3,
) -> GenResult:
    """Просит модель написать сценарий; при ошибках возвращает ей список замечаний и пробует снова."""
    problems: Optional[List[str]] = None
    last: List[str] = []
    for attempt in range(1, max_attempts + 1):
        raw = llm(build_prompt(article, min_words, max_words, problems))  # ошибки связи с моделью не повторяем
        try:
            script = parse_script(raw)
        except ScriptError as exc:
            last = [str(exc)]
            problems = last
            continue
        last = validate_script(script, article.text, min_words, max_words, min_ratio)
        if not last:
            supported = sum(1 for c in script.claims if quote_supported(article.text, c.quote))
            return GenResult(script, attempt, supported, len(script.claims))
        problems = last
    raise ScriptError("Не удалось получить подходящий сценарий за %d попыток. Последние замечания: %s"
                      % (max_attempts, "; ".join(last)))


# ---------- сообщение в Telegram ----------

def format_script_message(result: GenResult, article: Article, model: str, seconds: float) -> str:
    script = result.script
    words = len(" ".join(script.sentences).split())
    head = "Сценарий (тест, Этап 3)\nТема: %s\nЗаголовок: %s\n\n" % (article.title, script.title)
    foot = (
        "\n\nСлов: %d. Факты подтверждены цитатами из источника: %d из %d.\n"
        "Источник: %s\nМодель: %s, попыток: %d, время: %.0f с"
        % (words, result.verified, result.total, article.url, model, result.attempts, seconds)
    )
    body = "\n".join(script.sentences)
    budget = 4096 - len(head) - len(foot)
    if len(body) > budget:
        body = body[:max(0, budget - 1)].rstrip() + "…"
    return head + body + foot
