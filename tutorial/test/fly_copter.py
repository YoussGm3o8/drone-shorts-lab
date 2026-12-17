import sys, time
from pymavlink import mavutil
m = mavutil.mavlink_connection(sys.argv[1] if len(sys.argv)>1 else 'tcp:127.0.0.1:5760', source_system=255)
m.wait_heartbeat(timeout=60); print("hb", m.target_system)
def st(): 
    p = m.recv_match(type='GLOBAL_POSITION_INT', blocking=True, timeout=2); a = m.recv_match(type='ATTITUDE', blocking=True, timeout=2)
    return p, a
m.mav.request_data_stream_send(m.target_system, m.target_component, mavutil.mavlink.MAV_DATA_STREAM_ALL, 10, 1)
t0=time.time()
while time.time()-t0 < 90:
    msg = m.recv_match(type=['SYS_STATUS','STATUSTEXT'], blocking=True, timeout=1)
    if msg and msg.get_type()=='STATUSTEXT': print("ST", msg.text)
    if msg and msg.get_type()=='SYS_STATUS' and msg.onboard_control_sensors_health & mavutil.mavlink.MAV_SYS_STATUS_PREARM_CHECK: break
m.set_mode('GUIDED'); time.sleep(1)
m.arducopter_arm(); m.motors_armed_wait(); print("armed")
m.mav.command_long_send(m.target_system, m.target_component, mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0,0,0,0,0,0,0,10)
t0=time.time()
while time.time()-t0 < 40:
    msg = m.recv_match(type=['GLOBAL_POSITION_INT','STATUSTEXT','ATTITUDE'], blocking=True, timeout=1)
    if not msg: continue
    if msg.get_type()=='STATUSTEXT': print("ST", msg.text)
    if msg.get_type()=='GLOBAL_POSITION_INT' and int(time.time()*2)%4==0: print(f"t={time.time()-t0:.0f} alt={msg.relative_alt/1000:.1f}")
m.set_mode('LAND'); print("land")
