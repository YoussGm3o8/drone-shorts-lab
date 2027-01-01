"""python fly_grab.py <tag> <inst> <mode> <axis r|p> <degrees, comma list> <hold s> [down m] [side m] [tip time] : hover at 3 m, grabbed, tipped, held, let go"""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"lib")); from base18 import *; from hold import Held; import numpy as np
tag,inst,mode,ax,degs,hold=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4],[float(x) for x in sys.argv[5].split(',')],float(sys.argv[6])
down=float(sys.argv[7]) if len(sys.argv)>7 else 0.; side=float(sys.argv[8]) if len(sys.argv)>8 else 0.; tt=float(sys.argv[9]) if len(sys.argv)>9 else .6
import os,json as J; X=J.loads(os.environ.get('X','{}')); TW=float(os.environ.get('ROOM','6'))
s,v,ph=start(tag,Held,inst,dict(MOT_THST_HOVER=.45,MOT_HOVER_LEARN=0,ATC_ANGLE_MAX=35,PILOT_SPD_UP=5,GUID_OPTIONS=0,**X)); k=ph.shm; v.setp('SIM_SPEEDUP',3); ev=[]
def m(x): mark(v,x); ev.append((k[6],x))
rc(v,ch1=1500,ch2=1500,ch3=1000,ch4=1500); v.mode('GUIDED'); v.arm(60); m('takeoff'); v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,float(os.environ.get('ALT','3'))); sleep(v,8); rc(v,ch3=1500)
if mode=='STABILIZE': rc(v,ch3=1450)
v.mode(mode) if mode!='GUIDED' else None; sleep(v,5); m('hover'); sleep(v,2)
ph.set('grab',1); m('grab'); sleep(v,float(os.environ.get('LEVEL','1')))
for i,d in enumerate(degs): ph.set('tip',(i+1,d,tt,ax,side,down)); m(f'tip {d:.0f}'); sleep(v,hold)
ph.set('go',1); m('let go'); sleep(v,TW); m('end'); print('MODE',v.c.flightmode,'armed',v.c.motors_armed()); sleep(v,.3); s.finish(); ph.close()
P=np.load(f'runs/{tag}/phys.npy'); T=P[:,0]; q=P[:,4:8]; ti=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1)))
import json; json.dump(ev,open(f'runs/{tag}/ev.json','w')); print('==',tag,mode,ax,degs,hold,down,side)
def summ():
    g=[t for t,n in ev if n=='grab'][0]; e=[t for t,n in ev if n=='let go'][0]; tp=[t for t,n in ev if n[:3]=='tip'][0]; at=lambda t:P[np.searchsorted(T,t)]; o=[]
    for d in (.6,1,1.5,2,3,hold-.05):
        if d<hold: R=at(tp+d); o.append(f'{d:.1f}s mNm {np.linalg.norm(R[43:46])*1000:.0f} rps {R[30:34].round().astype(int)}')
    L=(T>=e)&(T<e+4); b=at(e); off=np.hypot(*(P[L,1:3]-b[1:3]).T); gz=np.sign(P[:,39][np.searchsorted(T,e-.1)]); roll=np.degrees(np.arctan2(2*(q[:,0]*q[:,1]+q[:,2]*q[:,3]),1-2*(q[:,1]**2+q[:,2]**2))) if ax=='r' else np.degrees(np.arcsin(2*(q[:,0]*q[:,2]-q[:,3]*q[:,1])))
    print('SUM',tag,'tilt held %.0f'%ti[np.searchsorted(T,e-.05)],' | '.join(o),'| after: other way %.0f deg, back way %.0f, max off %.2f m at %.2f s, lowest %.2f of %.2f'%((-gz*roll[L]).max(),(gz*roll[L]).max(),off.max(),T[L][off.argmax()]-e,-P[L,3].max(),-b[3]),'armed at end',v.c.motors_armed())
summ()
a=[t for t,n in ev if n=='grab'][0]; e=[t for t,n in ev if n=='let go'][0]; i0=np.searchsorted(T,a)
for t in np.r_[np.arange(a-.4,a+1.01,.5),np.arange(a+1.2,min(e,a+7),.3),np.arange(e-.05,e+1.6,.1),np.arange(e+2,e+6,1)]:
    i=min(np.searchsorted(T,t),len(T)-1); R=P[i]; print(f'{t-a:6.2f} {"held" if R[38] else "free"} tilt {ti[i]:4.0f} h {-R[3]-.045:.2f} off {np.hypot(*(R[1:3]-P[i0,1:3])):.2f} rps',R[30:34].round().astype(int),'g',(R[34:38]*102).round().astype(int),'sum',int(R[34:38].sum()*102),f'hand N {np.linalg.norm(R[40:43]):.2f} mNm {np.linalg.norm(R[43:46])*1000:.0f}')
