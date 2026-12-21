"""Fly the side-thruster test in plain ArduCopter SITL (no Gazebo needed for the physics).

    python thrusters/fly_wind.py tilt     whole lateral demand goes to roll
    python thrusters/fly_wind.py tilt_hi  same, with the gains of the split run's neighbourhood: it starts to rock
    python thrusters/fly_wind.py split    frequency split: slow part to roll, fast part to the side thrusters

Needs /root/ardupilot built with octa_quad_lat.patch (a 12-motor SITL frame: octa-quad + 4 motors whose position
and thrust direction come from nadile.json). Writes runs/wind_<variant>/ with the DataFlash log and log.jsonl."""
import os, sys, time, json, shutil, subprocess, glob
from pathlib import Path
from pymavlink import mavutil
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'lib'))
from mav import V
AP = os.environ.get('ARDUPILOT_DIR', '/root/ardupilot')
VAR = sys.argv[1] if len(sys.argv) > 1 else 'tilt'
TAG = os.environ.get('TAG', VAR); INST = int(os.environ.get('INST', 0))
SPEED = int(os.environ.get('SPEEDUP', 3))
RD = HERE.parent / 'runs' / f'wind_{TAG}'
shutil.rmtree(RD, ignore_errors=True); (RD / 'scripts').mkdir(parents=True)
g = json.load(open(HERE / 'gusts.json'))
lua = (HERE / 'split.lua.in').read_text().replace('@GUSTS@', '{' + ','.join(f'{x:.3f}' for x in g['spd']) + '}').replace('@GDT@', str(g['dt']))
import re
# each controller turned up as far as it goes: tilt-only starts to rock above about KP 1.3 (tilt_hi shows KP 2.5),
# the split controller keeps going until the side thrusters run out of push (about 15 of 16 N at KP 6)
GAINS = dict(tilt=1.3, tilt_hi=2.5, split=6.0)
if 'KP' not in os.environ and VAR in GAINS:
    kp = GAINS[VAR]; os.environ.update(KP=str(kp), KD=str(round(1.6 * kp ** 0.5, 2)), KI=str(round(0.15 * kp, 3)))
if 'KP' in os.environ:                                   # optional overrides for the gain sweep
    lua = re.sub(r'local KP, KD, KI = [0-9., ]+', f"local KP, KD, KI = {os.environ['KP']}, {os.environ['KD']}, {os.environ['KI']}", lua)
for k in ('TAU', 'F_MOT'):
    if k in os.environ: lua = re.sub(rf'local {k} = [0-9.]+', f'local {k} = {os.environ[k]}', lua)
(RD / 'scripts' / 'split.lua').write_text(lua)
shutil.copy(HERE / 'nadile.json', RD / 'nadile.json')   # SITL's filesystem layer wants a path relative to its cwd
home = '46.78,-71.29,50,0'
p = subprocess.Popen([f'{AP}/build/sitl/bin/arducopter', '-w', '--model', 'octa-quad-lat:nadile.json', '--speedup', str(SPEED),
                      '--home', home, '--defaults', f'{AP}/Tools/autotest/default_params/copter.parm,{HERE}/thrusters.parm', f'-I{INST}'],
                     cwd=RD, stdout=open(RD / 'sitl.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True)
try:
    time.sleep(3)
    c = mavutil.mavlink_connection(f'tcp:127.0.0.1:{5760 + 10 * INST}', source_system=250)
    c.wait_heartbeat(timeout=30)
    v = V(c, 'nadile'); v.streams(25)
    assert v.ready(180), 'no EKF'
    v.mode('GUIDED'); assert v.arm(60), 'arm'
    assert v.takeoff(12), 'takeoff'
    v.goto_ned(0, 0, -12, yaw=0); v.pump(12 / SPEED + 4)
    v.setp('SCR_USER1', 2 if VAR == 'split' else 1)
    n0 = len(v.texts)
    ok = v.wait(lambda: any('wind run done' in tx for _, tx in v.texts[n0:]), 140 / SPEED + 30)
    v.setp('SCR_USER1', 0)
    v.goto_ned(0, 0, -12, yaw=0); v.pump(2)
    v.mode('LAND'); v.wait(lambda: not v.armed(), 60)
    v.save(RD / 'log.jsonl')
    print('done', ok)
finally:
    p.terminate(); p.wait(10)
    logs = sorted(glob.glob(str(RD / 'logs' / '*.BIN')))
    if logs: shutil.copy(logs[-1], RD / 'flight.BIN')
