"""Every kick of AutoTune with the moment the drone rolled or pitched fastest -> data/autotune_kicks.json: [time, axis (0 roll, 1 pitch), step, P, D, peak rate]"""
import json, sys; from pathlib import Path; from pymavlink import mavutil
R = Path(__file__).resolve().parents[1]; T = json.loads((R / 'data/autotune.json').read_text()); m = mavutil.mavlink_connection(str(R / 'runs/autotune/flight.BIN')); K = []
while (x := m.recv_match(type=['ATUN'])) is not None:
    t = x.TimeUS / 1e6; c = T['ch'][('r', 'p')[x.Axis]]; a = [i for i in range(int((t - .4 - T['t0']) / T['dt']), int((t + .02 - T['t0']) / T['dt']))]
    i = max(a, key=lambda i: abs(c[i])); K.append([round(T['t0'] + i * T['dt'], 3), x.Axis, x.TuneStep, round(x.RP, 4), round(x.RD, 5), round(abs(c[i]))]); K[-1] += [round(x.Targ)] if '-v' in sys.argv else []
if '-v' in sys.argv: old = json.loads((R / 'data/autotune_kicks.json').read_text()); print(len(K), max(abs(a[0] - b[0]) for a, b in zip(K, old)), [k[1:] for k in K[::12]], K[72])
else: (R / 'data/autotune_kicks.json').write_text(json.dumps(K))
