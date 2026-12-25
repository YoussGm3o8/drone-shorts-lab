"""Straight lines while yawing faster and faster. -> runs/spin/flight.BIN"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
s, v = copter('spin', dict(ATC_RATE_Y_MAX=0, ATC_ACC_Y_MAX=360, ATC_RATE_WPY_MAX=2000, FRAME_TYPE=1, WP_SPD=6), inst=2, model='x')
try:
    up(v, 3); X = 0
    for i, rate in enumerate((0, 90, 180, 360, 540, 720, 1080, 1440)):
        d = 1 if i % 2 == 0 else -1; mark(v, f'spin{i} {rate}'); t0 = now(v); p0 = v.ned(); n0 = p0[0]
        while now(v) - t0 < 3 + rate / 360: v.c.mav.set_position_target_local_ned_send(0, 1, 1, M.MAV_FRAME_LOCAL_NED, 0b010111111000, 0 if d > 0 else 30, 0, -3, 0, 0, 0, 0, 0, 0, 0, math.radians(rate)); v.pump(.05)
        mark(v, f'go{i}'); t0 = now(v); dur = 30 / 4; e = []
        while now(v) - t0 < dur + 1.5:
            q = min(now(v) - t0, dur); n = (q * 4) if d > 0 else 30 - q * 4
            v.c.mav.set_position_target_local_ned_send(0, 1, 1, M.MAV_FRAME_LOCAL_NED, 0b010111000000, n, 0, -3, 4 * d if q < dur else 0, 0, 0, 0, 0, 0, 0, math.radians(rate)); v.pump(.03); y = v.ned(); e.append((y[1], y[2] + 3))
        a = v.get('ATTITUDE'); print(rate, 'yawrate', round(math.degrees(a.yawspeed)), 'max side err', round(max(abs(k[0]) for k in e), 2), 'alt err', round(max(abs(k[1]) for k in e), 2), flush=True)
        if max(abs(k[0]) for k in e) > 8: break
    mark(v, 'end'); sleep(v, 2)
finally: s.finish()
