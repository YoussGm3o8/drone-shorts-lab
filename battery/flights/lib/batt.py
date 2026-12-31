"""small drone with n packs of a DJI Mini 3 battery strapped on top (18.1 Wh, 80.5 g each). Real voltage curve, resistance, fixed electronics power.
Fitted to DJI's two published hover times (33 min with 80.5 g / 18.1 Wh, 44 min with 121 g / 28.4 Wh). ev: none, everything from kwargs"""
import math, bisect
from quadp import Quad, G
SOC=[0,.02,.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,1]; OCV=[2*x for x in (3.0,3.12,3.25,3.40,3.52,3.59,3.64,3.70,3.79,3.88,3.97,4.07,4.2)]
def ocv(s):
    s=min(max(s,0),1); i=min(max(bisect.bisect_right(SOC,s)-1,0),len(SOC)-2); return OCV[i]+(OCV[i+1]-OCV[i])*(s-SOC[i])/(SOC[i+1]-SOC[i])
E1=sum(ocv((i+.5)/1000) for i in range(1000))/1000
class Batt(Quad):
    def __init__(s,packs=1,mb=.0805,Wh=18.1,P0=9.0,Ph=0.,TM=.549,ex=1.5,Vr=7.36,R1=.065,soc=1.,**k):
        m0=.248-.0805; m=m0+mb*packs; zl=.035+.0105*packs; mu=m0*mb*packs/m; i=mb*packs*(.022**2*packs**2+.036**2)/12
        super().__init__(m=m,I=(.00040+i+mu*zl**2,.00050+i+mu*zl**2,.00080+mb*packs*(.088**2+.036**2)/12),arm=.107,D=.119,tw=TM/m,tau=.035,cd=(.015,.0057+.0006*packs),foot=.045,sub=3,**k)
        s.feet=[(x,y,s.foot) for x in (.07,-.07) for y in (.07,-.07)]; s.P0=P0; s.a=Ph; s.TM=TM; s.ex=ex; s.Vr=Vr; s.R=R1/packs*(18.1/Wh); s.Q=Wh*packs/E1*3600; s.soc=soc; s.rm0=s.rmax; s.V=ocv(soc); s.I=0.; s.used=0.; s.P=0.
    def ext(s,t,dt,ev):
        T=s.kT*sum(r*r for r in s.rps)/G; x=T/s.TM; s.P=(s.P0 if s.soc>0 else 0)+s.a*(x**1.5+.16*x*x); V0=ocv(s.soc); d=max(V0*V0-4*s.R*s.P,0); s.I=(V0-math.sqrt(d))/(2*s.R); s.V=V0-s.I*s.R
        s.soc=max(0,s.soc-s.I*dt/s.Q); s.used+=s.I*dt/3.6; s.rmax=s.rm0*math.sqrt((s.V/s.Vr)**s.ex) if s.soc>0 else 1e-3
        return (0,0,0),(0,0,0)
    def after(s,t,dt,ev):
        for i,x in enumerate((*s.B.p,*s.B.v,t,s.soc,s.V,s.I,s.P,s.used)): s.shm[i]=x
    def extra(s): return {'battery':{'voltage':s.V,'current':s.I}}
    def log(s): return (*s.rps,s.soc,s.V,s.I,s.P,s.kT*sum(r*r for r in s.rps)/G)
