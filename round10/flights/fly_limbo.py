"""Limbo: GUIDED passes under a bar at N=14. Height comes from a downward rangefinder. Each pass has its own
height, speed and acceleration, so the log shows how much taller the drone gets when it leans."""
import sys, math; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
import numpy as np
tag = sys.argv[1] if len(sys.argv) > 1 else 'limbo'; only = sys.argv[2].split(',') if len(sys.argv) > 2 else None
S, v = copter(tag, {'RNGFND1_TYPE': 1, 'RNGFND1_MIN': 0, 'RNGFND1_MAX': 40, 'RNGFND1_SCALING': 12, 'RNGFND1_PIN': 0, 'RNGFND1_GNDCLR': 0,
    'SIM_SONAR_SCALE': 12, 'EK3_SRC1_POSZ': 2, 'WP_ACC': 9, 'WP_SPD': 15, 'ATC_ANGLE_MAX': 50, 'WP_JERK': 20, 'PSC_NE_JERK': 20,
    'WP_SPD_DN': 1.5, 'EK3_RNG_M_NSE': 0.05, 'EK3_SRC1_VELZ': 0, 'SIM_BARO_RND': 0, 'GUID_TIMEOUT': 3}, inst=int(sys.argv[3]) if len(sys.argv) > 3 else 1, reboot=True)
v.cmd(M.MAV_CMD_SET_MESSAGE_INTERVAL, M.MAVLINK_MSG_ID_SIM_STATE, 20000); v.wait(lambda: v.get('SIM_STATE') is not None, 10); alt0 = v.get('SIM_STATE').alt
feet = lambda: v.get('SIM_STATE').alt - alt0        # true height of the feet over the sand, to take out the offset of the height estimate
up(v, 1.6)
v.cmd(M.MAV_CMD_SET_MESSAGE_INTERVAL, M.MAVLINK_MSG_ID_RANGEFINDER, 20000); v.wait(lambda: v.get('RANGEFINDER') is not None, 10); [v.pump(.02) for _ in range(50)]
off = float(np.mean([(v.pump(.02), v.get('RANGEFINDER').distance - feet())[1] for _ in range(100)])); print('sensor offset', round(off, 3), flush=True)
BAR = 14.0
rng = lambda: v.get('RANGEFINDER').distance - off   # what the drone's own height sensor says, taken from the feet
def run(p0, p1, z, vmax, acc, t_hold=0, h=None):
    """trapezoid along north at height z (m above ground)"""
    L = abs(p1 - p0); sg = 1 if p1 > p0 else -1; ta = vmax / acc
    if acc * ta * ta > L: ta = math.sqrt(L / acc); vmax = acc * ta
    T = 2 * ta + (L - acc * ta * ta) / vmax; t0 = now(v)
    while True:
        t = now(v) - t0
        if t > T + 0.8 + t_hold: break
        if t < ta: s, sp, a = .5 * acc * t * t, acc * t, acc
        elif t < T - ta: s, sp, a = .5 * acc * ta * ta + vmax * (t - ta), vmax, 0
        elif t < T: r = T - t; s, sp, a = L - .5 * acc * r * r, acc * r, -acc
        else: s, sp, a = L, 0, 0
        if h is not None: z = min(max(z + .02 * .9 * (h - rng()), h - .3), h + .3)      # a slow second loop: trim the ordered height with the height sensor
        pva(v, (p0 + sg * s, 0, -z), (sg * sp, 0, 0), (sg * a, 0, 0)); v.pump(0.02)
# below: name, height of the feet over the sand (m), top speed, acceleration
def lower(z0, z1, T):
    t0 = now(v)
    while (t := now(v) - t0) < T: u = t / T; pva(v, (0, 0, -(z0 + (z1 - z0) * u * u * (3 - 2 * u))), (0, 0, (z0 - z1) / T * 6 * u * (1 - u)), (0, 0, 0)); v.pump(0.02)
PASS = [('R1', 0.80, 5.0, 4.0), ('R2', 0.36, 5.0, 4.0), ('R3', 0.12, 11.0, 7.0), ('R4', 0.12, 2.5, 1.2), ('R5', 0.08, 2.0, 0.8), ('R6', 0.055, 1.6, 0.6)]
for nm, h, vm, ac in PASS:
    if only and nm not in only: continue
    run(v.ned()[0], v.ned()[0] + .01, 1.2, 1, 1, .5); lower(1.2, .45, 2.2); run(0, .01, .45, 1, 1, 2)
    if h < .5: run(0, .01, .45, 1, 1, 3, h=.45); z = -v.ned()[2] + h - rng(); lower(-v.ned()[2], z, 3); run(0, .01, z, 1, 1, 5, h=h); z = v.ned()[2] * -1 + h - rng()
    else: z = h; lower(.45, z, 2.2); run(0, 0.01, z, 1, 1, 1.5)
    print(nm, 'feet', round(feet(), 3), 'ordered', h, 'target', round(z, 3), flush=True); mark(v, nm + ' go'); run(0, 28, z, vm, ac, 1.5, h=h if h < .5 and vm < 6 else None); mark(v, nm + ' end')
    run(28, 28.01, 1.6, 1, 1, 1.5); run(28, 0, 1.6, 9, 4, .5)
v.mode('LAND'); v.wait(lambda: not v.armed(), 40); S.finish()
