"""Deterministic crosswind for both runs: 20 km/h mean, gusts to 25-30 km/h, plus faster turbulence.
Same seed every time, so the tilt-only run and the side-thruster run see exactly the same air.
Writes gusts.json (10 Hz samples, m/s)."""
import json, numpy as np
DT, T = 0.1, 75.0
rng = np.random.default_rng(81)
n = int(T / DT); t = np.arange(n) * DT
def colored(sig, fc):
    a = np.exp(-2 * np.pi * fc * DT); x = np.zeros(n); w = rng.standard_normal(n) * sig * np.sqrt(1 - a * a)
    for i in range(1, n): x[i] = a * x[i - 1] + w[i]
    return x
mean = 20 / 3.6
slow = colored(0.7, 0.05)                 # slow drift of the mean wind
fast = colored(0.55, 0.9)                 # turbulence a tilting 20 kg drone can't follow
gust = np.zeros(n)
for t0, dur, amp in [(6, 2.2, 2.4), (13, 1.4, 1.9), (19.5, 3.0, 2.8), (27, 1.2, 1.6), (33, 2.0, 2.6),
                     (40, 1.0, 1.5), (46, 2.6, 2.5), (53, 1.5, 2.2), (60, 1.1, 1.8), (66, 2.4, 2.7)]:
    m = (t >= t0) & (t <= t0 + dur)
    gust[m] += amp * 0.5 * (1 - np.cos(2 * np.pi * (t[m] - t0) / dur))   # 1-cosine gust
w = np.clip(mean + slow + fast + 0.8 * gust, 2.0, None)
ramp = np.clip(t / 5.0, 0, 1)            # ease the wind in over 5 s
w = w * ramp
json.dump(dict(dt=DT, spd=[round(float(x), 3) for x in w]), open('gusts.json', 'w'))
print('mean %.2f m/s (%.1f km/h) max %.2f m/s (%.1f km/h)' % (w[60:].mean(), w[60:].mean() * 3.6, w.max(), w.max() * 3.6))
