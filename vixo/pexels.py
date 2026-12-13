"""Бесплатный поиск стоковых видео Pexels (вертикальные ролики для фона).

Условия Pexels: ключ бесплатный, лимит 200 запросов в час; авторов кадров нужно указывать (мы кладём их в описание).
Ключ передаётся только в заголовке и не попадает в тексты ошибок.
"""
from __future__ import annotations

import json
import shutil
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

API = "https://api.pexels.com/v1/videos/search"
MAX_DOWNLOAD_BYTES = 120 * 1024 * 1024


class PexelsError(RuntimeError):
    """Pexels недоступен или вернул ошибку."""


class PexelsAuthError(PexelsError):
    """Ключ не задан или отклонён: повторять и обходить бессмысленно."""


@dataclass
class Clip:
    id: int
    page_url: str
    video_url: str
    width: int
    height: int
    duration: float
    author: str
    author_url: str


def default_get_json(url: str, headers: Dict[str, str], timeout: float = 30.0) -> Tuple[int, Any]:
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read().decode("utf-8"))
        except (OSError, ValueError):
            return exc.code, {}
    except (OSError, ValueError):
        raise PexelsError("Не удалось связаться с Pexels (сеть или неверный ответ)") from None


def download_file(url: str, dest: Union[str, Path], timeout: float = 120.0) -> None:
    if not url.startswith("https://"):
        raise PexelsError("Ссылка на видео должна начинаться с https://")
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response, open(part, "wb") as handle:
            copied = 0
            while True:
                chunk = response.read(1024 * 256)
                if not chunk:
                    break
                copied += len(chunk)
                if copied > MAX_DOWNLOAD_BYTES:
                    raise PexelsError("Видео слишком большое для скачивания")
                handle.write(chunk)
        part.replace(dest)
    except OSError:
        raise PexelsError("Не удалось скачать видео (сеть)") from None
    finally:
        part.unlink(missing_ok=True)


def _best_file(files: List[dict]) -> Optional[dict]:
    """Файл mp4 нужного размера: самый лёгкий из тех, у кого короткая сторона не меньше 720 пикселей."""
    usable = [f for f in files if f.get("file_type") == "video/mp4" and f.get("link")
              and isinstance(f.get("width"), int) and isinstance(f.get("height"), int)]
    if not usable:
        return None
    hd = [f for f in usable if min(f["width"], f["height"]) >= 720]
    if hd:
        return min(hd, key=lambda f: (min(f["width"], f["height"]), f["width"]))
    return max(usable, key=lambda f: min(f["width"], f["height"]))


def search_videos(
    query: str,
    key: Optional[str],
    get_json: Optional[Callable[[str, Dict[str, str]], Tuple[int, Any]]] = None,
    per_page: int = 15,
) -> List[Clip]:
    key = (key or "").strip()
    if not key:
        raise PexelsAuthError("PEXELS_API_KEY не задан")
    query = (query or "").strip()
    if not query:
        return []
    params = {"query": query, "orientation": "portrait", "size": "medium", "per_page": per_page}
    url = API + "?" + urllib.parse.urlencode(params)
    status, data = (get_json or default_get_json)(url, {"Authorization": key})
    if status in (401, 403):
        raise PexelsAuthError("Pexels отклонил ключ (HTTP %d)" % status)
    if status == 429:
        raise PexelsError("Исчерпан лимит запросов Pexels (HTTP 429)")
    if status != 200 or not isinstance(data, dict):
        raise PexelsError("Pexels ответил ошибкой HTTP %d" % status)
    clips: List[Clip] = []
    for video in data.get("videos", []):
        chosen = _best_file(video.get("video_files") or [])
        if chosen is None:
            continue
        user = video.get("user") or {}
        clips.append(Clip(
            int(video["id"]), video.get("url", ""), chosen["link"], chosen["width"], chosen["height"],
            float(video.get("duration", 0)), user.get("name", ""), user.get("url", ""),
        ))
    return clips
