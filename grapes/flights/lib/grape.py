"""249 g drone with a bowl on its back. ev: load=(id, number of grapes), gust=(n,e) wind in m/s"""
import math
from quadp import Quad, G
GR,BOWL=.0049,.010          # one seedless grape, the empty bowl (kg)
class Grapes(Quad):
    M0=.249; I0=(.00045,.00055,.00085); ZL=.055; OFF=(.003,.002)   # the pile sits 5.5 cm up and a few mm off centre
    def __init__(s,**k):
        super().__init__(m=.249,I=(.00045,.00055,.00085),arm=.107,D=.119,tw=(.249+.300)/.249,tau=.035,cd=(.015,.0057),foot=.045,sub=4,**k)
        s.feet=[(x,y,s.foot) for x in (.07,-.07) for y in (.07,-.07)]; s.N=0; s.id=None; s.ml=0; s.kT0=s.kT
    def ext(s,t,dt,ev):
        o=ev.get('load')
        if o and o[0]!=s.id:
            s.id=o[0]; s.N=o[1]; ml=s.N*GR+(BOWL if s.N else 0); s.ml=ml; B=s.B; B.m=s.M0+ml; s.m=B.m; mu=s.M0*ml/B.m; r=.045
            s.cd=(.015,.0057+(.0028 if s.N else 0)); i=.4*ml*r*r; B.I=(s.I0[0]+i+mu*s.ZL**2, s.I0[1]+i+mu*s.ZL**2, s.I0[2]+i)
        s.wind=(*ev.get('gust',(0,0)),0)
        h=max(.02,-s.B.p[2]-.0); x=(.0595/(4*h))**2; s.kT=s.kT0/(1-min(x,.35))      # ground effect
        return (0,0,0),(s.OFF[1]*-s.ml*G*-1, s.OFF[0]*-s.ml*G, 0)
    def after(s,t,dt,ev):
        for i,x in enumerate((*s.B.p,*s.B.v,t)): s.shm[i]=x
    def log(s): return (*s.rps,s.N,s.kQ*2*math.pi*sum(abs(r)**3 for r in s.rps),s.kT*sum(r*r for r in s.rps)/G)
