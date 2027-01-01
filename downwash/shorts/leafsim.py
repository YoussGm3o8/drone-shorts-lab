"""Leaves in the air of the two drones: the same jets as in flight/pair.py (Bauersfeld et al. 2024), plus what the ground does to them. World: x forward, y left, z up.
Gives data/leaves_<take>.npz: place and speed of every leaf at 60 pictures a second.   python leafsim.py f1 f2 f3 b4"""
import sys,os,math,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); RHO=1.225; VT=1.25          # a leaf falls at about 1.25 m/s
UP=dict(f1=(.107,.119),f2=(.25,.254),f3=(.447,.533),b4=(1.1,1.37)); LO=(.107,.119)
def jet(P,c,Tw,arm,D):
    """air going down at the points P under a drone at c, and what turns sideways near the ground"""
    l=2*arm; A=math.pi*D*D; z=c[2]-P[:,2]; dx=P[:,:2]-c[:2]; r=np.hypot(*dx.T)+1e-6; x=np.maximum(z/l,2.5)+5.817; rh=l*.07668*x; U0=math.sqrt(max(Tw,0)/(2*RHO*A))*10.11/x*np.clip(z/(.5*l),0,1); hh=1.2*rh; g=np.clip(P[:,2]/hh,0,1); d=U0/(1+.41421*(r/rh)**2)**2*g*(2-g)
    o=2*U0*np.exp(-(P[:,2]/(.55*hh)))*np.where(z>0,1,0)*.42*(r/rh)/(1+(r/(1.25*rh))**2)          # outwards: grows to the edge of the jet, then fades
    lift=.42*U0*np.exp(-((r-2.3*rh)/(.8*rh))**2)*np.clip(1.4-P[:,2]/(1.6*rh),0,1)*np.where(z>0,1,0)      # the ring that rolls up around it, like the dust ring round a landing helicopter
    V=np.zeros_like(P); V[:,:2]=dx/r[:,None]*o[:,None]; V[:,2]=lift-d; return V,U0*np.exp(-(r/(2.6*rh))**2)
class Gust:
    """smooth random air: a few dozen waves"""
    def __init__(s,n=36,seed=1,L=(.25,1.4)):
        r=np.random.default_rng(seed); k=2*np.pi/np.exp(r.uniform(*np.log(L),n)); d=r.normal(size=(n,3)); d/=np.linalg.norm(d,axis=1)[:,None]; a=np.cross(d,r.normal(size=(n,3))); a/=np.linalg.norm(a,axis=1)[:,None]; s.K=d*k[:,None]; s.A=a*math.sqrt(2/n)*1.7; s.p=r.random(n)*6.28; s.w=k*.9
    def __call__(s,P,t): return np.cos(P@s.K.T+s.p+s.w*t)@s.A
def heap(n,R=.80,h=.62,seed=2):
    """places in a raked pile, more in the middle; second: how deep under the top each one lies"""
    r=np.random.default_rng(seed); P=[]; a=r.random(n)*6.283; q=R*np.sqrt(r.random(n)); top=lambda q:h*np.cos(np.clip(q/R,0,1)*np.pi/2)**1.15; k=r.random(n)**.55; z=.012+top(q)*k; return np.c_[q*np.cos(a),q*np.sin(a),z],top(q)*(1-k)
def phase(P0,V,dt=1/60):
    """how far each leaf has tumbled. It settles flat when it comes to rest"""
    s=np.linalg.norm(V,axis=2); f=np.zeros_like(s); k=np.random.default_rng(9).uniform(.7,1.5,s.shape[1])
    for i in range(1,len(s)):
        m=s[i]; a=f[i-1]; mv=(1.2+1.9*np.minimum(m,9))*k*np.clip((m-.25)/.7,0,1); f[i]=a+mv*dt+np.where(m<.3,(np.round(a/np.pi)*np.pi-a)*.18,0)
    return f.astype(np.float32)
def sim(tag,t0=-.5,t1=10.5,npile=3000,nair=700,nfloor=2600,box=(-3.4,3.4,-3.0,3.4,9.),seed=5,out=None,suck=0,PT=2.8,PK=3.2,edge=99):
    d=np.load(f'{H}/data/{tag}.npz'); T=d['t']; r=np.random.default_rng(seed); big=tag[0]=='b'; W=lambda X,t:np.array([np.interp(t,T,X[:,k]) for k in (0,1,2)])*[1,-1,-1]; tw=lambda X,t:np.interp(t,T,X[:,14])
    a=box; air=np.c_[r.uniform(a[0],a[1],nair),r.uniform(a[2],a[3],nair),r.uniform(0,a[4],nair)]; pile,dep=heap(npile); fl=np.c_[r.uniform(-4.4,4.4,nfloor),r.uniform(-3.4,4.6,nfloor),r.uniform(.006,.03,nfloor)]; q=np.hypot(fl[:,0],fl[:,1])<.62; fl[q,0]+=np.sign(fl[q,0]+1e-6)*.9
    P=np.r_[pile,fl,air]; P[:,2]+=np.r_[np.full(npile+nfloor,.012),np.zeros(nair)]; n=len(P); V=np.zeros((n,3)); kind=np.r_[np.zeros(npile),np.ones(nfloor),np.full(nair,2)].astype(int); V[kind==2,2]=-VT; fly=kind==2; deep=np.r_[dep,np.zeros(nfloor+nair)]; thr=np.where(kind==0,PT*r.uniform(.8,1.2,n),r.uniform(2.0,3.6,n)); vt=VT*r.uniform(.75,1.3,n); G1,G2=Gust(seed=1),Gust(seed=2,L=(.5,3.)); dt=1/240; O=[];OV=[];ts=[]; blown=np.zeros(n); wob=r.random((n,3))*6.28
    for i in range(int((t1-t0)/dt)):
        t=t0+i*dt; cu,cl_=W(d['up'],t),W(d['lo'],t); a1,u1=jet(P,cu,tw(d['up'],t),*UP[tag]); a2,u2=jet(P,cl_,tw(d['lo'],t),*LO); U=u1+u2; s=G1(P,t)*(.30*U)[:,None]; A=a1+a2+s+.10*G2(P,t); A[:,0]+=.35
        if suck:          # the air a drone takes in: down through the propellers, and in from the sides along the jet
            e=P-cu; h=np.hypot(e[:,0],e[:,1])+1e-6; rh=.14+.07*np.clip(-e[:,2],0,2); U0=5.2; above=(e[:,2]>=0); A[:,2]-=np.where(above,U0*.6*np.exp(-(h/.17)**2)*np.exp(-e[:,2]/.16),0); A[:,:2]-=e[:,:2]/h[:,None]*(np.where(above,1.6*np.exp(-np.hypot(h-.15,e[:,2])/.18),.40*U0*np.exp(-((h-1.2*rh)/(.8*rh))**2)*np.clip(-e[:,2]/.05,0,1)*(P[:,2]>cl_[2]))*np.minimum(1,h/.12))[:,None]
        # leaves lying down let go when the wind over them is strong enough, the ones on top first
        w=np.linalg.norm(a1[:,:2]+a2[:,:2]+s[:,:2],axis=1)+.55*np.abs(a1[:,2]+a2[:,2]); lie=~fly; blown[lie]+=np.maximum(0,w[lie]-thr[lie])*dt; go=lie&(blown>.05+deep*PK); fly|=go; V[go]=A[go]*.3; V[go,2]=np.abs(V[go,2])*.4+r.uniform(.4,2.6,go.sum())
        rel=V-A; sp=np.linalg.norm(rel,axis=1); k=9.81*sp/vt**2; f=1/(1+k*dt); acc=np.zeros((n,3)); acc[:,2]=-9.81; acc[:,0]+=2.2*np.sin(t*7+wob[:,0]); acc[:,1]+=2.2*np.sin(t*6.3+wob[:,1]); V=np.where(fly[:,None],A+(rel+acc*dt)*f[:,None],0); P=P+V*dt
        for c,R,hz in ((cl_,.21,.06),(cu,.06 if suck else UP[tag][0]*1.0+UP[tag][1]*.5,.25*UP[tag][0]/1.1+.05)):          # round the drones, not through them
            e=P-c; h=np.hypot(e[:,0],e[:,1]); m=fly&(h<R)&(np.abs(e[:,2])<hz); P[m,:2]+=(e[m,:2]/(h[m,None]+1e-6))*(R-h[m,None])*.35
        g=fly&(P[:,2]<.024); P[g,2]=.024; hs=np.linalg.norm(A[g,:2],axis=1); V[g,2]=np.where(hs>1.6,r.uniform(.2,1.9,g.sum())*np.minimum(hs/3,1.4),0); V[g,:2]*=.6
        m=(kind==2)&(P[:,2]<=.025)&(np.linalg.norm(V,axis=1)<.6)|(kind==2)&(np.hypot(P[:,0],P[:,1])>edge); P[m]=np.c_[r.uniform(a[0],a[1],m.sum()),r.uniform(a[2],a[3],m.sum()),np.full(m.sum(),a[4])]; V[m]=(0,0,-VT)
        if i%4==0: O.append(P.astype(np.float32)); OV.append(V.astype(np.float32)); ts.append(t)
    O=np.array(O); OV=np.array(OV); np.savez(f'{H}/data/leaves_{out or tag}.npz',t=np.array(ts,np.float32),P=O,V=OV,kind=kind,ph=phase(P0=O,V=OV)); k=kind==0
    print(tag,O.shape,'pile left at 10 s: %d of %d'%((np.hypot(O[-1][k,0],O[-1][k,1])<.8).sum(),k.sum()),'half gone at %.1f, 90%% at %.1f'%tuple(ts[int(np.argmax((np.hypot(O[:,k,0],O[:,k,1])>1.0).mean(1)>q))] for q in (.5,.9)),'highest pile leaf %.1f'%O[:,k,2].max(),'speed top %.1f'%np.linalg.norm(OV,axis=2).max(),flush=True)
N=(-1.7,1.7,-1.5,1.7,8.)
if __name__=='__main__':
    for x in sys.argv[1:]:
        if x=='e': sim('b4',2.5,7.,npile=3400,nfloor=2200,nair=2000,box=(-3.,3.,-2.4,2.8,9.),PT=4.5,PK=7,edge=5.,out='e')
        elif x[0]=='b': sim(x,1.5,9.,npile=3400,nfloor=2200,nair=3400,box=(-3.,3.,-2.4,2.8,9.),PT=float(os.environ.get('PT',4.6)),PK=float(os.environ.get('PK',26)),edge=5.)
        elif x=='w': sim('f1',3.,10.5,nair=1500,box=(-1.1,1.1,-.9,.9,6.6),out='w',suck=1,npile=10,nfloor=10)
        else: sim(x,2.,9.5,nair=420,box=N)
