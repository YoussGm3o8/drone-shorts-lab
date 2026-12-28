"""Many ArduCopters hover in a wall, the one at the top gets switched off. python flights/fly_domino.py <tag> <columns> <rows> <gap sideways> <gap up> [which one] [first instance]
Every drone is a stock ArduCopter 4.7.3 of its own: GUIDED, takeoff, one position target. Switched off = a forced disarm."""
import sys, os, time, math, subprocess, shutil; sys.path[:0] = ['lib', 'lib10']; from swarm import World; from pathlib import Path; import numpy as np; from pymavlink import mavutil
M = mavutil.mavlink; a = sys.argv; tag = a[1]; NC, NR = int(a[2]), int(a[3]); GH, GV = float(a[4]), float(a[5]); n = NC*NR if NC else NR*(NR+1)//2; OFF = int(a[6]) if len(a) > 6 else NC//2; BASE = int(a[7]) if len(a) > 7 else 0; H0 = float(a[8]) if len(a) > 8 else 5.
rd = Path('runs')/tag; shutil.rmtree(rd, ignore_errors=True); rd.mkdir(parents=True); AP = Path(os.environ['ARDUPILOT_DIR'])
# number 0 is top left, numbers run along the row and then down
slot = [(0., (c-(NC-1)/2)*GH, H0+(NR-1-r)*GV) for r in range(NR) for c in range(NC)]; pads = [(-2.2*(r+1), (c-(NC-1)/2)*max(GH, 1.6)) for r in range(NR) for c in range(NC)]
row = [r for r in range(NR) for c in range(NC)]
if NC == 0:                                                 # a pyramid: one on top, one more in every row below, each row shifted by half a gap
    row = [r for r in range(NR) for c in range(r+1)]; slot = [(0., (c-r/2)*GH, H0+(NR-1-r)*GV) for r in range(NR) for c in range(r+1)]; pads = [(-2.2*(r+1), (c-r/2)*max(GH, 1.6)) for r in range(NR) for c in range(r+1)]
row = np.array(row)
P = dict(FRAME_CLASS=1, FRAME_TYPE=1, LOG_BACKEND_TYPE=0, ARMING_SKIPCHK=-1, FS_EKF_ACTION=0, FS_CRASH_CHECK=1, FS_VIBE_ENABLE=0, FS_THR_ENABLE=0, FS_GCS_ENABLE=0, SIM_RATE_HZ=400, DISARM_DELAY=0, SIM_ACC1_RND=.05, SIM_GPS1_NUMSATS=20, SIM_WIND_SPD=0, SIM_BARO_RND=.05,
  MOT_SPIN_MIN=.1, MOT_SPIN_MAX=.95, MOT_SPIN_ARM=.05, MOT_THST_EXPO=.65, MOT_THST_HOVER=.25, MOT_BAT_VOLT_MAX=0, MOT_PWM_MIN=1000, MOT_PWM_MAX=2000, INS_GYRO_FILTER=80, INS_ACCEL_FILTER=40, SIM_VIB_MOT_MAX=0, ATC_RAT_RLL_P=.10, ATC_RAT_RLL_I=.10, ATC_RAT_RLL_D=.0025, ATC_RAT_PIT_P=.10, ATC_RAT_PIT_I=.10, ATC_RAT_PIT_D=.0025,
  ATC_RAT_YAW_P=.4, ATC_RAT_YAW_I=.05, ATC_ANG_RLL_P=10, ATC_ANG_PIT_P=10, ATC_ANG_YAW_P=5, WP_SPD=3, WP_ACC=2, WP_SPD_UP=4, PSC_NE_POS_P=1.5, SCHED_LOOP_RATE=400)
(rd/'p.parm').write_text((AP/'Tools/autotest/default_params/copter.parm').read_text()+'\n'+'\n'.join(f'{k} {v}' for k, v in P.items())+'\n')
w = World(pads, rd/'world.npz', BASE, float(os.environ.get('TW', 4)), float(os.environ.get('WASH', 1))); pr = []
for i in range(n):
    d = rd/f'i{i}'; d.mkdir(); pr.append(subprocess.Popen([str(AP/'build/sitl/bin/arducopter'), '-w', '--model', 'JSON:127.0.0.1', '--speedup', '5', '--home', '-35.363261,149.165230,584,0', f'-I{BASE+i}', '--defaults', str((rd/'p.parm').resolve())], cwd=d, stdout=open(d/'log', 'w'), stderr=subprocess.STDOUT))
time.sleep(2); C = [mavutil.mavlink_connection(f'tcp:127.0.0.1:{5760+10*(BASE+i)}', source_system=255, retries=30) for i in range(n)]; ekf = [0]*n; md = [0]*n; T0 = time.time(); W0 = w.t
def pump():
    for i, c in enumerate(C):
        while True:
            m = c.recv_match(blocking=False)
            if m is None: break
            t = m.get_type()
            if t == 'EKF_STATUS_REPORT': ekf[i] = m.flags
            if t == 'HEARTBEAT': md[i] = (m.custom_mode, bool(m.base_mode & 128)); c.target_system, c.target_component = m.get_srcSystem(), m.get_srcComponent()
def slp(dt):
    t = w.t
    while w.t-t < dt: pump(); time.sleep(.01)
def until(f, tmo, every=None, dt=1.):
    t = w.t; l = -9
    while w.t-t < tmo:
        pump(); 
        if f(): return True
        if every and w.t-l > dt: l = w.t; every()
        time.sleep(.01)
    print('timeout', [i for i in range(n)][:0], flush=True); return False
def ck(x): print(f'{time.time()-T0:6.1f} wall {w.t:6.1f} sim {x}', flush=True)
until(lambda: all(isinstance(m, tuple) for m in md), 60); ck('heartbeats')
for c in C: c.mav.command_long_send(c.target_system, 1, M.MAV_CMD_SET_MESSAGE_INTERVAL, 0, M.MAVLINK_MSG_ID_EKF_STATUS_REPORT, 500000, 0, 0, 0, 0, 0)
until(lambda: all((f & 0x18) == 0x18 for f in ekf), 90); ck('ekf')
def go():
    for i, c in enumerate(C):
        if md[i][0] != 4: c.mav.set_mode_send(c.target_system, 1, 4)
        elif not md[i][1]: c.mav.command_long_send(c.target_system, 1, 400, 0, 1, 0, 0, 0, 0, 0, 0)
until(lambda: all(m == (4, True) for m in md), 40, go); ck('armed')
def tk():
    for i, c in enumerate(C):
        if w.P[i][2] > -.5: c.mav.command_long_send(c.target_system, 1, 22, 0, 0, 0, 0, 0, 0, 0, slot[i][2])
until(lambda: all(-w.P[:, 2] > np.array([s[2] for s in slot])-.4), 60, tk, 2.); ck('up')
lat = lambda x: int((-35.363261+x/111319.5)*1e7); lon = lambda e: int((149.165230+e/(111319.5*math.cos(math.radians(35.363261))))*1e7)
for r in range(1):
    for i in range(n): C[i].mav.set_position_target_global_int_send(0, C[i].target_system, 1, M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT, 0b100111111000, lat(slot[i][0]), lon(slot[i][1]), slot[i][2]-.0, 0, 0, 0, 0, 0, 0, 0., 0)
S = np.array(slot)*[1, 1, -1]; until(lambda: np.abs(w.P-S).max() < .25 and np.abs(w.V).max() < .3, 25); slp(2); E = np.abs(w.P-S).max(0); print('per row, metres too low', [round(float((w.P-S)[row == r, 2].max()), 2) for r in range(NR)], 'sideways', [round(float(np.abs(w.P-S)[row == r, :2].max()), 2) for r in range(NR)]); ck(f'in place, worst offset {np.round(E, 2)} dead {w.dead.sum()}'); w.set('coll', 1); w.set('rec', 1); slp(2.5); ck(f'before: dead {w.dead.sum()}')
C[OFF].mav.command_long_send(C[OFF].target_system, 1, 400, 0, 0, 21196, 0, 0, 0, 0, 0); toff = w.t; ck(f'OFF {OFF}')
for k in range(20):
    slp(.5); p = w.P; print(f'{w.t-toff:.1f}s flying {(p[:, 2] < -1).sum()} hurt {(w.dead > 0).sum()} rows left {[int((p[row == r, 2] < -1.5).sum()) for r in range(NR)]}', flush=True)
w.close(); [p.kill() for p in pr]; [p.wait() for p in pr]; print('toff', toff); (rd/'info.json').write_text(__import__('json').dumps(dict(toff=toff, slot=slot, off=OFF)))
