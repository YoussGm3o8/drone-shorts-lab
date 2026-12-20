"""ArduMorph airframes in the round 8 harness.

ArduMorph (github.com/YoussGm3o8/ardumorph, branch build-fixes) exports each airframe to Gazebo
(`python -m ardumorph.cli gazebo-export examples/<kind>.toml <out>`) and predicts its tune
(`python -m ardumorph.cli predict examples/<kind>.toml -o <out>`). This module copies an exported
model into models/, renames it, sets its SITL port, and starts SITL with the frame setup, the tune and
the ArduMorph onboard Lua adapter.
"""
import os, re, time, math, shutil, subprocess, signal
from pathlib import Path
import sim
from sim import MODELS, AP, W, HOME, Proc

AM_OUT = Path(os.environ.get('AM_OUT', '/root/w/am'))   # where gazebo-export and predict wrote their files

def model(kind, name, port, extra='', drag=None, strip_visuals=False, collision=None):
    """collision: (sx, sy, sz, z) replaces base_link's collision box so a landed frame sits on its visual feet."""
    src = (AM_OUT / kind / kind / 'model.sdf').read_text()
    if collision:
        sx, sy, sz, cz = collision
        src = re.sub(r'(<collision name="base_collision">)<pose>[^<]*</pose><geometry><box><size>[^<]*</size>',
                     rf'\1<pose>0 0 {cz} 0 0 0</pose><geometry><box><size>{sx} {sy} {sz}</size>', src, count=1)
    src = src.replace(f'<model name="{kind}">', f'<model name="{name}">', 1)
    src = re.sub(r'<fdm_port_in>\d+</fdm_port_in>', f'<fdm_port_in>{port}</fdm_port_in>', src)
    if strip_visuals:   # the render uses its own visual models; keep the sim world light
        src = re.sub(r'<visual name="[^"]*">.*?</visual>', '', src, flags=re.S)
    if drag:   # quadratic body drag on base_link (N per (m/s)^2 on x/y and z)
        cx, cz = drag
        extra += ('<plugin filename="gz-sim-hydrodynamics-system" name="gz::sim::systems::Hydrodynamics"><link_name>base_link</link_name>'
                  '<water_density>1.2</water_density><disable_added_mass>true</disable_added_mass><disable_coriolis>true</disable_coriolis>'
                  f'<xUabsU>{-cx}</xUabsU><yVabsV>{-cx}</yVabsV><zWabsW>{-cz}</zWabsW></plugin>')
    if extra:
        i = src.rindex('</model>'); src = src[:i] + extra + src[i:]
    d = MODELS / name; d.mkdir(parents=True, exist_ok=True)
    (d / 'model.sdf').write_text(src)
    (d / 'model.config').write_text(f'<?xml version="1.0"?><model><name>{name}</name><version>1.0</version><sdf version="1.9">model.sdf</sdf></model>')
    return name

def append(name, xml):
    p = MODELS / name / 'model.sdf'; s = p.read_text(); i = s.rindex('</model>'); p.write_text(s[:i] + xml + s[i:])

def rotors(kind):
    """rotor link poses (x, y, z) and radius from the exported model."""
    s = (AM_OUT / kind / kind / 'model.sdf').read_text(); out = []
    for m in re.finditer(r'<link name="rotor_(\d+)"><pose>([^<]+)</pose>.*?<cylinder><radius>([\d.e-]+)</radius>', s, flags=re.S):
        p = [float(v) for v in m.group(2).split()]; out.append((int(m.group(1)), p, float(m.group(3))))
    return sorted(out)

def params(kind, tune=True):
    fs = [AM_OUT / kind / f'{kind}.param']
    if tune and (AM_OUT / f'tune_{kind}' / 'ardumorph.param').exists(): fs.append(AM_OUT / f'tune_{kind}' / 'ardumorph.param')
    return fs

BIN = dict(copter='arducopter', heli='arducopter-heli', plane='arduplane')
BASE = dict(copter=['copter.parm'], heli=['copter-heli.parm'], plane=['plane.parm'])

def sitl_cmd(inst, xy=(0, 0), yaw_enu_deg=0.0, vehicle='copter', params=(), model='JSON', alt=None):
    lat = HOME[0] + xy[1] / 111320.0; lon = HOME[1] + xy[0] / (111320.0 * math.cos(math.radians(HOME[0])))
    defaults = [str(AP / 'Tools/autotest/default_params' / b) for b in BASE[vehicle]] + [str(W / 'lib/real.parm')] + [str(p) for p in params]
    cmd = [str(AP / 'build/sitl/bin' / BIN[vehicle]), '--model', model, '--speedup', '1', '--slave', '0', '--defaults', ','.join(defaults),
           '-I', str(inst), '--home', f'{lat:.7f},{lon:.7f},{HOME[2] if alt is None else alt},{90 - yaw_enu_deg:.1f}', '--sim-address', '127.0.0.1']
    return cmd

def run(name, world_sdf, sitls, script, gz=True, timeout=600):
    """sitls: list of dict(inst, xy, yaw, vehicle, kind (ArduMorph, adds frame params + tune + lua), params, scripts (extra .lua), model).
    script(conns, rd) flies the mission."""
    rd = W / 'runs' / name; shutil.rmtree(rd, ignore_errors=True); rd.mkdir(parents=True)
    P = Proc()
    try:
        if gz:
            (rd / 'world.sdf').write_text(world_sdf)
            P.start(['gz', 'sim', '-s', '-r', '-v', '2', str(rd / 'world.sdf')], rd / 'gz.log'); time.sleep(4)
        for s in sitls:
            sd = rd / f'sitl{s["inst"]}'; (sd / 'scripts').mkdir(parents=True)
            ps = list(s.get('params', ()))
            if s.get('kind'):
                ps = params(s['kind'], s.get('tune', True)) + ps
                lua = AM_OUT / f'tune_{s["kind"]}' / 'ardumorph.lua'
                if s.get('adapter', True) and lua.exists(): shutil.copy(lua, sd / 'scripts' / 'ardumorph.lua')
            for f in s.get('scripts', ()): shutil.copy(f, sd / 'scripts' / Path(f).name)
            P.start(sitl_cmd(s['inst'], s.get('xy', (0, 0)), s.get('yaw', 0), s.get('vehicle', 'copter'), ps, s.get('model', 'JSON'), s.get('alt')),
                    sd / 'sitl.log', cwd=sd)
        time.sleep(2)
        from pymavlink import mavutil
        conns = []
        for s in sitls:
            port = 5760 + 10 * s['inst']; c = None
            for k in range(60):
                try: c = mavutil.mavlink_connection(f'tcp:127.0.0.1:{port}', source_system=255, autoreconnect=True); break
                except Exception: time.sleep(1)
            if c is None or c.wait_heartbeat(timeout=90) is None: raise RuntimeError('no heartbeat %d' % s['inst'])
            conns.append(c)
        return script(conns, rd)
    finally:
        try:
            import mav
            for v in mav.ALL: v.save(rd / f'mav_{v.name}.jsonl')
            mav.ALL.clear()
        except Exception as e: print('save fail', e)
        P.stop()
