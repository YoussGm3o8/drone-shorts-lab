"""A 16 motor drone made of 2 x 2 identical quads, sawn apart in flight. Every autopilot gets the mixer and the ArduMorph tune of the shape it is part of right now.
python cut.py one <inst>     one autopilot flies all 16 motors, the saw leaves it with half a drone
python cut.py many <inst>    an autopilot in each quad: halves, quarters, back together, and one cut too many"""
from am import *; from fleet import *; from ardumorph import physics; import traceback, sys
S = .30; PM = 1.15       # motor spacing (m), mass of one quad piece (kg)
PC = [(S, S), (S, -S), (-S, S), (-S, -S)]                 # centre of each piece: front right, front left, back right, back left
MO = [(S/2, S/2, 1), (-S/2, -S/2, 1), (S/2, -S/2, -1), (-S/2, S/2, -1)]   # motors in a piece, ArduPilot's order, +1 counter clockwise
SHAPES = {'whole': (0, 1, 2, 3), 'R': (0, 2), 'L': (1, 3), **{str(i): (i,) for i in range(4)}}
cen = lambda sh: np.mean([PC[i] for i in SHAPES[sh]], 0)
def mots(sh, k=None): c = cen(sh); return [(PC[i][0]+x-c[0], PC[i][1]+y-c[1], sp) for i in SHAPES[sh] for x, y, sp in (MO if k is None else [MO[j] for j in k])]
def spec_(sh, k=None):
    n = len(SHAPES[sh]); m = mots(sh, k); xs, ys = [abs(a[0]) for a in m], [abs(a[1]) for a in m]; mass = PM*n*(1 if k is None else .5); sx, sy = 2*max(xs)*.9, 2*max(ys)*.9
    return {'name': 'cut', 'mass': {'min_kg': mass, 'max_kg': mass*1.02, 'arm_kg': .03, 'body_size_m': [sx, sy, .03], 'payload_position_m': [0, 0, 0], 'payload_size_m': [.03, .03, .03]}, 'battery': {'cells': 6, 'mass_kg': .3*n, 'position_m': [0, 0, .02], 'size_m': [max(.05, sx-.2), max(.05, sy-.2), .04]},
        'motor': {'kv': 900, 'mass_kg': .06, 'stator_diameter_mm': 28, 'stator_height_mm': 8}, 'prop': {'diameter_in': 9, 'pitch_in': 4.5, 'blades': 3, 'mass_kg': .012}, 'motors': [{'position_m': [float(x), float(y), 0.], 'spin': 'ccw' if s > 0 else 'cw'} for x, y, s in m]}
KEYS = [f'ATC_RAT_{a}_{t}' for a in ('RLL', 'PIT', 'YAW') for t in 'PID'] + ['ATC_ANG_RLL_P', 'ATC_ANG_PIT_P', 'ATC_ANG_YAW_P', 'ATC_ACC_R_MAX', 'ATC_ACC_P_MAX', 'MOT_THST_HOVER']
import ardumorph.spec as _sp; _v = _sp._validate_spec
class _Short(list):
    'ArduMorph stops at 12 motors, the limit of most flight controllers. SITL takes up to 32, so its check gets to see 12 here'
    def __len__(s): return min(12, list.__len__(s))
def _val(spec, frame): r = spec.rotors; object.__setattr__(spec, 'rotors', _Short(r)); _v(spec, frame); object.__setattr__(spec, 'rotors', r)
_sp._validate_spec = _val
P = {}
def pred(sh):
    k = 'whole' if sh == 'whole' else 'R' if sh in 'RL' else '0'
    if k not in P: P[k] = predict(parse_spec(spec_(k)))
    return P[k]
def fac(sh):
    m = mots(sh); X, Y = max(abs(a[0]) for a in m), max(abs(a[1]) for a in m); return {i: [(-y/Y*.5, x/X*.5, s*.5, 1.) for x, y, s in m[4*j:4*j+4]] for j, i in enumerate(SHAPES[sh])}
def lua(piece):
    'RC7 picks the shape: 1000 whole, 1300 half, 1600 quarter'
    rows = [];
    for sh in ('whole', 'R' if piece in SHAPES['R'] else 'L', str(piece)) if piece is not None else ('whole',):
        f = fac(sh); ff = f[piece] if piece is not None else [r for i in range(4) for r in f[i]]; rows.append('{f={%s}, g={%s}}' % (', '.join('{%s}' % ', '.join('%.5g' % x for x in r) for r in ff), ', '.join('%.6g' % float(pred(sh).values[k]) for k in KEYS)))
    n = 4 if piece is not None else 16
    if piece is not None: rows.append(rows[0])   # shape 4: whole again after docking. No integrators there: four autopilots on one frame would wind them up against each other
    return f"""local T = {{ {', '.join(rows)} }}
local names = {{ {', '.join('"%s"' % k for k in KEYS)} }}
local P = {{}}; for i, n in ipairs(names) do P[i] = Parameter(); assert(P[i]:init(n)) end
local now = 0; local VI = Parameter(); assert(VI:init('PSC_NE_VEL_I')); local VI0 = VI:get()
local function set(k)
  if k == now then return end; now = k
  local t = motor_factor_table()
  for m, r in ipairs(T[k].f) do t:roll(m - 1, r[1]); t:pitch(m - 1, r[2]); t:yaw(m - 1, r[3]); t:throttle(m - 1, r[4]) end
  Motors_dynamic:load_factors(t)
  for i = 1, #names do local x = T[k].g[i]; if k == 4 and names[i]:sub(-2) == '_I' then x = 0 end; P[i]:set(x) end
  VI:set(k == 4 and 0 or VI0)
end
for i = 0, {n-1} do Motors_dynamic:add_motor(i, i + 1) end
set(1); assert(Motors_dynamic:init({n})); motors:set_frame_string("cut")
local function loop() local w = rc:get_pwm(7) or 1000; set(math.min(#T, 1 + (w + 150 - 1000) // 300)); return loop, 5 end
return loop, 1000
"""
SERVO = {f'SERVO{i+1}_FUNCTION': f for i, f in enumerate([33, 34, 35, 36, 37, 38, 39, 40, 82, 83, 84, 85, 160, 161, 162, 163])} | {f'SERVO{i+1}_{k}': v for i in range(16) for k, v in (('MIN', 1000), ('MAX', 2000))}
def params(sh, n): v = {k: x for k, x in pred(sh).values.items()}; return v | {k: x for k, x in SERVO.items() if int(k[5:].split('_')[0]) <= n} | {'FRAME_CLASS': 17, 'MOT_HOVER_LEARN': 0, 'INS_HNTCH_ENABLE': 0}
def rot(q): return mat(q)
class World:
    """groups of pieces, each a rigid ArduMorph airframe. brain[i]: which piece's motors autopilot i drives"""
    def __init__(s, one=False):
        s.t = 0.; s.one = one; s.g = {'whole': s.make('whole')}; s.rows = []; s.next = 0.; s.q = []; s.ev = []
    def make(s, sh, k=None, pos=None):
        a = sitl.Airframe(veh(sh, k), 0., rough=sitl.Rough(seed=2, gust=.02, airframe=False, delay_ms=(2, 2))); c = cen(sh) if pos is None else pos; a.pos = np.array([c[0], c[1], 0.]); return a
    def split(s, sh, parts):
        a = s.g.pop(sh); M = mat(a.quat); c0 = cen(sh); off = 0
        for name in parts:
            b = s.make(name); r = M@np.array([*(cen(name)-c0), 0.]); b.pos = a.pos+r; b.vel = a.vel+M@np.cross(a.omega, M.T@r); b.quat = a.quat.copy(); b.omega = a.omega.copy()
            b.rotor = np.concatenate([a.rotor[4*j:4*j+4] for j, i in enumerate(SHAPES[sh]) if i in SHAPES[name]]); s.g[name] = b
        s.ev.append((s.t, 'split '+sh))
    def snapin(s, sh, i):
        'one quarter sawn into two pairs of motors: the autopilot stays on the front pair'
        a = s.g.pop(str(i)); M = mat(a.quat)
        for name, k, d in ((f'{i}a', (0, 2), S/2), (f'{i}b', (1, 3), -S/2)):
            b = s.make(str(i)); r = M@np.array([d, 0, 0.]); b.mass = a.mass/2; b.cg = np.array([d, 0, 0.]); I = a.inertia; b.inertia = np.diag([I[0, 0]/2, I[1, 1]/8, I[0, 0]/2+I[1, 1]/8]); b.inertia_inv = np.linalg.inv(b.inertia)
            b.pos = a.pos+r; b.vel = a.vel+M@np.cross(a.omega, M.T@r); b.quat = a.quat.copy(); b.omega = a.omega.copy(); b.rotor = np.array([a.rotor[j] if j in k else 0. for j in range(4)]); s.g[name] = b
        s.ev.append((s.t, 'pair'))
    def join(s, parts, sh):
        A = [s.g.pop(p) for p in parts]; b = s.make(sh); w = [len(SHAPES[p]) for p in parts]; w = np.array(w)/sum(w); b.pos = sum(k*a.pos for k, a in zip(w, A)); b.vel = sum(k*a.vel for k, a in zip(w, A)); q = sum(k*a.quat*np.sign(a.quat@A[0].quat) for k, a in zip(w, A)); b.quat = q/np.linalg.norm(q); b.omega = sum(k*a.omega for k, a in zip(w, A))
        rot = {i: a.rotor[4*j:4*j+4] for p, a in zip(parts, A) for j, i in enumerate(SHAPES[p])}; b.rotor = np.concatenate([rot[i] for i in SHAPES[sh]]); s.g[sh] = b; s.ev.append((s.t, 'join '+sh))
    def step(s, pw, dt):
        while s.q: f, a = s.q.pop(0); f(*a)
        for n, a in s.g.items():
            if n[-1] in 'ab': i = int(n[0]); u = [pw[i][0], 1000, pw[i][2], 1000] if n[-1] == 'a' else [1000]*4
            elif s.one: u = [x for i in SHAPES[n] for x in (pw[0][4*i:4*i+4] if (i in s.live) else [1000]*4)]
            else: u = [x for i in SHAPES[n] for x in pw[i][:4]]
            a.step(u, dt)
        s.t += dt
        if s.t >= s.next: s.next += .02; s.rows.append((s.t, {n: (*a.pos, *a.quat, *a.rotor) for n, a in s.g.items()}))
    live = (0, 1, 2, 3)
    def of(s, i):
        for n, a in s.g.items():
            if (n[-1] == 'a' and int(n[0]) == i): return a, np.array([S/2, 0])
            if n[-1] not in 'ab' and i in SHAPES[n]: return a, None
    def json(s, i, t):
        if s.one: a = next(a for n, a in s.g.items() if n[-1] not in 'ab' and 0 in SHAPES[n]); n = [n for n in s.g if n[-1] not in 'ab' and 0 in SHAPES[n]][0]; r = -cen(n)  # the board sits in the middle of the whole drone, on the right half
        else:
            a, r = s.of(i)
            if r is None: n = [n for n in s.g if n[-1] not in 'ab' and i in SHAPES[n]][0]; r = np.array(PC[i])-cen(n)
        M = mat(a.quat); b = np.array([*r, 0.]); return body_json(t, a.gyro, a.accel_body+np.cross(a.omega, np.cross(a.omega, b)), a.pos+M@b-np.array([*(PC[i] if not s.one else (0, 0)), 0.]), a.quat, a.vel+M@np.cross(a.omega, b))
V = {}
def veh(sh, k=None): return pred(sh).vehicle
def save(w, tag, marks): json.dump({'dt': .02, 'marks': marks, 'ev': w.ev, 'rows': [[round(t, 3), {n: [round(float(x), 4) for x in v] for n, v in d.items()}] for t, d in w.rows]}, open(R/f'data/{tag}.json', 'w'), separators=(',', ':'))
tl = lambda a: math.degrees(math.acos(max(-1, min(1, 1-2*(a.quat[1]**2+a.quat[2]**2)))))
def show(w, x=''): print(f'{w.t:6.2f} {x:10s}', ' '.join(f'{n}:({a.pos[0]:.2f},{a.pos[1]:.2f},{-a.pos[2]:.2f}) t{tl(a):.0f}' for n, a in w.g.items()), flush=True)
def one(inst=50):
    w = World(True); f = Fleet(w, 'cut_one', [(params('whole', 16), lua(None))], int(inst), 6); f.ready(); c = f.c[0]; c.cmd(22, 0, 0, 0, 0, 0, 0, 3.); f.pump(7); show(w, 'up'); M = []
    def cut(): w.split('whole', ['R', 'L']); w.live = (0, 2)
    M.append((w.t, 'cut')); w.q.append((cut, ())); [(f.pump(.25), show(w)) for _ in range(12)]; print(c.texts[-5:]); save(w, 'cut_one', M); f.close()
def many(inst=60):
    w = World(); f = Fleet(w, 'cut_many', [(params('whole', 4), lua(i)) for i in range(4)], int(inst), 6); f.ready(); M = []; mark = lambda x: (M.append((w.t, x)), show(w, x))
    H = 3.
    for c in f.c: c.cmd(22, 0, 0, 0, 0, 0, 0, H)
    f.pump(7); mark('up'); f.pump(2); mark('cut1')
    def shape(k, ids=range(4)):
        for i in ids: f.c[i].rc[6] = 1000+300*k; f.c[i].mav.mav.rc_channels_override_send(1, 1, *f.c[i].rc)
    def off(d): [f.c[i].goto(*(np.array(d[i])[:2]), H+(d[i][2] if len(d[i]) > 2 else 0)) for i in range(4)]
    shape(1); w.q.append((w.split, ('whole', ['R', 'L']))); f.pump(.3); off([(0, .8), (0, -.8), (0, .8), (0, -.8)]); f.pump(2.5); mark('halves'); mark('cut2')
    shape(2); w.q += [(w.split, ('R', ['0', '2'])), (w.split, ('L', ['1', '3']))]; f.pump(.3); off([(.8, .8), (.8, -.8), (-.8, .8), (-.8, -.8)]); f.pump(3); mark('quarters')
    if not int(os.environ.get('NOJOIN', 0)):
        t0 = w.t; TT = 6.; mark('dance')
        def tick(t):
            u = min(1, max(0, (t-t0)/TT)); e = u*u*u*(10-15*u+6*u*u); an = 2*math.pi*e; k = 1+.8/S*(1-max(0, u-.75)/.25*.8)   # one lap around each other, then closing in
            for i in range(4): c, sn = math.cos(an), math.sin(an); x, y = PC[i]; f.c[i].goto(k*(c*x-sn*y)-x, k*(sn*x+c*y)-y, H)
        f.tick = tick; f.pump(TT); f.tick = None; mark('near'); f.pump(.8); off([(0, 0)]*4); ok = False; t0 = w.t
        def close():
            A = [w.g.get(str(i)) for i in range(4)]
            if None in A: return False
            c = sum(a.pos for a in A)/4; return max(np.linalg.norm(a.pos-c-mat(a.quat)@np.array([*PC[i], 0])) for i, a in enumerate(A)) < .035
        f.pump(until=close, timeout=8); mark('touch'); w.q.append((w.join, (['0', '1', '2', '3'], 'whole'))); shape(3); f.pump(3); mark('whole'); shape(2); w.q.append((w.split, ('whole', list('0123')))); f.pump(.2); off([(.8, .8), (.8, -.8), (-.8, .8), (-.8, -.8)]); f.pump(4)
    mark('cut3'); w.q.append((w.snapin, ('', 0))); f.pump(3); mark('end'); save(w, 'cut_many', M); f.close()
if __name__ == '__main__':
    try: globals()[sys.argv[1]](*sys.argv[2:])
    except Exception: traceback.print_exc()
    os._exit(0)
