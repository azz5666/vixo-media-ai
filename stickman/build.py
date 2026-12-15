"""Сборка эпизода: проверка поз -> кадры (параллельно) -> звук -> mp4 9:16.

    python -m stickman.build first_cup [--out data/output/stickman] [--board]

Эпизод - папка stickman/episodes/<slug>/ с episode.py (FPS, DURATION, frame, state,
build_audio) и episode.json (название, описание, теги). Ничего не скачивает и
не обращается к платным сервисам.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EPISODES = ROOT/'episodes'
REQUIRED_META = ('slug', 'title', 'description', 'tags')


def load_episode(slug: str):
    path = EPISODES/slug/'episode.py'
    if not path.is_file():
        raise SystemExit('Нет эпизода: %s' % path)
    if str(ROOT.parent) not in sys.path:
        sys.path.insert(0, str(ROOT.parent))
    spec = importlib.util.spec_from_file_location('stickman_episode_%s' % slug, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name in ('FPS', 'DURATION', 'frame', 'state', 'build_audio'):
        if not hasattr(module, name):
            raise SystemExit('episode.py эпизода %s не определяет %s' % (slug, name))
    return module


def load_meta(slug: str) -> dict:
    meta = json.loads((EPISODES/slug/'episode.json').read_text(encoding='utf-8'))
    missing = [k for k in REQUIRED_META if not meta.get(k)]
    if missing:
        raise SystemExit('В episode.json не хватает полей: %s' % ', '.join(missing))
    if meta['slug'] != slug:
        raise SystemExit('slug в episode.json (%s) не совпадает с папкой (%s)' % (meta['slug'], slug))
    return meta


def validate(ep) -> int:
    """Проходит все кадры по времени: недостижимые позы падают здесь, до рендера."""
    n = int(round(ep.FPS*ep.DURATION))
    for i in range(n):
        ep.state(i/ep.FPS)
    return n


def _render_range(args):
    slug, start, end, fps, width, out = args
    ep = load_episode(slug)
    height = round(width*16/9)
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', '%dx%d' % (width, height), '-r', str(fps), '-i', 'pipe:0', '-an',
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', str(out)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(start, end):
            proc.stdin.write(ep.frame(i/fps, width).tobytes())
        proc.stdin.close()
        proc.wait()
        if proc.returncode:
            raise RuntimeError('ffmpeg завершился с кодом %d' % proc.returncode)
    return str(out)


def render_picture(slug: str, ep, out: Path, width: int = 1080, workers: int = 0) -> Path:
    fps = int(ep.FPS)
    n = int(round(fps*ep.DURATION))
    workers = workers or max(1, min(8, os.cpu_count() or 1))
    chunk = -(-n//workers)
    parts = []
    tmp = out.parent/(out.stem+'-parts')
    tmp.mkdir(parents=True, exist_ok=True)
    jobs = []
    for k in range(workers):
        a, b = k*chunk, min(n, (k+1)*chunk)
        if a >= b:
            continue
        part = tmp/('part%02d.mp4' % k)
        parts.append(part)
        jobs.append((slug, a, b, fps, width, part))
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        list(pool.map(_render_range, jobs))
    listing = tmp/'list.txt'
    listing.write_text(''.join("file '%s'\n" % p.name for p in parts))
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0',
                    '-i', str(listing), '-c', 'copy', str(out)], check=True)
    for p in parts:
        p.unlink()
    listing.unlink()
    tmp.rmdir()
    return out


def probe(path: Path) -> dict:
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate',
                          '-show_entries', 'format=duration', '-of', 'json', str(path)],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def board(slug: str, ep, out: Path, count: int = 18) -> Path:
    """Раскадровка для проверки глазами: count кадров по всему ролику."""
    from PIL import Image, ImageDraw
    cols = 6
    rows = -(-count//cols)
    w, h = 270, 480
    sheet = Image.new('RGB', (cols*w, rows*(h+22)), '#222222')
    d = ImageDraw.Draw(sheet)
    for i in range(count):
        t = (i+.5)*ep.DURATION/count
        x, y = i % cols*w, i//cols*(h+22)
        sheet.paste(ep.frame(t, 540).resize((w, h)), (x, y+22))
        d.text((x+6, y+5), '%.2fs' % t, fill='white')
    sheet.save(out, quality=90)
    return out


def build(slug: str, out_dir: Path, width: int = 1080) -> dict:
    meta = load_meta(slug)
    ep = load_episode(slug)
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    frames = validate(ep)
    print('Позы проверены: %d кадров' % frames, flush=True)
    audio_dir = out_dir/(slug+'-audio')
    mix, lufs, tp = ep.build_audio(audio_dir)
    print('Звук: %.1f LUFS, пик %.1f dBTP' % (lufs, tp), flush=True)
    picture = render_picture(slug, ep, out_dir/(slug+'-picture.mp4'), width)
    print('Картинка готова за %.0f с' % (time.monotonic()-t0), flush=True)
    final = out_dir/(slug+'.mp4')
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(picture), '-i', str(mix),
                    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
                    '-shortest', '-movflags', '+faststart', '-metadata', 'title=%s' % meta['title'], str(final)],
                   check=True)
    picture.unlink()
    info = probe(final)
    duration = float(info['format']['duration'])
    video = [s for s in info['streams'] if s['codec_type'] == 'video'][0]
    problems = []
    if (video['width'], video['height']) != (width, round(width*16/9)):
        problems.append('размер %sx%s' % (video['width'], video['height']))
    if abs(duration-ep.DURATION) > .2:
        problems.append('длительность %.2f вместо %.2f' % (duration, ep.DURATION))
    if not 15 <= duration <= 60:
        problems.append('длительность %.1f с вне 15-60 с' % duration)
    if not -18 <= lufs <= -14:
        problems.append('громкость %.1f LUFS' % lufs)
    if problems:
        raise SystemExit('Проверка ролика не прошла: ' + '; '.join(problems))
    result = dict(slug=slug, path=str(final), duration=round(duration, 2), lufs=lufs, true_peak=tp,
                  size_mb=round(final.stat().st_size/1e6, 1), seconds=round(time.monotonic()-t0))
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m stickman.build')
    ap.add_argument('slug')
    ap.add_argument('--out', default='data/output/stickman')
    ap.add_argument('--width', type=int, default=1080)
    ap.add_argument('--board', action='store_true', help='только раскадровка (jpg), без видео')
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.board:
        ep = load_episode(a.slug)
        validate(ep)
        out.mkdir(parents=True, exist_ok=True)
        print(board(a.slug, ep, out/(a.slug+'-board.jpg')))
        return
    build(a.slug, out, a.width)


if __name__ == '__main__':
    main()
