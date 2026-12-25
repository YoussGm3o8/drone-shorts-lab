"""A 4.5 kg helicopter with a real main rotor model: 1.56 m disk, 1500 rpm, blade element thrust and torque, inflow that follows descent
(Leishman's fit through the vortex ring state), rotor speed as a state, one-way clutch, engine governor, tail rotor that can fail.
Swashplate mix and flapping are the same as SITL's own helicopter, so the stock copter-heli.parm tune fits. Servo 1-3 swash, 4 tail, 8 engine."""
from phys import *
RHO = 1.2
def vi_steady(T, Vc, Vh, R):
    A = math.pi*R*R; vh = math.sqrt(max(abs(T), .5)/(2*RHO*A)); x = Vc/vh; m = Vh/vh; g = 1.0
    for _ in range(12): g += .5*(1/math.sqrt(m*m+g*g)-g)
    if x >= 0: a = -x/2+math.sqrt(x*x/4+1)
    elif x > -2: a = 1.15-1.125*x-1.372*x**2-1.718*x**3-.655*x**4
    else: a = -x/2-math.sqrt(x*x/4-1)
    return vh*a*g*(1 if T > 0 else -1)
class Heli:
    sub = 2
    M, I, R, OM0, CH = 4.54, (.13, .30, .20), .78, 1500*math.pi/30, .06
    IR, QMAX, HUB = .085, 9.0, .24
    SKID = [(.2, .15, .2), (.2, -.15, .2), (-.2, .15, .2), (-.2, -.15, .2)]
    PTS = [(-.95, 0, .02), (-.95, 0, .14), (.32, 0, .05), (0, 0, -.24)]+[(.78*math.cos(a), .78*math.sin(a), -.24) for a in (0, .785, 1.57, 2.356, 3.14, 3.93, 4.71, 5.5)]
    def __init__(s, wind=(0, 0)):
        s.B = Body(s.M, s.I, p=(0, 0, -.2)); s.om = 0.0; s.vi = 0.0; s.a = [0.0, 0.0]; s.sv = [.5]*4; s.wind = wind; s.qe = 0.0; s.T = 0.0; s.dead = False; s.vhit = 0.0; s.run = 0.0
    def step(s, pwm, dt, t, ev):
        B = s.B; w = B.w; k = min(1, dt/.02)
        for i in range(4): s.sv[i] += (((pwm[i]-1000)/1000.0 if pwm[i] else .5)-s.sv[i])*k
        a1, a2, a3, tl = s.sv; th = math.radians(50*(a1+a2+a3)/3-25); ob = s.om/s.OM0; V = max(s.om, 1)*s.R; A = math.pi*s.R**2; sig = 2*s.CH/(math.pi*s.R)
        va = qinv(B.q, (B.v[0]-s.wind[0], B.v[1]-s.wind[1], B.v[2])); Vc = -va[2]; Vh = math.hypot(va[0], va[1])
        gz = -B.p[2]+.24; ge = 1-min(.25, .0625*(s.R/max(gz, .2))**2)               # ground effect on the inflow
        lam = (Vc+s.vi*ge)/V; CT = max(-.16*sig, min(.16*sig, sig*5.7/2*(th/3-lam/2))); s.T = T = CT*RHO*A*V*V if s.om > 5 else 0.0
        s.vi += (vi_steady(T, Vc, Vh, s.R)-s.vi)*min(1, dt/.07); s.vi = max(-20, min(20, s.vi))
        cl = 6*CT/sig; cd = .0105+.008*cl*cl+.25*max(0, abs(cl)-.85)
        Q = RHO*A*V*V*s.R*(sig*cd/8*(1+3*(Vh/V)**2)+lam*CT)
        s.run = min(1, s.run+dt/9) if pwm[7] > 1400 else 0.0
        qe = max(0, min(s.QMAX, 2.8*(T/44.5 if T > 0 else 0)**1.2+.6*(s.OM0*s.run-s.om))) if s.run > 0 and not s.dead else 0.0
        s.qe += (qe-s.qe)*min(1, dt/.05); s.om = max(0, s.om+(s.qe-Q-.02)/s.IR*dt)
        # flapping, as in SITL's helicopter
        rc, pc = 1.283*(a1-a2)/7.2, 1.48*((a1+a2)/2-a3)/7.2; tf = 14.656*max(ob, .05); x, y = s.a
        s.a[0] += (-w[0]+tf*(-x+1.2963*y+1.7635*rc-.61171*pc))*dt; s.a[1] += (-w[1]+tf*(-y-1.3402*x+.52454*rc+1.9432*pc))*dt
        s.a = [max(-.25, min(.25, z)) for z in s.a]; o2 = ob*ob
        f = [-T*math.sin(s.a[1])-.125*s.M*va[0]*min(1, ob)-.02*abs(va[0])*va[0], T*math.sin(s.a[0])-.375*s.M*va[1]*min(1, ob)-.06*abs(va[1])*va[1], -T-.03*abs(va[2])*va[2]]
        m = [s.I[0]*3588.6*s.a[0]*o2, s.I[1]*617.5*s.a[1]*o2, -s.qe];
        if ev.get('tail', 1): N = (63.9*(2*tl-1)-2.96*w[2])*o2*s.I[2]; m[2] += N; f[1] += -N/.85
        vt = va[1]-.85*w[2]; Ft = -.5*RHO*(1.2*.018*abs(vt)*vt+3.0*.018*abs(va[0])*max(-4, min(4, vt))*.6); f[1] += Ft; m[2] += -.85*Ft-.0026*w[2]*abs(w[2])-.004*w[2]
        def add(r, F):
            f[0] += F[0]; f[1] += F[1]; f[2] += F[2]; c = cross(r, F); m[0] += c[0]; m[1] += c[1]; m[2] += c[2]
        for j, r in enumerate(s.SKID+s.PTS):
            if B.p[2] < -1.2: break
            e = qrot(B.q, r); d = B.p[2]+e[2]
            if d > 0:
                c = qrot(B.q, cross(w, r)); v = [B.v[i]+c[i] for i in range(3)]; s.vhit = max(s.vhit, v[2])
                if t > 8 and (v[2] > 3.6 or j >= 6) and not s.dead: s.dead = True; print('CRASH %.2f s, %.1f m/s, point %d, yaw rate %.0f' % (t, v[2], j, math.degrees(w[2])), flush=True)
                N = max(0, 3000*d+(150 if v[2] > 0 else 50)*v[2]); h = math.hypot(v[0], v[1]); mu = .5*N*min(1, h/.05)/max(h, 1e-6); add(r, qinv(B.q, (-mu*v[0], -mu*v[1], -N)))
        B.step(f, m, dt); s.shm[0] = s.om; s.shm[1] = -B.p[2]; s.shm[2] = B.v[2]; s.shm[3] = w[2]
    def log(s): return (s.om*30/math.pi, s.qe, s.T, s.vi, *s.a, float(s.dead))
