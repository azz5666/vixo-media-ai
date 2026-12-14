import datetime as dt
import json

from stickman import report
from vixo import youtube

NOW = dt.datetime(2026, 12, 16, 4, 13, tzinfo=dt.timezone.utc)
ENV = {"YOUTUBE_API_KEY": "AIza-test-key", "TELEGRAM_BOT_TOKEN": "123456789:AAH_fake-token-for-tests_0123456789abc",
       "TELEGRAM_CHAT_ID": "42"}


def _pub(tmp, slug, vid, when):
    d = tmp / "pub"; d.mkdir(exist_ok=True)
    (d / ("%s.json" % slug)).write_text(json.dumps({"slug": slug, "title": slug.title(), "youtube_id": vid,
                                                    "url": "https://youtube.com/shorts/" + vid, "channel_id": "",
                                                    "published_at": when}))


def fake_api(method, url, headers, data=None):
    assert method == "GET" and "key=AIza-test-key" in url
    if "/videos?" in url:
        return 200, {}, json.dumps({"items": [
            {"id": "a1", "snippet": {"title": "Alpha", "channelId": "UC1"}, "status": {"privacyStatus": "public"},
             "statistics": {"viewCount": "120", "likeCount": "7", "commentCount": "1"}},
            {"id": "b2", "snippet": {"title": "Beta", "channelId": "UC1"}, "status": {"privacyStatus": "public"},
             "statistics": {"viewCount": "900", "likeCount": "40", "commentCount": "3"}}]}).encode()
    return 200, {}, json.dumps({"items": [{"snippet": {"title": "Tiny Stick"},
                                           "statistics": {"subscriberCount": "15", "viewCount": "1020"}}]}).encode()


class Tg:
    def __init__(self):
        self.texts = []

    def __call__(self, url, payload=None, files=None):
        self.texts.append(payload["text"])
        return {"ok": True, "result": {}}


def test_report_counts_new_videos_and_growth(tmp_path):
    _pub(tmp_path, "alpha", "a1", "2026-12-14T10:00:00Z")
    _pub(tmp_path, "beta", "b2", "2026-12-15T18:00:00Z")
    stats = tmp_path / "stats"; stats.mkdir()
    (stats / "latest.json").write_text(json.dumps({"channel": {"subscribers": 10, "views": 800},
                                                  "videos": {"b2": {"views": 700, "likes": 40, "comments": 1}}}))
    tg = Tg()
    assert report.run(env=ENV, http=fake_api, tg_http=tg, published_dir=tmp_path / "pub", stats_dir=stats, now=NOW) == 0
    text = tg.texts[0]
    assert "Новых роликов: 1 из 2" in text and "Beta" in text
    assert "Подписчики: 15 (+5)" in text
    assert text.index("Beta") < text.index("Alpha")  # сортировка по просмотрам
    assert "👁 900 (+200)" in text
    snap = json.loads((stats / "latest.json").read_text())
    assert snap["videos"]["b2"]["views"] == 900 and snap["videos"]["b2"]["slug"] == "beta"
    assert (stats / "2026-12-16.json").exists()


def test_report_without_key_still_reports_releases(tmp_path):
    _pub(tmp_path, "alpha", "a1", "2026-12-15T10:00:00Z")
    tg = Tg()
    env = dict(ENV); env.pop("YOUTUBE_API_KEY")
    assert report.run(env=env, tg_http=tg, published_dir=tmp_path / "pub", stats_dir=tmp_path / "s", now=NOW) == 0
    assert "YOUTUBE_API_KEY" in tg.texts[0] and "1 из 2" in tg.texts[0]
    assert not (tmp_path / "s").exists()


def test_api_errors_do_not_leak_key(tmp_path):
    _pub(tmp_path, "alpha", "a1", "2026-12-15T10:00:00Z")

    def bad(method, url, headers, data=None):
        return 403, {}, b'{"error": {"message": "API key not valid"}}'
    tg = Tg()
    report.run(env=ENV, http=bad, tg_http=tg, published_dir=tmp_path / "pub", stats_dir=tmp_path / "s", now=NOW)
    assert "AIza-test-key" not in tg.texts[0] and "Статистика недоступна" in tg.texts[0]
