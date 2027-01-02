"""python export.py name=tag ...  -> ../src/data/name.npz: time 0 is the motors losing power. Columns: t, place (north, east, down), turn (w x y z), propeller turns a second (4)"""
import sys,json,numpy as np; sys.path.insert(0,'lib'); from drop4 import make
R={json.loads(l)['tag']:json.loads(l) for l in open('results.jsonl')}
for x in sys.argv[1:]:
    n,tag=x.split('='); r=R[tag]; P=np.load(f'runs/{tag}/phys.npy'); t=P[:,0]-r['toff']; tg=r['tg']-r['toff']; i=np.searchsorted(t,-4.5); j=np.searchsorted(t,tg+2.2); S=np.arange(i,j,4); free=make(int(r['build'])).get('free',0) if isinstance(make(int(r['build'])),dict) else 0
    np.savez_compressed(f'../src/data/{n}.npz',P=np.c_[t[S],P[S,1:8],P[S,30:34]].astype(np.float32),tg=tg,free=free); print(n,tag,'tg',round(tg,3),'free',free,'rows',len(S))
