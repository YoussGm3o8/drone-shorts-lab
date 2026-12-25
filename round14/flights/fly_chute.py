"""One motor dies at 60, 25, 14 and 8 m, one flight each. ArduPilot decides about the parachute; the canopy's drag comes from parachute_drag.patch. -> runs/chute<i>/flight.BIN"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
H = (60, 25, 14, 8); i = int(sys.argv[1]); h = float(sys.argv[2]) if len(sys.argv) > 2 else H[i]
s, v = copter(f'chute{i}', dict(CHUTE_ENABLED=1, CHUTE_TYPE=10, SERVO9_FUNCTION=27, SIM_PARA_ENABLE=1, SIM_PARA_PIN=9, SERVO9_MIN=1000, SERVO9_MAX=2000, FS_CRASH_CHECK=1, FRAME_TYPE=1, LOG_BITMASK=180223), model='x', inst=3 + i, reboot=True)
try:
    setp_all(v, dict(SIM_PARA_CDA=1.8, SIM_PARA_TOPEN=.9, CHUTE_DELAY_MS=0, CHUTE_CRT_SINK=0))
    print('alt min', h); up(v, h); sleep(v, 2); mark(v, 'fail'); setp_all(v, dict(SIM_ENGINE_FAIL=1))
    t = now(v); v.wait(lambda: v.ned()[2] > -.25 and now(v) - t > 1, 40); y = v.ned(); print('ground after', round(now(v) - t, 2), 's at', y); mark(v, 'ground'); sleep(v, 4)
finally: s.finish()
