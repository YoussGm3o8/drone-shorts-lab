"""Straight through a four sail windmill, between the sails, at 20, 40, 60, 80 rpm and once with no gap left. The mill is arithmetic: sail angle = 2 pi rpm/60 (t - T0). The last pass gets a shove and a twist where the sail hits. -> runs/windmill/flight.BIN"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
V, RUN, H = 12.0, 42.0, 4.0            # speed at the mill, run up, height above ground
s, v = copter('windmill', dict(ATC_ANGLE_MAX=55, WP_SPD=14, WP_ACC=6, WP_JERK=12, PSC_NE_JERK=20, SIM_SPEEDUP=1), inst=9, model='quad:../../flights/fast_quad.json')
def prof(q):
    """run up at 4 m/s2 to V, then constant. q seconds since start -> n, vn, an"""
    a = 4.0; ta = V / a
    return (-RUN + a * q * q / 2, a * q, a) if q < ta else (-RUN + V * ta / 2 + V * (q - ta), V, 0)
TA = (RUN - V * V / 8) / V + V / 4      # arrival time at n = 0
try:
    up(v, 5)
    for i, rpm in enumerate((20, 40, 60, 80, 130)):
        v.goto_ned(-RUN, 0, -12, 0); v.wait(lambda: dist(v, -RUN, 0) < 1, 60); v.goto_ned(-RUN, 0, -H, 0); sleep(v, 5); t0 = now(v) + .2; mark(v, f'go{i} {rpm} {t0:.3f} {t0 + TA:.3f}'); hit = False
        while now(v) - t0 < TA + (2.3 if rpm < 100 else 0):
            q = now(v) - t0 + .06; n, vn, an = prof(max(q, 0)); pva(v, (n, 0, -H), (vn if q > 0 else 0, 0, 0), (an if q > 0 else 0, 0, 0), 0); v.pump(.02)
            if rpm > 100 and v.ned()[0] > -.6 and not hit:
                hit = True; mark(v, 'hit')
                for k, x in dict(SIM_SHOVE_X=-55, SIM_SHOVE_Y=95, SIM_SHOVE_Z=-70, SIM_SHOVE_TIME=150, SIM_TWIST_X=60, SIM_TWIST_Y=30, SIM_TWIST_Z=40, SIM_TWIST_TIME=150).items(): v.c.mav.param_set_send(1, 1, k.encode(), float(x), M.MAV_PARAM_TYPE_REAL32)
                break
        y = v.ned(); print(rpm, 'end', [round(z, 2) for z in y])
        if rpm > 100: v.mode('BRAKE'); sleep(v, 9); mark(v, 'saved'); print([round(z, 2) for z in v.ned()])
        else: v.vel_ned(0, 0, 0, 0); sleep(v, 2.5); y = v.ned(); v.goto_ned(y[0], 0, -13, 0); sleep(v, 2.5)
finally: s.finish()
