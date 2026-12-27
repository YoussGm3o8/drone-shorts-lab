"""dynamic soaring. python fly_ridge.py <tag> <inst> <wind m/s> <seconds> [R tilt]"""
import sys; sys.path.insert(0, 'lib'); from p17 import *
tag, inst, W, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]); Rr = float(sys.argv[5]) if len(sys.argv) > 5 else 35; T = float(sys.argv[6]) if len(sys.argv) > 6 else 24
LV = float(os.environ.get('LV', 32)); e0 = LV**2/24; N, Dd = 10+Rr, 3.0; c, s_ = np.cos(np.radians(T)), np.sin(np.radians(T)); n0, d0 = N+Rr*c, Dd+Rr*s_
def body(v, ph, s):
    setp_all(v, dict(RDG_N=N-n0, RDG_D=Dd-d0, RDG_E=e0, RDG_R=Rr, RDG_TILT=T)); v.mode('FBWA'); rc(v, ch1=1500, ch2=1500, ch3=1000, ch4=1500); assert v.arm(60); sleep(v, 1); v.setp('RDG_GO', 1); mark(v, 'throw'); ph.set(la=12, lv=LV); sleep(v, secs); print('END', [t for t in v.texts if 'lap' in str(t)][-40:])
fly(tag, 'glider', dict(ARSPD_RATIO=2, SERVO3_FUNCTION=70, RLL2SRV_TCONST=.3, RLL_RATE_FF=.25, RLL_RATE_P=.06, RLL_RATE_I=.08, RLL_RATE_D=0, PTCH_RATE_FF=.35, PTCH_RATE_P=.10, PTCH_RATE_I=.10, PTCH_RATE_D=0, AIRSPEED_MAX=140, PTCH2SRV_RMAX_UP=0, RLL2SRV_RMAX=0, YAW_RATE_ENABLE=0, SCALING_SPEED=20, ARSPD_OPTIONS=0, ARSPD_USE=0, EK3_WIND_P_NSE=1, EK3_WIND_PSCALE=1, **{k: float(x) for k, x in (a.split('=') for a in os.environ.get('PX', '').split())}), body, scripts=['ridge.lua'], inst=inst, held=1, n0=n0, e0=-e0, d0=d0, fl=200, y0=90, wm=1, wn=W, lt=2.5, m=6.5)
D = load(tag); r, p, y = eul(D); V = np.sqrt(D['vn']**2+D['ve']**2+D['vd']**2); i0 = np.argmax(D['held'] < .5)
rel = lambda i: (D['n'][i]-N, D['e'][i], D['d'][i]-Dd)
for i in range(i0, len(V), 200 if secs < 40 else 600):
    x, e, z = rel(i); b = x*c+z*s_; o = -x*s_+z*c; print('%.1f V %.1f as %.1f g %.1f r %.0f p %.0f | R %.1f off %.1f al %.0f ail %.2f ele %.2f dead %d' % (D['t'][i]-D['t'][i0], V[i], D['as'][i], D['g'][i], r[i], p[i], np.hypot(b, e), o, np.degrees(D['alpha'][i]), D['ail'][i], D['ele'][i], D['dead'][i]))
