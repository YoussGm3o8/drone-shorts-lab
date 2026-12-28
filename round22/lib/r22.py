"""Round 22 plants on top of quadp.Quad: a train behind the drone, a battery with no strap, a lot of tennis balls. NED, body forward right down."""
import math, random, numpy as np
from phys import G, qrot, qinv, cross
from quadp import Quad, cl

class Train(Quad):
    """ev: go=(id, metres behind the drone, speed m/s). The front of the train is a wall 2.8 m wide and 3.9 m high that moves north."""
    def __init__(s, **k): super().__init__(**k); s.x = -999.; s.vt = 0.; s.id = None; s.N = 0.; s.gap = 999.; s.hitn = 0
    def step(s, pwm, dt, t, ev):
        if s.hitn: pwm = [1000]*16                          # the blades don't survive the train
        super().step(pwm, dt, t, ev)
    def ext(s, t, dt, ev):
        g = ev.get('go')
        if g and g[0] != s.id: s.id = g[0]; s.x = s.B.p[0]-g[1]; s.vt = g[2]; s.hitn = 0
        s.x += s.vt*dt; s.gap = s.B.p[0]-.27-s.x; s.N = 0.
        if s.gap < 0 and s.gap > -3 and abs(s.B.p[1]) < 1.6 and -s.B.p[2] < 4.0:
            s.hitn = 1; f = [0., 0, 0]; M = [0., 0, 0]
            for r in ((-.27, -.2, .02), (-.27, .2, .02), (.27, -.2, .02), (.27, .2, .02), (0, 0, .12), (0, 0, -.06)):
                w = qrot(s.B.q, r); p = s.x-(s.B.p[0]+w[0])
                if p > 0:
                    vw = qrot(s.B.q, cross(s.B.w, r)); N = max(0, min(4000*min(p, .1)+30*(s.vt-s.B.v[0]-vw[0]), 900)); fr = .3*N; vy, vz = s.B.v[1]+vw[1], s.B.v[2]+vw[2]; h = math.hypot(vy, vz)+.3
                    F = (N, -fr*vy/h, -fr*vz/h); s.N += N; m = cross(r, qinv(s.B.q, F))
                    for k in range(3): f[k] += F[k]; M[k] += m[k]
            return f, M
        return (0, 0, 0), (0, 0, 0)
    def after(s, t, dt, ev):
        for i, x in enumerate((*s.B.p, *s.B.v, s.x, s.vt, s.gap, s.hitn, t, *s.B.q)): s.shm[i] = x
    def log(s): return (*s.rps, s.x, s.vt, s.gap, s.hitn)

class Strap(Quad):
    """The battery stands on the top plate with nothing but friction. st: 0 strapped, 1 loose on the plate, 2 off the plate and on its wires, 3 plug out.
    ev: loose=1. log: battery centre (earth), st, place on the plate (forward, right), wire pull, how far the plug has come out (mm)"""
    ZP, HB = .055, .021; PX, PY = .088, .045                # plate height above the centre, half height of the battery, edges of the plate
    MU, LW, KW, CW = .32, .17, 1100., 5.; PLUG = 11.         # friction, wire length, stiffness, damping; mm of travel until the plug is out
    def __init__(s, mb=.52, **k):
        super().__init__(**k); s.mb = mb; s.r = [0., 0.]; s.rv = [0., 0.]; s.st = 0; s.p = [0., 0, 0]; s.v = [0., 0, 0]; s.T = 0.; s.pl = 0.; s.cdb = .5*1.2*1.1*.0052; s.bq = (1, 0, 0, 0)
        s.feet = s.feet+[(x, y, -.01) for x in (.27, -.27) for y in (.27, -.27)]+[(.08, 0, -.05), (-.08, 0, -.05)]; s.vwrel = 0.
    ANCH = (.095, 0., -.03)                               # where the wires leave the frame
    def step(s, pwm, dt, t, ev):
        if s.st == 3: pwm = [1000]*16                       # no battery, no motors
        super().step(pwm, dt, t, ev)
    def ext(s, t, dt, ev):
        B = s.B; z = -(s.ZP+s.HB)
        if s.st == 0 and ev.get('loose'): s.st = 1
        if s.st in (0, 1):
            R = (s.r[0], s.r[1], z); w = qrot(B.q, R); s.p = [B.p[k]+w[k] for k in range(3)]; vw = qrot(B.q, cross(B.w, R)); vr = qrot(B.q, (s.rv[0], s.rv[1], 0)); s.v = [B.v[k]+vw[k]+vr[k] for k in range(3)]
            va = [s.v[k]-s.wind[k] for k in range(3)]; sp = math.sqrt(sum(x*x for x in va)); D = qinv(B.q, [-s.cdb*sp*x for x in va])
            # what the battery needs from the plate to keep up with it (body frame, B.a is acceleration minus gravity)
            wa = getattr(s, 'wa', (0, 0, 0)); w0 = getattr(s, 'w0', tuple(B.w)); s.wa = wa = tuple(wa[i]+((B.w[i]-w0[i])/dt-wa[i])*min(1, dt/.01) for i in range(3)); s.w0 = tuple(B.w)
            ac = [a+b for a, b in zip(cross(wa, R), cross(B.w, cross(B.w, R)))]; need = [s.mb*(B.a[k]+ac[k])-D[k] for k in range(3)]; N = max(0., -need[2])
            f = [0., 0.]
            if s.st == 1:
                h = math.hypot(*s.rv); n2 = math.hypot(need[0], need[1])
                if h < .004 and n2 < s.MU*1.12*N: s.rv = [0., 0.]; f = [need[0], need[1]]
                else:
                    if h < .004: f = [need[i]/n2*s.MU*N for i in (0, 1)]
                    else: f = [-s.rv[i]/h*s.MU*N for i in (0, 1)]
                    for i in (0, 1): s.rv[i] += (f[i]-need[i])/s.mb*dt; s.r[i] += s.rv[i]*dt
                if abs(s.r[0]) > s.PX or abs(s.r[1]) > s.PY or N <= 0 and False: s.st = 2; s.v = list(s.v); return (0, 0, 0), (0, 0, 0)
            else: f = [need[0], need[1]]
            Fb = (-f[0], -f[1], N)                          # what the battery does to the plate (down is +)
            return qrot(B.q, Fb), cross((s.r[0], s.r[1], -s.ZP), Fb)
        A = qrot(B.q, s.ANCH); a = [B.p[k]+A[k] for k in range(3)]; va = qrot(B.q, cross(B.w, s.ANCH)); d = [a[k]-s.p[k] for k in range(3)]; L = math.sqrt(sum(x*x for x in d))+1e-9; u = [x/L for x in d]
        vr = sum((B.v[k]+va[k]-s.v[k])*u[k] for k in range(3)); s.T = max(0., s.KW*(L-s.LW)+s.CW*vr) if s.st == 2 and L > s.LW else 0.
        if s.st == 2 and s.T > 6: s.pl += (min(s.T, 16)-6)*dt*ev.get('grip', 1.2)        # every yank pulls the plug out a little
        if s.st == 2 and s.pl > s.PLUG: s.st = 3
        w = [s.v[k]-s.wind[k] for k in range(3)]; sp = math.sqrt(sum(x*x for x in w)); f = [s.T*u[k]-s.cdb*sp*w[k] for k in range(3)]; f[2] += s.mb*G; mo = [0., 0, 0]; Fd = [-s.T*x for x in u]
        # battery against the belly and the arms: a flat box .30 x .10 x .06
        rb = qinv(B.q, [s.p[k]-B.p[k] for k in range(3)]); hx, hy, hz = .080, .048, .055; q = [hx-abs(rb[0]), hy-abs(rb[1]), hz-abs(rb[2])]
        if min(q) > 0:
            i = q.index(min(q)); n = [0., 0, 0]; n[i] = math.copysign(1, rb[i]); vb = qinv(B.q, [s.v[k]-B.v[k] for k in range(3)]); vn = vb[i]*n[i]; N = max(0, 2500*q[i]-12*vn); fb = [N*x for x in n]; fe = qrot(B.q, fb); mo = cross(rb, [-x for x in fb])
            for k in range(3): f[k] += fe[k]; Fd[k] -= fe[k]
        if s.p[2] > -.022: N = max(0, 6000*(s.p[2]+.022)+25*s.v[2]); h = math.hypot(s.v[0], s.v[1])+1e-6; q = min(.5*N, 20*s.mb*h)/h; f = [f[0]-q*s.v[0], f[1]-q*s.v[1], f[2]-N]
        for k in range(3): s.v[k] += f[k]/s.mb*dt; s.p[k] += s.v[k]*dt
        m2 = cross(s.ANCH, qinv(B.q, [-s.T*x for x in u])); return Fd, [m2[k]+mo[k] for k in range(3)]
    def after(s, t, dt, ev):
        for i, x in enumerate((*s.B.p, *s.B.v, *s.p, s.st, *s.r, s.T, s.pl, t, *s.B.q)): s.shm[i] = x
    def log(s): return (*s.rps, *s.p, s.st, *s.r, s.T, s.pl)

class Balls(Quad):
    """tennis balls in the air, on the ground and against the drone. ev: shots=(id, [(t0, n, e, up, vn, ve, vu), ...]) with t0 in seconds from now.
    shm: 16 drone numbers, then 6 per ball. The court is a cage of soft netting CAGE m from the middle."""
    SHM = 16+7*170; NB = 170; m_b, r_b, CD, CAGE = .058, .033, .55, 9.6; RP, HP = .27, .055
    def __init__(s, **k):
        super().__init__(**k); n = s.NB; s.X = np.zeros((n, 3)); s.V = np.zeros((n, 3)); s.live = np.zeros(n, int); s.t0 = np.full(n, 1e9); s.k = 0; s.id = None; s.hits = 0; s.near = np.full(n, 99.); s.last = np.full(n, -9.); s.cd = getattr(s, 'cd')
    def ext(s, t, dt, ev):
        o = ev.get('shots')
        if o and o[0] != s.id:
            s.id = o[0]
            for q in o[1]: j = s.k % s.NB; s.k += 1; s.t0[j] = t+q[0]; s.X[j] = (q[1], q[2], -q[3]); s.V[j] = (q[4], q[5], -q[6]); s.live[j] = 0
        s.live[(s.live == 0) & (s.t0 <= t)] = 1; L = np.where(s.live > 0)[0]; F = np.zeros(3); M = np.zeros(3)
        if len(L) == 0: return (0, 0, 0), (0, 0, 0)
        X, W = s.X[L], s.V[L]; p = np.array(s.B.p); v = np.array(s.B.v); T = sum(s.kT*r*r for r in s.rps); wind = np.zeros_like(X)
        # air from the rotors: a jet under the drone that turns into a wind along the ground
        d = X-p; rh = np.hypot(d[:, 0], d[:, 1])+1e-6; low = d[:, 2] > 0
        if T > .5:
            vj = math.sqrt(2*T/(1.225*4*math.pi*.127**2)); g = -p[2]; wz = vj*np.exp(-(rh/(.22+.10*np.maximum(d[:, 2], 0)))**2)/(1+.35*np.maximum(d[:, 2], 0)); gnd = (-X[:, 2] < .25) & low; wr = vj*1.0/(1+.35*g)*np.clip(rh/.3, 0, 1)*np.minimum(1, .45/rh)*gnd
            wind[:, 2] = wz*low*(~gnd); wind[:, 0] = wr*d[:, 0]/rh; wind[:, 1] = wr*d[:, 1]/rh
        a = W-wind; sp = np.linalg.norm(a, axis=1); f = -(.5*1.225*s.CD*math.pi*s.r_b**2)*sp[:, None]*a; f[:, 2] += s.m_b*G
        # ground and net
        pen = X[:, 2]+s.r_b; g = pen > 0
        if g.any():
            N = np.maximum(0, 9000*pen+np.where(W[:, 2] > 0, 4.5, 14.)*W[:, 2])*g; f[:, 2] -= N; h = np.hypot(W[:, 0], W[:, 1])+1e-6; mu = np.where(N > 5, .35, .07)[:, None]; f[:, :2] -= np.minimum(mu*N[:, None]/h[:, None], 60*s.m_b)*W[:, :2]
        for k in (0, 1):
            q = np.abs(X[:, k])-s.CAGE; n = q > 0; f[:, k] -= n*(np.sign(X[:, k])*30*q+2.0*W[:, k])
        # against the drone: a disc of radius RP and half height HP
        c = np.where((np.abs(d[:, 2]) < .45) & (rh < .45))[0]
        for j in c:
            rb = np.array(qinv(s.B.q, d[j])); hr = math.hypot(rb[0], rb[1]); e = np.array([rb[0]*min(1, s.RP/(hr+1e-9)), rb[1]*min(1, s.RP/(hr+1e-9)), cl(rb[2], -s.HP, s.HP)]); w = rb-e; D = np.linalg.norm(w)
            if D < s.r_b and D > 1e-6:
                n = w/D; vb = np.array(qinv(s.B.q, W[j]-v)); vn = float(vb@n); N = max(0, 9000*(s.r_b-D)-8*vn); fb = n*N; fe = np.array(qrot(s.B.q, fb)); f[j] += fe; F -= fe; M += np.array(cross(e, -fb))
                if t-s.last[L[j]] > .3 and s.live[L[j]] == 1: s.hits += 1
                s.last[L[j]] = t
        D = np.sqrt(np.maximum(rh-s.RP, 0)**2+np.maximum(np.abs(d[:, 2])-s.HP, 0)**2)-s.r_b; fl = s.live[L] == 1; s.near[L] = np.where(fl, np.minimum(s.near[L], D), s.near[L])
        W = W+f/s.m_b*dt; X = X+W*dt; s.X[L] = X; s.V[L] = W; s.live[L] = np.where((s.live[L] == 1) & (g | (np.abs(X[:, :2]).max(1) > s.CAGE)), 2, s.live[L])
        return tuple(F), tuple(M)
    def after(s, t, dt, ev):
        s.c = getattr(s, 'c', 0)+1
        if s.c % s.sub == 0:
            a = np.frombuffer(s.shm.get_obj()); a[:16] = (*s.B.p, *s.B.v, s.hits, t, *s.B.q, s.k, 0, 0, 0); a[16:16+6*s.NB] = np.hstack([s.X, s.V]).ravel(); a[16+6*s.NB:16+7*s.NB] = s.live
            if s.c % (s.sub*4) == 0: s.rec = getattr(s, 'rec', []); s.rec.append(np.concatenate([[t, s.hits], s.X.ravel(), s.live]).astype(np.float32))
    def log(s): return (*s.rps, s.hits)
    def fin(s, out): np.save(str(out).replace('phys.npy', 'balls.npy'), np.array(s.rec)); np.save(str(out).replace('phys.npy', 'near.npy'), s.near)
