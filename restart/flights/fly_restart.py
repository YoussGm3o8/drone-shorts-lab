"""python fly_restart.py <tag> <inst> <height the motors come back, m> [seed] [power] [vloss] [settings NAME=value ...]"""
import sys; sys.path.insert(0,'lib'); from base18 import *; from drop import Drop; import numpy as np
tag,inst,H=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); a=[x for x in sys.argv[4:] if '=' not in x]; ex={k:float(x) for k,x in (y.split('=') for y in sys.argv[4:] if '=' in y)}
seed=int(a[0]) if a else 1; pw=float(a[1]) if len(a)>1 else 1.; vl=float(a[2]) if len(a)>2 else .2
s,v,ph=start(tag,Drop,inst,dict(MOT_THST_HOVER=.45,MOT_HOVER_LEARN=0,ATC_ANGLE_MAX=35,PILOT_SPD_UP=10,PILOT_ACC_Z=8,RC7_OPTION=31)|ex,seed=seed,power=pw,vloss=vl); k=ph.shm; ev=[]
h=lambda:-k[2]-.045
def m(x): ev.append((k[6],x)); mark(v,x)
rc(v,ch1=1500,ch2=1500,ch3=1500,ch4=1500,ch7=1000); v.setp('SIM_SPEEDUP',4)
v.mode('GUIDED'); v.arm(60); v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,100); v.wait(lambda:h()>99.7,90); sleep(v,6); v.setp('SIM_SPEEDUP',1); v.mode('LOITER'); sleep(v,2)
m('motors off'); rc(v,ch7=2000,ch3=1000); v.mode('STABILIZE')
t0=time.time()
while h()>H and time.time()-t0<30: time.sleep(.0005); (int((time.time()-t0)*50)%2==0) and v.pump(0)
hs=h(); rc(v,ch7=1000,ch3=2000); v._rc_t=0; m('motors on'); lo=1e9; t0=time.time(); hit=0
while time.time()-t0<9:
    v.pump(.002); lo=min(lo,h())
    if h()<.02: hit=1; break
    if k[5]<.2 and h()<90 and k[5]>-9: 
        if lo<1e8 and k[5]<0: break
m('hit' if hit else 'stopped'); 
if not hit: rc(v,ch3=1500); v.mode('LOITER'); sleep(v,3)
sleep(v,.6); s.finish(); ph.close()
P=np.load(f'runs/{tag}/phys.npy'); T=P[:,0]; z=-P[:,3]-.045; q=P[:,4:8]; ti=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1))); on=ev[1][0]; i0=np.searchsorted(T,on); j=1+3+4+3+3+16
pw_=P[i0:,14:18].mean(1); d1=np.argmax(pw_>1100); d2=np.argmax(pw_>1850); w=T>=ev[0][0]; low=z[i0:].min(); il=i0+z[i0:].argmin(); vh_=P[il,10] if hit else 0; ih=i0+np.argmax(z[i0:]<.01) if hit else il
r=dict(tag=tag,want=H,on=round(z[i0],2),speed=round(P[i0,10],2),tilt_off=round(ti[(T>=ev[0][0])&(T<on)].max(),1),tilt_on=round(ti[i0:ih+1].max(),1),wake=round(T[i0+d1]-on,3),full=round(T[i0+d2]-on,3),low=round(low,2),hit=hit,vhit=round(float(P[max(ih-2,0),10]),2) if hit else 0,t=round(T[ih]-on,2),used=round(z[i0]-low,2),z_full=round(z[i0+d2],2),seed=seed,power=pw,vloss=vl,ex=ex)
import json; print('RESULT',json.dumps(r,default=float),flush=True); open('results.jsonl','a').write(json.dumps(r,default=float)+'\n')
