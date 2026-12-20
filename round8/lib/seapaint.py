"""Painted open sea for render worlds whose sea plane is keyed (emissive magenta).

look.compose hands every keyed pixel below the horizon to a ground_fn with its world point on the sea plane. Sea() turns that
into water: a wave normal from several octaves of tiling noise at unrelated scales and angles (so nothing repeats), Fresnel
reflection of the painted sky, a sun glint, a body colour, whitecaps, an optional foam field (ship wakes; foam(P) may return (foam, aeration), aeration tints the water lighter and greener) and distance haze.
Octaves finer than the pixel footprint fade out, so the far sea doesn't shimmer.

    sea = Sea('ocean')
    img = sh.base(i, ground_z=SEA, ground_fn=lambda P, D, d, f: sea(P, D, d, f, t, foam=my_wake_fn))
"""
import math
import numpy as np
import look

def _grad(tex):
    return (np.roll(tex, -1, 1) - np.roll(tex, 1, 1)) * 0.5 * tex.shape[0], (np.roll(tex, -1, 0) - np.roll(tex, 1, 0)) * 0.5 * tex.shape[0]

class Sea:
    # (wavelength m, slope weight, angle deg, stretch across, drift m/s, noise seed)
    OCT = ((83.0, 0.55, 12, 1.8, 1.6, 31), (29.0, 0.50, -23, 1.5, 1.1, 32), (9.7, 0.42, 41, 1.3, 0.7, 33), (3.1, 0.32, -7, 1.15, 0.45, 34), (1.05, 0.22, 63, 1.1, 0.3, 35))

    def __init__(self, style, wind_deg=200.0, slope=0.16, body=(6, 34, 58), crest=(14, 70, 80), whitecaps=0.5, haze_d=None, aer_col=(40, 120, 128)):
        self.s = look.STYLES[style]; self.slope = slope; self.body = np.array(body, float); self.crest = np.array(crest, float)
        self.wc = whitecaps; self.aer_col = aer_col; self.haze_d = haze_d or self.s['haze_d']; self.wind = math.radians(wind_deg)
        self.oct = []
        for L, w, ang, st, v, seed in self.OCT:
            tex = look.noise(seed, 2.6); gx, gy = _grad(tex)
            self.oct.append((L, w, math.radians(ang) + self.wind, st, v, tex, gx, gy))
        self.sd = look.sundir(self.s['sun_e'], self.s['sun_a'])

    def _sky(self, r):
        """sky colour seen along reflected rays (same gradient as the painted sky, clouds averaged in)."""
        s = self.s; e = np.arcsin(np.clip(r[:, 2], -1, 1))
        hor, mid, zen = (np.array(s[k], float) for k in ('hor', 'mid', 'zen'))
        a = np.clip(e / math.radians(22), 0, 1)[:, None]; b = np.clip((e - math.radians(22)) / math.radians(60), 0, 1)[:, None]
        col = np.where(e[:, None] < math.radians(22), hor + (mid - hor) * a ** 0.7, mid + (zen - mid) * b ** 0.8)
        cl = s.get('cloud', 0) * 0.35
        return col * (1 - cl) + np.array(s.get('cloud_lit', (255, 255, 255)), float) * 0.92 * cl

    def __call__(self, P, D, dist, foot, t, foam=None):
        x, y = P[:, 0], P[:, 1]
        gx = np.zeros(len(P)); gy = np.zeros(len(P)); h = np.zeros(len(P)); hf = np.zeros(len(P))
        for k, (L, w, ang, st, v, tex, tgx, tgy) in enumerate(self.oct):
            ca, sa = math.cos(ang), math.sin(ang)
            u = (x * ca + y * sa - v * t) / (L * 6.0); q = (-x * sa + y * ca) / (L * 6.0 * st)     # 6 wavelengths per noise tile
            lod = np.clip(1.6 - foot / (L * 0.12), 0, 1)
            if not lod.any(): continue
            n = look.sample(tex, u, q); du = look.sample(tgx, u, q) / (L * 6.0); dq = look.sample(tgy, u, q) / (L * 6.0 * st)
            amp = w * lod * L * 0.06
            gx += amp * (du * ca - dq * sa); gy += amp * (du * sa + dq * ca); h += n * w * lod
            if k >= 3: hf += n * lod * 1.3
        N = np.c_[-gx * self.slope * 9, -gy * self.slope * 9, np.ones(len(P))]; N /= np.linalg.norm(N, axis=1, keepdims=True)
        V = -D; cos = np.clip(np.sum(N * V, 1), 0.02, 1)
        F = (0.02 + 0.98 * (1 - cos) ** 5)[:, None]
        r = D - 2 * np.sum(D * N, 1)[:, None] * N; r[:, 2] = np.abs(r[:, 2])
        sky = self._sky(r)
        rs = np.clip(r @ self.sd, 0, 1)
        sun = np.array(self.s['sun'], float)
        spec = (rs ** 900 * 9.0 + rs ** 90 * 0.5)[:, None] * sun * (0.4 + 0.6 * np.clip(self.s['sun_e'] / 30, 0, 1))
        body = self.body + (self.crest - self.body) * np.clip(h * 0.35 + 0.15, 0, 1)[:, None]
        fm_x = aer = None
        if foam is not None:
            r_ = foam(P)
            if isinstance(r_, tuple): fm_x, aer = r_
            else: fm_x = r_
        if aer is not None:     # churned, bubbly water under and around foam: lighter, greener body, calmer surface (less sky reflection)
            body = body + (np.array(self.aer_col, float) - body) * aer[:, None]
        body = body * (0.75 + 0.25 * np.clip(self.sd[2], 0, 1))
        if aer is not None: F = F * (1 - 0.5 * aer[:, None]); spec = spec * (1 - 0.7 * aer[:, None])
        col = body * (1 - F) + sky * F + spec
        fm = np.clip((hf - 3.0) * 2.0, 0, 1) * self.wc * np.clip(1.5 - foot / 0.4, 0, 1)
        if fm_x is not None: fm = np.maximum(fm, fm_x)
        lit = np.array([236, 242, 246.0]) * (0.8 + 0.2 * np.clip(self.sd[2] * 2, 0, 1))
        col = col * (1 - fm[:, None]) + lit * fm[:, None]
        hz = (1 - np.exp(-dist / self.haze_d))[:, None] * 0.96
        col = col * (1 - hz) + np.array(self.s['haze_col'], float) * hz
        return np.clip(col, 0, 255)
