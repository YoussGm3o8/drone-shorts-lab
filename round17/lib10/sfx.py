"""Sound effects: small synthesized hits plus a few General MIDI sounds (applause, waves, birds, whistle) rendered with FluidSynth.
sfx(name, **kw) -> stereo float array at 48 kHz, peak about 1."""
import sys, os, subprocess, tempfile, functools
from pathlib import Path
import numpy as np, mido
from scipy.signal import butter, sosfilt
SR = 48000; SF2 = os.environ.get('SF2') or '/usr/share/sounds/sf3/MuseScore_General_Full.sf3'
tt = lambda d: np.arange(int(d * SR)) / SR
def filt(x, f, kind='low', n=2): return sosfilt(butter(n, np.clip(np.array(f) / (SR / 2), 1e-4, .99), kind, output='sos'), x)
def noise(d, seed=1): return np.random.default_rng(seed).normal(0, 1, int(d * SR))
def norm(x): return x / (np.abs(x).max() + 1e-9)
def st(x, w=.15): d = int(.0006 * SR); return np.stack([x, np.roll(x, d) * (1 - w) + x * w], 1) if x.ndim == 1 else x
def sweep(f0, f1, d, k=3): t = tt(d); f = f1 + (f0 - f1) * np.exp(-k * t / d); return np.sin(2 * np.pi * np.cumsum(f) / SR)
@functools.lru_cache(None)
def gm(prog, notes, dur, bank=0, gain=.8, bend=None, drums=False):
    """notes: tuple of (t, dur, pitch, vel). bend: tuple of (t, semitones -2..2)"""
    mf = mido.MidiFile(ticks_per_beat=960); tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo', tempo=500000)); T = lambda s: int(s * 1920); c = 9 if drums else 0
    ev = [(0, 0, mido.Message('program_change', channel=c, program=prog)), (0, 1, mido.Message('control_change', channel=c, control=91, value=30))]
    for t, d, p, v in notes: ev += [(T(t), 3, mido.Message('note_on', channel=c, note=p, velocity=v)), (T(t + d), 2, mido.Message('note_off', channel=c, note=p))]
    for t, s in bend or (): ev.append((T(t), 1, mido.Message('pitchwheel', channel=c, pitch=int(np.clip(s / 2 * 8191, -8191, 8191)))))
    ev.sort(key=lambda e: e[:2]); last = 0
    for k, _, m in ev: m.time = k - last; last = k; tr.append(m)
    import soundfile as sf
    with tempfile.TemporaryDirectory() as td:
        mf.save(td + '/a.mid'); subprocess.run(['fluidsynth', '-ni', '-q', '-g', str(gain), '-r', str(SR), '-F', td + '/a.wav', SF2, td + '/a.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x, _ = sf.read(td + '/a.wav', always_2d=True)
    n = int(dur * SR); y = np.zeros((n, 2)); m = min(n, len(x)); y[:m] = x[:m]; return y
def fade(x, a=.01, b=.2):
    n = len(x); e = np.clip(np.minimum(np.arange(n) / (a * SR), (n - np.arange(n)) / (b * SR)), 0, 1); return x * (e[:, None] if x.ndim == 2 else e)
F = {}
def fx(f): F[f.__name__.strip('_')] = f; return f
@fx
def pop(p=1, **k): t = tt(.12); return sweep(380 * p, 900 * p, .12, 5) * np.exp(-t * 38)
@fx
def ding(p=1, **k): t = tt(1.1); return sum(a * np.sin(2 * np.pi * 1318.5 * p * r * t) * np.exp(-t * d) for a, r, d in ((1, 1, 4), (.4, 2.0, 6), (.25, 3.01, 9), (.12, 5.4, 16)))
@fx
def coin(**k): t = tt(.7); f = np.where(t < .075, 987.8, 1318.5); x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)); return filt(x, 5200) * np.exp(-np.maximum(0, t - .075) * 6.5) * .6
@fx
def boing(p=1, **k): t = tt(.5); f = 190 * p * (1 + .55 * np.sin(2 * np.pi * 11 * t) * np.exp(-t * 5)) * (1 + .7 * t); x = np.sin(2 * np.pi * np.cumsum(f) / SR); return (x + .35 * x ** 3) * np.exp(-t * 6)
@fx
def bounce(p=1, **k): t = tt(.28); return sweep(260 * p, 150 * p, .28, 8) * np.exp(-t * 17) + .25 * filt(noise(.28), 1800) * np.exp(-t * 90)
@fx
def bonk(**k): t = tt(.5); return sweep(520, 300, .5, 9) * np.exp(-t * 13) + .7 * np.sin(2 * np.pi * 173 * t) * np.exp(-t * 11) + .3 * filt(noise(.5), 2500) * np.exp(-t * 60)
@fx
def thud(**k): t = tt(.6); return sweep(120, 48, .6, 7) * np.exp(-t * 8) + .4 * filt(noise(.6), 700) * np.exp(-t * 22)
@fx
def clack(**k):      # a wooden pole dropping and bouncing on the ground
    o = np.zeros(int(1.0 * SR))
    for i, (t0, a) in enumerate(((0, 1), (.19, .6), (.31, .38), (.39, .22), (.44, .14))):
        t = tt(.18); x = (np.sin(2 * np.pi * 610 * (1 + .05 * i) * t) + .7 * np.sin(2 * np.pi * 1470 * t) + .4 * np.sin(2 * np.pi * 2630 * t)) * np.exp(-t * 42) + .4 * filt(noise(.18, i + 3), [500, 4000], 'band') * np.exp(-t * 80); j = int(t0 * SR); o[j:j + len(x)] += a * x
    return o
@fx
def whoosh(d=.55, lo=300, hi=2600, **k):
    n = int(d * SR); t = np.arange(n) / n; x = noise(d, 7); e = np.sin(np.pi * t ** .8) ** 2; o = np.zeros(n); B = 24; w = np.zeros(n)
    for b in range(B):
        c = (b + .5) / B; f = lo * (hi / lo) ** np.sin(np.pi * c); g = np.exp(-((t - c) * B * .9) ** 2); o += filt(x, [f * .6, f * 1.6], 'band', 1) * g; w += g
    return o / w * e
@fx
def splash(**k): t = tt(1.1); x = noise(1.1, 11); return filt(x, [500, 6000], 'band') * np.exp(-t * 5) * np.minimum(1, t * 60) + .8 * filt(noise(1.1, 5), 500) * np.exp(-t * 9)
@fx
def buzz(**k): t = tt(.55); x = np.sign(np.sin(2 * np.pi * 116.5 * t)) + np.sign(np.sin(2 * np.pi * 123.5 * t)); return fade(filt(x, 1600), .005, .06)
@fx
def tick(p=1, **k): t = tt(.06); return np.sin(2 * np.pi * 2100 * p * t) * np.exp(-t * 90)
@fx
def gust(d=3, **k):
    x = noise(d, 21); t = tt(d); lfo = 600 + 350 * np.sin(2 * np.pi * .45 * t) + 180 * np.sin(2 * np.pi * 1.1 * t + 1); o = np.zeros(len(x)); w = np.zeros(len(x))
    for f in np.geomspace(250, 1500, 14): g = np.exp(-((np.log(lfo / f)) / .22) ** 2); o += filt(x, [f * .82, f * 1.2], 'band', 1) * g; w += g
    return fade(o / w, .4, .5)
@fx
def cheer(d=2.6, seed=1, **k):      # small happy crowd: applause plus a lot of "yay" voices
    R = np.random.default_rng(seed); o = np.zeros(int(d * SR))
    for i in range(22):
        L = R.uniform(.7, 1.5); t = tt(L); f0 = R.choice([190, 220, 260, 300, 350, 420]) * R.uniform(.94, 1.06); g = f0 * (1 + .22 * np.sin(np.pi * np.minimum(1, t / L * 1.2))) * (1 + .012 * np.sin(2 * np.pi * R.uniform(4, 7) * t)); ph = np.cumsum(g) / SR
        s = 2 * (ph % 1) - 1; u = (t / L)[:, None]; a = sum(filt(s, [c * .88, c * 1.12], 'band', 1) * m for c, m in ((560, 1), (1750, .7), (2600, .35))); b = sum(filt(s, [c * .88, c * 1.12], 'band', 1) * m for c, m in ((400, 1), (2100, .5), (2900, .3))); u = u[:, 0]
        x = fade(a * (1 - u) + b * u, .05, .35) * R.uniform(.5, 1); j = int(R.uniform(0, max(.05, (d - L) * .55)) * SR); n = min(len(x), len(o) - j); o[j:j + n] += x[:n]
    ap = gm(126, ((0, d, 60, 110), (0, d, 67, 90)), d); y = st(norm(o)) * .6 + norm(ap) * .75; return fade(y, .05, .8)
@fx
def aww(d=1.5, **k):
    R = np.random.default_rng(4); o = np.zeros(int(d * SR))
    for i in range(16):
        L = R.uniform(.9, 1.3); t = tt(L); f0 = R.choice([170, 200, 235, 270, 310]) * R.uniform(.95, 1.05); ph = np.cumsum(f0 * (1.08 - .33 * (t / L) ** 1.3)) / SR; s = 2 * (ph % 1) - 1; x = fade(sum(filt(s, [c * .88, c * 1.12], 'band', 1) * m for c, m in ((640, 1), (1000, .8), (2500, .2))), .1, .5) * R.uniform(.5, 1); j = int(R.uniform(0, .15) * SR); n = min(len(x), len(o) - j); o[j:j + n] += x[:n]
    return o
@fx
def waves(d=20, **k): return fade(gm(122, tuple((i * 5., 6., 60 + (i % 2) * 4, 100) for i in range(int(d // 5) + 1)), d), .8, 1)
@fx
def birds(d=6, **k): return fade(gm(123, ((0, d, 60, 100), (2, d, 67, 70)), d), .3, 1)
@fx
def slidedown(**k): return gm(78, ((0, .75, 84, 110),), 1.1, bend=tuple((i * .03, 2 - i * .16) for i in range(26)))
@fx
def slideup(**k): return gm(78, ((0, .6, 74, 110),), .9, bend=tuple((i * .025, -2 + i * .17) for i in range(24)))
@fx
def roll(d=1.6, **k): n = int(d / .045); return fade(gm(0, tuple((i * .045, .04, 38, int(38 + 70 * i / n)) for i in range(n)) + ((d, .3, 49, 115),), d + 1.4, drums=True), .01, .5)
@fx
def gliss(up=1, **k): sc = [0, 2, 4, 7, 9]; ns = [72 + 12 * (i // 5) + sc[i % 5] for i in range(12)]; ns = ns if up else ns[::-1]; return gm(9, tuple((i * .035, .3, p, 90) for i, p in enumerate(ns)), 1.4)
@fx
def fanfare(**k): return gm(61, tuple((t, d, p + o, 112) for t, d, p in ((0, .1, 67), (.13, .1, 67), (.26, .1, 67), (.39, .7, 72)) for o in (0, 4, 7)), 1.7)
@fx
def sad(**k): return gm(57, ((0, .26, 63, 100), (.3, .26, 62, 100), (.6, .26, 61, 100), (.9, .9, 60, 105)), 2.1, bend=tuple((.9 + i * .05, .35 * np.sin(i * 2.0) - i * .03) for i in range(18)))
@fx
def motor(d=1, f=190, **k): t = tt(d); return fade(filt(sum(2 * ((g * t) % 1) - 1 for g in (f, f * 1.011, f * .992, f * 2.02)), 1500), .1, .1)
@fx
def mower(d=2, **k): t = tt(d); x = 2 * ((52 * t + .02 * np.sin(2 * np.pi * 3 * t)) % 1) - 1; return fade(filt(x, 900) + .3 * filt(noise(d, 3), [900, 5000], 'band') * (.6 + .4 * np.sign(np.sin(2 * np.pi * 26 * t))), .15, .2)
@fx
def snip(**k): t = tt(.12); return filt(noise(.12, 9), [2500, 9000], 'band') * (np.exp(-t * 70) + .8 * np.exp(-np.maximum(0, t - .045) * 90) * (t > .045))
@fx
def zap(**k): t = tt(.45); return (2 * ((np.cumsum(1500 * np.exp(-t * 7) + 90) / SR) % 1) - 1) * np.exp(-t * 6)
@fx
def powerup(**k): t = tt(.6); f = 330 * 2 ** (np.floor(t / .06) * np.array([4 / 12])[0]) ; f = np.where(t < .54, f, f[int(.5 * SR)]); x = np.sign(np.sin(2 * np.pi * np.cumsum(np.minimum(f, 2600)) / SR)); return fade(filt(x, 4200), .004, .15) * .6
@fx
def dart(**k): t = tt(.3); return sweep(300, 90, .3, 10) * np.exp(-t * 22) + .6 * filt(noise(.3, 8), [700, 3500], 'band') * np.exp(-t * 70)
@fx
def beeper(tune='startup', dur=2, **k):
    """A piezo buzzer playing one of ArduPilot's own tunes: square wave through a small resonant body."""
    from mml import listen
    N = listen(tune, dur); n = int((N[-1][0] + N[-1][1] + .1) * SR); x = np.zeros(n)
    for t, d, f in N:
        m = int(d * SR); q = np.arange(m) / SR; w = sum(np.sin(2 * np.pi * f * h * q) / h ** 1.25 for h in (1, 3, 5, 7) if f * h < 18000); e = np.clip(np.minimum(q / .004, (d - q) / .01), 0, 1); i = int(t * SR); x[i:i + m] += (w * e)[:max(0, n - i)]
    return st(norm(x + .25 * filt(np.roll(x, int(.019 * SR)), 3500)))
def sfx(name, **k): return norm(st(np.asarray(F[name](**k), float)))
if __name__ == '__main__':
    import soundfile as sf
    o = []
    for n in (sys.argv[2:] or F): x = sfx(n); o += [x, np.zeros((SR // 4, 2))]; print(f'{n:9s} {len(x)/SR:.2f}s', end='  ')
    sf.write(sys.argv[1], np.concatenate(o) * .7, SR)
