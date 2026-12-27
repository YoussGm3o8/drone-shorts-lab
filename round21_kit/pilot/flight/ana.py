import numpy as np,sys
for k in sys.argv[1:]:
    z=np.load(f'runs/{k}/bits.npz',allow_pickle=True); P=np.load(f'runs/{k}/phys.npy') if __import__('os').path.exists(f'runs/{k}/phys.npy') else None; t0=float(z['t0']); print(k,z['x'].shape,'vin',z['vin'],'dt',np.diff(z['t']).mean())
    x=z['x']; v=z['v']
    for d in (0,.05,.1,.2,.4,.8,1.5,3): 
        i=min(len(x)-1,int(d/ (z['t'][1]-z['t'][0]))); m=np.linalg.norm(x[i,:,:3]-x[0,:,:3],axis=1); s=f'+{d}: moved>5cm {(m>.05).sum()} max {m.max():.2f} vmax {np.linalg.norm(v[i,:,:3],axis=1).max():.1f} zmin {x[i,:,2].min():.3f}'
        if P is not None: j=min(len(P)-1,np.searchsorted(P[:,0],t0+d)); w,a,b,c=P[j,4:8]; s+=f' | drone n {P[j,1]:.2f} h {-P[j,3]:.2f} v {np.linalg.norm(P[j,8:11])*3.6:.0f} tilt {np.degrees(np.arccos(np.clip(1-2*(a*a+b*b),-1,1))):.0f}'
        print(s)
