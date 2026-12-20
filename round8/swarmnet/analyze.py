"""Load a mesh run: per drone positions (local metres from the leader's home), attitude, and formation error."""
import json, math, os, sys
import numpy as np
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'runs')
def load(var):
    d = os.path.join(R, f'mesh_{var}'); ev = json.load(open(d + '/events.json'))
    la0, lo0 = ev['base']; n = ev['NF'] + 1
    P = [[] for _ in range(n)]; A = [[] for _ in range(n)]; txt = []
    for line in open(d + '/log.jsonl'):
        m = json.loads(line); i = m['_d']; t = m['_t']
        if m['mavpackettype'] == 'GLOBAL_POSITION_INT':
            N = (m['lat'] * 1e-7 - la0) * 111320.0; E = (m['lon'] * 1e-7 - lo0) * 111320.0 * math.cos(math.radians(la0))
            P[i].append((t, E, N, m['relative_alt'] * 1e-3, m['vx'] / 100, m['vy'] / 100))
        elif m['mavpackettype'] == 'ATTITUDE':
            A[i].append((t, m['roll'], m['pitch'], m['yaw']))
        elif m['mavpackettype'] == 'STATUSTEXT':
            txt.append((t, i, m['text']))
    P = [np.array(sorted(p)) for p in P]; A = [np.array(sorted(a)) for a in A]
    return ev, P, A, txt
def at(arr, ts, cols):
    return np.stack([np.interp(ts, arr[:, 0], arr[:, c]) for c in cols], -1)
def errors(ev, P, ts):
    """horizontal distance of each follower from its slot (leader position + offset), metres. shape (len(ts), NF)"""
    L = at(P[0], ts, [1, 2]); out = []
    for k, (n, e) in enumerate(ev['offsets']):
        F = at(P[k + 1], ts, [1, 2]); out.append(np.hypot(*(F - (L + [e, n])).T))
    return np.array(out).T
if __name__ == '__main__':
    for var in sys.argv[1:]:
        ev, P, A, txt = load(var)
        print(var, 'samples', [len(p) for p in P][:4], 'alts at_alt', [round(float(at(p, [ev['at_alt']], [3])[0, 0]), 1) for p in P])
        t0 = ev['legs'][0][0]; ts = np.arange(t0, ev['stop'], 0.1)
        er = errors(ev, P, ts)
        print(' moving: median %.2f m  mean %.2f  p95 %.2f  max %.2f' % (np.median(er), er.mean(), np.percentile(er, 95), er.max()))
        th = np.arange(ev['at_alt'] + 12, t0, 0.1); eh = errors(ev, P, th)
        print(' hover before move: median %.2f m' % np.median(eh))
        ts2 = np.arange(ev['stop'] + 3, ev['end'], 0.1); print(' after stop median %.2f' % np.median(errors(ev, P, ts2)))
        acq = [x for x in txt if 'acquired' in x[2]]; print(' acquired', len(acq), 'first', acq[0][0] if acq else None)

def grid(var, dt=1 / 30):
    """common clock (run seconds): ENU positions (len(T), n, 3), wxyz quaternions (FLU body in ENU), ev, statustexts."""
    from scipy.spatial.transform import Rotation as Rot
    ev, P, A, txt = load(var); n = len(P)
    T = np.arange(max(p[0, 0] for p in P), min(p[-1, 0] for p in P), dt)
    X = np.stack([at(P[i], T, [1, 2, 3]) for i in range(n)], 1)
    TM = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.0]]); TB = np.diag([1, -1, -1.0])
    Q = np.zeros((len(T), n, 4))
    for i in range(n):
        a = A[i]; r_, p_, y_ = (np.interp(T, a[:, 0], np.unwrap(a[:, k])) for k in (1, 2, 3))
        q = Rot.from_matrix(TM @ Rot.from_euler('ZYX', np.c_[y_, p_, r_]).as_matrix() @ TB).as_quat(); Q[:, i] = np.c_[q[:, 3], q[:, :3]]
    return ev, T, X, Q, txt
def packets(var):
    """sniffed mesh packets: list of dicts with run time 't'."""
    d = os.path.join(R, f'mesh_{var}'); ev = json.load(open(d + '/events.json')); out = []
    p = d + '/mesh_packets.jsonl'
    if not os.path.exists(p): return out
    for l in open(p):
        r = json.loads(l); r['t'] = r['w'] - ev['t0_wall']; out.append(r)
    return out
