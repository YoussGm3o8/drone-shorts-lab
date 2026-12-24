"""runs/show/000.npy .. 099.npy (one per drone, 10 Hz: x, y, z, roll, pitch) -> data/show.json, all on the same clock.  python tools/show_export.py"""
import json, numpy as np; from pathlib import Path
R = Path(__file__).resolve().parents[1]
a = np.stack([np.load(R / f'runs/show/{i:03d}.npy') for i in range(100)], 1)        # time, drone, 5
json.dump(dict(t0=-4, dt=.1, n=100, d=a.ravel().round(3).tolist()), open(R / 'data/show.json', 'w'), separators=(',', ':')); print(a.shape)
