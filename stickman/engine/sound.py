"""Procedural sound toolkit for B10 episodes: Foley synthesis, a small plucked
score, ambience helpers and loudness mastering. No recordings, no services.

Usage inside an episode: sound.reset(duration, seed) once, then build stems with
add(bus, mono, at, gain, pan, name, layer), then sound.master(...)."""
import json
import math
import subprocess
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
DUR = 30.0
N = int(DUR*SR)
RNG = np.random.default_rng(1)
CUES = []


def reset(duration, seed):
    global DUR, N, RNG, CUES
    DUR = float(duration)
    N = int(round(DUR*SR))
    RNG = np.random.default_rng(seed)
    CUES = []


def bus():
    return np.zeros((N, 2))


def master(fx, amb, mus, out_dir, music_gain=.8, target=-16.0):
    """Normalise the sum to `target` LUFS with a soft ceiling at -2.3 dBTP; write stems + cue manifest."""
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    mix = fx+amb+mus*music_gain
    tmp = out_dir/'mix-pre.wav'
    wavfile.write(tmp, SR, mix.astype(np.float32))
    i, _ = lufs(tmp)
    tmp.unlink()
    gain = 10**((target-i)/20)
    g = mix*gain
    ceiling = 10**(-2.3/20)
    over = np.abs(g) > ceiling*.8
    g[over] = np.sign(g[over])*(ceiling*.8+(ceiling*.2)*np.tanh((np.abs(g[over])-ceiling*.8)/(ceiling*.2)))
    for name, x in (('effects.wav', fx*gain), ('ambience.wav', amb*gain), ('music.wav', mus*music_gain*gain), ('mix.wav', g)):
        wavfile.write(out_dir/name, SR, x.astype(np.float32))
    i2, tp2 = lufs(out_dir/'mix.wav')
    cues = sorted(CUES, key=lambda c: c['time'])
    (out_dir/'cue-manifest.json').write_text(json.dumps(dict(
        sample_rate=SR, duration=DUR, voice_over=False,
        measured=dict(integrated_lufs=i2, true_peak_dbtp=tp2),
        source='Original procedural synthesis (numpy/scipy); no recordings or external services.',
        cues=cues), indent=2, ensure_ascii=False))
    return out_dir/'mix.wav', i2, tp2


def tt(d):
    return np.arange(int(round(d*SR)))/SR


def bp(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, hi], btype='bandpass', fs=SR, output='sos'), x)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype='lowpass', fs=SR, output='sos'), x)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype='highpass', fs=SR, output='sos'), x)


def noise(d):
    return RNG.normal(size=int(round(d*SR)))


def fade(x, a=.003, r=.03):
    x = x.copy()
    na, nr = max(1, int(a*SR)), max(1, int(r*SR))
    na, nr = min(na, len(x)), min(nr, len(x))
    x[:na] *= np.linspace(0, 1, na)
    x[-nr:] *= np.linspace(1, 0, nr)
    return x


def add(bus, mono, at, gain, pan=0., name=None, layer=None):
    s = int(round(at*SR))
    if s >= N or s+len(mono) <= 0:
        return
    if s < 0:
        mono = mono[-s:]; s = 0
    mono = mono[:N-s]
    ang = (clampf(pan)+1)*math.pi/4
    bus[s:s+len(mono), 0] += mono*gain*math.cos(ang)
    bus[s:s+len(mono), 1] += mono*gain*math.sin(ang)
    if name:
        CUES.append(dict(time=round(at, 3), duration=round(len(mono)/SR, 3), name=name, layer=layer))


def clampf(x):
    return max(-1., min(1., x))


def pan_of(x_world):
    return clampf((x_world-270)/300)


def click_metal(d=.05, f=1900):
    t = tt(d)
    return fade(bp(noise(d), 1800, 7000)*np.exp(-90*t)*.6+np.sin(2*np.pi*f*t)*np.exp(-60*t)*.35, .0005, .01)


def clunk(d=.3, f=110):
    t = tt(d)
    body = np.sin(2*np.pi*f*t)*np.exp(-16*t)+.5*np.sin(2*np.pi*f*2.7*t)*np.exp(-24*t)
    hit = bp(noise(d), 300, 3000)*np.exp(-40*t)
    return fade(body*.8+hit*.6, .001, .05)


def slam(d=.7):
    t = tt(d)
    body = np.sin(2*np.pi*72*t)*np.exp(-9*t)+.6*np.sin(2*np.pi*190*t)*np.exp(-14*t)
    rattle = bp(noise(d), 900, 6000)*np.exp(-8*t)*(.6+.4*np.sin(2*np.pi*34*t))
    return fade(body+.7*rattle, .001, .1)


def thump(d=.22, f=95, bright=.3):
    t = tt(d)
    return fade(np.sin(2*np.pi*f*t)*np.exp(-28*t)+bright*bp(noise(d), 200, 2500)*np.exp(-45*t), .001, .04)


def step(surface='wood', variant=0):
    d = .16
    t = tt(d)
    f = (120 if surface == 'wood' else 150)+variant*7
    heel = np.sin(2*np.pi*f*t)*np.exp(-40*t)*.7
    grit = bp(noise(d), 500 if surface == 'wood' else 900, 3500 if surface == 'wood' else 6000)*np.exp(-55*t)
    return fade(heel+grit*(.45 if surface == 'wood' else .7), .001, .03)


def whoosh(d, lo=250, hi=2200):
    t = tt(d)
    env = np.sin(np.pi*t/d)**1.6
    return fade(bp(noise(d), lo, hi)*env, .01, .1)


def flap(d=.35):
    t = tt(d)
    f = lp(noise(d), 1800)*np.exp(-6*t)*(.5+.5*np.sign(np.sin(2*np.pi*23*t)))
    return fade(f+.4*thump(d, 140, .1)[:len(t)], .002, .06)


def clap_soft(d=.09):
    t = tt(d)
    return fade(bp(noise(d), 700, 5000)*np.exp(-70*t), .0005, .02)


def ceramic(d=.35, f=2350):
    t = tt(d)
    parts = [(1, 1), (2.31, .5), (3.8, .3), (5.2, .15)]
    x = sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-(14+6*r)*t) for r, a in parts)
    return fade(x*.5+bp(noise(d), 2000, 9000)*np.exp(-120*t)*.4, .0005, .05)


def bell_ring(d=1.4, f=1480):
    t = tt(d)
    parts = [(1, 1), (2.76, .45), (5.4, .25), (8.9, .12)]
    one = sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-(3.2+1.6*r)*t) for r, a in parts)
    out = one.copy()
    # several strikes as the bell swings back and forth
    for k, (delay, g) in enumerate([(.11, .6), (.23, .4), (.36, .22)]):
        s = int(delay*SR)
        out[s:] += g*one[:len(out)-s]
    return fade(out*.35, .001, .2)


def creak(d=.5, f0=180, f1=260):
    t = tt(d)
    f = f0+(f1-f0)*t/d+15*np.sin(2*np.pi*9*t)
    ph = 2*np.pi*np.cumsum(f)/SR
    x = signal.sawtooth(ph)*np.sin(np.pi*t/d)**2
    return fade(bp(x, 300, 3000)*.5, .01, .05)


def grinder_burr(d):
    t = tt(d)
    rot = 1.55
    grains = bp(noise(d), 1200, 7000)*(.55+.45*np.sin(2*np.pi*rot*t*2)**2)
    crunch = np.zeros_like(t)
    for k in range(int(d*42)):
        at = RNG.uniform(0, d)
        s = int(at*SR); e = min(len(t), s+int(.012*SR))
        crunch[s:e] += RNG.uniform(.4, 1)*np.exp(-np.arange(e-s)/SR*400)
    crunch = bp(crunch*RNG.normal(size=len(t)), 1500, 8000)
    squeak = np.sin(2*np.pi*rot*t)  # crank cycle modulates level
    return fade((grains*.5+crunch*.9)*(.75+.25*squeak), .05, .12)


def pour(d):
    t = tt(d)
    q = t/d
    base = bp(noise(d), 500, 4500)
    # liquid gurgle: resonance rises as the cup fills
    reson = np.zeros_like(t)
    f = 520+380*q
    ph = 2*np.pi*np.cumsum(f)/SR
    reson = np.sin(ph)*(.5+.5*np.sin(2*np.pi*11*t))
    return fade(base*.6+lp(noise(d), 900)*.5+reson*.12, .05, .12)


def gull_cry(d=.55, f0=1300):
    t = tt(d)
    f = f0*(1+.35*np.sin(np.pi*t/d))-300*t/d
    ph = 2*np.pi*np.cumsum(f)/SR
    x = np.sin(ph)+.4*np.sin(2*ph)+.25*np.sin(3*ph)
    env = np.sin(np.pi*t/d)**.8*(1-.6*(t/d))
    return fade(x*env*(.8+.2*np.sin(2*np.pi*31*t)), .01, .05)


def sip(d=.6):
    t = tt(d)
    env = np.sin(np.pi*t/d)**2
    f = 900+700*t/d
    return fade(bp(noise(d), 500, 3500)*env*(.5+.5*np.sin(2*np.pi*f*t*.01)), .02, .05)


def scrape(d=.35):
    t = tt(d)
    f = 240+60*np.sin(2*np.pi*3*t)
    ph = 2*np.pi*np.cumsum(f)/SR
    return fade(bp(signal.sawtooth(ph)+noise(d)*.6, 250, 2500)*np.sin(np.pi*t/d)*.5, .01, .05)


def shell_click(d=.12):
    t = tt(d)
    return fade(bp(noise(d), 2500, 9000)*np.exp(-90*t)+.4*np.sin(2*np.pi*3100*t)*np.exp(-70*t), .0003, .02)


def pat(d=.1):
    t = tt(d)
    return fade(lp(noise(d), 1400)*np.exp(-50*t), .001, .02)


def pluck(f, d, bright=1.):
    t = tt(d)
    x = np.zeros_like(t)
    for h in range(1, 9):
        a = (1/h)**(1.2-.3*bright)
        x += a*np.sin(2*np.pi*f*h*t)*np.exp(-(2.2+1.3*h)*t)
    return fade(x*.25, .002, .08)


def pad(fs, d):
    t = tt(d)
    x = np.zeros_like(t)
    for f in fs:
        for det in (-1.5, 1.5):
            x += np.sin(2*np.pi*(f+det)*t)+.25*np.sin(2*np.pi*2*(f+det)*t)
    env = np.minimum(1, t/.6)*np.minimum(1, (d-t)/.8)
    return lp(x*env, 2200)*.04


def midi(n):
    return 440*2**((n-69)/12)


def lufs(path):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-af',
                        'loudnorm=I=-16:TP=-2:LRA=9:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True, check=True)
    s = p.stderr.rfind('{')
    raw = json.loads(p.stderr[s:p.stderr.find('}', s)+1])
    return float(raw['input_i']), float(raw['input_tp'])


if __name__ == '__main__':
    main()


def stick_logo():
    """Фирменный звук канала One Minute Stick (~0.8 с, владелец 25.12): щелчок козырька, свист,
    две ноты вверх и «дзынь». Ставить на подмигивание в концовке: add(fx, stick_logo(), T, .5, 0, 'logo', 'foley')."""
    out = np.zeros(int(SR*.85))

    def put(x, at, g):
        i = int(at*SR)
        n = min(len(x), len(out)-i)
        out[i:i+n] += x[:n]*g
    put(click_metal(.04, 2400), 0, .5)
    put(whoosh(.18, 600, 3000), .02, .3)
    put(pluck(midi(76), .35), .12, .6)
    put(pluck(midi(83), .55), .24, .65)
    put(bell_ring(.55, 1975), .30, .22)
    return fade(out)
