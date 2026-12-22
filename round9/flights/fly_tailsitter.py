"""Short 6: a flying wing with four motors that takes off standing on its tail, tips over to fly as a plane, then
stands back up to land. ArduPlane's copter tailsitter (Q_TAILSIT_MOTMX, no control surfaces: every move is motor
thrust), SITL 'quadplane-copter_tailsitter'.

    python flights/fly_tailsitter.py -> runs/tailsitter/flight.BIN"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, mission, wait_text, rc, M
s = Sitl('tailsitter', 'plane', 'quadplane-copter_tailsitter', defaults=['quadplane.parm', 'quadplane-copter_tailsitter.parm'],
         speedup=int(os.environ.get('SPEEDUP', 5)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=0))
    assert v.ready(240), 'ekf'
    F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT; A = M.MAV_FRAME_GLOBAL
    lat, lon = -35.363262, 149.165237
    d = 0.0018
    print('mission', mission(v, [
        (16, 0, 0, 0, 0, lat, lon, 584, A),
        (M.MAV_CMD_NAV_VTOL_TAKEOFF, 0, 0, 0, 0, lat, lon, 30, F),
        (16, 0, 0, 0, 0, lat + d, lon, 40, F),
        (16, 0, 0, 0, 0, lat + d, lon + 2 * d, 45, F),
        (16, 0, 0, 0, 0, lat - d, lon + 2 * d, 45, F),
        (16, 0, 0, 0, 0, lat - d, lon, 40, F),
        (M.MAV_CMD_NAV_VTOL_LAND, 0, 0, 0, 0, lat, lon, 0, F)]))
    assert v.ready(240), 'ekf'
    setp_all(v, dict(RC_OVERRIDE_TIME=-1))
    rc(v, ch1=1500, ch2=1500, ch3=1000, ch4=1500)
    v.mode('QHOVER')
    assert v.arm(120), 'arm'
    rc(v, ch3=1750)                       # climb on the stick in QHOVER, like a pilot's VTOL takeoff
    print('climb', v.wait(lambda: v.get('GLOBAL_POSITION_INT') and v.get('GLOBAL_POSITION_INT').relative_alt > 28000, 200 / s.speedup + 30))
    rc(v, ch3=1500)
    v.c.mav.mission_set_current_send(v.c.target_system, v.c.target_component, 2)
    v.mode('AUTO')
    ok = v.wait(lambda: not v.armed(), 900 / s.speedup + 120)
    print('landed', ok); v.wait(lambda: False, 2)
finally:
    s.finish()
