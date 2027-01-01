import numpy as np,sys
for f in sys.argv[1:]:
    a=np.fromfile(f,'f4').reshape(-1,25); a=a[a[:,1]>=0]; qx,qy=a[:,6],a[:,7]; tilt=np.degrees(np.arccos(np.clip(1-2*(qx**2+qy**2),-1,1)))
    for s in np.arange(0,16,1.0):
        m=(a[:,1]>=s)&(a[:,1]<s+1)
        if m.any(): b=a[m]; print(f"{s:4.0f}s x {b[-1,2]-a[0,2]:6.1f} y {b[-1,3]-a[0,3]:5.1f} alt {-b[:,4].min():.1f} {-b[:,4].max():.1f} U {b[:,13].mean():5.1f} tilt {tilt[m].mean():4.0f} {tilt[m].max():4.0f} A {b[:,12].mean():5.0f} rpm {b[:,17:21].mean()*9.55:6.0f} max {b[:,17:21].max()*9.55:6.0f}")
