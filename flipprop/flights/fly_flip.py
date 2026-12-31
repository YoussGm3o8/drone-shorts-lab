"""python fly_flip.py <tag> <inst> <modes, motor 1 front right, 2 back left, 3 front left, 4 back right> <case> [kt]"""
import sys; sys.path.insert(0,'lib'); from base18 import *; from flip import Flip,KT; import numpy as np
tag,inst,modes,case=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4]; kt=float(sys.argv[5]) if len(sys.argv)>5 else KT
s,v,ph=start(tag,Flip,inst,dict(MOT_THST_HOVER=.45,MOT_HOVER_LEARN=0,ATC_ANGLE_MAX=35,PILOT_SPD_UP=15,PILOT_ACC_Z=8,GUID_OPTIONS=0),modes=modes,kt=kt); k=ph.shm; v.setp('SIM_SPEEDUP',4); ev=[]
def m(x): mark(v,x); ev.append((k[6],x))
def tilt(): a=v.get('ATTITUDE'); return math.degrees(math.acos(math.cos(a.roll)*math.cos(a.pitch)))
rc(v,ch1=1500,ch2=1500,ch3=1000,ch4=1500)
if case=='hover':
    v.mode('GUIDED'); v.arm(60); m('takeoff'); v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,1.5); sleep(v,8); m('hover'); sleep(v,8)
    if -k[2]>1: m('fast 5 m/s'); t0=k[6]; 
    while -k[2]>1 and k[6]-t0<5: v.vel_ned(5,0,0,0); sleep(v,.2)
    m('fast 10 m/s'); t0=k[6]
    while -k[2]>.5 and k[6]-t0<7: v.vel_ned(10,0,0,0); sleep(v,.2)
    m('stop'); v.vel_ned(0,0,0,0); sleep(v,5)
    rc(v,ch3=1500); v.mode('LOITER'); m('spin'); rc(v,ch3=1500,ch4=1900); sleep(v,4); rc(v,ch3=1500,ch4=1500); sleep(v,2)
    m('full throttle'); rc(v,ch3=2000); sleep(v,6); m('hold'); rc(v,ch3=1500); sleep(v,3); m('end')
elif case in ('left','right','climb'):   # one thing at a time, from a hover at 2 m
    v.mode('GUIDED'); v.arm(60); m('takeoff'); v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,2.0); sleep(v,9); m('hover'); rc(v,ch3=1500); v.mode('LOITER'); sleep(v,4)
    m(case); y={'left':1100,'right':1900}.get(case,1500); rc(v,ch3=2000 if case=='climb' else 1500,ch4=y); sleep(v,5); m('sticks middle'); rc(v,ch3=1500,ch4=1500); sleep(v,4); m('end')
elif case[:4]=='show' or case[0]=='y':   # show: right, then left. yNNNN: left turn with the stick at NNNN
    v.mode('GUIDED'); v.arm(60); m('takeoff'); v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,1.3 if case=='showlow' else 2.5); sleep(v,9); m('hover'); rc(v,ch3=1500); v.mode('LOITER'); sleep(v,3)
    if case[0]=='s': m('right'); rc(v,ch3=1500,ch4=1900); sleep(v,4); m('middle'); rc(v,ch3=1500,ch4=1500); sleep(v,4)
    m('left'); rc(v,ch3=1500,ch4=1100 if case[0]=='s' else int(case[1:])); sleep(v,5); m('sticks middle'); rc(v,ch3=1500,ch4=1500); sleep(v,4); m('end')
elif case=='stab':        # a pilot: hands on, stabilize, pushes the throttle up
    v.mode('STABILIZE'); v.arm(60); m('takeoff')
    for i in range(40): rc(v,ch3=1000+int(1000*min(1,i/20))); sleep(v,.1)
    m('end')
sleep(v,.5); s.finish(); ph.close()
P=np.load(f'runs/{tag}/phys.npy'); T=P[:,0]; j=1+3+4+3+3+16; q=P[:,4:8]; ti=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1))); yaw=np.unwrap(np.arctan2(2*(q[:,0]*q[:,3]+q[:,1]*q[:,2]),1-2*(q[:,2]**2+q[:,3]**2)))
print('==',tag,modes,case,'kt',round(kt,2))
for a,b in zip(ev,ev[1:]):
    i=(T>=a[0])&(T<b[0]); l=(T>=b[0]-2)&(T<b[0])
    if not i.any(): continue
    print(f'{a[1]:14s} {b[0]-a[0]:4.1f}s h {-P[i,3].min()-.045:.2f}max {-P[l,3].mean()-.045:.2f}end  speed {np.hypot(P[l,8],P[l,9]).mean()*3.6:.0f} km/h tilt max {ti[i].max():.0f} end {ti[l].mean():.0f} yaw {np.degrees(yaw[i][-1]-yaw[i][0]):.0f} rps',P[l,j:j+4].mean(0).round().astype(int),'thrust g',(P[l,j+4:j+8].mean(0)/9.80665*1000).round().astype(int),'pwm',P[l,14:18].mean(0).round().astype(int),'vz',np.round(-P[l,10].mean(),2))
