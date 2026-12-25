"""runway runs north. The wind blows from the west (or from the north with DIR 0).  python fly_crab.py tag WIND DIR"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
tag, wind, wd = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); kv = dict((k, float(x)) for k, x in (a.split('=') for a in sys.argv[4:]))
s = Sitl(tag, 'plane', 'plane', [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, speedup=float(os.environ.get('SPEED', 2)), inst=int(os.environ.get('INST', 1)))
v = s.launch()
try:
    setp_all(v, {**dict(LOG_DISARMED=0, LOG_BITMASK=65535, SIM_WIND_TURB=0, SIM_WIND_T=1, SIM_WIND_SPD=0, SIM_WIND_DIR=wd, AIRSPEED_CRUISE=20, AIRSPEED_MIN=12, AIRSPEED_MAX=30, TKOFF_ALT=30, THR_MAX=100, LAND_FLARE_SEC=2, LAND_FLARE_ALT=3, LAND_PITCH_DEG=2, TECS_LAND_ARSPD=17, WP_RADIUS=60, NAVL1_PERIOD=14), **kv})
    v.ready(240)
    mission(v, [it(16,0,0,0,fr=0), it(22,60,0,30,p1=12), it(16,300,300,45), it(16,-600,300,45), it(16,-600,0,45), it(16,-330,0,30), it(21,0,0,0)])
    v.mode('AUTO'); assert v.arm(120)
    v.wait(lambda: v.ned() and -v.ned()[2] > 25, 60, .02)
    for w in range(1, int(wind) + 1): v.setp('SIM_WIND_SPD', w); sleep(v, .4)
    v.setp('SIM_WIND_SPD', wind)
    v.wait(lambda: not v.armed(), 300); sleep(v, 1)
    print('END', v.ned(), v.texts[-8:])
finally: s.finish()
