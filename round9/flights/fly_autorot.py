"""Short 2: a traditional helicopter loses its engine at 150 m in forward flight and ArduCopter's AUTOROTATE mode
(AC_Autorotation, SITL only) keeps the rotor spinning on the air coming up through it and glides it down.
SITL 'heli' model with the autotest's copter-heli.parm, set up like the Autorotation autotest.

    python flights/fly_autorot.py -> runs/autorot/flight.BIN"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, rc, wait_text, M
ALT = float(os.environ.get('ALT', 150)); SPD = float(os.environ.get('SPD', 12))
s = Sitl('autorot', 'heli', 'heli', defaults=['copter-heli.parm'], speedup=int(os.environ.get('SPEEDUP', 5)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=1, LOG_BITMASK=65535, AROT_ENABLE=1, H_RSC_AROT_ENBL=1, H_COL_LAND_MIN=-2.0, RC_OVERRIDE_TIME=-1))
    v = s.restart()                                   # AROT_ENABLE needs a reboot to register
    rc(v, ch3=1000, ch8=1000)
    v.mode('POSHOLD')
    assert v.ready(240), 'ekf'
    rc(v, ch3=1000, ch8=1000)
    assert v.arm(120), 'arm'
    rc(v, ch3=1000, ch8=2000); print('rotor runup'); v.wait(lambda: False, 25 / s.speedup + 2)
    v.mode('GUIDED'); rc(v, ch3=1500, ch8=2000)
    assert v.takeoff(ALT) or v.wait(lambda: -v.ned()[2] > ALT - 2, 120), 'takeoff'
    v.wait(lambda: False, 6 / s.speedup + 1)
    t0 = time.time()
    while time.time() - t0 < 14 / s.speedup + 1:      # cruise north to build forward speed
        v.vel_ned(SPD, 0, 0); v.pump(0.05)
    print('ENGINE OUT'); n0 = len(v.texts)
    v.mode('AUTOROTATE'); rc(v, ch3=1500, ch8=1000)
    assert wait_text(v, 'Glide', 60, n0), 'glide'
    ok = v.wait(lambda: any(('Hit ground' in t or 'Landed' in t) for _, t in v.texts[n0:]), 300)
    v.wait(lambda: False, 6 / s.speedup + 1)
    rc(v, ch3=1000, ch8=1000); v.wait(lambda: not v.armed(), 60)
    print('done', ok)
finally:
    s.finish()
