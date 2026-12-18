"""Round 7 shot harness: plan cameras, render (optionally 2 sub-frames per frame for motion blur), compose, mix audio, encode."""
import os, json, math
from pathlib import Path
import numpy as np
from PIL import Image
import render as R, comp as C, fx, logs as L, sim

ROOT = sim.W
FPS = C.FPS

def warp(segs, sub=1):
    """like render.timewarp but with `sub` samples per output frame (for motion blur)."""
    ts = []; starts = []
    for a, b, sp in segs:
        starts.append(len(ts) / (FPS * sub))
        n = int(round((b - a) / sp * FPS * sub))
        ts += list(a + np.arange(n) * sp / (FPS * sub))
    return np.array(ts), starts

def tracks(run):
    P = R.load_poses(f'{ROOT}/runs/{run}/poses.csv'); return {k: R.Track(v) for k, v in P.items()}

def mav(run, v='d0'): return L.load_mav(f'{ROOT}/runs/{run}/mav_{v}.jsonl')

def spin(M, ts, off):
    """motors spinning per sample (servo pwm > 1060); off = sim_t - boot_t."""
    st, sv = L.series(M, 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
    if not len(st): return np.ones(len(ts), bool)
    return np.array([np.interp(ts - off, st, sv[:, i]) for i in range(4)]).T.mean(1) > 1060

def offset(tr, M, name='d0'):
    b = tr[f'{name}__base_link']; return L.offset_by_rise(b.t, b.p[:, 2], M)

def chase(P, off, k=11, look=(0, 0, 0), look_k=5, min_z=0.4):
    cam = R.smooth_cam(P, k) + np.asarray(off, float); cam[:, 2] = np.maximum(cam[:, 2], min_z)
    tgt = R.smooth_cam(P + np.asarray(look, float), look_k) if look_k > 1 else P + np.asarray(look, float)
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)])
    return cam, q

def fixed(n, pos, tgt):
    cam = np.repeat(np.atleast_2d(pos), n, 0).astype(float); q = np.array([R.look_at(pos, tgt)] * n); return cam, q

def do_render(name, world, ents, n, force=False):
    d = Path(f'{ROOT}/renders/{name}'); f = d / 'done.json'
    if f.exists() and not force: return [Path(p) for p in json.load(open(f))]
    fr = R.render(name, world, ents, n); json.dump([str(p) for p in fr], open(f, 'w')); return fr

class Comp:
    """frames: list of render frame paths with `sub` samples per output frame."""
    def __init__(self, name, frames, sub=1):
        self.name = name; self.fr = frames; self.sub = sub; self.n = len(frames) // sub
        self.out = Path(f'{ROOT}/comp/{name}'); self.out.mkdir(parents=True, exist_ok=True)
    def base(self, i, blur=True):
        k = i * self.sub
        if self.sub == 1 or not blur: return Image.open(self.fr[k]).convert('RGBA')
        return fx.blend([Image.open(self.fr[k + j]).convert('RGBA') for j in range(self.sub)])
    def run(self, draw, n=None, start=0):
        """draw(i, base_img) -> RGBA image for output frame i."""
        n = n or self.n
        for i in range(start, n):
            im = draw(i, self.base(min(i, self.n - 1)))
            im.convert('RGB').save(self.out / f'{i:05d}.jpg', quality=93)
        return n
    def finish(self, audio, out_mp4):
        wav = self.out / 'mix.wav'; C.write_wav(wav, audio); C.encode(self.out, wav, out_mp4)

def polish(im, t, hits=(), flashes=(), grain=True, vig=0.32):
    """standard finishing: grade, vignette, shake, flash, chroma, grain."""
    im = C.grade(im); C.vignette(im, vig)
    if hits: im = fx.shake(im, t, hits)
    if flashes: im = fx.flash(im, t, flashes); im = fx.chroma(im, t, flashes)
    if grain: im = fx.grain(im, t)
    return im

def mixdown(dur, music_kw=None, layers=()):
    """layers: list of arrays (already length dur*SR) added to music."""
    N = int(dur * C.SR); x = np.zeros(N)
    if music_kw is not None: x += fx.music(dur, **music_kw)[:N]
    for l in layers: x[:len(l)] += l[:N]
    return x
