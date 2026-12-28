"""Several ArduPilots on one shared world, in lock step. The world is python: world.step(pwms, dt) once per frame, world.json(i, t) gives craft i its sensors.
Until sync() every autopilot runs on its own clock with the craft standing still, so slow starters don't hold up the others."""
import math, os, select, socket, struct, subprocess, threading, time, shutil, numpy as np
from pathlib import Path
from pymavlink import mavutil
AP = Path(os.environ.get('ARDUPILOT_DIR', '/root/ardupilot'))
BASE = {'ARMING_SKIPCHK': -1, 'FS_THR_ENABLE': 0, 'FS_GCS_ENABLE': 0, 'FS_EKF_ACTION': 0, 'FS_CRASH_CHECK': 0, 'FENCE_ENABLE': 0, 'RC_OVERRIDE_TIME': -1, 'FLTMODE_CH': 0, 'BARO_GND_TEMP': 15, 'LOG_DISARMED': 0, 'LOG_BITMASK': 0, 'GUID_OPTIONS': 0, 'GUID_TIMEOUT': 60}
def body_json(t, gyro, acc, pos, q, vel, extra=''):
    f = lambda v: '[%.9g, %.9g, %.9g]' % tuple(v)
    return (f'\n{{"timestamp": {t:.6f}, "imu": {{"gyro": {f(gyro)}, "accel_body": {f(acc)}}}, "position": {f(pos)}, "quaternion": [%.9g, %.9g, %.9g, %.9g], "velocity": {f(vel)}{extra}}}\n' % tuple(q)).encode()
class Craft:
    def __init__(s, i, inst, rd, params, lua, speedup, binary='arducopter', defaults='copter.parm', home='-35.0,149.0,0,0'):
        s.i, s.inst, s.rd = i, inst, Path(rd); shutil.rmtree(s.rd, ignore_errors=True); (s.rd/'scripts').mkdir(parents=True)
        if lua: (s.rd/'scripts/r24.lua').write_text(lua); params = {'SCR_ENABLE': 1, 'SCR_HEAP_SIZE': 200000} | params
        (s.rd/'p.parm').write_text(''.join(f'{k} {v}\n' for k, v in (BASE | params).items())); s.log = open(s.rd/'sitl.log', 'w'); s.texts = []; s.rc = [1500, 1500, 1000, 1500, 1000, 1000, 1000, 1000]; s.t = 0.; s.armed = False; s.last = {}
        s.p = subprocess.Popen([str(AP/'build/sitl/bin'/binary), '-w', '--model', 'JSON:127.0.0.1', '--speedup', str(speedup), '-I', str(inst), '--home', home, '--defaults', f'{AP}/Tools/autotest/{defaults if "/" in defaults else "default_params/"+defaults},{(s.rd/"p.parm").resolve()}'], cwd=s.rd, stdout=s.log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    def connect(s): s.mav = mavutil.mavlink_connection(f'tcp:127.0.0.1:{5760+10*s.inst}', retries=40); s.mav.wait_heartbeat(timeout=60); s.mav.mav.request_data_stream_send(1, 1, 0, 20, 1)
    def poll(s):
        while (m := s.mav.recv_match(blocking=False)) is not None:
            k = m.get_type(); s.last[k] = m
            if k == 'SYSTEM_TIME': s.t = m.time_boot_ms/1000; s.mav.mav.rc_channels_override_send(1, 1, *s.rc)
            elif k == 'STATUSTEXT': s.texts.append(m.text)
            elif k == 'HEARTBEAT': s.armed = bool(m.base_mode & 128); s.modenum = m.custom_mode
    def cmd(s, c, *p): s.mav.mav.command_long_send(1, 1, c, 0, *(list(p)+[0]*(7-len(p))))
    def goto(s, n, e, up, yaw=0.): s.mav.mav.set_position_target_local_ned_send(0, 1, 1, 1, 0b100111111000, n, e, -up, 0, 0, 0, 0, 0, 0, yaw, 0)
    def pv(s, p, v, yaw=0.): s.mav.mav.set_position_target_local_ned_send(0, 1, 1, 1, 0b100111000000, p[0], p[1], -p[2], v[0], v[1], -v[2], 0, 0, 0, yaw, 0)
    def param(s, k, v): s.mav.mav.param_set_send(1, 1, k.encode(), float(v), 9)
class Fleet:
    def __init__(s, world, tag, sets, inst=0, speedup=2, rate=800, root='runs', **kw):
        """sets: one (params, lua) per craft"""
        s.w = world; s.n = len(sets); s.synced = False; s.stop = False; s.tick = None; s.sock = []; s.dt = 1/rate
        for i in range(s.n): k = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); k.bind(('127.0.0.1', 9002+10*(inst+i))); s.sock.append(k)
        s.th = threading.Thread(target=s.serve, daemon=True); s.th.start()
        s.c = [Craft(i, inst+i, Path(root)/tag/f'{i:02d}', {'SIM_RATE_HZ': rate} | p, l, speedup, **kw) for i, (p, l) in enumerate(sets)]
        for c in s.c: c.connect()
    def serve(s):
        idx = {k: i for i, k in enumerate(s.sock)}; t = [0.]*s.n; last = [-1]*s.n; rep = [None]*s.n; pend = {}
        while not s.stop:
            for k in select.select(s.sock, [], [], .5)[0]:
                d, ad = k.recvfrom(256); i = idx[k]; m, r, fr = struct.unpack('<HHI', d[:8])
                if m not in (18458, 29569): continue
                if fr == last[i]:
                    if rep[i] and i not in pend: k.sendto(rep[i], ad)
                    continue
                last[i] = fr; pend[i] = (ad, struct.unpack('<%dH' % ((len(d)-8)//2), d[8:]))
            if s.synced:
                if len(pend) < s.n: continue
                s.w.step([pend[i][1] for i in range(s.n)], s.dt)
            for i, (ad, _) in pend.items(): t[i] += s.dt; rep[i] = s.w.json(i, t[i]); s.sock[i].sendto(rep[i], ad)
            pend = {}
    def pump(s, sec=0., until=None, timeout=60.):
        """simulated seconds (of the world once it runs, of craft 0 before)"""
        clk = (lambda: s.w.t) if s.synced else (lambda: min(c.t for c in s.c)); t0 = clk(); w0 = time.time(); l = t0
        while True:
            for c in s.c: c.poll()
            if s.tick: s.tick(s.w.t)
            now = clk()
            if until is not None and until(): return True
            if until is None and now-t0 >= sec: return True
            if now-t0 > timeout: return False
            if now != l: l, w0 = now, time.time()
            if time.time()-w0 > 90: raise TimeoutError('no progress')
            time.sleep(.002)
    def ready(s, mode=4, timeout=120):
        """GPS and EKF up, mode set, everybody armed, then the clocks are tied together. Motors idle after that"""
        ok = lambda c: (m := c.last.get('EKF_STATUS_REPORT')) is not None and (m.flags & 0x1ff) in (0x1ff, 0x13f, 0x33f, 831 & 0x1ff) and c.t > 25
        if not s.pump(until=lambda: all(ok(c) for c in s.c), timeout=timeout): print('ekf', [c.last.get('EKF_STATUS_REPORT') and c.last['EKF_STATUS_REPORT'].flags for c in s.c])
        for c in s.c: c.mav.mav.set_mode_send(1, 1, mode)
        s.pump(1.); s.synced = True; s.arm()
    def arm(s):
        for _ in range(15):
            for c in s.c:
                if not c.armed: c.cmd(400, 1, 21196)
            s.pump(.6)
            if all(c.armed for c in s.c): return True
        print('not armed', [(c.i, c.texts[-4:]) for c in s.c if not c.armed]); return False
    def close(s):
        s.stop = True
        for c in s.c: c.p.kill()
        s.th.join(3); [k.close() for k in s.sock]
