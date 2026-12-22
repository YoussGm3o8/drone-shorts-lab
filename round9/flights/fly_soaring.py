"""Short 9: a motor glider finds a thermal on its own and climbs in it with the motor off. AP_Soaring's thermal
estimator (an extended Kalman filter on the vario: strength, radius and position of a Gaussian thermal) switches AUTO
to THERMAL, circles to SOAR_ALT_MAX, then carries on the mission. SITL 'plane-soaring' with the Soaring autotest's
setup (SIM_THML_SCENARI 1 puts thermals over CMAC).

    python flights/fly_soaring.py -> runs/soaring/flight.BIN"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, mission, wpl, rc, wait_text, AP
s = Sitl('soaring', 'plane', 'plane-soaring', defaults=[str(AP / 'Tools/autotest/models/plane.parm'), 'plane-soaring.parm'],
         speedup=int(os.environ.get('SPEEDUP', 8)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=0, SOAR_VSPEED=0.55, SOAR_MIN_THML_S=25, RC_OVERRIDE_TIME=-1))
    print('mission', mission(v, wpl(AP / 'Tools/autotest/ArduPlane_Tests/Soaring/CMAC-soar.txt')))
    rc(v, ch7=1900)                                    # RC7_OPTION 88: soaring enabled
    v.cmd(224, 1)                                      # MAV_CMD_DO_SET_MISSION_CURRENT 1, as the autotest
    assert v.ready(240), 'ekf'
    v.mode('AUTO')
    assert v.arm(120), 'arm'
    hb = lambda: v.get('HEARTBEAT')
    TH = v.c.mode_mapping()['THERMAL']; AU = v.c.mode_mapping()['AUTO']
    n = 0
    for k in range(int(os.environ.get('THERMALS', 2))):
        ok = v.wait(lambda: hb().custom_mode == TH, 900 / s.speedup + 60); print('thermal', k, ok)
        ok = v.wait(lambda: hb().custom_mode == AU, 900 / s.speedup + 60); print('auto again', ok)
    v.wait(lambda: False, 60 / s.speedup)
    v.mode('RTL'); v.wait(lambda: False, 120 / s.speedup)
finally:
    s.finish()
