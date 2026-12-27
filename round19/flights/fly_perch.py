"""A plane parks on a wall. python flights/fly_perch.py <tag> <inst> <trigger m, 0 = no script> [stay s] [hang throttle]
AUTO flies it due north at 6 m, the wall is at north = 0 and 11 m high."""
import sys; sys.path.insert(0, 'lib'); from sim import *; from phys import Phys; from perch import Perch
tag, inst, trig = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); stay = float(sys.argv[4]) if len(sys.argv) > 4 else 0; hang = float(sys.argv[5]) if len(sys.argv) > 5 else .3; X0 = -250.0
s = Sitl(tag, 'plane', 'JSON:127.0.0.1', [str(AP)+'/Tools/autotest/models/plane.parm'], home=HOME, inst=inst, scripts=['flights/lua/perch.lua']); ph = Phys(Perch, s.rd/'phys.npy', inst, start=X0); v = s.launch(); k = ph.shm
P = dict(SIM_RATE_HZ=400, SCHED_LOOP_RATE=200, ARMING_SKIPCHK=-1, FS_SHORT_ACTN=3, FS_LONG_ACTN=0, THR_FAILSAFE=0, FS_GCS_ENABL=0, FS_EKF_ACTION=0, SERVO1_FUNCTION=4, SERVO2_FUNCTION=19, SERVO3_FUNCTION=70, SERVO4_FUNCTION=21, SERVO1_REVERSED=0, SERVO2_REVERSED=0, SERVO4_REVERSED=0,
  AIRSPEED_CRUISE=12, AIRSPEED_MIN=8, AIRSPEED_MAX=18, TRIM_THROTTLE=12, THR_MAX=90, THR_SLEWRATE=0, ARSPD_USE=1, TERRAIN_ENABLE=0, TERRAIN_FOLLOW=0, WP_RADIUS=8, NAVL1_PERIOD=14, TECS_CLMB_MAX=5, TECS_TIME_CONST=3, PTCH_LIM_MAX_DEG=22, PTCH_LIM_MIN_DEG=-18, PTCH_TRIM_DEG=0,
  RLL_RATE_P=.12, RLL_RATE_I=.1, RLL_RATE_FF=.25, PTCH_RATE_P=.10, PTCH_RATE_I=.10, PTCH_RATE_FF=.25, RLL2SRV_TCONST=.4, PTCH2SRV_TCONST=.4, YAW2SRV_DAMP=0, KFF_RDDRMIX=.2,
  RNGFND1_TYPE=100, RNGFND1_MAX=38, RNGFND1_MIN=0, RNGFND1_ORIENT=0, RNGFND_LANDING=0, SIM_WIND_SPD=0, LOG_BITMASK=65535, LOG_DISARMED=0, SCR_ENABLE=1, SCR_HEAP_SIZE=200000, SCR_USER1=trig, SCR_USER2=stay, SCR_USER3=hang, SCR_USER4=5, CRASH_DETECT=0, LAND_FLARE_ALT=0, INS_GYRO_FILTER=60, SIM_GPS1_NUMSATS=20, SIM_GPS1_NOISE=0, AHRS_EKF_TYPE=3)
setp_all(v, P); v = restart(s); setp_all(v, P); assert v.ready(200); assert v.mode('MANUAL')
C = M; L = [(C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(0, 0), 0, 3), (C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(-150, 0), 0, 3), (C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(60, 0), 6 if not stay else 17, 3), (C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(200, 0), 16, 3)]
L[2] = (C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(30, 0), 0, 3)
mission(v, L); assert v.arm(60); assert v.mode('AUTO'); sleep(v, 1); ph.set('go', 1); mark(v, 'go'); v.wait(lambda: k[0] > -14, 60); print('near', ['%.1f' % x for x in k[:8]], flush=True); t0 = now(v)
v.wait(lambda: now(v)-t0 > (9 if not stay else stay+11) or k[2] < .25, 40); sleep(v, 2); print('RESULT', tag, 'n %.1f z %.1f pitch %.0f feet %d vn %.1f broke %d' % (k[0], k[2], k[3], k[4], k[5], k[7])); v.disarm(); s.finish(); ph.close()
