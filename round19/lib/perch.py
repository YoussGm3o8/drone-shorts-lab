"""A 1.1 kg foam plane that can park on a wall. Servo 1 aileron, 2 elevator (more = nose up), 3 throttle, 4 rudder.
Aerodynamics for every angle of attack (thin wing up to the stall, flat plate after it), the tail also sits in the prop wash. Four sprung feet with small hooks under the belly."""
from phys import *
W, TOP = 0.0, 11.0                                   # the wall is at north = 0, its top edge (roof) is 11 m up
FEET = [(.17, .09, .14), (.17, -.09, .14), (-.17, .09, .14), (-.17, -.09, .14)]
HARD = [(.47, 0, 0), (.02, .5, .02), (.02, -.5, .02), (-.50, 0, .0), (-.45, .17, 0), (-.45, -.17, 0), (-.45, 0, -.14), (.1, 0, -.08)]
class Perch:
    sub = 3; M, I = 1.1, (.020, .038, .052); S, B_, C = .23, 1.0, .23; TM = 21.0
    def __init__(s, start=-180.0, alt=6.0, **k):
        s.B = Body(s.M, s.I, p=(start, 0, -alt), yaw=0); s.d = [0.0]*3; s.th = 0.0; s.go = 0; s.anc = [None]*4; s.hit = 0.0; s.vn = 0.0; s.broke = 0; s.V = 0.0; s.al = 0.0
    @staticmethod
    def coef(a):
        """lift and drag of the wing at angle of attack a (rad)"""
        k = 1/(1+math.exp((abs(a)-math.radians(15))/math.radians(1.6))) if abs(a) < 2 else 0; cl = k*4.6*a+(1-k)*1.05*math.sin(2*a); cd = k*(.030+.06*(4.6*a)**2*.55)+(1-k)*(.05+2.0*math.sin(a)**2); return cl, cd
    def step(s, pwm, dt, t, ev):
        B = s.B; q = B.q
        for i, k in enumerate((0, 1, 3)): s.d[i] += ((max(-1, min(1, (pwm[k]-1500)/500)) if pwm[k] else 0)-s.d[i])*min(1, dt/.035)
        s.th += (max(0, min(1, (pwm[2]-1000)/1000 if pwm[2] else 0))-s.th)*min(1, dt/.06); da, de, dr = s.d
        if not s.go:
            B.v = [0.0]*3; B.w = [0.0]*3; B.a = (0, 0, -G); s.put(t)
            if ev.get('go'):                                                       # a slow catapult: 11.5 m/s after 2.3 s
                s.tg = getattr(s, 'tg', t); u = 5*(t-s.tg); B.v = [u, 0, 0]; B.p[0] += u*dt; B.a = (5, 0, -G)
                if u >= 11.5: s.go = 1
            return
        if s.broke: s.th = 0.0; s.anc = [None]*4                              # propeller, nose and hooks are gone
        w = B.w; u, v, ww = qinv(q, B.v); V = s.V = math.sqrt(u*u+v*v+ww*ww); a = s.al = math.atan2(ww, u) if V > .2 else 0; T = s.TM*s.th*max(0, 1-max(0, u)/26); vw = math.sqrt(max(0, u)**2+T/(.5*1.2*.053)) if T > 0 else abs(u)   # wash behind the prop
        Q = .6*V*V; cl, cd = s.coef(a); L, D = Q*s.S*cl, Q*s.S*cd; ca, sa = math.cos(a), math.sin(a); f = [T+L*sa-D*ca, -Q*.09*(v/max(V, 1))*1.6-.0*v, -L*ca-D*sa]
        # tail: pitch, yaw. its own angle of attack in the mix of free stream and wash
        lt = .46; uw = max(u, 0)*.45+vw*.55; wt = ww+lt*w[1]; at = math.atan2(wt, max(uw, .3)); Qt = .6*(uw*uw+wt*wt); clt = max(-1.3, min(1.3, 2.6*at-2.6*de)); Lt = Qt*.052*clt; f[2] -= Lt; m = [0, -lt*Lt, 0]
        vt = v-lt*w[2]; bt = math.atan2(vt, max(uw, .3)); Qv = .6*(uw*uw+vt*vt); Yt = -Qv*.030*max(-1, min(1, 3.0*bt+1.4*dr)); f[1] += Yt; m[2] += -lt*Yt
        m[1] += -Q*s.S*s.C*(.16*math.sin(a))+Q*s.S*s.C*.028                     # centre of mass ahead of the wing's centre, trimmed for cruise
        Qa = .6*(.45*vw*vw+.55*max(u, 0)**2); m[0] += Qa*s.S*s.B_*(.105*da)-.6*max(V, 3)*s.S*.5*.42*w[0]*.5-Q*s.S*s.B_*.05*math.atan2(v, max(abs(u), 1)); m[1] -= .020*w[1]+.05*w[1]*abs(w[1])*.4; m[2] -= .018*w[2]
        def at_(r, F):
            c = cross(r, F); m[0] += c[0]; m[1] += c[1]; m[2] += c[2]; f[0] += F[0]; f[1] += F[1]; f[2] += F[2]
        s.hit = max(0, s.hit-dt*400); up = qrot(q, (1, 0, 0))[2]*-1
        for i, r in enumerate(FEET+HARD):
            e = qrot(q, r); n, z = B.p[0]+e[0], -(B.p[2]+e[2]); cv = qrot(q, cross(w, r)); vel = [B.v[j]+cv[j] for j in range(3)]; F = [0, 0, 0]
            if n > W and z < TOP and n < W+.6:
                dpt = n-W; s.vn = max(s.vn, vel[0]); foot = i < 4
                if foot:
                    if s.anc[i] is None and not s.broke and vel[0] > .25 and vel[0] < 4.2 and up > .80 and abs(vel[2]) < 3.0: s.anc[i] = (W+.012, B.p[1]+e[1], B.p[2]+e[2])
                    F[0] = -max(0, 340*dpt+24*vel[0]); 
                    if s.anc[i] is None: F[1] = -.25*abs(F[0])*max(-1, min(1, vel[1]/.1)); F[2] = -.25*abs(F[0])*max(-1, min(1, vel[2]/.1))
                else: F[0] = -max(0, 2600*dpt+(18 if vel[0] > 0 else 5)*vel[0]); F[1] = -.35*abs(F[0])*max(-1, min(1, vel[1]/.1)); F[2] = -.35*abs(F[0])*max(-1, min(1, vel[2]/.1)); s.hit = max(s.hit, abs(F[0]))
                if not foot and vel[0] > 3.5: s.broke = 1
            if i < 4 and s.anc[i]:
                A = s.anc[i]; pos = (n, B.p[1]+e[1], B.p[2]+e[2]); g = [-(300*(pos[j]-A[j])+9*vel[j]) for j in range(3)]; g[0] = max(0, g[0]) if n <= W else 0; pull = g[0]
                if s.th > .75 or math.hypot(g[1], g[2]) > 22 or pull > 14: s.anc[i] = None
                else: F = [F[j]+g[j] for j in range(3)]
            if z < .02: F[2] -= max(0, 1500*(.02-z)+14*vel[2]); k = .5*abs(F[2])/max(.1, math.hypot(vel[0], vel[1])); F[0] -= k*vel[0]; F[1] -= k*vel[1]; s.hit = max(s.hit, abs(F[2]))
            if n > W and z < TOP+.02 and z > TOP-.4 and n > W+.6-1e-9: F[2] -= max(0, 1500*(TOP+.02-z)+14*vel[2])
            if F[0] or F[1] or F[2]: at_(r, qinv(q, F))
        B.step(f, m, dt); s.put(t)
    def put(s, t):
        B = s.B; g = qinv(B.q, (0, 0, 1)); s.pit = math.atan2(-g[0], g[2]); s.shm[0:8] = [B.p[0], B.p[1], -B.p[2], math.degrees(s.pit), sum(a is not None for a in s.anc), s.vn, s.V, s.broke]
    def extra(s):
        B = s.B; x = qrot(B.q, (1, 0, 0)); d = (W-B.p[0]-.45*x[0])/x[0] if x[0] > .3 else 99; d = d if 0 < d < 40 else 99
        w, a, b, c = B.q; att = [math.atan2(2*(w*a+b*c), 1-2*(a*a+b*b)), math.asin(max(-1, min(1, 2*(w*b-c*a)))), math.atan2(2*(w*c+a*b), 1-2*(b*b+c*c))]
        return {'attitude': att, 'rng_1': d, 'airspeed': max(0, qinv(B.q, B.v)[0])}
    def log(s): return (*s.d, s.th, s.pit, s.al, s.V, float(sum(a is not None for a in s.anc)), s.hit, float(s.broke), *[(-9 if a is None else a[2]) for a in s.anc])
if __name__ == '__main__':
    import sys
    def fly(trig, thf=.3, pr=0, alt=6):
        b = Perch(-40, alt); b.shm = [0]*24; b.go = 1; b.B.v = [11, 0, 0]; st = 0; pw = [1500]*8; pw[2] = 1330; out = []; t1 = None; ix = 0; mz = 0
        for i in range(400*14):
            t = i/400; B = b.B; g = qinv(B.q, (0, 0, 1)); th = math.atan2(-g[0], g[2]); wq = B.w[1]; nb = qinv(B.q, (1, 0, 0)); d = -B.p[0]-.45
            if st == 0:
                h = -B.p[2]; vz = -B.v[2]; tgt = math.radians(max(-15, min(20, 4*(alt-h)-3*vz+3))); u = 2.5*(tgt-th)-.35*wq; thr = .22+.08*(11-b.V)
                if d < trig: st = 1; v0 = b.V
            if st == 1:
                u = 2.2*(math.radians(92)-th)-.32*wq; thr = thf if math.degrees(th) > 55 else .0
                if b.shm[4] >= 3: st = 2; t1 = t
            if st == 2:
                u = 0; thr = 0
                if t-t1 > 3: st = 3
            if st == 3:
                u = 2.2*(math.radians(93)-th)-.35*wq; thr = 1
                if -B.p[2] > TOP+1.2: st = 4
            if st == 4: h = -B.p[2]; tgt = math.radians(8); ix = min(1, ix+1/400/.8); u = 2.2*(math.radians(93)*(1-ix)+tgt*ix-th)-.4*wq; thr = .8
            pw[1] = 1500+500*max(-1, min(1, u)); pw[2] = 1000+1000*max(0, min(1, thr)); pw[0] = 1500+500*max(-1, min(1, -.8*nb[1]*(-1)*-1-.1*B.w[0])); pw[3] = 1500+500*max(-1, min(1, -.8*g[1]-.1*B.w[2]))
            for _ in range(3): b.step(pw, 1/1200, t, {})
            if pr and i % 40 == 0 and B.p[0] > -14: out.append('%.1f s%d n%.1f z%.1f v%.1f,%.1f th%.0f al%.0f ft%d' % (t, st, B.p[0], -B.p[2], B.v[0], -B.v[2], math.degrees(th), math.degrees(b.al), b.shm[4]))
            if -B.p[2] < .3 or t > 12 or (B.p[0] < -6 and st == 1 and t > 5): break
        print(trig, thf, 'v0 %.1f' % v0, 'state', st, 'broke', b.broke, 'vn %.1f' % b.vn, 'z %.1f' % -B.p[2], 'n %.1f' % B.p[0])
        if pr: print(' | '.join(out[:24]))
    if len(sys.argv) > 1: fly(float(sys.argv[1]), float(sys.argv[2]), 1)
    else:
        
        for tr in (3, 5, 7, 8, 9, 10, 12, 14, 17): [fly(tr, x) for x in (.25, .45)]
