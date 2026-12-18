"""Round 7 flights. Usage: python fly.py <scenario> <variant> [args]. Output: runs/<scenario>_<variant>/"""
import sys, os, time, math, subprocess, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import numpy as np
import sim, r7
from mav import V, M

def gz_pub(topic):
    subprocess.run(['gz', 'topic', '-t', topic, '-m', 'gz.msgs.Empty', '-p', ' '], env=sim.ENV, timeout=10)

def up(v, alt, mode='GUIDED', ready_t=180):
    v.streams(); assert v.ready(ready_t), 'no EKF/GPS'
    v.mode(mode); assert v.arm(90), 'arm fail'
    v.takeoff(alt)

def hold(vs, secs, every=None):
    t = time.time()
    while time.time() - t < secs:
        for v in vs: v.pump(0.02)
        if every: every()

def hold_rc(vs, secs, ch=(1500, 1500, 1500, 1500)):
    """hold while sending sticks-centred RC override (LOITER/ALT_HOLD read throttle from RC: no RC = descend)."""
    t = time.time()
    while time.time() - t < secs:
        for v in vs: rc(v, *ch)
        hold(vs, 0.1)

def run(name, world_xml, sitls, script, rec_models):
    return sim.run(name, world_xml, sitls, script)

def W_(scenery, drones, rec, name, extra=''):
    return sim.flight_world(scenery, drones, rec, str(sim.W/'runs'/name/'poses.csv'), extra_plugins=extra)

# ---------------- 1 bird strike ----------------
BIRDS = {'sparrow': (0.03, 0.05, 14.0), 'pigeon': (0.45, 0.11, 14.0), 'goose': (3.5, 0.2, 14.0)}
def bird(var):
    m, r, vel = BIRDS[var]; name = f'bird_{var}'; TK = 70.0; D = 9.0; z = 10.89  # spawn sags ~0.68 m before the perch kick holds it
    sim.iris_model('d0', 9002)
    sc = r7.ball('bird', (-D, 0.05, z, 0, 0, 0), m, r, col=(0.45, 0.45, 0.48), gravity=True)
    # kick holds the bird at `vel` toward the drone until 0.35 m short of it, then it flies free
    kick = f'<kick model="bird" t0="{TK}" t1="{TK + (D - 0.35 - r) / vel}" vx="{vel}" vy="0" vz="0" wx="0" wy="0" wz="0"/>'
    # until the kick the bird sits on a hidden perch (kick with zero velocity holds it in place)
    perch = f'<kick model="bird" t0="0" t1="{TK}" vx="0" vy="0" vz="0" wx="0" wy="0" wz="0"/>'
    w = W_(sc, [('d0', (0, 0, 0.195, 0, 0, 0))], ['d0', 'bird'], name, perch + kick)
    def script(c, rd):
        v = V(c[0], 'd0'); up(v, 10)
        v.goto_ned(0, 0, -10); hold([v], 60)
    sim.run(name, w, [dict(inst=0)], script, timeout=600)

# ---------------- 2 tug of war ----------------
def tug(var, a0=30, a1=30, L=4.0):
    name = f'tug_{var}'
    sim.iris_model('d0', 9002); sim.iris_model('d1', 9012); r7.add_tether('d0', 'd1', L=L)
    w = W_('', [('d1', (L, 0, 0.195, 0, 0, 0)), ('d0', (0, 0, 0.195, 0, 0, 0))], ['d0', 'd1'], name)  # d1 first: the tether's joint needs it to exist
    def script(c, rd):
        a = V(c[0], 'd0'); b = V(c[1], 'd1')
        for v, ang in ((a, a0), (b, a1)):
            v.streams(); v.setp('ATC_ANGLE_MAX', ang)
        assert a.ready(900) and b.ready(900)   # the tethered pair steps slowly at startup
        for v in (a, b): v.mode('GUIDED')
        for v in (a, b): assert v.arm(60)
        for v in (a, b): v.cmd(M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 6)
        hold([a, b], 12)
        t0 = time.time()
        while time.time() - t0 < 40:      # both pull away from each other, full effort (velocity target far beyond reach)
            a.vel_ned(0, -12, 0); b.vel_ned(0, 12, 0); hold([a, b], 0.1)
        for v in (a, b): v.vel_ned(0, 0, 0)
        hold([a, b], 5)
    sim.run(name, w, [dict(inst=0, xy=(0, 0)), dict(inst=1, xy=(L, 0))], script, timeout=2400)

# ---------------- 3 payload drop ----------------
def rc(v, *ch):
    v.c.mav.rc_channels_override_send(v.c.target_system, v.c.target_component, *(list(ch) + [0] * (8 - len(ch))))

def drop(var, mass=1.0, alt=10):
    """var auto: GUIDED holds height through the release. var manual: STABILIZE with the throttle stick frozen at hover."""
    name = f'drop_{var}'
    sim.iris_model('d0', 9002); r7.add_drop_payload('d0', mass)
    sc = r7.drop_box('d0_box', (0, 0, 0.195 - 0.135, 0, 0, 0), mass, size=0.13)
    w = W_(sc, [('d0', (0, 0, 0.195, 0, 0, 0))], ['d0', 'd0_box'], name)
    def script(c, rd):
        v = V(c[0], 'd0'); up(v, alt); v.goto_ned(0, 0, -alt); hold([v], 25)   # long hover: lets MOT_THST_HOVER learn the load
        if var == 'manual':
            rc(v, 1500, 1500, 1500, 1500); hold([v], 0.5); v.mode('STABILIZE')
            for _ in range(40): rc(v, 1500, 1500, 1500, 1500); hold([v], 0.1)
        t = v.boot_s(); print('DROP at boot', t, flush=True); open(rd/'drop_t.txt', 'w').write(f'{t}\n')
        gz_pub('/drop')
        for _ in range(50 if var == 'manual' else 150): (rc(v, 1500, 1500, 1500, 1500) if var == 'manual' else None); hold([v], 0.1)
        if var == 'manual':
            v.mode('ALT_HOLD')
            for _ in range(100): rc(v, 1500, 1500, 1500, 1500); hold([v], 0.1)
    sim.run(name, w, [dict(inst=0)], script, timeout=600)

# ---------------- 4 overloaded ----------------
def heavy(var, mass=0.0):
    name = f'heavy_{var}'
    sim.iris_model('d0', 9002)
    if mass > 0: r7.add_fixed_payload('d0', mass)
    w = W_('', [('d0', (0, 0, 0.195 + (0.1 if mass > 0 else 0), 0, 0, 0))], ['d0'], name)
    def script(c, rd):
        v = V(c[0], 'd0'); v.streams(); assert v.ready(180)
        v.mode('GUIDED'); assert v.arm(60); v.cmd(M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 8)
        hold([v], 20)
        v.goto_ned(25, 0, -8); hold([v], 15)        # dash 25 m north
        v.goto_ned(25, 0, -14); hold([v], 12)       # climb 6 m
        v.cmd(M.MAV_CMD_CONDITION_YAW, 180, 90, 1, 1); hold([v], 8)   # yaw 180 at 90 deg/s
    sim.run(name, w, [dict(inst=0)], script, timeout=600)

# ---------------- 5 baro drift ----------------
def baro(var, drift=0.6):
    name = f'baro_{var}'
    sim.iris_model('d0', 9002)
    w = W_(r7.drop_box('car', (6, 3, 0.6, 0, 0, 0.3), 1000, size=1.2), [('d0', (0, 0, 0.195, 0, 0, 0))], ['d0'], name)
    def script(c, rd):
        v = V(c[0], 'd0'); v.streams()
        if var == 'gps': v.setp('EK3_SRC1_POSZ', 3)
        up(v, 10, 'GUIDED'); v.goto_ned(0, 0, -10); hold([v], 12)
        t = v.boot_s(); open(rd/'drift_t.txt', 'w').write(f'{t}\n'); print('DRIFT at', t, flush=True)
        v.setp('SIM_BARO_DRIFT', drift); hold([v], 35)
    sim.run(name, w, [dict(inst=0)], script, timeout=600)

# ---------------- 6 compass ----------------
def compass(var):
    """compass physically mounted backwards (SIM_MAG1_ORIENT 4 = yaw 180) while COMPASS_ORIENT says normal; one compass only.
    var ok: no fault. wrong: fault, EKF yaw estimator (GSF) on. nogsf: fault, GSF off."""
    name = f'compass_{var}'
    sim.iris_model('d0', 9002)
    w = W_('', [('d0', (0, 0, 0.195, 0, 0, 0))], ['d0'], name)
    pf = [] if var == 'ok' else [str(sim.W/'lib/mag180.parm')] + ([str(sim.W/'lib/nogsf.parm')] if var == 'nogsf' else [])
    def script(c, rd):
        v = V(c[0], 'd0'); v.streams(); assert v.ready(180)
        v.mode('GUIDED'); assert v.arm(60); v.takeoff(8)
        v.goto_ned(0, 0, -8); hold([v], 8)
        t = v.boot_s(); open(rd/'fault_t.txt', 'w').write(f'{t}\n')
        v.goto_ned(20, 0, -8); hold([v], 10)                         # fly 20 m north
        hold_rc([v], 0.5); v.mode('LOITER'); hold_rc([v], 110)      # let go of the sticks: it should just hover
    sim.run(name, w, [dict(inst=0, params=pf)], script, timeout=600)

# ---------------- 7 lean race ----------------
def race(var, angles=(30, 45, 60), dist=200):
    name = f'race_{var}'; n = len(angles)
    ds = []
    for i in range(n): sim.iris_model(f'd{i}', 9002 + 10 * i, drag=True)
    for i in range(n): ds.append((f'd{i}', (0, (i - (n - 1) / 2) * 6.0, 0.195, 0, 0, 0)))
    w = W_('', ds, [d[0] for d in ds], name)
    def script(c, rd):
        vs = [V(c[i], f'd{i}') for i in range(n)]
        for v, a in zip(vs, angles): v.streams(); v.setp('ATC_ANGLE_MAX', a)
        for v in vs: assert v.ready(180)
        for v in vs: v.mode('GUIDED')
        for v in vs: assert v.arm(60)
        for v in vs: v.cmd(M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 12)
        hold(vs, 15)
        hold_rc(vs, 0.5)
        for v in vs: v.mode('ALT_HOLD')
        hold_rc(vs, 2)
        t = vs[0].boot_s(); open(rd/'go_t.txt', 'w').write(f'{t}\n')
        t0 = time.time()
        while time.time() - t0 < 14:     # full forward stick (RC2 low = pitch forward), throttle mid
            for v in vs: v.c.mav.rc_channels_override_send(v.c.target_system, v.c.target_component, 1500, 1000, 1500, 1500, 0, 0, 0, 0)
            hold(vs, 0.1)
        for v in vs: v.c.mav.rc_channels_override_send(v.c.target_system, v.c.target_component, 1500, 1500, 1500, 1500, 0, 0, 0, 0)
        hold(vs, 5)
    sim.run(name, w, [dict(inst=i, xy=(0, (i - (n - 1) / 2) * 6.0)) for i in range(n)], script, timeout=900)


# ---------------- 8 hill ----------------
def hill(var, alt=12.0, speed=5.0):
    """fly 160 m east over a 28 m ridge at a fixed height above home (var=fixed) or above the ground (var=terrain).
    terrain: downward rangefinder (RNGFND1_TYPE 10, MAVLink) fed from the true Gazebo pose and the known ground shape."""
    import socket
    name = f'hill_{var}'
    mesh = r7.hill_mesh(str(sim.MODELS/'hill.obj'))
    sim.iris_model('d0', 9002)
    z0 = 0.195 + float(max(0.0, r7.hill_height(0.0, 0.0)))     # the mesh is 0.5 m up at the origin: spawn on top of it
    w = W_(r7.hill_model(mesh), [('d0', (0, 0, z0, 0, 0, 0))], ['d0'], name,
           '<udp port="9150" models="d0"/>')
    def script(c, rd):
        v = V(c[0], 'd0'); v.streams()
        sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sk.bind(('127.0.0.1', 9150)); sk.setblocking(False)
        st = {'p': (0, 0, 0.2)}
        def feed():
            try:
                while True:
                    d = sk.recv(256).decode().split(); st['p'] = tuple(map(float, d[2:5]))
            except BlockingIOError: pass
            x, y, z = st['p']; h = max(0.0, float(r7.hill_height(x, y)))
            dist = max(0.05, z - h - 0.1)
            v.c.mav.distance_sensor_send(int(v.boot_s() * 1000), 10, 4000, int(min(dist, 40.0) * 100), 0, 1, 25, 0)
        for p_, val in (('WP_SPD', speed), ('WP_SPD_UP', 6.0), ('WP_SPD_DN', 4.0), ('WP_ACC_Z', 3.0)): v.setp(p_, val)   # m/s (4.7 names). same limits for both
        hold([v], 1, feed)
        assert v.wait(lambda: (feed() or True) and v.get('EKF_STATUS_REPORT') is not None and (v.get('EKF_STATUS_REPORT').flags & 0x18) == 0x18, 180)
        v.mode('GUIDED'); assert v.arm(60); v.takeoff(alt); hold([v], 4, feed)
        t = v.boot_s(); open(rd/'go_t.txt', 'w').write(f'{t}\n')
        lat0, lon0 = sim.HOME[0], sim.HOME[1]; lon1 = lon0 + 160 / (111320 * math.cos(math.radians(lat0)))
        frame = M.MAV_FRAME_GLOBAL_TERRAIN_ALT_INT if var == 'terrain' else M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT
        while v.boot_s() - t < 42:       # sim time, so a slow (loaded) machine still flies the whole 160 m
            v.c.mav.set_position_target_global_int_send(0, v.c.target_system, v.c.target_component, frame, 0b0000111111111000,
                                                        int(lat0 * 1e7), int(lon1 * 1e7), alt, 0, 0, 0, 0, 0, 0, 0, 0)
            hold([v], 0.5, feed)
    sim.run(name, w, [dict(inst=0, params=([str(sim.W/'lib/rfnd.parm')] if var == 'terrain' else []))], script, timeout=600)

# ---------------- 9 roof landing ----------------
def roof(var, pitch=25.0, mu=0.6):
    name = f'roof_{var}'
    sim.iris_model('d0', 9002)
    sc = r7.house_roof('house', 0, 12, pitch, mu=mu)
    w = W_(sc, [('d0', (0, 0, 0.195, 0, 0, 0))], ['d0'], name)
    tx, ty, tz = r7.roof_point(0, 12, pitch, along=0.0)
    def script(c, rd):
        v = V(c[0], 'd0'); up(v, tz + 4)
        v.goto_ned(ty, tx, -(tz + 4)); hold([v], 10)
        t = v.boot_s(); open(rd/'land_t.txt', 'w').write(f'{t}\n')
        v.mode('LAND'); hold([v], 35)
    sim.run(name, w, [dict(inst=0)], script, timeout=600)

# ---------------- 10 power line ----------------
def wire(var, speed=8.0, z=8.0):
    name = f'wire_{var}'
    sim.iris_model('d0', 9002)
    sc = r7.power_line('line', 30.0, -40.0, 40.0, z=z)
    w = W_(sc, [('d0', (0, 0, 0.195, 0, 0, 0))], ['d0'], name)
    def script(c, rd):
        v = V(c[0], 'd0'); up(v, z - (0.05 if var == 'hit' else -3.0))
        v.setp('WP_SPD', speed); hold([v], 3)
        t = v.boot_s(); open(rd/'go_t.txt', 'w').write(f'{t}\n')
        v.goto_ned(0, 70, -(z - (0.05 if var == 'hit' else -3.0))); hold([v], 25)
    sim.run(name, w, [dict(inst=0)], script, timeout=600)

if __name__ == '__main__':
    f = globals()[sys.argv[1]]; args = sys.argv[2:]
    conv = args[:1] + [float(a) if a.replace('.', '', 1).lstrip('-').isdigit() else a for a in args[1:]]
    f(*conv)
