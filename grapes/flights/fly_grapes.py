"""python fly_grapes.py <tag> <inst> <wind m/s> <n1,n2,...>   take off, hover 8 s, go 4 m forward, land, for every number of grapes"""
import sys; sys.path.insert(0,'lib'); from base18 import *; from grape import Grapes
import numpy as np
tag,inst,W,NS=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),[int(x) for x in sys.argv[4].split(',')]
s,v,ph=start(tag,Grapes,inst,dict(MOT_THST_HOVER=.45,MOT_HOVER_LEARN=0)); k=ph.shm; v.setp('SIM_SPEEDUP',4)
R=[]; D1,D2=[float(x) for x in sys.argv[5].split(",")]
for N in NS:
    ph.set('gust',(0,0)); ph.set('load',(N+1000*len(R),N)); sleep(v,2); mark(v,f'N{N}'); assert v.mode('GUIDED'); v.arm(60); n0,e0=k[0],k[1]; t0=k[6]
    v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,2.); sleep(v,D1); h1=-k[2]-.045; t1=k[6]
    ph.set('gust',(W,0)); sleep(v,D2); t2=k[6]; h2=-k[2]-.045; d=math.hypot(k[0]-n0,k[1]-e0)
    R.append((N,t0,t1,t2,h1,h2,d)); print(N,'grapes  height 8 s',round(h1,2),' 16 s',round(h2,2),'moved',round(d,2),flush=True)
    ph.set('gust',(0,0)); v.mode('LAND'); v.wait(lambda: -k[2]<.07,30,step=.01); v.cmd(M.MAV_CMD_COMPONENT_ARM_DISARM,0,21196); sleep(v,2)
s.finish(); ph.close(); P=np.load(f'runs/{tag}/phys.npy'); T=P[:,0]; p0=None
i=1+3+4+3+3+16
for N,t0,t1,t2,h1,h2,d in R:
    a=(T>t1-3)&(T<t1); b=(T>t1)&(T<t2); pw=P[a,i+5].mean(); p0=p0 or pw; q=P[b,4:8]; lean=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1))).max(); mx=P[(T>t0)&(T<t1),3].min()
    print(f'{N:3d} grapes {N*4.9+10*(N>0):5.0f} g  height {h1:5.2f}/{h2:5.2f} top {-mx-.045:.2f}  power x{pw/p0:.2f}  hover {30*p0/pw:4.1f} min  motor output {np.mean(P[a,14:18]-1000)/10:.0f}%  lean at end {np.degrees(np.arccos(np.clip(1-2*(q[-800:,1]**2+q[-800:,2]**2),-1,1))).mean():.0f} max {lean:.0f}  drift {d:.1f} m')
