import datetime as dt

from stickman.publish import next_publish_at
from vixo import youtube

NOW = dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc)


def test_future_time_is_kept():
    assert next_publish_at("2026-12-22T20:00:00Z", NOW) == "2026-12-22T20:00:00Z"


def test_past_time_moves_to_next_day():
    assert next_publish_at("2026-12-22T08:00:00Z", NOW) == "2026-12-23T08:00:00Z"


def test_empty_means_publish_now():
    assert next_publish_at("", NOW) == ""
    assert youtube.build_metadata("t", "d", [])["status"]["privacyStatus"] == "public"


def test_scheduled_video_is_private_with_publish_at():
    status = youtube.build_metadata("t", "d", [], publish_at="2026-12-22T20:00:00Z")["status"]
    assert status["privacyStatus"] == "private"
    assert status["publishAt"] == "2026-12-22T20:00:00Z"
