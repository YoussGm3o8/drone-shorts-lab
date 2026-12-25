"""Jump jet (specs/jet.toml) on stock ArduPlane 4.7.3: straight up, a spin, three bows, away on the wings, a fast pass, back home by QRTL."""
from amx import *
d = spec(str(R/'specs/jet.toml')); p = predict(parse_spec(d)); sp = float(os.environ.get('SPEED', 6))
P = {'Q_RTL_MODE': 0, 'Q_RTL_ALT': 14, 'Q_LAND_FINAL_SPD': .7, 'Q_LAND_FINAL_ALT': 4, 'Q_WP_SPD_DN': 2.0, 'Q_PLT_Y_RATE': 90, 'TKOFF_THR_MAX': 100, 'THR_MAX': 100, 'RTL_ALTITUDE': 25, 'FBWB_CLIMB_RATE': 6, 'ROLL_LIMIT_DEG': 60, 'TECS_CLMB_MAX': 8}
with sitl.Sitl(p.vehicle, R/'runs/jet', p.values, p.script, payload=0.0, speedup=sp, instance=110, rough=sitl.Rough(seed=5, gust=.02)) as s:
    r = RecX(s); s.wait_ready(); s.pump(2)
    for k, v in P.items():
        try: s.set_params({k: v})
        except Exception as e: print('no', k, str(e)[:80])
    def yaw(deg):
        h = lambda: math.degrees(math.atan2(2*(s.airframe.quat[0]*s.airframe.quat[3]+s.airframe.quat[1]*s.airframe.quat[2]), 1-2*(s.airframe.quat[2]**2+s.airframe.quat[3]**2))); st = [h(), 0.]
        def go(): x = h(); st[1] += (x-st[0]+180) % 360-180; st[0] = x; return abs(st[1]) > deg-12
        s.pump(until=go, timeout=20)
    s.pump(8); s.mode('QLOITER'); s.rc[2] = 1000; s.arm(); r.mark('armed'); s.pump(2); s.rc[2] = 1750; s.pump(until=lambda: s.alt > 3.4, timeout=30); s.rc[2] = 1500; r.mark('hover'); s.pump(3)
    s.rc[3] = 1950; r.mark('spin'); yaw(355); s.rc[3] = 1500; r.mark('spun'); s.pump(1.5)
    for k in range(2): s.mode('QHOVER'); s.rc[1] = 1000; r.mark('bow'); s.pump(.95); s.rc[1] = 1900; s.pump(.75); s.rc[1] = 1500; s.mode('QLOITER'); s.pump(2.4)
    r.mark('go'); s.rc[1] = s.rc[2] = 1500; s.mode('FBWB'); s.pump(4)
    P = Pilot(s, 1.0); P.to(330, 60, 45, 60); r.mark('turn'); P.to(200, 230, 45, 60); P.to(-120, 160, 25, 60); P.to(-230, 0, 17, 60); r.mark('line'); s.rc[2] = 2000; P.to(-60, 6, 15, 25); P.to(40, 6, 15, 25); r.mark('pass'); P.to(260, 6, 30, 50); s.rc[2] = 1500; P.to(260, 200, 40, 60); P.to(0, 230, 40, 60); P.to(-180, 120, 30, 60); P.off(); r.mark('home'); s.mav.set_mode(21)
    n = len(s.texts); s.pump(until=lambda: s.alt < .02 or s.sim_time > 400, timeout=150); r.mark('down'); s.pump(3); print(s.texts[n:]); r.save('jet')
