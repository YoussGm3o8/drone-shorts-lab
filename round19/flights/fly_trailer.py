"""A tractor backs up its trailers into a barn. python flights/fly_trailer.py <tag> <inst> <number of trailers> <stock|script> [start e]
stock: AUTO with DO_SET_REVERSE. script: flights/lua/backup.lua in GUIDED. The barn door is at 0, 0, the tractor starts north of it and faces north."""
import sys; sys.path.insert(0, 'lib'); from sim import *; from phys import Phys; from train import Train, places
tag, inst, n, how = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; e0 = float(sys.argv[5]) if len(sys.argv) > 5 else 6.0; N0 = 42+3.55*n
s = Sitl(tag, 'rover', 'JSON:127.0.0.1', ['rover.parm'], home=HOME, inst=inst, scripts=['flights/lua/backup.lua'] if how == 'script' else []); ph = Phys(Train, s.rd/'phys.npy', inst, n=n, start=(N0, e0, 0), bend=math.radians(2), seed=int(sys.argv[6]) if len(sys.argv) > 6 else 3); v = s.launch(); k = ph.shm
P = dict(FRAME_CLASS=1, SERVO1_FUNCTION=26, SERVO3_FUNCTION=70, SERVO1_MIN=1000, SERVO1_MAX=2000, SERVO1_TRIM=1500, SERVO3_MIN=1000, SERVO3_MAX=2000, SERVO3_TRIM=1500, SIM_RATE_HZ=200, SCHED_LOOP_RATE=100, ARMING_SKIPCHK=-1, FS_THR_ENABLE=0, FS_GCS_ENABLE=0, FS_CRASH_CHECK=0, MOT_SLEWRATE=0,
  CRUISE_SPEED=.95, CRUISE_THROTTLE=36, WP_SPEED=.95, ATC_SPEED_P=.2, ATC_SPEED_I=.1, TURN_RADIUS=3.0, ATC_STR_RAT_FF=3.6, ATC_STR_RAT_P=.4, ATC_STR_RAT_I=.2, ATC_STR_RAT_MAX=40, PSC_POS_P=.2, WP_RADIUS=1, SIM_WIND_SPD=0, LOG_BITMASK=65535, SCR_ENABLE=1, SCR_USER1=0, SCR_USER2=0, SCR_USER3=-1.2, EK3_SRC1_YAW=1)
for i in range(6): P['RNGFND%d_TYPE' % (i+1)] = 100; P['RNGFND%d_MAX' % (i+1)] = 20; P['RNGFND%d_MIN' % (i+1)] = 0
setp_all(v, P); v = restart(s); setp_all(v, P); assert v.ready(200); assert v.mode('MANUAL'); assert v.arm(60); sleep(v, 2)
if how == 'script': v.mode('GUIDED'); mark(v, 'go'); v.setp('SCR_USER1', n)
else:
    C = M; pre = ll(N0, 0); L = [(C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(0, 0), 0, 3), (194, 1, 0, 0, 0, 0, 0, 0, 3), (C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(N0-8, e0*.55), 0, 3), (C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(25, 0), 0, 3), (C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(-2, 0), 0, 3)]
    mission(v, L); assert v.mode('AUTO'); mark(v, 'go')
v.wait(lambda: k[0] > 0 or k[6] < -1.1, 150); print('RESULT', tag, 'jam', k[0], 'last trailer n %.2f e %.2f yaw %.1f' % (k[6], k[7], math.degrees(k[8]))); sleep(v, 4); v.disarm(); s.finish(); ph.close()
