"""Пульт AI-компании.

    python -m company status                      # пульт, цикл, последние действия агентов
    python -m company context                     # единая память — сводка для любого агента
    python -m company memory                      # пересобрать company/memory/index.json
    python -m company agent off critic            # выключить/включить агента (или publishing)
    python -m company cycle start|finish|can-publish
    python -m company step <agent> [--episode slug] [--note ...]
    python -m company log <agent> <event> [--note ...]
    python -m company decision "<текст>" [--by board]
"""
from __future__ import annotations

import argparse
import json
import sys

from company import cycle, journal, memory, settings


def cmd_status(_a) -> int:
    cfg = settings.load()
    print("Агенты: " + ", ".join("%s=%s" % (k, "вкл" if v else "ВЫКЛ") for k, v in cfg["agents"].items()))
    print("Публикация: %s" % ("вкл" if cfg["publishing"] else "ВЫКЛ"))
    ok, why = cycle.can_publish(cfg=cfg)
    print("Можно публиковать сейчас: %s (%s)" % ("да" if ok else "нет", why))
    cur = cycle._read(cycle.STATE)
    print("Цикл: %s" % (json.dumps(cur, ensure_ascii=False) if cur else "не запускался в этом окружении"))
    print("Последние действия агентов:")
    for r in journal.read("agents", limit=10):
        print("  %s %s %s %s" % (r.get("ts"), r.get("agent"), r.get("event"), r.get("episode") or r.get("note") or ""))
    return 0


def cmd_context(_a) -> int:
    sys.stdout.write(memory.context())
    return 0


def cmd_memory(_a) -> int:
    idx = memory.build()
    print("Индекс собран: %d эпизодов, серий %d → company/memory/index.json" % (len(idx["episodes"]), len(idx["series"])))
    return 0


def cmd_agent(a) -> int:
    settings.set_agent(a.name, a.state == "on")
    journal.log("owner", "agent_switch", agent_name=a.name, on=a.state == "on")
    print("%s: %s" % (a.name, "включён" if a.state == "on" else "выключен"))
    return 0


def cmd_cycle(a) -> int:
    if a.action == "start":
        print("Цикл начат: %s" % cycle.start(force=a.force)["slot"])
    elif a.action == "finish":
        cur = cycle.finish(summary=a.note, ok=not a.failed)
        print("Цикл завершён: %s, эпизоды %s, шагов %d" % (cur["slot"], cur["episodes"], cur["steps"]))
    else:
        ok, why = cycle.can_publish()
        print(why)
        return 0 if ok else 3
    return 0


def cmd_step(a) -> int:
    cur = cycle.step(a.agent, episode=a.episode, note=a.note)
    print("ok: шаг %d, круг %s" % (cur["steps"], cur["rounds"].get("%s:%s" % (a.agent, a.episode), "-")))
    return 0


def cmd_log(a) -> int:
    journal.log(a.agent, a.event, note=a.note, episode=a.episode)
    return 0


def cmd_decision(a) -> int:
    journal.append("decisions", {"by": a.by, "decision": a.text})
    print("Решение записано")
    return 0


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m company", description="Пульт AI-компании")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser("context").set_defaults(fn=cmd_context)
    sub.add_parser("memory").set_defaults(fn=cmd_memory)
    p = sub.add_parser("agent")
    p.add_argument("state", choices=("on", "off"))
    p.add_argument("name", choices=settings.AGENTS + ("publishing",))
    p.set_defaults(fn=cmd_agent)
    p = sub.add_parser("cycle")
    p.add_argument("action", choices=("start", "finish", "can-publish"))
    p.add_argument("--force", action="store_true", help="только по команде владельца")
    p.add_argument("--note", default="")
    p.add_argument("--failed", action="store_true")
    p.set_defaults(fn=cmd_cycle)
    p = sub.add_parser("step")
    p.add_argument("agent", choices=settings.AGENTS + ("company",))
    p.add_argument("--episode", default="")
    p.add_argument("--note", default="")
    p.set_defaults(fn=cmd_step)
    p = sub.add_parser("log")
    p.add_argument("agent")
    p.add_argument("event")
    p.add_argument("--episode", default="")
    p.add_argument("--note", default="")
    p.set_defaults(fn=cmd_log)
    p = sub.add_parser("decision")
    p.add_argument("text")
    p.add_argument("--by", default="board")
    p.set_defaults(fn=cmd_decision)
    return ap


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    try:
        return a.fn(a)
    except (settings.ConfigError, cycle.CycleError) as exc:
        print("Ошибка: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
