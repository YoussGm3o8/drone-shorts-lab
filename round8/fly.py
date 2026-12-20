"""Round 8 flights. Usage: python fly.py <scenario> [variant]. Output: runs/<name>/ (poses.csv, mav_*.jsonl)."""
import sys, os, time, math, subprocess, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import numpy as np
import sim, am
from mav import V, M

SC = sim.W / 'scenarios'

def up(v, alt, mode='GUIDED', ready_t=240):
    v.streams(); assert v.ready(ready_t), 'no EKF/GPS'
    v.mode(mode); assert v.arm(90), 'arm fail'
    v.takeoff(alt)

def hold(vs, secs, every=None):
    t = time.time()
    while time.time() - t < secs:
        for v in vs: v.pump(0.02)
        if every: every()

def world(scenery, drones, rec, name, extra='', ground=True):
    w = sim.flight_world(scenery, drones, rec, str(sim.W / 'runs' / name / 'poses.csv'), extra_plugins=extra)
    if not ground: w = w.replace(sim.ground(), '')
    return w

def hover(kind='quad5'):
    name = f'hover_{kind}'
    am.model(kind, 'd0', 9002)
    w = world('', [('d0', (0, 0, 0.1, 0, 0, 0))], ['d0'], name)
    def script(c, rd):
        v = V(c[0], 'd0'); up(v, 5)
        v.goto_ned(0, 0, -5); hold([v], 8)
        v.goto_ned(10, 0, -5); hold([v], 8)
        v.mode('LAND'); hold([v], 10)
    am.run(name, w, [dict(inst=0, kind=kind)], script)


def wait_text(v, s, timeout=20):
    n0 = len(v.texts)
    return v.wait(lambda: any(s in tx for _, tx in v.texts[n0:]), timeout)

def tricks():
    """short 1: scripted flips and a loop on the ArduMorph 5-inch racer."""
    name = 'tricks'
    am.model('quad5', 'd0', 9002, collision=(0.16, 0.16, 0.03, -0.035))
    w = world('', [('d0', (0, 0, 0.06, 0, 0, 0))], ['d0'], name)
    def script(c, rd):
        v = V(c[0], 'd0'); up(v, 7)
        v.goto_ned(0, 0, -8, yaw=0); hold([v], 4)
        def trick(k, hold_after=3.0, n=0, e=0, d=-8):
            v.setp('SCR_USER1', k); assert wait_text(v, f'trick {k} done', 15), 'trick %d' % k
            for _ in range(5): v.goto_ned(n, e, d, yaw=0); v.pump(0.05)
            hold([v], hold_after)
        trick(1); trick(2); trick(3); trick(5)
        v.goto_ned(-30, 0, -8, yaw=0); hold([v], 7)
        t = time.time()
        while time.time() - t < 2.6: v.vel_ned(11, 0, 0, yaw=0); v.pump(0.05)
        v.setp('SCR_USER1', 4); assert wait_text(v, 'trick 4 done', 15)
        p = v.ned()
        for _ in range(5): v.goto_ned(p[0] + 6, 0, -8, yaw=0); v.pump(0.05)
        hold([v], 4)
        v.goto_ned(0, 0, -8, yaw=0); hold([v], 7)
        v.mode('LAND'); hold([v], 14)
    am.run(name, w, [dict(inst=0, kind='quad5', adapter=False, params=[SC / 'tricks.parm'], scripts=[SC / 'tricks.lua'])], script)


def show():
    """short 1 v2: a linked freestyle show. show.lua flies lines and figures, ArduPilot's Flip_Mode.lua flies the flips."""
    name = 'show'
    am.model('quad5', 'd0', 9002, collision=(0.16, 0.16, 0.03, -0.035))
    w = world('', [('d0', (0, 0, 0.06, 0, 0, 0))], ['d0'], name)
    def script(c, rd):
        v = V(c[0], 'd0'); up(v, 10)
        v.goto_ned(0, 0, -12, yaw=0); hold([v], 4)
        v.setp('SCR_USER1', 1)
        assert wait_text(v, 'show done', 150), 'show'
        v.mode('GUIDED'); v.goto_ned(0, 0, -10, yaw=0); hold([v], 3)
        v.mode('LAND'); hold([v], 16)
    am.run(name, w, [dict(inst=0, kind='quad5', adapter=False, params=[SC / 'tricks.parm', SC / 'show.parm'],
                          scripts=[SC / 'Flip_Mode.lua', SC / 'show.lua'])], script)


# ---------------- short 2: Ice-Dart landing gear on a 60 degree iceberg ----------------
SLOPE = math.radians(60); NRM = np.array([-math.sin(SLOPE), 0, math.cos(SLOPE)])   # outward normal, slope rises toward +x
def slope_z(x): return x * math.tan(SLOPE)
def ice_world_xml(mu=3.0):
    C = np.array([2.5, 0, slope_z(2.5)]); c = C - NRM * 0.5
    sl = (f'<model name="slope"><static>true</static><pose>{c[0]:.4f} 0 {c[2]:.4f} 0 {-SLOPE:.5f} 0</pose><link name="l"><collision name="c"><geometry><box><size>10 8 1</size></box></geometry>'
          f'<surface><friction><ode><mu>{mu}</mu><mu2>{mu}</mu2></ode></friction></surface></collision></link></model>')
    top = '<model name="top"><static>true</static><pose>7 0 8.16 0 0 0</pose><link name="l"><collision name="c"><geometry><box><size>4 8 1</size></box></geometry></collision></link></model>'
    floe = '<model name="floe"><static>true</static><pose>-10 0 0 0 0 0</pose><link name="l"><collision name="c"><geometry><box><size>4 4 0.8</size></box></geometry></collision></link></model>'
    anchor = ('<model name="anchor"><pose>2 3 3 0 0 0</pose><link name="l"><gravity>false</gravity><inertial><mass>100000</mass>'
              '<inertia><ixx>1e5</ixx><iyy>1e5</iyy><izz>1e5</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial></link></model>')
    return sl + top + floe + anchor   # anchor: a collision-free, weightless 100 t body the spine joint ties to (dartsim won't joint to a static model)

LEG_L = 0.2; LEG_A = math.radians(25)
def leg_xml(compliant, foot_mu, fric=0.12, lim=0.7, spring=2.0):
    out = ''
    for i, (sx, sy) in enumerate([(1, 1), (1, -1), (-1, 1), (-1, -1)]):
        r = np.array([sx, sy, 0]) / math.sqrt(2); hip = np.array([sx * 0.09, sy * 0.09, -0.03])
        f = r * LEG_L * math.sin(LEG_A) - np.array([0, 0, 1]) * LEG_L * math.cos(LEG_A)
        ax = np.array([sy, -sx, 0]) / math.sqrt(2)
        out += (f'<link name="leg_{i}"><pose>{hip[0]} {hip[1]} {hip[2]} 0 0 0</pose><inertial><pose>{f[0]/2:.4f} {f[1]/2:.4f} {f[2]/2:.4f} 0 0 0</pose><mass>0.02</mass>'
                f'<inertia><ixx>8e-5</ixx><iyy>8e-5</iyy><izz>1e-5</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>'
                f'<collision name="foot"><pose>{f[0]:.4f} {f[1]:.4f} {f[2]:.4f} 0 0 0</pose><geometry><sphere><radius>0.012</radius></sphere></geometry>'
                f'<surface><friction><ode><mu>{foot_mu}</mu><mu2>{foot_mu}</mu2></ode></friction><contact><ode><kp>2e5</kp><kd>60</kd></ode></contact></surface></collision></link>')
        if compliant:
            out += (f'<joint name="hip_{i}" type="revolute"><parent>base_link</parent><child>leg_{i}</child><axis><xyz>{ax[0]:.4f} {ax[1]:.4f} 0</xyz>'
                    f'<limit><lower>-{lim}</lower><upper>{lim}</upper></limit><dynamics><damping>0.08</damping><friction>{fric}</friction>'
                    f'<spring_reference>0</spring_reference><spring_stiffness>{spring}</spring_stiffness></dynamics></axis></joint>')
        else:
            out += f'<joint name="hip_{i}" type="fixed"><parent>base_link</parent><child>leg_{i}</child></joint>'
    return out

SPINEPAD = ('<link name="spinepad"><pose>0 0 -0.058 0 0 0</pose><inertial><mass>0.01</mass><inertia><ixx>1e-5</ixx><iyy>1e-5</iyy><izz>1e-5</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>'
            '<collision name="pad"><geometry><box><size>0.2 0.14 0.012</size></box></geometry><surface><friction><ode><mu>60</mu><mu2>60</mu2></ode></friction>'
            '<contact><ode><kp>2e5</kp><kd>80</kd></ode></contact></surface></collision></link>'
            '<joint name="spinepad_j" type="fixed"><parent>base_link</parent><child>spinepad</child></joint>')
SPINES = ('<plugin filename="gz-sim-detachable-joint-system" name="gz::sim::systems::DetachableJoint"><parent_link>base_link</parent_link>'
          '<child_model>anchor</child_model><child_link>l</child_link><detach_topic>/ice/detach</detach_topic><attach_topic>/ice/attach</attach_topic></plugin>')
def gz_pub(topic, msg='gz.msgs.Empty', payload=''):
    return subprocess.Popen(['gz', 'topic', '-t', topic, '-m', msg, '-p', payload], env=dict(sim.ENV), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def gz_wrench(f=None):
    env = dict(sim.ENV)
    if f is None:
        cmd = ['gz', 'topic', '-t', '/world/w/wrench/clear', '-m', 'gz.msgs.Entity', '-p', 'name: "d0::base_link" type: LINK']
    else:
        cmd = ['gz', 'topic', '-t', '/world/w/wrench/persistent', '-m', 'gz.msgs.EntityWrench', '-p',
               f'entity: {{name: "d0::base_link" type: LINK}} wrench: {{force: {{x: {f[0]:.3f} y: {f[1]:.3f} z: {f[2]:.3f}}}}}']
    return subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def iceberg(variant='dart'):
    """variant 'dart': compliant legs, spine feet, reverse-thrust push into the slope. 'rigid': fixed legs, smooth feet."""
    drop = variant == 'drop5'; dart = variant.startswith('dart') or drop; fast = variant in ('dart5', 'drop5'); name = f'ice_{variant}'
    am.model('quad10', 'd0', 9002, collision=(0.16, 0.1, 0.05, 0.0), extra=leg_xml(dart, (float(os.environ.get('ICE_MU', 0.8)) if fast else 2.5) if dart else 0.06, float(os.environ.get('ICE_FRIC', 0.45)) if fast else 0.12, lim=float(os.environ.get('ICE_LIM', 1.15)) if fast else 0.7, spring=float(os.environ.get('ICE_SPRING', 0.15)) if fast else 2.0) + (((SPINEPAD if os.environ.get('ICE_PAD', '0') == '1' else '') + SPINES) if fast and variant == 'dart5' else (SPINES if dart else '')))
    start = (-10.0, 0.0, 0.4 + 0.2)
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sock.bind(('127.0.0.1', 9300)); sock.setblocking(False)
    truth = {}
    def rd_truth():
        while True:
            try: f = sock.recv(256).decode().split()
            except BlockingIOError: return
            truth.update(x=float(f[2]), z=float(f[4]))
    w = world(ice_world_xml(), [('d0', (*start, 0, 0, 0))], ['d0'], name, ground=False,
              extra='<udp port="9300" models="d0"/>') .replace('<plugin filename="gz-sim-imu-system"', '<plugin filename="gz-sim-apply-link-wrench-system" name="gz::sim::systems::ApplyLinkWrench"/><plugin filename="gz-sim-imu-system"')
    xt = 2.75; zt = slope_z(xt)
    def script(c, rd):
        if dart: gz_pub('/ice/detach').wait()   # the joint system starts attached; spines only bite at touchdown
        v = V(c[0], 'd0'); up(v, 6)
        e_t = xt - start[0]
        if drop:   # lab-style drop test onto the flat floe it took off from
            v.goto_ned(0, 0, -6.0, yaw=0); hold([v], 9)
        else:
            v.goto_ned(0, e_t * 0.5, -(zt + 3.0 - start[2]), yaw=0); hold([v], 7)
            if fast:   # stand off downhill of the target, then dive in along a line that meets the face square-on
                v.goto_ned(0, e_t - float(os.environ.get('ICE_DX', 4.0)), -(zt + float(os.environ.get('ICE_DZ', 7.0)) - start[2]), yaw=0); hold([v], 9)
            else:
                v.goto_ned(0, e_t, -(zt + 2.6 - start[2]), yaw=0); hold([v], 8)
        events = {}
        t0 = time.time(); pushed = False
        E = lambda k, d: float(os.environ.get(k, d))
        while time.time() - t0 < 12:
            lp = v.get('LOCAL_POSITION_NED'); rd_truth()   # contact and flare go by the sim's truth pose, not the EKF
            x = truth.get('x', 0.0); z = truth.get('z', 99.0)
            clr = (z - 0.4 + 0.33) if drop else z - slope_z(x)
            nd = NRM[0] * x + NRM[2] * z                    # distance from the face along its normal
            if fast and not drop:
                if nd < E('ICE_PUSHN', 1.9) and 'push' not in events:   # gz CLI lands ~0.4 s late: send it early so it meets touchdown
                    gz_wrench(-NRM * E('ICE_PF', 25.0)); events['push'] = time.time()
                if nd < E('ICE_NCUT', 0.6):
                    if 'disarm' not in events: v.disarm(force=True); events['disarm'] = time.time()
                elif nd < E('ICE_TILT', 3.0):   # flare: roll the belly onto the face
                    if 'flare' not in events: events['flare'] = time.time()
                    v.attitude(-math.radians(E('ICE_ROLL', 66.0)), math.radians(E('ICE_PITCH', 0.0)), 0, 0.0)
                else:
                    v.vel_ned(0, E('ICE_VX', 4.6), E('ICE_VD', 2.6), yaw=0)
                v.pump(0.005)
                if nd < 0.32: events['contact'] = time.time(); break
                continue
            v.vel_ned(0, 0, float(os.environ.get('ICE_VD', 5.0)) if fast else 1.6, yaw=0)
            v.pump(0.01)
            if clr < float(os.environ.get('ICE_CLR', 0.53)): break
        if 'disarm' not in events: v.disarm(force=True); events['disarm'] = time.time()
        if fast and not drop:   # spines bite (attach lands ~0.4 s after the command), reverse thrust holds it on
            hold([v], E('ICE_LOCK', 0.0))
            gz_pub('/ice/attach'); events['spines'] = time.time()
            hold([v], 1.6); gz_wrench(None); events['push_off'] = time.time()
        elif fast:
            gz_wrench((0.0, 0.0, -float(os.environ.get('ICE_PF', 22.0)))); events['push'] = time.time(); hold([v], 1.6); gz_wrench(None)
        elif dart:   # the gz CLI lands ~0.4 s later, once the frame has rocked onto all four feet
            gz_wrench(-NRM * 22.0); hold([v], 0.25); gz_pub('/ice/attach'); events['spines'] = time.time(); hold([v], 1.35); gz_wrench(None)
        hold([v], 7)
        json.dump(events, open(rd / 'events.json', 'w'))
    am.run(name, w, [dict(inst=0, kind='quad10', params=[SC / 'ice.parm'] + ([SC / 'ice5.parm'] if fast else []))], script)

# ---------------- short 3: landing on a car at 110 km/h (after Sherbrooke's Dart) ----------------
VCAR = 110 / 3.6; PAD_Z = 1.55; PAD_X = -0.3
def car_xml(x0, pad_mu=1.6):
    """kinematic hatchback with a rubber landing pad on the roof rack (pad top at PAD_Z), driven by the Director mover."""
    return f'''<model name="car"><pose>{x0} 0 0 0 0 0</pose><link name="l"><gravity>false</gravity>
<inertial><pose>0 0 0.7 0 0 0</pose><mass>1500</mass><inertia><ixx>500</ixx><iyy>2500</iyy><izz>2500</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
<collision name="body"><pose>0 0 0.75 0 0 0</pose><geometry><box><size>4.4 1.8 1.0</size></box></geometry></collision>
<collision name="cabin"><pose>-0.3 0 1.3 0 0 0</pose><geometry><box><size>2.4 1.5 0.3</size></box></geometry></collision>
<collision name="pad"><pose>{PAD_X} 0 {PAD_Z - 0.05} 0 0 0</pose><geometry><box><size>1.0 1.0 0.1</size></box></geometry>
<surface><friction><ode><mu>{pad_mu}</mu><mu2>{pad_mu}</mu2></ode></friction><contact><ode><kp>3e5</kp><kd>80</kd></ode></contact></surface></collision>
</link></model>'''

def car(variant='land'):
    """car accelerates to 110 km/h on a drag strip; the ArduMorph 7-inch drone sprints, matches speed, lands on the roof pad.
    Relative position comes from the car's truth pose over UDP (stands in for the team's car beacon)."""
    import socket
    name = f'car_{variant}'; T0 = 120.0; X0 = -300.0
    am.model('deadcat7', 'd0', 9002, drag=(0.008, 0.02))
    mover = f'<mover model="car" t0="{T0}" vmax="{VCAR:.3f}" acc="3" tstop="{T0 + 50}" dec="4"/><udp port="9300" models="car d0"/>'
    w = world(car_xml(X0), [('d0', (0, 0, 0.08, 0, 0, 0))], ['d0', 'car'], name, extra=mover)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sock.bind(('127.0.0.1', 9300)); sock.setblocking(False)
    tr = dict(t=0.0, x=X0, vx=0.0, dx=0.0, dz=0.07)
    def rd():
        while True:
            try: f = sock.recv(256).decode().split()
            except BlockingIOError: return
            t, nm, x = float(f[0]), f[1], float(f[2])
            if nm.startswith('car'):
                if t > tr['t'] + 1e-6: tr['vx'] = 0.6 * tr['vx'] + 0.4 * (x - tr['x']) / (t - tr['t'])
                tr.update(t=t, x=x)
            else: tr.update(dx=x, dz=float(f[4]))
    def script(c, rdir):
        v = V(c[0], 'd0'); up(v, 4)
        v.goto_ned(0, 0, -(PAD_Z + 2.6), yaw=math.pi / 2)
        ev = {}
        while tr['t'] < T0 + 10.5: rd(); v.pump(0.02)          # car runs up to speed behind the drone
        A = 6.0; tm = VCAR / A; G = 0.5 * A * tm * tm           # sprint so the drone matches speed right over the pad
        while tr['x'] + PAD_X < -(VCAR * tm - G) - 24: rd(); v.pump(0.01)
        t_s = tr['t']; ev['sprint'] = t_s; phase = 'sprint'; good = 0.0; lt = tr['t']; h = PAD_Z + 2.6; x0 = None; bias = 0.0; zh = []; lt_dbg = 0.0
        while tr['t'] < T0 + 62:
            rd(); v.pump(0.005); n = v.ned()
            if not n: continue
            if x0 is None: x0 = n[1]
            ts = tr['t'] - t_s; dt = max(0.0, tr['t'] - lt); lt = tr['t']
            padx = tr['x'] + PAD_X + tr['vx'] * 0.02
            rel_x = padx - tr['dx']; bottom = tr['dz'] - 0.07           # truth relative position, like the car beacon
            if ts < tm:
                ex = x0 + 0.5 * A * ts * ts; vx = A * ts; w_ = (ts / tm) ** 3
                ex = (1 - w_) * ex + w_ * (n[1] + rel_x); vx = (1 - w_) * vx + w_ * tr['vx']
            else:
                bias = float(np.clip(bias + 0.6 * rel_x * dt, -1.5, 1.5)); ex = n[1] + rel_x + bias; vx = tr['vx']
            if phase == 'sprint' and ts > tm:
                good = good + dt if abs(rel_x) < 0.25 and abs(bottom - h) < 0.3 else 0.0
                if good > 1.2: phase = 'descend'; ev['descend'] = tr['t']
            vd = 0.0
            if phase == 'descend': h = max(PAD_Z - 0.15, h - 0.6 * dt); vd = 0.6
            ed = n[2] + (bottom - h)                                    # down target from the true height gap
            if phase in ('sprint', 'descend'): v.posvel_ned(0, ex, ed, 0, vx, vd, yaw=math.pi / 2)
            zh.append((tr['t'], bottom)); zh = [q for q in zh if q[0] > tr['t'] - 0.3]
            zr = [q[1] for q in zh]; stalled = len(zh) > 5 and max(zr) - min(zr) < 0.04 and tr['t'] - zh[0][0] > 0.2
            if phase == 'descend' and bottom < PAD_Z + 1.0 and int(tr['t'] * 8) != int(lt_dbg * 8): print('dbg %.2f b %.3f h %.3f rx %.2f zs %.3f st %s' % (tr['t'], bottom, h, rel_x, (max(zr) - min(zr)) if zh else 0, stalled))
            lt_dbg = tr['t']
            if phase == 'descend' and tr['t'] - ev['descend'] > 1.0 and bottom < PAD_Z + 0.2 and bottom - h > 0.12 and stalled and abs(rel_x) < 1.5:
                v.disarm(force=True); phase = 'landed'; ev['touchdown'] = tr['t']; ev['rel_x'] = rel_x; ev['bottom'] = bottom; print('touchdown', ev)
        json.dump(ev, open(rdir / 'events.json', 'w'))
    am.run(name, w, [dict(inst=0, kind='deadcat7', params=[SC / 'car.parm'])], script, timeout=900)

def car_dart(variant='dart'):
    """DART-style car landing (Tunney, Bass, Lussier Desbiens, J. Field Robotics 2025): track the car's beacon at a set height,
    dive at 3 m/s, level pitch and roll at a set height over the pad, and on impact push down (reverse thrust) while the motors stop.
    variant 'dart' levels at ICAR_HL (0.45 m), 'early' at 2.0 m, 'late' never levels. Truth relative position over UDP
    stands in for the team's 20 Hz ESP-NOW beacon; body drag makes the drone pitch about 40 deg to hold 110 km/h."""
    import socket
    HL = {'dart': float(os.environ.get('ICAR_HL', 1.8)), 'early': 3.2, 'late': -1.0}[variant]
    LEAD = float(os.environ.get('ICAR_LEAD', 0.9)); TLVL = float(os.environ.get('ICAR_TLVL', 0.0))
    name = f'cardart_{variant}'; T0 = 120.0; X0 = -300.0; HT = 4.0
    am.model('deadcat7', 'd0', 9002, drag=(0.008, 0.02))
    mover = f'<mover model="car" t0="{T0}" vmax="{VCAR:.3f}" acc="3" tstop="{T0 + 50}" dec="4"/><udp port="9300" models="car d0"/>'
    w = world(car_xml(X0, float(os.environ.get('ICAR_MU', 0.8))), [('d0', (0, 0, 0.08, 0, 0, 0))], ['d0', 'car'], name, extra=mover)
    w = w.replace('<plugin filename="gz-sim-imu-system"', '<plugin filename="gz-sim-apply-link-wrench-system" name="gz::sim::systems::ApplyLinkWrench"/><plugin filename="gz-sim-imu-system"', 1)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sock.bind(('127.0.0.1', 9300)); sock.setblocking(False)
    tr = dict(t=0.0, x=X0, vx=0.0, dx=0.0, dz=0.07)
    def rd():
        while True:
            try: f = sock.recv(256).decode().split()
            except BlockingIOError: return
            t, nm, x = float(f[0]), f[1], float(f[2])
            if nm.startswith('car'):
                if t > tr['t'] + 1e-6: tr['vx'] = 0.6 * tr['vx'] + 0.4 * (x - tr['x']) / (t - tr['t'])
                tr.update(t=t, x=x)
            else: tr.update(dx=x, dz=float(f[4]), td=t)
    def script(c, rdir):
        v = V(c[0], 'd0'); up(v, 4)
        v.goto_ned(0, 0, -(PAD_Z + HT), yaw=math.pi / 2)
        ev = {'level_h': HL}
        while tr['t'] < T0 + 10.5: rd(); v.pump(0.02)
        A = 6.0; tm = VCAR / A; G = 0.5 * A * tm * tm
        while tr['x'] + PAD_X < -(VCAR * tm - G) - 24: rd(); v.pump(0.01)
        t_s = tr['t']; ev['sprint'] = t_s; phase = 'sprint'; good = 0.0; lt = tr['t']; h = PAD_Z + HT; x0 = None; bias = 0.0
        t_ph = 0.0
        while tr['t'] < T0 + 62:
            rd(); v.pump(0.005); n = v.ned()
            if not n: continue
            if x0 is None: x0 = n[1]
            ts = tr['t'] - t_s; dt = max(0.0, tr['t'] - lt); lt = tr['t']
            # the sim's truth link has no delay, so no forward projection here (the real 25 ms link needs one)
            padx = tr['x'] + PAD_X + tr['vx'] * (tr.get('td', tr['t']) - tr['t'])
            rel_x = padx - tr['dx']; bottom = tr['dz'] - 0.07
            if ts < tm:
                ex = x0 + 0.5 * A * ts * ts; vx = A * ts; w_ = (ts / tm) ** 3
                ex = (1 - w_) * ex + w_ * (n[1] + rel_x); vx = (1 - w_) * vx + w_ * tr['vx']
            else:
                bias = float(np.clip(bias + 0.6 * rel_x * dt, -1.5, 1.5)); ex = n[1] + rel_x + bias; vx = tr['vx']
            if phase == 'sprint' and ts > tm:
                good = good + dt if abs(rel_x) < 0.45 and abs(bottom - h) < 0.45 else 0.0
                if good > 1.5: phase = 'dive'; ev['dive'] = tr['t']
            if phase == 'dive':
                h = h - 3.0 * dt
                vx = tr['vx'] + float(np.clip(2.0 * (rel_x + LEAD), -3.0, 3.0))   # arrive a little ahead: drag pulls it back once level
                v.posvel_ned(0, ex, n[2] + (bottom - h), 0, vx, 3.0, yaw=math.pi / 2)
                if bottom - PAD_Z < HL: phase = 'level'; ev['level'] = tr['t']; ev['level_rel_x'] = rel_x
            elif phase in ('sprint',):
                v.posvel_ned(0, ex, n[2] + (bottom - h), 0, vx, 0.0, yaw=math.pi / 2)
            elif phase == 'level':
                v.attitude(0.0, 0.0, math.pi / 2, TLVL)   # level, keep falling near 3 m/s; motors stay spun up so it can level fast
            if phase in ('dive', 'level') and bottom < PAD_Z + 0.03 and abs(rel_x) < 2.5:
                ev['touchdown'] = tr['t']; ev['rel_x'] = rel_x; ev['bottom'] = bottom
                a = v.get('ATTITUDE'); ev['pitch_td'] = math.degrees(a.pitch) if a else None
                v.disarm(force=True); gz_wrench((0.0, 0.0, -float(os.environ.get('ICAR_RVT', 30.0)))); ev['rvt'] = tr['t']
                phase = 'landed'; t_ph = tr['t']; print('touchdown', ev, flush=True)
            if phase in ('dive', 'level') and bottom < PAD_Z - 0.3:
                ev['missed'] = tr['t']; ev['rel_x'] = rel_x; v.disarm(force=True); phase = 'missed'; t_ph = tr['t']; print('missed', ev, flush=True)
            if phase == 'landed' and tr['t'] - t_ph > 1.2 and 'rvt_off' not in ev:
                gz_wrench(None); ev['rvt_off'] = tr['t']
        json.dump(ev, open(rdir / 'events.json', 'w'))
    am.run(name, w, [dict(inst=0, kind='deadcat7', params=[SC / 'car.parm', SC / 'cardart.parm'])], script, timeout=900)

# ---------------- short 4: two drones carry a beam (Follow mode, after Leonard Hall) ----------------
L_ROPE = 1.05; SLING = 0.25; BEAM = (3.4, 0.14, 0.14); HX = 1.5; HOOK = 0.12; SITE_Y = 26.0; PIL_X = 1.3; PIL_H = 4.0
DRONE_Z0 = BEAM[2] + SLING + L_ROPE + HOOK                     # base_link height while the beam sits on the ground
def rope_xml(tag):
    return (f'<link name="rope"><pose>0 0 {-HOOK - L_ROPE / 2} 0 0 0</pose><inertial><mass>0.05</mass><inertia><ixx>0.007</ixx><iyy>0.007</iyy><izz>0.0001</izz>'
            f'<ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial><visual name="v"><geometry><cylinder><radius>0.01</radius><length>{L_ROPE}</length></cylinder></geometry></visual></link>'
            f'<joint name="hook" type="ball"><parent>base_link</parent><child>rope</child><pose>0 0 {L_ROPE / 2} 0 0 0</pose></joint>'
            f'<link name="clip"><pose>0 0 {-HOOK - L_ROPE} 0 0 0</pose><inertial><mass>0.05</mass><inertia><ixx>0.0002</ixx><iyy>0.0002</iyy><izz>0.0002</izz>'
            '<ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial></link><joint name="clipj" type="ball"><parent>rope</parent><child>clip</child></joint>'
            '<plugin filename="gz-sim-detachable-joint-system" name="gz::sim::systems::DetachableJoint"><parent_link>clip</parent_link>'
            f'<child_model>beam</child_model><child_link>l</child_link><detach_topic>/lift/{tag}/detach</detach_topic><attach_topic>/lift/{tag}/attach</attach_topic></plugin>')
def lift_world_xml():
    bx, by, bz = BEAM
    posts = ''.join(f'<collision name="p{i}{j}"><pose>{sx * 0.13} {sy * 0.13} {(DRONE_Z0 - 0.1) / 2} 0 0 0</pose><geometry><box><size>0.04 0.04 {DRONE_Z0 - 0.1}</size></box></geometry></collision>'
                    for i, sx in enumerate((-1, 1)) for j, sy in enumerate((-1, 1)))
    stands = ''.join(f'<model name="stand{k}"><static>true</static><pose>{x} 0 0 0 0 0</pose><link name="l">{posts}</link></model>' for k, x in enumerate((-HX, HX)))
    pil = ''.join(f'<collision name="c{k}"><pose>{x} {SITE_Y} {PIL_H / 2} 0 0 0</pose><geometry><box><size>0.4 0.4 {PIL_H}</size></box></geometry></collision>' for k, x in enumerate((-PIL_X, PIL_X)))
    beam = (f'<model name="beam"><pose>0 0 {bz / 2} 0 0 0</pose><link name="l"><inertial><mass>1.4</mass><inertia><ixx>0.005</ixx><iyy>1.35</iyy><izz>1.35</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>'
            f'<collision name="c"><geometry><box><size>{bx} {by} {bz}</size></box></geometry><surface><friction><ode><mu>0.9</mu><mu2>0.9</mu2></ode></friction></surface></collision></link>'
            '<plugin filename="gz-sim-hydrodynamics-system" name="gz::sim::systems::Hydrodynamics"><link_name>l</link_name><water_density>1.2</water_density>'
            '<disable_added_mass>true</disable_added_mass><disable_coriolis>true</disable_coriolis>'     # air drag on the beam: damps its roll and swing
            '<xU>-0.4</xU><yV>-0.8</yV><zW>-0.4</zW><kP>-1.5</kP><mQ>-1.5</mQ><nR>-1.5</nR></plugin></model>')
    return stands + f'<model name="site"><static>true</static><link name="l">{pil}</link></model>' + beam

def lift(variant='shaped'):
    """variant 'shaped' uses 4.7's FOLL_ACCEL/JERK shaping; 'raw' sets them to 0 (shaping off, the follower chases the
    dead-reckoned leader directly). Two ArduMorph hexacopters carry a beam to a pair of columns. The leader flies GUIDED; the follower is in FOLLOW mode,
    fed the leader's GLOBAL_POSITION_INT (sysid 1), holding a 3 m east offset with 4.7's jerk-limited target shaping."""
    turn_ = variant.startswith('turn')       # 'turn' / 'turn_raw': heading-relative offset, beam swung 90 deg each way
    name = 'lift' if variant == 'shaped' else f'lift_{variant}'
    fp = [SC / 'lift.parm', SC / 'lift_follow.parm'] + ([SC / 'lift_turn.parm'] if turn_ else []) + ([SC / 'lift_raw.parm'] if variant.endswith('raw') else [])
    for k, tag in enumerate(('a', 'b')): am.model('hexa15', f'd{k}', 9002 + 10 * k, extra=rope_xml(tag))
    w = world(lift_world_xml(), [('d0', (-HX, 0, DRONE_Z0, 0, 0, 0)), ('d1', (HX, 0, DRONE_Z0, 0, 0, 0))], ['d0', 'd1', 'beam'], name)
    def script(c, rd):
        a = V(c[0], 'd0'); b = V(c[1], 'd1'); ev = {}
        for v in (a, b): v.streams()
        assert a.ready(240) and b.ready(240), 'no EKF/GPS'
        last = [0.0]
        def fwd():
            g = a.get('GLOBAL_POSITION_INT')
            if g is None or time.time() - last[0] < 0.1: return
            last[0] = time.time(); m = c[1].mav; s0, c0 = m.srcSystem, m.srcComponent
            m.srcSystem, m.srcComponent = 1, 1
            m.global_position_int_send(g.time_boot_ms, g.lat, g.lon, g.alt, g.relative_alt, g.vx, g.vy, g.vz, g.hdg)
            m.srcSystem, m.srcComponent = s0, c0
        def run(secs, f=None):
            t = time.time()
            while time.time() - t < secs:
                a.pump(0.01); b.pump(0.01); fwd()
                if f: f()
        for v in (a, b): assert v.mode('GUIDED')
        assert a.arm(60) and b.arm(60), 'arm'
        run(1.0)
        ev['takeoff'] = time.time()
        for v in (a, b): v.cmd(M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 3.4)
        run(5)
        if turn_: a.goto_ned(0, 0, -3.4, yaw=0); b.goto_ned(0, 0, -3.4, yaw=0)    # face north first, so the heading-relative offset starts east
        run(4)
        assert b.mode('FOLLOW'), 'follow mode'; ev['follow'] = time.time()
        run(3)
        top = PIL_H + 0.6     # beam bottom 0.6 m over the columns (NED origin is the stand height)
        a.goto_ned(0, 0, -top, yaw=0); run(5)
        def turn(y0, y1, secs=8.0, north=0.0):
            n_ = int(secs / 0.1)
            for k in range(n_ + 1):
                u = k / n_; u = u * u * (3 - 2 * u); a.goto_ned(north, 0, -top, yaw=math.radians(y0 + (y1 - y0) * u)); run(0.1)
        hy = 90.0 if turn_ else 0.0
        if turn_: ev['turn1'] = time.time(); turn(0, 90); run(3)
        ev['go'] = time.time(); a.goto_ned(SITE_Y, 0, -top, yaw=math.radians(hy)); run(28)
        if turn_: ev['turn2'] = time.time(); turn(90, 0, north=SITE_Y); run(4)
        ev['lower'] = time.time(); rest = PIL_H
        a.goto_ned(SITE_Y, 0, -(rest + 0.03), yaw=0); run(11)
        ev['release'] = time.time(); p1 = gz_pub('/lift/a/detach'); p2 = gz_pub('/lift/b/detach')
        while p1.poll() is None or p2.poll() is None: run(0.1)
        ev['detached'] = time.time(); run(2.5)
        a.goto_ned(SITE_Y, 0, -(rest + 2.0), yaw=0); run(4)
        ev['leave'] = time.time(); a.goto_ned(SITE_Y + 18, 8, -(rest + 4.0), yaw=0); run(12)
        json.dump(ev, open(rd / 'events.json', 'w'))
    am.run(name, w, [dict(inst=0, kind='hexa15', adapter=False, params=[SC / 'lift.parm']),
                     dict(inst=1, kind='hexa15', adapter=False, params=fp)], script, timeout=900)

if __name__ == '__main__':
    globals()[sys.argv[1]](*sys.argv[2:])
