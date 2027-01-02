"""249 g drone that flies on ArduPilot, has its motors stopped, and falls by fall4.py's pieces (written out without numpy, for speed). One `build` number = one drone: where its weight sits, how freely its propellers turn and so on are drawn from it, so a pair with the same build is two copies of the same drone."""
import math, random
from quadp import Quad, G, cross, qrot, qinv
C0,C90,S,RHO=.576,.225,.0241,1.225
def make(build):
    r=random.Random(1000+build); u=r.uniform
    return dict(zr=u(0,.018),zb=u(-.004,.004),out=u(.3,.7),free=r.choice((0,.75,1.1)),axial=r.choice((0,1)),lift=u(0,.5),I=u(.8,1.25),ox=r.gauss(0,.0012),oy=r.gauss(0,.0012))
class Drop4(Quad):
    def __init__(s,seed=1,build=1,air=1.,twr=3.2,**k):
        s.pr=make(build)|k; i=s.pr['I']
        super().__init__(m=.249,I=(.00045*i,.00055*i,.00085*i),arm=.107,D=.119,tw=twr,tau=.035,cd=(0,0),foot=.045,sub=4,seed=seed); s.air=air; s.g=[0.]*3
        q=.165*math.sqrt(.5); s.feet=[(x,y,s.foot) for x in (.07,-.07) for y in (.07,-.07)]+[(x,y,-.012) for x in (q,-q) for y in (q,-q)]+[(0,0,-.035),(.08,0,.0),(-.08,0,0)]
        a=.107*math.sqrt(.5); p=s.pr; s.R=[(p['ox'],p['oy'],p['zb'],1-p['out'],0)]+[(x+p['ox'],y+p['oy'],-p['zr'],p['out']/4,.25) for x in (a,-a) for y in (a,-a)]
    def ext(s,t,dt,ev):
        B=s.B; on=sum(s.rps)>20; A=1. if on else s.air; p=s.pr; F=[0.]*3; M=[0.]*3
        for i in range(3): s.g[i]+=-s.g[i]*dt/.5+.5*math.sqrt(2*dt/.5)*s.rnd.gauss(0,1)
        vb=qinv(B.q,[B.v[i]-(0 if on else s.g[i]) for i in range(3)])
        for x,y,z,k,fk in s.R:
            r=(0,0,0) if on else (x,y,z); c_=cross(B.w,r); v=[vb[i]+c_[i] for i in range(3)]; sp=math.sqrt(sum(a*a for a in v))+1e-9; c=v[2]/sp; q=.5*RHO*S*sp*A; C=C90+(C0-C90)*c*c; f=[-q*C*k*a for a in v]
            if not on:
                L=p['lift']*(C0-C90)*c*sp*q*k; f[0]+=L*c*v[0]/sp; f[1]+=L*c*v[1]/sp; f[2]-=L*(1-c*c)
                if fk and p['free']:
                    e=p['free']*C0*max(0,(abs(c)-.6)/.4)*fk*q
                    if p['axial']: f[2]-=e*sp/max(abs(c),.5)*math.copysign(1,c)
                    else: f=[f[i]-e*v[i] for i in range(3)]
            m=cross(r,f)
            for i in range(3): F[i]+=f[i]; M[i]+=m[i]
        if not on:
            for i in range(3): M[i]+=(.004+.002*abs(B.w[i]))*B.w[i]      # quadp's own slowing of a swing is sized for a 1.5 kg drone: taken back out once the motors are off
        return qrot(B.q,F),M
    def after(s,t,dt,ev):
        for i,x in enumerate((*s.B.p,*s.B.v,t,*s.B.q)): s.shm[i]=x
    def log(s): return (*s.rps,0,s.hit)
