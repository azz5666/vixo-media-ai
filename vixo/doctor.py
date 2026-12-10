"""vixo doctor: проверяет, готов ли компьютер к следующим этапам, и подсказывает, что поставить.

Все обращения к системе (запуск команд, поиск программ, сеть) передаются параметрами,
поэтому логику можно проверить тестами без реального ffmpeg и Ollama.
"""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Callable, List, Optional, Sequence, Tuple

OK, WARN, FAIL = "ok", "warn", "fail"

Runner = Callable[[Sequence[str]], Tuple[int, str]]


@dataclass
class Check:
    name: str
    status: str  # ok | warn | fail
    detail: str
    hint: str = ""


@dataclass
class SystemInfo:
    os_name: str  # Darwin | Linux | Windows
    machine: str
    python_version: Tuple[int, int, int]
    ram_gb: Optional[float]
    free_disk_gb: Optional[float]
    cpu_brand: str
    apple_silicon: bool


@dataclass
class DoctorResult:
    info: SystemInfo
    checks: List[Check] = field(default_factory=list)
    model: Optional[str] = None
    note: str = ""

    @property
    def exit_code(self) -> int:
        return exit_code(self.checks)

    def to_dict(self) -> dict:
        return {
            "system": asdict(self.info),
            "checks": [asdict(c) for c in self.checks],
            "recommended_model": self.model,
            "note": self.note,
            "exit_code": self.exit_code,
        }


# ---------- обращение к системе ----------

def default_runner(cmd: Sequence[str], timeout: float = 15.0) -> Tuple[int, str]:
    try:
        proc = subprocess.run(list(cmd), capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, str(exc)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def fetch_ollama_models(host: str, timeout: float = 2.0) -> Optional[List[str]]:
    """Список скачанных моделей или None, если сервер Ollama не отвечает."""
    if not host.startswith(("http://", "https://")):
        return None
    try:
        with urllib.request.urlopen(host.rstrip("/") + "/api/tags", timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (OSError, ValueError):
        return None
    return [m.get("name", "") for m in data.get("models", []) if isinstance(m, dict)]


def _linux_cpu_brand() -> str:
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as fh:
            for line in fh:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return ""


def _detect_ram_gb(system: str, run: Runner) -> Optional[float]:
    try:
        if system == "Darwin":
            rc, out = run(["sysctl", "-n", "hw.memsize"])
            if rc != 0:
                return None
            return int(out.strip()) / 1024 ** 3
        if system == "Linux":
            with open("/proc/meminfo", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("MemTotal:"):
                        return int(line.split()[1]) / 1024 ** 2
        if system == "Windows":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))  # type: ignore[attr-defined]
            return stat.ullTotalPhys / 1024 ** 3
    except (OSError, ValueError, AttributeError):
        return None
    return None


def gather_system_info(
    run: Runner = default_runner,
    system: Optional[str] = None,
    machine: Optional[str] = None,
    disk_path: str = ".",
) -> SystemInfo:
    system = system or platform.system()
    machine = machine or platform.machine()
    brand = ""
    if system == "Darwin":
        rc, out = run(["sysctl", "-n", "machdep.cpu.brand_string"])
        brand = out.strip() if rc == 0 else ""
    elif system == "Linux":
        brand = _linux_cpu_brand()
    else:
        brand = platform.processor()
    # Python под Rosetta сообщает x86_64 даже на M1, поэтому смотрим ещё и на название процессора
    apple_silicon = system == "Darwin" and (machine == "arm64" or "Apple" in brand)
    try:
        free = shutil.disk_usage(disk_path).free / 1024 ** 3
    except OSError:
        free = None
    import sys

    return SystemInfo(
        os_name=system,
        machine=machine,
        python_version=tuple(sys.version_info[:3]),  # type: ignore[arg-type]
        ram_gb=_detect_ram_gb(system, run),
        free_disk_gb=free,
        cpu_brand=brand or machine,
        apple_silicon=apple_silicon,
    )


# ---------- рекомендация модели ----------

def recommend_llm(info: SystemInfo) -> Tuple[Optional[str], str]:
    """Подбирает размер локальной модели Ollama под память. Названия - кандидаты, русский проверим на Этапе 3."""
    ram = info.ram_gb
    if ram is None:
        return None, "не удалось определить объём памяти"
    if ram < 6:
        return None, "памяти мало для локальной модели; понадобится бесплатный облачный вариант (только с твоего разрешения)"
    if ram < 12:
        model = "qwen2.5:3b"
        size_note = "компактная модель, чтобы осталась память системе"
    elif ram < 24:
        model = "qwen2.5:7b"
        size_note = "комфортный размер"
    else:
        model = "qwen2.5:14b"
        size_note = "крупная модель, нужна свободная память"
    if info.apple_silicon:
        hw = "Apple Silicon ускоряет модель через GPU"
    else:
        hw = ("без видеокарты модель считает на процессоре и работает медленно: "
              "сценарий может генерироваться несколько минут (работу Ollama на этом Mac проверим на Этапе 3)")
    return model, "%s; %s (кандидат, качество на русском проверим на Этапе 3)" % (hw, size_note)


# ---------- проверки ----------

def check_python(info: SystemInfo) -> Check:
    v = info.python_version
    text = "%d.%d.%d" % v
    if v < (3, 9):
        return Check("Python", FAIL, text + " - слишком старый", "Поставь свежий Python: brew install python@3.12")
    if v < (3, 11):
        return Check("Python", WARN, text + " - подойдёт для Этапа 1",
                     "Для следующих этапов лучше 3.11+: brew install python@3.12")
    return Check("Python", OK, text)


def check_ram(info: SystemInfo) -> Check:
    ram = info.ram_gb
    if ram is None:
        return Check("RAM", WARN, "не удалось определить")
    detail = "%.1f ГБ" % ram
    if ram < 6:
        return Check("RAM", FAIL, detail, "Для локальной модели нужно минимум 6 ГБ")
    if ram < 8:
        return Check("RAM", WARN, detail, "Мало: закрывай лишние программы во время работы")
    return Check("RAM", OK, detail)


def check_disk(info: SystemInfo) -> Check:
    free = info.free_disk_gb
    if free is None:
        return Check("Диск", WARN, "не удалось определить свободное место")
    detail = "свободно %.1f ГБ" % free
    if free < 5:
        return Check("Диск", FAIL, detail, "Освободи место: модели и видео занимают ~15 ГБ")
    if free < 15:
        return Check("Диск", WARN, detail, "Лучше иметь 15 ГБ и больше для моделей и видео")
    return Check("Диск", OK, detail)


def check_brew(info: SystemInfo, which: Callable[[str], Optional[str]] = shutil.which) -> Optional[Check]:
    if info.os_name != "Darwin":
        return None
    if which("brew") is None:
        return Check("Homebrew", WARN, "не найден",
                     "Установи с https://brew.sh - через него ставятся Python, ffmpeg и Ollama")
    return Check("Homebrew", OK, "найден")


def check_ffmpeg(
    info: SystemInfo,
    run: Runner = default_runner,
    which: Callable[[str], Optional[str]] = shutil.which,
) -> List[Check]:
    install = {
        "Darwin": "brew install ffmpeg",
        "Linux": "sudo apt install ffmpeg",
        "Windows": "winget install Gyan.FFmpeg",
    }.get(info.os_name, "установи ffmpeg с https://ffmpeg.org")
    ffmpeg, ffprobe = which("ffmpeg"), which("ffprobe")
    checks: List[Check] = []

    if not ffmpeg:
        checks.append(Check("ffmpeg", FAIL, "не найден (нужен с Этапа 2)", install))
    else:
        _, version_out = run([ffmpeg, "-version"])
        match = re.search(r"ffmpeg version (\S+)", version_out)
        version = match.group(1) if match else "версия неизвестна"
        _, encoders = run([ffmpeg, "-hide_banner", "-encoders"])
        _, filters = run([ffmpeg, "-hide_banner", "-filters"])
        has_x264 = re.search(r"^\s*V\S*\s+libx264\b", encoders, re.M) is not None
        has_subs = re.search(r"^\s*\S+\s+subtitles\s", filters, re.M) is not None
        if not has_x264:
            checks.append(Check("ffmpeg", FAIL, "%s, но нет кодека libx264 (H.264)" % version,
                                "Переустанови ffmpeg: " + install))
        elif not has_subs:
            checks.append(Check("ffmpeg", WARN, "%s, но нет фильтра subtitles (libass)" % version,
                                "Без него нельзя вжигать субтитры. Переустанови ffmpeg: " + install))
        else:
            checks.append(Check("ffmpeg", OK, "%s, libx264 и фильтр subtitles на месте" % version))

    if not ffprobe:
        checks.append(Check("ffprobe", FAIL, "не найден (ставится вместе с ffmpeg)", install))
    else:
        checks.append(Check("ffprobe", OK, "найден"))
    return checks


def check_ollama(
    info: SystemInfo,
    host: str,
    wanted_model: Optional[str],
    which: Callable[[str], Optional[str]] = shutil.which,
    fetch: Callable[[str], Optional[List[str]]] = fetch_ollama_models,
    exists: Callable[[str], bool] = os.path.exists,
) -> Check:
    installed = bool(which("ollama")) or (info.os_name == "Darwin" and exists("/Applications/Ollama.app"))
    if not installed:
        hint = "Скачай с https://ollama.com/download"
        if info.os_name == "Darwin":
            hint += " или: brew install --cask ollama"
        return Check("Ollama", WARN, "не установлена (нужна к Этапу 3)", hint)
    models = fetch(host)
    if models is None:
        return Check("Ollama", WARN, "установлена, но сервер %s не отвечает" % host,
                     "Запусти приложение Ollama (или команду `ollama serve`) и повтори doctor")
    if wanted_model and wanted_model not in models:
        have = ", ".join(models) if models else "пока нет"
        return Check("Ollama", WARN, "работает, но модели %s нет (скачаны: %s)" % (wanted_model, have),
                     "ollama pull %s" % wanted_model)
    return Check("Ollama", OK, "работает; модели: %s" % (", ".join(models) if models else "пока нет"))


def exit_code(checks: Sequence[Check]) -> int:
    return 1 if any(c.status == FAIL for c in checks) else 0


# ---------- запуск и отчёт ----------

def run_doctor(
    host: str = "http://localhost:11434",
    configured_model: str = "auto",
    disk_path: str = ".",
    run: Runner = default_runner,
    which: Callable[[str], Optional[str]] = shutil.which,
    fetch: Callable[[str], Optional[List[str]]] = fetch_ollama_models,
    exists: Callable[[str], bool] = os.path.exists,
) -> DoctorResult:
    info = gather_system_info(run=run, disk_path=disk_path)
    model, note = recommend_llm(info)
    wanted = model if configured_model == "auto" else configured_model
    checks: List[Check] = [check_python(info)]
    brew = check_brew(info, which)
    if brew is not None:
        checks.append(brew)
    checks.extend(check_ffmpeg(info, run, which))
    checks.append(check_ram(info))
    checks.append(check_disk(info))
    checks.append(check_ollama(info, host, wanted, which, fetch, exists))
    return DoctorResult(info=info, checks=checks, model=model, note=note)


_LABELS = {OK: "[ OK ]", WARN: "[WARN]", FAIL: "[FAIL]"}


def format_report(info: SystemInfo, checks: Sequence[Check], model: Optional[str], note: str) -> str:
    ram = "%.1f ГБ RAM" % info.ram_gb if info.ram_gb is not None else "RAM неизвестна"
    disk = "свободно %.1f ГБ" % info.free_disk_gb if info.free_disk_gb is not None else "диск неизвестен"
    lines = [
        "VIXO doctor",
        "Система: %s %s | %s | %s | %s | Python %d.%d.%d" % ((info.os_name, info.machine, info.cpu_brand, ram, disk) + tuple(info.python_version)),
        "",
    ]
    for c in checks:
        lines.append("%s %s: %s" % (_LABELS.get(c.status, c.status), c.name, c.detail))
        if c.hint:
            lines.append("         -> %s" % c.hint)
    lines.append("")
    if model:
        lines.append("Модель для локального ИИ (Ollama): %s - %s" % (model, note))
    else:
        lines.append("Модель для локального ИИ: не подобрана - %s" % note)
    fails = sum(1 for c in checks if c.status == FAIL)
    warns = sum(1 for c in checks if c.status == WARN)
    lines.append("Итог: ошибок %d, предупреждений %d" % (fails, warns))
    return "\n".join(lines)
