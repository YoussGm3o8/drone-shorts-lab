"""3 m jet hydroplane at 200 mph under ArduRover. python flights/jetboat.py <tag> <foils 0/1> <gust at north m, 0 = none> <jet dies at north m, 0 = never> <inst> [K=V ...]"""
import sys; sys.path.insert(0, 'lib'); from sim import *; from phys import Phys; from jetboat import Jetboat
tag, foils, gust, cut, inst = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); EX = {a.split('=')[0]: float(a.split('=')[1]) for a in sys.argv[6:]}
s = Sitl(tag, 'rover', 'JSON:127.0.0.1', ['rover.parm'], home=HOME, inst=inst, scripts=['flights/lua/foils.lua'] if foils else ())
ph = Phys(Jetboat, s.rd / 'phys.npy', inst, foils=foils, gust=(gust or 1e9, 36, 2.3), cut=cut or 1e9); ph.set('jet', 0); v = s.launch(); k = ph.shm
P = dict(FRAME_CLASS=2, SERVO1_FUNCTION=26, SERVO3_FUNCTION=70, SERVO3_MIN=1100, SERVO3_MAX=1900, SERVO3_TRIM=1100, SERVO5_FUNCTION=94, SERVO6_FUNCTION=95, SERVO7_FUNCTION=96, SCR_ENABLE=1, SIM_RATE_HZ=400, SCHED_LOOP_RATE=400, ARMING_SKIPCHK=-1, FS_THR_ENABLE=0, FS_GCS_ENABLE=0, FS_CRASH_CHECK=0,
  MOT_SLEWRATE=0, MOT_THR_MAX=100, CRUISE_SPEED=89.4, CRUISE_THROTTLE=33, WP_SPEED=89.4, ATC_SPEED_P=.08, ATC_SPEED_I=.012, ATC_SPEED_IMAX=.25, ATC_ACCEL_MAX=0, ATC_STR_RAT_FF=.11, ATC_STR_RAT_P=.05, ATC_STR_RAT_I=.05, ATC_STR_RAT_MAX=60, ATC_STR_ANG_P=1.2, ATC_TURN_MAX_G=.5, WP_ACCEL=9, WP_RADIUS=10,
  INS_GYRO_FILTER=60, INS_ACCEL_FILTER=40, RNGFND4_TYPE=100, RNGFND4_ORIENT=25, RNGFND4_MIN=.01, RNGFND4_MAX=12, SIM_WAVE_ENABLE=0, SIM_WIND_SPD=0, LOG_BITMASK=65535, SIM_GPS1_NUMSATS=20, EK3_SRC1_POSZ=1) | EX
setp_all(v, P); v = restart(s); setp_all(v, P | dict(SCR_USER1=.08)); v = restart(s); setp_all(v, P | dict(SCR_USER1=.08)); assert v.ready(200)
assert v.mode('MANUAL'); assert v.arm(60); sleep(v, 1.5); ph.set('jet', 1); mark(v, 'go'); assert v.mode('GUIDED'); t0 = now(v); lt = 0
while now(v)-t0 < 60:
    v.pump(.05)
    if time.time()-lt > .25: lt = time.time(); v.c.mav.set_attitude_target_send(0, v.c.target_system, v.c.target_component, 7, [1, 0, 0, 0], 0, 0, 0, 1.0)     # heading north, full cruise speed
    if cut and k[0] > cut and k[1] < 12: break
    if not cut and (k[0] > 2300 or (k[0] > 900 and k[1] < 7)): break
    if int(now(v)-t0) % 3 == 0 and v.boot_s()-getattr(v, '_p', 0) > 1: v._p = v.boot_s(); print(f'{now(v)-t0:5.1f} n {k[0]:.0f} v {k[1]:.1f} z {-k[2]:.2f}', flush=True)
sleep(v, 1); v.disarm(); s.finish(); ph.close(); print('done', tag, round(now(v)-t0, 1))
