"""249 g drone inside a car. The cabin moves north, its air moves with it. ev: go=(id, target speed, acceleration), gps etc. are set in ArduCopter."""
import math
from quadp import Quad, G, cl, cross, qrot, qinv
class Car(Quad):
    BACK,FRONT,SIDE,ROOF=1.3,.9,.65,1.15        # free space from where the drone starts (m), like a car with the back seats down
    R=.165                                      # middle of the drone to the propeller tips
    def __init__(s,**k):
        super().__init__(m=.249,I=(.00045,.00055,.00085),arm=.107,D=.119,tw=(.249+.300)/.249,tau=.035,cd=(.015,.0057),foot=.045,sub=4,**k)
        s.feet=[(x,y,s.foot) for x in (.07,-.07) for y in (.07,-.07)]; s.x=0.; s.vx=0.; s.ax=0.; s.tg=0.; s.am=0.; s.id=None; s.wall=0.; s.which=0
    def ext(s,t,dt,ev):
        g=ev.get('go')
        if g and g[0]!=s.id: s.id=g[0]; s.tg,s.am=g[1:]
        e=s.tg-s.vx; aw=cl(e/.3,-s.am,s.am) if s.am else 0; s.ax+=cl(aw-s.ax,-dt*s.am/.5,dt*s.am/.5); s.vx+=s.ax*dt; s.x+=s.vx*dt; s.wind=(s.vx,0,0)
        B=s.B; r=(B.p[0]-s.x,B.p[1],-B.p[2]); v=(B.v[0]-s.vx,B.v[1],-B.v[2]); f=[0.,0.,0.]; s.wall=0.; k,c=500.,5.; s.which=0
        for pen,ax,sg,vn,w in ((-s.BACK+s.R-r[0],0,1,-v[0],1),(r[0]-s.FRONT+s.R,0,-1,v[0],2),(-s.SIDE+s.R-r[1],1,1,-v[1],3),(r[1]-s.SIDE+s.R,1,-1,v[1],3),(r[2]-s.ROOF+.03,2,1,v[2],4)):
            if pen>0: N=max(0,k*pen+c*vn); f[ax]+=sg*N; s.wall+=N; s.which=w
        # carpet: feet drag along with the car
        if s.hit>0: q=min(.9*s.hit,200*s.m*abs(v[0]))*(1 if v[0]<0 else -1); f[0]+=q
        return f,(0,0,0)
    mu0=0
    def step(s,*a): s.mu=0.; super().step(*a)
    def after(s,t,dt,ev):
        for i,x in enumerate((*s.B.p,*s.B.v,t,s.x,s.vx,s.wall,s.which)): s.shm[i]=x
    def log(s): return (*s.rps,s.x,s.vx,s.ax,s.wall,s.which)
