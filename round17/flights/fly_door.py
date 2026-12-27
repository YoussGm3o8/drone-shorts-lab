"""fly along the line e = 0 through a door at north 420. python fly_door.py <tag> <inst> <roll> <airspeed>"""
import sys; sys.path.insert(0, 'lib'); from p17 import *
tag, inst, roll, V0 = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]); X = 420; import os; YF=float(os.environ.get('YF',1.2)); YP=float(os.environ.get('YP',.5)); KB=float(os.environ.get('KB',1.35)); KA=float(os.environ.get('KA',5.2))
def body(v, ph, s):
    setp_all(v, dict(DOR_ROLL=roll, DOR_E=float(os.environ.get('E0',0)), DOR_X1=X-float(os.environ.get('XA',30)), DOR_X2=X+12, DOR_H=float(os.environ.get('H',2.2)), DOR_KA=KA, DOR_KB=KB, DOR_AS=V0)); v.mode('FBWA'); rc(v, ch1=1500, ch2=1500, ch3=1000, ch4=1500); assert v.arm(60); sleep(v, 1); v.mode('TAKEOFF'); rc(v, ch3=1500); sleep(v, 4.5); v.setp('DOR_GO', 1); v.mode('FBWA'); mark(v, 'go')
    v.wait(lambda: any(w in open(s.rd/'phys.log').read() for w in ('CRASH','DOOR')), 90); sleep(v, 5); print('END', v.ned())
fly(tag, 'sport', dict(TKOFF_ALT=20, TKOFF_LVL_PITCH=10, TKOFF_THR_MINACC=0, TKOFF_THR_MINSPD=0, TKOFF_THR_DELAY=0, TKOFF_ROTATE_SPD=11, TKOFF_TDRAG_ELEV=60, TKOFF_TDRAG_SPD1=6, GROUND_STEER_ALT=3, SERVO4_FUNCTION=21, STEER2SRV_P=1, STEER2SRV_D=.15, STEER2SRV_I=.1, STEER2SRV_MINSPD=6, YAW_RATE_ENABLE=1, KFF_RDDRMIX=0,
    RLL_RATE_FF=.25, RLL_RATE_P=.08, RLL_RATE_I=.1, RLL_RATE_D=0, PTCH_RATE_FF=.35, PTCH_RATE_P=.12, PTCH_RATE_I=.15, PTCH_RATE_D=0, YAW_RATE_FF=YF, YAW_RATE_P=YP, YAW_RATE_I=YP, YAW_RATE_IMAX=.8, ACRO_ROLL_RATE=300, ACRO_PITCH_RATE=180, ACRO_YAW_RATE=180, RLL2SRV_RMAX=0, ARSPD_OPTIONS=0, ARSPD_USE=1, EK3_WIND_P_NSE=1), body, scripts=['door.lua'], inst=inst, T=40, dx=X, dw=float(os.environ.get('DW',1.2)), dh=3.4)
D = load(tag); r, p, y = eul(D); 
for n in list(range(200, X-60, 40))+list(range(X-60, X+101, 5)):
    i = np.argmax(D['n'] > n); print('n %d as %.1f e %.2f h %.2f r %.0f p %.0f y %.0f al %.0f thr %.2f ail %.2f ele %.2f rud %.2f' % (n-X, D['as'][i], D['e'][i], -D['d'][i], r[i], p[i], y[i], np.degrees(D['alpha'][i]), D['thr'][i], D['ail'][i], D['ele'][i], D['rud'][i]))
