"""A boat above a waterfall. python flights/fly_falls.py <tag> <inst> <hold|off> [steps of current, m/s ...]
The river runs south and the edge is at north = 0. hold: ArduRover LOITER, no anchor. off: motors off."""
import sys, os; sys.path.insert(0, 'lib'); from sim import *; from phys import Phys; from falls import Falls
tag, inst, how = sys.argv[1], int(sys.argv[2]), sys.argv[3]; ST = [float(x) for x in sys.argv[4:]] or [.6, 1.2, 1.7, 2.1, 2.4, 2.7, 3.0]; N0 = float(os.environ.get("N0", 8.0))
RAD = float(os.environ.get("RAD", 1.0))
s = Sitl(tag, 'rover', 'JSON:127.0.0.1', ['rover.parm'], home=HOME, inst=inst); ph = Phys(Falls, s.rd/'phys.npy', inst, start=(N0, 0, 0)); v = s.launch(); k = ph.shm
P = dict(FRAME_CLASS=2, FRAME_TYPE=0, SERVO1_FUNCTION=73, SERVO3_FUNCTION=74, SERVO1_TRIM=1500, SERVO3_TRIM=1500, SIM_RATE_HZ=200, SCHED_LOOP_RATE=100, ARMING_SKIPCHK=-1, FS_THR_ENABLE=0, FS_GCS_ENABLE=0, FS_CRASH_CHECK=0, FS_EKF_ACTION=0, MOT_SLEWRATE=0,
  CRUISE_SPEED=2, CRUISE_THROTTLE=49, ATC_SPEED_P=.9, ATC_SPEED_I=1.6, ATC_SPEED_IMAX=1, ATC_STR_RAT_FF=.4, ATC_STR_RAT_P=.3, ATC_STR_RAT_I=.15, ATC_STR_ANG_P=1.2, ATC_STR_RAT_MAX=40, ATC_STR_ACC_MAX=120, ATC_ACCEL_MAX=1.5, ATC_DECEL_MAX=1.5, WP_SPEED=3, LOIT_RADIUS=RAD, LOIT_TYPE=0, LOIT_SPEED_GAIN=1.6,
  SIM_WAVE_ENABLE=0, SIM_WIND_SPD=0, LOG_BITMASK=65535, SIM_GPS1_NUMSATS=20, SIM_GPS1_NOISE=0)
setp_all(v, P); v = restart(s); setp_all(v, P); assert v.ready(200); assert v.mode('MANUAL'); assert v.arm(60)
if how == 'hold': assert v.mode('LOITER')
sleep(v, 1); mark(v, 'go')
for u in ST:
    ph.set('cur', u); mark(v, 'river %.1f' % u); T = 6 if how == 'hold' else 30; t0 = now(v); v.wait(lambda: k[4] > 0 or now(v)-t0 > T, 60)
    print('n %.2f' % k[0], 'flow %.2f' % k[5], flush=True)
    if k[4] > 0: break
if k[4] == 0: ph.set('cur', 4.0); v.wait(lambda: k[4] > 0, 30)
mark(v, 'over'); sleep(v, 9); v.disarm(); s.finish(); ph.close()
