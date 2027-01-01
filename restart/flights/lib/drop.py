"""249 g drone that falls with its motors stopped and is switched on again. Ground (d = 0) is the top of the thing under it.
Fall: drag is set so that it falls 20 m/s with the propellers stopped (CEAS Aeronautical Journal 2023, doi 10.1007/s13272-023-00702-w, seven drones about 20 m/s; owners' Mavic logs about 20 m/s).
The push of the air acts a little above the middle and a little off to one side, so it leans and wobbles while it falls, a different way each run.
Descent: a propeller that sinks into its own wash loses push. vloss is how much at the worst point (Veismann and others, NASA/Caltech 2021: up to 15 % in their calculation, 20 % in their test)."""
import math
from quadp import Quad, G, cross, qrot, qinv
class Drop(Quad):
    def __init__(s,seed=1,power=1.,vloss=.2,vt=20.,**k):
        super().__init__(m=.249,I=(.00045,.00055,.00085),arm=.107,D=.119,tw=(.249+.300)/.249*power,tau=.035,cd=(0,0),foot=.045,sub=4,seed=seed,**k)
        r=s.rnd; s.kz=s.m*G/vt**2; s.kx=s.kz*.62; s.vloss=vloss; a=r.uniform(0,6.28); e=r.uniform(.0006,.0022); s.cp=(e*math.cos(a),e*math.sin(a),-.009); s.A=4*math.pi*(s.D_/2)**2 if hasattr(s,'D_') else 4*math.pi*(.119/2)**2; s.gu=[0.]*3; s.f=1.
        q=.165*math.sqrt(.5); s.feet=[(x,y,s.foot) for x in (.07,-.07) for y in (.07,-.07)]+[(x,y,-.012) for x in (q,-q) for y in (q,-q)]+[(0,0,-.035)]
    def ext(s,t,dt,ev):
        B=s.B; vb=qinv(B.q,B.v); sp=math.sqrt(sum(x*x for x in vb))
        for i in range(3): s.gu[i]+=(-s.gu[i]*dt/.25+.45*math.sqrt(2*dt/.25)*s.rnd.gauss(0,1))      # rough air of the fall itself
        D=[-s.kx*sp*vb[0],-s.kx*sp*vb[1],-s.kz*sp*vb[2]]; M=list(cross(s.cp,D)); g=.0009*(sp/20)**2; M=[M[i]+g*s.gu[i]-.00022*(sp/20)*B.w[i] for i in range(3)]
        T=sum(s.kT*r*r for r in s.rps); vh=math.sqrt(max(T,1e-4)/(2*1.225*s.A)); x=vb[2]/vh; s.f=1.
        if T>.05*s.m*G and x>0:
            lo=1-s.vloss; s.f=1-(1-lo)*(x/1.1) if x<1.1 else lo+(1-lo)*min(1,(x-1.1)/.9)
            if .3<x<2: s.f+=.05*s.gu[2]*(s.vloss/.2)
        D[2]+=T*(1-s.f)
        for i,(x_,y_,c) in enumerate(s.arms): d=s.kT*s.rps[i]**2*(s.f-1); M[0]-=y_*d; M[1]+=x_*d
        return qrot(B.q,D),M
    def after(s,t,dt,ev):
        for i,x in enumerate((*s.B.p,*s.B.v,t,*s.B.q)): s.shm[i]=x
    def log(s): return (*s.rps,s.f,s.hit)
