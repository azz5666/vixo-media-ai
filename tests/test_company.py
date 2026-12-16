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
