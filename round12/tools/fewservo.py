"""adds the servo outputs (us, from the flight log) of the fewest motors flights to their tracks"""
import json, numpy as np, sys; from pathlib import Path; from pymavlink import DFReader
R = Path(__file__).resolve().parents[1]
for n, ch in (('tricopter', {7: 'yaw'}), ('bicopter', {4: 'tl', 3: 'tr'}), ('single', {1: 'v1', 2: 'v2', 3: 'v3', 4: 'v4'})):
    m = DFReader.DFReader_binary(str(R / f'runs/few_{n}/logs/00000001.BIN')); O = []; md = []
    while (x := m.recv_match(type=['RCOU', 'MODE'])) is not None:
        if x.get_type() == 'MODE': md.append((round(x.TimeUS / 1e6, 2), x.Mode))
        else: O.append([x.TimeUS / 1e6] + [getattr(x, f'C{i}') for i in range(1, 9)])
    O = np.array(O); f = R / f'data/few_{n}.json'; d = json.load(open(f)); t = d['t0'] + d['dt'] * np.arange(len(d['ch']['m1'])); print(n, md, [k for k in d['marks'] if k[1] in ('go', 'stick')])
    for i, k in ch.items(): d['ch'][k] = [round(float(v), 1) for v in np.interp(t, O[:, 0], O[:, i])]
    json.dump(d, open(f, 'w'), separators=(',', ':'))
