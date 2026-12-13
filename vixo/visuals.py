"""Подбор видеоряда: для каждой сцены берём подходящий стоковый ролик, а если не нашли - сцена получит градиентный фон."""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Sequence, Union

from vixo import cfimages, pexels
from vixo.cfimages import ImageAuthError, ImageError, ImageRateLimitError
from vixo.pexels import Clip, PexelsAuthError, PexelsError
from vixo.scenes import Scene

log = logging.getLogger("vixo.visuals")


@dataclass
class SceneAsset:
    scene: Scene
    path: Optional[Path]
    clip: Optional[Clip]
    kind: str = "video"  # video или image


class StockVisuals:
    query_style = "stock"  # какие описания просить у модели: короткие поисковые запросы
    scene_label = "стоковое видео"

    def __init__(
        self,
        search: Callable[[str], List[Clip]],
        download: Callable[[str, Path], None],
        cache_dir: Union[str, Path],
        default_query: str = "cinematic mystery",
    ):
        self._search = search
        self._download = download
        self._cache = Path(cache_dir)
        self._default = default_query
        self.default_query = default_query

    def _fetch(self, clip: Clip) -> Path:
        dest = self._cache / ("pexels_%d.mp4" % clip.id)
        if not (dest.is_file() and dest.stat().st_size > 0):
            self._cache.mkdir(parents=True, exist_ok=True)
            self._download(clip.video_url, dest)
        return dest

    def _pick(self, scene: Scene, used: set) -> SceneAsset:
        queries = [scene.query] if scene.query == self._default else [scene.query, self._default]
        for query in queries:
            try:
                clips = [c for c in self._search(query) if c.id not in used]
            except PexelsAuthError:
                raise  # неверный ключ: не прячем проблему серым фоном
            except PexelsError as exc:
                log.warning("Поиск %r не удался: %s", query, exc)
                continue
            if not clips:
                continue
            # лучше ролик, которого хватает на всю сцену; иначе самый длинный (недостающее зациклится)
            chosen = next((c for c in clips if c.duration >= scene.duration + 0.3), None) or max(clips, key=lambda c: c.duration)
            try:
                path = self._fetch(chosen)
            except PexelsAuthError:
                raise
            except (PexelsError, OSError) as exc:
                log.warning("Не удалось скачать ролик %d: %s", chosen.id, exc)
                return SceneAsset(scene, None, None)
            used.add(chosen.id)
            return SceneAsset(scene, path, chosen)
        return SceneAsset(scene, None, None)

    def assets_for(self, scenes: Sequence[Scene]) -> List[SceneAsset]:
        used: set = set()
        return [self._pick(scene, used) for scene in scenes]

    def credits(self, assets: Sequence[SceneAsset]) -> List[str]:
        """Авторы использованных кадров (по одному разу) для описания видео."""
        seen: List[str] = []
        for asset in assets:
            if asset.clip is None:
                continue
            line = "%s (%s)" % (asset.clip.author or "автор не указан", asset.clip.author_url)
            if line not in seen:
                seen.append(line)
        return seen


def pexels_source(key: str, cache_dir: Union[str, Path], default_query: str = "cinematic mystery") -> StockVisuals:
    return StockVisuals(lambda query: pexels.search_videos(query, key), pexels.download_file, cache_dir, default_query)


class AiImageVisuals:
    """Картинки по смыслу каждой фразы, нарисованные ИИ. Один стиль на весь ролик; номер сцены входит в ключ кэша."""

    query_style = "image"  # просим у модели развёрнутые описания картинок
    scene_label = "ИИ-картинки"
    default_query = "mysterious atmospheric scene, fog, dim light"

    def __init__(self, generate: Callable[[str, int], bytes], cache_dir: Union[str, Path], style: str):
        self._generate = generate
        self._cache = Path(cache_dir)
        self._style = style
        self.problems: List[str] = []  # «сцена N: причина» для сцен, у которых картинки нет

    def _cached(self, key: str) -> Optional[Path]:
        for suffix in (".jpg", ".png"):
            path = self._cache / ("img_%s%s" % (key, suffix))
            if path.is_file() and path.stat().st_size > 0:
                return path
        return None

    def _save(self, key: str, data: bytes) -> Path:
        self._cache.mkdir(parents=True, exist_ok=True)
        path = self._cache / ("img_%s%s" % (key, ".png" if data.startswith(b"\x89PNG") else ".jpg"))
        path.write_bytes(data)
        return path

    def assets_for(self, scenes: Sequence[Scene]) -> List[SceneAsset]:
        assets: List[SceneAsset] = []
        exhausted = False
        self.problems = []
        for scene in scenes:
            if exhausted:
                assets.append(SceneAsset(scene, None, None, "image"))
                continue
            prompt = "%s, %s" % (scene.query, self._style)
            seed = scene.index * 7919 + 13  # соль ключа кэша: в Cloudflare не уходит (там зерно случайное на каждый вызов)
            key = hashlib.sha1(("%s|%d" % (prompt, seed)).encode("utf-8")).hexdigest()[:16]
            path = self._cached(key)
            if path is None:
                try:
                    path = self._save(key, self._generate(prompt, seed))
                except ImageAuthError:
                    raise  # неверные ключи: не прячем проблему серым фоном
                except ImageRateLimitError as exc:
                    log.warning("Дневной лимит картинок исчерпан: %s", exc)
                    self.problems.append("сцена %d: %s" % (scene.index, exc))
                    exhausted = True  # остальным сценам не тратим запросы впустую
                except ImageError as exc:
                    log.warning("Картинка для сцены %d не получилась: %s", scene.index, exc)
                    self.problems.append("сцена %d: %s" % (scene.index, exc))
            assets.append(SceneAsset(scene, path, None, "image"))
        return assets

    def credits(self, assets: Sequence[SceneAsset]) -> List[str]:
        if not any(a.path is not None for a in assets):
            return []
        return ["Иллюстрации созданы ИИ: FLUX.1 schnell (Cloudflare Workers AI)"]


def flux_source(account_id: str, token: str, cache_dir: Union[str, Path], style: str, steps: int = 4,
                post: Optional[Callable] = None) -> AiImageVisuals:
    return AiImageVisuals(
        lambda prompt, seed: cfimages.generate_image(prompt, account_id, token, steps=steps, post=post),
        cache_dir, style,
    )
