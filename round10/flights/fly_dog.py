"""ArduPilot Rover driving a four legged robot: the autopilot steers and sets the speed, quadruped.lua (in the autopilot)
turns that into twelve servo angles, pybullet does the physics. AUTO mission over an obstacle course.
args: tag course(0/1)"""
import sys, math, subprocess, signal; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
tag, course = sys.argv[1], sys.argv[2]
P = {'SCR_ENABLE': 1, 'SCR_HEAP_SIZE': 200000, 'LOG_BITMASK': 65535, 'LOG_DISARMED': 0, 'WP_SPEED': 1.0, 'CRUISE_SPEED': .8, 'CRUISE_THROTTLE': 80, 'ATC_SPEED_P': .4, 'ATC_SPEED_I': .2, 'WP_RADIUS': .5, 'MOT_SLEWRATE': 60,
     'ATC_STR_RAT_FF': 1.2, 'ATC_STR_RAT_P': .3, 'ATC_STR_RAT_I': .2, 'ATC_STR_RAT_MAX': 40, 'RC7_OPTION': 211, 'TURN_RADIUS': 1.0, 'FS_CRASH_CHECK': 0, 'FS_THR_ENABLE': 0, 'CRASH_ANGLE': 0, 'FS_EKF_ACTION': 0, 'BATT_MONITOR': 0, **{f'SERVO{i+1}_FUNCTION': 94 + i for i in range(12)}}
# with this robot model the stock script turns the wrong way (steer left, walk right), so flip the sign of the yaw step in a copy
lua = R10 / 'runs/quadruped.lua'; lua.write_text((AP / 'libraries/AP_Scripting/examples/quadruped.lua').read_text().replace('yaw_travel = -vehicle:get_control_output', 'yaw_travel = vehicle:get_control_output'))
S = Sitl(tag, 'rover', 'JSON:127.0.0.1', ['rover.parm'], home=HOME, inst=0, scripts=[lua])
dog = subprocess.Popen([sys.executable, str(R10 / 'lib10/dogsim.py'), str(S.rd / 'dog.json'), course], stdout=open(S.rd / 'phys.log', 'w'), stderr=subprocess.STDOUT)
try:
    time.sleep(1); v = S.launch(); setp_all(v, P); v = restart(S); setp_all(v, P)
    assert v.ready(240); sleep(v, 5); print('ned', v.ned())
    F = M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT; X = [(3, 0), (7, 0), (11, 0), (14, 1.6), (18, -1.6), (22, 1.6), (25, 0), (30, 0), (36, 0)]; it = [(16, 0, 0, 0, 0, LAT0, LON0, 0, M.MAV_FRAME_GLOBAL_INT)]
    for x, y in X: a, b = ll(x, y); it.append((16, 0, 0, 0, 0, a, b, 0, F))
    print('mission', mission(v, it)); assert v.arm(60); sleep(v, 2); mark(v, 'go'); v.mode('AUTO'); t0 = now(v); k = 0
    while now(v) - t0 < 200:
        sleep(v, 1); x = v.ned(); k += 1
        if k % 5 == 0: print(round(now(v) - t0), [round(float(q), 2) for q in x[:6]], flush=True)
        if x[0] > 35.4: break
    mark(v, 'end'); sleep(v, 3)
finally:
    S.finish(); dog.terminate(); dog.wait(20)
