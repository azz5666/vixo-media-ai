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
