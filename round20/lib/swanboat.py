"""Round show boat with four thrusters in an X, planar. 12 of them share one pool: every boat is its own physics process with its own ArduRover, they keep
step through a shared file and really bump into each other and into the pool walls."""
from phys import *
import time
N = 12; R = .42                        # radius over the rubber bumper, m
WALL = (10.4, 6.2)                     # half length north, half width east
F = '/dev/shm/ballet_%s.bin'
def table(name, new=False):
    import os
    if new: np.zeros((N, 6)).tofile(F % name)
    return np.memmap(F % name, np.float64, 'r+', shape=(N, 6))
class Swan:
    M, IZ, TH, ARM = 30.0, 2.4, 35.0, .30          # kg with the water it drags along, kg m2, N per thruster, m
    X = ((1, -1, -1), (1, -1, 1), (1, 1, -1), (1, 1, 1))   # throttle, steering, lateral share: ArduRover's OMNIX
    def __init__(s, i=0, pool='a', start=(0, 0, 0)):
        s.i = i; s.B = Body(s.M, (3, 3, s.IZ), p=(start[0], start[1], 0), yaw=start[2]); s.n = [0.0]*4; s.T = table(pool); s.t0 = None; s.tr = 0; s.hit = 0; s.oth = None
    def step(s, pwm, dt, t, ev):
        B = s.B; T = s.T
        if ev.get('sync') and s.t0 is None: s.t0 = t; s.tr = 1e-6
        if s.t0 is not None:
            s.tr = t-s.t0+1e-6; k = 0
            while not ev.get('free') and T[:, 0].min() < s.tr-.02 and k < 4000: time.sleep(.0005); k += 1
        T[s.i] = (s.tr, B.p[0], B.p[1], B.v[0], B.v[1], B.w[2])
        yaw = math.atan2(2*(B.q[0]*B.q[3]+B.q[1]*B.q[2]), 1-2*(B.q[2]**2+B.q[3]**2)); c, sn = math.cos(yaw), math.sin(yaw); X = Y = Q = 0.
        for j, (a, b, l) in enumerate(s.X):
            u = max(-1, min(1, (pwm[j]-1500)/400)) if pwm[j] else 0; s.n[j] += (u-s.n[j])*min(1, dt/.10); f = s.TH*s.n[j]*abs(s.n[j])**.3*.7071; X += f*a; Y += f*l; Q += f*1.414*b*s.ARM
        fx, fy = c*X-sn*Y, sn*X+c*Y; v = math.hypot(B.v[0], B.v[1]); d = 26*v+9; fx -= d*B.v[0]; fy -= d*B.v[1]; r = B.w[2]; Q -= 1.6*r*abs(r)+1.6*r; s.hit = max(0, s.hit-dt*300)
        def bump(nx, ny, d, vx, vy):
            nonlocal fx, fy, Q
            vn = vx*nx+vy*ny; P = max(0, 9000*d-260*vn); s.hit = max(s.hit, P); vt = -vx*ny+vy*nx-r*R*1; Ff = -.25*P*max(-1, min(1, vt/.05)); fx += P*nx-Ff*ny; fy += P*ny+Ff*nx; Q += -R*Ff
        for j in range(N):
            if j == s.i or T[j, 0] <= 0: continue
            dx, dy = B.p[0]-T[j, 1], B.p[1]-T[j, 2]; g = math.hypot(dx, dy)
            if 1e-3 < g < 2*R: bump(dx/g, dy/g, 2*R-g, B.v[0]-T[j, 3], B.v[1]-T[j, 4])
        for ax, w in enumerate(WALL):
            for sg in (-1, 1):
                d = sg*B.p[ax]+R-w
                if d > 0: bump(*((-sg, 0) if ax == 0 else (0, -sg)), d, B.v[0], B.v[1])
        axx, ay = fx/s.M, fy/s.M; B.v[0] += axx*dt; B.v[1] += ay*dt; B.v[2] = 0; B.w[2] += Q/s.IZ*dt; B.p[0] += B.v[0]*dt; B.p[1] += B.v[1]*dt; yaw += B.w[2]*dt
        B.q = qeul(0, 0, yaw); B.a = qinv(B.q, (axx, ay, -G)); B.w[0] = B.w[1] = 0.; s.shm[0], s.shm[1], s.shm[2], s.shm[3] = B.p[0], B.p[1], yaw, s.tr
    def log(s): return (s.tr, s.hit, *s.n)
