import sys, os, time, math; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
import sim
from mav import V
tag=sys.argv[1]; spd=float(sys.argv[2]); acc=float(sys.argv[3]); jerk=float(sys.argv[4]); name='slungH_'+tag
H=3.7
sim.slung_model('d0', 9002, hang=True)
stand = ''.join(sim.box(f'stand{i}', (0.7, 0.2, 0.06), (0, s*0.28, H-0.03, 0, 0, 0), (0.3, 0.32, 0.36)) +
                sim.box(f'pole{i}', (0.08, 0.08, H-0.06), (0, s*0.33, (H-0.06)/2, 0, 0, 0), (0.3, 0.32, 0.36)) for i, s in ((0,1),(1,-1)))
world = sim.flight_world(stand, [('d0',(0,0,H+0.195,0,0,0))], ['d0'], str(sim.W/'runs'/name/'poses.csv'), rtf=2.0)
def script(conns, rd):
    v = V(conns[0],'d0'); v.streams(); v.ready(180)
    v.setp('WP_SPD', spd); v.setp('WP_ACC', acc); v.setp('WP_JERK', jerk)
    v.mode('GUIDED'); print('arm', v.arm(90))
    v.cmd(22,0,0,0,0,0,0,4)
    v.wait(lambda: False, 14)
    v.goto_ned(0,35,-4)
    v.wait(lambda: False, 22)
    print('end', v.ned(), v.get('HEARTBEAT').custom_mode, v.armed())
sim.run(name, world, [dict(inst=0)], script)
