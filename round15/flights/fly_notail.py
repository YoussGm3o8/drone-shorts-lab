"""The tail rotor quits at height, on lib/heli.py. python flights/fly_notail.py <tag> <inst> <alt> <keep|cut> [seconds before the cut]
keep: LOITER with the engine on. cut: STABILIZE with the engine off, a script moves the collective like a pilot (flat pitch, then a flare), ArduPilot keeps it level."""
import sys; sys.path.insert(0, 'lib'); from sim import *; from phys import Phys; from heli import Heli
tag, inst, ALT, how = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; DEL = float(sys.argv[5]) if len(sys.argv) > 5 else 2
s = Sitl(tag, 'heli', 'JSON:127.0.0.1', ['copter-heli.parm'], home=HOME, inst=inst, speedup=1); ph = Phys(Heli, s.rd/'phys.npy', inst); v = s.launch(); k = ph.shm
P = dict(LOG_BITMASK=65535 | 1 << 17, LOG_DISARMED=0, RC_OVERRIDE_TIME=-1, ARMING_SKIPCHK=-1, FS_EKF_ACTION=0, FS_CRASH_CHECK=0, FS_VIBE_ENABLE=0, SIM_RATE_HZ=400, H_COL_LAND_MIN=-2, IM_STB_COL_1=0, IM_STB_COL_2=33, IM_STB_COL_3=67, IM_STB_COL_4=100, H_RSC_RUNUP_TIME=10, WP_SPD_UP=5, WP_ACC_Z=2, SIM_WIND_SPD=0)
setp_all(v, P); v = restart(s); setp_all(v, P); rc(v, ch3=1000, ch8=1000); v.mode('STABILIZE'); assert v.ready(200), 'ekf'; rc(v, ch3=1000, ch8=1000); assert v.arm(100), 'arm'
rc(v, ch3=1000, ch8=2000); sleep(v, 13); v.mode('GUIDED'); rc(v, ch3=1500, ch8=2000); v.takeoff(ALT); v.wait(lambda: -v.ned()[2] > ALT-.7, 60); sleep(v, 2)
v.mode('LOITER'); rc(v, ch3=1500, ch8=2000); sleep(v, 3)
mark(v, 'tail gone'); ph.set('tail', 0); sleep(v, DEL)
if how == 'cut':
    mark(v, 'engine off'); rc(v, ch3=1100, ch8=1000); v.mode('STABILIZE'); t0 = now(v); fl = False
    while now(v)-t0 < 40 and k[1] > .24:
        h, vz, om = k[1]-.2, k[2], k[0]*30/math.pi; col = -1+(om-1350)/250
        if h < 6: col = max(col, 1+3.2*(vz-max(.5, min(6, 1.35*h+.3))))+0
        if h < 6 and not fl: fl = True; mark(v, 'flare')
        col = max(-2, min(12, col)); rc(v, ch3=int(1000+1000*(col+2)/14), ch8=1000); v.pump(.015)
    rc(v, ch3=1000, ch8=1000); sleep(v, 5)
else:
    mark(v, 'hold'); sleep(v, 12)
    if k[1] > 1: mark(v, 'land'); v.mode('LAND'); v.wait(lambda: k[1] < .3, 40)
    sleep(v, 4)
print(v.texts[-6:]); s.finish(); ph.close()
