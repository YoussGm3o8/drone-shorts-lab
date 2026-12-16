import sys, os, time, math, threading; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
import sim
from mav import V
from pymavlink import mavutil
M=mavutil.mavlink
avd = sys.argv[1]=='1'; DZ=float(sys.argv[2]); name='midair_'+sys.argv[1]
RTF=1.0
sim.iris_model('d0', 9002); sim.iris_model('d1', 9012)
world = sim.flight_world('', [('d0',(-30,0,0.195,0,0,0)),('d1',(30,0,0.195,0,0,3.14159))], ['d0','d1'], str(sim.W/'runs'/name/'poses.csv'), rtf=RTF)
pf = sys.argv[3] if len(sys.argv)>3 else str(sim.W/'params'/('avoid.parm' if avd else 'no_avoid.parm'))
def relay(src, dst, icao):
    g = src.get('GLOBAL_POSITION_INT')
    if not g: return
    hdg = (math.degrees(math.atan2(g.vy, g.vx)) % 360)
    dst.c.mav.adsb_vehicle_send(icao, g.lat, g.lon, 1, g.alt, int(hdg*100), int(math.hypot(g.vx,g.vy)), int(-g.vz), b'DRONE%d'%icao, 14, 0, 0x1F, 1200)
def script(conns, rd):
    a = V(conns[0],'d0'); b = V(conns[1],'d1')
    for v in (a,b): v.streams()
    for v in (a,b): v.ready(180)
    for v in (a,b): v.mode('GUIDED')
    for v in (a,b): v.arm()
    a.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,10); b.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,10+DZ)
    t=time.time()
    while time.time()-t<15:
        a.pump(0.05); b.pump(0.05); relay(a,b,101); relay(b,a,102)
    a.goto_ned(0,65,-10); b.goto_ned(0,-65,-10-DZ)
    t=time.time(); 
    while time.time()-t<25:
        a.pump(0.05); b.pump(0.05); relay(a,b,101); relay(b,a,102)
        for v in (a,b):
            h=v.get('HEARTBEAT'); c=v.get('COLLISION')
            key=(h.custom_mode, c.threat_level if c else -1, c.action if c else -1)
            if getattr(v,'last',None)!=key: print(v.name, round(time.time()-t,2), 'mode',key); v.last=key
            if c and v.name=='d0' and int((time.time()-t)*10)%5==0: print('  coll', round(time.time()-t,2), c.threat_level, round(c.time_to_minimum_delta,2), round(c.horizontal_minimum_delta,2), round(c.altitude_minimum_delta,2), 'ned', [round(x,1) for x in v.ned()])
        for v,tgt in ((a,(0,65,-10)),(b,(0,-65,-10-DZ))):
            h=v.get('HEARTBEAT')
            if h and h.custom_mode==4: v.goto_ned(*tgt)
    print('modes', a.get('HEARTBEAT').custom_mode, b.get('HEARTBEAT').custom_mode)
sim.run(name, world, [dict(inst=0, xy=(-30,0), yaw=0, params=[pf]), dict(inst=1, xy=(30,0), yaw=180, params=[pf])], script)
