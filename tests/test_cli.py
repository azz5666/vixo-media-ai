import json
import sqlite3

from vixo import db
from vixo.cli import main


def make_config(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    return cfg


def test_init_db_creates_the_database_next_to_the_config(tmp_path, capsys):
    cfg = make_config(tmp_path)
    assert main(["--config", str(cfg), "init-db"]) == 0
    db_file = tmp_path / "data" / "vixo.db"
    assert db_file.exists()
    tables = {r[0] for r in sqlite3.connect(str(db_file)).execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"topics", "videos", "asset_licenses", "runs"} <= tables


def test_invalid_config_exits_with_code_2_and_explains(tmp_path, capsys):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("video:\n  max_second: 50\n", encoding="utf-8")
    assert main(["--config", str(cfg), "init-db"]) == 2
    assert "max_second" in capsys.readouterr().err


def test_status_before_init_tells_to_run_init_db(tmp_path, capsys):
    cfg = make_config(tmp_path)
    assert main(["--config", str(cfg), "status"]) == 0
    assert "init-db" in capsys.readouterr().out


def test_status_lists_video_counts_by_status(tmp_path, capsys):
    cfg = make_config(tmp_path)
    main(["--config", str(cfg), "init-db"])
    conn = db.connect(tmp_path / "data" / "vixo.db")
    topic = db.add_topic(conn, "Тема")
    video = db.create_video(conn, topic)
    db.set_video_status(conn, video, "rendered")
    conn.close()
    capsys.readouterr()
    assert main(["--config", str(cfg), "status"]) == 0
    assert "rendered: 1" in capsys.readouterr().out


def test_doctor_json_is_valid_and_exit_code_matches_its_checks(tmp_path, capsys):
    """Работает на реальной машине без подмен: doctor не должен падать, даже если нет ffmpeg или Ollama."""
    cfg = make_config(tmp_path)
    code = main(["--config", str(cfg), "doctor", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert {"system", "checks", "recommended_model"} <= set(payload)
    any_fail = any(c["status"] == "fail" for c in payload["checks"])
    assert code == (1 if any_fail else 0)


def test_doctor_works_without_any_config_file(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code = main(["doctor", "--json"])
    assert code in (0, 1)
    assert "checks" in json.loads(capsys.readouterr().out)


def test_telegram_hello_without_token_explains_what_is_missing(monkeypatch, capsys):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert main(["telegram-hello"]) == 1
    assert "TELEGRAM_BOT_TOKEN" in capsys.readouterr().err


def test_telegram_hello_does_not_print_the_chat_id(monkeypatch, capsys):
    """Ловит: chat id в журнале публичного репозитория."""
    from vixo import telegram

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.setattr(telegram, "hello", lambda token: 987654321)
    assert main(["telegram-hello"]) == 0
    out = capsys.readouterr()
    assert "987654321" not in out.out + out.err


def test_in_github_actions_the_error_becomes_a_visible_annotation(monkeypatch, capsys):
    """Ловит: причина сбоя спрятана в журнале, а на телефоне видно только красный крестик."""
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert main(["telegram-hello"]) == 1
    assert "::error title=Telegram::" in capsys.readouterr().out


def test_outside_github_actions_there_is_no_annotation(monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert main(["telegram-hello"]) == 1
    assert "::error" not in capsys.readouterr().out
