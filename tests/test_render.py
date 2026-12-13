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


# ---------- сцены с видеоклипами ----------

import subprocess  # noqa: E402

from vixo import scenes as scenes_mod  # noqa: E402
from vixo.narration import Segment  # noqa: E402


def make_test_clip(path, size, seconds, fps=10):
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
         "-i", "testsrc2=size=%s:rate=%d:duration=%s" % (size, fps, seconds),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )
    return path


def frame_count(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
         "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return int(out.strip())


@needs_ffmpeg
def test_horizontal_clip_is_cropped_to_the_vertical_frame_with_the_exact_frame_count(tmp_path):
    src = make_test_clip(tmp_path / "wide.mp4", "320x180", 3)
    out = render.render_scene(src, 25, tmp_path / "s.mp4", 90, 160, 10, background=None)
    info = render.probe(out)
    assert (info["width"], info["height"]) == (90, 160)
    assert frame_count(out) == 25


@needs_ffmpeg
def test_short_clip_is_looped_to_fill_a_longer_scene(tmp_path):
    src = make_test_clip(tmp_path / "short.mp4", "180x320", 1)  # 10 кадров
    out = render.render_scene(src, 35, tmp_path / "s.mp4", 90, 160, 10, background=None)
    assert frame_count(out) == 35


@needs_ffmpeg
def test_scene_without_a_clip_falls_back_to_the_gradient(tmp_path):
    bg = render.make_background(tmp_path / "bg.png", 90, 160)
    out = render.render_scene(None, 12, tmp_path / "s.mp4", 90, 160, 10, background=bg)
    info = render.probe(out)
    assert (info["width"], info["height"]) == (90, 160)
    assert frame_count(out) == 12


@needs_ffmpeg
def test_full_render_with_scenes_matches_the_audio_length(tmp_path):
    """Ловит: рассинхрон картинки и звука после склейки сцен."""
    wav = tmp_path / "n.wav"
    segments = build_narration(["Первая короткая фраза.", "Вторая фраза чуть длиннее.", "Третья."], ToneEngine(), wav)
    seconds = render.wav_seconds(wav)
    plan = scenes_mod.plan_scenes(segments, ["a", "b", "c"], total=seconds)
    ass = tmp_path / "subs.ass"
    ass.write_text(subtitles.to_ass(subtitles.make_captions(segments, 3), 90, 160), encoding="utf-8")
    clip_a = make_test_clip(tmp_path / "a.mp4", "180x320", 5)
    clip_b = make_test_clip(tmp_path / "b.mp4", "320x180", 5)
    out = render.render_with_scenes(wav, ass, plan, [clip_a, None, clip_b], tmp_path / "out.mp4", 90, 160, 10)
    info = render.probe(out)
    assert (info["width"], info["height"]) == (90, 160)
    assert info["has_audio"] is True
    assert info["duration"] == pytest.approx(seconds, abs=0.3)
    assert abs(frame_count(out) - round(seconds * 10)) <= 1


def test_scene_and_clip_lists_of_different_length_are_rejected(tmp_path):
    """Ловит: сдвиг роликов относительно фраз, если списки разной длины."""
    wav = tmp_path / "n.wav"
    segments = build_narration(["Первая фраза.", "Вторая фраза?"], ToneEngine(), wav)
    plan = scenes_mod.plan_scenes(segments, ["a", "b"], total=render.wav_seconds(wav))
    ass = tmp_path / "subs.ass"
    ass.write_text(subtitles.to_ass([], 90, 160), encoding="utf-8")
    with pytest.raises(render.RenderError, match="не совпадает"):
        render.render_with_scenes(wav, ass, plan, [None], tmp_path / "out.mp4", 90, 160, 10)


# ---------- картинки со сдвигом и приближением ----------

def make_test_image(path, size="200x200"):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc2=size=%s:rate=1:duration=1" % size, "-frames:v", "1", str(path)], check=True)
    return path


@needs_ffmpeg
@pytest.mark.parametrize("motion", [0, 1, 2, 3])
def test_image_scene_has_exact_size_and_frames_for_every_motion(tmp_path, motion):
    """Ловит: сбой одного из четырёх вариантов движения камеры (приближение, отдаление, сдвиги)."""
    img = make_test_image(tmp_path / "pic.png")
    out = render.render_scene(img, 30, tmp_path / "s.mp4", 90, 160, 10, background=None, motion=motion)
    info = render.probe(out)
    assert (info["width"], info["height"]) == (90, 160)
    assert frame_count(out) == 30


def gray_frame(video, seconds, width=90, height=160):
    """Кадр в оттенках серого как сырые байты: по ним можно честно измерить, насколько картинка изменилась."""
    return subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(seconds), "-i", str(video), "-frames:v", "1",
         "-f", "rawvideo", "-pix_fmt", "gray", "-s", "%dx%d" % (width, height), "-"],
        capture_output=True, check=True,
    ).stdout


def mean_abs_diff(a, b):
    assert len(a) == len(b) and a
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


@needs_ffmpeg
@pytest.mark.parametrize("motion", [0, 1, 2, 3])
def test_every_camera_motion_really_moves_the_picture(tmp_path, motion):
    """Ловит: «движение», которое на деле стоит на месте (разницу от сжатия видео отсекает порог)."""
    img = make_test_image(tmp_path / "pic.png")
    out = render.render_scene(img, 30, tmp_path / "s.mp4", 90, 160, 10, background=None, motion=motion)
    assert mean_abs_diff(gray_frame(out, 0), gray_frame(out, 2.8)) > 4.0


@needs_ffmpeg
def test_a_still_video_clip_does_not_trip_the_motion_threshold(tmp_path):
    """Контроль порога: неподвижная картинка без движения камеры должна давать малую разницу."""
    still = tmp_path / "still.mp4"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-loop", "1", "-framerate", "10", "-i",
                    str(make_test_image(tmp_path / "pic.png")), "-t", "3", "-vf", "scale=90:160", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(still)], check=True)
    assert mean_abs_diff(gray_frame(still, 0), gray_frame(still, 2.8)) < 4.0


@needs_ffmpeg
def test_wide_picture_is_covered_not_stretched(tmp_path):
    img = make_test_image(tmp_path / "wide.png", size="320x180")
    out = render.render_scene(img, 10, tmp_path / "s.mp4", 90, 160, 10, background=None, motion=2)
    assert (render.probe(out)["width"], render.probe(out)["height"]) == (90, 160)


@needs_ffmpeg
def test_full_render_mixes_pictures_and_video_clips(tmp_path):
    wav = tmp_path / "n.wav"
    segments = build_narration(["Первая короткая фраза.", "Вторая фраза чуть длиннее.", "Третья?"], ToneEngine(), wav)
    seconds = render.wav_seconds(wav)
    plan = scenes_mod.plan_scenes(segments, ["a", "b", "c"], total=seconds)
    ass = tmp_path / "subs.ass"
    ass.write_text(subtitles.to_ass(subtitles.make_captions(segments, 3), 90, 160), encoding="utf-8")
    img = make_test_image(tmp_path / "pic.jpg")
    clip = make_test_clip(tmp_path / "a.mp4", "180x320", 5)
    out = render.render_with_scenes(wav, ass, plan, [img, clip, img], tmp_path / "out.mp4", 90, 160, 10)
    info = render.probe(out)
    assert (info["width"], info["height"]) == (90, 160)
    assert info["duration"] == pytest.approx(seconds, abs=0.3)
    assert abs(frame_count(out) - round(seconds * 10)) <= 1


# ---------- музыка под голосом ----------

def compose(**over):
    args = dict(joined="j.mp4", audio="a.wav", ass_name="subs.ass", out="o.mp4", fps=30, duration=40.0)
    args.update(over)
    return render.build_compose_cmd(**args)


def graph(cmd):
    return cmd[cmd.index("-filter_complex") + 1]


def test_compose_without_music_keeps_two_inputs_and_no_mixing():
    cmd = compose()
    assert cmd.count("-i") == 2
    assert "amix" not in graph(cmd)
    assert "loudnorm" in graph(cmd)


def test_compose_with_music_adds_a_third_input_and_mixes_it_quietly_under_the_voice():
    cmd = compose(music="m.wav", music_volume=0.18)
    g = graph(cmd)
    assert cmd.count("-i") == 3 and cmd[cmd.index("m.wav") - 1] == "-i"
    assert "[2:a]volume=0.18" in g
    assert "amix=inputs=2:duration=first" in g
    assert g.index("amix") < g.index("loudnorm")  # общая громкость выравнивается уже после смешивания
    assert "normalize=" not in g  # у ffmpeg 6.1 на раннере такой опции нет


@pytest.mark.parametrize("volume", [0, -0.1, 1.5])
def test_music_volume_outside_zero_to_one_is_rejected(volume):
    with pytest.raises(ValueError, match="музык"):
        compose(music="m.wav", music_volume=volume)


def audio_rms(video, start, length, ffmpeg="ffmpeg"):
    """Среднеквадратичная громкость куска звука (0..32767)."""
    import math
    from array import array
    raw = subprocess.run([ffmpeg, "-v", "error", "-ss", str(start), "-t", str(length), "-i", str(video), "-f", "s16le",
                          "-ac", "1", "-ar", "8000", "-"], capture_output=True, check=True).stdout
    samples = array("h")
    samples.frombytes(raw[: len(raw) // 2 * 2])
    return math.sqrt(sum(s * s for s in samples) / max(1, len(samples)))


@needs_ffmpeg
def test_music_is_audible_where_the_voice_is_silent_and_the_length_stays_the_voice_length(tmp_path):
    """Ловит: музыка не подмешалась (тишина в паузах) или удлинила ролик сверх озвучки."""
    from vixo.music import write_music_box
    wav = tmp_path / "n.wav"
    segments = build_narration(["Первая короткая фраза.", "Вторая фраза."], ToneEngine(), wav, tail=1.5)
    seconds = render.wav_seconds(wav)
    plan = scenes_mod.plan_scenes(segments, ["a", "b"], total=seconds)
    ass = tmp_path / "subs.ass"
    ass.write_text(subtitles.to_ass(subtitles.make_captions(segments, 3), 90, 160), encoding="utf-8")
    music = write_music_box(tmp_path / "m.wav", seconds + 1.0, "тест")
    plain = render.render_with_scenes(wav, ass, plan, [None, None], tmp_path / "plain.mp4", 90, 160, 10)
    mixed = render.render_with_scenes(wav, ass, plan, [None, None], tmp_path / "mixed.mp4", 90, 160, 10,
                                      music=music, music_volume=0.3)
    quiet_start = seconds - 1.0  # хвост озвучки без голоса
    assert audio_rms(plain, quiet_start, 0.8) < 30
    assert audio_rms(mixed, quiet_start, 0.8) > 300
    assert render.probe(mixed)["duration"] == pytest.approx(seconds, abs=0.3)


def test_a_missing_music_file_is_a_render_error(tmp_path):
    wav = tmp_path / "n.wav"
    segments = build_narration(["Фраза."], ToneEngine(), wav)
    ass = tmp_path / "subs.ass"
    ass.write_text(subtitles.to_ass(subtitles.make_captions(segments, 3), 90, 160), encoding="utf-8")
    plan = scenes_mod.plan_scenes(segments, ["a"], total=render.wav_seconds(wav))
    with pytest.raises(render.RenderError, match="музык"):
        render.render_with_scenes(wav, ass, plan, [None], tmp_path / "o.mp4", 90, 160, 10, music=tmp_path / "нет.wav")
