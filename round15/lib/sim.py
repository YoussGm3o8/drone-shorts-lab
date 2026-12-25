"""Flight helpers on top of lib10/sitl.py. Every run lands in runs/<tag>/."""
import os, sys, math, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'lib10'))
import sitl
from sitl import Sitl, setp_all, mission, wait_text, rc, AP
from mav import M
sitl.R9 = ROOT
HOME = '-35.363261,149.165230,584,0'      # heading north
LAT0, LON0 = -35.363261, 149.165230

def ll(n, e, lat0=LAT0, lon0=LON0):
    return lat0 + n / 111319.5, lon0 + e / (111319.5 * math.cos(math.radians(lat0)))

def now(v): v.pump(0); return v.boot_s()
def sleep(v, dt):
    """wait dt seconds of simulated time"""
    t0 = now(v); v.wait(lambda: v.boot_s() - t0 >= dt, dt * 4 + 20, step=0.01)
def mark(v, txt):
    """leave a marker in the dataflash log (MSG)"""
    v.c.mav.statustext_send(6, ('@' + txt).encode()[:50]); v.pump(0.01); print('mark', txt, round(v.boot_s(), 2), flush=True)
def restart(s):
    for k in range(6):
        time.sleep(4 + 4 * k)          # the old TCP port has to clear first
        try: return s.restart()
        except (ConnectionError, OSError) as e: print('restart', e)
def copter(tag, params=None, home=HOME, speedup=1, inst=0, model='quad', reboot=False, **k):
    s = Sitl(tag, 'copter', model, ['copter.parm'], home=home, speedup=speedup, inst=inst, **k); v = s.launch()
    setp_all(v, {'LOG_BITMASK': 65535 | 1 << 17, **(params or {})})
    if reboot: v = restart(s)
    assert v.ready(240), 'no ekf'
    return s, v
def up(v, alt, mode='GUIDED'):
    assert v.mode(mode); assert v.arm(90); assert v.takeoff(alt); sleep(v, 2)
def dist(v, n, e, d=None):
    x = v.ned(); return math.hypot(x[0] - n, x[1] - e, 0 if d is None else x[2] - d)
def pva(v, p, vel, a, yaw=0.0):
    """position + velocity + acceleration target, NED"""
    v.c.mav.set_position_target_local_ned_send(0, v.c.target_system, v.c.target_component, M.MAV_FRAME_LOCAL_NED,
        0b100000000000, *p, *vel, *a, yaw, 0)
_conn = sitl.mavutil.mavlink_connection
def _patient(*a, **k):
    """SITL can take a few seconds to open its port when several run at once"""
    for i in range(12):
        try: return _conn(*a, **k)
        except (ConnectionError, OSError): time.sleep(1)
    return _conn(*a, **k)
sitl.mavutil.mavlink_connection = _patient
