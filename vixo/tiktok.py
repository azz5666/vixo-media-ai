"""TikTok: отправка ролика через официальный Content Posting API (open.tiktokapis.com, v2).

Секреты (см. docs/TIKTOK_SETUP.md): TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN.
Режим — переменная TIKTOK_MODE:
  draft  (по умолчанию) — ролик приходит черновиком во «Входящие» TikTok, владелец нажимает «Опубликовать»;
                          работает и до аудита приложения (scope video.upload);
  direct — публикация сразу (scope video.publish). До аудита TikTok разрешает только «Только я» (SELF_ONLY);
           после аудита можно задать TIKTOK_PRIVACY=PUBLIC_TO_EVERYONE.

Токен доступа живёт сутки и берётся из refresh token при каждом запуске. Если TikTok выдал новый
refresh token, его надо сохранить (stickman/secrets.py делает это через GH_SECRETS_TOKEN).
Тексты ошибок не содержат токенов: журналы публичного репозитория видит любой.
"""
from __future__ import annotations

import json
import time
import urllib.parse
from pathlib import Path
from typing import Callable, Dict, Optional

from vixo.youtube import Http, default_http as _yt_http

API = "https://open.tiktokapis.com/v2"
AUTHORIZE = "https://www.tiktok.com/v2/auth/authorize/"
MAX_SINGLE_CHUNK = 64 * 1024 * 1024
MAX_TITLE = 2200


class TikTokError(RuntimeError):
    """Ошибка TikTok. Текст безопасен для журналов."""


def default_http(method, url, headers, data=None):
    try:
        return _yt_http(method, url, headers, data)
    except Exception:
        raise TikTokError("Не удалось связаться с TikTok (сеть)") from None


def configured(env: Dict[str, str]) -> bool:
    return all((env.get(k) or "").strip() for k in
               ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN"))


def missing(env: Dict[str, str]):
    return [k for k in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")
            if not (env.get(k) or "").strip()]


def _explain(code: str) -> str:
    hints = {
        "unaudited_client_can_only_post_to_private_accounts":
            "до аудита TikTok публикует только приватно: включите режим draft или «Только я»",
        "spam_risk_too_many_posts": "TikTok ограничил число публикаций за сутки",
        "spam_risk_too_many_pending_share": "во «Входящих» TikTok слишком много неопубликованных черновиков — "
                                            "опубликуйте или удалите их",
        "access_token_invalid": "токен недействителен — переподключите TikTok (docs/TIKTOK_SETUP.md)",
        "scope_not_authorized": "у приложения нет нужного разрешения (video.upload / video.publish)",
        "invalid_grant": "refresh token недействителен или истёк — переподключите TikTok (docs/TIKTOK_SETUP.md)",
    }
    return hints.get(code, "")


def _error_text(body: bytes) -> str:
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return "нет описания"
    err = data.get("error")
    if isinstance(err, dict):
        code = str(err.get("code", ""))
        text = "%s: %s" % (code, err.get("message", ""))
        hint = _explain(code)
        return (text + (" (%s)" % hint if hint else ""))[:400]
    if isinstance(err, str):  # ответы /oauth/token/
        hint = _explain(err)
        return ("%s: %s" % (err, data.get("error_description", "")) + (" (%s)" % hint if hint else ""))[:400]
    return "нет описания"


def _check(status: int, body: bytes, what: str) -> dict:
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        data = None
    err = (data or {}).get("error") if isinstance(data, dict) else None
    ok_code = isinstance(err, dict) and err.get("code") in ("ok", "", None)
    if status != 200 or data is None or (isinstance(err, dict) and not ok_code) or isinstance(err, str):
        raise TikTokError("TikTok, %s: HTTP %s: %s" % (what, status, _error_text(body)))
    return data


def _token_request(fields: dict, http: Http, what: str) -> dict:
    status, _, body = http("POST", API + "/oauth/token/",
                           {"Content-Type": "application/x-www-form-urlencoded", "Cache-Control": "no-cache"},
                           urllib.parse.urlencode(fields).encode())
    data = _check(status, body, what)
    if not data.get("access_token"):
        raise TikTokError("TikTok, %s: нет токена в ответе" % what)
    return data


def authorize_url(client_key: str, redirect_uri: str, scopes=("user.info.basic", "video.upload"), state="vixo") -> str:
    return AUTHORIZE + "?" + urllib.parse.urlencode({
        "client_key": client_key, "scope": ",".join(scopes), "response_type": "code",
        "redirect_uri": redirect_uri, "state": state})


def exchange_code(client_key: str, client_secret: str, code: str, redirect_uri: str,
                  http: Optional[Http] = None) -> dict:
    """Код из адреса после входа -> {'access_token', 'refresh_token', 'open_id', 'scope', ...}."""
    return _token_request({"client_key": client_key, "client_secret": client_secret,
                           "code": urllib.parse.unquote(code.strip()), "grant_type": "authorization_code",
                           "redirect_uri": redirect_uri}, http or default_http, "вход (обмен кода)")


def refresh(env: Dict[str, str], http: Optional[Http] = None) -> dict:
    return _token_request({"client_key": env["TIKTOK_CLIENT_KEY"].strip(),
                           "client_secret": env["TIKTOK_CLIENT_SECRET"].strip(),
                           "grant_type": "refresh_token",
                           "refresh_token": env["TIKTOK_REFRESH_TOKEN"].strip()},
                          http or default_http, "обновление токена")


def _post_json(http: Http, path: str, token: str, payload: dict, what: str) -> dict:
    status, _, body = http("POST", API + path, {"Authorization": "Bearer " + token,
                                                "Content-Type": "application/json; charset=UTF-8"},
                           json.dumps(payload).encode("utf-8"))
    return _check(status, body, what).get("data") or {}


def upload(env: Dict[str, str], video: Path, title: str, http: Optional[Http] = None,
           sleep: Callable[[float], None] = time.sleep, timeout: float = 600) -> dict:
    """Отправляет ролик. Возвращает {'publish_id', 'status', 'mode', 'privacy', 'refresh_token', 'post_id'}."""
    http = http or default_http
    tokens = refresh(env, http)
    access = tokens["access_token"]
    mode = (env.get("TIKTOK_MODE") or "draft").strip().lower()
    data = Path(video).read_bytes()
    size = len(data)
    if size > MAX_SINGLE_CHUNK:
        raise TikTokError("ролик больше 64 МБ — нужна загрузка частями")
    source = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}
    privacy = ""
    if mode == "direct":
        info = _post_json(http, "/post/publish/creator_info/query/", access, {}, "данные автора")
        options = info.get("privacy_level_options") or []
        privacy = (env.get("TIKTOK_PRIVACY") or "SELF_ONLY").strip()
        if options and privacy not in options:
            privacy = "SELF_ONLY" if "SELF_ONLY" in options else options[0]
        init = _post_json(http, "/post/publish/video/init/", access, {
            "post_info": {"title": title[:MAX_TITLE], "privacy_level": privacy, "disable_duet": False,
                          "disable_comment": False, "disable_stitch": False, "video_cover_timestamp_ms": 1000},
            "source_info": source}, "начало публикации")
    else:
        mode = "draft"
        init = _post_json(http, "/post/publish/inbox/video/init/", access, {"source_info": source},
                          "начало загрузки черновика")
    publish_id, upload_url = init.get("publish_id"), init.get("upload_url")
    if not publish_id or not upload_url:
        raise TikTokError("TikTok не выдал адрес для загрузки")
    status, _, body = http("PUT", upload_url, {"Content-Type": "video/mp4", "Content-Length": str(size),
                                               "Content-Range": "bytes 0-%d/%d" % (size - 1, size)}, data)
    if status not in (200, 201, 206):
        raise TikTokError("TikTok, загрузка файла: HTTP %s" % status)
    waited, state, post_id = 0., "", ""
    while True:
        st = _post_json(http, "/post/publish/status/fetch/", access, {"publish_id": publish_id}, "статус")
        state = st.get("status", "")
        if state == "FAILED":
            raise TikTokError("TikTok отклонил ролик: %s" % st.get("fail_reason", "причина не указана"))
        if state in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"):
            ids = st.get("publicaly_available_post_id") or st.get("publicly_available_post_id") or []
            post_id = str(ids[0]) if ids else ""
            break
        if waited >= timeout:
            break  # загрузка принята, TikTok ещё обрабатывает — сообщим как есть
        sleep(5)
        waited += 5
    new_refresh = tokens.get("refresh_token", "")
    return {"publish_id": publish_id, "status": state, "mode": mode, "privacy": privacy, "post_id": post_id,
            "refresh_token": new_refresh if new_refresh and new_refresh != env["TIKTOK_REFRESH_TOKEN"].strip() else ""}
