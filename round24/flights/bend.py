"""One arm of a quad folds up in flight, further and further. knows=1: ArduMorph's mixer and tune for the angle it has now, blended by a small Lua script. knows=0: keeps the settings of the straight drone.
python bend.py fly <knows> <inst> [seed] [rate deg/s]"""
from am import *; from bend0 import spec_, HINGE, L, PROP; from ardumorph import physics; import re, traceback
KEYS = [f'ATC_RAT_{a}_{t}' for a in ('RLL', 'PIT', 'YAW') for t in 'PID'] + ['ATC_ANG_RLL_P', 'ATC_ANG_PIT_P', 'ATC_ANG_YAW_P', 'ATC_ACC_R_MAX', 'ATC_ACC_P_MAX']
DEG = (0, 15, 30, 45, 60, 70, 80, 90, 100, 105, 110)
def tunes():
    c = R/'data'/'bend_tunes.json'
    if c.exists(): return json.load(open(c))
    out = []
    for d in DEG:
        p = predict(parse_spec(spec_(math.radians(d)))); m = re.search(r'factors\s*=\s*\{(.*?\})\s*,?\s*\}', p.script, re.S); f = [float(x) for x in re.findall(r'-?\d+\.?\d*(?:e-?\d+)?', m.group(1))]
        assert len(f) == 16, (len(f), m.group(0)); out.append((d, f, [float(p.values[k]) for k in KEYS])); print(d, np.round(f, 3), flush=True)
    json.dump(out, open(c, 'w')); return out
LUA = """-- quad with a bending arm: RC7 is the bend, the script sends the matching motor factors and gains
local T = { %s }
local names = { %s }
local P = {}; for i, n in ipairs(names) do P[i] = Parameter(); assert(P[i]:init(n)) end
local function set(a)
  local k = 1; while k < #T - 1 and a > T[k + 1][1] do k = k + 1 end
  local f = math.max(0, math.min(1, (a - T[k][1]) / (T[k + 1][1] - T[k][1])))
  local g = function(i) return T[k][i + 1] + f * (T[k + 1][i + 1] - T[k][i + 1]) end
  local t = motor_factor_table()
  for m = 0, 3 do t:roll(m, g(4*m+1)); t:pitch(m, g(4*m+2)); t:yaw(m, g(4*m+3)); t:throttle(m, g(4*m+4)) end
  Motors_dynamic:load_factors(t)
  for i = 1, #names do P[i]:set(g(16 + i)) end
end
for i = 0, 3 do Motors_dynamic:add_motor(i, i + 1) end
set(0); assert(Motors_dynamic:init(4)); motors:set_frame_string("bending quad")
local function loop() set(%s); return loop, 40 end
return loop, 1000
"""
def script(knows): return LUA % (', '.join('{%s}' % ', '.join('%.6g' % x for x in [d]+f+v) for d, f, v in tunes()), ', '.join(f'"{k}"' for k in KEYS), '((rc:get_pwm(7) or 1000) - 1000) * 0.12' if int(knows) else '0')
class Bend:
    def __init__(self, s):
        self.s, self.af, self.d, self.rows = s, s.airframe, 0., []; af = self.af; f0 = af.step; G = np.arange(0, 121, 3.); I = []; C = []
        for g in G: m, c, i = physics.mass_properties(parse_spec(spec_(math.radians(g))), 0.); I.append(i); C.append(c)
        self.base = af._rotor_table; self.last = -9; cg0 = np.array(C[0])
        def step(pwm, dt):
            self.d = getattr(s, 'bend', max(0., (s.rc[6]-1000)*.12))
            if abs(self.d-self.last) > .05:
                self.last = self.d; k = self.d/3; j = int(min(len(G)-2, k)); f = k-j; af.inertia = I[j]+f*(I[j+1]-I[j]); af.inertia_inv = np.linalg.inv(af.inertia); af.cg = np.array(C[j]+f*(C[j+1]-C[j]))-cg0*0+af.cg_error
                m = spec_(math.radians(self.d))['motors'][0]; r = self.base[0]; af._rotor_table = ((*m['position_m'], *m['axis'], *r[6:]),)+self.base[1:]
            f0(pwm, dt)
            if not self.rows or af.time-self.rows[-1][0] > .0199: self.rows.append((af.time, self.d, *pwm[:4]))
        af.step = step
def fly(knows, inst, seed=3, rate=6., stop=118., tag=None):
    knows, inst, seed, rate, stop = int(knows), int(inst), int(seed), float(rate), float(stop); T = tunes(); p = predict(parse_spec(spec_(0.)))
    with sitl.Sitl(p.vehicle, R/'runs'/f'bend{inst}', p.values | {'FENCE_ENABLE': 0, 'FS_CRASH_CHECK': 0, 'FRAME_CLASS': 17, 'SCR_ENABLE': 1, 'SCR_HEAP_SIZE': 200000, 'ATC_ANGLE_MAX': 60, 'GUID_OPTIONS': 0}, script(knows), payload=0., speedup=4, instance=inst, rough=sitl.Rough(seed=seed, gust=.03, cg=.006)) as s:
        s.wait_ready(); s.mode('GUIDED'); s.pump(2); b = Bend(s); s.arm(); s.mav.mav.command_long_send(s.mav.target_system, s.mav.target_component, 22, 0, 0, 0, 0, 0, 0, 0, 4.); s.pump(until=lambda: s.alt > 3.7, timeout=40); s.pump(4)
        r = Rec(s); r.mark('go'); s.pump(2); d = 0.; t0 = s.airframe.time
        tick = lambda: s.rc.__setitem__(6, int(round(1000+min(stop, rate*(s.airframe.time-t0))/.12))); s.on_tick = tick; q = s.airframe
        tilt = lambda: math.degrees(math.acos(max(-1, min(1, 1-2*(q.quat[1]**2+q.quat[2]**2))))); nxt = 10
        while s.alt > .15 and s.airframe.time-t0 < stop/rate+8:
            s.pump(.05)
            if b.d >= nxt: print(f'{b.d:5.0f} deg  tilt {tilt():5.1f}  alt {s.alt:.2f}  pos {q.pos[0]:.2f} {q.pos[1]:.2f}  yaw rate {math.degrees(q.omega[2]):.0f}  rpm {np.round(q.rotor*9.55).astype(int)}', flush=True); nxt += 10
        r.mark('end'); print('ended at bend %.0f' % b.d, 'alt %.2f tilt %.0f' % (s.alt, tilt())); s.pump(2)
        w = np.array(b.rows); r.save(tag or f'bend_{"knows" if knows else "blind"}_{seed}', extra=lambda tt: {'bend': [round(float(x), 2) for x in np.interp(tt, w[:, 0], w[:, 1])]})
def snaps(knows, inst, seed=3, steps='30,60,90', gap=3., last='100,108,118', tag=None, snap=150.):
    'the arm is bent in quick jerks while it hovers; at the third stop it also flies 6 m away and back'
    knows, inst, seed = int(knows), int(inst), int(seed); p = predict(parse_spec(spec_(0.))); gap = float(gap)
    with sitl.Sitl(p.vehicle, R/'runs'/f'bend{inst}', p.values | {'FENCE_ENABLE': 0, 'FS_CRASH_CHECK': 0, 'FRAME_CLASS': 17, 'SCR_ENABLE': 1, 'SCR_HEAP_SIZE': 200000, 'ATC_ANGLE_MAX': 60, 'GUID_OPTIONS': 0, 'WPNAV_SPEED': 400}, script(knows), payload=0., speedup=8, instance=inst, rough=sitl.Rough(seed=seed, gust=.03, cg=.006)) as s:
        s.wait_ready(); s.mode('GUIDED'); s.pump(2); b = Bend(s); s.arm(); s.mav.mav.command_long_send(s.mav.target_system, s.mav.target_component, 22, 0, 0, 0, 0, 0, 0, 0, 3.); s.pump(until=lambda: s.alt > 2.8, timeout=40); s.pump(4)
        go = lambda n, e, u=3.: s.mav.mav.set_position_target_local_ned_send(0, s.mav.target_system, s.mav.target_component, 1, 0b100111111000, n, e, -u, 0, 0, 0, 0, 0, 0, 0, 0)
        q = s.airframe; tilt = lambda: math.degrees(math.acos(max(-1, min(1, 1-2*(q.quat[1]**2+q.quat[2]**2))))); goal = [0.]; f1 = q.step; d = [0.]
        def step(pwm, dt): d[0] += max(-snap*dt, min(snap*dt, goal[0]-d[0])); s.bend = d[0]; s.rc[6] = int(1000+d[0]/.12); f1(pwm, dt)
        q.step = step; r = Rec(s); r.mark('go'); s.pump(2)
        def bend(a, w):
            goal[0] = float(a); n0 = len(r.rows); r.mark(f'bend {a}'); t0 = s.airframe.time
            s.pump(until=lambda: s.alt < .12 or s.airframe.time-t0 > w, timeout=w+5); x = np.array(r.rows[n0:]); t = np.degrees(np.arccos(np.clip(1-2*(x[:, 5]**2+x[:, 6]**2), -1, 1)))
            print(f'  {a} deg: tilt max {t.max():.0f} end {tilt():.0f}, alt {(-x[:, 3]).min():.2f} to {(-x[:, 3]).max():.2f}, wander {np.hypot(np.ptp(x[:, 1]), np.ptp(x[:, 2])):.2f} m, spin max {np.degrees(abs(q.omega[2])):.0f}', flush=True); return s.alt > .12
        for a in steps.split(','): ok = bend(int(a), gap)
        if ok: r.mark('away'); go(6, 0); s.pump(4); go(0, 0); r.mark('back'); s.pump(4.5); r.mark('home'); print('  back at', q.pos.round(2), 'tilt %.0f' % tilt())
        for a in last.split(','):
            if ok: ok = bend(int(a), gap)
        r.mark('end'); s.pump(1.5); w = np.array(b.rows); r.save(tag or f'snap_{knows}_{seed}', extra=lambda tt: {'bend': [round(float(x), 2) for x in np.interp(tt, w[:, 0], w[:, 1])]})
if __name__ == '__main__':
    try: globals()[sys.argv[1]](*sys.argv[2:])
    except Exception: traceback.print_exc()
