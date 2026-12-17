import time
from pymavlink import mavutil
m = mavutil.mavlink_connection('tcp:127.0.0.1:5760', source_system=255); m.wait_heartbeat(timeout=90)
m.mav.request_data_stream_send(m.target_system, m.target_component, mavutil.mavlink.MAV_DATA_STREAM_ALL, 10, 1)
t0=time.time()
while time.time()-t0<120:
    s=m.recv_match(type='SYS_STATUS',blocking=True,timeout=1)
    if s and s.onboard_control_sensors_health & mavutil.mavlink.MAV_SYS_STATUS_PREARM_CHECK: break
m.set_mode('GUIDED'); time.sleep(1); m.arducopter_arm(); m.motors_armed_wait()
m.mav.command_long_send(m.target_system,m.target_component,mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,0,15)
time.sleep(20); print("at alt", flush=True)
for pitch in (0,-45,-90):
    m.mav.command_long_send(m.target_system,m.target_component,mavutil.mavlink.MAV_CMD_DO_MOUNT_CONTROL,0,pitch,0,0,0,0,0,mavutil.mavlink.MAV_MOUNT_MODE_MAVLINK_TARGETING)
    a=m.recv_match(type='COMMAND_ACK',blocking=True,timeout=3); print("pitch",pitch,"ack",a.result if a else None, flush=True)
    open(f"/tmp/camtest/go_{abs(pitch)}","w").close(); time.sleep(8)
m.set_mode('LAND'); time.sleep(5)
