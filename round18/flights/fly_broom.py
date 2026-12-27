"""Balancing sticks on a drone. python flights/fly_broom.py <tag> <inst> <length> <mass> [poke m/s] [gain lag s]
A camera (here: the true pose of the stick, 200 times a second) and an LQR turn the lean of the stick into the acceleration the drone needs, sent to stock ArduCopter in GUIDED as an attitude target."""
import sys; sys.path.insert(0, 'lib'); from base18 import *; import numpy as np; from scipy.linalg import solve_continuous_are
tag, inst, L, mp = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]); poke = float(sys.argv[5]) if len(sys.argv) > 5 else 0; TA = float(sys.argv[6]) if len(sys.argv) > 6 else .08; G = 9.80665
from stick import gain; K, ND = gain(L, delay=TA); print('K', K.round(2), ND)
s, v, ph = start(tag, quadp.Pole, inst, dict(ATC_INPUT_TC=.02, ATC_ACC_R_MAX=3000, ATC_ACC_P_MAX=3000, ATC_RATE_R_MAX=0, ATC_RATE_P_MAX=0, ATC_ANGLE_MAX=50, ATC_ANG_RLL_P=18, ATC_ANG_PIT_P=18, ATC_RAT_RLL_P=.14, ATC_RAT_PIT_P=.14, ATC_RAT_RLL_D=.003, ATC_RAT_PIT_D=.003, GUID_TIMEOUT=1), m=1.6, tw=3.5, I=(.013, .013, .024), tau=.025); k = ph.shm; c = v.c
TRAV = float(sys.argv[7]) if len(sys.argv) > 7 else 0; TT = 7.
def path(t):
    x = max(0., min(1., t/TT)); return (TRAV*(35*x**4-84*x**5+70*x**6-20*x**7), TRAV/TT*(140*x**3-420*x**4+420*x**5-140*x**6), TRAV/TT**2*(420*x**2-1680*x**3+2100*x**4-840*x**5), TRAV/TT**3*(840*x-5040*x**2+8400*x**3-4200*x**4))
up(v, 2.0); sleep(v, 4); n0, e0 = k[0], k[1]; ph.set('stick', (1, L, mp)); sleep(v, 3); lim = lambda x, a: max(-a, min(a, x)); a = [0., 0.]; t_l = k[13]; on = False; out = None; kick = 0; wp = (0, 0); G2 = []; hist = [[0.]*ND, [0.]*ND]; tn = k[13]; ta0 = [0., 0.]; dta = [0., 0.]
while True:
    v.pump(.0005); T = k[13]
    if T < tn: continue
    tn = max(tn+.01, T-.005); u = k[6:9]; ud = k[9:12]; st = k[12]; dt = T-t_l; t_l = T
    if not on:
        on = True; ph.set('let', 1); tl = T; mark(v, 'let go'); a = [0., 0.]
    q = k[14:18]; import phys; z = phys.qrot(q, (0, 0, -1)); ta = [G*z[0]/-z[2], G*z[1]/-z[2]]
    cmd = []
    for i, (p, vv, p0) in enumerate(((k[0], k[3], n0), (k[1], k[4], e0))):
        dta[i] += .5*((ta[i]-ta0[i])/max(dt, .005)-dta[i]); ta0[i] = ta[i]; X = np.array([lim(p-p0, .8), vv, ta[i], dta[i], u[i]/-u[2], ud[i], *hist[i][-ND:]])
        if TRAV and i == 0:       # the wanted path along north, with the lean that goes with it
            r = path(T-tl-3); X = np.array([lim(p-p0-r[0], .8), vv-r[1], ta[0]-r[2], dta[0]-r[3], u[0]/-u[2]-r[2]/G, ud[0]-r[3]/G, *[h-r[2] for h in hist[0][-ND:]]])
        if st != 2: X[4:6] = 0
        cmd.append(lim((r[2] if TRAV and i == 0 else 0)-float(K @ X), 9.))
    if st != 2: cmd = [lim(-1.2*lim(k[i]-(n0, e0)[i], 1)-1.6*k[3+i], 4) for i in (0, 1)]
    for i in (0, 1): hist[i].append(cmd[i])
    v.attitude(math.atan(cmd[1]/G), -math.atan(cmd[0]/G), 0, .5)
    if st == 3 and out is None: out = T; mark(v, 'fell'); print('fell after', round(T-tl, 2))
    if poke and kick < 2 and T-tl > (6, 11)[kick] and st == 2: kick += 1; ph.set('kick', (kick, poke if kick == 1 else 0, 0 if kick == 1 else -poke)); mark(v, 'poke')
    G2.append((T-tl, k[0]-n0, k[1]-e0, math.degrees(math.acos(min(1, -u[2]))), cmd[0], ta[0], cmd[1], ta[1], time.time()))
    if (out and T-out > 4) or T-tl > 18: break
g = np.array(G2); print('rate', len(g)/(g[-1, 0]+.01))
for t in np.arange(0, 18, 1.5):
    m = (g[:, 0] >= t) & (g[:, 0] < t+1.5)
    if m.any(): print(round(t, 1), 'drift', np.hypot(g[m, 1], g[m, 2]).max().round(3), 'lean', g[m, 3].max().round(2))
m = (g[:, 0] > .3) & (g[:, 0] < 4); t = np.arange(.3, 3.9, .005)
if m.sum() > 100:
    for a, b in ((4, 5), (6, 7)): print('lag', min((np.mean((np.interp(t-l, g[:, 0], g[:, a])-np.interp(t, g[:, 0], g[:, b]))**2), l) for l in np.arange(0, .4, .005)))
s.finish(); ph.close() if hasattr(ph, 'close') else None
