import json

import pytest

from vixo.kids import build_rhyme_prompt, format_rhyme_message, generate_rhyme, validate_rhyme
from vixo.scriptgen import GenResult, Script, ScriptError

CHORUS = "Раз, два, три, четыре, пять, будем зверят мы считать!"
GOOD = [
    CHORUS,
    "Зайка прыгает на лужайке.",
    "Лисёнок гуляет, цветы собирает.",
    CHORUS,
    "Ёжик топает по тропинке.",
    "Мишка машет нам с картинки.",
    "Белочка грызёт орешки.",
    CHORUS,
    "Все зверята тут как тут.",
    "Мы их вместе сосчитаем, и друзьями назовём!",
]
LOW, HIGH = 40, 90


def script(lines, visuals=None):
    return Script("Считаем зверят", list(lines), [], visuals or ["a cute bunny in a sunny meadow"] * len(lines))


def raw(lines):
    return json.dumps({"title": "Считаем зверят", "sentences": lines, "visuals": ["a cute bunny in a meadow"] * len(lines)},
                      ensure_ascii=False)


def test_a_good_rhyme_with_a_chorus_has_no_problems():
    assert validate_rhyme(script(GOOD), LOW, HIGH) == []


@pytest.mark.parametrize("count", [6, 7, 13, 14])
def test_wrong_line_count_is_reported(count):
    """Ловит: модель вернула 6 или 14 строк вместо 8-12 - ролик выйдет слишком коротким или длинным."""
    lines = (GOOD * 2)[:count]
    problems = validate_rhyme(script(lines), 1, 500)
    assert any("Строк" in p and str(count) in p for p in problems)


def test_a_rhyme_without_a_repeating_line_has_no_chorus():
    lines = ["Строка номер %s про зайку." % word for word in
             ["первая", "вторая", "третья", "четвёртая", "пятая", "шестая", "седьмая", "восьмая", "девятая"]]
    assert any("припев" in p for p in validate_rhyme(script(lines), 1, 500))


def test_a_line_that_is_too_long_is_reported():
    lines = list(GOOD)
    lines[1] = "Зайка очень весело прыгает по зелёной лужайке рядом с домиком."
    assert any("длинная" in p for p in validate_rhyme(script(lines), 1, 500))


def test_digits_and_latin_are_reported_as_numbers_in_words():
    """Ловит: «1, 2, 3» - Silero цифры не читает, озвучка выйдет испорченной."""
    lines = list(GOOD)
    lines[0] = lines[3] = lines[7] = "1, 2, 3, 4, 5, будем зверят считать!"
    problems = validate_rhyme(script(lines), 1, 500)
    assert any("цифры" in p for p in problems)
    lines[0] = lines[3] = lines[7] = "Раз, два, three, четыре, пять, считаем!"
    assert any("латиниц" in p for p in validate_rhyme(script(lines), 1, 500))


def test_word_count_outside_the_window_is_reported():
    assert any("Слов" in p for p in validate_rhyme(script(GOOD), 200, 300))


@pytest.mark.parametrize("bad", ["Страшно в тёмном лесу.", "Злой волк всех съест.", "Монстр идёт к нам.", "Умер кто-то там.",
                                 "Выпьем пиво дружно.", "СТРАШНАЯ история."])
def test_unkind_or_adult_words_are_blocked_in_any_case(bad):
    lines = list(GOOD)
    lines[1] = bad
    assert any("слова" in p for p in validate_rhyme(script(lines), 1, 500))


@pytest.mark.parametrize("fine", ["Дракон спит в кроватке.", "Больше игрушек соберём.", "Убирай игрушки в коробку."])
def test_ordinary_kids_words_that_only_look_alike_are_not_blocked(fine):
    """Ловит: слишком грубая защита, которая запрещает «дракона» и «кроватку»."""
    lines = list(GOOD)
    lines[1] = fine
    assert validate_rhyme(script(lines), 1, 500) == []


def test_the_prompt_survives_a_topic_with_format_characters_and_newlines():
    prompt = build_rhyme_prompt('%s {x} "кавычки"\nстрока', LOW, HIGH)
    assert '%s {x} "кавычки" строка' in prompt


def test_the_prompt_asks_for_the_agreed_shape():
    prompt = build_rhyme_prompt("Цвета", LOW, HIGH)
    for needle in ("8-12", "припев", "visuals", "без текста", "словами", "2-5 лет"):
        assert needle in prompt
    assert "Исправь" not in prompt
    assert "- Строк мало" in build_rhyme_prompt("Цвета", LOW, HIGH, ["Строк мало"])


def test_generate_rhyme_retries_with_the_complaints_and_succeeds():
    prompts = []
    answers = iter([raw(GOOD[:5]), raw(GOOD)])

    def llm(prompt):
        prompts.append(prompt)
        return next(answers)

    result = generate_rhyme("Считаем зверят", llm, LOW, HIGH, max_attempts=3)
    assert isinstance(result, GenResult)
    assert (result.attempts, result.verified, result.total) == (2, 0, 0)
    assert result.script.sentences == GOOD
    assert "Строк в стишке 5" in prompts[1]


def test_generate_rhyme_gives_up_after_the_last_attempt_and_says_why():
    with pytest.raises(ScriptError, match="3 попыт.*Строк"):
        generate_rhyme("Цвета", lambda prompt: raw(GOOD[:3]), LOW, HIGH, max_attempts=3)


def test_unparseable_answers_count_as_attempts_too():
    answers = iter(["не json", raw(GOOD)])
    assert generate_rhyme("Цвета", lambda prompt: next(answers), LOW, HIGH).attempts == 2


def test_message_for_telegram_shows_the_rhyme_without_fact_checking_lines():
    result = GenResult(script(GOOD), 2, 0, 0)
    text = format_rhyme_message(result, "Считаем зверят", "gemini-2.5-flash", 12.4)
    assert "Считаем зверят" in text and GOOD[1] in text and "gemini-2.5-flash" in text
    assert "Факты" not in text and "Источник" not in text


def test_message_for_telegram_stays_within_the_telegram_limit():
    long_lines = ["слово " * 8] * 12
    text = format_rhyme_message(GenResult(script(long_lines * 80), 1, 0, 0), "Тема", "m", 1.0)
    assert len(text) <= 4096


# ---------- модель писала стишок короче нужного (пробный запуск в облаке: 45 слов вместо 55-90) ----------

def test_the_prompt_states_a_word_target_and_line_length_that_add_up_to_the_window():
    """Ловит: «8-12 строк по 3-8 слов» вместе с «55-90 слов» - модель пишет 10 строк по 4 слова и промахивается."""
    prompt = build_rhyme_prompt("Цвета", 55, 90)
    assert "около 72 слов" in prompt and "лучше всего 12" in prompt and "по 5-7 слов" in prompt
    assert "от 55 до 90 слов" in prompt
    assert "3-8 слов" not in prompt


def test_the_word_target_follows_the_window_it_is_given():
    """Ловит: цель зашита числом и не меняется, когда по скорости голоса пересчитано окно (например 47-58)."""
    prompt = build_rhyme_prompt("Цвета", 47, 58)
    assert "около 52 слов" in prompt and "от 47 до 58 слов" in prompt and "лучше всего 9" in prompt


def test_too_few_words_complaint_tells_the_model_what_to_do():
    assert any("удлини" in p for p in validate_rhyme(script(GOOD), 200, 300))


def test_too_many_words_complaint_tells_the_model_what_to_do():
    assert any("сократи" in p for p in validate_rhyme(script(GOOD), 1, 10))


def test_giving_up_reports_the_complaints_of_every_attempt_not_only_the_last():
    """Ловит: в журнале остаётся одно последнее замечание, и непонятно, что модель делала в первых попытках."""
    answers = iter([raw(GOOD[:5]), "это не json", raw(GOOD[:3])])
    with pytest.raises(ScriptError) as stop:
        generate_rhyme("Цвета", lambda prompt: next(answers), LOW, HIGH, max_attempts=3)
    text = str(stop.value)
    assert "Попытка 1:" in text and "Строк в стишке 5" in text
    assert "Попытка 2:" in text and "JSON" in text
    assert "Попытка 3:" in text and "Строк в стишке 3" in text


@pytest.mark.parametrize("low, high, lines", [(150, 250, 12), (20, 30, 8)])
def test_the_suggested_line_count_never_leaves_the_allowed_range(low, high, lines):
    """Ловит: при необычном окне слов модели советуют 33 строки или 4 - ролик потом не проходит проверку формы."""
    assert "лучше всего %d" % lines in build_rhyme_prompt("Цвета", low, high)
