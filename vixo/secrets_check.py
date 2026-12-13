"""Самопроверка секретов: задан ли каждый и похож ли он на правильный. Значения не выводятся, только длины."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Mapping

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
