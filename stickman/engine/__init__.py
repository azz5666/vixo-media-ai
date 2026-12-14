"""Общий движок эпизодов. Модули движка импортируются плоско (drawing, poses, actor, ...),
поэтому папка движка добавляется в sys.path при импорте пакета."""
import sys
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))
