import pytest

from vixo.config import ConfigError, load_config


def write(tmp_path, text):
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_empty_config_keeps_the_user_constraints(tmp_path):
    """Ловит: дефолты, которые молча разрешают платные API или меняют окно 35-55 сек."""
    cfg = load_config(write(tmp_path, "{}\n"))
    assert cfg.budget.allow_paid_apis is False
    assert (cfg.video.min_seconds, cfg.video.max_seconds) == (35, 55)
    assert (cfg.video.width, cfg.video.height) == (1080, 1920)
    assert cfg.autonomy.mode == "manual_approval"


def test_overrides_apply_and_untouched_values_keep_defaults(tmp_path):
    """Ловит: частичный конфиг, который затирает остальные значения секции."""
    cfg = load_config(write(tmp_path, "video:\n  max_seconds: 50\nautonomy:\n  mode: auto\n"))
    assert cfg.video.max_seconds == 50
    assert cfg.video.min_seconds == 35
    assert cfg.autonomy.mode == "auto"


@pytest.mark.parametrize(
    "text, fragment",
    [
        ("video:\n  min_seconds: 60\n  max_seconds: 40\n", "max_seconds"),
        ("video:\n  max_second: 50\n", "max_second"),  # опечатка в ключе
        ("video:\n  max_seconds: '55'\n", "max_seconds"),  # строка вместо числа
        ("video:\n  fps: true\n", "fps"),  # bool не должен сходить за int
        ("budget:\n  allow_paid_apis: 'false'\n", "allow_paid_apis"),  # строка 'false' истинна
        ("autonomy:\n  mode: yolo\n", "mode"),
        ("autonomy:\n  min_source_count: 0\n", "min_source_count"),
        ("topics: []\n", "topics"),
        ("colour: red\n", "colour"),  # неизвестный ключ верхнего уровня
        ("- just\n- a list\n", "mapping"),
        ("video: [unclosed\n", "config.yaml"),  # битый YAML
        ("script:\n  min_words: 130\n  max_words: 100\n", "max_words"),
        ("llm:\n  provider: openai\n", "provider"),
        ("visuals:\n  flux_steps: 9\n", "flux_steps"),
        ("visuals:\n  image_style: \"  \"\n", "image_style"),
        ("script:\n  min_verified_ratio: 1.5\n", "min_verified_ratio"),
        ("script:\n  max_attempts: 0\n", "max_attempts"),
    ],
)
def test_invalid_config_is_rejected_and_names_the_problem(tmp_path, text, fragment):
    """Ловит: опечатки и неверные типы, которые тихо превращаются в неверное поведение."""
    with pytest.raises(ConfigError, match=fragment):
        load_config(write(tmp_path, text))


def test_missing_file_is_a_config_error(tmp_path):
    with pytest.raises(ConfigError, match="config.yaml"):
        load_config(tmp_path / "config.yaml")


def test_relative_paths_resolve_against_the_config_directory(tmp_path):
    """Ловит: пути, зависящие от того, из какой папки запустили команду."""
    cfg = load_config(write(tmp_path, "{}\n"))
    assert cfg.path(cfg.paths.db_path) == tmp_path.resolve() / "data" / "vixo.db"
    assert cfg.path("/abs/place.db").as_posix() == "/abs/place.db"


def test_default_image_style_forbids_text_in_pictures(tmp_path):
    cfg = load_config(write(tmp_path, "{}\n"))
    assert "no text" in cfg.visuals.image_style
    assert cfg.visuals.flux_steps == 4


def test_kids_defaults_match_the_design(tmp_path):
    cfg = load_config(write(tmp_path, "{}\n"))
    kids = cfg.kids
    assert (kids.min_seconds, kids.max_seconds) == (30, 45)
    assert (kids.min_words, kids.max_words, kids.max_attempts) == (55, 90, 3)
    assert kids.music_volume == 0.18
    assert "no text" in kids.image_style and "no real people" in kids.image_style


@pytest.mark.parametrize(
    "text, fragment",
    [
        ("kids:\n  min_seconds: 45\n  max_seconds: 30\n", "kids.max_seconds"),
        ("kids:\n  min_words: 90\n  max_words: 55\n", "kids.max_words"),
        ("kids:\n  music_volume: 0\n", "kids.music_volume"),
        ("kids:\n  music_volume: 1.5\n", "kids.music_volume"),
        ("kids:\n  image_style: \"  \"\n", "kids.image_style"),
        ("kids:\n  max_attempts: 0\n", "kids.max_attempts"),
    ],
)
def test_invalid_kids_values_are_rejected_and_name_the_problem(tmp_path, text, fragment):
    """Ловит: детские настройки без проверки - ролик без музыки или с пустым стилем картинок."""
    with pytest.raises(ConfigError, match=fragment):
        load_config(write(tmp_path, text))
