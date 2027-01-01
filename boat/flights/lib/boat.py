"""A 1.5 kg drone and the boat it starts from. The boat sails north. d=0 is the deck, the sea is WL below it.
ev: go=(id, target speed m/s, acceleration). NED, metres."""
import math
from quadp import Quad, G, cl, qrot, qinv, cross
class Boat(Quad):
    WL=1.10; AFT,FWD,HALF=-2.2,2.0,1.5          # the free deck around the starting spot
    AH=5.0                                      # battery, amp hours
    def __init__(s,**k):
        super().__init__(sub=4,**k); s.x=0.; s.vx=0.; s.ax=0.; s.id=None; s.tg=0.; s.am=0.; s.wet=0; s.dead=0; s.amp=0.; s.volt=16.; s.used=0.; s.wt=-1.; s.wspd=0.
    def on(s,n,e): return s.AFT<n-s.x<s.FWD and abs(e)<s.HALF
    def surf(s,n,e,d,t): return (0.,0.) if s.on(n,e) and d<.4 else (None,0.)
    def ext(s,t,dt,ev):
        g=ev.get('go')
        if g and g[0]!=s.id: s.id=g[0]; s.tg,s.am=g[1:]
        e=s.tg-s.vx; aw=cl(e/.8,-s.am,s.am) if s.am else 0.; s.ax+=cl(aw-s.ax,-dt*s.am,dt*s.am); s.vx+=s.ax*dt; s.x+=s.vx*dt; s.wind=(-1.6,1.4,0.)
        B=s.B; f=[0.,0.,0.]; mo=(0.,0.,0.)
        if s.hit>0 and s.on(*B.p[:2]):                            # feet on a moving deck: add what the fixed-ground friction gets wrong
            h=max(1e-6,abs(B.v[0]-s.vx)); f[0]+=min(.7*s.hit,40*s.m*h)*(1 if s.vx>B.v[0] else -1)
        dep=B.p[2]+.10-s.WL                                       # how deep the bottom is
        if dep>0:
            if not s.wet: s.wet=1; s.wt=t; s.wspd=B.v[2]
            k=min(1.,dep/.18); f[2]-=k*s.m*G*.72                  # it displaces about 1.1 litres: heavier than water, it sinks slowly
            sp=math.sqrt(sum(x*x for x in B.v))
            for i in range(3): f[i]-=k*(9.*sp*(2. if i==2 else 1.)+3.)*B.v[i]
            u=qinv(B.q,(0,0,-1.)); mo=(k*.25*-u[1]-k*.12*B.w[0],k*.25*u[0]-k*.12*B.w[1],-k*.12*B.w[2])      # stays about upright
            if dep>.16: s.dead=1                                  # sea water reaches the motors and electronics
        return f,mo
    def step(s,pwm,dt,t,ev): super().step([1000]*16 if s.dead else pwm,dt,t,ev)
    def after(s,t,dt,ev):
        p=sum(2*math.pi*r*s.kQ*r*r for r in s.rps)/.62+9.; s.volt=16.8-1.9*(1-0.36)-.012*s.amp; s.amp=p/s.volt; s.used+=s.amp*dt/3600
        for i,x in enumerate((*s.B.p,*s.B.v,t,s.x,s.vx,s.wet,s.wt,s.wspd,s.amp,s.used)): s.shm[i]=x
    def extra(s): return {'battery':{'voltage':s.volt,'current':s.amp}}
    def log(s): return (*s.rps,s.x,s.vx,s.wet,s.dead,s.amp,s.used)
