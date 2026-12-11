import urllib.error

import pytest

from vixo import telegram
from vixo.telegram import TelegramError

TOKEN = "123456789:AAH_fake-token-for-tests_0123456789abc"


class FakeHttp:
    """Подмена сети: запоминает вызовы и отвечает по имени метода Bot API."""

    def __init__(self, responses=None):
        self.responses = responses or {}
        self.calls = []
        self.last_files = None

    def __call__(self, url, payload=None, files=None):
        self.calls.append((url, payload))
        self.last_files = files
        method = url.rsplit("/", 1)[-1]
        return self.responses.get(method, {"ok": True, "result": {}})


def update(chat_id, chat_type="private", text="/start", update_id=1):
    return {"update_id": update_id, "message": {"chat": {"id": chat_id, "type": chat_type}, "text": text}}


# ---------- поиск chat id ----------

def test_find_chat_id_picks_the_latest_private_chat():
    updates = [
        update(111, update_id=1),
        update(-100500, chat_type="group", update_id=2),
        update(222, update_id=3),
        update(-100600, chat_type="supergroup", update_id=4),
    ]
    assert telegram.find_chat_id(updates) == 222


@pytest.mark.parametrize(
    "updates",
    [[], [update(-1, chat_type="group")], [{"update_id": 5, "my_chat_member": {}}]],
)
def test_find_chat_id_is_none_when_nobody_wrote_privately(updates):
    assert telegram.find_chat_id(updates) is None


# ---------- токен и ошибки ----------

@pytest.mark.parametrize("bad", ["", "   ", "not-a-token", "12345:short"])
def test_missing_or_malformed_token_fails_before_any_request(bad):
    """Ловит: запрос с пустым секретом (в Actions незаданный секрет - пустая строка)."""
    http = FakeHttp()
    with pytest.raises(TelegramError, match="TELEGRAM_BOT_TOKEN"):
        telegram.get_me(bad, http=http)
    assert http.calls == []


def test_api_error_description_is_surfaced():
    http = FakeHttp({"getMe": {"ok": False, "description": "Unauthorized"}})
    with pytest.raises(TelegramError, match="Unauthorized"):
        telegram.get_me(TOKEN, http=http)


def test_network_errors_never_leak_the_token(monkeypatch):
    """Ловит: токен в тексте ошибки - а журналы публичного репозитория видит любой."""

    def boom(req, timeout=None):
        raise urllib.error.URLError("failed to reach https://api.telegram.org/bot%s/getMe" % TOKEN)

    monkeypatch.setattr(telegram.urllib.request, "urlopen", boom)
    with pytest.raises(TelegramError) as info:
        telegram.get_me(TOKEN)
    assert TOKEN not in str(info.value)
    assert "123456789" not in str(info.value)


# ---------- отправка ----------

def test_send_message_posts_chat_id_and_text_to_the_bot_method():
    http = FakeHttp()
    telegram.send_message(TOKEN, 42, "привет", http=http)
    (url, payload), = http.calls
    assert url == "https://api.telegram.org/bot%s/sendMessage" % TOKEN
    assert payload == {"chat_id": 42, "text": "привет"}


@pytest.mark.parametrize("text", ["", "   ", "x" * 4097])
def test_send_message_rejects_empty_or_oversized_text(text):
    http = FakeHttp()
    with pytest.raises(ValueError):
        telegram.send_message(TOKEN, 42, text, http=http)
    assert http.calls == []


# ---------- проверка связи ----------

def test_hello_sends_the_chat_id_to_the_user_and_returns_it():
    http = FakeHttp({
        "getMe": {"ok": True, "result": {"username": "vixo_test_bot"}},
        "getUpdates": {"ok": True, "result": [update(777)]},
    })
    assert telegram.hello(TOKEN, http=http) == 777
    sent = [p for (u, p) in http.calls if u.endswith("/sendMessage")]
    assert len(sent) == 1
    assert sent[0]["chat_id"] == 777
    assert "777" in sent[0]["text"]
    assert "vixo_test_bot" in sent[0]["text"]


def test_hello_without_a_start_message_tells_what_to_do():
    http = FakeHttp({
        "getMe": {"ok": True, "result": {"username": "vixo_test_bot"}},
        "getUpdates": {"ok": True, "result": []},
    })
    with pytest.raises(TelegramError, match="/start"):
        telegram.hello(TOKEN, http=http)
    assert not any(u.endswith("/sendMessage") for (u, _p) in http.calls)


# ---------- отправка видео ----------

def test_multipart_body_contains_fields_file_and_closing_boundary():
    body, content_type = telegram._encode_multipart(
        {"chat_id": "42"}, {"video": ("v.mp4", b"BINARY", "video/mp4")}, boundary="XYZ"
    )
    assert content_type == "multipart/form-data; boundary=XYZ"
    assert b'name="chat_id"\r\n\r\n42' in body
    assert b'name="video"; filename="v.mp4"' in body
    assert b"Content-Type: video/mp4" in body
    assert b"BINARY" in body
    assert body.endswith(b"--XYZ--\r\n")


def test_send_video_uploads_the_file_with_caption_and_streaming_flag(tmp_path):
    video = tmp_path / "demo.mp4"
    video.write_bytes(b"FAKEVIDEO")
    http = FakeHttp()
    telegram.send_video(TOKEN, 42, video, caption="Тест", http=http)
    (url, fields), = http.calls
    assert url == "https://api.telegram.org/bot%s/sendVideo" % TOKEN
    assert fields["chat_id"] == "42"
    assert fields["caption"] == "Тест"
    assert fields["supports_streaming"] == "true"
    assert http.last_files["video"] == ("demo.mp4", b"FAKEVIDEO", "video/mp4")


def test_video_over_the_bot_api_limit_is_rejected_before_upload(tmp_path):
    """Ловит: многоминутную загрузку, которая закончится ошибкой Telegram."""
    big = tmp_path / "big.mp4"
    with open(big, "wb") as fh:
        fh.truncate(51 * 1024 * 1024)
    http = FakeHttp()
    with pytest.raises(ValueError, match="50"):
        telegram.send_video(TOKEN, 42, big, http=http)
    assert http.calls == []


def test_missing_video_file_is_a_clear_error(tmp_path):
    with pytest.raises(ValueError, match="не найден"):
        telegram.send_video(TOKEN, 42, tmp_path / "nope.mp4", http=FakeHttp())


def test_send_audio_uploads_the_file_with_title_and_caption(tmp_path):
    audio = tmp_path / "xenia.m4a"
    audio.write_bytes(b"FAKEAUDIO")
    http = FakeHttp()
    telegram.send_audio(TOKEN, 42, audio, caption="Голос: xenia", title="xenia", http=http)
    (url, fields), = http.calls
    assert url == "https://api.telegram.org/bot%s/sendAudio" % TOKEN
    assert fields == {"chat_id": "42", "caption": "Голос: xenia", "title": "xenia"}
    assert http.last_files["audio"] == ("xenia.m4a", b"FAKEAUDIO", "audio/mp4")
