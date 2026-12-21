"""Pull what the short needs out of runs/aero_<tag>/flight.BIN into series.npz + tricks.json:
true pose (SIM2 position 50 Hz, SIM attitude 25 Hz), the script's own target and measured pose (POST, POSM),
its path error (AERT Perr), servo outputs (RCOU), airspeed (CTUN) and the trick names it printed."""
import sys, json
from pathlib import Path
import numpy as np
from pymavlink import mavutil
RD = Path(__file__).resolve().parent.parent / 'runs' / f"aero_{sys.argv[1] if len(sys.argv) > 1 else 'airshow'}"
m = mavutil.mavlink_connection(str(RD / 'flight.BIN'))
want = ['SIM', 'SIM2', 'POST', 'POSM', 'AERT', 'RCOU', 'CTUN', 'MSG']
D = {k: [] for k in want}
while True:
    x = m.recv_match(type=want)
    if x is None: break
    t = x.TimeUS / 1e6; k = x.get_type()
    if k == 'SIM': D[k].append((t, x.Q1, x.Q2, x.Q3, x.Q4))
    elif k == 'SIM2': D[k].append((t, x.PN, x.PE, x.PD, x.VN, x.VE, x.VD))
    elif k in ('POST', 'POSM'): D[k].append((t, x.px, x.py, x.pz, x.q1, x.q2, x.q3, x.q4))
    elif k == 'AERT': D[k].append((t, x.Perr, x.Aerr, x.Rofs, x.Yff))
    elif k == 'RCOU': D[k].append((t, x.C1, x.C2, x.C3, x.C4))
    elif k == 'CTUN': D[k].append((t, x.As, x.ThO))
    elif k == 'MSG': D[k].append((t, x.Message))
msgs = D.pop('MSG')
A = {k: np.array(v, float) for k, v in D.items()}
np.savez(RD / 'series.npz', **A)
start = [t for t, s in msgs if 'started' in s][0]; end = [t for t, s in msgs if 'Finishing' in s or 'bort' in s][0]
names = [(t, s) for t, s in msgs if start <= t <= end and 'started' not in s]
tr = []
for (t, s), nx in zip(names, names[1:] + [(end + 0.01, '')]):
    if s.startswith('Finishing') or 'bort' in s: continue
    msk = (A['AERT'][:, 0] >= t) & (A['AERT'][:, 0] < nx[0])
    pe = A['AERT'][msk, 1]
    tr.append(dict(name=s, t0=t, t1=nx[0], perr_mean=float(pe.mean()), perr_max=float(pe.max())))
pe = A['AERT'][(A['AERT'][:, 0] >= start) & (A['AERT'][:, 0] <= end), 1]
out = dict(start=start, end=end, tricks=tr, perr_mean=float(pe.mean()), perr_max=float(pe.max()), perr_p95=float(np.percentile(pe, 95)),
           msgs=[(t, s) for t, s in msgs if t > start - 5])
json.dump(out, open(RD / 'tricks.json', 'w'), indent=1)
for x in tr: print(f"{x['name']:24s} {x['t0']:7.1f} {x['t1'] - x['t0']:5.1f}s  err {x['perr_mean']:4.1f} m  max {x['perr_max']:4.1f} m")
print('whole show: mean %.2f m, 95%% %.2f m, max %.2f m' % (out['perr_mean'], out['perr_p95'], out['perr_max']))
