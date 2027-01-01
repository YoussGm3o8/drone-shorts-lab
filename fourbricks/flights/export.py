"""small copies of the flights for the drawing: about 100 rows a second"""
import numpy as np,sys,os
C=[*range(14),30,31,32,33,34,35,36,37,38,39,40,41,42,43]
o=sys.argv[1]; os.makedirs(o,exist_ok=True)
for t in sys.argv[2:]:
    P=np.load(f'runs/{t}/phys.npy',mmap_mode='r'); a=P[P[:,0]>=43.5] if P[-1,0]>43.5 else P; A=np.array(a[::4][:,C],np.float32); np.savez_compressed(f'{o}/{t}.npz',P=A); print(t,A.shape,A[0,0],A[-1,0],round(os.path.getsize(f'{o}/{t}.npz')/1e6,2),'MB')
