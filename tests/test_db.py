import sqlite3

import pytest

from vixo import db


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(tmp_path / "nested" / "dir" / "vixo.db")
    db.init_db(connection)
    yield connection
    connection.close()


def count(conn, table):
    return conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0]


def test_connect_creates_missing_parent_directories(tmp_path):
    target = tmp_path / "a" / "b" / "vixo.db"
    c = db.connect(target)
    db.init_db(c)
    c.close()
    assert target.exists()


def test_init_db_is_idempotent_and_keeps_data(conn):
    """Ловит: повторный init-db, который стирает или дублирует данные."""
    db.add_topic(conn, "Загадка Дятлова")
    assert db.init_db(conn) == 1
    assert db.init_db(conn) == 1
    assert count(conn, "topics") == 1


def test_duplicate_topic_returns_existing_id_even_with_extra_spaces(conn):
    """Ловит: повторную публикацию одной и той же темы."""
    first = db.add_topic(conn, "Загадка Дятлова")
    second = db.add_topic(conn, "  Загадка Дятлова ")
    assert first == second
    assert count(conn, "topics") == 1


def test_empty_topic_title_is_rejected(conn):
    with pytest.raises(ValueError):
        db.add_topic(conn, "   ")


def test_video_requires_an_existing_topic(conn):
    """Ловит: выключенные внешние ключи - ролики-сироты без темы."""
    with pytest.raises(sqlite3.IntegrityError):
        db.create_video(conn, 999)


def test_set_video_status_updates_status_and_fields(conn):
    topic = db.add_topic(conn, "Тема")
    video = db.create_video(conn, topic)
    assert db.get_video(conn, video)["status"] == "new"
    db.set_video_status(conn, video, "rendered", video_path="data/output/1.mp4")
    row = db.get_video(conn, video)
    assert row["status"] == "rendered"
    assert row["video_path"] == "data/output/1.mp4"


def test_invalid_status_is_rejected_and_row_is_untouched(conn):
    topic = db.add_topic(conn, "Тема")
    video = db.create_video(conn, topic)
    with pytest.raises(ValueError):
        db.set_video_status(conn, video, "published-ish")
    assert db.get_video(conn, video)["status"] == "new"


def test_unknown_field_is_rejected_and_status_is_not_half_applied(conn):
    """Ловит: произвольные имена колонок и частично применённое обновление."""
    topic = db.add_topic(conn, "Тема")
    video = db.create_video(conn, topic)
    with pytest.raises(ValueError):
        db.set_video_status(conn, video, "rendered", nonexistent="x")
    assert db.get_video(conn, video)["status"] == "new"


def test_unknown_video_id_raises_key_error(conn):
    with pytest.raises(KeyError):
        db.set_video_status(conn, 12345, "rendered")


def test_counts_group_videos_and_topics_by_status(conn):
    t1 = db.add_topic(conn, "Тема 1")
    t2 = db.add_topic(conn, "Тема 2")
    v1 = db.create_video(conn, t1)
    db.create_video(conn, t2)
    db.set_video_status(conn, v1, "rendered")
    counts = db.counts(conn)
    assert counts["videos"] == {"new": 1, "rendered": 1}
    assert counts["topics"] == {"new": 2}


def test_asset_license_must_be_recorded(conn):
    """Ловит: материалы без записи о лицензии - юридический риск для монетизации."""
    topic = db.add_topic(conn, "Тема")
    video = db.create_video(conn, topic)
    with pytest.raises(ValueError):
        db.add_asset_license(conn, video, "footage", "clip.mp4", "pexels", "  ")
    db.add_asset_license(conn, video, "footage", "clip.mp4", "pexels", "Pexels License")
    rows = db.list_asset_licenses(conn, video)
    assert [(r["name"], r["license"]) for r in rows] == [("clip.mp4", "Pexels License")]


def test_log_run_records_failure_message(conn):
    db.log_run(conn, "tts", False, "boom")
    last = db.recent_runs(conn, limit=1)[0]
    assert last["stage"] == "tts"
    assert last["ok"] == 0
    assert last["message"] == "boom"
