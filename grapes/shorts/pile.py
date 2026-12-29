"""Drops 56 grapes one by one into the bowl and writes down where every one of them is. Grapes are balls here (r=10.3 mm, 4.9 g) with friction, so they pile up and roll like real ones.
The picture and the counter use the same run, so the number on screen is the number in the bowl."""
import numpy as np, sys
R=.0103; M=.0049; I=.4*M*R*R; G=9.81; N=56
PROF=np.array([(0,0),(.034,0),(.042,.0035),(.049,.011),(.055,.024),(.0595,.040),(.0625,.054)])
def wall(p):
    """gap between a ball and the bowl, and the direction away from the bowl"""
    r=np.hypot(p[:,0],p[:,1])+1e-12; best=np.full(len(p),1e9); nr=np.zeros(len(p)); nz=np.zeros(len(p))
    for a,b in zip(PROF[:-1],PROF[1:]):
        d=b-a; u=np.clip(((r-a[0])*d[0]+(p[:,2]-a[1])*d[1])/(d@d),0,1); cx=a[0]+u*d[0]; cz=a[1]+u*d[1]; dx,dz=r-cx,p[:,2]-cz; s=np.hypot(dx,dz)+1e-12; k=s<best; best[k]=s[k]; nr[k]=(dx/s)[k]; nz[k]=(dz/s)[k]
    return best-R,np.c_[nr*p[:,0]/r,nr*p[:,1]/r,nz]
def run(gap=.42,seed=5,dt=1.2e-4,K=900.,fps=120):
    rg=np.random.default_rng(seed); p=np.zeros((N,3)); p[:,2]=-1; v=np.zeros((N,3)); w=np.zeros((N,3)); q=rg.normal(size=(N,4)); q/=np.linalg.norm(q,axis=1)[:,None]; c=2*.45*np.sqrt(K*M/2); mu=.45; out=[]; n=0; T=N*gap+3.; iu=np.triu_indices(N,1); T0=np.zeros(N); top=0
    for s in range(int(T/dt)):
        t=s*dt
        if n<N and t>=n*gap:
            a=rg.random()*6.283; d=.030*np.sqrt(rg.random()) if n<N-1 else .004; z=(p[:n,2].max()+R if n else 0); p[n]=(d*np.cos(a),d*np.sin(a),max(z,.03)+.050); v[n]=(0,0,-.35); w[n]=rg.normal(0,6,3); T0[n]=t; n+=1
        P=p[:n]; F=np.zeros((n,3)); Q=np.zeros((n,3)); F[:,2]-=M*G
        i,j=np.triu_indices(n,1) if n>1 else (np.zeros(0,int),)*2
        if len(i):
            d=P[i]-P[j]; L=(d*d).sum(1); k=L<(2*R)**2; i,j,d=i[k],j[k],d[k]; L=np.sqrt(L[k])+1e-12; e=d/L[:,None]; o=2*R-L; rv=v[i]-v[j]; un=(rv*e).sum(1); fn=np.maximum(0,K*o-c*un); vt=rv-un[:,None]*e-np.cross(w[i]+w[j],e)*R; s_=np.linalg.norm(vt,axis=1)+1e-9; ft=-vt*(np.minimum(mu*fn/s_,.25*c))[:,None]; f=e*fn[:,None]+ft
            np.add.at(F,i,f); np.add.at(F,j,-f); tq=np.cross(e,ft)*-R; np.add.at(Q,i,tq); np.add.at(Q,j,tq)
        g,e=wall(P); k=g<0
        if k.any():
            un=(v[:n][k]*e[k]).sum(1); fn=np.maximum(0,-K*2*g[k]-c*un); vt=v[:n][k]-un[:,None]*e[k]-np.cross(w[:n][k],e[k])*R; s_=np.linalg.norm(vt,axis=1)+1e-9; ft=-vt*(np.minimum(mu*fn/s_,.25*c))[:,None]; F[k]+=e[k]*fn[:,None]+ft; Q[k]+=np.cross(e[k],ft)*-R
        v[:n]+=F/M*dt; w[:n]=(w[:n]+Q/I*dt)*(1-2.2*dt); p[:n]+=v[:n]*dt
        a=w[:n]*dt/2; b=q[:n]; q[:n]=b+np.c_[-(a*b[:,1:]).sum(1),a*b[:,:1]+np.cross(a,b[:,1:])]
        if s%round(1/fps/dt)==0: q/=np.linalg.norm(q,axis=1)[:,None]; out.append((t,n,p.copy(),q.copy()))
    return out,T0
if __name__=='__main__':
    o,T0=run(); t=np.array([x[0] for x in o]); P=np.array([x[2] for x in o]); Q=np.array([x[3] for x in o]); np.savez_compressed('data/pile.npz',t=t,P=P.astype(np.float32),Q=Q.astype(np.float32),T0=T0)
    for n in (35,47,55,56):
        i=np.searchsorted(t,T0[n-1]+.40); p=P[i][:n]; r=np.hypot(p[:,0],p[:,1]); print(n,'top',(p[:,2].max()+R).round(4),'lowest',p[:,2].min().round(4),'max r',r.max().round(4),'outside',(r>.0625).sum(),(p[:,2]<0).sum(),'mean z',p[:,2].mean().round(4))
