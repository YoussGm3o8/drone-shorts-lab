"""A 249 g drone held in the air by a hand. The hand is OUR OWN model, ArduPilot's simulator has none.
The hand is a spring and a damper on where the drone is and on how it is tilted, gripping the body from underneath, with a limit on how hard it can push and twist.
It holds the spot where it took hold, tips the drone to an angle, keeps it there, then lets go. ev: grab=(id), tip=(id, degrees, seconds, axis 'r' or 'p', metres sideways, metres down), go=(id)"""
import math
from quadp import Quad, G, cl, cross, qrot, qinv
from phys import qmul, qeul
class Held(Quad):
    KP, KR = 500., 2.5                 # N per metre, Nm per radian: a firm wrist and fingers
    FMAX, MMAX = 25., 1.2             # N, Nm: far under what a grown person can do, over what this drone can
    def __init__(s, **k):
        super().__init__(m=.249, I=(.00045, .00055, .00085), arm=.107, D=.119, tw=(.249+.300)/.249, tau=.035, cd=(.015, .0057), foot=.045, sub=4, **k)
        r = .165*math.sqrt(.5); s.feet = [(x, y, s.foot) for x in (.07, -.07) for y in (.07, -.07)]+[(x, y, -.012) for x in (r, -r) for y in (r, -r)]+[(0, 0, -.035)]
        s.CP = 2*.8*math.sqrt(s.KP*s.m); s.CR = 2*.8*math.sqrt(s.KR*.0005)
        s.on = 0; s.gid = s.tid = s.lid = None; s.F = (0, 0, 0); s.M = (0, 0, 0); s.a0 = s.a1 = s.a = 0.; s.t0 = 0.; s.td = 1.; s.ax = 'r'; s.d0 = s.d1 = s.d = (0., 0.)
    def ext(s, t, dt, ev):
        B = s.B; g = ev.get('grab')
        if g is not None and g != s.gid: s.gid = g; s.on = 1; s.p0 = list(B.p); s.q0 = B.q; s.a = s.a0 = s.a1 = 0.; s.d = s.d0 = s.d1 = (0., 0.)
        h = ev.get('tip')
        if h and h[0] != s.tid: s.tid = h[0]; s.a0 = s.a; s.a1 = h[1]; s.td = max(h[2], .02); s.ax = h[3]; s.t0 = t; s.d0 = s.d; s.d1 = (h[4], h[5])
        l = ev.get('go')
        if l is not None and l != s.lid: s.lid = l; s.on = 0
        if not s.on: s.F = s.M = (0, 0, 0); return s.F, s.M
        x = cl((t-s.t0)/s.td, 0, 1); x = x*x*(3-2*x); s.a = s.a0+(s.a1-s.a0)*x; s.d = tuple(s.d0[k]+(s.d1[k]-s.d0[k])*x for k in (0, 1)); r = math.radians(s.a)
        side = qrot(s.q0, (0, 1, 0) if s.ax == 'r' else (1, 0, 0)); tg = [s.p0[0]+side[0]*s.d[0], s.p0[1]+side[1]*s.d[0], s.p0[2]+s.d[1]]
        F = [s.KP*(tg[k]-B.p[k])-s.CP*B.v[k] for k in range(3)]; n = math.sqrt(sum(f*f for f in F)); c = min(1, s.FMAX/(n+1e-9)); s.F = tuple(f*c for f in F)
        qt = qmul(s.q0, (math.cos(r/2), math.sin(r/2), 0, 0) if s.ax == 'r' else (math.cos(r/2), 0, math.sin(r/2), 0))
        q = B.q; e = qmul((q[0], -q[1], -q[2], -q[3]), qt); sg = 2 if e[0] >= 0 else -2
        M = [s.KR*sg*e[k+1]-s.CR*B.w[k] for k in range(3)]; n = math.sqrt(sum(f*f for f in M)); c = min(1, s.MMAX/(n+1e-9)); s.M = tuple(f*c for f in M)
        return s.F, s.M
    def after(s, t, dt, ev):
        for i, x in enumerate((*s.B.p, *s.B.v, t, *s.B.q, *s.F, *s.M, s.on)): s.shm[i] = x
    def log(s): return (*s.rps, *[s.kT*r*r for r in s.rps], s.on, s.a, *s.F, *s.M)   # 30..33 rps, 34..37 N, 38 held, 39 hand angle, 40..42 N earth, 43..45 Nm body
