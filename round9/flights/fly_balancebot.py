"""Short 5: a two-wheel balance bot. It only stays up by driving its wheels under its own centre of mass, so to
speed up it must first lean forward, and to stop it must roll ahead. Slalom with speed changes.
ArduRover balance bot (Ebin, GSoC 2018), SITL 'balancebot' (inverted pendulum on two wheels).

    python flights/fly_balancebot.py -> runs/balancebot/flight.BIN"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, mission, wait_text, rc, M
s = Sitl('balancebot', 'rover', 'balancebot', defaults=['rover.parm', 'rover-skid.parm', 'balancebot.parm'],
         speedup=int(os.environ.get('SPEEDUP', 5)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=0, WP_RADIUS=0.6, MIS_DONE_BEHAVE=0, RC_OVERRIDE_TIME=-1))
    A = M.MAV_FRAME_GLOBAL; F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT
    lat, lon = -35.363261, 149.165230
    m = 1 / 111320.0; me = m / 0.8152   # metres -> degrees (lon scaled by cos lat)
    def wp(n, e): return (16, 0, 0, 0, 0, lat + n * m, lon + e * me, 0, F)
    def spd(x): return (178, 1, x, -1, 0, 0, 0, 0, F)
    items = [(16, 0, 0, 0, 0, lat, lon, 584, A), spd(0.8), wp(6, 0)]
    for i, n in enumerate(range(10, 34, 4)):        # slalom through cones every 4 m
        items.append(wp(n, 1.6 if i % 2 == 0 else -1.6))
    items += [spd(1.4), wp(48, 0), spd(0.6), wp(52, 3), wp(48, 6), spd(1.2), wp(20, 6), wp(4, 3)]
    print('mission', mission(v, items))
    assert v.ready(240), 'ekf'
    rc(v, ch1=1500, ch3=1500)
    v.mode('MANUAL')
    assert v.arm(120), 'arm'
    v.wait(lambda: False, 6 / s.speedup)
    v.mode('AUTO')
    n0 = len(v.texts)
    ok = wait_text(v, 'Mission Complete', 600 / s.speedup + 120, n0)
    print('done', ok); v.wait(lambda: False, 3); v.disarm()
finally:
    s.finish()
