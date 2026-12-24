"""Plane Follow applet: one leader on a mission circuit, 4 followers on plane_follow.lua holding a V. All five talk over one MAVLink multicast link."""
import sys; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
import pathlib, threading
S0 = AP / 'libraries/AP_Scripting'; N = int(sys.argv[1]) if len(sys.argv) > 1 else 5; ALT = 45; SPD = float(os.environ.get('SPEED', 1))
OFS = [(0, 0, 0), (-14, 14, 0), (-14, -14, 0), (-28, 28, 0), (-28, -28, 0)]; I0 = 20
P = {'AIRSPEED_CRUISE': 20, 'AIRSPEED_MIN': 13, 'AIRSPEED_MAX': 30, 'SCR_ENABLE': 1, 'SCR_HEAP_SIZE': 300000, 'LOG_BITMASK': 65535, 'SERIAL1_PROTOCOL': 2, 'RC7_OPTION': 301, 'TKOFF_ALT': 45, 'WP_LOITER_RAD': 70, 'ROLL_LIMIT_DEG': 50, 'THR_MAX': 100,
     'RTL_AUTOLAND': 0, 'ARMING_SKIPCHK': -1, 'FOLL_ENABLE': 1, 'MAV2_POSITION': 10, 'SR1_POSITION': 10, 'NAVL1_PERIOD': 16}
def only(v, sid):
    'the shared link forwards every aircraft to every port: keep the messages of this one'
    f = v.c.recv_match
    def g(*a, **k):
        while True:
            m = f(*a, **k)
            if m is None or m.get_srcSystem() == sid: return m
    v.c.recv_match = g; v.c.target_system = sid; return v
def boot(i):
    n0 = -18 * i; e0 = (12 if i % 2 else -12) * ((i + 1) // 2) * .55; la, lo = ll(n0, e0)
    s = Sitl(f'foll{i+1}', 'plane', 'plane', [str(AP / 'Tools/autotest/models/plane.parm')], home=f'{la},{lo},584,0', speedup=SPD, inst=I0 + i, scripts=[S0 / 'applets/plane_follow.lua'] if i else [], extra=['--sysid', str(i + 1), '--serial1', 'mcast:'])
    if i:
        m = s.rd / 'scripts/modules'; (m / 'mavlink').mkdir(parents=True)
        for f in ('pid.lua', 'mavlink_attitude.lua'): shutil.copy(S0 / 'modules' / f, m)
        for f in (S0 / 'modules/MAVLink').glob('*.lua'): shutil.copy(f, m / 'mavlink')
        # the shared messages folder has no ATTITUDE or COMMAND_INT definition: generated below with ArduPilot's own mavgen
        for f in (R10 / 'mavlua/modules/mavlink').glob('*.lua'): shutil.copy(f, m / 'mavlink')
    v = only(s.launch(), i + 1); v.name = f'P{i+1}'; o = OFS[i]
    setp_all(v, {k: x for k, x in P.items() if not k.startswith(('SR1', 'MAV2'))}); v.c.param_fetch_one if 0 else None
    for k in ('MAV2_POSITION', 'SR1_POSITION', 'MAV2_EXTRA1', 'SR1_EXTRA1'): v.setp(k, 10, retries=1)
    if i: setp_all(v, {'FOLL_SYSID': 1, 'FOLL_OFS_TYPE': 1, 'FOLL_OFS_X': o[0], 'FOLL_OFS_Y': o[1], 'FOLL_OFS_Z': o[2], 'FOLL_DIST_MAX': 0, 'FOLL_ALT_TYPE': 1})
    v = only(restart(s), i + 1); v.name = f'P{i+1}'
    if i: setp_all(v, {'FOLLP_DIST_CLOSE': 50})
    return s, v
import shutil
R = [None] * N; th = [threading.Thread(target=lambda i=i: R.__setitem__(i, boot(i))) for i in range(N)]; [t.start() for t in th]; [t.join() for t in th]
V_ = [r[1] for r in R]
for v in V_: assert v.ready(200), v.name
from mav import M as MM
G = MM.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT; W = MM.MAV_CMD_NAV_WAYPOINT
h = ll(0, 0); wp = lambda n, e, a=ALT: (W, 0, 0, 0, 0, *ll(n, e), a, G)
L, Wd = 420, 200; it = [(W, 0, 0, 0, 0, *h, 584, 0), (MM.MAV_CMD_NAV_TAKEOFF, 12, 0, 0, 0, *ll(150, 0), 40, G)]
lap = [wp(L, 0), wp(L + 60, -Wd), wp(-L, -Wd), wp(-L - 60, 0), wp(-120, 0, 30), wp(140, 0, 30)]
for k in range(5): it += lap
assert mission(V_[0], it), 'mission'
def poll(dt, f=None):
    t0 = now(V_[0])
    while now(V_[0]) - t0 < dt:
        for v in V_:
            v.pump(0)
        if f: f()
        time.sleep(.01)
def rel(i):
    a, b = V_[0].get('GLOBAL_POSITION_INT'), V_[i].get('GLOBAL_POSITION_INT'); n = (b.lat - a.lat) * 1e-7 * 111319.5; e = (b.lon - a.lon) * 1e-7 * 111319.5 * math.cos(math.radians(LAT0)); hd = math.radians(a.hdg / 100); return n * math.cos(hd) + e * math.sin(hd), -n * math.sin(hd) + e * math.cos(hd), (b.relative_alt - a.relative_alt) / 1000
v = V_[0]; assert v.mode('AUTO'); assert v.arm(60); mark(v, 'lead')
for i in range(1, N):
    poll(6); w = V_[i]; assert w.mode('TAKEOFF'); assert w.arm(60); mark(w, 'takeoff'); print('launched', i + 1)
hi = [1500] * 8; 
def sw(i, on):
    c = [0] * 8; c[6] = 2000 if on else 1000; V_[i].c.mav.rc_channels_override_send(V_[i].c.target_system, V_[i].c.target_component, *c)
tz = time.time(); poll(14)
for i in range(1, N): sw(i, 0)
poll(1)
st = [0]
def keep():
    if time.time() - st[0] > .5:
        st[0] = time.time(); [sw(i, 1) for i in range(1, N)]
for i in range(1, N): sw(i, 1); mark(V_[i], 'join')
for k in range(int(sys.argv[2]) if len(sys.argv) > 2 else 60):
    poll(3, keep); print('%.0f' % now(V_[0]), ' '.join('(%.0f %.0f %.0f|%.0f %.0f)' % (*rel(i), rel(i)[0] - OFS[i][0], rel(i)[1] - OFS[i][1]) for i in range(1, N)), flush=True)
for s, v in R: s.finish()
