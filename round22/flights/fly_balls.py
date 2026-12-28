"""Dodge tennis balls. python flights/fly_balls.py <tag> <inst> <n balls> <over how many seconds> [seed] [ball speed] [land 0|1] [last ball 0|1]
The drone knows where every ball is and how fast it goes. 60 times a second it tries out some 90 pushes for the next second, counts how close the balls would come, and picks the best.
Stock ArduCopter in GUIDED, attitude and thrust targets."""
import sys; sys.path.insert(0, 'lib'); from base18 import *; import r22, numpy as np, numba as nb
a = sys.argv; tag, inst, NBL, TS = a[1], int(a[2]), int(a[3]), float(a[4]); SEED = int(a[5]) if len(a) > 5 else 1; VB = float(a[6]) if len(a) > 6 else 13.; LAND = int(a[7]) if len(a) > 7 else 0; LAST = int(a[8]) if len(a) > 8 else 0
G = 9.80665; TW = 5.0; lim = lambda x, a, b: max(a, min(b, x)); B = r22.Balls; RP, HP, RB = B.RP, B.HP, B.r_b; KD = .5*1.225*B.CD*math.pi*RB**2/B.m_b
s, v, ph = start(tag, B, inst, dict(GUID_OPTIONS=8, ATC_INPUT_TC=.04, ATC_ACC_R_MAX=2400, ATC_ACC_P_MAX=2400, ATC_RATE_R_MAX=0, ATC_RATE_P_MAX=0, ATC_ANGLE_MAX=60, ATC_ANG_RLL_P=16, ATC_ANG_PIT_P=16, ATC_THR_MIX_MAN=4, ATC_THR_MIX_MAX=4, MOT_THST_HOVER=.2, WP_SPD_UP=8, MOT_HOVER_LEARN=0, FS_DR_ENABLE=0), m=1.2, tw=TW, tau=.03, I=(.009, .009, .017), cd=(.06, .02)); k = np.frombuffer(ph.shm.get_obj())
@nb.njit(cache=True)
def plan(p, vv, acc, X, V, live, H0, ACC, dt=.02, N=50):
    """best acceleration (north, east, up) to hold for the next second"""
    n = X.shape[0]; best = 1e18; ib = 0; tr = np.empty((N, n, 3)); use = np.zeros(n, nb.int64); m = 0
    for j in range(n):
        if live[j] != 1: continue
        d = X[j]-p
        if d[0]*d[0]+d[1]*d[1]+d[2]*d[2] > 18.**2: continue
        x = X[j].copy(); u = V[j].copy(); ok = False
        for i in range(N):
            sp = math.sqrt(u[0]**2+u[1]**2+u[2]**2)
            for c in range(3): u[c] -= KD*sp*u[c]*dt
            u[2] += G*dt; x += u*dt; tr[i, m] = x
            if abs(x[0]-p[0]) < 3 and abs(x[1]-p[1]) < 3 and abs(x[2]-p[2]) < 3: ok = True
        if ok: m += 1
    for q in range(ACC.shape[0]):
        x = p.copy(); u = vv.copy(); ac = acc.copy(); J = .02*((ACC[q]-acc)**2).sum()
        for i in range(N):
            tg = ACC[q] if i*dt < .42 else np.array([-2.2*x[0]-2.4*u[0], -2.2*x[1]-2.4*u[1], -3*(x[2]+H0)-3*u[2]])
            f = dt/.10; ac = ac+(tg-ac)*f; u = u+ac*dt; x = x+u*dt
            if x[2] > -1.0: J += 60*(x[2]+1.0)**2*dt*50
            J += (.35*(x[0]**2+x[1]**2)+.5*(x[2]+H0)**2)*dt
            ta = math.sqrt(ac[0]**2+ac[1]**2)/9.8; hp = .055+.25*min(1., ta)      # leaning over makes it taller
            for j in range(m):
                dz = abs(tr[i, j, 2]-x[2])-hp; h = math.sqrt((tr[i, j, 0]-x[0])**2+(tr[i, j, 1]-x[1])**2)-.27; D = math.sqrt(max(h, 0.)**2+max(dz, 0.)**2)-.033
                if D < .40: J += dt*(40*math.exp(-D/.05)+(4000 if D < .05 else 0))*(1.5-i/N)
        if J < best: best = J; ib = q
    return ib, best, m
A = [(0., 0., 0.)]
for r in (4., 9., 15.):
    for z in (-7., 0., 9.): A += [(r*math.cos(i*math.pi/5+r), r*math.sin(i*math.pi/5+r), -z) for i in range(10)]
A += [(0, 0, 8.), (0, 0, -20.), (0, 0, -10.), (0, 0, 4.), (0, 0, -4.)]; ACC = np.array(A, float); H0 = 2.6
plan(np.zeros(3), np.zeros(3), np.zeros(3), np.zeros((B.NB, 3)), np.zeros((B.NB, 3)), np.zeros(B.NB), H0, ACC)
up(v, H0); v.wait(lambda: abs(-k[2]-H0) < .3 and abs(k[5]) < .1, 60); sleep(v, 1.5); KT = 1.
def fly(an, ae, az):
    f = max(az+G, 3.); ti = math.atan2(math.hypot(an, ae), f); v.attitude(lim(math.atan2(ae, math.hypot(f, an)), -1.0, 1.0), -lim(math.atan2(an, f), -1.0, 1.0), 0, lim(max(0, az+G)/G/TW*KT/max(.5, math.cos(ti)), .02, .98))
def drag(): V = np.array([k[3], k[4], k[5]]); return (.06*V+.02*np.linalg.norm(V)*V)/1.2
E0 = now(v)
while now(v)-E0 < 5: v.pump(.002); er = H0+k[2]; vz = -k[5]; KT = lim(KT+.0016*(3*er-vz)*.2, .7, 1.3); fly(-2.2*k[0]-2.4*k[3], -2.2*k[1]-2.4*k[4], lim(4*er-3*vz, -4, 4))
rng = np.random.default_rng(SEED); shots = []
def aim(t0, az, dist, vb, tp):                            # a ball thrown from the edge that would go through the middle
    n, e, h = dist*math.cos(az), dist*math.sin(az), rng.uniform(1.2, 2.6); T = dist/vb; g = np.array(tp)-np.array([n, e, h]); u = np.array([g[0]/T, g[1]/T, g[2]/T+.5*G*T]); 
    for _ in range(25):                                   # allow for the drag of the ball
        x = np.array([n, e, h]); w = u.copy(); ts = 0.
        while ts < T: w = w-KD*np.linalg.norm(w)*w*.01-np.array([0, 0, G*.01]); x = x+w*.01; ts += .01
        u = u+(np.array(tp)-x)/T*.8
    return (t0, n, e, h, *u)
for i in range(NBL):
    t0 = .3+TS*i/max(1, NBL-1) if NBL > 1 else .3; shots.append(aim(t0, rng.uniform(0, 2*math.pi), 9., VB*rng.uniform(.85, 1.15), (rng.normal(0, .22), rng.normal(0, .22), H0+rng.normal(0, .18))))
ph.set('shots', (1, shots)); mark(v, 'balls'); t0 = now(v); np.save(f'runs/{tag}/shots.npy', np.array(shots)); st = 0; tl = 0; h0 = 0; ib = 0; acc = np.zeros(3); cnt = 0; wall = time.time(); tb = k[7]; gone = None
while True:
    v.pump(.001); T = k[7]-tb
    if T-tl < 1/70: continue
    dtp = T-tl; tl = T; p, u = k[:3].copy(), k[3:6].copy(); X = k[16:16+6*B.NB].reshape(-1, 6); lv = k[16+6*B.NB:16+7*B.NB].copy(); ib, J, m = plan(p, u, acc, X[:, :3].copy(), X[:, 3:].copy(), lv, H0, ACC); cnt += 1
    if k[6] > h0: h0 = k[6]; print(f'HIT number {h0:.0f} at {T:.2f}', flush=True)
    calm = m == 0 and T > TS+1.2
    c = ACC[ib] if m else np.array([-2.2*p[0]-2.4*u[0], -2.2*p[1]-2.4*u[1], -3*(p[2]+H0)-3*u[2]]); acc = acc+(c-acc)*min(1, dtp/.10); d = drag(); ff = c+d
    if gone is None: fly(ff[0], ff[1], -ff[2])
    if calm and gone is None: gone = T; mark(v, 'calm')
    if gone is not None:
        z = T-gone
        if not LAND: fly(ff[0], ff[1], -ff[2]); 
        else:
            tgt = max(-.14, 0) ; hd = max(.10, H0-.9*max(0, z-1.2)); vz = -k[5]; e = hd-(-k[2])
            if -k[2] > .17 or hd > .3: fly(-3*k[0]-3*k[3], -3*k[1]-3*k[4], lim(6*e-4*vz, -4, 4))
            else: v.attitude(0, 0, 0, 0.); st = st or T
            if st == T: mark(v, 'down'); print('down at', round(T, 2))
            if LAST and st and st > 0 and T-st > 1.6: st = -T; q = aim(.01, .5, 7., 8., (0, 0, .2)); ph.set('shots', (2, [q])); mark(v, 'last')
        if z > (3 if not LAND else 9.5): break
    if T > 40: break
print(tag, 'balls', NBL, 'hits', k[6], 'plans per simulated second', round(cnt/T), 'flew', [round(x, 2) for x in p]); s.finish(); ph.close()
near = np.load(f'runs/{tag}/near.npy')[:NBL]; print('nearest', np.round(np.sort(near)[:12]*100, 1), 'cm; median', round(float(np.median(near)), 2)); Q = np.load(f'runs/{tag}/phys.npy'); i = Q[:, 0] > tb; print('room it used n %.1f..%.1f e %.1f..%.1f h %.1f..%.1f' % (Q[i, 1].min(), Q[i, 1].max(), Q[i, 2].min(), Q[i, 2].max(), -Q[i, 3].max(), -Q[i, 3].min()))
