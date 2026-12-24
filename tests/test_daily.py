"""Ежедневный отчёт: один вход для workflow, чтобы копия файла в main не устаревала при смене шагов."""
import re
import sys
from pathlib import Path

import pytest

from stickman import daily

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "stickman-report.yml"


class Runner:
    def __init__(self, fail=()):
        self.calls, self.fail = [], set(fail)

    def __call__(self, cmd, **kw):
        self.calls.append(cmd)

        class R:
            returncode = 1 if " ".join(cmd[1:]) in self.fail else 0
        return R()


def test_steps_run_in_order_with_current_python_and_exit_zero():
    r = Runner()
    assert daily.run(runner=r) == 0
    assert [" ".join(c[1:]) for c in r.calls] == ["-m stickman.ig_token", "-m stickman.report",
                                                  "-m stickman.analytics", "-m company trends",
                                                  "-m company comments"]
    assert all(c[0] == sys.executable for c in r.calls)


def test_optional_step_failure_does_not_fail_the_run():
    r = Runner(fail={"-m stickman.analytics", "-m company comments"})
    assert daily.run(runner=r) == 0
    assert len(r.calls) == 5


def test_critical_step_failure_fails_the_run_but_later_steps_still_run():
    r = Runner(fail={"-m stickman.report"})
    assert daily.run(runner=r) == 1
    assert len(r.calls) == 5  # данные по удержанию и комментариям собираются, даже если сводка упала


def test_main_returns_run_result(monkeypatch):
    monkeypatch.setattr(daily, "run", lambda: 1)
    assert daily.main() == 1


# ---------- workflow ----------

def _workflow():
    yaml = pytest.importorskip("yaml")
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def test_workflow_is_a_thin_wrapper_around_daily():
    wf = _workflow()
    on = wf.get(True) or wf.get("on")
    assert on["schedule"][0]["cron"] == "13 4 * * *"
    assert "workflow_dispatch" in on
    assert on["push"]["branches"] == ["claude/stickman-autopilot"] and on["push"]["paths"] == ["stickman/REPORT_NOW"]
    steps = wf["jobs"]["report"]["steps"]
    assert steps[0]["with"]["ref"] == "claude/stickman-autopilot"  # код берётся из ветки, а не из main
    runs = [s.get("run", "") for s in steps]
    assert "python -m stickman.daily" in runs
    assert not any(re.search(r"python -m (stickman\.(report|analytics|ig_token)|company)", r) for r in runs)


def test_workflow_passes_every_secret_the_steps_need():
    wf = _workflow()
    step = next(s for s in wf["jobs"]["report"]["steps"] if s.get("run") == "python -m stickman.daily")
    need = {"INSTAGRAM_ACCESS_TOKEN", "GH_SECRETS_TOKEN", "YOUTUBE_API_KEY", "TELEGRAM_BOT_TOKEN",
            "TELEGRAM_CHAT_ID", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"}
    assert need <= set(step["env"])
    for name in need:
        assert step["env"][name] == "${{ secrets.%s }}" % name


def test_workflow_saves_stats_even_if_the_summary_failed():
    wf = _workflow()
    save = wf["jobs"]["report"]["steps"][-1]
    assert "always()" in str(save.get("if", ""))
    assert "comments.json" in save["run"] and "stickman/stats" in save["run"]
