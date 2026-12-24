"""Совет директоров: материалы заседания, проверка отчёта, краткая версия для Telegram."""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
from pathlib import Path

from company import growth, journal, memory, settings

BOARD = Path(__file__).resolve().parent / "board"
SECTIONS = ("1. Что было сделано", "2. Что получилось хорошо", "3. Какие проблемы обнаружены",
            "4. Какие идеи предложены", "5. Какие решения приняты", "6. Что необходимо сделать дальше",
            "План производства на сутки")


def pack(out: Path, mem: Path = journal.MEMORY, since_hours: int = 30) -> Path:
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    idx = memory.build(memory=mem, write=False)
    (out / "context.md").write_text(memory.context(idx, mem), encoding="utf-8")
    stats = settings.ROOT / "stickman" / "stats" / "latest.json"
    if stats.exists():
        shutil.copy(stats, out / "stats.json")
        report = growth.analyze(json.loads(stats.read_text(encoding="utf-8")))
        analytics = stats.with_name("analytics.json")
        if analytics.exists():
            try:
                retention = growth.retention_summary(json.loads(analytics.read_text(encoding="utf-8")))
            except ValueError:
                retention = {}
            if retention:
                report["retention"] = retention
        (out / "growth.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    if (Path(mem) / "experiments.md").exists():
        shutil.copy(Path(mem) / "experiments.md", out / "experiments.md")
    tr = memory.latest_trends(mem)
    (out / "trends.json").write_text(json.dumps(tr, ensure_ascii=False, indent=1), encoding="utf-8")
    cut = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=since_hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for kind in ("agents", "critic", "decisions"):
        recs = [r for r in journal.read(kind, mem) if r.get("ts", "") >= cut or kind == "decisions"]
        (out / ("%s.jsonl" % kind)).write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in recs) + "\n",
                                                encoding="utf-8")
    for name in ("STRATEGY.md", "PRODUCER.md"):
        shutil.copy(settings.ROOT / "stickman" / name, out / name)
    prev = sorted(BOARD.glob("20*.md"))
    if prev:
        shutil.copy(prev[-1], out / ("previous_board_%s" % prev[-1].name))
    return out


def _sections(text: str) -> dict:
    parts = {}
    cur = None
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1)
            parts[cur] = []
        elif cur:
            parts[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in parts.items()}


def validate(text: str) -> list:
    sec = _sections(text)
    errs = []
    for s in SECTIONS:
        if s not in sec:
            errs.append("нет раздела «## %s»" % s)
        elif not sec[s]:
            errs.append("раздел «%s» пустой" % s)
    if not re.search(r"^# Совет директоров — \d{4}-\d{2}-\d{2}", text, re.M):
        errs.append("первая строка: «# Совет директоров — YYYY-MM-DD»")
    return errs


def save(path: Path, mem: Path = journal.MEMORY) -> list:
    text = Path(path).read_text(encoding="utf-8")
    errs = validate(text)
    if not errs:
        journal.log("board", "report", mem, file=Path(path).name)
    return errs


def telegram_text(text: str, limit: int = 3500) -> str:
    sec = _sections(text)
    head = (re.search(r"^# (.+)$", text, re.M) or [None, "Совет директоров"])[1]
    out = "🏛 %s\n" % head
    for s in ("5. Какие решения приняты", "3. Какие проблемы обнаружены", "План производства на сутки"):
        if sec.get(s):
            out += "\n%s\n%s\n" % (s, sec[s])
    return out[:limit]
