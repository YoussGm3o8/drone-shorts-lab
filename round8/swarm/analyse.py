"""Read runs/swarm_<var>/log.jsonl into world-frame tracks and report tracking error and closest passes."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import show as S
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(var, dt=0.05, att=False):
    """world ENU positions (len(T), N, 3) on a common clock (seconds since show start); with att, also
    body attitudes as wxyz quaternions (FLU body in ENU world) from the ATTITUDE messages."""
    RD = os.path.join(ROOT, 'runs', f'swarm_{var}'); ev = json.load(open(RD + '/events.json'))
    pos = {}; ang = {}
    for l in open(RD + '/log.jsonl'):
        d = json.loads(l); ty = d['mavpackettype']
        if ty == 'LOCAL_POSITION_NED':
            pos.setdefault(d['_i'], []).append((d['_w'] - ev['show_start'], d['y'], d['x'], -d['z']))
        elif att and ty == 'ATTITUDE':
            ang.setdefault(d['_i'], []).append((d['_w'] - ev['show_start'], d['roll'], d['pitch'], d['yaw']))
    n = ev['n']; T = np.arange(0, max(p[-1][0] for p in pos.values()), dt)
    P = np.zeros((len(T), n, 3))
    for i in range(n):
        a = np.array(pos[i]); a = a[np.argsort(a[:, 0])]
        for k in range(3): P[:, i, k] = np.interp(T, a[:, 0], a[:, k + 1]) + S.HOME[i, k]
    if not att: return ev, T, P
    from scipy.spatial.transform import Rotation as Rot
    TM = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.0]]); TB = np.diag([1, -1, -1.0])   # NED->ENU world, FRD->FLU body
    Q = np.zeros((len(T), n, 4))
    for i in range(n):
        a = np.array(ang[i]); a = a[np.argsort(a[:, 0])]
        r_, p_, y_ = (np.interp(T, a[:, 0], np.unwrap(a[:, k])) for k in (1, 2, 3))
        Rn = Rot.from_euler('ZYX', np.c_[y_, p_, r_]).as_matrix()
        q = Rot.from_matrix(TM @ Rn @ TB).as_quat(); Q[:, i] = np.c_[q[:, 3], q[:, :3]]
    return ev, T, P, Q
def mind(P):
    D = np.linalg.norm(P[:, :, None] - P[:, None], axis=-1); iu = np.triu_indices(P.shape[1], 1)
    return D[:, iu[0], iu[1]]
if __name__ == '__main__':
    var = sys.argv[1]; ev, T, P = load(var); trig = ev['trigger'] - ev['show_start']
    pre = T < trig; G = np.array([S.show(t) for t in T[pre]])
    err = np.linalg.norm(P[pre] - G, axis=-1); print('show tracking err mean %.2f p95 %.2f max %.2f m' % (err.mean(), np.percentile(err, 95), err.max()))
    D = mind(P); air = P[..., 2] > 0.7
    both = air[:, :, None] & air[:, None]; iu = np.triu_indices(P.shape[1], 1); B = both[:, iu[0], iu[1]]
    Dm = np.where(B, D, np.inf)
    a = T >= trig
    print('closest pass before trigger %.2f m, after %.2f m' % (Dm[~a].min(), Dm[a].min()))
    pairs = (Dm[a] < 1.0).any(0).sum(); print('pairs closer than 1 m after trigger', pairs, ' under 2 m', (Dm[a] < 2.0).any(0).sum())
    print('duration logged %.1f s, trigger %.1f' % (T[-1], trig))
