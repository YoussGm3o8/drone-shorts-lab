"""How much room each hole needs: the ROV's boxes, moved along the logged path, against the outline at the pose the hole was cut for."""
import json, sys, numpy as np; sys.path.insert(0,'lib'); import course as C
from scipy.spatial.transform import Rotation as R
d=json.load(open('data/sub6b.json')); p=np.array(d['p']).reshape(-1,3); q=np.array(d['q']).reshape(-1,4); t=d['t0']+d['dt']*np.arange(len(p))
go=[m[0] for m in d['marks'] if '@go' in m[1]][0]; i0=np.searchsorted(t,go); p0=p[i0].copy(); print('p0',p0,'go',go); 
P=p-np.array([p0[0],p0[1],-C.DEPTH if abs(p0[2]+5)<2 else p0[2]]); print('lat range',P[i0:,0].min(),P[i0:,0].max(),'z',P[i0:,2].min(),P[i0:,2].max())
BOX=[((-.24,.24),(-.17,.17),(-.135,.125)),((-.18,.18),(-.285,.285),(-.01,.10))]
def pts(b,k=9): return np.array([(x,y,z) for x in np.linspace(*b[0],k) for y in np.linspace(*b[1],k) for z in np.linspace(*b[2],k)])
def flu(qn): w,x,y,z=qn; r=R.from_quat([x,y,z,w]).as_matrix(); M=np.array([[0,1,0],[1,0,0],[0,0,-1.]]); return M@r@np.diag([1,-1,-1])
for (n,ro,pi,ya,name) in C.PANELS:
    N=flu(C.panel_q(ro,pi,ya)); need=-9; js=[]
    for i in range(i0,len(p)):
        if abs(P[i,1]-n)>.4: continue
        A=R.from_quat(q[i]).as_matrix(); js.append(i)
        X=np.vstack([pts(b) for b in BOX])@A.T+P[i]; X=X[abs(X[:,1]-n)<.06]          # part of the body inside the wall
        if not len(X): continue
        Y=(X-[0,n,0])@N                                                                # back in the cut pose's body axes
        dist=np.full(len(Y),9.)
        ax=int(np.argmax(abs(N[1])))                                                   # body axis along the way of travel
        for b in BOX:
            e=np.zeros(len(Y))
            for a in range(3):
                if a==ax: continue
                e=np.maximum(e,np.maximum(b[a][0]-Y[:,a],Y[:,a]-b[a][1]))
            dist=np.minimum(dist,e)
        need=max(need,dist.max())
    js=np.array(js); print('%-20s n %.1f t %.2f-%.2f  needs %.1f cm  lateral err %.1f vertical %.1f'%(name,n,t[js[0]],t[js[-1]],100*need,100*abs(P[js,0]).max(),100*abs(P[js,2]).max()))
need=-9
for i in range(i0,len(p)):
    if not C.TW0-.3<P[i,1]<C.TW1+.3: continue
    A=R.from_quat(q[i]).as_matrix(); X=np.vstack([pts(b) for b in BOX])@A.T+P[i]; 
    a=np.radians(C.TURN*np.clip((X[:,1]-C.TW0)/(C.TW1-C.TW0),0,1)); up=np.c_[np.sin(a),np.cos(a)]; ri=np.c_[np.cos(a),-np.sin(a)]; v=X[:,0]*up[:,0]+X[:,2]*up[:,1]; u=X[:,0]*ri[:,0]+X[:,2]*ri[:,1]
    k=(X[:,1]>C.TW0)&(X[:,1]<C.TW1); e=np.minimum(*[np.maximum(np.maximum(b[1][0]-u,u-b[1][1]),np.maximum(b[2][0]-v,v-b[2][1])) for b in BOX])[k]
    if len(e): need=max(need,e.max())
print('tunnel needs %.1f cm'%(100*need)); 
for n in np.arange(-1,41.5,1.): i=i0+np.argmax(P[i0:,1]>=n); print(n,round(t[i],2),end=' | ')
