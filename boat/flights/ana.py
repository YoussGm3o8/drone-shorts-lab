import numpy as np,sys
P=np.load(f'runs/{sys.argv[1]}/phys.npy'); T=P[:,0]; p=P[:,1:4]; v=P[:,8:11]; c=30+0; n=1+3+4+3+3+16; rps=P[:,n:n+4]; bx,bv,wet,dead,amp,used=P[:,n+4:n+10].T
a=np.flatnonzero(p[:,2]<-.05)[0]; w=np.flatnonzero(wet>0); w=w[0] if len(w) else len(T)-1
for t in np.arange(T[a]-1,T[-1],float(sys.argv[2]) if len(sys.argv)>2 else 4): i=min(np.searchsorted(T,t),len(T)-1); print(f'{T[i]:7.1f} n {p[i,0]:7.1f} e {p[i,1]:5.1f} up {-p[i,2]:5.1f} v {np.hypot(*v[i,:2])*3.6:5.1f} km/h vz {-v[i,2]:5.2f} boat {bx[i]:6.1f} {bv[i]*3.6:4.1f} apart {np.hypot(p[i,0]-bx[i],p[i,1]):6.1f} rps {rps[i].mean():4.0f} used {used[i]*1000:.0f}')
print('takeoff',T[a],'wet',T[w],p[w],'boat',bx[w],'vz',v[w])
