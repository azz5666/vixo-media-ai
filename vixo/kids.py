"""Детский формат: короткий добрый стишок для малышей вместо пересказа статьи.

Фактов здесь нет, поэтому сверки цитат нет; вместо неё проверяем форму стишка и безопасность слов.
Результат - обычный GenResult, и дальше конвейер (озвучка, субтитры, картинки, сборка) работает как всегда.
"""
from __future__ import annotations

import re
from typing import Callable, List, Optional

from vixo.narration import check_speakable
from vixo.scriptgen import GenResult, Script, ScriptError, parse_script

MIN_LINES = 8
MAX_LINES = 12
LINE_MAX_WORDS = 9  # в запросе просим до 8, проверяем с запасом

# Корни слов, которым нет места в ролике для малышей. Нарочно не «кров», «драк», «боль»: они ловят «кроватку», «дракона», «больше».
BLOCKED_STEMS = (
    "страш", "ужас", "убий", "убит", "убью", "смерт", "умер", "умир", "мертв", "мёртв", "монстр", "кровь", "кровав",
    "злой", "злая", "злые", "ненавид", "ненавиж", "дурак", "глуп", "тупой", "идиот", "водк", "пиво", "пивк", "куриш",
    "курит", "сигарет", "оружи", "война", "войну",
)

_WORD = re.compile(r"[а-яёa-z]+")


def _norm(line: str) -> str:
    return " ".join(_WORD.findall(line.lower()))


def validate_rhyme(script: Script, min_words: int, max_words: int) -> List[str]:
    problems: List[str] = []
    lines = script.sentences
    if not MIN_LINES <= len(lines) <= MAX_LINES:
        problems.append("Строк в стишке %d, нужно от %d до %d" % (len(lines), MIN_LINES, MAX_LINES))
    words = len(" ".join(lines).split())
    if not min_words <= words <= max_words:
        problems.append("Слов в стишке %d, нужно от %d до %d" % (words, min_words, max_words))
    for line in lines:
        count = len(line.split())
        if count > LINE_MAX_WORDS:
            problems.append("Строка слишком длинная (%d слов, не больше %d): «%s»" % (count, LINE_MAX_WORDS, line[:60]))
            break
    normalized = [_norm(line) for line in lines]
    if not any(normalized.count(line) >= 2 for line in set(normalized) if line):
        problems.append("Нужен припев: одна и та же строка должна повториться в стишке не меньше двух раз, слово в слово")
    for line in lines:
        try:
            check_speakable(line)
        except ValueError as exc:
            if str(exc) not in problems:
                problems.append(str(exc))
    found = sorted({w for line in lines for w in _WORD.findall(line.lower()) if w.startswith(BLOCKED_STEMS)})
    if found:
        problems.append("Недопустимые для малышей слова (страшное, злое, взрослое): %s. Замени их добрыми" % ", ".join(found))
    return problems


def build_rhyme_prompt(topic: str, min_words: int, max_words: int, problems: Optional[List[str]] = None) -> str:
    topic = " ".join(topic.split())[:120]
    prompt = (
        "Ты автор добрых стишков и песенок для малышей 2-5 лет на русском языке. Родители включают такие ролики "
        "детям, поэтому всё должно быть безопасным, добрым и понятным.\n"
        "Тема: %(topic)s.\n"
        "Напиши весёлый стишок-песенку для короткого видео (YouTube Shorts, 30-45 секунд).\n\n"
        "Правила:\n"
        "- Строк: 8-12. Каждая строка короткая, 3-8 слов, и заканчивается точкой, восклицательным или вопросительным знаком.\n"
        "- Во всех строках вместе от %(min)d до %(max)d слов.\n"
        "- Строки рифмуются парами или через одну, ритм ровный, как в детской песенке.\n"
        "- Нужен повторяющийся припев: одна короткая строка повторяется слово в слово не меньше трёх раз.\n"
        "- Числа и счёт пиши словами по-русски (раз, два, три), без арабских цифр и латиницы.\n"
        "- Только добрые слова: без страшного, злых героев, драк, ссор и боли, без взрослых тем, без реальных людей "
        "и известных персонажей.\n"
        "- Без эмодзи и хэштегов.\n"
        "- В поле title напиши короткое весёлое название до 40 знаков.\n"
        "- В поле visuals для КАЖДОЙ строки (столько же элементов, сколько в sentences) опиши картинку-иллюстрацию "
        "на английском, 10-25 слов: милые дружелюбные животные, игрушки или предметы, яркие цвета, солнечная обстановка. "
        "Картинка без текста, букв, цифр и логотипов, без реальных людей и узнаваемых персонажей.\n\n"
        "Ответь одним JSON-объектом строго такого вида:\n"
        '{"title": "название", "sentences": ["строка 1", "строка 2", "строка 3"], '
        '"visuals": ["картинка для строки 1", "картинка для строки 2", "картинка для строки 3"]}\n'
    ) % {"topic": topic, "min": min_words, "max": max_words}
    if problems:
        prompt += "\nИсправь ошибки прошлой попытки:\n" + "\n".join("- " + p for p in problems) + "\n"
    return prompt


def generate_rhyme(topic: str, llm: Callable[[str], str], min_words: int, max_words: int, max_attempts: int = 3) -> GenResult:
    """Просит модель написать стишок; при замечаниях возвращает их модели и пробует снова."""
    problems: Optional[List[str]] = None
    last: List[str] = []
    for attempt in range(1, max_attempts + 1):
        raw = llm(build_rhyme_prompt(topic, min_words, max_words, problems))  # ошибки связи с моделью не повторяем
        try:
            script = parse_script(raw, "image")
        except ScriptError as exc:
            last = [str(exc)]
            problems = last
            continue
        last = validate_rhyme(script, min_words, max_words)
        if not last:
            return GenResult(script, attempt, 0, 0)
        problems = last
    raise ScriptError("Не удалось получить подходящий стишок за %d попыток. Последние замечания: %s"
                      % (max_attempts, "; ".join(last)))


def format_rhyme_message(result: GenResult, topic: str, model: str, seconds: float) -> str:
    """Второе сообщение в Telegram: текст стишка (лимит Telegram - 4096 знаков)."""
    script = result.script
    words = len(" ".join(script.sentences).split())
    head = "Стишок для малышей (проба)\nТема: %s\nЗаголовок: %s\n\n" % (" ".join(topic.split())[:120], script.title[:120])
    foot = "\n\nСлов: %d, строк: %d.\nМодель: %s, попыток: %d, время: %.0f с" % (
        words, len(script.sentences), model[:80], result.attempts, seconds)
    body = "\n".join(script.sentences)
    budget = 4096 - len(head) - len(foot)
    if len(body) > budget:
        body = body[:max(0, budget - 1)].rstrip() + "…"
    return head + body + foot
