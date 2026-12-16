import sys, os, time, math; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
import sim
from mav import V
mode = sys.argv[1]; name = 'spoofH_' + mode
RTF = 2.0
sim.iris_model('d0', 9002)
trees = ''.join(sim.crown_tree(f'ct{i}', x, y, s) for i, (x, y, k, s) in enumerate(sim.SPOOF_TREES))
world = sim.flight_world(trees, [('d0', (0, 0, 0.195, 0, 0, 0))], ['d0'], str(sim.W/'runs'/name/'poses.csv'), rtf=RTF)
DEG = 1 / (111320 * math.cos(math.radians(45.5048)))
def script(conns, rd):
    v = V(conns[0], 'd0'); v.streams()
    v.ready(180); v.setp('SIM_GPS1_GLTCH_Y', 0.0)
    v.mode('GUIDED'); v.arm(); v.takeoff(6); v.goto_ned(0, 0, -6)
    v.wait(lambda: False, 4)
    t0 = time.time(); T = 45 if mode == 'jump' else 40
    print('spoof start boot', v.boot_s(), flush=True)
    while time.time() - t0 < T / RTF:
        st = (time.time() - t0) * RTF
        off = (40.0 if st > 3 else 0.0) if mode == 'jump' else max(0.0, st - 3) * 1.0
        v.c.mav.param_set_send(v.c.target_system, v.c.target_component, b'SIM_GPS1_GLTCH_Y', off * DEG, 9)
        v.goto_ned(0, 0, -6)
        v.pump(0.1)
        v.rec.append(dict(mavpackettype='SPOOF', off=off, _bt=v.boot_s(), _wall=time.time()))
sim.run(name, world, [dict(inst=0)], script)
