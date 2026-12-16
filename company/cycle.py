"""Рабочий цикл: блокировка от параллельных запусков, защита от повторов слота и от бесконечных кругов.

Каждый запуск автопилота:  start → step … step → finish.
- start: берёт блокировку (с истечением срока — упавший запуск не вешает компанию навсегда) и отказывает,
  если этот слот расписания уже отработан;
- step: считает шаги агентов, круги доработки одного эпизода и число эпизодов — сверх лимита отказ;
- can_publish: соблюдён ли интервал между публикациями (по stickman/published/*.json).
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from company import journal, settings

STATE = Path(__file__).resolve().parent / "state" / "cycle.json"
PUBLISHED = settings.ROOT / "stickman" / "published"
ROUND_AGENTS = ("producer", "critic")


class CycleError(RuntimeError):
    pass


def _utc(ts: str) -> dt.datetime:
    return dt.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def slot_of(now: dt.datetime) -> str:
    return now.strftime("%Y-%m-%dT%H")


def _read(state: Path):
    try:
        return json.loads(state.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _write(state: Path, data: dict) -> None:
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def start(now: dt.datetime = None, cfg: dict = None, state: Path = STATE, memory: Path = journal.MEMORY,
          force: bool = False) -> dict:
    now = now or dt.datetime.now(dt.timezone.utc)
    cfg = cfg or settings.load()
    cur = _read(state)
    ttl = dt.timedelta(minutes=cfg["limits"]["lock_ttl_minutes"])
    if cur and cur.get("active") and now - _utc(cur["started"]) < ttl and not force:
        raise CycleError("цикл %s уже идёт (с %s) — второй запуск не начинаю" % (cur["slot"], cur["started"]))
    slot = slot_of(now)
    done = [r for r in journal.read("agents", memory) if r.get("event") == "cycle_finish" and r.get("slot") == slot]
    if done and not force:
        raise CycleError("слот %s уже отработан — повторный запуск не нужен" % slot)
    if cur and cur.get("active"):
        journal.log("company", "cycle_abandoned", memory, slot=cur["slot"], reason="истёк срок блокировки или force")
    data = {"slot": slot, "started": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "active": True,
            "steps": 0, "rounds": {}, "episodes": []}
    _write(state, data)
    journal.log("company", "cycle_start", memory, slot=slot)
    return data


def step(agent: str, episode: str = "", note: str = "", cfg: dict = None, state: Path = STATE,
         memory: Path = journal.MEMORY) -> dict:
    cfg = cfg or settings.load()
    if agent != "company" and not settings.enabled(agent, cfg):
        raise CycleError("агент %s выключен в company/config.json — шаг пропускаю" % agent)
    cur = _read(state)
    if not (cur and cur.get("active")):
        raise CycleError("нет активного цикла: сначала `python -m company cycle start`")
    lim = cfg["limits"]
    if cur["steps"] >= lim["steps_per_cycle"]:
        raise CycleError("лимит шагов за цикл (%d) исчерпан — остановка, чтобы не крутиться бесконечно"
                         % lim["steps_per_cycle"])
    if episode and episode not in cur["episodes"]:
        if len(cur["episodes"]) >= lim["episodes_per_cycle"]:
            raise CycleError("лимит эпизодов за цикл (%d) исчерпан" % lim["episodes_per_cycle"])
        cur["episodes"].append(episode)
    if agent in ROUND_AGENTS and episode:
        key = "%s:%s" % (agent, episode)
        if cur["rounds"].get(key, 0) >= lim["rounds_per_episode"]:
            raise CycleError("у %s по эпизоду %s уже %d кругов — дальше только смена идеи/формата"
                             % (agent, episode, lim["rounds_per_episode"]))
        cur["rounds"][key] = cur["rounds"].get(key, 0) + 1
    cur["steps"] += 1
    _write(state, cur)
    journal.log(agent, "step", memory, slot=cur["slot"], episode=episode, note=note,
                round=cur["rounds"].get("%s:%s" % (agent, episode)))
    return cur


def finish(summary: str = "", ok: bool = True, state: Path = STATE, memory: Path = journal.MEMORY) -> dict:
    cur = _read(state)
    if not (cur and cur.get("active")):
        raise CycleError("нет активного цикла")
    cur["active"] = False
    _write(state, cur)
    journal.log("company", "cycle_finish", memory, slot=cur["slot"], ok=ok, summary=summary,
                episodes=cur["episodes"], steps=cur["steps"])
    return cur


def last_publication(published: Path = PUBLISHED):
    times = []
    for f in Path(published).glob("*.json"):
        try:
            ts = json.loads(f.read_text(encoding="utf-8")).get("published_at")
        except (OSError, json.JSONDecodeError):
            continue
        if ts:
            times.append(_utc(ts))
    return max(times) if times else None


def can_publish(now: dt.datetime = None, cfg: dict = None, published: Path = PUBLISHED):
    """(можно ли, пояснение) — пульт publishing и интервал между публикациями."""
    now = now or dt.datetime.now(dt.timezone.utc)
    cfg = cfg or settings.load()
    if not cfg["publishing"]:
        return False, "публикация выключена владельцем (company/config.json: publishing=false)"
    last = last_publication(published)
    gap = dt.timedelta(hours=cfg["limits"]["min_hours_between_publications"])
    if last and now - last < gap:
        wait = last + gap - now
        return False, "после прошлой публикации прошло меньше %s ч — ждать ещё %d мин" % (
            cfg["limits"]["min_hours_between_publications"], wait.total_seconds() // 60)
    return True, "можно"
