import sys, os, time, math; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
import sim
from mav import V
tag=sys.argv[1]; fz=float(sys.argv[2]); fx=float(sys.argv[3]); tx=float(sys.argv[4]); name='throw_'+tag
TK=62.0
sim.iris_model('d0', 9002)
kick=f'<push model="d0" t0="{TK}" t1="{TK+0.25}" fx="{fx}" fy="0" fz="{fz}" tx="{tx}" ty="{tx*0.5}" tz="0.05"/>'
world = sim.flight_world('', [('d0',(0,0,0.195,0,0,0))], ['d0'], str(sim.W/'runs'/name/'poses.csv'), extra_plugins=kick)
def script(conns, rd):
    v = V(conns[0],'d0'); v.streams(); v.ready(180)
    print(v.mode('THROW')); print('arm', v.arm(90))
    t=time.time()
    while time.time()-t<40:
        v.pump(0.1)
sim.run(name, world, [dict(inst=0)], script)
