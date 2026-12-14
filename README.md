# VIXO MEDIA AI

> **Работает в облаке.** Проверки запускаются в GitHub Actions (вкладка Actions): они идут при каждом изменении
> кода и по кнопке Run workflow. Запускать что-либо на своём компьютере для этого не нужно.

Автономный конвейер YouTube Shorts (русский язык, 35-55 секунд). Бюджет 0: только бесплатные и локальные инструменты.

## Этап 1 (готово): каркас, конфиг, база, doctor

```bash
cd vixo-media-ai
./setup_mac.sh
```

Команды (после `source .venv/bin/activate`):

| Команда | Что делает |
|---|---|
| `python -m vixo doctor` | проверяет Python, ffmpeg, Ollama, память и диск, подбирает модель |
| `python -m vixo doctor --json` | то же в JSON |
| `python -m vixo init-db` | создаёт папки `data/` и базу SQLite |
| `python -m vixo status` | сколько тем и роликов в каждом статусе |
| `python -m pytest -q` | все тесты |

## Этап 2 (в работе): тестовый ролик в облаке

`python -m vixo render-demo` собирает ролик: текст -> озвучка по фразам -> субтитры -> видео 9:16 (1080x1920, H.264).
В облаке: вкладка Actions -> Render demo -> Run workflow, готовое видео придёт в Telegram.

## Структура

```
config.yaml          настройки (проверяются при загрузке)
vixo/config.py       загрузка и валидация конфига
vixo/db.py           SQLite: темы, ролики, лицензии материалов, журнал запусков
vixo/doctor.py       проверка компьютера
vixo/narration.py    озвучка по фразам, тайминги
vixo/subtitles.py    субтитры (ASS)
vixo/render.py       сборка видео через ffmpeg
vixo/silero_engine.py  голос Silero (нейросеть)
vixo/telegram.py     клиент Telegram Bot API
vixo/cli.py          команды
tests/               тесты
```

## Стикмен-автопилот
Claude 2 раза в день анализирует тренды, пишет и анимирует новый эпизод (`stickman/episodes/`), пушит его в ветку
`claude/stickman-autopilot`, а workflow **Stickman publish** собирает видео и выкладывает в YouTube Shorts
(или присылает в Telegram, пока YouTube не подключён). Подключение YouTube: [docs/YOUTUBE_SETUP.md](docs/YOUTUBE_SETUP.md),
правила эпизодов: [stickman/PLAYBOOK.md](stickman/PLAYBOOK.md).

## Дальше

2. Рендер-ядро: текст -> озвучка -> субтитры -> видео 9:16
3. Темы, проверка источников, сценарий
4. Визуал и музыка
5. Проверка качества и антиповтор
6. Telegram: отчёты и кнопки одобрения
7. Загрузка на YouTube и аналитика
8. Автозапуск и пробная неделя
