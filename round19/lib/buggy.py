"""A 1:8 scale four wheel drive buggy as a rigid body on four springs, with tyres that can slip and wheels heavy enough to turn the car in the air.
The ground is a height map: flat, a curved take-off ramp, a row of toy buses, and a landing ramp if there is one. Servo 1 steering, 3 throttle (brushless motor, brakes both ways)."""
from phys import *
RW, LB, LF, TR = .062, .17, .17, .13          # wheel radius, axles behind and ahead of the centre of mass, half track
BW, BL, BH = .27, 1.30, .31                   # one toy bus: width along the jump, length across, height
class Course:
    """x north from the lip of the ramp. ramp: R metre arc up to angle a. n buses from gap on"""
    def __init__(s, n, a=24, R=6.0, gap=.35, width=1.5, land=None): s.n = n; s.a = math.radians(a); s.R = R; s.gap = gap; s.w = width; s.L = R*math.sin(s.a); s.h = R*(1-math.cos(s.a)); s.x1 = gap+n*BW; s.land = land
    def h_(s, x, y):
        """height and slope"""
        if -s.L <= x <= 0 and abs(y) < s.w/2: u = x+s.L; r = math.sqrt(s.R*s.R-u*u); return s.R-r, u/r
        if s.gap <= x <= s.x1 and abs(y) < BL/2: return BH, 0.0
        if s.land and 0 <= x-s.x1-.25 <= s.land and abs(y) < .75: return .42*(1-(x-s.x1-.25)/s.land), -.42/s.land
        return 0.0, 0.0
class Buggy:
    sub = 6
    M, I = 3.6, (.030, .062, .080)
    IW, TMAX, WMAX = .00042, 2.6, 380.0         # one wheel with tyre and its share of the drive train; motor torque at the wheels (all four), no-load wheel speed
    KS, CS, L0, TRV = 520.0, 17.0, .060, .062
    PTS = [(.27, .07, .01), (.27, -.07, .01), (-.27, .08, .0), (-.27, -.08, .0), (.10, .06, -.085), (.10, -.06, -.085), (-.06, .06, -.095), (-.06, -.06, -.095), (-.25, .10, -.13), (-.25, -.10, -.13)]
    def __init__(s, n=10, start=-60.0, **k):
        s.C = Course(n, **k); s.B = Body(s.M, s.I, p=(start, 0, -.105), yaw=0); s.wh = [0.0]*4; s.th = 0.0; s.st = 0.0; s.comp = [0.0]*4; s.air = 0.0; s.crash = 0.0; s.hitb = -1; s.lat = 0.0; s.tm = 0.0
    def step(s, pwm, dt, t, ev):
        B = s.B; C = s.C; q = B.q; w = B.w; cm = max(-1, min(1, (pwm[2]-1500)/500)) if pwm[2] else 0; s.th += (cm-s.th)*min(1, dt/.012); s.st += ((max(-1, min(1, (pwm[0]-1500)/500)) if pwm[0] else 0)*.15-s.st)*min(1, dt/.04)
        f = [0.0]*3; m = [0.0]*3; up = qrot(q, (0, 0, -1)); touch = 0
        def add(r, F):
            f[0] += F[0]; f[1] += F[1]; f[2] += F[2]; c = cross(r, F); m[0] += c[0]; m[1] += c[1]; m[2] += c[2]
        # one motor drives all four through open differentials (torque split evenly), the ESC sets a voltage
        om = sum(s.wh)/4; tq = s.TMAX*max(-1.35, min(1.0, (s.th*s.WMAX-om)/(.22*s.WMAX))); tq = 0 if abs(s.th) < .02 else tq; s.tm = tq
        for i, (x, y) in enumerate(((LF, TR), (LF, -TR), (-LB, TR), (-LB, -TR))):
            r0 = (x, y, .005); e = qrot(q, r0); X, Y, Z = B.p[0]+e[0], B.p[1]+e[1], -(B.p[2]+e[2]); h, sl = C.h_(X, Y); n = (-sl/math.sqrt(1+sl*sl), 0, 1/math.sqrt(1+sl*sl))   # up normal, height up
            gapv = (Z-h)*n[2]; c = up[0]*n[0]+(-up[2])*n[2]; T = tq/4
            if c > .25 and gapv > -.12:
                d = s.L0+RW-gapv/c                                   # spring squeeze
                if d > 0:
                    if d > .17 and h > .2: d = 0                      # driving into the side of a bus is the body's business
                if d > 0:
                    touch += 1; rc = (x, y, .005+gapv/c); cv = qrot(q, cross(w, rc)); v = [B.v[j]+cv[j] for j in range(3)]; vn = v[0]*n[0]-v[2]*n[2]
                    N = max(0, s.KS*min(d, s.TRV)+(9000*(d-s.TRV) if d > s.TRV else 0)-(s.CS+(60 if d > s.TRV else 0))*vn); st = s.st if i < 2 else 0
                    fw = qrot(q, (math.cos(st), math.sin(st), 0)); k = fw[0]*n[0]-fw[2]*n[2]; tf = [fw[0]-k*n[0], fw[1], fw[2]+k*n[2]]; L = math.sqrt(sum(a*a for a in tf)) or 1; tf = [a/L for a in tf]
                    nn = (n[0], 0, -n[2]); tl = cross(nn, tf); tl = [-a for a in tl]; vf = sum(a*b for a, b in zip(v, tf)); vl = sum(a*b for a, b in zip(v, tl)); sx = (s.wh[i]*RW-vf)/max(abs(vf), 1.5); sy = -vl/max(abs(vf), 1.5); S = math.hypot(sx, sy); mu = .95*math.tanh(9*S); Fx, Fy = (mu*N*sx/S, mu*N*sy/S) if S > 1e-9 else (0, 0)
                    F = [N*nn[j]+Fx*tf[j]+Fy*tl[j] for j in range(3)]; add(rc, qinv(q, F)); s.wh[i] += (T-Fx*RW-.0006*s.wh[i]*.1)/s.IW*dt; m[1] -= 0
                    m[1] += T if True else 0
                    continue
            # in the air the motor turns the wheel and the wheel turns the car the other way
            s.wh[i] += (T-.00002*s.wh[i])/s.IW*dt; m[1] += T
        # note: + pitch is nose up. the car gets the reaction of the motor torque on every wheel. steering a spinning wheel tips the car a little
        Lw = s.IW*sum(s.wh); g = cross(w, (0, -Lw, 0)); m = [m[j]-g[j] for j in range(3)]
        va = qinv(q, B.v); V = math.sqrt(sum(a*a for a in va)); f[0] -= .5*1.2*.030*V*va[0]; f[1] -= .5*1.2*.07*V*va[1]; f[2] -= .5*1.2*.11*V*va[2]; m[1] -= .0007*V*va[2]*-1*.0+.004*w[1]; m[0] -= .004*w[0]; m[2] -= .004*w[2]
        for r in s.PTS:
            e = qrot(q, r); X, Y, Z = B.p[0]+e[0], B.p[1]+e[1], -(B.p[2]+e[2]); h, sl = C.h_(X, Y); d = h-Z
            if d > 0:
                touch += 1; cv = qrot(q, cross(w, r)); v = [B.v[j]+cv[j] for j in range(3)]
                if h > .25 and d > .10 and v[0] > 0: N = min(900, 1500*min(.12, X-C.gap if X-C.gap < .15 else .05)+40*v[0]); add(r, qinv(q, (-N, -.2*N*(1 if v[1] > 0 else -1), 0))); s.crash = max(s.crash, N); continue
                N = max(0, 2600*d+(14 if v[2] > 0 else 6)*v[2]); H = math.hypot(v[0], v[1]); k = .55*N*min(1, H/.1)/max(H, 1e-6); add(r, qinv(q, (-k*v[0], -k*v[1], -N))); s.crash = max(s.crash, N)
                if h > .25 and s.hitb < 0: s.hitb = int((X-C.gap)/BW)+1; print('LANDED ON BUS %d of %d' % (s.hitb, C.n), flush=True)
        s.air = 0 if touch else s.air+dt; B.step(f, m, dt); s.shm[0:4] = [B.p[0], -B.p[2], s.air, math.degrees(math.asin(max(-1, min(1, qrot(B.q, (1, 0, 0))[2]*-1))))]; s.shm[4] = s.hitb; s.shm[5] = qrot(B.q, (0, 0, -1))[2]*-1; s.shm[6] = B.v[0]
    def log(s): return (*s.wh, s.st, s.air, s.tm, s.crash, float(s.hitb))
if __name__ == '__main__':
    import sys
    for vt, ctl in ((10, 0), (10, 1), (14, 0), (14, 1), (17, 1), (20, 1), (22, 1)):
        b = Buggy(10, -60); b.shm = [0]*24; pw = [1500]*8; off = land = None; mxz = 0; mp_ = [0, 0]; tr = []; I = 0
        for i in range(400*14):
            t = i/400; vx = math.hypot(*b.B.v); p = b.shm[3]; e = vt-vx; I = max(-.3, min(.4, I+e*.0002)); u = vt*1.0/(RW*b.WMAX)+.12*e+I
            if b.air > .05 and ctl: u = max(-1, min(1, .06*((-5 if b.B.v[2] > 1 else 6)-p)-.012*math.degrees(b.B.w[1])+sum(b.wh)/4/b.WMAX))
            pw[2] = 1500+500*max(-1, min(1, u)); y = b.B.p[1]; pw[0] = 1500-500*max(-1, min(1, .6*y+.5*b.B.v[1]));
            for _ in range(6): b.step(pw, 1/2400, t, {})
            if b.B.p[0] > 0.2 and off is None: off = (vx, p, math.degrees(b.B.w[1]))
            if off and land is None and b.air < .001 and b.B.p[0] > 1: land = (round(b.B.p[0], 1), round(p), round(b.B.v[2], 1))
            if off and not land: mxz = max(mxz, b.shm[1]); mp_ = [min(mp_[0], p), max(mp_[1], p)]
            if i % 40 == 0 and off and len(tr) < 26: tr.append('%d' % p)
        print(vt, ctl, 'off v%.1f p%.0f w%.0f' % off if off else None, 'land', land, 'top %.1f' % mxz, 'pitch', [round(x) for x in mp_], 'end x%.0f up%.1f crash%.0f bus%d' % (b.B.p[0], b.shm[5], b.crash, b.hitb), ' '.join(tr))
