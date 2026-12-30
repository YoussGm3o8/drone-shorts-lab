"""249 g drone with a chip out of one propeller. The missing bit leaves the propeller out of balance, so it pulls the motor sideways once a turn (m r w^2), and that blade lifts less."""
import math
from quadp import Quad
CASES=dict(none=(0.,0.,0.),small=(4.,.0205e-3,.056),big=(10.,.065e-3,.15))      # mm cut off one blade, missing kg, share of that propeller's lift that is gone
R=.0595; ZP=.016; MOTOR=0                        # tip radius, propeller height over the middle, motor 1 = front right
class Chip(Quad):
    def __init__(s,case='none',**k):
        super().__init__(m=.249,I=(.00045,.00055,.00085),arm=.107,D=.119,tw=.549/.249,tau=.035,cd=(.015,.0057),foot=.045,sub=8,**k)
        s.feet=[(x,y,s.foot) for x in (.07,-.07) for y in (.07,-.07)]; s.mm,s.mc,s.lost=CASES[case]; s.rc=R-s.mm/2000; s.th=0.; s.pull=0.
    def ext(s,t,dt,ev):
        w=2*math.pi*s.rps[MOTOR]; x,y,c=s.arms[MOTOR]; s.th=(s.th-c*w*dt)%(2*math.pi)        # c=+1 turns counter clockwise from above = minus in NED
        F=s.mc*s.rc*w*w; s.pull=F; fb=(-F*math.cos(s.th),-F*math.sin(s.th),0.)              # away from the missing bit
        T=s.kT*s.rps[MOTOR]**2; d=s.lost*T; e=.78*R                                          # lift gone from one blade, acting near its tip
        ex,ey=x+e*math.cos(s.th),y+e*math.sin(s.th); r=(x,y,-ZP)
        M=[r[1]*fb[2]-r[2]*fb[1],r[2]*fb[0]-r[0]*fb[2],r[0]*fb[1]-r[1]*fb[0]]; M[0]+=ey*d; M[1]-=ex*d
        from phys import qrot
        return qrot(s.B.q,(fb[0],fb[1],d)),M
    def after(s,t,dt,ev):
        for i,x in enumerate((*s.B.p,*s.B.v,t,s.pull)): s.shm[i]=x
    def log(s): return (*s.rps,s.th,s.pull,*s.B.a)
