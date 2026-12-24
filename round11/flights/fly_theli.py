"""heli_tandem: two 0.95 m rotors, no tail rotor. LOITER on the sticks: hover, turn on the spot, forward, stop, sideways, a fast figure and land."""
from am import *
d = spec('heli_tandem'); p = predict(parse_spec(d))
x = {'PILOT_Y_RATE': 100, 'LOIT_SPEED_MS': 12, 'LOIT_ACC_MAX_M': 5, 'LOIT_ANG_MAX': 28}
with sitl.Sitl(p.vehicle, R/'runs/theli', p.values, p.script, payload=0.0, speedup=float(os.environ.get('SPEED', 3)), instance=int(os.environ.get('INST', 4)), rough=sitl.Rough(seed=4, gust=0.02)) as s:
    r = Rec(s)
    for k, v in x.items():
        try: s.set_params({k: v})
        except Exception as e: print('no', k, str(e)[:80])
    s.wait_ready(); s.mode('LOITER'); s.arm(); r.mark('armed'); s.rc[7] = 2000; s.pump(sitl.HELI_PARAMS['H_RSC_RUNUP_TIME'] + 2); r.mark('runup'); s.rc[2] = 1720; s.pump(until=lambda: s.alt > .1, timeout=30); r.mark('liftoff'); s.pump(until=lambda: s.alt > 3.2, timeout=60); s.rc[2] = 1500; s.pump(6); r.mark('hover')
    def st(ch, v, t, n): r.mark(n); s.rc[ch] = v; s.pump(t); s.rc[ch] = 1500
    st(3, 1900, 5, 'yaw right'); s.pump(2.5); st(3, 1100, 5, 'yaw left'); s.pump(3)
    st(1, 1150, 5, 'forward'); s.pump(4); st(0, 1850, 4, 'right'); s.pump(4); st(0, 1150, 4, 'left'); s.pump(4)
    r.mark('back'); s.rc[1] = 1850; s.pump(5); s.rc[1] = 1500; s.pump(5)
    r.mark('fast'); s.rc[1] = 1000; s.pump(4); s.rc[3] = 1950; s.pump(4.6); s.rc[3] = 1500; s.pump(3.2); s.rc[3] = 1950; s.pump(4.6); s.rc[3] = 1500; s.pump(2); s.rc[1] = 1500; s.pump(6); r.mark('stopped')
    s.rc[2] = 1360; s.pump(until=lambda: s.alt < .03, timeout=90); r.mark('touchdown'); s.rc[2] = 1000; s.pump(5); s.arm(False); s.rc[7] = 1000; s.pump(6); print(s.texts[-8:]); r.save('theli', 0)
