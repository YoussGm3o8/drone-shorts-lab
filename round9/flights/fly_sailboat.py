"""Short 3: a sailboat told to go straight into the wind. It can't, so it tacks: zig-zags inside a lane
(SAIL_XTRACK_MAX) at the no-go angle, then runs home downwind. ArduRover sailboat mode, SITL 'sailboat'
(Randy Mackay and Peter Hall's model: sail lift/drag from apparent wind, wind vane, mainsail servo).

    python flights/fly_sailboat.py -> runs/sailboat/flight.BIN"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, mission, wait_text, M
s = Sitl('sailboat', 'rover', 'sailboat', defaults=['rover.parm', 'sailboat.parm'], speedup=int(os.environ.get('SPEEDUP', 10)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=0, SIM_WIND_SPD=5, SIM_WIND_DIR=0, SIM_WIND_TURB=0.3,
                     SAIL_XTRACK_MAX=25, SAIL_NO_GO_ANGLE=45, WP_RADIUS=6, MIS_DONE_BEHAVE=0))
    A = M.MAV_FRAME_GLOBAL; F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT
    lat, lon = -35.363261, 149.165230
    up = 350 / 111320.0          # 350 m straight upwind (wind from north)
    print('mission', mission(v, [
        (16, 0, 0, 0, 0, lat, lon, 584, A),
        (16, 0, 0, 0, 0, lat + up, lon, 0, F),
        (16, 0, 0, 0, 0, lat + 0.3 * up, lon + 0.0012, 0, F),
        (16, 0, 0, 0, 0, lat, lon, 0, F)]))
    assert v.ready(240), 'ekf'
    v.mode('AUTO')
    assert v.arm(120), 'arm'
    n0 = len(v.texts)
    ok = wait_text(v, 'Mission Complete', 1800 / s.speedup + 120, n0)
    print('done', ok); v.wait(lambda: False, 3); v.disarm()
finally:
    s.finish()
