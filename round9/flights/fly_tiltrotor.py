"""Short 8: a tiltrotor takes off like a quadcopter, swings its two front motors forward and flies on as a plane, then
swings them back up to land. ArduPlane QuadPlane with Q_TILT_ENABLE (SITL 'quadplane-tilt': X quad, motors 1 and 3
tilt, the back two stop in forward flight). Mission: VTOL takeoff, a 60 m box, VTOL land at home.

    python flights/fly_tiltrotor.py -> runs/tiltrotor/flight.BIN"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, mission, wait_text
LAT0, LON0 = -35.363261, 149.165230
def ll(n, e): return LAT0 + n / 111320.0, LON0 + e / (111320.0 * math.cos(math.radians(LAT0)))
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
s = Sitl('tiltrotor', 'plane', 'quadplane-tilt', defaults=['quadplane.parm', 'quadplane-tilt.parm'], speedup=int(os.environ.get('SPEEDUP', 5)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=0))
    items = [it(16, 0, 0, 0, fr=0), it(84, 0, 0, 40), it(16, 450, 0, 60), it(16, 450, 350, 60), it(16, -50, 350, 60),
             it(16, -150, 0, 60), it(85, 0, 0, 0)]
    print('mission', mission(v, items))
    assert v.ready(240), 'ekf'
    v.mode('AUTO'); assert v.arm(120), 'arm'
    n0 = len(v.texts)
    ok = v.wait(lambda: not v.armed(), 900 / s.speedup + 120)
    v.wait(lambda: False, 3)
    print('done', ok, [t for _, t in v.texts[n0:]])
finally:
    s.finish()
