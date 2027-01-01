"""python fly.py <tag> <inst> <case json>: up, lo = Drone args, h = height of the lower one, plan = list of steps
steps: ["go",n,e,gap,speed]  upper one to (n,e) at gap above the lower one's hover height | ["wait",s] | ["lo",n,e,h] lower one | ["mark",txt]"""
import sys,json; sys.path.insert(0,'lib'); from base18 import *; from pair import Pair; import numpy as np
SM=dict(MOT_THST_HOVER=.45,MOT_HOVER_LEARN=0,ATC_ANGLE_MAX=35,GUID_OPTIONS=0)
BP=dict(FRAME_CLASS=1,FRAME_TYPE=1,LOG_BITMASK=65535,LOG_DISARMED=0,ARMING_SKIPCHK=-1,FS_EKF_ACTION=0,FS_CRASH_CHECK=0,FS_VIBE_ENABLE=0,FS_THR_ENABLE=0,FS_GCS_ENABLE=0,SIM_RATE_HZ=400,SIM_WIND_SPD=0,DISARM_DELAY=0,SIM_ACC1_RND=.05,SIM_GPS1_NUMSATS=20,
  MOT_SPIN_MIN=.1,MOT_SPIN_MAX=.95,MOT_SPIN_ARM=.05,MOT_THST_EXPO=.65,MOT_BAT_VOLT_MAX=0,MOT_PWM_MIN=1000,MOT_PWM_MAX=2000,INS_GYRO_FILTER=80,INS_ACCEL_FILTER=40,SIM_VIB_MOT_MAX=0,
  ATC_RAT_RLL_P=.10,ATC_RAT_RLL_I=.10,ATC_RAT_RLL_D=.0025,ATC_RAT_PIT_P=.10,ATC_RAT_PIT_I=.10,ATC_RAT_PIT_D=.0025,ATC_RAT_YAW_P=.4,ATC_RAT_YAW_I=.05,ATC_ANG_RLL_P=10,ATC_ANG_PIT_P=10,ATC_ANG_YAW_P=5)
LIVE=[]
def main(tag,inst,c):
    up=c.get('up',{}); lo=c.get('lo',{}); pads=[(0,0),c.get('pad',(-4,0))]; H=c.get('h',1.5); S=[]; V=[]
    for i in (0,1): S.append(Sitl(f'{tag}_{i}','copter','JSON:127.0.0.1',['copter.parm'],home=HOME,inst=inst+i)); LIVE.append(S[-1])
    ph=Pair([dict(lo,p=pads[0]),dict(up,p=pads[1])],f'runs/{tag}.npy',inst,c.get('wash',1.),c.get('seed',1))
    import threading; threading.excepthook=lambda a:(print('boot failed',a.exc_value,flush=True),[x.p.kill() for x in LIVE if x.p],os._exit(1)) if not isinstance(a.exc_value,SystemExit) else None
    def boot(i):
        s=S[i]; v=s.launch(); P=BP|SM|c.get(('lp','upar')[i],{}); setp_all(v,P); V.append((i,v))
    th=[threading.Thread(target=boot,args=(i,)) for i in (0,1)]; [t.start() for t in th]; [t.join() for t in th]
    V=[v for _,v in sorted(V,key=lambda x:x[0])]
    for v in V: rc(v,ch1=1500,ch2=1500,ch3=1000,ch4=1500)
    tgt=[None,None]; ev=[]; t0=time.time()
    def tick():
        for i,v in enumerate(V):
            v.pump(0)
            if tgt[i]: n,e,h,vn,ve=tgt[i]; v.c.mav.set_position_target_local_ned_send(0,v.c.target_system,v.c.target_component,M.MAV_FRAME_LOCAL_NED,0b100111000000,n-pads[i][0],e-pads[i][1],-h,vn,ve,0,0,0,0,0,0)
    def wait(s):
        t=ph.t
        while ph.t-t<s: tick(); time.sleep(.004)
    def mk(x): ev.append((ph.t,x))
    both0=[threading.Thread(target=v.setp,args=('SIM_SPEEDUP',5)) for v in V]; [t.start() for t in both0]; [t.join() for t in both0]
    ok=lambda v:(e:=v.get('EKF_STATUS_REPORT')) is not None and e.flags&0x10 and e.flags&0x08 and (g:=v.get('GPS_RAW_INT')) is not None and g.fix_type>=3
    w0=time.time()
    while not all(ok(v) for v in V):
        for v in V: v.pump(.01)
        assert time.time()-w0<120,'ekf'
    both0=[threading.Thread(target=v.setp,args=('SIM_SPEEDUP',c.get('sp',3))) for v in V]; [t.start() for t in both0]; [t.join() for t in both0]
    def both(fn):
        r=[None,None]; q=[threading.Thread(target=lambda i=i:r.__setitem__(i,fn(V[i]))) for i in (0,1)]; [t.start() for t in q]; [t.join() for t in q]; assert all(r)
    both(lambda v:v.mode('GUIDED')); both(lambda v:v.arm(60))
    for i,v in enumerate(V): v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,H+(c.get('gap0',2) if i else 0)); 
    wait(9); tgt[0]=(0,0,H,0,0); pos=[*pads[1],H+c.get('gap0',2)]; tgt[1]=(*pos,0,0); wait(4); mk('ready')
    for st in c['plan']:
        if st[0]=='wait': wait(st[1])
        elif st[0]=='mark': mk(st[1])
        elif st[0]=='lo': tgt[0]=(st[1],st[2],st[3],0,0)
        elif st[0]=='go':                               # straight line at a set speed, eased at both ends
            q=(st[1],st[2],H+st[3]); d=[q[k]-pos[k] for k in range(3)]; L=math.sqrt(sum(x*x for x in d)); sp=st[4]; T=max(L/sp*1.5,.5) if not (len(st)>5) else L/sp; t=ph.t
            while ph.t-t<T:
                u=(ph.t-t)/T
                if len(st)>5: k,kd=u,1/T
                else: k=u*u*(3-2*u); kd=6*u*(1-u)/T
                tgt[1]=(*[pos[j]+d[j]*k for j in range(3)],d[0]*kd,d[1]*kd); tick(); time.sleep(.003)
            pos=list(q); tgt[1]=(*q,0,0)
    mk('end'); wait(.3)
    for s in S: s.finish()
    ph.close(); json.dump(dict(ev=ev,case=c),open(f'runs/{tag}.json','w')); report(tag)
def load(tag):
    from pair import NL
    P=np.load(f'runs/{tag}.npy'); J=json.load(open(f'runs/{tag}.json')); return P[:,0],P[:,1:1+NL],P[:,1+NL:1+2*NL],J
def tilt(d): return np.degrees(np.arccos(np.clip(1-2*(d[:,4]**2+d[:,5]**2),-1,1)))
def report(tag):
    T,L,U,J=load(tag); f=J['case'].get('lo',{}).get('foot',.045); print('==',tag,J['case'].get('h'),flush=True); H=J['case'].get('h',1.5)
    for (a,x),(b,_) in zip(J['ev'],J['ev'][1:]):
        i=(T>=a)&(T<b)
        if not i.any(): continue
        print(f"  {x:12s}{b-a:5.1f}s LOWER h {-L[i,2].max()-f:.2f}..{-L[i,2].min()-f:.2f} end {-L[i,2][-1]-f:.2f} side {np.hypot(L[i,0],L[i,1]).max():.2f} tilt {tilt(L[i]).max():.0f} rps {L[i,13:17].mean():.0f} max {L[i,13:17].max():.0f} air {L[i,21].max():.1f} hit {L[i,24].max():.1f} | UPPER h {-U[i,2].max()-f:.2f}..{-U[i,2].min()-f:.2f} tilt {tilt(U[i]).max():.0f} rps {U[i,13:17].mean():.0f} loss {U[i,23].max()*100:.0f}%")
if __name__=='__main__':
  import atexit,signal
  def kill():
    for x in LIVE:
        if x.p and x.p.poll() is None: x.p.kill()
  atexit.register(kill); signal.signal(signal.SIGTERM,lambda *a:sys.exit(1))
  main(sys.argv[1],int(sys.argv[2]),json.loads(sys.argv[3]))
