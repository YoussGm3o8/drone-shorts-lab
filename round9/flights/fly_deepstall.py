"""Short 7: a plane lands by stalling on purpose. LAND_TYPE 1 (AP_Landing_Deepstall): it flies a downwind leg, turns
into wind, then pins the elevator full up (LAND_DS_ELEV_PWM) and drops almost vertically onto the spot, steering
with the ailerons. SITL 'plane' model, the DeepStall autotest's mission and parameters.

    python flights/fly_deepstall.py -> runs/deepstall/flight.BIN"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, mission, wpl, wait_text, AP
s = Sitl('deepstall', 'plane', 'plane', defaults=[str(AP / 'Tools/autotest/models/plane.parm')], speedup=int(os.environ.get('SPEEDUP', 5)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=0, LAND_TYPE=1, LAND_DS_ELEV_PWM=1661, RTL_AUTOLAND=1,
                     SIM_WIND_SPD=float(os.environ.get('WIND', 4)), SIM_WIND_DIR=180))
    print('mission', mission(v, wpl(AP / 'Tools/autotest/ArduPlane_Tests/DeepStall/plane-deepstall-relative-mission.txt')))
    assert v.ready(240), 'ekf'
    v.mode('AUTO')
    assert v.arm(120), 'arm'
    v.rec_types |= {'DEEPSTALL'}
    ok = v.wait(lambda: v.get('DEEPSTALL') is not None and v.get('DEEPSTALL').stage == 6, 900 / s.speedup + 120)
    print('stage land', ok)
    v.wait(lambda: not v.armed(), 600 / s.speedup + 60)
    v.wait(lambda: False, 3)
finally:
    s.finish()
