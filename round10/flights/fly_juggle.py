"""Keepy-uppy. A ball is simulated in this script against the live vehicle: it bounces off a flat pad on top of the
drone, using the drone's real position, velocity and lean from SITL. GUIDED gets position+velocity+acceleration targets
so the pad is under the ball, moving up, and leaning the right way when they meet. The ball doesn't push back on the drone.
args: tag seed inst [time limit, vertical lead, hold, centring gain, bounciness of the trampoline, bounce height]"""
import sys, math, json; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
import numpy as np
tag, seed, inst = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); R = np.random.default_rng(seed)
S, v = copter(tag, {'WP_ACC': 8, 'WP_SPD': 8, 'ATC_ANGLE_MAX': 35, 'WP_JERK': 30, 'PSC_NE_JERK': 40, 'PSC_D_JERK': 50, 'WP_ACC_Z': 6, 'WP_SPD_UP': 4, 'WP_SPD_DN': 4, 'ATC_INPUT_TC': .05, 'SIM_WIND_DIR': 270, 'SIM_WIND_T': 1, 'SIM_WIND_TURB': 1}, inst=inst)
for mid, hz in ((M.MAVLINK_MSG_ID_LOCAL_POSITION_NED, 100), (M.MAVLINK_MSG_ID_ATTITUDE, 100)): v.cmd(M.MAV_CMD_SET_MESSAGE_INTERVAL, mid, int(1e6 / hz))
up(v, 1.5)
g = 9.80665; PAD = 0.20; RP = 0.34; RB = 0.11; E = float(sys.argv[8]) if len(sys.argv) > 8 else .9; HIT = 1.6; APEX = float(sys.argv[9]) if len(sys.argv) > 9 else 2.5      # pad above CG, pad radius, ball radius, bounce, meet height (CG), ball rise
vo = math.sqrt(2 * g * APEX); vup = vo * (1 - E) / (1 + E); LEAD = 0.12; LEADZ = float(sys.argv[5]) if len(sys.argv) > 5 else .15; GE = 2.0; HOLD = float(sys.argv[6]) if len(sys.argv) > 6 else .35; KX = float(sys.argv[7]) if len(sys.argv) > 7 else .5
rot = lambda r, p, y: np.array([[math.cos(p)*math.cos(y), math.sin(r)*math.sin(p)*math.cos(y)-math.cos(r)*math.sin(y), math.cos(r)*math.sin(p)*math.cos(y)+math.sin(r)*math.sin(y)],
    [math.cos(p)*math.sin(y), math.sin(r)*math.sin(p)*math.sin(y)+math.cos(r)*math.cos(y), math.cos(r)*math.sin(p)*math.sin(y)-math.sin(r)*math.cos(y)], [-math.sin(p), math.sin(r)*math.cos(p), math.cos(r)*math.cos(p)]])
def st():
    p, a = v.get('LOCAL_POSITION_NED'), v.get('ATTITUDE'); dt = (a.time_boot_ms - p.time_boot_ms) / 1000
    P = np.array([p.x, p.y, p.z]); W = np.array([p.vx, p.vy, p.vz]); return a.time_boot_ms / 1000, P + W * dt, W, rot(a.roll, a.pitch, a.yaw), (a.roll, a.pitch, a.yaw)
quint = lambda p0, v0, a0, p1, v1, a1, T: np.linalg.solve(np.array([[1,0,0,0,0,0],[0,1,0,0,0,0],[0,0,2,0,0,0],[1,T,T**2,T**3,T**4,T**5],[0,1,2*T,3*T**2,4*T**3,5*T**4],[0,0,2,6*T,12*T**2,20*T**3]]), np.array([p0, v0, a0, p1, v1, a1]))
ev = lambda c, t: (sum(c[i]*t**i for i in range(6)), sum(i*c[i]*t**(i-1) for i in range(1, 6)), sum(i*(i-1)*c[i]*t**(i-2) for i in range(2, 6)))
t, P, W, A, _ = st(); b = np.array([0.06, -0.05, -5.0]); bv = np.zeros(3); hits = 0; log = []; plan = None; last = t; wind = np.zeros(3); t_drop = None; cmdp = (P.copy(), np.zeros(3), np.zeros(3)); th = []
print('start', t)
LW = np.zeros(2)      # slow average of the lean: what it takes to hold against the wind
def replan(t):
    # ball path: when does it come down to the pad height at the meeting point
    z1 = -(HIT + PAD + RB); vz = bv[2]; T = (-vz + math.sqrt(max(0, vz*vz + 2*g*(z1 - b[2])))) / g; T = max(.12, T)
    xy = b[:2] + bv[:2] * T; Vh = bv[:2]
    # after the bounce the ball should drift back to the middle of the pitch
    want = -KX * xy; vi = vo; lean = (want - .9 * Vh) / ((1 + E) * (vi + vup)) ; lean = np.clip(lean, -.13, .13)
    p1 = np.array([xy[0], xy[1], -HIT]); v1 = np.zeros(3); a1 = np.array([(lean[0] - LW[0]) * g, (lean[1] - LW[1]) * g, 0.0])
    # be there HOLD seconds early, then just lean by the angle that sends the ball back to the middle
    p0, v0, a0 = cmdp; Tq = max(T - HOLD, .15); return t, T, [quint(p0[i], v0[i], a0[i], p1[i] , v1[i], 0, Tq) for i in range(3)], Tq, p1, a1
plan = replan(t); LIM = float(sys.argv[4]) if len(sys.argv) > 4 else 200
while t - th[0] < LIM if th else True:
    v.pump(.004); t, P, W, A, eul = st(); dt = t - last
    if dt <= 0: continue
    last = t; n = max(1, int(dt / .002)); h = dt / n
    LW += (-A[:2, 2] - LW) * min(1, dt / 2.5) * (hits > 1)
    up_ = -A[:, 2]                       # pad normal, NED (pointing up)
    for _ in range(n):
        rel = bv - wind; acc = np.array([0, 0, g]) - 0.035 * np.linalg.norm(rel) * rel; bv = bv + acc * h; b = b + bv * h
        c = P + up_ * PAD; d = b - c; hn = d @ up_; lat = d - hn * up_; vr = bv - W
        if hn < RB and hn > -.05 and np.linalg.norm(lat) < RP + .03 and vr @ up_ < 0:
            jn = vr @ up_; vt = vr - jn * up_; nn = up_ + R.normal(0, .012, 3); bv = W + vt * .92 - E * jn * nn; b = b + up_ * (RB - hn); hits += 1; th.append(t); mark(v, f'hit {hits}')
            print(f'   off-centre {np.linalg.norm(lat)*100:.0f} cm at {b.round(2)}', flush=True)
            if hits % 5 == 0 and hits >= 10: w = min(12, (hits - 5) * .2); v.c.mav.param_set_send(1, 1, b'SIM_WIND_SPD', w, 9); wind[:] = (0, w * .5, 0); mark(v, f'wind {w}')
            plan = replan(t)
    log.append([round(t, 4), *P.round(4), *[round(x, 5) for x in eul], *b.round(4), hits])
    if b[2] > -RB: 
        b[2] = -RB; bv = np.array([bv[0]*.8, bv[1]*.8, -bv[2]*.6]) if bv[2] > .3 else bv * [.98, .98, 0]
        if t_drop is None: t_drop = t; mark(v, 'dropped'); print('DROPPED after', hits)
    if t_drop and t - t_drop > 4: break
    if t_drop is None:
        t0, T, C, Tq, p1, a1 = plan; q = min(t - t0 + LEAD, T + .05)
        if t - t0 > .25 and T - (t - t0) > .3 and int(t * 20) != int((t - dt) * 20) and False: pass
        x = [ev(c, q) for c in C[:2]] if q < Tq else [(p1[i], 0.0, a1[i]) for i in range(2)]
        # height: mirror law. The pad goes down when the ball goes up and up when it comes down, a bit more if the ball is low on energy
        zc = -b[2] - (HIT + PAD + RB); vb = -bv[2]; e = g * zc + vb * vb / 2; k = (1 - E) / (1 + E) * (1 + np.clip(GE * (1 - e / (g * APEX)), -.8, 3))
        L = LEADZ; tz = zc + vb * L - g * L * L / 2; tv = vb - g * L
        if tz < 0 and vb < 0: tz, tv = 0, tv
        x.append((-(HIT - k * tz), k * tv, -k * g)); lo = .5 * np.clip(1 - e / (.8 * g * APEX), 0, 1); x[2] = (x[2][0] + lo, *x[2][1:]); x[2] = (np.clip(x[2][0], -2.4, -.9), x[2][1], x[2][2])
        cmdp = tuple(np.array([y[k_] for y in x]) for k_ in range(3)); pva(v, *cmdp)
        if t - t0 > .2 and T - (t - t0) > HOLD + .25 and t - getattr(v, '_rp', 0) > .1: v._rp = t; plan = replan(t)
    else: pva(v, (P[0], P[1], -1.6), (0, 0, 0), (0, 0, 0))
json.dump(dict(rows=log, hits=th, pad=PAD, rb=RB), open(S.rd / 'juggle.json', 'w')); print('HITS', hits)
v.mode('LAND'); v.wait(lambda: not v.armed(), 30); S.finish()
