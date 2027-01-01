"""python fly.py <tag> <inst> <spot> <seed> [name=value plant args]"""
import sys; sys.path.insert(0,'lib'); from base18 import *; from brick import Brick; import numpy as np
tag,inst,spot,seed=sys.argv[1],int(sys.argv[2]),sys.argv[3],int(sys.argv[4]); kw={a.split('=')[0]:eval(a.split('=')[1]) for a in sys.argv[5:]}
TUNE=dict(MOT_THST_EXPO=.25,MOT_THST_HOVER=.35,MOT_HOVER_LEARN=0,FS_CRASH_CHECK=1,INS_GYRO_FILTER=40,INS_ACCEL_FILTER=20,
  ATC_RAT_RLL_P=.135,ATC_RAT_RLL_I=.135,ATC_RAT_RLL_D=.0036,ATC_RAT_PIT_P=.135,ATC_RAT_PIT_I=.135,ATC_RAT_PIT_D=.0036,ATC_RAT_YAW_P=.4,ATC_RAT_YAW_I=.04,ATC_ANG_RLL_P=6,ATC_ANG_PIT_P=6,ATC_ANG_YAW_P=4.5)
s,v,ph=start(tag,Brick,inst,TUNE,spot=spot,seed=seed,**kw); k=ph.shm; v.setp('SIM_SPEEDUP',3); ev=[]
def m(x): mark(v,x); ev.append((k[6],x))
ok=lambda: not k[7]
def hold(t):
    t0=k[6]
    while k[6]-t0<t and (ok() or k[6]-k[7]<4): sleep(v,.1)
rc(v,ch1=1500,ch2=1500,ch3=1000,ch4=1500); v.mode('GUIDED'); v.arm(60); m('takeoff'); v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,2.5); hold(7)
if ok(): m('hover'); hold(6)
if ok():
    rc(v,ch3=1500); v.mode('LOITER'); hold(1); m('go'); rc(v,ch2=1000); hold(2); m('stop'); rc(v,ch2=2000); t0=k[6]
    while k[3]>.3 and k[6]-t0<6 and ok(): sleep(v,.05)
    m('hands off'); rc(v,ch2=1500); hold(5)
m('end'); sleep(v,.3); s.finish(); ph.close()
P=np.load(f'runs/{tag}/phys.npy'); T=P[:,0]; q=P[:,4:8]; ti=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1))); j=30
print('==',tag,spot,seed,'CRASH at %.2f'%P[-1,-2] if P[-1,-2] else 'no crash')
for a,b in zip(ev,ev[1:]):
    i=(T>=a[0])&(T<b[0])
    if i.any(): print(f'{a[1]:10s} {a[0]:6.1f} {b[0]-a[0]:4.1f}s h {-P[i,3].min()-.27:5.2f}max {-P[i,3].max()-.27:5.2f}min n {P[i,1].min():.1f}..{P[i,1].max():.1f} v {np.hypot(P[i,8],P[i,9]).max():.1f} tilt {ti[i].max():.0f} rps mean',P[i,j:j+4].mean(0).round().astype(int),'max',P[i,j:j+4].max(0).round().astype(int),'rope N %.0f'%P[i,j+7].max())
