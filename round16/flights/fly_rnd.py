"""Fly the first 100 accepted drones of rnd_gen.py: 'stock' = ArduCopter's default settings with the same motor mixer, 'am' = ArduMorph's settings.
Same sticks and targets for everyone: arm, climb, hover, a wave, a quick roll/pitch wiggle, down. python fly_rnd.py stock|am from to"""
import pickle, shutil, traceback
from multiprocessing import Pool
from am import *
from pymavlink import mavutil as mu
KEEP = ('FRAME_CLASS', 'SCR_ENABLE', 'SCR_HEAP_SIZE', 'MOT_BAT_VOLT_MAX', 'MOT_BAT_VOLT_MIN')
def fly(a):
    kind, i, (seed, d, veh, val, scr, _) = a; W = R/'runs'/f'rnd{os.getpid()}'
    if (R/f'data/rnd/{kind}{i:03d}.json').exists(): return i, 'done'
    if kind == 'stock': val = {k: val[k] for k in KEEP if k in val}; scr = scr.split('local KEY = 73')[0]
    try:
        with sitl.Sitl(veh, W, val | {'FENCE_ENABLE': 0, 'LOG_BITMASK': 0, 'FS_CRASH_CHECK': 0, 'LOG_BACKEND_TYPE': 0}, scr, payload=0.0, speedup=6, instance=20 + int(os.environ.get('OFF', 0)) + (os.getpid() % 40), rough=sitl.Rough(seed=1000+i, gust=.03)) as s:
            s.wait_ready(); s.mode('ALT_HOLD'); s.pump(3); s.arm(); r = Rec(s); T0 = s.airframe.time; r.mark('go'); t = lambda: s.airframe.time - T0; s.rc[2] = 1500
            M = mu.mavlink
            def aim(h): s.mav.mav.set_position_target_local_ned_send(0, s.mav.target_system, s.mav.target_component, M.MAV_FRAME_LOCAL_NED, 0b100111000111 if False else 0b100111111000, 0, 0, -h, 0, 0, 0, 0, 0, 0, 0, 0)
            lag = (i % 10) * .22
            s.pump(1.0); s.rc[2] = 1800; s.pump(until=lambda: t() > 2.6 or s.alt > 2.6, timeout=8); s.rc[2] = 1500; s.mode('GUIDED'); aim(4.0); r.mark('hover')
            s.pump(until=lambda: t() > 10, timeout=20); s.pump(until=lambda: t() > 10 + lag, timeout=20); aim(6.2); s.pump(1.5); aim(4.0)
            s.pump(until=lambda: t() > 17, timeout=20); s.mode('ALT_HOLD'); r.mark('wiggle')
            for ch, v in ((0, 1800), (0, 1200), (0, 1500), (1, 1800), (1, 1200), (1, 1500)): s.rc[ch] = v; s.pump(.55)
            s.mode('GUIDED'); aim(4.0); r.mark('hold'); s.pump(until=lambda: t() > 27, timeout=20); r.mark('end')
            r.save(f'rnd/{kind}{i:03d}')
        o = json.load(open(R/f'data/rnd/{kind}{i:03d}.json')); o['txt'] = [x for x in s.texts][-12:]; json.dump(o, open(R/f'data/rnd/{kind}{i:03d}.json', 'w'), separators=(',', ':'))
        return i, 'ok'
    except Exception as e:
        try: r.mark('error'); r.save(f'rnd/{kind}{i:03d}')
        except Exception as e2: print(repr(e2))
        return i, repr(e)[:300]
if __name__ == '__main__':
    kind, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ok = [o for o in pickle.load(open(R/'data/rnd/specs.pkl', 'rb')) if o[2] is not None][:100]
    with Pool(int(os.environ.get('J', 4))) as po:
        for r in po.imap_unordered(fly, [(kind, i, ok[i]) for i in range(a, min(b, len(ok)))]): print(*r, flush=True)
