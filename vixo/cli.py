"""Командная строка: python -m vixo <команда>."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import List, Optional, Tuple

from vixo import __version__, cfimages, db, doctor, kids, llm, narration, pipeline, render, scriptgen, secrets_check, subtitles, telegram, wiki
from vixo import visuals as visuals_mod
from vixo.demo import DEMO_TEXT, VOICE_SAMPLE_TEXT
from vixo.silero_engine import SPEAKERS
from vixo.config import Config, ConfigError, load_config
from vixo.logging_setup import setup_logging
from vixo.wiki import Article

DEFAULT_STORY_TOPIC = "Танцевальная эпидемия 1518 года"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vixo", description="VIXO MEDIA AI - автономный конвейер YouTube Shorts")
    parser.add_argument("--config", default="config.yaml", help="путь к config.yaml (по умолчанию ./config.yaml)")
    parser.add_argument("--version", action="version", version="vixo " + __version__)
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("doctor", help="проверить компьютер и подсказать, что установить")
    d.add_argument("--json", action="store_true", help="вывести результат в JSON")
    sub.add_parser("init-db", help="создать папки и базу данных")
    sub.add_parser("status", help="показать, сколько тем и роликов в каждом статусе")
    r = sub.add_parser("render-demo", help="собрать тестовый ролик: текст -> озвучка -> субтитры -> видео 9:16")
    r.add_argument("--engine", choices=("silero", "tone"), default=None,
                   help="голос: silero (нейросеть) или tone (тон для проверок); по умолчанию из config.yaml")
    r.add_argument("--out", default=None, help="куда сохранить mp4 (по умолчанию data/output/demo.mp4)")
    r.add_argument("--send-telegram", action="store_true", help="отправить готовое видео в Telegram")
    v = sub.add_parser("voice-samples", help="озвучить одну фразу всеми голосами Silero и прислать образцы в Telegram")
    v.add_argument("--engine", choices=("silero", "tone"), default=None)
    v.add_argument("--out-dir", default=None, help="куда сохранить образцы (по умолчанию data/output/voices)")
    v.add_argument("--send-telegram", action="store_true", help="отправить образцы в Telegram")
    sd = sub.add_parser("script-demo", help="написать сценарий по статье Википедии локальной моделью и проверить факты")
    sd.add_argument("--topic", action="append", default=None,
                    help="тема: название статьи русской Википедии; можно указать несколько раз")
    sd.add_argument("--provider", choices=("ollama", "gemini"), default=None,
                    help="откуда брать модель: ollama (локально) или gemini (бесплатный тариф Google); по умолчанию из config.yaml")
    sd.add_argument("--model", default=None,
                    help="модель: для Ollama например qwen2.5:7b, для Gemini список через запятую или auto")
    sd.add_argument("--send-telegram", action="store_true", help="отправить сценарий в Telegram")
    mv = sub.add_parser("make-video", help="собрать ролик целиком: тема -> сценарий -> озвучка -> субтитры -> видео")
    mv.add_argument("--format", dest="video_format", choices=("stories", "kids"), default="stories",
                    help="stories: пересказ статьи Википедии с фактами (по умолчанию); kids: стишок-песенка для малышей")
    mv.add_argument("--topic", default=None,
                    help="stories: название статьи русской Википедии (по умолчанию «%s»); kids: тема стишка, обязательна"
                         % DEFAULT_STORY_TOPIC)
    mv.add_argument("--provider", choices=("ollama", "gemini"), default=None)
    mv.add_argument("--model", default=None, help="модель (Gemini: список через запятую или auto)")
    mv.add_argument("--engine", choices=("silero", "tone"), default=None, help="голос; по умолчанию из config.yaml")
    mv.add_argument("--out", default=None, help="куда сохранить mp4 (по умолчанию data/output/video.mp4)")
    mv.add_argument("--visuals", choices=("auto", "flux", "pexels", "none"), default="auto",
                    help="фон: flux (ИИ-картинки, нужны ключи Cloudflare), pexels (стоковые видео, нужен PEXELS_API_KEY), "
                         "none (градиент); auto берёт flux, потом pexels, если ключи заданы")
    mv.add_argument("--send-telegram", action="store_true", help="отправить видео и сценарий в Telegram")
    cs = sub.add_parser("check-secrets", help="проверить, что секреты (ключи) заданы и похожи на правильные; значения не показываются")
    cs.add_argument("--online", action="store_true", help="дополнительно спросить Telegram, Google и Cloudflare, принимают ли они ключи")
    sub.add_parser("telegram-hello", help="проверка связи: бот напишет тебе в Telegram (токен из TELEGRAM_BOT_TOKEN)")
    return parser


def _load(path: str, allow_missing: bool = False) -> Config:
    if allow_missing and not Path(path).is_file():
        return Config()
    return load_config(path)


def _cmd_doctor(cfg: Config, as_json: bool) -> int:
    result = doctor.run_doctor(
        host=cfg.llm.host, configured_model=cfg.llm.model, disk_path=str(cfg.base_dir)
    )
    if as_json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(doctor.format_report(result.info, result.checks, result.model, result.note))
    return result.exit_code


def _cmd_init_db(cfg: Config) -> int:
    for rel in (cfg.paths.data_dir, cfg.paths.output_dir, cfg.paths.logs_dir):
        cfg.path(rel).mkdir(parents=True, exist_ok=True)
    setup_logging(cfg.path(cfg.paths.logs_dir))
    conn = db.connect(cfg.path(cfg.paths.db_path))
    try:
        version = db.init_db(conn)
    finally:
        conn.close()
    print("База данных готова: %s (схема v%d)" % (cfg.path(cfg.paths.db_path), version))
    return 0


def _cmd_status(cfg: Config) -> int:
    db_file = cfg.path(cfg.paths.db_path)
    if not db_file.exists():
        print("База данных ещё не создана. Выполни: python -m vixo init-db")
        return 0
    conn = db.connect(db_file)
    try:
        counts = db.counts(conn)
    finally:
        conn.close()
    for title, key in (("Темы", "topics"), ("Ролики", "videos")):
        print("%s:" % title)
        if not counts[key]:
            print("  пока нет")
        for status, n in sorted(counts[key].items()):
            print("  %s: %d" % (status, n))
    return 0


def _escape_data(value: str) -> str:
    return str(value).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _escape_property(value: str) -> str:
    # в заголовке аннотации двоеточие и запятая - разделители, поэтому их тоже экранируем
    return _escape_data(value).replace(":", "%3A").replace(",", "%2C")


def _error(title: str, message: str) -> int:
    print("Ошибка %s: %s" % (title, message), file=sys.stderr)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        # Аннотация видна в карточке запуска на странице Actions (тексты ошибок не содержат секретов)
        print("::error title=%s::%s" % (_escape_property(title), _escape_data(message)))
    return 1


def _cmd_check_secrets(online: bool = False) -> int:
    results = secrets_check.check(os.environ)
    if online:
        merged = {r.name: r for r in results}
        for r in secrets_check.check_online(os.environ):
            if merged[r.name].ok:  # у неверно заданных остаётся понятное описание формата с длиной
                merged[r.name] = r
        results = [merged[name] for name, _required in secrets_check.SPECS]
    print(secrets_check.format_report(results))
    if os.environ.get("GITHUB_ACTIONS") == "true":  # аннотации видны в карточке запуска на странице Actions
        for r in results:
            if not r.ok and (r.required or r.present):
                print("::error title=%s::%s" % (_escape_property(r.name), _escape_data(r.detail)))
        summary = "; ".join("%s: %s" % (r.name, r.detail) for r in results)
        print("::notice title=%s::%s" % (_escape_property("Секреты"), _escape_data(summary)))
    return secrets_check.exit_code(results)


def _cmd_telegram_hello() -> int:
    try:
        telegram.hello(os.environ.get("TELEGRAM_BOT_TOKEN", ""))
    except telegram.TelegramError as exc:
        return _error("Telegram", str(exc))
    # chat id намеренно не печатаем: журналы публичного репозитория видит любой
    print("Готово: бот отправил тебе сообщение в Telegram.")
    return 0


def _make_engine(name: str, cfg: Config):
    if name == "tone":
        return narration.ToneEngine()
    if name == "silero":
        from vixo.silero_engine import SileroEngine

        return SileroEngine(cfg.tts.model, cfg.tts.voice, cache_dir=cfg.path(cfg.paths.data_dir) / "models")
    raise ValueError("Голосовой движок %r пока не реализован" % name)


def _telegram_target() -> Tuple[str, int]:
    """Токен и chat id из переменных окружения (в облаке они приходят из секретов GitHub)."""
    token = telegram.validate_token(os.environ.get("TELEGRAM_BOT_TOKEN", ""))
    raw_chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not raw_chat.lstrip("-").isdigit():
        raise telegram.TelegramError("TELEGRAM_CHAT_ID не задан или не является числом")
    return token, int(raw_chat)


def _cmd_render_demo(cfg: Config, engine_name: Optional[str], out_arg: Optional[str], send: bool) -> int:
    token, chat_id = "", 0
    if send:  # проверяем заранее, чтобы не рендерить впустую
        try:
            token, chat_id = _telegram_target()
        except telegram.TelegramError as exc:
            return _error("Telegram", str(exc))
    out = Path(out_arg) if out_arg else cfg.path(cfg.paths.output_dir) / "demo.mp4"
    work = out.parent / "work"
    try:
        engine = _make_engine(engine_name or cfg.tts.engine, cfg)
        work.mkdir(parents=True, exist_ok=True)
        segments = narration.build_narration(narration.split_sentences(DEMO_TEXT), engine, work / "narration.wav")
        captions = subtitles.make_captions(segments, words_per_chunk=3)
        (work / "subs.ass").write_text(subtitles.to_ass(captions, cfg.video.width, cfg.video.height), encoding="utf-8")
        render.render_video(work / "narration.wav", work / "subs.ass", out,
                            cfg.video.width, cfg.video.height, cfg.video.fps)
        info = render.probe(out)
    except (ValueError, RuntimeError, OSError) as exc:
        return _error("render-demo", str(exc))
    except Exception as exc:  # noqa: BLE001 - граница программы: нейросеть может упасть с исключением любого типа
        return _error("render-demo", "%s: %s" % (type(exc).__name__, exc))
    seconds = info["duration"]
    print("Видео готово: %s" % out)
    print("Длительность: %.1f с (окно %d-%d с), размер: %.1f МБ, %dx%d, %s"
          % (seconds, cfg.video.min_seconds, cfg.video.max_seconds, out.stat().st_size / 1024 / 1024,
             info["width"], info["height"], info["video_codec"]))
    if not cfg.video.min_seconds <= seconds <= cfg.video.max_seconds:
        print("Предупреждение: длительность вне окна %d-%d с" % (cfg.video.min_seconds, cfg.video.max_seconds))
    if send:
        try:
            telegram.send_video(token, chat_id, out, caption="Тестовый ролик VIXO MEDIA AI (Этап 2). Длительность %.0f с." % seconds)
        except (telegram.TelegramError, ValueError) as exc:
            return _error("Telegram", str(exc))
        print("Видео отправлено в Telegram.")
    return 0


def _cmd_voice_samples(cfg: Config, engine_name: Optional[str], out_dir_arg: Optional[str], send: bool) -> int:
    token, chat_id = "", 0
    if send:
        try:
            token, chat_id = _telegram_target()
        except telegram.TelegramError as exc:
            return _error("Telegram", str(exc))
    out_dir = Path(out_dir_arg) if out_dir_arg else cfg.path(cfg.paths.output_dir) / "voices"
    try:
        engine = _make_engine(engine_name or cfg.tts.engine, cfg)
        out_dir.mkdir(parents=True, exist_ok=True)
        sentences = narration.split_sentences(VOICE_SAMPLE_TEXT)
        for voice in SPEAKERS:
            engine.speaker = voice  # движки без выбора голоса (tone) просто игнорируют это
            wav = out_dir / (voice + ".wav")
            narration.build_narration(sentences, engine, wav, tail=0.2)
            sample = render.to_m4a(wav, out_dir / (voice + ".m4a"))
            print("Образец готов: %s" % voice)
            if send:
                telegram.send_audio(token, chat_id, sample, caption="Голос: %s" % voice, title=voice)
    except telegram.TelegramError as exc:
        return _error("Telegram", str(exc))
    except (ValueError, RuntimeError, OSError) as exc:
        return _error("voice-samples", str(exc))
    except Exception as exc:  # noqa: BLE001 - граница программы: нейросеть может упасть с исключением любого типа
        return _error("voice-samples", "%s: %s" % (type(exc).__name__, exc))
    print("Готово: %d образцов%s." % (len(SPEAKERS), " отправлены в Telegram" if send else ""))
    return 0


def _make_llm(cfg: Config, provider: str, model: str):
    if provider == "gemini":
        names = list(llm.DEFAULT_GEMINI_MODELS) if model in ("", "auto") else model.split(",")
        return llm.GeminiClient(os.environ.get("GEMINI_API_KEY", ""), names, timeout=cfg.llm.timeout_seconds)
    return llm.OllamaClient(cfg.llm.host, model, timeout=cfg.llm.timeout_seconds)


def _cmd_script_demo(cfg: Config, topics: List[str], provider_arg: Optional[str], model_arg: Optional[str],
                     send: bool) -> int:
    provider = provider_arg or cfg.llm.provider
    model = model_arg or cfg.llm.model
    if provider == "ollama" and model == "auto":
        return _error("script-demo", "Укажи модель параметром --model (например qwen2.5:7b): в config.yaml стоит auto")
    if provider == "gemini" and not os.environ.get("GEMINI_API_KEY", "").strip():
        return _error("Gemini", "GEMINI_API_KEY не задан: добавь ключ в секреты GitHub (или переменную окружения)")
    token, chat_id = "", 0
    if send:  # проверяем заранее, чтобы не тратить время и квоту модели впустую
        try:
            token, chat_id = _telegram_target()
        except telegram.TelegramError as exc:
            return _error("Telegram", str(exc))
    try:
        client = _make_llm(cfg, provider, model)
    except (ValueError, RuntimeError, OSError) as exc:
        return _error("script-demo", str(exc))
    failed = 0
    for topic in topics:  # неудача одной темы не мешает остальным
        try:
            article = wiki.fetch_article(topic, max_chars=cfg.script.max_source_chars)
            started = time.time()
            result = scriptgen.generate_script(
                article, client.generate_json, cfg.script.min_words, cfg.script.max_words,
                cfg.script.min_verified_ratio, cfg.script.max_attempts,
            )
            message = scriptgen.format_script_message(result, article, client.label, time.time() - started)
        except (ValueError, RuntimeError, OSError) as exc:
            failed += 1
            _error("script-demo (%s)" % topic, str(exc))
            continue
        except Exception as exc:  # noqa: BLE001 - граница программы: модель может упасть с исключением любого типа
            failed += 1
            _error("script-demo (%s)" % topic, "%s: %s" % (type(exc).__name__, exc))
            continue
        print(message)
        if send:
            try:
                telegram.send_message(token, chat_id, message)
            except (telegram.TelegramError, ValueError) as exc:
                failed += 1
                _error("Telegram", str(exc))
                continue
            print("Сценарий отправлен в Telegram.")
    return 1 if failed else 0


def _cmd_make_video(cfg: Config, topic: Optional[str], provider_arg: Optional[str], model_arg: Optional[str],
                    engine_name: Optional[str], out_arg: Optional[str], send: bool, visuals_mode: str = "auto",
                    kind: str = "stories") -> int:
    kids_mode = kind == "kids"
    if kids_mode:
        topic = " ".join((topic or "").split())
        if not topic:
            return _error("make-video", "Тема стишка не указана: для детского формата добавь --topic \"Считаем зверят\"")
    elif topic is None:
        topic = DEFAULT_STORY_TOPIC
    provider = provider_arg or cfg.llm.provider
    model = model_arg or cfg.llm.model
    if provider == "ollama" and model == "auto":
        return _error("make-video", "Укажи модель параметром --model (например qwen2.5:7b): в config.yaml стоит auto")
    if provider == "gemini" and not os.environ.get("GEMINI_API_KEY", "").strip():
        return _error("Gemini", "GEMINI_API_KEY не задан: добавь ключ в секреты GitHub (или переменную окружения)")
    pexels_key = os.environ.get("PEXELS_API_KEY", "").strip()
    cf_account = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    cf_token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    mode = visuals_mode
    if mode == "auto":
        mode = "flux" if cf_account and cf_token else "pexels" if pexels_key else "none"
    if kids_mode and mode != "flux":
        return _error("make-video", "Детский формат работает только с ИИ-картинками: задай CLOUDFLARE_ACCOUNT_ID и "
                                    "CLOUDFLARE_API_TOKEN и не отключай их параметром --visuals (нужно flux или auto)")
    if mode == "flux" and not (cf_account and cf_token):
        missing = [n for n, v in (("CLOUDFLARE_ACCOUNT_ID", cf_account), ("CLOUDFLARE_API_TOKEN", cf_token)) if not v]
        return _error("Cloudflare", "не заданы %s: добавь их в секреты GitHub (или переменные окружения)" % ", ".join(missing))
    if mode == "flux":
        account = cfimages.normalize_account_id(cf_account)
        if account is None:
            return _error("Cloudflare", "CLOUDFLARE_ACCOUNT_ID неверен: получено %d знаков, нужно ровно 32 (цифры и буквы a-f). "
                                         "Проверь значение секрета" % len(cf_account))
        cf_account = account
        token_ok = cfimages.normalize_token(cf_token)
        if token_ok is None:
            return _error("Cloudflare", "CLOUDFLARE_API_TOKEN неверен: получено %d знаков; токен - один набор букв, цифр, _ и - "
                                         "длиной от 40 знаков, без пробелов. Проверь значение секрета" % len(cf_token))
        cf_token = token_ok
    if mode == "pexels" and not pexels_key:
        return _error("Pexels", "PEXELS_API_KEY не задан: добавь ключ в секреты GitHub (или переменную окружения)")
    token, chat_id = "", 0
    if send:  # проверяем заранее, чтобы не тратить минуты и квоту модели впустую
        try:
            token, chat_id = _telegram_target()
        except telegram.TelegramError as exc:
            return _error("Telegram", str(exc))
    out = Path(out_arg) if out_arg else cfg.path(cfg.paths.output_dir) / "video.mp4"
    try:
        article = Article(topic, "", "") if kids_mode else wiki.fetch_article(topic, max_chars=cfg.script.max_source_chars)
        client = _make_llm(cfg, provider, model)
        engine = _make_engine(engine_name or cfg.tts.engine, cfg)
        if mode == "flux":
            style = cfg.kids.image_style if kids_mode else cfg.visuals.image_style
            source = visuals_mod.flux_source(cf_account, cf_token, out.parent / "work" / "images",
                                             style, cfg.visuals.flux_steps)
        elif mode == "pexels":
            source = visuals_mod.pexels_source(pexels_key, out.parent / "work" / "stock")
        else:
            source = None
        started = time.time()
        result = pipeline.make_video(article, client, engine, cfg, out, visuals=source, kind=kind)
        seconds = time.time() - started
    except (ValueError, RuntimeError, OSError) as exc:
        return _error("make-video", str(exc))
    except Exception as exc:  # noqa: BLE001 - граница программы: нейросеть может упасть с исключением любого типа
        return _error("make-video", "%s: %s" % (type(exc).__name__, exc))
    print("Видео готово: %s" % out)
    if kids_mode:
        print("Длительность: %.1f с, слов: %d, попыток по длине: %d, модель: %s, время: %.0f с"
              % (result.duration, result.words, result.tries, client.label, seconds))
    else:
        print("Длительность: %.1f с, слов: %d, попыток по длине: %d, факты подтверждены: %d из %d, модель: %s, время: %.0f с"
              % (result.duration, result.words, result.tries, result.gen.verified, result.gen.total, client.label, seconds))
    if result.total_scenes:
        print("Фон: %s в %d из %d сцен" % (result.visual_label or "стоковое видео", result.stock_scenes, result.total_scenes))
    if send:
        try:
            telegram.send_video(token, chat_id, out, caption=pipeline.format_caption(result, client.label, cfg.tts.voice))
            if kids_mode:
                text = kids.format_rhyme_message(result.gen, topic, client.label, seconds)
            else:
                text = scriptgen.format_script_message(result.gen, article, client.label, seconds, credits=result.credits)
            telegram.send_message(token, chat_id, text)
        except (telegram.TelegramError, ValueError) as exc:
            return _error("Telegram", str(exc))
        print("Видео и %s отправлены в Telegram." % ("стишок" if kids_mode else "сценарий"))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "telegram-hello":
        return _cmd_telegram_hello()
    if args.command == "check-secrets":
        return _cmd_check_secrets(args.online)
    try:
        cfg = _load(args.config, allow_missing=(args.command == "doctor"))
    except ConfigError as exc:
        print("Ошибка конфига: %s" % exc, file=sys.stderr)
        return 2
    if args.command == "doctor":
        return _cmd_doctor(cfg, args.json)
    if args.command == "init-db":
        return _cmd_init_db(cfg)
    if args.command == "render-demo":
        return _cmd_render_demo(cfg, args.engine, args.out, args.send_telegram)
    if args.command == "script-demo":
        return _cmd_script_demo(cfg, args.topic or ["Рукопись Войнича"], args.provider, args.model, args.send_telegram)
    if args.command == "make-video":
        return _cmd_make_video(cfg, args.topic, args.provider, args.model, args.engine, args.out, args.send_telegram,
                               args.visuals, args.video_format)
    if args.command == "voice-samples":
        return _cmd_voice_samples(cfg, args.engine, args.out_dir, args.send_telegram)
    return _cmd_status(cfg)
