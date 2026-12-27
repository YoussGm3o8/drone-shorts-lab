"""The sheet of paper: a net of points that tears along jagged lines, pushed by the drone's real path. python paper.py <tag> -> runs/paper.npz"""
import numpy as np,sys,time
P=np.load(f'runs/{sys.argv[1]}/phys.npy'); XW=70.; T=P[:,0]; nose=P[:,1]+.30; t0=np.interp(XW,P[:,1][T>50],T[T>50])
W=1.64; ZC=float(np.interp(t0,T,-P[:,3])); n=74; h=W/n; r=np.random.default_rng(4); g=np.linspace(-W/2,W/2,n+1); Y,Z=np.meshgrid(g,g,indexing='ij'); J=r.uniform(-.28,.28,(n+1,n+1,2))*h; J[0]=J[-1]=0; J[:,0]=J[:,-1]=0; Y=Y+J[...,0]; Z=Z+J[...,1]
idx=np.arange((n+1)**2).reshape(n+1,n+1); a,b,c,d=idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]; sw=r.random(a.shape)<.5; F=np.concatenate([np.stack([a,b,c],-1)[sw],np.stack([a,c,d],-1)[sw],np.stack([a,b,d],-1)[~sw],np.stack([b,c,d],-1)[~sw]]); V=np.c_[Y.ravel(),Z.ravel()]
cen=V[F].mean(1); C0=(float(np.interp(t0,T,-P[:,2])),0.); q=cen-np.array(C0); R=np.hypot(*q.T); th=np.arctan2(q[:,1],q[:,0]); K=11; cut=np.sort((np.arange(K)+r.uniform(-.28,.28,K))/K*2*np.pi-np.pi)
wob=lambda R,k:sum(np.sin(R*f*(1+.13*k)+k*1.7*i)*a for i,(f,a) in enumerate(((7,.16),(19,.09),(47,.06)),1)); S=np.zeros(len(F),int)
for k in range(K): S+=(th>cut[k]+wob(R,k))
S%=K; RM=r.uniform(.42,.70,K); lab=np.where(R<.055,100,S)                                          # a small round bit in the middle flies off
# short side tears inside the petals
for k in range(K):
    m=(S==k)&(R>.055); y=(R-(.24+.10*r.random())-.05*np.sin(th*23+k))>0
    if k%4==1: lab[m&~y]=200+k                                                                    # this tip comes off
vR=np.hypot(*(V-np.array(C0)).T); vt=np.arctan2(V[:,1]-C0[1],V[:,0]-C0[0]); vk=np.zeros(len(V),int)
for k in range(K): vk+=(vt>cut[k])
vk%=K; one=vR>np.minimum(RM[vk],RM[(vk-1)%K])
key={}; X=[]; F2=np.zeros_like(F)
for i,f in enumerate(F):
    for j,v in enumerate(f):
        k=(v,-1 if one[v] else lab[i])
        if k not in key: key[k]=len(X); X.append(V[v])
        F2[i,j]=key[k]
src=np.array([k[0] for k in key]); X=np.array(X); N=len(X); x=np.c_[np.zeros(N),X[:,0],X[:,1]+ZC]; x0=x.copy(); w=np.ones(N); e=np.maximum(abs(X[:,0]),abs(X[:,1]))>W/2-1e-6; w[e]=0
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[0,2]]]),1),axis=0)
adj={}                                                                                            # bending: the two corners across each shared edge
for f in F2:
    for i in range(3): adj.setdefault(tuple(sorted((f[i],f[(i+1)%3]))),[]).append(f[(i+2)%3])
B=np.array([v for v in adj.values() if len(v)==2]); L=[]; by={}
for i,s in enumerate(src): by.setdefault(s,[]).append(i)
for v in by.values(): L+=[(v[i],v[j]) for i in range(len(v)) for j in range(i)]
L=np.array(L); ln=np.linalg.norm; EL=ln(x[E[:,0]]-x[E[:,1]],axis=1); BL=ln(x[B[:,0]]-x[B[:,1]],axis=1); alive=np.ones(len(L),bool); str_=r.uniform(.0007,.0016,len(L)); LV=src[L[:,0]]; nbr=ln(x[L[:,0]][:,None,1:]-x[L[:,0]][None,:,1:],axis=2)<h*1.9; print(N,'points',len(E),len(B),len(L),'t0',t0,'height',ZC)
def colour(A):
    out=[]; left=np.arange(len(A))
    while len(left):
        used=np.zeros(N,bool); keep=[]; rest=[]
        for i in left:
            if used[A[i,0]] or used[A[i,1]]: rest.append(i)
            else: used[A[i]]=True; keep.append(i)
        out.append(np.array(keep)); left=np.array(rest)
    return out
CE,CB,CL=colour(E),colour(B),colour(L); print(len(CE),len(CB),len(CL))
def qR(q): w,a,b,c=q; return np.array([[1-2*(b*b+c*c),2*(a*b-w*c),2*(a*c+w*b)],[2*(a*b+w*c),1-2*(a*a+c*c),2*(b*c-w*a)],[2*(a*c-w*b),2*(b*c+w*a),1-2*(a*a+b*b)]])
def drone(t): j=np.searchsorted(T,t)-1; u=(t-T[j])/(T[j+1]-T[j]); p=P[j,1:4]*(1-u)+P[j+1,1:4]*u; q=P[j,4:8]*(1-u)+P[j+1,4:8]*u; q/=ln(q); return np.array([p[0]-XW,-p[1],-p[2]]),qR((q[0],q[1],-q[2],-q[3])),P[j,8:11]*(1,-1,-1)
a_=[(np.cos(k),np.sin(k),0) for k in np.radians([45,135,-45,-135])]; caps=[((0,0,-.004),(.25*u[0],.25*u[1],-.004),.012) for u in a_]+[((.25*u[0],.25*u[1],0),(.25*u[0],.25*u[1],.035),.017) for u in a_]+[((-.08,0,.01),(.08,0,.012),.052)]+[((.21*u[0],.21*u[1],-.01),(.225*u[0],.225*u[1],-.09),.008) for u in a_]
def push(x,xo,t,dt):
    c,R,vd=drone(t); m=np.where((abs(x[:,0]-c[0])<.45)&(abs(x[:,1]-c[1])<.45)&(abs(x[:,2]-c[2])<.35))[0]
    if not len(m): return
    l=(x[m]-c)@R; D=np.full(len(m),9.); nn=np.zeros((len(m),3))
    for p,q,rr in caps:
        p,q=np.array(p),np.array(q); d=q-p; u=np.clip(((l-p)@d)/(d@d),0,1)[:,None]; v=l-p-u*d; k=ln(v,axis=1)+1e-9; s=k-rr; o=s<D; D[o]=s[o]; nn[o]=(v/k[:,None])[o]
    for u in a_:                                                                                    # spinning propellers: a flat lens, 28 cm across
        v=(l-(.25*u[0],.25*u[1],.040)); k=v/np.array((.145,.145,.014)); q=ln(k,axis=1)+1e-9; g=k/np.array((.145,.145,.014)); gl=ln(g,axis=1)+1e-9; s=(q-1)*q/gl; o=s<D; D[o]=s[o]; nn[o]=(g/gl[:,None])[o]
    o=D<.004; i=m[o]
    x[i]+=((.004-D[o])[:,None]*nn[o])@R.T; rel=(x[i]-xo[i])-vd*dt; x[i]-=rel*.25
dt=1/5000; v=np.zeros_like(x); t=t0-.045; g=np.array((0,0,-9.81)); out=[]; tt=[]; nx=t; tc=time.time(); fr=[drone(t)[0]]
def solve(A,CC,L0,k,comp=1.,live=None):
    for c in CC:
        if live is not None: c=c[live[c]]
        i,j=A[c,0],A[c,1]; d=x[j]-x[i]; l=ln(d,axis=1)+1e-12; s=w[i]+w[j]; q=(l-(0 if L0 is None else L0[c]))/l/np.maximum(s,1e-9)*k*(s>0); q=np.where((l<(0 if L0 is None else L0[c])),q*comp,q); d*=q[:,None]; x[i]+=d*w[i][:,None]; x[j]-=d*w[j][:,None]
END=float(sys.argv[2]) if len(sys.argv)>2 else .95
while t<t0+END:
    late=t>t0+.12; step=dt*(2.5 if late else 1); xo=x.copy(); fa=0
    A=x[F2]; nrm=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]); ar=ln(nrm,axis=1)+1e-12; nu=nrm/ar[:,None]; vf=v[F2].mean(1); vn=(vf*nu).sum(1); f=-(1.2*.5*ar*vn*(.6+abs(vn)))[:,None]*nu/3; acc=np.zeros_like(x); [np.add.at(acc,F2[:,k],f) for k in range(3)]; mp=.10*h*h; acc=acc/mp; al=ln(acc,axis=1); acc*=np.minimum(1,.5*ln(v,axis=1)/step/(al+1e-9))[:,None]
    v+=(g+acc)*step*w[:,None]; x=x+v*step
    for _ in range(2): solve(E,CE,EL,1.,.75); solve(L,CL,None,1.,1.,alive)
    solve(B,CB,BL,.22 if not late else .4); gap=ln(x[L[:,0]]-x[L[:,1]],axis=1); 
    push(x,xo,t,step); d=ln(x[L[:,0]]-x[L[:,1]],axis=1); tip=nbr[:,~alive].any(1); near=alive&(d>np.where(tip,str_*.35,str_)); 
    alive&=~near
    lo=x[:,2]<.004; x[lo,2]=.004; v=(x-xo)/step; sp=ln(v,axis=1); v*=np.minimum(1,30/(sp+1e-9))[:,None]; t+=step
    if t>=nx: out.append(x.astype(np.float32).copy()); tt.append(t-t0); nx+=1/600 if t<t0+.16 else 1/200
out=np.array(out); np.savez_compressed('runs/paper.npz' if END>.9 else '/tmp/paper.npz',x=out,t=np.array(tt),f=F2,uv=X/W+.5,t0=t0,z=ZC,xw=XW,tip=lab); print('done',out.shape,round(time.time()-tc),'s, torn',(~alive).sum(),'of',len(L))
for q in (-.02,0,.02,.05,.1,.3,.9): k=np.searchsorted(tt,q); k=min(k,len(tt)-1); print(q,out[k].min(0).round(2),out[k].max(0).round(2))
