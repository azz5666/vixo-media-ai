"""Превью ролика: кадр из конца видео + крупная надпись в цветах бренда (1080x1920, JPEG до 2 МБ).

    python -m stickman.thumbnail first_cup data/output/stickman/first_cup.mp4 out.jpg

Кадр берётся из последней секунды: там уже нет надписей ролика, а концовка (кепка и подмигивание) одна на весь канал.
Надпись берётся из заголовка (часть до «…», без эмодзи и хештегов) или из episode.json: "thumb": {"text": "...", "at": 7.5}.
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional


FONT = Path(__file__).resolve().parent / "engine" / "assets" / "fonts" / "Poppins-Bold.ttf"
W, H = 1080, 1920
YELLOW, INK, ORANGE = (255, 197, 49), (35, 35, 43), (255, 122, 69)  # цвета бренда
STROKE = 16
TEXT_WIDTH = W - 2 * 90
MIN_SIZE, MAX_SIZE = 48, 170
MAX_CHARS = 28
MAX_BYTES = 2_000_000  # лимит YouTube на превью — 2 МБ
FALLBACK_TEXT = "WATCH TILL THE END"
BOTTOM = 1700


def _clean(title: str) -> str:
    title = re.sub(r"#\w+", " ", title or "").replace("...", "…")
    title = "".join(c for c in title if c.isalnum() or c.isspace() or c in "'’.,!?…:;-–&%$+()/\"")
    return re.sub(r"\s+", " ", title).strip()


def hook_text(meta: dict) -> str:
    own = ((meta.get("thumb") or {}).get("text") or "").strip()
    text = (own or _clean(meta.get("title", ""))).upper()
    if not own and "…" in text:
        head = text.split("…")[0].strip()
        if head:
            text = head + "…"
    if len(text) > MAX_CHARS:
        words, out = text.rstrip("…").split(" "), ""
        for word in words:
            nxt = (out + " " + word).strip()
            if len(nxt) + 1 > MAX_CHARS:
                break
            out = nxt
        text = (out or text[:MAX_CHARS - 1].strip()) + "…"
    return text or FALLBACK_TEXT


def split_lines(text: str) -> List[str]:
    words = text.split(" ")
    if len(words) == 1 or len(text) <= 9:
        return [text]
    best = min(range(1, len(words)),
               key=lambda i: max(len(" ".join(words[:i])), len(" ".join(words[i:]))))
    return [" ".join(words[:best]), " ".join(words[best:])]


def _font(size: int):
    from PIL import ImageFont  # Pillow нужен только при сборке превью: отчёт и публикация идут без него
    return ImageFont.truetype(str(FONT), size)


def text_width(text: str, size: int) -> float:
    return _font(size).getlength(text) + 2 * STROKE


def fit_size(lines: List[str]) -> int:
    for size in range(MAX_SIZE, MIN_SIZE - 1, -4):
        if max(text_width(line, size) for line in lines) <= TEXT_WIDTH:
            return size
    return MIN_SIZE


def frame_time(meta: dict, duration: float) -> float:
    at = (meta.get("thumb") or {}).get("at")
    if at is None:
        at = duration - 1.0
    return max(0.0, min(float(at), max(0.0, duration - 0.5)))


def compose(frame: Image.Image, text: str, out) -> Path:
    from PIL import Image, ImageDraw
    img = frame.convert("RGB")
    if img.size != (W, H):
        img = img.resize((W, H), Image.LANCZOS)
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for i in range(520):  # затемнение низа: надпись читается на любом фоне
        sd.line([(0, H - 520 + i), (W, H - 520 + i)], fill=(20, 18, 30, int(150 * i / 520)))
    img = Image.alpha_composite(img.convert("RGBA"), shade).convert("RGB")
    draw = ImageDraw.Draw(img)
    lines = split_lines(text)
    size = fit_size(lines)
    font, step = _font(size), int(size * 1.12)
    y = BOTTOM - step * len(lines)
    for line in lines:
        x = (W - draw.textlength(line, font=font)) / 2
        draw.text((x + 6, y + 8), line, font=font, fill=(0, 0, 0), stroke_width=STROKE, stroke_fill=(0, 0, 0))
        draw.text((x, y), line, font=font, fill=YELLOW, stroke_width=STROKE, stroke_fill=INK)
        y += step
    draw.rectangle([0, 0, W - 1, H - 1], outline=ORANGE, width=18)
    out = Path(out)
    for quality in (90, 80, 70, 60, 50, 40, 30, 20):
        img.save(out, "JPEG", quality=quality)
        if out.stat().st_size <= MAX_BYTES:
            break
    return out


def _duration(video: Path, meta: dict) -> float:
    if meta.get("duration"):
        return float(meta["duration"])
    from stickman.build import probe
    return float(probe(video)["format"]["duration"])


def make(video, meta: dict, out) -> Path:
    from PIL import Image
    video, out = Path(video), Path(out)
    at = frame_time(meta, _duration(video, meta))
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "frame.png"
        done = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "%.3f" % at,
                               "-i", str(video), "-frames:v", "1", str(png)], capture_output=True, text=True)
        if done.returncode or not png.is_file():
            raise RuntimeError("не удалось взять кадр из видео: %s" % (done.stderr or "ffmpeg").strip()[:200])
        with Image.open(png) as frame:
            return compose(frame, hook_text(meta), out)


def main(argv: Optional[list] = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 3:
        print("python -m stickman.thumbnail <slug> <video.mp4> <out.jpg>")
        return 2
    from stickman.build import load_meta
    print(make(args[1], load_meta(args[0]), args[2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
