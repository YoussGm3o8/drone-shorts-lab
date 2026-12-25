"""Three runs at the same red line, 25, 50 and 100 km/h, BRAKE mode at the line. -> runs/brake/flight.BIN"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
L = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0        # line to glasses, m
s, v = copter('brake', dict(ATC_ANGLE_MAX=65, WP_SPD=32, WP_ACC=8, WP_JERK=15, PSC_NE_JERK=20), inst=1, model='quad:../../flights/fast_quad.json')
ALT = 1.5
try:
    up(v, 6)
    for i, (kmh, run) in enumerate(((25, 45), (50, 85), (100, 190))):
        V = kmh / 3.6; mark(v, f'back{i}'); v.goto_ned(-L - run, 0, -6 if i else -4, 0); v.wait(lambda: dist(v, -L - run, 0) < .5, 90); v.goto_ned(-L - run, 0, -ALT, 0); sleep(v, 5)
        mark(v, f'go{i}'); t = now(v)
        while v.ned()[0] < -L - v.ned()[3] * .06 and now(v) - t < 40: y = v.ned(); v.vel_ned(V, -.8 * y[1], .9 * (-ALT - y[2]), 0); v.pump(.03)
        x = v.ned(); v.c.mav.set_mode_send(1, 1, 17); mark(v, f'brake{i}'); print(kmh, 'line at', x[0], 'v', x[3])
        v.wait(lambda: math.hypot(*v.ned()[3:5]) < .1, 30); y = v.ned(); print('  stopped at', round(y[0], 2), 'dist', round(y[0] - x[0], 2)); mark(v, f'stop{i}'); sleep(v, 3)
        assert v.mode('GUIDED'); v.goto_ned(y[0], 0, -6, 0); sleep(v, 2)
finally: s.finish()
