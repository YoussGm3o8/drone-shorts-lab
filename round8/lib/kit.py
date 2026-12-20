"""Round 8 short builder: shots -> one render pass -> painted sky/grade -> vector overlays (cairo) -> music mix -> mp4."""
import hashlib
import os, math, json, shutil
from pathlib import Path
import numpy as np
import cairo
from PIL import Image
from scipy.spatial.transform import Rotation as Rot
import render as R, comp as C, look, sim

ROOT = sim.W
FPS = 30
W, H = 1080, 1920

# ---------------- cameras ----------------
def smooth(P, k):
    return R.smooth_cam(np.asarray(P, float), k) if k > 1 else np.asarray(P, float)

def quats(cam, tgt, roll=None):
    roll = np.zeros(len(cam)) if roll is None else np.broadcast_to(roll, (len(cam),))
    return np.array([R.look_at(c, g, r) for c, g, r in zip(cam, tgt, roll)])

def orbit(center, r, h, a0, a1, n, tgt=None):
    a = np.linspace(a0, a1, n); c = np.atleast_2d(center)
    if len(c) == 1: c = np.repeat(c, n, 0)
    cam = c + np.c_[r * np.cos(a), r * np.sin(a), np.full(n, h)]
    return cam, (c if tgt is None else tgt)

def ease_path(p0, p1, n, e=True):
    s = np.linspace(0, 1, n); s = s * s * (3 - 2 * s) if e else s
    return np.asarray(p0, float) + (np.asarray(p1, float) - np.asarray(p0, float)) * s[:, None]

class Shot:
    def __init__(self, segs, cam, tgt=None, roll=None, name='', zoom=1.0):
        """segs: [(sim_t0, sim_t1, speed)]; cam: fn(ts) -> (cam Nx3, tgt Nx3) or arrays given later."""
        self.segs = segs; self.ts = R.timewarp(segs)[0]; self.n = len(self.ts)
        self.camfn = cam; self.tgt = tgt; self.roll = roll; self.name = name; self.zoom = zoom
    def plan(self):
        out = self.camfn(self.ts)
        cam, tgt = out[0], out[1]
        roll = out[2] if len(out) > 2 else self.roll
        self.cam = np.asarray(cam, float); self.q = quats(self.cam, np.asarray(tgt, float), roll)
        return self

# ---------------- vector overlay ----------------
class Vec:
    """cairo drawing on a transparent 1080x1920 layer; .over(img) composites onto a PIL RGBA image."""
    def __init__(self):
        self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); self.c = cairo.Context(self.s)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND); self.c.set_line_join(cairo.LINE_JOIN_ROUND)
    def rgba(self, col, a=1.0):
        c = [v / 255 if max(col[:3]) > 1 else v for v in col[:3]]; self.c.set_source_rgba(c[0], c[1], c[2], a)
    def line(self, pts, col, w=6, a=1.0, glow=0):
        if len(pts) < 2: return
        c = self.c
        if glow:
            for k, aa in ((3.2, 0.10), (2.0, 0.18)):
                c.set_line_width(w * k); self.rgba(col, a * aa); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.stroke()
        c.set_line_width(w); self.rgba(col, a); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.stroke()
    def trail(self, pts, col, w0=2, w1=12, a0=0.0, a1=1.0, glow=True):
        """segments with width and alpha growing toward the newest point."""
        n = len(pts)
        for i in range(1, n):
            f = i / (n - 1)
            if glow:
                self.c.set_line_width((w0 + (w1 - w0) * f) * 2.6); self.rgba(col, (a0 + (a1 - a0) * f) * 0.18)
                self.c.move_to(*pts[i - 1]); self.c.line_to(*pts[i]); self.c.stroke()
            self.c.set_line_width(w0 + (w1 - w0) * f); self.rgba(col, a0 + (a1 - a0) * f)
            self.c.move_to(*pts[i - 1]); self.c.line_to(*pts[i]); self.c.stroke()
    def arrow(self, p0, p1, col, w=10, head=34, a=1.0, glow=True):
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1 - p0; L = np.linalg.norm(d)
        if L < 4: return
        u = d / L; n = np.array([-u[1], u[0]]); hd = min(head, L * 0.6)
        b = p1 - u * hd
        self.line([p0, b], col, w, a, glow=glow * 1)
        c = self.c
        if glow:
            self.rgba(col, a * 0.2); c.move_to(*(p1 + u * 6)); c.line_to(*(b + n * hd * 0.75)); c.line_to(*(b - n * hd * 0.75)); c.close_path(); c.fill()
        self.rgba(col, a); c.move_to(*p1); c.line_to(*(b + n * hd * 0.55)); c.line_to(*(b - n * hd * 0.55)); c.close_path(); c.fill()
    def circle(self, p, r, col, a=1.0, fill=False, w=5):
        self.c.new_sub_path(); self.c.arc(p[0], p[1], r, 0, 2 * math.pi); self.rgba(col, a)
        if fill: self.c.fill()
        else: self.c.set_line_width(w); self.c.stroke()
    def arc(self, p, r, a0, a1, col, w=8, a=1.0):
        self.c.new_sub_path(); self.c.arc(p[0], p[1], r, a0, a1); self.rgba(col, a); self.c.set_line_width(w); self.c.stroke()
    def rrect(self, x, y, w, h, r, col, a=1.0, stroke=None, sw=3):
        c = self.c; c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
        self.rgba(col, a);
        if stroke is None: c.fill()
        else: c.fill_preserve(); self.rgba(stroke, min(1.0, a * 1.25)); c.set_line_width(sw); c.stroke()
    def text(self, s, x, y, size=40, col=(255, 255, 255), a=1.0, weight='ExtraBold', anchor='lt', mono=False, stroke=0):
        c = self.c
        fam = 'DejaVu Sans Mono' if mono else f'Inter {weight}' if weight not in ('Bold', 'Regular') else 'Inter'
        c.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if (mono or weight != 'Regular') else cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size); xb, yb, tw, th, xa, ya = c.text_extents(s)
        fx, fy = c.font_extents()[:2]
        if anchor[0] == 'm': x -= xa / 2
        elif anchor[0] == 'r': x -= xa
        if anchor[1] == 't': y += fx
        elif anchor[1] == 'm': y += (fx - fy) / 2
        c.move_to(x, y)
        if stroke:
            c.text_path(s); self.rgba((0, 0, 0), a * 0.85); c.set_line_width(stroke); c.stroke_preserve(); self.rgba(col, a); c.fill()
        else:
            self.rgba(col, a); c.show_text(s)
        return xa
    def text_w(self, s, size, weight='ExtraBold', mono=False):
        c = self.c; fam = 'DejaVu Sans Mono' if mono else f'Inter {weight}'
        c.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size); return c.text_extents(s)[4]
    def pil(self):
        self.s.flush(); a = np.ndarray((H, W, 4), np.uint8, self.s.get_data()).copy()
        al = a[..., 3:4].astype(np.float32); rgb = a[..., [2, 1, 0]].astype(np.float32)
        rgb = np.where(al > 0, rgb * 255 / np.maximum(al, 1), 0)
        return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8), 'RGBA')
    def over(self, img):
        img.alpha_composite(self.pil()); return img

# ---------------- the short ----------------
def _key(w, n, ents):
    """cache key over the world, the frame count, the cameras and every pose."""
    h = hashlib.md5((w + str(n)).encode())
    import re, os
    for u in sorted(set(re.findall(r'<uri>([^<]+)</uri>', w))):     # mesh and texture files: a changed mesh must re-render even if its path didn't change
        if os.path.isfile(u): h.update(open(u, 'rb').read())
    for k in sorted(ents):
        P, Q = ents[k]; h.update(k.encode()); h.update(np.round(np.asarray(P, float), 4).tobytes()); h.update(np.round(np.asarray(Q, float), 4).tobytes())
    return h.hexdigest()

class Short:
    def __init__(self, name, style, hfov=0.85, scene='', ground_xml=None):
        self.name = name; self.style = style; self.hfov = hfov; self.scene = scene; self.ground_xml = ground_xml
        self.shots = []; self.models = []; self.out = ROOT / 'comp' / name
    def add(self, shot): self.shots.append(shot.plan()); return shot
    @property
    def n(self): return sum(s.n for s in self.shots)
    def starts(self):
        o = [0]
        for s in self.shots: o.append(o[-1] + s.n)
        return o
    def frame_info(self, i):
        st = self.starts()
        for k, s in enumerate(self.shots):
            if i < st[k + 1]: j = i - st[k]; return k, s, j, s.ts[j]
        raise IndexError(i)
    def all_ts(self): return np.concatenate([s.ts for s in self.shots])
    def all_cam(self): return np.concatenate([s.cam for s in self.shots]), np.concatenate([s.q for s in self.shots])

    def render(self, models, entries, force=False):
        """models: visual model XML list; entries: dict name -> (P, Q) per frame over all shots."""
        self.models = models
        cam, q = self.all_cam(); ents = dict(entries); ents['cam'] = (cam, q)
        w = R.render_world(self.scene, models, cam_hfov=self.hfov, ground=self.ground_xml)
        w = look.patch_world(w, self.style)
        pv = self._preview(w, ents, self.name)
        if pv is not None: self.frames = pv; return pv
        d = ROOT / 'renders' / self.name; f = d / 'done.json'
        key = _key(w, self.n, ents)
        if f.exists() and not force:
            j = json.load(open(f))
            if j.get('key') == key and len(j['frames']) == self.n:
                self.frames = [Path(p) for p in j['frames']]; return self.frames
        fr = R.render(self.name, w, ents, self.n)
        json.dump(dict(key=key, frames=[str(p) for p in fr]), open(f, 'w'))
        self.frames = fr; return fr

    def _preview(self, w, ents, name):
        """PREVIEW=i,j,k renders only those frames (for framing checks); other frames are None."""
        import os
        sel = os.environ.get('PREVIEW')
        if not sel: return None
        idx = [int(x) for x in sel.split(',')]
        # each pose is held for 3 steps and the middle frame is used: the camera sensor's saved frames can sit one step
        # off the replay steps, which with one step per pose showed the neighbouring pose
        rep = np.repeat(idx, 3)
        sub = {k: (np.asarray(P)[rep], np.asarray(Q)[rep]) for k, (P, Q) in ents.items()}
        fr = R.render(name + '_pv', w, sub, len(rep)); out = [None] * self.n
        for j, i in enumerate(idx): out[i] = fr[3 * j + 1]
        return out

    def render_mask(self, models, entries, force=False):
        """drone-only pass on the magenta key: tells the haze exactly which pixels are the drones."""
        cam, q = self.all_cam(); ents = dict(entries); ents['cam'] = (cam, q)
        w = look.patch_world(R.render_world('', models, cam_hfov=self.hfov, ground=''), self.style)
        w = w.replace('<shadows>true</shadows>', '<shadows>false</shadows>')
        pv = self._preview(w, ents, self.name + '_m')
        if pv is not None: self.masks = pv; return pv
        d = ROOT / 'renders' / (self.name + '_m'); f = d / 'done.json'
        key = _key(w, self.n, ents)
        if f.exists() and not force:
            j = json.load(open(f))
            if j.get('key') == key and len(j['frames']) == self.n:
                self.masks = [Path(p) for p in j['frames']]; return self.masks
        fr = R.render(self.name + '_m', w, ents, self.n)
        json.dump(dict(key=key, frames=[str(p) for p in fr]), open(f, 'w'))
        self.masks = fr; return fr

    def proj(self, i, pts):
        cam, q = self.cam_at(i)
        uv, ok, x = look.project(cam, q, pts, self.hfov); return uv, ok, x
    def pz(self, i, pts):
        """pixel coords after this shot's zoom crop."""
        k, s, j, t = self.frame_info(i)
        uv, ok, x = look.project(s.cam[j], s.q[j], pts, self.hfov)
        return (uv - [W / 2, H / 2]) * s.zoom + [W / 2, H / 2]
    def cam_at(self, i):
        k, s, j, t = self.frame_info(i); return s.cam[j], s.q[j]

    def base(self, i, protect=(), haze=1.0, ground_z=0.0, t_sky=None, ground_fn=None):
        k, s, j, t = self.frame_info(i)
        im = look.compose(self.frames[i], self.style, s.cam[j], s.q[j], self.hfov, t=(i / FPS if t_sky is None else t_sky), protect=protect, haze=haze, ground_z=ground_z,
                         mask=(self.masks[i] if getattr(self, 'masks', None) else None), ground_fn=ground_fn)
        if s.zoom != 1.0:
            z = s.zoom; im = im.resize((int(W * z), int(H * z)), Image.BICUBIC); x0 = (im.width - W) // 2; y0 = (im.height - H) // 2; im = im.crop((x0, y0, x0 + W, y0 + H))
        return im

    def compose(self, draw, start=0, end=None, workers=6):
        """draw(i, short) -> PIL RGBA. Runs in a process pool (fork)."""
        self.out.mkdir(parents=True, exist_ok=True)
        end = end or self.n
        idx = list(range(start, end))
        global _DRAW, _SELF
        _DRAW, _SELF = draw, self
        if workers <= 1:
            for i in idx: _work(i)
        else:
            from multiprocessing import get_context
            with get_context('fork').Pool(workers) as p: list(p.imap_unordered(_work, idx, chunksize=4))
        return end

    def finish(self, audio, out_mp4):
        wav = self.out / 'mix.wav'; write_wav(wav, audio); C.encode(self.out, wav, out_mp4)

_DRAW = _SELF = None
def _work(i):
    im = _DRAW(i, _SELF)
    im.convert('RGB').save(_SELF.out / f'{i:05d}.jpg', quality=94)

def write_wav(path, x):
    import wave
    x = np.asarray(x, float)
    if x.ndim == 1: x = np.c_[x, x]
    x = x / max(1.0, np.abs(x).max() / 0.95)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes((x * 32767).astype(np.int16).tobytes())

# ---------------- common overlays ----------------
def fade_in(t, t0, d=0.25): return float(np.clip((t - t0) / d, 0, 1))
def window(t, t0, t1, d=0.2): return float(np.clip(min((t - t0) / d, (t1 - t) / d), 0, 1))

def credit_card(v, lines, y=1240, a=1.0, title='CREDIT', col=(255, 196, 70)):
    """lines: list of (text, size, colour). Drawn in a dark rounded panel."""
    h = 70 + sum(int(s * 1.35) for _, s, _ in lines) + 20
    v.rrect(60, y, 960, h, 28, (12, 14, 20), 0.78 * a)
    v.text(title, 100, y + 28, 30, col, a, 'ExtraBold')
    yy = y + 78
    for tx, s, c in lines:
        v.text(tx, 100, yy, s, c, a, 'Bold' if s < 40 else 'ExtraBold'); yy += int(s * 1.35)
    return h

def code_card(v, lines, x=60, y=250, a=1.0, size=30, hl=None, title=None):
    w = max(v.text_w(l, size, mono=True) for l in lines) + 64
    h = len(lines) * int(size * 1.45) + 48 + (44 if title else 0)
    v.rrect(x, y, w, h, 22, (10, 12, 18), 0.82 * a)
    yy = y + 24
    if title: v.text(title, x + 32, yy, 26, (150, 160, 180), a, 'Bold'); yy += 44
    for k, l in enumerate(lines):
        col = (120, 230, 160) if l.strip().startswith('--') else (235, 238, 245)
        if hl and k in hl: col = hl[k]
        v.text(l, x + 32, yy, size, col, a, mono=True); yy += int(size * 1.45)
    return w, h

def step_pills(v, steps, active, y=1500, a=1.0):
    """numbered steps row; active index lit."""
    n = len(steps); x = 60; gap = 14; wtot = 960; wi = (wtot - gap * (n - 1)) / n
    for k, s in enumerate(steps):
        on = k == active; done = k < active
        v.rrect(x, y, wi, 96, 24, (255, 180, 60) if on else (20, 22, 30), (0.95 if on else 0.7) * a)
        v.text(f'{k+1}', x + 22, y + 48, 38, (20, 20, 25) if on else ((255, 180, 60) if done else (140, 145, 160)), a, 'Black', anchor='lm')
        v.text(s, x + 62, y + 48, 30, (20, 20, 25) if on else (230, 232, 240), a, 'ExtraBold', anchor='lm')
        x += wi + gap

def contact(sh, draw, frames=None, path='/tmp/contact.jpg', cols=6, wd=300):
    """compose a few frames and tile them for a look."""
    if frames is None:
        st = sh.starts(); frames = []
        for a, b in zip(st[:-1], st[1:]): frames += [a + 3, (a + b) // 2, b - 3]
    full = [draw(i, sh).convert('RGB') for i in frames]
    if os.environ.get('FULLSAVE'): [im.save(f'/tmp/full_{i}.jpg', quality=90) for im, i in zip(full, frames)]
    ims = [im.resize((wd, int(wd * 16 / 9))) for im in full]
    rows = (len(ims) + cols - 1) // cols; out = Image.new('RGB', (wd * cols, int(wd * 16 / 9) * rows))
    for k, im in enumerate(ims): out.paste(im, ((k % cols) * wd, (k // cols) * int(wd * 16 / 9)))
    out.save(path, quality=88); print('contact', path, frames)
