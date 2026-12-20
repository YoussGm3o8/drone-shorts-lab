"""Fly ArduPlane SITL (internal quadplane physics) with SIM_SHIP and the real
plane_ship_landing.lua applet, the same setup as ArduPilot's ShipLanding autotest.
Logs vehicle + ship (sysid 17) messages to runs/ship_<tag>/log.jsonl"""
import os, sys, time, json, shutil, subprocess, math
from pymavlink import mavutil
M = mavutil.mavlink
AP = os.environ.get('ARDUPILOT_DIR', 'ardupilot')   # ArduPilot checkout, built with ./waf plane
TAG = sys.argv[1] if len(sys.argv) > 1 else 'a'
HOLD_LAPS = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0   # seconds-ish of throttle-high hold at holdoff (MDT GCS control demo)
RD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'runs', f'ship_{TAG}')
shutil.rmtree(RD, ignore_errors=True); os.makedirs(RD + '/scripts')
shutil.copy(f'{AP}/libraries/AP_Scripting/applets/plane_ship_landing.lua', RD + '/scripts/')
HOME = (37.625620, -122.332354, 0.0, 0)
SPEEDUP = 4
p = subprocess.Popen([f'{AP}/build/sitl/bin/arduplane', '-S', '--model', 'quadplane', '--speedup', str(SPEEDUP),
                      '--defaults', f'{AP}/Tools/autotest/default_params/quadplane.parm', '-I0',
                      '--home', ','.join(map(str, HOME))], cwd=RD, stdout=open(RD + '/sitl.out', 'w'), stderr=subprocess.STDOUT)
time.sleep(2)
c = mavutil.mavlink_connection('tcp:127.0.0.1:5760', source_system=255)
rec = open(RD + '/log.jsonl', 'w'); texts = []
state = {}
KEEP = {'GLOBAL_POSITION_INT', 'LOCAL_POSITION_NED', 'ATTITUDE', 'SERVO_OUTPUT_RAW', 'HEARTBEAT', 'STATUSTEXT', 'VFR_HUD', 'SYSTEM_TIME', 'NAV_CONTROLLER_OUTPUT', 'RC_CHANNELS'}
def pump(t=0.0):
    end = time.time() + t
    while True:
        m = c.recv_match(blocking=False)
        if m is None:
            if time.time() >= end: return
            time.sleep(0.002); continue
        ty = m.get_type(); src = m.get_srcSystem()
        if ty == 'BAD_DATA': continue
        state[(src, ty)] = m
        if ty in KEEP:
            d = m.to_dict(); d['_src'] = src; d['_bt'] = boot(); rec.write(json.dumps(d, default=str) + '\n')
        if ty == 'STATUSTEXT' and src == 1:
            texts.append((boot(), m.text)); print(f'[{boot():8.2f}] {m.text}', flush=True)
def boot():
    s = state.get((1, 'SYSTEM_TIME')) or state.get((1, 'ATTITUDE'))
    return getattr(s, 'time_boot_ms', 0) / 1000.0 if s else 0.0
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
            m = state.pop((1, 'PARAM_VALUE'), None)
            if m and m.param_id == name and abs(m.param_value - float(val)) < 1e-3 * max(1, abs(val)): return True
    print('param fail', name, val); return False
def cmd(cid, *a):
    a = list(a) + [0] * (7 - len(a)); c.mav.command_long_send(1, 1, cid, 0, *a)
def streams():
    for mid, hz in ((M.MAVLINK_MSG_ID_GLOBAL_POSITION_INT, 20), (M.MAVLINK_MSG_ID_LOCAL_POSITION_NED, 20), (M.MAVLINK_MSG_ID_ATTITUDE, 20),
                    (M.MAVLINK_MSG_ID_SERVO_OUTPUT_RAW, 20), (M.MAVLINK_MSG_ID_SYSTEM_TIME, 5), (M.MAVLINK_MSG_ID_VFR_HUD, 5),
                    (M.MAVLINK_MSG_ID_NAV_CONTROLLER_OUTPUT, 5), (M.MAVLINK_MSG_ID_RC_CHANNELS, 5)):
        cmd(M.MAV_CMD_SET_MESSAGE_INTERVAL, mid, int(1e6 / hz))
def mode(name):
    mid = c.mode_mapping()[name]
    for _ in range(10):
        c.mav.set_mode_send(1, M.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, mid)
        if wait(lambda: state.get((1, 'HEARTBEAT')) and state[(1, 'HEARTBEAT')].custom_mode == mid, 2): return True
    return False
def mode_now():
    h = state.get((1, 'HEARTBEAT')); return h.custom_mode if h else -1
def armed():
    h = state.get((1, 'HEARTBEAT')); return bool(h and h.base_mode & M.MAV_MODE_FLAG_SAFETY_ARMED)
def has_text(s, after=0): return any(s in t and bt >= after for bt, t in texts)
def thr(pwm):  # RC override of throttle (channel 3) = MDT style GCS control of landing phase
    c.mav.rc_channels_override_send(1, 1, 0, 0, pwm, 0, 0, 0, 0, 0)

def upload_mission(items):
    # items: (cmd, frame, p1..p4, lat, lon, alt)
    n = len(items)
    c.mav.mission_count_send(1, 1, n, 0)
    sent = set()
    end = time.time() + 30
    while time.time() < end and len(sent) < n:
        pump(0.02)
        r = state.pop((1, 'MISSION_REQUEST_INT'), None) or state.pop((1, 'MISSION_REQUEST'), None)
        if r is None: continue
        s = r.seq; cm, fr, p1, p2, p3, p4, la, lo, al = items[s]
        c.mav.mission_item_int_send(1, 1, s, fr, cm, 0, 1, p1, p2, p3, p4, int(la * 1e7), int(lo * 1e7), al, 0)
        sent.add(s)
    ok = wait(lambda: state.get((1, 'MISSION_ACK')) is not None, 5)
    print('mission upload', len(sent), n, ok)

try:
    c.wait_heartbeat(timeout=60); pump(1); streams()
    for k, v in {'SCR_ENABLE': 1, 'SIM_SHIP_ENABLE': 1, 'SIM_SHIP_SPEED': 5, 'Q_WP_SPD': 7.0, 'Q_P_NE_POS_P': 0.25, 'Q_P_NE_VEL_D': 0.25,
                 'Q_P_NE_VEL_I': 0.25, 'Q_P_NE_VEL_P': 1.0, 'SIM_SHIP_DSIZE': 10, 'FOLL_ENABLE': 1, 'FOLL_SYSID': 17, 'FOLL_OFS_TYPE': 1,
                 'SIM_TERRAIN': 0, 'TERRAIN_ENABLE': 0, 'RTL_RADIUS': 80, 'ALT_HOLD_RTL': 6000, 'RTL_ALTITUDE': 60, 'Q_RTL_ALT': 25}.items():
        setp(k, v)
    # reboot so scripting + follow + ship start
    cmd(M.MAV_CMD_PREFLIGHT_REBOOT_SHUTDOWN, 1); time.sleep(3)
    c.close(); time.sleep(1)
    c = mavutil.mavlink_connection('tcp:127.0.0.1:5760', source_system=255)
    c.wait_heartbeat(timeout=60); state.clear(); pump(1); streams()
    setp('SHIP_ENABLE', 1)
    cmd(M.MAV_CMD_SCRIPTING, 3)   # SCRIPTING_CMD_STOP_AND_RESTART
    print('script loaded', wait(lambda: has_text('ShipLanding: loaded'), 30))
    h = HOME
    # VTOL takeoff 40m, cruise out ~600m, then end -> RTL (applet takes over)
    mlat = lambda n: h[0] + n / 111320.0
    mlon = lambda e: h[1] + e / (111320.0 * math.cos(math.radians(h[0])))
    F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT
    items = [(16, 0, 0, 0, 0, 0, h[0], h[1], 0),
             (84, F, 0, 0, 0, 0, 0, 0, 40),
             (16, F, 0, 0, 0, 0, mlat(250), mlon(-350), 60),
             (16, F, 0, 0, 0, 0, mlat(-150), mlon(-650), 60),
             (20, F, 0, 0, 0, 0, 0, 0, 0)]
    upload_mission(items)
    print('ready', wait(lambda: (state.get((1, 'GLOBAL_POSITION_INT')) is not None and boot() > 25), 120))
    pump(8)
    thr(1000)
    assert mode('AUTO')
    for i in range(20):
        cmd(M.MAV_CMD_COMPONENT_ARM_DISARM, 1)
        if wait(armed, 3): break
    print('armed', armed())
    # wait for RTL
    wait(lambda: mode_now() == 11, 600); t_rtl = boot(); print('RTL at', t_rtl)
    # MDT: GCS control of the landing phase (their gcs_value 1/2/3 -> throttle LOW/MID/HIGH via RC override)
    def hold(pwm, until, extra):
        ok = wait_thr(pwm, until, 400)
        t1 = time.time() + extra / SPEEDUP
        while time.time() < t1: thr(pwm); pump(0.2)
        return ok
    def wait_thr(pwm, cond, timeout):
        end = time.time() + timeout / SPEEDUP
        while time.time() < end:
            thr(pwm); pump(0.2)
            if cond(): return True
        return False
    t_hi = boot(); n0 = len(texts)
    def dist_ship():
        a = state.get((1, 'GLOBAL_POSITION_INT')); b = state.get((17, 'GLOBAL_POSITION_INT'))
        if not a or not b: return 1e9
        return math.hypot((a.lat - b.lat) * 1.1132e-2, (a.lon - b.lon) * 1.1132e-2 * math.cos(math.radians(HOME[0])))
    hold(1900, lambda: dist_ship() < 330, 32)   # HIGH: hold at holdoff alt, one loop   # HIGH: hold at holdoff alt
    t_mid = boot(); n1 = len(texts); print('MID at', t_mid)
    hold(1300, lambda: any('Reached target altitude' in t for _, t in texts[n1:]), 25)   # MID: descend to approach alt, keep circling
    thr(1000)
    t_rel = boot(); print('LOW at', t_rel)
    end = time.time() + 600 / SPEEDUP * 3
    while time.time() < end:
        thr(1000); pump(0.2)
        if has_text('Land complete') and not armed(): break
    pump(15 / SPEEDUP * 3)
    json.dump({'texts': texts, 't_rtl': t_rtl, 't_thr_high': t_hi, 't_thr_mid': t_mid, 't_thr_low': t_rel, 'speedup': SPEEDUP}, open(RD + '/events.json', 'w'))
finally:
    rec.close()
    p.terminate(); time.sleep(1); p.kill()
print('done', RD)
