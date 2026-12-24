"""Цикл роста: цифры для совета директоров считаются кодом, а не «на глаз»."""
import json

import pytest

from company import board, growth, settings

TAKEN = "2026-12-23T23:00:00Z"


def _vid(slug, views, likes=0, published="2026-12-20T00:00:00Z", comments=0):
    return {"slug": slug, "views": views, "likes": likes, "comments": comments, "published_at": published}


def _stats(*vids):
    return {"taken_at": TAKEN, "videos": {"id%d" % i: v for i, v in enumerate(vids)}}


def test_empty_stats_do_not_crash():
    for empty in ({}, {"videos": {}}, {"taken_at": TAKEN}):
        res = growth.analyze(empty)
        assert res["baseline_views"] is None and res["outliers"] == [] and res["videos"] == []


def test_young_videos_are_not_judged():
    res = growth.analyze(_stats(_vid("old", 1000), _vid("fresh", 5, published="2026-12-23T20:00:00Z")))
    assert res["immature"] == ["fresh"] and res["baseline_views"] == 1000
    assert res["outliers"] == []


def test_baseline_is_median_and_outlier_is_twice_the_median():
    vids = [_vid("a", 1000), _vid("b", 1200), _vid("c", 1400), _vid("d", 2799), _vid("e", 2800)]
    res = growth.analyze(_stats(*vids))
    assert res["baseline_views"] == 1400
    assert res["outliers"] == ["e"]                      # 2800 = ровно 2×1400 — выброс; 2799 — нет
    assert res["best"] == "e"


def test_trend_compares_last_six_with_earlier_ones():
    vids = [_vid("o%d" % i, 1000, published="2026-12-1%dT00:00:00Z" % i) for i in range(1, 3)]
    vids += [_vid("n%d" % i, 2000, published="2026-12-1%dT00:00:00Z" % (i + 3)) for i in range(1, 7)]
    tr = growth.analyze(_stats(*vids))["trend"]
    assert tr["recent"] == 2000 and tr["previous"] == 1000 and tr["ratio"] == 2.0


def test_trend_needs_earlier_videos():
    tr = growth.analyze(_stats(_vid("a", 1000)))["trend"]
    assert tr["previous"] is None and tr["ratio"] is None


def test_likes_per_100_and_zero_views():
    rows = {r["slug"]: r for r in growth.analyze(_stats(_vid("a", 2000, likes=30), _vid("z", 0)))["videos"]}
    assert rows["a"]["likes_per_100"] == 1.5 and rows["z"]["likes_per_100"] == 0.0


def test_slug_falls_back_to_video_id():
    v = _vid("x", 1000)
    del v["slug"]
    assert growth.analyze(_stats(v))["videos"][0]["slug"] == "id0"


def test_pack_contains_growth_and_experiments(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    (root / "stickman" / "stats").mkdir(parents=True)
    for name in ("STRATEGY.md", "PRODUCER.md"):
        (root / "stickman" / name).write_text("x", encoding="utf-8")
    (root / "stickman" / "stats" / "latest.json").write_text(json.dumps(_stats(_vid("a", 1000))), encoding="utf-8")
    mem = tmp_path / "memory"
    (mem / "log").mkdir(parents=True)
    (mem / "trends").mkdir()
    (mem / "experiments.md").write_text("# E1\n", encoding="utf-8")
    monkeypatch.setattr(settings, "ROOT", root)
    out = board.pack(tmp_path / "out", mem)
    assert json.loads((out / "growth.json").read_text(encoding="utf-8"))["baseline_views"] == 1000
    assert (out / "experiments.md").read_text(encoding="utf-8") == "# E1\n"


def test_pack_works_without_experiments_ledger(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    (root / "stickman").mkdir(parents=True)
    for name in ("STRATEGY.md", "PRODUCER.md"):
        (root / "stickman" / name).write_text("x", encoding="utf-8")
    mem = tmp_path / "memory"
    (mem / "log").mkdir(parents=True)
    (mem / "trends").mkdir()
    monkeypatch.setattr(settings, "ROOT", root)
    out = board.pack(tmp_path / "out", mem)
    assert not (out / "experiments.md").exists() and not (out / "growth.json").exists()


def test_real_ledger_exists_and_names_open_experiments():
    text = (settings.ROOT / "company" / "memory" / "experiments.md").read_text(encoding="utf-8")
    assert "## Правила" in text and "E1" in text
