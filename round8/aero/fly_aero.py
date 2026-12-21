"""Fly the real ArduPilot plane_aerobatics.lua applet in ArduPlane SITL (plane-3d model), set up like the
AerobaticsScripting autotest.

    python aero/fly_aero.py airshow          SuperAirShow schedule (Schedules/AirShow.txt) on a switch
    KE_RUDD=0 python aero/fly_aero.py ke0    knife-edge schedule (aero/knife.txt) with the rudder feed-forward off
    python aero/fly_aero.py ke25             same schedule, stock AEROM_KE_RUDD 25

Writes runs/aero_<tag>/ with flight.BIN (POSM, POST, AERT, ATT, RCOU ...) and log.jsonl."""
import os, sys, time, shutil, subprocess, glob
from pathlib import Path
from pymavlink import mavutil
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'lib'))
from mav import V, M
AP = os.environ.get('ARDUPILOT_DIR', '/root/ardupilot')
APPLET = f'{AP}/libraries/AP_Scripting/applets/Aerobatics/FixedWing'
TAG = sys.argv[1] if len(sys.argv) > 1 else 'airshow'
INST = int(os.environ.get('INST', 0)); SPEED = int(os.environ.get('SPEEDUP', 4))
SCHED = {'airshow': f'{APPLET}/Schedules/AirShow.txt'}.get(TAG, str(HERE / 'knife.txt'))
RD = HERE.parent / 'runs' / f'aero_{TAG}'
shutil.rmtree(RD, ignore_errors=True); (RD / 'scripts').mkdir(parents=True)
shutil.copy(f'{APPLET}/plane_aerobatics.lua', RD / 'scripts')
shutil.copy(SCHED, RD / 'scripts' / 'trick72.txt')
def launch(wipe):
    return subprocess.Popen([f'{AP}/build/sitl/bin/arduplane'] + (['-w'] if wipe else []) + ['--model', 'plane-3d', '--speedup', str(SPEED),
                      '--home', '-35.363261,149.165230,584,353', '--defaults', f'{AP}/Tools/autotest/models/plane-3d.parm', f'-I{INST}'],
                     cwd=RD, stdout=open(RD / 'sitl.log', 'a'), stderr=subprocess.STDOUT, start_new_session=True)
def connect():
    time.sleep(3)
    c = mavutil.mavlink_connection(f'tcp:127.0.0.1:{5760 + 10 * INST}', source_system=255)
    c.wait_heartbeat(timeout=30)
    v = V(c, 'aero'); v.streams(20); v.rec_types.add('NAMED_VALUE_FLOAT'); return v
p = launch(True)
rc = [1500, 1500, 1000, 1500, 1800, 1000, 1000, 1550, 1000] + [0] * 9   # ch8 is the mode switch: 1550 slot 4, 1680 TAKEOFF, 1900 CRUISE
def send_rc(v):
    v.c.mav.rc_channels_override_send(v.c.target_system, v.c.target_component, *rc)
def pump(v, t):
    end = time.time() + t
    while time.time() < end:
        send_rc(v); v.pump(0.1)
try:
    v = connect()
    pump(v, 4)                                           # the script makes its TRIK_ and AEROM_ tables on start
    for k, x in dict(LOG_DISARMED=0, RC7_OPTION=300, RC9_OPTION=301, TKOFF_ALT=80, FLTMODE4=10, FLTMODE5=13, FLTMODE6=7).items(): v.setp(k, x)
    assert v.setp('TRIK_ENABLE', 1, retries=20), 'TRIK_ENABLE'
    v.c.close(); p.terminate(); p.wait(10)               # restart SITL (no wipe) so the script starts with tricks on
    p = launch(False); v = connect()
    pump(v, 1)
    assert v.wait(lambda: (send_rc(v), any('aerobatic tricks' in tx for _, tx in v.texts))[1], 60), 'script did not start'
    v.setp('TRIK1_ID', 72)
    if 'KE_RUDD' in os.environ: v.setp('AEROM_KE_RUDD', float(os.environ['KE_RUDD']))
    assert v.ready(180), 'no EKF'
    rc[7] = 1680; pump(v, 2)
    assert v.arm(60), 'arm'
    t0 = time.time()
    while time.time() - t0 < 90:
        pump(v, 0.5); g = v.get('GLOBAL_POSITION_INT')
        if g and g.relative_alt > 70000: break
    rc[7] = 1900; pump(v, 8 / SPEED + 2)
    rc[8] = 1000; pump(v, 1); rc[6] = 1500
    n0 = len(v.texts)
    assert v.wait(lambda: (send_rc(v), any('selected' in tx for _, tx in v.texts[n0:]))[1], 20), 'select'
    rc[6] = 2000; n0 = len(v.texts)
    assert v.wait(lambda: (send_rc(v), any('started' in tx for _, tx in v.texts[n0:]))[1], 20), 'start'
    ok = v.wait(lambda: (send_rc(v), any(('Finishing' in tx) or ('bort' in tx) for _, tx in v.texts[n0:]))[1], 900 / SPEED + 60)
    pump(v, 6 / SPEED + 2)
    rc[6] = 1000; pump(v, 1)
    v.save(RD / 'log.jsonl')
    print('done', ok)
finally:
    p.terminate(); p.wait(10)
    logs = sorted(glob.glob(str(RD / 'logs' / '*.BIN')), key=os.path.getmtime)
    if logs: shutil.copy(logs[-1], RD / 'flight.BIN')
