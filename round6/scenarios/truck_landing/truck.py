import sys, os, time, math, socket; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
import sim
from mav import V
mode=sys.argv[1]; name='truck_'+mode
VT=float(sys.argv[2]) if len(sys.argv)>2 else 6.0
T0=70.0
sim.iris_model('d0', 9002)
mover=f'<mover model="truck" t0="{T0}" vmax="{VT}" acc="1.5" tstop="1e9" dec="2"/><udp port="9300" models="truck"/>'
world = sim.flight_world(sim.road()+sim.truck(x=-80), [('d0',(0,6,0.195,0,0,0))], ['d0','truck'], str(sim.W/'runs'/name/'poses.csv'), extra_plugins=mover)
sock=socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sock.bind(('127.0.0.1',9300)); sock.setblocking(False)
tr={'t':0,'x':-80,'y':0,'z':0,'vx':0}
def rd():
    while True:
        try: s=sock.recv(256).decode().split()
        except BlockingIOError: return
        t,x=float(s[0]),float(s[2])
        if t>tr['t']+1e-6: tr['vx']=0.7*tr['vx']+0.3*(x-tr['x'])/(t-tr['t'])
        tr.update(t=t,x=x,y=float(s[3]),z=float(s[4]))
def script(conns, rdir):
    v = V(conns[0],'d0'); v.streams(); v.ready(180)
    v.mode('GUIDED'); v.arm(90); v.cmd(22,0,0,0,0,0,0,8)
    v.wait(lambda: False, 8)
    # home (0,6) ENU -> NED origin at drone home. ENU(x,y)->NED(n=y-6, e=x)
    v.goto_ned(-6, 0, -8)
    while True:
        rd(); v.pump(0.02)
        if tr['t']>T0+6: break
    print('truck moving at sim', tr['t'], tr['x'], tr['vx'])
    if mode=='land':
        while True:
            rd(); v.pump(0.02)
            if tr['x']>-3.5: break
        v.mode('LAND'); t=time.time()
        while time.time()-t<20: rd(); v.pump(0.05)
    else:
        landed=False; t=time.time(); phase='chase'
        while time.time()-t<60:
            rd(); v.pump(0.02)
            n=v.ned()
            if not n: continue
            px=tr['x']+tr['vx']*0.05-1.2; vx=tr['vx']   # pad center at x-1.2
            bed=1.25+0.20
            alt_now=-n[2]
            err=math.hypot(n[1]-px, n[0]-(-6))
            if phase=='chase':
                tgt_alt=8.0 if err>3 else max(bed+0.05, alt_now-0.6)
                if err<0.6 and alt_now<bed+1.2: phase='final'
            if phase=='final': tgt_alt=bed-0.3
            v.posvel_ned(-6, px, -tgt_alt, 0, vx, 0.6 if phase=='final' else 0)
            if phase=='final' and alt_now<bed+0.12 and not landed:
                v.disarm(); landed=True; print('touchdown at sim', tr['t'], 'err', err); tl=time.time()
            if landed and time.time()-tl>8: break
sim.run(name, world, [dict(inst=0, xy=(0,6))], script)
