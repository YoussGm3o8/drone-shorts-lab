"""runs/<tag>/phys.npy (my own physics, the true motion) -> data/<out>.json, same shape as tools/export.py makes from a flight log.
python tools/exphys.py <tag> <out> t0 t1 dt [name=col[*k] ...]   col counts from the start of a phys row; marks come from the flight log"""
import sys, json, numpy as np; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / 'lib10')); import logtrack as L
OFF = .064                      # physics clock minus autopilot clock, measured
def export(tag, out, t0, t1, dt, ch):
    a = np.load(R/'runs'/tag/'phys.npy'); T = a[:, 0]; t1 = min(t1, T[-1]); tt = np.arange(t0, t1, dt); it = lambda c: np.interp(tt, T, c)
    r = lambda x, k: [round(float(v), k) for v in np.asarray(x).ravel()]
    p = np.stack([it(a[:, 2]), it(a[:, 1]), -it(a[:, 3])], 1); q = a[:, 4:8].copy()
    for i in np.nonzero(np.sum(q[1:]*q[:-1], 1) < 0)[0]: q[i+1:] *= -1
    q = np.stack([it(q[:, k]) for k in range(4)], 1); q /= np.linalg.norm(q, axis=1)[:, None]
    # NED/FRD -> ENU/FLU: Q = s * q * d,  s = rotation (N,E,D)->(E,N,U), d = half turn about x
    def m(A, B): w, x, y, z = A.T; W, X, Y, Z = B.T; return np.stack([w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W], 1)
    h = .5**.5; Q = m(m(np.array([[0, h, h, 0]]), q), np.array([[0, 1., 0, 0]])); Q = Q[:, [1, 2, 3, 0]]
    D = L.read(str(R/'runs'/tag/'flight.BIN')); mk = sorted([(t+OFF, x) for t, x in D.get('MSG', [])]+[(t+OFF, f'MODE {x}') for t, x in D.get('MODE', [])])
    o = dict(t0=t0, dt=dt, p=r(p, 4), q=r(Q, 5), ch={}, marks=[[round(t, 3), x] for t, x in mk if t0-5 <= t <= t1+5])
    for c in ch:
        n, e = c.split('='); k = 1.
        if '*' in e: e, k = e.split('*')
        o['ch'][n] = r(it(a[:, int(e)])*float(k), 4)
    (R/'data').mkdir(exist_ok=True); json.dump(o, open(R/'data'/f'{out}.json', 'w'), separators=(',', ':')); print(out, t0, round(t1, 1), len(tt))
if __name__ == '__main__': A = sys.argv[1:]; export(A[0], A[1], float(A[2]), float(A[3]), float(A[4]), A[5:])
