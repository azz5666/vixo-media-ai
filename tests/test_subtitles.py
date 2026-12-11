import pytest

from vixo.narration import Segment
from vixo.subtitles import Caption, format_ass_time, make_captions, to_ass


def test_chunks_cover_the_sentence_without_gaps_or_overlaps():
    seg = Segment("Один два три четыре пять", 0.0, 3.0)
    caps = make_captions([seg], words_per_chunk=2)
    assert [c.text for c in caps] == ["Один два", "три четыре", "пять"]
    assert caps[0].start == 0.0
    assert caps[-1].end == pytest.approx(3.0)
    for left, right in zip(caps, caps[1:]):
        assert left.end == pytest.approx(right.start)


def test_longer_chunks_get_more_time():
    caps = make_captions([Segment("Один два три четыре пять", 0.0, 3.0)], words_per_chunk=2)
    assert (caps[0].end - caps[0].start) > (caps[2].end - caps[2].start)


def test_pause_between_sentences_is_not_covered_by_captions():
    """Ловит: подпись, которая висит на экране в паузе между фразами."""
    segs = [Segment("Раз два", 0.0, 1.0), Segment("Три четыре", 1.5, 2.5)]
    caps = make_captions(segs, words_per_chunk=3)
    assert caps[0].end == pytest.approx(1.0)
    assert caps[1].start == pytest.approx(1.5)


def test_punctuation_stays_attached_to_words():
    caps = make_captions([Segment("Привет, мир! Как дела?", 0.0, 2.0)], words_per_chunk=2)
    assert [c.text for c in caps] == ["Привет, мир!", "Как дела?"]


def test_words_per_chunk_must_be_positive():
    with pytest.raises(ValueError):
        make_captions([Segment("Раз", 0.0, 1.0)], words_per_chunk=0)


@pytest.mark.parametrize(
    "seconds, want",
    [(0, "0:00:00.00"), (61.5, "0:01:01.50"), (3725.256, "1:02:05.26"), (1.999, "0:00:02.00")],
)
def test_ass_time_format_rounds_to_centiseconds(seconds, want):
    assert format_ass_time(seconds) == want


def test_ass_document_has_resolution_and_one_dialogue_per_caption():
    doc = to_ass([Caption(1.0, 2.5, "Привет, мир"), Caption(2.5, 4.0, "Второй")], 1080, 1920)
    assert "PlayResX: 1080" in doc
    assert "PlayResY: 1920" in doc
    lines = [l for l in doc.splitlines() if l.startswith("Dialogue:")]
    assert lines[0] == "Dialogue: 0,0:00:01.00,0:00:02.50,Default,,0,0,0,,Привет, мир"
    assert len(lines) == 2


def test_override_braces_in_text_cannot_inject_ass_tags():
    """Ловит: текст сценария с { } превращается в команды форматирования ASS."""
    doc = to_ass([Caption(0.0, 1.0, "Текст {\\fs200}большой")], 1080, 1920)
    dialogue = [l for l in doc.splitlines() if l.startswith("Dialogue:")][0]
    assert "{" not in dialogue.split(",,", 1)[1]


def test_newline_in_text_becomes_ass_line_break():
    doc = to_ass([Caption(0.0, 1.0, "Раз\nдва")], 1080, 1920)
    assert "Раз\\Nдва" in doc
