"""python fly_soft.py <tag> <inst> <soft 0..1> [seed] [NAME=value ...]   the same take off and the same stick for every arm"""
import sys; sys.path.insert(0,'lib'); from base18 import *; from soft import Soft; import numpy as np, json
tag,inst,so=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); a=[x for x in sys.argv[4:] if '=' not in x]; ex={k:float(x) for k,x in (y.split('=') for y in sys.argv[4:] if '=' in y)}
seed=int(a[0]) if a else 1; pl={k[2:]:float(ex.pop(k)) for k in list(ex) if k.startswith('p_')}
DEF=dict(ATC_RAT_RLL_P=.135,ATC_RAT_RLL_I=.135,ATC_RAT_RLL_D=.0036,ATC_RAT_PIT_P=.135,ATC_RAT_PIT_I=.135,ATC_RAT_PIT_D=.0036,ATC_RAT_YAW_P=.18,ATC_RAT_YAW_I=.018,ATC_ANG_RLL_P=4.5,ATC_ANG_PIT_P=4.5,ATC_ANG_YAW_P=4.5,INS_GYRO_FILTER=20)   # ArduPilot's own starting numbers
s,v,ph=start(tag,Soft,inst,DEF|dict(MOT_THST_HOVER=.35,MOT_HOVER_LEARN=0,PILOT_SPD_UP=1.5,DISARM_DELAY=0)|ex,soft=so,seed=seed,sub=int(pl.pop('sub',16)),**pl); k=ph.shm; ev=[]
h=lambda:-k[2]-.14
def m(x): ev.append((k[6],x)); mark(v,x)
v.mode('LOITER'); rc(v,ch1=1500,ch2=1500,ch3=1000,ch4=1500); ok=v.arm(40); m('armed'); sleep(v,2); m('throttle up'); rc(v,ch3=1800)
hit=0; top=0; t0=k[6]; up=0
def go(T):
    global hit,top,up
    e=k[6]+T
    while k[6]<e:
        v.pump(.005); top=max(top,h()); up=up or h()>.5
        if k[7]>80 and not hit: hit=1; m('over 80 deg')
        if hit: return 1
e=k[6]+6
while k[6]<e and h()<1.9 and not hit: go(.02)
m('stick middle'); rc(v,ch3=1500); go(6) or (m('nudge'),rc(v,ch1=1800),go(.8),rc(v,ch1=1500),m('let go'),go(6)); sleep(v,2.5); s.finish(); ph.close()
P=np.load(f'runs/{tag}/phys.npy'); T=P[:,0]; z=-P[:,3]-.14; q=P[:,4:8]; ti=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1))); t1=ev[1][0]; w=T>=t1; W=P[:,11:13]; r=dict(tag=tag,soft=so,seed=seed,ex=ex,top=round(float(z[w].max()),2),crash=hit)
te=ev[2][0]; hv=(T>te+2)&(T<te+6); on=lambda mm:{'tilt':round(float(ti[mm].max()),1),'rate_rms':round(float(np.degrees(np.sqrt((W[mm]**2).sum(1).mean()))),1),'arm_tilt':[round(float(x),1) for x in P[mm,39:43].mean(0)],'arm_rng':[round(float(P[mm,39:43].min()),1),round(float(P[mm,39:43].max()),1)],'thr':round(float((P[mm,14:18].mean()-1000)/10),1),'h':[round(float(z[mm].min()),2),round(float(z[mm].max()),2)]} if mm.any() else {}
r['hover']=on(hv); r['all']=on(w); f=np.flatnonzero(w&(ti>60)); r['t60']=round(float(T[f[0]]-t1),2) if len(f) else None; c=np.flatnonzero(w&(P[:,34]>0)&(z>.3)); r['prop_touch']=round(float(T[c[0]]-t1),2) if len(c) else None
r['ev']=[(round(x-t1,2),y) for x,y in ev]
def pk(mm):
    x=W[mm][:,0]; 
    if len(x)<400: return None
    F=np.abs(np.fft.rfft((x-x.mean())*np.hanning(len(x)))); fr=np.fft.rfftfreq(len(x),1/400); return round(float(fr[F.argmax()]),1)
r['shake_hz']=pk(hv); print('RESULT',json.dumps(r),flush=True); open('results.jsonl','a').write(json.dumps(r)+'\n')
