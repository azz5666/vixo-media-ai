"""Защита от самовольных изменений: какие файлы агенты (автопилот) вправе менять сами.

Workflow «Company guard» проверяет каждый пуш в ветку автопилота и, если затронуты код, workflows,
пульт компании или стандарты, присылает владельцу в Telegram список файлов и коммитов.
Ничего не откатывает сам: решение за владельцем (откат — `git revert <коммит>`).
"""
from __future__ import annotations

import fnmatch

AGENT_WRITABLE = (
    "stickman/episodes/*",          # эпизоды: код серии, episode.json, script.json, REVIEW.md
    "stickman/published/*",         # журнал публикаций (пишет workflow)
    "stickman/stats/*",             # снимки статистики (пишет workflow)
    "stickman/STRATEGY.md",         # стратегию ведёт продюсер
    "company/memory/*",             # единая память
    "company/board/*",              # отчёты совета
    "docs/tiktok/*",
)


def protected(files) -> list:
    return [f for f in files if f and not any(fnmatch.fnmatch(f, p) for p in AGENT_WRITABLE)]


def alert_text(files, commits) -> str:
    lines = ["🛡 Изменены защищённые файлы в ветке автопилота (код, workflows, пульт или стандарты):"]
    lines += ["• " + f for f in files[:30]]
    if len(files) > 30:
        lines.append("… и ещё %d" % (len(files) - 30))
    lines.append("\nКоммиты:")
    lines += ["• " + c for c in commits[:10]]
    lines.append("\nЕсли это не вы и не по вашей просьбе — откат: git revert <коммит> (или скажите Claude).")
    return "\n".join(lines)
