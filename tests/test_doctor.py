import sys

import pytest

from vixo import doctor
from vixo.doctor import Check, SystemInfo


def make_info(**over):
    base = dict(
        os_name="Darwin",
        machine="arm64",
        python_version=(3, 12, 1),
        ram_gb=16.0,
        free_disk_gb=100.0,
        cpu_brand="Apple M1",
        apple_silicon=True,
    )
    base.update(over)
    return SystemInfo(**base)


def by_name(checks, name):
    matches = [c for c in checks if c.name == name]
    assert len(matches) == 1, "ожидали одну проверку %r, нашли %r" % (name, [c.name for c in checks])
    return matches[0]


# ---------- рекомендация модели ----------

@pytest.mark.parametrize(
    "apple, ram, want",
    [
        (True, 8.0, "qwen2.5:3b"),
        (True, 16.0, "qwen2.5:7b"),
        (True, 32.0, "qwen2.5:14b"),
        (False, 8.0, "qwen2.5:3b"),
        (False, 16.0, "qwen2.5:7b"),
        (True, 4.0, None),
        (True, None, None),
        (True, 5.9, None),
        (True, 6.0, "qwen2.5:3b"),
        (True, 11.9, "qwen2.5:3b"),
        (True, 12.0, "qwen2.5:7b"),
        (True, 23.9, "qwen2.5:7b"),
        (True, 24.0, "qwen2.5:14b"),
    ],
)
def test_recommend_llm_picks_model_by_ram(apple, ram, want):
    """Ловит: модель, которая не влезает в память и валит весь конвейер."""
    info = make_info(apple_silicon=apple, ram_gb=ram, machine="arm64" if apple else "x86_64")
    model, _note = doctor.recommend_llm(info)
    assert model == want


def test_intel_mac_gets_a_slowness_warning_apple_silicon_does_not():
    _, intel_note = doctor.recommend_llm(make_info(apple_silicon=False, machine="x86_64", ram_gb=8.0))
    _, m1_note = doctor.recommend_llm(make_info(apple_silicon=True, ram_gb=8.0))
    assert "медленно" in intel_note
    assert "медленно" not in m1_note


# ---------- Python / RAM / диск ----------

@pytest.mark.parametrize(
    "version, want",
    [((3, 8, 19), "fail"), ((3, 9, 0), "warn"), ((3, 10, 12), "warn"), ((3, 11, 0), "ok")],
)
def test_python_version_status(version, want):
    assert doctor.check_python(make_info(python_version=version)).status == want


@pytest.mark.parametrize(
    "ram, want",
    [(5.9, "fail"), (6.0, "warn"), (7.9, "warn"), (8.0, "ok"), (None, "warn")],
)
def test_ram_status(ram, want):
    assert doctor.check_ram(make_info(ram_gb=ram)).status == want


@pytest.mark.parametrize(
    "free, want", [(4.9, "fail"), (5.0, "warn"), (14.9, "warn"), (15.0, "ok")]
)
def test_disk_status(free, want):
    assert doctor.check_disk(make_info(free_disk_gb=free)).status == want


# ---------- ffmpeg ----------

FFMPEG_VERSION = "ffmpeg version 7.1.1 Copyright (c) 2000-2025 the FFmpeg developers\nbuilt with Apple clang\n"
ENCODERS_OK = (
    " V....D libx264              libx264 H.264 / AVC / MPEG-4 AVC / MPEG-4 part 10 (codec h264)\n"
    " V....D libx265              libx265 H.265 / HEVC (codec hevc)\n"
)
ENCODERS_NO_X264 = " V....D mpeg4                MPEG-4 part 2\n"
FILTERS_OK = (
    " ... scale             V->V       Scale the input video size and/or convert the image format.\n"
    " ... subtitles         V->V       Render text subtitles onto input video using the libass library.\n"
)
FILTERS_NO_SUBS = " ... scale             V->V       Scale the input video size and/or convert the image format.\n"


def ffmpeg_runner(encoders=ENCODERS_OK, filters=FILTERS_OK):
    def run(cmd):
        last = cmd[-1]
        if last == "-version":
            return 0, FFMPEG_VERSION
        if last == "-encoders":
            return 0, encoders
        if last == "-filters":
            return 0, filters
        return 1, "unexpected command: %r" % (cmd,)

    return run


def present(name):
    return "/opt/homebrew/bin/" + name


def test_missing_ffmpeg_fails_with_brew_hint_on_mac():
    checks = doctor.check_ffmpeg(make_info(), ffmpeg_runner(), lambda name: None)
    assert by_name(checks, "ffmpeg").status == "fail"
    assert "brew install ffmpeg" in by_name(checks, "ffmpeg").hint
    assert by_name(checks, "ffprobe").status == "fail"


def test_complete_ffmpeg_passes_and_reports_version():
    checks = doctor.check_ffmpeg(make_info(), ffmpeg_runner(), present)
    assert by_name(checks, "ffmpeg").status == "ok"
    assert "7.1.1" in by_name(checks, "ffmpeg").detail
    assert by_name(checks, "ffprobe").status == "ok"


def test_ffmpeg_without_libx264_fails():
    """Ловит: ffmpeg без H.264 - видео не загрузится на YouTube."""
    checks = doctor.check_ffmpeg(make_info(), ffmpeg_runner(encoders=ENCODERS_NO_X264), present)
    ff = by_name(checks, "ffmpeg")
    assert ff.status == "fail"
    assert "libx264" in ff.detail


def test_ffmpeg_without_subtitles_filter_warns():
    """Ловит: сборка без libass - субтитры нельзя будет вжечь в видео."""
    checks = doctor.check_ffmpeg(make_info(), ffmpeg_runner(filters=FILTERS_NO_SUBS), present)
    ff = by_name(checks, "ffmpeg")
    assert ff.status == "warn"
    assert "subtitles" in ff.detail


# ---------- Ollama ----------

def test_ollama_not_installed_warns_with_download_hint():
    check = doctor.check_ollama(
        make_info(), "http://localhost:11434", "qwen2.5:3b",
        which=lambda name: None, fetch=lambda host: None, exists=lambda path: False,
    )
    assert check.status == "warn"
    assert "ollama.com" in check.hint


def test_ollama_installed_but_server_down_asks_to_start_it():
    check = doctor.check_ollama(
        make_info(), "http://localhost:11434", "qwen2.5:3b",
        which=lambda name: None, fetch=lambda host: None,
        exists=lambda path: path == "/Applications/Ollama.app",
    )
    assert check.status == "warn"
    assert "запусти" in check.hint.lower()


def test_ollama_running_without_the_wanted_model_gives_pull_command():
    calls = []

    def fetch(host):
        calls.append(host)
        return ["llama3.2:1b"]

    check = doctor.check_ollama(
        make_info(), "http://example:9999", "qwen2.5:3b",
        which=lambda name: "/usr/local/bin/ollama", fetch=fetch, exists=lambda path: False,
    )
    assert calls == ["http://example:9999"]
    assert check.status == "warn"
    assert "ollama pull qwen2.5:3b" in check.hint


def test_ollama_running_with_the_wanted_model_is_ok():
    check = doctor.check_ollama(
        make_info(), "http://localhost:11434", "qwen2.5:3b",
        which=lambda name: "/usr/local/bin/ollama",
        fetch=lambda host: ["qwen2.5:3b", "llama3.2:1b"], exists=lambda path: False,
    )
    assert check.status == "ok"


# ---------- brew ----------

def test_brew_missing_on_mac_warns_with_site():
    check = doctor.check_brew(make_info(), lambda name: None)
    assert check.status == "warn"
    assert "brew.sh" in check.hint


def test_brew_check_is_skipped_outside_macos():
    assert doctor.check_brew(make_info(os_name="Linux"), lambda name: None) is None


# ---------- сбор данных о системе ----------

def sysctl_runner(brand, memsize):
    def run(cmd):
        if cmd == ["sysctl", "-n", "machdep.cpu.brand_string"]:
            return 0, brand + "\n"
        if cmd == ["sysctl", "-n", "hw.memsize"]:
            return 0, str(memsize) + "\n"
        return 1, ""

    return run


def test_m1_mac_is_detected_as_apple_silicon_with_ram():
    info = doctor.gather_system_info(
        run=sysctl_runner("Apple M1", 8 * 1024 ** 3), system="Darwin", machine="arm64"
    )
    assert info.apple_silicon is True
    assert info.ram_gb == 8.0
    assert info.cpu_brand == "Apple M1"


def test_m1_under_rosetta_is_still_apple_silicon():
    """Ловит: Python под Rosetta сообщает x86_64 и принимает M1 за Intel."""
    info = doctor.gather_system_info(
        run=sysctl_runner("Apple M1", 8 * 1024 ** 3), system="Darwin", machine="x86_64"
    )
    assert info.apple_silicon is True


def test_intel_mac_is_not_apple_silicon():
    info = doctor.gather_system_info(
        run=sysctl_runner("Intel(R) Core(TM) i5-1030NG7 CPU @ 1.10GHz", 16 * 1024 ** 3),
        system="Darwin", machine="x86_64",
    )
    assert info.apple_silicon is False
    assert info.ram_gb == 16.0
    assert "Intel" in info.cpu_brand


def test_failed_sysctl_gives_unknown_ram_instead_of_crashing():
    info = doctor.gather_system_info(run=lambda cmd: (1, ""), system="Darwin", machine="arm64")
    assert info.ram_gb is None


def test_real_machine_probe_reports_this_python_and_some_disk():
    info = doctor.gather_system_info()
    assert info.python_version == tuple(sys.version_info[:3])
    assert info.free_disk_gb > 0


# ---------- итоговый отчёт ----------

def test_exit_code_is_nonzero_only_when_something_failed():
    ok = Check("a", "ok", "fine")
    warn = Check("b", "warn", "meh")
    fail = Check("c", "fail", "broken")
    assert doctor.exit_code([ok, warn]) == 0
    assert doctor.exit_code([ok, warn, fail]) == 1


def test_report_shows_hints_of_problems_and_the_recommended_model():
    checks = [
        Check("ffmpeg", "fail", "не найден", hint="brew install ffmpeg"),
        Check("RAM", "ok", "16 ГБ"),
    ]
    text = doctor.format_report(make_info(), checks, "qwen2.5:7b", "подходит")
    assert "brew install ffmpeg" in text
    assert "qwen2.5:7b" in text
    assert "Apple M1" in text
