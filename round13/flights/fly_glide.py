"""motor off at 60 m, hold one airspeed until the water.  python fly_glide.py tag SPEED HEADWIND"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
tag, spd, wind = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); F = '../../flights/slim.json'
s = Sitl(tag, 'plane', f'plane:{F}', [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, speedup=float(os.environ.get('SPEED', 2)), inst=int(os.environ.get('INST', 1)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=0, LOG_BITMASK=65535, SIM_WIND_TURB=0, SIM_WIND_T=1, SIM_WIND_SPD=wind, SIM_WIND_DIR=0, AIRSPEED_CRUISE=14, TKOFF_THR_MAX=70, AIRSPEED_MIN=6, AIRSPEED_MAX=30, TKOFF_ALT=30, THR_MAX=60, TECS_SPDWEIGHT=2, STALL_PREVENTION=0, TECS_SINK_MAX=12, PTCH_LIM_MIN_DEG=-25, WP_RADIUS=20))
    v.ready(240)
    mission(v, [it(16,0,0,0,fr=0), it(22,60,0,30,p1=12), it(16,900,0,63), it(16,9000,0,63)])
    v.mode('AUTO'); assert v.arm(120)
    v.wait(lambda: v.ned() and v.ned()[0] > 2500, 400, .02); v.setp('AIRSPEED_CRUISE', spd); v.setp('SIM_ENGINE_FAIL', 4); v.setp('THR_MAX', 0); mark(v, 'off')
    x0 = v.ned(); t0 = now(v); v.wait(lambda: v.ned()[2] > -1, 300, .02); x1 = v.ned(); mark(v, 'end')
    print('GLIDE', spd, wind, 'from', x0, 'dist', round(x1[0] - x0[0], 1), 'time', round(now(v) - t0, 1), 'ratio', round((x1[0] - x0[0]) / (x1[2] - x0[2]), 2)); sleep(v, 1)
finally: s.finish()
