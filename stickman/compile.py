"""Еженедельная компиляция (владелец 26.12): лучшие Shorts недели → одно длинное горизонтальное видео 1920x1080.

    python -m stickman.compile --days 7 --out data/output/compile            # только собрать
    python -m stickman.compile --days 7 --out data/output/compile --publish  # собрать и выложить на YouTube

Зачем: часы просмотра длинных видео (второй путь к монетизации — 4 000 ч/год) и зрители на ТВ.
Ничего нового не рисуется: эпизоды пересобираются движком из stickman/episodes, вертикальный кадр ставится
по центру на размытый фон, между ними — фирменные заставки. В описании — главы (0:00 ...).
Журнал: stickman/compilations/week_<N>.json; повторный запуск за ту же неделю не дублирует видео.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PUBLISHED = ROOT / "published"
JOURNAL = ROOT / "compilations"
W, H, FPS = 1920, 1080, 30
YELLOW, ORANGE, RED, INK = "#ffc531", "#ff7a45", "#e53935", "#23232b"
INTRO, OUTRO = "Intro", "Subscribe"
FONT = ROOT / "engine" / "assets" / "fonts" / "Poppins-Bold.ttf"


def pick(days: int, now: dt.datetime, limit: int = 20, published: Path = PUBLISHED) -> list:
    """Опубликованные на YouTube Shorts за последние `days` дней, по порядку выхода, только с папкой эпизода."""
    since = now - dt.timedelta(days=days)
    out = []
    for f in sorted(published.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        at = d.get("published_at") or ""
        if not d.get("youtube_id") or not at:
            continue
        when = dt.datetime.fromisoformat(at.replace("Z", "+00:00"))
        if when >= since and (ROOT / "episodes" / d["slug"] / "episode.py").exists() and is_stickman(d["slug"]):
            out.append({"slug": d["slug"], "title": clean_title(d.get("title", d["slug"])), "at": at})
    out.sort(key=lambda x: x["at"])
    return out[-limit:]


def is_stickman(slug: str, episodes: Path = ROOT / "episodes") -> bool:
    """Только стикмен (владелец 28.12): блочный стиль (отменён 23.12) в компиляции не берём."""
    try:
        e = json.loads((episodes / slug / "episode.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    text = " ".join([e.get("description", ""), " ".join(e.get("tags", [])), e.get("style", "")]).lower()
    return "blocky" not in text and e.get("style") != "blocky"


def clean_title(t: str) -> str:
    return " ".join(w for w in t.replace("#Shorts", "").split() if not w.startswith("#")).strip()


def week_number(journal: Path = JOURNAL) -> int:
    return len(list(journal.glob("week_*.json"))) + 1


def chapters(names: list, durations: list) -> str:
    """Главы YouTube: первая 0:00, каждая ≥ 10 с."""
    lines, t = [], 0.
    for name, d in zip(names, durations):
        lines.append("%d:%02d %s" % (int(t)//60, int(t) % 60, name))
        t += d
    return "\n".join(lines)


def card(path: Path, big: str, small: str):
    im = Image.new("RGB", (W, H), YELLOW)
    d = ImageDraw.Draw(im)
    for i in range(-H, W, 160):
        d.polygon([(i, 0), (i+80, 0), (i+80+H*.6, H), (i+H*.6, H)], fill="#ffbd1f")
    d.rectangle((0, 380, W, 700), fill=ORANGE)
    avatar = ROOT.parent / "brand" / "avatar.png"
    if avatar.exists():
        a = Image.open(avatar).convert("RGBA").resize((300, 300))
        m = Image.new("L", a.size, 0)
        ImageDraw.Draw(m).ellipse((0, 0, 299, 299), fill=255)
        im.paste(a, (170, 390), m)
    d.text((1130, 490), big, font=ImageFont.truetype(str(FONT), 110), anchor="mm", fill="white",
           stroke_width=8, stroke_fill=INK)
    d.text((1130, 610), small, font=ImageFont.truetype(str(FONT), 56), anchor="mm", fill=INK)
    im.save(path)


def logo_wav(path: Path, seconds: float):
    sys.path.insert(0, str(ROOT / "engine"))
    import numpy as np
    import sound
    x = np.zeros(int(sound.SR*seconds))
    lg = sound.stick_logo()
    x[int(.3*sound.SR):int(.3*sound.SR)+len(lg)] += lg[:len(x)-int(.3*sound.SR)]
    x = x/max(1e-9, abs(x).max())*.7
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sound.SR)
        w.writeframes((x*32767).astype("<i2").tobytes())


ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


def duration(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def card_segment(out: Path, img: Path, wav: Path, seconds: float):
    ff("-loop", "1", "-t", str(seconds), "-i", str(img), "-i", str(wav), "-shortest", *ENC, str(out))


def clip_segment(out: Path, src: Path):
    vf = ("[0:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,boxblur=40:6,eq=brightness=-0.10[bg];"
          "[0:v]scale=-2:%d[fg];[bg][fg]overlay=(W-w)/2:0,format=yuv420p[v];"
          "[0:a]aresample=48000,aformat=channel_layouts=stereo[a]") % (W, H, W, H, H)
    ff("-i", str(src), "-filter_complex", vf, "-map", "[v]", "-map", "[a]", *ENC, str(out))


def build(items: list, out_dir: Path, week: int) -> dict:
    from stickman import build as stick_build
    out_dir.mkdir(parents=True, exist_ok=True)
    segs, names = [], []
    card(out_dir / "intro.png", "STICK'S WEEK #%d" % week, "Tiny stories. Big twists.")
    card(out_dir / "outro.png", "SUBSCRIBE!", "New Stick Shorts every day 🧢".replace(" 🧢", ""))
    logo_wav(out_dir / "logo3.wav", 3.)
    logo_wav(out_dir / "logo5.wav", 5.)
    card_segment(out_dir / "s000.mp4", out_dir / "intro.png", out_dir / "logo3.wav", 3.)
    segs.append(out_dir / "s000.mp4")
    names.append(INTRO)
    for i, it in enumerate(items, 1):
        src = out_dir / ("%s.mp4" % it["slug"])
        if not src.exists():
            stick_build.build(it["slug"], out_dir, width=720)
        seg = out_dir / ("s%03d.mp4" % i)
        clip_segment(seg, src)
        segs.append(seg)
        names.append(it["title"])
    card_segment(out_dir / "s999.mp4", out_dir / "outro.png", out_dir / "logo5.wav", 5.)
    segs.append(out_dir / "s999.mp4")
    names.append(OUTRO)
    durs = [duration(s) for s in segs]
    # Главы короче 10 с YouTube не принимает: склеиваем название короткой главы со следующей.
    merged_n, merged_d = [], []
    for n, d in zip(names, durs):
        if merged_d and (merged_d[-1] < 10 or n == OUTRO):
            if merged_n[-1] == INTRO:
                merged_n[-1] = n
            elif n != OUTRO:
                merged_n[-1] += " / " + n
            merged_d[-1] += d
        else:
            merged_n.append(n)
            merged_d.append(d)
    lst = out_dir / "list.txt"
    lst.write_text("".join("file '%s'\n" % s.name for s in segs), encoding="utf-8")
    final = out_dir / ("stick_week_%d.mp4" % week)
    ff("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(final))
    return {"video": final, "chapters": chapters(merged_n, merged_d), "duration": sum(durs)}


def metadata(week: int, items: list, chap: str) -> dict:
    return {
        "title": "Stick's Funniest Fails 😂 Week %d | One Minute Stick" % week,
        "description": ("Tiny stories. Big twists. 🧢 All of Stick's Shorts from this week in one video — "
                        "which one is your favorite? 👇\n\n%s\n\nSubscribe for a new Stick Short every day!\n"
                        "#stickman #animation #funny" % chap),
        "tags": ["stickman", "animation", "funny", "cartoon", "compilation", "relatable", "one minute stick"],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m stickman.compile")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--out", default="data/output/compile")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--min", type=int, default=5, help="меньше роликов — компиляцию не делать")
    ap.add_argument("--publish", action="store_true")
    a = ap.parse_args(argv)
    now = dt.datetime.now(dt.timezone.utc)
    items = pick(a.days, now, a.limit)
    if len(items) < a.min:
        print("Роликов за %d дн.: %d (< %d) — компиляцию не делаю" % (a.days, len(items), a.min))
        return 0
    week = week_number()
    res = build(items, Path(a.out), week)
    meta = metadata(week, items, res["chapters"])
    print("Собрано: %s (%.0f с, %d роликов)\n%s" % (res["video"], res["duration"], len(items), res["chapters"]))
    if not a.publish:
        return 0
    from vixo import youtube
    env = dict(os.environ)
    if not youtube.configured(env):
        print("YouTube не подключён — не публикую")
        return 1
    up = youtube.publish(env, res["video"], meta["title"], meta["description"], meta["tags"], "en")
    url = "https://www.youtube.com/watch?v=%s" % up["id"]
    JOURNAL.mkdir(exist_ok=True)
    (JOURNAL / ("week_%d.json" % week)).write_text(json.dumps({
        "week": week, "youtube_id": up["id"], "url": url, "privacy": up["privacy"], "published_at": now.isoformat(),
        "slugs": [i["slug"] for i in items], "duration": round(res["duration"])}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print("Опубликовано: %s (%s)" % (url, up["privacy"]))
    try:
        from vixo import telegram
        tok, chat = env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID")
        if tok and chat:
            telegram.send_message(tok, chat, "🎬 Компиляция недели #%d вышла: %s" % (week, url))
    except Exception as exc:  # отчёт в Telegram не должен ронять публикацию
        print("Telegram: %s" % exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
