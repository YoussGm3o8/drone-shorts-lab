"""A drone falling with its motors off, in five pieces: the body, and the four propellers out on the arms. Every piece feels the air at its own spot (v + w x r), so the slowing of the swinging comes out of the same published drag and isn't a guess.
Totals match UAS 1 of the 2023 wind tunnel table (cos^2 between .576 flat and .225 edge on, on .0241 m2). Free propellers add `free` of the flat value, gone past 53 degrees.
axial=1: that extra pushes along the propeller's axis, as a windmill's does (then it also gives lift). axial=0: straight along the wind.
Many falls at once, numpy. NED, body forward right down."""
import numpy as np
C0,C90,S=.576,.225,.0241; RHO=1.225; G=9.80665
def rot(q,v):  # body to earth
    w=q[:,:1]; u=q[:,1:]; t=2*np.cross(u,v); return v+w*t+np.cross(u,t)
def inv(q,v): return rot(q*np.array([1,-1,-1,-1.]),v)
def loads(vb,w,p):
    """force and moment on the body. p: dict of arrays (n,)"""
    n=len(vb); F=np.zeros((n,3)); M=np.zeros((n,3)); a=.107*np.sqrt(.5); zr=-p['zr']; R=[(0,0,0,1-p['out'],0)]+[(x,y,1,p['out']/4,.25) for x in (a,-a) for y in (a,-a)]
    for x,y,pr,k,fk in R:
        r=np.stack([np.full(n,x)+p['ox'],np.full(n,y)+p['oy'],zr*pr+p['zb']*(1-pr)],1); v=vb+np.cross(w,r); sp=np.linalg.norm(v,axis=1)+1e-9; c=v[:,2]/sp; q=.5*RHO*S*sp; C=C90+(C0-C90)*c*c; f=-(q*C*k)[:,None]*v
        L=p['lift']*(C0-C90)*c*sp*q*k; f+=np.stack([L*c*v[:,0]/sp,L*c*v[:,1]/sp,-L*(1-c*c)],1)      # lift=1: all of the flat part pushes square to the plate
        if pr:
            e=p['free']*C0*np.maximum(0,(np.abs(c)-.6)/.4)*fk*q; ax=e*sp/np.maximum(np.abs(c),.5)*np.sign(c); f+=np.where(p['axial'][:,None]>0,np.stack([0*ax,0*ax,-ax],1),-e[:,None]*v)
        F+=f; M+=np.cross(r,f)
    return F,M
def fall(h,v0,tilt,p,seed=0,dt=1/400,gust=.5,w0=0.,T=14,track=None):
    """time to the ground, distance. v0 m/s forward, tilt degrees nose down"""
    n=len(p['zr']); r=np.random.default_rng(seed); q=np.zeros((n,4)); t=-np.radians(tilt)/2; q[:,0]=np.cos(t); q[:,2]=np.sin(t); w=np.zeros((n,3)); w[:,1]=w0; v=np.zeros((n,3)); v[:,0]=v0; x=np.zeros((n,3)); I=np.array([.00045,.00055,.00085])*p['I'][:,None]; m=.249; tt=np.full(n,np.nan); g=np.zeros((n,3)); tr=[]
    for i in range(int(T/dt)):
        g+=-g*dt/.5+gust*np.sqrt(2*dt/.5)*r.standard_normal((n,3)); F,M=loads(inv(q,v-g),w,p); a=rot(q,F)/m; a[:,2]+=G; v+=a*dt; x+=v*dt; w+=(M-np.cross(w,I*w))/I*dt; z=np.concatenate([-(q[:,1:]*w).sum(1,keepdims=True),q[:,:1]*w+np.cross(q[:,1:],w)],1); q+=z*dt/2; q/=np.linalg.norm(q,axis=1,keepdims=True)
        d=np.isnan(tt)&(x[:,2]>=h); tt[d]=(i+1)*dt
        if track and i%40==0: tr.append(np.r_[i*dt,x[track-1],v[track-1],q[track-1]])
        if not np.isnan(tt).any(): break
    return (tt,np.array(tr)) if track else tt
def draw(n,r,**k):
    u=lambda a,b:r.uniform(a,b,n); p=dict(zr=u(.000,.018),zb=u(-.004,.004),out=u(.3,.7),free=r.choice([0,.75,1.1],n).astype(float),axial=r.integers(0,2,n).astype(float),lift=u(0,.5),I=u(.8,1.25),ox=r.normal(0,.0012,n),oy=r.normal(0,.0012,n)); p.update({a:np.full(n,float(b)) for a,b in k.items()}); return p
