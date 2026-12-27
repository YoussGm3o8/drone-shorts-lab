"""A drone that flies into walls. ArduCopter flies it over SITL's JSON link, Bullet works out every contact. World for Bullet: x north, y west, z up; body forward left up."""
import math, numpy as np, sys
from quadp import Quad, cl
from phys import G, qrot, qinv
import pybullet as p
FL=lambda v:(v[0],-v[1],-v[2]); FQ=lambda q:(q[1],-q[2],-q[3],q[0])       # NED or FRD vector to north west up, quaternion to x y z w
SUB=4
def voronoi(W,H,n,c,seed=3,cap=None):
    """pieces of a W x H pane, smaller near the hit point c. list of convex 2D polygons"""
    from scipy.spatial import Voronoi
    r=np.random.default_rng(seed); a=r.random(n)*6.28; q=r.random(n); m=int(n*.45); R=np.where(np.arange(n)<m,.04+.38*q,0); P=np.c_[c[0]+R*np.cos(a),c[1]+R*np.sin(a)]; P[m:]=r.random((n-m,2))*(W,H)-(W/2,H/2); P=P[(abs(P[:,0])<W/2)&(abs(P[:,1])<H/2)]
    M=np.concatenate([P,P*(-1,1)+(W,0),P*(-1,1)-(W,0),P*(1,-1)+(0,H),P*(1,-1)-(0,H)]); V=Voronoi(M); out=[]
    for i in range(len(P)): out.append(V.vertices[V.regions[V.point_region[i]]])
    return out
class Smash(Quad):
    """ev: wall=(kind, distance north, aim height)"""
    def __init__(s,**k):
        super().__init__(**k); c=p.connect(p.DIRECT); p.setGravity(0,0,-G); p.setPhysicsEngineParameter(numSolverIterations=30,enableConeFriction=1,contactBreakingThreshold=.004); s.wid=None; s.rec=[]; s.objs=[]; s.kind=None; s.gone=(); s.pend=None; s.t0=None; s.hitN=0.; s.vin=0.; s.D=s.arm_L=k.get('arm',.25)
        g=p.createCollisionShape(p.GEOM_PLANE); s.gr=p.createMultiBody(0,g); p.changeDynamics(s.gr,-1,lateralFriction=.8,restitution=.2)
        a=s.D*math.sqrt(.5); T=[p.GEOM_BOX]*5+[p.GEOM_CYLINDER]*4+[p.GEOM_BOX]*4; he=[[.10,.045,.045]]+[[s.D/2,.011,.010]]*4+[[.01,.01,.01]]*4+[[.006,.006,.05]]*4
        yaw=[math.pi/4,3*math.pi/4,-math.pi/4,-3*math.pi/4]; pos=[[0,0,.02]]+[[s.D/2*math.cos(y),s.D/2*math.sin(y),0] for y in yaw]+[[s.D*math.cos(y),s.D*math.sin(y),.032] for y in yaw]+[[(s.D-.01)*math.cos(y),(s.D-.01)*math.sin(y),-.045] for y in yaw]; Q=[(0,0,0,1)]+[p.getQuaternionFromEuler((0,0,y)) for y in yaw]+[(0,0,0,1)]*8
        sh=p.createCollisionShapeArray(shapeTypes=T,halfExtents=he,radii=[.01]*5+[s.PR]*4+[.01]*4,lengths=[.01]*5+[.012]*4+[.01]*4,collisionFramePositions=pos,collisionFrameOrientations=Q)
        B=s.B; s.b=p.createMultiBody(s.m,sh,basePosition=FL(B.p)); p.changeDynamics(s.b,-1,localInertiaDiagonal=B.I,lateralFriction=.35,restitution=.15,linearDamping=0,angularDamping=0,activationState=p.ACTIVATION_STATE_DISABLE_SLEEPING); s.dt=None
        s.foot=.095
    PR=.127
    def wall(s,kind,x,z):
        s.kind=kind; s.x=x; r=np.random.default_rng(5); s.geo=[]; s.pend=None
        if kind=='glass':
            W,H,th=1.8,1.7,.004; z0=.25; s.cz=z0+H/2; s.pend=('glass',W,H,th,z0,z)
        if kind=='boxes':
            L,D_,H=.40,.30,.30; m=.42; sh=p.createCollisionShape(p.GEOM_BOX,halfExtents=(D_/2-.001,L/2-.001,H/2-.0005)); s.half=(D_/2,L/2,H/2)
            for d in range(3):
                for k in range(6):
                    for i in range(5 if k%2==0 else 4):
                        y=(i-(2 if k%2==0 else 1.5))*(L+.004)+r.normal(0,.006); b=p.createMultiBody(m,sh,basePosition=(x+D_/2+d*(D_+.006)+r.normal(0,.006),y,H/2+k*H),baseOrientation=p.getQuaternionFromEuler((0,0,r.normal(0,.02)))); s.objs.append(b)
                        p.changeDynamics(b,-1,lateralFriction=.45,restitution=.05,contactStiffness=9000,contactDamping=60,activationState=p.ACTIVATION_STATE_SLEEP); s.geo.append(('b',D_,L,H))
        if kind=='bricks':
            L,W_,H=.215,.1025,.065; sh=p.createCollisionShape(p.GEOM_BOX,halfExtents=(W_/2,L/2-.0008,H/2)); hs=p.createCollisionShape(p.GEOM_BOX,halfExtents=(W_/2,L/4-.0008,H/2)); n=9
            for k in range(26):
                o=[(i-(n-1)/2)*L for i in range(n)] if k%2==0 else [(i-(n-2)/2)*L for i in range(n-1)]+[-(n/2-.25)*L,(n/2-.25)*L]
                for j,y in enumerate(o):
                    h=k%2 and j>=n-1; b=p.createMultiBody(1.1 if h else 2.2,hs if h else sh,basePosition=(x+W_/2+r.normal(0,.0012),y,H/2+k*H),baseOrientation=(0,0,0,1)); s.objs.append(b); p.changeDynamics(b,-1,lateralFriction=.65,restitution=.02,activationState=p.ACTIVATION_STATE_SLEEP); s.geo.append(('h' if h else 'b',W_,L/2 if h else L,H))
        s.area=np.array([g[2]*g[3] if len(g)>2 else 0 for g in s.geo]); 
    def crack(s):
        """toughened glass lets go everywhere at once, in small pieces. Breaking it takes energy from the drone"""
        _,W,H,th,z0,za=s.pend; s.pend=None; q,_=p.getBasePositionAndOrientation(s.b); c=(q[1],q[2]-s.cz); s.poly=[]
        for k,P in enumerate(voronoi(W,H,520,c)):
            o=P.mean(0); P=P-o; A=.5*abs(np.dot(P[:,0],np.roll(P[:,1],1))-np.dot(P[:,1],np.roll(P[:,0],1)))
            if A<2e-5: continue
            v=[(sx*th/2,a*.97,b*.97) for sx in (-1,1) for a,b in P]; sh=p.createCollisionShape(p.GEOM_MESH,vertices=v); b=p.createMultiBody(max(.002,A*th*2500),sh,basePosition=(s.x,o[0],s.cz+o[1])); p.setCollisionFilterGroupMask(b,-1,2,1); p.changeDynamics(b,-1,lateralFriction=.3,restitution=.15,contactProcessingThreshold=0); s.objs.append(b); s.geo.append(('s',th,*np.sqrt([A,A]))); s.poly.append(P)
        p.setCollisionFilterGroupMask(s.b,-1,1,3); p.setCollisionFilterGroupMask(s.gr,-1,1,3); s.area=np.array([g[2]*g[3] for g in s.geo]); v,w=p.getBaseVelocity(s.b); sp=np.linalg.norm(v); E=18.; k=math.sqrt(max(.2,1-2*E/s.m/sp/sp)); p.resetBaseVelocity(s.b,[x*k for x in v],w)
    def step(s,pwm,dt,t,ev):
        if dt!=s.dt: p.setPhysicsEngineParameter(fixedTimeStep=dt); s.dt=dt
        w=ev.get('wall')
        if w and s.kind is None: s.wall(*w)
        B=s.B; F=0.; M=[0.,0.,0.]
        for i,(x,y,c) in enumerate(s.arms):
            a=(pwm[i]-1000)/1000; u=cl((a-s.SMIN)/(s.SMAX-s.SMIN),0,1); th=(1-s.E)*u+s.E*u*u; tg=s.rmax*math.sqrt(th) if a>.02 else 0
            if a>.02: tg=max(tg,.12*s.rmax)
            r=s.rps[i]=s.rps[i]+(tg-s.rps[i])*min(1,dt/s.tau); T=s.kT*r*r*(0 if i in s.gone else 1); F+=T; M[0]-=y*T; M[1]+=x*T; M[2]+=c*s.kQ*r*r*(0 if i in s.gone else 1)
        vb=qinv(B.q,B.v); sp=math.sqrt(sum(x*x for x in vb)); f=[0.,0.,-F]
        for k in range(3): f[k]-=(s.cd[0]*vb[k]+s.cd[1]*sp*vb[k])*(1 if k<2 else 1.3); M[k]-=(.004+.002*abs(B.w[k]))*B.w[k]
        p.applyExternalForce(s.b,-1,FL(f),(0,0,0),p.LINK_FRAME); p.applyExternalTorque(s.b,-1,FL(M),p.LINK_FRAME)
        if s.pend and s.kind=='glass' and B.p[0]+s.D*.71+s.PR>s.x: s.t0=t; s.vin=B.v[0]; s.crack()
        if s.t0 is not None and s.objs:           # air on the loose pieces
            for o,A in zip(s.objs,s.area):
                v,_=p.getBaseVelocity(o); q=math.sqrt(v[0]**2+v[1]**2+v[2]**2)
                if q>.8: k=.5*1.2*1.05*A*q*(.45 if s.kind=='glass' else 1); pp=p.getBasePositionAndOrientation(o)[0]; p.applyExternalForce(o,-1,[-k*x for x in v],pp,p.WORLD_FRAME)
        p.stepSimulation(); q,o=p.getBasePositionAndOrientation(s.b); v,wv=p.getBaseVelocity(s.b); v0=B.v
        B.p=list(FL(q)); B.q=(o[3],o[0],-o[1],-o[2]); nv=list(FL(v)); a=[(nv[k]-v0[k])/dt for k in range(3)]; B.v=nv; B.w=list(qinv(B.q,FL(wv))); a[2]-=G; ab=qinv(B.q,a); s.acc=ab; B.a=tuple(max(-160.,min(160.,x)) for x in ab)    # the sensor stops at 16 g
        if s.t0 is None and s.kind in ('boxes','bricks') and B.p[0]>s.x-.6 and any(c[2] in s.objs for c in p.getContactPoints(s.b)[:4]): s.t0=t; s.vin=v0[0]; print('hit at',round(t,3),'speed',round(v0[0]*3.6,1),flush=True)
        if s.kind=='bricks' and s.t0 is not None and not s.gone and t-s.t0>.004: s.gone=(0,2)      # the two front propellers shatter on brick
        s.nst=getattr(s,'nst',0)+1
        for i,x in enumerate((*B.p,*B.v,t,0 if s.t0 is None else s.t0)): s.shm[i]=x
        if s.t0 is not None and t-s.t0<3.6 and s.nst%8==0:
            X=[p.getBasePositionAndOrientation(o) for o in s.objs]; U=[p.getBaseVelocity(o) for o in s.objs]; s.rec.append((t,np.array([a+b for a,b in X],np.float32),np.array([a+b for a,b in U],np.float32)))
        elif s.t0 is not None and s.rec and t-s.t0>=3.6:
            T=np.array([r[0] for r in s.rec]); np.savez_compressed(s.out,t=T,x=np.stack([r[1] for r in s.rec]),v=np.stack([r[2] for r in s.rec]),t0=s.t0,vin=s.vin,geo=np.array([(ord(g[0]),*g[1:]) for g in s.geo]),poly=np.array(getattr(s,'poly',[0]),dtype=object),wx=s.x); print('saved',len(T),flush=True); s.rec=[]; s.objs=[] if s.kind=='glass' else s.objs
    def after(s,*a): pass
    def log(s): return (*s.rps,*[float(x) for x in getattr(s,'acc',(0,0,0))])
    def run_out(s): pass
