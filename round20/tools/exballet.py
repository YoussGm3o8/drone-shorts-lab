"""runs/<tag>/NN/phys.npy (12 boats, own physics) -> data/<out>.json: x (east), y (north), yaw (0 = east, left positive), hit, push of the 4 thrusters, by routine time.
python tools/exballet.py <tag> <out> t0 t1 [dt]"""
import sys, json, numpy as np; from pathlib import Path; R = Path(__file__).resolve().parents[1]
tag, out, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); dt = float(sys.argv[5]) if len(sys.argv) > 5 else .04
D = sorted((R/'runs'/tag).glob('*/phys.npy')); tt = np.arange(t0, t1, dt); o = dict(t0=t0, dt=dt, n=len(D), boats=[])
P = []
for f in D:
    a = np.load(f); T = a[:, 30]; k = T > 0; a = a[k]; T = T[k]; it = lambda c: np.interp(tt, T, c); w, x, y, z = a[:, 4:8].T; yaw = np.unwrap(np.arctan2(2*(w*z+x*y), 1-2*(y*y+z*z)))
    r = lambda v, n=4: [round(float(q), n) for q in v]; hit = np.array([a[(T >= t-dt/2) & (T < t+dt/2), 31].max(initial=0) for t in tt])
    o['boats'].append(dict(x=r(it(a[:, 2])), y=r(it(a[:, 1])), a=r(np.pi/2-it(yaw)), hit=r(hit, 0), th=[r(it(a[:, 32+j]), 3) for j in range(4)])); P.append(np.stack([it(a[:, 1]), it(a[:, 2]), it(yaw)], 1))
json.dump(o, open(R/'data'/f'{out}.json', 'w'), separators=(',', ':')); P = np.array(P); print(out, len(D), 'boats', len(tt), 'steps, last', tt[-1])
g = np.linalg.norm(P[:, None, :, :2]-P[None, :, :, :2], axis=3)+9*np.eye(len(D))[:, :, None]; print('closest', g.min().round(3), 'hits N', [int(max(b['hit'])) for b in o['boats']])
if 'swan' in sys.argv or tag[:2] in ('bt', 'bw'):
    sys.path.insert(0, str(R/'flights')); import choreo as C; X = np.stack([C.at(min(max(t-2, 0), C.END)) for t in tt]).transpose(1, 0, 2)[:len(D)]
    for s in (1.9, 2.0, 2.1, 2.2, 2.3): X = np.stack([C.at(min(max(t-s, 0), C.END)) for t in tt]).transpose(1, 0, 2)[:len(D)]; e = np.linalg.norm(P[:, :, :2]-X[:, :, :2], axis=2); y = np.abs((P[:, :, 2]-X[:, :, 2]+np.pi) % (2*np.pi)-np.pi); print('shift', s, 'pos err mean', e.mean().round(3), 'max', e.max().round(3), 'yaw err max deg', np.degrees(y.max()).round(1))
