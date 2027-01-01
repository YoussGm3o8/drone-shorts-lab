import numpy as np,sys
for t in sys.argv[1:]:
    P=np.load(f'runs/{t}/phys.npy'); z=-P[:,3]-.14; i=np.flatnonzero(P[:,14:18].mean(1)>1180)[0]; print('==',t)
    for k in range(i,min(len(P),i+400*16),160):
        s=slice(k,k+160); q=P[s,4:8]; ti=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1))); w=np.degrees(P[s,11:13]); F=np.abs(np.fft.rfft(w[:,0]-w[:,0].mean(),2048)); print(round(P[k,0]-P[i,0],1),'z',z[s].mean().round(2),'tilt',ti.max().round(0),'rate',w.std(0).round(0),'Hz',round(float(np.fft.rfftfreq(2048,1/400)[F.argmax()]),1),'n,e',P[k,1:3].round(2),'arm',P[s,39:43].min().round(0),P[s,39:43].mean().round(0),P[s,39:43].max().round(0),'touch',sorted(set(P[s,34].astype(int))),'T',P[s,35:39].sum(1).mean().round(1))
