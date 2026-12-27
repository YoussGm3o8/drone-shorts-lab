"""A quad that folds its arms along the body in flight. ArduMorph makes a tune for each arm angle, a small Lua script on the autopilot blends them and reloads the motor mixer 25 times a second.
python fold.py hover|gaps"""
from am import *; from dataclasses import replace; from ardumorph import physics, aero; from pymavlink import mavutil; import traceback
HX, HY, LA, PROP = .07, .045, .20, .254          # hinge of each arm (m, forward and out), arm length, prop diameter
A0, A1 = math.radians(35), math.radians(103)     # arm angle, 0 = straight out, 90 = along the body
xy = lambda a: (HX + LA*math.sin(a), HY + LA*math.cos(a)); width = lambda a: 2*abs(xy(a)[1]) + PROP
def spec_(a):
    x, y = xy(a); return {'name': 'fold', 'mass': {'min_kg': 1.75, 'max_kg': 1.80, 'arm_kg': .07, 'body_size_m': [.24, .08, .07], 'payload_position_m': [0, 0, 0], 'payload_size_m': [.03, .03, .03]}, 'battery': {'cells': 6, 'mass_kg': .45, 'position_m': [0, 0, .03], 'size_m': [.14, .045, .045]},
        'motor': {'kv': 700, 'mass_kg': .07, 'stator_diameter_mm': 28, 'stator_height_mm': 8}, 'prop': {'diameter_in': 10, 'pitch_in': 4.5, 'blades': 2, 'mass_kg': .014}, 'motors': [{'position_m': [x, y, -.03], 'spin': 'ccw'}, {'position_m': [-x, -y, -.03], 'spin': 'ccw'}, {'position_m': [x, -y, .03], 'spin': 'cw'}, {'position_m': [-x, y, .03], 'spin': 'cw'}]}
KEYS = [f'ATC_RAT_{a}_{t}' for a in ('RLL', 'PIT', 'YAW') for t in 'PID'] + ['ATC_ANG_RLL_P', 'ATC_ANG_PIT_P', 'ATC_ANG_YAW_P', 'ATC_ACC_R_MAX', 'ATC_ACC_P_MAX']
def tunes():
    c = R/'data'/'fold_tunes.json'
    if c.exists(): return json.load(open(c))
    out = []
    for y in (.209, .16, .12, .09, .065, .045, .03, .02):
        a = math.acos((y-HY)/LA)
        try: v = predict(parse_spec(spec_(a))).values; out.append((a, [float(v[k]) for k in KEYS])); print('tune at width %.0f cm' % (100*width(a)), 'roll P %.4f angle P %.1f  pitch P %.4f' % (v['ATC_RAT_RLL_P'], v['ATC_ANG_RLL_P'], v['ATC_RAT_PIT_P']), flush=True)
        except Exception as e: print('no tune at %.0f cm:' % (100*width(a)), str(e)[:200], flush=True)
    json.dump(out, open(c, 'w')); return out
LUA = """-- folding quad: RC7 sets the arm angle, the script sends the matching motor factors and gains
local HX, HY, L, A0, A1, RATE = %s
local T = { %s }
local names = { %s }
local P = {}; for i, n in ipairs(names) do P[i] = Parameter(); assert(P[i]:init(n)) end
local a = A0
local S = {{1, 1, 1}, {-1, -1, 1}, {1, -1, -1}, {-1, 1, -1}}   -- front, right, yaw of each motor
local function mix()
  local f = motor_factor_table(); local y = HY + L * math.cos(a); local r = y >= 0 and 0.5 or -0.5
  for i, s in ipairs(S) do f:roll(i - 1, -s[2] * r); f:pitch(i - 1, s[1] * 0.5); f:yaw(i - 1, s[3] * 0.5); f:throttle(i - 1, 1) end
  Motors_dynamic:load_factors(f)
end
for i = 0, 3 do Motors_dynamic:add_motor(i, i + 1) end
mix(); assert(Motors_dynamic:init(4)); motors:set_frame_string("folding quad")
local function gains()
  local k = 1; while k < #T - 1 and a > T[k + 1][1] do k = k + 1 end
  local f = math.max(0, math.min(1, (a - T[k][1]) / (T[k + 1][1] - T[k][1])))
  for i = 1, #names do P[i]:set(T[k][i + 1] + f * (T[k + 1][i + 1] - T[k][i + 1])) end
end
local function loop()
  local w = rc:get_pwm(7) or 1000; local g = A0 + (A1 - A0) * math.max(0, math.min(1, (w - 1000) / 1000)); local d = RATE * 0.04
  a = a + math.max(-d, math.min(d, g - a)); mix(); gains(); return loop, 40
end
return loop, 1000
"""
RATE = math.radians(260)
def lua(T): return LUA % (', '.join('%.6g' % x for x in (HX, HY, LA, A0, A1, RATE)), ', '.join('{%s}' % ', '.join('%.6g' % x for x in [a]+v) for a, v in T), ', '.join(f'"{k}"' for k in KEYS))
class Fold:
    'moves the arms of the plant: same servo rate, motor positions, inertia, and the lower prop of an overlapping pair loses up to a quarter of its thrust'
    def __init__(self, s, veh):
        self.s, self.af, self.a, self.rows = s, s.airframe, A0, []; af = self.af; f0 = af.step; self.G = np.linspace(A0, A1, 60); I = []
        for g in self.G: sp = parse_spec(spec_(g)); I.append(physics.mass_properties(sp, 0.)[2])
        self.I = np.array(I); self.base = af._rotor_table; self.i = -1
        def step(pwm, dt):
            g = A0 + (A1-A0)*min(1, max(0, (s.rc[6]-1000)/1000)); d = RATE*dt; self.a += max(-d, min(d, g-self.a)); i = int(round((self.a-A0)/(A1-A0)*400))
            if i != self.i:
                self.i = i; x, y = xy(self.a); k = min(59, max(0, (self.a-A0)/(A1-A0)*59)); j = min(58, int(k)); af.inertia = self.I[j]+(k-j)*(self.I[j+1]-self.I[j]); af.inertia_inv = np.linalg.inv(af.inertia)
                u = min(1, 2*abs(y)/PROP); ov = 2/math.pi*(math.acos(u)-u*math.sqrt(1-u*u)); loss = 1-.25*ov
                af._rotor_table = tuple((sx*x, sy*y, *r[2:6], r[6]*(1 if n < 2 else loss), *r[7:]) for n, (r, (sx, sy)) in enumerate(zip(self.base, ((1, 1), (-1, -1), (1, -1), (-1, 1)))))
            f0(pwm, dt)
        af.step = step
    def width(self): return width(self.a)
def rcfor(w): y = (w-PROP)/2; return int(round(1000+1000*(math.acos((y-HY)/LA)-A0)/(A1-A0)))
def goto(s, n, e, up, yaw=0.): s.mav.mav.set_position_target_local_ned_send(0, s.mav.target_system, s.mav.target_component, 1, 0b100111111000, n, e, -up, 0, 0, 0, 0, 0, 0, yaw, 0)
def start(inst, rough, speedup=4, extra={}):
    T = tunes(); p = predict(parse_spec(spec_(A0))); s = sitl.Sitl(p.vehicle, R/'runs'/f'fold{inst}', p.values | {'FENCE_ENABLE': 0, 'FS_CRASH_CHECK': 0, 'FRAME_CLASS': 17, 'SCR_ENABLE': 1, 'SCR_HEAP_SIZE': 200000, 'GUID_OPTIONS': 0, 'WPNAV_SPEED': 150, 'SIM_GPS1_GLTCH_X': 0} | extra, lua(T), payload=0., speedup=speedup, instance=inst, rough=rough); return s, p
def hover():
    s, p = start(30, sitl.Rough(seed=3, gust=.03))
    with s:
        s.wait_ready(); s.mode('GUIDED'); s.pump(2); f = Fold(s, p.vehicle); s.arm(); s.takeoff(3) if False else s.mav.mav.command_long_send(s.mav.target_system, s.mav.target_component, 22, 0, 0, 0, 0, 0, 0, 0, 3.); s.pump(until=lambda: s.alt > 2.7, timeout=40); s.pump(3); r = Rec(s); r.mark('hover'); af = s.airframe
        for w in (.66, .60, .50, .42, .36, .32, .30, .28, .27, .26, .255):
            s.rc[6] = rcfor(w); s.pump(1.5); n0 = len(r.rows); s.pump(until=lambda: s.alt < .3, timeout=8) if False else s.pump(6)
            a = np.array(r.rows[n0:]); tilt = np.degrees(np.arccos(np.clip(1-2*(a[:, 5]**2+a[:, 6]**2), -1, 1))); print('width %.1f cm (asked %.1f)' % (100*f.width(), 100*w), 'lever %.1f cm' % (100*xy(f.a)[1]), 'tilt max %.1f rms %.2f' % (tilt.max(), np.sqrt((tilt**2).mean())), 'side wander %.1f cm' % (100*np.ptp(a[:, 2])), 'alt %.2f' % s.alt, flush=True)
            if s.alt < .3 or tilt.max() > 60: r.mark('fell'); break
        r.save('fold_hover')
GATES = ((8, .55, .47, 1.5), (15, .45, .37, 1.5), (22, .36, .295, 1.5))   # north, gap, folded width, speed
def takeoff(s, h=1.6):
    s.wait_ready(); s.mode('GUIDED'); s.pump(2); f = Fold(s, None); s.arm(); s.mav.mav.command_long_send(s.mav.target_system, s.mav.target_component, 22, 0, 0, 0, 0, 0, 0, 0, h); s.pump(until=lambda: s.alt > h-.2, timeout=40); return f
class Carrot:
    'position and speed target that slides along the course, sent at the telemetry rate'
    def __init__(self, s, h): self.s, self.x, self.v, self.goal, self.h, self.t, self.on = s, 0., 0., 0., h, s.airframe.time, True; s.on_tick = self.tick
    def tick(self):
        if not self.on: return
        s = self.s; t = s.airframe.time; dt = min(.2, t-self.t); self.t = t; self.v += max(-1.2*dt, min(1.2*dt, self.goal-self.v)); self.x += self.v*dt
        s.mav.mav.set_position_target_local_ned_send(0, s.mav.target_system, s.mav.target_component, 1, 0b100111000000, self.x, 0, -self.h, self.v, 0, 0, 0, 0, 0, 0, 0)
def gaps(seed=3, wlast=.258, vlast=3.0, dash=0, inst=31):
    s, p = start(int(inst), sitl.Rough(seed=int(seed), gust=.02, cg=.006), 8); tag = f'fold_{"dash" if int(dash) else "gaps"}'
    with s:
        f = takeoff(s); s.pump(3); r = Rec(s); W = []; af = s.airframe; f1 = af.step
        def st(pwm, dt): f1(pwm, dt); W.append((af.time, f.a)) if not W or af.time-W[-1][0] > .019 else None
        af.step = st; r.mark('go'); c = Carrot(s, 1.6); X = lambda: af.pos[0]
        if not int(dash):
            for x, g, w, v in GATES: c.goal = v; s.pump(until=lambda: X() > x-2.0, timeout=30); s.rc[6] = rcfor(w); s.pump(until=lambda: X() > x+.75, timeout=30); r.mark(f'gate {g}'); s.rc[6] = 1000
            s.pump(until=lambda: X() > 25, timeout=20); c.goal = 0; s.pump(3); r.mark('last'); s.rc[6] = rcfor(float(wlast)); s.pump(until=lambda: s.alt < .15, timeout=14) if True else 0
            r.mark('fell'); s.pump(1.5)
        else:
            c.goal = float(vlast); s.pump(until=lambda: X() > 8-.47-.29*af.vel[0], timeout=30); r.mark('fold'); s.rc[6] = rcfor(float(wlast)); s.pump(until=lambda: X() > 8+.40, timeout=5); r.mark('through'); s.rc[6] = 1000; s.pump(1.5); c.goal = 0; s.pump(5); r.mark('end')
        w = np.array(W); r.save(tag+f'_{seed}', extra=lambda tt: {'fold': [round(float(x), 4) for x in np.interp(tt, w[:, 0], w[:, 1])]})
        a = np.array(r.rows); wa = np.interp(a[:, 0], w[:, 0], w[:, 1])
        for x, g in ([(8, .28)] if int(dash) else [(G[0], G[1]) for G in GATES]):
            k = np.where(abs(a[:, 1]-x) < .55)[0]; lo, hi = 9, -9
            for i in k:
                M = mat(a[i, 4:8]); X_, Y = xy(wa[i])
                for sx, sy, z in ((1, 1, -.03), (-1, -1, -.03), (1, -1, .03), (-1, 1, .03)):
                    pt = a[i, 1:4]+M@np.array([sx*X_, sy*Y, z]); half = PROP/2*math.hypot(M[1, 0], M[1, 1])
                    if abs(pt[0]-x) < .15+PROP/2: lo, hi = min(lo, pt[1]-half), max(hi, pt[1]+half)
            print(f'gate at {x} m gap {g*100:.0f} cm: width {100*width(wa[k].max()):.1f} swept {100*(hi-lo):.1f} cm, middle {100*(hi+lo)/2:.1f} cm', flush=True)
        t = np.degrees(np.arccos(np.clip(1-2*(a[:, 5]**2+a[:, 6]**2), -1, 1))); print('tilt max %.0f' % t.max(), 'roll max %.0f' % np.degrees(np.abs(np.arctan2(2*(a[:,4]*a[:,5]+a[:,6]*a[:,7]),1-2*(a[:,5]**2+a[:,6]**2)))).max(), 'end alt %.2f' % s.alt, 'y range', a[:, 2].min().round(2), a[:, 2].max().round(2))
if __name__ == '__main__':
    try: globals()[sys.argv[1]](*sys.argv[2:])
    except Exception: traceback.print_exc()
