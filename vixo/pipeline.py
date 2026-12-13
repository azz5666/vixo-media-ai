"""Полный конвейер одного ролика: статья -> сценарий -> озвучка -> субтитры -> видео 9:16."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List, Optional, Tuple, Union

from vixo import kids, music, narration, render, scenes, scriptgen, subtitles
from vixo.config import Config
from vixo.scriptgen import GenResult
from vixo.wiki import Article


class PipelineError(RuntimeError):
    """Ролик не удалось собрать в допустимых рамках."""


@dataclass
class VideoResult:
    video_path: Path
    duration: float
    words: int
    tries: int
    gen: GenResult
    article: Article
    stock_scenes: int = 0  # сцен со стоковым видео
    total_scenes: int = 0
    credits: List[str] = field(default_factory=list)
    visual_label: str = ""
    kind: str = "stories"  # "stories" (пересказ статьи) или "kids" (стишок для малышей)


def adjust_window(duration: float, words: int, min_seconds: float, max_seconds: float) -> Tuple[int, int]:
    """Новое окно длины сценария в словах по реально измеренной скорости голоса (секунды на слово, с паузами)."""
    rate = duration / max(words, 1)
    target_words = (min_seconds + max_seconds) / 2.0 / rate
    low = max(20, int(round(target_words * 0.9)))
    high = max(low + 10, int(round(target_words * 1.1)))
    return low, high


KINDS = ("stories", "kids")
MUSIC_TAIL = 1.0  # музыка чуть длиннее озвучки, чтобы не оборваться раньше голоса


def make_video(
    article: Article,
    client: Any,
    engine: Any,
    cfg: Config,
    out_path: Union[str, Path],
    max_tries: int = 3,
    visuals: Optional[Any] = None,
    kind: str = "stories",
) -> VideoResult:
    """Пишет сценарий, озвучивает и собирает видео. Если озвучка не укладывается в окно длительности,
    просит сценарий другой длины, пересчитанной по скорости голоса.

    kind="kids": вместо пересказа статьи - стишок на тему article.title, своё окно длительности и слов
    (cfg.kids) и тихая музыка под голосом."""
    if kind not in KINDS:
        raise PipelineError("Неизвестный формат ролика %r, доступны: %s" % (kind, ", ".join(KINDS)))
    if kind == "kids" and visuals is None:
        raise PipelineError("Для детского формата нужен источник картинок: без картинок ролик не собираем")
    out_path = Path(out_path)
    work = out_path.parent / "work"
    work.mkdir(parents=True, exist_ok=True)
    wav = work / "narration.wav"
    window = cfg.kids if kind == "kids" else cfg.video
    min_seconds, max_seconds = window.min_seconds, window.max_seconds
    if kind == "kids":
        min_words, max_words = cfg.kids.min_words, cfg.kids.max_words
    else:
        min_words, max_words = cfg.script.min_words, cfg.script.max_words
    visual_kind = getattr(visuals, "query_style", "stock")  # какие описания просить у модели
    duration = 0.0
    for tries in range(1, max_tries + 1):
        if kind == "kids":
            gen = kids.generate_rhyme(article.title, client.generate_json, min_words, max_words, cfg.kids.max_attempts)
        else:
            gen = scriptgen.generate_script(
                article, client.generate_json, min_words, max_words,
                cfg.script.min_verified_ratio, cfg.script.max_attempts, visual_kind,
            )
        segments = narration.build_narration(gen.script.sentences, engine, wav)
        duration = render.wav_seconds(wav)
        words = len(" ".join(gen.script.sentences).split())
        if min_seconds <= duration <= max_seconds:
            break
        min_words, max_words = adjust_window(duration, words, min_seconds, max_seconds)
    else:
        raise PipelineError(
            "Не удалось уложить озвучку в %d-%d с за %d попыт. (последняя: %.0f с)"
            % (min_seconds, max_seconds, max_tries, duration)
        )
    captions = subtitles.make_captions(segments, words_per_chunk=3)
    ass = work / "subs.ass"
    ass.write_text(subtitles.to_ass(captions, cfg.video.width, cfg.video.height), encoding="utf-8")
    stock = total = 0
    credits: List[str] = []
    if visuals is None:  # без источника кадров: статичный градиентный фон
        render.render_video(wav, ass, out_path, cfg.video.width, cfg.video.height, cfg.video.fps)
    else:
        plan = scenes.plan_scenes(segments, gen.script.visuals, duration,
                                  default_query=getattr(visuals, "default_query", "cinematic mystery"))
        assets = visuals.assets_for(plan)
        if not any(a.path is not None for a in assets):  # серый градиент вместо ролика не отдаём как успех
            reasons = getattr(visuals, "problems", None) or []
            raise PipelineError("Ни для одной из %d сцен не нашлось фона%s"
                                % (len(assets), ": " + reasons[0][:300] if reasons else ""))
        extra = {}
        if kind == "kids":
            track = music.write_music_box(work / "music.wav", duration + MUSIC_TAIL, seed=article.title)
            extra = {"music": track, "music_volume": cfg.kids.music_volume}
        render.render_with_scenes(wav, ass, plan, [a.path for a in assets], out_path,
                                  cfg.video.width, cfg.video.height, cfg.video.fps, **extra)
        stock, total, credits = sum(1 for a in assets if a.path is not None), len(assets), visuals.credits(assets)
    info = render.probe(out_path)
    label = getattr(visuals, "scene_label", "стоковое видео") if visuals is not None else ""
    return VideoResult(out_path, info["duration"], words, tries, gen, article, stock, total, credits, label, kind)


def format_caption(result: Any, model_label: str, voice: str) -> str:
    """Подпись к видео в Telegram (лимит 1024 знака)."""
    def short(text: str, limit: int) -> str:
        return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"

    gen = result.gen
    if getattr(result, "kind", "stories") == "kids":
        text = (
            "%s\n\nТема: %s\nДлительность: %.0f с, слов: %d\nГолос: %s (тестовый), модель: %s"
            % (short(gen.script.title, 200), short(result.article.title, 120), result.duration, result.words,
               voice, short(model_label, 80))
        )
    else:
        text = (
            "%s\n\nТема: %s\nДлительность: %.0f с, слов: %d\nФакты подтверждены цитатами: %d из %d\n"
            "Источник: %s\nГолос: %s (тестовый), модель: %s"
            % (short(gen.script.title, 200), short(result.article.title, 120), result.duration, result.words,
               gen.verified, gen.total, result.article.url, voice, short(model_label, 80))
        )
    total = getattr(result, "total_scenes", 0)
    if total:
        label = getattr(result, "visual_label", "") or "стоковое видео"
        text += "\nФон: %s в %d из %d сцен" % (label, getattr(result, "stock_scenes", 0), total)
    if getattr(result, "kind", "stories") == "kids":
        text += "\nПри загрузке на YouTube не забудьте отметить «для детей»."
    return text
