"""Единая память компании.

Источник правды не копируется: эпизоды (stickman/episodes), публикации (stickman/published),
статистика (stickman/stats) остаются на своих местах. Здесь к ним добавляются персонажи, сюжетная линия,
журналы (решения совета, замечания критика, работа агентов) и тренды, а `build()` собирает всё в один
индекс company/memory/index.json. `context()` — сводка, с которой начинает работу любой агент.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from company import journal, settings

MEMORY = journal.MEMORY
EPISODES = settings.ROOT / "stickman" / "episodes"
PUBLISHED = settings.ROOT / "stickman" / "published"
STATS = settings.ROOT / "stickman" / "stats" / "latest.json"
SERIES_RE = re.compile(r"^(?P<series>.+?)\s+#(?P<n>\d+)\b")


def _json(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def latest_trends(memory: Path = MEMORY):
    files = sorted((memory / "trends").glob("*.json"))
    return _json(files[-1], {}) if files else {}


def build(episodes: Path = EPISODES, published: Path = PUBLISHED, stats: Path = STATS,
          memory: Path = MEMORY, write: bool = True) -> dict:
    snap = _json(stats, {}) or {}
    by_slug = {v.get("slug"): dict(v, id=k) for k, v in (snap.get("videos") or {}).items() if v.get("slug")}
    critic = {}
    for r in journal.read("critic", memory):
        critic[r.get("episode")] = r
    eps = []
    series = {}
    for f in sorted(Path(episodes).glob("*/episode.json")):
        m = _json(f, {}) or {}
        slug = m.get("slug") or f.parent.name
        pub = _json(Path(published) / ("%s.json" % slug), {}) or {}
        st = by_slug.get(slug) or {}
        prod = m.get("producer") or {}
        crit = m.get("critic") or {}
        sm = SERIES_RE.match(m.get("title", ""))
        sname = sm.group("series").split("|")[-1].strip() if sm else ""  # «<крючок> | Серия #N» — серия после «|»
        if sm:
            n = int(sm.group("n"))
            series.setdefault(sname, []).append(n)
        eps.append({
            "slug": slug, "title": m.get("title", ""), "made": m.get("made", ""), "duration": m.get("duration"),
            "idea": m.get("idea", ""), "series": sname,
            "producer": {k: prod.get(k) for k in ("score", "passed", "owner_override", "rounds") if k in prod},
            "critic": {k: crit.get(k) for k in ("total", "passed", "rounds") if k in crit},
            "critic_notes": (critic.get(slug) or {}).get("fixes", []),
            "has_script": (f.parent / "script.json").exists(), "has_review": (f.parent / "REVIEW.md").exists(),
            "url": pub.get("url", ""), "published_at": pub.get("published_at", ""),
            "tiktok": pub.get("tiktok_status", ""),
            "views": st.get("views"), "likes": st.get("likes"), "comments": st.get("comments"),
        })
    eps.sort(key=lambda e: (e["published_at"] or "9999", e["made"]))
    index = {
        "built_at": journal.now(),
        "stats_taken_at": snap.get("taken_at", ""),
        "channel": snap.get("channel", {}),
        "episodes": eps,
        "series": {k: {"published": sorted(v), "next": max(v) + 1} for k, v in series.items()},
        "decisions": journal.read("decisions", memory, limit=15),
        "trends_date": (latest_trends(memory) or {}).get("date", ""),
    }
    if write:
        (memory / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return index


def context(index: dict = None, memory: Path = MEMORY) -> str:
    """Короткая сводка «что мы знаем» — первым делом читает каждый агент."""
    index = index or build(memory=memory, write=False)
    ch = index.get("channel") or {}
    out = ["# Память компании (собрано %s; статистика от %s)" % (index["built_at"], index["stats_taken_at"] or "—"),
           "Канал: %s · подписчики %s · просмотры %s · роликов %s" % (
               ch.get("title", "—"), ch.get("subscribers", "—"), ch.get("views", "—"), ch.get("videos", "—")), "",
           "## Серии (следующий номер)"]
    for name, s in sorted(index["series"].items()):
        out.append("- %s: вышли #%s → следующий #%d" % (name, ", #".join(map(str, s["published"])), s["next"]))
    out += ["", "## Эпизоды (старые → новые)",
            "| slug | вышел | сек | продюсер | критик | просм. | лайки | идея |", "|---|---|---|---|---|---|---|---|"]
    for e in index["episodes"]:
        p = e["producer"]
        ps = "%s%s" % (p.get("score", "—"), " (владелец)" if p.get("owner_override") else "")
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            e["slug"], (e["published_at"] or "не опубл.")[:10], e["duration"], ps, e["critic"].get("total", "—"),
            e["views"] if e["views"] is not None else "—", e["likes"] if e["likes"] is not None else "—",
            (e["idea"] or "")[:90].replace("|", "/")))
    notes = [(e["slug"], n) for e in index["episodes"][-5:] for n in e["critic_notes"][:3]]
    if notes:
        out += ["", "## Последние замечания критика (не повторять ошибки)"] + ["- %s: %s" % sn for sn in notes]
    if index["decisions"]:
        out += ["", "## Решения совета директоров (последние)"]
        out += ["- %s: %s" % (d.get("ts", "")[:10], d.get("decision", "")) for d in index["decisions"][-8:]]
    for name in ("characters.md", "storyline.md"):
        p = memory / name
        out += ["", "## %s" % name, p.read_text(encoding="utf-8").strip() if p.exists() else "(нет файла)"]
    tr = latest_trends(memory)
    out += ["", "## Тренды: %s" % (tr.get("date") or "ещё не собирались")]
    for i in (tr.get("ideas") or [])[:5]:
        out.append("- [%s] %s — %s" % (i.get("potential"), i.get("title"), i.get("why", "")))
    return "\n".join(out) + "\n"
