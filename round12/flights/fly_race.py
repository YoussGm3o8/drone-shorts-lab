"""1 km drag race, three separate runs with the same start signal: quad, VTOL plane, plane. -> runs/race_{quad,vtol,plane}"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
w = sys.argv[1]
if w == 'quad':
    s = Sitl('race_quad', 'copter', 'quad', ['copter.parm'], home=HOME, inst=4); P = dict(WP_SPD=28, WPNAV_SPEED=2800, WPNAV_ACCEL=900, WP_ACC=9, ANGLE_MAX=5500, ATC_ANGLE_MAX=55, WP_SPD_UP=5, PILOT_SPD_UP=5, WP_ACC_Z=3, PSC_JERK_NE=20, PSC_NE_JERK=20)
    m = [it(16, 0, 0, 0, fr=0), it(22, 0, 0, 6), it(16, 1300, 0, 12)]
elif w == 'vtol':
    s = Sitl('race_vtol', 'plane', 'quadplane', ['quadplane.parm'], home=HOME, inst=5); P = dict(AIRSPEED_CRUISE=28, AIRSPEED_MAX=35, Q_WP_SPEED_UP=500, Q_WP_SPD_UP=5, Q_TRANSITION_MS=3000, THR_MAX=100)
    m = [it(16, 0, 0, 0, fr=0), it(84, 0, 0, 10), it(16, 1600, 0, 14)]
else:
    s = Sitl('race_plane', 'plane', 'plane', [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, inst=6); P = dict(AIRSPEED_CRUISE=30, AIRSPEED_MAX=36, THR_MAX=100, TKOFF_THR_MAX=100, TECS_SPDWEIGHT=1)
    m = [it(16, 0, 0, 0, fr=0), it(22, 60, 0, 14, p1=12), it(16, 1600, 0, 14)]
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=0, LOG_BITMASK=65535 | (1 << 17 if w == 'quad' else 0), **P)); print('mission', mission(v, m)); assert v.ready(240)
    if w == 'quad': v.setp('AUTO_OPTIONS', 3)
    v.mode('AUTO')
    if w == 'quad': v.mode('GUIDED'); assert v.arm(90); mark(v, 'go'); v.mode('AUTO')
    else: assert v.arm(120); mark(v, 'go')
    v.wait(lambda: v.ned() and v.ned()[0] > 1020, 150, .02); print(w, v.ned()); sleep(v, 2)
finally: s.finish()
