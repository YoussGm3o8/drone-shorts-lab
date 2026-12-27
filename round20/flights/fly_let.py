"""Fly the letters: arm, climb, hover, a hop, a full turn, a slide to the side and back, a nod forward, land. python fly_let.py ABC... """
import pickle, copy, dataclasses, traceback
from multiprocessing import Pool
from am import *
from pymavlink import mavutil as mu
M = mu.mavlink
def fly(o):
    ch, d, veh, val, scr, _ = o; W = R/'runs'/f'let_{ch}'
    try:
        with sitl.Sitl(veh, W, val | {'FENCE_ENABLE': 0, 'FS_CRASH_CHECK': 0, 'GUID_OPTIONS': 0, 'WPNAV_SPEED': 400, 'WP_SPD_UP': 3.5, 'WP_ACC_Z': 4, 'PILOT_SPD_UP': 3.5, 'PILOT_ACC_Z': 5}, scr, payload=0.0, speedup=5, instance=60 + 'ABCDEFGHIJKLMNOPQRSTUVWXYZ1'.index(ch), rough=sitl.Rough(seed=500+ord(ch), gust=.25)) as s:
            s.wait_ready(); s.mode('ALT_HOLD'); s.pump(3)
            if ch == 'I':  # the real layout: no sideways leverage at all
                af = s.airframe; af._rotor_table = tuple((x[0], 0.0, *x[2:]) for x in af._rotor_table)
            s.arm(); r = Rec(s); T0 = s.airframe.time; r.mark('go'); t = lambda: s.airframe.time - T0; s.rc[2] = 1500
            def aim(n, e, h, yaw=0.): s.mav.mav.set_position_target_local_ned_send(0, s.mav.target_system, s.mav.target_component, M.MAV_FRAME_LOCAL_NED, 0b100111111000, n, e, -h, 0, 0, 0, 0, 0, 0, yaw, 0)
            def to(x): s.pump(until=lambda: t() > x, timeout=x+30)
            s.pump(1.0); s.rc[2] = 1950; s.pump(until=lambda: t() > 4 or s.alt > 1.9, timeout=8); s.rc[2] = 1500; s.mode('GUIDED'); aim(0, 0, 3); r.mark('hover')
            to(9); aim(0, 0, 4.6); r.mark('hop'); to(10.3); aim(0, 0, 3); to(14); r.mark('turn')
            for k in range(1, 41): aim(0, 0, 3, wrap(2*math.pi*k/40)); s.pump(.1)
            to(20); aim(0, 1.8, 3); r.mark('side'); to(21.6); aim(0, -1.8, 3); to(23.8); aim(0, 0, 3); to(27); aim(1.5, 0, 3); r.mark('nod'); to(28.5); aim(0, 0, 3); to(33); s.mode('ALT_HOLD'); r.mark('land'); s.rc[2] = 1300; s.pump(until=lambda: s.alt < .7, timeout=20); s.rc[2] = 1400; s.pump(until=lambda: s.alt < .03 or t() > 44, timeout=20); s.rc[2] = 1000; s.pump(2); s.arm(False); s.pump(1.5); r.mark('end')
            r.save(f'let/{ch}')
        return ch, 'ok', max(abs(x) for x in np.array(r.rows)[:, 1]), [x for x in s.texts][-3:]
    except Exception as e:
        try: r.mark('error'); r.save(f'let/{ch}')
        except Exception as e2: print(repr(e2))
        return ch, repr(e)[:300]
if __name__ == '__main__':
    ok = {o[0]: o for o in pickle.load(open(R/'data/let/specs.pkl', 'rb')) if o[2] is not None}; ok['I'] = pickle.load(open(R/'data/let/I.pkl', 'rb'))
    with Pool(int(os.environ.get('J', 3))) as po:
        for r in po.imap_unordered(fly, [ok[c] for c in sys.argv[1]]): print(*r, flush=True)
