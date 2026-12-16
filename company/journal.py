"""Журналы компании (JSON Lines в git): работа агентов, решения совета, замечания критика.

Только дописываем, ничего не переписываем — история не теряется между запусками, откат = git revert.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

MEMORY = Path(__file__).resolve().parent / "memory"
JOURNALS = ("agents", "decisions", "critic")


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def path_for(kind: str, memory: Path = MEMORY) -> Path:
    if kind not in JOURNALS:
        raise ValueError("нет журнала %s (есть: %s)" % (kind, ", ".join(JOURNALS)))
    if kind == "agents":  # самый частый журнал — по месяцам, чтобы файлы не разрастались
        return memory / "log" / ("agents-%s.jsonl" % now()[:7])
    return memory / ("%s.jsonl" % kind)


def append(kind: str, record: dict, memory: Path = MEMORY) -> dict:
    rec = dict(record)
    rec.setdefault("ts", now())
    p = path_for(kind, memory)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    return rec


def log(agent: str, event: str, memory: Path = MEMORY, **data) -> dict:
    """Журнал работы агента: кто, что сделал, результат."""
    return append("agents", dict(agent=agent, event=event, **data), memory)


def read(kind: str, memory: Path = MEMORY, limit: int = 0) -> list:
    if kind == "agents":
        files = sorted((memory / "log").glob("agents-*.jsonl"))
    else:
        files = [path_for(kind, memory)]
    out = []
    for f in files:
        if f.exists():
            for line in f.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    out.append(json.loads(line))
    return out[-limit:] if limit else out
