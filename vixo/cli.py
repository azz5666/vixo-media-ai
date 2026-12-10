"""Командная строка: python -m vixo <команда>."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

from vixo import __version__, db, doctor, telegram
from vixo.config import Config, ConfigError, load_config
from vixo.logging_setup import setup_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vixo", description="VIXO MEDIA AI - автономный конвейер YouTube Shorts")
    parser.add_argument("--config", default="config.yaml", help="путь к config.yaml (по умолчанию ./config.yaml)")
    parser.add_argument("--version", action="version", version="vixo " + __version__)
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("doctor", help="проверить компьютер и подсказать, что установить")
    d.add_argument("--json", action="store_true", help="вывести результат в JSON")
    sub.add_parser("init-db", help="создать папки и базу данных")
    sub.add_parser("status", help="показать, сколько тем и роликов в каждом статусе")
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


def _cmd_telegram_hello() -> int:
    try:
        telegram.hello(os.environ.get("TELEGRAM_BOT_TOKEN", ""))
    except telegram.TelegramError as exc:
        print("Ошибка Telegram: %s" % exc, file=sys.stderr)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            # Аннотация видна в карточке запуска на странице Actions (текст ошибки не содержит секретов)
            escaped = str(exc).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            print("::error title=Telegram::%s" % escaped)
        return 1
    # chat id намеренно не печатаем: журналы публичного репозитория видит любой
    print("Готово: бот отправил тебе сообщение в Telegram.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "telegram-hello":
        return _cmd_telegram_hello()
    try:
        cfg = _load(args.config, allow_missing=(args.command == "doctor"))
    except ConfigError as exc:
        print("Ошибка конфига: %s" % exc, file=sys.stderr)
        return 2
    if args.command == "doctor":
        return _cmd_doctor(cfg, args.json)
    if args.command == "init-db":
        return _cmd_init_db(cfg)
    return _cmd_status(cfg)
