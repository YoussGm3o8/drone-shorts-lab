"""why the fast one is later: the push of the air upward, and how far behind it is, in all 20 pairs"""
import json,numpy as np
R={json.loads(l)['tag']:json.loads(l) for l in open('results.jsonl')}; tt=np.arange(0,6,.25); A=[];V=[];Z=[];S=[]
for b in range(1,21):
    q=[]
    for k in 'hf':
        r=R[f'{k}{b:02d}']; P=np.load(f"runs/{k}{b:02d}/phys.npy"); t=P[:,0]-r['toff']; i=np.searchsorted(t,0); z=P[:,3]-P[i,3]; vz=P[:,10]; q.append((np.interp(tt,t,z),np.interp(tt,t,vz),np.hypot(P[:,8],P[:,9]),t,P))
    Z.append(q[0][0]-q[1][0]); V.append([q[0][1],q[1][1]]); 
    im=[9.81*tt-q[k][1] for k in (0,1)]; A.append(im); S.append(np.interp(tt,q[1][3],q[1][2]))
Z,V,A,S=map(np.array,(Z,V,A,S)); up=np.gradient(A,tt,axis=2)/9.81
print('t     fast behind m (median, count behind) | push up in g hover, fast (median), pairs fast>hover | side speed')
for j,t in enumerate(tt): print(f'{t:4.2f} {np.median(Z[:,j]):6.2f} {(Z[:,j]>0).sum():3d} | {np.median(up[:,0,j]):.2f} {np.median(up[:,1,j]):.2f} {(up[:,1,j]>up[:,0,j]).sum():3d} | {np.median(S[:,j]):.1f}')
g=[(abs(R[f'f{b:02d}']['t']-R[f'h{b:02d}']['t']-.195),b) for b in range(1,21)]; print(sorted(g)[:5])
for _,b in sorted(g)[:5]: print(b,R[f'h{b:02d}']['t'],R[f'f{b:02d}']['t'],'behind',Z[b-1][[4,8,12,16,20]].round(2),'up hover',up[b-1,0,1:11].round(2),'fast',up[b-1,1,1:11].round(2),'lean',R[f'h{b:02d}']['lean_max'],R[f'f{b:02d}']['lean_max'])
