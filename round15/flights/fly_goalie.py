"""Goalkeeper robot: ArduRover on 4 mecanum wheels in Manual, a ball tracker moves the sticks. python flights/fly_goalie.py <tag>"""
import sys; sys.path.insert(0, 'lib'); from sim import *; from phys import Phys; from goalie import Goalie; import numpy as np, random, json
tag = sys.argv[1]; random.seed(4)
# speed km/h, where a straight ball would cross (m along the line), height there, curl (Magnus lift coefficient), tracker: 1 straight line, 2 with curl
SH = [(30, -.9, .35, 0, 1), (45, .95, .5, 0, 1), (60, -1.0, .4, 0, 1), (75, .95, .6, 0, 1), (90, -.85, .4, 0, 1), (65, -.6, .5, .4, 1), (65, -.6, .5, .4, 2), (65, .7, .5, -.4, 2), (90, .8, .45, 0, 2), (110, -1.1, .5, 0, 2), (130, 1.2, .5, 0, 2)]
X0 = 11.0
s = Sitl(tag, 'rover', 'JSON:127.0.0.1', ['rover.parm'], home=HOME, inst=int(sys.argv[2]) if len(sys.argv) > 2 else 0); ph = Phys(Goalie, s.rd / 'phys.npy', s.inst); v = s.launch()
P = dict(FRAME_CLASS=1, FRAME_TYPE=2, SERVO1_FUNCTION=33, SERVO2_FUNCTION=34, SERVO3_FUNCTION=35, SERVO4_FUNCTION=36, MOT_SLEWRATE=0, MOT_THR_MIN=0, MOT_VEC_ANGLEMAX=0, SIM_RATE_HZ=400, FS_THR_ENABLE=0, FS_GCS_ENABLE=0, FS_CRASH_CHECK=0, ARMING_SKIPCHK=-1, RC4_OPTION=0, RC4_DZ=0, RC1_DZ=0, RC3_DZ=0, SCHED_LOOP_RATE=200, RC_OVERRIDE_TIME=1, LOG_BITMASK=65535,
  **{f'SERVO{i}_{k}': x for i in range(1, 5) for k, x in (('MIN', 1000), ('MAX', 2000), ('TRIM', 1500))}, **{f'RC{i}_{k}': x for i in (1, 3, 4) for k, x in (('MIN', 1000), ('MAX', 2000), ('TRIM', 1500))})
setp_all(v, P); v = restart(s); setp_all(v, P); assert v.ready(200); assert v.mode('MANUAL'); assert v.arm(60)
c = v.c; k = ph.shm; clamp = lambda x, a=1: max(-a, min(a, x)); yaw = [0.0]; pos = [0.0, 0.0]; last = [0]
v.streams(50)
def stick(lat, thr, st): c.mav.rc_channels_override_send(c.target_system, c.target_component, int(1500+500*clamp(st)), 65535, int(1500+500*clamp(thr)), int(1500+500*clamp(lat)), 65535, 65535, 65535, 65535)
p0 = None; HIST = []; res = []
def pose():
    v.pump(0); x = v.ned(); return x[0], x[1]
def track(kind, H):
    """where will the ball cross the front of the keeper? H: (t, x, y) camera points"""
    H = H[-14:] if kind == 1 else H[-30:]; t = np.array([h[0] for h in H]); t = t-t[-1]; x = np.array([h[1] for h in H]); y = np.array([h[2] for h in H])
    if len(H) < 4: return None
    a, b = np.polyfit(t, x, 1);
    if a > -1: return None
    T = (.8-b)/a; n = 2 if kind == 2 and len(H) > 8 else 1; q = np.polyfit(t, y, n); return float(np.polyval(q, max(T, 0))), T
i = -1; tn = None; H = []; last_t = -1; tgt = 0; t0 = time.time(); home = None; phase = 'rest'; tr = open(s.rd / 'track.jsonl', 'w')
x0, y0 = pose(); tphase = now(v)
while True:
    n, e = pose(); T = now(v); y = e-y0; x = n-x0; at = v.get('ATTITUDE')
    yw = at.yaw if at else 0.0; yr = at.yawspeed if at else 0
    if phase == 'rest':
        tgt = 0
        if T-tphase > 2.6:
            i += 1
            if i >= len(SH): break
            kmh, ya, z, cl, kind = SH[i]; mark(v, f'shot {i+1} {kmh} {kind}'); ph.set('shot', (i+1, kmh/3.6, ya, z, cl, X0)); phase = 'shot'; tphase = T; H = []; last_t = -1
    else:
        if k[4] == 1 and k[5]-last_t > 1/90 and int(k[3]) == i+1:            # 90 frames a second camera, 1 cm noise
            last_t = k[5]; H.append((k[5], k[0]+random.gauss(0, .012), k[1]+random.gauss(0, .008))); g = track(kind, H)
            if g: tgt = clamp(g[0], 1.15); tr.write(json.dumps([i+1, k[5], T, k[0], k[1], k[2], g[0], g[1], y])+'\n')
        if T-tphase > 2.4: res.append((i+1, SH[i][0], 'GOAL' if k[4] == 3 else 'save' if k[4] == 2 else 'wide', round(k[6], 2))); print(res[-1], flush=True); phase = 'rest'; tphase = T
    er = tgt-y; vd = math.copysign(min(4.2, math.sqrt(2*4.5*abs(er))), er) if abs(er) > .04 else er*7
    stick(vd/4.2, clamp(-x*1.0, .3), clamp(-(yw*2.5+yr*.25), .5)); time.sleep(.004)
stick(0, 0, 0); v.disarm(); s.finish(); ph.close(); print(res)
