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
    cfg = json.loads(json.dumps(cfg))
    cfg["always_publish"] = False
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
    always = dict(cfg, always_publish=True)
    assert gate.check(dict(new, critic={"passed": False, "total": 60}), always)[0]
    assert not gate.check(new, dict(always, publishing=False))[0]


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


# --- Этап 4: критик ---
import shutil  # noqa: E402

from company import board, critic, guard  # noqa: E402


def _report(score_share=1.0, fixes=None):
    return {"format": "stick_vs", "summary": "s",
            "scores": {k: {"score": int(m * score_share), "comment": "c"} for k, _, m in critic.RUBRIC},
            "fixes": fixes if fixes is not None else []}


def _episode_copy(tmp_path):
    eps = tmp_path / "stickman" / "episodes"
    shutil.copytree(script.EPISODES / "ketchup_last_drop", eps / "ketchup_last_drop",
                    ignore=shutil.ignore_patterns("__pycache__"))
    return eps


def test_rubric_sums_to_100():
    assert sum(m for _, _, m in critic.RUBRIC) == 100


def test_critic_pass_and_record(tmp_path, mem, cfg):
    eps = _episode_copy(tmp_path)
    res = critic.record("ketchup_last_drop", _report(0.9), eps, mem, cfg)
    assert res["passed"] and res["total"] >= 75
    meta = json.loads((eps / "ketchup_last_drop" / "episode.json").read_text(encoding="utf-8"))
    assert meta["critic"]["passed"] is True and meta["critic"]["rounds"] == 1
    assert journal.read("critic", mem)[-1]["episode"] == "ketchup_last_drop"


def test_critic_fail_requires_fixes_and_weak_item_blocks(tmp_path, mem, cfg):
    eps = _episode_copy(tmp_path)
    with pytest.raises(ValueError, match="fixes"):
        critic.record("ketchup_last_drop", _report(0.6), eps, mem, cfg)
    rep = _report(1.0, fixes=["0.0 с: поднять подпись"])
    rep["scores"]["hook"]["score"] = 5          # 100-10 = 90 баллов, но крючок < половины
    res = critic.record("ketchup_last_drop", rep, eps, mem, cfg)
    assert res["total"] == 90 and not res["passed"] and res["weak"] == ["hook"]


def test_critic_auto_checks(tmp_path, mem, cfg):
    eps = _episode_copy(tmp_path)
    (eps / "ketchup_last_drop" / "script.json").unlink()
    res = critic.record("ketchup_last_drop", _report(1.0, fixes=["x"]), eps, mem, cfg)
    assert res["points"]["script_match"] == 0 and res["auto"]
    with pytest.raises(ValueError, match="score"):
        bad = _report(1.0)
        bad["scores"]["visual"]["score"] = 99
        critic.record("ketchup_last_drop", bad, eps, mem, cfg)


# --- Этап 5: совет директоров и защита ---
BOARD_OK = """# Совет директоров — 2026-12-17
## 1. Что было сделано
Вышел Stick vs Fly #2.
## 2. Что получилось хорошо
Кадр 0.
## 3. Какие проблемы обнаружены
Нет данных удержания.
## 4. Какие идеи предложены
Stick vs Price Tag.
## 5. Какие решения приняты
Держать 10–15 с до 23.12.
## 6. Что необходимо сделать дальше
Собрать 48-часовые цифры.
## План производства на сутки
06:17 — Stick vs Alarm #3.
"""


def test_board_report_validation(tmp_path, mem):
    assert board.validate(BOARD_OK) == []
    broken = BOARD_OK.replace("## 3. Какие проблемы обнаружены\nНет данных удержания.\n", "")
    assert any("проблемы" in e for e in board.validate(broken))
    p = tmp_path / "2026-12-17.md"
    p.write_text(BOARD_OK, encoding="utf-8")
    assert board.save(p, mem) == []
    tg = board.telegram_text(BOARD_OK)
    assert "Держать 10–15 с" in tg and "План производства" in tg and "Кадр 0" not in tg


def test_guard_flags_code_but_not_episodes():
    files = ["stickman/episodes/x/episode.py", "company/memory/critic.jsonl", "company/board/2026-12-17.md",
             "stickman/publish.py", "company/config.json", ".github/workflows/stickman-publish.yml",
             "stickman/PRODUCER.md"]
    assert guard.protected(files) == ["stickman/publish.py", "company/config.json",
                                      ".github/workflows/stickman-publish.yml", "stickman/PRODUCER.md"]
    assert "git revert" in guard.alert_text(["a.py"], ["abc msg"])


def test_series_counter_adds_real_likes(tmp_path):
    from company import series
    ep = tmp_path / "eps" / "a1"
    ep.mkdir(parents=True)
    (ep / "episode.json").write_text(json.dumps({"slug": "a1", "series": {
        "name": "Stick Inc.", "episode": 1, "counter_end": -3, "next": "THE LOAN"}}), encoding="utf-8")
    stats = tmp_path / "latest.json"
    stats.write_text(json.dumps({"taken_at": "T", "videos": {"x": {"slug": "a1", "likes": 41}}}), encoding="utf-8")
    r = series.next_episode(episodes=tmp_path / "eps", stats=stats)
    assert (r["episode"], r["counter_start"], r["next_title_hint"]) == (2, 38, "THE LOAN")
    r = series.next_episode(episodes=tmp_path / "eps", stats=tmp_path / "missing.json")
    assert r["counter_start"] == -3 and "нет данных" in r["why"]
    assert series.money(-3) == "-$3" and series.money(1234) == "$1,234"
    assert series.next_episode(episodes=tmp_path / "none", stats=stats)["episode"] == 1


def test_memory_series_ignores_hook_prefix_in_title(tmp_path):
    """Заголовок «<крючок> | Stick Inc. #6» — это серия Stick Inc., а не отдельная серия с крючком в названии."""
    eps = tmp_path / "eps"
    for slug, title in (("a5", "Stick Inc. #5 — $500 on one billboard #Shorts"),
                        ("a6", "When your phone is at 1% 😭 | Stick Inc. #6 #Shorts")):
        (eps / slug).mkdir(parents=True)
        (eps / slug / "episode.json").write_text(json.dumps({"slug": slug, "title": title}), encoding="utf-8")
    mem_dir = tmp_path / "mem"
    mem_dir.mkdir()
    idx = memory.build(episodes=eps, published=tmp_path / "pub", stats=tmp_path / "none.json",
                       memory=mem_dir, write=False)
    assert list(idx["series"]) == ["Stick Inc."]
    assert idx["series"]["Stick Inc."] == {"published": [5, 6], "next": 7}
    assert {e["slug"]: e["series"] for e in idx["episodes"]} == {"a5": "Stick Inc.", "a6": "Stick Inc."}


# ---------- хук «результат в первую секунду» и петля: обязательны в новых сценариях ----------

def test_script_requires_cold_open_and_loop(cfg):
    sc = json.loads(script.path_for("ketchup_last_drop").read_text(encoding="utf-8"))
    assert script.validate(sc, cfg) == []
    for key in ("cold_open", "loop"):
        bad = {k: v for k, v in sc.items() if k != key}
        errs = script.validate(bad, cfg)
        assert any(key in e for e in errs), (key, errs)
        bad = dict(sc, **{key: "  "})
        assert any(key in e for e in script.validate(bad, cfg)), key


def test_legacy_marker_exempts_old_scripts_only_when_set_explicitly(cfg):
    """Сценарии до 24.12 помечены `"standard": 1` и новых полей не требуют; без пометки поля обязательны."""
    sc = json.loads(script.path_for("ketchup_last_drop").read_text(encoding="utf-8"))
    old = {k: v for k, v in sc.items() if k not in ("cold_open", "loop")}
    assert script.validate(dict(old, standard=1), cfg) == []
    assert any("cold_open" in e for e in script.validate(old, cfg))


def test_every_existing_script_is_valid_under_its_own_standard(cfg):
    for p in sorted(script.EPISODES.glob("*/script.json")):
        sc = json.loads(p.read_text(encoding="utf-8"))
        errs = [e for e in script.validate(sc, cfg) if "cold_open" in e or "loop" in e]
        assert errs == [], (p.parent.name, errs)
