import numpy as np,sys
for tag in sys.argv[2:]:
    P=np.load(f'runs/{tag}/phys.npy'); T=P[:,0]; print(tag,P.shape,'dt',np.diff(T).mean()); q=P[:,4:8]; ti=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1)))
    a,b,s=map(float,sys.argv[1].split(','))
    for t in np.arange(a,b,s):
        i=min(np.searchsorted(T,t),len(T)-1); p=P[i]; print(f'{t:6.2f} N {p[1]:6.2f} E {p[2]:6.2f} h {-p[3]-.27:6.2f} v {np.hypot(p[8],p[9]):4.1f} tilt {ti[i]:4.0f} rps',p[30:34].round().astype(int),'brick',(p[34:37]-p[1:4]).round(2),'T %.0f'%p[37],'brk',p[38:42].astype(int))
