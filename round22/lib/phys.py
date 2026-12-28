"""Own physics for SITL over its JSON link, in lock step. Runs in its own process.
Phys(plant, inst, rate) -> plant is an object with .state (Body) and .step(pwm, dt, t, ev) called once per frame.
Frames: north east down, body forward right down (ArduPilot's)."""
import socket, struct, math, json, multiprocessing as mp, numpy as np
G = 9.80665

def qmul(a, b):
    w, x, y, z = a; W, X, Y, Z = b
    return (w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W)
def qrot(q, v):
    """body to earth"""
    w, x, y, z = q; a, b, c = v
    tx, ty, tz = 2*(y*c-z*b), 2*(z*a-x*c), 2*(x*b-y*a)
    return (a+w*tx+y*tz-z*ty, b+w*ty+z*tx-x*tz, c+w*tz+x*ty-y*tx)
def qinv(q, v): return qrot((q[0], -q[1], -q[2], -q[3]), v)
def qeul(r, p, y):
    cr, sr, cp, sp, cy, sy = math.cos(r/2), math.sin(r/2), math.cos(p/2), math.sin(p/2), math.cos(y/2), math.sin(y/2)
    return (cr*cp*cy+sr*sp*sy, sr*cp*cy-cr*sp*sy, cr*sp*cy+sr*cp*sy, cr*cp*sy-sr*sp*cy)
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])

class Body:
    """rigid body. f, m: force and moment in body frame without gravity"""
    def __init__(s, m, I, p=(0, 0, 0), yaw=0.0):
        s.m = m; s.I = I; s.p = list(p); s.v = [0.0]*3; s.q = qeul(0, 0, yaw); s.w = [0.0]*3; s.a = (0, 0, -G)
    def step(s, f, mo, dt, grav=True):
        I = s.I; w = s.w; s.a = (f[0]/s.m, f[1]/s.m, f[2]/s.m); e = qrot(s.q, s.a); g = G if grav else 0
        s.v[0] += e[0]*dt; s.v[1] += e[1]*dt; s.v[2] += (e[2]+g)*dt
        for i in range(3): s.p[i] += s.v[i]*dt
        h = cross(w, (I[0]*w[0], I[1]*w[1], I[2]*w[2]))
        for i in range(3): w[i] += (mo[i]-h[i])/I[i]*dt
        dq = qmul(s.q, (0, w[0]*dt/2, w[1]*dt/2, w[2]*dt/2)); q = [s.q[i]+dq[i] for i in range(4)]
        n = math.sqrt(sum(x*x for x in q)); s.q = tuple(x/n for x in q)

def _run(make, port, out, evq, stop, shm, kw):
    P = make(**kw); P.shm = shm; k = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); k.bind(('127.0.0.1', port)); k.settimeout(.5)
    t = 0.0; last = -1; rec = []; ev = {}
    while not stop.is_set():
        try: d, ad = k.recvfrom(256)
        except socket.timeout: continue
        n = 32 if len(d) >= 72 else 16; h = struct.unpack('<HHI%dH' % n, d[:8+2*n]); rate, fc, pwm = h[1], h[2], h[3:]
        if fc != last or last < 0:
            if last >= 0 and fc < last: t = 0.0; rec = []      # SITL restarted, start the clock again
            last = fc; dt = 1.0/max(rate, 50)
            while not evq.empty():
                a, b = evq.get(); ev[a] = b
            sub = P.sub if hasattr(P, 'sub') else 1
            for _ in range(sub): P.step(pwm, dt/sub, t, ev)
            t += dt; B = P.B
            rec.append((t, *B.p, *B.q, *B.v, *B.w, *pwm[:16], *(P.log() if hasattr(P, 'log') else ())))
        B = P.B; j = {'timestamp': t, 'imu': {'gyro': list(B.w), 'accel_body': list(B.a)}, 'position': list(B.p), 'quaternion': list(B.q), 'velocity': list(B.v)}
        if hasattr(P, 'extra'): j.update(P.extra())
        k.sendto(('\n'+json.dumps(j)+'\n').encode(), ad)
    np.save(out, np.array(rec, np.float64))
    if hasattr(P, 'fin'): P.fin(out)

class Phys:
    """ph = Phys(PlantClass, 'runs/x/phys.npy', inst=0, **plant_args); ph.set('name', value) reaches the plant's ev dict"""
    def __init__(s, make, out, inst=0, **kw):
        s.q = mp.Queue(); s.stop = mp.Event(); s.shm = mp.Array('d', getattr(make, 'SHM', 40)); s.port = 9002+10*inst
        s.p = mp.Process(target=_run, args=(make, s.port, str(out), s.q, s.stop, s.shm, kw), daemon=True); s.p.start()
    def set(s, k, v): s.q.put((k, v))
    def close(s): s.stop.set(); s.p.join(60)
