"""Snow search. A plane flies a survey grid with its camera down; every time something shows up in the picture it breaks off, circles it with the gimbal locked on (ROI), then goes on. -> runs/search"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
SNOWMAN, HIKER, H = (235, -78), (330, 70), 60          # north, east
s = Sitl('search', 'plane', 'plane', [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, inst=13); v = s.launch()
def off(t): x = v.ned(); return math.hypot(x[0] - t[0], x[1] - t[1])
def look(t, name, T):
    v.wait(lambda: off(t) < 34, 200, .02); mark(v, 'seen ' + name); sleep(v, .8); la, lo = ll(*t)
    v.c.mav.command_int_send(v.c.target_system, v.c.target_component, 6, 195, 0, 0, 0, 0, 0, 0, int(la * 1e7), int(lo * 1e7), 2.0)   # DO_SET_ROI_LOCATION
    v.mode('GUIDED'); v.c.mav.command_int_send(v.c.target_system, v.c.target_component, 6, 192, 0, 0, -1, 1, 70, 0, int(la * 1e7), int(lo * 1e7), 55.0); sleep(v, T)   # DO_REPOSITION, circle of 70 m
try:
    setp_all(v, dict(LOG_BITMASK=65535, AIRSPEED_CRUISE=16, AIRSPEED_MIN=12, AIRSPEED_MAX=24, THR_MAX=100, SIM_WIND_TURB=1.2, SIM_WIND_SPD=4, SIM_WIND_DIR=300, MNT1_TYPE=1, WP_RADIUS=35, WP_LOITER_RAD=70, SERVO9_FUNCTION=7, SERVO10_FUNCTION=8, SERVO11_FUNCTION=6))
    setp_all(v, dict(MNT1_PITCH_MIN=-90, MNT1_PITCH_MAX=20, MNT1_ROLL_MIN=-60, MNT1_ROLL_MAX=60, MNT1_YAW_MIN=-180, MNT1_YAW_MAX=180, MNT1_DEFLT_MODE=2)); v = s.restart()
    for e in range(1): pass
    m = [it(16, 0, 0, 0, fr=0), it(22, 90, 0, 30, p1=12)]
    for k, e in enumerate((-150, -75, 0, 75, 150)): a, b = (60, 440) if k % 2 == 0 else (440, 60); m += [it(16, a, e, H), it(16, b, e, H)]
    print('mission', mission(v, m)); assert v.ready(240); v.mode('AUTO'); assert v.arm(120); mark(v, 'go')
    v.c.mav.command_long_send(v.c.target_system, v.c.target_component, 205, 0, -90, 0, 0, 0, 0, 0, 2)   # gimbal straight down
    look(SNOWMAN, 'snowman', 24); v.c.mav.command_long_send(v.c.target_system, v.c.target_component, 197, 0, 0, 0, 0, 0, 0, 0, 0); v.c.mav.command_long_send(v.c.target_system, v.c.target_component, 205, 0, -90, 0, 0, 0, 0, 0, 2)
    mark(v, 'on'); v.mode('AUTO'); look(HIKER, 'hiker', 45); mark(v, 'end')
finally: s.finish()
