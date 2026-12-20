"""A small drone show and a collective return-home plan for it.

World frame is ENU in metres, origin at the centre of the takeoff grid, audience to the south.
The show: 25 drones take off from a 5x5 grid, the grid lifts and tilts up into a wall facing the
audience, the wall morphs into a ring, the ring spins. Every motion is collision-free by construction
or checked (see check()).

The return-home plan is my own simple recreation of the idea in Skybrush's Collective RTH docs
(three phases: preparation, slowdown along the show paths, coordinated return and land). It is not
Skybrush's planner, which ships in Skybrush Live Pro. Here each drone flies a straight line from where
the slowed show stopped it to a point above its own takeoff spot, then lands, and each one's start is
delayed just enough that every pair stays at least MIN_DIST apart the whole way."""
import numpy as np
from scipy.optimize import linear_sum_assignment

N = 25; SP = 3.0
HOME = np.array([[(c - 2) * SP, (r - 2) * SP, 0.0] for r in range(5) for c in range(5)])
Z0 = 2.0                       # everyone takes off to 2 m first (GUIDED takeoff), then the show clock starts
WALL_C = np.array([0.0, 25.0, 22.0]); RING_R = 12.0
T_LIFT, T_TILT, T_MORPH = 6.0, 18.0, 25.0   # phase ends (show seconds)
OMEGA = 2 * np.pi / 30.0       # ring spin, rad/s (2.5 m/s at the rim)
T_TRIG = 39.0                  # RTH trigger (show seconds)
T_PREP = 1.5; T_SLOW = 4.0     # collective RTH: preparation, then slowdown to a stop
MIN_DIST = 2.0; VH = 4.0; VV = 2.0; ACC = 1.5; NAV_ALT = 4.0; LAND_V = 0.5

def ss(x):
    x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)

def wall_pt(i, th, c):
    x, y = HOME[i, 0], HOME[i, 1]
    return np.array([x, c[1] + y * np.cos(th), c[2] + y * np.sin(th)])

# ring slots: assign wall points to ring points (min total squared distance, Hungarian)
WALL = np.array([wall_pt(i, np.pi / 2, WALL_C) for i in range(N)])
ANG0 = np.linspace(0, 2 * np.pi, N, endpoint=False) + np.pi / 2
RING0 = WALL_C + RING_R * np.c_[np.cos(ANG0), np.zeros(N), np.sin(ANG0)]
_, SLOT = linear_sum_assignment(((WALL[:, None] - RING0[None]) ** 2).sum(-1))
COL = np.array([[0.5 + 0.5 * np.cos(a), 0.5 + 0.5 * np.cos(a - 2.1), 0.5 + 0.5 * np.cos(a + 2.1)] for a in ANG0[SLOT]])  # LED colour by ring slot

def spin_angle(t):
    """ring angle: eases in over 3 s then constant OMEGA."""
    t = np.asarray(t, float); u = np.clip(t - T_MORPH, 0, None)
    ramp = 3.0
    return np.where(u < ramp, OMEGA * u * u / (2 * ramp), OMEGA * (u - ramp / 2))

def show(t):
    """positions (N,3) at show time t."""
    t = float(t)
    if t <= 0: return HOME + [0, 0, Z0]
    if t < T_LIFT:
        return HOME + [0, 0, Z0 + (10.0 - Z0) * ss(t / T_LIFT)]
    if t < T_TILT:
        s = ss((t - T_LIFT) / (T_TILT - T_LIFT)); c = np.array([0, 0, 10.0]) * (1 - s) + WALL_C * s
        return np.array([wall_pt(i, s * np.pi / 2, c) for i in range(N)])
    if t < T_MORPH:
        s = ss((t - T_TILT) / (T_MORPH - T_TILT)); return WALL * (1 - s) + RING0[SLOT] * s
    a = ANG0[SLOT] + spin_angle(t)
    return WALL_C + RING_R * np.c_[np.cos(a), np.zeros(N), np.sin(a)]

def vel(f, t, h=0.02): return (f(t + h) - f(t - h)) / (2 * h)

# ---------------- collective RTH: slowdown ----------------
def show_clock(t):
    """show time as it runs during a collective RTH: normal until T_TRIG + T_PREP, then its rate falls
    linearly from 1 to 0 over T_SLOW (so drones decelerate along their own show paths)."""
    t0 = T_TRIG + T_PREP
    if t <= t0: return t
    u = min(t - t0, T_SLOW); return t0 + u - u * u / (2 * T_SLOW)
def clock_rate(t):
    t0 = T_TRIG + T_PREP
    if t <= t0: return 1.0
    return max(0.0, 1 - (t - t0) / T_SLOW)
T_STOP = T_TRIG + T_PREP + T_SLOW
STOP = show(show_clock(T_STOP))

# ---------------- collective RTH: return ----------------
def profile(dist, vmax, acc=ACC):
    """trapezoid: returns duration and s(t)."""
    ta = vmax / acc; da = 0.5 * acc * ta * ta
    if 2 * da > dist: ta = np.sqrt(dist / acc); vmax = acc * ta; da = dist / 2
    tc = (dist - 2 * da) / vmax; T = 2 * ta + tc
    def s(t):
        t = np.clip(t, 0, T)
        return np.where(t < ta, 0.5 * acc * t * t, np.where(t < ta + tc, da + vmax * (t - ta), dist - 0.5 * acc * (T - t) ** 2))
    return T, s

def leg(p0, p1):
    d = p1 - p0; L = np.linalg.norm(d)
    if L < 1e-6: return 0.0, (lambda t: np.tile(p0, (np.size(t), 1)))
    u = d / L; vmax = min(VH / max(np.hypot(u[0], u[1]), 1e-6), VV / max(abs(u[2]), 1e-6))
    T, s = profile(L, vmax)
    return T, (lambda t: p0 + np.outer(s(t), u))

def drone_path(i, delay):
    """hold at STOP for delay, straight to NAV_ALT above home, then land vertically at LAND_V."""
    A = HOME[i] + [0, 0, NAV_ALT]
    T1, f1 = leg(STOP[i], A); T2 = NAV_ALT / LAND_V
    def f(t):
        t = np.atleast_1d(np.asarray(t, float)) - delay
        out = np.tile(STOP[i], (len(t), 1)).astype(float)
        m = (t > 0) & (t <= T1); out[m] = f1(t[m])
        m2 = t > T1; out[m2] = HOME[i] + np.c_[np.zeros(m2.sum()), np.zeros(m2.sum()), np.clip(NAV_ALT - (t[m2] - T1) * LAND_V, 0, None)]
        return out
    return f, delay + T1, delay + T1 + T2

def plan(dt=0.1, step=0.25, max_delay=30.0, horizon=90.0):
    """greedy prioritised planning: shortest legs first, each start delayed until it clears everyone planned so far.
    If a drone can't clear (someone's path runs through the spot where it waits), it moves to the front of the order and we start over."""
    order = list(np.argsort([np.linalg.norm(STOP[i] - HOME[i] - [0, 0, NAV_ALT]) for i in range(N)]))
    tt = np.arange(0, horizon, dt)
    for attempt in range(200):
        traj = {}; done = {}; failed = None
        for i in order:
            d = 0.0
            while d <= max_delay:
                f, t_nav, t_land = drone_path(i, d); P = f(tt)
                if all(np.min(np.linalg.norm(P - traj[j], axis=1)) >= MIN_DIST for j in traj): break
                d += step
            if d > max_delay: failed = i; break
            traj[i] = P; done[i] = (d, t_nav, t_land)
        if failed is None: return done
        order.remove(failed); order.insert(0, failed)
    raise RuntimeError('no plan')

def rth_track(i, plan_):
    d, _, _ = plan_[i]; f, _, _ = drone_path(i, d); return f

def check(f, t0, t1, dt=0.05):
    tt = np.arange(t0, t1, dt); P = np.array([f(t) for t in tt])
    D = np.linalg.norm(P[:, :, None] - P[:, None], axis=-1); D[:, np.arange(N), np.arange(N)] = 1e9
    k = np.unravel_index(np.argmin(D), D.shape); return float(D.min()), float(tt[k[0]])

if __name__ == '__main__':
    print('show min distance', check(show, 0, T_TRIG + 10))
    print('slowdown min distance', check(lambda t: show(show_clock(t)), T_TRIG, T_STOP))
    pl = plan()
    ends = [pl[i][2] for i in range(N)]
    print('delays', np.round([pl[i][0] for i in range(N)], 2))
    print('all landed', max(ends), 's after stop')
    tr = [rth_track(i, pl) for i in range(N)]
    print('rth min distance', check(lambda t: np.array([tr[i](t)[0] for i in range(N)]), 0, max(ends), 0.1))
