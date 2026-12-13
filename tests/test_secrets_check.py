import pytest

from vixo import secrets_check

GOOD = {
    "TELEGRAM_BOT_TOKEN": "123456789:AAH_fake-token-for-tests_0123456789abc",
    "TELEGRAM_CHAT_ID": "987654321",
    "GEMINI_API_KEY": "AIzaSyFAKEKEYFORTESTS000000000000000000",
    "CLOUDFLARE_ACCOUNT_ID": "0123456789abcdef0123456789abcdef",
    "CLOUDFLARE_API_TOKEN": "cfut_FAKE_TOKEN_0123456789abcdefghijklmnop",
    "PEXELS_API_KEY": "FAKEPEXELSKEY0123456789abcdefghijklmnopqrstu",
}


def by_name(results):
    return {r.name: r for r in results}


def test_all_good_secrets_pass():
    results = secrets_check.check(GOOD)
    assert all(r.ok for r in results)
    assert secrets_check.exit_code(results) == 0


def test_missing_required_secret_is_reported_and_fails_the_run():
    env = dict(GOOD)
    del env["GEMINI_API_KEY"]
    results = by_name(secrets_check.check(env))
    assert not results["GEMINI_API_KEY"].ok
    assert "не задан" in results["GEMINI_API_KEY"].detail
    assert secrets_check.exit_code(list(results.values())) == 1


def test_pexels_key_is_optional():
    env = dict(GOOD)
    del env["PEXELS_API_KEY"]
    results = secrets_check.check(env)
    assert secrets_check.exit_code(results) == 0
    assert by_name(results)["PEXELS_API_KEY"].detail.startswith("не задан")


@pytest.mark.parametrize(
    "name, value",
    [("TELEGRAM_BOT_TOKEN", "not-a-token"), ("TELEGRAM_CHAT_ID", "abc"), ("CLOUDFLARE_ACCOUNT_ID", "a" * 40),
     ("CLOUDFLARE_ACCOUNT_ID", "https://dash.cloudflare.com/short/home"),
     ("CLOUDFLARE_API_TOKEN", "a" * 33), ("CLOUDFLARE_API_TOKEN", "has space " * 6)],
)
def test_malformed_values_are_reported_with_their_length(name, value):
    env = dict(GOOD)
    env[name] = value
    result = by_name(secrets_check.check(env))[name]
    assert not result.ok
    assert str(len(value.strip())) in result.detail  # длина считается после обрезки пробелов по краям


def test_account_id_pasted_as_a_link_is_fine():
    env = dict(GOOD)
    env["CLOUDFLARE_ACCOUNT_ID"] = "https://dash.cloudflare.com/%s/home" % GOOD["CLOUDFLARE_ACCOUNT_ID"]
    assert by_name(secrets_check.check(env))["CLOUDFLARE_ACCOUNT_ID"].ok


def test_report_never_contains_secret_values():
    """Ловит: вывод проверки с самими ключами - журналы и аннотации публичного репозитория видит любой."""
    env = dict(GOOD)
    env["CLOUDFLARE_ACCOUNT_ID"] = "z" * 33  # неверный, но «секретный» вид
    text = secrets_check.format_report(secrets_check.check(env))
    for value in env.values():
        assert value not in text


# ---------- проверка «вживую»: принимают ли сервисы ключи ----------

class FakeNet:
    """Подмена сети: ответы по началу адреса; запоминает вызовы."""

    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def __call__(self, url, headers):
        self.calls.append((url, headers))
        for prefix, answer in self.answers.items():
            if url.startswith(prefix):
                return answer
        return 404, {}


def tg_http(ok=True):
    def http(url, payload=None, files=None):
        if ok:
            return {"ok": True, "result": {"username": "vixo_test_bot"}}
        return {"ok": False, "description": "Unauthorized"}
    return http


GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models"
CF_USER = "https://api.cloudflare.com/client/v4/user/tokens/verify"
CF_ACCOUNT = "https://api.cloudflare.com/client/v4/accounts/%s/tokens/verify" % GOOD["CLOUDFLARE_ACCOUNT_ID"]
ACTIVE = (200, {"success": True, "result": {"status": "active"}})


def test_online_failure_for_cloudflare_mentions_the_secret_length():
    net = FakeNet({GEMINI_URL: (200, {}), CF_USER: (400, {}), CF_ACCOUNT: (400, {})})
    results = by_name(secrets_check.check_online(GOOD, get_json=net, telegram_http=tg_http()))
    assert str(len(GOOD["CLOUDFLARE_API_TOKEN"])) in results["CLOUDFLARE_API_TOKEN"].detail


def test_online_check_passes_when_all_services_accept_the_keys():
    net = FakeNet({GEMINI_URL: (200, {"models": []}), CF_USER: ACTIVE})
    results = secrets_check.check_online(GOOD, get_json=net, telegram_http=tg_http())
    assert all(r.ok for r in results), [(r.name, r.detail) for r in results]
    assert any("vixo_test_bot" in r.detail for r in results)


def test_keys_go_in_headers_never_in_urls():
    net = FakeNet({GEMINI_URL: (200, {}), CF_USER: ACTIVE})
    secrets_check.check_online(GOOD, get_json=net, telegram_http=tg_http())
    for url, headers in net.calls:
        assert GOOD["GEMINI_API_KEY"] not in url and GOOD["CLOUDFLARE_API_TOKEN"] not in url
    assert any(h.get("x-goog-api-key") == GOOD["GEMINI_API_KEY"] for _u, h in net.calls)


def test_rejected_keys_are_reported_per_service():
    net = FakeNet({GEMINI_URL: (400, {}), CF_USER: (401, {"success": False}), CF_ACCOUNT: (401, {"success": False})})
    results = by_name(secrets_check.check_online(GOOD, get_json=net, telegram_http=tg_http(ok=False)))
    assert not results["TELEGRAM_BOT_TOKEN"].ok
    assert not results["GEMINI_API_KEY"].ok and "400" in results["GEMINI_API_KEY"].detail
    assert not results["CLOUDFLARE_API_TOKEN"].ok
    assert secrets_check.exit_code(list(results.values())) == 1


def test_cloudflare_account_owned_token_is_checked_through_the_account_endpoint():
    net = FakeNet({GEMINI_URL: (200, {}), CF_USER: (401, {"success": False}), CF_ACCOUNT: ACTIVE})
    results = by_name(secrets_check.check_online(GOOD, get_json=net, telegram_http=tg_http()))
    assert results["CLOUDFLARE_API_TOKEN"].ok


def test_missing_or_malformed_secrets_are_not_sent_anywhere():
    """Ловит: запросы к сервисам с заведомо мусорными значениями."""
    env = dict(GOOD)
    env["GEMINI_API_KEY"] = ""
    env["CLOUDFLARE_API_TOKEN"] = ""
    env["TELEGRAM_BOT_TOKEN"] = "not-a-token"
    net = FakeNet({})
    results = by_name(secrets_check.check_online(env, get_json=net, telegram_http=tg_http()))
    assert net.calls == []
    assert all(not results[n].ok for n in ("GEMINI_API_KEY", "CLOUDFLARE_API_TOKEN", "TELEGRAM_BOT_TOKEN"))


def test_online_report_never_contains_secret_values():
    net = FakeNet({GEMINI_URL: (400, {"error": {"message": "key %s bad" % GOOD["GEMINI_API_KEY"]}}),
                   CF_USER: (401, {"errors": [{"message": GOOD["CLOUDFLARE_API_TOKEN"]}]}),
                   CF_ACCOUNT: (401, {})})
    text = secrets_check.format_report(secrets_check.check_online(GOOD, get_json=net, telegram_http=tg_http(ok=False)))
    for value in GOOD.values():
        assert value not in text
