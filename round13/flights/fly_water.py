"""glass of water: a plain roll, a 1 g barrel roll, then n of them in a row and a landing.  python fly_water.py tag go n [T UP]"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
tag, go, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); T = float(sys.argv[4]) if len(sys.argv) > 4 else 3; UP = float(sys.argv[5]) if len(sys.argv) > 5 else 30
land = 'land' in sys.argv; EX = {a.split('=')[0]: float(a.split('=')[1]) for a in sys.argv if '=' in a}
s = Sitl(tag, 'plane', 'plane', [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, speedup=float(os.environ.get('SPEED', 3)), inst=int(os.environ.get('INST', 1)), scripts=[os.path.join(os.path.dirname(__file__), 'lua/water.lua')])
v = s.launch()
try:
    setp_all(v, dict(SCR_ENABLE=1, SCR_HEAP_SIZE=250000, SCR_VM_I_COUNT=100000)); v = restart(s)
    v.ready(240)
    setp_all(v, dict(LOG_DISARMED=0, LOG_BITMASK=65535, SIM_WIND_TURB=0, SIM_WIND_SPD=0, AIRSPEED_CRUISE=28, AIRSPEED_MIN=11, AIRSPEED_MAX=34, TKOFF_ALT=30, TECS_CLMB_MAX=8, THR_MAX=100, TKOFF_THR_MAX=100, YAW_RATE_ENABLE=1,
        LAND_FLARE_SEC=2.5, LAND_FLARE_ALT=4, LAND_PITCH_DEG=2, TECS_LAND_ARSPD=13, WTR_T=T, WTR_N=n, WTR_UP=UP, WTR_THR=80, RLL2SRV_RMAX=0, PTCH2SRV_RMAX_UP=0, PTCH2SRV_RMAX_DN=0) | EX)
    mission(v, [it(16,0,0,0,fr=0), it(22,60,0,40,p1=12), it(16,7000,0,120), it(16,3000,-150,85), it(16,1100,-150,45), it(16,500,-150,20), it(21,60,-150,0), it(16,-400,-150,0)] if land else [it(16,0,0,0,fr=0), it(22,60,0,40,p1=12), it(16,4500,0,120)])
    v.mode('AUTO'); assert v.arm(120)
    v.wait(lambda: v.ned() and -v.ned()[2] > 114, 150, .02); sleep(v, 6); mark(v, 'cruise')
    v.mode('FBWB'); rc(v, ch1=1500, ch2=1500, ch3=1850, ch4=1500); sleep(v, 4)
    v.setp('WTR_GO', go); n0 = len(v.texts)
    ok = v.wait(lambda: any('@done' in t for _, t in v.texts[n0:]), 60); print('done', ok); sleep(v, 2)
    if land: v.c.mav.mission_set_current_send(v.c.target_system, 1, 3); v.mode("AUTO"); v.wait(lambda: not v.armed(), 240); sleep(v, 2)
finally: s.finish()
