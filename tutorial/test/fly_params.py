# Fly the same short test with chosen params: takeoff 10 m, dash 40 m north, stop, log attitude and speed.
# usage: fly_params.py NAME=VAL ...
import sys, time, math
from pymavlink import mavutil
m = mavutil.mavlink_connection('tcp:127.0.0.1:5760', source_system=255)
m.wait_heartbeat(timeout=90)
m.mav.request_data_stream_send(m.target_system, m.target_component, mavutil.mavlink.MAV_DATA_STREAM_ALL, 20, 1)
t0=time.time()
while time.time()-t0 < 120:
    msg = m.recv_match(type=['SYS_STATUS'], blocking=True, timeout=1)
    if msg and msg.onboard_control_sensors_health & mavutil.mavlink.MAV_SYS_STATUS_PREARM_CHECK: break
for kv in sys.argv[1:]:
    k,v = kv.split('='); m.param_set_send(k, float(v)); time.sleep(0.3)
    print("set", k, v, flush=True)
time.sleep(2)
m.set_mode('GUIDED'); time.sleep(1)
m.arducopter_arm(); m.motors_armed_wait()
m.mav.command_long_send(m.target_system, m.target_component, mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0,0,0,0,0,0,0,10)
def run(sec, tag):
    t1=time.time(); rolls=[]; pitches=[]; spd=0; n=None
    while time.time()-t1 < sec:
        msg = m.recv_match(type=['ATTITUDE','LOCAL_POSITION_NED','STATUSTEXT'], blocking=True, timeout=1)
        if not msg: continue
        ty=msg.get_type()
        if ty=='ATTITUDE': rolls.append(math.degrees(msg.roll)); pitches.append(math.degrees(msg.pitch))
        elif ty=='LOCAL_POSITION_NED': spd=max(spd, math.hypot(msg.vx,msg.vy)); n=msg
        elif ty=='STATUSTEXT': print("ST", msg.text, flush=True)
    rms=lambda a: math.sqrt(sum(x*x for x in a)/max(1,len(a)))
    print(f"{tag}: max|pitch|={max(map(abs,pitches or [0])):.1f} rms_pitch={rms(pitches):.1f} max|roll|={max(map(abs,rolls or [0])):.1f} rms_roll={rms(rolls):.1f} peak_speed={spd:.1f} pos=({n.x:.1f},{n.y:.1f},{-n.z:.1f})" if n else tag+": no pos", flush=True)
run(15, "takeoff+hover")
m.mav.set_position_target_local_ned_send(0, m.target_system, m.target_component, mavutil.mavlink.MAV_FRAME_LOCAL_NED, 0b0000111111111000, float(__import__("os").environ.get("DASH","40")), 0, -10, 0,0,0, 0,0,0, 0,0)
run(float(__import__("os").environ.get("DASHT","20")), "dash north")
m.set_mode('LAND'); run(15, "land")
