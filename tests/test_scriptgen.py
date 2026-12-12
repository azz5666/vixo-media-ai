import json

import pytest

from vixo import scriptgen
from vixo.llm import LLMError
from vixo.scriptgen import Claim, ScriptError
from vixo.wiki import Article

SOURCE = (
    "Рукопись Войнича — загадочная книга, написанная неизвестным автором на неизвестном языке. "
    "Её название связано с именем антиквара Вильфрида Войнича, купившего рукопись в начале двадцатого века. "
    "Радиоуглеродный анализ показал, что пергамент изготовлен в пятнадцатом веке. "
    "Текст рукописи до сих пор не расшифрован, а рисунки изображают неизвестные растения."
)
ARTICLE = Article("Рукопись Войнича", "https://ru.wikipedia.org/wiki/Рукопись_Войнича", SOURCE)

GOOD_QUOTES = [
    "Радиоуглеродный анализ показал, что пергамент изготовлен в пятнадцатом веке",
    "Текст рукописи до сих пор не расшифрован",
    "Её название связано с именем антиквара Вильфрида Войнича",
    "рисунки изображают неизвестные растения",
]
FAKE_QUOTES = ["Рукопись нашли археологи в египетской гробнице", "Автором книги был Леонардо да Винчи лично"]


S = "Это важная часть истории про рукопись."
HOOK = "Эту книгу не может прочитать никто на свете."
QUESTION = "Как думаешь, кто её написал?"


def good_sentences(hook=HOOK, middle=14, last=QUESTION):
    return [hook] + [S] * middle + [last]  # 8 + 84 + 5 = 97 слов


def script_json(sentences=None, claims=None):
    sentences = sentences if sentences is not None else good_sentences()
    if claims is None:
        claims = [{"fact": "факт %d" % i, "quote": q} for i, q in enumerate(GOOD_QUOTES)]
    return json.dumps({"title": "Тайна рукописи", "sentences": sentences, "claims": claims}, ensure_ascii=False)


def validate(raw, **kw):
    args = dict(min_words=85, max_words=125, min_ratio=0.8)
    args.update(kw)
    return scriptgen.validate_script(scriptgen.parse_script(raw), SOURCE, **args)


# ---------- сверка цитат с источником ----------

@pytest.mark.parametrize(
    "quote, want",
    [
        ("Радиоуглеродный анализ показал, что пергамент изготовлен в пятнадцатом веке", True),
        ("радиоуглеродный  анализ показал что пергамент изготовлен в ПЯТНАДЦАТОМ веке!", True),
        ("Текст рукописи до сих пор не расшифрован учёными", True),  # небольшое расхождение допустимо
        ("Рукопись нашли археологи в египетской гробнице", False),
        ("Войнича", False),  # слишком короткая цитата ничего не доказывает
    ],
)
def test_quote_support_tolerates_small_differences_but_not_inventions(quote, want):
    """Ловит: выдуманные «цитаты» модели, которые нельзя найти в источнике."""
    assert scriptgen.quote_supported(SOURCE, quote) is want


# ---------- разбор ответа модели ----------

def test_parse_script_reads_title_sentences_and_claims():
    script = scriptgen.parse_script(script_json(["Раз.", "Два."], [{"fact": "ф", "quote": "ц"}]))
    assert script.title == "Тайна рукописи"
    assert script.sentences == ["Раз.", "Два."]
    assert script.claims == [Claim("ф", "ц")]


def test_parse_script_tolerates_markdown_fences():
    assert scriptgen.parse_script("```json\n" + script_json() + "\n```").title == "Тайна рукописи"


@pytest.mark.parametrize(
    "raw",
    ["не json", "[]", '{"title": "Т"}', '{"title":"Т","sentences":"строка","claims":[]}',
     '{"title":"Т","sentences":[],"claims":[]}'],
)
def test_broken_model_output_raises_script_error(raw):
    with pytest.raises(ScriptError):
        scriptgen.parse_script(raw)


# ---------- проверка сценария ----------

def test_good_script_has_no_problems():
    assert validate(script_json()) == []


def test_script_with_too_few_words_reports_the_count():
    problems = validate(script_json(["Это важная часть истории про рукопись."] * 3))
    assert any("18" in p and "слов" in p.lower() for p in problems)


def test_script_with_too_many_words_is_reported():
    problems = validate(script_json(["Это важная часть истории про рукопись."] * 25))
    assert any("слов" in p.lower() for p in problems)


def test_digits_and_latin_in_sentences_are_reported():
    sentences = good_sentences(middle=13) + ["В 1912 году её купили?"]
    problems = validate(script_json(sentences))
    assert any("цифр" in p for p in problems)
    sentences = good_sentences(middle=13) + ["Это был Voynich?"]
    assert any("латин" in p for p in validate(script_json(sentences)))


def test_script_without_claims_is_rejected():
    assert any("факт" in p.lower() for p in validate(script_json(claims=[])))


def test_unsupported_claims_are_reported_with_their_text():
    claims = [{"fact": "верный факт", "quote": GOOD_QUOTES[0]}] + [
        {"fact": "выдуманный факт %d" % i, "quote": q} for i, q in enumerate(FAKE_QUOTES)]
    problems = validate(script_json(claims=claims))
    assert any("выдуманный факт 0" in p for p in problems)


def test_verified_ratio_exactly_at_the_threshold_passes():
    base = [{"fact": "ф", "quote": q} for q in GOOD_QUOTES]
    four_good_one_fake = base + [{"fact": "выдуманный", "quote": FAKE_QUOTES[0]}]  # 4 из 5 = 0.8
    assert validate(script_json(claims=four_good_one_fake)) == []
    three_good_one_fake = base[:3] + [{"fact": "выдуманный", "quote": FAKE_QUOTES[0]}]  # 3 из 4 = 0.75
    assert validate(script_json(claims=three_good_one_fake)) != []


# ---------- цикл генерации ----------

class SeqLLM:
    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        item = self.outputs.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def generate(llm, **kw):
    args = dict(min_words=85, max_words=125, min_ratio=0.8, max_attempts=3)
    args.update(kw)
    return scriptgen.generate_script(ARTICLE, llm, **args)


def test_first_prompt_contains_the_source_and_the_requirements():
    llm = SeqLLM([script_json()])
    generate(llm)
    prompt = llm.prompts[0]
    assert SOURCE in prompt
    assert "https://ru.wikipedia.org/wiki/Рукопись_Войнича" in prompt
    assert "85" in prompt and "125" in prompt


def test_good_first_answer_is_returned_with_verification_counts():
    result = generate(SeqLLM([script_json()]))
    assert result.attempts == 1
    assert (result.verified, result.total) == (4, 4)
    assert result.script.title == "Тайна рукописи"


def test_retry_feeds_the_problems_back_to_the_model():
    """Ловит: повтор того же запроса вслепую - модель повторит ту же ошибку."""
    bad = script_json(good_sentences(middle=13) + ["В 1912 году её купили?"])
    llm = SeqLLM([bad, script_json()])
    result = generate(llm)
    assert result.attempts == 2
    assert "В фразе есть цифры" in llm.prompts[1]
    assert "В фразе есть цифры" not in llm.prompts[0]


def test_unparseable_output_triggers_a_retry():
    result = generate(SeqLLM(["это не json", script_json()]))
    assert result.attempts == 2


def test_gives_up_after_max_attempts_and_reports_the_last_problems():
    bad = script_json(["Коротко."] * 3)
    with pytest.raises(ScriptError, match="3 попыт"):
        generate(SeqLLM([bad, bad, bad]))


def test_model_connection_errors_are_not_retried():
    llm = SeqLLM([LLMError("Ollama не отвечает")])
    with pytest.raises(LLMError):
        generate(llm)
    assert len(llm.prompts) == 1


# ---------- сообщение в Telegram ----------

def test_message_has_the_script_the_source_and_the_verification_summary():
    result = generate(SeqLLM([script_json(good_sentences(hook="Первая фраза ролика."))]))
    text = scriptgen.format_script_message(result, ARTICLE, model="qwen2.5:7b", seconds=12.3)
    assert "Тайна рукописи" in text
    assert "Первая фраза ролика." in text
    assert "Источник: https://ru.wikipedia.org/wiki/Рукопись_Войнича" in text
    assert "4 из 4" in text
    assert "qwen2.5:7b" in text
    assert len(text) <= 4096


def test_message_is_shortened_to_the_telegram_limit():
    result = generate(SeqLLM([script_json()]))
    result.script.sentences = ["Очень длинная фраза " * 40] * 30
    assert len(scriptgen.format_script_message(result, ARTICLE, model="m", seconds=1.0)) <= 4096


def test_prompt_states_the_sentence_count_and_forbids_roman_numerals():
    """Ловит: короткие сценарии (модель экономит слова) и римские цифры XVI, которые Silero не прочитает."""
    llm = SeqLLM([script_json()])
    generate(llm)
    prompt = llm.prompts[0]
    assert "10-17 фраз" in prompt
    assert "римские" in prompt.lower()
    assert "символ в символ" in prompt


# ---------- правила удержания зрителя ----------

def test_hook_longer_than_twelve_words_is_reported():
    """Ловит: длинное вступление - зритель пролистывает Shorts за первые секунды."""
    long_hook = "Эту удивительную книгу не может прочитать никто на всём белом свете вообще никогда"
    problems = validate(script_json(good_sentences(hook=long_hook, middle=13)))
    assert any("первая фраза" in p.lower() and "12" in p for p in problems)


@pytest.mark.parametrize(
    "opener",
    ["Привет! Сегодня расскажу про рукопись.", "Сегодня мы расскажем про книгу.", "Знаете ли вы про эту книгу?",
     "Друзья, это невероятная книга.", "В этом видео про рукопись.", "Вы знали про эту странную книгу?"],
)
def test_generic_openers_are_rejected(opener):
    problems = validate(script_json(good_sentences(hook=opener, middle=13)))
    assert any("начинай" in p.lower() or "приветств" in p.lower() for p in problems)


def test_script_must_end_with_a_question_for_the_viewer():
    """Ловит: финал-констатацию - вопрос зрителю провоцирует комментарии."""
    problems = validate(script_json(good_sentences(last="Так её никто и не прочитал.")))
    assert any("вопрос" in p.lower() for p in problems)


def test_prompt_describes_the_retention_structure():
    llm = SeqLLM([script_json()])
    generate(llm)
    prompt = llm.prompts[0]
    for part in ("ХУК", "ЗАВЯЗКА", "НАРАСТАНИЕ", "ФИНАЛ", "на «ты»"):
        assert part in prompt
    assert "Не обманывай" in prompt
