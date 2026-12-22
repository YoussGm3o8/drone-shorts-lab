"""Candy forest: fly a winding path at 3 m, then come home with RTL or with SMART_RTL. arg: rtl | srtl"""
import sys, math; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
which = sys.argv[1]
S, v = copter(which, {'RTL_ALT_M': 15, 'WP_SPD': 5, 'WP_ACC': 3, 'SRTL_ACCURACY': 1.5, 'RTL_ALT_FINAL_M': 0, 'RTL_LOIT_TIME': 0, 'RTL_CLIMB_MIN': 0, 'WP_SPD_UP': 4, 'WP_SPD_DN': 2}, inst=3 if which == 'rtl' else 4)
up(v, 3)
# N, E : in between the trees, with one full loop round the lollipop at (34,-6)
P = [(8, 0), (15, 7), (24, 8), (30, 0), (34, -11), (39, -6), (34, -1), (29, -6), (32, -12), (42, -14), (50, -8), (54, 2), (62, 8), (70, 4)]
for n, e in P:
    mark(v, f'WP {n},{e}')
    for _ in range(3): v.goto_ned(n, e, -3); v.pump(0.02)
    v.wait(lambda: dist(v, n, e) < 1.0, 60, step=.02)
sleep(v, 3)
mark(v, which + ' go'); v.mode('RTL' if which == 'rtl' else 'SMART_RTL')
v.wait(lambda: not v.armed(), 200); S.finish()
