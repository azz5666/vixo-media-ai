"""Загрузка и проверка config.yaml. Любая опечатка или неверный тип - понятная ошибка."""
from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any, List, Optional, Union

import yaml

AUTONOMY_MODES = ("manual_approval", "auto")
LLM_PROVIDERS = ("ollama", "gemini")
TTS_ENGINES = ("silero", "piper")


class ConfigError(ValueError):
    """Конфиг неверен: сообщение называет проблемный ключ."""


@dataclass
class ChannelConfig:
    name: str = "VIXO MEDIA AI"
    language: str = "ru"


@dataclass
class VideoConfig:
    min_seconds: int = 35
    max_seconds: int = 55
    width: int = 1080
    height: int = 1920
    fps: int = 30


@dataclass
class AutonomyConfig:
    mode: str = "manual_approval"
    min_source_count: int = 2
    max_videos_per_day: int = 2


@dataclass
class BudgetConfig:
    allow_paid_apis: bool = False


@dataclass
class LLMConfig:
    provider: str = "ollama"
    host: str = "http://localhost:11434"
    model: str = "auto"
    timeout_seconds: int = 600


@dataclass
class ScriptConfig:
    min_words: int = 85
    max_words: int = 125
    max_attempts: int = 3
    min_verified_ratio: float = 0.8
    max_source_chars: int = 4500


@dataclass
class VisualsConfig:
    # единый стиль всех ИИ-картинок ролика; «no text» нужно, потому что модель плохо рисует буквы
    image_style: str = "dark cinematic digital painting, dramatic lighting, rich detail, vertical composition, no text, no watermark"
    flux_steps: int = 4  # у FLUX schnell от 1 до 8 шагов; 4 - быстро и достаточно качественно


@dataclass
class KidsConfig:
    """Детский формат: стишок для малышей, своё окно длительности и мультяшный стиль картинок."""
    min_seconds: int = 30
    max_seconds: int = 45
    min_words: int = 55
    max_words: int = 90
    max_attempts: int = 3
    music_volume: float = 0.18  # громкость музыки относительно голоса, от 0 (нельзя) до 1
    image_style: str = ("bright cheerful children's book illustration, cute friendly animals and toys, soft pastel colors, "
                        "simple shapes, vertical composition, no text, no letters, no numbers, no logos, no real people")


@dataclass
class TTSConfig:
    engine: str = "silero"
    model: str = "v5_ru"
    voice: str = "xenia"


@dataclass
class PathsConfig:
    data_dir: str = "data"
    db_path: str = "data/vixo.db"
    output_dir: str = "data/output"
    logs_dir: str = "data/logs"


def _default_topics() -> List[str]:
    return ["real_stories", "mysteries", "millionaires", "incredible_events", "unusual_facts"]


@dataclass
class Config:
    channel: ChannelConfig = field(default_factory=ChannelConfig)
    video: VideoConfig = field(default_factory=VideoConfig)
    autonomy: AutonomyConfig = field(default_factory=AutonomyConfig)
    budget: BudgetConfig = field(default_factory=BudgetConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    script: ScriptConfig = field(default_factory=ScriptConfig)
    visuals: VisualsConfig = field(default_factory=VisualsConfig)
    kids: KidsConfig = field(default_factory=KidsConfig)
    tts: TTSConfig = field(default_factory=TTSConfig)
    paths: PathsConfig = field(default_factory=PathsConfig)
    topics: List[str] = field(default_factory=_default_topics)
    base_dir: Path = field(default_factory=lambda: Path(".").resolve())

    def path(self, rel: Union[str, Path]) -> Path:
        """Относительные пути считаются от папки с config.yaml, а не от текущей папки."""
        p = Path(rel)
        return p if p.is_absolute() else self.base_dir / p


_SECTIONS = {
    "channel": ChannelConfig,
    "video": VideoConfig,
    "autonomy": AutonomyConfig,
    "budget": BudgetConfig,
    "llm": LLMConfig,
    "script": ScriptConfig,
    "visuals": VisualsConfig,
    "kids": KidsConfig,
    "tts": TTSConfig,
    "paths": PathsConfig,
}


def _build_section(cls: Any, data: Any, where: str) -> Any:
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ConfigError("%s: ожидался словарь (mapping)" % where)
    known = {f.name for f in fields(cls)}
    unknown = sorted(set(data) - known)
    if unknown:
        raise ConfigError(
            "%s: неизвестные ключи %s (допустимые: %s)" % (where, ", ".join(map(str, unknown)), ", ".join(sorted(known)))
        )
    obj = cls()
    for key, value in data.items():
        default = getattr(obj, key)
        if isinstance(default, bool):
            ok = isinstance(value, bool)
        elif isinstance(default, float):
            ok = isinstance(value, (int, float)) and not isinstance(value, bool)
            if ok:
                value = float(value)
        elif isinstance(default, int):
            ok = isinstance(value, int) and not isinstance(value, bool)
        elif isinstance(default, str):
            ok = isinstance(value, str)
        else:
            ok = True
        if not ok:
            raise ConfigError(
                "%s.%s: неверный тип (%s), ожидался %s" % (where, key, type(value).__name__, type(default).__name__)
            )
        setattr(obj, key, value)
    return obj


def _validate(cfg: Config) -> None:
    v = cfg.video
    for name in ("min_seconds", "max_seconds", "width", "height", "fps"):
        if getattr(v, name) <= 0:
            raise ConfigError("video.%s: должно быть больше нуля" % name)
    if v.max_seconds <= v.min_seconds:
        raise ConfigError("video.max_seconds должно быть больше video.min_seconds")
    if cfg.autonomy.mode not in AUTONOMY_MODES:
        raise ConfigError("autonomy.mode: допустимо %s, получено %r" % (AUTONOMY_MODES, cfg.autonomy.mode))
    if cfg.autonomy.min_source_count < 1:
        raise ConfigError("autonomy.min_source_count: нужен минимум 1 источник")
    if cfg.autonomy.max_videos_per_day < 1:
        raise ConfigError("autonomy.max_videos_per_day: должно быть минимум 1")
    if cfg.llm.provider not in LLM_PROVIDERS:
        raise ConfigError("llm.provider: допустимо %s, получено %r" % (LLM_PROVIDERS, cfg.llm.provider))
    if cfg.tts.engine not in TTS_ENGINES:
        raise ConfigError("tts.engine: допустимо %s, получено %r" % (TTS_ENGINES, cfg.tts.engine))
    sc = cfg.script
    if sc.min_words <= 0 or sc.max_words <= sc.min_words:
        raise ConfigError("script.max_words должно быть больше script.min_words, а оба больше нуля")
    if not 0 < sc.min_verified_ratio <= 1:
        raise ConfigError("script.min_verified_ratio: должно быть больше 0 и не больше 1")
    if sc.max_attempts < 1:
        raise ConfigError("script.max_attempts: должно быть минимум 1")
    if sc.max_source_chars < 500:
        raise ConfigError("script.max_source_chars: минимум 500 знаков")
    if not cfg.visuals.image_style.strip():
        raise ConfigError("visuals.image_style: не может быть пустым")
    if not 1 <= cfg.visuals.flux_steps <= 8:
        raise ConfigError("visuals.flux_steps: от 1 до 8")
    kd = cfg.kids
    if kd.min_seconds <= 0 or kd.max_seconds <= kd.min_seconds:
        raise ConfigError("kids.max_seconds должно быть больше kids.min_seconds, а оба больше нуля")
    if kd.min_words <= 0 or kd.max_words <= kd.min_words:
        raise ConfigError("kids.max_words должно быть больше kids.min_words, а оба больше нуля")
    if kd.max_attempts < 1:
        raise ConfigError("kids.max_attempts: должно быть минимум 1")
    if not 0 < kd.music_volume <= 1:
        raise ConfigError("kids.music_volume: должно быть больше 0 и не больше 1")
    if not kd.image_style.strip():
        raise ConfigError("kids.image_style: не может быть пустым")
    if cfg.llm.timeout_seconds < 10:
        raise ConfigError("llm.timeout_seconds: минимум 10 секунд")
    if not cfg.channel.language.strip():
        raise ConfigError("channel.language: не может быть пустым")
    if not cfg.topics or not all(isinstance(t, str) and t.strip() for t in cfg.topics):
        raise ConfigError("topics: нужен непустой список непустых строк")


def config_from_dict(raw: Any, base_dir: Optional[Path] = None) -> Config:
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ConfigError("Верхний уровень конфига должен быть словарём (mapping)")
    allowed = set(_SECTIONS) | {"topics"}
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise ConfigError("Неизвестные ключи верхнего уровня: %s (допустимые: %s)" % (", ".join(map(str, unknown)), ", ".join(sorted(allowed))))
    cfg = Config(base_dir=(base_dir or Path(".")).resolve())
    for name, cls in _SECTIONS.items():
        setattr(cfg, name, _build_section(cls, raw.get(name), name))
    if "topics" in raw:
        topics = raw["topics"]
        if not isinstance(topics, list):
            raise ConfigError("topics: ожидался список")
        cfg.topics = topics
    _validate(cfg)
    return cfg


def load_config(path: Union[str, Path, None] = None) -> Config:
    path = Path(path) if path is not None else Path("config.yaml")
    if not path.is_file():
        raise ConfigError("Файл конфига не найден: %s" % path)
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError("Не удалось разобрать %s: %s" % (path.name, exc))
    return config_from_dict(raw, base_dir=path.resolve().parent)
