"""Plane in wind stronger than its own airspeed: hangs still, then flies backwards. MIN_GROUNDSPEED makes it speed up.
Then it lands into the wind with almost no ground roll. ArduPlane, AUTO mission. -> runs/backwards/flight.BIN"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
s = Sitl('backwards', 'plane', 'plane', [str(AP / 'Tools/autotest/models/plane.parm')], home='-35.363261,149.165230,584,0', speedup=1, inst=1); v = s.launch()
def wind(w): v.setp('SIM_WIND_SPD', w); v.setp('SIM_WIND_DIR', 0)
try:
    setp_all(v, dict(LOG_DISARMED=0, LOG_BITMASK=65535, SIM_WIND_T=2, SIM_WIND_TURB=0, SIM_WIND_TC=5, EK3_WIND_P_NSE=2, EK3_WIND_PSCALE=1, EK3_EAS_I_GATE=1000, ARSPD_WIND_GATE=20, ARSPD_OPTIONS=0, ARSPD_WIND_MAX=0, AIRSPEED_CRUISE=16, AIRSPEED_MIN=11, AIRSPEED_MAX=30, TKOFF_ALT=30, MIN_GROUNDSPEED=0, TECS_SPDWEIGHT=1.2, THR_MAX=100, TRIM_THROTTLE=45, TKOFF_THR_MAX=100, LAND_PITCH_DEG=2))
    print('mission', mission(v, [it(16, 0, 0, 0, fr=0), it(22, 60, 0, 25, p1=12), it(16, 3500, 0, 25), it(16, 6000, 0, 25)]))
    assert v.ready(240); wind(8); v.mode('AUTO'); assert v.arm(120)
    v.wait(lambda: v.ned() and -v.ned()[2] > 23, 60, .02); sleep(v, 6); mark(v, 'cruise')
    wind(16); sleep(v, 14); mark(v, 'hover')
    wind(23); sleep(v, 16); mark(v, 'back')
    print(v.ned()); v.setp('MIN_GROUNDSPEED', 6); mark(v, 'fix'); sleep(v, 26); mark(v, 'fwd'); print(v.ned())
finally: s.finish()
