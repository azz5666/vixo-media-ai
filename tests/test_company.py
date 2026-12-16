import datetime as dt
import json
from pathlib import Path

import pytest

from company import cycle, gate, journal, memory, settings

UTC = dt.timezone.utc


@pytest.fixture
def cfg():
    return settings.load()


@pytest.fixture
def mem(tmp_path):
    m = tmp_path / "memory"
    (m / "log").mkdir(parents=True)
    (m / "trends").mkdir()
    return m


def test_config_is_valid_and_has_all_agents(cfg):
    assert set(cfg["agents"]) == set(settings.AGENTS)
    assert cfg["publishing"] is True


def test_switch_agent_roundtrip(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(settings.CONFIG.read_text(encoding="utf-8"), encoding="utf-8")
    assert settings.set_agent("critic", False, p)["agents"]["critic"] is False
    assert settings.set_agent("publishing", False, p)["publishing"] is False
    with pytest.raises(settings.ConfigError):
        settings.set_agent("hacker", True, p)


def test_broken_config_rejected():
    bad = json.loads(settings.CONFIG.read_text(encoding="utf-8"))
    bad["agents"]["critic"] = "yes"
    with pytest.raises(settings.ConfigError):
        settings.validate(bad)


def test_journal_append_only(mem):
    journal.log("critic", "step", mem, episode="a")
    journal.append("decisions", {"decision": "x"}, mem)
    assert journal.read("agents", mem)[0]["agent"] == "critic"
    assert journal.read("decisions", mem)[-1]["decision"] == "x"


def test_cycle_lock_slot_and_limits(tmp_path, mem, cfg):
    st = tmp_path / "state.json"
    now = dt.datetime(2026, 12, 17, 1, 20, tzinfo=UTC)
    cycle.start(now, cfg, st, mem)
    with pytest.raises(cycle.CycleError, match="уже идёт"):
        cycle.start(now, cfg, st, mem)
    for _ in range(cfg["limits"]["rounds_per_episode"]):
        cycle.step("critic", "ep1", cfg=cfg, state=st, memory=mem)
    with pytest.raises(cycle.CycleError, match="кругов"):
        cycle.step("critic", "ep1", cfg=cfg, state=st, memory=mem)
    cycle.step("producer", "ep2", cfg=cfg, state=st, memory=mem)
    cycle.step("producer", "ep3", cfg=cfg, state=st, memory=mem)
    with pytest.raises(cycle.CycleError, match="эпизодов"):
        cycle.step("producer", "ep4", cfg=cfg, state=st, memory=mem)
    cycle.finish("ok", state=st, memory=mem)
    with pytest.raises(cycle.CycleError, match="уже отработан"):
        cycle.start(now, cfg, st, mem)
    cycle.start(now + dt.timedelta(hours=6), cfg, st, mem)


def test_stale_lock_expires(tmp_path, mem, cfg):
    st = tmp_path / "state.json"
    t0 = dt.datetime(2026, 12, 17, 1, 0, tzinfo=UTC)
    cycle.start(t0, cfg, st, mem)
    cycle.start(t0 + dt.timedelta(minutes=cfg["limits"]["lock_ttl_minutes"] + 61), cfg, st, mem)
    assert any(r["event"] == "cycle_abandoned" for r in journal.read("agents", mem))


def test_step_limit_and_disabled_agent(tmp_path, mem, cfg):
    st = tmp_path / "state.json"
    c = json.loads(json.dumps(cfg))
    c["limits"]["steps_per_cycle"] = 2
    c["agents"]["trend_hunter"] = False
    cycle.start(dt.datetime(2026, 12, 17, 13, tzinfo=UTC), c, st, mem)
    with pytest.raises(cycle.CycleError, match="выключен"):
        cycle.step("trend_hunter", cfg=c, state=st, memory=mem)
    cycle.step("story_writer", cfg=c, state=st, memory=mem)
    cycle.step("producer", cfg=c, state=st, memory=mem)
    with pytest.raises(cycle.CycleError, match="лимит шагов"):
        cycle.step("producer", cfg=c, state=st, memory=mem)


def test_can_publish_gap(tmp_path, cfg):
    pub = tmp_path / "pub"
    pub.mkdir()
    (pub / "a.json").write_text(json.dumps({"published_at": "2026-12-16T18:56:00Z"}))
    ok, _ = cycle.can_publish(dt.datetime(2026, 12, 16, 20, tzinfo=UTC), cfg, pub)
    assert not ok
    ok, _ = cycle.can_publish(dt.datetime(2026, 12, 17, 1, 20, tzinfo=UTC), cfg, pub)
    assert ok


def test_gate(cfg):
    old = {"made": "2026-12-16"}
    assert gate.check(old, cfg)[0]
    new = {"made": "2026-12-18"}
    assert not gate.check(new, cfg)[0]
    assert gate.check(dict(new, critic={"passed": True, "total": 80}), cfg)[0]
    assert not gate.check(dict(new, critic={"passed": False, "total": 60}), cfg)[0]
    assert gate.check(dict(new, critic={"passed": False}, producer={"owner_override": True}), cfg)[0]
    off = json.loads(json.dumps(cfg))
    off["publishing"] = False
    assert not gate.check(old, off)[0]


def test_memory_index_from_real_repo(mem):
    idx = memory.build(memory=mem, write=False)
    slugs = [e["slug"] for e in idx["episodes"]]
    assert "first_cup" in slugs and "ketchup_last_drop" in slugs
    assert idx["series"]["Stick vs Ketchup"]["next"] >= 2
    assert "Память компании" in memory.context(idx, mem)


# --- Этап 2: разведчик трендов ---
from company import trends  # noqa: E402


def _fake_youtube(calls):
    def http(method, url, headers, body):
        calls.append(url)
        if "/search?" in url:
            items = [{"id": {"videoId": "v1"}}, {"id": {"videoId": "v2"}}]
            return 200, {}, json.dumps({"items": items}).encode()
        items = [
            {"id": "v1", "snippet": {"title": "Side hustle fail", "channelId": "c1", "publishedAt": "2026-12-15T00:00:00Z"},
             "statistics": {"viewCount": "200000", "likeCount": "9000"}, "status": {"privacyStatus": "public"}},
            {"id": "v2", "snippet": {"title": "Side hustle money", "channelId": "c2", "publishedAt": "2026-12-10T00:00:00Z"},
             "statistics": {"viewCount": "100000", "likeCount": "1000"}, "status": {"privacyStatus": "public"}},
        ]
        return 200, {}, json.dumps({"items": items}).encode()
    return http


def test_trends_collect_real_numbers_only(cfg):
    calls = []
    now = dt.datetime(2026, 12, 17, 4, tzinfo=UTC)
    data = trends.collect({"YOUTUBE_API_KEY": "k"}, cfg, _fake_youtube(calls), now)
    q = data["queries"][0]
    assert q["videos"][0]["id"] == "v1" and q["videos"][0]["views_per_day"] == int(200000 / (52 / 24))
    assert "side" in q["top_title_words"] and "hustle" in q["top_title_words"]
    assert "tiktok" in data["unavailable"] and data["ideas"] == []
    assert not any("key=k" in e for e in data["errors"])


def test_trends_without_key_reports_error(cfg):
    data = trends.collect({}, cfg, None, dt.datetime(2026, 12, 17, tzinfo=UTC))
    assert data["queries"] == [] and "YOUTUBE_API_KEY" in data["errors"][0]


def test_ideas_need_evidence_or_hypothesis(tmp_path, cfg):
    data = trends.collect({"YOUTUBE_API_KEY": "k"}, cfg, _fake_youtube([]), dt.datetime(2026, 12, 17, tzinfo=UTC))
    tdir = tmp_path / "trends"
    trends.save(data, tdir)
    good = {"title": "Stick's side hustle", "potential": 70, "relevance": "высокая", "difficulty": "medium",
            "audience": "25-44", "why": "2 из топ-10 про side hustle", "evidence": ["https://youtube.com/shorts/v1"]}
    fake = dict(good, evidence=["https://youtube.com/shorts/invented"])
    hyp = dict(good, evidence=[], hypothesis=True, potential=40)
    with pytest.raises(ValueError, match="нет в собранных"):
        trends.attach_ideas([fake], tdir)
    with pytest.raises(ValueError, match="potential"):
        trends.attach_ideas([dict(good, potential=500)], tdir)
    p = trends.attach_ideas([hyp, good], tdir)
    saved = json.loads(p.read_text())
    assert saved["ideas"][0]["potential"] == 70


# --- Этап 3: сценарист ---
from company import script  # noqa: E402


def test_reference_script_is_valid():
    assert script.check_episode("ketchup_last_drop") == []


def test_script_validation_catches_gaps(cfg):
    sc = json.loads(script.path_for("ketchup_last_drop").read_text(encoding="utf-8"))
    bad = json.loads(json.dumps(sc))
    del bad["next_hook"]
    bad["scenes"][2]["start"] = 2.0
    bad["scenes"][0]["sound"] = ""
    errs = script.validate(bad, cfg)
    assert any("next_hook" in e for e in errs)
    assert any("сцена 3" in e for e in errs)
    assert any("сцена 1" in e for e in errs)
    long = dict(sc, format="stick_vs", duration=40)
    assert any("вне окна" in e for e in script.validate(long, cfg))


def test_missing_script_reported(tmp_path):
    eps = tmp_path / "stickman" / "episodes"
    (eps / "x").mkdir(parents=True)
    assert "сценарист не сдал" in script.check_episode("x", eps)[0]
