"""makes the small tracks that the picture uses, out of the simulator's logs"""
import numpy as np,sys
for n in map(int,sys.argv[1:]):
    z=np.load(f'b{n}.npz'); P=z['P']; t=P[:,0]-z['t0']; T=float(z['T']); keep=(t>-1)&((t<75)|(t>T-60)|(np.arange(len(t))%50==0)); P=P[keep]; t=t[keep]; q=P[:,4:8]*[1,1,-1,-1]; q/=np.linalg.norm(q,axis=1)[:,None]
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0: q[i]*=-1
    p=np.c_[P[:,1],-P[:,2],-P[:,3]]; m=(t>20)&(t<60); p[:,:2]-=p[m,:2].mean(0); p[:,2]-=.045; rps=P[:,30:34]; i=np.nonzero((p[:,2]<.01)&(t>30))[0]; touch=t[i[0]] if len(i) else t[-1]
    up=np.nonzero(p[:,2]>.02)[0][0]; np.savez_compressed(f'../data/b{n}.npz',t=t,p=p.astype(np.float32),q=q.astype(np.float32),rps=rps.astype(np.float32),soc=P[:,34].astype(np.float32),P=P[:,37].astype(np.float32),T=T,touch=touch,up=t[up]); print(n,len(t),'up',round(t[up],2),'T',round(T/60,2),'touch',round(touch/60,2),'soc',P[i[0] if len(i) else -1,34].round(3),'rps hover',rps[m].mean().round(1),'rps end',rps[(t>T-3)&(t<T)].mean().round(1)); 
    e=[np.interp(touch-s,t,p[:,2]).round(2) for s in (30,20,14,10,7,5,3,2,1,0)]; print('   height before touch 30,20,14,10,7,5,3,2,1,0 s:',*e)
    e=[np.interp(up+[t[up]-up][0]+s if 0 else t[up]+s,t,p[:,2]).round(2) for s in (0,.3,.6,1,1.5,2,3)]; print('   take-off 0,.3,.6,1,1.5,2,3 s:',*e)
