# AI-компания канала One Minute Stick

Надстройка над существующим конвейером стикмен-Shorts. Ничего не заменяет: публикация
(`stickman/publish.py` + workflow «Stickman publish»), аналитика («Stickman report»), продюсер
(`stickman/PRODUCER.md`) и движок (`stickman/engine`) работают как раньше.

## Схема
```
            утро 04:13 UTC: Stickman report ──► статистика (stickman/stats) + тренды YouTube (company/memory/trends)
                                                         │
 запуск автопилота (01:17 / 13:17 / 19:17 UTC, scheduled task)
   cycle start ─► context (единая память)
   ├─ Trend Hunter  ─ идеи с оценкой 1-100 и доказательствами ─► trends/<дата>.json
   ├─ Story Writer  ─ script.json (8 обязательных частей)     ─► stickman/episodes/<slug>/
   ├─ Producer      ─ отбор идеи, приёмка ролика (≥7.0, до 5 кругов)          [ответственный за производство]
   ├─ производство  ─ episode.py, сборка, проверка кадров
   ├─ Video Critic  ─ независимо, 100 баллов (порог 75), fixes ─► episode.json.critic + critic.jsonl
   ├─ push ─► Stickman publish: gate (пульт + критик) + продюсер ─► YouTube, TikTok-черновик, Telegram
   ├─ (утро) Board of Directors ─► company/board/<дата>.md + decisions.jsonl ─► Telegram
   cycle finish ─► memory (index.json) ─► commit
 Company guard: каждый пуш, изменение кода/правил/пульта ─► уведомление владельцу
```

## Агенты
| Агент | Инструкция | Вход | Выход | Права |
|---|---|---|---|---|
| Trend Hunter | roles/TREND_HUNTER.md | тренды YouTube, память | идеи (оценка 1-100, актуальность, сложность, аудитория, причина, ссылки) | только память |
| Story Writer | roles/STORY_WRITER.md | идеи, библия, сюжетная линия, замечания критика | script.json | эпизод, storyline.md |
| Producer | stickman/PRODUCER.md | идея, кадры, звук | приёмка ≥7.0, стратегия | эпизод, STRATEGY.md |
| Video Critic | roles/CRITIC.md | только пакет critic-pack | вердикт 100 баллов + fixes | ничего (вердикт пишет CLI) |
| Board | roles/BOARD.md | board-pack: все отчёты, цифры | отчёт 6 разделов + план, решения | память, board/ |
| Аналитик | stickman/report.py (код) | YouTube Data API | ежедневный отчёт, stats/*.json | workflow |

## Память (`company/memory`, в git: история, резервная копия, откат)
- `index.json` — один индекс поверх эпизодов, публикаций, статистики (`python -m company memory`).
- `characters.md` — библия персонажей; `storyline.md` — сквозной сюжет.
- `decisions.jsonl` — решения владельца и совета; `critic.jsonl` — все вердикты и замечания критика.
- `trends/<дата>.json` — тренды и идеи; `log/agents-<месяц>.jsonl` — журнал работы агентов и циклов.
- Сценарии — `stickman/episodes/<slug>/script.json`, отзывы продюсера — `REVIEW.md` там же.

## Защита
- Пульт `company/config.json`: каждый агент и публикация включаются/выключаются отдельно.
- Повторные запуски: блокировка со сроком годности + один цикл на слот расписания.
- Бесконечные циклы: лимиты кругов на эпизод (5), эпизодов (3) и шагов (40) за цикл.
- Публикация: gate в publish.py (пульт, критик) + прежняя проверка продюсера + интервал между публикациями.
- Агенты не меняют код, workflows, пульт, роли и стандарты; каждое такое изменение — уведомление (Company guard).
- Откат: `git revert <коммит>`; все данные компании — обычные файлы в git.

## Ручное управление
- С телефона: GitHub → Actions → **Company control** → Run workflow → что выключить/включить.
- Тренды вручную: Actions → **Company trends**.
- Из терминала:
```
python -m company status
python -m company context
python -m company agent off critic        # или: on/off publishing|trend_hunter|story_writer|producer|critic|board
python -m company cycle can-publish
```
