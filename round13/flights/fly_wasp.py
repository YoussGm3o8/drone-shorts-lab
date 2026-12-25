"""a wasp has walled up the airspeed tube: it holds the air pressure of the ground.  python fly_wasp.py tag OPTIONS"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
tag, opt = sys.argv[1], int(sys.argv[2]); wasp = '--clean' not in sys.argv; EX = {a.split('=')[0]: float(a.split('=')[1]) for a in sys.argv if '=' in a}
s = Sitl(tag, 'plane', 'plane', [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, speedup=float(os.environ.get('SPEED', 1)), inst=int(os.environ.get('INST', 1)))
v = s.launch(); v.rec_types |= {'SCALED_PRESSURE'}
try:
    setp_all(v, dict(LOG_DISARMED=0, LOG_BITMASK=65535, SIM_WIND_TURB=0, SIM_WIND_SPD=3, SIM_WIND_DIR=0, AIRSPEED_CRUISE=16, AIRSPEED_MIN=11, AIRSPEED_MAX=28, TKOFF_ALT=30, THR_MAX=100, ARSPD_OPTIONS=opt, AHRS_EKF_TYPE=3, EK3_ENABLE=1) | EX)
    v.ready(240); sleep(v, 5); P0 = v.get('SCALED_PRESSURE').press_abs * 100 if v.get('SCALED_PRESSURE') else None; print('ground pressure', P0)
    if wasp: setp_all(v, dict(SIM_ARSPD_FAILP=P0, SIM_ARSPD_PITOT=0))
    mission(v, [it(16,0,0,0,fr=0), it(22,60,0,30,p1=12), it(16,1200,0,120), it(16,2500,0,120)])
    v.mode('AUTO'); assert v.arm(120)
    v.wait(lambda: v.ned() and -v.ned()[2] > 25, 60, .02)
    v.wait(lambda: v.ned() and -v.ned()[2] < 3, 90, .02); mark(v, 'end'); sleep(v, 2)
    print('END', v.ned(), v.texts[-12:])
finally: s.finish()
