"""Read a SITL dataflash log into render tracks. Position from SIM2 (PN/PE/PD from home, metres), attitude from SIM
(Q1..Q4, NED/FRD). Converted to Gazebo ENU world (x east, y north, z up) and FLU body, the frame round8's Track uses."""
import numpy as np
from scipy.spatial.transform import Rotation as Rot, Slerp
from pymavlink import mavutil

NED2ENU = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.0]])
FRD2FLU = np.diag([1.0, -1, -1])

class LogTrack:
    """Same interface as round8 render.Track: .t, .p, pos(t), rot(t), quat_wxyz(t)."""
    def __init__(self, t, p, r):
        _, i = np.unique(t, return_index=True)
        self.t, self.p, self.r = t[i], p[i], r[i]; self.sl = Slerp(self.t, self.r)
    def pos(self, t):
        t = np.clip(t, self.t[0], self.t[-1]); return np.array([np.interp(t, self.t, self.p[:, k]) for k in range(3)]).T
    def rot(self, t): return self.sl(np.clip(t, self.t[0], self.t[-1]))
    def quat_wxyz(self, t):
        q = np.atleast_2d(self.rot(t).as_quat()); return np.c_[q[:, 3], q[:, :3]]

def read(path, types=('SIM', 'SIM2', 'MSG', 'MODE', 'RCOU', 'RPM', 'CTUN', 'ATT', 'POS', 'GPS', 'ARSP', 'BAT', 'NTUN', 'XKF1'), extra=()):
    """-> dict type -> dict field -> np.array (with 't' in seconds since boot); MSG/MODE kept as lists.
    Cached next to the log as a pickle keyed by the message types (big logs take minutes to parse)."""
    import os, pickle, hashlib
    want = sorted(set(types) | set(extra)); ck = f"{path}.{hashlib.md5(','.join(want).encode()).hexdigest()[:8]}.pkl"
    if os.path.exists(ck) and os.path.getmtime(ck) > os.path.getmtime(path): return pickle.load(open(ck, 'rb'))
    res = _read(path, want); pickle.dump(res, open(ck, 'wb')); return res

def _read(path, want):
    m = mavutil.mavlink_connection(str(path)); want = set(want); out = {}
    while True:
        x = m.recv_match(type=list(want))
        if x is None: break
        ty = x.get_type(); d = x.to_dict(); d.pop('mavpackettype', None)
        out.setdefault(ty, []).append(d)
    res = {}
    for ty, rows in out.items():
        if ty in ('MSG', 'MODE'):
            res[ty] = [(r['TimeUS'] / 1e6, r.get('Message', r.get('Mode'))) for r in rows]
            if ty == 'MODE': res['MODEnum'] = [(r['TimeUS'] / 1e6, r['ModeNum']) for r in rows]
            continue
        keys = [k for k, v in rows[0].items() if isinstance(v, (int, float))]
        if 'I' in keys or 'Instance' in keys:      # multi-instance: keep instance 0
            ik = 'I' if 'I' in keys else 'Instance'; rows = [r for r in rows if r[ik] == 0]
        res[ty] = {k: np.array([r[k] for r in rows], float) for k in keys}
        res[ty]['t'] = res[ty]['TimeUS'] / 1e6
    return res

def track(L, t0=None):
    """vehicle track from read() output, ENU metres from home."""
    s2, s = L['SIM2'], L['SIM']
    p_ned = np.c_[s2['PN'], s2['PE'], s2['PD']]
    t = s2['t']; p = p_ned @ NED2ENU.T
    q = np.c_[s['Q2'], s['Q3'], s['Q4'], s['Q1']]
    r_ned = Rot.from_quat(q / np.linalg.norm(q, axis=1)[:, None])
    r = Rot.from_matrix(NED2ENU @ r_ned.as_matrix() @ FRD2FLU)
    tr_r = LogTrack(s['t'], np.zeros((len(s['t']), 3)), r)
    rr = tr_r.rot(np.clip(t, s['t'][0], s['t'][-1]))
    tt = t - (t0 or 0.0)
    return LogTrack(tt, p, rr)

def series(L, ty, field):
    return L[ty]['t'], L[ty][field]

def at(L, ty, field, t):
    tt, v = series(L, ty, field); return np.interp(t, tt, v)

def text_time(L, pat, after=0.0):
    for t, msg in L.get('MSG', []):
        if t >= after and pat in msg: return t
    return None
