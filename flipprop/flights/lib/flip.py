"""249 g drone where each propeller can sit the right way up (n), upside down on the same motor turning the same way (u), or be turned backwards by the motor (b).
Turning a propeller over keeps it a left or a right hand screw, so it still pushes up. To the air it is the same as running it backwards on a test stand and looking from the other side,
so tests of ordinary propellers run in reverse give its numbers. Bucki, Tang, Mueller (UC Berkeley, arXiv 2103.16632, Table I, Gemfan 8038): 7.8 N the right way, 3.4 N in reverse, torque per thrust .0172 and .038 Nm/N."""
import math
from quadp import Quad, G, cl, cross, qrot, qinv
KT=3.4/7.8; KQ=KT*.038/.0172
class Flip(Quad):
    def __init__(s,modes='nnnn',kt=KT,kq=None,**k):
        super().__init__(m=.249,I=(.00045,.00055,.00085),arm=.107,D=.119,tw=(.249+.300)/.249,tau=.035,cd=(.015,.0057),foot=.045,sub=4,**k)
        kq=KQ*kt/KT if kq is None else kq
        s.md=modes; s.ft=[{'n':1,'u':kt,'b':-kt}[c] for c in modes]; s.fq=[{'n':1,'u':kq,'b':-kq}[c] for c in modes]; s.T=[0.]*4; s.g=(0,0)
        r=.165*math.sqrt(.5)
        s.feet=[(x,y,s.foot) for x in (.07,-.07) for y in (.07,-.07)]+[(x,y,-.012) for x in (r,-r) for y in (r,-r)]+[(0,0,-.035)]
    def ext(s,t,dt,ev):
        s.wind=(*ev.get('gust',(0,0)),0)
        F=0; M=[0.,0.,0.]
        h=max(.02,-s.B.p[2]); ge=1/(1-min((.0595/(4*h))**2,.35)); up=qrot(s.B.q,(0,0,-1))[2]<-.7
        for i,(x,y,c) in enumerate(s.arms):         # what this propeller does differently from a normal one
            T0=s.kT*s.rps[i]**2; T=T0*s.ft[i]*(ge if up else 1); s.T[i]=T; d=T-T0; F+=d; M[0]-=y*d; M[1]+=x*d; M[2]+=c*s.kQ*s.rps[i]**2*(s.fq[i]-1)
        return qrot(s.B.q,(0,0,-F)),M
    def after(s,t,dt,ev):
        for i,x in enumerate((*s.B.p,*s.B.v,t)): s.shm[i]=x
    def log(s): return (*s.rps,*s.T,s.hit)
