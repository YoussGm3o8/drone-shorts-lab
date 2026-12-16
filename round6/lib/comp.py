"""Compositing for Shorts: captions, panels, pills, markers, encode with audio."""
import math, subprocess, shutil, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
FD = '/usr/share/fonts/opentype/inter/'
def font(sz, w='Bold'): return ImageFont.truetype(FD + f'Inter-{w}.otf', sz)
def mono(sz): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', sz)

RED = (255, 72, 60); YEL = (255, 214, 10); GRN = (60, 220, 110); BLU = (70, 170, 255); WHT = (255, 255, 255); ORG = (255, 150, 40)
PANEL = (16, 18, 24, 200)

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)

def caption(img, words, y=1190, size=74, t=None, hl=None, maxw=900):
    """words: string; hl: dict word->color. Centered, wrapped, white with black stroke. t: seconds since shown (pop-in)."""
    hl = hl or {}
    d = ImageDraw.Draw(img)
    s = 1.0 if t is None else 0.88 + 0.12 * ease(t / 0.18)
    f = font(int(size * s), 'ExtraBold')
    raw = words.split(); toks = []
    UNITS = {'m', 'cm', 's', 'km/h', 'm/s', 'kg', 'x', '°'}
    for tok in raw:   # keep a number and its unit on the same line
        if toks and tok.strip('.,!?:').lower() in UNITS and any(ch.isdigit() for ch in toks[-1].split('\u00a0')[-1]): toks[-1] += '\u00a0' + tok
        else: toks.append(tok)
    lines = []; cur = []
    for tok in toks:
        test = ' '.join(cur + [tok])
        if d.textlength(test, font=f) > maxw and cur: lines.append(cur); cur = [tok]
        else: cur.append(tok)
    if cur: lines.append(cur)
    if len(lines) == 2:  # balance the two lines so no word is left alone
        allw = lines[0] + lines[1]; best = None
        for k in range(1, len(allw)):
            a, b = ' '.join(allw[:k]), ' '.join(allw[k:])
            wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
            if max(wa, wb) <= maxw and (best is None or max(wa, wb) < best[0]): best = (max(wa, wb), k)
        if best: lines = [allw[:best[1]], allw[best[1]:]]
    lh = int(f.size * 1.18); y0 = y - lh * len(lines) // 2
    sw = max(5, int(f.size * 0.11)); space = d.textlength(' ', font=f)
    for li, line in enumerate(lines):
        tw = sum(d.textlength(w_, font=f) for w_ in line) + space * (len(line) - 1)
        x = (W - tw) / 2
        for w_ in line:
            for pi, part in enumerate(w_.split('\u00a0')):
                if pi: x += space
                key = part.strip('.,!?:').lower()
                col = hl.get(key, hl.get(part.lower(), WHT))
                d.text((x, y0 + li * lh), part, font=f, fill=col, stroke_width=sw, stroke_fill=(0, 0, 0))
                x += d.textlength(part, font=f)
            x += space

def rrect(img, box, r, fill, outline=None, width=0):
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)
    img.alpha_composite(ov)

def pill(img, text, cx, cy, bg=RED, fg=WHT, size=40, pad=(28, 14), alpha=235):
    d = ImageDraw.Draw(img); f = font(size, 'ExtraBold')
    tw = d.textlength(text, font=f); h = size + 2 * pad[1]
    box = (cx - tw / 2 - pad[0], cy - h / 2, cx + tw / 2 + pad[0], cy + h / 2)
    rrect(img, box, h / 2, bg + (alpha,))
    ImageDraw.Draw(img).text((cx, cy), text, font=f, fill=fg, anchor='mm')
    return box

def badge(img):
    d = ImageDraw.Draw(img); f = mono(26); text = 'SIM · ArduPilot SITL + Gazebo'
    tw = d.textlength(text, font=f)
    rrect(img, (60, 178, 60 + tw + 36, 178 + 52), 12, (0, 0, 0, 140))
    ImageDraw.Draw(img).text((78, 204), text, font=f, fill=(235, 235, 235), anchor='lm')

def tag(img, text, x=1020, y=204, bg=(0, 0, 0)):
    d = ImageDraw.Draw(img); f = font(34, 'ExtraBold'); tw = d.textlength(text, font=f)
    rrect(img, (x - tw - 36, y - 28, x, y + 28), 28, bg + (170,))
    ImageDraw.Draw(img).text((x - 18 - tw / 2, y), text, font=f, fill=WHT, anchor='mm')

def panel(img, x, y, title, tcol, rows, w=440, row_h=46, alpha=200):
    """rows: list of (label, value, color or None)."""
    row_h = min(row_h, 46)
    h = 60 + row_h * len(rows) + 10
    rrect(img, (x, y, x + w, y + h), 20, (16, 18, 24, alpha))
    d = ImageDraw.Draw(img)
    d.text((x + 24, y + 16), title, font=font(30, 'ExtraBold'), fill=tcol)
    for i, (lab, val, col) in enumerate(rows):
        yy = y + 62 + i * row_h
        d.text((x + 24, yy), lab, font=font(27, 'SemiBold'), fill=(170, 175, 185))
        d.text((x + w - 24, yy - 3), val, font=font(35, 'ExtraBold'), fill=col or WHT, anchor='ra')
    return h

def marker(img, u, v, col=RED, r=26, label=None, lab_dy=-58, dashed=False, alpha=255):
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    c = col + (alpha,)
    if dashed:
        for a in range(0, 360, 30): d.arc((u - r, v - r, u + r, v + r), a, a + 18, fill=c, width=6)
    else:
        d.ellipse((u - r, v - r, u + r, v + r), outline=c, width=6)
    d.ellipse((u - 6, v - 6, u + 6, v + 6), fill=c)
    img.alpha_composite(ov)
    if label:
        pill(img, label, u, v + lab_dy, bg=col, size=30, pad=(20, 10), alpha=int(alpha * 0.92))

def dline(img, a, b, col=WHT, width=5, dash=22, alpha=230):
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    a = np.array(a, float); b = np.array(b, float); L = np.linalg.norm(b - a)
    if L < 1: return
    n = int(L // dash)
    for i in range(0, n, 2):
        p = a + (b - a) * i / n; q = a + (b - a) * min(i + 1, n) / n
        d.line([tuple(p), tuple(q)], fill=col + (alpha,), width=width)
    img.alpha_composite(ov)

def polyline(img, pts, col, width=6, alpha=220):
    if len(pts) < 2: return
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.line([tuple(p) for p in pts], fill=col + (alpha,), width=width, joint='curve')
    img.alpha_composite(ov)

def vignette(img, k=0.35):
    if not hasattr(vignette, 'm'):
        y, x = np.mgrid[0:H, 0:W]; r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
        vignette.m = np.clip((r - 0.75) / 0.7, 0, 1)
    a = (vignette.m * k * 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(np.dstack([np.zeros_like(a)] * 3 + [a]), 'RGBA'))

def grade(im):
    """slight contrast/saturation lift for the raw render."""
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    g = a.mean(2, keepdims=True); a = g + (a - g) * 1.12
    a = 0.5 + (a - 0.5) * 1.06
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert('RGBA')

def endcard(img, line1, line2='Code in pinned comment'):
    ov = Image.new('RGBA', img.size, (0, 0, 0, 150)); img.alpha_composite(ov)
    caption(img, line1, y=880, size=66, maxw=880)
    pill(img, line2, W / 2, 1080, bg=(255, 255, 255), fg=(15, 15, 20), size=40)

def split(top, bot, gap=8):
    """two 1080x956 images -> 1080x1920 with a divider."""
    img = Image.new('RGBA', (W, H), (10, 10, 12, 255))
    img.paste(top.convert('RGBA').resize((W, (H - gap) // 2)), (0, 0))
    img.paste(bot.convert('RGBA').resize((W, (H - gap) // 2)), (0, (H + gap) // 2))
    return img

def label_bar(img, text, y, col):
    pill(img, text, W / 2, y, bg=col, size=36, pad=(26, 12), alpha=230)

# ---------------- audio ----------------
SR = 48000
def motor_audio(dur, rpm_fn, gain_fn=None, seed=0):
    """rpm_fn(t array)->relative rotor speed 0..1.3 ; returns mono float array."""
    t = np.arange(int(dur * SR)) / SR
    rs = np.asarray(rpm_fn(t), float); g = np.ones_like(t) if gain_fn is None else np.asarray(gain_fn(t), float)
    f0 = 95 + 150 * rs  # blade pass
    ph = 2 * np.pi * np.cumsum(f0) / SR
    rng = np.random.default_rng(seed)
    sig = 0.5 * np.sin(ph) + 0.25 * np.sin(2 * ph + 0.3) + 0.12 * np.sin(3 * ph + 1.1) + 0.06 * np.sin(5 * ph)
    noise = rng.normal(0, 1, len(t)); b = np.ones(40) / 40; noise = np.convolve(noise, b, 'same')
    sig = sig * (0.6 + 0.4 * np.sin(ph / 4.0) ** 2) + 0.6 * noise
    return 0.22 * sig * np.clip(rs, 0, 1.4) ** 1.2 * g

def thud(dur, at, amp=0.9, seed=1):
    out = np.zeros(int(dur * SR)); rng = np.random.default_rng(seed)
    for a in np.atleast_1d(at):
        i = int(a * SR); n = int(0.5 * SR); tt = np.arange(n) / SR
        s = (np.sin(2 * np.pi * (70 - 40 * tt) * tt) * np.exp(-tt * 9) + 0.6 * rng.normal(0, 1, n) * np.exp(-tt * 30)) * amp
        out[i:i + n] += s[:max(0, min(n, len(out) - i))]
    return out

def whoosh(dur, at, length=0.45, amp=0.35, seed=2):
    out = np.zeros(int(dur * SR)); rng = np.random.default_rng(seed)
    for a in np.atleast_1d(at):
        n = int(length * SR); tt = np.linspace(0, 1, n)
        env = np.sin(np.pi * tt) ** 2; x = rng.normal(0, 1, n)
        k = 30; x = np.convolve(x, np.ones(k) / k, 'same') * 4
        i = int(a * SR); out[i:i + n] += (x * env * amp)[:max(0, min(n, len(out) - i))]
    return out

def blip(dur, at, f=880, amp=0.25):
    out = np.zeros(int(dur * SR))
    for a in np.atleast_1d(at):
        n = int(0.12 * SR); tt = np.arange(n) / SR
        s = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 25) * amp + np.sin(2 * np.pi * f * 1.5 * tt) * np.exp(-tt * 30) * amp * 0.5
        i = int(a * SR); out[i:i + n] += s[:max(0, min(n, len(out) - i))]
    return out

def bed(dur, bpm=96, seed=3, amp=0.10):
    """quiet pulse bed: low sine pad + soft kick, no melody."""
    t = np.arange(int(dur * SR)) / SR
    pad = 0.5 * np.sin(2 * np.pi * 55 * t) + 0.3 * np.sin(2 * np.pi * 82.4 * t) + 0.2 * np.sin(2 * np.pi * 110 * t + 0.5)
    pad *= 0.6 + 0.4 * np.sin(2 * np.pi * t / 8) ** 2
    beat = 60 / bpm; kick = np.zeros_like(t)
    for b in np.arange(0, dur, beat):
        i = int(b * SR); n = int(0.25 * SR); tt = np.arange(n) / SR
        k = np.sin(2 * np.pi * (60 * np.exp(-tt * 18) + 40) * tt) * np.exp(-tt * 14)
        kick[i:i + n] += k[:max(0, min(n, len(t) - i))]
    fade = np.clip(np.minimum(t / 1.0, (dur - t) / 1.5), 0, 1)
    return amp * (0.5 * pad + 0.9 * kick) * fade

def write_wav(path, x):
    x = np.clip(x / max(1.0, np.abs(x).max() / 0.9), -1, 1)
    st = np.c_[x, x]
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

def encode(frame_dir, wav, out, fps=FPS):
    cmd = ['ffmpeg', '-y', '-v', 'error', '-framerate', str(fps), '-i', str(Path(frame_dir) / '%05d.jpg'), '-i', str(wav),
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-r', str(fps),
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', str(out)]
    subprocess.run(cmd, check=True)
