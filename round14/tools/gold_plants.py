"""Plants for the low golden sun, from the baked day ones: python tools/gold_plants.py (after bake.mjs plants:day)"""
import numpy as np; from pathlib import Path
T = Path(__file__).resolve().parents[1] / 'engine/tex'
for f in sorted(T.glob('plants_day_*.bin')):
    a = np.fromfile(f, np.uint8).reshape(-1, 4); L = (a[:, :3] / 255.) ** 2 * 2; o = a.copy(); o[:, :3] = np.clip(np.sqrt(L * [1.10, .88, .62] * .92 / 2) * 255, 0, 255); o.tofile(str(f).replace('_day_', '_gold_'))
