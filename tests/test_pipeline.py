import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from vixo import pipeline, render
from vixo.config import config_from_dict
from vixo.narration import ToneEngine
from vixo.pipeline import PipelineError
from vixo.scriptgen import ScriptError
from vixo.wiki import Article

SOURCE = (
    "Радиоуглеродный анализ показал, что пергамент изготовлен в пятнадцатом веке. "
    "Текст рукописи до сих пор не расшифрован, а рисунки изображают неизвестные растения."
)
ARTICLE = Article("Рукопись Войнича", "https://ru.wikipedia.org/wiki/Рукопись_Войнича", SOURCE)
S = "Это важная часть истории про рукопись."  # 6 слов, 38 знаков


def script_json(middle):
    """Хук (8 слов) + middle фраз по 6 слов + финальный вопрос (5 слов)."""
    sentences = ["Эту книгу не может прочитать никто на свете."] + [S] * middle + ["Как думаешь, кто её написал?"]
    claims = [
        {"fact": "ф1", "quote": "Радиоуглеродный анализ показал, что пергамент изготовлен в пятнадцатом веке"},
        {"fact": "ф2", "quote": "Текст рукописи до сих пор не расшифрован"},
    ]
    return json.dumps({"title": "Тайна рукописи", "sentences": sentences, "claims": claims}, ensure_ascii=False)


class SeqClient:
    label = "fake-llm"

    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.prompts = []

    def generate_json(self, prompt):
        self.prompts.append(prompt)
        return self.outputs.pop(0)


class SlowTone(ToneEngine):
    seconds_per_char = 0.12  # медленный «голос»: 97 слов не влезут в 55 секунд


def small_cfg():
    return config_from_dict({"video": {"width": 270, "height": 480, "fps": 10}})


needs_ffmpeg = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="нужны ffmpeg и ffprobe")


# ---------- пересчёт окна слов по реальной скорости голоса ----------

@pytest.mark.parametrize(
    "duration, words, want",
    [(90.0, 100, (45, 55)), (25.0, 100, (162, 198))],
)
def test_word_window_is_recalculated_from_the_measured_speech_rate(duration, words, want):
    """Ловит: слепое повторение запроса - модель снова напишет слишком длинный или короткий сценарий."""
    assert pipeline.adjust_window(duration, words, 35, 55) == want


def test_word_window_never_collapses():
    lo, hi = pipeline.adjust_window(500.0, 10, 35, 55)  # нереально медленный голос
    assert lo >= 20 and hi >= lo + 10


# ---------- сборка ролика ----------

@needs_ffmpeg
def test_make_video_builds_a_vertical_video_from_the_article(tmp_path):
    client = SeqClient([script_json(14)])
    result = pipeline.make_video(ARTICLE, client, ToneEngine(), small_cfg(), tmp_path / "out" / "video.mp4")
    info = render.probe(result.video_path)
    assert (info["width"], info["height"]) == (270, 480)
    assert info["has_audio"] is True
    assert 35 <= result.duration <= 55
    assert info["duration"] == pytest.approx(result.duration, abs=0.3)
    assert result.tries == 1
    assert result.words == 97
    assert (result.gen.verified, result.gen.total) == (2, 2)


@needs_ffmpeg
def test_audio_outside_the_window_triggers_a_new_script_with_a_recalculated_length(tmp_path):
    client = SeqClient([script_json(14), script_json(8)])  # 97 слов слишком долго, 61 слово подходит
    result = pipeline.make_video(ARTICLE, client, SlowTone(), small_cfg(), tmp_path / "video.mp4")
    assert result.tries == 2
    assert result.words == 61
    assert "от 85 до 125 слов" in client.prompts[0]
    assert "от 51 до 63 слов" in client.prompts[1]
    assert 35 <= result.duration <= 55


def test_gives_up_when_the_audio_does_not_fit_in_the_allowed_tries(tmp_path):
    client = SeqClient([script_json(14)])
    with pytest.raises(PipelineError, match="уложить"):
        pipeline.make_video(ARTICLE, client, SlowTone(), small_cfg(), tmp_path / "video.mp4", max_tries=1)
    assert len(client.prompts) == 1


def test_script_errors_are_not_swallowed(tmp_path):
    client = SeqClient(["это не json"] * 3)
    with pytest.raises(ScriptError):
        pipeline.make_video(ARTICLE, client, ToneEngine(), small_cfg(), tmp_path / "video.mp4")


# ---------- подпись к видео ----------

def test_caption_has_title_source_verification_and_stays_within_the_telegram_limit():
    gen = SimpleNamespace(script=SimpleNamespace(title="Тайна рукописи"), verified=4, total=5, attempts=2)
    result = SimpleNamespace(duration=47.3, words=97, tries=2, gen=gen, article=ARTICLE)
    text = pipeline.format_caption(result, model_label="gemini-2.5-flash", voice="xenia")
    assert "Тайна рукописи" in text
    assert "47 с" in text and "97" in text
    assert "4 из 5" in text
    assert "Источник: https://ru.wikipedia.org/wiki/Рукопись_Войнича" in text
    assert "gemini-2.5-flash" in text and "xenia" in text
    gen.script.title = "Очень длинный заголовок " * 80
    assert len(pipeline.format_caption(result, model_label="m", voice="v")) <= 1024


# ---------- фон из стоковых видео ----------

class FakeVisuals:
    """Подмена источника кадров: возвращает пути к настоящим тестовым роликам."""

    def __init__(self, clip_paths):
        self.clip_paths = clip_paths
        self.scenes_seen = None

    def assets_for(self, scenes):
        from vixo.visuals import SceneAsset
        self.scenes_seen = scenes
        assets = []
        for i, scene in enumerate(scenes):
            path = self.clip_paths[i % len(self.clip_paths)] if i % 2 == 0 else None  # каждая вторая сцена без ролика
            assets.append(SceneAsset(scene, path, None))
        return assets

    def credits(self, assets):
        return ["Автор (https://www.pexels.com/@a)"]


def script_with_visuals(middle):
    data = json.loads(script_json(middle))
    data["visuals"] = ["crowd dancing street"] * (middle + 2)
    return json.dumps(data, ensure_ascii=False)


@needs_ffmpeg
def test_make_video_uses_stock_scenes_and_reports_how_many_were_found(tmp_path):
    import subprocess
    clip = tmp_path / "stock.mp4"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=180x320:rate=10:duration=4", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip)],
                   check=True)
    visuals = FakeVisuals([clip])
    client = SeqClient([script_with_visuals(14)])
    result = pipeline.make_video(ARTICLE, client, ToneEngine(), small_cfg(), tmp_path / "video.mp4", visuals=visuals)
    assert len(visuals.scenes_seen) == 16  # хук + 14 фраз + финальный вопрос
    assert visuals.scenes_seen[0].query == "crowd dancing street"
    assert result.total_scenes == 16
    assert result.stock_scenes == 8
    assert result.credits == ["Автор (https://www.pexels.com/@a)"]
    info = render.probe(result.video_path)
    assert (info["width"], info["height"]) == (270, 480)
    assert info["duration"] == pytest.approx(result.duration, abs=0.3)


def test_caption_mentions_how_many_scenes_have_stock_footage():
    gen = SimpleNamespace(script=SimpleNamespace(title="Т"), verified=2, total=2, attempts=1)
    result = SimpleNamespace(duration=45.0, words=97, tries=1, gen=gen, article=ARTICLE, stock_scenes=14, total_scenes=16)
    assert "Фон: стоковое видео в 14 из 16 сцен" in pipeline.format_caption(result, model_label="m", voice="v")


class FakeImageVisuals(FakeVisuals):
    query_style = "image"
    scene_label = "ИИ-картинки"
    default_query = "mysterious scene"


def image_script(middle):
    data = json.loads(script_json(middle))
    data["visuals"] = ["A crowd of dancers in a medieval street, torches, night"] * (middle + 2)
    return json.dumps(data, ensure_ascii=False)


@needs_ffmpeg
def test_image_source_switches_the_script_prompt_to_picture_descriptions(tmp_path):
    import subprocess
    pic = tmp_path / "pic.png"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=200x200:rate=1:duration=1", "-frames:v", "1", str(pic)], check=True)
    visuals = FakeImageVisuals([pic])
    client = SeqClient([image_script(14)])
    result = pipeline.make_video(ARTICLE, client, ToneEngine(), small_cfg(), tmp_path / "video.mp4", visuals=visuals)
    assert "без текста" in client.prompts[0]
    assert result.visual_label == "ИИ-картинки"
    assert visuals.scenes_seen[0].query.startswith("A crowd of dancers")


def test_caption_uses_the_label_of_the_visual_source():
    gen = SimpleNamespace(script=SimpleNamespace(title="Т"), verified=2, total=2, attempts=1)
    result = SimpleNamespace(duration=45.0, words=97, tries=1, gen=gen, article=ARTICLE, stock_scenes=14,
                             total_scenes=16, visual_label="ИИ-картинки")
    assert "Фон: ИИ-картинки в 14 из 16 сцен" in pipeline.format_caption(result, model_label="m", voice="v")


class NoPictureVisuals(FakeImageVisuals):
    """Источник, у которого не получилась ни одна картинка; причину он знает."""
    problems = ["сцена 0: Cloudflare отклонил запрос (HTTP 400): Bad input"]

    def assets_for(self, scenes):
        from vixo.visuals import SceneAsset
        return [SceneAsset(scene, None, None, "image") for scene in scenes]


def test_video_without_a_single_background_picture_is_an_error_with_the_reason(tmp_path):
    """Ловит: ролик на сером градиенте уходит в Telegram как «успешный», а причина остаётся только в журнале."""
    client = SeqClient([image_script(14)])
    with pytest.raises(PipelineError, match="HTTP 400"):
        pipeline.make_video(ARTICLE, client, ToneEngine(), small_cfg(), tmp_path / "video.mp4", visuals=NoPictureVisuals([]))
    assert not (tmp_path / "video.mp4").exists()


# ---------- детский формат ----------

CHORUS = "Весело, весело, пляшем мы вместе!"
KIDS_BODY = [
    "Солнышко встало, и зайка проснулся рано.",
    "Зайка морковку нашёл у зелёной реки.",
    "Ёжик с красным яблоком шагает по тропинке.",
    "Мишка медовый горшочек несёт для друзей.",
    "Рыжая лисичка машет пушистым хвостиком.",
    "Белочка шишки на ёлке считает вслух.",
    "Птички над домиком звонкую песенку поют.",
    "Котик на тёплом солнышке тихо мурлычет.",
]
KIDS_PICTURE = "A cute friendly bunny in a sunny meadow, bright pastel colors, children's book illustration"


def rhyme_json(body_lines):
    """Строки стишка: после каждой второй строки повторяется припев; к каждой строке есть описание картинки."""
    lines = []
    for i, line in enumerate(body_lines):
        lines.append(line)
        if i % 2 == 1:
            lines.append(CHORUS)
    return json.dumps({"title": "Весёлый лес", "sentences": lines, "visuals": [KIDS_PICTURE] * len(lines)},
                      ensure_ascii=False)


LONG_RHYME = rhyme_json(KIDS_BODY)       # 12 строк, 68 слов
SHORT_RHYME = rhyme_json(KIDS_BODY[:6])  # 9 строк, 54 слова


class SlowKidsTone(ToneEngine):
    seconds_per_char = 0.105  # LONG_RHYME звучит ~49 с: влезает в окно историй (35-55), но не в детское (30-45)


KIDS_ARTICLE = Article("Считаем зверят", "", "")


def real_picture(tmp_path):
    import subprocess
    pic = tmp_path / "pic.png"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=200x200:rate=1:duration=1", "-frames:v", "1", str(pic)], check=True)
    return pic


@needs_ffmpeg
def test_kids_video_takes_its_duration_window_and_word_range_from_the_kids_settings(tmp_path):
    """Ловит: детский ролик меряется окном историй (35-55 с) - 49-секундный стишок прошёл бы с первой попытки."""
    from vixo import narration
    first = tmp_path / "probe.wav"
    narration.build_narration(json.loads(LONG_RHYME)["sentences"], SlowKidsTone(), first)
    first_seconds, first_words = render.wav_seconds(first), 68
    assert 45 < first_seconds <= 55  # условие теста: слишком долго для детского, но в окне историй
    client = SeqClient([LONG_RHYME, SHORT_RHYME])
    visuals = FakeImageVisuals([real_picture(tmp_path)])
    result = pipeline.make_video(KIDS_ARTICLE, client, SlowKidsTone(), small_cfg(), tmp_path / "out" / "video.mp4",
                                 visuals=visuals, kind="kids")
    low, high = pipeline.adjust_window(first_seconds, first_words, 30, 45)
    assert "от 55 до 90 слов" in client.prompts[0]  # слова из cfg.kids, а не из cfg.script (85-125)
    assert "от %d до %d слов" % (low, high) in client.prompts[1]  # пересчёт по детскому окну 30-45 с
    assert result.tries == 2 and result.kind == "kids"
    assert 30 <= result.duration <= 45
    assert (result.gen.verified, result.gen.total) == (0, 0)
    assert "Считаем зверят" in client.prompts[0]  # тема дошла до модели
    assert "стишок" in client.prompts[0] and "цитат" not in client.prompts[0]  # просили стишок, а не пересказ с фактами


@needs_ffmpeg
def test_kids_video_mixes_in_a_quiet_music_box_track_as_long_as_the_voice_plus_one_second(tmp_path, monkeypatch):
    """Ловит: музыка не дошла до сборки, взята громкость не из cfg.kids или файл не той длины."""
    calls = []
    real = render.render_with_scenes

    def spy(*args, **kwargs):
        calls.append(kwargs)
        return real(*args, **kwargs)

    cfg = config_from_dict({"video": {"width": 270, "height": 480, "fps": 10}, "kids": {"music_volume": 0.25}})
    out = tmp_path / "out" / "video.mp4"
    monkeypatch.setattr(render, "render_with_scenes", spy)
    result = pipeline.make_video(KIDS_ARTICLE, SeqClient([LONG_RHYME]), ToneEngine(), cfg, out,
                                 visuals=FakeImageVisuals([real_picture(tmp_path)]), kind="kids")
    assert len(calls) == 1
    assert Path(calls[0]["music"]) == out.parent / "work" / "music.wav"
    assert calls[0]["music_volume"] == 0.25
    narration_seconds = render.wav_seconds(out.parent / "work" / "narration.wav")
    assert render.wav_seconds(out.parent / "work" / "music.wav") == pytest.approx(narration_seconds + 1.0, abs=0.2)
    assert render.probe(result.video_path)["duration"] == pytest.approx(result.duration, abs=0.3)


@needs_ffmpeg
def test_stories_video_gets_no_music(tmp_path, monkeypatch):
    calls = []
    real = render.render_with_scenes

    def spy(*args, **kwargs):
        calls.append(kwargs)
        return real(*args, **kwargs)

    monkeypatch.setattr(render, "render_with_scenes", spy)
    pipeline.make_video(ARTICLE, SeqClient([image_script(14)]), ToneEngine(), small_cfg(), tmp_path / "video.mp4",
                        visuals=FakeImageVisuals([real_picture(tmp_path)]))
    assert calls[0].get("music") is None
    assert not (tmp_path / "work" / "music.wav").exists()


def test_the_music_differs_between_topics_and_repeats_for_the_same_topic(tmp_path, monkeypatch):
    """Ловит: музыка не зависит от темы (все ролики с одной мелодией) или меняется при каждом запуске."""
    def fake_render(audio, ass, plan, clips, out, *args, **kwargs):
        Path(out).write_bytes(b"x")
        return Path(out)

    monkeypatch.setattr(render, "render_with_scenes", fake_render)
    monkeypatch.setattr(render, "probe", lambda path: {"duration": 40.0})

    def music_bytes(title, folder):
        pipeline.make_video(Article(title, "", ""), SeqClient([LONG_RHYME]), ToneEngine(), small_cfg(),
                            tmp_path / folder / "video.mp4", visuals=FakeImageVisuals([tmp_path / "pic.png"]), kind="kids")
        return (tmp_path / folder / "work" / "music.wav").read_bytes()

    (tmp_path / "pic.png").write_bytes(b"x")
    a1, a2 = music_bytes("Считаем зверят", "a1"), music_bytes("Считаем зверят", "a2")
    b = music_bytes("Цвета радуги", "b")
    assert a1 == a2
    assert a1 != b


def test_kids_format_without_a_picture_source_is_an_error_before_any_work(tmp_path):
    client = SeqClient([LONG_RHYME])
    with pytest.raises(PipelineError, match="картин"):
        pipeline.make_video(KIDS_ARTICLE, client, ToneEngine(), small_cfg(), tmp_path / "video.mp4", kind="kids")
    assert client.prompts == []


def test_an_unknown_format_is_an_error_before_any_work(tmp_path):
    client = SeqClient([LONG_RHYME])
    with pytest.raises(PipelineError, match="формат"):
        pipeline.make_video(KIDS_ARTICLE, client, ToneEngine(), small_cfg(), tmp_path / "video.mp4", kind="adult")
    assert client.prompts == []


def test_a_kids_video_without_any_picture_is_an_error_with_the_reason(tmp_path):
    client = SeqClient([LONG_RHYME])
    with pytest.raises(PipelineError, match="HTTP 400"):
        pipeline.make_video(KIDS_ARTICLE, client, ToneEngine(), small_cfg(), tmp_path / "video.mp4",
                            visuals=NoPictureVisuals([]), kind="kids")
    assert not (tmp_path / "video.mp4").exists()


def kids_result(**over):
    gen = SimpleNamespace(script=SimpleNamespace(title="Весёлый лес"), verified=0, total=0, attempts=1)
    data = dict(duration=41.4, words=68, tries=1, gen=gen, article=KIDS_ARTICLE, kind="kids",
                stock_scenes=12, total_scenes=12, visual_label="ИИ-картинки")
    data.update(over)
    return SimpleNamespace(**data)


def test_kids_caption_has_no_fact_check_or_source_lines_and_reminds_to_mark_the_video_for_kids():
    """Ловит: детский ролик подписан «Факты подтверждены 0 из 0» и пустым «Источник:»."""
    text = pipeline.format_caption(kids_result(), model_label="gemini-2.5-flash", voice="xenia")
    for part in ("Весёлый лес", "Считаем зверят", "41 с", "68", "xenia", "gemini-2.5-flash",
                 "Фон: ИИ-картинки в 12 из 12 сцен", "отметить «для детей»"):
        assert part in text
    assert "Факты подтверждены" not in text
    assert "Источник:" not in text


def test_kids_caption_stays_within_the_telegram_limit():
    result = kids_result(article=Article("Тема " * 100, "", ""))
    result.gen.script.title = "Очень длинное название " * 40
    assert len(pipeline.format_caption(result, model_label="m" * 200, voice="v")) <= 1024
