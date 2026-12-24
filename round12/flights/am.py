"""Fly an ArduMorph vehicle in ArduMorph's own SITL plant and keep the true motion as a 50 Hz track for the renderer.
Run with ArduMorph's environment, ARDUMORPH_SITL_BIN set and PYTHONPATH on the ArduMorph checkout."""
import json, math, os, sys, tomllib
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]
AM = Path(os.environ.get('ARDUMORPH', str(R.parents[1] / 'ArduMorph'))); sys.path.insert(0, str(AM))
from ardumorph import sitl, logs, calibrate                     # noqa: E402
from ardumorph.physics import analyze                           # noqa: E402
from ardumorph.predict import predict                           # noqa: E402
from ardumorph.spec import parse_spec                           # noqa: E402
def spec(name): p = AM / f'examples/{name}.toml'; return tomllib.loads((p if p.exists() else Path(name)).read_text())
def mat(q): w, x, y, z = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])
A = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.]]); B = np.diag([1., -1, -1])
def quat(M):
    t = np.trace(M)
    if t > 0: s = math.sqrt(t + 1) * 2; q = [(M[2, 1]-M[1, 2])/s, (M[0, 2]-M[2, 0])/s, (M[1, 0]-M[0, 1])/s, s/4]
    else:
        i = int(np.argmax(np.diag(M))); j, k = (i+1) % 3, (i+2) % 3; s = math.sqrt(1 + M[i, i] - M[j, j] - M[k, k]) * 2; q = [0]*4; q[i] = s/4; q[j] = (M[j, i]+M[i, j])/s; q[k] = (M[k, i]+M[i, k])/s; q[3] = (M[k, j]-M[j, k])/s
    return q
class Rec:
    """Wraps the plant's step: every 20 ms of simulated time it stores position, attitude (of the hover frame), rotor speeds and wind."""
    def __init__(self, s):
        self.s, self.af, self.rows, self.marks, self.next = s, s.airframe, [], [], 0.0; f = self.af.step
        def step(pwm, dt):
            f(pwm, dt); a = self.af
            if a.time >= self.next: self.next = a.time + .02 - 1e-9; self.rows.append((a.time, *a.pos, *a.quat, *a.vel, *a.wind, self.power(pwm), *((*a.heli.servo, *a.heli.beta, a.heli.rotor) if a.heli is not None and hasattr(a.heli, 'beta') and len(a.heli.beta) == 4 else a.rotor if len(a.rotor) else [a.cruise_rotor])))
        self.af.step = step
    def power(self, pwm):
        'electrical power of the motors, W: duty times pack voltage times winding current'
        P = 0.
        if getattr(self.af, '_cruise_ch', None) is not None and hasattr(self.af, '_cruise_c'):
            c = self.af._cruise_c; u = min(max((float(pwm[self.af._cruise_ch]) - 1000) / 1000, 0), 1); return u * c[0] * max(0., (u*c[0] - self.af.cruise_rotor*c[1])*c[2]/c[1])
        for i, (volts, inv_kv, inv_rk, *_) in enumerate(self.af._motors):
            try: k = self.af._motor_ch[i] if self.af._has_actuators else i; u = min(max((float(pwm[k]) - 1000) / 1000, 0), 1); kv = 1/inv_kv; P += u*volts*max(0., (u*volts - self.af.rotor[i]*inv_kv)*inv_rk*kv)
            except Exception: pass
        return P
    @property
    def t(self): return self.af.time
    def mark(self, x): self.marks.append([round(self.t, 3), x]); print(f'{self.t:7.2f} {x}  alt {self.s.alt:.2f} v {np.linalg.norm(self.af.vel):.1f}', flush=True)
    def save(self, tag, t0=None, t1=None, extra=None):
        a = np.array(self.rows); t0 = a[0, 0] if t0 is None else max(t0, a[0, 0]); t1 = a[-1, 0] if t1 is None else min(t1, a[-1, 0]); tt = np.arange(t0, t1, .02); f = lambda i: np.interp(tt, a[:, 0], a[:, i])
        n, e, d = f(1), f(2), f(3); idx = np.clip(np.searchsorted(a[:, 0], tt), 0, len(a)-1); Q = []
        for i in idx:
            q = quat(A @ mat(a[i, 4:8]) @ B)
            if Q and sum(x*y for x, y in zip(q, Q[-1])) < 0: q = [-x for x in q]
            Q.append(q)
        r = lambda x, k: [round(float(v), k) for v in np.asarray(x).ravel()]; v = np.stack([f(i) for i in (8, 9, 10)], 1); w = np.stack([f(i) for i in (11, 12, 13)], 1)
        ch = {'gs': r(np.linalg.norm(v[:, :2], axis=1), 2), 'as': r(np.linalg.norm(v-w, axis=1), 2), 'vz': r(-v[:, 2], 2), 'wup': r(-w[:, 2], 2), 'P': r(f(14), 1)} | {f'm{i+1}': r(f(15+i), 5 if self.af.heli is not None else 0) for i in range(a.shape[1]-15)} | (extra(tt) if extra else {})
        o = dict(t0=float(t0), dt=.02, p=r(np.stack([e, n, -d], 1), 3), q=r(Q, 4), ch=ch, marks=[m for m in self.marks if t0-5 <= m[0] <= t1])
        (R/'data').mkdir(exist_ok=True); json.dump(o, open(R/f'data/{tag}.json', 'w'), separators=(',', ':')); print('saved', tag, round(t0, 1), round(t1, 1))
def touchdown(s, rec):
    """Descend in QHOVER / ALT_HOLD with the throttle stick until the plant is on the ground, then disarm."""
    s.rc[2] = 1300
    s.pump(until=lambda: s.alt < 5, timeout=200); s.rc[2] = 1380; s.pump(until=lambda: s.alt < .02, timeout=90); rec.mark('touchdown'); s.rc[2] = 1000; s.pump(3); s.arm(False); s.pump(1.5)

def wrap(a): return (a + math.pi) % (2*math.pi) - math.pi
class Pilot:
    """The person on the sticks in FBWB: steers at a point (north, east) and holds a height, on the RC channels only."""
    def __init__(self, s, bank=1.0): self.s, self.wp, self.h, self.bank, self.on = s, (0, 0), 20, bank, False; s.on_tick = self.tick
    def tick(self):
        if not self.on: return
        s = self.s; p, v = s.airframe.pos, s.airframe.vel; e = wrap(math.atan2(self.wp[1]-p[1], self.wp[0]-p[0]) - math.atan2(v[1], v[0])); s.rc[0] = int(1500 + 500*self.bank*max(-1, min(1, e*1.3))); s.rc[1] = int(1500 + max(-350, min(350, 45*(self.h + p[2]) + 60*v[2])))
    def to(self, n, e, h, r=14, timeout=60):
        self.wp, self.h, self.on = (n, e), h, True; self.s.pump(until=lambda: math.hypot(self.s.airframe.pos[0]-n, self.s.airframe.pos[1]-e) < r, timeout=timeout)
    def off(self): self.on = False; self.s.rc[0] = self.s.rc[1] = 1500
