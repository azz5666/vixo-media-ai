"""Сценарий серии (пишет Story Writer) — stickman/episodes/<slug>/script.json — и его проверка.

Обязательные части (по заданию владельца): название, идея и основная мысль, сцены по времени, реплики/подписи,
эмоции и действия, визуальное описание, звук, финальный крючок на следующую серию.
"""
from __future__ import annotations

import json
from pathlib import Path

from company import settings

EPISODES = settings.ROOT / "stickman" / "episodes"
TOP = ("title", "format", "idea", "message", "duration", "scenes", "next_hook", "continuity")
NEW_STANDARD = ("cold_open", "loop")  # с 24.12: результат в кадре 0 и петля; старые сценарии помечены "standard": 1
SCENE = ("start", "end", "action", "emotion", "dialogue", "visual", "sound")


def path_for(slug: str, episodes: Path = EPISODES) -> Path:
    return Path(episodes) / slug / "script.json"


def validate(sc: dict, cfg: dict = None) -> list:
    cfg = cfg or settings.load()
    required = TOP if sc.get("standard") == 1 else TOP + NEW_STANDARD
    errs = ["нет поля %s" % k for k in required if k not in sc or str(sc[k]).strip() in ("", "None", "[]")]
    fmt = (cfg.get("formats") or {}).get(sc.get("format"))
    if sc.get("format") and not fmt:
        errs.append("format: один из %s" % ", ".join(cfg.get("formats") or {}))
    dur = sc.get("duration")
    if fmt and isinstance(dur, (int, float)) and not fmt["min_seconds"] <= dur <= fmt["max_seconds"]:
        errs.append("длительность %s с вне окна формата %s-%s с" % (dur, fmt["min_seconds"], fmt["max_seconds"]))
    t = 0.0
    for n, s in enumerate(sc.get("scenes") or [], 1):
        miss = [k for k in SCENE if k not in s or (k != "dialogue" and s[k] in ("", None))]
        if miss:
            errs.append("сцена %d: нет %s" % (n, ", ".join(miss)))
            continue
        if abs(s["start"] - t) > 0.05 or s["end"] <= s["start"]:
            errs.append("сцена %d: время %s-%s не продолжает предыдущую (%.2f)" % (n, s["start"], s["end"], t))
        t = s["end"]
    if sc.get("scenes") and isinstance(dur, (int, float)) and abs(t - dur) > 0.05:
        errs.append("сцены кончаются на %.2f с, а длительность %s с" % (t, dur))
    if sc.get("scenes") and sc["scenes"][0].get("start", 1) == 0 and sc["scenes"][0]["end"] > 2.0:
        errs.append("первая сцена длиннее 2 с — крючок должен случиться сразу")
    return errs


def check_episode(slug: str, episodes: Path = EPISODES, cfg: dict = None) -> list:
    """Сценарий против готового эпизода: есть, валиден, совпадают название и длительность."""
    p = path_for(slug, episodes)
    if not p.exists():
        return ["нет %s — сценарист не сдал сценарий" % p.relative_to(Path(episodes).parent.parent)]
    try:
        sc = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return ["script.json не читается: %s" % exc]
    errs = validate(sc, cfg)
    meta_p = Path(episodes) / slug / "episode.json"
    if meta_p.exists():
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        if sc.get("title") and sc["title"] not in meta.get("title", ""):
            errs.append("название в сценарии и в episode.json разное")
        if isinstance(sc.get("duration"), (int, float)) and meta.get("duration") and \
                abs(sc["duration"] - meta["duration"]) > 1.5:
            errs.append("длительность сценария %s с, ролика %s с" % (sc["duration"], meta["duration"]))
    return errs
