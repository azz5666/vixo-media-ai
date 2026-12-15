"""Публикация Reels в Instagram через официальный Instagram API (вход через Instagram, graph.instagram.com).

Нужен секрет INSTAGRAM_ACCESS_TOKEN — долгоживущий токен профессионального аккаунта
(Business или Creator), см. docs/INSTAGRAM_SETUP.md. Токен живёт 60 дней; refresh() продлевает его,
ежедневная сводка делает это сама, если задан секрет GH_SECRETS_TOKEN.

Порядок публикации Reels:
  1. контейнер: POST /{ig-user-id}/media  media_type=REELS, upload_type=resumable (файл без хостинга);
     файл уходит на rupload.facebook.com; если так не вышло и есть публичная ссылка на видео —
     контейнер с video_url;
  2. ждём, пока Instagram обработает видео: GET /{container}?fields=status_code -> FINISHED;
  3. POST /{ig-user-id}/media_publish creation_id=<container> -> id поста; GET /{id}?fields=permalink.

Журналы публичного репозитория видит любой: токен не попадает ни в тексты ошибок, ни в адреса,
которые печатаются.
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
from pathlib import Path
from typing import Callable, Dict, Optional, Tuple

from vixo.youtube import Http, default_http as _yt_http

API = "https://graph.instagram.com"
RUPLOAD = "https://rupload.facebook.com/ig-api-upload/v24.0/%s"
MAX_CAPTION = 2200
MAX_HASHTAGS = 30


class InstagramError(RuntimeError):
    """Ошибка Instagram. Текст безопасен для журналов."""


def default_http(method: str, url: str, headers: Dict[str, str], data: Optional[bytes] = None
                 ) -> Tuple[int, Dict[str, str], bytes]:
    try:
        return _yt_http(method, url, headers, data)
    except Exception:  # сетевой сбой: не показываем адрес (в нём может быть токен)
        raise InstagramError("Не удалось связаться с Instagram (сеть)") from None


def configured(env: Dict[str, str]) -> bool:
    return bool((env.get("INSTAGRAM_ACCESS_TOKEN") or "").strip())


def _error_text(body: bytes) -> str:
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return "нет описания"
    err = data.get("error") if isinstance(data, dict) else None
    if isinstance(err, dict):
        parts = [str(err.get("message", "")), "код %s" % err.get("code", "?")]
        if err.get("error_subcode"):
            parts.append("подкод %s" % err["error_subcode"])
        if err.get("error_user_msg"):
            parts.append(str(err["error_user_msg"]))
        text = " · ".join(p for p in parts if p)
        if err.get("code") == 190:
            text += " (токен недействителен или истёк — создайте новый, docs/INSTAGRAM_SETUP.md)"
        return text[:400]
    if isinstance(data, dict) and data.get("debug_info"):
        return str(data["debug_info"].get("message", "нет описания"))[:400]
    return "нет описания"


def _call(http: Http, method: str, path: str, token: str, params: Optional[dict] = None,
          what: str = "запрос") -> dict:
    params = dict(params or {})
    params["access_token"] = token
    if method == "GET":
        url = "%s/%s?%s" % (API, path.lstrip("/"), urllib.parse.urlencode(params))
        status, _, body = http("GET", url, {}, None)
    else:
        url = "%s/%s" % (API, path.lstrip("/"))
        data = urllib.parse.urlencode(params).encode("utf-8")
        status, _, body = http("POST", url, {"Content-Type": "application/x-www-form-urlencoded"}, data)
    if status != 200:
        raise InstagramError("Instagram, %s: HTTP %s: %s" % (what, status, _error_text(body)))
    try:
        return json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise InstagramError("Instagram, %s: непонятный ответ" % what) from None


def account(token: str, http: Http) -> dict:
    """{'user_id', 'username'} профессионального аккаунта, которому принадлежит токен."""
    me = _call(http, "GET", "me", token, {"fields": "user_id,username"}, "аккаунт")
    uid = str(me.get("user_id") or me.get("id") or "")
    if not uid:
        raise InstagramError("Instagram не вернул id аккаунта")
    return {"user_id": uid, "username": me.get("username", "")}


def caption_for(title: str, description: str) -> str:
    """Подпись Reels из названия и описания YouTube: без #Shorts, с #reels, ≤30 хэштегов, ≤2200 знаков."""
    def clean(s: str) -> str:
        return " ".join(w for w in s.replace("\r", "").split(" ") if w.lower() not in ("#shorts", "#short"))
    text = clean(title).strip()
    desc = "\n".join(clean(line).rstrip() for line in (description or "").split("\n")).strip()
    if desc:
        text += "\n\n" + desc
    parts = re.split(r"(\s+)", text)
    seen = 0
    for i, w in enumerate(parts):
        if w.startswith("#"):
            seen += 1
            if seen > MAX_HASHTAGS:
                parts[i] = ""
    text = re.sub(r"[ \t]+\n", "\n", "".join(parts)).rstrip()
    if "#reels" not in text.lower() and min(seen, MAX_HASHTAGS) < MAX_HASHTAGS:
        text += " #reels"
    return text[:MAX_CAPTION]


def _upload_resumable(token: str, uid: str, video: Path, caption: str, http: Http) -> str:
    created = _call(http, "POST", "%s/media" % uid, token,
                    {"media_type": "REELS", "upload_type": "resumable", "caption": caption,
                     "share_to_feed": "true"}, "контейнер (загрузка файлом)")
    cid = str(created.get("id") or "")
    if not cid:
        raise InstagramError("Instagram не вернул id контейнера")
    uri = created.get("uri") or RUPLOAD % cid
    data = Path(video).read_bytes()
    status, _, body = http("POST", uri, {"Authorization": "OAuth " + token, "offset": "0",
                                         "file_size": str(len(data)),
                                         "Content-Type": "application/octet-stream"}, data)
    if status != 200:
        raise InstagramError("Instagram, загрузка файла: HTTP %s: %s" % (status, _error_text(body)))
    return cid


def _container_from_url(token: str, uid: str, video_url: str, caption: str, http: Http) -> str:
    created = _call(http, "POST", "%s/media" % uid, token,
                    {"media_type": "REELS", "video_url": video_url, "caption": caption,
                     "share_to_feed": "true"}, "контейнер (по ссылке)")
    cid = str(created.get("id") or "")
    if not cid:
        raise InstagramError("Instagram не вернул id контейнера")
    return cid


def _wait_ready(token: str, cid: str, http: Http, sleep: Callable[[float], None], timeout: float) -> None:
    waited = 0.
    while True:
        st = _call(http, "GET", cid, token, {"fields": "status_code,status"}, "статус обработки")
        code = st.get("status_code")
        if code in ("FINISHED", "PUBLISHED"):
            return
        if code in ("ERROR", "EXPIRED"):
            raise InstagramError("Instagram не принял видео: %s %s" % (code, st.get("status", ""))[:300])
        if waited >= timeout:
            raise InstagramError("Instagram обрабатывает видео дольше %d с" % timeout)
        sleep(10)
        waited += 10


def publish(env: Dict[str, str], video: Path, caption: str, video_url: Optional[Callable[[], str]] = None,
            http: Optional[Http] = None, sleep: Callable[[float], None] = time.sleep,
            timeout: float = 900) -> dict:
    """Публикует Reels. video_url — функция, которая выкладывает файл и даёт публичную ссылку (запасной путь).

    Возвращает {'id', 'url', 'username', 'method'}."""
    http = http or default_http
    token = (env.get("INSTAGRAM_ACCESS_TOKEN") or "").strip()
    if not token:
        raise InstagramError("нет секрета INSTAGRAM_ACCESS_TOKEN")
    acc = account(token, http)
    uid = acc["user_id"]
    method = "файлом"
    try:
        cid = _upload_resumable(token, uid, video, caption, http)
        _wait_ready(token, cid, http, sleep, timeout)
    except InstagramError as first:
        if video_url is None:
            raise
        print("Instagram: загрузка файлом не прошла (%s), пробую по ссылке" % first, flush=True)
        method = "по ссылке"
        cid = _container_from_url(token, uid, video_url(), caption, http)
        _wait_ready(token, cid, http, sleep, timeout)
    done = _call(http, "POST", "%s/media_publish" % uid, token, {"creation_id": cid}, "публикация")
    media_id = str(done.get("id") or "")
    if not media_id:
        raise InstagramError("Instagram не вернул id поста")
    url = ""
    try:
        url = _call(http, "GET", media_id, token, {"fields": "permalink"}, "ссылка").get("permalink", "")
    except InstagramError:
        pass
    if not url and acc["username"]:
        url = "https://www.instagram.com/%s/" % acc["username"]
    return {"id": media_id, "url": url, "username": acc["username"], "method": method}


def refresh(token: str, http: Optional[Http] = None) -> Tuple[str, int]:
    """Продлевает долгоживущий токен ещё на 60 дней. Возвращает (новый токен, срок в секундах)."""
    http = http or default_http
    url = "%s/refresh_access_token?%s" % (API, urllib.parse.urlencode(
        {"grant_type": "ig_refresh_token", "access_token": token}))
    status, _, body = http("GET", url, {}, None)
    if status != 200:
        raise InstagramError("Instagram, продление токена: HTTP %s: %s" % (status, _error_text(body)))
    data = json.loads(body.decode("utf-8"))
    new = str(data.get("access_token") or "")
    if not new:
        raise InstagramError("Instagram не вернул новый токен")
    return new, int(data.get("expires_in") or 0)


def media_stats(token: str, ids, http: Optional[Http] = None) -> Dict[str, dict]:
    """{id: {likes, comments, views}}; views — если у токена есть право на статистику (insights)."""
    http = http or default_http
    out = {}
    for mid in [i for i in ids if i]:
        try:
            m = _call(http, "GET", mid, token, {"fields": "like_count,comments_count,permalink"}, "пост")
        except InstagramError:
            continue
        rec = {"likes": int(m.get("like_count") or 0), "comments": int(m.get("comments_count") or 0),
               "views": None, "url": m.get("permalink", "")}
        try:
            ins = _call(http, "GET", "%s/insights" % mid, token, {"metric": "views"}, "статистика поста")
            for item in ins.get("data", []):
                if item.get("name") == "views" and item.get("values"):
                    rec["views"] = int(item["values"][0].get("value") or 0)
        except (InstagramError, ValueError, TypeError):
            pass
        out[mid] = rec
    return out
