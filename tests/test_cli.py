import json
import sqlite3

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
