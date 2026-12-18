"""Harness: generate worlds, run Gazebo + ArduCopter SITL, record poses, build render worlds."""
import os, re, time, math, signal, subprocess, shutil, socket, threading
from pathlib import Path
import numpy as np
from lxml import etree

W = Path(os.environ.get('SIM_ROOT', Path(__file__).resolve().parents[1]))  # this folder
AP = Path(os.environ.get('ARDUPILOT_DIR', W/'ardupilot'))          # ArduPilot checkout, built with ./waf copter
APGZ = Path(os.environ.get('ARDUPILOT_GAZEBO_DIR', W/'ardupilot_gazebo'))  # ardupilot_gazebo checkout, built
GZ = os.environ.get('GZ_PREFIX', '/opt/gz')  # where Gazebo Harmonic is installed
MODELS = W/'models'; TEX = W/'assets/tex'
ENV = dict(os.environ)
ENV.update(PATH=f'{GZ}/bin:' + ENV['PATH'], LD_LIBRARY_PATH=f'{GZ}/lib:' + ENV.get('LD_LIBRARY_PATH', ''),
           GZ_SIM_SYSTEM_PLUGIN_PATH=f'{APGZ}/build:{W}/plugin/build', GZ_SIM_RESOURCE_PATH=f'{MODELS}:{APGZ}/models:{APGZ}/worlds',
           GZ_CONFIG_PATH=f'{GZ}/share/gz', GZ_IP='127.0.0.1', GZ_PARTITION='p%d' % os.getpid(),
           GZ_DISCOVERY_MULTICAST_IP='239.255.%d.%d' % (os.getpid() // 250 % 250, os.getpid() % 250 + 1))
HOME = (45.5048, -73.5772, 30.0)  # lat, lon, alt (Montreal); local ENU origin

DRAG = ('<plugin filename="gz-sim-hydrodynamics-system" name="gz::sim::systems::Hydrodynamics"><link_name>base_link</link_name>'
        '<water_density>1.2</water_density><disable_added_mass>true</disable_added_mass><disable_coriolis>true</disable_coriolis>'
        '<xUabsU>-0.03</xUabsU><yVabsV>-0.03</yVabsV><zWabsW>-0.015</zWabsW></plugin>')

def iris_model(name, port, tint=None, drag=False):
    """drag: quadratic body drag (about 0.03 N per (m/s)^2 sideways), so top speed is ~17 m/s at 30 deg like a real 1.5 kg quad."""
    src = (APGZ/'models/iris_with_ardupilot/model.sdf').read_text()
    if drag:
        sd = MODELS/'iris_drag_standoffs'; sd.mkdir(parents=True, exist_ok=True)
        m = (APGZ/'models/iris_with_standoffs/model.sdf').read_text().replace('<model name="iris_with_standoffs">', '<model name="iris_with_standoffs">', 1)
        i = m.rindex('</model>'); (sd/'model.sdf').write_text(m[:i] + DRAG + m[i:])
        (sd/'model.config').write_text('<?xml version="1.0"?><model><name>iris_drag_standoffs</name><version>1.0</version><sdf version="1.9">model.sdf</sdf></model>')
        src = src.replace('<uri>model://iris_with_standoffs</uri>', '<uri>model://iris_drag_standoffs</uri><name>iris_with_standoffs</name>')
    src = src.replace('<model name="iris_with_ardupilot">', f'<model name="{name}">').replace('<fdm_port_in>9002</fdm_port_in>', f'<fdm_port_in>{port}</fdm_port_in>')
    d = MODELS/name; d.mkdir(parents=True, exist_ok=True)
    (d/'model.sdf').write_text(src)
    (d/'model.config').write_text(f'<?xml version="1.0"?><model><name>{name}</name><version>1.0</version><sdf version="1.9">model.sdf</sdf></model>')
    return name

def mat(diffuse, tex=None, scale=1.0, rough=0.8, metal=0.0, spec=0.1):
    r, g, b = diffuse[:3]; a = diffuse[3] if len(diffuse) > 3 else 1.0
    pbr = ''
    if tex:
        pbr = f'<pbr><metal><albedo_map>{TEX}/{tex}</albedo_map><roughness>{rough}</roughness><metalness>{metal}</metalness></metal></pbr>'
    else:
        pbr = f'<pbr><metal><roughness>{rough}</roughness><metalness>{metal}</metalness></metal></pbr>'
    return f'<material><ambient>{r} {g} {b} {a}</ambient><diffuse>{r} {g} {b} {a}</diffuse><specular>{spec} {spec} {spec} 1</specular>{pbr}</material>'

def box(name, size, pose, color=(0.7, 0.7, 0.7), tex=None, collide=True, static=True, cast=True):
    sx, sy, sz = size
    geo = f'<geometry><box><size>{sx} {sy} {sz}</size></box></geometry>'
    col = f'<collision name="c">{geo}</collision>' if collide else ''
    return (f'<model name="{name}"><static>{str(static).lower()}</static><pose>{" ".join(map(str, pose))}</pose><link name="l">'
            f'{col}<visual name="v"><cast_shadows>{str(cast).lower()}</cast_shadows>{geo}{mat(color, tex)}</visual></link></model>')

def tree(name, x, y, h=9.0, r=0.22, crown=2.6, collide=True):
    trunk = f'<geometry><cylinder><radius>{r}</radius><length>{h}</length></cylinder></geometry>'
    col = f'<collision name="c"><pose>0 0 {h/2} 0 0 0</pose>{trunk}</collision>' if collide else ''
    crowns = ''
    rng = np.random.default_rng(abs(hash(name)) % 2**31)
    for k in range(3):
        cz = h * (0.62 + 0.14 * k); cr = crown * (1.0 - 0.22 * k) * (0.9 + 0.2 * rng.random())
        g = 0.22 + 0.1 * rng.random()
        crowns += (f'<visual name="cr{k}"><pose>{rng.normal(0,0.3)} {rng.normal(0,0.3)} {cz} 0 0 0</pose><geometry><sphere><radius>{cr}</radius></sphere></geometry>'
                   + mat((0.16, 0.30 + g * 0.4, 0.12)) + '</visual>')
    return (f'<model name="{name}"><static>true</static><pose>{x} {y} 0 0 0 0</pose><link name="l">{col}'
            f'<visual name="t"><pose>0 0 {h/2} 0 0 0</pose>{trunk}{mat((0.4,0.3,0.22),"bark.png")}</visual>{crowns}</link></model>')

def ground(size=600, tex='grass.png'):
    return (f'<model name="ground"><static>true</static><link name="l"><collision name="c"><geometry><plane><normal>0 0 1</normal><size>{size} {size}</size></plane></geometry>'
            f'<surface><friction><ode><mu>0.9</mu></ode></friction></surface></collision>'
            f'<visual name="v"><cast_shadows>false</cast_shadows><geometry><plane><normal>0 0 1</normal><size>{size} {size}</size></plane></geometry>'
            f'<material><diffuse>1 1 1 1</diffuse><ambient>1 1 1 1</ambient><specular>0.05 0.05 0.05 1</specular><pbr><metal><albedo_map>{TEX}/{tex}</albedo_map><roughness>0.95</roughness><metalness>0</metalness></metal></pbr></material>'
            f'</visual></link></model>')

SUN = ('<light type="directional" name="sun"><cast_shadows>true</cast_shadows><pose>0 0 30 0 0 0</pose><diffuse>1.0 0.96 0.88 1</diffuse>'
       '<specular>0.4 0.4 0.4 1</specular><direction>-0.45 0.35 -0.82</direction><intensity>1.2</intensity></light>')

def flight_world(scenery, drones, record_models, record_file, extra_plugins="", step=0.001, rtf=1.0):
    incl = ''.join(f'<include><uri>model://{m}</uri><name>{m}</name><pose>{" ".join(map(str, p))}</pose></include>' for m, p in drones)
    return f'''<?xml version="1.0"?><sdf version="1.9"><world name="w">
<physics name="1ms" type="ignore"><max_step_size>{step}</max_step_size><real_time_factor>{rtf}</real_time_factor></physics>
<plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
<plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
<plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
<plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
<plugin filename="Director" name="Director"><record file="{record_file}" period="0.01" models="{' '.join(record_models)}"/>{extra_plugins}</plugin>
<gravity>0 0 -9.8</gravity><spherical_coordinates><surface_model>EARTH_WGS84</surface_model><world_frame_orientation>ENU</world_frame_orientation>
<latitude_deg>{HOME[0]}</latitude_deg><longitude_deg>{HOME[1]}</longitude_deg><elevation>{HOME[2]}</elevation></spherical_coordinates>
{SUN}{ground()}{scenery}{incl}
</world></sdf>'''

# ---------------- running ----------------
class Proc:
    def __init__(self): self.ps = []
    def start(self, cmd, log, cwd=None):
        f = open(log, 'w'); p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, env=ENV, cwd=cwd, start_new_session=True); self.ps.append(p); return p
    def stop(self):
        for p in self.ps:
            try: os.killpg(p.pid, signal.SIGINT)
            except Exception: pass
        time.sleep(1.5)
        for p in self.ps:
            try: os.killpg(p.pid, signal.SIGKILL)
            except Exception: pass
        self.ps = []

def sitl_cmd(run_dir, inst, pose_enu_yaw_deg=0.0, xy=(0, 0), params=()):
    # home at local ENU (x east, y north) offset
    lat = HOME[0] + xy[1] / 111320.0; lon = HOME[1] + xy[0] / (111320.0 * math.cos(math.radians(HOME[0])))
    defaults = f'{AP}/Tools/autotest/default_params/copter.parm,{AP}/Tools/autotest/default_params/gazebo-iris.parm'
    defaults += f',{W}/lib/real.parm'
    for p in params: defaults += ',' + str(p)
    return [str(AP/'build/sitl/bin/arducopter'), '--model', 'JSON', '--speedup', '1', '--slave', '0', '--defaults', defaults,
            '-I', str(inst), '--home', f'{lat:.7f},{lon:.7f},{HOME[2]},{90 - pose_enu_yaw_deg:.1f}', '--sim-address', '127.0.0.1']

def run(name, world_sdf, sitls, script, timeout=400):
    """sitls: list of dict(inst, xy, yaw, params). script(conns, rd) flies the mission."""
    rd = W/'runs'/name; shutil.rmtree(rd, ignore_errors=True); rd.mkdir(parents=True)
    (rd/'world.sdf').write_text(world_sdf)
    P = Proc()
    try:
        P.start(['gz', 'sim', '-s', '-r', '-v', '2', str(rd/'world.sdf')], rd/'gz.log')
        time.sleep(4)
        for s in sitls:
            sd = rd/f'sitl{s["inst"]}'; sd.mkdir()
            P.start(sitl_cmd(sd, s['inst'], s.get('yaw', 0), s.get('xy', (0, 0)), s.get('params', ())), sd/'sitl.log', cwd=sd)
        time.sleep(2)
        from pymavlink import mavutil
        conns = []
        for s in sitls:
            port = 5760 + 10 * s['inst']
            for k in range(60):
                try:
                    c = mavutil.mavlink_connection(f'tcp:127.0.0.1:{port}', source_system=255, autoreconnect=True); break
                except Exception: time.sleep(1)
            hb = c.wait_heartbeat(timeout=60)
            if hb is None: raise RuntimeError('no heartbeat %d' % s['inst'])
            conns.append(c)
        return script(conns, rd)
    finally:
        try:
            import mav
            for v in mav.ALL: v.save(rd/f'mav_{v.name}.jsonl')
            mav.ALL.clear()
        except Exception as e: print('save fail', e)
        P.stop()

def slung_model(name, port, L=3.0, mload=0.35, rmass=0.03, hang=False):
    """iris + rigid line (ball joints both ends) + payload box. Line lies on the ground pointing -x at spawn."""
    iris_model(name, port)
    p = MODELS/name/'model.sdf'; s = p.read_text()
    z0 = 0.02  # attach point below base_link origin (model frame)
    if hang:   # rope hangs straight down from the start (drone spawned on a stand)
        LP = f'0 0 {-0.13 - L/2} 0 0 0'; DP = f'0 0 {-0.13 - L - 0.11} 0 0 0'; JB = '0 0 0.11 0 0 0'
    else:
        LP = f'{-L/2} 0 -0.13 0 1.5708 0'; DP = f'{-L-0.1} 0 -0.08 0 0 0'; JB = '0.1 0 0 0 0 0'
    rope = f'''
    <link name="line"><pose>{LP}</pose>
      <inertial><mass>{rmass}</mass><inertia><ixx>{rmass*L*L/12}</ixx><iyy>{rmass*L*L/12}</iyy><izz>1e-5</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
      <visual name="v"><geometry><cylinder><radius>0.006</radius><length>{L}</length></cylinder></geometry><material><diffuse>0.9 0.75 0.2 1</diffuse><ambient>0.9 0.75 0.2 1</ambient></material></visual>
    </link>
    <link name="load"><pose>{DP}</pose>
      <inertial><mass>{mload}</mass><inertia><ixx>0.002</ixx><iyy>0.002</iyy><izz>0.002</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
      <collision name="c"><geometry><box><size>0.2 0.2 0.2</size></box></geometry></collision>
      <visual name="v"><geometry><box><size>0.2 0.2 0.2</size></box></geometry><material><diffuse>0.85 0.2 0.15 1</diffuse><ambient>0.85 0.2 0.15 1</ambient></material></visual>
    </link>
    <joint name="j_top" type="ball"><parent>iris_with_standoffs::base_link</parent><child>line</child><pose>0 0 {L/2} 0 0 0</pose></joint>
    <joint name="j_bot" type="ball"><parent>line</parent><child>load</child><pose>{JB}</pose></joint>
'''
    i = s.rfind('</model>'); s = s[:i] + rope + s[i:]
    p.write_text(s)
    return name

def truck(name='truck', x=-80.0, y=0.0):
    """Flatbed truck, kinematic (gravity off, velocity driven by Director mover). Bed top at z=1.25."""
    vis = lambda n, size, pose, col, tex=None: (f'<visual name="{n}"><pose>{pose}</pose><geometry><box><size>{size}</size></box></geometry>{mat(col, tex)}</visual>')
    wheels = ''
    for i, (wx, wy) in enumerate([(-2.4, 1.05), (-2.4, -1.05), (-1.2, 1.05), (-1.2, -1.05), (2.6, 1.05), (2.6, -1.05)]):
        wheels += (f'<visual name="w{i}"><pose>{wx} {wy} 0.45 1.5708 0 0</pose><geometry><cylinder><radius>0.45</radius><length>0.35</length></cylinder></geometry>{mat((0.06,0.06,0.06), rough=0.9)}</visual>')
    return f'''<model name="{name}"><pose>{x} {y} 0 0 0 0</pose><link name="l"><gravity>false</gravity>
<inertial><pose>0 0 1 0 0 0</pose><mass>4000</mass><inertia><ixx>4000</ixx><iyy>12000</iyy><izz>12000</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
<collision name="bed"><pose>-1.0 0 1.1 0 0 0</pose><geometry><box><size>5.0 2.4 0.3</size></box></geometry><surface><friction><ode><mu>1.0</mu><mu2>1.0</mu2></ode></friction></surface></collision>
<collision name="cab"><pose>2.6 0 1.75 0 0 0</pose><geometry><box><size>2.0 2.4 2.1</size></box></geometry></collision>
{vis('bed','5.0 2.4 0.3','-1.0 0 1.1 0 0 0',(0.35,0.36,0.38),'concrete.png')}
{vis('pad','2.2 2.2 0.01','-1.2 0 1.255 0 0 0',(0.08,0.08,0.09))}
{vis('h1','0.25 1.4 0.012','-1.65 0 1.257 0 0 0',(0.95,0.95,0.95))}{vis('h2','0.25 1.4 0.012','-0.75 0 1.257 0 0 0',(0.95,0.95,0.95))}{vis('h3','0.9 0.25 0.012','-1.2 0 1.257 0 0 0',(0.95,0.95,0.95))}
{vis('cab','2.0 2.4 2.1','2.6 0 1.75 0 0 0',(0.85,0.2,0.12))}{vis('win','0.05 2.0 0.8','3.61 0 2.2 0 0 0',(0.1,0.15,0.2))}
{vis('chassis','6.6 1.2 0.35','0 0 0.8 0 0 0',(0.1,0.1,0.1))}{wheels}
{vis('sw1','1.1 0.04 0.7','2.75 1.21 2.2 0 0 0',(0.1,0.15,0.2))}{vis('sw2','1.1 0.04 0.7','2.75 -1.21 2.2 0 0 0',(0.1,0.15,0.2))}
{vis('bump','0.2 2.5 0.3','3.65 0 0.85 0 0 0',(0.75,0.75,0.78))}{vis('hl1','0.05 0.35 0.18','3.62 0.85 1.2 0 0 0',(1,0.95,0.7))}{vis('hl2','0.05 0.35 0.18','3.62 -0.85 1.2 0 0 0',(1,0.95,0.7))}
{vis('grill','0.04 1.2 0.5','3.62 0 1.25 0 0 0',(0.15,0.15,0.16))}{vis('tank','1.0 0.3 0.5','1.0 0.75 0.75 0 0 0',(0.7,0.7,0.72))}
{vis('stripe1','5.0 0.04 0.12','-1.0 1.205 1.1 0 0 0',(0.95,0.75,0.1))}{vis('stripe2','5.0 0.04 0.12','-1.0 -1.205 1.1 0 0 0',(0.95,0.75,0.1))}
</link></model>'''

def road(length=600, width=7.0):
    return (f'<model name="road"><static>true</static><pose>0 0 0.005 0 0 0</pose><link name="l"><visual name="v"><cast_shadows>false</cast_shadows><geometry><box><size>{length} {width} 0.01</size></box></geometry>{mat((0.5,0.5,0.5),"asphalt.png")}</visual>'
            + ''.join(f'<visual name="m{i}"><pose>{-length/2 + 6*i} 0 0.006 0 0 0</pose><geometry><box><size>3 0.15 0.002</size></box></geometry>{mat((0.95,0.9,0.6))}</visual>' for i in range(int(length/6)))
            + '</link></model>')

SPOOF_TREES = [(-22.0, 0.0, 0, 1.0), (-21.0, -6.5, 1, 0.95), (-20.5, 6.5, 2, 1.05), (-23.5, 12.5, 3, 1.0), (-22.5, -13.0, 4, 1.0),
               (-27.0, 3.5, 5, 1.1), (-28.0, -3.5, 1, 1.0), (-27.5, 9.5, 0, 1.0), (-28.5, -9.0, 2, 1.05), (-33.0, 0.5, 3, 1.15)]

def crown_tree(name, x, y, scale=1.0):
    """invisible-in-sim tree with trunk + crown collision matching render.mesh_tree(k, scale)."""
    return (f'<model name="{name}"><static>true</static><pose>{x} {y} 0 0 0 0</pose><link name="l">'
            f'<collision name="t"><pose>0 0 3 0 0 0</pose><geometry><cylinder><radius>{0.2*scale}</radius><length>6</length></cylinder></geometry></collision>'
            f'<collision name="c"><pose>0 0 {5.8*scale} 0 0 0</pose><geometry><sphere><radius>{2.5*scale}</radius></sphere></geometry></collision>'
            f'<visual name="v"><pose>0 0 {5.8*scale} 0 0 0</pose><geometry><sphere><radius>{2.5*scale}</radius></sphere></geometry>{mat((0.2,0.45,0.15))}</visual>'
            f'</link></model>')
