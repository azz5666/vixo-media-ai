"""TikTok: черновик во «Входящие», прямая публикация, смена refresh token, безопасные ошибки, подключение."""
import json
from pathlib import Path

import pytest

from vixo import tiktok

ENV = {"TIKTOK_CLIENT_KEY": "ck-test", "TIKTOK_CLIENT_SECRET": "cs-secret-value",
       "TIKTOK_REFRESH_TOKEN": "rft.old-secret"}


class FakeTT:
    def __init__(self, new_refresh="rft.old-secret", options=("SELF_ONLY",), final="SEND_TO_USER_INBOX",
                 init_error=None):
        self.calls = []
        self.new_refresh, self.options, self.final, self.init_error = new_refresh, list(options), final, init_error
        self.polls = 0

    def __call__(self, method, url, headers, data=None):
        self.calls.append((method, url, headers, data))
        if url.endswith("/oauth/token/"):
            assert b"grant_type=refresh_token" in data and b"cs-secret-value" in data
            return 200, {}, json.dumps({"access_token": "act.1", "expires_in": 86400, "open_id": "o1",
                                        "refresh_token": self.new_refresh, "scope": "video.upload"}).encode()
        if method == "PUT":
            assert url == "https://upload.example/abc" and headers["Content-Range"] == "bytes 0-9/10"
            return 201, {}, b""
        assert headers["Authorization"] == "Bearer act.1"
        body = json.loads(data or b"{}")
        if url.endswith("/creator_info/query/"):
            return 200, {}, json.dumps({"data": {"privacy_level_options": self.options}, "error": {"code": "ok"}}).encode()
        if url.endswith("/video/init/"):
            if self.init_error:
                return 403, {}, json.dumps({"error": {"code": self.init_error, "message": "nope", "log_id": "x"}}).encode()
            assert body["source_info"] == {"source": "FILE_UPLOAD", "video_size": 10, "chunk_size": 10, "total_chunk_count": 1}
            if "/inbox/" not in url:
                assert body["post_info"]["privacy_level"] in self.options
            return 200, {}, json.dumps({"data": {"publish_id": "p1", "upload_url": "https://upload.example/abc"},
                                        "error": {"code": "ok"}}).encode()
        if url.endswith("/status/fetch/"):
            self.polls += 1
            st = "PROCESSING_UPLOAD" if self.polls == 1 else self.final
            return 200, {}, json.dumps({"data": {"status": st}, "error": {"code": "ok"}}).encode()
        raise AssertionError(url)


def _video(tmp_path):
    v = tmp_path / "v.mp4"
    v.write_bytes(b"0" * 10)
    return v


def test_draft_goes_to_inbox(tmp_path):
    http = FakeTT()
    res = tiktok.upload(ENV, _video(tmp_path), "caption", http=http, sleep=lambda s: None)
    assert res["mode"] == "draft" and res["status"] == "SEND_TO_USER_INBOX" and res["refresh_token"] == ""
    assert any(u.endswith("/post/publish/inbox/video/init/") for _, u, _, _ in http.calls)


def test_direct_post_uses_allowed_privacy_and_reports_new_refresh_token(tmp_path):
    env = dict(ENV, TIKTOK_MODE="direct", TIKTOK_PRIVACY="PUBLIC_TO_EVERYONE")
    res = tiktok.upload(env, _video(tmp_path), "caption", http=FakeTT(new_refresh="rft.new", final="PUBLISH_COMPLETE"),
                        sleep=lambda s: None)
    assert res["privacy"] == "SELF_ONLY" and res["status"] == "PUBLISH_COMPLETE" and res["refresh_token"] == "rft.new"


def test_errors_explain_and_hide_secrets(tmp_path):
    with pytest.raises(tiktok.TikTokError) as exc:
        tiktok.upload(ENV, _video(tmp_path), "c", http=FakeTT(init_error="spam_risk_too_many_pending_share"),
                      sleep=lambda s: None)
    text = str(exc.value)
    assert "черновиков" in text and "act.1" not in text and "rft.old-secret" not in text and "cs-secret" not in text


def test_bad_refresh_token_is_explained():
    def http(method, url, headers, data=None):
        return 400, {}, json.dumps({"error": "invalid_grant", "error_description": "Refresh token is invalid"}).encode()
    with pytest.raises(tiktok.TikTokError, match="переподключите"):
        tiktok.refresh(ENV, http)


def test_authorize_url_has_scopes_and_redirect():
    url = tiktok.authorize_url("ck", "https://azz5666.github.io/vixo-media-ai/tiktok/")
    assert url.startswith("https://www.tiktok.com/v2/auth/authorize/?") and "video.upload" in url
    assert "redirect_uri=https%3A%2F%2Fazz5666.github.io%2Fvixo-media-ai%2Ftiktok%2F" in url


def test_connect_saves_refresh_token_and_deletes_code(monkeypatch):
    from stickman import secrets, tiktok_connect
    saved, deleted = {}, []
    monkeypatch.setattr(secrets, "can_write", lambda env=None: True)
    monkeypatch.setattr(secrets, "set_secret", lambda n, v, env=None: saved.update({n: v}) or True)
    monkeypatch.setattr(secrets, "delete_secret", lambda n, env=None: deleted.append(n) or True)

    def http(method, url, headers, data=None):
        assert b"grant_type=authorization_code" in data and b"code=abc%2A1" in data
        return 200, {}, json.dumps({"access_token": "a", "refresh_token": "rft.fresh", "scope": "video.upload"}).encode()
    env = dict(ENV, TIKTOK_AUTH_CODE="abc%2A1")
    assert tiktok_connect.main(env, http) == 0
    assert saved == {"TIKTOK_REFRESH_TOKEN": "rft.fresh"} and deleted == ["TIKTOK_AUTH_CODE"]


def test_publish_run_sends_draft_and_records_it(tmp_path):
    pytest.importorskip("PIL")
    from stickman import build, publish
    slug = sorted(p.parent.name for p in Path(build.EPISODES).glob("*/episode.json"))[0]
    sent = []

    def tg(url, payload=None, files=None):
        sent.append(payload)
        return {"ok": True, "result": {}}
    env = dict(ENV, TELEGRAM_BOT_TOKEN="123456789:AAH_fake-token-for-tests_0123456789abc", TELEGRAM_CHAT_ID="42")
    pub = tmp_path / "pub"
    assert publish.run(slug, _video(tmp_path), env=env, tg_http=tg, published_dir=pub, tt_http=FakeTT(),
                       tt_sleep=lambda s: None, platforms=("tiktok",)) == 0
    rec = json.loads((pub / ("%s.json" % slug)).read_text())
    assert rec["tiktok_publish_id"] == "p1" and rec["tiktok_mode"] == "draft"
    text = sent[0]["text"]
    assert "черновик" in text and "#fyp" in text
    assert "#Shorts" not in text.split("Подпись для TikTok:")[1]
