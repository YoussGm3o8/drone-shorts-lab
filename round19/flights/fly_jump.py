"""A buggy jumps a row of toy buses. python flights/fly_jump.py <tag> <inst> <buses> <speed m/s> <0 stock | 1 level script>
ArduRover drives the run-up in AUTO. The lip of the ramp is at 0, 0, the row runs north."""
import sys; sys.path.insert(0, 'lib'); from sim import *; from phys import Phys; from buggy import Buggy
tag, inst, n, V, ctl = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); X0 = float(sys.argv[6]) if len(sys.argv) > 6 else -70
s = Sitl(tag, 'rover', 'JSON:127.0.0.1', ['rover.parm'], home=HOME, inst=inst, scripts=['flights/lua/level.lua']); ph = Phys(Buggy, s.rd/'phys.npy', inst, n=n, start=X0); v = s.launch(); k = ph.shm
P = dict(FRAME_CLASS=1, SERVO1_FUNCTION=26, SERVO3_FUNCTION=70, SERVO1_MIN=1000, SERVO1_MAX=2000, SERVO1_TRIM=1500, SERVO3_MIN=1000, SERVO3_MAX=2000, SERVO3_TRIM=1500, SIM_RATE_HZ=400, SCHED_LOOP_RATE=400, ARMING_SKIPCHK=-1, FS_THR_ENABLE=0, FS_GCS_ENABLE=0, FS_CRASH_CHECK=0, FS_EKF_ACTION=0, MOT_SLEWRATE=0, MOT_THR_MIN=0,
  CRUISE_SPEED=10, CRUISE_THROTTLE=43, WP_SPEED=V, WP_ACCEL=5, ATC_ACCEL_MAX=9, ATC_DECEL_MAX=6, ATC_SPEED_P=.12, ATC_SPEED_I=.12, ATC_BRAKE=1, TURN_RADIUS=.8, ATC_STR_RAT_FF=2.3, ATC_STR_RAT_P=.8, ATC_STR_RAT_I=.4, PSC_POS_P=1.2, PSC_VEL_P=2.5, SIM_MAG1_OFS_X=0, SIM_GPS1_NOISE=0, ATC_STR_RAT_MAX=180, ATC_TURN_MAX_G=.5, WP_RADIUS=2, SIM_WIND_SPD=0, LOG_BITMASK=65535, SCR_ENABLE=1, SCR_USER1=ctl, INS_GYRO_FILTER=60, INS_ACCEL_FILTER=60, SIM_GPS1_NUMSATS=20)
if V > 15: P |= dict(PSC_VEL_P=1.2, ATC_TURN_MAX_G=.35)
setp_all(v, P); v = restart(s); setp_all(v, P); assert v.ready(200); assert v.mode('MANUAL'); assert v.arm(60); sleep(v, 2)
C = M; end = max(60, n*.27+110); L = [(C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(0, 0), 0, 3), (C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, *ll(end, 0), 0, 3)]
mission(v, L); assert v.mode('AUTO'); mark(v, 'go'); v.wait(lambda: k[0] > .1, 60); mark(v, 'jump %.1f m/s' % k[6]); t0 = now(v); x = [0]
v.wait(lambda: (now(v)-t0 > 1 and k[2] < .001 and x[0] == 0 and x.__setitem__(0, k[0])) or now(v)-t0 > 9, 30); print('RESULT', tag, 'touched down %.2f m, row ends %.2f, bus %d, up %.2f, pitch %.0f' % (x[0], .35+n*.27, k[4], k[5], k[3])); v.disarm(); s.finish(); ph.close()
