"""Round 9 'toy world' look: the same shots, poses and overlays as kit.Short, but the frames come from three.js in
headless Chromium (round9/wii/) instead of Gazebo. Poses still come straight from the flight logs; only the drawing
changes. WiiShort.render writes scene.json + poses.bin and runs wii/render.mjs; base(i) just loads the frame."""
import os, re, json, math, hashlib, subprocess, time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as Rot
import kit, look
from kit import W, H

HERE = Path(__file__).resolve().parent
WIIDIR = HERE.parent / 'wii'
OUT = HERE.parent / 'renders_wii'
NODE = os.environ.get('WII_NODE', 'node')
# three.js camera looks down -Z with +Y up; the Gazebo-style camera here looks down +X with +Z up
R_FIX = Rot.from_matrix(np.array([[0, 0, -1], [-1, 0, 0], [0, 1, 0.0]]))

def _f(s): return [float(x) for x in s.split()]

def parse_models(models):
    """SDF visual XML (what vehicles.py builds for Gazebo) -> plain dicts the page can build."""
    out = []
    for xml in models:
        name = re.search(r'<model name="([^"]+)"', xml).group(1); vis = []
        for v in re.findall(r'<visual name="[^"]*">(.*?)</visual>', xml, re.S):
            d = {}
            m = re.search(r'<pose>([^<]+)</pose>', v); d['pose'] = _f(m.group(1)) if m else None
            m = re.search(r'<diffuse>([^<]+)</diffuse>', v); c = _f(m.group(1)) if m else [0.8, 0.8, 0.8, 1]
            d['color'] = c[:3]; op = c[3] if len(c) > 3 else 1.0
            m = re.search(r'<transparency>([^<]+)</transparency>', v)
            if m: op = min(op, 1 - float(m.group(1)))
            d['opacity'] = op
            m = re.search(r'<emissive>([^<]+)</emissive>', v)
            if m: d['emissive'] = _f(m.group(1))[:3]
            m = re.search(r'<specular>([^<]+)</specular>', v); sp = _f(m.group(1))[0] if m else 0.3
            m = re.search(r'<roughness>([^<]+)</roughness>', v); rg = float(m.group(1)) if m else 0.5
            d['shiny'] = round(6 + 110 * (1 - rg) ** 2, 1); d['spec'] = round(min(1.0, 0.12 + 0.5 * sp * (1 - rg)), 3)
            if '<mesh>' in v:
                d['obj'] = re.search(r'<uri>([^<]+)</uri>', v).group(1)
                if not d['obj'].endswith('.obj') or not d['obj'].startswith('/'): print('wii: skip mesh', d['obj']); continue
                if '<scale>' in v: print('wii: mesh scale ignored', name)
            elif '<box>' in v: d['box'] = _f(re.search(r'<size>([^<]+)</size>', v).group(1))
            elif '<cylinder>' in v: d['cyl'] = [float(re.search(r'<radius>([^<]+)</radius>', v).group(1)), float(re.search(r'<length>([^<]+)</length>', v).group(1))]
            elif '<sphere>' in v: d['sphere'] = float(re.search(r'<radius>([^<]+)</radius>', v).group(1))
            else: continue
            vis.append(d)
        out.append(dict(name=name, visuals=vis))
    return out

def world(style='day', **kw):
    """scene description: sky, fog, sun, ground, trees [x, y, scale, type 0 round / 1 pine], bales [x, y, yaw], clouds [x, y, z, r]."""
    s = look.STYLES[style]; sd = look.sundir(s['sun_e'], s['sun_a'])
    w = dict(sun=[float(x) for x in sd], far=12000.0, near=0.1, fog_near=300, fog_far=4200,
             ground=dict(size=12000, seg=240, r_flat=650, r_hill=1800, hmax=140, near='#ffffff', far='#c6e8a6', hilltop='#a6d88a'))
    for k, v in kw.items():
        if k == 'ground' and isinstance(v, dict): w['ground'].update(v)
        else: w[k] = v
    return w

def wii_post(im, bloom=0.42, lift=0.035, sat=1.08):
    """480p frame -> 1080x1920 the way a Wii looked on a TV: soft bilinear upscale (the jaggies stay, just blurred),
    a gentle glow around bright things, slightly lifted blacks and a touch more colour."""
    from PIL import ImageFilter
    if im.size == (W, H): return im
    a = np.asarray(im, np.float32) / 255.0
    lum = a.max(-1, keepdims=True); br = a * np.clip((lum - 0.70) / 0.30, 0, 1)
    g = np.asarray(Image.fromarray((br * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)), np.float32) / 255.0
    a = 1 - (1 - a) * (1 - bloom * g)                                   # screen blend
    m = a.mean(-1, keepdims=True); a = m + (a - m) * sat
    a = lift + (1 - lift) * np.clip(a, 0, 1)
    sm = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
    return sm.resize((W, H), Image.BILINEAR)

class WiiShort(kit.Short):
    def __init__(self, name, style, hfov=0.85, world=None, quality=0.93):
        super().__init__(name, style, hfov=hfov)
        self.world = world or globals()['world'](style); self.q = quality; self.blobs = []; self.masks = None
        self.parts = []; self.files = {}   # particle streams [dict(name, pos (n,k,3), size, color, opacity)], static float32 files by name
        self.low = (480, 854)   # the Wii drew 480 lines with no anti-aliasing; a TV's scaler made it soft
    def ground_xml_unused(self): pass

    def spec(self, models, ents):
        cam, q = self.all_cam()
        rc = Rot.from_quat(np.c_[q[:, 1], q[:, 2], q[:, 3], q[:, 0]]) * R_FIX; qc = rc.as_quat()
        names = list(ents)
        rows = [np.c_[cam, qc[:, 3], qc[:, :3]]]
        for k in names:
            P, Q = ents[k]; rows.append(np.c_[np.asarray(P, float), np.asarray(Q, float)])
        poses = np.concatenate(rows, axis=1).astype(np.float32)
        vfov = math.degrees(2 * math.atan(math.tan(self.hfov / 2) * H / W))
        lo = self.low if not os.environ.get('WII_FULL') else None
        sp = dict(W=W, H=H, RW=(lo or (W, H))[0], RH=(lo or (W, H))[1], aa=lo is None, vfov=vfov, n=int(self.n), q=self.q, world=self.world, models=parse_models(models), ents=names, blobs=self.blobs,
                  t=[round(float(x), 3) for x in self.all_ts()],
                  particles=[dict(file=f"pt_{p['name']}.bin", k=int(p['pos'].shape[1]), size=p.get('size', 0.08), color=p.get('color', [1, 1, 1]), opacity=p.get('opacity', 0.8)) for p in self.parts])
        return sp, poses
    def _files(self, d, idx=None):
        for p in self.parts:
            a = np.asarray(p['pos'], np.float32); a = a if idx is None else a[idx]; a.tofile(d / f"pt_{p['name']}.bin")
        for k, a in self.files.items(): np.asarray(a, np.float32).tofile(d / k)

    def render(self, models, entries, force=False):
        sp, poses = self.spec(models, entries)
        sel = os.environ.get('PREVIEW')
        d = OUT / self.name; d.mkdir(parents=True, exist_ok=True)
        h = hashlib.md5(json.dumps(sp, sort_keys=True).encode()); h.update(poses.tobytes())
        for p in self.parts: h.update(np.asarray(p['pos'], np.float32).tobytes())
        for k in sorted(self.files): h.update(np.asarray(self.files[k], np.float32).tobytes())
        for f in ('wii.js', 'render.mjs'): h.update((WIIDIR / f).read_bytes())
        for m in sp['models']:
            for v in m['visuals']:
                if 'obj' in v: h.update(Path(v['obj']).read_bytes())
        key = h.hexdigest(); fr = d / 'frames'
        if sel:
            idx = [int(x) for x in sel.split(',')]; sp2 = dict(sp, n=len(idx), t=[sp['t'][i] for i in idx]); pd = d / 'pv'; pd.mkdir(exist_ok=True)
            json.dump(sp2, open(pd / 'scene.json', 'w')); poses[idx].tofile(pd / 'poses.bin'); self._files(pd, idx)
            self._run(pd, pd / 'frames', force=True)
            self.frames = [None] * self.n
            for j, i in enumerate(idx): self.frames[i] = pd / 'frames' / f'{j:05d}.jpg'
            return self.frames
        kf = d / 'key.txt'
        if force or not kf.exists() or kf.read_text() != key:
            json.dump(sp, open(d / 'scene.json', 'w')); poses.tofile(d / 'poses.bin'); self._files(d)
            if fr.exists():
                for p in fr.glob('*.jpg'): p.unlink()
            self._run(d, fr)
            kf.write_text(key)
        self.frames = [fr / f'{i:05d}.jpg' for i in range(self.n)]
        return self.frames

    def _run(self, d, fr, force=False):
        env = dict(os.environ); env['WII_FORCE'] = '1' if force else ''
        env.pop('DISPLAY', None)          # headless SwiftShader: a DISPLAY pointing at a dead X server breaks the GPU process
        wk = os.environ.get('WII_WORKERS', '2')
        t0 = time.time()
        r = subprocess.run([NODE, str(WIIDIR / 'render.mjs'), str(d), str(fr), wk], env=env, capture_output=True, text=True)
        print(r.stdout[-2000:], r.stderr[-2000:])
        if r.returncode: raise RuntimeError('wii render failed')
        self.render_secs = time.time() - t0

    def render_mask(self, models, entries, force=False):
        self.masks = None; return None

    def base(self, i, protect=(), haze=1.0, ground_z=0.0, t_sky=None, ground_fn=None):
        k, s, j, t = self.frame_info(i)
        im = Image.open(self.frames[i]).convert('RGB')
        im = wii_post(im).convert('RGBA')
        if s.zoom != 1.0:
            z = s.zoom; im = im.resize((int(W * z), int(H * z)), Image.BICUBIC); x0 = (im.width - W) // 2; y0 = (im.height - H) // 2; im = im.crop((x0, y0, x0 + W, y0 + H))
        return im
