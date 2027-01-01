"""bakes the foam pattern of the water once, a 16 m square that repeats: threads of foam between round holes. python lace.py -> lace.exr"""
import numpy as np, cv2, os
from scipy.spatial import cKDTree
S=16.; N=3072; r=np.random.default_rng(5); g=(np.arange(N)+.5)*S/N; X,Y=np.meshgrid(g,g)
def noise(f0,octs,rough,seed):
    k=np.fft.fftfreq(N,1/N)/S; K=np.hypot(*np.meshgrid(k,k)); o=np.zeros((N,N)); a=1.; tot=0; q=np.random.default_rng(seed)
    for i in range(octs):
        f=f0*2**i; F=np.exp(-((np.log2(np.maximum(K,1e-6)/f))/.45)**2); n=np.fft.ifft2(np.fft.fft2(q.normal(size=(N,N)))*F).real; o+=a*n/n.std(); tot+=a*a; a*=rough
    return o/np.sqrt(tot)
wx,wy=noise(.75,2,.5,1)*.05,noise(.75,2,.5,2)*.05; P=np.c_[((X+wx)%S).ravel(),((Y+wy)%S).ravel()]
def edge(sc,seed):
    n=round(S*sc); q=np.random.default_rng(seed); i=np.stack(np.meshgrid(np.arange(n),np.arange(n)),-1).reshape(-1,2); c=(i+q.random((n*n,2)))/n*S; T=cKDTree(c%S,boxsize=S); out=np.empty(len(P),np.float32)
    for a in range(0,len(P),1<<20):
        p=P[a:a+(1<<20)]; _,j=T.query(p,k=6,workers=4); C=(c%S)[j]; d=C-p[:,None]; d-=S*np.round(d/S); A=d[:,:1]; B=d[:,1:]; m=(A+B)/2; v=B-A; e=(m*v).sum(-1)/np.linalg.norm(v,axis=-1); out[a:a+(1<<20)]=e.min(1)*sc
    return out.reshape(N,N)
nn=.5+.10*noise(2.2,7,.65,3); L=(nn-.55*edge(2.3,6)-.9*edge(6.5,7)).astype(np.float32); print(L.min(),L.max(),L.mean(),L.std())
os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'; np.save('lace.npy',L.astype(np.float16))
# the small ripples of the water, as slopes, same spectrum as the kit's two moving noises. icesea.py slides two copies of it against each other
def octs(sc,n,ro,std,seed):
    k=np.fft.fftfreq(N,1/N)/S; K=np.hypot(*np.meshgrid(k,k)); o=np.zeros((N,N)); q=np.random.default_rng(seed); a=1.
    for i in range(n):
        f=.31*sc*2**i; F=np.exp(-((K-f)/(f*.42))**2); m=np.fft.ifft2(np.fft.fft2(q.normal(size=(N,N)))*F).real; o+=a*m/m.std(); a*=ro
    return o*std/o.std()
h=.35*octs(5.,5,.6,.0576,11)+octs(1.3,4,.5,.068,12); gx=(np.roll(h,-1,1)-np.roll(h,1,1))/(2*S/N); gy=(np.roll(h,-1,0)-np.roll(h,1,0))/(2*S/N)
q=np.sqrt((gx**2).mean()); print('slope',q,'wanted .42'); gx*=.42/q; gy*=.42/q; np.save('ripple.npy',np.stack([gx,gy],-1).astype(np.float16))
