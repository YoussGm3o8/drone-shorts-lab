"""Short 10: same rover, same hedge maze, two of ArduPilot's path planners (Randy Mackay, 2019). Run 1: BendyRuler
(OA_TYPE 1) only looks a few metres ahead and bends its heading away from hedges. Run 2: Dijkstra (OA_TYPE 2)
builds a visibility graph of every fence corner and plans the whole route before it moves. Hedges are polygon
exclusion fences. SITL 'rover'.

    python flights/fly_maze.py -> runs/maze_bendy/flight.BIN and runs/maze_dijkstra/flight.BIN"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib9')); sys.path.insert(0, HERE)
from sitl import Sitl, setp_all, fence, mission, wait_text, M
from maze import FENCE, START, GOAL
lat0, lon0 = -35.363261, 149.165230
ml = 1 / 111320.0; me = ml / math.cos(math.radians(lat0))
only = sys.argv[1:] or ['bendy', 'dijkstra']
for name, oa in (('bendy', 1), ('dijkstra', 2)):
    if name not in only: continue
    s = Sitl('maze_' + name, 'rover', 'rover', defaults=['rover.parm'], speedup=int(os.environ.get('SPEEDUP', 5)))
    v = s.launch()
    try:
        setp_all(v, dict(LOG_DISARMED=0, AVOID_ENABLE=3, OA_TYPE=oa, FENCE_MARGIN=0,
                         OA_MARGIN_MAX=1.5, OA_BR_LOOKAHEAD=8, WP_RADIUS=2, WP_SPEED=3, CRUISE_SPEED=3, FENCE_ENABLE=0))
        print('fence', fence(v, [('in', FENCE)], lat0, lon0))
        # no restart needed: polygon fences load live
        F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT
        print('mission', mission(v, [(16, 0, 0, 0, 0, lat0, lon0, 584, M.MAV_FRAME_GLOBAL),
                                     (16, 0, 0, 0, 0, lat0 + GOAL[0] * ml, lon0 + GOAL[1] * me, 0, F)]))
        assert v.ready(240), 'ekf'
        v.setp('FENCE_ENABLE', 1)
        v.mode('AUTO')
        assert v.arm(120), 'arm'
        n0 = len(v.texts)
        ok = wait_text(v, 'Mission Complete', 400 / s.speedup + 60, n0)
        print(name, 'done', ok); v.wait(lambda: False, 2); v.disarm()
    finally:
        s.finish()
