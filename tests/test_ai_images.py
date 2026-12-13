import base64
from pathlib import Path

import pytest

from vixo import scenes
from vixo.cfimages import ImageAuthError, ImageError, ImageRateLimitError
from vixo.narration import Segment
from vixo.visuals import AiImageVisuals, flux_source

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 4000
STYLE = "dark painting, no text"


def plan(n=3, queries=None):
    segs = [Segment("фраза %d" % i, i * 3.0, i * 3.0 + 2.8) for i in range(n)]
    return scenes.plan_scenes(segs, queries or ["scene %d" % i for i in range(n)], total=n * 3.0)


class Gen:
    def __init__(self, fail=None):
        self.calls = []
        self.fail = fail or {}

    def __call__(self, prompt, seed):
        self.calls.append((prompt, seed))
        error = self.fail.get(len(self.calls))
        if error:
            raise error
        return JPEG


def make(gen, tmp_path):
    return AiImageVisuals(gen, tmp_path / "img", STYLE)


def test_each_scene_gets_its_own_image_with_the_common_style_appended(tmp_path):
    """Ловит: картинки в разном стиле - ролик выглядит как случайная подборка."""
    gen = Gen()
    assets = make(gen, tmp_path).assets_for(plan(3))
    assert [c[0] for c in gen.calls] == ["scene 0, " + STYLE, "scene 1, " + STYLE, "scene 2, " + STYLE]
    assert len({c[1] for c in gen.calls}) == 3  # у каждой сцены свой seed, даже если описание одинаковое
    assert all(a.path.read_bytes() == JPEG and a.path.suffix == ".jpg" for a in assets)
    assert all(a.kind == "image" for a in assets)


def test_same_description_in_neighbouring_scenes_still_gives_different_pictures(tmp_path):
    gen = Gen()
    make(gen, tmp_path).assets_for(plan(2, queries=["same", "same"]))
    assert gen.calls[0][0] == gen.calls[1][0]
    assert gen.calls[0][1] != gen.calls[1][1]


def test_rerun_reuses_cached_images_instead_of_spending_the_free_quota_again(tmp_path):
    gen = Gen()
    visuals = make(gen, tmp_path)
    visuals.assets_for(plan(3))
    visuals.assets_for(plan(3))
    assert len(gen.calls) == 3


def test_daily_limit_stops_generation_for_the_remaining_scenes(tmp_path):
    """Ловит: сотни бесполезных запросов после исчерпания дневного лимита."""
    gen = Gen(fail={2: ImageRateLimitError("лимит")})
    first, second, third = make(gen, tmp_path).assets_for(plan(3))
    assert first.path is not None
    assert second.path is None and third.path is None
    assert len(gen.calls) == 2


def test_auth_error_stops_everything(tmp_path):
    with pytest.raises(ImageAuthError):
        make(Gen(fail={1: ImageAuthError("токен")}), tmp_path).assets_for(plan(2))


def test_failure_of_one_picture_does_not_break_the_others(tmp_path):
    gen = Gen(fail={1: ImageError("фильтр")})
    first, second = make(gen, tmp_path).assets_for(plan(2))
    assert first.path is None
    assert second.path is not None


def test_png_is_saved_with_the_png_extension(tmp_path):
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 4000
    visuals = AiImageVisuals(lambda prompt, seed: png, tmp_path / "img", STYLE)
    (asset,) = visuals.assets_for(plan(1))
    assert asset.path.suffix == ".png"


def test_credits_say_that_the_pictures_are_ai_generated(tmp_path):
    visuals = make(Gen(), tmp_path)
    credits = visuals.credits(visuals.assets_for(plan(2)))
    assert len(credits) == 1
    assert "ИИ" in credits[0] and "FLUX" in credits[0]


def test_credits_are_empty_when_no_picture_was_made(tmp_path):
    visuals = make(Gen(fail={1: ImageError("x")}), tmp_path)
    assert visuals.credits(visuals.assets_for(plan(1))) == []


class StrictCloudflare:
    """Как настоящий Cloudflare для FLUX schnell: кроме prompt и steps в запросе не принимается ничего (иначе HTTP 400)."""

    def __init__(self):
        self.payloads = []

    def __call__(self, url, payload, headers, timeout):
        self.payloads.append(payload)
        extra = sorted(set(payload) - {"prompt", "steps"})
        if extra:
            message = "AiError: Bad input: Error: Additional or unevaluated properties '/%s' at '/' not allowed" % extra[0]
            return 400, {"success": False, "errors": [{"message": message}]}
        return 200, {"success": True, "errors": [], "result": {"image": base64.b64encode(JPEG).decode()}}


def test_every_scene_gets_a_picture_from_an_api_that_rejects_unknown_request_fields(tmp_path):
    """Ловит: лишнее поле в запросе к Cloudflare (был seed) - HTTP 400 на каждую сцену, ролик уходит на сером градиенте."""
    api = StrictCloudflare()
    visuals = flux_source("0123456789abcdef0123456789abcdef", "cfut_FAKE_TOKEN_for_tests_0123456789abcdefghijklmnop",
                          tmp_path / "img", STYLE, 4, post=api)
    assets = visuals.assets_for(plan(3))
    assert [a.path is not None for a in assets] == [True, True, True]
    assert len(api.payloads) == 3
    assert all(set(p) == {"prompt", "steps"} for p in api.payloads)


def test_failed_pictures_are_listed_with_the_scene_and_the_reason(tmp_path):
    """Ловит: причина сбоя видна только в журнале, а в Telegram приходит молчаливый серый фон."""
    gen = Gen(fail={1: ImageError("фильтр"), 3: ImageError("перегрузка")})
    visuals = make(gen, tmp_path)
    visuals.assets_for(plan(3))
    assert visuals.problems == ["сцена 0: фильтр", "сцена 2: перегрузка"]


def test_exhausted_daily_limit_is_listed_once_as_the_reason(tmp_path):
    visuals = make(Gen(fail={2: ImageRateLimitError("лимит")}), tmp_path)
    visuals.assets_for(plan(4))
    assert visuals.problems == ["сцена 1: лимит"]
