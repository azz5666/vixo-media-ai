"""Самопроверка секретов: задан ли каждый и похож ли он на правильный. Значения не выводятся, только длины."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

from vixo import cfimages, telegram


@dataclass
class SecretResult:
    name: str
    ok: bool
    required: bool
    present: bool
    detail: str


# (имя, обязателен ли)
SPECS = (
    ("TELEGRAM_BOT_TOKEN", True),
    ("TELEGRAM_CHAT_ID", True),
    ("GEMINI_API_KEY", True),
    ("CLOUDFLARE_ACCOUNT_ID", True),
    ("CLOUDFLARE_API_TOKEN", True),
    ("PEXELS_API_KEY", False),
)


def _validate(name: str, value: str) -> str:
    """Пустая строка - значение подошло; иначе текст, чем оно не подошло."""
    if name == "TELEGRAM_BOT_TOKEN":
        try:
            telegram.validate_token(value)
        except telegram.TelegramError:
            return "неверный вид (ожидается число, двоеточие и длинный набор символов)"
    elif name == "TELEGRAM_CHAT_ID":
        if not value.lstrip("-").isdigit():
            return "неверный вид (ожидается число)"
    elif name == "CLOUDFLARE_ACCOUNT_ID":
        if cfimages.normalize_account_id(value) is None:
            return "неверный вид (нужно ровно 32 цифры и буквы a-f; можно вставить и ссылку из адресной строки)"
    elif name == "CLOUDFLARE_API_TOKEN":
        if cfimages.normalize_token(value) is None:
            return "неверный вид (один набор букв, цифр, _ и - длиной от 40 знаков, без пробелов)"
    elif len(value) < 20:
        return "слишком короткий для ключа"
    return ""


def check(env: Mapping[str, str]) -> List[SecretResult]:
    results: List[SecretResult] = []
    for name, required in SPECS:
        value = (env.get(name) or "").strip()
        if not value:
            results.append(SecretResult(name, not required, required, False, "не задан"))
            continue
        problem = _validate(name, value)
        if problem:
            results.append(SecretResult(name, False, required, True, "%s: получено %d знаков" % (problem, len(value))))
        else:
            results.append(SecretResult(name, True, required, True, "задан, %d знаков" % len(value)))
    return results


def exit_code(results: List[SecretResult]) -> int:
    return 1 if any(not r.ok and (r.required or r.present) for r in results) else 0


def format_report(results: List[SecretResult]) -> str:
    lines = ["Проверка секретов (значения не показываются)"]
    for r in results:
        label = "[ OK ]" if r.ok else "[FAIL]"
        note = "" if r.required else " (необязательный)"
        lines.append("%s %s%s: %s" % (label, r.name, note, r.detail))
    return "\n".join(lines)


# ---------- проверка «вживую»: принимают ли сервисы ключи ----------

_GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1"
_CF_USER = "https://api.cloudflare.com/client/v4/user/tokens/verify"
_CF_ACCOUNT = "https://api.cloudflare.com/client/v4/accounts/%s/tokens/verify"


def default_get_json(url: str, headers: Dict[str, str]) -> Tuple[int, Any]:
    from vixo import pexels

    try:
        return pexels.default_get_json(url, headers, timeout=20.0)
    except pexels.PexelsError:
        return 0, {}  # нет связи


def _cf_active(status: int, data: Any) -> bool:
    return status == 200 and isinstance(data, dict) and bool(data.get("success")) \
        and (data.get("result") or {}).get("status") == "active"


def check_online(
    env: Mapping[str, str],
    get_json: Optional[Callable[[str, Dict[str, str]], Tuple[int, Any]]] = None,
    telegram_http: Optional[Callable[..., Any]] = None,
) -> List[SecretResult]:
    """Спрашивает сами сервисы, принимают ли они ключи. Пропускает заданные неверно: им незачем уходить в сеть."""
    fetch = get_json or default_get_json
    static = {r.name: r for r in check(env)}
    results: List[SecretResult] = []

    def usable(name: str) -> bool:
        return static[name].ok and static[name].present

    def skipped(name: str) -> SecretResult:
        return SecretResult(name, False, True, static[name].present, "не проверялся: секрет не задан или неверного вида")

    # Telegram
    if usable("TELEGRAM_BOT_TOKEN"):
        try:
            username = telegram.get_me(env["TELEGRAM_BOT_TOKEN"].strip(), http=telegram_http).get("username", "?")
            results.append(SecretResult("TELEGRAM_BOT_TOKEN", True, True, True, "Telegram принял токен, бот @%s отвечает" % username))
        except telegram.TelegramError as exc:
            results.append(SecretResult("TELEGRAM_BOT_TOKEN", False, True, True, "Telegram не принял токен: %s" % exc))
    else:
        results.append(skipped("TELEGRAM_BOT_TOKEN"))
    # Gemini
    if usable("GEMINI_API_KEY"):
        status, _ = fetch(_GEMINI_URL, {"x-goog-api-key": env["GEMINI_API_KEY"].strip()})
        ok = status == 200
        results.append(SecretResult("GEMINI_API_KEY", ok, True, True,
                                    "Google принял ключ" if ok else "Google не принял ключ (HTTP %d)" % status))
    else:
        results.append(skipped("GEMINI_API_KEY"))
    # Cloudflare: токен пользователя или токен аккаунта
    if usable("CLOUDFLARE_API_TOKEN"):
        headers = {"Authorization": "Bearer " + (cfimages.normalize_token(env["CLOUDFLARE_API_TOKEN"]) or "")}
        status, data = fetch(_CF_USER, headers)
        active = _cf_active(status, data)
        if not active:
            account = cfimages.normalize_account_id(env.get("CLOUDFLARE_ACCOUNT_ID"))
            if account:
                status, data = fetch(_CF_ACCOUNT % account, headers)
                active = _cf_active(status, data)
        results.append(SecretResult("CLOUDFLARE_API_TOKEN", active, True, True,
                                    "Cloudflare принял токен, он активен" if active
                                    else "Cloudflare не принял токен (HTTP %d), в секрете %d знаков"
                                    % (status, len(env["CLOUDFLARE_API_TOKEN"].strip()))))
    else:
        results.append(skipped("CLOUDFLARE_API_TOKEN"))
    return results
