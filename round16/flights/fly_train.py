"""Stock ArduCopter 4.7.3 in LOITER, position from an optical flow camera and a rangefinder only, over the roof of a train. The camera and
rangefinder messages are computed here from the true motion minus the motion of the train, which is what a real camera over a moving roof sees.
Train: stands, pulls away at 0.8 m/s2 to 11 m/s. Then the pilot switches the EKF to GPS (source set 2)."""
import sys, os, threading, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
import random
H, ACC, VMAX = 3.0, float(os.environ.get('ACC', .8)), float(os.environ.get('VMAX', 11)); random.seed(4)
t0 = [None]
def train(t): 
    'speed of the train at time t after it starts'
    if t0[0] is None or t < t0[0]: return 0.
    x = min(1., (t-t0[0])/2.); u = t-t0[0]; return min(VMAX, ACC*(u-1.) if u > 2 else ACC*u*u/4)
last = [0., 0.]; V = type('x', (), {})
import mav
orig = [k for k in vars(mav).values() if isinstance(k, type) and 'pump' in vars(k)][0]; cls = orig; orig = cls.pump
def feed(v):
    c = v.c
    if time.time() - last[1] > 3: last[1] = time.time(); c.mav.command_long_send(c.target_system, c.target_component, 511, 0, 108, 20000, 0, 0, 0, 0, 0)
    m = c.messages.get('SIM_STATE')
    if m is None: return
    t = v.boot_s(); key = m._timestamp
    if key == last[0]: return
    last[0] = key
    cy, sy, cp, sp, cr, sr = math.cos(m.yaw), math.sin(m.yaw), math.cos(m.pitch), math.sin(m.pitch), math.cos(m.roll), math.sin(m.roll)
    vn, ve, vd = m.vn - train(t), m.ve, m.vd; hagl = max(.12, m.alt - 584 + .12); rng = hagl/max(.3, cp*cr)
    bx = cp*cy*vn + cp*sy*ve - sp*vd; by = (sr*sp*cy-cr*sy)*vn + (sr*sp*sy+cr*cy)*ve + sr*cp*vd
    n = lambda: random.gauss(0, .012)
    c.mav.optical_flow_send(int(t*1e6), 0, 0, 0, 0., 0., 200, hagl, -by/rng + m.xgyro + n(), bx/rng + m.ygyro + n())
    c.mav.distance_sensor_send(int(t*1000), 5, 2000, int(max(8, rng*100)), 0, 1, 25, 0)
def pump(v, t=0.0):
    e = time.time() + t
    while True:
        orig(v, .004); feed(v)
        if time.time() >= e: break
cls.pump = pump
cls.ready = lambda v, t=0: v.wait(lambda: v.boot_s() > 26, 60)
s, v = copter('train', dict(FLOW_TYPE=5, RNGFND1_TYPE=10, RNGFND1_MAX=20, RNGFND1_MIN=.2, RNGFND1_ORIENT=25, SURFTRAK_MODE=0, SIM_GPS1_ENABLE=1,
    EK3_SRC1_POSXY=0, EK3_SRC1_VELXY=5, EK3_SRC1_POSZ=1, EK3_SRC1_VELZ=0, EK3_SRC1_YAW=1, EK3_SRC2_POSXY=3, EK3_SRC2_VELXY=3, EK3_SRC2_POSZ=1, EK3_SRC2_VELZ=3, EK3_SRC2_YAW=1,
    LOG_DISARMED=1, SIM_WIND_SPD=0, FS_EKF_ACTION=0, EK3_IMU_MASK=1, EK3_ENABLE=1), inst=60, reboot=True)
c = v.c
try:
    sleep(v, 12); print([x for x in v.texts][-6:]); rc(v, ch1=1500, ch2=1500, ch3=1000, ch4=1500)
    assert v.mode('LOITER'); assert v.arm(90); mark(v, 'up'); rc(v, ch3=1720); v.wait(lambda: c.messages['SIM_STATE'].alt - 584 > H-.7, 30); rc(v, ch3=1500); sleep(v, 6)
    t0[0] = now(v); mark(v, 'train'); t1 = (VMAX/ACC) + 1 + 14; 
    for k in range(int(t1)): sleep(v, 1.0); x = c.messages['SIM_STATE']; e = v.ned(); print(k, f'true v {x.vn:.1f} train {train(now(v)):.1f}', 'ekf v', round(c.messages['LOCAL_POSITION_NED'].vx, 2), 'ekf n', round(e[0], 1), 'alt', round(x.alt-584, 1), flush=True)
    c.mav.command_long_send(c.target_system, c.target_component, 42007, 0, 2, 0, 0, 0, 0, 0, 0); mark(v, 'gps')
    for k in range(9): sleep(v, 1.0); x = c.messages['SIM_STATE']; e = v.ned(); print(k, f'true v {x.vn:.1f}', 'ekf v', round(c.messages['LOCAL_POSITION_NED'].vx, 2), 'ekf n', round(e[0], 1), 'alt', round(x.alt-584, 1), flush=True)
    mark(v, 'end'); json.dump(dict(t0=t0[0], acc=ACC, vmax=VMAX), open(sitl.R9/'data/train_meta.json', 'w'))
finally: print(v.texts[-12:]); s.finish()
