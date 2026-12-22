"""Short 6: a crop-spraying copter in ArduCopter's ZigZag mode. The pilot flies one row by hand and flicks a switch
at each end to save points A and B. Then one more switch and ZigZag Auto does the rest of the field on its own:
step sideways, fly the row, step, fly back, with the pump on only along the rows and its rate tied to ground speed.
ZigZag mode: CAO Muqing (2018), reworked by Randy Mackay; Auto lines: Tatsuya Yamaguchi (2020). AC_Sprayer: Randy
Mackay (2013). SITL 'quad' with copter.parm.

    python flights/fly_zigzag.py -> runs/zigzag/flight.BIN"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
from sitl import Sitl, setp_all, rc, wait_text, M
ROW = float(os.environ.get('ROW', 40)); LINES = int(os.environ.get('LINES', 7))
s = Sitl('zigzag', 'copter', 'quad', defaults=['copter.parm'], speedup=int(os.environ.get('SPEEDUP', 5)))
v = s.launch()
try:
    setp_all(v, dict(LOG_DISARMED=0, RC_OVERRIDE_TIME=-1, LOIT_OPTIONS=0, RC8_OPTION=61, RC7_OPTION=83,
                     ZIGZ_AUTO_ENABLE=1, SPRAY_ENABLE=1, SERVO9_FUNCTION=22, SERVO10_FUNCTION=23))
    v.wait(lambda: False, 3)                          # let the parameter saves reach eeprom before the reboot
    v = s.restart()                                   # the ZIGZ_ and SPRAY_ groups appear after their enable + reboot
    setp_all(v, dict(ZIGZ_AUTO_ENABLE=1, ZIGZ_SPRAYER=1, ZIGZ_SIDE_DIST=5, ZIGZ_DIRECTION=1, ZIGZ_LINE_NUM=LINES,
                     ZIGZ_WP_DELAY=1, SPRAY_PUMP_RATE=10, SPRAY_SPEED_MIN=100, WP_SPD=5, LOIT_SPEED_MS=5))
    rc(v, ch1=1500, ch2=1500, ch3=1000, ch4=1500, ch8=1500, ch7=1000)
    assert v.ready(240), 'ekf'
    v.mode('GUIDED'); assert v.arm(120), 'arm'
    assert v.takeoff(4) or v.wait(lambda: -v.ned()[2] > 3.5, 60), 'takeoff'
    rc(v, ch3=1500); v.mode('LOITER'); v.wait(lambda: False, 3 / s.speedup + 1)
    v.mode(24)                                        # ZIGZAG
    n0 = len(v.texts)
    rc(v, ch8=1900); print('B')                       # save B first (so ZigZag's first auto line is a real one), pump on while the pilot flies the first row
    n = v.ned()[0]
    rc(v, ch2=1250)                                   # pitch forward: fly north along the row by hand
    v.wait(lambda: v.ned()[0] - n > ROW - 4, 120)
    rc(v, ch2=1500); v.wait(lambda: (v.get('VFR_HUD') or type('x', (), {'groundspeed': 0})).groundspeed < 0.3, 60)
    rc(v, ch8=1500); v.wait(lambda: False, 1 / s.speedup + 0.5)
    rc(v, ch8=1100); print('A')                       # save A at the far end
    v.wait(lambda: False, 2 / s.speedup + 1)
    rc(v, ch7=1900); v.cmd(218, 83, 2); print('AUTO')                    # ZigZag Auto: the rest of the field by itself
    ok = v.wait(lambda: any(f'line {LINES}/{LINES}' in t for _, t in v.texts[n0:]), 600 / s.speedup + 60)
    v.wait(lambda: False, 14 / s.speedup + 2)         # finish the last row
    rc(v, ch7=1000); v.mode('LAND'); v.wait(lambda: not v.armed(), 120)
    print('done', ok, [t for _, t in v.texts[n0:]][-12:])
finally:
    s.finish()
