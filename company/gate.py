"""Проверка перед публикацией (вызывает stickman/publish.py): пульт владельца и вердикт критика.

Продюсер проверяется в publish.py, как и раньше. Здесь — только новое: publishing=false останавливает всё,
а эпизоды начиная с critic.enforce_from без вердикта критика «passed» не публикуются (кроме owner_override).
"""
from __future__ import annotations

from company import settings


def check(meta: dict, cfg: dict = None):
    """(можно ли, причина)."""
    try:
        cfg = cfg or settings.load()
    except settings.ConfigError as exc:
        return False, "пульт компании повреждён: %s" % exc
    if not cfg["publishing"]:
        return False, "публикация выключена владельцем (company/config.json: publishing=false)"
    if not cfg["agents"]["critic"]:
        return True, "критик выключен владельцем"
    if (meta.get("made") or "") < cfg["critic"]["enforce_from"]:
        return True, "эпизод сделан до запуска критика"
    crit = meta.get("critic") or {}
    if crit.get("passed") is True:
        return True, "критик: %s/100" % crit.get("total")
    if (meta.get("producer") or {}).get("owner_override") or crit.get("owner_override"):
        return True, "решение владельца"
    if not crit:
        return False, "нет проверки критика"
    return False, "критик не принял (%s/100)" % crit.get("total")
