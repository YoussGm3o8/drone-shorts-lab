"""Two ArduCopters (4.7.3 SITL, JSON link, lock step) in one physics world, with the air of each one blowing on the other. NED, body forward right down.

The air under a drone (this part is mine, SITL has nothing like it):
  Bauersfeld, Muller, Ziegler, Coletti, Scaramuzza 2024, "Robotics meets Fluid Dynamics", https://arxiv.org/abs/2403.13321, measured under six drones, 0.23 to 6.3 kg
    UH = sqrt(T/(2 rho A))              air speed through the propellers
    Uc = UH*10.11/(z/l+5.817)           speed in the middle of the jet, z below the drone, l = diagonal motor distance
    rh = l*.07668*(z/l+5.817)           half width
    U  = Uc/(1+.4142*(r/rh)^2)^2
  They fitted it from 2.5 l down. Closer than that I hold it at the 2.5 l value.
What the air does to a propeller at the same motor speed: momentum + blade element theory, thrust goes with (1 - inflow/zero thrust inflow), zero thrust at J0.
Turbulence: 25% of the local speed, the usual number for the middle of a round jet (Pope, Turbulent Flows, ch. 5), in blobs as big as the jet.
The air also pushes on the body (the same drag numbers as in flight), and each propeller feels the air where it is, so a jet to one side tips the drone.
The one on top: loses thrust as 1/z^2, 10% at 4 arm lengths, as measured by "Influence of Static and Dynamic Downwash Interactions", https://arxiv.org/abs/2507.09463
"""
import socket, struct, math, multiprocessing as mp, numpy as np
from phys import Body, G, qrot, qinv, cross
cl=lambda x,a,b: a if x<a else b if x>b else x
RHO=1.225
class Drone:
    """m, I, arm, D, tw: thrust to weight, tau motor lag, cd drag (linear, square), foot height"""
    def __init__(s,m=.249,I=(.00045,.00055,.00085),arm=.107,D=.119,tw=2.2,tau=.035,cd=(.015,.0057),foot=.045,ft=.07,J0=.7,p=(0,0),yaw=0.,fan=1,load=0.,pile=0.):
        s.dry=m; m=m+load; s.B=Body(m,I,(p[0],p[1],-foot),yaw); s.m=m; a=arm*math.sqrt(.5); s.arms=[(a,a,1),(-a,-a,1),(a,-a,-1),(-a,a,-1)]; s.arm=arm; s.D=D; s.l=2*arm; s.tau=tau; s.cd=cd; s.foot=foot
        s.kT=.11*RHO*D**4*fan; s.kQ=s.kT*D*.055/fan; s.rmax=math.sqrt(tw*s.dry*G/4/s.kT); s.rps=[0.]*4; s.A=math.pi*D*D*fan; s.J0=J0
        r=.165/.107*arm*math.sqrt(.5); s.feet=[(x,y,foot) for x in (ft,-ft) for y in (ft,-ft)]+[(x,y,-.012*arm/.107) for x in (r,-r) for y in (r,-r)]+[(0,0,-.035*arm/.107)]
        s.pile=pile; s.jam=0; s.hi=0; s.T=[0.]*4; s.ou=[0.]*4; s.air=0.; s.hit=0.; s.pwm=(1000,)*4; s.up=0.; s.Tw=0.; s.dn=0.; s.k=1.
    def jet(s,p):
        """speed of this drone's air at a point (earth frame, along its own thrust line) and its half width"""
        d=[p[k]-s.B.p[k] for k in range(3)]; ax=qrot(s.B.q,(0,0,1)); z=sum(d[k]*ax[k] for k in range(3))
        if z<=.02 or s.Tw<.05: return 0.,1.,ax
        r=math.sqrt(max(0.,sum(x*x for x in d)-z*z)); x=max(z/s.l,2.5)+5.817; UH=math.sqrt(s.Tw/(2*RHO*s.A)); rh=s.l*.07668*x
        g=min(1.,max(0.,-p[2])/(1.2*rh)); g=g*(2-g)                                        # the ground stops it: full speed down to 1.2 half widths above the ground, nothing at the ground
        return s.k*UH*10.11/x/(1+.41421*(r/rh)**2)**2*min(1.,z/(.5*s.l))*g, rh, ax
    def out(s,p):
        """near the ground the same air has to leave sideways (what goes in comes out)"""
        U,rh,ax=s.jet(p); H=1.2*rh; h=max(0.,-p[2])
        if U<=0 or h>=H: return 0.,0.
        g=h/H; U/=max(1e-6,g*(2-g)); q=U*(1-g)/H; return q*(p[0]-s.B.p[0]),q*(p[1]-s.B.p[1])
    def step(s,dt,o,rnd):
        B=s.B; F=0.; M=[0.,0.,0.]; SMIN,SMAX,E=.1,.95,.65; tot=0.; loss=0.
        # turbulence, blobs of the jet's size carried past
        U0,rh,ax=o.jet(B.p) if o else (0.,1.,(0,0,1)); Tl=max(.02,rh/max(U0,.3))
        for k in range(4): s.ou[k]+=-s.ou[k]*dt/Tl+math.sqrt(2*dt/Tl)*rnd.standard_normal()
        ox=(*o.out(B.p),0.) if o else (0.,0.,0.); va=[B.v[k]-ax[k]*U0-ox[k]-.25*U0*s.ou[k] for k in range(3)]; s.air=U0
        zo=(o.B.p[2]-B.p[2]) if o else -1; ro=math.hypot(o.B.p[0]-B.p[0],o.B.p[1]-B.p[1]) if o else 9
        s.up=.10*min(4.,(4*s.arm/zo)**2)*math.exp(-(ro/(1.5*s.arm))**2)*min(1,o.Tw/(o.m*G)) if zo>.05 else 0.
        for i,(x,y,c) in enumerate(s.arms):
            a=(s.pwm[i]-1000)/1000; u=cl((a-SMIN)/(SMAX-SMIN),0,1); th=(1-E)*u+E*u*u; tg=s.rmax*math.sqrt(th) if a>.02 else 0.
            if a>.02: tg=max(tg,.12*s.rmax)
            if s.jam: tg=0.
            r=s.rps[i]=s.rps[i]+(tg-s.rps[i])*min(1,dt/s.tau); T0=s.kT*r*r; w=qrot(B.q,(x,y,-.02)); p=[B.p[k]+w[k] for k in range(3)]
            Ui,_,_=o.jet(p) if o else (0,0,0); Ui*=1+.25*(s.ou[2]*.5+s.ou[3]*(x-y)/(abs(x)+abs(y))*.86)
            vw=qrot(B.q,cross(B.w,(x,y,0))); rel=[ax[k]*Ui-B.v[k]-vw[k] for k in range(3)]; V=qinv(B.q,rel)[2]     # air coming down through the disc
            if r>5:
                vh=math.sqrt(T0/(2*RHO*s.A/4)); L0=s.J0*r*s.D; tau=1.
                for _ in range(3): lam=V/2+math.sqrt(V*V/4+vh*vh*max(tau,0)) ; tau=.5*tau+.5*cl((L0-lam)/(L0-vh),-.4,1.5)
                T=T0*tau
            else: T=T0
            h=max(.02,-p[2]); ge=1/(1-min((s.D/2/(4*h))**2,.35)); T*=(1-s.up)*ge
            s.T[i]=T; F+=T; M[0]-=y*T; M[1]+=x*T; M[2]+=c*s.kQ*r*r
        s.Tw=max(0.,F)
        vb=qinv(B.q,va); sp=math.sqrt(sum(x*x for x in vb)); f=[0.,0.,-F]
        for k in range(3): f[k]-=(s.cd[0]+s.cd[1]*sp)*vb[k]*(1 if k<2 else 1.3); M[k]-=s.B.I[0]/.00045*.25*(.004+.002*abs(B.w[k]))*B.w[k]*.25
        s.dn=(s.cd[0]+s.cd[1]*sp)*vb[2]*1.3; s.hit=0.
        if -B.p[2]>s.pile+.4: s.hi=1
        if s.pile and s.hi:                                          # a heap of leaves: soft, and it stops the propellers
            d=B.p[2]+s.pile                                 # how deep the middle of the drone is in it
            if d>.03: s.jam=1
            if d>-.04:
                e=min(1.,(d+.04)/.12); N=[-e*s.m*(9*B.v[k]) for k in range(3)]; N[2]-=s.m*G*min(1.6,max(0,d+.04)/.22); fb=qinv(B.q,N)
                for k in range(3): f[k]+=fb[k]; M[k]-=e*.0025*B.I[k]/.00045*B.w[k]
        kz=s.m*G*4/.02/4; cz=2*.5*math.sqrt(kz*s.m/4)
        for ft in s.feet:
            w=qrot(B.q,ft); pen=B.p[2]+w[2]
            if pen>0:
                vw=qrot(B.q,cross(B.w,ft)); v=[B.v[k]+vw[k] for k in range(3)]; N=max(0,kz*pen+cz*v[2]); h=math.hypot(v[0],v[1]); q=min(.7*N,40*s.m*h)/(h+1e-6)
                fb=qinv(B.q,(-q*v[0],-q*v[1],-N)); mo=cross(ft,fb); s.hit+=N
                for k in range(3): f[k]+=fb[k]; M[k]+=mo[k]
        B.step(f,M,dt)
    def log(s): return (*s.B.p,*s.B.q,*s.B.v,*s.B.w,*s.rps,*s.T,s.air,s.dn,s.up,s.hit,*s.pwm)
NL=3+4+3+3+4+4+4+4
def _run(ds,out,stop,shm,inst,wash,seed):
    D=[Drone(**d) for d in ds]; rnd=np.random.default_rng(seed); ks=[]; a=np.frombuffer(shm.get_obj()); n=len(D)
    for d in D: d.k=wash
    for i in range(n): k=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); k.bind(('127.0.0.1',9002+10*(inst+i))); k.settimeout(.02); ks.append(k)
    t=0.; ad=[None]*n; got=[False]*n; seen=[False]*n; rec=[]; last=[-1]*n
    while not stop.is_set():
        for i,k in enumerate(ks):
            while not got[i] and not stop.is_set():
                try: d,ad[i]=k.recvfrom(256)
                except socket.timeout:
                    if not seen[i]: break
                    continue
                h=struct.unpack('<HHI4H',d[:16]); D[i].pwm=h[3:7]; got[i]=seen[i]=True
        if not all(got): continue
        dt=1/400
        for _ in range(3):
            for i in range(n): D[i].step(dt/3,D[1-i] if n>1 else None,rnd)
        t+=dt; rec.append((t,*[x for d in D for x in d.log()]))
        for i,k in enumerate(ks):
            B=D[i].B; k.sendto(b'\n{"timestamp":%.5f,"imu":{"gyro":[%.6f,%.6f,%.6f],"accel_body":[%.5f,%.5f,%.5f]},"position":[%.5f,%.5f,%.5f],"quaternion":[%.7f,%.7f,%.7f,%.7f],"velocity":[%.5f,%.5f,%.5f]}\n'%(t,*B.w,*B.a,*B.p,*B.q,*B.v),ad[i]); got[i]=False
            a[1+6*i:4+6*i]=B.p; a[4+6*i:7+6*i]=B.v
        a[0]=t
    np.save(out,np.array(rec,np.float32))
class Pair:
    def __init__(s,ds,out,inst=0,wash=1.,seed=1):
        s.stop=mp.Event(); s.shm=mp.Array('d',40); s.a=np.frombuffer(s.shm.get_obj()); s.p=mp.Process(target=_run,args=(ds,str(out),s.stop,s.shm,inst,wash,seed),daemon=True); s.p.start()
    t=property(lambda s:s.a[0])
    def P(s,i): return s.a[1+6*i:4+6*i].copy()
    def close(s): s.stop.set(); s.p.join(60)
