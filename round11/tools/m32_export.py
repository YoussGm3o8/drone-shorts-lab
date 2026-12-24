"""32 motor run -> data/<out>.json with each motor's speed (rps, from the PWM in the log; a stopped motor winds down in .15 s)."""
import sys; from pathlib import Path; R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / 'tools')]
import json, numpy as np, export as X
tag, out, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
C = [f"{'RCOU' if i < 15 else 'RCO2' if i < 19 else 'RCO3'}.C{i}=m{i - 1}" for i in range(1, 33)] + ['CTUN.Alt=alt', 'BAT.Curr=cur']
o = X.export(tag, t0, t1, ch=C, src=tag); order = [int(x) for x in [l for l in open(R / f'runs/{tag}.txt') if l.startswith('ORDER')][0].split('[')[1].strip(' ]\n').split(',')]
o['order'] = order; o['kill'] = [[int(l.split()[1][1:]), float(l.split()[2])] for l in open(R / f'runs/{tag}.txt') if l.startswith('mark k')]
for i in range(32):
    p = np.array(o['ch'][f'm{i}']); w = np.where(p > 1010, 200 * np.sqrt(np.clip((p - 1000) / 1000, 0, 1)), 0); y = w.copy(); k = o['dt'] / .15
    for j in range(1, len(y)): y[j] = y[j - 1] + (w[j] - y[j - 1]) * k
    o['ch'][f'm{i}'] = [round(float(v), 1) for v in y]
(R / 'data' / f'{tag}.json').unlink(); json.dump(o, open(R / f'data/{out}.json', 'w'), separators=(',', ':'))
print(o['kill']); print([round(o['ch'][f'm{i}'][100]) for i in range(32)]); print([round(o['ch'][f'm{i}'][int((79 - t0) / .02)]) for i in range(32)] if t1 > 80 else '')
