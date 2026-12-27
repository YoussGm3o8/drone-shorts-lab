"""Flights on my own plane physics (sim/plane17.cpp) with ArduPlane on top. ph = P17('sport', s.rd, inst, m=2.8); ph.set(belt=1, bv=10)"""
import sys, json, socket, subprocess, time, numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / 'lib'))
from sim import *
COL = 't n e d qw qx qy qz vn ve vd p q r as alpha T thr g ail ele rud el er wheel belt beltx wn we wd cut dead held lift cl pw1 pw2 pw3 pw4 x'.split()
class P17:
    def __init__(s, kind, rd, inst=0, **kw):
        s.port = 9100 + inst; s.k = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.f = Path(rd) / 'phys.bin'
        s.p = subprocess.Popen([str(R / 'sim/plane17'), kind, str(inst), str(s.f)] + [f'{a}={b}' for a, b in kw.items()], stdout=open(Path(rd) / 'phys.log', 'w'), stderr=subprocess.STDOUT); time.sleep(.3); assert s.p.poll() is None, 'physics did not start'
    def set(s, **kw): s.k.sendto('\n'.join(f'{a} {b}' for a, b in kw.items()).encode(), ('127.0.0.1', s.port))
    def close(s): s.p.terminate(); s.p.wait(10)
def load(tag):
    a = np.fromfile(R / 'runs' / tag / 'phys.bin').reshape(-1, 40); return {c: a[:, i] for i, c in enumerate(COL)}
def eul(d):
    w, x, y, z = d['qw'], d['qx'], d['qy'], d['qz']; g = np.degrees
    return g(np.arctan2(2*(w*x+y*z), 1-2*(x*x+y*y))), g(np.arcsin(np.clip(2*(w*y-z*x), -1, 1))), g(np.arctan2(2*(w*z+x*y), 1-2*(y*y+z*z)))
def export(tag, out, t0, t1, ch=(), dt=.02, k={}):
    """true motion of a run -> data/<out>.json, the same shape as tools/export.py (east north up, body forward left up)"""
    D = load(tag); T = D['t']; t0 = max(t0, T[0]); t1 = min(t1, T[-1]); tt = np.arange(t0, t1, dt); it = lambda c: np.interp(tt, T, c); r = lambda x, n: [round(float(v), n) for v in np.asarray(x).ravel()]
    p = np.stack([it(D['e']), it(D['n']), -it(D['d'])], 1); q = np.stack([D['qw'], D['qx'], D['qy'], D['qz']], 1)
    s = np.ones(len(q)); s[1:] = np.where(np.sum(q[1:]*q[:-1], 1) < 0, -1, 1); q *= np.cumprod(s)[:, None]; q = np.stack([it(q[:, i]) for i in range(4)], 1); q /= np.linalg.norm(q, axis=1)[:, None]
    def m(A, B): w, x, y, z = A.T; W, X, Y, Z = B.T; return np.stack([w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W], 1)
    h = .5**.5; Q = m(m(np.array([[0, h, h, 0]]), q), np.array([[0, 1., 0, 0]]))[:, [1, 2, 3, 0]]
    o = dict(t0=float(t0), dt=dt, p=r(p, 4), q=r(Q, 5), ch={c: r(it(D[c])*k.get(c, 1), 4) for c in ch}, marks=[]); (R / 'data').mkdir(exist_ok=True); json.dump(o, open(R / 'data' / f'{out}.json', 'w'), separators=(',', ':')); print(out, round(t0, 2), round(t1, 2), len(tt)); return D
BASE = dict(LOG_DISARMED=0, LOG_BITMASK=65535, SCHED_LOOP_RATE=200, FS_LONG_ACTN=0, FS_SHORT_ACTN=3, THR_FAILSAFE=0, ARMING_SKIPCHK=-1, AIRSPEED_CRUISE=17, AIRSPEED_MIN=10, AIRSPEED_MAX=32, THR_MAX=100, TKOFF_THR_MAX=100, TKOFF_THR_SLEW=127, THR_SLEWRATE=0, SERVO3_FUNCTION=70, SERVO1_REVERSED=0, SERVO2_REVERSED=0, SERVO4_REVERSED=0,
    **{f'SERVO{i}_{a}': b for i in (1, 2, 4) for a, b in (('MIN', 1000), ('MAX', 2000), ('TRIM', 1500))}, SERVO3_MIN=1000, SERVO3_MAX=2000, KFF_RDDRMIX=.3, YAW2SRV_DAMP=0, YAW2SRV_SLIP=0, RUDD_DT_GAIN=0)
def fly(tag, kind, prm, body, scripts=(), inst=1, speedup=float(os.environ.get("SPEED", 6)), **kw):
    L = R/'flights/lua'; (R/'runs/lua').mkdir(parents=True, exist_ok=True); scr = []
    for x in scripts: o = R/'runs/lua'/f'{tag}_{x}'; o.write_text((L/'vec.lua').read_text()+(L/x).read_text()); scr.append(str(o))
    s = Sitl(tag, 'plane', 'JSON:127.0.0.1', [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, speedup=speedup, inst=inst, scripts=scr); ph = P17(kind, s.rd, inst, **kw)
    try:
        v = s.launch()
        if scripts: setp_all(v, dict(SCR_ENABLE=1, SCR_HEAP_SIZE=300000, SCR_VM_I_COUNT=200000))
        setp_all(v, {**BASE, **prm}); v = restart(s); assert v.ready(240), 'no ekf'; setp_all(v, {**BASE, **prm}); sleep(v, 2); body(v, ph, s)
    finally: s.finish(); ph.close(); print(open(s.rd / 'phys.log').read())
