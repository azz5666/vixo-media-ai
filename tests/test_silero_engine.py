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
