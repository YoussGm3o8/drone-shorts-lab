"""Plants for the dusk light, from the baked day ones: python tools/dusk_plants.py (after bake.mjs plants:day)"""
import numpy as np; from pathlib import Path
T = Path(__file__).resolve().parents[1] / 'engine/tex'
for f in sorted(T.glob('plants_day_*.bin')):
    a = np.fromfile(f, np.uint8).reshape(-1, 4); L = (a[:, :3] / 255.) ** 2 * 2; m = L @ [.3, .6, .1]
    n = .24 * (.7 * L * [1.12, .92, 1.0] + .3 * m[:, None] * [.80, .86, 1.30]); o = a.copy(); o[:, :3] = np.clip(np.sqrt(n / 2) * 255, 0, 255); o.tofile(str(f).replace('_day_', '_dusk_'))
