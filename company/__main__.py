"""Пульт AI-компании.

    python -m company status                      # пульт, цикл, последние действия агентов
    python -m company context                     # единая память — сводка для любого агента
    python -m company memory                      # пересобрать company/memory/index.json
    python -m company agent off critic            # выключить/включить агента (или publishing)
    python -m company cycle start|finish|can-publish
    python -m company step <agent> [--episode slug] [--note ...]
    python -m company log <agent> <event> [--note ...]
    python -m company decision "<текст>" [--by board]
    python -m company trends                      # собрать тренды YouTube (нужен YOUTUBE_API_KEY; в workflow)
    python -m company ideas ideas.json            # Trend Hunter: проверить и сохранить идеи
    python -m company script <slug>               # проверить сценарий (и его соответствие эпизоду)
    python -m company critic-pack <slug> --out DIR  # материалы для независимого критика
    python -m company critic <slug> report.json     # записать вердикт критика (100 баллов)
    python -m company board-pack --out DIR        # материалы совета директоров
    python -m company board-save company/board/<дата>.md  # проверить и зарегистрировать отчёт совета
    python -m company board-telegram <файл>       # краткая версия отчёта (для workflow)
    python -m company series                      # Stick Inc.: номер следующей серии и старт счётчика (лайки)
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from company import board, comments, critic, cycle, journal, memory, script, series, settings, trends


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


def cmd_trends(_a) -> int:
    if not settings.enabled("trend_hunter"):
        print("Разведчик трендов выключен — пропускаю")
        return 0
    data = trends.collect(dict(os.environ))
    p = trends.save(data)
    n = sum(len(q["videos"]) for q in data["queries"])
    journal.log("trend_hunter", "collect", videos=n, errors=data["errors"])
    print("Тренды: %d запросов, %d роликов → %s" % (len(data["queries"]), n, p.relative_to(settings.ROOT)))
    for e in data["errors"]:
        print("  ! " + e)
    return 0 if data["queries"] or not data["errors"] else 1


def cmd_comments(_a) -> int:
    data = comments.collect(dict(os.environ))
    for e in data["errors"]:
        print("  ! " + e)
    if data["videos"] or not data["errors"]:
        p = comments.save(data)
        print("Комментарии: роликов %d, идей от зрителей %d → %s"
              % (len(data["videos"]), len(data["suggestions"]), p.name))
        return 0
    return 1


def cmd_ideas(a) -> int:
    with open(a.file, encoding="utf-8") as fh:
        ideas = json.load(fh)
    try:
        p = trends.attach_ideas(ideas, date=a.date)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print("Идеи сохранены → %s" % p.relative_to(settings.ROOT))
    return 0


def cmd_script(a) -> int:
    errs = script.check_episode(a.slug)
    if errs:
        print("Сценарий не принят:\n- " + "\n- ".join(errs), file=sys.stderr)
        return 2
    journal.log("story_writer", "script_ok", episode=a.slug)
    print("Сценарий в порядке: %s" % a.slug)
    return 0


def cmd_critic_pack(a) -> int:
    out = critic.pack(a.slug, a.out)
    print("Материалы для критика: %s" % out)
    print("Шкала:\n" + critic.rubric_text())
    return 0


def cmd_critic(a) -> int:
    if not settings.enabled("critic"):
        print("Критик выключен владельцем — вердикт не нужен")
        return 0
    with open(a.report, encoding="utf-8") as fh:
        rep = json.load(fh)
    try:
        res = critic.record(a.slug, rep)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print("Критик: %d/100 (порог %d) — %s, круг %d" % (res["total"], res["threshold"],
                                                     "ПРИНЯТ" if res["passed"] else "НА ДОРАБОТКУ", res["rounds"]))
    for x in res["auto"]:
        print("  авто: " + x)
    for f in res["fixes"]:
        print("  - " + f)
    return 0 if res["passed"] else 4


def cmd_board_pack(a) -> int:
    print("Материалы совета: %s" % board.pack(a.out))
    return 0


def cmd_board_save(a) -> int:
    errs = board.save(a.file)
    if errs:
        print("Отчёт совета не принят:\n- " + "\n- ".join(errs), file=sys.stderr)
        return 2
    print("Отчёт совета принят: %s" % a.file)
    return 0


def cmd_board_telegram(a) -> int:
    with open(a.file, encoding="utf-8") as fh:
        sys.stdout.write(board.telegram_text(fh.read()))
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
    sub.add_parser("trends").set_defaults(fn=cmd_trends)
    sub.add_parser("comments").set_defaults(fn=cmd_comments)
    p = sub.add_parser("ideas")
    p.add_argument("file")
    p.add_argument("--date", default="")
    p.set_defaults(fn=cmd_ideas)
    p = sub.add_parser("script")
    p.add_argument("slug")
    p.set_defaults(fn=cmd_script)
    p = sub.add_parser("critic-pack")
    p.add_argument("slug")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_critic_pack)
    p = sub.add_parser("critic")
    p.add_argument("slug")
    p.add_argument("report")
    p.set_defaults(fn=cmd_critic)
    p = sub.add_parser("board-pack")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_board_pack)
    p = sub.add_parser("board-save")
    p.add_argument("file")
    p.set_defaults(fn=cmd_board_save)
    sub.add_parser("series").set_defaults(fn=cmd_series)
    p = sub.add_parser("board-telegram")
    p.add_argument("file")
    p.set_defaults(fn=cmd_board_telegram)
    return ap


def cmd_series(_a) -> int:
    print(json.dumps(series.next_episode(), ensure_ascii=False, indent=1))
    return 0


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    try:
        return a.fn(a)
    except (settings.ConfigError, cycle.CycleError, OSError, json.JSONDecodeError) as exc:
        print("Ошибка: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
