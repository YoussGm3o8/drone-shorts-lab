"""Short 8: an ROV that holds 15 m over a seabed it can only feel with a downward sonar. ArduSub SURFTRAK mode
(21) over the synthetic seafloor from ArduPilot's own sub test script: a 10 m ridge, then a plateau, with sonar
noise and outliers that the autopilot has to ignore. SITL 'vectored' (BlueROV2-style 6-thruster frame).

    python flights/fly_sub.py -> runs/sub/flight.BIN (RNFN log: sub_z, bottom_z, true_range, range, quality)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, rc, M, AP
LUA = AP / 'libraries/AP_Scripting/examples/sub_test_synthetic_seafloor.lua'
s = Sitl('sub', 'sub', 'vectored', defaults=['sub.parm'], home='33.810313,-118.393867,0,185',
         speedup=int(os.environ.get('SPEEDUP', 5)), scripts=[LUA])
v = s.launch()
DEPTH, TARGET = 50, 15
try:
    setp_all(v, dict(LOG_DISARMED=0, RC_OVERRIDE_TIME=-1, FS_GCS_ENABLE=0,
                     SCR_ENABLE=1, RNGFND1_TYPE=36, RNGFND1_ORIENT=25, RNGFND1_MIN=0.1, RNGFND1_MAX=30,
                     SCR_USER1=2, SCR_USER2=DEPTH, SCR_USER3=1, SCR_USER4=TARGET))
    v = s.restart()
    rc(v, ch1=1500, ch2=1500, ch3=1500, ch4=1500, ch5=1500, ch6=1500)
    assert v.ready(240), 'ekf'
    v.mode('ALT_HOLD')
    assert v.arm(120), 'arm'
    alt = lambda: v.get('GLOBAL_POSITION_INT').relative_alt / 1000
    rc(v, ch3=1300)
    print('dive', v.wait(lambda: alt() < -(DEPTH - TARGET) + 0.5, 240))
    rc(v, ch3=1500); v.wait(lambda: False, 3 / s.speedup)
    v.mode(21)                                   # SURFTRAK
    v.wait(lambda: False, 4 / s.speedup)
    rc(v, ch5=1650)                              # forward, heading ~185 (south): over the ridge and up the plateau
    v.wait(lambda: False, 130 / s.speedup)
    rc(v, ch5=1500); v.wait(lambda: False, 6 / s.speedup)
    print('end alt', alt())
    v.disarm()
finally:
    s.finish()
