import base64

import pytest

from vixo import cfimages
from vixo.cfimages import ImageAuthError, ImageError, ImageRateLimitError

ACCOUNT = "0123456789abcdef0123456789abcdef"
TOKEN = "cfut_FAKE_TOKEN_for_tests_0123456789abcdefghijklmnop"
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 4000  # похоже на JPEG и достаточно велико
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 4000


def ok(image=JPEG):
    return 200, {"success": True, "errors": [], "result": {"image": base64.b64encode(image).decode()}}


class FakePost:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, payload, headers, timeout):
        self.calls.append((url, payload, headers))
        return self.responses.pop(0)


def generate(post, **kw):
    args = dict(account_id=ACCOUNT, token=TOKEN, retry_delays=(), sleep=lambda s: None)
    args.update(kw)
    return cfimages.generate_image("a dark forest", post=post, **args)


def test_request_goes_to_flux_schnell_with_the_token_in_a_header_only():
    """Ловит: токен в адресе запроса - он попадает в журналы публичного репозитория."""
    post = FakePost([ok()])
    assert generate(post, steps=4, seed=7) == JPEG
    (url, payload, headers), = post.calls
    assert url == "https://api.cloudflare.com/client/v4/accounts/%s/ai/run/@cf/black-forest-labs/flux-1-schnell" % ACCOUNT
    assert TOKEN not in url
    assert headers["Authorization"] == "Bearer " + TOKEN
    assert payload == {"prompt": "a dark forest", "steps": 4, "seed": 7}


def test_png_answers_are_accepted_too():
    assert generate(FakePost([ok(PNG)])) == PNG


@pytest.mark.parametrize("account", ["", "abc", "../../x", ACCOUNT + "0", ACCOUNT.upper() + "x"])
def test_malformed_account_id_is_rejected_before_any_request(account):
    """Ловит: подстановку произвольного пути в адрес запроса."""
    post = FakePost([ok()])
    with pytest.raises(ImageAuthError, match="CLOUDFLARE_ACCOUNT_ID"):
        generate(post, account_id=account)
    assert post.calls == []


def test_missing_token_is_rejected_before_any_request():
    post = FakePost([ok()])
    with pytest.raises(ImageAuthError, match="CLOUDFLARE_API_TOKEN"):
        generate(post, token="")
    assert post.calls == []


@pytest.mark.parametrize("status", [401, 403])
def test_rejected_token_is_an_auth_error(status):
    with pytest.raises(ImageAuthError):
        generate(FakePost([(status, {"success": False, "errors": [{"message": "bad " + TOKEN}]})]))


def test_daily_limit_is_a_rate_limit_error_that_is_not_retried():
    post = FakePost([(429, {"success": False, "errors": [{"message": "limit"}]}), ok()])
    with pytest.raises(ImageRateLimitError):
        generate(post, retry_delays=(1.0, 2.0))
    assert len(post.calls) == 1


def test_server_errors_are_retried_with_backoff():
    sleeps = []
    post = FakePost([(503, {}), (500, {}), ok()])
    assert generate(post, retry_delays=(2.0, 6.0), sleep=sleeps.append) == JPEG
    assert sleeps == [2.0, 6.0]


def test_persistent_server_errors_give_up_without_a_trailing_sleep():
    sleeps = []
    with pytest.raises(ImageError, match="503"):
        generate(FakePost([(503, {})] * 3), retry_delays=(1.0, 2.0), sleep=sleeps.append)
    assert sleeps == [1.0, 2.0]


def test_bad_request_is_not_retried_and_explains_why():
    post = FakePost([(400, {"success": False, "errors": [{"message": "prompt flagged"}]}), ok()])
    with pytest.raises(ImageError, match="prompt flagged"):
        generate(post, retry_delays=(1.0,))
    assert len(post.calls) == 1


@pytest.mark.parametrize(
    "answer",
    [(200, {"success": True, "result": {}}), (200, {"success": True, "result": {"image": "###не base64###"}}),
     (200, {"success": True, "result": {"image": base64.b64encode(b"hello").decode()}}),
     (200, {"success": False, "errors": [{"message": "oops"}]})],
)
def test_answers_that_are_not_an_image_are_errors(answer):
    with pytest.raises(ImageError):
        generate(FakePost([answer]))


def test_token_echoed_by_the_service_is_scrubbed_from_errors():
    with pytest.raises(ImageError) as info:
        generate(FakePost([(400, {"success": False, "errors": [{"message": "bad " + TOKEN}]})]))
    assert TOKEN not in str(info.value)
