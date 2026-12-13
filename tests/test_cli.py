import json
import sqlite3

import pytest

from vixo import db
from vixo.cli import main


def make_config(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    return cfg


def test_init_db_creates_the_database_next_to_the_config(tmp_path, capsys):
    cfg = make_config(tmp_path)
    assert main(["--config", str(cfg), "init-db"]) == 0
    db_file = tmp_path / "data" / "vixo.db"
    assert db_file.exists()
    tables = {r[0] for r in sqlite3.connect(str(db_file)).execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"topics", "videos", "asset_licenses", "runs"} <= tables


def test_invalid_config_exits_with_code_2_and_explains(tmp_path, capsys):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("video:\n  max_second: 50\n", encoding="utf-8")
    assert main(["--config", str(cfg), "init-db"]) == 2
    assert "max_second" in capsys.readouterr().err


def test_status_before_init_tells_to_run_init_db(tmp_path, capsys):
    cfg = make_config(tmp_path)
    assert main(["--config", str(cfg), "status"]) == 0
    assert "init-db" in capsys.readouterr().out


def test_status_lists_video_counts_by_status(tmp_path, capsys):
    cfg = make_config(tmp_path)
    main(["--config", str(cfg), "init-db"])
    conn = db.connect(tmp_path / "data" / "vixo.db")
    topic = db.add_topic(conn, "Тема")
    video = db.create_video(conn, topic)
    db.set_video_status(conn, video, "rendered")
    conn.close()
    capsys.readouterr()
    assert main(["--config", str(cfg), "status"]) == 0
    assert "rendered: 1" in capsys.readouterr().out


def test_doctor_json_is_valid_and_exit_code_matches_its_checks(tmp_path, capsys):
    """Работает на реальной машине без подмен: doctor не должен падать, даже если нет ffmpeg или Ollama."""
    cfg = make_config(tmp_path)
    code = main(["--config", str(cfg), "doctor", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert {"system", "checks", "recommended_model"} <= set(payload)
    any_fail = any(c["status"] == "fail" for c in payload["checks"])
    assert code == (1 if any_fail else 0)


def test_doctor_works_without_any_config_file(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code = main(["doctor", "--json"])
    assert code in (0, 1)
    assert "checks" in json.loads(capsys.readouterr().out)


def test_telegram_hello_without_token_explains_what_is_missing(monkeypatch, capsys):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert main(["telegram-hello"]) == 1
    assert "TELEGRAM_BOT_TOKEN" in capsys.readouterr().err


def test_telegram_hello_does_not_print_the_chat_id(monkeypatch, capsys):
    """Ловит: chat id в журнале публичного репозитория."""
    from vixo import telegram

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.setattr(telegram, "hello", lambda token: 987654321)
    assert main(["telegram-hello"]) == 0
    out = capsys.readouterr()
    assert "987654321" not in out.out + out.err


def test_in_github_actions_the_error_becomes_a_visible_annotation(monkeypatch, capsys):
    """Ловит: причина сбоя спрятана в журнале, а на телефоне видно только красный крестик."""
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert main(["telegram-hello"]) == 1
    assert "::error title=Telegram::" in capsys.readouterr().out


def test_outside_github_actions_there_is_no_annotation(monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert main(["telegram-hello"]) == 1
    assert "::error" not in capsys.readouterr().out


# ---------- render-demo ----------

SMALL_VIDEO = "video:\n  width: 270\n  height: 480\n  fps: 12\n"


def test_demo_text_is_speakable_and_fits_the_shorts_window():
    """Ловит: демо-текст, который Silero не прочитает или который не влезает в 35-55 секунд."""
    from vixo.demo import DEMO_TEXT
    from vixo.narration import ToneEngine, build_narration, split_sentences
    import tempfile, os

    sentences = split_sentences(DEMO_TEXT)
    with tempfile.TemporaryDirectory() as tmp:
        segments = build_narration(sentences, ToneEngine(), os.path.join(tmp, "n.wav"), tail=0.0)
    assert 35 <= segments[-1].end <= 55


def test_render_demo_with_tone_engine_writes_a_video(tmp_path, capsys):
    import shutil
    if shutil.which("ffmpeg") is None:
        import pytest
        pytest.skip("нужен ffmpeg")
    cfg = tmp_path / "config.yaml"
    cfg.write_text(SMALL_VIDEO, encoding="utf-8")
    out = tmp_path / "demo.mp4"
    assert main(["--config", str(cfg), "render-demo", "--engine", "tone", "--out", str(out)]) == 0
    assert out.exists() and out.stat().st_size > 0
    assert "Длительность" in capsys.readouterr().out


def test_render_demo_send_requires_chat_id_before_rendering(tmp_path, monkeypatch, capsys):
    """Ловит: минуты рендера впустую, когда отправить всё равно некуда."""
    cfg = tmp_path / "config.yaml"
    cfg.write_text(SMALL_VIDEO, encoding="utf-8")
    out = tmp_path / "demo.mp4"
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    assert main(["--config", str(cfg), "render-demo", "--engine", "tone", "--out", str(out), "--send-telegram"]) == 1
    assert "TELEGRAM_CHAT_ID" in capsys.readouterr().err
    assert not out.exists()


def test_render_demo_sends_the_video_to_the_configured_chat(tmp_path, monkeypatch, capsys):
    import shutil
    if shutil.which("ffmpeg") is None:
        import pytest
        pytest.skip("нужен ffmpeg")
    from vixo import telegram

    cfg = tmp_path / "config.yaml"
    cfg.write_text(SMALL_VIDEO, encoding="utf-8")
    out = tmp_path / "demo.mp4"
    sent = {}
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "987654321")
    monkeypatch.setattr(telegram, "send_video", lambda token, chat_id, path, caption="": sent.update(chat_id=chat_id, path=str(path)))
    assert main(["--config", str(cfg), "render-demo", "--engine", "tone", "--out", str(out), "--send-telegram"]) == 0
    assert sent == {"chat_id": 987654321, "path": str(out)}
    shown = capsys.readouterr()
    assert "987654321" not in shown.out + shown.err


def test_unexpected_engine_failure_is_reported_with_its_type(tmp_path, monkeypatch, capsys):
    """Ловит: сбой нейросети неожиданного типа виден только как «exit code 1» без причины."""
    from vixo import cli

    class Broken:
        sample_rate = 24000

        def synthesize(self, sentence):
            raise KeyError("модель не нашла голос")

    cfg = tmp_path / "config.yaml"
    cfg.write_text(SMALL_VIDEO, encoding="utf-8")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setattr(cli, "_make_engine", lambda name, config: Broken())
    assert main(["--config", str(cfg), "render-demo", "--out", str(tmp_path / "demo.mp4")]) == 1
    shown = capsys.readouterr()
    assert "KeyError" in shown.err
    assert "::error title=render-demo::KeyError" in shown.out


# ---------- voice-samples ----------

def test_voice_sample_text_is_speakable():
    from vixo.demo import VOICE_SAMPLE_TEXT
    from vixo.narration import check_speakable, split_sentences

    for sentence in split_sentences(VOICE_SAMPLE_TEXT):
        check_speakable(sentence)


def test_voice_samples_are_rendered_for_every_voice_and_sent_in_order(tmp_path, monkeypatch, capsys):
    import shutil
    if shutil.which("ffmpeg") is None:
        import pytest
        pytest.skip("нужен ffmpeg")
    from pathlib import Path
    from vixo import telegram
    from vixo.silero_engine import SPEAKERS

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    out_dir = tmp_path / "samples"
    sent = []
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "987654321")
    monkeypatch.setattr(
        telegram, "send_audio",
        lambda token, chat_id, path, caption="", title="": sent.append((chat_id, Path(path).name, caption)),
    )
    code = main(["--config", str(cfg), "voice-samples", "--engine", "tone", "--out-dir", str(out_dir), "--send-telegram"])
    assert code == 0
    assert [name for (_c, name, _t) in sent] == ["%s.m4a" % v for v in SPEAKERS]
    assert all(chat == 987654321 for (chat, _n, _t) in sent)
    assert all(voice in caption for voice, (_c, _n, caption) in zip(SPEAKERS, sent))
    assert sorted(p.name for p in out_dir.glob("*.m4a")) == sorted("%s.m4a" % v for v in SPEAKERS)
    shown = capsys.readouterr()
    assert "987654321" not in shown.out + shown.err


def test_voice_samples_send_requires_chat_id_before_any_synthesis(tmp_path, monkeypatch, capsys):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    out_dir = tmp_path / "samples"
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    assert main(["--config", str(cfg), "voice-samples", "--engine", "tone", "--out-dir", str(out_dir), "--send-telegram"]) == 1
    assert "TELEGRAM_CHAT_ID" in capsys.readouterr().err
    assert not out_dir.exists()


# ---------- script-demo ----------

def _good_script_json():
    import json
    quotes = [
        "Радиоуглеродный анализ показал, что пергамент изготовлен в пятнадцатом веке",
        "Текст рукописи до сих пор не расшифрован",
    ]
    return json.dumps({
        "title": "Тайна рукописи",
        "sentences": ["Первая фраза ролика."] + ["Это важная часть истории про рукопись."] * 14
        + ["Как думаешь, кто её написал?"],
        "claims": [{"fact": "ф%d" % i, "quote": q} for i, q in enumerate(quotes)],
    }, ensure_ascii=False)


class _FakeClient:
    label = "fake-model-1"

    def generate_json(self, prompt):
        return _good_script_json()


def _fake_article(title="Рукопись Войнича"):
    from vixo.wiki import Article
    text = ("Радиоуглеродный анализ показал, что пергамент изготовлен в пятнадцатом веке. "
            "Текст рукописи до сих пор не расшифрован, а рисунки изображают неизвестные растения.")
    return Article(title, "https://ru.wikipedia.org/wiki/Рукопись_Войнича", text)


def test_script_demo_sends_the_script_with_source_and_verification(tmp_path, monkeypatch, capsys):
    from vixo import cli, telegram, wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    sent = {}
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "987654321")
    monkeypatch.setattr(wiki, "fetch_article", lambda topic, **kw: _fake_article())
    monkeypatch.setattr(cli, "_make_llm", lambda config, provider, model: _FakeClient())
    monkeypatch.setattr(telegram, "send_message", lambda token, chat_id, text: sent.update(chat_id=chat_id, text=text))
    assert main(["--config", str(cfg), "script-demo", "--model", "qwen2.5:7b", "--send-telegram"]) == 0
    assert sent["chat_id"] == 987654321
    assert "Тайна рукописи" in sent["text"]
    assert "Источник: https://ru.wikipedia.org/wiki/Рукопись_Войнича" in sent["text"]
    assert "2 из 2" in sent["text"]
    assert "fake-model-1" in sent["text"]
    shown = capsys.readouterr()
    assert "987654321" not in shown.out + shown.err


def test_script_demo_needs_an_explicit_model_when_config_says_auto(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")

    def must_not_be_called(*a, **kw):
        raise AssertionError("статью не нужно скачивать, пока не выбрана модель")

    monkeypatch.setattr(wiki, "fetch_article", must_not_be_called)
    assert main(["--config", str(cfg), "script-demo"]) == 1
    assert "--model" in capsys.readouterr().err


def test_script_demo_send_requires_chat_id_before_any_work(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.setattr(wiki, "fetch_article", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("рано")))
    assert main(["--config", str(cfg), "script-demo", "--model", "m", "--send-telegram"]) == 1
    assert "TELEGRAM_CHAT_ID" in capsys.readouterr().err


def test_script_demo_reports_a_missing_article(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")

    def not_found(topic, **kw):
        raise wiki.WikiError("Статья не найдена: %s" % topic)

    monkeypatch.setattr(wiki, "fetch_article", not_found)
    assert main(["--config", str(cfg), "script-demo", "--model", "m", "--topic", "абвгд"]) == 1
    assert "не найдена" in capsys.readouterr().err


def test_script_demo_with_gemini_needs_the_key_before_any_work(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(wiki, "fetch_article", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("рано")))
    assert main(["--config", str(cfg), "script-demo", "--provider", "gemini"]) == 1
    assert "GEMINI_API_KEY" in capsys.readouterr().err


def test_script_demo_handles_several_topics_and_keeps_going_after_a_failure(tmp_path, monkeypatch, capsys):
    from vixo import cli, telegram, wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    sent = []

    def fetch(topic, **kw):
        if topic == "плохая тема":
            raise wiki.WikiError("Статья не найдена: %s" % topic)
        return _fake_article(title=topic)

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "987654321")
    monkeypatch.setattr(wiki, "fetch_article", fetch)
    monkeypatch.setattr(cli, "_make_llm", lambda config, provider, model: _FakeClient())
    monkeypatch.setattr(telegram, "send_message", lambda token, chat_id, text: sent.append(text))
    code = main(["--config", str(cfg), "script-demo", "--model", "m", "--send-telegram",
                 "--topic", "Первая тема", "--topic", "плохая тема", "--topic", "Третья тема"])
    assert code == 1  # одна из тем не удалась
    assert len(sent) == 2
    assert "Тема: Первая тема" in sent[0]
    assert "Тема: Третья тема" in sent[1]
    assert "плохая тема" in capsys.readouterr().err


def test_annotation_title_escapes_characters_that_would_cut_it(monkeypatch, capsys):
    """Ловит: название темы с запятой обрезается в карточке ошибки на странице Actions."""
    from vixo import cli

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    cli._error("script-demo (Грин, Хетти: тест)", "сообщение")
    assert "::error title=script-demo (Грин%2C Хетти%3A тест)::сообщение" in capsys.readouterr().out


# ---------- make-video ----------

def _patch_for_make_video(monkeypatch, tmp_path):
    from vixo import cli, telegram, wiki
    from vixo.narration import ToneEngine

    cfg = tmp_path / "config.yaml"
    cfg.write_text("video:\n  width: 270\n  height: 480\n  fps: 10\n", encoding="utf-8")
    sent = {"video": [], "text": []}
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "987654321")
    monkeypatch.setattr(wiki, "fetch_article", lambda topic, **kw: _fake_article(title=topic))
    monkeypatch.setattr(cli, "_make_llm", lambda config, provider, model: _FakeClient())
    monkeypatch.setattr(cli, "_make_engine", lambda name, config: ToneEngine())
    monkeypatch.setattr(telegram, "send_video",
                        lambda token, chat_id, path, caption="": sent["video"].append((chat_id, str(path), caption)))
    monkeypatch.setattr(telegram, "send_message", lambda token, chat_id, text: sent["text"].append((chat_id, text)))
    return cfg, sent


def test_make_video_sends_the_video_and_the_script(tmp_path, monkeypatch, capsys):
    import shutil
    if shutil.which("ffmpeg") is None:
        import pytest
        pytest.skip("нужен ffmpeg")
    cfg, sent = _patch_for_make_video(monkeypatch, tmp_path)
    out = tmp_path / "video.mp4"
    code = main(["--config", str(cfg), "make-video", "--model", "m", "--engine", "tone", "--topic", "Тема про рукопись",
                 "--out", str(out), "--send-telegram"])
    assert code == 0
    assert out.exists()
    (chat, path, caption), = sent["video"]
    assert chat == 987654321 and path == str(out)
    assert "Тайна рукописи" in caption
    assert "Тема: Тема про рукопись" in caption
    assert "Источник: https://ru.wikipedia.org/wiki/Рукопись_Войнича" in caption
    (chat2, text), = sent["text"]
    assert chat2 == 987654321 and "Первая фраза ролика." in text
    shown = capsys.readouterr()
    assert "987654321" not in shown.out + shown.err


def test_make_video_checks_the_gemini_key_before_any_work(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(wiki, "fetch_article", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("рано")))
    assert main(["--config", str(cfg), "make-video", "--provider", "gemini"]) == 1
    assert "GEMINI_API_KEY" in capsys.readouterr().err


def test_make_video_send_requires_chat_id_before_any_work(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456789:AAH_fake-token-for-tests_0123456789abc")
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.setattr(wiki, "fetch_article", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("рано")))
    assert main(["--config", str(cfg), "make-video", "--model", "m", "--send-telegram"]) == 1
    assert "TELEGRAM_CHAT_ID" in capsys.readouterr().err


def test_make_video_reports_pipeline_failures_as_errors(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")

    def not_found(topic, **kw):
        raise wiki.WikiError("Статья не найдена: %s" % topic)

    monkeypatch.setattr(wiki, "fetch_article", not_found)
    assert main(["--config", str(cfg), "make-video", "--model", "m", "--topic", "абвгд"]) == 1
    assert "не найдена" in capsys.readouterr().err


# ---------- make-video: стоковый фон ----------

def _real_picture(tmp_path):
    """Настоящая маленькая картинка: ролик, у которого фон не нашёлся ни в одной сцене, считается ошибкой."""
    import subprocess
    pic = tmp_path / "scene.png"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=200x200:rate=1:duration=1", "-frames:v", "1", str(pic)], check=True)
    return pic


def test_make_video_with_pexels_needs_the_key_before_any_work(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    monkeypatch.delenv("PEXELS_API_KEY", raising=False)
    monkeypatch.setattr(wiki, "fetch_article", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("рано")))
    assert main(["--config", str(cfg), "make-video", "--model", "m", "--visuals", "pexels"]) == 1
    assert "PEXELS_API_KEY" in capsys.readouterr().err


def test_make_video_with_pexels_uses_stock_scenes_and_sends_credits(tmp_path, monkeypatch, capsys):
    import shutil
    if shutil.which("ffmpeg") is None:
        import pytest
        pytest.skip("нужен ffmpeg")
    from vixo import visuals as visuals_mod
    from vixo.visuals import SceneAsset

    pic = _real_picture(tmp_path)

    class OneClipVisuals:
        def assets_for(self, scenes):  # фон нашёлся только у первой сцены
            return [SceneAsset(scene, pic if i == 0 else None, None, "image") for i, scene in enumerate(scenes)]

        def credits(self, assets):
            return ["Анна (https://www.pexels.com/@anna)"]

    cfg, sent = _patch_for_make_video(monkeypatch, tmp_path)
    monkeypatch.setenv("PEXELS_API_KEY", "FAKEPEXELSKEY0123456789abcdefghijklmnopqrstu")
    seen = {}
    monkeypatch.setattr(visuals_mod, "pexels_source",
                        lambda key, cache_dir, default_query="x": seen.update(key=key, cache=str(cache_dir)) or OneClipVisuals())
    out = tmp_path / "video.mp4"
    assert main(["--config", str(cfg), "make-video", "--model", "m", "--engine", "tone", "--visuals", "pexels",
                 "--out", str(out), "--send-telegram"]) == 0
    assert seen["key"].startswith("FAKEPEXELS")
    assert seen["cache"].startswith(str(tmp_path))
    (chat, path, caption), = sent["video"]
    assert "Фон: стоковое видео в 1 из" in caption
    (_chat, text), = sent["text"]
    assert "Кадры: Анна (https://www.pexels.com/@anna)" in text
    shown = capsys.readouterr()
    assert "FAKEPEXELS" not in shown.out + shown.err


# ---------- make-video: ИИ-картинки (FLUX через Cloudflare) ----------

CF_ENV = {"CLOUDFLARE_ACCOUNT_ID": "0123456789abcdef0123456789abcdef", "CLOUDFLARE_API_TOKEN": "cfut_FAKE_TOKEN_0123456789abcdefghijklmnopqrstuvwxyz"}


def _clear_visual_env(monkeypatch):
    for name in ("CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN", "PEXELS_API_KEY"):
        monkeypatch.delenv(name, raising=False)


def test_make_video_with_flux_needs_both_cloudflare_secrets_before_any_work(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    _clear_visual_env(monkeypatch)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", CF_ENV["CLOUDFLARE_ACCOUNT_ID"])  # токена нет
    monkeypatch.setattr(wiki, "fetch_article", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("рано")))
    assert main(["--config", str(cfg), "make-video", "--model", "m", "--visuals", "flux"]) == 1
    assert "CLOUDFLARE_API_TOKEN" in capsys.readouterr().err


class _OnePicture:
    query_style = "image"
    scene_label = "ИИ-картинки"
    default_query = "mysterious scene"

    def __init__(self, picture):
        self.picture = picture

    def assets_for(self, scenes):  # картинка получилась только у первой сцены
        from vixo.visuals import SceneAsset
        return [SceneAsset(scene, self.picture if i == 0 else None, None, "image") for i, scene in enumerate(scenes)]

    def credits(self, assets):
        return ["Иллюстрации созданы ИИ: FLUX.1 schnell (Cloudflare Workers AI)"]


def test_make_video_with_flux_uses_the_image_source_and_reports_credits(tmp_path, monkeypatch, capsys):
    import shutil
    if shutil.which("ffmpeg") is None:
        import pytest
        pytest.skip("нужен ffmpeg")
    from vixo import visuals as visuals_mod

    cfg, sent = _patch_for_make_video(monkeypatch, tmp_path)
    _clear_visual_env(monkeypatch)
    for name, value in CF_ENV.items():
        monkeypatch.setenv(name, value)
    seen = {}
    monkeypatch.setattr(visuals_mod, "flux_source",
                        lambda account, token, cache_dir, style, steps: seen.update(account=account, style=style, steps=steps) or _OnePicture(_real_picture(tmp_path)))
    out = tmp_path / "video.mp4"
    assert main(["--config", str(cfg), "make-video", "--model", "m", "--engine", "tone", "--visuals", "flux",
                 "--out", str(out), "--send-telegram"]) == 0
    assert seen["account"] == CF_ENV["CLOUDFLARE_ACCOUNT_ID"]
    assert "no text" in seen["style"] and seen["steps"] == 4
    (_chat, _path, caption), = sent["video"]
    assert "Фон: ИИ-картинки в 1 из" in caption
    (_chat, text), = sent["text"]
    assert "Кадры: Иллюстрации созданы ИИ" in text
    shown = capsys.readouterr()
    assert CF_ENV["CLOUDFLARE_API_TOKEN"] not in shown.out + shown.err


def test_auto_prefers_ai_images_over_stock_footage_when_both_are_configured(tmp_path, monkeypatch):
    import shutil
    if shutil.which("ffmpeg") is None:
        import pytest
        pytest.skip("нужен ffmpeg")
    from vixo import visuals as visuals_mod

    cfg, sent = _patch_for_make_video(monkeypatch, tmp_path)
    _clear_visual_env(monkeypatch)
    for name, value in CF_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("PEXELS_API_KEY", "FAKEPEXELSKEY0123456789abcdefghijklmnopqrstu")
    used = []
    pic = _real_picture(tmp_path)
    monkeypatch.setattr(visuals_mod, "flux_source", lambda *a, **kw: used.append("flux") or _OnePicture(pic))
    monkeypatch.setattr(visuals_mod, "pexels_source", lambda *a, **kw: used.append("pexels") or _OnePicture(pic))
    out = tmp_path / "video.mp4"
    assert main(["--config", str(cfg), "make-video", "--model", "m", "--engine", "tone", "--out", str(out)]) == 0
    assert used == ["flux"]


def test_make_video_fails_with_the_reason_and_sends_nothing_when_no_scene_got_a_picture(tmp_path, monkeypatch, capsys):
    """Ловит: серый ролик уходит в Telegram как «успешный», а причина остаётся только в журнале запуска."""
    import shutil
    if shutil.which("ffmpeg") is None:
        import pytest
        pytest.skip("нужен ffmpeg")
    from vixo import visuals as visuals_mod

    class NothingWorked(_OnePicture):
        problems = ["сцена 0: Cloudflare отклонил запрос (HTTP 400): Bad input"]

        def assets_for(self, scenes):
            from vixo.visuals import SceneAsset
            return [SceneAsset(scene, None, None, "image") for scene in scenes]

    cfg, sent = _patch_for_make_video(monkeypatch, tmp_path)
    _clear_visual_env(monkeypatch)
    for name, value in CF_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(visuals_mod, "flux_source", lambda *a, **kw: NothingWorked(None))
    out = tmp_path / "video.mp4"
    assert main(["--config", str(cfg), "make-video", "--model", "m", "--engine", "tone", "--visuals", "flux",
                 "--out", str(out), "--send-telegram"]) == 1
    assert "HTTP 400" in capsys.readouterr().err
    assert not sent["video"]


def test_check_secrets_command_prints_lengths_not_values(monkeypatch, capsys, tmp_path):
    from tests.test_secrets_check import GOOD

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    for name, value in GOOD.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "12345")  # заведомо неверный
    assert main(["--config", str(cfg), "check-secrets"]) == 1
    shown = capsys.readouterr()
    assert "CLOUDFLARE_ACCOUNT_ID" in shown.out
    for value in list(GOOD.values()) + ["12345"]:
        assert value not in shown.out + shown.err


def test_make_video_rejects_a_malformed_cloudflare_account_id_before_any_work(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    _clear_visual_env(monkeypatch)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "12345")
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", CF_ENV["CLOUDFLARE_API_TOKEN"])
    monkeypatch.setattr(wiki, "fetch_article", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("рано")))
    assert main(["--config", str(cfg), "make-video", "--model", "m", "--visuals", "flux"]) == 1
    err = capsys.readouterr().err
    assert "CLOUDFLARE_ACCOUNT_ID" in err and "5" in err


def test_check_secrets_online_report_has_one_line_per_secret(monkeypatch, capsys, tmp_path):
    from tests.test_secrets_check import GOOD
    from vixo import secrets_check

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    for name, value in GOOD.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)  # в Actions печатаются ещё и строки ::error/::notice с теми же именами
    monkeypatch.setattr(secrets_check, "check_online", lambda env: [
        secrets_check.SecretResult("GEMINI_API_KEY", False, True, True, "Google не принял ключ (HTTP 400)")])
    assert main(["--config", str(cfg), "check-secrets", "--online"]) == 1
    out = capsys.readouterr().out
    assert out.count("GEMINI_API_KEY") == 1
    assert "HTTP 400" in out


def test_make_video_rejects_a_malformed_cloudflare_token_before_any_work(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    _clear_visual_env(monkeypatch)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", CF_ENV["CLOUDFLARE_ACCOUNT_ID"])
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "a" * 33)
    monkeypatch.setattr(wiki, "fetch_article", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("рано")))
    assert main(["--config", str(cfg), "make-video", "--model", "m", "--visuals", "flux"]) == 1
    err = capsys.readouterr().err
    assert "CLOUDFLARE_API_TOKEN" in err and "33" in err
    assert "a" * 33 not in err


# ---------- make-video --format kids ----------

KIDS_LINES = [
    "Солнышко встало, и зайка проснулся рано.",
    "Зайка морковку нашёл у зелёной реки.",
    "Весело, весело, пляшем мы вместе!",
    "Ёжик с красным яблоком шагает по тропинке.",
    "Мишка медовый горшочек несёт для друзей.",
    "Весело, весело, пляшем мы вместе!",
    "Рыжая лисичка машет пушистым хвостиком.",
    "Белочка шишки на ёлке считает вслух.",
    "Весело, весело, пляшем мы вместе!",
    "Птички над домиком звонкую песенку поют.",
    "Котик на тёплом солнышке тихо мурлычет.",
    "Весело, весело, пляшем мы вместе!",
]


class _KidsClient:
    label = "fake-kids-model"

    def __init__(self):
        self.prompts = []

    def generate_json(self, prompt):
        self.prompts.append(prompt)
        return json.dumps({"title": "Весёлый лес", "sentences": KIDS_LINES,
                           "visuals": ["A cute bunny in a sunny meadow, bright pastel colors"] * len(KIDS_LINES)},
                          ensure_ascii=False)


def _never_wikipedia(monkeypatch):
    from vixo import wiki
    monkeypatch.setattr(wiki, "fetch_article", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("Википедия не нужна")))


def test_kids_format_makes_a_rhyme_without_wikipedia_and_sends_it(tmp_path, monkeypatch, capsys):
    import shutil
    if shutil.which("ffmpeg") is None:
        import pytest
        pytest.skip("нужен ffmpeg")
    from vixo import cli, kids, visuals as visuals_mod
    from vixo.config import config_from_dict

    cfg, sent = _patch_for_make_video(monkeypatch, tmp_path)
    _never_wikipedia(monkeypatch)
    client = _KidsClient()
    monkeypatch.setattr(cli, "_make_llm", lambda config, provider, model: client)
    _clear_visual_env(monkeypatch)
    for name, value in CF_ENV.items():
        monkeypatch.setenv(name, value)
    seen = {}
    monkeypatch.setattr(visuals_mod, "flux_source",
                        lambda account, token, cache_dir, style, steps: seen.update(style=style) or _OnePicture(_real_picture(tmp_path)))
    out = tmp_path / "video.mp4"
    assert main(["--config", str(cfg), "make-video", "--format", "kids", "--model", "m", "--engine", "tone", "--visuals", "flux",
                 "--topic", "  Считаем   зверят\n", "--out", str(out), "--send-telegram"]) == 0
    assert seen["style"] == config_from_dict({}).kids.image_style  # мультяшный стиль детского режима, а не стиль историй
    assert "Считаем зверят" in client.prompts[0]
    (_chat, _path, caption), = sent["video"]
    assert "Тема: Считаем зверят" in caption and "Весёлый лес" in caption
    assert "Факты подтверждены" not in caption and "Источник:" not in caption
    assert "отметить «для детей»" in caption
    (_chat2, text), = sent["text"]
    assert text.startswith("Стишок для малышей (проба)") and "Зайка морковку нашёл у зелёной реки." in text
    shown = capsys.readouterr()
    assert "факты подтверждены" not in (shown.out + shown.err).lower()
    assert "Видео готово" in shown.out
    assert CF_ENV["CLOUDFLARE_API_TOKEN"] not in shown.out + shown.err


@pytest.mark.parametrize("topic_args", [["--topic", ""], ["--topic", "   \n "], []])
def test_kids_format_without_a_topic_is_a_clear_error_before_any_work(tmp_path, monkeypatch, capsys, topic_args):
    """Ловит: детский ролик про «Танцевальную эпидемию» (тема по умолчанию для историй) или падение где-то глубоко."""
    from vixo import cli, visuals as visuals_mod

    cfg, sent = _patch_for_make_video(monkeypatch, tmp_path)
    _never_wikipedia(monkeypatch)
    monkeypatch.setattr(cli, "_make_llm", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("рано")))
    monkeypatch.setattr(visuals_mod, "flux_source", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("рано")))
    _clear_visual_env(monkeypatch)
    for name, value in CF_ENV.items():
        monkeypatch.setenv(name, value)
    assert main(["--config", str(cfg), "make-video", "--format", "kids", "--model", "m", "--send-telegram"] + topic_args) == 1
    assert "Тема" in capsys.readouterr().err
    assert sent == {"video": [], "text": []}


@pytest.mark.parametrize("mode", ["pexels", "none"])
def test_kids_format_needs_ai_pictures_and_says_so_before_any_work(tmp_path, monkeypatch, capsys, mode):
    cfg, sent = _patch_for_make_video(monkeypatch, tmp_path)
    _never_wikipedia(monkeypatch)
    _clear_visual_env(monkeypatch)
    monkeypatch.setenv("PEXELS_API_KEY", "pexels-fake-key")
    assert main(["--config", str(cfg), "make-video", "--format", "kids", "--model", "m", "--visuals", mode,
                 "--topic", "Считаем зверят", "--send-telegram"]) == 1
    assert "ИИ-картин" in capsys.readouterr().err
    assert sent == {"video": [], "text": []}


def test_stories_format_still_defaults_to_the_old_topic(tmp_path, monkeypatch, capsys):
    from vixo import wiki

    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}\n", encoding="utf-8")
    _clear_visual_env(monkeypatch)
    asked = []
    monkeypatch.setattr(wiki, "fetch_article", lambda topic, **kw: asked.append(topic) or (_ for _ in ()).throw(RuntimeError("стоп")))
    assert main(["--config", str(cfg), "make-video", "--model", "m"]) == 1
    assert asked == ["Танцевальная эпидемия 1518 года"]


def test_an_unknown_format_is_rejected_by_the_parser(tmp_path, capsys):
    cfg = make_config(tmp_path)
    with pytest.raises(SystemExit) as stop:
        main(["--config", str(cfg), "make-video", "--format", "adult"])
    assert stop.value.code == 2
