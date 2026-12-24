"""Ежедневные задачи отчёта одним входом: сводка, удержание зрителей, тренды, комментарии.

Workflow «Stickman report» лежит и в main (там есть кнопка Run workflow и работает расписание), и в ветке автопилота.
Чтобы копия в main не устаревала, весь список шагов живёт здесь, в ветке: изменить шаг можно без правки main.
"""
from __future__ import annotations

import subprocess
import sys
from typing import List, Tuple

# (название, аргументы python, критичный). Некритичный шаг не валит запуск: остальные данные всё равно соберутся.
STEPS: List[Tuple[str, List[str], bool]] = [
    ("Продлить токен Instagram", ["-m", "stickman.ig_token"], True),
    ("Сводка", ["-m", "stickman.report"], True),
    ("Удержание зрителей (YouTube Analytics)", ["-m", "stickman.analytics"], False),
    ("Тренды (разведчик)", ["-m", "company", "trends"], False),
    ("Идеи зрителей (комментарии)", ["-m", "company", "comments"], False),
]


def run(steps=None, runner=subprocess.run) -> int:
    code = 0
    for name, args, critical in (STEPS if steps is None else steps):
        print("::group::%s" % name, flush=True)
        done = runner([sys.executable] + list(args))
        print("::endgroup::", flush=True)
        if done.returncode:
            print("%s::%s: код выхода %d" % ("error" if critical else "warning", name, done.returncode), flush=True)
            if critical:
                code = 1
    return code


def main() -> int:
    return run()


if __name__ == "__main__":
    sys.exit(main())
