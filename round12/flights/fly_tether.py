"""Drone on a power cable: every metre up is more cable to carry. SITL's tether model, 30 g/m. Full stick until it can't climb, then the cable comes off. -> runs/tether/flight.BIN"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
s, v = copter('tether', dict(SIM_TETH_ENABLE=1, PILOT_SPD_UP=2.5, PILOT_SPEED_UP=250), speedup=1, inst=8)
try:
    setp_all(v, dict(SIM_TETH_DENSITY=.03, SIM_TETH_LINELEN=400))
    up(v, 5); mark(v, 'climb'); rc(v, ch3=1500); v.mode('LOITER'); rc(v, ch3=1900)
    t0 = now(v); top = [0, t0]
    while now(v) - t0 < 150:
        sleep(v, .5); z = -v.ned()[2]
        if z > top[0] + .3: top = [z, now(v)]
        if now(v) - top[1] > 14: break
    mark(v, 'stuck'); print('top', top); sleep(v, 3); setp_all(v, dict(SIM_TETH_ENABLE=0)); mark(v, 'cut'); sleep(v, 6); rc(v, ch3=1500); sleep(v, 6)
finally: s.finish()
