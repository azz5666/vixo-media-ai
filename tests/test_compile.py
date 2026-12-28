import datetime as dt
import json

from stickman import compile as comp


def test_chapters_start_at_zero():
    assert comp.chapters(["A", "B"], [12, 15]) == "0:00 A\n0:12 B"


def test_pick_recent_published_only(tmp_path):
    now = dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc)
    for slug, at, yid in (("find_the_dog", "2026-12-26T13:29:48Z", "x"), ("big_box", "2026-12-10T00:00:00Z", "y"),
                          ("the_box", "2026-12-24T18:30:00Z", "")):
        (tmp_path / (slug + ".json")).write_text(json.dumps({"slug": slug, "title": slug + " #Shorts",
                                                             "published_at": at, "youtube_id": yid}))
    got = comp.pick(7, now, published=tmp_path)
    assert [g["slug"] for g in got] == ["find_the_dog"]
    assert got[0]["title"] == "find_the_dog"


def test_blocky_episodes_excluded():
    assert comp.is_stickman("the_box")
    assert not comp.is_stickman("lava_blocks")
    assert not comp.is_stickman("block_wifi_boss")
