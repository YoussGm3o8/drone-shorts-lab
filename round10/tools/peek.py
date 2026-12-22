"""quick look at a run: python tools/peek.py runs/<tag>/flight.BIN [step]"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'round9/lib9')); import logtrack as L, numpy as np
D = L.read(sys.argv[1]); st = float(sys.argv[2]) if len(sys.argv) > 2 else 2; T = L.track(D)
ev = [(t, m) for t, m in D.get('MSG', [])] + [(t, 'MODE %s' % m) for t, m in D['MODE']]
t0 = next((t for t, m in ev if 'MODE' in m and t > 5), T.t[0]); ev.sort()
for t in np.arange(T.t[0], T.t[-1], st):
    for a, m in [e for e in ev if t - st <= e[0] < t]: print('      %.2f %s' % (a, m))
    e = T.rot(t).as_euler('ZYX', degrees=True); p = T.pos(t); 
    if p[2] > .05: print('%.2f  N%.2f E%.2f U%.2f  yaw%.0f pitch%.0f roll%.0f' % (t, p[1], p[0], p[2], *e))
