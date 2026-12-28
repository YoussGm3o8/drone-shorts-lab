"""Two six motor drones, a cake on each. One leans to move (every normal drone), one has its motors canted 32 degrees in turn, so it can push sideways and stay flat.
Tunes from ArduMorph, both flown by ArduPilot on one clock. The cake is a block with friction on a plate, and wind on it.  python cake.py fly <inst>"""
from am import *; from fleet import *; from ardumorph import physics; import traceback, sys
G = 9.80665; MU = .35; MC = 1.2; CDA = .02; PLATE = .20; HP = .16; CANT = math.radians(32)       # cake: friction, kg, drag area m2, radius it may slide, height of the plate over the CG
AZ = [90, -90, -30, 150, 30, -150]; SP = [-1, 1, -1, 1, 1, -1]; ARM = .34       # ArduPilot's hexa X order (degrees from the nose, clockwise)
def axis(i, c): a = math.radians(AZ[i]); s = 1 if SP[i] > 0 else -1; t = np.array([-math.sin(a), math.cos(a), 0]); return t*s*math.sin(c)+np.array([0, 0, -math.cos(c)])
def spec_(c):
    return {'name': 'cake', 'mass': {'min_kg': 3.6, 'max_kg': 4.8, 'arm_kg': .05, 'body_size_m': [.2, .2, .06], 'payload_position_m': [0, 0, -.1], 'payload_size_m': [.2, .2, .1]}, 'battery': {'cells': 6, 'mass_kg': 1.0, 'position_m': [0, 0, .03], 'size_m': [.17, .08, .05]},
        'motor': {'kv': 700, 'mass_kg': .12, 'stator_diameter_mm': 35, 'stator_height_mm': 10}, 'prop': {'diameter_in': 11, 'pitch_in': 5.5, 'blades': 3, 'mass_kg': .02}, 'motors': [{'position_m': [ARM*math.cos(math.radians(a)), ARM*math.sin(math.radians(a)), 0.], 'spin': 'ccw' if s > 0 else 'cw', 'axis': [float(x) for x in axis(i, c)]} for i, (a, s) in enumerate(zip(AZ, SP))]}
def flatlua(p):
    'six rows: roll pitch yaw up forward right, so that every direction can be pushed without leaning'
    v = p.vehicle.min; cg = getattr(v, 'cg', np.zeros(3)); kap = p.vehicle.prop.k_q/p.vehicle.prop.k_t; W = []
    for i, r in enumerate(p.vehicle.spec.rotors): W.append([*(np.cross(r.position-cg, r.axis)-r.spin*kap*r.axis), -r.axis[2], r.axis[0], r.axis[1]])
    F = np.linalg.inv(np.array(W).T); F[:, :3] *= .5/np.abs(F[:, :3]).max(0); k = 1/F[:, 3].max(); F[:, 3:] *= k
    return ''.join('Motors_6DoF:add_motor(%d, %s, false, %d)\n' % (i, ', '.join('%.6f' % x for x in F[i]), i+1) for i in range(6))+"assert(Motors_6DoF:init(6), 'mixer')\nmotors:set_frame_string('flat')\n", F
class World:
    def __init__(s, P):
        s.t = 0.; s.a = [sitl.Airframe(p.vehicle, MC, rough=sitl.Rough(seed=3+i, gust=.03, airframe=False, delay_ms=(2, 2))) for i, p in enumerate(P)]; s.off = [np.array([0, 1.3*(-1)**i, 0.]) for i in range(len(P))]; s.rows = []; s.next = 0.; s.ev = []
        s.c = [dict(on=True, x=np.zeros(2), v=np.zeros(2), slide=False) for _ in P]
    def step(s, pw, dt):
        for i, a in enumerate(s.a):
            v0 = a.vel.copy(); a.step(list(pw[i][:6]), dt); s.ramp(a, dt); s.cake(i, a, (a.vel-v0)/dt, dt)
        s.t += dt
        if s.t >= s.next:
            s.next += .02; s.rows.append([s.t]+[[*(a.pos+s.off[i]), *a.quat, *a.rotor, *a.vel, int(c['on']), *(c['x'] if c['on'] else c['p']), *(c.get('q', (1, 0, 0, 0)))] for i, (a, c) in enumerate(zip(s.a, s.c))])
    X0, TAN, H0 = None, math.tan(math.radians(24)), .85
    def ramp(s, a, dt):
        'four rubber feet on a sloping roof (spring and damper, friction)'
        if s.X0 is None or abs(a.pos[0]-s.X0) > 1.6: return
        M = mat(a.quat); n = np.array([-s.TAN, 0, -1.]); n /= np.linalg.norm(n); m = 4.8
        for b in ((.2, .2, .2), (.2, -.2, .2), (-.2, .2, .2), (-.2, -.2, .2), (.42, .2, -.05), (.42, -.2, -.05), (-.42, .2, -.05), (-.42, -.2, -.05), (0, .46, -.05), (0, -.46, -.05), (0, 0, -.18)):
            r = M@np.array(b); p = a.pos+r; d = (p-np.array([s.X0, 0, -s.H0]))@n
            if d < 0:
                v = a.vel+M@np.cross(a.omega, b); vn = v@n; N = max(0., -3500*d-90*vn); vt = v-vn*n; sp = np.linalg.norm(vt); F = N*n-vt/max(sp, .03)*.95*N*min(1, sp/.03)
                a.vel = a.vel+F/m*dt; a.omega = a.omega+np.linalg.solve(a.inertia, np.cross(np.array(b), M.T@F))*dt
                if not hasattr(s, 'td'): s.td = s.t; s.ev.append((s.t, 'ramp')); print('ramp', round(s.t, 2))
    def cake(s, i, a, acc, dt):
        c = s.c[i]
        if not c['on']:
            c['v3'] = c['v3']+np.array([0, 0, G])*dt-.5*1.225*CDA/MC*np.linalg.norm(c['v3'])*c['v3']*dt; c['p'] = c['p']+c['v3']*dt; w = c['w']; q = c['q']; dq = .5*np.array([-q[1]*w[0]-q[2]*w[1]-q[3]*w[2], q[0]*w[0]+q[2]*w[2]-q[3]*w[1], q[0]*w[1]-q[1]*w[2]+q[3]*w[0], q[0]*w[2]+q[1]*w[1]-q[2]*w[0]])*dt; c['q'] = (q+dq)/np.linalg.norm(q+dq)
            if c['p'][2] > 0 and not c.get('hit'): c['hit'] = True; s.ev.append((s.t, f'splat {i}')); print('splat', i, round(s.t, 2))
            if c.get('hit'): c['p'][2] = 0; c['v3'] *= 0; c['w'] = np.zeros(3)
            return
        M = mat(a.quat); w = a.omega; r = np.array([*c['x'], -HP]); al = (w-c.get('w0', w))/dt; c['w0'] = w.copy(); al = c['al'] = c.get('al', al*0)*.97+al*.03
        A = M.T@(acc-np.array([0, 0, G]))+np.cross(w, np.cross(w, r))+np.cross(al, r)     # what the plate has to push with, body frame
        va = a.vel+M@np.cross(w, r); D = M.T@(-.5*1.225*CDA/MC*np.linalg.norm(va)*va); f = A-D; N = -f[2]; c['f'] = f; c['N'] = N
        if N <= 0 and s.t > c.get('up', 3): return s.drop(i, a, 'lost contact')
        h = np.linalg.norm(f[:2]); c['use'] = h/max(N, 1e-6)
        if not c['slide'] and h > MU*N and a.pos[2] < -.3: c['slide'] = True; s.ev.append((s.t, f'slide {i}')); print('slide', i, round(s.t, 2))
        if c['slide']:
            sp = np.linalg.norm(c['v']); fr = -c['v']/sp*MU*.85*N if sp > 1e-3 else np.zeros(2); c['v'] = c['v']+(fr-f[:2])*dt; c['x'] = c['x']+c['v']*dt
            if sp > .02 and np.linalg.norm(c['v']) < .01 and h < MU*N: c['slide'] = False; c['v'] *= 0
            if np.linalg.norm(c['x']) > PLATE: s.drop(i, a, 'off the plate')
    def drop(s, i, a, why):
        c = s.c[i]; M = mat(a.quat); r = np.array([*c['x'], -HP]); c['on'] = False; c['p'] = a.pos+s.off[i]+M@r; c['v3'] = a.vel+M@(np.cross(a.omega, r)+np.array([*c['v'], 0])); d = c['x']/max(1e-6, np.linalg.norm(c['x'])); c['w'] = a.omega+np.array([d[1], -d[0], 0])*3; c['q'] = a.quat.copy(); a.set_payload(0.); s.ev.append((s.t, f'drop {i} {why}')); print('drop', i, why, round(s.t, 2), flush=True)
    def json(s, i, t): a = s.a[i]; return body_json(t, a.gyro, a.accel_body, a.pos, a.quat, a.vel)
lean = lambda a: math.degrees(math.acos(max(-1, min(1, 1-2*(a.quat[1]**2+a.quat[2]**2)))))
class Flight:
    def __init__(s, tag, inst, both=True):
        P = [predict(parse_spec(spec_(0.))), predict(parse_spec(spec_(CANT)))]; sets = []
        for k, p in enumerate(P[:2 if both else 1]):
            v = dict(p.values) | {f'SERVO{i+1}_FUNCTION': 33+i for i in range(6)} | {f'SERVO{i+1}_{a}': b for i in range(6) for a, b in (('MIN', 1000), ('MAX', 2000))} | {'MOT_HOVER_LEARN': 0, 'INS_HNTCH_ENABLE': 0, 'ATC_ANGLE_MAX': 75, 'WP_SPD': 20, 'WP_ACC': 14, 'WP_JERK': 40, 'PSC_NE_JERK_MAX': 40, 'PSC_JERK_NE': 40, 'WP_SPD_UP': 5, 'WP_ACC_Z': 5, 'PSC_NE_VEL_IMAX': 10}
            lua = p.script if k == 0 else None
            if k == 1: lua, F = flatlua(p); print(np.round(F, 3)); v |= {'FRAME_CLASS': 16, 'MOT_THST_HOVER': float(p.values['MOT_THST_HOVER'])}
            sets.append((v, lua)); print(k, 'hover', round(float(p.values['MOT_THST_HOVER']), 3), v['FRAME_CLASS'])
        s.w = World(P[:len(sets)]); s.f = Fleet(s.w, tag, sets, int(inst), 6); s.f.ready(); s.M = []; s.tag = tag
        for c in s.f.c: c.cmd(22, 0, 0, 0, 0, 0, 0, 4.)
        s.f.pump(6); s.mark('up')
    def mark(s, x): s.M.append((s.w.t, x)); s.show(x)
    def show(s, x=''): print(f'{s.w.t:6.2f} {x:8s}', ' | '.join(f'({a.pos[0]:.1f},{a.pos[1]:.1f},{-a.pos[2]:.1f}) v{a.vel[0]:.1f} lean{lean(a):.0f} grip{c.get("use", 0):.2f} N{c.get("N", 0):.0f} {"on" if c["on"] else "OFF"} r{min(a.rotor):.0f}-{max(a.rotor):.0f}' for a, c in zip(s.w.a, s.w.c)), flush=True)
    def run(s, acc, vmax, hold, h=4., who=(0, 1), show=.4):
        'ramp to vmax at acc, hold, ramp down: position and velocity along north'
        T = vmax/acc; t0 = s.w.t; x0 = [s.w.a[i].pos[0] for i in range(len(s.w.a))]; TT = 2*T+hold; d = 1 if x0[0] < 25 else -1
        def tick(t):
            u = min(TT, t-t0); v = min(vmax, acc*u, acc*(TT-u)); x = .5*acc*min(u, T)**2+vmax*max(0, min(u, T+hold)-T)+(vmax*max(0, u-T-hold)-.5*acc*max(0, u-T-hold)**2); a = 0 if u >= TT or T <= u <= T+hold else acc*(1 if u < T else -1)
            for i in who:
                if i < len(s.w.a): s.f.c[i].mav.mav.set_position_target_local_ned_send(0, 1, 1, 1, 0b100000000000, x0[i]+d*x, 0, -h, d*v, 0, 0, d*a, 0, 0, 0, 0)
        s.f.tick = tick
        while s.w.t < t0+TT+1: s.f.pump(show); s.show()
        s.f.tick = None
    def save(s): json.dump({'dt': .02, 'marks': s.M, 'ev': s.w.ev, 'az': AZ, 'arm': ARM, 'cant': CANT, 'rows': [[round(r[0], 3)]+[[round(float(x), 4) for x in v] for v in r[1:]] for r in s.w.rows]}, open(R/f'data/{s.tag}.json', 'w'), separators=(',', ':')); s.f.close()
def fly(inst=50):
    F = Flight('cake', inst); F.mark('gentle'); F.run(1.5, 4, .8); F.mark('hard'); F.run(4.5, 11, .8); F.mark('harder'); F.run(9., 16, .3); F.save()
def loop(inst=70, W=4.2, w0=5.5, vx=3.6, A0=21., A1=8.):
    W, w0, vx, A0, A1 = map(float, (W, w0, vx, A0, A1)); F = Flight('cake_loop', inst, False); f, w = F.f, F.w; a = w.a[0]; c = f.c[0]; c.param('GUID_OPTIONS', 8)
    F.mark('dash'); F.run(9., 14, .25, who=(0,)); c.goto(a.pos[0], 0, 4.); f.pump(2.); F.show('ready')
    # pull up: climb and forward speed first
    x0 = a.pos[0]; t0 = w.t; F.mark('climb')
    def tick(t): c.mav.mav.set_position_target_local_ned_send(0, 1, 1, 1, 0b100111000111, 0, 0, 0, vx, 0, -w0-1, 0, 0, 0, 0, 0)
    f.tick = tick; f.pump(until=lambda: a.vel[2] < -w0 or w.t > t0+4, timeout=6); F.mark('loop'); hov = float(os.environ.get('HOV', .135)); S = [0., w.t, 0.]
    def tick(t):
        # the angle turned so far, from the real gyro
        S[0] += a.omega[1]*(t-S[1]); S[1] = t; ph = S[0]; q = W*min(1, .35+(t-tl)/.25); left = 2*math.pi-ph; q = min(q, max(.0, left*7)); at = max(9., A0+A1*math.cos(ph))
        c.mav.mav.set_attitude_target_send(0, 1, 1, 0b10000000, [1, 0, 0, 0], 0, q, 0, min(1, at/9.81*hov))
    c.param('ATC_ANGLE_BOOST', 0); tl = w.t; f.tick = tick; n = 0
    while S[0] < 2*math.pi-.12 and w.t < tl+4: f.pump(.1); n += 1; F.show(f'{math.degrees(S[0]):.0f}')
    c.param('ATC_ANGLE_BOOST', 1); F.mark('out'); xe = a.pos[0]; f.tick = lambda t: c.goto(xe+1.5, 0, 4.)
    f.pump(2.5); f.tick = lambda t: c.goto(xe+1.5, 0, 2.2); f.pump(until=lambda: -a.pos[2] < 2.4, timeout=9); f.pump(3.); F.show('low'); w.X0 = xe+1.5; f.tick = None; F.mark('land'); c.mav.mav.set_mode_send(1, 1, 9); f.pump(until=lambda: hasattr(w, 'td'), timeout=12); f.pump(.15); c.cmd(400, 0, 21196); [(f.pump(.15), F.show()) for _ in range(20)]; print(c.texts[-4:]); F.save()
if __name__ == '__main__':
    try: globals()[sys.argv[1]](*sys.argv[2:])
    except Exception: traceback.print_exc()
    os._exit(0)
