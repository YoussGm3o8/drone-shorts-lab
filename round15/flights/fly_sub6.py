"""ArduSub in ACRO, vectored_6dof frame (8 thrusters). A script pilots the six sticks along lib/course.py. python flights/fly_sub6.py <tag> <inst>"""
import sys; sys.path.insert(0, 'lib'); from sim import *; import numpy as np, course as C
tag, inst = sys.argv[1], int(sys.argv[2])
s = Sitl(tag, 'sub', 'vectored_6dof', ['sub.parm', 'sub-6dof.parm'], home='33.810313,-118.393867,0,0', inst=inst, speedup=1); v = s.launch()
P = dict(SERVO1_FUNCTION=33, SERVO2_FUNCTION=34, SERVO3_FUNCTION=35, SERVO4_FUNCTION=36, SERVO5_FUNCTION=37, SERVO6_FUNCTION=38, SERVO7_FUNCTION=39, SERVO8_FUNCTION=40, LOG_DISARMED=0, LOG_BITMASK=65535 | 1 << 17, RC_OVERRIDE_TIME=-1, FS_GCS_ENABLE=0, FS_PILOT_INPUT=0, FS_CRASH_CHECK=0, FS_EKF_ACTION=0, ARMING_SKIPCHK=-1, FRAME_CONFIG=2, PILOT_THR_FILT=0, JS_THR_GAIN=1, ACRO_TRAINER=0, ACRO_BAL_ROLL=0, ACRO_BAL_PITCH=0, ACRO_EXPO=0, SIM_WIND_SPD=0, SIM_WAVE_ENABLE=0) | {a.split('=')[0]: float(a.split('=')[1]) for a in sys.argv[3:]}
setp_all(v, P); v = restart(s); setp_all(v, P); c = v.c; send = lambda p, r, t, y, f, l: c.mav.rc_channels_override_send(c.target_system, c.target_component, *(int(1500+max(-400, min(400, x))) for x in (p, r, t, y, f, l)), 0, 0)
send(0, 0, 0, 0, 0, 0); assert v.ready(200); assert v.mode('ALT_HOLD'); assert v.arm(100); v.streams(50)
for i in (30, 31, 32, 108): c.mav.command_long_send(c.target_system, c.target_component, 511, 0, i, 10000, 0, 0, 0, 0, 0)
send(0, 0, -300, 0, 0, 0)
if os.environ.get('DBG'):
    for i in range(6): sleep(v, 1.5); o = v.get('SERVO_OUTPUT_RAW'); r = v.get('RC_CHANNELS'); print('dbg', round(now(v), 1), [round(z, 2) for z in v.ned()], [o.servo5_raw, o.servo6_raw, o.servo7_raw, o.servo8_raw], [r.chan1_raw, r.chan2_raw, r.chan3_raw, r.chan4_raw, r.chan5_raw], v.get('HEARTBEAT').custom_mode, v.armed(), flush=True)
    print(v.texts[-8:]); s.finish(); sys.exit()
v.wait(lambda: v.ned()[2] > C.DEPTH-.6, 60); send(0, 0, 0, 0, 0, 0); sleep(v, 2); sleep(v, 2)
RMAX = math.radians(float(os.environ.get('RMAX', 0)) or 1); 

# the pool has its own cameras: the pilot script steers on where the sub really is, not on ArduSub's own estimate
KP, KD, KI = (float(os.environ.get(k, d)) for k, d in (('KP', 150), ('KD', 75), ('KI', 25))); m0 = v.get('SIM_STATE'); LA, LO = m0.lat_int*1e-7, m0.lon_int*1e-7; ML = 6378137*math.pi/180
def true(): m = v.get('SIM_STATE'); return ((m.lat_int*1e-7-LA)*ML, (m.lon_int*1e-7-LO)*ML*math.cos(math.radians(LA)), -m.alt, m.vn, m.ve, m.vd)
x = true(); print('start', x, v.ned()); p0 = np.array([x[0], x[1], C.DEPTH]); I = np.zeros(3); n = -1.0; last = now(v); mark(v, 'go'); assert v.mode('ACRO'); k = 0; w0 = time.time(); el = 0
K_ATT, K_RATE = 3.5, float(os.environ.get('KR', 400/math.radians(162)))
while n < C.END:
    v.pump(.006); t = now(v); dt = min(.1, t-last)
    if dt < .008: continue
    last = t; n += C.V*dt; x = true(); p = np.array(x[:3])-p0; vel = np.array(x[3:6]); a = v.get('ATTITUDE'); q = C.rpy(*np.degrees([a.roll, a.pitch, a.yaw])); qd = C.ref_q(n)
    ci = q*np.array([1, -1, -1, -1]); e = C.qm(ci, qd); e = e if e[0] > 0 else -e; er = 2*e[1:]
    q2 = C.ref_q(n+.02); d = C.qm(qd*np.array([1, -1, -1, -1]), q2); d = d if d[0] > 0 else -d; wf = 2*d[1:]/.02*C.V        # rate wanted along the course
    r = K_ATT*er+wf
    err = np.array([n, 0, 0])-p; I = np.clip(I+err*dt*KI, -40, 40); F = KP*err+I+KD*(np.array([C.V, 0, 0])-vel)+np.array([24*(C.V/.7)**2, 0, 0])
    def rot(q, u): return C.qm(C.qm(q, np.r_[0, u]), q*np.array([1, -1, -1, -1]))[1:]
    b = rot(ci, F); g = lambda f, m: math.copysign(400*math.sqrt(min(1, abs(f)/m)), f)
    send(r[1]*K_RATE, r[0]*K_RATE, g(-b[2], 206), r[2]*K_RATE, g(b[0], 145), g(b[1], 145)); k += 1; el = max(el, math.degrees(np.linalg.norm(er)))
    if k % 60 == 0: print('%.1f n %.2f err %.2f %.2f %.2f att %.1f deg  rpy %.0f %.0f %.0f' % (t, n, *err, math.degrees(np.linalg.norm(er)), *np.degrees([a.roll, a.pitch, a.yaw])), flush=True)
mark(v, 'done'); send(0, 0, 0, 0, 0, 0); v.mode('ALT_HOLD'); sleep(v, 2); print('loops', k); s.finish()
