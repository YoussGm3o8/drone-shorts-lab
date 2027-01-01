"""python fly_boat.py <tag> <inst> <case>
stock  : takes off from the boat, follows it (Follow mode), the battery gets low, it goes home by itself. Everything as it comes.
moving : same, but the boat tells it its own position as the new home, once a second. The boat keeps sailing.
waits  : same as moving, but the boat has already stopped when the battery gets low.
stops  : same as moving, and the boat stops when the drone turns for home."""
import sys; sys.path.insert(0,'lib'); from base18 import *; from boat import Boat; import numpy as np
tag,inst,case=sys.argv[1],int(sys.argv[2]),sys.argv[3]; V=25/3.6; FAR=float(sys.argv[4]) if len(sys.argv)>4 else 500
s,v,ph=start(tag,Boat,inst,dict(FOLL_ENABLE=1)); k=ph.shm; v.setp('SIM_SPEEDUP',4)
setp_all(v,dict(FOLL_SYSID=42,FOLL_OFS_TYPE=1,FOLL_OFS_X=-9,FOLL_OFS_Y=5,FOLL_OFS_Z=-5,FOLL_ALT_TYPE=1,FOLL_DIST_MAX=0,FOLL_YAW_BEHAVE=1,SYSID_MYGCS=255,BATT_MONITOR=4,BATT_CAPACITY=5000,BATT_LOW_MAH=1000,BATT_FS_LOW_ACT=2,BATT_LOW_TIMER=2,WP_YAW_BEHAVIOR=1))
c=v.c; ev=[]; tb=[-1.]
def beacon():
    """the boat's own GPS message, as a second vehicle on the link"""
    t=k[6]
    if t-tb[0]<.1: return
    n=k[7]; la,lo=ll(n,0.); a=c.mav.srcSystem; c.mav.srcSystem=42; ms=int(v.boot_s()*1000)
    c.mav.global_position_int_send(ms,int(la*1e7),int(lo*1e7),584000,0,int(k[8]*100),0,0,0)
    if int(t)!=int(tb[0]): c.mav.heartbeat_send(M.MAV_TYPE_SURFACE_BOAT,M.MAV_AUTOPILOT_GENERIC,0,0,M.MAV_STATE_ACTIVE)
    c.mav.srcSystem=a
    if case!='stock' and int(t)!=int(tb[0]) and not k[9]: c.mav.command_int_send(c.target_system,c.target_component,0,M.MAV_CMD_DO_SET_HOME,0,0,0,0,0,0,int(la*1e7),int(lo*1e7),584)
    tb[0]=t
def m(x): mark(v,x); ev.append((k[6],x)); print(f'{k[6]:6.1f} {x:22s} drone n {k[0]:7.1f} e {k[1]:5.1f} up {-k[2]:5.1f}  boat {k[7]:6.1f}  apart {math.hypot(k[0]-k[7],k[1]):6.1f} m',flush=True)
def until(f,T):
    t0=k[6]
    while k[6]-t0<T:
        beacon(); v.pump(.004)
        if f(): return True
    return False
rc(v,ch1=1500,ch2=1500,ch3=1500,ch4=1500); until(lambda:False,3)
v.cmd(42651,1,24)                      # the battery starts at 24 percent (most of it used on earlier flying)
until(lambda:False,1); assert v.mode('GUIDED'); assert v.arm(60); m('armed, home is saved'); p0=(k[0],k[1])
v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,5); until(lambda:-k[2]>4.6,20); m('up'); v.mode('FOLLOW'); m('follow'); until(lambda:False,4)
ph.set('go',(1,V,1.2)); m('boat sails')
if case=='waits': until(lambda:False,40); ph.set('go',(2,0.,1.0)); m('boat stops and waits')
far=until(lambda:v.c.flightmode=='RTL',400); m('it goes home by itself' if far else 'never')
if case=='stops': ph.set('go',(2,0.,1.0))
until(lambda: math.hypot(k[0]-p0[0],k[1]-p0[1])<1 if case=='stock' else k[5]>.3,200); m('over the spot' if case=='stock' else 'descending')
until(lambda: k[9] or (abs(k[5])<.02 and -k[2]<.3),200); m('in the sea' if k[9] else 'on the deck'); r=(k[0]-p0[0],k[1]-p0[1],k[0]-k[7],k[1])
until(lambda:False,12); m('end'); print(f'landed {math.hypot(*r[:2])*100:.0f} cm from where it took off, {math.hypot(*r[2:]):.1f} m from the boat, wet {k[9]}, sank to {k[2]-Boat.WL:.1f} m, used {k[13]*1000:.0f} mAh'); print([t for t in v.texts][-14:])
s.finish(); ph.close()
