"""Fly the show (swarm/show.py) with 25 ArduCopter SITL instances (internal quad physics), then return everyone home two ways:

    python swarm/fly_swarm.py naive   every drone switches to ArduCopter's stock RTL at the trigger
    python swarm/fly_swarm.py crth    collective return home: preparation, slowdown along the show paths, then the planned
                                      staggered straight-line return, LAND at NAV_ALT above each takeoff spot

Each drone is flown in GUIDED with position + velocity targets at 10 Hz, from one shared clock, the way a show
player streams a show. At the trigger the wind picks up (SIM_WIND_SPD 6 m/s from the west, turbulent) in both runs.
Writes runs/swarm_<variant>/log.jsonl (per drone LOCAL_POSITION_NED, ATTITUDE, HEARTBEAT, with wall time) and events.json."""
import os, sys, time, json, math, shutil, subprocess
import numpy as np
from pymavlink import mavutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import show as S
M = mavutil.mavlink
AP = os.environ.get('ARDUPILOT_DIR', 'ardupilot')
VAR = sys.argv[1] if len(sys.argv) > 1 else 'crth'
N = int(os.environ.get('NDRONES', S.N))
RD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'runs', f'swarm_{VAR}')
shutil.rmtree(RD, ignore_errors=True); os.makedirs(RD)
LAT0, LON0 = 45.4215, -75.6972     # a field outside Ottawa (the DevCon city)
def ll(e, n): return LAT0 + n / 111320.0, LON0 + e / (111320.0 * math.cos(math.radians(LAT0)))

# GUIDED tracking limits loose enough for the show's moves (default WP_ACC_Z is 1 m/s2, too slow for the lift);
# stock RTL itself still flies home at 5 m/s at RTL_ALT_M
PARAMS = dict(WP_SPD=8, WP_SPD_UP=4, WP_SPD_DN=2.5, WP_ACC=4, WP_ACC_Z=2.5, RTL_SPEED_MS=5, SIM_WIND_SPD=0, SIM_WIND_TURB=0)
procs = []
for i in range(N):
    d = os.path.join(RD, f'i{i}'); os.makedirs(d)
    la, lo = ll(S.HOME[i, 0], S.HOME[i, 1])
    procs.append(subprocess.Popen([f'{AP}/build/sitl/bin/arducopter', '-S', '--model', 'quad', '--speedup', '1', '-I', str(i),
                                   '--defaults', f'{AP}/Tools/autotest/default_params/copter.parm', '--home', f'{la:.8f},{lo:.8f},0,0'],
                                  cwd=d, stdout=open(d + '/sitl.out', 'w'), stderr=subprocess.STDOUT, start_new_session=True))
time.sleep(3)
rec = open(RD + '/log.jsonl', 'w')
KEEP = {'LOCAL_POSITION_NED', 'ATTITUDE', 'HEARTBEAT', 'STATUSTEXT', 'EKF_STATUS_REPORT'}

class D:
    def __init__(self, i):
        self.i = i; self.st = {}
        for k in range(60):
            try: self.c = mavutil.mavlink_connection(f'tcp:127.0.0.1:{5760 + 10 * i}', source_system=255); break
            except Exception: time.sleep(1)
    def pump(self):
        while True:
            m = self.c.recv_match(blocking=False)
            if m is None: return
            ty = m.get_type()
            if ty == 'BAD_DATA': continue
            self.st[ty] = m
            if ty in KEEP:
                dd = m.to_dict(); dd['_i'] = self.i; dd['_w'] = time.time(); rec.write(json.dumps(dd) + '\n')
            if ty == 'STATUSTEXT': print(f'[{self.i}] {m.text}', flush=True)
    def cmd(self, cid, *a):
        a = list(a) + [0] * (7 - len(a)); self.c.mav.command_long_send(1, 1, cid, 0, *a)
    def setp(self, name, val):
        self.c.mav.param_set_send(1, 1, name.encode(), float(val), M.MAV_PARAM_TYPE_REAL32)
    def mode(self, name):
        self.c.mav.set_mode_send(1, M.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, self.c.mode_mapping()[name])
    def mode_is(self, name):
        h = self.st.get('HEARTBEAT'); return h is not None and h.custom_mode == self.c.mode_mapping()[name]
    def armed(self):
        h = self.st.get('HEARTBEAT'); return bool(h and h.base_mode & M.MAV_MODE_FLAG_SAFETY_ARMED)
    def alt(self):
        p = self.st.get('LOCAL_POSITION_NED'); return -p.z if p else 0.0
    def ekf_ok(self):
        e = self.st.get('EKF_STATUS_REPORT'); return e is not None and (e.flags & 0x10) and (e.flags & 0x08)
    def target(self, p, v, a=(0, 0, 0)):
        dp = p - S.HOME[self.i]     # pos + vel + accel feed-forward (type_mask 3072: ignore yaw and yaw rate only)
        self.c.mav.set_position_target_local_ned_send(0, 1, 1, M.MAV_FRAME_LOCAL_NED, 3072, dp[1], dp[0], -dp[2], v[1], v[0], -v[2], a[1], a[0], -a[2], 0, 0)

def aclip(a, lim=4.0):
    a = np.asarray(a, float); n = np.linalg.norm(a, axis=-1, keepdims=True); return a * np.minimum(1, lim / np.maximum(n, 1e-9))
ds = [D(i) for i in range(N)]
def pump_all(t=0.0):
    end = time.time() + t
    while True:
        for d in ds: d.pump()
        if time.time() >= end: return
        time.sleep(0.003)
def until(cond, timeout, what):
    end = time.time() + timeout
    while time.time() < end:
        pump_all(0.1)
        if cond(): return True
    raise RuntimeError('timeout: ' + what)

try:
    def streams(d):
        for mid, hz in ((M.MAVLINK_MSG_ID_LOCAL_POSITION_NED, 20), (M.MAVLINK_MSG_ID_ATTITUDE, 20), (M.MAVLINK_MSG_ID_EKF_STATUS_REPORT, 2)):
            d.cmd(M.MAV_CMD_SET_MESSAGE_INTERVAL, mid, int(1e6 / hz))
    # a SITL instance drops commands sent before it has finished booting, so keep asking until every one streams
    end = time.time() + 300
    while not all(d.ekf_ok() for d in ds):
        if time.time() > end: raise RuntimeError('timeout: ekf ' + str([d.i for d in ds if not d.ekf_ok()]))
        for d in ds:
            if 'EKF_STATUS_REPORT' not in d.st or 'LOCAL_POSITION_NED' not in d.st: streams(d)
        pump_all(3)
    for d in ds:
        for k, v in PARAMS.items(): d.setp(k, v)
    pump_all(5)
    for d in ds: d.mode('GUIDED')
    until(lambda: all(d.mode_is('GUIDED') for d in ds), 30, 'guided')
    for d in ds: d.cmd(M.MAV_CMD_COMPONENT_ARM_DISARM, 1, 21196)
    until(lambda: all(d.armed() for d in ds), 30, 'arm')
    for d in ds: d.cmd(M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, S.Z0)
    until(lambda: all(d.alt() > S.Z0 - 0.25 for d in ds), 60, 'takeoff')
    pump_all(3)
    ev = dict(variant=VAR, n=N)
    t0 = time.time(); ev['show_start'] = t0; trig = False; landing = set(); pl = None
    if VAR == 'crth': pl = S.plan(); tr = [S.rth_track(i, pl) for i in range(N)]
    end_t = S.T_TRIG + 70
    nxt = t0
    while True:
        now = time.time(); t = now - t0
        if t > end_t: break
        if not trig and t >= S.T_TRIG:
            trig = True; ev['trigger'] = now
            for d in ds: d.setp('SIM_WIND_SPD', 6); d.setp('SIM_WIND_DIR', 270); d.setp('SIM_WIND_TURB', 1.5)
            if VAR == 'naive':
                for d in ds: d.mode('RTL')
        if now >= nxt:
            nxt += 0.1
            if VAR == 'naive' and trig:
                if t < S.T_TRIG + 1.0:
                    for d in ds:
                        if not d.mode_is('RTL'): d.mode('RTL')
                ev.setdefault('rtl', 1)
            elif VAR == 'crth' and t >= S.T_STOP:
                tl = t - S.T_STOP
                for d in ds:
                    if d.i in landing: continue
                    dl, t_nav, t_land = pl[d.i]
                    if tl >= t_nav:
                        d.mode('LAND'); landing.add(d.i); ev.setdefault('land', {})[d.i] = now; continue
                    p = tr[d.i](tl)[0]; v = (tr[d.i](tl + 0.05)[0] - tr[d.i](tl - 0.05)[0]) / 0.1
                    a = (tr[d.i](tl + 0.1)[0] - 2 * p + tr[d.i](tl - 0.1)[0]) / 0.01
                    d.target(p, v, aclip(a))
            else:
                ts = S.show_clock(t) if VAR == 'crth' else t
                rate = S.clock_rate(t) if VAR == 'crth' else 1.0
                P = S.show(ts); V = S.vel(S.show, ts) * rate
                A = aclip((S.show(ts + 0.1) - 2 * P + S.show(ts - 0.1)) / 0.01 * rate ** 2)
                for d in ds: d.target(P[d.i], V[d.i], A[d.i])
        pump_all(0.0); time.sleep(0.004)
        if trig and (VAR == 'naive' or len(landing) == N) and t > S.T_TRIG + 5 and all(not d.armed() for d in ds): ev['all_disarmed'] = time.time(); break
    pump_all(3)
    if pl: ev['plan'] = {int(k): list(map(float, v)) for k, v in pl.items()}
    json.dump(ev, open(RD + '/events.json', 'w'), indent=1)
    print('done', VAR, 'landed/disarmed', sum(not d.armed() for d in ds), 'of', N)
finally:
    rec.close()
    for p in procs:
        try: os.killpg(p.pid, 9)
        except Exception: pass
