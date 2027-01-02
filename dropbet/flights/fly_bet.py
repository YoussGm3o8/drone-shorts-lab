"""python fly_bet.py <tag> <inst> hover|fast [height=100] [seed=1] [build=1] [air=1] [tilt=50]"""
import sys; sys.path.insert(0,'lib'); from base18 import *; from drop4 import Drop4; import numpy as np, json
tag,inst,how=sys.argv[1],int(sys.argv[2]),sys.argv[3]; a=dict(height=100.,seed=1,build=1,air=1.,tilt=50.)|{k:float(x) for k,x in (y.split('=') for y in sys.argv[4:])}
H=a['height']; s,v,ph=start(tag,Drop4,inst,dict(MOT_THST_HOVER=.31,MOT_HOVER_LEARN=0,ATC_ANGLE_MAX=a['tilt'],PILOT_SPD_UP=5,PILOT_ACC_Z=5,RC7_OPTION=31,WPNAV_ACCEL=900),seed=int(a['seed']),build=int(a['build']),air=a['air']); k=ph.shm; ev=[]
h=lambda:-k[2]-.045
def m(x): ev.append((k[6],x)); mark(v,x)
rc(v,ch1=1500,ch2=1500,ch3=1500,ch4=1500,ch7=1000); v.setp('SIM_SPEEDUP',4)
v.mode('GUIDED'); v.arm(60); v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,H); v.wait(lambda:h()>H-.3,90); sleep(v,6); v.mode('ALT_HOLD' if how=='fast' else 'LOITER')
if how=='fast': rc(v,ch2=1000); v._rc_t=0; sleep(v,12)
else: sleep(v,2)
v.setp('SIM_SPEEDUP',1); sleep(v,1); t0=time.time()
while time.time()-t0<25 and not(abs(h()-H)<.15 and abs(k[5])<.12): v.pump(.002)
m('motors off'); rc(v,ch7=2000); v._rc_t=0; t0=time.time()
while h()>.05 and time.time()-t0<25: v.pump(.002)
m('down'); sleep(v,2.5); s.finish(); ph.close()
P=np.load(f'runs/{tag}/phys.npy'); T=P[:,0]; z=-P[:,3]-.045; r=P[:,14:18]; i=np.searchsorted(T,ev[0][0]-.1); off=i+np.argmax(P[i:,14:18].mean(1)<1100); g=off+np.argmax(P[off:,-1]>0); q=P[:,4:8]; lean=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1)))
R=dict(tag=tag,how=how,**a,h0=round(z[off],2),v0=round(float(np.hypot(P[off,8],P[off,9])),2),vz0=round(-P[off,10],2),lean0=round(lean[off],1),t=round(T[g]-T[off],3),dist=round(float(np.hypot(*(P[g,1:3]-P[off,1:3]))),1),vhit=round(float(np.linalg.norm(P[g-3,8:11])),2),lean_max=round(lean[off:g].max(),0),lean_mean=round(lean[off:g].mean(),0),toff=T[off],tg=T[g])
print('RESULT',json.dumps(R,default=float),flush=True); open('results.jsonl','a').write(json.dumps(R,default=float)+'\n')
