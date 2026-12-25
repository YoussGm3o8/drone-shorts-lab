"""Boat docking itself between a pier and a yacht, ArduRover Dock mode. python flights/fly_dock.py <tag> <heading correction 0/1> <current m/s towards east> <inst> [start n] [start e] [extra K=V ...]"""
import sys; sys.path.insert(0, 'lib'); from sim import *; from phys import Phys; from boat import Boat
tag, corr, cur, inst = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]); n0, e0 = (float(x) for x in sys.argv[5:7]) if len(sys.argv) > 6 else (-15, -7)
EX = {a.split('=')[0]: float(a.split('=')[1]) for a in sys.argv[7:]}
GAP, LEN = 1.7, 6.0            # berth: width, length. boat is 1.1 m wide, 2.4 m long. the quay is at north = 0
W = [(0, 5, -20, 20), (-LEN, 0, -GAP/2-1.2, -GAP/2), (-LEN-2.5, -.3, GAP/2, GAP/2+3)]   # quay, pier, yacht: n0 n1 e0 e1
hd = math.atan2(-e0, -n0)
s = Sitl(tag, 'rover', 'JSON:127.0.0.1', ['rover.parm'], home=HOME, inst=inst); ph = Phys(Boat, s.rd / 'phys.npy', inst, start=(n0, e0, hd), walls=W); v = s.launch()
P = dict(FRAME_CLASS=2, FRAME_TYPE=0, SERVO1_FUNCTION=73, SERVO3_FUNCTION=74, SERVO1_TRIM=1500, SERVO3_TRIM=1500, SIM_RATE_HZ=200, SCHED_LOOP_RATE=100, ARMING_SKIPCHK=-1, FS_THR_ENABLE=0, FS_GCS_ENABLE=0, FS_CRASH_CHECK=0, MOT_SLEWRATE=0,
  CRUISE_SPEED=2, CRUISE_THROTTLE=49, ATC_SPEED_P=.6, ATC_SPEED_I=.4, ATC_STR_RAT_FF=.7, ATC_STR_RAT_P=.6, ATC_STR_RAT_I=.4, ATC_STR_RAT_MAX=70, ATC_STR_ACC_MAX=120, ATC_ACCEL_MAX=1, ATC_DECEL_MAX=.6, PSC_POS_P=.6, PSC_VEL_P=1, ATC_TURN_MAX_G=.12, WP_SPEED=2, LOIT_RADIUS=1.5,
  PLND_ENABLED=1, PLND_TYPE=1, PLND_ORIENT=0, DOCK_SPEED=1.3, DOCK_STOP_DIST=2.05, DOCK_DIR=0, DOCK_HDG_CORR_EN=corr, DOCK_HDG_CORR_WT=.75, SIM_WAVE_ENABLE=0, SIM_WIND_SPD=0, LOG_BITMASK=65535, SIM_GPS1_NUMSATS=20, PLND_XY_DIST_MAX=0, PLND_LAG=.02) | EX
setp_all(v, P); v = restart(s); setp_all(v, P); assert v.ready(200); assert v.mode('MANUAL'); assert v.arm(60); ph.set('cur', (0, cur)); 
import random; random.seed(1); k = ph.shm; TAG = (.6, 0.0); lt = [0.0]; bp = v.pump
def cam(t=0.0):
    '''the bow camera: sees the tag on the quay 25 times a second (within 50 deg either side) and reports it as LANDING_TARGET'''
    if time.time()-lt[0] > .04:
        lt[0] = time.time(); dn, de, y = TAG[0]-k[0], TAG[1]-k[1], k[2]; f, r = math.cos(y)*dn+math.sin(y)*de, -math.sin(y)*dn+math.cos(y)*de
        if f > .2 and abs(math.atan2(r, f)) < math.radians(50):
            d = math.hypot(f, r); f *= 1+random.gauss(0, .004); r += random.gauss(0, .003)*d
            v.c.mav.landing_target_send(0, 0, 12, 0, 0, d, 0, 0, 0, r, f, [1, 0, 0, 0], 2, 1)
    return bp(t)
v.pump = cam; sleep(v, 5)
mark(v, 'dock'); v.c.mav.command_long_send(v.c.target_system, v.c.target_component, 176, 0, 1, 8, 0, 0, 0, 0, 0)
v.wait(lambda: any('Docking complete' in x for _, x in v.texts), 34); sleep(v, 3); v.disarm(); s.finish(); ph.close()
