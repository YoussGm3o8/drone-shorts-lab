"""plane_package_place.lua: a quadplane takes off, crosses to a garden 420 m away, lowers itself to PKG_RELEASE_HGT on the lidar, lets go, climbs and flies home. python fly_place.py <release height>"""
import sys; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
H = float(sys.argv[1]); tag = f'place{sys.argv[1]}'; S0 = AP / 'libraries/AP_Scripting'
s = Sitl(tag, 'plane', 'quadplane', [str(AP / 'Tools/autotest/default_params/quadplane.parm')], speedup=float(os.environ.get('SPEED', 3)), inst=int(os.environ.get('INST', 6)), scripts=[S0 / 'applets/plane_package_place.lua'], home='-35.363261,149.165230,584,0'); v = s.launch()
P = {'SCR_ENABLE': 1, 'SCR_HEAP_SIZE': 250000, 'LOG_BITMASK': 65535, 'RNGFND1_TYPE': 100, 'RNGFND1_MIN': .05, 'RNGFND1_MAX': 60, 'RNGFND1_ORIENT': 25, 'RNGFND_LANDING': 1, 'SERVO10_FUNCTION': 94, 'ARMING_SKIPCHK': -1, 'Q_GUIDED_MODE': 1, 'Q_WP_SPD': 6, 'SIM_WIND_SPD': 0, 'Q_RTL_MODE': 1}
setp_all(v, P); v = restart(s); setp_all(v, {'PKG_ENABLE': 1, 'PKG_RELEASE_HGT': H, 'PKG_RELEASE_HOLD': 1.5, 'RNGFND1_MAX': 60, 'RNGFND1_MIN': .05}); v = restart(s)
for k in ('PKG_ENABLE', 'PKG_RELEASE_HGT', 'RNGFND1_MAX', 'RNGFND_LANDING'): v.c.param_fetch_one(k) if hasattr(v.c, 'param_fetch_one') else 0
assert v.ready(240); G = M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT; T = (420, 0)
it = [(16, 0, 0, 0, 0, *ll(0, 0), 584, 0), (84, 0, 0, 0, 0, *ll(0, 0), 22, G), (16, 0, 0, 0, 0, *ll(200, 0), 30, G), (94, 0, 0, 0, 0, *ll(*T), 0, G), (84, 0, 0, 0, 0, *ll(*T), 20, G), (16, 0, 0, 0, 0, *ll(520, 90), 30, G), (16, 0, 0, 0, 0, *ll(330, 170), 32, G), (16, 0, 0, 0, 0, *ll(60, 110), 30, G), (16, 0, 0, 0, 0, *ll(-90, 0), 25, G), (85, 0, 0, 0, 0, *ll(0, 0), 0, G)]
if H > 0: it.pop(4)
assert mission(v, it); assert v.mode('AUTO'); assert v.arm(90); mark(v, 'go')
l = 0; sq = -1
while v.boot_s() < 400:
    v.pump(.2); p = v.ned(); m = v.get('MISSION_CURRENT')
    if m and m.seq != sq: sq = m.seq; mark(v, f'seq {sq}')
    if v.boot_s() - l > 5 and p: l = v.boot_s(); r = v.get('SERVO_OUTPUT_RAW'); print('%.0f n %.0f e %.0f h %.1f v %.1f  s10 %s' % (l, p[0], p[1], -p[2], math.hypot(p[3], p[4]), r.servo10_raw if r else 0), flush=True)
    if p and sq == len(it) - 1 and not v.armed(): break
sleep(v, 2); s.finish()
