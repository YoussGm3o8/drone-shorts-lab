"""How few motors can ArduCopter fly on? Four, three, two, one: the same square in GUIDED for each, from ArduMorph's own tunes. Then the switch goes off on a drone with none.
python fly_fewest.py quad10 tricopter bicopter single"""
from am import *
from pymavlink import mavutil as mu
def goto(s, n, e, h, r=.6, timeout=40):
    M = mu.mavlink
    def send(): s.mav.mav.set_position_target_local_ned_send(0, s.mav.target_system, s.mav.target_component, M.MAV_FRAME_LOCAL_NED, 0b100111111000, n, e, -h, 0, 0, 0, 0, 0, 0, 0, 0)
    send(); s.pump(until=lambda: math.dist(s.airframe.pos, (n, e, -h)) < r and np.linalg.norm(s.airframe.vel) < .8, timeout=timeout)
for i, name in enumerate(sys.argv[1:] if __name__ == '__main__' else []):
    inst = int(os.environ.get('INST', 20)) + i; d = spec(name); p = predict(parse_spec(d)); v = p.values | {'GUID_OPTIONS': 0, 'WPNAV_SPEED': 600, 'WP_SPD': 6, 'WP_ACC': 3, 'FENCE_ENABLE': 0}
    print(name, 'low', p.low.mass if hasattr(p.low, 'mass') else '', [k for k in v if 'RAT_RLL' in k or 'ANG' in k])
    with sitl.Sitl(p.vehicle, R/f'runs/few_{name}', p.values, p.script, payload=0.0, speedup=float(os.environ.get('SPEED', 3)), instance=inst, rough=sitl.Rough(seed=5, gust=0.02)) as s:
        r = Rec(s); s.takeoff(4); r.mark('hover'); s.mode('LOITER'); s.pump(2); s.mode('GUIDED'); r.mark('go')
        for n, e in ((14, 0), (14, 9), (0, 9), (0, 0)): goto(s, n, e, 4); r.mark(f'wp {n} {e}')
        s.mode('ALT_HOLD'); s.rc[0] = 1800; r.mark('stick'); s.pump(.7); s.rc[0] = 1200; s.pump(.7); s.rc[0] = 1500; s.pump(1.5); s.mode('LOITER'); s.pump(3); r.mark('land'); touchdown(s, r); print(s.texts[-5:]); r.save(f'few_{name}')
