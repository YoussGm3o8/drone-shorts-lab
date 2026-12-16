import json, numpy as np
def load_mav(path):
    R = [json.loads(l) for l in open(path)]
    out = {}
    for d in R: out.setdefault(d['mavpackettype'], []).append(d)
    return out
def series(M, ty, *fields):
    L = M.get(ty, [])
    t = np.array([d['_bt'] for d in L]); a = np.array([[d[f] for f in fields] for d in L]) if L else np.zeros((0, len(fields)))
    if len(t):
        t, idx = np.unique(t, return_index=True); a = a[idx]
    return t, a
def texts(M): return [(d['_bt'], d['text']) for d in M.get('STATUSTEXT', [])]
def offset_by_rise(pose_t, pose_z, M, thr=0.3):
    """sim_time - boot_time, from the moment height first rises thr above start."""
    i = np.argmax(pose_z > pose_z[0] + thr); ts = pose_t[i]
    t, a = series(M, 'LOCAL_POSITION_NED', 'z'); z = -a[:, 0]
    j = np.argmax(z > z[0] + thr); tb = t[j]
    return ts - tb
