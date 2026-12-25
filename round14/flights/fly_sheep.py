"""A drone herds 40 sheep into a pen. The flock (flock.py) runs beside SITL and only sees the drone's real position; the drone only gets GUIDED position targets. -> runs/sheep/flight.BIN, runs/sheep/flock.json"""
import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib')); sys.path.insert(0, os.path.dirname(__file__))
from sim import *; import numpy as np; from flock import Flock, Dog
s, v = copter('sheep', dict(WP_SPD=9, WP_ACC=4, WP_JERK=6, WP_SPD_UP=4, WP_SPD_DN=3, PSC_NE_JERK=8), inst=7)
F = Flock(seed=int(sys.argv[1]) if len(sys.argv) > 1 else 4); G = Dog(); out = dict(t=[], p=[], h=[], s=[], ev=[])
try:
    up(v, 10); v.goto_ned(-14, 0, -10, 0); sleep(v, 7); mark(v, 'start'); t = now(v); tl = t; k = 0; yaw = 0; done = 0; n39 = 0
    while True:
        v.pump(.03); q = now(v)
        while t < q - .05:
            y = v.ned(); F.step(.05, np.array([y[0], y[1]]), -y[2]); t += .05; k += 1
            if k % 2 == 0: out['t'].append(round(t, 3)); out['p'].append([round(float(z), 3) for z in F.p.ravel()]); out['h'].append([round(float(z), 3) for z in F.h]); out['s'].append([round(float(z), 2) for z in F.s])
        n = int((~F.inpen()).sum())
        if n == 1 and not n39: n39 = q; mark(v, 'one left')
        T = G.target(F, np.array(v.ned()[:2]))
        if T is None:
            if not done: done = q; mark(v, 'all in')
            if q - done > 14: break
            v.goto_ned(52, 0, -4, 0)
            continue
        y = v.ned(); far = math.hypot(T[0] - y[0], T[1] - y[1]); alt = 10.5 if far > 9 else 2.6; o = ~F.inpen(); g = F.p[o].mean(0); yw = math.atan2(g[1] - y[1], g[0] - y[0]); yaw += max(-.12, min(.12, (yw - yaw + math.pi) % (2 * math.pi) - math.pi))
        v.goto_ned(float(T[0]), float(T[1]), -alt, yaw)
        if q - tl > 10: tl = q; print(round(q), G.st, n, [round(z, 1) for z in y[:3]], F.p[0].round(1), flush=True)
        if out['t'] and q - out['t'][0] > 330: print('gave up'); break
finally: s.finish(); json.dump(out, open(s.rd / 'flock.json', 'w'))
