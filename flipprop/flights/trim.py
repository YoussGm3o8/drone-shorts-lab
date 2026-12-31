# static hover balance with some propellers upside down: smallest worst-case load on any motor, yaw held or let go
import sys, itertools; sys.path.insert(0,'lib'); import numpy as np
from scipy.optimize import linprog
KT=3.4/7.8;KQ=KT*.038/.0172; W=249; Tm=549/4; A=[(1,1,1),(-1,-1,1),(1,-1,-1),(-1,1,-1)]
def go(md,yaw=True):
    ft=[{'n':1,'u':KT,'b':-KT}[c] for c in md]; fq=[{'n':1,'u':KQ,'b':-KQ}[c] for c in md]
    E=[ft,[a[0]*f for a,f in zip(A,ft)],[a[1]*f for a,f in zip(A,ft)]]+([[a[2]*f for a,f in zip(A,fq)]] if yaw else [])
    # x = u_i (fraction of full thrust speed^2 *Tm), minimise the max
    r=linprog([0]*4+[1],A_eq=np.c_[np.array(E)*Tm,np.zeros(len(E))],b_eq=[W]+[0]*(len(E)-1),A_ub=np.c_[np.eye(4),-np.ones(4)],b_ub=[0]*4,bounds=[(0,None)]*5)
    return (np.round(r.x[:4],2),np.round(np.sqrt(r.x[:4]),2)) if r.success else None
for md in ('nnnn','unnn','uunn','unun','uuun','uuuu','bnnn'): print(md,'yaw held',go(md),'| yaw free',go(md,False))
