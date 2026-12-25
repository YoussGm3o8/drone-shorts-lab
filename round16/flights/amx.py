"""Rec plus tilt servo angles (deg, 0 = up, 90 = forward) and control surface angles (deg)."""
from am import *
class RecX(Rec):
    def __init__(self, s):
        super().__init__(s); self.ex = []; a = self.af; f = a.step; self.nx = 0.
        def step(pwm, dt):
            f(pwm, dt)
            if a.time >= self.nx:
                self.nx = a.time + .02 - 1e-9; T = [-math.degrees(x.angle) for _, x in a._bicopter_servos] + [math.degrees(x.angle) for _, x in a._tilt_servos]; S = []
                for it in a._surface_items:
                    for k in ('act', 'act_l', 'act_r'):
                        if k in it and it[k] is not None: S.append(math.degrees(it[k].angle))
                self.nt = len(T); self.ex.append((a.time, *T, *S))
        a.step = step
    def save(self, tag, **k):
        e = np.array(self.ex); r = lambda i, tt: [round(float(v), 2) for v in np.interp(tt, e[:, 0], e[:, i])]
        super().save(tag, extra=lambda tt: {(f't{i}' if i <= self.nt else f's{i-self.nt}'): r(i, tt) for i in range(1, e.shape[1])}, **k)
