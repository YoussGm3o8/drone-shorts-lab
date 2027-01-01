"""the simulator's own log (400 a second) to the small track the video uses (50 a second).  python export.py <tag> [from second]
columns: t, north, east, down, turn (w x y z), four motors in rev/s, boat's place, boat's speed, wet, motors dead, amps, Ah used"""
import numpy as np,sys
n=sys.argv[1]; t0=float(sys.argv[2]) if len(sys.argv)>2 else 95.
P=np.load(f'runs/{n}/phys.npy'); a=int(np.searchsorted(P[:,0],t0-1e-6)); A=np.c_[P[a::8,:8],P[a::8,30:40]].astype(np.float32); np.savez_compressed(f'../data/{n}.npz',a=A); print(n,A.shape)
