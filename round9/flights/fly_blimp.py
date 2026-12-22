"""Short 4: a blimp that swims. Michelle Rossouw's Blimp firmware drives four flapping fins; each fin's push goes
with the square of how fast it flaps, so the autopilot steers by changing the beat. LOITER box like the
autotest's FlyLoiter, then a turn and a climb. SITL 'Blimp'.

    python flights/fly_blimp.py -> runs/blimp/flight.BIN"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, rc, M
s = Sitl('blimp', 'blimp', 'Blimp', defaults=['blimp.parm'], speedup=int(os.environ.get('SPEEDUP', 5)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=0, RC_OVERRIDE_TIME=-1, SIMPLE_MODE=1))
    rc(v, ch1=1500, ch2=1500, ch3=1500, ch4=1500)
    assert v.ready(240), 'ekf'
    v.mode('LOITER')
    assert v.arm(120), 'arm'
    def hold(sec, **ch):
        rc(v, **ch); v.wait(lambda: False, sec / s.speedup)
    hold(6)
    hold(18, ch3=1800)                     # climb
    hold(8, ch3=1500)
    for ch, val in (('ch2', 2000), ('ch1', 2000), ('ch2', 1000), ('ch1', 1000)):   # box
        hold(22, **{ch: val}); hold(8, **{ch: 1500})
    hold(24, ch4=1700); hold(8, ch4=1500)  # yaw around
    hold(18, ch3=1200); hold(6, ch3=1500)  # down
    v.disarm()
finally:
    s.finish()
