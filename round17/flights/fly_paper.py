"""throw a paper plane off a tower at a bin. python fly_paper.py <tag> <inst> <manual|fbwa|steer> <cross wind> [n e]  (tower top at 0,0 height HT)"""
import sys; sys.path.insert(0, 'lib'); from p17 import *
tag, inst, how, W = sys.argv[1], int(sys.argv[2]), sys.argv[3], float(sys.argv[4]); HT = float(os.environ.get('HT', 70)); N, E = float(os.environ.get('N', 130)), float(os.environ.get('E', 0))
def body(v, ph, s):
    setp_all(v, dict(PAP_N=N, PAP_E=E, PAP_D=HT-.3)); v.mode('MANUAL' if how == 'manual' else 'FBWA'); rc(v, ch1=1500, ch2=1500, ch3=1000, ch4=1500); assert v.arm(60); sleep(v, 1)
    v.setp('SERVO1_TRIM', 1500+float(os.environ.get('FOLD', 0))) if how == 'manual' else None
    if how == 'steer': v.setp('PAP_GO', 1); sleep(v, .5)
    mark(v, 'throw'); ph.set(la=40, lv=8); sleep(v, float(os.environ.get('SECS', 18)))
fly(tag, 'paper', dict(ARSPD_USE=0, SERVO1_FUNCTION=77, SERVO2_FUNCTION=78, MIXING_GAIN=1, SERVO3_FUNCTION=70, SCALING_SPEED=14, RLL2SRV_TCONST=.4, RLL_RATE_FF=.035, RLL_RATE_P=.006, RLL_RATE_I=.02, RLL_RATE_D=0, PTCH_RATE_FF=.12, PTCH_RATE_P=.02, PTCH_RATE_I=.06, PTCH_RATE_D=0, PTCH_TRIM_DEG=0, AIRSPEED_MIN=6, AIRSPEED_CRUISE=12, AIRSPEED_MAX=25, RLL2SRV_RMAX=0, PTCH2SRV_RMAX_UP=0, YAW_RATE_ENABLE=0, KFF_RDDRMIX=0, EK3_WIND_P_NSE=1), body, scripts=['paper.lua'], inst=inst, held=1, fl=HT, wm=2, we=W, wn=0, p0=float(os.environ.get('P0', 0)), y0=float(os.environ.get('Y0', 0)))
D = load(tag); r, p, y = eul(D); V = np.sqrt(D['vn']**2+D['ve']**2+D['vd']**2); i0 = np.argmax(D['held'] < .5)
for i in range(i0, len(V), 100):
    print('%.1f n %.1f e %.1f h %.1f V %.1f as %.1f g %.1f r %.0f p %.0f y %.0f al %.0f ail %.2f ele %.2f dead %d' % (D['t'][i]-D['t'][i0], D['n'][i], D['e'][i], HT-(D['d'][i]-0*HT) if 0 else HT-D['d'][i], V[i], D['as'][i], D['g'][i], r[i], p[i], y[i], np.degrees(D['alpha'][i]), D['ail'][i], D['ele'][i], D['dead'][i]))
    if D['dead'][i]: break
