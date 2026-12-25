"""A 2.2 m belly flop rocket with one electric jet on a gimbal and four folding flaps.
Copter body frame: z points at the tail, x at the belly. Servo 1-4 steer the jet (ArduCopter's Single frame), 5 is the jet, 9-12 the flaps
(right front, left front, right rear, left rear; 1000 = 10 deg open side, 2000 = 90 deg folded back)."""
from phys import *
RHO = 1.2
class Rocket:
    sub = 1
    M, L, R, CG = 12.0, 2.2, .14, .15         # mass, length, radius, how far the middle of the body is ahead of the CG
    TMAX, GIMB = 230.0, math.radians(16)
    ZF, ZA, AF = -.88, .78, .20                # front and rear flap positions, front flap area
    FN = math.radians(55)
    LEG = [(math.cos(a)*.42, math.sin(a)*.42, 1.02) for a in (math.pi/4, 3*math.pi/4, 5*math.pi/4, 7*math.pi/4)]
    PTS = [(.14, 0, -1.0), (-.14, 0, -1.0), (0, .14, -1.0), (0, -.14, -1.0), (0, 0, -1.25), (.14, 0, 0), (-.14, 0, 0), (0, .14, 0), (0, -.14, 0), (.14, 0, .9), (-.14, 0, .9), (0, .14, .9), (0, -.14, .9)]
    def __init__(s, wind=(0, 0)):
        s.B = Body(s.M, (4.8, 4.8, .35), p=(0, 0, -1.02)); s.T = 0.0; s.sv = [0.0]*4; s.fl = [s.FN]*4; s.wind = wind; s.hit = 0.0; s.vhit = 0.0; s.dead = False
        body = 1.1*2*s.R*s.L*(-s.CG); c = math.cos(s.FN)**3*1.2        # rear flaps sized so that the nominal belly fall is balanced
        s.AA = -(body+2*s.AF*c*s.ZF)/(2*c*s.ZA); print('rear flap area', s.AA, flush=True)
    def step(s, pwm, dt, t, ev):
        B = s.B; k = min(1, dt/.03)
        a = [max(-1, min(1, (pwm[i]-1500)/500.0)) if pwm[i] else 0 for i in range(4)]
        for i in range(4): s.sv[i] += (a[i]-s.sv[i])*k
        cmd = max(0, min(1, (pwm[4]-1155)/845.0)) if pwm[4] and not s.dead else 0
        s.T += (cmd-s.T)*min(1, dt/.12); T = s.T*s.TMAX
        for i in range(4):
            tgt = math.radians(10+80*max(0, min(1, (pwm[8+i]-1000)/1000.0))) if pwm[8+i] else s.FN
            s.fl[i] += max(-7*dt, min(7*dt, tgt-s.fl[i]))
        roll, pit, yaw = (s.sv[0]-s.sv[2])/2, (s.sv[1]-s.sv[3])/2, -sum(s.sv)/4
        arm = .9; gx, gy = s.GIMB*pit, -s.GIMB*roll           # jet deflection: side force at the tail. +pitch needs +x force at z=+arm
        f = [T*math.sin(gx), T*math.sin(gy), -T*math.cos(gx)*math.cos(gy)]; m = [-arm*f[1], arm*f[0], 4.5*yaw*s.T/.5]
        va = qinv(B.q, (B.v[0]-s.wind[0], B.v[1]-s.wind[1], B.v[2])); w = B.w
        def add(r, F):
            f[0] += F[0]; f[1] += F[1]; f[2] += F[2]; c = cross(r, F); m[0] += c[0]; m[1] += c[1]; m[2] += c[2]
        n = 8; dz = s.L/n
        for i in range(n):
            z = -s.L/2-s.CG+(i+.5)*dz; vx, vy = va[0]+w[1]*z, va[1]-w[0]*z; q = -.5*RHO*1.1*2*s.R*dz*math.hypot(vx, vy); add((0, 0, z), (q*vx, q*vy, 0))
        f[2] -= .5*RHO*.05*abs(va[2])*va[2]
        for i, (y, z, A) in enumerate(((.32, s.ZF, s.AF), (-.32, s.ZF, s.AF), (.32, s.ZA, s.AA), (-.32, s.ZA, s.AA))):
            r = (0, y, z); c = cross(w, r); u = (va[0]+c[0], va[1]+c[1]); ph = s.fl[i]; nx, ny = math.cos(ph), math.copysign(math.sin(ph), y)
            vn = u[0]*nx+u[1]*ny; F = -.5*RHO*1.2*A*abs(vn)*vn; add(r, (F*nx, F*ny, 0))
        m[2] -= .25*w[2]
        # ground
        for j, r in enumerate(s.LEG+s.PTS):
            e = qrot(B.q, r); d = B.p[2]+e[2]
            if d > 0:
                c = qrot(B.q, cross(w, r)); v = [B.v[i]+c[i] for i in range(3)]
                if s.hit == 0: s.hit = t; s.vhit = v[2]
                if t > 8 and (v[2] > 4 or (j >= 4 and v[2] > 1.5)) and not s.dead: s.dead = True; print('CRASH %.2f s, %.1f m/s, point %d' % (t, v[2], j), flush=True)
                N = max(0, 5000*d+(260 if v[2] > 0 else 90)*v[2]); h = math.hypot(v[0], v[1]); mu = .8*N*min(1, h/.05)/max(h, 1e-6); F = qinv(B.q, (-mu*v[0], -mu*v[1], -N)); add(r, F)
        B.step(f, m, dt)
    def log(s): return (s.T, *s.fl, *s.sv, float(s.dead))
