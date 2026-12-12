"""Полный конвейер одного ролика: статья -> сценарий -> озвучка -> субтитры -> видео 9:16."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Tuple, Union

from vixo import narration, render, scriptgen, subtitles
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


def adjust_window(duration: float, words: int, min_seconds: float, max_seconds: float) -> Tuple[int, int]:
    """Новое окно длины сценария в словах по реально измеренной скорости голоса (секунды на слово, с паузами)."""
    rate = duration / max(words, 1)
    target_words = (min_seconds + max_seconds) / 2.0 / rate
    low = max(20, int(round(target_words * 0.9)))
    high = max(low + 10, int(round(target_words * 1.1)))
    return low, high


def make_video(
    article: Article,
    client: Any,
    engine: Any,
    cfg: Config,
    out_path: Union[str, Path],
    max_tries: int = 3,
) -> VideoResult:
    """Пишет сценарий, озвучивает и собирает видео. Если озвучка не укладывается в окно длительности,
    просит сценарий другой длины, пересчитанной по скорости голоса."""
    out_path = Path(out_path)
    work = out_path.parent / "work"
    work.mkdir(parents=True, exist_ok=True)
    wav = work / "narration.wav"
    min_words, max_words = cfg.script.min_words, cfg.script.max_words
    duration = 0.0
    for tries in range(1, max_tries + 1):
        gen = scriptgen.generate_script(
            article, client.generate_json, min_words, max_words,
            cfg.script.min_verified_ratio, cfg.script.max_attempts,
        )
        segments = narration.build_narration(gen.script.sentences, engine, wav)
        duration = render.wav_seconds(wav)
        words = len(" ".join(gen.script.sentences).split())
        if cfg.video.min_seconds <= duration <= cfg.video.max_seconds:
            break
        min_words, max_words = adjust_window(duration, words, cfg.video.min_seconds, cfg.video.max_seconds)
    else:
        raise PipelineError(
            "Не удалось уложить озвучку в %d-%d с за %d попыт. (последняя: %.0f с)"
            % (cfg.video.min_seconds, cfg.video.max_seconds, max_tries, duration)
        )
    captions = subtitles.make_captions(segments, words_per_chunk=3)
    ass = work / "subs.ass"
    ass.write_text(subtitles.to_ass(captions, cfg.video.width, cfg.video.height), encoding="utf-8")
    render.render_video(wav, ass, out_path, cfg.video.width, cfg.video.height, cfg.video.fps)
    info = render.probe(out_path)
    return VideoResult(out_path, info["duration"], words, tries, gen, article)


def format_caption(result: Any, model_label: str, voice: str) -> str:
    """Подпись к видео в Telegram (лимит 1024 знака)."""
    def short(text: str, limit: int) -> str:
        return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"

    gen = result.gen
    return (
        "%s\n\nТема: %s\nДлительность: %.0f с, слов: %d\nФакты подтверждены цитатами: %d из %d\n"
        "Источник: %s\nГолос: %s (тестовый), модель: %s"
        % (short(gen.script.title, 200), short(result.article.title, 120), result.duration, result.words,
           gen.verified, gen.total, result.article.url, voice, short(model_label, 80))
    )
