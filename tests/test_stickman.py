"""Проверки стикмен-эпизодов: метаданные, позы и кадры (без полного рендера)."""
import json
from pathlib import Path

import pytest

pytest.importorskip("PIL")
pytest.importorskip("numpy")
pytest.importorskip("scipy")

from stickman import build, publish  # noqa: E402

EPISODES = sorted(p.parent.name for p in Path(build.EPISODES).glob("*/episode.json"))


def test_there_is_at_least_one_episode():
    assert EPISODES


@pytest.mark.parametrize("slug", EPISODES)
def test_episode_meta_and_frames(slug):
    meta = build.load_meta(slug)
    assert len(meta["title"]) <= 100
    ep = build.load_episode(slug)
    assert 8 <= ep.DURATION <= 60
    assert build.validate(ep) == int(round(ep.FPS * ep.DURATION))
    for t in (0.0, ep.DURATION / 2, ep.DURATION - 0.05):
        im = ep.frame(t, 108)
        assert im.size == (108, 192) and im.mode == "RGB"


class Tg:
    def __init__(self):
        self.calls = []

    def __call__(self, url, payload=None, files=None):
        self.calls.append((url.rsplit("/", 1)[-1], payload, files))
        return {"ok": True, "result": {}}


def test_publish_without_youtube_sends_video_to_telegram(tmp_path):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    tg = Tg()
    env = {"TELEGRAM_BOT_TOKEN": "123456789:AAH_fake-token-for-tests_0123456789abc", "TELEGRAM_CHAT_ID": "42"}
    assert publish.run(EPISODES[0], video, env=env, tg_http=tg, published_dir=tmp_path / "pub") == 0
    assert not (tmp_path / "pub").exists()
    assert [c[0] for c in tg.calls] == ["sendVideo"]
    payload = tg.calls[0][1]
    assert (payload["width"], payload["height"]) == ("1080", "1920")  # иначе Telegram сплющивает вертикаль


def test_publish_with_youtube_sends_only_a_report(tmp_path):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    tg = Tg()

    def yt(method, url, headers, data=None):
        if "oauth2" in url:
            return 200, {}, b'{"access_token": "x"}'
        if method == "POST":
            return 200, {"location": "https://u/1"}, b"{}"
        return 200, {}, json.dumps({"id": "v1", "status": {"privacyStatus": "public"}}).encode()
    env = {"TELEGRAM_BOT_TOKEN": "123456789:AAH_fake-token-for-tests_0123456789abc", "TELEGRAM_CHAT_ID": "42",
           "YOUTUBE_CLIENT_ID": "a", "YOUTUBE_CLIENT_SECRET": "b", "YOUTUBE_REFRESH_TOKEN": "c"}
    assert publish.run(EPISODES[0], video, env=env, tg_http=tg, yt_http=yt, published_dir=tmp_path / "pub") == 0
    assert [c[0] for c in tg.calls] == ["sendMessage"]
    assert "youtube.com/shorts/v1" in tg.calls[0][1]["text"]
    rec = json.loads((tmp_path / "pub" / ("%s.json" % EPISODES[0])).read_text())
    assert rec["youtube_id"] == "v1"


def test_publish_skips_already_published_episode(tmp_path):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    pub = tmp_path / "pub"; pub.mkdir()
    (pub / ("%s.json" % EPISODES[0])).write_text('{"youtube_id": "x", "url": "https://youtube.com/shorts/x"}')
    tg = Tg()
    env = {"TELEGRAM_BOT_TOKEN": "123456789:AAH_fake-token-for-tests_0123456789abc", "TELEGRAM_CHAT_ID": "42",
           "YOUTUBE_CLIENT_ID": "a", "YOUTUBE_CLIENT_SECRET": "b", "YOUTUBE_REFRESH_TOKEN": "c"}

    def yt(*a, **k):
        raise AssertionError("не должен загружать повторно")
    assert publish.run(EPISODES[0], video, env=env, tg_http=tg, yt_http=yt, published_dir=pub) == 0
    assert tg.calls == []


def test_preview_sends_video_and_never_publishes(tmp_path):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    tg = Tg()
    env = {"TELEGRAM_BOT_TOKEN": "123456789:AAH_fake-token-for-tests_0123456789abc", "TELEGRAM_CHAT_ID": "42",
           "YOUTUBE_CLIENT_ID": "a", "YOUTUBE_CLIENT_SECRET": "b", "YOUTUBE_REFRESH_TOKEN": "c"}
    assert publish.preview(EPISODES[0], video, env=env, tg_http=tg) == 0
    kinds = [c[0] for c in tg.calls]
    assert kinds[0] == "sendVideo" and kinds[-1] == "sendMessage"
    assert "не опубликован" in tg.calls[0][1]["caption"]


def test_publish_refuses_episode_rejected_by_producer(tmp_path, monkeypatch):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    meta = publish.load_meta(EPISODES[0])
    meta["producer"] = {"score": 7.0, "rounds": 3, "passed": False}
    monkeypatch.setattr(publish, "load_meta", lambda slug: meta)
    monkeypatch.setattr(publish.company_gate, "always_publish", lambda: False)
    tg = Tg()
    env = {"TELEGRAM_BOT_TOKEN": "123456789:AAH_fake-token-for-tests_0123456789abc", "TELEGRAM_CHAT_ID": "42",
           "YOUTUBE_CLIENT_ID": "a", "YOUTUBE_CLIENT_SECRET": "b", "YOUTUBE_REFRESH_TOKEN": "c"}

    def yt(*a, **k):
        raise AssertionError("отклонённый продюсером ролик не публикуется")
    assert publish.run(EPISODES[0], video, env=env, tg_http=tg, yt_http=yt, published_dir=tmp_path / "pub") == 1
    assert [c[0] for c in tg.calls] == ["sendMessage"]
    assert "не прошёл приёмку" in tg.calls[0][1]["text"]


def test_publish_refuses_weak_hook_even_with_always_publish(tmp_path, monkeypatch):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    meta = dict(publish.load_meta(EPISODES[0]))
    meta["producer"] = {"score": 8.0, "passed": True}
    meta["hook"] = {"score": 7.2, "rounds": 3}
    monkeypatch.setattr(publish, "load_meta", lambda slug: meta)
    monkeypatch.setattr(publish.company_gate, "always_publish", lambda: True)
    tg = Tg()
    env = {"TELEGRAM_BOT_TOKEN": "123456789:AAH_fake-token-for-tests_0123456789abc", "TELEGRAM_CHAT_ID": "42"}
    assert publish.run(EPISODES[0], video, env=env, tg_http=tg, published_dir=tmp_path / "pub") == 1
    assert [c[0] for c in tg.calls] == ["sendMessage"]
    assert "хук 7.2/10" in tg.calls[0][1]["text"]


def test_owner_can_override_producer_rejection(tmp_path, monkeypatch):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    meta = publish.load_meta(EPISODES[0])
    meta["producer"] = {"score": 7.0, "rounds": 3, "passed": False, "owner_override": True}
    monkeypatch.setattr(publish, "load_meta", lambda slug: meta)
    tg = Tg()
    env = {"TELEGRAM_BOT_TOKEN": "123456789:AAH_fake-token-for-tests_0123456789abc", "TELEGRAM_CHAT_ID": "42"}
    assert publish.run(EPISODES[0], video, env=env, tg_http=tg, published_dir=tmp_path / "pub") == 0
    assert tg.calls[0][0] == "sendVideo"


def test_actor_has_a_face_and_expressions_differ():
    import stickman.engine  # noqa: F401
    from PIL import Image
    from stage import K, finish_state, draw_actor, EXPRESSIONS
    from performance import sample
    import numpy as np
    shots = {}
    for expr in EXPRESSIONS:
        im = Image.new('RGB', (540, 960), '#000000')
        s = finish_state(sample(0, [(0, K((270, 672), -90, (330, 560), (255, 680), ((280, 816), (260, 816)), 0, 1))]), 1)
        s['expr'], s['t'] = expr, 1.0
        draw_actor(im, s, 2., (270-270*2., 480-560*2.))
        shots[expr] = np.asarray(im)
    assert (shots['neutral'] < 60).any()          # dark face features are drawn on the white head
    for expr in EXPRESSIONS[1:]:
        assert (shots[expr] != shots['neutral']).any(), expr
