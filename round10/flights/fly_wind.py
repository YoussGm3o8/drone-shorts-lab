"""Loiter in a rising wind. Argument: lean limit in degrees (default 30)."""
import sys, math; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
ang = float(sys.argv[1]) if len(sys.argv) > 1 else 30; W = [float(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [0, 5, 10, 15, 20]
S, v = copter(f'wind{int(ang)}', {'ATC_ANGLE_MAX': ang, 'LOIT_ANG_MAX': ang, 'SIM_WIND_DIR': 0, 'SIM_WIND_SPD': 0, 'SIM_WIND_T': 1, 'SIM_WIND_TC': 1.5, 'SIM_WIND_TURB': 0.6, 'FENCE_ENABLE': 0}, inst=int(sys.argv[3]) if len(sys.argv) > 3 else 2)
up(v, 6)
rc(v, ch1=1500, ch2=1500, ch3=1500, ch4=1500); v.mode('LOITER'); sleep(v, 5)
for w in W:
    v.setp('SIM_WIND_SPD', w); mark(v, f'W{w:g}'); sleep(v, 12)
    x = v.ned(); print(w, [round(a, 1) for a in x], math.degrees(v.get('ATTITUDE').pitch))
    if math.hypot(x[0], x[1]) > 60: break
S.finish()
