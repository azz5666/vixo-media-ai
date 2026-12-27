"""Pixel pilot (owner 27.12): "When the charger is 1 meter too short". One-off B7-style pixel trial.

Picture and sound were rendered once in code (180x320 pixel grid, 8x nearest -> 1440x2560) and are stored here
as picture.mp4 / mix.wav; this module only replays them through the normal build -> publish pipeline.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.io import wavfile

import stickman.engine  # noqa: F401
import sound as S  # noqa: E402

HERE = Path(__file__).resolve().parent
FPS, DURATION = 24, 11.0
_W, _H = 1440, 2560


def _frame(i):
    """One frame on demand (keeps memory low in parallel build workers)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(HERE / "picture.mp4"), "-vf", "select=eq(n\\,%d)" % i,
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(_H, _W, 3)


def state(t):
    return {}


def frame(t, width=1440):
    im = Image.fromarray(_frame(min(int(FPS * DURATION) - 1, int(t * FPS + 1e-6))))
    if width != _W:
        im = im.resize((width, round(width * 16 / 9)), Image.Resampling.NEAREST)
    return im


def build_audio(out_dir):
    S.reset(DURATION, 20261227)
    sr, x = wavfile.read(HERE / "mix.wav")
    x = x.astype(np.float64) / 32768.0
    fx = S.bus()
    n = min(len(fx), len(x))
    fx[:n] = x[:n]
    S.CUES.append(dict(time=0.0, name="pixel trial mix: beeps, plug clicks, cable yank, creak, 2% ding, stick logo, chiptune",
                       layer="fx"))
    return S.master(fx, S.bus(), S.bus(), out_dir, target=-14.5)
