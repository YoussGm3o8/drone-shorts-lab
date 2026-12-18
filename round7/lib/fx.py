"""Round 7 polish: camera shake, impact flash, 2D particles, speed lines, grain, library SFX, music."""
import math, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from comp import W, H, SR

SFX = Path(__file__).resolve().parent.parent / 'assets' / 'sfx'

# ---------------- picture ----------------
def shake(img, t, hits, amp=26, decay=7.0, freq=23.0):
    """offset+tiny rotate after each impact time in hits=[(t, strength)]."""
    dx = dy = rot = 0.0
    for th, s in hits:
        if t < th: continue
        e = s * math.exp(-(t - th) * decay)
        dx += amp * e * math.sin(freq * (t - th) * 6.1 + th)
        dy += amp * e * math.cos(freq * (t - th) * 5.3 + 2 * th)
        rot += 0.8 * e * math.sin(freq * (t - th) * 4.2)
    if abs(dx) + abs(dy) + abs(rot) < 0.3: return img
    k = 1.0 + 2 * (abs(dx) + abs(dy)) / W + 0.02  # zoom so the borders never show
    im = img.rotate(rot, resample=Image.BILINEAR, center=(W / 2, H / 2))
    im = im.resize((int(W * k), int(H * k)), Image.BILINEAR)
    x0 = int((im.width - W) / 2 - dx); y0 = int((im.height - H) / 2 - dy)
    return im.crop((x0, y0, x0 + W, y0 + H))

def flash(img, t, at, length=0.18, col=(255, 255, 255), peak=0.55):
    a = 0.0
    for th in np.atleast_1d(at):
        if 0 <= t - th < length: a = max(a, peak * (1 - (t - th) / length) ** 2)
    if a <= 0: return img
    img.alpha_composite(Image.new('RGBA', img.size, col + (int(255 * a),)))
    return img

def chroma(img, t, at, length=0.25, px=10):
    """RGB split for a moment after impact."""
    s = 0.0
    for th in np.atleast_1d(at):
        if 0 <= t - th < length: s = max(s, 1 - (t - th) / length)
    if s <= 0.05: return img
    a = np.asarray(img); o = int(px * s)
    if o < 1: return img
    b = a.copy(); b[:, o:, 0] = a[:, :-o, 0]; b[:, :-o, 2] = a[:, o:, 2]
    return Image.fromarray(b, 'RGBA')

def zoom_punch(img, t, at, k=0.06, length=0.35):
    z = 0.0
    for th in np.atleast_1d(at):
        if 0 <= t - th < length: z = max(z, k * math.sin(math.pi * (t - th) / length))
    if z < 0.003: return img
    im = img.resize((int(W * (1 + z)), int(H * (1 + z))), Image.BILINEAR)
    x0 = (im.width - W) // 2; y0 = (im.height - H) // 2
    return im.crop((x0, y0, x0 + W, y0 + H))

_grain = None
def grain(img, t, k=4):
    global _grain
    if _grain is None:
        rng = np.random.default_rng(5); _grain = [rng.normal(0, 1, (H // 2, W // 2)) for _ in range(6)]
    g = _grain[int(t * 30) % 6]; g = np.kron(g, np.ones((2, 2)))[:H, :W]
    a = np.asarray(img).astype(np.int16); a[..., :3] += (g[..., None] * k).astype(np.int16)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

def speed_lines(img, t, strength, cx=W / 2, cy=H / 2, n=46, seed=3):
    """radial streaks around the frame edge; strength 0..1."""
    if strength <= 0.02: return img
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    rng = np.random.default_rng(seed + int(t * 30))
    for _ in range(n):
        ang = rng.uniform(0, 2 * np.pi); r0 = rng.uniform(560, 760); L = rng.uniform(120, 420) * strength
        x0, y0 = cx + r0 * math.cos(ang), cy + r0 * 1.6 * math.sin(ang)
        x1, y1 = cx + (r0 + L) * math.cos(ang), cy + (r0 + L) * 1.6 * math.sin(ang)
        d.line([(x0, y0), (x1, y1)], fill=(255, 255, 255, int(150 * strength)), width=int(rng.uniform(2, 5)))
    img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(1.2)))
    return img

def blend(frames, w=None):
    """motion blur: average a list of PIL images."""
    a = np.mean([np.asarray(f, np.float32) for f in frames], 0) if w is None else \
        np.tensordot(np.asarray(w, np.float32) / sum(w), np.stack([np.asarray(f, np.float32) for f in frames]), 1)
    return Image.fromarray(a.astype(np.uint8), frames[0].mode)

class Particles:
    """screen-space debris: burst(t, u, v, n, ...) then draw(img, t). Feathers flutter, sparks fall fast, dust spreads."""
    def __init__(self, seed=0): self.p = []; self.rng = np.random.default_rng(seed)
    def burst(self, t, u, v, n=40, kind='debris', col=(240, 240, 240), speed=900, life=1.6, vx=0.0, vy=0.0):
        r = self.rng
        for _ in range(n):
            a = r.uniform(0, 2 * np.pi); s = r.uniform(0.2, 1.0) * speed
            self.p.append(dict(t0=t, u=u, v=v, vx=vx + s * math.cos(a), vy=vy + s * math.sin(a) - (0.3 * speed if kind == 'spark' else 0),
                               kind=kind, col=col, life=life * r.uniform(0.6, 1.2), sz=r.uniform(6, 16) if kind != 'spark' else r.uniform(2, 4),
                               ph=r.uniform(0, 6.28), spin=r.uniform(-9, 9)))
    def draw(self, img, t):
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        for q in self.p:
            dt = t - q['t0']
            if dt < 0 or dt > q['life']: continue
            k = q['kind']; fade = 1 - dt / q['life']
            if k == 'feather':   # strong drag, slow fall, flutter sideways
                tau = 0.25; ex = tau * (1 - math.exp(-dt / tau))
                x = q['u'] + q['vx'] * ex + 40 * math.sin(3 * dt + q['ph']); y = q['v'] + q['vy'] * ex + 140 * dt
                ang = q['ph'] + 2.5 * math.sin(2.5 * dt + q['ph']); L = q['sz'] * 2.2; Wd = q['sz'] * 0.7
                pts = [(x + L * math.cos(ang), y + L * math.sin(ang)), (x + Wd * math.cos(ang + 1.57), y + Wd * math.sin(ang + 1.57)),
                       (x - L * math.cos(ang), y - L * math.sin(ang)), (x - Wd * math.cos(ang + 1.57), y - Wd * math.sin(ang + 1.57))]
                d.polygon(pts, fill=q['col'] + (int(235 * fade),))
            elif k == 'spark':
                x = q['u'] + q['vx'] * dt; y = q['v'] + q['vy'] * dt + 0.5 * 2600 * dt * dt
                x2 = x - q['vx'] * 0.03; y2 = y - (q['vy'] + 2600 * dt) * 0.03
                d.line([(x2, y2), (x, y)], fill=q['col'] + (int(255 * fade),), width=int(q['sz']))
            elif k == 'dust':
                tau = 0.35; ex = tau * (1 - math.exp(-dt / tau))
                x = q['u'] + q['vx'] * ex; y = q['v'] + q['vy'] * ex - 20 * dt; r = q['sz'] * (1 + 3 * dt)
                d.ellipse([x - r, y - r, x + r, y + r], fill=q['col'] + (int(110 * fade),))
            else:                # debris: ballistic chunks that tumble
                x = q['u'] + q['vx'] * dt; y = q['v'] + q['vy'] * dt + 0.5 * 2200 * dt * dt
                a = q['ph'] + q['spin'] * dt; s = q['sz']
                pts = [(x + s * math.cos(a + i * 2.1), y + s * math.sin(a + i * 2.1)) for i in range(3)]
                d.polygon(pts, fill=q['col'] + (int(255 * fade),))
        img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(0.6)))
        return img

def timer(img, x, y, secs, col=(255, 255, 255), size=58):
    from comp import mono, rrect
    d = ImageDraw.Draw(img); s = f"{secs:.2f}s"; f = mono(size)
    w = d.textlength(s, font=f); rrect(img, (x - w / 2 - 22, y - 12, x + w / 2 + 22, y + size + 14), 18, (12, 14, 20, 190))
    ImageDraw.Draw(img).text((x - w / 2, y), s, font=f, fill=col)

def gauge(img, x, y, label, val, vmax, unit, col, w=420):
    """horizontal bar gauge with label and value."""
    from comp import font, rrect
    d = ImageDraw.Draw(img)
    rrect(img, (x, y, x + w, y + 92), 18, (12, 14, 20, 200))
    d = ImageDraw.Draw(img); d.text((x + 20, y + 10), label, font=font(30, 'SemiBold'), fill=(210, 214, 222))
    vs = f'{val:.1f} {unit}'; f = font(34); d.text((x + w - 20 - d.textlength(vs, font=f), y + 8), vs, font=f, fill=col)
    fr = max(0.0, min(1.0, val / vmax)); rrect(img, (x + 20, y + 58, x + w - 20, y + 74), 8, (60, 64, 74, 255))
    if fr > 0.02: rrect(img, (x + 20, y + 58, x + 20 + (w - 40) * fr, y + 74), 8, col + (255,))

# ---------------- audio ----------------
_cache = {}
def load(name, gain=1.0, rate=1.0):
    import soundfile as sf
    if name not in _cache:
        f = SFX / f'{name}.wav'
        if not f.exists(): return np.zeros(1, dtype='float32')   # assets/sfx isn't in the repo: render without that sound
        x, sr = sf.read(str(f), dtype='float32', always_2d=True); _cache[name] = (x.mean(1), sr)
    x, sr = _cache[name]; sr_eff = sr * rate
    if sr_eff != SR:
        m = int(len(x) * SR / sr_eff); x = np.interp(np.linspace(0, len(x) - 1, m), np.arange(len(x)), x)
    return x * gain

def place(track, name, at, gain=1.0, rate=1.0):
    s = load(name, gain, rate); i = int(at * SR)
    if i >= len(track): return track
    j = min(len(track), i + len(s)); track[i:j] += s[:j - i]; return track

def music(dur, bpm=118, key=45, seed=4, amp=0.22, drop=None, stop=None, mood='drive'):
    """procedural beat: kick/snare/hats, rolling 16th bass, plucked minor arp hook.
    drop: time the full beat comes in (before it only pad+hats); stop: silence from here (for a hit), resumes 0.6 s later."""
    t = np.arange(int(dur * SR)) / SR; out = np.zeros_like(t); rng = np.random.default_rng(seed)
    beat = 60 / bpm; s16 = beat / 4
    f = lambda m: 440 * 2 ** ((m - 69) / 12)
    prog = [0, -4, 3, -2] if mood == 'drive' else [0, 3, -4, -2]   # i VI III VII (or variant)
    def add(sig, at):
        i = int(at * SR); j = min(len(out), i + len(sig))
        if i < len(out): out[i:j] += sig[:j - i]
    def env(n, a=0.004, d=8.0):
        tt = np.arange(n) / SR; return np.minimum(tt / a, 1) * np.exp(-tt * d)
    nb = int(dur / beat) + 1
    for b in range(nb):
        tb = b * beat; bar = b // 4; root = key + prog[bar % 4]
        full = drop is None or tb >= drop
        if full:
            n = int(0.3 * SR); tt = np.arange(n) / SR
            add(np.sin(2 * np.pi * (48 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9) * 1.0, tb)     # kick
            if b % 2 == 1:
                n = int(0.22 * SR); tt = np.arange(n) / SR
                add((rng.normal(0, 1, n) * 0.5 + 0.4 * np.sin(2 * np.pi * 190 * tt)) * np.exp(-tt * 18) * 0.55, tb)  # snare
        for k in range(4):   # hats + bass on 16ths
            ts = tb + k * s16
            n = int(0.05 * SR); h = rng.normal(0, 1, n); h = h - np.convolve(h, np.ones(6) / 6, 'same')
            add(h * env(n, 0.001, 60) * (0.16 if k % 2 else 0.09), ts)
            if full:
                n = int(s16 * 0.9 * SR); tt = np.arange(n) / SR; fr = f(root - 12 + (12 if k == 2 else 0))
                sq = np.sign(np.sin(2 * np.pi * fr * tt)) * 0.3 + np.sin(2 * np.pi * fr * tt) * 0.7
                add(sq * env(n, 0.003, 9) * 0.32, ts)
        arp = [0, 3, 7, 12, 7, 3, 10, 7]   # hook
        for k in range(2):
            ts = tb + k * beat / 2; m = root + 12 + arp[(b * 2 + k) % 8]
            n = int(0.35 * SR); tt = np.arange(n) / SR
            pl = (np.sin(2 * np.pi * f(m) * tt) + 0.35 * np.sin(4 * np.pi * f(m) * tt) + 0.15 * np.sin(6 * np.pi * f(m) * tt))
            add(pl * env(n, 0.002, 7) * (0.22 if full else 0.15), ts)
    pad = sum(np.sin(2 * np.pi * f(key + 12 + iv) * t + p) for iv, p in ((0, 0), (3, 1), (7, 2))) / 3
    out += pad * 0.05
    if stop is not None:
        g = np.ones_like(t); g[(t >= stop) & (t < stop + 0.6)] = 0.0
        ramp = (t >= stop + 0.6) & (t < stop + 0.9); g[ramp] = (t[ramp] - stop - 0.6) / 0.3; out *= g
    fade = np.clip(np.minimum(t / 0.4, (dur - t) / 1.2), 0, 1)
    return amp * out * fade / max(1e-6, np.abs(out).max())

def duck(music_track, at_list, depth=0.6, length=0.8):
    t = np.arange(len(music_track)) / SR; g = np.ones_like(t)
    for a in at_list:
        m = (t >= a) & (t < a + length); g[m] = np.minimum(g[m], 1 - depth * (1 - (t[m] - a) / length))
    return music_track * g

def zap(dur, at, length=0.6, amp=0.5, seed=7):
    """electric arc: buzzy saw at 120 Hz harmonics + crackle bursts."""
    out = np.zeros(int(dur * SR)); rng = np.random.default_rng(seed)
    for a in np.atleast_1d(at):
        n = int(length * SR); tt = np.arange(n) / SR
        saw = ((tt * 120) % 1) * 2 - 1; saw += 0.5 * (((tt * 360) % 1) * 2 - 1)
        cr = rng.normal(0, 1, n) * (rng.random(n) < 0.02) * 4
        cr = np.convolve(cr, np.exp(-np.arange(60) / 8), 'same')
        env = np.exp(-tt * 4) * (0.6 + 0.4 * (rng.random(n) > 0.3))
        i = int(a * SR); s = (0.4 * saw + 0.6 * cr) * env * amp
        out[i:i + n] += s[:max(0, min(n, len(out) - i))]
    return out

def snap(dur, at, amp=0.7, seed=8):
    """rope/joint snap: sharp click + short resonant twang."""
    out = np.zeros(int(dur * SR)); rng = np.random.default_rng(seed)
    for a in np.atleast_1d(at):
        n = int(0.4 * SR); tt = np.arange(n) / SR
        s = rng.normal(0, 1, n) * np.exp(-tt * 300) + 0.5 * np.sin(2 * np.pi * (320 - 200 * tt) * tt) * np.exp(-tt * 12)
        i = int(a * SR); out[i:i + n] += (s * amp)[:max(0, min(n, len(out) - i))]
    return out
