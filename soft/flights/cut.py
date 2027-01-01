import numpy as np,os
for tag,a,b in (('t0',0,8),('t33',0,8),('t67',0,8),('t100',0,9.5),('s4_100',0,8),('s3_100',0,9)):
    P=np.load(f'runs/{tag}/phys.npy'); t=P[:,0]-44.03; k=(t>=a-.5)&(t<=b); P=P[k][::2]; t=t[k][::2]
    A=np.c_[t,P[:,1:8],P[:,30:34],P[:,35:39],P[:,39:43],P[:,43:103]].astype(np.float32)
    np.savez_compressed(os.path.expanduser(f'~/softsrc/data/{tag}.npz'),P=A)
    w,x,y,z=A[:,4:8].T; up=1-2*(x*x+y*y); tilt=np.degrees(np.arccos(np.clip(up,-1,1)))
    print(tag,A.shape,round(1/np.median(np.diff(A[:,0]))))
    for s in np.arange(0,b,.5):
        i=np.searchsorted(A[:,0],s); i=min(i,len(A)-1); print(f'  {s:4.1f} x{A[i,1]:6.2f} y{-A[i,2]:6.2f} z{-A[i,3]:5.2f} tilt{tilt[i]:5.0f} T{A[i,12:16].sum():5.1f} arms',*A[i,16:20].round(0).astype(int))
