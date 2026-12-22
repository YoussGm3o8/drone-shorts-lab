"""Short 10: a glider hanging under a weather balloon, cut away at altitude, pulled out of the dive by ArduPlane's
glider pullup (PUP_*), then glides home. SITL 'glider' model (SIM_Glider.cpp) with the autotest's glider.parm,
set up like the GliderPullup autotest, only higher. The default is 30 km; the short uses 18 km (about 70 minutes of
sim time instead of more than 2 hours):

    TAG=balloon_18000 python flights/fly_balloon.py 18000      -> runs/balloon_18000/flight.BIN"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, servo, mission, wait_text, M
ALT = float(sys.argv[1]) if len(sys.argv) > 1 else 30000.0
HOME = (-35.363262, 149.165237, 584.0)
s = Sitl(os.environ.get('TAG', 'balloon'), 'plane', 'glider', defaults=['glider.parm'], home='%f,%f,%f,0' % HOME, speedup=int(os.environ.get('SPEEDUP', 15)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=1, PUP_ENABLE=1, SERVO6_FUNCTION=0, SERVO10_FUNCTION=156, EK3_IMU_MASK=1, AHRS_OPTIONS=4,
                     ARSPD_OPTIONS=0, ARSPD_WIND_GATE=0, SIM_GLD_BLN_BRST=ALT + 3000,
                     SIM_WIND_SPD=4, SIM_WIND_DIR=250, SIM_WIND_TURB=0.5))
    servo(v, 6, 1000)
    F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT; A = M.MAV_FRAME_GLOBAL
    lat, lon, alt = HOME
    ok = mission(v, [
        (M.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, lat, lon, alt, A),
        (83, ALT, 10, 30, 0, 0, 0, 0, A),                                   # NAV_ALTITUDE_WAIT (param1 AMSL): climb, cut, pullup
        (M.MAV_CMD_NAV_LOITER_TO_ALT, 0, 0, 0, 0, -35.413030, 149.172036, 1500, F),   # as glider-pullup-mission.txt
        (M.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, -35.391115, 149.169040, 250, F),
        (M.MAV_CMD_NAV_LAND, 0, 0, 0, 1, -35.362803, 149.165169, 0, F)])
    print('mission', ok)
    assert v.ready(240), 'ekf'
    v.mode('AUTO')
    assert v.arm(120), 'arm'
    servo(v, 6, 2000); print('balloon lift')
    assert wait_text(v, 'Reached altitude', 6000 / s.speedup + 600), 'alt'
    for txt in ('Start pullup airspeed', 'Pullup airspeed', 'Pullup pitch', 'Pullup level'):
        assert wait_text(v, txt, 600), txt
    assert wait_text(v, 'Loiter to alt complete', 8000 / s.speedup + 600), 'loiter'
    ok = wait_text(v, 'disarmed', 1200)
    print('done', ok)
finally:
    s.finish()
