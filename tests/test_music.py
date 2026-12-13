import math
import wave
from array import array

import pytest

from vixo.music import _note, write_music_box

RATE = 24000


def read(path):
    with wave.open(str(path), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, RATE)
        data = array("h")
        data.frombytes(w.readframes(w.getnframes()))
        return data


def test_file_length_matches_the_requested_seconds(tmp_path):
    out = write_music_box(tmp_path / "m.wav", 6.5, "зверята")
    assert out == tmp_path / "m.wav"
    assert len(read(out)) == math.ceil(6.5 * RATE)


def test_same_seed_gives_the_same_file_and_other_seeds_differ(tmp_path):
    """Ловит: музыка, которая меняется между запусками одной темы, или одинаковая для всех тем."""
    a = write_music_box(tmp_path / "a.wav", 4, "зверята").read_bytes()
    b = write_music_box(tmp_path / "b.wav", 4, "зверята").read_bytes()
    c = write_music_box(tmp_path / "c.wav", 4, "цвета").read_bytes()
    assert a == b
    assert a != c


@pytest.mark.parametrize("seconds", [0, -1, 120.5, float("nan")])
def test_impossible_durations_are_errors(tmp_path, seconds):
    with pytest.raises(ValueError, match="длительн"):
        write_music_box(tmp_path / "m.wav", seconds)
    assert not (tmp_path / "m.wav").exists()


def test_the_peak_is_audible_and_never_clips(tmp_path):
    samples = read(write_music_box(tmp_path / "m.wav", 8, "x"))
    peak = max(abs(s) for s in samples)
    assert 0.05 * 32767 < peak <= 0.6 * 32767


def test_the_melody_plays_through_the_whole_clip_without_long_silences(tmp_path):
    """Ловит: музыка, которая замолкает посреди ролика (ноты кончились раньше времени)."""
    samples = read(write_music_box(tmp_path / "m.wav", 12, "x"))
    window = RATE // 4
    quiet_run = longest = 0
    for start in range(0, len(samples) - window, window):
        loud = max(abs(s) for s in samples[start:start + window])
        quiet_run = quiet_run + 1 if loud < 200 else 0
        longest = max(longest, quiet_run)
    assert longest <= 4  # не дольше секунды


def test_the_end_fades_out_instead_of_cutting_off(tmp_path):
    samples = read(write_music_box(tmp_path / "m.wav", 6, "x"))
    assert abs(samples[-1]) < 100
    assert max(abs(s) for s in samples[-RATE // 20:]) < max(abs(s) for s in samples) * 0.1


def test_a_single_note_rings_and_fades_like_a_music_box():
    """Ловит: ноты без затухания сливаются в ровно гудящий аккорд вместо мелодии шкатулки."""
    note = _note(440.0, RATE)
    tenth = len(note) // 10

    def rms(part):
        return math.sqrt(sum(v * v for v in part) / len(part))

    assert rms(note[:tenth]) > 10 * rms(note[-tenth:])
