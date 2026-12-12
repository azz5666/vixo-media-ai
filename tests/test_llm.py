import pytest

from vixo.llm import LLMError, OllamaClient


class FakePost:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def __call__(self, url, payload, timeout):
        self.calls.append((url, payload, timeout))
        return self.response


def test_generate_json_posts_the_prompt_to_the_generate_endpoint_and_returns_the_text():
    post = FakePost({"response": '{"a": 1}', "done": True})
    client = OllamaClient("http://localhost:11434/", "qwen2.5:7b", timeout=77, temperature=0.3, num_ctx=4096, post=post)
    assert client.generate_json("Привет") == '{"a": 1}'
    (url, payload, timeout), = post.calls
    assert url == "http://localhost:11434/api/generate"
    assert payload["model"] == "qwen2.5:7b"
    assert payload["prompt"] == "Привет"
    assert payload["format"] == "json"
    assert payload["stream"] is False
    assert payload["options"] == {"temperature": 0.3, "num_ctx": 4096}
    assert timeout == 77


def test_error_answer_from_ollama_is_surfaced():
    client = OllamaClient("http://localhost:11434", "m", post=FakePost({"error": "model not found"}))
    with pytest.raises(LLMError, match="model not found"):
        client.generate_json("x")


def test_non_http_host_is_rejected():
    with pytest.raises(ValueError):
        OllamaClient("file:///etc/passwd", "m")


# ---------- Gemini ----------

from vixo.llm import GeminiClient  # noqa: E402

KEY = "AIzaSyFAKEKEYFORTESTS000000000000000000"


class FakeGeminiPost:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, payload, timeout, headers):
        self.calls.append((url, payload, headers))
        return self.responses.pop(0)


def ok(text):
    return {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}]}


def err(code, status, message="сообщение"):
    return {"error": {"code": code, "status": status, "message": message}}


def model_of(call):
    return call[0].split("/models/")[1].split(":")[0]


def test_gemini_posts_the_prompt_with_the_key_in_a_header_not_in_the_url():
    """Ловит: ключ в адресе запроса - он попадает в журналы и сообщения об ошибках."""
    post = FakeGeminiPost([ok('{"a": 1}')])
    client = GeminiClient(KEY, ["gemini-2.5-flash"], timeout=55, temperature=0.3, post=post)
    assert client.generate_json("Привет") == '{"a": 1}'
    (url, payload, headers), = post.calls
    assert url == "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    assert KEY not in url
    assert headers["x-goog-api-key"] == KEY
    assert payload["contents"] == [{"role": "user", "parts": [{"text": "Привет"}]}]
    assert payload["generationConfig"] == {"temperature": 0.3, "responseMimeType": "application/json"}
    assert client.label == "gemini-2.5-flash"


@pytest.mark.parametrize("code, status", [(429, "RESOURCE_EXHAUSTED"), (404, "NOT_FOUND"), (503, "UNAVAILABLE")])
def test_unavailable_model_falls_back_to_the_next_one(code, status):
    post = FakeGeminiPost([err(code, status), ok("{}")])
    client = GeminiClient(KEY, ["gemini-a", "gemini-b"], post=post, retry_delays=(), sleep=lambda s: None)
    assert client.generate_json("x") == "{}"
    assert [model_of(c) for c in post.calls] == ["gemini-a", "gemini-b"]
    assert client.label == "gemini-b"


@pytest.mark.parametrize("code, status", [(400, "INVALID_ARGUMENT"), (401, "UNAUTHENTICATED")])
def test_key_and_request_errors_stop_immediately(code, status):
    """Ловит: перебор всех моделей с неверным ключом - лишние запросы и путаница в причине."""
    post = FakeGeminiPost([err(code, status), ok("{}")])
    client = GeminiClient(KEY, ["gemini-a", "gemini-b"], post=post, retry_delays=(), sleep=lambda s: None)
    with pytest.raises(LLMError, match=str(code)):
        client.generate_json("x")
    assert len(post.calls) == 1


def test_when_every_model_fails_all_failures_are_listed_without_the_key():
    post = FakeGeminiPost([err(429, "RESOURCE_EXHAUSTED"), err(404, "NOT_FOUND")])
    client = GeminiClient(KEY, ["gemini-a", "gemini-b"], post=post, retry_delays=(), sleep=lambda s: None)
    with pytest.raises(LLMError) as info:
        client.generate_json("x")
    text = str(info.value)
    assert "gemini-a" in text and "429" in text
    assert "gemini-b" in text and "404" in text
    assert KEY not in text


def test_blocked_or_empty_answer_counts_as_a_failure_of_that_model():
    post = FakeGeminiPost([{"candidates": []}, ok("{}")])
    client = GeminiClient(KEY, ["gemini-a", "gemini-b"], post=post, retry_delays=(), sleep=lambda s: None)
    assert client.generate_json("x") == "{}"
    assert client.label == "gemini-b"


def test_missing_key_or_models_is_rejected_up_front():
    with pytest.raises(LLMError, match="GEMINI_API_KEY"):
        GeminiClient("", ["gemini-a"])
    with pytest.raises(ValueError):
        GeminiClient(KEY, [])


def test_model_name_cannot_inject_into_the_url():
    with pytest.raises(ValueError):
        GeminiClient(KEY, ["../v1/models/x?key=1"])


def test_key_echoed_by_the_service_is_scrubbed_from_error_messages():
    """Ловит: ключ в тексте ошибки, а журналы и аннотации публичного репозитория видит любой."""
    post = FakeGeminiPost([err(400, "INVALID_ARGUMENT", "bad key %s in request" % KEY)])
    client = GeminiClient(KEY, ["gemini-a"], post=post)
    with pytest.raises(LLMError) as info:
        client.generate_json("x")
    assert KEY not in str(info.value)
    assert "***" in str(info.value)


def test_key_echoed_in_a_fallback_failure_is_scrubbed_too():
    post = FakeGeminiPost([{"error": {"code": 429, "status": "KEY " + KEY}}])
    client = GeminiClient(KEY, ["gemini-a"], post=post, retry_delays=(), sleep=lambda s: None)
    with pytest.raises(LLMError) as info:
        client.generate_json("x")
    assert KEY not in str(info.value)



# ---------- повторы при сбоях сервиса ----------

def test_overloaded_model_is_retried_with_backoff_before_falling_back():
    """Ловит: отказ от модели после первого же «503 перегружена» - такие сбои проходят за секунды."""
    sleeps = []
    post = FakeGeminiPost([err(503, "UNAVAILABLE"), err(503, "UNAVAILABLE"), ok("{}")])
    client = GeminiClient(KEY, ["gemini-a", "gemini-b"], post=post, retry_delays=(3.0, 10.0), sleep=sleeps.append)
    assert client.generate_json("x") == "{}"
    assert [model_of(c) for c in post.calls] == ["gemini-a", "gemini-a", "gemini-a"]
    assert sleeps == [3.0, 10.0]
    assert client.label == "gemini-a"


def test_persistent_failure_moves_to_the_next_model_after_all_retries():
    sleeps = []
    post = FakeGeminiPost([err(503, "UNAVAILABLE")] * 3 + [ok("{}")])
    client = GeminiClient(KEY, ["gemini-a", "gemini-b"], post=post, retry_delays=(1.0, 2.0), sleep=sleeps.append)
    assert client.generate_json("x") == "{}"
    assert [model_of(c) for c in post.calls] == ["gemini-a"] * 3 + ["gemini-b"]
    assert sleeps == [1.0, 2.0]
    assert client.label == "gemini-b"


def test_key_errors_are_never_retried():
    sleeps = []
    post = FakeGeminiPost([err(401, "UNAUTHENTICATED"), ok("{}")])
    client = GeminiClient(KEY, ["gemini-a"], post=post, retry_delays=(1.0, 2.0), sleep=sleeps.append)
    with pytest.raises(LLMError):
        client.generate_json("x")
    assert len(post.calls) == 1 and sleeps == []


def test_forbidden_for_one_model_falls_back_to_another():
    """Ловит: обрыв всей цепочки из-за модели, недоступной на бесплатном тарифе."""
    post = FakeGeminiPost([err(403, "PERMISSION_DENIED"), ok("{}")])
    client = GeminiClient(KEY, ["gemini-a", "gemini-b"], post=post, retry_delays=(), sleep=lambda s: None)
    assert client.generate_json("x") == "{}"
    assert client.label == "gemini-b"


def test_no_sleep_after_the_last_attempt():
    sleeps = []
    post = FakeGeminiPost([err(503, "UNAVAILABLE")] * 3)
    client = GeminiClient(KEY, ["gemini-a"], post=post, retry_delays=(1.0, 2.0), sleep=sleeps.append)
    with pytest.raises(LLMError, match="503"):
        client.generate_json("x")
    assert sleeps == [1.0, 2.0]
