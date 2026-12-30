"""python fly_car.py <tag> <inst> <case>
off_gps / off_nogps : hover in the parked car, then it drives off (2 m/s2 to 50 km/h)
soft_nogps          : same, but as gently as a car can (0.3 m/s2)
drive_nogps / drive_att : take off when the car already does a steady 50 km/h, hover 20 s, then the car brakes (4 m/s2)
drive_gps           : same take-off, then position hold is switched on"""
import sys; sys.path.insert(0,'lib'); from base18 import *; from car import Car; import numpy as np
tag,inst,case=sys.argv[1],int(sys.argv[2]),sys.argv[3]; V=50/3.6
s,v,ph=start(tag,Car,inst,dict(MOT_THST_HOVER=.45,MOT_HOVER_LEARN=0,EK3_GND_EFF_DZ=0)); k=ph.shm; v.setp('SIM_SPEEDUP',4)
rel=lambda: (k[0]-k[7],k[1],-k[2]-.045); ev=[]
def m(x): mark(v,x); ev.append((k[6],x)); print(f'{k[6]:.1f} {x} rel',[round(a,2) for a in rel()],'car',round(k[8]*3.6),flush=True)
def fly(T,hands=True):
    """a pilot who watches the cabin and nudges the sticks"""
    t0=k[6]
    while k[6]-t0<T:
        o=[1500,1500]
        if hands:
            for i,(x,u) in enumerate(((k[1],k[4]),(k[0]-k[7],k[3]-k[8]))):
                a=-(.5*x+1.3*u); us=max(-60,min(60,math.degrees(a/9.81)/30*470)); us+=math.copysign(22,us) if abs(us)>2 else 0; o[i]+=int(us*(1 if i==0 else -1))
        rc(v,ch1=o[0],ch2=o[1],ch3=1500); sleep(v,.1)
    rc(v,ch1=1500,ch2=1500)
def climb(h):
    rc(v,ch3=1500); 
    rc(v,ch3=1720); v.wait(lambda: rel()[2]>h-.12,12,step=.01); rc(v,ch3=1500)
rc(v,ch1=1500,ch2=1500,ch3=1000,ch4=1500)
nogps='nogps' in case
if nogps: v.setp('SIM_GPS1_ENABLE',0); sleep(v,8)
if case.startswith('drive'): ph.set('go',(1,V,2.)); sleep(v,14)
assert v.mode('ALT_HOLD'); v.arm(60); m('armed'); climb(.6); fly(6)
if case in('off_gps',): v.mode('LOITER'); sleep(v,2)
m('hover')
if not case.startswith('drive'): ph.set('go',(1,V,.3 if 'soft' in case else 2.)); m('car goes'); sleep(v,10)
elif case=='drive_gps': v.mode('LOITER'); m('gps hold on'); sleep(v,6)
else: fly(20,'free' not in case); m('steady 20 s'); ph.set('go',(2,0.,4.)); m('car brakes'); sleep(v,6)
m('end'); v.cmd(M.MAV_CMD_COMPONENT_ARM_DISARM,0,21196); sleep(v,.5); s.finish(); ph.close()
P=np.load(f'runs/{tag}/phys.npy'); T=P[:,0]; i=1+3+4+3+3+16+4; X=P[:,1]-P[:,i]; W=P[:,i+4]
for a,b in zip(ev,ev[1:]):
    q=(T>=a[0])&(T<b[0]); 
    if not q.any(): continue
    h=np.flatnonzero(q&(W>0)); print(f'{a[1]:14s} {b[0]-a[0]:5.1f} s  forward/back in cabin {X[q].min():+.2f}..{X[q].max():+.2f}  side {np.ptp(P[q,2]):.2f}  car {P[q,i+1].min()*3.6:.0f}..{P[q,i+1].max()*3.6:.0f} km/h','  HIT '+['','rear window','windscreen','side','roof'][int(W[h[0]])]+f' after {T[h[0]]-a[0]:.2f} s at car {P[h[0],i+1]*3.6:.0f} km/h' if len(h) else '')
