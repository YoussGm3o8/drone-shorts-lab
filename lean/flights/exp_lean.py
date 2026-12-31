"""runs/<tag>/phys.npy -> data/lean_XX.json. 100 frames a second, tips at 2.5 s, y = 0 where it tips. NED metres, quaternion w x y z"""
import json,numpy as np,sys
R=lambda a,k:[round(float(x),k) for x in np.asarray(a).ravel()]
for tag,name in (a.split(':') for a in sys.argv[2:]):
    Q=np.load(f'runs/{tag}/phys.npy'); x=Q[:,34]; i0=np.where(x>-900)[0][0]; q=Q[:,4:8]; ln=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1))); k=i0+np.argmax(ln[i0:]>1); t0=Q[k,0]-2.5; X0=Q[k,1]
    t=np.arange(t0,min(t0+9.5,Q[-1,0]),.01); i=np.clip(np.searchsorted(Q[:,0],t),0,len(Q)-1); A=Q[i]; P=A[:,1:4].copy(); P[:,0]-=X0; tr=np.where(A[:,34]>-900,A[:,34]-X0,(Q[i0,34]-X0)-27.8*(Q[i0,0]-t)); h=Q[:,37]>0
    g=Q[i0:np.argmax(h) if h.any() else None]; m=np.argmin(g[:,36]); ev=dict(tip=2.5,hit=round(float(Q[np.argmax(h),0]-t0),3) if h.any() else None,near=[round(float(g[m,0]-t0),3),round(float(g[m,36]),3)])
    o=dict(t0=0,dt=.01,n=len(t),p=R(P,4),q=R(A[:,4:8],5),v=R(A[:,8:11],3),rps=R(A[:,30:34],1),ch=dict(train=R(tr,3),gap=R(np.where(A[:,34]>-900,A[:,36],99),3),lean=R(ln[i],1)),ev=ev); f=f'{sys.argv[1]}/{name}.json'; json.dump(o,open(f,'w'),separators=(',',':')); print(name,len(t),ev,round(float(X0),2))
