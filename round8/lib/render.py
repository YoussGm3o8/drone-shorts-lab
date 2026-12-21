"""Replay recorded poses in a render-only Gazebo world and save 1080x1920 frames."""
import os, math, shutil, subprocess, time
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R, Slerp
import sim
from sim import mat, TEX, W

MESH = W/'assets/mesh'
FPS = 30

def load_poses(csv, names=None):
    d = {}
    for l in open(csv):
        s = l.split()
        if names and s[1] not in names: continue
        d.setdefault(s[1], []).append([float(x) for x in [s[0]] + s[2:9]])
    out = {}
    for k, v in d.items():
        a = np.array(v); _, idx = np.unique(a[:, 0], return_index=True); a = a[idx]
        out[k] = a
    return out

class Track:
    def __init__(self, a):
        self.t = a[:, 0]; self.p = a[:, 1:4]
        q = a[:, 4:8]  # w x y z
        self.r = R.from_quat(np.c_[q[:, 1:4], q[:, 0]])
        self.sl = Slerp(self.t, self.r)
    def pos(self, t):
        t = np.clip(t, self.t[0], self.t[-1])
        return np.array([np.interp(t, self.t, self.p[:, i]) for i in range(3)]).T
    def rot(self, t):
        return self.sl(np.clip(t, self.t[0], self.t[-1]))
    def quat_wxyz(self, t):
        q = self.rot(t).as_quat(); q = np.atleast_2d(q)
        return np.c_[q[:, 3], q[:, 0:3]]

def look_at(cam, tgt, roll=0.0):
    """Quaternion (w,x,y,z) for gz camera (x forward, z up) at cam looking at tgt."""
    f = np.asarray(tgt, float) - np.asarray(cam, float); f /= np.linalg.norm(f)
    yaw = math.atan2(f[1], f[0]); pitch = -math.asin(np.clip(f[2], -1, 1))
    q = R.from_euler('ZYX', [yaw, pitch, roll]).as_quat()
    return (q[3], q[0], q[1], q[2])

# ---------- visual models ----------
def drone_visual(name, body=(0.9, 0.9, 0.92), accent=(0.95, 0.35, 0.1)):
    legs = ''.join(f'<visual name="leg{i}"><pose>{x} {y} -0.11 0 0 0</pose><geometry><cylinder><radius>0.006</radius><length>0.17</length></cylinder></geometry>{mat((0.08,0.08,0.08))}</visual>'
                   for i, (x, y) in enumerate([(0.123, 0.22), (0.123, -0.22), (-0.14, 0.21), (-0.14, -0.21)]))
    return (f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>'
            f'<visual name="body"><geometry><mesh><uri>model://iris_with_standoffs/meshes/iris.dae</uri></mesh></geometry>{mat(body, rough=0.35, metal=0.1, spec=0.6)}</visual>'
            f'<visual name="nose"><pose>0.11 0 0.0 0 0 0</pose><geometry><box><size>0.05 0.08 0.03</size></box></geometry>{mat(accent, rough=0.4)}</visual>'
            f'{legs}</link></model>')

def rotor_visual(name, cw=True, tint=(0.1, 0.1, 0.1)):
    return (f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>'
            f'<visual name="disc"><cast_shadows>true</cast_shadows><pose>0 0 0.004 0 0 0</pose><geometry><cylinder><radius>0.125</radius><length>0.003</length></cylinder></geometry>'
            f'<material><ambient>{tint[0]} {tint[1]} {tint[2]} 1</ambient><diffuse>{tint[0]} {tint[1]} {tint[2]} 1</diffuse><specular>0.2 0.2 0.2 1</specular></material><transparency>0.55</transparency></visual>'
            f'<visual name="ring"><pose>0 0 0.004 0 0 0</pose><geometry><cylinder><radius>0.128</radius><length>0.0035</length></cylinder></geometry>'
            f'<material><ambient>0.9 0.9 0.9 1</ambient><diffuse>0.9 0.9 0.9 1</diffuse></material><transparency>0.85</transparency></visual>'
            f'<visual name="hub"><pose>0 0 0.01 0 0 0</pose><geometry><cylinder><radius>0.016</radius><length>0.02</length></cylinder></geometry>{mat((0.75,0.75,0.78), rough=0.3, metal=0.6)}</visual>'
            f'</link></model>')

def generic_visual(name, inner_xml):
    return f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>{inner_xml}</link></model>'

def ground_mesh(tex='grass_mow.png'):
    return (f'<model name="ground"><static>true</static><link name="l"><visual name="v"><cast_shadows>false</cast_shadows>'
            f'<geometry><mesh><uri>{MESH}/ground.obj</uri></mesh></geometry>'
            f'<material><diffuse>1 1 1 1</diffuse><ambient>1 1 1 1</ambient><specular>0.03 0.03 0.03 1</specular><pbr><metal><albedo_map>{TEX}/{tex}</albedo_map><roughness>0.95</roughness><metalness>0</metalness></metal></pbr></material>'
            f'</visual></link></model>')

def mesh_tree(name, x, y, k=0, yaw=0.0, scale=1.0, green=None):
    g = green or (0.18, 0.36 + 0.05 * (k % 3), 0.14)
    h = 8 + k % 3
    return (f'<model name="{name}"><static>true</static><pose>{x} {y} 0 0 0 {yaw}</pose><link name="l">'
            f'<visual name="t"><pose>0 0 {h*0.35} 0 0 0</pose><geometry><cylinder><radius>{0.2*scale}</radius><length>{h*0.7}</length></cylinder></geometry>{mat((0.33,0.25,0.18),"bark.png")}</visual>'
            f'<visual name="c"><geometry><mesh><uri>{MESH}/tree{k%6}.obj</uri><scale>{scale} {scale} {scale}</scale></mesh></geometry>{mat(g, rough=0.9, spec=0.02)}</visual>'
            f'</link></model>')

CLIP = (0.05, 900)      # camera near/far; a short with far scenery can raise it (render.CLIP = (0.2, 9000))
def render_world(scene, models, cam_hfov=1.0, aa=4, sky=True, sun=None, cw=1080, ch=1920, ground=None):
    camera = (f'<model name="cam"><static>false</static><link name="l"><gravity>false</gravity><sensor name="c" type="camera"><update_rate>{FPS}</update_rate><always_on>1</always_on>'
              f'<camera><horizontal_fov>{cam_hfov}</horizontal_fov><image><width>{cw}</width><height>{ch}</height><format>R8G8B8</format><anti_aliasing>{aa}</anti_aliasing></image>'
              f'<clip><near>{CLIP[0]}</near><far>{CLIP[1]}</far></clip><save enabled="true"><path>FRAMES</path></save></camera></sensor></link></model>')
    sun = sun or sim.SUN
    return f'''<?xml version="1.0"?><sdf version="1.9"><world name="w">
<physics name="r" type="ignore"><max_step_size>{1.0/FPS}</max_step_size><real_time_factor>0</real_time_factor></physics>
<plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
<plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
<plugin filename="Director" name="Director"><replay file="REPLAY"/></plugin>
<scene><ambient>0.55 0.58 0.62 1</ambient><background>0.62 0.75 0.9 1</background><shadows>true</shadows>{'<sky></sky>' if sky else ''}<grid>false</grid></scene>
{sun}{ground if ground is not None else ground_mesh()}{scene}{''.join(models)}{camera}
</world></sdf>'''

def write_replay(path, times, entries):
    """entries: dict name -> (pos array Nx3, quat array Nx4 wxyz)"""
    with open(path, 'w') as f:
        for i, t in enumerate(times):
            for n, (P, Q) in entries.items():
                p = P[i]; q = Q[i]
                f.write(f'{t:.6f} {n} {p[0]:.5f} {p[1]:.5f} {p[2]:.5f} {q[0]:.6f} {q[1]:.6f} {q[2]:.6f} {q[3]:.6f}\n')

def render(name, world_xml, entries, n, lead=0.7):
    """Render n frames. entries hold n poses each (frame i). Returns list of frame paths (len n)."""
    rd = W/'renders'/name; shutil.rmtree(rd, ignore_errors=True); (rd/'frames').mkdir(parents=True)
    nlead = int(lead * FPS)
    times = [k / FPS for k in range(nlead + n + 2)]
    ent2 = {k: (np.r_[np.repeat(P[:1], nlead, 0), P, P[-1:], P[-1:]], np.r_[np.repeat(Q[:1], nlead, 0), Q, Q[-1:], Q[-1:]]) for k, (P, Q) in entries.items()}
    write_replay(rd/'replay.txt', times, ent2)
    (rd/'world.sdf').write_text(world_xml.replace('FRAMES', str(rd/'frames')).replace('REPLAY', str(rd/'replay.txt')))
    iters = nlead + n + 1
    env = dict(sim.ENV); env['GZ_PARTITION'] = 'r' + name; env['GZ_DISCOVERY_MULTICAST_IP'] = '239.254.%d.%d' % (os.getpid() // 250 % 250, os.getpid() % 250 + 1)
    t0 = time.time()
    # this OGRE build is GLX only: with a DISPLAY (Xvfb) render through it, else try EGL headless
    if env.get('DISPLAY'): args = ['gz', 'sim', '-s', '-r', '--iterations', str(iters), str(rd/'world.sdf')]
    else: args = ['gz', 'sim', '-s', '-r', '--headless-rendering', '--iterations', str(iters), str(rd/'world.sdf')]
    subprocess.run(args, env=env,
                   stdout=open(rd/'gz.log', 'w'), stderr=subprocess.STDOUT, timeout=20000)
    fr = sorted((rd/'frames').glob('*.png'), key=lambda p: int(p.stem.split('_')[-1]))
    # frames missing at init are the first ones; frame j <-> step index (iters - len(fr) + j)
    miss = iters - len(fr)
    out = []
    for i in range(n):
        j = nlead + i - miss
        out.append(fr[max(0, min(len(fr) - 1, j))])
    print(f'render {name}: {len(fr)} frames for {iters} steps (missing {miss}) in {time.time()-t0:.0f}s', flush=True)
    return out

def treeline(seed=1, r0=90, r1=160, n=70, keep_out=None):
    rng = np.random.default_rng(seed); out = ''
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(r0, r1)
        x, y = r * math.cos(a), r * math.sin(a)
        if keep_out and keep_out(x, y): continue
        s = rng.uniform(1.0, 1.6)
        out += mesh_tree(f'tl{seed}_{i}', round(x, 2), round(y, 2), k=int(rng.integers(0, 6)), yaw=rng.uniform(0, 6.28), scale=round(s, 2))
    return out

def scatter_trees(pts, seed=2, prefix='st'):
    rng = np.random.default_rng(seed)
    return ''.join(mesh_tree(f'{prefix}{i}', x, y, k=int(rng.integers(0, 6)), yaw=rng.uniform(0, 6.28), scale=round(rng.uniform(0.9, 1.25), 2)) for i, (x, y) in enumerate(pts))

def house(name, x, y, w=10, d=8, h=6, yaw=0.0, col=(0.85, 0.82, 0.76), roof=(0.35, 0.18, 0.15)):
    return (f'<model name="{name}"><static>true</static><pose>{x} {y} 0 0 0 {yaw}</pose><link name="l">'
            f'<visual name="w"><pose>0 0 {h/2} 0 0 0</pose><geometry><box><size>{w} {d} {h}</size></box></geometry>{mat(col, "facade.png")}</visual>'
            f'<visual name="r1"><pose>0 {d/4} {h+1.0} {0.46} 0 0</pose><geometry><box><size>{w+0.6} {d/2/math.cos(0.46)+0.4} 0.25</size></box></geometry>{mat(roof, rough=0.7)}</visual>'
            f'<visual name="r2"><pose>0 {-d/4} {h+1.0} {-0.46} 0 0</pose><geometry><box><size>{w+0.6} {d/2/math.cos(0.46)+0.4} 0.25</size></box></geometry>{mat(roof, rough=0.7)}</visual>'
            f'</link></model>')


def drone_entries(tracks, src, dst, ts, body_track=None):
    """Map recorded links of drone `src` (e.g. d0) to visual model names dst__base_link / dst__rotor_i."""
    b = tracks[f'{src}__base_link']; q = b.quat_wxyz(ts)
    e = {f'{dst}__base_link': (b.pos(ts), q)}
    for i in range(4):
        k = f'{src}__rotor_{i}'
        if k in tracks: e[f'{dst}__rotor_{i}'] = (tracks[k].pos(ts), q)
    return e

def drone_models(dst, body=(0.9, 0.9, 0.92), accent=(0.95, 0.35, 0.1)):
    return [drone_visual(f'{dst}__base_link', body, accent)] + [rotor_visual(f'{dst}__rotor_{i}') for i in range(4)]

def smooth_cam(P, k=9):
    k = int(k) | 1   # odd window keeps the length
    """moving-average smoothing for camera paths (Nx3)."""
    if len(P) < k: return P
    pad = np.r_[np.repeat(P[:1], k // 2, 0), P, np.repeat(P[-1:], k // 2, 0)]
    ker = np.ones(k) / k
    return np.c_[[np.convolve(pad[:, i], ker, 'valid') for i in range(3)]].T

def project(cam_p, cam_q_wxyz, pts, hfov, w=1080, h=1920):
    """world points -> pixel (u,v), visible flag. Camera x forward, y left, z up."""
    q = cam_q_wxyz; r = R.from_quat([q[1], q[2], q[3], q[0]])
    d = r.inv().apply(np.atleast_2d(pts) - cam_p)
    fx = (w / 2) / math.tan(hfov / 2)
    x = d[:, 0]; ok = x > 0.1
    u = w / 2 - fx * d[:, 1] / np.maximum(x, 1e-3); v = h / 2 - fx * d[:, 2] / np.maximum(x, 1e-3)
    return np.c_[u, v], ok

def prop_visual(name):
    blade = '<geometry><box><size>0.24 0.024 0.004</size></box></geometry>'
    return (f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>'
            f'<visual name="b1"><pose>0 0 0.006 0 0.08 0.4</pose>{blade}{mat((0.08,0.08,0.09), rough=0.5)}</visual>'
            f'<visual name="hub"><pose>0 0 0.01 0 0 0</pose><geometry><cylinder><radius>0.016</radius><length>0.02</length></cylinder></geometry>{mat((0.75,0.75,0.78), rough=0.3, metal=0.6)}</visual>'
            f'</link></model>')

HIDE = np.array([0.0, 0.0, -200.0])
def drone_entries_props(tracks, src, dst, ts, spinning):
    """like drone_entries but swaps disc (spinning) and blade (stopped) visuals per frame."""
    b = tracks[f'{src}__base_link']; q = b.quat_wxyz(ts); sp = np.asarray(spinning, bool)
    e = {f'{dst}__base_link': (b.pos(ts), q)}
    for i in range(4):
        p = tracks[f'{src}__rotor_{i}'].pos(ts)
        e[f'{dst}__rotor_{i}'] = (np.where(sp[:, None], p, HIDE), q)
        e[f'{dst}__prop_{i}'] = (np.where(sp[:, None], HIDE, p), q)
    return e

def drone_models_props(dst, body=(0.9, 0.9, 0.92), accent=(0.95, 0.35, 0.1)):
    return drone_models(dst, body, accent) + [prop_visual(f'{dst}__prop_{i}') for i in range(4)]

def timewarp(segs):
    """segs: list of (sim_t0, sim_t1, speed). Returns sim times per output frame and output-time of each seg start."""
    ts = []; starts = []
    for a, b, sp in segs:
        starts.append(len(ts) / FPS)
        n = int(round((b - a) / sp * FPS))
        ts += list(a + np.arange(n) * sp / FPS)
    return np.array(ts), starts

def scenery_default(seed=1):
    return (treeline(seed) + scatter_trees([(-18, 30), (8, 34), (22, 26), (-30, 45), (30, 50), (-6, 55), (40, 10), (38, -22), (-40, -30), (10, -45)], seed=seed + 5)
            + house('h1', -35, 22, yaw=0.3) + house('h2', 45, 40, w=12, d=9, h=7, yaw=-0.2, col=(0.78, 0.8, 0.84), roof=(0.25, 0.27, 0.3)))

def crash_tree(name, x, y, k=0, scale=1.0, yaw=0.0):
    """visual tree whose crown hugs the 2.5*scale collision sphere at z=5.8*scale used in sim.crown_tree."""
    cs = 0.85 * scale; dz = 5.8 * scale - 5.75 * cs; g = (0.18, 0.36 + 0.05 * (k % 3), 0.14)
    return (f'<model name="{name}"><static>true</static><pose>{x} {y} 0 0 0 {yaw}</pose><link name="l">'
            f'<visual name="t"><pose>0 0 {3.0*scale} 0 0 0</pose><geometry><cylinder><radius>{0.2*scale}</radius><length>{6.0*scale}</length></cylinder></geometry>{mat((0.33,0.25,0.18),"bark.png")}</visual>'
            f'<visual name="c"><pose>0 0 {dz} 0 0 0</pose><geometry><mesh><uri>{MESH}/tree{k%6}.obj</uri><scale>{cs} {cs} {cs}</scale></mesh></geometry>{mat(g, rough=0.9, spec=0.02)}</visual>'
            f'</link></model>')
