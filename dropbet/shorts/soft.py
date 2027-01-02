"""the kit paints puffs of smoke straight from a big picture, so small puffs came out speckled and shimmered. Here each puff uses a copy already shrunk to about its own size"""
import cv2,math,os,numpy as np
from r21 import post
_m=None
def mips():
    global _m
    if _m is None:
        T=np.stack(post.sheet()) if not isinstance(post.sheet(),np.ndarray) else post.sheet(); _m=[T.astype(np.float32)]
        while _m[-1].shape[1]>16: _m.append(np.stack([cv2.resize(x,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA) for x in _m[-1]]))
    return _m
VEL=None            # how far each puff moves on the screen while the shutter is open, pixels
def match(S,T):
    """S, T: the puffs of two frames next to each other. Gives how far each puff of S moved to get to T (nan where its twin isn't found): same picture, nearly the same turn and size"""
    V=np.full((len(S),2),np.nan)
    if not len(S) or not len(T): return V
    dt=T[None,:,5]-S[:,None,5]; dr=np.log(T[None,:,4]/S[:,None,4]); c=(dt/.03)**2+(dr/.15)**2+1e9*((T[None,:,6]!=S[:,None,6])|(np.abs(dt)>.08)|(np.abs(dr)>.6)); j=c.argmin(1); ok=c[np.arange(len(S)),j]<12; V[ok]=T[j[ok],:2]-S[ok,:2]; W=V.copy()
    for i in range(len(S)):          # puffs are written down in the order they left the drone, so neighbours in the list move alike
        q=V[max(0,i-6):i+7]; q=q[~np.isnan(q[:,0])]
        if len(q)>2: m=np.median(q,0); W[i]=m if np.isnan(V[i,0]) or np.hypot(*(V[i]-m))>12+.5*np.hypot(*m) else V[i]
    return W
_dev=post.develop
def develop(F,i,im,z,S,size=None):
    global VEL; x,j=F.at(i); VEL=None; L=[]
    if len(S):
        for d in (-1,1):
            p=F.path(i+d)[:-4]+'.npy'
            if 0<=j+d<x.n and os.path.exists(p): L.append(match(S,np.load(p))*d)
        if L: import warnings; warnings.simplefilter('ignore',RuntimeWarning); VEL=np.nan_to_num(np.nanmean(L,0))*(F.blur if x.blur is None else x.blur)
    return _dev(F,i,im,z,S,size)
def line(v):
    n=int(np.ceil(max(abs(v[0]),abs(v[1]))))|1; K=np.zeros((n+2,n+2),np.float32); m=4*n; t=np.linspace(-.5,.5,m); x,y=(n+1)/2+t*v[0],(n+1)/2+t*v[1]; a,b=np.floor(x).astype(int),np.floor(y).astype(int)
    for p,q,w in ((a,b,(1-x+a)*(1-y+b)),(a+1,b,(x-a)*(1-y+b)),(a,b+1,(1-x+a)*(y-b)),(a+1,b+1,(x-a)*(y-b))): np.add.at(K,(np.minimum(q,n+1),np.minimum(p,n+1)),w)
    return K/K.sum()
def puffs(im,z,S,k=1.):
    Vl=VEL if VEL is not None and len(VEL)==len(S) else np.zeros((len(S),2)); Vl=Vl[np.argsort(-S[:,3])]
    q=1/np.maximum(z,.02); q=cv2.morphologyEx(q.astype(np.float32),cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); z=1/np.maximum(cv2.GaussianBlur(q,(0,0),.8),1e-9); S=S[np.argsort(-S[:,3])]; h,w=z.shape; T=mips(); N=T[0].shape[1]
    for (x,y,R,d,r,th,c,al,*q),mv in zip(S,Vl):
        C=np.array(q[:3],np.float32); A=np.array(q[3:6],np.float32); sd=q[6:9]; ex,ey=np.abs(mv)/2+1; mb=np.hypot(*mv)>2; x0,x1,y0,y1=int(max(0,x-R*1.02-ex)),int(min(w,x+R*1.02+1+ex)),int(max(0,y-R*1.02-ey)),int(min(h,y+R*1.02+1+ey))
        if x1-x0<2 or y1-y0<2: continue
        v=max(0.,min(len(T)-1.001,math.log2(max(N/2/R,1e-3))+SOFT)); P=0
        for l,g in ((int(v),1-v%1),(int(v)+1,v%1)):
            if g<.02: continue
            n=T[l].shape[1]; s=n/2/R; cs,sn=math.cos(th)*s,math.sin(th)*s; M=np.array([[cs,sn,n/2-.5-cs*(x-x0)-sn*(y-y0)],[-sn,cs,n/2-.5+sn*(x-x0)-cs*(y-y0)]],np.float32); P=P+g*cv2.warpAffine(T[l][int(c)],M,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        if mb: P=cv2.filter2D(P,-1,line(mv),borderType=cv2.BORDER_REPLICATE)
        a=P[...,0]; a=(1-np.exp(-1.7*al*a))*np.clip((z[y0:y1,x0:x1]-d)/(r*.55)+.55,0,1); gx,gy=P[...,1]*math.cos(th)-P[...,2]*-math.sin(th),P[...,2]*math.cos(th)-P[...,1]*math.sin(th); l=np.clip(.50+.75*(gx*sd[0]+gy*sd[1])+.22*(P[...,0]-.5)+.12*sd[2],.06,1.5)[...,None]*1.25; a=a[...,None]; o=im[y0:y1,x0:x1]; o*=1-a; o+=(A+(C-A)*l)*a
    return im
SOFT=1.
post.puffs=puffs; post.develop=develop
