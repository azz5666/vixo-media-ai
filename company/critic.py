"""Независимый критик: шкала 100 баллов, материалы для проверки и запись вердикта.

Критик — отдельный агент (company/roles/CRITIC.md), который видит только готовый ролик (кадры, звук),
сценарий и библию персонажей; оценки продюсера и автора ему не показываются. Он не публикует и не меняет
файлы: вердикт записывает `record()` — в episode.json (поле critic) и в журнал critic.jsonl.
Часть пунктов проверяется автоматически и не может быть завышена: длительность вне окна формата → 0,
нет сценария → «соответствие сценарию» = 0.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from company import journal, script, settings

EPISODES = script.EPISODES
RUBRIC = (
    ("hook", "Первые секунды: кадр 0 и 0–2 с цепляют, понятно, что на кону", 15),
    ("story", "Понятность сюжета без звука и без английского", 15),
    ("visual", "Качество визуала: композиция, крупность, читаемость на телефоне", 15),
    ("characters", "Персонажи соответствуют библии и прошлым сериям", 10),
    ("pacing", "Темп: событие каждые ≤2 с, нет провисов", 10),
    ("sound", "Звук: стинг, Foley на действиях, музыка, без перегруза", 10),
    ("errors", "Нет ошибок: конечности, обрезки, наложения подписей, рывки камеры", 10),
    ("script_match", "Ролик соответствует сценарию", 10),
    ("duration", "Длительность в окне формата", 5),
)
MAX = {k: m for k, _, m in RUBRIC}


def rubric_text() -> str:
    return "\n".join("- %s (%d): %s" % (k, m, d) for k, d, m in RUBRIC)


def evaluate(report: dict, meta: dict, script_errors: list, cfg: dict = None) -> dict:
    """Проверить отчёт критика и посчитать итог. ValueError — отчёт неполный."""
    cfg = cfg or settings.load()
    scores = report.get("scores") or {}
    errs = []
    for k, _, m in RUBRIC:
        s = scores.get(k) or {}
        if not isinstance(s.get("score"), int) or not 0 <= s["score"] <= m:
            errs.append("%s: score — целое 0-%d" % (k, m))
        if not str(s.get("comment", "")).strip():
            errs.append("%s: нужен комментарий" % k)
    if errs:
        raise ValueError("отчёт критика неполный:\n- " + "\n- ".join(errs))
    pts = {k: scores[k]["score"] for k in MAX}
    auto = []
    fmt = (cfg.get("formats") or {}).get((report.get("format") or "stick_vs"))
    dur = meta.get("duration")
    if fmt and isinstance(dur, (int, float)) and not fmt["min_seconds"] <= dur <= fmt["max_seconds"]:
        pts["duration"] = 0
        auto.append("длительность %s с вне окна %s-%s с" % (dur, fmt["min_seconds"], fmt["max_seconds"]))
    if any("сценарист не сдал" in e for e in script_errors):
        pts["script_match"] = 0
        auto.append("нет сценария — сверять не с чем")
    total = sum(pts.values())
    share = cfg["critic"]["min_share_per_criterion"]
    weak = [k for k in MAX if pts[k] < share * MAX[k]]
    passed = total >= cfg["critic"]["pass_total"] and not weak
    fixes = [str(f).strip() for f in report.get("fixes") or [] if str(f).strip()]
    if not passed and not fixes:
        raise ValueError("ролик не прошёл — критик обязан дать конкретный список доработок (fixes)")
    return {"total": total, "passed": passed, "points": pts, "weak": weak, "auto": auto, "fixes": fixes,
            "threshold": cfg["critic"]["pass_total"]}


def record(slug: str, report: dict, episodes: Path = EPISODES, memory: Path = journal.MEMORY, cfg: dict = None) -> dict:
    meta_p = Path(episodes) / slug / "episode.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    res = evaluate(report, meta, script.check_episode(slug, episodes, cfg), cfg)
    rounds = int((meta.get("critic") or {}).get("rounds", 0)) + 1
    meta["critic"] = {"total": res["total"], "passed": res["passed"], "rounds": rounds,
                      "threshold": res["threshold"], "points": res["points"], "fixes": res["fixes"][:12],
                      "summary": str(report.get("summary", ""))[:400]}
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    journal.append("critic", {"episode": slug, "round": rounds, "total": res["total"], "passed": res["passed"],
                              "weak": res["weak"], "auto": res["auto"], "fixes": res["fixes"]}, memory)
    journal.log("critic", "verdict", memory, episode=slug, total=res["total"], passed=res["passed"], round=rounds)
    return dict(res, rounds=rounds)


def pack(slug: str, out: Path, episodes: Path = EPISODES, memory: Path = journal.MEMORY) -> Path:
    """Папка для независимого критика: кадры, звук, сценарий, библия персонажей — без оценок продюсера."""
    from stickman import build as B
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    (out / "frames").mkdir(parents=True)
    ep = B.load_episode(slug)
    meta = B.load_meta(slug)
    d = ep.DURATION
    ep.frame(0.0, 540).resize((270, 480)).save(out / "frame0_270x480.png")
    ep.frame(0.0, 540).save(out / "frames" / "t00.00.png")
    t = 0.5
    while t < d:
        ep.frame(t, 540).save(out / "frames" / ("t%05.2f.png" % t))
        t += 0.5
    ep.frame(max(d - 0.05, 0), 540).save(out / "frames" / ("t%05.2f_last.png" % (d - 0.05)))
    B.board(slug, ep, out / "board.jpg")
    ep.build_audio(out / "audio")
    for name in ("script.json",):
        src = Path(episodes) / slug / name
        if src.exists():
            shutil.copy(src, out / name)
    shutil.copy(memory / "characters.md", out / "characters.md")
    info = {"slug": slug, "title": meta.get("title"), "duration": d, "description": meta.get("description"),
            "rubric": [{"key": k, "max": m, "what": w} for k, w, m in RUBRIC]}
    (out / "episode_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    prev = [p for p in sorted(Path(episodes).glob("*/episode.json")) if p.parent.name != slug]
    prev = sorted(prev, key=lambda p: json.loads(p.read_text(encoding="utf-8")).get("made", ""))[-2:]
    for p in prev:  # для проверки «персонажи как в прошлых сериях»
        try:
            pe = B.load_episode(p.parent.name)
            pe.frame(min(2.0, pe.DURATION / 2), 540).save(out / ("previous_%s.png" % p.parent.name))
        except Exception as exc:  # чужой эпизод не должен ломать проверку текущего
            (out / ("previous_%s.txt" % p.parent.name)).write_text("кадр не собран: %s" % exc)
    return out
