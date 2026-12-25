"""deepstall landing into a paddling pool at n=300.  python fly_pool.py tag WIND PARAM=VAL ..."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
tag, wind = sys.argv[1], float(sys.argv[2]); kv = dict((k, float(x)) for k, x in (a.split('=') for a in sys.argv[3:]))
ALT = kv.pop('ALT', 40)
s = Sitl(tag, 'plane', 'plane:../../flights/' + os.environ.get('MODEL', 'deep.json'), [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, speedup=float(os.environ.get('SPEED', 2)), inst=int(os.environ.get('INST', 1)))
v = s.launch()
try:
    setp_all(v, {**dict(LOG_DISARMED=0, LOG_BITMASK=65535, SIM_WIND_TURB=0, SIM_WIND_SPD=wind, SIM_WIND_DIR=0, AIRSPEED_CRUISE=16, AIRSPEED_MIN=11, AIRSPEED_MAX=28, TKOFF_ALT=30, THR_MAX=100,
        WP_LOITER_RAD=70, LAND_TYPE=1, LAND_DS_ELEV_PWM=1900, YAW_RATE_ENABLE=0), **kv})
    # ARMING needs a second launch for LAND_TYPE
    v = restart(s); v.ready(240); setp_all(v, kv)
    mission(v, [it(16,0,0,0,fr=0), it(22,60,0,30,p1=12), it(16,300,-250,ALT), it(21,300,0,ALT)])
    v.mode('AUTO'); assert v.arm(120)
    n0 = len(v.texts); v.wait(lambda: any('Entry' in t for _, t in v.texts[n0:]), 300, .02); mark(v, 'stall')
    v.wait(lambda: not v.armed() or (v.ned() and v.ned()[2] > -.35), 60, .02); mark(v, 'down'); sleep(v, 3)
    print('LANDED', [round(x, 2) for x in v.ned()], [t for _, t in v.texts[n0:] if 'eep' in t])
finally: s.finish()
