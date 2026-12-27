"""lib/heli.py with a small engine, a rotor that has to work for its living, and a stronger vortex ring: coming straight down at about the speed
of its own downwash the rotor swallows its own wake, so the air it pushes down comes round and in at the top again. Leishman's curve is the mean;
RING adds what helicopters show in the middle of it (extra inflow, shaking). Any speed sideways (more than about the downwash) washes it out."""
from phys import *; import heli, random
from heli import Heli, RHO
RING = .62
def ring(x, m): return math.exp(-((x+1.05)/.55)**2)*math.exp(-(m/.62)**2) if x < 0 else 0.0
base = heli.vi_steady
def vi_ring(T, Vc, Vh, R):
    vh = math.sqrt(max(abs(T), .5)/(2*RHO*math.pi*R*R)); k = ring(Vc/vh, Vh/vh); v = base(T, Vc, Vh, R)
    # sideways the rotor meets clean air: the mean curve through the ring state must not be used there, blend to momentum theory
    m = Vh/vh; x = Vc/vh
    if m > .25:
        g = 1.0
        for _ in range(16): g += .5*(1/math.sqrt(m*m+(x+g)**2+1e-6)-g)
        w = min(1, (m-.25)/.6); v = v*(1-w)+vh*g*w*(1 if T > 0 else -1)
    return v*(1+RING*k)
heli.vi_steady = vi_ring
class Settle(Heli):
    QMAX = 3.45; M = 5.2; I = (.15, .34, .23)
    def __init__(s, **k): Heli.__init__(s, **k); s.k = 0.0; s.n = [0.0]*3; s.R_ = random.Random(4); s.x = 0.0
    def step(s, pwm, dt, t, ev):
        B = s.B; va = qinv(B.q, B.v); vh = math.sqrt(s.M*G/(2*RHO*math.pi*s.R**2)); s.x = -va[2]/vh; s.k = ring(s.x, math.hypot(va[0], va[1])/vh) if -B.p[2] > 1 else 0
        for i in range(3): s.n[i] += (-s.n[i]*5+s.R_.gauss(0, 1)*(14/dt**.5)**1*.35)*dt
        k = s.k*1.0; B.w[0] += s.n[0]*k*dt*2.2; B.w[1] += s.n[1]*k*dt*1.4; B.v[2] += s.n[2]*k*dt*1.0
        Heli.step(s, pwm, dt, t, ev); s.shm[4] = s.k; s.shm[5] = s.vi; s.shm[6] = s.T; s.shm[7] = s.qe
    def log(s): return Heli.log(s)+(s.k, s.x)
if __name__ == '__main__':       # free fall test on a rail: straight down, stick at -v0, then full collective
    import sys
    class S: pass
    for side in (0, 1):
        h = Settle(); h.shm = [0]*24; h.B.p[2] = -80; h.om = h.OM0; h.run = 1; h.vi = 3.3; I = 0; col = .55; dt = 1/800; out = []; ax = 0
        for i in range(int(16/dt)):
            t = i*dt; vz = h.B.v[2]; tgt = 0 if t < 2 else 4.0 if t < 7 else -2.5; e = vz-tgt; I = max(-.3, min(.3, I+e*dt*.05)); col = max(.42, min(.98, .55+.05*e+I))
            pw = [1000+1000*col]*3+[1500]*5; pw[7] = 2000; h.B.q = (1, 0, 0, 0); h.B.w = [0, 0, 0]
            if side and t > 7.5: ax += (6-ax)*dt/1.0; h.B.v[1] = ax
            else: h.B.v[1] = 0
            h.B.v[0] = 0; Heli.dead = False; h.step(pw, dt, 1, {'tail': 0}); h.dead = False
            if i % 400 == 0: out.append('%4.1f z%5.1f vz%5.2f col%.2f rpm%5.0f q%.2f vi%.2f k%.2f' % (t, -h.B.p[2], h.B.v[2], col, h.om*30/math.pi, h.qe, h.vi, h.k))
        print('side', side); print('\n'.join(out))
