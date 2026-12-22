import time, math
from pymavlink import mavutil
M = mavutil.mavlink

ALL = []
class V:
    def __init__(self, c, name='v'):
        ALL.append(self)
        self.c = c; self.name = name; self.msgs = []; self.state = {}; self.texts = []; self.rec = []
        self.rec_types = {'LOCAL_POSITION_NED','SERVO_OUTPUT_RAW','HEARTBEAT','STATUSTEXT','ATTITUDE','GPS_RAW_INT','GLOBAL_POSITION_INT','EKF_STATUS_REPORT','COLLISION','SYSTEM_TIME'}
    def pump(self, t=0.0):
        end = time.time() + t
        while True:
            m = self.c.recv_match(blocking=False)
            if m is None:
                if time.time() >= end: return
                time.sleep(0.005); continue
            ty = m.get_type(); self.state[ty] = m
            if ty in self.rec_types:
                d = m.to_dict(); d['_bt'] = self.boot_s(); d['_wall'] = time.time(); self.rec.append(d)
            if ty == 'STATUSTEXT':
                self.texts.append((self.boot_s(), m.text)); print(f'[{self.name} {self.boot_s():7.2f}] {m.text}', flush=True)
    def boot_s(self):
        s = self.state.get('SYSTEM_TIME') or self.state.get('ATTITUDE')
        if s is None: return 0.0
        return getattr(s, 'time_boot_ms', 0) / 1000.0
    def get(self, ty): return self.state.get(ty)
    def wait(self, cond, timeout=60, step=0.05):
        end = time.time() + timeout
        while time.time() < end:
            self.pump(step)
            if cond(): return True
        return False
    def setp(self, name, val, retries=5):
        for _ in range(retries):
            self.c.mav.param_set_send(self.c.target_system, self.c.target_component, name.encode(), float(val), M.MAV_PARAM_TYPE_REAL32)
            t0 = time.time()
            while time.time() - t0 < 1.5:
                m = self.c.recv_match(type='PARAM_VALUE', blocking=True, timeout=0.3)
                if m and m.param_id == name and abs(m.param_value - float(val)) < 1e-3 * max(1, abs(val)): return True
        print('param fail', name, val); return False
    def streams(self, hz=25):
        for sid in (M.MAV_DATA_STREAM_ALL,):
            self.c.mav.request_data_stream_send(self.c.target_system, self.c.target_component, sid, hz, 1)
        for mid, h in ((M.MAVLINK_MSG_ID_GLOBAL_POSITION_INT, hz), (M.MAVLINK_MSG_ID_LOCAL_POSITION_NED, hz), (M.MAVLINK_MSG_ID_ATTITUDE, hz), (M.MAVLINK_MSG_ID_SYSTEM_TIME, 10), (M.MAVLINK_MSG_ID_EKF_STATUS_REPORT, 5), (M.MAVLINK_MSG_ID_SERVO_OUTPUT_RAW, hz)):
            self.c.mav.command_long_send(self.c.target_system, self.c.target_component, M.MAV_CMD_SET_MESSAGE_INTERVAL, 0, mid, int(1e6 / h), 0, 0, 0, 0, 0)
    def mode(self, name):
        mid = name if isinstance(name, int) else self.c.mode_mapping()[name]
        for _ in range(10):
            self.c.mav.set_mode_send(self.c.target_system, M.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, mid)
            if self.wait(lambda: self.get('HEARTBEAT') and self.get('HEARTBEAT').custom_mode == mid, 2): return True
        return False
    def cmd(self, c, *p):
        p = list(p) + [0] * (7 - len(p))
        self.c.mav.command_long_send(self.c.target_system, self.c.target_component, c, 0, *p)
    def ready(self, timeout=120):
        # wait for GPS + EKF position
        def ok():
            e = self.get('EKF_STATUS_REPORT'); g = self.get('GPS_RAW_INT')
            return e is not None and (e.flags & 0x10) and (e.flags & 0x08) and g is not None and g.fix_type >= 3
        return self.wait(ok, timeout)
    def arm(self, timeout=60):
        end = time.time() + timeout
        while time.time() < end:
            self.cmd(M.MAV_CMD_COMPONENT_ARM_DISARM, 1)
            if self.wait(lambda: self.get('HEARTBEAT') and self.get('HEARTBEAT').base_mode & M.MAV_MODE_FLAG_SAFETY_ARMED, 3): return True
        return False
    def disarm(self, force=True):
        self.cmd(M.MAV_CMD_COMPONENT_ARM_DISARM, 0, 21196 if force else 0)
    def armed(self):
        h = self.get('HEARTBEAT'); return bool(h and h.base_mode & M.MAV_MODE_FLAG_SAFETY_ARMED)
    def takeoff(self, alt):
        self.cmd(M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, alt)
        return self.wait(lambda: self.get('LOCAL_POSITION_NED') and -self.get('LOCAL_POSITION_NED').z > alt - 0.4, 40)
    def ned(self):
        p = self.get('LOCAL_POSITION_NED'); return (p.x, p.y, p.z, p.vx, p.vy, p.vz) if p else None
    def goto_ned(self, n, e, d, yaw=None):
        mask = 0b0000101111111000 | (0 if yaw is not None else 0b10000000000)
        self.c.mav.set_position_target_local_ned_send(0, self.c.target_system, self.c.target_component, M.MAV_FRAME_LOCAL_NED, mask, n, e, d, 0, 0, 0, 0, 0, 0, yaw or 0, 0)
    def vel_ned(self, vn, ve, vd, yaw=None):
        mask = 0b0000101111000111 | (0 if yaw is not None else 0b10000000000)
        self.c.mav.set_position_target_local_ned_send(0, self.c.target_system, self.c.target_component, M.MAV_FRAME_LOCAL_NED, mask, 0, 0, 0, vn, ve, vd, 0, 0, 0, yaw or 0, 0)
    def posvel_ned(self, n, e, d, vn, ve, vd, yaw=None):
        mask = 0b0000101111000000 | (0 if yaw is not None else 0b10000000000)
        self.c.mav.set_position_target_local_ned_send(0, self.c.target_system, self.c.target_component, M.MAV_FRAME_LOCAL_NED, mask, n, e, d, vn, ve, vd, 0, 0, 0, yaw or 0, 0)

    def attitude(self, roll, pitch, yaw, thrust):
        """GUIDED attitude target (radians). thrust 0..1: with default GUID_OPTIONS it is a climb-rate demand (0.5 holds, 0 = max descent)."""
        cr, sr = math.cos(roll / 2), math.sin(roll / 2); cp, sp = math.cos(pitch / 2), math.sin(pitch / 2); cy, sy = math.cos(yaw / 2), math.sin(yaw / 2)
        q = [cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy]
        self.c.mav.set_attitude_target_send(0, self.c.target_system, self.c.target_component, 0b00000111, q, 0, 0, 0, thrust)

    def save(self, path):
        import json
        with open(path, 'w') as f:
            for d in self.rec: f.write(json.dumps(d, default=str) + '\n')
