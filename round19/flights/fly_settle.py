"""Straight down into its own air, on lib/settle.py. python flights/fly_settle.py <tag> <inst> <alt> <down|side|fwd>
down: LOITER, stick full down, then full up and nothing else. side: the same, then the stick sideways too. fwd: comes down while flying forwards."""
import sys; sys.path.insert(0, 'lib'); from sim import *; from phys import Phys; from settle import Settle
tag, inst, ALT, how = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; ZUP = float(sys.argv[5]) if len(sys.argv) > 5 else 28
s = Sitl(tag, 'heli', 'JSON:127.0.0.1', ['copter-heli.parm'], home=HOME, inst=inst, speedup=1); ph = Phys(Settle, s.rd/'phys.npy', inst); v = s.launch(); k = ph.shm
P = dict(LOG_BITMASK=65535 | 1 << 17, LOG_DISARMED=0, RC_OVERRIDE_TIME=-1, ARMING_SKIPCHK=-1, FS_EKF_ACTION=0, FS_CRASH_CHECK=0, FS_VIBE_ENABLE=0, SIM_RATE_HZ=400, H_COL_LAND_MIN=-2, H_COL_MAX=1660, IM_STB_COL_1=0, IM_STB_COL_2=33, IM_STB_COL_3=67, IM_STB_COL_4=100, H_RSC_RUNUP_TIME=10, WP_SPD_UP=3, WP_ACC_Z=1.5, SIM_WIND_SPD=0,
    PILOT_SPD_UP=3, PILOT_SPD_DN=4.2, PILOT_ACC_Z=2.5, LOIT_SPEED_MS=9, LOIT_ACC_MAX_M=4, LOIT_BRK_DELAY=.3)
setp_all(v, P); v = restart(s); setp_all(v, P); rc(v, ch3=1000, ch8=1000); v.mode('STABILIZE'); assert v.ready(200), 'ekf'; rc(v, ch3=1000, ch8=1000); assert v.arm(100), 'arm'
rc(v, ch3=1000, ch8=2000); sleep(v, 13); v.mode('GUIDED'); rc(v, ch3=1500, ch8=2000); v.takeoff(ALT); v.wait(lambda: -v.ned()[2] > ALT-.7, 90); sleep(v, 2)
v.mode('LOITER'); rc(v, ch3=1500, ch8=2000); sleep(v, 3)
if how == 'fwd':
    mark(v, 'forward'); rc(v, ch3=1500, ch2=1200, ch8=2000); sleep(v, 2.5); mark(v, 'down'); rc(v, ch3=1000, ch2=1200, ch8=2000)
    v.wait(lambda: k[1] < 11, 60); mark(v, 'slow'); rc(v, ch3=1400, ch2=1350, ch8=2000); v.wait(lambda: k[1] < 5, 30); rc(v, ch3=1400, ch2=1500, ch8=2000); sleep(v, 2.5); mark(v, 'land'); v.mode('LAND'); v.wait(lambda: k[1] < .3, 40); sleep(v, 3)
else:
    mark(v, 'down'); rc(v, ch3=1000, ch8=2000); v.wait(lambda: k[1] < ZUP, 60); mark(v, 'full up'); rc(v, ch3=2000, ch8=2000)
    if how == 'side': sleep(v, 2.2); mark(v, 'side'); rc(v, ch3=2000, ch1=1850, ch8=2000); sleep(v, 5); rc(v, ch3=1500, ch1=1500, ch8=2000); sleep(v, 5)
    else: v.wait(lambda: k[1] < .6, 60); sleep(v, 4)
print(v.texts[-6:]); s.finish(); ph.close()
