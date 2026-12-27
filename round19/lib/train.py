"""A tractor that backs up a train of trailers. No sliding tyres: the wheels roll where they point (right at walking pace on grass or dirt).
Every hitch is a pin with an angle sensor on it. The autopilot gets the angles as rangefinder readings (metres = 5 + 2 x radians)."""
from phys import *; import random, numpy as np
WB, HT, LT, HK, VMAX = 2.35, .95, 3.0, .55, 2.6      # tractor wheelbase, its hitch behind the rear axle, drawbar pin to trailer axle, next pin behind that axle, top speed
SMAX, SRATE = math.radians(38), math.radians(42)
JAM = math.radians(68)                               # the trailer hits the tractor or the trailer in front
wrap = lambda a: (a+math.pi) % (2*math.pi)-math.pi
def rates(v, st, y, th):
    """speed, steering angle, tractor yaw, trailer yaws -> yaw rates of all"""
    w = v*math.tan(st)/WB; R = [w]; M = HT; u = v; yp = y
    for a in th:
        d = yp-a; wi = (u*math.sin(d)-M*w*math.cos(d))/LT; ui = u*math.cos(d)+M*w*math.sin(d); R.append(wi); u, w, yp, M = ui, wi, a, HK
    return R
def places(x, y, yaw, th):
    """axle point of the tractor and of every trailer"""
    P = [(x, y)]; hx, hy = x-HT*math.cos(yaw), y-HT*math.sin(yaw)
    for a in th: ax, ay = hx-LT*math.cos(a), hy-LT*math.sin(a); P.append((ax, ay)); hx, hy = ax-HK*math.cos(a), ay-HK*math.sin(a)
    return P
def lqr(n, q=(1, 6, .6), r=1.6):
    """gains on [sideways error of the last trailer, its heading error, hitch n .. hitch 1] for backing up along a straight line, per metre driven"""
    from scipy.linalg import solve_continuous_are
    def f(X, s):                     # X: y_last, th_last, hitch angles from the last to the first (heading in front minus heading behind)
        th = [X[1]]; 
        for d in X[2:]: th.append(th[-1]+d)
        yaw, tr = th[-1], th[-2::-1]; R = rates(-1.0, s, yaw, tr); P0 = np.array(places(0, 0, yaw, tr)); e = 1e-6; yw = yaw+R[0]*e; t2 = [a+b*e for a, b in zip(tr, R[1:])]
        P1 = np.array(places(-math.cos(yaw)*e, -math.sin(yaw)*e, yw, t2)); H = R[::-1]; return np.array([(P1[-1][1]-P0[-1][1])/e, H[0]]+[H[i+1]-H[i] for i in range(n)])
    N = n+2; x0 = np.zeros(N); e = 1e-4; A = np.array([(f(x0+e*np.eye(N)[i], 0)-f(x0-e*np.eye(N)[i], 0))/(2*e) for i in range(N)]).T; B = ((f(x0, e)-f(x0, -e))/(2*e))[:, None]
    Q = np.diag([q[0], q[1]]+[q[2]]*n)*.05; S = solve_continuous_are(A, B, Q, np.array([[r]])); return (B.T@S/r)[0]
class Train:
    def __init__(s, n=1, start=(0, 0, 0), noise=.15, seed=1, bend=0.0):
        s.B = Body(4000, (1, 1, 1), p=(start[0], start[1], 0), yaw=start[2]); s.yaw = start[2]; s.th = [start[2]+(0 if i else bend) for i in range(n)]; s.n = n; s.v = 0.0; s.st = 0.0; s.jam = 0; s.R_ = random.Random(seed); s.noise = math.radians(noise); s.off = [s.R_.gauss(0, 1)*math.radians(.08) for _ in range(6)]; s.ns = [0.0]*6
    def step(s, pwm, dt, t, ev):
        B = s.B; st = max(-1, min(1, (pwm[0]-1500)/500)) if pwm[0] else 0; thr = max(-1, min(1, (pwm[2]-1500)/500)) if pwm[2] else 0
        tgt = st*SMAX; tgt = s.st if abs(tgt-s.st) < math.radians(.35) else tgt; s.st += max(-SRATE*dt, min(SRATE*dt, (tgt-s.st)*min(1, dt/.08))); v0 = s.v; s.v += max(-1.2*dt, min(1.2*dt, (thr*VMAX-s.v)*min(1, dt/.5)))
        if s.jam: s.v = 0
        R = rates(s.v, s.st, s.yaw, s.th); c, sn = math.cos(s.yaw), math.sin(s.yaw); B.v = [s.v*c, s.v*sn, 0]; B.p[0] += B.v[0]*dt; B.p[1] += B.v[1]*dt; s.yaw += R[0]*dt; s.th = [a+b*dt for a, b in zip(s.th, R[1:])]
        p = s.yaw
        for i, a in enumerate(s.th):
            if abs(wrap(p-a)) > JAM and not s.jam: s.jam = i+1; print('JACKKNIFE %.1f s hitch %d' % (t, i+1), flush=True)
            p = a
        B.q = qeul(0, 0, s.yaw); B.w = [0, 0, R[0]]; B.a = ((s.v-v0)/dt, s.v*R[0], -G); s.shm[0] = s.jam; s.shm[1:4] = B.p; s.shm[4] = s.yaw; s.shm[5] = s.n
        P = places(B.p[0], B.p[1], s.yaw, s.th); s.shm[6], s.shm[7] = P[-1]; s.shm[8] = s.th[-1]
        for i in range(6): s.ns[i] += (s.R_.gauss(0, 1)*s.noise*2.2-s.ns[i])*min(1, dt/.05)
    def extra(s):
        o = {'attitude': [0, 0, s.yaw]}; p = s.yaw            # 4.7.3 only takes rng_1 when attitude is sent too (SIM_JSON.cpp counts the wrong bits)
        for i in range(6):
            a = s.th[i] if i < s.n else p; o['rng_%d' % (i+1)] = 5+2*(wrap(p-a)+s.off[i]+s.ns[i]); p = a
        return o
    def log(s): return (s.st, s.v, float(s.jam), *[s.th[i] if i < s.n else s.th[-1] for i in range(6)])
if __name__ == '__main__':
    for n in range(1, 8):
        K = lqr(n); r = []
        for seed in range(6):
            for y0 in (3.0,):
                T = Train(n, (0, y0, 0), seed=seed); T.shm = [0]*24; pw = [1500]*8; mx = 0; so = 0
                for i in range(int(90/.01)):
                    p = T.yaw; h = []
                    for j, a in enumerate(T.th): h.append(wrap(p-a)+T.off[j]+T.ns[j]); p = a
                    yaw = T.yaw+T.R_.gauss(0, .001); thL = yaw-sum(h); P = places(T.B.p[0], T.B.p[1], yaw, [yaw-sum(h[:j+1]) for j in range(n)]); y = P[-1][1]; so += (y-so)*1
                    yr = 0; X = [max(-2.2, min(2.2, so-yr)), wrap(thL)]+h[::-1]; u = -float(np.dot(K, X)); pw[0] = 1500+500*max(-1, min(1, u/SMAX)); pw[2] = 1500-500*.35; T.step(pw, .01, i*.01, {}); mx = max(mx, max(abs(x) for x in h))
                    if T.jam or T.B.p[0] < -46: break
                r.append('jam%.0f' % -T.B.p[0] if T.jam else '%.2f/%.0f°/%.0f' % (T.shm[7], math.degrees(T.shm[8]), math.degrees(mx)))
        print(n, np.round(K, 2), r)
