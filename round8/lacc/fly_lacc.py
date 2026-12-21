"""Fly ArduPlane SITL built with rubenp02's PR #32070 (AP_L1_Control: add lateral acceleration feedback)
and compare circle and turn tracking with the adaptive gain off (NAVL1_LACC_K_TC 0) and on (stock 4 s).

    LACC_AP=/root/ap_lacc python lacc/fly_lacc.py off            PR built, feedback off (= master behaviour)
    LACC_AP=/root/ap_lacc python lacc/fly_lacc.py on             PR built, feedback on
    NORUDDER=1 ... python lacc/fly_lacc.py off_nr / on_nr              same with the rudder disconnected (no yaw control,
                                                                        like most flying wings)

Default SITL plane, default params except NAVL1_LIM_BANK 65 (as in the PR's own tests).
Mission: takeoff, 5 loiter turns of radius 70 m, a zig-zag of sharp waypoint turns, then RTL.
Writes runs/lacc_<tag>/ with flight.BIN (RLAG, POS, ATT, NTUN, RCOU ...)."""
import os, sys, time, json, shutil, subprocess, math, glob
from pathlib import Path
from pymavlink import mavutil
M = mavutil.mavlink
AP = os.environ.get('LACC_AP', '/root/ap_lacc')   # ArduPilot checkout with PR #32070, built with ./waf plane
TAG = sys.argv[1] if len(sys.argv) > 1 else 'on'
TC = 0.0 if TAG.startswith('off') else float(os.environ.get('TC', 4.0))
NORUDDER = TAG.endswith('_nr') or os.environ.get('NORUDDER') == '1'
SPEEDUP = int(os.environ.get('SPEEDUP', 8)); INST = int(os.environ.get('INST', 0))
RD = Path(__file__).resolve().parent.parent / 'runs' / f'lacc_{TAG}'
shutil.rmtree(RD, ignore_errors=True); RD.mkdir(parents=True)
HOME = (-35.363261, 149.165230, 584, 353)
RADIUS = 70.0
p = subprocess.Popen([f'{AP}/build/sitl/bin/arduplane', '-w', '--model', 'plane', '--speedup', str(SPEEDUP),
                      '--defaults', f'{AP}/Tools/autotest/models/plane.parm', f'-I{INST}', '--home', ','.join(map(str, HOME))],
                     cwd=RD, stdout=open(RD / 'sitl.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True)
time.sleep(3)
c = mavutil.mavlink_connection(f'tcp:127.0.0.1:{5760 + 10 * INST}', source_system=255)
state = {}; texts = []
def boot():
    s = state.get('SYSTEM_TIME') or state.get('ATTITUDE')
    return getattr(s, 'time_boot_ms', 0) / 1000.0 if s else 0.0
def pump(t=0.0):
    end = time.time() + t
    while True:
        m = c.recv_match(blocking=False)
        if m is None:
            if time.time() >= end: return
            time.sleep(0.002); continue
        ty = m.get_type()
        if ty == 'BAD_DATA' or m.get_srcSystem() != 1: continue
        state[ty] = m
        if ty == 'STATUSTEXT':
            texts.append((boot(), m.text)); print(f'[{boot():8.2f}] {m.text}', flush=True)
def wait(cond, timeout):
    end = time.time() + timeout
    while time.time() < end:
        pump(0.05)
        if cond(): return True
    return False
def setp(name, val):
    for _ in range(6):
        c.mav.param_set_send(1, 1, name.encode(), float(val), M.MAV_PARAM_TYPE_REAL32)
        t0 = time.time()
        while time.time() - t0 < 1.5:
            pump(0.02)
            m = state.pop('PARAM_VALUE', None)
            if m and m.param_id == name and abs(m.param_value - float(val)) < 1e-3 * max(1, abs(val)): return True
    print('param fail', name, val); return False
def cmd(cid, *a):
    a = list(a) + [0] * (7 - len(a)); c.mav.command_long_send(1, 1, cid, 0, *a)
def mode(name):
    mid = c.mode_mapping()[name]
    for _ in range(10):
        c.mav.set_mode_send(1, M.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, mid)
        if wait(lambda: state.get('HEARTBEAT') and state['HEARTBEAT'].custom_mode == mid, 2): return True
    return False
def armed():
    h = state.get('HEARTBEAT'); return bool(h and h.base_mode & M.MAV_MODE_FLAG_SAFETY_ARMED)
def upload_mission(items):
    n = len(items); c.mav.mission_count_send(1, 1, n, 0); sent = set(); end = time.time() + 30
    while time.time() < end and len(sent) < n:
        pump(0.02)
        r = state.pop('MISSION_REQUEST_INT', None) or state.pop('MISSION_REQUEST', None)
        if r is None: continue
        s = r.seq; cm, fr, p1, p2, p3, p4, la, lo, al = items[s]
        c.mav.mission_item_int_send(1, 1, s, fr, cm, 0, 1, p1, p2, p3, p4, int(la * 1e7), int(lo * 1e7), al, 0)
        sent.add(s)
    ok = wait(lambda: state.get('MISSION_ACK') is not None, 5); print('mission upload', len(sent), n, ok); return ok
try:
    c.wait_heartbeat(timeout=60); pump(1)
    for mid, hz in ((M.MAVLINK_MSG_ID_SYSTEM_TIME, 5), (M.MAVLINK_MSG_ID_GLOBAL_POSITION_INT, 5), (M.MAVLINK_MSG_ID_MISSION_CURRENT, 2)):
        cmd(M.MAV_CMD_SET_MESSAGE_INTERVAL, mid, int(1e6 / hz))
    prm = dict(LOG_DISARMED=0, NAVL1_LIM_BANK=65, NAVL1_LACC_K_TC=TC, WP_LOITER_RAD=RADIUS, RTL_RADIUS=RADIUS,
               TKOFF_ALT=100, SIM_WIND_SPD=0, LOG_BITMASK=65535)
    if NORUDDER: prm.update(SERVO4_FUNCTION=0)
    for k, x in prm.items(): setp(k, x)
    h = HOME
    mlat = lambda n: h[0] + n / 111320.0
    mlon = lambda e: h[1] + e / (111320.0 * math.cos(math.radians(h[0])))
    F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT
    CX, CY = 350, -250              # loiter centre, m north / east of home
    items = [(16, 0, 0, 0, 0, 0, h[0], h[1], 0),
             (22, F, 0, 0, 0, 0, 0, 0, 100),                                   # takeoff
             (16, F, 0, 0, 0, 0, mlat(CX - RADIUS), mlon(CY - 250), 100),      # line up
             (18, F, 5, 0, RADIUS, 0, mlat(CX), mlon(CY), 100),                # 5 loiter turns, radius 70 m, clockwise
             (16, F, 0, 0, 0, 0, mlat(CX + 300), mlon(CY + 150), 100),         # zig-zag of sharp turns
             (16, F, 0, 0, 0, 0, mlat(CX + 150), mlon(CY + 330), 100),
             (16, F, 0, 0, 0, 0, mlat(CX + 450), mlon(CY + 480), 100),
             (16, F, 0, 0, 0, 0, mlat(CX + 300), mlon(CY + 660), 100),
             (20, F, 0, 0, 0, 0, 0, 0, 0)]
    json.dump(dict(home=HOME, centre=[CX, CY], radius=RADIUS, tc=TC, norudder=NORUDDER, items=items), open(RD / 'mission.json', 'w'))
    assert upload_mission(items)
    assert wait(lambda: boot() > 30, 200), 'boot'
    pump(5)
    assert mode('AUTO'), 'auto'
    for i in range(30):
        cmd(M.MAV_CMD_COMPONENT_ARM_DISARM, 1)
        if wait(armed, 3): break
    print('armed', armed())
    t_rtl = None
    ok = wait(lambda: state.get('HEARTBEAT') and state['HEARTBEAT'].custom_mode == 11, 1500 / SPEEDUP + 60)
    print('rtl', ok, boot())
    pump(60 / SPEEDUP)
    print('done')
finally:
    p.terminate(); p.wait(10)
    logs = sorted(glob.glob(str(RD / 'logs' / '*.BIN')), key=os.path.getmtime)
    if logs: shutil.copy(logs[-1], RD / 'flight.BIN')
