"""Air on a drone with its motors stopped. Measured/calculated by others: drag against the angle between the wind and the drone's upright axis, UAS 1 (300 g, FH Aachen/CEAS 2023, table 4):
0 deg .576, 30 deg .509, 60 deg .328, 90 deg (edge on) .225 on a .0241 m2 circle. cos^2 between .576 and .225 gives .488 and .313 there.
Lift: NASA's tunnel (Russell and others 2016): bare quad airframes 'generate very little lift'. cl scales one, 1 = a flat plate's (all force square to the plate)."""
import sys,math,random,statistics as st
sys.path.insert(0,'lib')
from phys import *
C0,C90,SREF=.576,.225,.0241
def force(vb,rho=1.225,cl_=0.,free=0.,air=1.):
    """on the body, N. vb: speed through the air in body axes. free: how much the turning propellers add flat to the wind (.75 and 1.1 measured)"""
    sp=math.sqrt(sum(x*x for x in vb))+1e-9; c=vb[2]/sp; q=.5*rho*SREF*sp*air; C=C90+(C0-C90)*c*c
    if free: C+=free*C0*max(0,(abs(c)-.60)/.40)          # gone at about 53 degrees, as they saw
    F=[-q*C*x for x in vb]; s2=1-c*c
    if cl_ and s2>1e-9:          # square to the wind, towards the plate's normal
        L=cl_*(C0-C90)*.5*2*c*sp*q; n=(-c*vb[0]/sp,-c*vb[1]/sp,1-c*c); F=[F[i]-L*n[i] for i in range(3)]
    return F,sp
class D:
    def __init__(s,seed,v0,tilt,cpz=-.006,I=(.00045,.00055,.00085),damp=1.,m=.249,climb=0,**k):
        r=s.r=random.Random(seed); s.B=Body(m,I); s.B.v=[v0,0,-climb]; s.B.q=qeul(0,-math.radians(tilt),0); a=r.uniform(0,6.28); e=r.uniform(.0006,.0022); s.cp=(e*math.cos(a),e*math.sin(a),cpz); s.gu=[0]*3; s.damp=damp; s.k=k; s.air=k.get('air',1.)
    def step(s,dt):
        B=s.B; vb=qinv(B.q,B.v); F,sp=force(vb,**s.k)
        for i in range(3): s.gu[i]+=-s.gu[i]*dt/.25+.45*math.sqrt(2*dt/.25)*s.r.gauss(0,1)
        M=cross(s.cp,F); g=.0009*(sp/20)**2*s.air; M=[M[i]+g*s.gu[i]-.00022*s.damp*(sp/20)*B.w[i]*s.air for i in range(3)]; B.step(F,M,dt)
def fall(h,**k):
    d=D(**k); t=0; dt=1/500
    while d.B.p[2]<h: d.step(dt); t+=dt
    return t,d.B.p[0],d.B.v[2],d.B.v[0]
if __name__=='__main__':
  from multiprocessing import Pool
  J=[(h,cp,v,ti,cl,fr) for h in (30,50,80) for cp in (-.009,-.003,.003) for v,ti in ((16,35),(24,52)) for cl,fr in ((0,0),(.5,0),(1,0),(0,.75))]
  def one(j):
    h,cp,v,ti,cl,fr=j; n=5; a=[fall(h,seed=i,v0=0,tilt=0,cpz=cp,cl_=cl,free=fr) for i in range(n)]; b=[fall(h,seed=i,v0=v,tilt=ti,cpz=cp,cl_=cl,free=fr) for i in range(n)]; f=lambda z:f'{st.mean(z):.2f} ({min(z):.2f}-{max(z):.2f})'
    return f'h{h} cp{cp*1000:+.0f} v{v} tilt{ti} lift{cl} free{fr} | hover {f([x[0] for x in a])} fast {f([x[0] for x in b])} later {st.mean([x[0] for x in b])-st.mean([x[0] for x in a]):+.2f} dist {st.mean([x[1] for x in b]):.0f}'
  with Pool(4) as p:
    for l in p.imap(one,J): print(l,flush=True)
