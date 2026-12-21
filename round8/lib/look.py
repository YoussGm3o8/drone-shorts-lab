"""Post look for round 8: painted skies keyed in behind the Gazebo render, distance haze, bloom and a colour grade.

The render world uses a magenta background (no Gazebo sky). Each frame:
  1. key out the magenta (soft, so anti-aliased edges blend),
  2. paint the sky for this camera (gradient by ray elevation, sun glow, perspective clouds or stars),
  3. haze the ground toward the horizon colour by its distance (flat ground at the camera height),
     except near points we protect (the drones),
  4. bloom + grade + vignette + grain.
"""
import math
import numpy as np
from PIL import Image, ImageFilter
from scipy.spatial.transform import Rotation as Rot

W, H = 1080, 1920
KEY = np.array([255, 0, 255], float)
BG_XML = '<background>1 0 1 1</background>'

def _noise(n=512, seed=0, beta=2.2):
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None, :] ** 2
    f[0, 0] = 1
    spec = (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))) / f ** (beta / 2)
    spec[0, 0] = 0
    a = np.real(np.fft.ifft2(spec)); a = (a - a.mean()) / a.std()
    return a

_NOISE = {}
def noise(seed=0, beta=2.2):
    k = (seed, beta)
    if k not in _NOISE: _NOISE[k] = _noise(512, seed, beta)
    return _NOISE[k]

def sample(tex, u, v):
    n = tex.shape[0]
    x = (u * n) % n; y = (v * n) % n
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
    x1 = (x0 + 1) % n; y1 = (y0 + 1) % n
    return (tex[y0, x0] * (1 - fx) * (1 - fy) + tex[y0, x1] * fx * (1 - fy) + tex[y1, x0] * (1 - fx) * fy + tex[y1, x1] * fx * fy)

def sundir(elev_deg, az_deg):
    """unit vector toward the sun, ENU. az from +x (east) counter-clockwise."""
    e, a = math.radians(elev_deg), math.radians(az_deg)
    return np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])

def sun_light(elev_deg, az_deg, col=(1.0, 0.95, 0.85), intensity=1.2, name='sun'):
    d = -sundir(elev_deg, az_deg)
    return (f'<light type="directional" name="{name}"><cast_shadows>true</cast_shadows><pose>0 0 30 0 0 0</pose>'
            f'<diffuse>{col[0]} {col[1]} {col[2]} 1</diffuse><specular>{col[0]*0.5} {col[1]*0.5} {col[2]*0.5} 1</specular>'
            f'<direction>{d[0]:.4f} {d[1]:.4f} {d[2]:.4f}</direction><intensity>{intensity}</intensity></light>')

# ---------------- sky styles ----------------
STYLES = {
    'sunset': dict(zen=(30, 44, 100), mid=(150, 104, 140), hor=(255, 168, 88), below=(120, 90, 80), sun=(255, 196, 120), glow=0.9, sun_e=11, sun_a=200,
                   cloud=0.55, cloud_lit=(255, 150, 110), cloud_dark=(90, 60, 90), haze_d=380, haze_col=(235, 165, 120),
                   grade=dict(lift=(0.04, 0.02, 0.04), gain=(1.14, 1.06, 0.98), sat=1.1, contrast=1.06), light=((1.0, 0.72, 0.5), 2.1), amb='0.62 0.52 0.52 1'),
    'day': dict(zen=(52, 112, 200), mid=(120, 170, 225), hor=(205, 222, 238), below=(150, 160, 170), sun=(255, 250, 235), glow=0.5, sun_e=48, sun_a=140,
                cloud=0.45, cloud_lit=(255, 255, 255), cloud_dark=(170, 180, 198), haze_d=500, haze_col=(200, 215, 232),
                grade=dict(lift=(0.0, 0.0, 0.01), gain=(1.02, 1.0, 1.0), sat=1.1, contrast=1.06), light=((1.0, 0.96, 0.88), 1.25), amb='0.55 0.58 0.62 1'),
    'arctic': dict(zen=(92, 128, 170), mid=(160, 186, 210), hor=(224, 234, 242), below=(190, 205, 215), sun=(255, 245, 225), glow=0.3, sun_e=14, sun_a=150,
                   cloud=0.6, cloud_lit=(248, 250, 255), cloud_dark=(150, 165, 185), haze_d=380, haze_col=(215, 228, 240),
                   grade=dict(lift=(0.0, 0.01, 0.03), gain=(0.97, 1.0, 1.05), sat=0.95, contrast=1.05), light=((1.0, 0.95, 0.9), 1.2), amb='0.6 0.64 0.7 1'),
    'night': dict(zen=(4, 6, 18), mid=(10, 16, 40), hor=(28, 36, 70), below=(10, 12, 20), sun=(210, 220, 255), glow=0.25, sun_e=28, sun_a=120,
                  cloud=0.0, stars=True, haze_d=300, haze_col=(22, 28, 52),
                  grade=dict(lift=(0.0, 0.0, 0.02), gain=(0.95, 0.98, 1.08), sat=1.15, contrast=1.1), light=((0.55, 0.62, 0.85), 0.35), amb='0.12 0.13 0.2 1'),
    'dusk': dict(zen=(20, 30, 78), mid=(70, 70, 140), hor=(250, 140, 90), below=(60, 50, 60), sun=(255, 160, 100), glow=0.9, sun_e=-1, sun_a=250,
                 cloud=0.35, cloud_lit=(240, 120, 110), cloud_dark=(40, 40, 80), haze_d=300, haze_col=(120, 90, 120),
                 grade=dict(lift=(0.02, 0.0, 0.05), gain=(1.02, 0.97, 1.05), sat=1.15, contrast=1.08), light=((0.95, 0.6, 0.5), 0.7), amb='0.3 0.3 0.42 1'),
    'storm': dict(zen=(70, 78, 90), mid=(110, 118, 128), hor=(160, 166, 172), below=(110, 112, 115), sun=(230, 230, 230), glow=0.15, sun_e=35, sun_a=100,
                  cloud=0.85, cloud_lit=(170, 175, 185), cloud_dark=(70, 74, 84), haze_d=260, haze_col=(150, 156, 164),
                  grade=dict(lift=(0.0, 0.0, 0.01), gain=(0.98, 1.0, 1.02), sat=0.85, contrast=1.1), light=((0.9, 0.92, 0.95), 0.9), amb='0.5 0.52 0.56 1'),
    'morning': dict(zen=(60, 105, 185), mid=(150, 175, 215), hor=(250, 215, 175), below=(160, 150, 140), sun=(255, 225, 170), glow=0.85, sun_e=10, sun_a=30,
                    cloud=0.4, cloud_lit=(255, 225, 200), cloud_dark=(150, 150, 175), haze_d=600, haze_col=(215, 205, 200),
                    grade=dict(lift=(0.01, 0.0, 0.02), gain=(1.04, 1.0, 0.95), sat=1.08, contrast=1.06), light=((1.0, 0.86, 0.68), 1.3), amb='0.5 0.5 0.55 1'),
    'desert': dict(zen=(44, 96, 178), mid=(118, 160, 214), hor=(238, 214, 182), below=(180, 150, 120), sun=(255, 236, 196), glow=0.7, sun_e=24, sun_a=250,
                   cloud=0.22, cloud_lit=(255, 240, 222), cloud_dark=(190, 170, 170), haze_d=1300, haze_col=(232, 206, 176),
                   grade=dict(lift=(0.01, 0.0, 0.0), gain=(1.05, 1.0, 0.94), sat=1.1, contrast=1.07), light=((1.0, 0.88, 0.72), 1.35), amb='0.56 0.5 0.47 1'),
}

def world_light(style):
    s = STYLES[style]; c, k = s['light']
    return sun_light(s['sun_e'] if s['sun_e'] > 2 else 6, s['sun_a'], c, k)

def world_ambient(style): return STYLES[style]['amb']

def patch_world(xml, style):
    """swap background (magenta key), sun and ambient of a render_world for this style."""
    import re
    xml = re.sub(r'<background>[^<]*</background>', BG_XML, xml)
    xml = xml.replace('<sky></sky>', '')
    xml = re.sub(r'<ambient>[^<]*</ambient>', f'<ambient>{world_ambient(style)}</ambient>', xml, count=1)
    xml = re.sub(r'<light type="directional" name="sun">.*?</light>', world_light(style), xml, count=1, flags=re.S)
    return xml

class Rays:
    def __init__(self, hfov, w=W // 2, h=H // 2):
        fx = (w / 2) / math.tan(hfov / 2)
        u, v = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
        d = np.dstack([np.full_like(u, fx), w / 2 - u, h / 2 - v]); d /= np.linalg.norm(d, axis=2, keepdims=True)
        self.d = d.reshape(-1, 3); self.w = w; self.h = h

_RAYS = {}
def rays(hfov):
    k = round(hfov, 4)
    if k not in _RAYS: _RAYS[k] = Rays(hfov)
    return _RAYS[k]

def _lerp(a, b, t): return a + (b - a) * t

def sky_and_rays(style, cam_q_wxyz, hfov, t=0.0):
    """sky image (h,w,3 float 0..255 at half res) and the world ray directions (h*w,3)."""
    s = STYLES[style]; R_ = rays(hfov)
    q = cam_q_wxyz; r = Rot.from_quat([q[1], q[2], q[3], q[0]])
    D = r.apply(R_.d); dz = D[:, 2]
    e = np.arcsin(np.clip(dz, -1, 1))
    zen, mid, hor, below = (np.array(s[k], float) for k in ('zen', 'mid', 'hor', 'below'))
    a = np.clip(e / math.radians(22), 0, 1)[:, None]; b = np.clip((e - math.radians(22)) / math.radians(60), 0, 1)[:, None]
    col = np.where(e[:, None] < math.radians(22), _lerp(hor, mid, a ** 0.7), _lerp(mid, zen, b ** 0.8))
    col = np.where(e[:, None] < 0, _lerp(hor, below, np.clip(-e / math.radians(10), 0, 1)[:, None]), col)
    sd = sundir(s['sun_e'], s['sun_a']); cosang = D @ sd
    ang = np.arccos(np.clip(cosang, -1, 1))
    sun = np.array(s['sun'], float)
    glow = s['glow'] * (0.55 * np.exp(-ang / 0.35) + 0.45 * np.exp(-ang / 1.1))
    disc = np.clip((math.radians(0.7) - ang) / math.radians(0.2), 0, 1)
    col = col * (1 - np.clip(glow, 0, 1)[:, None] * 0.0) + sun * glow[:, None] * 0.55
    col = _lerp(col, np.array([255, 250, 240.0]), disc[:, None])
    if s.get('cloud', 0) > 0:
        up = dz > 0.015
        hgt = 1.0 / np.maximum(dz, 0.015)
        u = D[:, 0] * hgt * 0.06 + t * 0.004; v = D[:, 1] * hgt * 0.06
        n = sample(noise(3), u, v) * 0.65 + sample(noise(7, 1.6), u * 3.1, v * 3.1) * 0.35
        cov = s['cloud']
        dens = np.clip((n - (1.1 - 1.6 * cov)) * 1.4, 0, 1)
        dens *= np.clip((dz - 0.015) / 0.12, 0, 1) * up
        shade = np.clip(0.5 + 0.5 * (sample(noise(3), u + sd[0] * 0.01, v + sd[1] * 0.01) - n) * 4, 0, 1)
        lit = np.array(s['cloud_lit'], float); dark = np.array(s['cloud_dark'], float)
        cc = _lerp(dark, lit, (1 - shade)[:, None] * 0.7 + 0.3 * np.clip(cosang, 0, 1)[:, None])
        cc = cc + sun * (0.4 * np.exp(-ang / 0.5))[:, None] * 0.5
        col = _lerp(col, cc, (dens * 0.92)[:, None])
    if s.get('stars'):
        st = noise(11, 0.0)
        hgt = 1.0 / np.maximum(dz, 0.02)
        az = np.arctan2(D[:, 1], D[:, 0]); u = az / (2 * math.pi) * 3; v = e / math.pi * 3
        sv = sample(st, u, v)
        star = np.clip((sv - 2.4) * 1.2, 0, 1) * (dz > 0.03)
        col = col + (np.array([230, 235, 255.0]) * star[:, None])
        mw = np.clip(sample(noise(5), u * 0.6, v * 0.6) * 0.5 + 0.2, 0, 1) * np.clip(dz * 3, 0, 1) * 18
        col = col + np.array([0.8, 0.85, 1.0]) * mw[:, None]
    img = np.clip(col, 0, 255).reshape(R_.h, R_.w, 3)
    return img, D.reshape(R_.h, R_.w, 3)

def up2(a):
    """half-res float image -> full res."""
    if a.ndim == 2:
        return np.asarray(Image.fromarray(a.astype(np.float32)).resize((W, H), Image.BILINEAR))
    return np.dstack([np.asarray(Image.fromarray(a[..., i].astype(np.float32)).resize((W, H), Image.BILINEAR)) for i in range(a.shape[2])])

def key_alpha(rgb):
    """fraction of each pixel that is the magenta background (soft, for anti-aliased edges).
    Magenta is the only colour with r and b high and g low, so min(r, b) - g measures it."""
    m = np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]
    return np.clip((m - 24) / (255 - 24), 0, 1)

def mask_alpha(path):
    """drone coverage from a drone-only render pass (1 on the drone)."""
    rgb = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    return 1 - key_alpha(rgb)

def compose(frame_path, style, cam_p, cam_q, hfov, t=0.0, protect=(), haze=1.0, ground_z=0.0, grade_k=1.0, bloom=0.35, sky_img=None, mask=None, far_d=150.0, ground_fn=None):
    """returns a PIL RGBA 1080x1920 graded frame.
    ground_fn(P, D, dist, foot) -> colours (N,3) paints keyed pixels below the horizon (a keyed ground plane at ground_z),
    given their world points, ray directions, distances and pixel footprints in metres. It does its own haze.
    protect: list of (u, v, r_px) circles kept out of the haze."""
    s = STYLES[style]
    rgb = np.asarray(Image.open(frame_path).convert('RGB')).astype(np.float32)
    sky, D = sky_and_rays(style, cam_q, hfov, t) if sky_img is None else sky_img
    if ground_fn is not None:
        sky = sky.copy(); dzh = D[..., 2]; hgt = max(0.3, cam_p[2] - ground_z)
        m = dzh < -1e-4
        dist = hgt / -dzh[m]; Pw = np.asarray(cam_p, float) + D[m] * dist[:, None]
        foot = dist * (hfov / (W / 2)) / np.maximum(-dzh[m], 0.02)
        gc = ground_fn(Pw, D[m], dist, foot)
        wgt = np.clip(-dzh[m] / 0.0025, 0, 1)[:, None]
        sky[m] = sky[m] * (1 - wgt) + gc * wgt
    skyF = up2(sky)
    a = key_alpha(rgb)[..., None]
    # unmix: pixel = (1-a)*fg + a*KEY, so swapping the key for the sky is rgb + a*(sky - KEY)
    out = np.clip(rgb + a * (skyF - KEY), 0, 255)
    if haze > 0:
        dz = D[..., 2]; h = max(0.3, cam_p[2] - ground_z)
        dist = np.minimum(np.where(dz < -1e-4, h / np.maximum(-dz, 1e-4), 1e5), far_d)
        hz = 1 - np.exp(-dist / s['haze_d'])
        hz = np.clip(hz, 0, 0.92) * haze
        hzF = up2(hz.astype(np.float32))
        if protect:
            yy, xx = np.mgrid[0:H:4, 0:W:4]; pm = np.ones_like(xx, float)
            for (u, v, r) in protect:
                d2 = np.sqrt((xx - u) ** 2 + (yy - v) ** 2); pm = np.minimum(pm, np.clip((d2 - r) / (0.35 * r + 6), 0, 1))
            pm = np.asarray(Image.fromarray(pm.astype(np.float32)).resize((W, H), Image.BILINEAR))
            hzF = hzF * pm
        if mask is not None:
            hzF = hzF * (1 - mask_alpha(mask))
        hcol = np.array(s['haze_col'], float)
        hz3 = hzF[..., None] * (1 - a)
        out = out * (1 - hz3) + hcol * hz3
    img = np.clip(out, 0, 255)
    # bloom
    if bloom > 0:
        br = np.clip(img - 205, 0, None)
        bi = Image.fromarray(br.astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(10))
        img = img + np.asarray(bi.resize((W, H), Image.BILINEAR)).astype(np.float32) * bloom * 1.4
    g = s['grade']; x = img / 255.0
    lift = np.array(g['lift']); gain = np.array(g['gain'])
    x = lift + x * (gain - lift) if grade_k else x
    m = x.mean(2, keepdims=True); x = m + (x - m) * (1 + (g['sat'] - 1) * grade_k)
    x = 0.5 + (x - 0.5) * (1 + (g['contrast'] - 1) * grade_k)
    x = np.clip(x, 0, 1)
    # filmic shoulder
    x = x * (1 + x / 6.0) / (1 + x / 6.0 * 1.0)
    return Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).convert('RGBA')

def project(cam_p, cam_q_wxyz, pts, hfov, w=W, h=H):
    q = cam_q_wxyz; r = Rot.from_quat([q[1], q[2], q[3], q[0]])
    d = r.inv().apply(np.atleast_2d(pts) - cam_p)
    fx = (w / 2) / math.tan(hfov / 2)
    x = d[:, 0]; ok = x > 0.1
    u = w / 2 - fx * d[:, 1] / np.maximum(x, 1e-3); v = h / 2 - fx * d[:, 2] / np.maximum(x, 1e-3)
    return np.c_[u, v], ok, x

def vignette(img, k=0.38):
    if not hasattr(vignette, 'm'):
        y, x = np.mgrid[0:H, 0:W]; r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
        vignette.m = np.clip((r - 0.6) / 0.8, 0, 1) ** 1.5
    a = (vignette.m * k * 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(np.dstack([np.zeros_like(a)] * 3 + [a]), 'RGBA'))

def grain(img, t, k=5):
    rng = np.random.default_rng(int(t * 1000) % 100000)
    n = rng.normal(0, k, (H // 2, W // 2)).astype(np.float32)
    n = np.asarray(Image.fromarray(n).resize((W, H), Image.BILINEAR))
    a = np.asarray(img).astype(np.float32); a[..., :3] += n[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
