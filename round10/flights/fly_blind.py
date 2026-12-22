"""Dead reckoning home with the copter-deadreckon-home applet. args: wind m/s, wind dir (from), instance, tag. GPS is jammed within R metres of the island and comes back outside it"""
import sys, math; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
w, wd = float(sys.argv[1]), float(sys.argv[2]); inst = int(sys.argv[3])
S = Sitl(sys.argv[4], 'copter', 'quad', ['copter.parm'], home=HOME, inst=inst, scripts=[AP / 'libraries/AP_Scripting/applets/copter-deadreckon-home.lua'])
v = S.launch(); setp_all(v, {'SCR_ENABLE': 1, 'SCR_HEAP_SIZE': 200000, 'SIM_WIND_DIR': wd, 'SIM_WIND_SPD': 0, 'SIM_WIND_T': 1, 'SIM_WIND_TURB': .3, 'LOG_BITMASK': 65535 | 1 << 17}); time.sleep(2)
v = S.restart(); v.wait(lambda: False, 6)
D = 150
setp_all(v, {'DR_ENABLE': 1, 'DR_ENABLE_DIST': 50, 'DR_FLY_ANGLE': 15, 'DR_FLY_TIMEOUT': 60, 'DR_NEXT_MODE': 6, 'RTL_ALT_M': 12, 'RTL_SPEED_MS': 8, 'DR_FLY_ALT_MIN': 0, 'WP_SPD': 12, 'WP_ACC': 4, 'EK3_DRAG_BCOEF_X': 9.5, 'EK3_DRAG_BCOEF_Y': 9.5, 'EK3_DRAG_MCOEF': 0.082, 'FS_EKF_ACTION': 0, 'FS_DR_ENABLE': 0})
assert v.ready(240); up(v, 12); v.setp('SIM_WIND_SPD', w)
for n, e in [(60, 25), (D, 0)]:
    for _ in range(3): v.goto_ned(n, e, -12); v.pump(.02)
    v.wait(lambda: dist(v, n, e) < 1.5, 90)
sleep(v, 25 if w else 5); mark(v, 'gps off'); v.setp('SIM_GPS1_ENABLE', 0)
wait_text(v, 'dead', 20)
R = 95
v.wait(lambda: (lambda q: math.hypot((q.lat / 1e7 if abs(q.lat) > 1e4 else q.lat) - ll(D, 0)[0], ((q.lng / 1e7 if abs(q.lng) > 1e4 else q.lng) - ll(D, 0)[1]) * .8155) * 111319.5 > R)(v.get('SIMSTATE')), 60)
mark(v, 'gps back'); v.setp('SIM_GPS1_ENABLE', 1)
v.wait(lambda: not v.armed(), 200); S.finish()
