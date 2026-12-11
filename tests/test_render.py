import shutil
import wave

import pytest

from vixo import render, subtitles
from vixo.narration import ToneEngine, build_narration

needs_ffmpeg = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="нужны ffmpeg и ffprobe"
)


def base_cmd(**over):
    args = dict(background="bg.png", audio="a.wav", ass_name="subs.ass", out="o.mp4",
                width=1080, height=1920, fps=30, duration=40.0)
    args.update(over)
    return render.build_render_cmd(**args)


def test_command_matches_the_youtube_shorts_requirements():
    cmd = base_cmd()
    fc = cmd[cmd.index("-filter_complex") + 1]
    assert "libx264" in cmd
    assert cmd[cmd.index("-pix_fmt") + 1] == "yuv420p"
    assert "+faststart" in cmd
    assert cmd[cmd.index("-t") + 1] == "40.000"
    assert "crop=1080:1920" in fc
    assert "subtitles=subs.ass" in fc
    assert "loudnorm" in fc


@pytest.mark.parametrize("name", ["a:b.ass", "my subs.ass", "x'y.ass", "../subs.ass"])
def test_subtitle_file_name_with_special_characters_is_rejected(name):
    """Ловит: имя файла, ломающее или подменяющее фильтр ffmpeg."""
    with pytest.raises(ValueError):
        base_cmd(ass_name=name)


@needs_ffmpeg
def test_render_makes_a_vertical_h264_video_with_audio_of_matching_length(tmp_path):
    wav = tmp_path / "n.wav"
    segments = build_narration(["Это короткий тест.", "Вторая фраза для проверки."], ToneEngine(), wav)
    ass = tmp_path / "subs.ass"
    ass.write_text(subtitles.to_ass(subtitles.make_captions(segments, 3), 270, 480), encoding="utf-8")
    out = render.render_video(wav, ass, tmp_path / "out.mp4", width=270, height=480, fps=12)
    info = render.probe(out)
    with wave.open(str(wav), "rb") as w:
        wav_seconds = w.getnframes() / w.getframerate()
    assert (info["width"], info["height"]) == (270, 480)
    assert info["video_codec"] == "h264"
    assert info["pix_fmt"] == "yuv420p"
    assert info["has_audio"] is True
    assert info["duration"] == pytest.approx(wav_seconds, abs=0.3)


@needs_ffmpeg
def test_missing_audio_is_a_render_error_not_a_crash(tmp_path):
    ass = tmp_path / "subs.ass"
    ass.write_text(subtitles.to_ass([], 270, 480), encoding="utf-8")
    with pytest.raises(render.RenderError):
        render.render_video(tmp_path / "nope.wav", ass, tmp_path / "out.mp4", width=270, height=480, fps=12)


@needs_ffmpeg
def test_wav_is_converted_to_an_m4a_container_telegram_accepts(tmp_path):
    wav = tmp_path / "n.wav"
    build_narration(["Короткий пример голоса."], ToneEngine(), wav)
    out = render.to_m4a(wav, tmp_path / "sample.m4a")
    data = out.read_bytes()
    assert data[4:8] == b"ftyp"  # так начинается контейнер MP4/M4A


@needs_ffmpeg
def test_converting_a_missing_wav_is_a_render_error(tmp_path):
    with pytest.raises(render.RenderError):
        render.to_m4a(tmp_path / "nope.wav", tmp_path / "x.m4a")
