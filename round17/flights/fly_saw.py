"""saw bits off the right wing in the air. python fly_saw.py <tag> <airspeed> <inst> y1,y2,... [seconds between cuts]"""
import sys; sys.path.insert(0, 'lib'); from p17 import *
tag, V0, inst, ys = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), [float(a) for a in sys.argv[4].split(',')]; gap = float(sys.argv[5]) if len(sys.argv) > 5 else 6
def body(v, ph, s):
    v.mode('FBWA'); rc(v, ch1=1500, ch2=1500, ch3=1000, ch4=1500); assert v.arm(60); sleep(v, 1); v.mode('TAKEOFF'); rc(v, ch3=1500); sleep(v, 16)
    rc(v, ch3=1000+1000*(V0-10)/22); print('mode', v.mode('FBWB')); mark(v, 'cruise'); sleep(v, 14)
    for y in ys: mark(v, 'cut %.2f' % y); ph.set(cut=y); sleep(v, gap)
    sleep(v, 5); print(v.get('HEARTBEAT')); print('END', v.ned(), v.texts[-6:])
fly(tag, 'sport', dict(TKOFF_ALT=70, TKOFF_LVL_PITCH=12, TKOFF_THR_MINACC=0, TKOFF_THR_MINSPD=0, TKOFF_THR_DELAY=0, TKOFF_ROTATE_SPD=11, TKOFF_TDRAG_ELEV=60, TKOFF_TDRAG_SPD1=6, GROUND_STEER_ALT=3, SERVO4_FUNCTION=21, STEER2SRV_P=1, STEER2SRV_D=.15, STEER2SRV_I=.1, STEER2SRV_MINSPD=6, AIRSPEED_CRUISE=V0, RLL_RATE_IMAX=1, PTCH_RATE_IMAX=1, RLL_RATE_I=.3), body, inst=inst, T=30, STALL=0)
D = load(tag); r, p, y = eul(D); c = D['cut']; ks = [0]+list(np.nonzero(np.diff(c))[0]+1)+[len(c)]
for a, b in zip(ks[1:-1], ks[2:]): i = slice(max(a, b-300), b-5); print('%s cut %.2f: left %.0f%% as %.1f roll %.1f (max %.0f) ail %.2f of .44 alt %.0f p %.1f thr %.2f hdg %.0f rud %.2f' % (tag, c[a], 50+50*c[a], D['as'][i].mean(), r[i].mean(), abs(r[a:b]).max(), D['ail'][i].mean(), -D['d'][b-6], p[i].mean(), D['thr'][i].mean(), y[i].mean(), D['rud'][i].mean()))
