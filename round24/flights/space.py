"""A glider let go under a balloon at 35 km. Own physics (standard atmosphere, stall, Mach drag, wind with a jet stream) under ArduPlane's own autopilot, no motor, all the way to a landing.
python space.py fly <inst> [alt km] [stop: 'top' only the first two minutes]"""
from am import *; from fleet import *; import traceback, sys, time
G0 = 9.80665; RE = 6371000.
def atm(h):
    'US standard atmosphere 1976 up to 47 km: density, speed of sound'
    if h < 11000: T = 288.15-.0065*h; p = 101325*(T/288.15)**5.25588
    elif h < 20000: T = 216.65; p = 22632.1*math.exp(-(h-11000)/6341.62)
    elif h < 32000: T = 216.65+.001*(h-20000); p = 5474.89*(T/216.65)**-34.1632
    else: T = 228.65+.0028*(h-32000); p = 868.02*(T/228.65)**-12.2011
    return p/287.053/T, math.sqrt(1.4*287.053*T)
def wind(h):
    'from the west: a light breeze at the ground, 38 m/s in the jet stream at 11 km, turning light above 20 km'
    j = 38*math.exp(-((h-11000)/3800)**2); return (-3.*min(1, h/50+.4)*math.exp(-h/6000), j+2.*math.exp(-h/6000)-5*(1/(1+math.exp(-(h-22000)/1500))), 0.)
M_, S_, B_, C_ = 2.0, .42, 2.2, .19; I_ = (.16, .11, .25)
class World:
    def __init__(s, alt, n0=0., e0=0., cd0=.035):
        s.t = 0.; s.p = [n0, e0, -alt]; s.v = [0.]*3; s.q = (1., 0, 0, 0); s.w = [0.]*3; s.a = (0, 0, -G0); s.hang = True; s.rows = []; s.next = 0.; s.every = .02; s.cd0 = cd0; s.d = [0.]*3; s.brake = 0.; s.gust = [0.]*3; s.rng = np.random.default_rng(4); s.eas = s.tas = s.mach = s.al = 0.; s.gmax = 0.; s.down = False; s.rise = None; s.top = (350., 12.); s.up = (0., 0.)
    def step(s, pw, dt):
        pw = pw[0]; q = s.q; h = -s.p[2]; rho, c = atm(max(0., h)); W = wind(h)
        for i, k in enumerate((0, 1, 3)): u = (pw[k]-1500)/500*(1 if pw[k] > 800 else 0); s.d[i] += (max(-1, min(1, u))-s.d[i])*min(1, dt/.05)
        s.brake += (max(0., min(1., (pw[4]-1100)/800 if pw[4] > 800 else 0.))-s.brake)*min(1, dt/.3)   # airbrakes on the wing, the autopilot works them
        s.t += dt
        if s.hang:   # tied under the balloon: up from the ground dot (sped up, a real one takes about two hours) while the wind carries it east
            k = 0.
            if s.rise is not None: x = s.t-s.rise; T, r = s.top; k = max(0., min(1., x/r, (T+r-x)/r)); 
            v = [0., s.up[0]*k, -s.up[1]*k]; s.a = tuple((v[i]-s.v[i])/dt-(G0 if i == 2 else 0) for i in range(3)); s.p = [a+b*dt for a, b in zip(s.p, v)]; s.v = v; s.log(rho); return
        k = 1.2*math.exp(-h/1200)+.25*math.exp(-((h-11000)/3000)**2); r = s.rng.normal(size=3) if int(s.t*20) != int((s.t-dt)*20) else None
        if r is not None: s.gust = [g*.97+k*.24*float(x) for g, x in zip(s.gust, r)]
        va = qinv(q, [s.v[i]-W[i]-s.gust[i] for i in range(3)]); V = math.sqrt(va[0]**2+va[1]**2+va[2]**2)+1e-6; Q = .5*rho*V*V; al = math.atan2(va[2], va[0]); be = math.asin(max(-1, min(1, va[1]/V))); M = V/c
        cl_, sl = math.cos(al), math.sin(al); st = 1/(1+math.exp(-(abs(al)-.25)/.035)); CL = (1-st)*(.32+4.9*al)+st*2*sl*cl_*(1 if abs(al) < math.pi/2 else 1); x = max(0., M-.72); CD = .11*s.brake+s.cd0*(1+min(4., 30*x*x+3*x))+(1-st)*.045*CL*CL+st*1.9*sl*sl+.6*be*be
        p_, q_, r_ = s.w; hb, hc = B_/2/V, C_/2/V; de, da, dr = s.d[1]*.42, s.d[0]*.4, s.d[2]*.42; f1 = max(-.4, min(.4, al)); eff = 1-.6*st
        L, D = CL*Q*S_, CD*Q*S_; Y = -.45*be*Q*S_; f = (-D*cl_+L*sl, Y, -D*sl-L*cl_)
        m = [Q*S_*B_*(-.07*be-.48*p_*hb*(1-.7*st)+.08*r_*hb+.16*da*eff), Q*S_*C_*(.02-.75*f1-.9*(al-f1)*.5-14*q_*hc-1.1*(-de)*eff*1.), Q*S_*B_*(.085*be-.13*r_*hb-.03*p_*hb+.075*dr*eff-.008*da)]
        if h < .12:   # on the grass
            N = max(0., 900*(.12-h)+60*s.v[2]); sp = math.hypot(s.v[0], s.v[1]); fr = (-s.v[0]/max(sp, .1)*.35*N, -s.v[1]/max(sp, .1)*.35*N, -N); fb = qinv(q, fr); f = tuple(a+b for a, b in zip(f, fb)); e = qinv(q, (0, 0, 1)); m[0] -= 6*e[1]*min(1, N/10)-.6*p_; m[1] += 6*e[0]*min(1, N/10)-.6*q_; m[2] += -.8*r_
            if not s.down: s.down = True; print('touch', [round(x, 1) for x in s.p], 'v', round(sp, 1), round(s.v[2], 2), flush=True)
        g = G0*(RE/(RE+h))**2; s.a = (f[0]/M_, f[1]/M_, f[2]/M_); e = qrot(q, s.a); s.v = [s.v[0]+e[0]*dt, s.v[1]+e[1]*dt, s.v[2]+(e[2]+g)*dt]; s.p = [a+b*dt for a, b in zip(s.p, s.v)]; w = s.w; H = cross(w, (I_[0]*w[0], I_[1]*w[1], I_[2]*w[2])); s.w = [max(-30, min(30, w[i]+(m[i]-H[i])/I_[i]*dt)) for i in range(3)]; w = s.w
        dq = qmul(q, (0, w[0]*dt/2, w[1]*dt/2, w[2]*dt/2)); q = [q[i]+dq[i] for i in range(4)]; n = math.sqrt(sum(x*x for x in q)); s.q = tuple(x/n for x in q); s.tas, s.eas, s.mach, s.al = V, V*math.sqrt(rho/1.225), M, al; s.gmax = max(s.gmax, abs(s.a[2])/9.81); s.log(rho)
    def log(s, rho):
        if s.t >= s.next: s.next = s.t+s.every; s.rows.append((round(s.t, 3), *(round(x, 2) for x in s.p), *(round(x, 4) for x in s.q), *(round(x, 2) for x in s.v), round(s.tas, 2), round(s.eas, 2), round(s.mach, 3), round(s.a[2]/-9.81, 2), *(round(x, 3) for x in s.d), round(s.brake, 2)))
    def json(s, i, t): return body_json(t, s.w, s.a, s.p, s.q, s.v, ', "airspeed": %.4f' % (s.tas*s.K))
    K = 1.
from phys import qmul, qrot, qinv, cross
PAR = {'ARSPD_TYPE': 2, 'ARSPD_USE': 1, 'ARSPD_OPTIONS': 0, 'AIRSPEED_MIN': 10, 'AIRSPEED_CRUISE': 14, 'AIRSPEED_MAX': 24, 'SCALING_SPEED': 14, 'THR_MAX': 0, 'THR_FAILSAFE': 0, 'FS_LONG_ACTN': 0, 'FS_SHORT_ACTN': 0, 'TECS_OPTIONS': 1, 'TECS_SPDWEIGHT': 2, 'TECS_SINK_MAX': 60, 'TECS_LAND_SPDWGT': -1, 'TECS_LAND_ARSPD': 13, 'LAND_FLARE_SEC': 1.5, 'LAND_FLARE_ALT': 2, 'LAND_PITCH_DEG': 3, 'ROLL_LIMIT_DEG': 40, 'PTCH_LIM_MIN_DEG': -40, 'PTCH_LIM_MAX_DEG': 25, 'WP_LOITER_RAD': 120, 'NAVL1_PERIOD': 16, 'SCHED_LOOP_RATE': 100, 'KFF_RDDRMIX': .5, 'CRASH_DETECT': 0, 'LAND_DISARMDELAY': 0, 'RLL_RATE_P': .08, 'RLL_RATE_I': .1, 'RLL_RATE_FF': .3, 'PTCH_RATE_P': .1, 'PTCH_RATE_I': .15, 'PTCH_RATE_FF': .4, 'SERVO1_FUNCTION': 4, 'SERVO2_FUNCTION': 19, 'SERVO3_FUNCTION': 70, 'SERVO4_FUNCTION': 21, 'SERVO5_FUNCTION': 110, 'SERVO5_MIN': 1100, 'SERVO5_MAX': 1900, 'SERVO5_TRIM': 1100, 'THR_MIN': -100, 'TERRAIN_ENABLE': 0, 'TKOFF_THR_MINACC': 0, 'STALL_PREVENTION': 1, 'BATT_MONITOR': 0, 'RUDD_DT_GAIN': 0, 'EK3_SRC1_POSZ': 1, 'USE_REV_THRUST': 2, 'LAND_ABORT_THR': 0, 'WP_RADIUS': 60}
def mission(c, items):
    import pymavlink.dialects.v20.ardupilotmega as ml; m = c.mav; n = len(items); m.mav.mission_count_send(1, 1, n); t = time.time()
    while time.time()-t < 40:
        r = m.recv_match(type=['MISSION_REQUEST', 'MISSION_REQUEST_INT', 'MISSION_ACK'], blocking=True, timeout=5)
        if r is None: m.mav.mission_count_send(1, 1, n); continue
        if r.get_type() == 'MISSION_ACK': print('mission', r.type); return
        k = r.seq; cmd, p, (no, ea, al) = items[k]; la, lo = ll(no, ea); m.mav.mission_item_int_send(1, 1, k, 3 if k else 0, cmd, 0, 1, *p, int(la*1e7), int(lo*1e7), al)
LAT, LON = 48.0, 0.0
def ll(n, e): return LAT+n/111194.93, LON+e/111194.93/math.cos(math.radians(LAT))
SECS = 60; AH = 150; WH = 95; SEED = 4
def fly(inst=50, alt=35., only='', e0=40000., n0=0., *kv):
    alt = float(alt)*1000; [(globals().__setitem__(k.split('=')[0], float(k.split('=')[1])) if k.split('=')[0] in ('SECS', 'AH', 'WH', 'SEED') else PAR.__setitem__(k.split('=')[0], float(k.split('=')[1]))) for k in kv]; T0 = time.time(); w = World(0.); w.rng = np.random.default_rng(int(SEED)); w.every = 1.; w.up = (float(e0)/350, alt/350); f = Fleet(w, f'space{inst}', [(PAR, None)], int(inst), 200, rate=200, binary='arduplane', defaults='models/plane.parm', home=f'{LAT},{LON},0,0'); c = f.c[0]; M = []; c.rc = [1500, 1500, 1000, 1500, 1500, 1500, 1500, 1500]
    c.mav.mav.set_mode_send(1, 1, 0); f.ready(mode=5); c.mav.mav.command_int_send(1, 1, 0, 179, 0, 0, 0, 0, 0, 0, int(LAT*1e7), int(LON*1e7), 0.)
    f.pump(3); w.rise = w.t; f.pump(375, timeout=900); w.every = .02; w.rows = w.rows[-20:]; print('top', w.t, [round(x) for x in w.p]); A = (-900, 0, AH); mission(c, [(16, (0, 0, 0, 0), (0, 0, 0)), (31, (1, 90, 0, 1), A), (16, (0, 0, 0, 0), (-650, 0, WH)), (21, (0, 0, 0, 0), (0, 0, 0))]); f.pump(1); c.cmd(300, 1, 3); c.mav.mav.set_mode_send(1, 1, 10); f.pump(3); print('mode', c.modenum, c.armed, 'texts', c.texts[-6:])
    def show(x=''):
        v = c.last.get('VFR_HUD'); r, _ = atm(max(0, -w.p[2])); e = qrot(w.q, (1, 0, 0)); u = qrot(w.q, (0, 1, 0)); print(f'{w.t:8.1f} {x:7s} alt {-w.p[2]:8.1f} ({w.p[0]:.0f},{w.p[1]:.0f}) vz {-w.v[2]:.1f} tas {w.tas:.1f} ({w.tas*3.6:.0f} km/h) M{w.mach:.2f} eas {w.eas:.1f} hud {v.airspeed if v else 0:.1f} alt {v.alt if v else 0:.0f} pitch {math.degrees(math.asin(max(-1, min(1, -e[2])))):.0f} bank {math.degrees(math.asin(max(-1, min(1, u[2])))):.0f} aoa {math.degrees(w.al):.0f} est {math.degrees(c.last['ATTITUDE'].pitch) if 'ATTITUDE' in c.last else 0:.0f}/{math.degrees(c.last['ATTITUDE'].roll) if 'ATTITUDE' in c.last else 0:.0f} g {-w.a[2]/9.81:.1f} d {[round(x, 2) for x in w.d]} wp {c.last["MISSION_CURRENT"].seq if "MISSION_CURRENT" in c.last else ""}', flush=True)
    show('hang'); w.gmax = 0; w.hang = False; M.append((w.t, 'drop')); t0 = w.t
    for _ in range(int(SECS)): f.pump(1.); show()
    if not only:
        w.every = 1.; n = 0; low = False
        while not w.down and w.t-t0 < 20000:
            f.pump(1. if -w.p[2] < 400 else 60. if -w.p[2] > 3000 else 20.); w.every = 1. if -w.p[2] > 450 else .02; n += 1; show()
            if not low and -w.p[2] < 400: low = True; c.param('THR_MAX', 1); print('airbrakes on')
        M.append((w.t, 'touch')); [(f.pump(.5), show()) for _ in range(10)]
    print('wall', round(time.time()-T0), 'gmax', round(w.gmax, 1), c.texts[-8:]); json.dump({'marks': M, 'keys': 't n e d q0 q1 q2 q3 vn ve vd tas eas mach g ail ele rud brake', 'rows': w.rows}, open(R/f'data/space_{only}{inst}.json', 'w'), separators=(',', ':')); f.close()
if __name__ == '__main__':
    try: globals()[sys.argv[1]](*sys.argv[2:])
    except Exception: traceback.print_exc()
    os._exit(0)
