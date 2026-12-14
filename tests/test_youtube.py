import json

import pytest

from vixo import youtube
from vixo.youtube import YouTubeError

ENV = {"YOUTUBE_CLIENT_ID": "cid.apps.googleusercontent.com", "YOUTUBE_CLIENT_SECRET": "GOCSPX-secret-for-tests",
       "YOUTUBE_REFRESH_TOKEN": "1//refresh-token-for-tests"}


class FakeHttp:
    def __init__(self, token_status=200, start_status=200, put_status=200, privacy="public"):
        self.calls = []
        self.token_status, self.start_status, self.put_status, self.privacy = token_status, start_status, put_status, privacy

    def __call__(self, method, url, headers, data=None):
        self.calls.append((method, url, headers, data))
        if url == youtube.TOKEN_URL:
            if self.token_status != 200:
                return self.token_status, {}, b'{"error": "invalid_grant", "error_description": "Token has been expired or revoked."}'
            return 200, {}, b'{"access_token": "ya29.access"}'
        if method == "POST":
            return self.start_status, {"location": "https://upload.example/session-1"} if self.start_status == 200 else {}, b'{}'
        return self.put_status, {}, json.dumps({"id": "abc123", "status": {"privacyStatus": self.privacy}}).encode()


@pytest.fixture
def video(tmp_path):
    p = tmp_path / "v.mp4"
    p.write_bytes(b"\x00" * 1000)
    return p


def test_configured_needs_all_three_secrets():
    assert youtube.configured(ENV)
    for key in ENV:
        env = dict(ENV); env[key] = "  "
        assert not youtube.configured(env)


def test_publish_runs_token_then_resumable_upload(video):
    http = FakeHttp()
    res = youtube.publish(ENV, video, "Title #Shorts", "Desc", ["a", "b"], http=http)
    assert {k: res[k] for k in ("id", "url", "privacy")} == {
        "id": "abc123", "url": "https://youtube.com/shorts/abc123", "privacy": "public"}
    methods = [c[0] for c in http.calls]
    assert methods == ["POST", "POST", "PUT"]
    meta = json.loads(http.calls[1][3])
    assert meta["status"]["privacyStatus"] == "public"
    assert meta["status"]["selfDeclaredMadeForKids"] is False
    assert http.calls[1][2]["X-Upload-Content-Length"] == "1000"
    assert http.calls[2][1] == "https://upload.example/session-1"


def test_private_result_is_reported(video):
    res = youtube.publish(ENV, video, "T", "D", [], http=FakeHttp(privacy="private"))
    assert res["privacy"] == "private"


def test_expired_refresh_token_explains_testing_mode(video):
    with pytest.raises(YouTubeError, match="In production"):
        youtube.publish(ENV, video, "T", "D", [], http=FakeHttp(token_status=400))


def test_errors_never_contain_secrets(video):
    for http in (FakeHttp(token_status=400), FakeHttp(start_status=403), FakeHttp(put_status=500)):
        with pytest.raises(YouTubeError) as info:
            youtube.publish(ENV, video, "T", "D", [], http=http)
        text = str(info.value)
        for secret in list(ENV.values()) + ["ya29.access"]:
            assert secret not in text


def test_metadata_is_cleaned_and_limited():
    meta = youtube.build_metadata("  a <b>  " + "x" * 200, "<desc>", ["ok", "<bad>"] + ["t" * 40] * 20)
    assert len(meta["snippet"]["title"]) == youtube.MAX_TITLE
    assert "<" not in meta["snippet"]["title"] and "<" not in meta["snippet"]["description"]
    assert sum(len(t) + 1 for t in meta["snippet"]["tags"]) <= youtube.MAX_TAGS_CHARS
    with pytest.raises(ValueError):
        youtube.build_metadata("   ", "", [])
