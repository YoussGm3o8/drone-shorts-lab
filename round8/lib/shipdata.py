"""Load a fly_ship.py run (ArduPlane SITL quadplane + SIM_SHIP + plane_ship_landing.lua) into render-frame tracks.
World frame ENU metres, origin = SITL home (the ship's start). z = height above the deck (deck is at 0)."""
import json, math
import numpy as np
from scipy.spatial.transform import Rotation as Rot, Slerp
import sim
LAT0, LON0 = 37.625620, -122.332354
KX = 111320.0 * math.cos(math.radians(LAT0)); KY = 111320.0
NED2ENU = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.0]]); FRD2FLU = np.diag([1, -1, -1.0])

class Run:
    def __init__(self, name):
        rd = sim.W / 'runs' / name
        L = [json.loads(l) for l in open(rd / 'log.jsonl')]
        self.ev = json.load(open(rd / 'events.json'))
        self.texts = self.ev['texts']
        def arr(ty, src, f):
            def tt(d): return d['time_boot_ms'] / 1000.0 if 'time_boot_ms' in d else (d['time_usec'] / 1e6 if 'time_usec' in d else d['_bt'])
            rows = [(tt(d), *f(d)) for d in L if d['mavpackettype'] == ty and d['_src'] == src]
            a = np.array(rows, float); _, i = np.unique(a[:, 0], return_index=True); return a[i]
        g = arr('GLOBAL_POSITION_INT', 1, lambda d: (d['lon'] * 1e-7, d['lat'] * 1e-7, d['relative_alt'] / 1000.0, d['vx'] / 100, d['vy'] / 100, d['vz'] / 100))
        g = g[g[:, 1] != 0]
        self.vt = g[:, 0]; self.vp = np.c_[(g[:, 1] - LON0) * KX, (g[:, 2] - LAT0) * KY, g[:, 3]]; self.vv = np.c_[g[:, 5], g[:, 4], -g[:, 6]]
        a = arr('ATTITUDE', 1, lambda d: (d['roll'], d['pitch'], d['yaw']))
        self.at = a[:, 0]
        Rn = Rot.from_euler('ZYX', a[:, [3, 2, 1]])
        M = Rot.from_matrix(NED2ENU); F = Rot.from_matrix(FRD2FLU)
        self.ar = M * Rn * F
        self.sl = Slerp(self.at, self.ar)
        s = arr('GLOBAL_POSITION_INT', 17, lambda d: (d['lon'] * 1e-7, d['lat'] * 1e-7, d['hdg'] / 100.0, d['vx'] / 100, d['vy'] / 100))
        self.st = s[:, 0]; self.sp = np.c_[(s[:, 1] - LON0) * KX, (s[:, 2] - LAT0) * KY]
        self.shdg = np.degrees(np.unwrap(np.radians(s[:, 3])))      # compass heading, deg
        self.sv = np.c_[s[:, 5], s[:, 4]]
        sv = arr('SERVO_OUTPUT_RAW', 1, lambda d: tuple(d[f'servo{k}_raw'] for k in range(1, 9)))
        self.svt = sv[:, 0]; self.sv_ = sv[:, 1:]
        hb = arr('HEARTBEAT', 1, lambda d: (d['custom_mode'], d['base_mode']))
        self.ht = hb[:, 0]; self.hmode = hb[:, 1]; self.harmed = (hb[:, 2].astype(int) & 128) > 0
        rc = arr('RC_CHANNELS', 1, lambda d: (d['chan3_raw'],))
        self.rct = rc[:, 0]; self.rc3 = rc[:, 1]

    def text_t(self, s, after=0.0):
        for t, x in self.texts:
            if s in x and t >= after: return t
        return None
    # interpolation
    def pos(self, t):
        t = np.clip(t, self.vt[0], self.vt[-1]); return np.c_[[np.interp(t, self.vt, self.vp[:, i]) for i in range(3)]].T
    def vel(self, t):
        t = np.clip(t, self.vt[0], self.vt[-1]); return np.c_[[np.interp(t, self.vt, self.vv[:, i]) for i in range(3)]].T
    def rot(self, t): return self.sl(np.clip(t, self.at[0], self.at[-1]))
    def ship_pos(self, t):
        t = np.clip(t, self.st[0], self.st[-1]); return np.c_[np.interp(t, self.st, self.sp[:, 0]), np.interp(t, self.st, self.sp[:, 1])]
    def ship_hdg(self, t): return np.interp(np.clip(t, self.st[0], self.st[-1]), self.st, self.shdg)
    def ship_yaw(self, t):
        """ENU yaw (rad, from +x/East, CCW) of the ship's bow."""
        return np.radians(90.0 - self.ship_hdg(t))
    def ship_rot(self, t): return Rot.from_euler('z', np.atleast_1d(self.ship_yaw(t))[:, None])
    def servo(self, t, k):  # k = 1..8
        return np.interp(np.clip(t, self.svt[0], self.svt[-1]), self.svt, self.sv_[:, k - 1])
    def armed(self, t): return self.harmed[np.clip(np.searchsorted(self.ht, t) - 1, 0, len(self.ht) - 1)]
    def mode(self, t): return self.hmode[np.clip(np.searchsorted(self.ht, t) - 1, 0, len(self.ht) - 1)]
    def thr(self, t): return np.interp(t, self.rct, self.rc3)
    def in_ship(self, t, p=None):
        """vehicle position in the ship frame: x forward (bow), y left, z up."""
        p = self.pos(t) if p is None else p; s = self.ship_pos(t); y = self.ship_yaw(t)
        d = p[:, :2] - s; c, sn = np.cos(y), np.sin(y)
        return np.c_[d[:, 0] * c + d[:, 1] * sn, -d[:, 0] * sn + d[:, 1] * c, p[:, 2]]
