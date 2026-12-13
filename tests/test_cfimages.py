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


# ---------- терпимость к тому, как вставлен Account ID ----------

@pytest.mark.parametrize(
    "pasted",
    [ACCOUNT, ACCOUNT.upper(), "  %s\n" % ACCOUNT, "https://dash.cloudflare.com/%s/home" % ACCOUNT,
     "dash.cloudflare.com/%s" % ACCOUNT, "https://dash.cloudflare.com/%s" % ACCOUNT.upper()],
)
def test_account_id_pasted_with_spaces_uppercase_or_as_a_dashboard_link_is_accepted(pasted):
    """Ловит: вставили ссылку из адресной строки вместо чистого ID - и вся генерация падает."""
    assert cfimages.normalize_account_id(pasted) == ACCOUNT
    post = FakePost([ok()])
    generate(post, account_id=pasted)
    assert post.calls[0][0].startswith("https://api.cloudflare.com/client/v4/accounts/%s/ai/run/" % ACCOUNT)


@pytest.mark.parametrize("wrong", ["", "abc", ACCOUNT + "0", ACCOUNT[:-1], "../../x", "https://example.com/" + ACCOUNT,
                                   "dash.cloudflare.com/short/home"])
def test_other_values_are_not_account_ids(wrong):
    assert cfimages.normalize_account_id(wrong) is None


def test_error_for_a_wrong_account_id_reports_the_length_but_never_the_value():
    secret_like = "x" * 40
    with pytest.raises(ImageAuthError) as info:
        generate(FakePost([ok()]), account_id=secret_like)
    assert "40" in str(info.value)
    assert secret_like not in str(info.value)


@pytest.mark.parametrize(
    "pasted",
    ["/" + ACCOUNT, ACCOUNT + "/", '"%s"' % ACCOUNT, "'%s'" % ACCOUNT, ACCOUNT + ".", "/%s/" % ACCOUNT, " /%s/ \n" % ACCOUNT],
)
def test_stray_slashes_and_quotes_around_the_account_id_are_ignored(pasted):
    """Ловит: лишний символ по краям при копировании из адресной строки (косая черта, кавычка)."""
    assert cfimages.normalize_account_id(pasted) == ACCOUNT


def test_a_stray_hex_character_cannot_be_guessed_away():
    assert cfimages.normalize_account_id(ACCOUNT + "a") is None
    assert cfimages.normalize_account_id("a" + ACCOUNT) is None


# ---------- вид токена ----------

@pytest.mark.parametrize("pasted", [TOKEN, "  %s\n" % TOKEN, '"%s"' % TOKEN, "Bearer " + TOKEN, "bearer  " + TOKEN])
def test_token_pasted_with_quotes_spaces_or_a_bearer_prefix_is_cleaned(pasted):
    assert cfimages.normalize_token(pasted) == TOKEN


@pytest.mark.parametrize("wrong", ["", "short", "a" * 33, "a" * 39, "has space " * 6, "токен" * 10, "a" * 45 + "!"])
def test_values_that_cannot_be_a_cloudflare_token_are_rejected(wrong):
    """Ловит: чужое значение в секрете (например, Account ID или ссылка) - Cloudflare ответит невнятным HTTP 400."""
    assert cfimages.normalize_token(wrong) is None


def test_malformed_token_error_reports_the_length_but_never_the_value():
    pasted = "a" * 33
    post = FakePost([ok()])
    with pytest.raises(ImageAuthError) as info:
        generate(post, token=pasted)
    assert "33" in str(info.value) and "CLOUDFLARE_API_TOKEN" in str(info.value)
    assert pasted not in str(info.value)
    assert post.calls == []
