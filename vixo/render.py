"""Сборка вертикального видео 9:16 через ffmpeg: фон, озвучка, субтитры, нормализация громкости."""
from __future__ import annotations

import json
import re
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Union

_SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]+$")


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
