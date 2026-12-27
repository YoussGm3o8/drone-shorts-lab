"""Quarter scale jet hydroplane, 3 m, 100 kg, 160 kg of thrust. Full six axis motion: planing hull, air over the deck, three moving hydrofoils, rudder.
Servo 1 rudder, 3 jet, 5 front left foil, 6 front right foil, 7 rear foil (1500 = zero, 500 us = 8 deg). Numbers are mine, sized from the talk."""
import random; from phys import *
D = math.radians; RHO, RW = 1.2, 1000.0
class Jetboat:
    sub = 3
    def __init__(s, foils=1, gust=(1e9, 0, 1), cut=1e9, seed=1, a0=1.45, xac=.36):
        s.foils, s.gust, s.cut, s.a0, s.xac = foils, gust, cut, D(a0), xac; s.m = 100.0; s.B = Body(s.m, (11.0, 62.0, 68.0), p=(0, 0, -.10)); s.T = 0.0; s.d = [0.0]*4; R = random.Random(seed); s.R = R; s.h = 0.0; s.slam = 0; s.lift = 0; s.al = 0; s.lid = .3; s.nl = 0; s.kill = 0
        s.wv = [(R.uniform(.002, .0045), 2*math.pi/L, R.uniform(0, 6.28), R.uniform(-.7, .7), math.sqrt(G*2*math.pi/L)) for L in (1.7, 2.6, 4.1, 6.5, 9.7, 15)]
        # hull points: x forward, y right, z down, planing share. two sponsons in front, a flat stern, then the deck and the fins for when it is upside down
        s.H = [(.55, -.52, .17, 1), (.55, .52, .17, 1), (.95, -.50, .13, .4), (.95, .50, .13, .4), (-1.25, -.28, .165, .9), (-1.25, .28, .165, .9), (-.3, -.3, .12, .25), (-.3, .3, .12, .25), (1.55, 0, .02, .1), (1.2, 0, -.10, .1), (0, -.35, -.18, .1), (0, .35, -.18, .1), (-1.3, -.3, -.12, .1), (-1.3, .3, -.12, .1), (-1.35, 0, -.55, .05), (-.4, 0, -.42, .1)]
        s.F = [(.80, -.42, .40, .0011), (.80, .42, .40, .0011), (-1.18, 0, .42, .0017)]
    def eta(s, n, e, t): return sum(a*math.sin(k*(n*math.cos(b)+e*math.sin(b))-w*t+p) for a, k, p, b, w in s.wv)
    def step(s, pwm, dt, t, ev):
        B = s.B; q = B.q; w = B.w; u = [max(-1, min(1, (pwm[i]-1500)/500)) if pwm[i] else 0 for i in (0, 4, 5, 6)]
        for i in range(4): s.d[i] += max(-D(90)*dt, min(D(90)*dt, (u[i]*D(12 if i == 0 else 8)-s.d[i])*min(1, dt/.02)))
        thr = max(0, min(1, (pwm[2]-1100)/800)) if pwm[2] else 0; thr = 0 if B.p[0] > s.cut or s.kill or not ev.get('jet', 1) else thr; s.T += (1570*thr-s.T)*min(1, dt/(.35 if thr else .22)); F = [s.T, 0, 0]; M = [0, 0.0, 0]
        def add(x, y, z, fx, fy, fz): F[0] += fx; F[1] += fy; F[2] += fz; M[0] += y*fz-z*fy; M[1] += z*fx-x*fz; M[2] += x*fy-y*fx
        M[1] += -.16*s.T                                                    # (the kill switch stops the jet once the nose is 30 deg up) the jet sits 16 cm above the balance point and pushes the nose down
        vb = qinv(q, B.v); r = lambda x, y, z: (vb[0]+w[1]*z-w[2]*y, vb[1]+w[2]*x-w[0]*z, vb[2]+w[0]*y-w[1]*x)
        # air: a flat, wide body. the lift acts ahead of the balance point, that is what turns it over
        g0, gl, gw = s.gust; x = (B.p[0]-g0)/gl; up = gw*math.sin(math.pi*x) if 0 < x < 1 else 0; ab = qinv(q, (B.v[0], B.v[1], B.v[2]+up)); V2 = sum(c*c for c in ab); V = math.sqrt(V2)+1e-6
        al = math.atan2(ab[2], abs(ab[0])+1e-6)+s.a0 if ab[0] > 0 else math.atan2(ab[2], abs(ab[0])+1e-6); Q = .5*RHO*V2; S = 2.2; sa = math.sin(al); N = Q*S*2.0*sa; xc = s.xac*max(0, math.cos(al))*(1 if ab[0] > 0 else -1)
        add(xc, 0, 0, -Q*(.055+.0*abs(sa))*(1 if ab[0] > 0 else -1), -Q*.9*ab[1]/V, -N); M[1] += -Q*S*2.0*2.6*w[1]/(2*V)*1.4; M[0] += -Q*S*.35*w[0]/V-w[0]*2; M[2] += -Q*.55*1.7*w[2]/V*1.3-Q*.42*1.0*(-ab[1]/V)*1.1-w[2]*2; s.lift = N/G; s.al = al
        # hull on the water: floating at rest, planing at speed
        wet = 0; slam = 0; V0 = math.hypot(vb[0], vb[1])
        for (x, y, z, k) in s.H:
            e = qrot(q, (x, y, z)); d = B.p[2]+e[2]+s.eta(B.p[0]+e[0], B.p[1]+e[1], t)
            if d <= 0: continue
            wet += k; vp = r(x, y, z); ve = qrot(q, vp); d = min(d, .5); f = k*(1650*d*1.6+min(d, .05)*2.6*V0*V0*.85); c = k*(140+min(V0, 95)*2.6)*min(1, d/.012); f = max(0, f+c*ve[2]+(k*28*ve[2]**2 if ve[2] > 0 else 0)); slam = max(slam, f); fl = math.hypot(ve[0], ve[1])+1e-6; dr = min(.055*f+k*3.5*fl*min(1, d/.1)+k*1.5*min(d, .3)*fl*fl*(1 if abs(k) < .3 or z < 0 else .12), 2500); fb = qinv(q, (-dr*ve[0]/fl, -dr*ve[1]/fl-k*30*ve[1], -f)); add(x, y, z, *fb)
        s.slam = slam
        # rudder and the struts
        def blade(x, y, z, A, dl):
            e = qrot(q, (x, y, z)); d = B.p[2]+e[2]+s.eta(B.p[0]+e[0], B.p[1]+e[1], t); im = max(0, min(1, d/.18))
            if im <= 0: return 0
            vp = r(x, y, z); b = dl-math.atan2(vp[1], abs(vp[0])+.5); b = max(-.2, min(.2, b)); qq = .5*RW*vp[0]*abs(vp[0]); add(x, y, z, -abs(qq)*A*im*(.010+1.2*b*b), qq*A*im*3.0*b, 0); return im
        blade(-1.42, 0, .30 if s.foils else .26, .0030, s.d[0])
        s.im = 0
        if s.foils:
            for i, (x, y, z, A) in enumerate(s.F):
                blade(x, y, z-.09, .0009, 0); e = qrot(q, (x, y, z)); d = B.p[2]+e[2]+s.eta(B.p[0]+e[0], B.p[1]+e[1], t); im = max(0, min(1, d/.07))
                if im <= 0: continue
                vp = r(x, y, z); a = s.d[1+i]+math.atan2(vp[2], abs(vp[0])+.5); cl = max(-.45, min(.45, 4.2*a)); qq = .5*RW*vp[0]*abs(vp[0]); add(x, y, z, -abs(qq)*A*im*(.012+.09*cl*cl), 0, -qq*A*im*cl)
        else: blade(.55, -.52, .24, .0010, 0); blade(.55, .52, .24, .0010, 0)      # small skegs
        B.step(F, M, dt); s.nl += 1
        if not ev.get('jet', 1): B.p[0] = B.p[1] = B.v[0] = B.v[1] = 0.0; B.w[2] = 0.0       # tied to the jetty
        e = qrot(q, (1.3, 0, .05)); s.kill = s.kill or qrot(q, (1, 0, 0))[2] < -.5; cz = qrot(q, (0, 0, 1))[2]; s.h = -(B.p[2]+qrot(q, (.0, 0, .17))[2]+s.eta(B.p[0], B.p[1], t))
        if s.nl % 12 == 0: s.lid = max(.02, (-(B.p[2]+e[2])-s.eta(B.p[0]+e[0], B.p[1]+e[1], t))/max(cz, .1)+s.R.gauss(0, .004)) if cz > .3 else 9
        s.shm[0], s.shm[1], s.shm[2], s.shm[3] = B.p[0], B.v[0], B.p[2], t
    def extra(s): return {'rng_1': s.lid, 'rng_4': s.lid}      # 4.7.3's JSON link files distance sensor 4 when it sees 1, and drops 1 to 3
    def log(s): return (s.h, s.lift, math.degrees(s.al), s.T/G, *[math.degrees(x) for x in s.d], s.slam)      # 30 ->
