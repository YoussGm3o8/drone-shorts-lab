"""no flight controller: hold the lower drone still at hover motor speed and read the force, against the measured numbers"""
import sys; sys.path.insert(0,'lib'); from pair import *; import numpy as np
def test(up,lo,dz,dx,k=1.,n=1500):
    U=Drone(**up); L=Drone(**lo); U.k=k; rnd=np.random.default_rng(0); F=[]; Mx=[]
    for d in (U,L): r=math.sqrt(d.m*G/4/d.kT); d.rps=[r]*4; a=[]; 
    U.B.p=[0,0,-50-dz]; L.B.p=[dx,0,-50]; U.Tw=U.m*G; L.Tw=L.m*G
    for i in range(n):
        for d,o in ((U,L),(L,U)):
            r=math.sqrt(d.m*G/4/d.kT); d.rps=[r]*4; d.tau=1e9; p=list(d.B.p); d.step(1/400,o,rnd); d.B.p=p; d.B.v=[0.]*3; d.B.w=[0.]*3; d.B.q=(1,0,0,0)
        if i>50: F.append(((sum(L.T)+L.dn)/(L.m*G),sum(U.T)/(U.m*G),sum(L.T)/(L.m*G))); Mx.append(sum(L.arms[j][0]*L.T[j] for j in range(4))/(L.m*G*L.arm))
    F=np.array(F); return F[:,0].mean(),F[:,0].std(),F[:,2].mean(),F[:,1].mean(),np.mean(Mx),L.air
CF=dict(m=.027,I=(1.6e-5,1.6e-5,2.9e-5),arm=.0325,D=.046,tw=2,cd=(.001,.0005))
if __name__=='__main__':
    print('Crazyflie pair (arm lengths): force on lower / hover, wobble, thrust only, upper, tilt moment/(W arm), air m/s')
    for dz in (4,6.5,10,14,19): print(' z',dz,'x 0',np.round(test(CF,CF,dz*.0325,0),3))
    for dx in (1,2,3,3.7,5): print(' z 4 x',dx,np.round(test(CF,CF,4*.0325,dx*.0325),3))
    M={}; print('249 g pair')
    for dz in (.3,.5,1,2,3,5): print(' gap',dz,np.round(test(M,M,dz,0),3))
    for dx in (.1,.2,.3,.5): print(' gap .5 side',dx,np.round(test(M,M,.5,dx),3))
