"""Drone darts. args: throw index, plnd 0/1. GPS offset per throw is a fixed random draw (1.3 m sigma)."""
import sys, math; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
import numpy as np
k, pl = int(sys.argv[1]), int(sys.argv[2]); OFF = np.random.default_rng(180).normal(0, 1.3, (6, 2))[k]
a, b = -35.3629920, 149.1652352      # where the simulated beacon really is: SIM_Precland multiplies the parameters by 1e7 in single precision
P = {'WP_SPD': 8, 'WP_ACC': 4, 'WP_SPD_DN': 2.5, 'LAND_SPD_MS': 0.6, 'LAND_ALT_LOW_M': 4,
     'SIM_GPS1_GLTCH_X': OFF[0] / 111319.5, 'SIM_GPS1_GLTCH_Y': OFF[1] / 111319.5}
if pl: P.update({'PLND_ENABLED': 1, 'PLND_TYPE': 4, 'SIM_PLD_ENABLE': 1, 'SIM_PLD_LAT': a, 'SIM_PLD_LON': b, 'SIM_PLD_HEIGHT': 0, 'SIM_PLD_ALT_LMT': 15, 'SIM_PLD_DIST_LMT': 10,
    'RNGFND1_TYPE': 1, 'RNGFND1_MIN': 0, 'RNGFND1_MAX': 40, 'RNGFND1_SCALING': 12, 'RNGFND1_PIN': 0, 'SIM_SONAR_SCALE': 12})
S, v = copter(f'dart{k}{"p" if pl else "g"}', P, inst=60 + k + 10 * pl, reboot=True)
up(v, 8); print('offset', OFF)
for _ in range(4):
    v.c.mav.set_position_target_global_int_send(0, 1, 1, 6, 0b0000111111111000, int(a * 1e7), int(b * 1e7), 8, 0, 0, 0, 0, 0, 0, 0, 0); v.pump(.05)
g = lambda: v.get('GLOBAL_POSITION_INT')
v.wait(lambda: math.hypot((g().lat / 1e7 - a) * 111319.5, (g().lon / 1e7 - b) * 90800) < .4, 40)
mark(v, 'land'); v.mode('LAND'); v.wait(lambda: not v.armed(), 90); S.finish()
