"""Upside-down lawn mowing. ArduCopter's traditional heli firmware flips over in AUTO when the mission runs
DO_AUX_FUNCTION 43 (INVERTED), then flies the mission upside down with negative collective. The path draws a face."""
import sys, math; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT; ALT = float(sys.argv[1]) if len(sys.argv) > 1 else 1.6; SPD = 5
def face():
    """(kind, points) in metres: ring, two eyes, smile. x = east, y = north; centre 25 m north of home"""
    c = lambda r, a0, a1, n, cx=0, cy=0: [(cx + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.cos(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    return [c(12, 180, 545, 30), c(6.6, 118, 242, 12), c(1.0, 180, 545, 6, -4.2, 3.6), c(1.0, 180, 545, 6, 4.2, 3.6)]
CN = 25
if __name__ == '__main__':
    S = Sitl('mow', 'heli', 'heli', ['copter-heli.parm'], home=HOME, inst=45); v = S.launch()
    setp_all(v, {'LOG_BITMASK': 65535 | 1 << 17, 'RC_OVERRIDE_TIME': -1, 'H_COL_MIN': 1260, 'H_COL_ANG_MIN': -12, 'H_COL_ZERO_THRST': 0, 'H_COL_LAND_MIN': -2, 'WP_SPD': SPD, 'WP_ACC': 3, 'WP_RADIUS_M': .6,
                 'WP_SPD_UP': 3, 'WP_SPD_DN': 2.5, 'WP_YAW_BEHAVIOR': 1, 'AUTO_OPTIONS': 3})
    v = restart(S); rc(v, ch3=1000, ch8=1000); assert v.ready(240)
    it = [(16, 0, 0, 0, 0, LAT0, LON0, 0, M.MAV_FRAME_GLOBAL_INT), (22, 0, 0, 0, 0, 0, 0, 14, F)]
    def wp(e, n, z, hold=0): a, b = ll(n + CN, e); it.append((16, hold, 0, 0, 0, a, b, z, F))
    aux = lambda f, p: it.append((218, f, p, 0, 0, 0, 0, 0, F))
    wp(0, -12, 14, 2); aux(43, 2); wp(0, -12, 14.1, 5)
    for st in face():
        wp(*st[0], 5); wp(*st[0], ALT)
        for q in st[1:]: wp(*q, ALT)
        wp(*st[-1], 5)
    wp(0, -12, 14, 2); aux(43, 0); wp(0, -12, 14.1, 5); a, b = ll(0, 0); it.append((21, 0, 0, 0, 0, a, b, 0, F))
    assert mission(v, it), 'mission'
    v.mode('LOITER'); assert v.arm(120); rc(v, ch3=1000, ch8=2000); sleep(v, 22); v.mode('GUIDED'); rc(v, ch3=1500, ch8=2000)
    assert v.takeoff(14) or v.wait(lambda: -v.ned()[2] > 12, 60); mark(v, 'go'); v.c.mav.mission_set_current_send(1, 1, 2); v.mode('AUTO')
    v.wait(lambda: not v.armed(), 260); S.finish()
