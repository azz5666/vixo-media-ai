"""Instagram Reels: публикация файлом, запасной путь по ссылке, безопасные ошибки, подпись, журнал, сводка."""
import datetime as dt
import json
import urllib.parse

import pytest

from vixo import instagram

TOKEN = "IGAAtest-secret-token-value"
ENV = {"INSTAGRAM_ACCESS_TOKEN": TOKEN}


class FakeIG:
    def __init__(self, rupload_status=200, statuses=("IN_PROGRESS", "FINISHED")):
        self.calls = []
        self.rupload_status = rupload_status
        self.statuses = list(statuses)

    def __call__(self, method, url, headers, data=None):
        self.calls.append((method, url, headers, data))
        if url.startswith("https://rupload.facebook.com/"):
            assert headers["Authorization"] == "OAuth " + TOKEN and headers["offset"] == "0"
            assert headers["file_size"] == str(len(data))
            if self.rupload_status != 200:
                return self.rupload_status, {}, json.dumps({"debug_info": {"message": "upload failed"}}).encode()
            return 200, {}, b'{"success": true}'
        path = urllib.parse.urlparse(url).path
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query or (data or b"").decode()))
        assert q.get("access_token") == TOKEN
        if path == "/me":
            return 200, {}, b'{"user_id": "1784", "username": "tinystick"}'
        if path == "/1784/media":
            assert q["media_type"] == "REELS" and "#Shorts" not in q["caption"]
            cid = "C1" if q.get("upload_type") == "resumable" else "C2"
            if cid == "C2":
                assert q["video_url"] == "https://example.org/v.mp4"
            return 200, {}, json.dumps({"id": cid}).encode()
        if path in ("/C1", "/C2"):
            return 200, {}, json.dumps({"status_code": self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]}).encode()
        if path == "/1784/media_publish":
            return 200, {}, json.dumps({"id": "M9", "_used": q["creation_id"]}).encode()
        if path == "/M9":
            return 200, {}, b'{"permalink": "https://www.instagram.com/reel/abc/"}'
        raise AssertionError(url)


def test_publish_reel_by_file_upload(tmp_path):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 123)
    http = FakeIG()
    res = instagram.publish(ENV, video, "Hello #reels", http=http, sleep=lambda s: None)
    assert res == {"id": "M9", "url": "https://www.instagram.com/reel/abc/", "username": "tinystick", "method": "файлом"}
    assert any(u.startswith("https://rupload.facebook.com/ig-api-upload/") and u.endswith("/C1") for _, u, _, _ in http.calls)


def test_falls_back_to_video_url_when_file_upload_fails(tmp_path):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    asked = []
    res = instagram.publish(ENV, video, "x", video_url=lambda: asked.append(1) or "https://example.org/v.mp4",
                            http=FakeIG(rupload_status=400), sleep=lambda s: None)
    assert asked == [1] and res["method"] == "по ссылке"


def test_errors_never_contain_the_token(tmp_path):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0")

    def http(method, url, headers, data=None):
        return 400, {}, json.dumps({"error": {"message": "Invalid OAuth access token", "code": 190}}).encode()
    with pytest.raises(instagram.InstagramError) as exc:
        instagram.publish(ENV, video, "x", http=http, sleep=lambda s: None)
    assert TOKEN not in str(exc.value) and "истёк" in str(exc.value)


def test_processing_error_is_reported(tmp_path):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0")
    with pytest.raises(instagram.InstagramError, match="не принял"):
        instagram.publish(ENV, video, "x", http=FakeIG(statuses=("ERROR",)), sleep=lambda s: None)


def test_caption_drops_shorts_tag_and_limits_hashtags():
    cap = instagram.caption_for("Five more minutes… #Shorts", "Line one.\n\n" + " ".join("#t%d" % i for i in range(40)) + " #shorts")
    assert "#Shorts" not in cap and "#shorts" not in cap and cap.startswith("Five more minutes…")
    assert sum(w.startswith("#") for w in cap.split()) == 30
    assert "#reels" in instagram.caption_for("A", "B")


def test_refresh_returns_new_token():
    def http(method, url, headers, data=None):
        assert "grant_type=ig_refresh_token" in url
        return 200, {}, b'{"access_token": "NEW", "expires_in": 5184000}'
    assert instagram.refresh(TOKEN, http) == ("NEW", 5184000)


def test_publish_run_posts_to_instagram_and_records_it(tmp_path):
    pytest.importorskip("PIL")
    from stickman import build, publish
    from pathlib import Path
    slug = sorted(p.parent.name for p in Path(build.EPISODES).glob("*/episode.json"))[0]
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    sent = []

    def tg(url, payload=None, files=None):
        sent.append((url.rsplit("/", 1)[-1], payload))
        return {"ok": True, "result": {}}
    env = dict(ENV, TELEGRAM_BOT_TOKEN="123456789:AAH_fake-token-for-tests_0123456789abc", TELEGRAM_CHAT_ID="42")
    pub = tmp_path / "pub"
    assert publish.run(slug, video, env=env, tg_http=tg, published_dir=pub, ig_http=FakeIG(),
                       ig_sleep=lambda s: None, platforms=("instagram",)) == 0
    rec = json.loads((pub / ("%s.json" % slug)).read_text())
    assert rec["instagram_id"] == "M9" and rec["instagram_url"].startswith("https://www.instagram.com/reel/")
    assert sent[0][0] == "sendMessage" and "Instagram: https://www.instagram.com/reel/abc/" in sent[0][1]["text"]
    # второй запуск ничего не публикует повторно
    assert publish.run(slug, video, env=env, tg_http=tg, published_dir=pub, ig_http=lambda *a, **k: 1 / 0,
                       platforms=("instagram",)) == 0


def test_report_shows_instagram_numbers():
    from stickman import report
    now = dt.datetime(2026, 12, 16, 4, 13, tzinfo=dt.timezone.utc)
    pub = [{"slug": "a", "title": "Alpha", "youtube_id": "y1", "instagram_id": "M9", "published_at": "2026-12-14T00:00:00Z"}]
    text = report.build(pub, {}, {}, {"instagram": {"M9": {"likes": 2, "comments": 0, "views": 100}}}, now,
                        ig_stats={"M9": {"likes": 5, "comments": 1, "views": 340, "url": ""}})
    assert "Instagram Reels:" in text and "👁 340 (+240)" in text and "👍 5 (+3)" in text
