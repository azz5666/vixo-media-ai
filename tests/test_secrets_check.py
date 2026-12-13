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
     ("CLOUDFLARE_ACCOUNT_ID", "https://dash.cloudflare.com/short/home")],
)
def test_malformed_values_are_reported_with_their_length(name, value):
    env = dict(GOOD)
    env[name] = value
    result = by_name(secrets_check.check(env))[name]
    assert not result.ok
    assert str(len(value)) in result.detail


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
