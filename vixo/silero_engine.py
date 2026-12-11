"""Голос Silero (нейросеть, работает на процессоре). Тяжёлые зависимости подключаются только при создании.

ВАЖНО: модель v5_ru распространяется под некоммерческой лицензией (CC BY-NC). Для канала с монетизацией
нужно перейти на движок с подходящей лицензией - это отдельное решение перед запуском канала.
"""
from __future__ import annotations

import os
import re
import shutil
import urllib.request
from pathlib import Path
from typing import List, Union

_MODEL_URL = "https://models.silero.ai/models/tts/ru/%s.pt"
_MODEL_ID = re.compile(r"^[a-z0-9_]+$")

# Русские голоса модели v5_ru (по описанию Silero)
SPEAKERS = ("aidar", "baya", "kseniya", "xenia", "eugene")


def model_url(model_id: str) -> str:
    if not _MODEL_ID.match(model_id):
        raise ValueError("Недопустимый идентификатор модели: %r" % model_id)
    return _MODEL_URL % model_id


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(".part")
    try:
        with urllib.request.urlopen(url, timeout=120) as response, open(part, "wb") as handle:
            shutil.copyfileobj(response, handle)
    except OSError as exc:
        raise RuntimeError("Не удалось скачать модель Silero: %s" % exc.__class__.__name__) from None
    part.replace(dest)


class SileroEngine:
    sample_rate = 48000

    def __init__(self, model_id: str = "v5_ru", speaker: str = "xenia", cache_dir: Union[str, Path] = "data/models"):
        if speaker not in SPEAKERS:
            raise ValueError("Неизвестный голос %r (доступны: %s)" % (speaker, ", ".join(SPEAKERS)))
        try:
            import torch
        except ImportError:
            raise RuntimeError("Для озвучки Silero нужен PyTorch: pip install torch") from None
        url = model_url(model_id)
        model_path = Path(cache_dir) / (model_id + ".pt")
        if not model_path.is_file():
            _download(url, model_path)
        torch.set_num_threads(os.cpu_count() or 2)
        self._model = torch.package.PackageImporter(str(model_path)).load_pickle("tts_models", "model")
        self._model.to(torch.device("cpu"))
        self.speaker = speaker  # можно менять между фразами

    def synthesize(self, sentence: str) -> List[int]:
        audio = self._model.apply_tts(text=sentence, speaker=self.speaker, sample_rate=self.sample_rate)
        return (audio.clamp(-1, 1) * 32767).short().tolist()
