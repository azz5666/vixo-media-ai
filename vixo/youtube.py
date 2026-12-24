"""Загрузка ролика на YouTube через официальный YouTube Data API v3 (стандартная библиотека).

Нужны три секрета (их создаёт владелец канала, см. docs/YOUTUBE_SETUP.md):
  YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN.

Журналы публичного репозитория видит любой: ни токены, ни адреса запросов с ними
не попадают в тексты ошибок.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = ("https://www.googleapis.com/upload/youtube/v3/videos"
              "?uploadType=resumable&part=snippet,status")
MAX_TITLE = 100
MAX_DESCRIPTION = 5000
MAX_TAGS_CHARS = 450

# (status, headers, body) <- (method, url, headers, data)
Http = Callable[[str, str, Dict[str, str], Optional[bytes]], Tuple[int, Dict[str, str], bytes]]


class YouTubeError(RuntimeError):
    """Ошибка YouTube. Текст безопасен для журналов."""


def default_http(method: str, url: str, headers: Dict[str, str], data: Optional[bytes] = None,
                 timeout: float = 600.0) -> Tuple[int, Dict[str, str], bytes]:
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read()
        except OSError:
            body = b""
        return exc.code, {k.lower(): v for k, v in (exc.headers or {}).items()}, body
    except (OSError, ValueError):
        raise YouTubeError("Не удалось связаться с Google (сеть)") from None


def configured(env: Dict[str, str]) -> bool:
    return all((env.get(k) or "").strip() for k in
               ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"))


def _error_text(body: bytes) -> str:
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return "нет описания"
    err = data.get("error")
    if isinstance(err, dict):
        reason = ""
        errors = err.get("errors")
        if isinstance(errors, list) and errors and isinstance(errors[0], dict):
            reason = errors[0].get("reason", "")
        return ("%s %s" % (err.get("message", ""), reason)).strip()[:300]
    if isinstance(err, str):
        return ("%s: %s" % (err, data.get("error_description", ""))).strip(": ")[:300]
    return "нет описания"


def _token_shape(value: str) -> str:
    """Что лежит в YOUTUBE_REFRESH_TOKEN, не раскрывая само значение."""
    v = (value or "").strip()
    if v.startswith("1//"):
        kind = "похоже на refresh token"
    elif v.startswith("4/"):
        kind = "это authorization code, а нужен Refresh token (1//...)"
    elif v.startswith("ya29."):
        kind = "это access token, а нужен Refresh token (1//...)"
    else:
        kind = "не похоже на refresh token (должен начинаться с 1//)"
    extra = ", внутри есть пробел или перенос строки" if any(c.isspace() for c in v) else ""
    return "Секрет YOUTUBE_REFRESH_TOKEN: %s, длина %d%s." % (kind, len(v), extra)


def refresh_tokens(client_id: str, client_secret: str, refresh_token: str, http: Optional[Http] = None) -> dict:
    """Обновляет доступ по refresh token. Возвращает ответ Google: access_token, scope (выданные доступы) и т. д."""
    for name, value in (("YOUTUBE_CLIENT_ID", client_id), ("YOUTUBE_CLIENT_SECRET", client_secret),
                        ("YOUTUBE_REFRESH_TOKEN", refresh_token)):
        if not (value or "").strip():
            raise YouTubeError("%s не задан" % name)
    body = urllib.parse.urlencode({
        "client_id": client_id.strip(), "client_secret": client_secret.strip(),
        "refresh_token": refresh_token.strip(), "grant_type": "refresh_token",
    }).encode("ascii")
    status, _, data = (http or default_http)("POST", TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"}, body)
    if status != 200:
        hint = ""
        if b"invalid_grant" in data:
            hint = (" Токен отозван или истёк: если приложение в Google Cloud в статусе Testing, "
                    "токен живёт 7 дней - переведите его в In production и получите токен заново. "
                    + _token_shape(refresh_token))
        raise YouTubeError("Google не выдал доступ (HTTP %d): %s.%s" % (status, _error_text(data), hint))
    tokens = json.loads(data.decode("utf-8"))
    if not tokens.get("access_token"):
        raise YouTubeError("Google не вернул access_token")
    return tokens


def access_token(client_id: str, client_secret: str, refresh_token: str, http: Optional[Http] = None) -> str:
    return refresh_tokens(client_id, client_secret, refresh_token, http)["access_token"]


def build_metadata(title: str, description: str, tags, privacy: str = "public",
                   category: str = "1", language: str = "en", publish_at: str = "") -> dict:
    title = " ".join((title or "").split())
    if not title:
        raise ValueError("Пустое название ролика")
    clean_tags, total = [], 0
    for tag in tags or []:
        tag = str(tag).replace("<", "").replace(">", "").strip()
        if tag and total+len(tag)+1 <= MAX_TAGS_CHARS:
            clean_tags.append(tag); total += len(tag)+1
    body = {
        "snippet": {
            "title": title.replace("<", "").replace(">", "")[:MAX_TITLE],
            "description": (description or "").replace("<", "").replace(">", "")[:MAX_DESCRIPTION],
            "tags": clean_tags,
            "categoryId": category,
            "defaultLanguage": language,
            "defaultAudioLanguage": language,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": False,
        },
    }
    if publish_at:  # отложенный выход: YouTube сам откроет ролик в это время
        body["status"].update(privacyStatus="private", publishAt=publish_at)
    return body


def upload(token: str, path: Union[str, Path], metadata: dict, http: Optional[Http] = None) -> dict:
    """Возобновляемая загрузка: сначала метаданные, потом файл. Возвращает ресурс видео."""
    path = Path(path)
    if not path.is_file():
        raise ValueError("Файл не найден: %s" % path.name)
    send = http or default_http
    size = path.stat().st_size
    headers = {
        "Authorization": "Bearer %s" % token,
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": "video/mp4",
        "X-Upload-Content-Length": str(size),
    }
    status, resp_headers, data = send("POST", UPLOAD_URL, headers, json.dumps(metadata).encode("utf-8"))
    if status != 200 or not resp_headers.get("location"):
        raise YouTubeError("YouTube не начал загрузку (HTTP %d): %s" % (status, _error_text(data)))
    status, _, data = send("PUT", resp_headers["location"],
                           {"Authorization": "Bearer %s" % token, "Content-Type": "video/mp4",
                            "Content-Length": str(size)}, path.read_bytes())
    if status not in (200, 201):
        raise YouTubeError("YouTube не принял файл (HTTP %d): %s" % (status, _error_text(data)))
    video = json.loads(data.decode("utf-8"))
    if not video.get("id"):
        raise YouTubeError("YouTube не вернул id ролика")
    return video


def publish(env: Dict[str, str], path: Union[str, Path], title: str, description: str, tags,
            language: str = "en", http: Optional[Http] = None, publish_at: str = "") -> dict:
    token = access_token(env.get("YOUTUBE_CLIENT_ID", ""), env.get("YOUTUBE_CLIENT_SECRET", ""),
                         env.get("YOUTUBE_REFRESH_TOKEN", ""), http)
    video = upload(token, path, build_metadata(title, description, tags, language=language, publish_at=publish_at), http)
    privacy = (video.get("status") or {}).get("privacyStatus", "unknown")
    snippet = video.get("snippet") or {}
    return {"id": video["id"], "url": "https://youtube.com/shorts/%s" % video["id"], "privacy": privacy,
            "channel_id": snippet.get("channelId", ""), "published_at": snippet.get("publishedAt", "")}


THUMBNAIL_URL = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"


def set_thumbnail(env: Dict[str, str], video_id: str, path: Union[str, Path], http: Optional[Http] = None) -> None:
    """Ставит своё превью (JPEG до 2 МБ). Каналу нужно подтверждение по телефону: youtube.com/verify."""
    path = Path(path)
    if not path.is_file():
        raise ValueError("Файл превью не найден: %s" % path.name)
    token = access_token(env.get("YOUTUBE_CLIENT_ID", ""), env.get("YOUTUBE_CLIENT_SECRET", ""),
                         env.get("YOUTUBE_REFRESH_TOKEN", ""), http)
    body = path.read_bytes()
    url = THUMBNAIL_URL + "?" + urllib.parse.urlencode({"videoId": video_id, "uploadType": "media"})
    status, _, data = (http or default_http)("POST", url, {"Authorization": "Bearer %s" % token,
                                                         "Content-Type": "image/jpeg",
                                                         "Content-Length": str(len(body))}, body)
    if status != 200:
        hint = " Подтвердите канал по телефону: youtube.com/verify (после этого превью начнут ставиться)." \
            if status == 403 else ""
        raise YouTubeError("YouTube не принял превью (HTTP %d): %s.%s" % (status, _error_text(data), hint))


API_URL = "https://www.googleapis.com/youtube/v3/"


def _get_json(path: str, params: Dict[str, str], api_key: str, http: Optional[Http]) -> dict:
    if not (api_key or "").strip():
        raise YouTubeError("YOUTUBE_API_KEY не задан")
    query = urllib.parse.urlencode(dict(params, key=api_key.strip()))
    status, _, data = (http or default_http)("GET", API_URL + path + "?" + query, {"Accept": "application/json"}, None)
    if status != 200:
        # В тексте нет адреса запроса: в нём ключ.
        raise YouTubeError("YouTube не отдал статистику (HTTP %d): %s" % (status, _error_text(data)))
    return json.loads(data.decode("utf-8"))


def comments(api_key: str, video_id: str, max_results: int = 20, http: Optional[Http] = None) -> List[dict]:
    """Верхние комментарии ролика (публичные данные, по API-ключу). Имён авторов не отдаём.

    Комментарии выключены — пустой список; остальные ошибки поднимаются (без ключа в тексте).
    """
    try:
        data = _get_json("commentThreads", {"part": "snippet", "videoId": video_id, "order": "relevance",
                                            "maxResults": str(max_results), "textFormat": "plainText"},
                         api_key, http)
    except YouTubeError as exc:
        if "commentsDisabled" in str(exc):
            return []
        raise
    out: List[dict] = []
    for item in data.get("items", []):
        sn = ((item.get("snippet") or {}).get("topLevelComment") or {}).get("snippet") or {}
        out.append({"text": sn.get("textDisplay") or sn.get("textOriginal") or "",
                    "likes": int(sn.get("likeCount", 0) or 0),
                    "published_at": sn.get("publishedAt", ""),
                    "by_channel": (sn.get("authorChannelId") or {}).get("value", "")})
    return out


def video_stats(api_key: str, ids, http: Optional[Http] = None) -> Dict[str, dict]:
    """Публичная статистика роликов по API-ключу: просмотры, лайки, комментарии."""
    out: Dict[str, dict] = {}
    ids = [i for i in ids if i]
    for start in range(0, len(ids), 50):
        data = _get_json("videos", {"part": "snippet,statistics,status", "id": ",".join(ids[start:start + 50])},
                         api_key, http)
        for item in data.get("items", []):
            st = item.get("statistics") or {}
            out[item["id"]] = {
                "title": (item.get("snippet") or {}).get("title", ""),
                "channel_id": (item.get("snippet") or {}).get("channelId", ""),
                "published_at": (item.get("snippet") or {}).get("publishedAt", ""),
                "privacy": (item.get("status") or {}).get("privacyStatus", ""),
                "views": int(st.get("viewCount", 0) or 0),
                "likes": int(st.get("likeCount", 0) or 0),
                "comments": int(st.get("commentCount", 0) or 0),
            }
    return out


def channel_stats(api_key: str, channel_id: str, http: Optional[Http] = None) -> dict:
    data = _get_json("channels", {"part": "snippet,statistics", "id": channel_id}, api_key, http)
    items = data.get("items") or []
    if not items:
        return {}
    st = items[0].get("statistics") or {}
    return {"title": (items[0].get("snippet") or {}).get("title", ""),
            "subscribers": None if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0) or 0),
            "views": int(st.get("viewCount", 0) or 0), "videos": int(st.get("videoCount", 0) or 0)}


def search_videos(api_key: str, query: str, published_after: str, max_results: int = 15,
                  http: Optional[Http] = None, language: str = "", region: str = "") -> list:
    """Поиск коротких роликов (videoDuration=short — до 4 мин) по запросу, самые просматриваемые за период.

    Стоит 100 единиц квоты (из 10 000 в сутки). Возвращает id роликов; цифры — через video_stats.
    """
    params = {"part": "snippet", "type": "video", "videoDuration": "short", "order": "viewCount",
              "q": query, "publishedAfter": published_after, "maxResults": str(max(1, min(int(max_results), 50)))}
    if language:
        params["relevanceLanguage"] = language
    if region:
        params["regionCode"] = region
    data = _get_json("search", params, api_key, http)
    return [(it.get("id") or {}).get("videoId") for it in data.get("items", []) if (it.get("id") or {}).get("videoId")]
