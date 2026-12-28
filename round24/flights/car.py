"""How many heavy lift drones does it take to lift a car? Every drone is its own ArduPilot holding its own place on a rope. python car.py fly <n> <inst> <quit>"""
from am import *; from fleet import *; from ardumorph import physics; import traceback, sys, time
G = 9.80665; NM = 8; ARM = 1.15; MCAR = 1150.; I_CAR = np.array([420., 1500., 1700.]); KR, CR = 6000., 900.
AZ = [0, 180, 45, 135, -45, -135, -90, 90]; SP = [-1, -1, 1, 1, 1, 1, -1, -1]      # ArduPilot octa +
def spec_():
    return {'name': 'heavy', 'mass': {'min_kg': 55, 'max_kg': 60, 'arm_kg': .9, 'body_size_m': [.7, .7, .3], 'payload_position_m': [0, 0, .1], 'payload_size_m': [.2, .2, .1]}, 'battery': {'cells': 14, 'mass_kg': 20, 'position_m': [0, 0, -.05], 'size_m': [.5, .4, .25], 'resistance_mohm': 4},
        'motor': {'kv': 80, 'mass_kg': 1.4, 'stator_diameter_mm': 150, 'stator_height_mm': 25, 'resistance_ohm': .012, 'no_load_current_a': 3}, 'esc': {'current_a': 250}, 'prop': {'diameter_in': 32, 'pitch_in': 11, 'blades': 2, 'mass_kg': .18}, 'motors': [{'position_m': [ARM*math.cos(math.radians(a)), ARM*math.sin(math.radians(a)), 0.], 'spin': 'ccw' if s > 0 else 'cw'} for a, s in zip(AZ, SP)]}
if __name__ == '__main__' and sys.argv[1] == 'try':
    p = predict(parse_spec(spec_())); v = p.vehicle.min; print({k: round(float(x), 4) for k, x in p.values.items() if k[:7] in ('ATC_RAT', 'MOT_THS', 'ATC_ANG')})
    a = sitl.Airframe(p.vehicle, 0.); print('mass', a.mass, 'inertia', np.diag(a.inertia), 'frame', p.vehicle.spec.frame_class); print([x for x in dir(p) if x[0] != '_'])
    for d in (1200, 1400, 1600, 1800, 2000):
        a = sitl.Airframe(p.vehicle, 0.); a.pos = np.array([0, 0, -50.])
        for _ in range(400): a.step([d]*8, .0025); a.vel *= 0; a.omega *= 0
        print(d, 'thrust kg', round(-a.accel_body[2]*a.mass/G, 1), 'rpm', round(a.rotor[0]*9.55))
    t = time.time(); [a.step([1500]*8, .0025) for _ in range(2000)]; print('us', (time.time()-t)/2000*1e6)

def ring(n):
    'places on the chandelier: (north, east, height over the hook, roof corner)'
    R_ = {4: [(4, 3.2, 10, 45)], 8: [(4, 3.2, 10, 45), (4, 6., 13.5, 0)], 12: [(4, 3.2, 10, 45), (8, 6.6, 14, 22.5)], 16: [(4, 3.2, 10, 45), (12, 7.4, 14.5, 15)]}[n]; out = []
    for m, r, h, a0 in R_:
        for k in range(m): a = math.radians(a0+360*k/m); out.append((r*math.cos(a), r*math.sin(a), h))
    return out
class World:
    def __init__(s, n, P):
        s.t = 0.; s.n = n; s.pl = ring(n); s.a = [sitl.Airframe(P.vehicle, 0., rough=sitl.Rough(seed=3+i, gust=.03, airframe=False, delay_ms=(2, 2))) for i in range(n)]
        s.home = [np.array([x*1.0, y*1.0, 0.])+np.array([x, y, 0])/math.hypot(x, y)*(2.2 if h > 12 else 1.5) for x, y, h in s.pl]; s.L = []; s.hook = []
        for (x, y, h) in s.pl: c = np.array([math.copysign(.85, x) if abs(x) > .01 else 0, math.copysign(.6, y) if abs(y) > .01 else 0, -1.45+.6]); s.hook.append(c); w = c+np.array([0, 0, -.6]); s.L.append(float(np.linalg.norm(np.array([x, y, w[2]-h])-w)))
        s.p = np.array([0, 0, -.55]); s.v = np.zeros(3); s.q = np.array([1., 0, 0, 0]); s.w = np.zeros(3); s.dead = set(); s.T = np.zeros(n); s.cut = set(); s.rows = []; s.next = 0.; s.ev = []; s.fa = [np.zeros(3)]*n; s.hit = np.zeros(3)
    def step(s, pw, dt):
        M = mat(s.q); F = np.array([0, 0, MCAR*G]); Q = np.zeros(3); s.t += dt
        for i, a in enumerate(s.a):
            u = pw[i][:NM] if i not in s.dead else [1000]*NM; a.step(u, dt); f = np.zeros(3); Mi = mat(a.quat); b = np.array([0, 0, .25]); P = s.home[i]+a.pos
            if i not in s.cut:
                r = M@s.hook[i]; e = s.p+r; h = P+Mi@b; d = h-e; l = np.linalg.norm(d); s.T[i] = 0
                if l > s.L[i]:
                    d /= l; vr = (a.vel+Mi@np.cross(a.omega, b)-s.v-M@np.cross(s.w, s.hook[i]))@d; T = max(0., KR*(l-s.L[i])+CR*vr); s.T[i] = T; F = F+T*d; Q = Q+np.cross(s.hook[i], M.T@(T*d)); f = f-T*d; a.omega = a.omega+np.linalg.solve(a.inertia, np.cross(b, Mi.T@(-T*d)))*dt
            # the drone against the car: a ball against a box
            c = M.T@(P-s.p); bx = np.array([1.9, .85, .85]); n = np.clip(c, -bx, bx); g = c-n; dd = np.linalg.norm(g)
            if dd < .45 and s.t > 20:
                nn = g/max(dd, 1e-6) if dd > 1e-6 else np.array([0, 0, -1.]); fn = max(0., 30000*(.45-dd)-1500*((a.vel-s.v)@(M@nn))); f = f+M@nn*fn; F = F-M@nn*fn; Q = Q+np.cross(n, -nn*fn)
                if i in s.dead and not any(x[1] == f'bang {i}' for x in s.ev): s.ev.append((s.t, f'bang {i}')); print('bang', i, round(s.t, 2))
            a.vel = a.vel+f/a.mass*dt; s.fa[i] = Mi.T@f/a.mass
        F = F-60*np.linalg.norm(s.v)*s.v*.03-40*s.v*0; s.susp = []
        for x in (1.25, -1.25):
            for y in (.72, -.72):
                r = np.array([x, y, .55]); w = M@r; z = s.p[2]+w[2]; vv = s.v+M@np.cross(s.w, r); s.susp.append(max(0., z+.0))
                if z > -.12:   # springs reach .12 below the resting place
                    N = max(0., 23500*(z+.12)-2600*-vv[2]*1.) if vv[2] < 0 else 23500*(z+.12)+2600*vv[2]; fr = -vv.copy(); fr[2] = 0; sp = np.linalg.norm(fr[:2]); fr = fr/max(sp, .05)*.8*N*min(1, sp/.05); f = np.array([fr[0], fr[1], -N]); F = F+f; Q = Q+np.cross(r, M.T@f)
        Q = Q-s.w*120; s.v = s.v+F/MCAR*dt; s.p = s.p+s.v*dt; s.w = s.w+(Q-np.cross(s.w, I_CAR*s.w))/I_CAR*dt; w = s.w; q = s.q; q = q+.5*np.array([-q[1]*w[0]-q[2]*w[1]-q[3]*w[2], q[0]*w[0]+q[2]*w[2]-q[3]*w[1], q[0]*w[1]-q[1]*w[2]+q[3]*w[0], q[0]*w[2]+q[1]*w[1]-q[2]*w[0]])*dt; s.q = q/np.linalg.norm(q)
        if s.t >= s.next: s.next += .02; s.rows.append([s.t, [*s.p, *s.q]]+[[*(s.home[i]+a.pos), *a.quat, float(np.mean(a.rotor)), float(s.T[i]) if i not in s.cut else -1.] for i, a in enumerate(s.a)])
    def json(s, i, t): a = s.a[i]; return body_json(t, a.gyro, a.accel_body+s.fa[i], a.pos, a.quat, a.vel)
    def air(s): return -s.p[2]-.55
class Flight:
    def __init__(s, n, tag, inst):
        P = predict(parse_spec(spec_())); v = dict(P.values) | {f'SERVO{i+1}_FUNCTION': 33+i for i in range(8)} | {f'SERVO{i+1}_{a}': b for i in range(8) for a, b in (('MIN', 1000), ('MAX', 2000))} | {'MOT_HOVER_LEARN': 0, 'INS_HNTCH_ENABLE': 0, 'WP_SPD_UP': 2, 'WP_ACC_Z': 1, 'ATC_ANGLE_MAX': 35, 'MOT_BAT_VOLT_MAX': 0, 'PSC_D_POS_P': 1.}
        s.n = n; s.w = World(n, P); s.f = Fleet(s.w, tag, [(v, P.script)]*n, int(inst), 4, rate=400); s.tag = tag; s.M = []; s.f.ready(); s.z = [0.]*n; print('ready', round(s.w.t, 1), v.get('FRAME_CLASS'), flush=True)
        for c in s.f.c: c.cmd(22, 0, 0, 0, 0, 0, 0, 3.)
        s.f.pump(4)
    def mark(s, x): s.M.append((s.w.t, x)); s.show(x)
    def show(s, x=''): w = s.w; T = w.T/G; print(f'{w.t:6.1f} {x:8s} car up {w.air():.2f} at ({w.p[0]:.2f},{w.p[1]:.2f}) tilt {math.degrees(math.acos(min(1, 1-2*(w.q[1]**2+w.q[2]**2)))):.0f} pull {T.sum():.0f} ({T.min():.0f}-{T.max():.0f}) lean {max(math.degrees(math.acos(max(-1, min(1, 1-2*(a.quat[1]**2+a.quat[2]**2))))) for a in w.a):.0f} rpm {min(a.rotor.mean() for a in w.a)*9.55:.0f}-{max(a.rotor.mean() for a in w.a)*9.55:.0f}', flush=True)
    def to(s, extra, k=1.):
        for i, c in enumerate(s.f.c):
            x, y, h = s.w.pl[i]; H = s.w.home[i]; c.goto(x*k-H[0], y*k-H[1], h+1.45+extra)
    def save(s): json.dump({'dt': .02, 'marks': s.M, 'ev': s.w.ev, 'hook': [list(map(float, h)) for h in s.w.hook], 'L': s.w.L, 'rows': [[round(r[0], 3)]+[[round(float(x), 4) for x in v] for v in r[1:]] for r in s.w.rows]}, open(R/f'data/{s.tag}.json', 'w'), separators=(',', ':')); s.f.close()
def fly(n=4, inst=50, quit=0, up=5.):
    n = int(n); F = Flight(n, f'car_{n}' + (f'_q{quit}' if int(quit) else ''), inst); f, w = F.f, F.w; F.to(-1.2); f.pump(9); F.mark('place'); t0 = w.t
    E1 = 7.5 if n == 16 else 3.8
    for k in range(16 if n == 16 else 11):
        e = -.6+k*.45 if k < 4 else 1.2+(k-4)*(.7 if n == 16 else .45); F.to(min(e, E1)); f.pump(1.); F.show(f'+{e:.1f}')
    F.mark('high'); f.pump(1.5); F.show()
    if int(quit):
        for j, i in enumerate([5, 6, 4, 7, 1][:int(quit)]):
            w.dead.add(i); F.mark(f'quit{j+1}')
            for k in range([7, 4, 3, 3, 9][j] if j < int(quit)-1 else 14): f.pump(.5); F.show()
    F.save()
if __name__ == '__main__' and sys.argv[1] != 'try':
    try: globals()[sys.argv[1]](*sys.argv[2:])
    except Exception: traceback.print_exc()
    os._exit(0)
