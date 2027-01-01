"""python getdata.py out=run ...  cuts a flight out of the log: 6 s before the motors come on to 5 s after"""
import sys,json,numpy as np,os
R=os.path.expanduser('~/fl/flights/restart/')
S={json.loads(l)['tag']:json.loads(l) for l in open(R+'results.jsonl')}
for x in sys.argv[1:]:
    o,t=x.split('='); P=np.load(R+f'runs/{t}/phys.npy'); r=P[:,30:34].mean(1); off=[i for i in range(1,len(P)) if P[i,14:18].mean()<1050 and P[i-1,14:18].mean()>1400][-1] if 0 else None
    pw=P[:,14:18].mean(1); z=-P[:,3]-.045; i0=np.flatnonzero((z>90)&(pw<1450))[0]; on=i0+np.flatnonzero(z[i0:]<=S[t]['on']+.004)[0]; a=max(0,on-7200); b=min(len(P),on+6000); Q=np.c_[P[a:b,:8],P[a:b,30:34]][::4].astype(np.float64); np.savez_compressed(f'data/{o}.npz',P=Q,on=P[on,0],off=P[i0,0]); print(o,t,'off for',round(P[on,0]-P[i0,0],2),'s, on at',round(z[on],2))
