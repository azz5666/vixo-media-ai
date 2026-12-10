#!/usr/bin/env bash
# Первичная настройка: виртуальное окружение, зависимости, база, проверка компьютера.
set -euo pipefail
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "python3 не найден. Установи: brew install python@3.12 (или https://www.python.org/downloads/)"
  exit 1
fi

"$PY" -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt

echo "--- тесты ---"
python -m pytest -q

echo "--- база данных ---"
python -m vixo init-db

echo "--- проверка компьютера ---"
# doctor возвращает код 1, если чего-то не хватает; для скрипта это не ошибка
python -m vixo doctor || true

echo
echo "Готово. В новом окне терминала сначала включи окружение: source .venv/bin/activate"
