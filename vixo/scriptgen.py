"""Сценарий ролика по статье-источнику: генерация моделью, проверка фактов по цитатам, повтор с обратной связью.

Что проверка гарантирует: каждое утверждение сценария привязано к цитате, которая реально есть в тексте источника.
Чего НЕ гарантирует: что сам источник верен и что модель правильно поняла цитату. Поэтому в режиме
manual_approval готовый ролик перед публикацией показывается человеку.
"""
from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass, field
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
    visuals: List[str] = field(default_factory=list)  # запрос для стокового видео на каждую фразу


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

def clean_query(raw: object) -> str:
    """Запрос для стокового поиска: короткая английская фраза без знаков препинания (не больше 6 слов)."""
    if not isinstance(raw, str):
        return ""
    return " ".join(re.sub(r"[^A-Za-z0-9 ]+", " ", raw).lower().split()[:6])



def clean_image_prompt(raw: object) -> str:
    """Описание картинки для ИИ: английский текст до 40 слов, без знаков, кроме запятых."""
    if not isinstance(raw, str):
        return ""
    text = " ".join(re.sub(r"[^A-Za-z0-9 ,'\-]+", " ", raw).split())
    text = re.sub(r"\s+,", ",", text)
    return " ".join(text.split()[:40]).strip(" ,")


def parse_script(raw: str, visual_kind: str = "stock") -> Script:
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
    raw_visuals = data.get("visuals")
    cleaner = clean_image_prompt if visual_kind == "image" else clean_query
    queries = [cleaner(v) for v in raw_visuals] if isinstance(raw_visuals, list) else []
    queries = (queries + [""] * len(sentences))[:len(sentences)]  # по запросу на каждую фразу
    return Script(
        title.strip() if isinstance(title, str) and title.strip() else "Без названия",
        [" ".join(s.split()) for s in sentences],
        claims,
        queries,
    )


HOOK_MAX_WORDS = 12  # в запросе просим до 10, проверяем с запасом
# Вступления, после которых Shorts пролистывают: хук должен начинаться сразу с сути
BAD_OPENERS = (
    "привет", "здравствуй", "добрый день", "добрый вечер", "всем привет", "друзья", "дорогие", "ребята",
    "сегодня", "знаете ли", "вы знали", "знали ли", "в этом видео", "в этом ролике",
)


def validate_script(script: Script, source: str, min_words: int, max_words: int, min_ratio: float) -> List[str]:
    problems: List[str] = []
    words = len(" ".join(script.sentences).split())
    if not min_words <= words <= max_words:
        problems.append("Слов в сценарии %d, нужно от %d до %d" % (words, min_words, max_words))
    first = script.sentences[0]
    if len(first.split()) > HOOK_MAX_WORDS:
        problems.append("Первая фраза (хук) слишком длинная: %d слов, нужно не больше %d. Сделай её короче и резче"
                        % (len(first.split()), HOOK_MAX_WORDS))
    if first.lower().lstrip(' «"“—-').startswith(BAD_OPENERS):
        problems.append("Не начинай с приветствия и вводных слов («привет», «сегодня», «знаете ли вы», «в этом видео»): "
                        "первая фраза сразу называет самый шокирующий факт или задаёт острый вопрос")
    if not script.sentences[-1].rstrip().endswith("?"):
        problems.append("Последняя фраза должна быть вопросом к зрителю, на который хочется ответить в комментариях")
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

_STOCK_RULE = (
    "- В поле visuals для КАЖДОЙ фразы (столько же элементов, сколько в sentences) напиши запрос для поиска "
    "стокового видео на английском, 2-4 слова: конкретная картинка, которую можно снять на камеру "
    "(например: crowd dancing street, old coins close up, dark forest fog). "
    "Без имён людей и названий мест."
)
_IMAGE_RULE = (
    "- В поле visuals для КАЖДОЙ фразы (столько же элементов, сколько в sentences) опиши картинку-иллюстрацию "
    "на английском, 10-25 слов: что изображено, обстановка, время суток, настроение (например: a crowd of dancers "
    "in a medieval street at night, torches, fog, dramatic light). Картинка без текста, надписей и логотипов, без "
    "узнаваемых реальных людей; предпочитай общий или средний план, не крупные лица."
)


def _visuals_rule(visual_kind: str) -> str:
    return _IMAGE_RULE if visual_kind == "image" else _STOCK_RULE


def build_prompt(article: Article, min_words: int, max_words: int, problems: Optional[List[str]] = None,
                 visual_kind: str = "stock") -> str:
    prompt = (
        "Ты автор вирусных коротких видео (YouTube Shorts) на русском языке. Цель: зритель досматривает ролик до конца "
        "и хочет посмотреть ещё.\n"
        "Пиши сценарий ТОЛЬКО по фактам из ИСТОЧНИКА ниже, ничего не выдумывай. Но выбирай из источника самое "
        "неожиданное, странное и шокирующее и подавай это как захватывающую историю, а не как пересказ статьи.\n\n"
        "Структура ролика:\n"
        "1. ХУК - первая фраза, не больше 10 слов: самый шокирующий или загадочный факт из источника либо острый вопрос, "
        "на который сразу хочется узнать ответ. НЕ начинай с приветствия, слов «сегодня», «знаете ли вы», «в этом видео».\n"
        "2. ЗАВЯЗКА - 2-3 фразы: коротко объясни, что произошло, и оставь недосказанность («но это ещё не самое странное»).\n"
        "3. НАРАСТАНИЕ - 4-6 коротких фраз, каждый следующий факт неожиданнее предыдущего. Связки: «но», «и тут», "
        "«а потом», «а теперь самое жуткое» или «самое невероятное».\n"
        "4. ФИНАЛ - главная загадка или развязка, а последняя фраза - вопрос зрителю, на который хочется ответить в "
        "комментариях.\n\n"
        "Правила:\n"
        "- Тема: %(title)s.\n"
        "- Во всех фразах вместе от %(min)d до %(max)d слов, это примерно %(smin)d-%(smax)d фраз (ролик 35-55 секунд). "
        "Короткий сценарий не подходит.\n"
        "- Фразы короткие, живые, разговорные, по 5-12 слов, каждая заканчивается точкой, вопросительным или "
        "восклицательным знаком. Обращайся к зрителю на «ты».\n"
        "- Не обманывай: хук и все утверждения должны быть правдой из источника. Если в источнике сказано "
        "«предположительно» или «по одной из версий», так и говори и не выдавай догадки за факты.\n"
        "- Не заменяй факты пустыми словами вроде «шок», «невероятно», «вы не поверите».\n"
        "- Числа, годы и названия пиши словами по-русски, без арабских цифр и латиницы. Римские цифры тоже пиши "
        "словами (например: шестнадцатый век, тысяча девятьсот двадцатый год).\n"
        "- Без эмодзи и хэштегов.\n"
        "- В поле claims перечисли 4-8 главных фактов ролика (хук тоже). Для каждого в поле quote дословно скопируй из "
        "ИСТОЧНИКА фрагмент (25-200 знаков), на котором факт основан: копируй его символ в символ, без изменений. "
        "Если подходящего фрагмента в ИСТОЧНИКЕ нет, не используй этот факт.\n"
        "- В поле title напиши короткий цепляющий, но честный заголовок до 60 знаков.\n"
        "%(visuals_rule)s\n\n"
        "Ответь одним JSON-объектом строго такого вида:\n"
        '{"title": "заголовок", "sentences": ["хук", "фраза 2", "последняя фраза-вопрос"], '
        '"visuals": ["запрос для хука", "запрос для фразы 2", "запрос для последней фразы"], '
        '"claims": [{"fact": "факт своими словами", "quote": "дословная цитата из источника"}]}\n\n'
        "ИСТОЧНИК (%(url)s):\n%(text)s\n"
    ) % {"title": article.title, "min": min_words, "max": max_words, "url": article.url, "text": article.text,
         "smin": max(1, min_words // 8), "smax": max(2, max_words // 7), "visuals_rule": _visuals_rule(visual_kind)}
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
    visual_kind: str = "stock",
) -> GenResult:
    """Просит модель написать сценарий; при ошибках возвращает ей список замечаний и пробует снова."""
    problems: Optional[List[str]] = None
    last: List[str] = []
    for attempt in range(1, max_attempts + 1):
        raw = llm(build_prompt(article, min_words, max_words, problems, visual_kind))  # ошибки связи с моделью не повторяем
        try:
            script = parse_script(raw, visual_kind)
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

def format_script_message(result: GenResult, article: Article, model: str, seconds: float,
                          credits: Optional[List[str]] = None) -> str:
    script = result.script
    words = len(" ".join(script.sentences).split())
    head = "Сценарий (тест, Этап 3)\nТема: %s\nЗаголовок: %s\n\n" % (article.title, script.title)
    foot = (
        "\n\nСлов: %d. Факты подтверждены цитатами из источника: %d из %d.\n"
        "Источник: %s\nМодель: %s, попыток: %d, время: %.0f с"
        % (words, result.verified, result.total, article.url, model, result.attempts, seconds)
    )
    if credits:
        foot += "\nКадры: " + "; ".join(credits)
    body = "\n".join(script.sentences)
    budget = 4096 - len(head) - len(foot)
    if len(body) > budget:
        body = body[:max(0, budget - 1)].rstrip() + "…"
    return head + body + foot
