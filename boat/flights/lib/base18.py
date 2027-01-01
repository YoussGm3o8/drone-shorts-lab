"""Round 18: start ArduCopter 4.7.3 on one of the plants in quadp.py"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from sim import *; from phys import Phys; import quadp
def start(tag, plant, inst=0, params=None, scripts=(), **kw):
    s = Sitl(tag, 'copter', 'JSON:127.0.0.1', ['copter.parm'], home=HOME, inst=inst, scripts=scripts); ph = Phys(plant, s.rd/'phys.npy', inst, **kw); v = s.launch()
    P = dict(FRAME_CLASS=1, FRAME_TYPE=1, LOG_BITMASK=65535 | 1 << 17, LOG_DISARMED=0, ARMING_SKIPCHK=-1, FS_EKF_ACTION=0, FS_CRASH_CHECK=0, FS_VIBE_ENABLE=0, FS_THR_ENABLE=0, FS_GCS_ENABLE=0, SIM_RATE_HZ=400, SIM_WIND_SPD=0, DISARM_DELAY=0, SIM_ACC1_RND=.05, SIM_GPS1_NUMSATS=20,
      MOT_SPIN_MIN=.1, MOT_SPIN_MAX=.95, MOT_SPIN_ARM=.05, MOT_THST_EXPO=.65, MOT_THST_HOVER=.33, MOT_BAT_VOLT_MAX=0, MOT_PWM_MIN=1000, MOT_PWM_MAX=2000, INS_GYRO_FILTER=80, INS_ACCEL_FILTER=40, SIM_VIB_MOT_MAX=0,
      ATC_RAT_RLL_P=.10, ATC_RAT_RLL_I=.10, ATC_RAT_RLL_D=.0025, ATC_RAT_PIT_P=.10, ATC_RAT_PIT_I=.10, ATC_RAT_PIT_D=.0025, ATC_RAT_YAW_P=.4, ATC_RAT_YAW_I=.05, ATC_ANG_RLL_P=10, ATC_ANG_PIT_P=10, ATC_ANG_YAW_P=5) | (params or {})
    setp_all(v, P); v = restart(s); setp_all(v, P); rc(v, ch1=1500, ch2=1500, ch3=1000, ch4=1500); v.setp('SIM_SPEEDUP', 5); assert v.ready(200), 'ekf'; v.setp('SIM_SPEEDUP', 1); return s, v, ph
