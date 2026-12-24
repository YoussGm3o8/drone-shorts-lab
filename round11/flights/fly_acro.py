"""ACRO pilot (sticks only) inside a 30 m radius, 5 to 45 m box, with acro_box.lua. BOX=0 flies the same pilot with the script off for the first dash."""
import sys; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
import random
tag = sys.argv[1]; ON = os.environ.get('BOX', '1') == '1'; rnd = random.Random(int(os.environ.get('SEED', 5)))
s, v = copter(tag, {'FENCE_ENABLE': 1 if ON else 0, 'FENCE_ACTION': 0, 'FENCE_TYPE': 11, 'FENCE_RADIUS': 40, 'FENCE_ALT_MAX': 60, 'FENCE_ALT_MIN': 5, 'FENCE_MARGIN': 2, 'SCR_ENABLE': 1, 'SCR_HEAP_SIZE': 200000, 'ACRO_RP_RATE': 360, 'ACRO_Y_RATE': 180, 'ACRO_TRAINER': 0, 'ACRO_OPTIONS': 0, 'ATC_ANGLE_MAX': 60, 'ARMING_SKIPCHK': -1, 'ACRO_THR_MID': 0, 'SIM_WIND_SPD': 0, 'GUID_TIMEOUT': 3, 'WP_ACC': 9, 'WP_SPD': 14, 'WP_ACC_Z': 5, 'WP_SPD_UP': 6, 'WP_SPD_DN': 6},
    speedup=1, inst=int(os.environ.get('INST', 9)), reboot=True, scripts=[R10 / 'flights/lua/acro_box.lua'] if ON else [])
v.streams(50); assert v.mode('GUIDED'); assert v.arm(90); assert v.takeoff(22); sleep(v, 2); c = v.c; stick = [1500] * 4
def send(r, p, t, y): c.mav.rc_channels_override_send(c.target_system, c.target_component, int(r), int(p), int(t), int(y), 0, 0, 0, 0)
wr = lambda a: (a + math.pi) % (2 * math.pi) - math.pi; cl = lambda x, a, b: max(a, min(b, x))
def att(roll, pitch, thr, T, until=None):
    'hold an attitude by stick rates, like a pilot who looks at the horizon'
    t0 = now(v)
    while now(v) - t0 < T:
        a = v.get('ATTITUDE'); kr = 500 * 5.5 / math.radians(360); send(1500 + cl(kr * wr(roll - a.roll), -500, 500), 1500 + cl(-kr * (pitch - a.pitch) * -1, -500, 500), thr(v) if callable(thr) else thr, 1500); time.sleep(.012)
        if until and until(): return True
def level(z):
    def f(v): p = v.ned(); a = v.get('ATTITUDE'); k = 1 / max(.45, math.cos(a.roll) * math.cos(a.pitch)); return 1000 + 1000 * cl((.36 + .035 * (z + p[2]) + .05 * p[5]) * k, 0, 1)
    return f
def flip(ax, sgn=1, n=1):
    'full stick until it has gone round n times'
    att(0, 0, 1950, .35); tot = 0; last = now(v); 
    while tot < n * 2 * math.pi - .55:
        a = v.get('ATTITUDE'); w = a.rollspeed if ax == 0 else a.pitchspeed; t = now(v); tot += abs(w) * max(0, t - last); last = t
        up = math.cos(a.roll) * math.cos(a.pitch); send(1500 + 500 * sgn * (ax == 0), 1500 + 500 * sgn * (ax == 1), 1000 + 700 * cl(up, .05, 1), 1500); time.sleep(.012)
        if v.get('HEARTBEAT').custom_mode != 1: return
    att(0, 0, level(-v.ned()[2]), .5)
def acro(): return v.get('HEARTBEAT').custom_mode == 1
mark(v, 'acro'); send(1500, 1500, 1360, 1500); assert v.mode('ACRO')
t0 = now(v); L = float(os.environ.get('T', 75)); i = 0; att(0, 0, level(22), 1.5)
def dash(r, p, z, T): att(r, p, level(z), T, until=lambda: not acro())
def wait():
    while not acro() and now(v) - t0 < L + 5: a = v.get('ATTITUDE'); send(1500, 1500, 1400, 1500); time.sleep(.02); v.pump(0)
D = math.radians
if not ON: mark(v, 'dash'); att(0, D(-55), level(22), 6); mark(v, 'gone'); s.finish(); sys.exit()
mark(v, 'dash forward'); dash(0, D(-50), 22, 5); wait(); mark(v, 'flips'); flip(1); acro() or wait(); flip(0); acro() or wait()
mark(v, 'dash right'); dash(D(55), 0, 20, 5); wait(); mark(v, 'up'); att(0, 0, 1990, 4, until=lambda: not acro()); wait(); mark(v, 'dive'); att(D(179) if 0 else 0, D(-70), 1250, 5, until=lambda: not acro()); wait()
while now(v) - t0 < L:
    k = rnd.choice(['dash', 'flip', 'roll', 'dash', 'dive', 'up']); i += 1; mark(v, f'{i} {k}'); a = rnd.uniform(-1, 1); b = rnd.choice([-1, 1])
    if k == 'dash': dash(D(50) * a, D(55) * b * math.sqrt(1 - a * a), rnd.uniform(20, 40), 4)
    elif k == 'flip': flip(1, b, rnd.choice([1, 2]))
    elif k == 'roll': flip(0, b, 2)
    elif k == 'dive': att(0, D(-60) * b, 1200, 3, until=lambda: not acro())
    else: att(0, 0, 1950, 3, until=lambda: not acro())
    wait()
mark(v, 'end'); v.mode('LOITER') ; send(1500, 1500, 1500, 1500); 
for _ in range(100): send(1500, 1500, 1500, 1500); v.pump(.05)
s.finish()
