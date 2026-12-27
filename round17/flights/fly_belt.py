"""take off from a belt that runs backwards. python fly_belt.py <tag> <belt km/h> [brake] [inst]"""
import sys; sys.path.insert(0, 'lib'); from p17 import *
tag, kmh = sys.argv[1], float(sys.argv[2]); fast=0; brake = 'brake' in sys.argv; inst = int(sys.argv[-1])
def body(v, ph, s):
    v.mode('FBWA'); rc(v, ch1=1500, ch2=1500, ch3=1000, ch4=1500); assert v.arm(60); sleep(v, 1)
    if brake: ph.set(brake=1); sleep(v, .5); v.mode('TAKEOFF'); mark(v, 'go'); rc(v, ch3=1500); sleep(v, 1.2); ph.set(belt=1, bv=kmh/3.6, ba=6); sleep(v, 6); return
    if kmh: ph.set(belt=1, bv=kmh/3.6, ba=8); sleep(v, max(6, kmh/3.6/8+3))
    mark(v, 'go'); rc(v, ch3=1500); v.mode('TAKEOFF'); sleep(v, 9); print('END', v.ned(), v.texts[-6:])
kw = dict(T=18, bL=44, bx=-6, bW=1.5, bh=.45); kw.update(dict(bh=0, bL=0) if not kmh else {}); kw.update({} if brake else dict(stop=-1.0))
fly(tag, 'sport', dict(TKOFF_ALT=20, TKOFF_LVL_PITCH=10, TKOFF_THR_MINACC=0, TKOFF_THR_MINSPD=0, TKOFF_THR_DELAY=0, TKOFF_ROTATE_SPD=11, TKOFF_TDRAG_ELEV=60, TKOFF_TDRAG_SPD1=6, GROUND_STEER_ALT=3, SERVO4_FUNCTION=21, STEER2SRV_P=float(os.environ.get("SP", 1.0)), STEER2SRV_D=float(os.environ.get("SD", .15)), STEER2SRV_I=.1, STEER2SRV_MINSPD=6, TKOFF_LVL_ALT=5), body, inst=inst, **kw)
D = load(tag); r, p, y = eul(D); i0 = np.argmax(D['T'] > 3); up = i0+max([i for i in range(len(D['t'])-i0) if -D['d'][i0+i] < .29 and i < 1200] or [0]); print(tag, 'LIFTOFF at %.1f m, %.2f s, airspeed %.1f, belt %.1f wheel %.0f rad/s' % (D['n'][up]-D['n'][i0], D['t'][up]-D['t'][i0], D['as'][up], D['belt'][up], np.max(D['wheel'])))
for i in range(i0-60, min(len(D['t']), i0+1400), 40): print('%.1f as %.1f h %.2f r %.0f p %.0f y %.0f | T %.0f el %.2f ru %.2f n %.2f e %.2f belt %.1f w %.0f' % (D['t'][i], D['as'][i], -D['d'][i], r[i], p[i], y[i], D['T'][i], D['ele'][i], D['rud'][i], D['n'][i], D['e'][i], D['belt'][i], D['wheel'][i]))
