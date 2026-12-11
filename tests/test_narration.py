import wave

import pytest

from vixo.narration import ToneEngine, build_narration, check_speakable, split_sentences


def wav_duration(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


class SpyEngine(ToneEngine):
    def __init__(self):
        super().__init__()
        self.calls = []

    def synthesize(self, sentence):
        self.calls.append(sentence)
        return super().synthesize(sentence)


# ---------- разбиение на фразы ----------

def test_split_sentences_keeps_punctuation_and_handles_newlines():
    text = "Привет! Это тест.\nКак дела? Всё хорошо…  И последняя фраза без точки"
    assert split_sentences(text) == [
        "Привет!", "Это тест.", "Как дела?", "Всё хорошо…", "И последняя фраза без точки",
    ]


def test_split_sentences_of_blank_text_is_empty():
    assert split_sentences("  \n ") == []


# ---------- защита от того, что Silero не умеет читать ----------

@pytest.mark.parametrize("ok", ["Привет, мир!", "Ёжик — это зверь.", "Он сказал: «да»."])
def test_plain_russian_is_speakable(ok):
    check_speakable(ok)


@pytest.mark.parametrize(
    "bad, fragment",
    [("В 1987 году", "цифр"), ("Это ABC", "латин"), ("Привет, hello", "латин")],
)
def test_digits_and_latin_are_rejected_with_a_clear_reason(bad, fragment):
    """Ловит: тихо испорченную озвучку - модель пропускает цифры и латиницу."""
    with pytest.raises(ValueError, match=fragment):
        check_speakable(bad)


# ---------- сборка дорожки ----------

def test_segments_are_separated_by_pauses_and_wav_has_a_tail(tmp_path):
    """Ловит: сдвиг субтитров относительно звука и обрезанный конец фразы."""
    engine = ToneEngine()  # 0.07 с на символ
    out = tmp_path / "n.wav"
    segments = build_narration(["Раз два.", "Три четыре пять."], engine, out, pause=0.25, tail=0.4)
    d1, d2 = 8 * 0.07, 16 * 0.07
    assert (segments[0].start, segments[0].end) == pytest.approx((0.0, d1), abs=1e-3)
    assert segments[1].start == pytest.approx(d1 + 0.25, abs=1e-3)
    assert segments[1].end == pytest.approx(d1 + 0.25 + d2, abs=1e-3)
    assert wav_duration(out) == pytest.approx(d1 + 0.25 + d2 + 0.4, abs=1e-3)
    assert [s.text for s in segments] == ["Раз два.", "Три четыре пять."]


def test_unspeakable_sentence_aborts_before_any_synthesis(tmp_path):
    """Ловит: полминуты синтеза впустую, когда ошибка во второй фразе."""
    engine = SpyEngine()
    out = tmp_path / "n.wav"
    with pytest.raises(ValueError):
        build_narration(["Привет.", "Год 1987."], engine, out)
    assert engine.calls == []
    assert not out.exists()


def test_empty_sentence_list_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        build_narration([], ToneEngine(), tmp_path / "n.wav")
