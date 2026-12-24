import json
import urllib.parse

import pytest

from company import board, growth, settings
from stickman import analytics
from vixo import yt_analytics
from vixo.youtube import YouTubeError

ENV = {"YOUTUBE_CLIENT_ID": "cid.apps.googleusercontent.com", "YOUTUBE_CLIENT_SECRET": "GOCSPX-secret-for-tests",
       "YOUTUBE_REFRESH_TOKEN": "1//refresh-token-for-tests"}

SUMMARY_COLS = ["views", "estimatedMinutesWatched", "averageViewDuration", "averageViewPercentage", "subscribersGained"]


def _report(cols, rows):
    return json.dumps({"columnHeaders": [{"name": c} for c in cols], "rows": rows}).encode()


class FakeHttp:
    """Отвечает на обновление токена и на отчёты Analytics; запоминает запросы."""

    def __init__(self, fail_for=(), token_status=200, retention_len=4):
        self.calls, self.fail_for, self.token_status, self.retention_len = [], set(fail_for), token_status, retention_len

    def __call__(self, method, url, headers, data=None):
        self.calls.append((method, url, headers, data))
        if "oauth2.googleapis.com" in url:
            if self.token_status != 200:
                return self.token_status, {}, b'{"error": "invalid_grant"}'
            return 200, {}, b'{"access_token": "ya29.access"}'
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        vid = q["filters"][0].split("==")[1]
        if vid in self.fail_for:
            return 403, {}, b'{"error": {"message": "Forbidden", "errors": [{"reason": "forbidden"}]}}'
        if "dimensions" in q:
            n = self.retention_len
            return 200, {}, _report(["elapsedVideoTimeRatio", "audienceWatchRatio"],
                                    [[round((i + 1) / n, 2), 1.2 - i * 0.3] for i in range(n)])
        return 200, {}, _report(SUMMARY_COLS, [[1500, 42.5, 9.6, 88.4, 3]])


def test_summary_sends_bearer_token_channel_and_video_filter():
    http = FakeHttp()
    row = yt_analytics.video_summary("ya29.t", "vid1", "2026-12-14", "2026-12-24", http)
    assert row == {"views": 1500, "estimatedMinutesWatched": 42.5, "averageViewDuration": 9.6,
                   "averageViewPercentage": 88.4, "subscribersGained": 3}
    method, url, headers, _ = http.calls[0]
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    assert method == "GET" and headers["Authorization"] == "Bearer ya29.t"
    assert q["ids"] == ["channel==MINE"] and q["filters"] == ["video==vid1"]
    assert q["startDate"] == ["2026-12-14"] and q["endDate"] == ["2026-12-24"]
    assert set(q["metrics"][0].split(",")) == set(SUMMARY_COLS)


def test_retention_returns_watch_ratio_by_elapsed_time_in_order():
    http = FakeHttp(retention_len=4)
    curve = yt_analytics.retention("ya29.t", "vid1", "2026-12-14", "2026-12-24", http)
    assert [round(x, 2) for x in curve] == [1.2, 0.9, 0.6, 0.3]
    q = urllib.parse.parse_qs(urllib.parse.urlparse(http.calls[0][1]).query)
    assert q["dimensions"] == ["elapsedVideoTimeRatio"] and q["sort"] == ["elapsedVideoTimeRatio"]


def test_summary_without_rows_is_empty_dict():
    def http(method, url, headers, data=None):
        return 200, {}, _report(SUMMARY_COLS, [])
    assert yt_analytics.video_summary("t", "v", "2026-12-14", "2026-12-24", http) == {}


def test_api_error_has_status_and_reason_but_no_token():
    http = FakeHttp(fail_for={"bad"})
    with pytest.raises(YouTubeError) as err:
        yt_analytics.video_summary("ya29.secret-token", "bad", "2026-12-14", "2026-12-24", http)
    text = str(err.value)
    assert "403" in text and "Forbidden" in text and "ya29.secret-token" not in text


def _stats(*ids):
    return {"taken_at": "2026-12-24T05:00:00Z", "videos": {
        i: {"slug": "s_" + i, "published_at": "2026-12-20T10:00:00Z", "views": 1000, "privacy": "public"} for i in ids}}


def test_collect_writes_summary_and_retention_per_video(tmp_path):
    stats = tmp_path / "latest.json"
    stats.write_text(json.dumps(_stats("a", "b")), encoding="utf-8")
    out = tmp_path / "analytics.json"
    res = analytics.collect(ENV, stats, out, today="2026-12-24", http=FakeHttp())
    data = json.loads(out.read_text(encoding="utf-8"))
    assert res["ok"] == 2 and res["failed"] == 0
    assert data["taken_at"] and set(data["videos"]) == {"a", "b"}
    a = data["videos"]["a"]
    assert a["slug"] == "s_a" and a["avg_view_pct"] == 88.4 and a["avg_view_s"] == 9.6
    assert a["subs_gained"] == 3 and a["views"] == 1500 and len(a["retention"]) == 4


def test_collect_uses_publish_day_as_start_date(tmp_path):
    stats = tmp_path / "latest.json"
    stats.write_text(json.dumps(_stats("a")), encoding="utf-8")
    http = FakeHttp()
    analytics.collect(ENV, stats, tmp_path / "o.json", today="2026-12-24", http=http)
    q = urllib.parse.parse_qs(urllib.parse.urlparse(http.calls[1][1]).query)
    assert q["startDate"] == ["2026-12-20"] and q["endDate"] == ["2026-12-24"]


def test_collect_survives_one_failing_video(tmp_path):
    stats = tmp_path / "latest.json"
    stats.write_text(json.dumps(_stats("ok", "bad")), encoding="utf-8")
    out = tmp_path / "analytics.json"
    res = analytics.collect(ENV, stats, out, today="2026-12-24", http=FakeHttp(fail_for={"bad"}))
    data = json.loads(out.read_text(encoding="utf-8"))
    assert res["ok"] == 1 and res["failed"] == 1
    assert set(data["videos"]) == {"ok"} and "bad" in data["errors"] and "403" in data["errors"]["bad"]


def test_collect_token_failure_raises_without_writing(tmp_path):
    stats = tmp_path / "latest.json"
    stats.write_text(json.dumps(_stats("a")), encoding="utf-8")
    out = tmp_path / "analytics.json"
    with pytest.raises(YouTubeError):
        analytics.collect(ENV, stats, out, today="2026-12-24", http=FakeHttp(token_status=400))
    assert not out.exists()


def test_collect_skips_private_and_unpublished_videos(tmp_path):
    s = _stats("a", "priv")
    s["videos"]["priv"]["privacy"] = "private"
    stats = tmp_path / "latest.json"
    stats.write_text(json.dumps(s), encoding="utf-8")
    http = FakeHttp()
    res = analytics.collect(ENV, stats, tmp_path / "o.json", today="2026-12-24", http=http)
    assert res["ok"] == 1 and not any("video==priv" in c[1] for c in http.calls)


def test_main_without_secrets_exits_with_clear_message(tmp_path, monkeypatch, capsys):
    for k in ENV:
        monkeypatch.delenv(k, raising=False)
    assert analytics.main(["--stats", str(tmp_path / "x.json"), "--out", str(tmp_path / "o.json")]) == 1
    assert "YOUTUBE_REFRESH_TOKEN" in capsys.readouterr().out


def test_retention_summary_reads_checkpoints_and_rewatch():
    curve = [1.0 - i * 0.005 for i in range(100)]          # 100 точек: 1.0 → 0.505
    summary = growth.retention_summary({"videos": {
        "a": {"slug": "s_a", "avg_view_pct": 88.4, "avg_view_s": 9.6, "subs_gained": 3, "views": 1500,
              "retention": curve},
        "b": {"slug": "s_b", "avg_view_pct": 120.0, "avg_view_s": 12.0, "subs_gained": 0, "views": 900,
              "retention": [1.3] * 100}}})
    a = summary["s_a"]
    assert a["avg_view_pct"] == 88.4 and a["subs_per_1000_views"] == 2.0
    assert a["at"] == {"10%": 0.955, "25%": 0.88, "50%": 0.755, "75%": 0.63, "100%": 0.505}
    assert summary["s_b"]["rewatch"] is True and summary["s_a"]["rewatch"] is False


def test_retention_summary_tolerates_short_or_missing_curve():
    s = growth.retention_summary({"videos": {"a": {"slug": "x", "avg_view_pct": 50.0, "views": 0, "retention": []}}})
    assert s["x"]["at"] == {} and s["x"]["subs_per_1000_views"] is None
    assert growth.retention_summary({}) == {}


def test_pack_adds_retention_to_growth_when_analytics_snapshot_exists(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    (root / "stickman" / "stats").mkdir(parents=True)
    for name in ("STRATEGY.md", "PRODUCER.md"):
        (root / "stickman" / name).write_text("x", encoding="utf-8")
    (root / "stickman" / "stats" / "latest.json").write_text(json.dumps(
        {"taken_at": "2026-12-24T05:00:00Z", "videos": {"a": {"slug": "s_a", "published_at": "2026-12-20T10:00:00Z",
                                                              "views": 1000, "likes": 10, "comments": 0}}}), encoding="utf-8")
    (root / "stickman" / "stats" / "analytics.json").write_text(json.dumps({"taken_at": "T", "videos": {
        "a": {"slug": "s_a", "avg_view_pct": 70.0, "views": 1000, "subs_gained": 1, "retention": [0.9] * 100}}}),
        encoding="utf-8")
    mem = tmp_path / "memory"
    (mem / "log").mkdir(parents=True)
    (mem / "trends").mkdir()
    monkeypatch.setattr(settings, "ROOT", root)
    out = board.pack(tmp_path / "out", mem)
    g = json.loads((out / "growth.json").read_text(encoding="utf-8"))
    assert g["retention"]["s_a"]["avg_view_pct"] == 70.0
    assert "retention" not in growth.analyze({"videos": {}})


def test_pack_without_analytics_has_no_retention_key(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    (root / "stickman" / "stats").mkdir(parents=True)
    for name in ("STRATEGY.md", "PRODUCER.md"):
        (root / "stickman" / name).write_text("x", encoding="utf-8")
    (root / "stickman" / "stats" / "latest.json").write_text(json.dumps({"videos": {}}), encoding="utf-8")
    mem = tmp_path / "memory"
    (mem / "log").mkdir(parents=True)
    (mem / "trends").mkdir()
    monkeypatch.setattr(settings, "ROOT", root)
    out = board.pack(tmp_path / "out", mem)
    assert "retention" not in json.loads((out / "growth.json").read_text(encoding="utf-8"))


# ---------- проверка доступа: python -m stickman.analytics --check ----------

UPLOAD = "https://www.googleapis.com/auth/youtube.upload"
ANALYTICS = "https://www.googleapis.com/auth/yt-analytics.readonly"


class CheckHttp:
    def __init__(self, scope=UPLOAD + " " + ANALYTICS, token_status=200, probe_status=200, views=1234):
        self.calls, self.scope, self.token_status, self.probe_status, self.views = [], scope, token_status, probe_status, views

    def __call__(self, method, url, headers, data=None):
        self.calls.append((method, url, headers, data))
        if "oauth2.googleapis.com" in url:
            if self.token_status != 200:
                return self.token_status, {}, b'{"error": "invalid_grant", "error_description": "Token has been expired or revoked."}'
            return 200, {}, json.dumps({"access_token": "ya29.access", "scope": self.scope, "expires_in": 3599}).encode()
        if self.probe_status != 200:
            return self.probe_status, {}, (b'{"error": {"message": "YouTube Analytics API has not been used in project 1 before '
                                           b'or it is disabled.", "errors": [{"reason": "accessNotConfigured"}]}}')
        return 200, {}, _report(["views"], [[self.views]])


def test_granted_scopes_come_from_token_response():
    scopes = yt_analytics.granted_scopes("cid", "secret", "1//r", CheckHttp(scope=UPLOAD + " " + ANALYTICS))
    assert scopes == {UPLOAD, ANALYTICS}


def test_channel_probe_returns_views_for_whole_channel():
    http = CheckHttp(views=777)
    assert yt_analytics.channel_probe("ya29.t", "2026-12-17", "2026-12-24", http) == 777
    q = urllib.parse.parse_qs(urllib.parse.urlparse(http.calls[0][1]).query)
    assert q["ids"] == ["channel==MINE"] and q["metrics"] == ["views"] and "filters" not in q


def test_check_all_good_reports_both_permissions_and_exit_zero():
    ok, lines = analytics.check(ENV, today="2026-12-24", http=CheckHttp())
    text = "\n".join(lines)
    assert ok and "YOUTUBE_REFRESH_TOKEN" in text and "удержание" in text.lower() and "1234" in text
    assert "ya29" not in text and ENV["YOUTUBE_CLIENT_SECRET"] not in text and ENV["YOUTUBE_REFRESH_TOKEN"] not in text


def test_check_missing_analytics_scope_tells_to_get_token_again():
    ok, lines = analytics.check(ENV, today="2026-12-24", http=CheckHttp(scope=UPLOAD))
    text = "\n".join(lines)
    assert not ok and "yt-analytics.readonly" in text and "заново" in text


def test_check_missing_upload_scope_is_a_failure_too():
    ok, lines = analytics.check(ENV, today="2026-12-24", http=CheckHttp(scope=ANALYTICS))
    assert not ok and "youtube.upload" in "\n".join(lines)


def test_check_api_not_enabled_points_to_google_cloud_library():
    ok, lines = analytics.check(ENV, today="2026-12-24", http=CheckHttp(probe_status=403))
    text = "\n".join(lines)
    assert not ok and "YouTube Analytics API" in text and "Enable" in text


def test_check_revoked_token_explains_invalid_grant():
    ok, lines = analytics.check(ENV, today="2026-12-24", http=CheckHttp(token_status=400))
    text = "\n".join(lines)
    assert not ok and "400" in text and "Refresh token" in text


def test_check_without_secrets_names_them():
    ok, lines = analytics.check({}, today="2026-12-24", http=CheckHttp())
    assert not ok and "YOUTUBE_CLIENT_ID" in "\n".join(lines)


def test_main_check_flag_prints_report_and_returns_exit_code(monkeypatch, capsys):
    for k, v in ENV.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(analytics, "_default_http", lambda: CheckHttp())
    assert analytics.main(["--check"]) == 0
    assert "удержание" in capsys.readouterr().out.lower()
    monkeypatch.setattr(analytics, "_default_http", lambda: CheckHttp(scope=UPLOAD))
    assert analytics.main(["--check"]) == 1


# ---------- подсказки при invalid_client: что именно не так с секретами (значения не раскрываются) ----------

class InvalidClientHttp(CheckHttp):
    def __call__(self, method, url, headers, data=None):
        if "oauth2.googleapis.com" in url:
            self.calls.append((method, url, headers, data))
            return 401, {}, b'{"error": "invalid_client", "error_description": "The OAuth client was not found."}'
        return super().__call__(method, url, headers, data)


def _check_with(env_patch):
    env = dict(ENV, **env_patch)
    ok, lines = analytics.check(env, today="2026-12-24", http=InvalidClientHttp())
    return ok, "\n".join(lines), env


def test_invalid_client_when_client_id_holds_the_secret_says_so_without_leaking_it():
    ok, text, env = _check_with({"YOUTUBE_CLIENT_ID": "GOCSPX-pasted-into-wrong-secret"})
    assert not ok and "YOUTUBE_CLIENT_ID не похож" in text and "это Client secret" in text
    assert "GOCSPX-pasted-into-wrong-secret" not in text


def test_invalid_client_when_client_id_holds_refresh_token_says_so():
    ok, text, _ = _check_with({"YOUTUBE_CLIENT_ID": "1//token-in-wrong-place"})
    assert "YOUTUBE_CLIENT_ID не похож" in text and "это Refresh token" in text and "1//token-in-wrong-place" not in text


def test_invalid_client_when_client_id_has_no_google_suffix_says_it_must_end_with_it():
    ok, text, _ = _check_with({"YOUTUBE_CLIENT_ID": "just-some-text"})
    assert ".apps.googleusercontent.com" in text and "just-some-text" not in text


def test_invalid_client_when_secret_does_not_start_with_gocspx_flags_the_secret():
    ok, text, _ = _check_with({"YOUTUBE_CLIENT_SECRET": "1//oops-refresh-token-here"})
    assert "YOUTUBE_CLIENT_SECRET" in text and "GOCSPX-" in text and "1//oops-refresh-token-here" not in text


def test_invalid_client_when_refresh_token_does_not_start_with_1_slash_flags_it():
    ok, text, _ = _check_with({"YOUTUBE_REFRESH_TOKEN": "GOCSPX-secret-in-token-slot"})
    assert "YOUTUBE_REFRESH_TOKEN не похож на Refresh token" in text and "GOCSPX-secret-in-token-slot" not in text


def test_invalid_client_with_good_looking_secrets_says_client_differs_from_playground_and_shows_id_tail():
    ok, text, _ = _check_with({"YOUTUBE_CLIENT_ID": "123456-abcdef.apps.googleusercontent.com"})
    assert not ok and "oauthplayground" in text.lower() and "Use your own OAuth credentials" in text
    assert "YOUTUBE_CLIENT_ID начинается с 123456" in text


def test_invalid_grant_does_not_blame_client_id():
    ok, lines = analytics.check(ENV, today="2026-12-24", http=CheckHttp(token_status=400))
    assert "Refresh token" in "\n".join(lines) and "не нашёл" not in "\n".join(lines)
