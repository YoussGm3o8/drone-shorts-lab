"""A multicopter with real rotors for SITL's JSON link, plus the thing each short does to it. NED, body forward right down.
Rotor thrust = kT rps^2, rotors speed up and slow down with a lag, so the motor speed in the log is the speed you would hear."""
import math, random
from phys import Body, G, qrot, qinv, cross
cl = lambda x, a, b: a if x < a else b if x > b else x
class Quad:
    """arms: [(forward, right, spin)] spin +1 = counter clockwise seen from above. frame quad X in ArduPilot's motor order."""
    def __init__(s, m=1.5, I=(.016, .016, .028), arm=.25, D=.254, tw=3.0, tau=.045, cd=(.12, .035), n=4, yaw=0., p=(0, 0, 0), foot=.14, sub=4, seed=1):
        s.B = Body(m, I, (p[0], p[1], p[2]-foot), yaw); s.m = m; s.n = n; s.sub = sub; a = arm*math.sqrt(.5); s.foot = foot; s.tau = tau; s.cd = cd; s.rnd = random.Random(seed)
        if n == 4: s.arms = [(a, a, 1), (-a, -a, 1), (a, -a, -1), (-a, a, -1)]
        else: s.arms = [(arm*math.cos(math.radians(360/n*(i+.5))), arm*math.sin(math.radians(360/n*(i+.5))), 1 if i % 2 == 0 else -1) for i in range(n)]
        s.kT = .11*1.225*D**4; s.kQ = s.kT*D*.055; s.rmax = math.sqrt(tw*m*G/n/s.kT); s.rps = [0.]*n; s.feet = [(x, y, foot) for x in (.14, -.14) for y in (.14, -.14)]; s.hit = 0.; s.wind = (0, 0, 0); s.mu = .7
    SMIN, SMAX, E = .1, .95, .65
    def surf(s, n, e, d, t):
        """height of the ground (down), its speed (down)"""
        return 0., 0.
    def ext(s, t, dt, ev): return (0, 0, 0), (0, 0, 0)       # force in earth frame, moment in body frame
    def after(s, t, dt, ev): pass
    def log(s): return tuple(s.rps)
    def step(s, pwm, dt, t, ev):
        B = s.B; F = 0.; M = [0., 0., 0.]
        for i, (x, y, c) in enumerate(s.arms):
            a = (pwm[i]-1000)/1000; u = cl((a-s.SMIN)/(s.SMAX-s.SMIN), 0, 1); th = (1-s.E)*u+s.E*u*u; tg = s.rmax*math.sqrt(th) if a > .02 else 0
            if a > .02: tg = max(tg, .12*s.rmax)
            r = s.rps[i] = s.rps[i]+(tg-s.rps[i])*min(1, dt/s.tau); T = s.kT*r*r; F += T; M[0] -= y*T; M[1] += x*T; M[2] += c*s.kQ*r*r
        va = [B.v[k]-s.wind[k] for k in range(3)]; vb = qinv(B.q, va); sp = math.sqrt(sum(x*x for x in vb)); f = [0., 0., -F]
        for k in range(3): f[k] -= (s.cd[0]*vb[k]+s.cd[1]*sp*vb[k])*(1 if k < 2 else 1.3); M[k] -= (.004+.002*abs(B.w[k]))*B.w[k]
        fe, me = s.ext(t, dt, ev); fb = qinv(B.q, fe); s.hit = 0.
        for k in range(3): f[k] += fb[k]; M[k] += me[k]
        kz = s.m*G*4/.02/4; cz = 2*.5*math.sqrt(kz*s.m/4)
        for ft in s.feet:
            w = qrot(B.q, ft); p = [B.p[k]+w[k] for k in range(3)]; g, gv = s.surf(p[0], p[1], p[2], t)
            if g is None: continue
            pen = p[2]-g
            if pen > 0:
                vw = qrot(B.q, cross(B.w, ft)); v = [B.v[k]+vw[k] for k in range(3)]; N = max(0, kz*pen+cz*(v[2]-gv)); h = math.hypot(v[0], v[1]); q = min(s.mu*N, 40*s.m*h)/(h+1e-6)
                fe = (-q*v[0], -q*v[1], -N); fb = qinv(B.q, fe); mo = cross(ft, fb); s.hit += N
                for k in range(3): f[k] += fb[k]; M[k] += mo[k]
        B.step(f, M, dt); s.after(t, dt, ev)
def perp(a, u): d = sum(x*y for x, y in zip(a, u)); return [x-d*y for x, y in zip(a, u)]

class Pole(Quad):
    """a stick standing on the drone's back, free to fall. ev: stick=(length, mass), let=1, kick=(n, e)"""
    H = .13                                                # the plate it stands on, above the middle of the drone
    def __init__(s, **k):
        super().__init__(**k); s.L = 1.5; s.mp = .3; s.u = [0, 0, -1.]; s.ud = [0., 0., 0.]; s.st = 0; s.id = None; s.pc = [0., 0, 0]; s.pv = [0., 0, 0]; s.tk = -9; s.F = (0, 0, 0)
    def base(s): w = qrot(s.B.q, (0, 0, -s.H)); return [s.B.p[k]+w[k] for k in range(3)]
    def ext(s, t, dt, ev):
        if 'stick' in ev and ev['stick'] != s.id: s.id = ev['stick']; _, s.L, s.mp = s.id; s.st = 1; s.u = [0, 0, -1.]; s.ud = [0., 0, 0]; ev['let'] = 0
        if s.st == 1 and ev.get('let'):
            s.st = 2; a = s.rnd.uniform(0, 6.28); k = .006; s.u = [k*math.cos(a), k*math.sin(a), -1.]
        l = s.L/2; J = s.mp*s.L**2/3; r = (0, 0, -s.H)
        w = qrot(s.B.q, r); wd = getattr(s, 'wo', w); s.wo = w; ap = qrot(s.B.q, s.B.a); ap = [ap[0], ap[1], ap[2]+G]     # pivot, close enough to the middle
        if s.st == 1: s.u = [0, 0, -1.]; Fp = [s.mp*(ap[0]*0), 0, s.mp*(ap[2]-G)]; s.F = Fp
        elif s.st == 2:
            q = perp([ap[0], ap[1], ap[2]-G], s.u); w2 = sum(x*x for x in s.ud); dd = [-s.mp*l/J*q[k]-w2*s.u[k] for k in range(3)]
            kk = ev.get('kick')
            if kk and kk[0] != s.tk: s.tk = kk[0]; s.ud = [s.ud[0]+kk[1]/s.L, s.ud[1]+kk[2]/s.L, s.ud[2]]
            for k in range(3): s.ud[k] += dd[k]*dt; s.u[k] += s.ud[k]*dt
            n = math.sqrt(sum(x*x for x in s.u)); s.u = [x/n for x in s.u]; d = sum(a*b for a, b in zip(s.ud, s.u)); s.ud = [s.ud[k]-d*s.u[k] for k in range(3)]
            Fp = [s.mp*(ap[0]+l*dd[0]), s.mp*(ap[1]+l*dd[1]), s.mp*(ap[2]+l*dd[2]-G)]; s.F = Fp; b = s.base(); s.pc = [b[k]+l*s.u[k] for k in range(3)]; s.pv = [s.B.v[k]+l*s.ud[k] for k in range(3)]
            if -s.u[2] < math.cos(math.radians(38)): s.st = 3
        else:
            if s.st == 3:                                   # it fell off: a free stick that bounces on the ground
                Fs = [0, 0, s.mp*G]; tq = [0, 0, 0]
                for e in (-1, 1):
                    p = [s.pc[k]+e*l*s.u[k] for k in range(3)]; v = [s.pv[k]+e*l*s.ud[k] for k in range(3)]
                    if p[2] > -.012:
                        N = max(0, 900*s.mp*(p[2]+.012)*4+14*s.mp*v[2]); h = math.hypot(v[0], v[1])+1e-6; q = min(.5*N, 12*s.mp*h)/h; f = [-q*v[0], -q*v[1], -N]
                        for k in range(3): Fs[k] += f[k]
                        g = perp(f, s.u); tq = [tq[k]+e*l*g[k] for k in range(3)]
                Jc = s.mp*s.L**2/12; w2 = sum(x*x for x in s.ud)
                for k in range(3): s.pv[k] += Fs[k]/s.mp*dt; s.pc[k] += s.pv[k]*dt; s.ud[k] += (tq[k]/Jc-w2*s.u[k])*dt; s.u[k] += s.ud[k]*dt
                n = math.sqrt(sum(x*x for x in s.u)); s.u = [x/n for x in s.u]
            return (0, 0, 0), (0, 0, 0)
        F = [-x for x in s.F]; return F, cross(r, qinv(s.B.q, F))
    def after(s, t, dt, ev):
        b = s.base()
        if s.st in (1, 2): s.pc = [b[k]+s.L/2*s.u[k] for k in range(3)]
        for i, x in enumerate((*s.B.p, *s.B.v, *s.u, *s.ud, s.st, t, *s.B.q)): s.shm[i] = x
    def log(s): return (*s.rps, *s.pc, *s.u, s.st, s.L)

class Egg(Quad):
    """an egg falls, the drone has a frying pan on top. ev: drop=(id, n, e, height, wind)"""
    PZ, PR, RIM, m_e, r_e, KE = .17, .118, .045, .057, .022, 2.0e4
    def __init__(s, **k): super().__init__(**k); s.e = [0, 0, -60.]; s.ev = [0., 0, 0]; s.es = 0; s.id = None; s.Fm = 0.; s.vi = 0.; s.pk = 0.; s.w = [0., 0.]
    def ext(s, t, dt, ev):
        o = ev.get('drop')
        if o and o[0] != s.id: s.id = o[0]; s.e = [o[1], o[2], -o[3]]; s.ev = [0., 0, 0]; s.es = 1; s.Fm = 0.; s.w = [o[4], o[5]]; s.vi = 0.
        s.pk = 0.
        if s.es not in (1, 2): 
            if s.es == 3: s.splat(dt)
            return (0, 0, 0), (0, 0, 0)
        va = [s.ev[0]-s.w[0], s.ev[1]-s.w[1], s.ev[2]]; sp = math.sqrt(sum(x*x for x in va)); c = .5*1.225*.45*math.pi*s.r_e**2; f = [-c*sp*x for x in va]; f[2] += s.m_e*G
        r = [s.e[k]-s.B.p[k] for k in range(3)]; rb = list(qinv(s.B.q, r)); vb = qinv(s.B.q, [s.ev[k]-s.B.v[k] for k in range(3)]); wv = cross(s.B.w, rb); vr = [vb[k]-wv[k] for k in range(3)]
        Fb = [0., 0, 0]; h = math.hypot(rb[0], rb[1]); pen = rb[2]+s.PZ+s.r_e                           # + when it is into the pan
        if h < s.PR and 0 < pen < .10:
            N = max(0, s.KE*pen+16.*vr[2]*min(1, pen/.0004))
            if s.es == 1: s.es = 2; s.vi = vr[2]
            s.pk = N; s.Fm = max(s.Fm, N); q = min(.25*N, 1.2*math.hypot(vr[0], vr[1]))/(math.hypot(vr[0], vr[1])+1e-6); Fb = [-(q+.12)*vr[0], -(q+.12)*vr[1], -N]
        if h > s.PR-s.r_e and -.02 < pen+s.RIM and pen > -s.RIM and h < s.PR+.02:
            x = h-(s.PR-s.r_e); vn = (vr[0]*rb[0]+vr[1]*rb[1])/h; N = max(0, 3000*x+2*vn); Fb[0] -= N*rb[0]/h; Fb[1] -= N*rb[1]/h
        Fe = qrot(s.B.q, Fb)
        for k in range(3): s.ev[k] += (f[k]+Fe[k])/s.m_e*dt; s.e[k] += s.ev[k]*dt
        if s.Fm > 40 and s.es == 2: s.es = 3; s.sv = list(s.ev)
        if s.e[2] > -s.r_e: s.es = 4; s.e[2] = -s.r_e
        return [-x for x in Fe], cross(rb, [-x for x in Fb])
    def splat(s, dt): w = qrot(s.B.q, (0, 0, -s.PZ-.005)); s.e = [s.B.p[k]+w[k] for k in range(3)]; s.ev = list(s.B.v)
    def after(s, t, dt, ev):
        for i, x in enumerate((*s.B.p, *s.B.v, *s.e, *s.ev, s.es, s.Fm, t, *s.B.q)): s.shm[i] = x
    def log(s): return (*s.rps, *s.e, *s.ev, s.es, s.Fm)

class Lift(Quad):
    """a drone in the cabin of a lift. ev: go=(id, floor height, top speed, acceleration)"""
    CAB = 2.55
    def __init__(s, z0=12., **k): super().__init__(p=(0, 0, -z0), **k); s.z = z0; s.vz = 0.; s.tg = z0; s.vm = 2.; s.am = 1.; s.az = 0.; s.id = None; s.top = 0.
    def surf(s, n, e, d, t): return -s.z, -s.vz
    def ext(s, t, dt, ev):
        g = ev.get('go')
        if g and g[0] != s.id: s.id = g[0]; _, s.tg, s.vm, s.am = g
        er = s.tg-s.z; vd = math.copysign(min(s.vm, math.sqrt(2*s.am*.8*abs(er))), er) if abs(er) > .004 else 0; aw = cl((vd-s.vz)/.05, -s.am, s.am); s.az += cl(aw-s.az, -dt*s.am/.35, dt*s.am/.35); s.vz += s.az*dt; s.z += s.vz*dt; s.wind = (0, 0, -s.vz)
        # the ceiling: rotor tips and the top of the drone
        f = [0., 0, 0]; s.top = 0.; M = [0., 0, 0]; k = 900.
        for x, y, _ in s.arms:
            r = (x, y, -.05); w = qrot(s.B.q, r); p = -(s.B.p[2]+w[2])-(s.z+s.CAB)
            if p > 0: v = -s.B.v[2]-s.vz; N = max(0, k*p+18*v); f[2] += N; m = cross(r, qinv(s.B.q, (0, 0, N))); M = [M[j]+m[j] for j in range(3)]; s.top += N
        return f, M
    def after(s, t, dt, ev):
        for i, x in enumerate((*s.B.p, *s.B.v, s.z, s.vz, s.hit, s.top, t)): s.shm[i] = x
    def rng(s): return max(.05, -s.B.p[2]-s.z)
    def extra(s): return {'rng_2': s.rng()}   # 4.7.3 reads the JSON range finders three places off, so rng_2 is the one that reaches the second range finder
    def log(s): return (*s.rps, s.z, s.vz, s.hit, s.top, s.rng())

class Cloth(Quad):
    """a rope from the drone to the edge of a tablecloth with dishes on it. The cloth is one lump here, its real shape is worked out afterwards.
    Table edge at n = 0, the table goes to n = -TL. ev: hitch=1"""
    TL, TZ, OV, mc, MD, MU, MT = 2.4, .76, .30, .55, 9.0, .22, .18; ROPE = 5.0
    def __init__(s, **k): super().__init__(**k); s.c = [s.OV*0, 0., -s.TZ]; s.cv = [0., 0, 0]; s.on = 1; s.T = 0.; s.pull = 0.; s.vd = 0.; s.dp = 0.
    def ext(s, t, dt, ev):
        if not ev.get('hitch'): s.T = 0; return (0, 0, 0), (0, 0, 0)
        o = (0, 0, .06); w = qrot(s.B.q, o); a = [s.B.p[k]+w[k] for k in range(3)]; d = [a[k]-s.c[k] for k in range(3)]; L = math.sqrt(sum(x*x for x in d))+1e-9; u = [x/L for x in d]; vr = sum((s.B.v[k]-s.cv[k])*u[k] for k in range(3)); x = L-s.ROPE; s.T = max(0, 260*x+9*vr) if x > 0 else 0.
        if s.on:
            fx = s.T*u[0]; left = max(0., 1-(s.pull-s.dp)/s.TL); W = s.MD*G*min(1, left*1.05); vr = s.cv[0]-s.vd; f1 = s.MU*W*math.tanh(vr/.02); f2 = s.MT*(W+s.mc*G)     # cloth on dishes, table on cloth
            if s.cv[0] < .003 and fx < f2*1.1: s.cv[0] = 0.; s.vd = 0.
            else: s.cv[0] = max(0, s.cv[0]+(fx-f1-f2*math.tanh(s.cv[0]/.02))/s.mc*dt); s.vd = max(0, s.vd+(f1/s.MD if left > .02 else -.3*G)*dt); s.dp += s.vd*dt
            s.pull += s.cv[0]*dt; s.c[0] += s.cv[0]*dt
            if s.pull-min(s.dp, 9) > s.TL+s.OV or s.pull > s.TL+s.OV+.4: s.on = 0
            elif s.pull > .05: pass
        else:
            va = s.cv; sp = math.sqrt(sum(x*x for x in va)); 
            for k in range(3): s.cv[k] += ((s.T*u[k]-.5*1.225*.35*sp*va[k])/s.mc+(G if k == 2 else 0))*dt; s.c[k] += s.cv[k]*dt
            if s.c[2] > -.02: s.c[2] = -.02; s.cv[2] = min(0, s.cv[2]); s.cv[0] *= .995; s.cv[1] *= .995
        F = [-s.T*x for x in u]; return F, cross(o, qinv(s.B.q, F))
    def after(s, t, dt, ev):
        for i, x in enumerate((*s.B.p, *s.B.v, *s.c, *s.cv, s.T, s.pull, t)): s.shm[i] = x
    def log(s): return (*s.rps, *s.c, *s.cv, s.T, s.pull, s.on, s.vd, s.dp)

class Song(Quad): pass
