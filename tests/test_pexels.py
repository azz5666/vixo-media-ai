import urllib.parse
from pathlib import Path

import pytest

from vixo import pexels, scenes
from vixo.narration import Segment
from vixo.pexels import Clip, PexelsAuthError, PexelsError
from vixo.visuals import StockVisuals

KEY = "FAKEPEXELSKEY0123456789abcdefghijklmnopqrstu"


def video(vid, duration, files=None, author="Иван Фотограф"):
    return {
        "id": vid, "url": "https://www.pexels.com/video/test-%d/" % vid, "duration": duration,
        "user": {"name": author, "url": "https://www.pexels.com/@ivan"},
        "video_files": files if files is not None else [
            {"quality": "sd", "file_type": "video/mp4", "width": 540, "height": 960, "link": "https://v/%d-sd.mp4" % vid},
            {"quality": "hd", "file_type": "video/mp4", "width": 720, "height": 1280, "link": "https://v/%d-720.mp4" % vid},
            {"quality": "hd", "file_type": "video/mp4", "width": 1080, "height": 1920, "link": "https://v/%d-1080.mp4" % vid},
        ],
    }


class FakeGet:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, headers):
        self.calls.append((url, headers))
        return self.responses.pop(0)


# ---------- клиент Pexels ----------

def test_search_requests_portrait_videos_with_the_key_in_the_header_only():
    """Ловит: ключ в адресе (попадает в журналы) и горизонтальные ролики, которые придётся обрезать."""
    fake = FakeGet([(200, {"videos": [video(1, 10)]})])
    pexels.search_videos("crowd dancing", KEY, get_json=fake)
    (url, headers), = fake.calls
    parsed = urllib.parse.urlparse(url)
    query = urllib.parse.parse_qs(parsed.query)
    assert (parsed.netloc, parsed.path) == ("api.pexels.com", "/v1/videos/search")
    assert query["query"] == ["crowd dancing"]
    assert query["orientation"] == ["portrait"]
    assert KEY not in url
    assert headers["Authorization"] == KEY


def test_search_returns_clips_with_credit_and_the_smallest_hd_file():
    fake = FakeGet([(200, {"videos": [video(7, 12.5)]})])
    (clip,) = pexels.search_videos("x y", KEY, get_json=fake)
    assert clip == Clip(7, "https://www.pexels.com/video/test-7/", "https://v/7-720.mp4", 720, 1280, 12.5,
                        "Иван Фотограф", "https://www.pexels.com/@ivan")


def test_clip_without_a_usable_file_is_skipped():
    fake = FakeGet([(200, {"videos": [video(1, 5, files=[]), video(2, 5)]})])
    clips = pexels.search_videos("x", KEY, get_json=fake)
    assert [c.id for c in clips] == [2]


def test_blank_query_makes_no_request():
    fake = FakeGet([])
    assert pexels.search_videos("   ", KEY, get_json=fake) == []
    assert fake.calls == []


@pytest.mark.parametrize("status", [401, 403])
def test_rejected_key_is_an_auth_error(status):
    fake = FakeGet([(status, {"error": "Unauthorized"})])
    with pytest.raises(PexelsAuthError):
        pexels.search_videos("x", KEY, get_json=fake)


def test_rate_limit_is_a_plain_pexels_error_without_the_key():
    fake = FakeGet([(429, {"error": "Too many requests " + KEY})])
    with pytest.raises(PexelsError) as info:
        pexels.search_videos("x", KEY, get_json=fake)
    assert not isinstance(info.value, PexelsAuthError)
    assert KEY not in str(info.value)


def test_missing_key_is_rejected_up_front():
    with pytest.raises(PexelsAuthError, match="PEXELS_API_KEY"):
        pexels.search_videos("x", "", get_json=FakeGet([]))


# ---------- выбор видео для сцен ----------

def scene_plan(n=3, each=3.0, queries=None):
    segs = [Segment("фраза %d" % i, i * each, (i + 1) * each - 0.2) for i in range(n)]
    return scenes.plan_scenes(segs, queries or ["q%d" % i for i in range(n)], total=n * each)


class FakeSearch:
    def __init__(self, by_query, default=None):
        self.by_query = by_query
        self.default = default or []
        self.queries = []

    def __call__(self, query):
        self.queries.append(query)
        return self.by_query.get(query, self.default)


def clip(cid, duration, author="Автор"):
    return Clip(cid, "https://www.pexels.com/video/%d/" % cid, "https://v/%d.mp4" % cid, 720, 1280, duration,
                author, "https://www.pexels.com/@%s" % author)  # у одного автора один адрес профиля


def fake_download(url, dest):
    Path(dest).write_bytes(b"video")


def make(search, tmp_path, **kw):
    return StockVisuals(search, fake_download, tmp_path / "stock", **kw)


def test_clip_long_enough_for_the_scene_is_preferred(tmp_path):
    plan = scene_plan(1, each=5.0)  # сцена 5 секунд
    search = FakeSearch({"q0": [clip(1, 2.0), clip(2, 9.0)]})
    (asset,) = make(search, tmp_path).assets_for(plan)
    assert asset.clip.id == 2
    assert asset.path.read_bytes() == b"video"


def test_the_same_clip_is_not_used_twice(tmp_path):
    """Ловит: повтор одного и того же видео в соседних сценах - зритель замечает за секунды."""
    plan = scene_plan(2, queries=["same", "same"])
    search = FakeSearch({"same": [clip(1, 9.0), clip(2, 9.0)]})
    first, second = make(search, tmp_path).assets_for(plan)
    assert (first.clip.id, second.clip.id) == (1, 2)


def test_no_results_falls_back_to_the_default_query_and_then_to_no_clip(tmp_path):
    plan = scene_plan(2, queries=["nothing here", "nothing again"])
    search = FakeSearch({"cinematic mystery": [clip(5, 9.0)]})
    first, second = make(search, tmp_path, default_query="cinematic mystery").assets_for(plan)
    assert first.clip.id == 5
    assert second.clip is None and second.path is None  # единственный подходящий ролик уже использован


def test_download_failure_of_one_scene_does_not_break_the_others(tmp_path):
    plan = scene_plan(2)
    search = FakeSearch({"q0": [clip(1, 9.0)], "q1": [clip(2, 9.0)]})

    def flaky(url, dest):
        if "/1.mp4" in url:
            raise PexelsError("не скачалось")
        Path(dest).write_bytes(b"video")

    first, second = StockVisuals(search, flaky, tmp_path / "stock").assets_for(plan)
    assert first.path is None
    assert second.clip.id == 2


def test_auth_error_stops_everything_instead_of_silently_falling_back(tmp_path):
    """Ловит: неверный ключ, из-за которого весь ролик тихо получает серый фон."""
    def search(query):
        raise PexelsAuthError("ключ отклонён")

    with pytest.raises(PexelsAuthError):
        make(search, tmp_path).assets_for(scene_plan(2))


def test_credits_list_each_author_once(tmp_path):
    plan = scene_plan(3, queries=["a", "b", "c"])
    search = FakeSearch({"a": [clip(1, 9.0, "Анна")], "b": [clip(2, 9.0, "Анна")], "c": [clip(3, 9.0, "Борис")]})
    visuals = make(search, tmp_path)
    assets = visuals.assets_for(plan)
    assert visuals.credits(assets) == ["Анна (https://www.pexels.com/@Анна)", "Борис (https://www.pexels.com/@Борис)"]
