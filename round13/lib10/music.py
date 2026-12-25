"""Round 8 music: one composed track per short, General MIDI parts rendered with FluidSynth (FluidR3_GM),
mixed with a few synthesized layers (sub, riser, impact) and mastered.

A Song is laid out in bars. You give it the video's key moment (the "drop") in seconds and the number of
bars before it, and the tempo is set so that moment lands exactly on a downbeat.

    s = Song(bpm=120, key='A', minor=True)            # or Song.fit(drop_t=7.9, bars_before=4, bpm_guess=120)
    s.part('pad', 89).chords(prog, bars=range(0, 8), voicing='pad')
    wav = s.render(dur)

Needs: fluidsynth on PATH and /usr/share/sounds/sf2/FluidR3_GM.sf2 (apt: fluidsynth fluid-soundfont-gm).
"""
import os, math, subprocess, tempfile
from pathlib import Path
import numpy as np
import mido

SR = 48000
SF2 = os.environ.get('SF2', '/usr/share/sounds/sf2/FluidR3_GM.sf2')
NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
MAJ = [0, 2, 4, 5, 7, 9, 11]; MIN = [0, 2, 3, 5, 7, 8, 10]; DOR = [0, 2, 3, 5, 7, 9, 10]; PENT = [0, 2, 4, 7, 9]; MPENT = [0, 3, 5, 7, 10]

# GM drum notes
KICK, SNARE, CLAP, RIM, HHC, HHP, HHO, CRASH, RIDE, TOML, TOMM, TOMH, SPLASH, CHINA, TAMB, SHAKER, CONGA_H, CONGA_L, CABASA = \
    36, 38, 39, 37, 42, 44, 46, 49, 51, 45, 47, 50, 55, 52, 54, 70, 62, 64, 69
# GM drum kits (program on channel 10)
KIT_STANDARD, KIT_ROOM, KIT_POWER, KIT_ELECTRONIC, KIT_808, KIT_JAZZ, KIT_BRUSH, KIT_ORCH = 0, 8, 16, 24, 25, 32, 40, 48


class Part:
    def __init__(self, song, name, program, ch, vol=100, pan=64, rev=40, cho=0, drums=False):
        self.s = song; self.name = name; self.program = program; self.ch = ch; self.vol = vol; self.pan = pan
        self.rev = rev; self.cho = cho; self.drums = drums; self.notes = []   # (beat, dur_beats, pitch, vel)
        self.cc = []   # (beat, controller, value)

    def n(self, beat, dur, pitch, vel=90):
        self.notes.append((float(beat), float(dur), int(pitch), int(max(1, min(127, vel))))); return self

    def chord(self, beat, dur, pitches, vel=80, strum=0.0):
        for i, p in enumerate(pitches): self.n(beat + i * strum, dur - i * strum, p, vel)
        return self

    def expr(self, beat0, beat1, v0, v1, steps=16, cc=11):
        """expression (cc11) ramp, for swells."""
        for k in range(steps + 1):
            self.cc.append((beat0 + (beat1 - beat0) * k / steps, cc, int(v0 + (v1 - v0) * k / steps)))
        return self

    def pattern(self, bars, steps, notes, vel=95, swing=0.0, accent=None, length=0.25, humanize=0.0, seed=0):
        """16th-step pattern string per drum note, e.g. {KICK: 'x...x...x...x...'}; 'X' = accent."""
        rng = np.random.default_rng(seed + self.ch)
        for b in bars:
            for note, pat in notes.items():
                for i, c in enumerate(pat):
                    if c in '.-_ ': continue
                    beat = b * 4 + i * 4 / len(pat)
                    if swing and i % 2 == 1: beat += swing * (2 / len(pat)) * 4 / 4
                    v = vel + (18 if c == 'X' else (-25 if c == 'o' else 0)) + (rng.normal(0, humanize) if humanize else 0)
                    self.n(beat + (rng.normal(0, 0.008) if humanize else 0), length, note, v)
        return self


class Song:
    def __init__(self, bpm=120, key='A', minor=True, seed=1):
        self.bpm = float(bpm); self.root = 57 + NOTE[key] - 9 if NOTE[key] >= 9 else 48 + NOTE[key]   # root near C3..B3
        self.key = key; self.minor = minor; self.parts = []; self.layers = []; self.rng = np.random.default_rng(seed)
        self.offset = 0.0   # seconds of silence before bar 0 (pickup)
        self.cues = []      # (beat, 'riser'|'impact'|'sub'|'reverse', kw)

    @staticmethod
    def fit(drop_t, bars_before, bpm_guess=120, lo=70, hi=180, **kw):
        """choose bpm near bpm_guess so that drop_t is exactly bars_before*4 beats in (with offset >= 0)."""
        best = None
        for bars in (bars_before, bars_before * 2, max(1, bars_before // 2)):
            bpm = bars * 4 * 60 / drop_t
            if lo <= bpm <= hi and (best is None or abs(bpm - bpm_guess) < abs(best[0] - bpm_guess)): best = (bpm, bars)
        if best is None:   # keep the guess tempo and pad the start instead
            beat = 60 / bpm_guess; bars = max(1, int(drop_t / (4 * beat))); s = Song(bpm_guess, **kw); s.offset = drop_t - bars * 4 * beat
            s.drop_bar = bars; return s
        s = Song(best[0], **kw); s.drop_bar = best[1]; return s

    # ---- time ----
    @property
    def spb(self): return 60.0 / self.bpm
    def t(self, beat): return self.offset + beat * self.spb
    def beat_at(self, t): return (t - self.offset) / self.spb
    def bar_at(self, t): return self.beat_at(t) / 4

    # ---- harmony ----
    def deg(self, d, octave=0, scale=None):
        """scale degree (0-based, may exceed 6) -> midi note relative to song root."""
        sc = scale or (MIN if self.minor else MAJ)
        o, i = divmod(d, len(sc)); return self.root + 12 * (o + octave) + sc[i]

    def triad(self, d, octave=0, seventh=False, scale=None, inv=0):
        ns = [self.deg(d, octave, scale), self.deg(d + 2, octave, scale), self.deg(d + 4, octave, scale)]
        if seventh: ns.append(self.deg(d + 6, octave, scale))
        for _ in range(inv): ns = ns[1:] + [ns[0] + 12]
        return ns

    def voice(self, d, center=64, seventh=False, scale=None, n=4):
        """close voicing of chord degree d near `center` (smooth voice leading)."""
        pcs = [self.deg(d + 2 * k, 0, scale) % 12 for k in range(4 if seventh else 3)]
        out = []
        for k in range(n):
            pc = pcs[k % len(pcs)]
            cand = [pc + 12 * o for o in range(2, 9)]
            target = center - 6 + 12 * k / max(1, n - 1) * (n > 1)
            out.append(min(cand, key=lambda x: abs(x - target)))
        return sorted(set(out))

    def part(self, name, program, vol=100, pan=64, rev=40, cho=0):
        chs = [p.ch for p in self.parts if not p.drums]; ch = next(c for c in range(16) if c != 9 and c not in chs)
        p = Part(self, name, program, ch, vol, pan, rev, cho); self.parts.append(p); return p

    def drums(self, kit=KIT_STANDARD, vol=110, rev=25):
        p = Part(self, 'drums', kit, 9, vol, 64, rev, 0, drums=True); self.parts.append(p); return p

    def cue(self, beat, kind, **kw): self.cues.append((beat, kind, kw)); return self

    # ---- render ----
    def midi(self, path):
        mf = mido.MidiFile(ticks_per_beat=480); tpb = 480
        meta = mido.MidiTrack(); mf.tracks.append(meta)
        meta.append(mido.MetaMessage('set_tempo', tempo=int(round(60e6 / self.bpm)), time=0))
        for p in self.parts:
            tr = mido.MidiTrack(); mf.tracks.append(tr); ev = []
            ev.append((0, 0, mido.Message('program_change', channel=p.ch, program=p.program)))
            for c, v in ((7, p.vol), (10, p.pan), (91, p.rev), (93, p.cho), (11, 127)):
                ev.append((0, 1, mido.Message('control_change', channel=p.ch, control=c, value=int(v))))
            for b, c, v in p.cc: ev.append((int(b * tpb), 2, mido.Message('control_change', channel=p.ch, control=c, value=int(v))))
            for b, d, pitch, vel in p.notes:
                if b < 0: continue
                on = int(round(b * tpb)); off = int(round((b + max(d, 0.02)) * tpb))
                ev.append((on, 4, mido.Message('note_on', channel=p.ch, note=pitch, velocity=vel)))
                ev.append((off, 3, mido.Message('note_off', channel=p.ch, note=pitch, velocity=0)))
            ev.sort(key=lambda e: (e[0], e[1])); last = 0
            for tk, _, m in ev: m.time = tk - last; last = tk; tr.append(m)
        mf.save(path)

    def render(self, dur, gain=0.5, master=True, fade_in=0.05, fade_out=1.2, sidechain=None):
        with tempfile.TemporaryDirectory() as d:
            mid = Path(d) / 's.mid'; wav = Path(d) / 's.wav'; self.midi(mid)
            subprocess.run(['fluidsynth', '-ni', '-q', '-g', str(gain), '-r', str(SR), '-o', 'synth.reverb.room-size=0.7',
                            '-o', 'synth.reverb.width=0.9', '-o', 'synth.reverb.level=0.6', '-o', 'synth.chorus.active=1',
                            '-o', 'synth.polyphony=512', '-F', str(wav), SF2, str(mid)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            import soundfile as sf
            x, sr = sf.read(str(wav), dtype='float32', always_2d=True)
        x = x.astype(np.float64)
        n = int(dur * SR); lead = int(self.offset * SR)
        out = np.zeros((n, 2)); seg = x[:max(0, n - lead)]; out[lead:lead + len(seg)] = seg
        for beat, kind, kw in self.cues:
            sig = CUE[kind](self, **kw); i = int(self.t(beat) * SR)
            if kind in ('riser', 'reverse'): i -= len(sig)
            i0 = max(0, i); j = min(n, i + len(sig))
            if j > i0: out[i0:j] += sig[i0 - i:j - i]
        for f in self.layers: out += f(self, n)
        if sidechain is not None:   # duck everything but the kick on each beat in the given beat range
            b0, b1, depth = sidechain; g = np.ones(n); tt = np.arange(n) / SR
            for b in np.arange(b0, b1):
                t0 = self.t(b); m = (tt >= t0) & (tt < t0 + self.spb)
                g[m] = np.minimum(g[m], 1 - depth * np.exp(-(tt[m] - t0) / (0.28 * self.spb)))
            out *= g[:, None]
        if master: out = master_bus(out)
        tt = np.arange(n) / SR; env = np.clip(np.minimum(tt / max(fade_in, 1e-3), (dur - tt) / max(fade_out, 1e-3)), 0, 1)
        return out * env[:, None]


# ---------------- synthesized cue layers (stereo) ----------------
def _st(x, w=0.0):
    return np.c_[x * (1 - w), x * (1 + w)] if w else np.c_[x, x]

def _lp(x, fc):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, min(fc, SR / 2.2) / (SR / 2), output='sos'), x)

def riser(song, beats=4, amp=0.22, seed=3):
    """filtered white-noise swell + rising tone that ends exactly at the cue beat."""
    n = int(beats * song.spb * SR); tt = np.arange(n) / n; rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, n); from scipy.signal import butter, sosfilt
    out = np.zeros(n); B = 16
    for k in range(B):   # time-varying band: sweep cutoff from 300 Hz to 9 kHz
        a, b = k * n // B, (k + 1) * n // B; fc = 300 * (30 ** ((k + 0.5) / B))
        out[a:b] = sosfilt(butter(2, [fc * 0.5 / (SR / 2), min(0.99, fc * 1.6 / (SR / 2))], 'band', output='sos'), noise[a:b])
    f = 180 * 2 ** (2.5 * tt); tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    env = tt ** 2.2
    return _st((out / (np.abs(out).max() + 1e-9) + tone) * env * amp)

def reverse(song, beats=1, amp=0.25, seed=5):
    """reversed cymbal-ish swell into the cue."""
    n = int(beats * song.spb * SR); rng = np.random.default_rng(seed); tt = np.arange(n) / SR
    x = rng.normal(0, 1, n); x = x - np.convolve(x, np.ones(8) / 8, 'same'); x *= np.exp(-tt * 3.5)
    return _st(x[::-1] * amp / (np.abs(x).max() + 1e-9))

def impact(song, amp=0.7, seed=4, length=2.2):
    """cinematic hit: sub drop + noise body + long tail."""
    n = int(length * SR); tt = np.arange(n) / SR; rng = np.random.default_rng(seed)
    sub = np.sin(2 * np.pi * (38 + 70 * np.exp(-tt * 9)) * tt) * np.exp(-tt * 1.6)
    body = _lp(rng.normal(0, 1, n), 2500) * np.exp(-tt * 11) * 0.8
    tail = _lp(rng.normal(0, 1, n), 900) * np.exp(-tt * 1.8) * 0.15
    return _st((sub + body + tail) * amp, 0.0)

def sub808(song, pitch=None, beats=1.0, amp=0.5):
    p = song.root - 12 if pitch is None else pitch; f = 440 * 2 ** ((p - 69) / 12)
    n = int(beats * song.spb * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt + 2.0 * np.exp(-tt * 30)) * np.exp(-tt * 1.8) * np.minimum(1, (n - np.arange(n)) / (0.02 * SR))
    return _st(np.tanh(x * 1.6) * amp)

CUE = dict(riser=riser, impact=impact, reverse=reverse, sub=sub808)


def master_bus(x, drive=1.25, ceil=0.89):
    """gentle glue: high-pass 30 Hz, soft saturation, peak normalize."""
    from scipy.signal import butter, sosfilt
    x = sosfilt(butter(2, 30 / (SR / 2), 'high', output='sos'), x, axis=0)
    rms = np.sqrt(np.mean(x ** 2) + 1e-12); x = x / (rms * 6.0 + 1e-9)   # bring to a common loudness first
    x = np.tanh(x * drive) / np.tanh(drive)
    return x * ceil / (np.abs(x).max() + 1e-9)


# ---------------- helpers for writing parts ----------------
def arp(part, song, beat0, bars, degs, rate=0.5, pattern=(0, 1, 2, 1), octave=1, vel=80, length=None, seventh=False):
    """arpeggiate chord degrees: degs[i] per bar."""
    for bi in range(bars):
        d = degs[bi % len(degs)]; ns = song.triad(d, octave, seventh=seventh)
        k = 0; b = beat0 + bi * 4
        while k * rate < 4 - 1e-9:
            part.n(b + k * rate, length or rate * 0.95, ns[pattern[k % len(pattern)] % len(ns)] + 12 * (pattern[k % len(pattern)] // len(ns)), vel - (0 if k % 2 == 0 else 10))
            k += 1

def bassline(part, song, beat0, bars, degs, rhythm='x.x.x.x.', octave=-1, vel=95, fifth=False):
    for bi in range(bars):
        d = degs[bi % len(degs)]; b = beat0 + bi * 4; step = 4 / len(rhythm)
        for i, c in enumerate(rhythm):
            if c == '.': continue
            p = song.deg(d, octave) + (7 if (fifth and c == '5') else 0) + (12 if c == 'o' else 0)
            part.n(b + i * step, step * 0.9, p, vel + (10 if c == 'X' else 0))

def pads(part, song, beat0, bars, degs, center=64, vel=70, seventh=False, beats_per=4, n=4):
    for bi in range(bars):
        d = degs[bi % len(degs)]; part.chord(beat0 + bi * beats_per, beats_per * 0.98, song.voice(d, center, seventh, n=n), vel)

def melody(part, song, beat0, notes, octave=1, vel=92, scale=None):
    """notes: list of (beat_offset, dur, degree or None). Degrees in song scale."""
    for b, d, deg in notes:
        if deg is None: continue
        part.n(beat0 + b, d, song.deg(deg, octave, scale), vel)
