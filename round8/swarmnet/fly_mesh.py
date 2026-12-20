"""Fly Kwaku Richter's AP_SwarmMesh leader-follower test (GSoC 2026, ArduPilot PR #33881) with extra logging for the short.

    python swarmnet/fly_mesh.py ff     his swarm_follower.lua as written (slot position + leader velocity feed-forward)
    python swarmnet/fly_mesh.py noff   the same script with the velocity feed-forward branch switched off
    python swarmnet/fly_mesh.py flood  his first test's rates: every drone streams position 5 Hz + status 2 Hz

In ff/noff only the leader talks (P2P_SR_POSITION 5 on the leader, 0 on followers, no status streams), which is what
his swarm_formation_scale_test.py does: followers broadcasting their own position flood the mesh and delay the
leader's packets. In SITL each drone drains about one mesh datagram per 100 Hz tick, so 12 chatty peers (about 200
packets/s) build a backlog and followers steer to a leader position that keeps getting older; 'flood' shows that.

Uses his tools/swarm_formation_test.py helpers for the parameter file and the ring of slots, so every follower gets
the same mesh setup as his test (P2P_TYPE 10 = SITL multicast mesh, MAV_SYSID per drone, broadcast, TTL 1).
Nothing but the mesh tells a follower where the leader is: the script reads swarm:get_peer_location(leader).
The leader flies a box with velocity commands. Writes runs/mesh_<variant>/log.jsonl (GLOBAL_POSITION_INT, ATTITUDE,
STATUSTEXT per drone, wall time) and events.json. Each follower also keeps a DataFlash log with SMGP rows
(every leader/peer position packet it received over the mesh)."""
import os, sys, time, json, math, shutil, subprocess, threading
from pathlib import Path
from pymavlink import mavutil
M = mavutil.mavlink
SM = os.environ.get('SWARMMESH_DIR', '/root/swarmmesh')
sys.path.insert(0, f'{SM}/libraries/AP_SwarmMesh/tools')
import swarm_formation_test as T      # his helpers (main() is not run)

VAR = sys.argv[1] if len(sys.argv) > 1 else 'ff'
NF = int(os.environ.get('NFOLLOW', 12)); RADIUS = float(os.environ.get('RADIUS', 9.0)); ALT = 15.0
SPEED = float(os.environ.get('LSPEED', 3.0)); LEG = float(os.environ.get('LEG', 12.0))
RD = Path(__file__).resolve().parents[1] / 'runs' / f'mesh_{VAR}'
shutil.rmtree(RD, ignore_errors=True); RD.mkdir(parents=True)
BIN = f'{SM}/build/sitl/bin/arducopter'
COPTER_PARM = f'{SM}/Tools/autotest/default_params/copter.parm'
LUA = Path(f'{SM}/libraries/AP_Scripting/applets/swarm_follower.lua').read_text()
if VAR == 'noff':
    assert 'if neu and cached_vel then' in LUA
    LUA = LUA.replace('if neu and cached_vel then', 'if false then   -- feed-forward switched off for the comparison')

offs = T.formation_offsets(NF, RADIUS)
procs = []
for idx in range(NF + 1):
    sid = idx + 1; fol = sid != 1
    wd = RD / f'inst_{idx}'; wd.mkdir()
    if fol:
        n, e = offs[sid - 2]
        cfg = dict(leader_sysid=1, north=n, east=e, formation_alt=ALT, expected_peers=NF)
        home = (*T.meters_to_latlon(T.BASE_LAT, T.BASE_LON, n, e), T.BASE_ALT, 0)
        (wd / 'scripts').mkdir(); (wd / 'scripts' / 'swarm_follower.lua').write_text(LUA)
    else:
        cfg = {}; home = (T.BASE_LAT, T.BASE_LON, T.BASE_ALT, 0)
    T.write_param_file(wd / 'defaults.parm', sid, NF + 1, 0 if (fol and VAR != 'flood') else 5, fol, cfg)
    if VAR != 'flood':
        s_ = (wd / 'defaults.parm').read_text().replace('P2P_SR_EXT_STAT 2', 'P2P_SR_EXT_STAT 0'); (wd / 'defaults.parm').write_text(s_)
    with open(wd / 'defaults.parm', 'a') as f:           # log every peer position packet a follower receives
        f.write('P2P_LOG_HZ 200\nP2P_LOG_MASK 4\nWPNAV_SPEED 800\nWPNAV_ACCEL 400\n')
    procs.append(subprocess.Popen([BIN, '-w', '--model', '+', '--speedup', '1', '--home', ','.join(map(str, home)),
                                   '--defaults', f'{COPTER_PARM},{wd}/defaults.parm', f'-I{idx}'],
                                  cwd=wd, stdout=open(wd / 'sitl.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True))
print('launched', len(procs), flush=True)
sniff = subprocess.Popen([sys.executable, str(Path(__file__).parent / 'sniff_mesh.py'), str(RD / 'mesh_packets.jsonl'), '400'])
time.sleep(12)

rec = open(RD / 'log.jsonl', 'w'); rl = threading.Lock(); T0 = time.time()
KEEP = {'GLOBAL_POSITION_INT', 'ATTITUDE', 'STATUSTEXT', 'HEARTBEAT'}
class V:
    def __init__(s, idx):
        s.idx = idx; s.sid = idx + 1; s.st = {}
        for _ in range(30):
            try:
                s.m = mavutil.mavlink_connection(f'tcp:127.0.0.1:{5760 + 10 * idx}', source_system=250); break
            except Exception: time.sleep(1)
        s.m.wait_heartbeat(timeout=30)
        threading.Thread(target=s.run, daemon=True).start()
    def interval(s, mid, hz):
        s.m.mav.command_long_send(s.m.target_system, s.m.target_component, M.MAV_CMD_SET_MESSAGE_INTERVAL, 0, mid, int(1e6 / hz), 0, 0, 0, 0, 0)
    def run(s):
        while True:
            m = s.m.recv_match(blocking=True, timeout=1)
            if m is None: continue
            t = m.get_type()
            if t not in KEEP: continue
            s.st[t] = m
            d = m.to_dict(); d['_d'] = s.idx; d['_t'] = time.time() - T0
            with rl: rec.write(json.dumps(d) + '\n')
vs = [V(i) for i in range(NF + 1)]
for _ in range(3):
    for v in vs:
        v.interval(M.MAVLINK_MSG_ID_GLOBAL_POSITION_INT, 20); v.interval(M.MAVLINK_MSG_ID_ATTITUDE, 20)
    time.sleep(1)
print('connected', flush=True)

def wait(cond, to, what):
    t = time.time()
    while time.time() - t < to:
        if cond(): return True
        time.sleep(0.5)
    print('timeout', what, flush=True); return False
def armed(v):
    h = v.st.get('HEARTBEAT'); return h is not None and h.base_mode & M.MAV_MODE_FLAG_SAFETY_ARMED
def ok_pre(v):
    return any('EKF3 IMU0 is using GPS' in getattr(x, 'text', '') or 'is using GPS' in getattr(x, 'text', '') for x in [v.st.get('STATUSTEXT')]) or True

time.sleep(40)          # EKF + GPS settle
EV = {'t0_wall': T0}
for v in vs: v.m.set_mode(4)
time.sleep(1)
for k in range(80):
    for v in vs:
        if not armed(v):
            v.m.mav.command_long_send(v.m.target_system, v.m.target_component, M.MAV_CMD_COMPONENT_ARM_DISARM, 0, 1, 0, 0, 0, 0, 0, 0)
    time.sleep(1.5)
    if all(armed(v) for v in vs): break
print('armed', sum(bool(armed(v)) for v in vs), flush=True)
EV['takeoff'] = time.time() - T0
for v in vs:
    v.m.mav.command_long_send(v.m.target_system, v.m.target_component, M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 0, ALT)
wait(lambda: all(v.st.get('GLOBAL_POSITION_INT') and v.st['GLOBAL_POSITION_INT'].relative_alt > ALT * 900 for v in vs), 60, 'climb')
EV['at_alt'] = time.time() - T0
for v in vs[1:]:
    v.m.mav.param_set_send(v.m.target_system, v.m.target_component, b'SCR_USER6', 1.0, M.MAV_PARAM_TYPE_REAL32)
time.sleep(18)
L = vs[0]
def vel(vn, ve):
    L.m.mav.set_position_target_local_ned_send(0, L.m.target_system, L.m.target_component, M.MAV_FRAME_LOCAL_NED,
                                               T.VEL_ONLY_TYPEMASK, 0, 0, 0, vn, ve, 0, 0, 0, 0, 0, 0)
EV['legs'] = []
for (vn, ve) in [(SPEED, 0), (0, SPEED), (-SPEED, 0), (0, -SPEED)]:
    EV['legs'].append([time.time() - T0, vn, ve]); t = time.time()
    while time.time() - t < LEG:
        vel(vn, ve); time.sleep(0.1)
EV['stop'] = time.time() - T0
t = time.time()
while time.time() - t < 10:
    vel(0, 0); time.sleep(0.1)
EV['end'] = time.time() - T0
EV.update(NF=NF, RADIUS=RADIUS, ALT=ALT, SPEED=SPEED, LEG=LEG, offsets=offs, base=[T.BASE_LAT, T.BASE_LON], var=VAR)
json.dump(EV, open(RD / 'events.json', 'w'), indent=1)
for v in vs: v.m.set_mode(9)        # LAND
time.sleep(4)
rec.flush()
for p in procs:
    p.terminate()
for p in procs:
    try: p.wait(5)
    except Exception: p.kill()
sniff.kill()
print('done', VAR, flush=True)
