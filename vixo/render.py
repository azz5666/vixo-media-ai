"""Сборка вертикального видео 9:16 через ffmpeg: фон, озвучка, субтитры, нормализация громкости."""
from __future__ import annotations

import json
import re
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from vixo import scenes as scenes_mod

_SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]+$")
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")


class RenderError(RuntimeError):
    """Не удалось собрать или проверить видео."""


def build_background_cmd(path: Union[str, Path], width: int, height: int, ffmpeg: str = "ffmpeg") -> List[str]:
    """Один кадр с вертикальным градиентом, чуть больше экрана, чтобы фон мог плавно «дрейфовать»."""
    bw = int(width * 1.15) // 2 * 2
    bh = int(height * 1.15) // 2 * 2
    return [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "color=c=black:s=%dx%d:d=1" % (bw, bh),
        "-vf", "format=gbrp,geq=r='18+52*Y/H':g='14+16*Y/H':b='48+60*Y/H'",
        "-frames:v", "1", str(path),
    ]


def build_render_cmd(
    background: Union[str, Path],
    audio: Union[str, Path],
    ass_name: str,
    out: Union[str, Path],
    width: int,
    height: int,
    fps: int,
    duration: float,
    ffmpeg: str = "ffmpeg",
) -> List[str]:
    # имя файла субтитров попадает внутрь строки фильтра, поэтому допускаем только безопасные символы
    if not _SAFE_NAME.match(ass_name):
        raise ValueError("Недопустимое имя файла субтитров: %r" % ass_name)
    amp_x, amp_y = round(width * 0.04), round(height * 0.03)
    video = (
        "[0:v]crop=%d:%d:x='(in_w-out_w)/2+sin(t/3)*%d':y='(in_h-out_h)/2+cos(t/4)*%d',"
        "subtitles=%s,format=yuv420p[v]" % (width, height, amp_x, amp_y, ass_name)
    )
    audio_chain = "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo[a]"
    return [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", str(fps), "-i", str(background),
        "-i", str(audio),
        "-filter_complex", video + ";" + audio_chain,
        "-map", "[v]", "-map", "[a]",
        "-t", "%.3f" % duration,
        "-r", str(fps),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart",
        str(out),
    ]


def _run(cmd: List[str], cwd: Path, timeout: int = 900) -> str:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(cwd), timeout=timeout)
    except FileNotFoundError:
        raise RenderError("Не найден %s: установи ffmpeg" % cmd[0]) from None
    except subprocess.TimeoutExpired:
        raise RenderError("%s не уложился в %d секунд" % (cmd[0], timeout)) from None
    if proc.returncode != 0:
        raise RenderError("%s завершился с ошибкой: %s" % (Path(cmd[0]).name, (proc.stderr or "").strip()[-600:]))
    return proc.stdout


def _wav_seconds(path: Path) -> float:
    try:
        with wave.open(str(path), "rb") as wav:
            return wav.getnframes() / float(wav.getframerate())
    except (wave.Error, EOFError, OSError) as exc:
        raise RenderError("Не удалось прочитать озвучку %s: %s" % (path.name, exc)) from None


wav_seconds = _wav_seconds


def render_video(
    audio_path: Union[str, Path],
    ass_path: Union[str, Path],
    out_path: Union[str, Path],
    width: int,
    height: int,
    fps: int,
    ffmpeg: str = "ffmpeg",
) -> Path:
    audio_path, ass_path, out_path = Path(audio_path), Path(ass_path), Path(out_path)
    if not audio_path.is_file():
        raise RenderError("Нет файла озвучки: %s" % audio_path)
    if not ass_path.is_file():
        raise RenderError("Нет файла субтитров: %s" % ass_path)
    duration = _wav_seconds(audio_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work = ass_path.parent.resolve()  # ffmpeg запускается тут, поэтому в фильтре достаточно простого имени файла
    background = work / "background.png"
    _run(build_background_cmd(background, width, height, ffmpeg), work)
    _run(
        build_render_cmd(background, audio_path.resolve(), ass_path.name, out_path.resolve(),
                         width, height, fps, duration, ffmpeg),
        work,
    )
    return out_path


def probe(path: Union[str, Path], ffprobe: str = "ffprobe") -> Dict[str, Any]:
    cmd = [ffprobe, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)]
    try:
        data = json.loads(_run(cmd, Path(path).resolve().parent))
    except ValueError:
        raise RenderError("ffprobe вернул непонятный ответ для %s" % Path(path).name) from None
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None:
        raise RenderError("В файле %s нет видеодорожки" % Path(path).name)
    return {
        "width": video.get("width"),
        "height": video.get("height"),
        "video_codec": video.get("codec_name"),
        "pix_fmt": video.get("pix_fmt"),
        "has_audio": any(s.get("codec_type") == "audio" for s in streams),
        "duration": float(data.get("format", {}).get("duration", 0.0)),
    }


def to_m4a(wav_path: Union[str, Path], out_path: Union[str, Path], ffmpeg: str = "ffmpeg") -> Path:
    """WAV -> M4A (AAC): Telegram принимает аудио в MP3 или M4A."""
    wav_path, out_path = Path(wav_path), Path(out_path)
    if not wav_path.is_file():
        raise RenderError("Нет файла озвучки: %s" % wav_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path.resolve()),
           "-c:a", "aac", "-b:a", "128k", str(out_path.resolve())]
    _run(cmd, out_path.parent.resolve())
    return out_path


# ---------- сцены: стоковые видео под озвучку ----------

def make_background(path: Union[str, Path], width: int, height: int, ffmpeg: str = "ffmpeg") -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    _run(build_background_cmd(path, width, height, ffmpeg), path.parent.resolve())
    return path


def _camera(motion: int, frames: int) -> Tuple[str, str, str]:
    """Движение камеры по картинке: приближение, отдаление, сдвиг вправо, сдвиг влево (по кругу)."""
    n = max(frames - 1, 1)
    center_x, center_y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    return [
        ("1+0.25*on/%d" % n, center_x, center_y),
        ("1.25-0.25*on/%d" % n, center_x, center_y),
        ("1.2", "(iw-iw/zoom)*on/%d" % n, center_y),
        ("1.2", "(iw-iw/zoom)*(1-on/%d)" % n, center_y),
    ][motion % 4]


def build_scene_cmd(
    source: Optional[Union[str, Path]],
    frames: int,
    out: Union[str, Path],
    width: int,
    height: int,
    fps: int,
    background: Optional[Union[str, Path]],
    ffmpeg: str = "ffmpeg",
    motion: int = 0,
) -> List[str]:
    """Одна сцена ровно на frames кадров: картинка с движением камеры, видео (зацикливается) или градиент."""
    head = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    tail = ["-frames:v", str(frames), "-an", "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-pix_fmt", "yuv420p", str(out)]
    if source is not None and Path(str(source)).suffix.lower() in IMAGE_SUFFIXES:
        zoom, pan_x, pan_y = _camera(motion, frames)
        vf = ("scale=%d:%d:force_original_aspect_ratio=increase:flags=lanczos,crop=%d:%d,"
              "zoompan=z='%s':x='%s':y='%s':d=1:s=%dx%d:fps=%d,eq=saturation=1.08:contrast=1.04,format=yuv420p"
              % (width * 2, height * 2, width * 2, height * 2, zoom, pan_x, pan_y, width, height, fps))
        return head + ["-loop", "1", "-framerate", str(fps), "-i", str(source), "-vf", vf] + tail
    if source is not None:
        vf = ("scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,fps=%d,"
              "eq=brightness=-0.05:saturation=1.1,format=yuv420p" % (width, height, width, height, fps))
        return head + ["-stream_loop", "-1", "-i", str(source), "-vf", vf] + tail
    if background is None:
        raise ValueError("Для сцены без видео нужен фон-градиент")
    amp_x, amp_y = round(width * 0.04), round(height * 0.03)
    vf = "crop=%d:%d:x='(in_w-out_w)/2+sin(t/3)*%d':y='(in_h-out_h)/2+cos(t/4)*%d',format=yuv420p" % (width, height, amp_x, amp_y)
    return head + ["-loop", "1", "-framerate", str(fps), "-i", str(background), "-vf", vf] + tail


def render_scene(
    source: Optional[Union[str, Path]],
    frames: int,
    out: Union[str, Path],
    width: int,
    height: int,
    fps: int,
    background: Optional[Union[str, Path]],
    ffmpeg: str = "ffmpeg",
    motion: int = 0,
) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = build_scene_cmd(Path(source).resolve() if source else None, frames, out.resolve(), width, height, fps,
                          Path(background).resolve() if background else None, ffmpeg, motion)
    _run(cmd, out.parent.resolve())
    return out


def concat_clips(clips: Sequence[Union[str, Path]], out: Union[str, Path], ffmpeg: str = "ffmpeg") -> Path:
    """Склейка без перекодирования (все сцены закодированы одинаково)."""
    out = Path(out)
    listing = out.parent / (out.stem + "_list.txt")
    lines = []
    for clip in clips:
        path = str(Path(clip).resolve())
        if "'" in path or "\n" in path:
            raise ValueError("Недопустимый путь к сцене: %r" % path)
        lines.append("file '%s'" % path)
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
    _run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listing.name,
          "-c", "copy", str(out.resolve())], out.parent.resolve())
    return out


def build_compose_cmd(
    joined: Union[str, Path],
    audio: Union[str, Path],
    ass_name: str,
    out: Union[str, Path],
    fps: int,
    duration: float,
    ffmpeg: str = "ffmpeg",
    music: Optional[Union[str, Path]] = None,
    music_volume: float = 0.18,
) -> List[str]:
    if not _SAFE_NAME.match(ass_name):
        raise ValueError("Недопустимое имя файла субтитров: %r" % ass_name)
    video = "[0:v]subtitles=%s,format=yuv420p[v];" % ass_name
    inputs = ["-i", str(joined), "-i", str(audio)]
    if music is None:
        sound = "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo[a]"
    else:
        if not 0 < music_volume <= 1:  # так же отсекает NaN
            raise ValueError("Громкость музыки должна быть больше 0 и не больше 1, получено %r" % (music_volume,))
        inputs += ["-i", str(music)]
        # голос задаёт длину ролика (duration=first), музыка тише голоса, выравниваем громкость уже после смешивания
        sound = ("[1:a]aresample=48000,aformat=channel_layouts=stereo[v0];"
                 "[2:a]volume=%s,aresample=48000,aformat=channel_layouts=stereo[m];"
                 "[v0][m]amix=inputs=2:duration=first:dropout_transition=0,"
                 "loudnorm=I=-14:TP=-1.5:LRA=11[a]" % repr(float(music_volume)))
    return [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error", *inputs,
        "-filter_complex", video + sound, "-map", "[v]", "-map", "[a]", "-t", "%.3f" % duration, "-r", str(fps),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out),
    ]


def render_with_scenes(
    audio_path: Union[str, Path],
    ass_path: Union[str, Path],
    plan: Sequence[Any],
    clips: Sequence[Optional[Union[str, Path]]],
    out_path: Union[str, Path],
    width: int,
    height: int,
    fps: int,
    ffmpeg: str = "ffmpeg",
    music: Optional[Union[str, Path]] = None,
    music_volume: float = 0.18,
) -> Path:
    """Видео из сцен: каждая сцена - стоковый ролик (или градиент), поверх субтитры и озвучка (и тихая музыка)."""
    audio_path, ass_path, out_path = Path(audio_path), Path(ass_path), Path(out_path)
    if not audio_path.is_file():
        raise RenderError("Нет файла озвучки: %s" % audio_path)
    if not ass_path.is_file():
        raise RenderError("Нет файла субтитров: %s" % ass_path)
    if len(plan) != len(clips) or not plan:
        raise RenderError("Число сцен (%d) не совпадает с числом клипов (%d)" % (len(plan), len(clips)))
    if music is not None:
        music = Path(music)
        if not music.is_file():
            raise RenderError("Нет файла музыки: %s" % music)
    duration = _wav_seconds(audio_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work = ass_path.parent.resolve()
    background = make_background(work / "background.png", width, height, ffmpeg)
    counts = scenes_mod.frame_counts(plan, fps)
    parts = [
        render_scene(clip, frames, work / ("scene_%03d.mp4" % scene.index), width, height, fps, background, ffmpeg,
                     motion=scene.index)
        for scene, clip, frames in zip(plan, clips, counts)
    ]
    joined = concat_clips(parts, work / "joined.mp4", ffmpeg)
    _run(build_compose_cmd(joined, audio_path.resolve(), ass_path.name, out_path.resolve(), fps, duration, ffmpeg,
                           music.resolve() if music is not None else None, music_volume), work)
    return out_path
