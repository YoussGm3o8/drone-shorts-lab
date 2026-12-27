"""Moonlit copies of the baked day plants: python tools/night_plants.py (after bake.mjs plants:day)"""
import numpy as np; from pathlib import Path
T = Path(__file__).resolve().parents[1] / 'engine/tex'
for f in sorted(T.glob('plants_day_*.bin')):
    a = np.fromfile(f, np.uint8).reshape(-1, 4); L = (a[:, :3] / 255.) ** 2 * 2; m = L @ [.3, .6, .1]
    n = .045 * (.35 * L + .65 * m[:, None] * [.62, .86, 1.35]); o = a.copy(); o[:, :3] = np.clip(np.sqrt(n / 2) * 255, 0, 255); o.tofile(str(f).replace('_day_', '_night_'))
