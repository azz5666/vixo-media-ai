import urllib.parse

import pytest

from vixo import wiki
from vixo.wiki import WikiError


def page(extract, title="Рукопись Войнича"):
    return {"batchcomplete": "", "query": {"pages": {"123": {
        "pageid": 123, "title": title, "index": 1,
        "fullurl": "https://ru.wikipedia.org/wiki/Рукопись_Войнича", "extract": extract}}}}


class FakeGet:
    def __init__(self, data):
        self.data = data
        self.calls = []

    def __call__(self, url, headers=None):
        self.calls.append((url, headers))
        return self.data


def test_fetch_article_returns_title_url_and_text():
    art = wiki.fetch_article("Рукопись Войнича", get_json=FakeGet(page("Рукопись — загадочная книга.")))
    assert (art.title, art.url, art.text) == (
        "Рукопись Войнича", "https://ru.wikipedia.org/wiki/Рукопись_Войнича", "Рукопись — загадочная книга.")


def test_request_searches_russian_wikipedia_for_plain_text_with_an_identifying_user_agent():
    """Ловит: запрос не к той вики или без User-Agent (Википедия блокирует анонимных ботов)."""
    fake = FakeGet(page("Текст."))
    wiki.fetch_article("Рукопись Войнича", get_json=fake)
    (url, headers), = fake.calls
    parsed = urllib.parse.urlparse(url)
    query = urllib.parse.parse_qs(parsed.query)
    assert (parsed.scheme, parsed.netloc, parsed.path) == ("https", "ru.wikipedia.org", "/w/api.php")
    assert query["gsrsearch"] == ["Рукопись Войнича"]
    assert query["explaintext"] == ["1"]
    assert "VIXO" in headers["User-Agent"]


def test_long_text_is_cut_at_a_paragraph_boundary():
    paragraphs = ["А" * 100, "Б" * 100, "В" * 100]
    art = wiki.fetch_article("x", max_chars=250, get_json=FakeGet(page("\n\n".join(paragraphs))))
    assert art.text == "А" * 100 + "\n\n" + "Б" * 100


def test_text_without_paragraph_breaks_is_cut_at_a_sentence_end():
    text = "Первая фраза тут. Вторая фраза тут. Третья фраза тут."
    assert wiki.cut_at_paragraph(text, 40) == "Первая фраза тут. Вторая фраза тут."


def test_short_text_is_returned_unchanged():
    assert wiki.cut_at_paragraph("Коротко.", 100) == "Коротко."


def test_unknown_topic_is_a_clear_error():
    with pytest.raises(WikiError, match="не найдена"):
        wiki.fetch_article("абвгдеёжз", get_json=FakeGet({"batchcomplete": ""}))


def test_empty_article_is_an_error():
    with pytest.raises(WikiError, match="пуст"):
        wiki.fetch_article("x", get_json=FakeGet(page("   ")))


def test_blank_topic_is_rejected_before_any_request():
    fake = FakeGet(page("Текст."))
    with pytest.raises(ValueError):
        wiki.fetch_article("  ", get_json=fake)
    assert fake.calls == []
