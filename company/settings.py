"""Пульт компании: company/config.json (включение агентов, пороги, лимиты)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = Path(__file__).resolve().parent / "config.json"
AGENTS = ("trend_hunter", "creative_manager", "story_writer", "producer", "critic", "board", "revenue_scout")


class ConfigError(ValueError):
    pass


def load(path: Path = CONFIG) -> dict:
    try:
        cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError("company/config.json не читается: %s" % exc)
    validate(cfg)
    return cfg


def validate(cfg: dict) -> None:
    agents = cfg.get("agents")
    if not isinstance(agents, dict) or set(agents) != set(AGENTS):
        raise ConfigError("agents должен содержать ровно: %s" % ", ".join(AGENTS))
    if not all(isinstance(v, bool) for v in agents.values()) or not isinstance(cfg.get("publishing"), bool):
        raise ConfigError("переключатели агентов и publishing — только true/false")
    c = cfg.get("critic") or {}
    if not (0 < c.get("pass_total", 0) <= 100 and 0 <= c.get("min_share_per_criterion", -1) <= 1):
        raise ConfigError("critic.pass_total 1-100, critic.min_share_per_criterion 0-1")
    lim = cfg.get("limits") or {}
    for k in ("rounds_per_episode", "episodes_per_cycle", "steps_per_cycle", "lock_ttl_minutes",
              "min_hours_between_publications"):
        if not isinstance(lim.get(k), (int, float)) or lim[k] < 0:
            raise ConfigError("limits.%s должен быть числом ≥ 0" % k)


def enabled(agent: str, cfg: dict = None) -> bool:
    if agent not in AGENTS:
        raise ConfigError("нет такого агента: %s (есть: %s)" % (agent, ", ".join(AGENTS)))
    return bool((cfg or load())["agents"][agent])


def set_agent(agent: str, on: bool, path: Path = CONFIG) -> dict:
    """Ручное управление владельца: включить/выключить агента или публикацию ('publishing')."""
    cfg = load(path)
    if agent == "publishing":
        cfg["publishing"] = on
    else:
        enabled(agent, cfg)
        cfg["agents"][agent] = on
    validate(cfg)
    Path(path).write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return cfg
