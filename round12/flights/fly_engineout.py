"""VTOL plane over water, the cruise motor stops. Once with Q_ASSIST off, once with it on. -> runs/engineout_a, runs/engineout_b"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
def fly(tag, assist):
    s = Sitl(tag, 'plane', 'quadplane', ['quadplane.parm'], home='-35.363261,149.165230,584,0', speedup=1, inst=2 if assist > 0 else 3); v = s.launch()
    try:
        setp_all(v, dict(LOG_DISARMED=0, LOG_BITMASK=65535, Q_ASSIST_SPEED=assist, Q_ASSIST_ANGLE=0 if assist < 0 else 30, Q_ASSIST_DELAY=.5, AIRSPEED_CRUISE=22, Q_RTL_ALT=30, SIM_ENGINE_MUL=0))
        print('mission', mission(v, [it(16, 0, 0, 0, fr=0), it(84, 0, 0, 40), it(16, 3000, 0, 40)]))
        assert v.ready(240); v.mode('AUTO'); assert v.arm(120)
        v.wait(lambda: v.ned() and v.ned()[0] > 420, 120, .02); mark(v, 'fail'); v.setp('SIM_ENGINE_FAIL', 1 << 2); sleep(v, .1)
        if assist > 0:
            sleep(v, 14); mark(v, 'qrtl'); v.mode('QRTL'); v.wait(lambda: not v.armed(), 220); sleep(v, 2)
        else: v.wait(lambda: -v.ned()[2] < 1, 60, .02); sleep(v, 6)
        print(tag, v.ned())
    finally: s.finish()
fly('engineout_b', 18) if sys.argv[1] == 'b' else fly('engineout_a', -1)
