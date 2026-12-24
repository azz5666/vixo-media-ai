"""Превью ролика: кадр из конца видео + крупная надпись в цветах бренда; ставится на YouTube после публикации."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("PIL")
pytest.importorskip("numpy")
pytest.importorskip("scipy")

from PIL import Image  # noqa: E402

from stickman import publish, thumbnail  # noqa: E402
from vixo import youtube  # noqa: E402
from vixo.youtube import YouTubeError  # noqa: E402

ENV_YT = {"YOUTUBE_CLIENT_ID": "cid.apps.googleusercontent.com", "YOUTUBE_CLIENT_SECRET": "GOCSPX-secret-for-tests",
          "YOUTUBE_REFRESH_TOKEN": "1//refresh-token-for-tests"}


# ---------- надпись ----------

def test_hook_text_takes_the_part_before_the_ellipsis_and_drops_emoji_and_hashtags():
    meta = {"title": "It was PERFECT… until one tiny fix 🎄 #Shorts"}
    assert thumbnail.hook_text(meta) == "IT WAS PERFECT…"


def test_hook_text_without_ellipsis_uses_whole_title_cleaned():
    assert thumbnail.hook_text({"title": "Stick vs the vending machine 🥤 #Shorts"}) == "STICK VS THE VENDING MACHINE"


def test_hook_text_is_cut_at_a_word_boundary_and_marked_with_ellipsis():
    text = thumbnail.hook_text({"title": "He built an extremely complicated machine just to press one single button #Shorts"})
    assert len(text) <= thumbnail.MAX_CHARS and text.endswith("…") and not text.endswith(" …")
    assert text.rstrip("…").strip().split(" ")[-1] in "HE BUILT AN EXTREMELY COMPLICATED MACHINE JUST TO PRESS".split()


def test_hook_text_owner_text_wins():
    assert thumbnail.hook_text({"title": "x", "thumb": {"text": "oops?!"}}) == "OOPS?!"


def test_hook_text_survives_title_that_is_only_hashtags():
    assert thumbnail.hook_text({"title": "🎄 #Shorts"}) == "WATCH TILL THE END"


def test_split_lines_balances_two_lines_by_words():
    assert thumbnail.split_lines("IT WAS PERFECT…") == ["IT WAS", "PERFECT…"]
    assert thumbnail.split_lines("OOPS?!") == ["OOPS?!"]
    assert thumbnail.split_lines("STICK VS THE VENDING MACHINE") == ["STICK VS THE", "VENDING MACHINE"]


# ---------- момент кадра ----------

def test_frame_time_defaults_to_the_last_second_without_captions():
    assert thumbnail.frame_time({}, 10.05) == pytest.approx(9.05)


def test_frame_time_uses_owner_value_but_stays_inside_the_video():
    assert thumbnail.frame_time({"thumb": {"at": 3.5}}, 10.0) == 3.5
    assert thumbnail.frame_time({"thumb": {"at": 99}}, 10.0) == pytest.approx(9.5)
    assert thumbnail.frame_time({"thumb": {"at": -4}}, 10.0) == pytest.approx(0.0)


def test_frame_time_for_very_short_video_is_not_negative():
    assert thumbnail.frame_time({}, 0.6) >= 0.0


# ---------- картинка ----------

def _noise_frame(w=1080, h=1920):
    import numpy as np
    rng = np.random.default_rng(1)
    return Image.fromarray(rng.integers(0, 255, (h, w, 3), dtype="uint8"))


def test_compose_makes_1080x1920_jpeg(tmp_path):
    out = tmp_path / "t.jpg"
    thumbnail.compose(_noise_frame(), "IT WAS PERFECT…", out)
    img = Image.open(out)
    assert img.format == "JPEG" and img.size == (1080, 1920)
    assert thumbnail.MAX_BYTES == 2_000_000  # лимит YouTube на превью


def test_compose_lowers_jpeg_quality_until_the_file_fits_the_limit(tmp_path, monkeypatch):
    out = tmp_path / "t.jpg"
    monkeypatch.setattr(thumbnail, "MAX_BYTES", 700_000)
    thumbnail.compose(_noise_frame(), "IT WAS PERFECT…", out)
    assert out.stat().st_size <= 700_000


def test_compose_resizes_other_frame_sizes_to_1080x1920(tmp_path):
    out = tmp_path / "t.jpg"
    thumbnail.compose(Image.new("RGB", (540, 960), "#5560c0"), "OOPS?!", out)
    assert Image.open(out).size == (1080, 1920)


def test_compose_draws_brand_border_and_yellow_text(tmp_path):
    out = tmp_path / "t.jpg"
    thumbnail.compose(Image.new("RGB", (1080, 1920), "#5560c0"), "OOPS?!", out)
    img = Image.open(out).convert("RGB")
    r, g, b = img.getpixel((4, 960))  # рамка бренда (оранжевый #ff7a45)
    assert r > 220 and 90 < g < 150 and b < 120
    yellow = sum(1 for x in range(100, 980, 4) for y in range(1400, 1700, 4)
                 if (lambda p: p[0] > 230 and p[1] > 170 and p[2] < 90)(img.getpixel((x, y))))
    assert yellow > 200  # надпись жёлтая и видна в нижней трети


def test_fit_size_shrinks_long_words_to_fit_the_width():
    from PIL import ImageFont  # noqa: F401
    big = thumbnail.fit_size(["OOPS?!"])
    small = thumbnail.fit_size(["EXTRAORDINARILY", "COMPLICATEDMACHINE"])
    assert small < big and small >= thumbnail.MIN_SIZE
    assert thumbnail.text_width("COMPLICATEDMACHINE", small) <= thumbnail.TEXT_WIDTH
    assert thumbnail.fit_size(["X" * 60]) == thumbnail.MIN_SIZE  # слово не влезает: берём минимум, а не максимум


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="нужен ffmpeg")
def test_make_takes_a_frame_from_the_real_video(tmp_path):
    video = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    "color=c=0x5560c0:s=1080x1920:r=10:d=3", "-pix_fmt", "yuv420p", str(video)], check=True)
    out = thumbnail.make(video, {"title": "It was PERFECT… 🎄 #Shorts", "duration": 3.0}, tmp_path / "t.jpg")
    img = Image.open(out)
    assert img.size == (1080, 1920) and img.format == "JPEG"
    r, g, b = img.convert("RGB").getpixel((540, 300))
    assert abs(r - 0x55) < 40 and abs(b - 0xc0) < 40  # фон взят из видео


# ---------- YouTube: thumbnails.set ----------

class ThumbHttp:
    def __init__(self, status=200, body=b'{"items": []}'):
        self.calls, self.status, self.body = [], status, body

    def __call__(self, method, url, headers, data=None):
        self.calls.append((method, url, headers, data))
        if url == youtube.TOKEN_URL:
            return 200, {}, b'{"access_token": "ya29.access"}'
        return self.status, {}, self.body


def test_set_thumbnail_posts_jpeg_bytes_to_thumbnails_set(tmp_path):
    img = tmp_path / "t.jpg"
    img.write_bytes(b"\xff\xd8jpegbytes")
    http = ThumbHttp()
    youtube.set_thumbnail(ENV_YT, "abc123", img, http=http)
    method, url, headers, data = http.calls[-1]
    assert method == "POST"
    assert url.startswith("https://www.googleapis.com/upload/youtube/v3/thumbnails/set?")
    assert "videoId=abc123" in url and "uploadType=media" in url
    assert headers["Authorization"] == "Bearer ya29.access" and headers["Content-Type"] == "image/jpeg"
    assert data == b"\xff\xd8jpegbytes"


def test_set_thumbnail_403_explains_channel_verification(tmp_path):
    img = tmp_path / "t.jpg"
    img.write_bytes(b"x")
    body = b'{"error": {"message": "The authenticated user doesn\'t have permissions to upload and set custom video thumbnails.", "errors": [{"reason": "forbidden"}]}}'
    with pytest.raises(YouTubeError) as exc:
        youtube.set_thumbnail(ENV_YT, "abc123", img, http=ThumbHttp(status=403, body=body))
    text = str(exc.value)
    assert "403" in text and "youtube.com/verify" in text and "ya29" not in text


def test_set_thumbnail_other_errors_keep_http_status(tmp_path):
    img = tmp_path / "t.jpg"
    img.write_bytes(b"x")
    with pytest.raises(YouTubeError) as exc:
        youtube.set_thumbnail(ENV_YT, "abc123", img, http=ThumbHttp(status=500, body=b"{}"))
    assert "500" in str(exc.value)


# ---------- публикация ----------

class Tg:
    def __init__(self):
        self.calls = []

    def __call__(self, url, payload=None, files=None):
        self.calls.append((url.rsplit("/", 1)[-1], payload, files))
        return {"ok": True, "result": {}}


TG_ENV = {"TELEGRAM_BOT_TOKEN": "123456789:AAH_fake-token-for-tests_0123456789abc", "TELEGRAM_CHAT_ID": "42"}


def _yt(thumb_status=200, thumb_body=b"{}", log=None):
    def yt(method, url, headers, data=None):
        if log is not None:
            log.append((method, url))
        if "oauth2" in url:
            return 200, {}, b'{"access_token": "x"}'
        if "thumbnails/set" in url:
            return thumb_status, {}, thumb_body
        if method == "POST":
            return 200, {"location": "https://u/1"}, b"{}"
        return 200, {}, json.dumps({"id": "v1", "status": {"privacyStatus": "public"}}).encode()
    return yt


def _fake_make(calls):
    def make(video, meta, out):
        calls.append(meta["slug"])
        out.write_bytes(b"\xff\xd8jpeg")
        return out
    return make


@pytest.fixture
def slug():
    from stickman import build
    return sorted(p.parent.name for p in build.EPISODES.glob("*/episode.json"))[0]


def test_publish_sets_the_thumbnail_after_a_public_upload(tmp_path, monkeypatch, slug):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    made, log = [], []
    monkeypatch.setattr(publish.thumbnail, "make", _fake_make(made))
    env = dict(TG_ENV, **ENV_YT)
    assert publish.run(slug, video, env=env, tg_http=Tg(), yt_http=_yt(log=log), published_dir=tmp_path / "pub") == 0
    assert made == [slug]
    assert any("thumbnails/set" in u and "videoId=v1" in u for _, u in log)


def test_publish_survives_thumbnail_failure_and_reports_it(tmp_path, monkeypatch, slug):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    monkeypatch.setattr(publish.thumbnail, "make", _fake_make([]))
    tg = Tg()
    env = dict(TG_ENV, **ENV_YT)
    rc = publish.run(slug, video, env=env, tg_http=tg, yt_http=_yt(thumb_status=403), published_dir=tmp_path / "pub")
    assert rc == 0
    rec = json.loads((tmp_path / "pub" / ("%s.json" % slug)).read_text())
    assert rec["youtube_id"] == "v1"  # ролик опубликован, запись сохранена
    text = tg.calls[0][1]["text"]
    assert "youtube.com/shorts/v1" in text and "Превью" in text and "youtube.com/verify" in text


def test_publish_survives_thumbnail_render_crash(tmp_path, monkeypatch, slug):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)

    def boom(video, meta, out):
        raise RuntimeError("ffmpeg упал")
    monkeypatch.setattr(publish.thumbnail, "make", boom)
    tg = Tg()
    env = dict(TG_ENV, **ENV_YT)
    assert publish.run(slug, video, env=env, tg_http=tg, yt_http=_yt(), published_dir=tmp_path / "pub") == 0
    assert "Превью" in tg.calls[0][1]["text"] and "ffmpeg упал" in tg.calls[0][1]["text"]


def test_publish_without_youtube_does_not_make_a_thumbnail(tmp_path, monkeypatch, slug):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    made = []
    monkeypatch.setattr(publish.thumbnail, "make", _fake_make(made))
    assert publish.run(slug, video, env=dict(TG_ENV), tg_http=Tg(), published_dir=tmp_path / "pub") == 0
    assert made == []


def test_republish_of_published_episode_does_not_touch_thumbnail(tmp_path, monkeypatch, slug):
    video = tmp_path / "v.mp4"; video.write_bytes(b"0" * 10)
    made = []
    monkeypatch.setattr(publish.thumbnail, "make", _fake_make(made))
    env = dict(TG_ENV, **ENV_YT)
    publish.run(slug, video, env=env, tg_http=Tg(), yt_http=_yt(), published_dir=tmp_path / "pub")
    publish.run(slug, video, env=env, tg_http=Tg(), yt_http=_yt(), published_dir=tmp_path / "pub")
    assert made == [slug]


@pytest.mark.parametrize("module", ["stickman.report", "stickman.publish", "stickman.thumbnail", "company.comments"])
def test_modules_of_plain_workflows_import_without_pillow(module):
    """Отчёт и публикация идут в раннере без картинных библиотек: Pillow нужен только при сборке превью."""
    import sys
    code = (
        "import sys, importlib.abc\n"
        "class B(importlib.abc.MetaPathFinder):\n"
        "    def find_spec(self, name, path, target=None):\n"
        "        if name.split('.')[0] in ('PIL', 'numpy', 'scipy', 'cv2'):\n"
        "            raise ImportError('blocked: ' + name)\n"
        "sys.meta_path.insert(0, B())\n"
        "import importlib; importlib.import_module(%r)\n" % module)
    root = Path(__file__).resolve().parent.parent
    res = subprocess.run([sys.executable, "-c", code], cwd=str(root), capture_output=True, text=True, timeout=60)
    assert res.returncode == 0, res.stderr[-600:]
