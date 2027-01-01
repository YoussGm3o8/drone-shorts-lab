"""Run any ArduPilot vehicle in SITL with its built-in physics (glider, heli, sailboat, blimp, balancebot, sub, plane...)
and keep the dataflash log. Reuses round8/lib/mav.py for the MAVLink side."""
import os, sys, time, shutil, subprocess, glob
from pathlib import Path
R9 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R9.parent / 'round8' / 'lib'))
from pymavlink import mavutil
from mav import V, M
AP = Path(os.environ.get('ARDUPILOT_DIR', str(Path.home() / 'ardupilot')))
BIN = {'plane': 'arduplane', 'copter': 'arducopter', 'heli': 'arducopter-heli', 'rover': 'ardurover', 'sub': 'ardusub', 'blimp': 'blimp'}
HOME_CBR = '-35.363261,149.165230,584,353'

class Sitl:
    def __init__(self, tag, vehicle, model, defaults=(), home=HOME_CBR, speedup=1, inst=0, scripts=(), extra=()):
        self.rd = R9 / 'runs' / tag; self.vehicle = vehicle; self.model = model; self.home = home
        self.defaults = [str(AP / 'Tools/autotest/default_params' / d) if not os.path.isabs(str(d)) and '/' not in str(d) else str(d) for d in defaults]
        self.speedup = speedup; self.inst = int(os.environ.get('SITL_INST', inst)); self.extra = list(extra); self.p = None
        shutil.rmtree(self.rd, ignore_errors=True); self.rd.mkdir(parents=True)
        if scripts:
            (self.rd / 'scripts').mkdir()
            for s in scripts: shutil.copy(s, self.rd / 'scripts')
    def launch(self, wipe=True):
        cmd = [str(Path(os.environ.get('SITL_BIN', str(AP / 'build/sitl/bin'))) / BIN[self.vehicle])] + (['-w'] if wipe else []) + ['--model', self.model, '--speedup', str(self.speedup),
               '--home', self.home, f'-I{self.inst}'] + (['--defaults', ','.join(self.defaults)] if self.defaults else []) + self.extra
        self.p = subprocess.Popen(cmd, cwd=self.rd, stdout=open(self.rd / 'sitl.log', 'a'), stderr=subprocess.STDOUT, start_new_session=True)
        time.sleep(2.5)
        c = mavutil.mavlink_connection(f'tcp:127.0.0.1:{5760 + 10 * self.inst}', source_system=255, retries=20)
        c.wait_heartbeat(timeout=60)
        self.v = V(c, self.model); self.v.streams(20)
        self.v.rec_types |= {'NAMED_VALUE_FLOAT', 'VFR_HUD', 'RC_CHANNELS', 'WIND', 'MISSION_CURRENT'}
        return self.v
    def restart(self):
        self.v.c.close(); self.stop(); return self.launch(False)
    def stop(self):
        if self.p and self.p.poll() is None:
            self.p.terminate()
            try: self.p.wait(15)
            except subprocess.TimeoutExpired: self.p.kill()
    def finish(self):
        try: self.v.save(self.rd / 'log.jsonl')
        except Exception as e: print('save', e)
        self.stop()
        logs = sorted(glob.glob(str(self.rd / 'logs' / '*.BIN')), key=os.path.getmtime)
        if logs: shutil.copy(logs[-1], self.rd / 'flight.BIN'); print('log', self.rd / 'flight.BIN')

def setp_all(v, d):
    for k, x in d.items():
        if not v.setp(k, x, retries=8): print('!! param', k)

def servo(v, ch, pwm): v.cmd(M.MAV_CMD_DO_SET_SERVO, ch, pwm)

def mission(v, items, tries=8):
    """items: list of (cmd, p1..p4, lat, lon, alt, frame). seq 0 is home. Retries: right after boot the mission
    store can still report 0 items supported."""
    for k in range(tries):
        if _mission(v, items): return True
        v.wait(lambda: False, 3)
    return False

def _mission(v, items):
    c = v.c; n = len(items)
    c.mav.mission_count_send(c.target_system, c.target_component, n)
    sent = set()
    end = time.time() + 30
    while time.time() < end:
        m = c.recv_match(type=['MISSION_REQUEST', 'MISSION_REQUEST_INT', 'MISSION_ACK'], blocking=True, timeout=1)
        if m is None: continue
        if m.get_type() == 'MISSION_ACK': return m.type == 0
        s = m.seq; cmd, p1, p2, p3, p4, lat, lon, alt, fr = items[s]
        c.mav.mission_item_int_send(c.target_system, c.target_component, s, fr, cmd, 0, 1, p1, p2, p3, p4, int(lat * 1e7), int(lon * 1e7), alt)
    return False

def wait_text(v, pat, timeout, n0=0):
    return v.wait(lambda: any(pat in tx for _, tx in v.texts[n0:]), timeout)

def rc(v, **ch):
    """RC override, e.g. rc(v, ch3=1500, ch8=2000). Values stick: they are re-sent every 0.2 s from v.pump(), so an
    override timeout or a dropped packet can't let the sticks fall back to SITL's defaults. 0 releases a channel."""
    if not hasattr(v, '_rc'):
        v._rc = [65535] * 18; v._rc_t = 0.0; base = v.pump
        def pump(t=0.0):
            now = time.time()
            if now - v._rc_t > 0.2:
                v._rc_t = now; v.c.mav.rc_channels_override_send(v.c.target_system, v.c.target_component, *v._rc)
            return base(t)
        v.pump = pump
    for k, x in ch.items(): v._rc[int(k[2:]) - 1] = int(x)
    v._rc_t = 0.0; v.pump(0.05)

def wpl(path):
    """QGC WPL 110 file -> mission() items."""
    out = []
    for ln in open(path).read().splitlines()[1:]:
        f = ln.split('\t')
        if len(f) < 12: continue
        out.append((int(f[3]), float(f[4]), float(f[5]), float(f[6]), float(f[7]), float(f[8]), float(f[9]), float(f[10]), int(f[2])))
    return out

def fence(v, polys, lat0, lon0):
    """polys: list of (kind, [(n, e), ...]) in metres from (lat0, lon0); kind 'in' or 'out'. Uploads as polygon fences."""
    c = v.c; ml = 1 / 111320.0; me = ml / __import__('math').cos(__import__('math').radians(lat0))
    items = []
    for kind, pts in polys:
        cmd = 5001 if kind == 'in' else 5002
        for n, e in pts: items.append((cmd, len(pts), lat0 + n * ml, lon0 + e * me))
    c.mav.mission_count_send(c.target_system, c.target_component, len(items), 1)
    end = time.time() + 30
    while time.time() < end:
        m = c.recv_match(type=['MISSION_REQUEST', 'MISSION_REQUEST_INT', 'MISSION_ACK'], blocking=True, timeout=1)
        if m is None: continue
        if m.get_type() == 'MISSION_ACK': return m.type == 0
        cmd, cnt, la, lo = items[m.seq]
        c.mav.mission_item_int_send(c.target_system, c.target_component, m.seq, M.MAV_FRAME_GLOBAL, cmd, 0, 1,
                                    cnt, 0, 0, 0, int(la * 1e7), int(lo * 1e7), 0, 1)
    return False
