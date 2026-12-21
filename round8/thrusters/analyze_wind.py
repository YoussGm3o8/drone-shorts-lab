"""Read runs/wind_<v>/flight.BIN: WRJ rows from split.lua plus true sim state (SIM2) and attitude.
python thrusters/analyze_wind.py tilt split -> prints lateral error stats and writes runs/wind_<v>/series.npz"""
import sys, numpy as np
from pathlib import Path
from pymavlink import mavutil
R = Path(__file__).resolve().parents[1] / 'runs'
def load(v):
    m = mavutil.mavlink_connection(str(R / f'wind_{v}' / 'flight.BIN'))
    W, S, A, O = [], [], [], []
    while True:
        x = m.recv_match(type=['WRJ', 'SIM2', 'ATT', 'RCOU'])
        if x is None: break
        t = x.TimeUS * 1e-6; ty = x.get_type()
        if ty == 'WRJ': W.append((t, x.T, x.Wnd, x.E, x.VE, x.Ac, x.Alp, x.F, x.Rl))
        elif ty == 'SIM2': S.append((t, x.PN, x.PE, x.PD, x.VN, x.VE))
        elif ty == 'ATT': A.append((t, x.DesRoll, x.Roll, x.Pitch, x.Yaw))
        elif ty == 'RCOU': O.append((t, x.C1, x.C9, x.C10, x.C11, x.C12))
    W, S, A, O = map(np.array, (W, S, A, O))
    t0, t1 = W[0, 0], W[-1, 0]
    def cut(X): return X[(X[:, 0] >= t0) & (X[:, 0] <= t1)]
    S, A, O = cut(S), cut(A), cut(O)
    e0 = np.interp(t0, S[:, 0], S[:, 2])   # truth east at start = target
    d = dict(W=W, S=S, A=A, O=O, t0=t0, e0=e0)
    np.savez(R / f'wind_{v}' / 'series.npz', **d)
    return d
for v in sys.argv[1:]:
    d = load(v); W, S = d['W'], d['S']
    tt = S[:, 0] - d['t0']; e = S[:, 2] - d['e0']
    m = tt > 8
    print(f'{v:14s} truth lateral err: rms {np.sqrt(np.mean(e[m]**2)):.3f} m  max {np.abs(e[m]).max():.3f} m  p95 {np.percentile(np.abs(e[m]),95):.3f}'
          f' | est rms {np.sqrt(np.mean(W[W[:,1]>8,3]**2)):.3f} | roll std {np.std(d["A"][:,2][d["A"][:,0]-d["t0"]>8]):.2f} deg | F max {np.abs(W[:,7]).max():.1f} N')
