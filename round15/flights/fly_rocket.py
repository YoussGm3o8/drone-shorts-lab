"""python flights/fly_rocket.py <tag> <flip height> [top] [inst]"""
import sys; sys.path.insert(0, 'lib'); from sim import *; from phys import Phys; from rocket import Rocket
tag, flip = sys.argv[1], float(sys.argv[2]); top = float(sys.argv[3]) if len(sys.argv) > 3 else 60; inst = int(sys.argv[4]) if len(sys.argv) > 4 else 0
P = dict(FRAME_CLASS=8, FRAME_TYPE=0, SERVO5_FUNCTION=37, SERVO6_FUNCTION=38, SERVO1_FUNCTION=33, SERVO2_FUNCTION=34, SERVO3_FUNCTION=35, SERVO4_FUNCTION=36,
  SERVO9_FUNCTION=94, SERVO10_FUNCTION=95, SERVO11_FUNCTION=96, SERVO12_FUNCTION=97, **{f'SERVO{i}_{k}': v for i in range(9, 13) for k, v in (('MIN', 1000), ('MAX', 2000))},
  **{f'SERVO{i}_{k}': v for i in range(1, 5) for k, v in (('MIN', 1000), ('MAX', 2000), ('TRIM', 1500))},
  SCR_ENABLE=1, SCR_USER1=flip, SCR_USER2=top, SCR_USER3=230/(12*9.81), SCR_HEAP_SIZE=200000, GUID_OPTIONS=0, FS_CRASH_CHECK=0, ATC_ANGLE_BOOST=0, MOT_THST_EXPO=0, MOT_THST_HOVER=.51, MOT_HOVER_LEARN=0,
  MOT_SPIN_ARM=0.10, MOT_SPIN_MIN=0.15, MOT_SPIN_MAX=1.0, MOT_PWM_MIN=1000, MOT_PWM_MAX=2000, ATC_THR_MIX_MAX=.1, ATC_THR_MIX_MIN=.1, ATC_THR_MIX_MAN=.1, FS_THR_ENABLE=0, FS_EKF_ACTION=0, FENCE_ENABLE=0, ARMING_SKIPCHK=-1,
  ATC_RAT_RLL_P=1.1, ATC_RAT_RLL_I=.6, ATC_RAT_RLL_D=.04, ATC_RAT_RLL_IMAX=.4, ATC_RAT_RLL_FLTD=20, ATC_RAT_RLL_FLTT=30, ATC_RAT_RLL_SMAX=0,
  ATC_RAT_PIT_P=1.1, ATC_RAT_PIT_I=.6, ATC_RAT_PIT_D=.04, ATC_RAT_PIT_IMAX=.4, ATC_RAT_PIT_FLTD=20, ATC_RAT_PIT_FLTT=30, ATC_RAT_YAW_P=.35, ATC_RAT_YAW_I=.1, ATC_RAT_YAW_IMAX=.3, ATC_RAT_YAW_FLTE=0,
  ATC_ANG_RLL_P=4, ATC_ANG_PIT_P=4, ATC_ANG_YAW_P=3, ATC_ACC_R_MAX=280, ATC_ACC_P_MAX=330, ATC_ACC_Y_MAX=200, ATC_RATE_P_MAX=200, ATC_INPUT_TC=.1, SCHED_LOOP_RATE=200, SIM_RATE_HZ=800)
if __name__ == '__main__':
    s = Sitl(tag, 'copter', 'JSON:127.0.0.1', ['copter.parm'], home=HOME, speedup=1, inst=inst, scripts=['flights/lua/rocket.lua'])
    ph = Phys(Rocket, s.rd / 'phys.npy', inst); v = s.launch()
    setp_all(v, {'LOG_BITMASK': 65535 | 1 << 17, 'SCR_ENABLE': 1}); setp_all(v, {'FRAME_CLASS': 8}); v = restart(s); setp_all(v, P); v = restart(s)
    assert v.ready(240), 'no ekf'; sleep(v, 3)
    assert v.mode('GUIDED'); assert v.arm(60)
    v.wait(lambda: not v.armed() or any('RKT down' in x for _, x in v.texts), 25); sleep(v, 2.5); v.disarm(); sleep(v, .5); s.finish(); ph.close()
