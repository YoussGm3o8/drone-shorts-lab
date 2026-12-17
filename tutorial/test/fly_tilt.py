import sys, time, math
from pymavlink import mavutil
M = mavutil.mavlink
m = mavutil.mavlink_connection('tcp:127.0.0.1:5760', source_system=255)
m.wait_heartbeat(timeout=60)
m.mav.request_data_stream_send(m.target_system, m.target_component, M.MAV_DATA_STREAM_ALL, 5, 1)
home = None; t0 = time.time()
while time.time()-t0 < 120:
    msg = m.recv_match(type=['SYS_STATUS','STATUSTEXT','GLOBAL_POSITION_INT'], blocking=True, timeout=1)
    if not msg: continue
    if msg.get_type()=='STATUSTEXT': print("ST", msg.text)
    if msg.get_type()=='GLOBAL_POSITION_INT' and msg.lat: home = (msg.lat/1e7, msg.lon/1e7)
    if msg.get_type()=='SYS_STATUS' and home and msg.onboard_control_sensors_health & M.MAV_SYS_STATUS_PREARM_CHECK: break
print("home", home)
def off(n, e):
    lat = home[0] + n/111111.0; lon = home[1] + e/(111111.0*math.cos(math.radians(home[0]))); return int(lat*1e7), int(lon*1e7)
F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT
items = [(M.MAV_CMD_NAV_WAYPOINT, 0, 0, 0)]  # 0 = home placeholder
items += [(M.MAV_CMD_NAV_VTOL_TAKEOFF, 0, 0, 25), (M.MAV_CMD_NAV_WAYPOINT, 400, 0, 40), (M.MAV_CMD_NAV_WAYPOINT, 400, 400, 40),
          (M.MAV_CMD_NAV_WAYPOINT, 0, 400, 40), (M.MAV_CMD_NAV_WAYPOINT, -100, 0, 40), (M.MAV_CMD_NAV_VTOL_LAND, 0, 0, 0)]
m.mav.mission_count_send(m.target_system, m.target_component, len(items))
sent = 0
while sent < len(items):
    req = m.recv_match(type=['MISSION_REQUEST','MISSION_REQUEST_INT'], blocking=True, timeout=5)
    if not req: print("no req"); break
    i = req.seq; c, n, e, a = items[i]; lat, lon = off(n, e)
    m.mav.mission_item_int_send(m.target_system, m.target_component, i, F, c, 0, 1, 0, 0, 0, 0, lat, lon, a)
    sent = max(sent, i+1)
print("ack", m.recv_match(type='MISSION_ACK', blocking=True, timeout=5))
m.set_mode('AUTO'); time.sleep(1)
m.arducopter_arm(); m.motors_armed_wait(); print("armed")
IV = float(sys.argv[2]) if len(sys.argv)>2 else 3
t0 = time.time(); last = 0; vfr = None; srv = None; att = None; gpi = None
while time.time()-t0 < float(sys.argv[1] if len(sys.argv)>1 else 200):
    msg = m.recv_match(blocking=True, timeout=1)
    if not msg: continue
    t = msg.get_type()
    if t=='STATUSTEXT': print(f"[{time.time()-t0:5.1f}] ST", msg.text)
    elif t=='VFR_HUD': vfr = msg
    elif t=='SERVO_OUTPUT_RAW': srv = msg
    elif t=='ATTITUDE': att = msg
    elif t=='GLOBAL_POSITION_INT': gpi = msg
    if time.time()-last > IV and vfr and srv and att:
        last = time.time()
        print(f"[{time.time()-t0:5.1f}] alt={vfr.alt:6.1f} as={vfr.airspeed:5.1f} gs={vfr.groundspeed:5.1f} thr={vfr.throttle:3d} "
              f"roll={math.degrees(att.roll):5.1f} pitch={math.degrees(att.pitch):5.1f} tilt={srv.servo4_raw} mot={srv.servo5_raw},{srv.servo6_raw},{srv.servo7_raw},{srv.servo8_raw} ail={srv.servo1_raw} vt={srv.servo2_raw},{srv.servo3_raw} mode={m.flightmode} hdg={vfr.heading} vn={gpi.vx/100 if gpi else 0:.1f} ve={gpi.vy/100 if gpi else 0:.1f}")
