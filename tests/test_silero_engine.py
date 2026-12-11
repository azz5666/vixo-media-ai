import sys

import pytest


def test_missing_pytorch_gives_an_actionable_error(monkeypatch):
    """Ловит: непонятный ImportError вместо подсказки, что поставить."""
    monkeypatch.setitem(sys.modules, "torch", None)  # import torch -> ImportError
    from vixo.silero_engine import SileroEngine

    with pytest.raises(RuntimeError, match="torch"):
        SileroEngine()


def test_model_download_only_accepts_https_urls():
    from vixo.silero_engine import model_url

    assert model_url("v5_ru").startswith("https://")
    with pytest.raises(ValueError):
        model_url("../../etc/passwd")


def test_unknown_speaker_is_rejected_before_anything_heavy_is_loaded(monkeypatch):
    """Ловит: опечатку в имени голоса, которая вылезает только после скачивания модели."""
    monkeypatch.setitem(sys.modules, "torch", None)
    from vixo.silero_engine import SileroEngine

    with pytest.raises(ValueError, match="голос"):
        SileroEngine(speaker="xenya")


def test_all_known_speakers_are_listed():
    from vixo.silero_engine import SPEAKERS

    assert SPEAKERS == ("aidar", "baya", "kseniya", "xenia", "eugene")
