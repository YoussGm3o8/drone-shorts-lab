"""AUTO mission that is one plain circle (LOITER_TURNS). spiro.lua adds a 9 m circle on top through the position offsets. python fly_spiro.py <tag> <on 0/1>"""
import sys; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
tag, ON = sys.argv[1], int(sys.argv[2]); s, v = copter(tag, {'SCR_ENABLE': 1, 'SCR_HEAP_SIZE': 200000, 'RC7_OPTION': 300, 'ARMING_SKIPCHK': -1, 'WP_SPD': 6, 'WP_ACC': 3, 'WP_RADIUS_M': 1, 'CIRCLE_RADIUS_M': 22, 'CIRCLE_RATE': 6, 'LOG_BITMASK': 65535, 'ATC_ANGLE_MAX': 45, 'WP_YAW_BEHAVIOR': 0, 'PSC_NE_POS_P': 1.5}, speedup=float(os.environ.get('SPEED', 2)), inst=int(os.environ.get('INST', 12)), reboot=True, scripts=[R10 / 'flights/lua/spiro.lua'])
G = M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT; h = ll(0, 0); it = [(16, 0, 0, 0, 0, *h, 584, 0), (22, 0, 0, 0, 0, *h, 30, G), (18, 3, 0, 22, 0, *ll(0, 0), 30, G), (20, 0, 0, 0, 0, *h, 0, G)]
assert mission(v, it); rc(v, ch3=1500, ch7=1000); assert v.mode('GUIDED'); assert v.arm(90); assert v.mode('AUTO'); v.cmd(300); mark(v, 'go')
sq = -1; l = 0
while v.boot_s() < 330:
    v.pump(.1); m = v.get('MISSION_CURRENT'); p = v.ned()
    if m and m.seq != sq:
        sq = m.seq; mark(v, f'seq {sq}')
        if sq == 2 and ON: sw = v.boot_s() + 34
        if sq == 3: rc(v, ch7=1000)
    if sq == 2 and ON and v.boot_s() > sw: rc(v, ch7=2000); mark(v, 'offset'); sw = 1e9
    if p and v.boot_s() - l > 3: l = v.boot_s(); print('%.0f n %.1f e %.1f h %.1f v %.1f' % (l, p[0], p[1], -p[2], math.hypot(p[3], p[4])), flush=True)
    if sq == 3 and p and -p[2] < 28 : break
s.finish()
