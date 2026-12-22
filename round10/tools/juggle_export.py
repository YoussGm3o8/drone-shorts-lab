"""runs/<tag>/juggle.json (NED rows from the live run: vehicle pose and the scripted ball) -> data/juggle.json (ENU track, 100 Hz)."""
import json, sys, numpy as np; from pathlib import Path; from scipy.spatial.transform import Rotation as Ro, Slerp
R = Path(__file__).resolve().parents[1]; d = json.load(open(R / 'runs' / sys.argv[1] / 'juggle.json')); r = np.array(d['rows'], float); _, i = np.unique(r[:, 0], return_index=True); r = r[i]; dt = .01; tt = np.arange(r[0, 0], r[-1, 0], dt)
C = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.]]); B = np.diag([1, -1, -1.]); M = np.einsum('ij,njk,kl->nil', C, Ro.from_euler('ZYX', r[:, [6, 5, 4]]).as_matrix(), B); q = Slerp(r[:, 0], Ro.from_matrix(M))(tt).as_quat()
f = lambda c: np.column_stack([np.interp(tt, r[:, 0], r[:, c + 1]), np.interp(tt, r[:, 0], r[:, c]), -np.interp(tt, r[:, 0], r[:, c + 2])]); L = lambda a, k: [round(float(x), k) for x in np.ravel(a)]
json.dump(dict(t0=float(tt[0]), dt=dt, p=L(f(1), 3), q=L(q, 4), ball=L(f(7), 3), ch={}, marks=[], hits=[round(x, 3) for x in d['hits']]), open(R / 'data/juggle.json', 'w'), separators=(',', ':')); h = np.diff(d['hits']); print(len(tt), h.min(), h.max(), f(7).min(0), f(7).max(0))
