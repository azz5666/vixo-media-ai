"""Публикация готового эпизода: YouTube Shorts (если заданы ключи) + отчёт в Telegram.

    python -m stickman.publish first_cup --video data/output/stickman/first_cup.mp4

Пока YouTube не подключён, видео отправляется в Telegram, чтобы ролик не потерялся.
Instagram и TikTok подключаются отдельно (см. docs/STICKMAN_AUTOPILOT.md).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from stickman.build import load_meta
from stickman import secrets, thumbnail
from vixo import instagram, telegram, tiktok, youtube
from company import gate as company_gate


def _telegram_target(env):
    token = (env.get("TELEGRAM_BOT_TOKEN") or "").strip()
    chat = (env.get("TELEGRAM_CHAT_ID") or "").strip()
    if not token or not chat.lstrip("-").isdigit():
        return None, None
    return token, int(chat)


def _video_size(video):
    """Размер и длительность для Telegram; без ffprobe - стандарт Shorts 1080x1920."""
    try:
        from stickman.build import probe
        info = probe(Path(video))
        v = next(st for st in info["streams"] if st.get("codec_type") == "video")
        return int(v["width"]), int(v["height"]), float(info["format"]["duration"])
    except Exception:
        return 1080, 1920, None


PUBLISHED_DIR = Path(__file__).resolve().parent / "published"


def _set_thumbnail(video: Path, meta: dict, video_id: str, env: dict, http=None) -> str:
    """Превью - приятное дополнение: любой сбой не должен ломать публикацию. Возвращает текст проблемы или ''."""
    try:
        with tempfile.TemporaryDirectory() as tmp:
            image = thumbnail.make(video, meta, Path(tmp) / "thumb.jpg")
            youtube.set_thumbnail(env, video_id, image, http=http)
        return ""
    except Exception as exc:  # noqa: BLE001
        return "Превью не поставлено: %s" % exc


def _load_record(slug: str, out_dir: Path) -> dict:
    try:
        return json.loads((out_dir / ("%s.json" % slug)).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_record(slug: str, data: dict, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / ("%s.json" % slug)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def record(slug: str, meta: dict, res: dict, out_dir: Path = PUBLISHED_DIR) -> Path:
    """Журнал публикаций: по нему ежедневный отчёт собирает статистику."""
    data = _load_record(slug, out_dir)
    data.update({"slug": slug, "title": meta["title"], "idea": meta.get("idea", ""),
                 "youtube_id": res["id"], "url": res["url"], "privacy": res["privacy"],
                 "channel_id": res.get("channel_id", ""),
                 "published_at": res.get("published_at") or _now()})
    return _save_record(slug, data, out_dir)


def record_instagram(slug: str, meta: dict, res: dict, out_dir: Path = PUBLISHED_DIR) -> Path:
    data = _load_record(slug, out_dir)
    data.setdefault("slug", slug)
    data.setdefault("title", meta["title"])
    data.setdefault("idea", meta.get("idea", ""))
    data.update({"instagram_id": res["id"], "instagram_url": res.get("url", ""),
                 "instagram_at": _now()})
    data.setdefault("published_at", data["instagram_at"])
    return _save_record(slug, data, out_dir)


def record_tiktok(slug: str, meta: dict, res: dict, out_dir: Path = PUBLISHED_DIR) -> Path:
    data = _load_record(slug, out_dir)
    data.setdefault("slug", slug)
    data.setdefault("title", meta["title"])
    data.setdefault("idea", meta.get("idea", ""))
    data.update({"tiktok_publish_id": res["publish_id"], "tiktok_mode": res["mode"],
                 "tiktok_status": res["status"], "tiktok_post_id": res.get("post_id", ""), "tiktok_at": _now()})
    data.setdefault("published_at", data["tiktok_at"])
    return _save_record(slug, data, out_dir)


def github_video_url(slug: str, video: Path, env: dict, http=None) -> str:
    """Запасной путь для Instagram: кладёт ролик в GitHub Release (публичный репозиторий) и даёт ссылку."""
    http = http or youtube.default_http
    repo, token = env.get("GITHUB_REPOSITORY", ""), env.get("GITHUB_TOKEN", "")
    if not repo or not token:
        raise instagram.InstagramError("нет GITHUB_TOKEN/GITHUB_REPOSITORY для ссылки на видео")
    head = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"}
    tag = "video-" + slug
    status, _, body = http("GET", "https://api.github.com/repos/%s/releases/tags/%s" % (repo, tag), head, None)
    if status == 200:
        rel = json.loads(body)
    else:
        data = json.dumps({"tag_name": tag, "name": "Видео: " + slug, "prerelease": True,
                           "body": "Файл ролика для публикации в Instagram."}).encode()
        status, _, body = http("POST", "https://api.github.com/repos/%s/releases" % repo,
                               dict(head, **{"Content-Type": "application/json"}), data)
        if status not in (200, 201):
            raise instagram.InstagramError("GitHub не создал релиз для видео: HTTP %s" % status)
        rel = json.loads(body)
    name = "%s.mp4" % slug
    for asset in rel.get("assets", []):
        if asset.get("name") == name:
            return asset["browser_download_url"]
    status, _, body = http("POST", "https://uploads.github.com/repos/%s/releases/%s/assets?name=%s"
                           % (repo, rel["id"], name), dict(head, **{"Content-Type": "video/mp4"}),
                           Path(video).read_bytes())
    if status not in (200, 201):
        raise instagram.InstagramError("GitHub не принял файл видео: HTTP %s" % status)
    return json.loads(body)["browser_download_url"]


def next_publish_at(value: str, now: dt.datetime = None) -> str:
    """Время выхода из episode.json (publish_at, UTC). Прошедшее переносится на то же время следующих суток."""
    if not value:
        return ""
    now = now or dt.datetime.now(dt.timezone.utc)
    when = dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    while when <= now + dt.timedelta(minutes=10):
        when += dt.timedelta(days=1)
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def report_text(meta: dict, lines) -> str:
    text = ["✅ Новый ролик опубликован", "«%s»" % meta["title"]]
    if meta.get("idea"):
        text.append("Идея: %s" % meta["idea"])
    if meta.get("duration"):
        text.append("Длительность: %s с" % meta["duration"])
    prod = meta.get("producer") or {}
    if prod.get("score"):
        text.append("Оценка продюсера: %s/10 (кругов приёмки: %s)" % (prod["score"], prod.get("rounds", 1)))
    if prod.get("rewatch"):
        text.append("Пересмотр: %s" % prod["rewatch"])
    text.append("")
    text.extend(lines)
    text.append("")
    text.append("Просмотры и лайки придут в ежедневной сводке.")
    return "\n".join(text)[:4000]


HOOK_MIN = 8  # владелец 30.12: публикуем только ролики с хуком от 8

CTA = ("What should Stick do next? Tell us in the comments \U0001F447\n"
       "\U0001F3AC Want a custom stickman animation? https://www.fiverr.com/oneminutestick")
_TAIL_TAGS = re.compile(r"^(.*?)\s+((?:#\w+\s*)+)$", re.S)


def with_cta(description: str) -> str:
    """Добавляет вопрос зрителям после первого абзаца (хэштеги остаются в конце); повторно не добавляет."""
    desc = (description or "").strip()
    if "in the comments" in desc.lower():
        return desc
    parts = desc.split("\n\n")
    if len(parts) == 1:
        m = _TAIL_TAGS.match(desc)
        if m:
            return "%s\n\n%s\n\n%s" % (m.group(1).strip(), CTA, m.group(2).strip())
        return "%s\n\n%s" % (desc, CTA) if desc else CTA
    return "\n\n".join([parts[0], CTA] + parts[1:])


def run(slug: str, video: Path, env=None, tg_http=None, yt_http=None, published_dir: Path = PUBLISHED_DIR,
        ig_http=None, ig_sleep=None, platforms=("youtube", "instagram", "tiktok"), tt_http=None,
        tt_sleep=None) -> int:
    env = dict(os.environ if env is None else env)
    meta = load_meta(slug)
    token, chat = _telegram_target(env)
    published = []
    errors = []
    rec = _load_record(slug, published_dir)
    # Повторный запуск не должен плодить дубликаты: каждая площадка — один раз.
    want_yt = "youtube" in platforms and not rec.get("youtube_id")
    want_ig = "instagram" in platforms and instagram.configured(env) and not rec.get("instagram_id")
    want_tt = "tiktok" in platforms and tiktok.configured(env) and not rec.get("tiktok_publish_id")
    if not want_yt and not want_ig and not want_tt:
        print("Уже опубликован: %s - повторно не загружаю" % (rec.get("url") or rec.get("instagram_url")), flush=True)
        return 0
    prod = meta.get("producer") or {}
    if prod.get("passed") is False and not prod.get("owner_override") and not company_gate.always_publish():
        # Продюсер не принял ролик: на канал он не идёт, если владелец сам не велел выложить
        # (owner_override: true — только по прямой команде владельца «публикуй <slug>»).
        print("Продюсер не принял ролик (%s/10) - не публикую" % meta["producer"].get("score"), flush=True)
        if token is not None:
            telegram.send_message(token, chat, "⛔ «%s» не опубликован: не прошёл приёмку продюсера (%s/10)."
                                  % (meta["title"], meta["producer"].get("score")), http=tg_http)
        return 1
    hook = (meta.get("hook") or {}).get("score")
    if isinstance(hook, (int, float)) and hook < HOOK_MIN and not prod.get("owner_override"):
        # Правило владельца 30.12: ролик с хуком ниже 8 на канал не идёт, даже при always_publish.
        print("Хук %s/10 ниже %s - не публикую" % (hook, HOOK_MIN), flush=True)
        if token is not None:
            telegram.send_message(token, chat, "⛔ «%s» не опубликован: хук %s/10 ниже %s. Нужен ролик из резерва."
                                  % (meta["title"], hook, HOOK_MIN), http=tg_http)
        return 1
    ok, why = company_gate.check(meta)
    if not ok:
        # Пульт AI-компании: владелец выключил публикацию или критик не принял ролик.
        print("Не публикую: %s" % why, flush=True)
        if token is not None:
            telegram.send_message(token, chat, "⛔ «%s» не опубликован: %s." % (meta["title"], why), http=tg_http)
        return 1
    if not want_yt:
        pass
    elif youtube.configured(env):
        try:
            publish_at = next_publish_at(meta.get("publish_at", ""))
            res = youtube.publish(env, video, meta["title"], with_cta(meta["description"]), meta.get("tags", []),
                                  meta.get("language", "en"), http=yt_http, publish_at=publish_at)
            if publish_at:
                res["published_at"] = publish_at
                published.append("YouTube: %s (выйдет %s UTC)" % (res["url"], publish_at))
            else:
                published.append("YouTube: %s (%s)" % (res["url"], res["privacy"]))
            record(slug, meta, res, published_dir)
            problem = _set_thumbnail(video, meta, res["id"], env, yt_http)
            if problem:
                errors.append(problem)
            if not publish_at and res["privacy"] != "public":
                published.append("YouTube оставил ролик приватным: приложению Google нужна проверка (аудит), "
                                 "см. docs/YOUTUBE_SETUP.md")
        except (youtube.YouTubeError, ValueError) as exc:
            errors.append("YouTube: %s" % exc)
    else:
        missing = [k for k in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN") if not (env.get(k) or "").strip()]
        errors.append("YouTube не подключён, нет секретов: " + ", ".join(missing))
    if want_ig:
        try:
            kw = {"http": ig_http} if ig_http else {}
            if ig_sleep:
                kw["sleep"] = ig_sleep
            res = instagram.publish(env, video, instagram.caption_for(meta["title"], meta.get("description", "")),
                                    video_url=lambda: github_video_url(slug, video, env), **kw)
            published.append("Instagram: %s" % (res["url"] or "опубликован"))
            record_instagram(slug, meta, res, published_dir)
        except (instagram.InstagramError, OSError, ValueError, KeyError) as exc:
            errors.append("Instagram: %s" % exc)
    if want_tt:
        caption = instagram.caption_for(meta["title"], meta.get("description", "")).replace("#reels", "#fyp")
        try:
            kw = {"http": tt_http} if tt_http else {}
            if tt_sleep:
                kw["sleep"] = tt_sleep
            res = tiktok.upload(env, video, caption, **kw)
            if res["refresh_token"] and not secrets.set_secret("TIKTOK_REFRESH_TOKEN", res["refresh_token"], env):
                errors.append("TikTok выдал новый ключ, но сохранить его не удалось (нужен секрет GH_SECRETS_TOKEN)")
            if res["mode"] == "draft":
                published.append("TikTok: черновик во «Входящих» — откройте TikTok → уведомления/Входящие → "
                                 "нажмите на видео → вставьте подпись → «Опубликовать».\nПодпись для TikTok:\n%s"
                                 % caption[:900])
            else:
                published.append("TikTok: опубликован (%s)%s" % (
                    {"SELF_ONLY": "виден только вам — до аудита TikTok", "PUBLIC_TO_EVERYONE": "публично"}
                    .get(res["privacy"], res["privacy"]),
                    "" if res["status"] in ("PUBLISH_COMPLETE", "") else ", статус: %s" % res["status"]))
            record_tiktok(slug, meta, res, published_dir)
        except (tiktok.TikTokError, OSError, ValueError, KeyError) as exc:
            errors.append("TikTok: %s" % exc)
    for line in published + errors:
        print(line, flush=True)
    if token is None:
        print("Telegram не настроен: отчёт не отправлен", flush=True)
        return 0 if published else 1
    try:
        if published:
            telegram.send_message(token, chat, report_text(meta, published + errors), http=tg_http)
        else:
            caption = ("Эпизод «%s» готов, но не опубликован.\n%s" % (meta["title"], "\n".join(errors)))[:1024]
            width, height, duration = _video_size(video)
            telegram.send_video(token, chat, video, caption=caption, http=tg_http,
                                width=width, height=height, duration=duration)
    except (telegram.TelegramError, ValueError) as exc:
        print("Telegram: %s" % exc, flush=True)
        return 1
    # Нет площадки - но ролик дошёл до владельца: это не ошибка конвейера.
    return 0


def preview(slug: str, video: Path, env=None, tg_http=None) -> int:
    """Показать эпизод владельцу без публикации: видео + разбор продюсера (REVIEW.md) в Telegram."""
    env = dict(os.environ if env is None else env)
    meta = load_meta(slug)
    token, chat = _telegram_target(env)
    if token is None:
        print("Telegram не настроен", flush=True)
        return 1
    prod = meta.get("producer") or {}
    head = ["👀 Пробный ролик (не опубликован)", "«%s»" % meta["title"]]
    if meta.get("duration"):
        head.append("Длительность: %s с" % meta["duration"])
    if prod.get("score"):
        head.append("Оценка продюсера: %s/10, кругов приёмки: %s" % (prod["score"], prod.get("rounds", 1)))
    if prod.get("passed") is False:
        head.append("❌ Приёмку продюсера не прошёл — публиковать не рекомендую")
    elif prod.get("passed"):
        head.append("✅ Приёмку продюсера прошёл")
    if prod.get("rewatch"):
        head.append("Пересмотр: %s" % prod["rewatch"])
    review_path = Path(__file__).resolve().parent / "episodes" / slug / "REVIEW.md"
    review = review_path.read_text(encoding="utf-8").strip() if review_path.is_file() else ""
    try:
        width, height, duration = _video_size(video)
        telegram.send_video(token, chat, video, caption="\n".join(head)[:1024], http=tg_http,
                            width=width, height=height, duration=duration)
        chunks = [review[i:i + 3900] for i in range(0, len(review), 3900)] or []
        for i, chunk in enumerate(chunks[:4]):
            telegram.send_message(token, chat, ("🎬 Разбор продюсера\n\n" if i == 0 else "") + chunk, http=tg_http)
        telegram.send_message(token, chat, "Чтобы выложить этот ролик на YouTube, напишите Claude: «публикуй %s»." % slug,
                              http=tg_http)
    except (telegram.TelegramError, ValueError) as exc:
        print("Telegram: %s" % exc, flush=True)
        return 1
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m stickman.publish")
    ap.add_argument("slug")
    ap.add_argument("--video", required=True)
    ap.add_argument("--preview", action="store_true", help="только показать в Telegram, не публиковать")
    ap.add_argument("--only", choices=("youtube", "instagram", "tiktok"), help="публиковать только на одну площадку")
    a = ap.parse_args(argv)
    if a.preview:
        sys.exit(preview(a.slug, Path(a.video)))
    sys.exit(run(a.slug, Path(a.video), platforms=(a.only,) if a.only else ("youtube", "instagram", "tiktok")))


if __name__ == "__main__":
    main()
