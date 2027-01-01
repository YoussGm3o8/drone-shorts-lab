"""Holybro X650 with a house brick somewhere on it. One rigid body with its real mass centre and full inertia; the autopilot sits at the middle of the drone and is told nothing.
s.B is what the autopilot and the drawing see (middle of the drone), s.C is the mass centre."""
import math, random
from phys import Body, G, qrot, qinv, qmul, cross
cl=lambda x,a,b:a if x<a else b if x>b else x
SPOT=dict(none=None,under=(0,0,.10),top=(0,0,-.10),arm=(.25*math.sqrt(.5),.25*math.sqrt(.5),.065),rope='rope')
BR=(.215,.102,.065); MB=2.3; ARM=.325; FOOT=.27; POD=.75; PH=1.0      # podium radius and height
def inv3(A):
    (a,b,c),(d,e,f),(g,h,i)=A; D=a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)
    return [[(e*i-f*h)/D,(c*h-b*i)/D,(b*f-c*e)/D],[(f*g-d*i)/D,(a*i-c*g)/D,(c*d-a*f)/D],[(d*h-e*g)/D,(b*g-a*h)/D,(a*e-b*d)/D]]
mv=lambda A,v:[A[0][0]*v[0]+A[0][1]*v[1]+A[0][2]*v[2],A[1][0]*v[0]+A[1][1]*v[1]+A[1][2]*v[2],A[2][0]*v[0]+A[2][1]*v[1]+A[2][2]*v[2]]
add=lambda a,b:[a[0]+b[0],a[1]+b[1],a[2]+b[2]]
sub=lambda a,b:[a[0]-b[0],a[1]-b[1],a[2]-b[2]]
class Brick:
    sub=4; SMIN,SMAX,E=.1,.95,.25
    def __init__(s,spot='none',seed=0,rope=1.0,md=2.75,mb=MB,tmax=1.92,I=(.055,.055,.095),at=None):
        R=random.Random(seed*7919+13); j=(lambda a:R.uniform(-a,a)) if seed else (lambda a:0.)
        p=SPOT[spot] if at is None else at; s.spot=spot; s.mb=mb*(1+j(.03)) if spot!='none' else 0.; s.md=md; s.L=rope; s.hung=p=='rope'
        s.bp=None if s.hung or p is None else [p[0]+j(.01),p[1]+j(.01),p[2]+j(.01)]
        s.m=md+(s.mb if s.bp else 0); b=s.bp or [0,0,0]; k=(s.mb if s.bp else 0)/s.m; s.rc=[k*x for x in b]
        J=[[I[0],0,0],[0,I[1],0],[0,0,I[2]]]
        def par(m,r):
            d=sum(x*x for x in r)
            for i in range(3):
                for l in range(3): J[i][l]+=m*((d if i==l else 0)-r[i]*r[l])
        par(md,s.rc)
        if s.bp:
            par(s.mb,sub(b,s.rc)); a,w,h=BR; c=s.mb/12; ix,iy,iz=c*(w*w+h*h),c*(a*a+h*h),c*(a*a+w*w)
            if spot=='arm': m=(ix+iy)/2; o=(ix-iy)/2; J[0][0]+=m; J[1][1]+=m; J[0][1]+=o; J[1][0]+=o; J[2][2]+=iz      # lies along the arm, 45 degrees
            else: J[0][0]+=ix; J[1][1]+=iy; J[2][2]+=iz
        s.J=J; s.Ji=inv3(J); a=ARM*math.sqrt(.5); s.arms=[(a,a,1),(-a,-a,1),(a,-a,-1),(-a,a,-1)]
        s.rmax=100.; s.kT=tmax*G/s.rmax**2; s.kQ=264*.8/(2*math.pi*100)/s.rmax**2; s.rps=[0.]*4; s.tau=.05
        s.B=Body(s.m,I,(0,0,-FOOT)); s.q=(1.,0,0,0); s.w=[0.]*3; s.p=add(s.B.p,s.rc); s.v=[0.]*3
        s.legs=[(x,y,FOOT) for x in (.15,-.15) for y in (.17,-.17)]; d=(ARM+.19)*math.sqrt(.5)
        s.hard=[(x,y,-.05) for x in (d,-d) for y in (d,-d)]+[(x,y,.03) for x in (a,-a) for y in (a,-a)]+[(x,y,-.06) for x in (.1,-.1) for y in (.06,-.06)]
        if s.bp:
            u=(math.sqrt(.5),math.sqrt(.5)) if spot=='arm' else (1,0)
            for i in (-.5,.5):
                for l in (-.5,.5):
                    for h in (-.5,.5): x,y=i*BR[0],l*BR[1]; s.hard.append((b[0]+x*u[0]-y*u[1],b[1]+x*u[1]+y*u[0],b[2]+h*BR[2]))
        s.brk=[0]*4; s.b=[0.,0.,-BR[2]/2]; s.bv=[0.]*3; s.T=0.; s.crash=0; s.hit=0.
    def push(s,p,v,kz,cz,mu,khm):
        """podium and floor on one point: force in the earth frame"""
        r=math.hypot(p[0],p[1]); f=[0.,0.,0.]
        g=0. if r<POD and p[2]<.10 else PH
        if r<POD and p[2]>=.10 and p[2]<PH:                                   # inside the side of the podium: out it goes
            x=min(POD-r,.05); n=(p[0]/r,p[1]/r); vn=v[0]*n[0]+v[1]*n[1]; N=max(0,kz*.3*x-cz*vn); f[0]+=N*n[0]; f[1]+=N*n[1]; f[2]-=cl(40*khm*v[2],-.4*N,.4*N)
        pen=p[2]-g
        if pen>0: N=max(0,kz*min(pen,.05)+cz*v[2]); h=math.hypot(v[0],v[1]); q=min(mu*N,40*khm*h)/(h+1e-6); f=[f[0]-q*v[0],f[1]-q*v[1],f[2]-N]
        return f
    def step(s,pwm,dt,t,ev):
        F=0.; M=[0.,0.,0.]; rc=s.rc; f=[0.,0.,0.]
        for i,(x,y,c) in enumerate(s.arms):
            a=(pwm[i]-1000)/1000; u=cl((a-s.SMIN)/(s.SMAX-s.SMIN),0,1); th=(1-s.E)*u+s.E*u*u; tg=s.rmax*math.sqrt(th) if a>.02 else 0
            if a>.02: tg=max(tg,12.)
            if s.brk[i]: tg=0.
            r=s.rps[i]=s.rps[i]+(tg-s.rps[i])*min(1,dt/s.tau); T=0. if s.brk[i] else s.kT*r*r; F+=T; M[0]-=(y-rc[1])*T; M[1]+=(x-rc[0])*T; M[2]+=0 if s.brk[i] else c*s.kQ*r*r
        B=s.B; vb=qinv(s.q,B.v); sp=math.sqrt(sum(x*x for x in vb)); D=[-(.25*vb[k]+.035*sp*vb[k])*(1 if k<2 else 1.4) for k in range(3)]
        mo=cross([-x for x in rc],D); f=[D[0],D[1],D[2]-F]
        for k in range(3): M[k]+=mo[k]-(.01+.01*abs(s.w[k]))*s.w[k]
        kz=s.m*G*50; cz=.8*math.sqrt(kz*s.m)/2; s.hit=0.
        for j,ft in enumerate(s.legs+s.hard):
            r=sub(ft,rc); w=qrot(s.q,r); p=add(s.p,w)
            if p[2]<-.0: continue
            vw=qrot(s.q,cross(s.w,r)); v=add(s.v,vw); fe=s.push(p,v,kz,cz,.6,s.m)
            if fe[0] or fe[1] or fe[2]:
                fb=qinv(s.q,fe); m2=cross(r,fb); s.hit+=abs(fe[2])+abs(fe[0])+abs(fe[1])
                if j>=4 and not s.crash: s.crash=t
                if 4<=j<8: s.brk[(0,2,3,1)[j-4]]=1          # a propeller that touches is gone
                for k in range(3): f[k]+=fb[k]; M[k]+=m2[k]
        if s.hung:
            o=(0,0,.06); w=qrot(s.q,o); a=add(B.p,w); va=add(B.v,qrot(s.q,cross(s.w,o))); d=sub(a,s.b); L=math.sqrt(sum(x*x for x in d))+1e-9; u=[x/L for x in d]
            x=L-s.L; s.T=max(0,4000*x+60*sum((va[k]-s.bv[k])*u[k] for k in range(3))) if x>0 else 0.
            sp=math.sqrt(sum(x*x for x in s.bv)); fb=[s.T*u[k]-.5*1.225*1.05*.018*sp*s.bv[k] for k in range(3)]; fb[2]+=s.mb*G
            fg=s.push([s.b[0],s.b[1],s.b[2]+BR[2]/2],s.bv,s.mb*G*100,.8*math.sqrt(s.mb*G*100*s.mb),.6,s.mb)
            for k in range(3): s.bv[k]+=(fb[k]+fg[k])/s.mb*dt; s.b[k]+=s.bv[k]*dt
            fe=qinv(s.q,[-s.T*x for x in u]); r=sub(o,rc); m2=cross(r,fe)
            for k in range(3): f[k]+=fe[k]; M[k]+=m2[k]
        ac=[x/s.m for x in f]; h=cross(s.w,mv(s.J,s.w)); al=mv(s.Ji,sub(M,h)); e=qrot(s.q,ac)
        for k in range(3): s.v[k]+=(e[k]+(G if k==2 else 0))*dt; s.p[k]+=s.v[k]*dt
        ro=[-x for x in rc]; wr=cross(s.w,ro); ao=add(ac,add(cross(al,ro),cross(s.w,wr)))
        for k in range(3): s.w[k]+=al[k]*dt
        dq=qmul(s.q,(0,s.w[0]*dt/2,s.w[1]*dt/2,s.w[2]*dt/2)); q=[s.q[i]+dq[i] for i in range(4)]; n=math.sqrt(sum(x*x for x in q)); s.q=tuple(x/n for x in q)
        B.p=add(s.p,qrot(s.q,ro)); B.v=add(s.v,qrot(s.q,cross(s.w,ro))); B.q=s.q; B.w=list(s.w); B.a=ao
        if not s.crash and qrot(s.q,(0,0,1))[2]<0: s.crash=t
        if not s.hung: w=qrot(s.q,s.bp or (0,0,0)); s.b=add(B.p,w)
        for i,x in enumerate((*B.p,*B.v,t,s.crash)): s.shm[i]=x
    def log(s): return (*s.rps,*s.b,s.T,*s.brk,s.crash,s.hit)
