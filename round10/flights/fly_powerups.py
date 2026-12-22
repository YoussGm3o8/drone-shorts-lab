"""Kart track laps. The same mission is flown five times from a standing start; one more parameter changes each time."""
import sys, math; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
TRACK = [(0, 0), (85, 0), (100, 12), (100, 34), (84, 46), (62, 40), (46, 24), (28, 24), (14, 40), (-14, 46), (-34, 34), (-34, 12), (-20, 0), (12, 0)]
LAPS = [('stock', {}), ('JERK', {'WP_JERK': 15, 'PSC_NE_JERK': 25}), ('ACC', {'WP_ACC': 9, 'ATC_ANGLE_MAX': 60}), ('SPD', {'WP_SPD': 25}), ('MAX', {'WP_SPD': 35, 'WP_ACC': 20, 'WP_JERK': 50, 'PSC_NE_JERK': 50, 'ATC_ANGLE_MAX': 80})]
if __name__ == '__main__':
    k = int(sys.argv[1]); P = {}
    for j in range(k + 1): P.update(LAPS[j][1])
    S, v = copter(f'lap{k}', {'WP_SPD': 10, 'WP_ACC': 2.5, 'AUTO_OPTIONS': 3, 'WP_YAW_BEHAVIOR': 1, **P}, inst=30 + k)
    F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT
    it = [(16, 0, 0, 0, 0, LAT0, LON0, 0, M.MAV_FRAME_GLOBAL_INT), (22, 0, 0, 0, 0, 0, 0, 4, F)]
    for n, e in TRACK[1:]: a, b = ll(n, e); it.append((16, 0, 0, 0, 0, a, b, 4, F))
    a, b = ll(30, 0); it.append((16, 0, 0, 0, 0, a, b, 4, F)); it.append((21, 0, 0, 0, 0, a, b, 0, F))
    assert mission(v, it)
    up(v, 4); sleep(v, 3); mark(v, 'go'); v.c.mav.mission_set_current_send(1, 1, 2); v.mode('AUTO')
    v.wait(lambda: not v.armed(), 200); S.finish()
