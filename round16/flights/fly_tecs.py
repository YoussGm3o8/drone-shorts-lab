"""Three stock ArduPlane 4.7.3 flights at the same steep climb order. argv: name spdweight mode. mode 'straight' climbs on the way, 'circle' climbs in a loiter first."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
name, w, kind = sys.argv[1], float(sys.argv[2]), sys.argv[3]; inst = {'t0': 64, 't2': 65, 'tc': 66}[name]; THR = float(os.environ.get('THR', 52)); TOP = float(os.environ.get('TOP', 170))
def it(cmd, n, e, alt, p1=0, p4=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, p4, la, lo, alt, fr)
s = Sitl(name, 'plane', 'plane', [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, inst=inst, speedup=2)
P = dict(AIRSPEED_CRUISE=20, AIRSPEED_MIN=11, AIRSPEED_MAX=28, THR_MAX=THR, TKOFF_THR_MAX=80, TECS_SPDWEIGHT=w, TECS_CLMB_MAX=9, TECS_PITCH_MAX=35, PTCH_LIM_MAX_DEG=35, STALL_PREVENTION=0, WP_RADIUS=30, ALT_SLOPE_MIN=0, LOG_DISARMED=0, LOG_BITMASK=65535)
a = [it(16, 0, 0, 0, fr=0), it(22, 60, 0, 25, p1=15), it(16, 420, 0, 25)]
m = a + ([it(31, 520, 0, TOP, p1=0, p4=1)] if kind == 'circle' else []) + [it(16, 1500, 0, TOP), it(16, 2600, 0, TOP)]
if kind == 'circle': m[3] = (31, 1, 60, 0, 1, *ll(420, -60), TOP, 3)
v = s.launch()
try:
    setp_all(v, P); print('mission', mission(v, m)); assert v.ready(240); v.mode('AUTO'); assert v.arm(120); mark(v, 'go'); t = 0
    while t < 200:
        sleep(v, 3); t += 3; n = v.ned(); h = v.get('VFR_HUD')
        print(name, t, 'n %.0f e %.0f z %.0f as %.1f thr %d' % (n[0], n[1], -n[2], h.airspeed, h.throttle), 'pitch %.0f' % math.degrees(v.get('ATTITUDE').pitch), flush=True)
        if n[0] > 1500 or (t > 25 and -n[2] < 1): break
finally: s.finish()
