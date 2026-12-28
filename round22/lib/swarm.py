"""Many ArduCopters in one physics world. Every one is its own SITL in lock step over the JSON link, and they can hit each other.
Each drone is five balls (middle and four rotors). A rotor that is touched while it spins loses its blades. Rotors blow air down onto whoever is below.
NED, body forward right down."""
import socket, struct, math, json, select, multiprocessing as mp, numpy as np, numba as nb
G = 9.80665
S = nb.njit(cache=True, fastmath=True)
AR = .25*math.sqrt(.5); ARM = np.array([(AR, AR, 1.), (-AR, -AR, 1.), (AR, -AR, -1.), (-AR, AR, -1.)])       # ArduPilot's quad X order, last is the spin
SPH = np.array([(0, 0, .0, .085)]+[(a[0], a[1], -.03, .10) for a in ARM]); FT = np.array([(x, y, .14) for x in (.14, -.14) for y in (.14, -.14)]+[(a[0], a[1], -.05) for a in ARM])
M_, IX, IZ, D_, TAU = 1.5, .016, .028, .254, .045; KT = .11*1.225*D_**4; KQ = KT*D_*.055
@S
def rot(q, a, b, c):
    w, x, y, z = q; tx, ty, tz = 2*(y*c-z*b), 2*(z*a-x*c), 2*(x*b-y*a); return a+w*tx+y*tz-z*ty, b+w*ty+z*tx-x*tz, c+w*tz+x*ty-y*tx
@S
def irot(q, a, b, c):
    w, x, y, z = q[0], -q[1], -q[2], -q[3]; tx, ty, tz = 2*(y*c-z*b), 2*(z*a-x*c), 2*(x*b-y*a); return a+w*tx+y*tz-z*ty, b+w*ty+z*tx-x*tz, c+w*tz+x*ty-y*tx
@S
def step(P, V, Q, W, A, R, dead, pwm, OU, touch, imp, dt, tw, coll, nsub, wash, EV, ne):
    n = P.shape[0]; rmax = math.sqrt(tw*M_*G/4/KT); F = np.zeros((n, 3)); MO = np.zeros((n, 3)); Tn = np.zeros(n); air = np.zeros((n, 3)); C = np.zeros((n, 5, 3)); CV = np.zeros((n, 5, 3))
    for _ in range(nsub):
        F[:] = 0; MO[:] = 0; air[:] = 0
        for i in range(n):
            Tn[i] = 0
            for k in range(4): Tn[i] += KT*R[i, k]**2 if not dead[i, k] else 0.
        if wash:
            for j in range(n):
                w2 = 0.
                for i in range(n):
                    z = P[j, 2]-P[i, 2]
                    if i == j or z < .08 or Tn[i] < 1: continue
                    b = .25+.11*z; r2 = (P[j, 0]-P[i, 0])**2+(P[j, 1]-P[i, 1])**2
                    if r2 < 9*b*b: w2 += min(80., 2*Tn[i]/(1.225*math.pi*b*b))*math.exp(-r2/(b*b))*min(1., z/.3)
                air[j, 2] = wash*math.sqrt(w2)
        for i in range(n):
            q = Q[i]; vb = irot(q, V[i, 0]-air[i, 0], V[i, 1]-air[i, 1], V[i, 2]-air[i, 2]); sp = math.sqrt(vb[0]**2+vb[1]**2+vb[2]**2); f0 = 0.; f1 = 0.; f2 = 0.; m0 = 0.; m1 = 0.; m2 = 0.
            for k in range(4):
                a = (pwm[i, k]-1000)/1000; u = min(1., max(0., (a-.1)/.85)); th = .35*u+.65*u*u; tg = rmax*math.sqrt(th) if a > .02 else 0.
                if a > .02: tg = max(tg, .12*rmax)
                if dead[i, k]: tg *= 1.15
                R[i, k] += (tg-R[i, k])*min(1., dt/TAU); r = R[i, k]
                if dead[i, k]: continue
                x, y, c = ARM[k, 0], ARM[k, 1], ARM[k, 2]; vc = -(vb[2])-(W[i, 0]*y-W[i, 1]*x)   # air coming down through the disc (up is minus)
                T = KT*r*r*min(1.4, max(-.3, 1-vc/(.16*r+1.))); f2 -= T; m0 -= y*T; m1 += x*T; m2 += c*KQ*r*r
            f0 -= (.12+.035*sp)*vb[0]; f1 -= (.12+.035*sp)*vb[1]; f2 -= 1.3*(.12+.035*sp)*vb[2]
            s = air[i, 2]
            for k in range(6): OU[i, k] += -OU[i, k]*dt/.12+math.sqrt(2*dt/.12)*np.random.normal()
            f0 += .10*s*OU[i, 0]; f1 += .10*s*OU[i, 1]; f2 += .12*s*OU[i, 2]; m0 += .006*s*OU[i, 3]; m1 += .006*s*OU[i, 4]; m2 += .002*s*OU[i, 5]
            ws = math.sqrt(W[i, 0]**2+W[i, 1]**2+W[i, 2]**2)
            for k, m in ((0, m0), (1, m1), (2, m2)): MO[i, k] = m-(.004+.002*ws)*W[i, k]
            F[i, 0], F[i, 1], F[i, 2] = f0, f1, f2
            for k in range(8):                             # ground
                a, b, c = FT[k]; w = rot(q, a, b, c); pen = P[i, 2]+w[2]
                if pen > 0:
                    u0, u1, u2 = W[i, 1]*c-W[i, 2]*b, W[i, 2]*a-W[i, 0]*c, W[i, 0]*b-W[i, 1]*a; vw = rot(q, u0, u1, u2); v0, v1, v2 = V[i, 0]+vw[0], V[i, 1]+vw[1], V[i, 2]+vw[2]
                    N = max(0., 740*pen*3+22*v2); h = math.sqrt(v0*v0+v1*v1)+1e-6; g = min(.6*N, 40*M_*h)/h; e = irot(q, -g*v0, -g*v1, -N)
                    F[i, 0] += e[0]; F[i, 1] += e[1]; F[i, 2] += e[2]; MO[i, 0] += b*e[2]-c*e[1]; MO[i, 1] += c*e[0]-a*e[2]; MO[i, 2] += a*e[1]-b*e[0]
                    if k > 3 and R[i, k-4] > 10: dead[i, k-4] = 1
            for k in range(5):
                a, b, c = SPH[k, 0], SPH[k, 1], SPH[k, 2]; w = rot(q, a, b, c); u = rot(q, W[i, 1]*c-W[i, 2]*b, W[i, 2]*a-W[i, 0]*c, W[i, 0]*b-W[i, 1]*a)
                for m in range(3): C[i, k, m] = P[i, m]+w[m]; CV[i, k, m] = V[i, m]+u[m]
        if coll:
            for i in range(n):
                for j in range(i+1, n):
                    d2 = (P[i, 0]-P[j, 0])**2+(P[i, 1]-P[j, 1])**2+(P[i, 2]-P[j, 2])**2
                    if d2 > .75*.75: continue
                    for a in range(5):
                        for b in range(5):
                            x, y, z = C[j, b, 0]-C[i, a, 0], C[j, b, 1]-C[i, a, 1], C[j, b, 2]-C[i, a, 2]; L = math.sqrt(x*x+y*y+z*z)+1e-9; pen = SPH[a, 3]+SPH[b, 3]-L
                            if pen <= 0: continue
                            x /= L; y /= L; z /= L; r0, r1, r2 = CV[j, b, 0]-CV[i, a, 0], CV[j, b, 1]-CV[i, a, 1], CV[j, b, 2]-CV[i, a, 2]; vn = r0*x+r1*y+r2*z
                            N = min(900., max(0., 5000*pen-(16 if vn < 0 else 6)*vn)); t0, t1, t2 = r0-vn*x, r1-vn*y, r2-vn*z; h = math.sqrt(t0*t0+t1*t1+t2*t2)+1e-6; g = min(.35*N, 12*h)/h; fx, fy, fz = N*x-g*t0, N*y-g*t1, N*z-g*t2
                            if touch[i, j] <= 0 and ne[0] < EV.shape[0]: e = EV[ne[0]]; e[0] = -1; e[1] = i; e[2] = j; e[3] = abs(vn); e[4] = (C[i, a, 0]+C[j, b, 0])/2; e[5] = (C[i, a, 1]+C[j, b, 1])/2; e[6] = (C[i, a, 2]+C[j, b, 2])/2; ne[0] += 1
                            touch[i, j] = .25
                            for (o, k, sg, ot) in ((i, a, -1., j), (j, b, 1., i)):
                                sx, sy, sz = 0., 0., 0.
                                if k > 0 and not dead[o, k-1] and R[o, k-1] > 15 and pen > .004:       # blades hit something: they break and kick
                                    kk = 14*R[o, k-1]/90*ARM[k-1, 2]; e = rot(Q[o], 0., 0., 1.); sx, sy, sz = kk*(e[1]*z-e[2]*y), kk*(e[2]*x-e[0]*z), kk*(e[0]*y-e[1]*x); imp[o, k-1] += dt
                                    if imp[o, k-1] > .004: dead[o, k-1] = 1
                                e = irot(Q[o], sg*fx+sx, sg*fy+sy, sg*fz+sz); u0, u1, u2 = SPH[k, 0], SPH[k, 1], SPH[k, 2]
                                F[o, 0] += e[0]; F[o, 1] += e[1]; F[o, 2] += e[2]; MO[o, 0] += u1*e[2]-u2*e[1]; MO[o, 1] += u2*e[0]-u0*e[2]; MO[o, 2] += u0*e[1]-u1*e[0]
                    touch[i, j] -= dt
        for i in range(n):
            q = Q[i]; A[i, 0], A[i, 1], A[i, 2] = F[i, 0]/M_, F[i, 1]/M_, F[i, 2]/M_; e = rot(q, A[i, 0], A[i, 1], A[i, 2])
            V[i, 0] += e[0]*dt; V[i, 1] += e[1]*dt; V[i, 2] += (e[2]+G)*dt
            for m in range(3): P[i, m] += V[i, m]*dt
            w0, w1, w2 = W[i]; W[i, 0] += (MO[i, 0]-(w1*IZ*w2-w2*IX*w1))/IX*dt; W[i, 1] += (MO[i, 1]-(w2*IX*w0-w0*IZ*w2))/IX*dt; W[i, 2] += MO[i, 2]/IZ*dt
            w0, w1, w2 = W[i, 0]*dt/2, W[i, 1]*dt/2, W[i, 2]*dt/2; a, b, c, d = q[0], q[1], q[2], q[3]
            q[0] = a-b*w0-c*w1-d*w2; q[1] = b+a*w0+c*w2-d*w1; q[2] = c+a*w1-b*w2+d*w0; q[3] = d+a*w2+b*w1-c*w0; s = math.sqrt(q[0]**2+q[1]**2+q[2]**2+q[3]**2)
            for m in range(4): q[m] /= s

def world(pads, base, out, evq, stop, shm, tw, wash):
    n = len(pads); P = np.zeros((n, 3)); P[:, :2] = pads; P[:, 2] = -.14; V = np.zeros((n, 3)); W = np.zeros((n, 3)); Q = np.zeros((n, 4)); Q[:, 0] = 1; A = np.zeros((n, 3)); A[:, 2] = -G; R = np.zeros((n, 4)); dead = np.zeros((n, 4), np.int64); pwm = np.full((n, 4), 1000.); OU = np.zeros((n, 6)); touch = np.zeros((n, n)); imp = np.zeros((n, 4)); EV = np.zeros((20000, 7)); ne = np.zeros(1, np.int64); ne0 = 0
    ks = []
    for i in range(n): k = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); k.bind(('127.0.0.1', 9002+10*(base+i))); k.settimeout(.02); ks.append(k)
    t = 0.; coll = 0; rec = []; fr = 0; last = [-1]*n; ad = [None]*n; got = [False]*n; sh = np.frombuffer(shm.get_obj()); up = 0
    while not stop.is_set():
        for i, k in enumerate(ks):                          # one frame from everybody, in order
            while not got[i] and not stop.is_set():
                try: d, ad[i] = k.recvfrom(256)
                except socket.timeout:
                    if last[i] < 0: break                   # still starting
                    continue
                h = struct.unpack('<HHI4H', d[:16])
                if h[2] != last[i] or True: last[i] = h[2]; pwm[i] = h[3:7]; got[i] = True
        if not all(got): continue
        while not evq.empty():
            a, b = evq.get()
            if a == 'coll': coll = b
            if a == 'rec': up = b
        dt = 1/400; step(P, V, Q, W, A, R, dead, pwm, OU, touch, imp, dt/4, tw, coll, 4, wash, EV, ne); t += dt; fr += 1
        while ne0 < ne[0]: EV[ne0, 0] = t; ne0 += 1
        for i, k in enumerate(ks):
            q = Q[i]; k.sendto(b'\n{"timestamp":%.5f,"imu":{"gyro":[%.6f,%.6f,%.6f],"accel_body":[%.5f,%.5f,%.5f]},"position":[%.5f,%.5f,%.5f],"quaternion":[%.7f,%.7f,%.7f,%.7f],"velocity":[%.5f,%.5f,%.5f]}\n' % (t, *W[i], *A[i], *P[i], *q, *V[i]), ad[i]); got[i] = False
        if fr % 4 == 0:
            sh[0] = t; sh[1:1+3*n] = P.ravel(); sh[1+3*n:1+6*n] = V.ravel(); sh[1+6*n:1+7*n] = dead.sum(1)
            if up: rec.append(np.concatenate([[t], P.ravel(), Q.ravel(), R.ravel(), dead.ravel()]).astype(np.float32))
    np.savez_compressed(out, rec=np.array(rec), ev=EV[:ne0], n=n)
class World:
    def __init__(s, pads, out, base=0, tw=4., wash=1):
        s.n = len(pads); s.q = mp.Queue(); s.stop = mp.Event(); s.shm = mp.Array('d', 1+8*s.n); s.p = mp.Process(target=world, args=(np.array(pads, float), base, str(out), s.q, s.stop, s.shm, tw, wash), daemon=True); s.p.start(); s.a = np.frombuffer(s.shm.get_obj())
    t = property(lambda s: s.a[0]); P = property(lambda s: s.a[1:1+3*s.n].reshape(-1, 3).copy()); V = property(lambda s: s.a[1+3*s.n:1+6*s.n].reshape(-1, 3).copy()); dead = property(lambda s: s.a[1+6*s.n:1+7*s.n].copy())
    def set(s, k, v): s.q.put((k, v))
    def close(s): s.stop.set(); s.p.join(120)
