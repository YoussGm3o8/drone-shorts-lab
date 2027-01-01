"""A drone whose four arms bend. MuJoCo does the bodies and joints, the propellers and the softness are worked out here.
soft = 0..1, how far the arm bends under the same push compared with a pool noodle (RULES.md)."""
import math, random, numpy as np, mujoco as mj
G=9.80665; RHO=1.225
NOODLE=dict(E=.19e6,do=.0635,di=.020); TUBE=dict(E=70e9,do=.016,di=.014)
inert=lambda d:math.pi/64*(d['do']**4-d['di']**4)
EI1=NOODLE['E']*inert(NOODLE); EI0=TUBE['E']*inert(TUBE)
ARM,CL,NS=.30,.05,5; FL=ARM-CL; SEG=FL/NS; MT=.075; MA=.022; TOP=.055      # motor 30 cm out, 5 cm clamped, 5 springy joints, tip mass, arm mass, propeller above the arm
def EI(soft): return 1/(soft/EI1+1/EI0)
def xml(soft,m=1.5,r=.018,foot=.14,dt=1/3200):
    e=EI(soft); K=e/SEG; k=3*e/FL**3; w=math.sqrt(k/(MT+.24*MA)); eta=.02+.18*soft; c=eta*K/w; rr=.008+(.03175-.008)*min(1,soft*1.0+.0) if soft else .008
    hub=m-4*(MT+MA); o=[]
    az=[-45,135,45,-135]                               # ArduPilot's quad X order, seen from above with left positive: front right, back left, front left, back right
    for i,a in enumerate(az):
        s=f'<body name="a{i}" euler="0 0 {a}"><geom type="capsule" fromto=".02 0 0 {CL+SEG/2} 0 0" size="{rr}" mass="{MA*(CL+SEG/2)/ARM}" class="arm"/>'; x=CL+SEG/2; n=1
        def tip(l): return f'<geom type="cylinder" fromto="{l} 0 {rr*.6} {l} 0 {TOP-.008}" size=".015" mass="{MT-.012}" class="arm"/><geom name="p{i}" type="cylinder" fromto="{l} 0 {TOP-.002} {l} 0 {TOP+.002}" size=".127" mass=".012" class="prop"/><site name="m{i}" pos="{l} 0 {TOP}"/>'
        if soft==0: s+=f'<geom type="capsule" fromto="{x} 0 0 {ARM} 0 0" size="{rr}" mass="{MA*(ARM-x)/ARM}" class="arm"/>'+tip(ARM)
        else:
            for j in range(NS):
                L=SEG if j<NS-1 else SEG/2
                s+=f'<body name="a{i}_{j}" pos="{x if j==0 else SEG} 0 0"><joint name="j{i}_{j}u" axis="0 -1 0" stiffness="{K}" damping="{c}"/><joint name="j{i}_{j}s" axis="0 0 1" stiffness="{K}" damping="{c}"/><joint name="j{i}_{j}t" axis="1 0 0" stiffness="{K/1.1}" damping="{c/1.1}"/><geom type="capsule" fromto="0 0 0 {L} 0 0" size="{rr}" mass="{MA*L/ARM}" class="arm"/>'
                if j==NS-1: s+=tip(L)
            s+='</body>'*NS
        o.append(s+'</body>')
    f=''.join(f'<geom name="f{i}" type="capsule" fromto="{.05*x} {.05*y} -.03 {.11*x} {.11*y} {-foot+.008}" size=".008" mass=".008" friction=".8" class="leg"/>' for i,(x,y) in enumerate(((1,1),(1,-1),(-1,1),(-1,-1))))
    return f'''<mujoco><compiler angle="degree" autolimits="true"/><option timestep="{dt}" gravity="0 0 -{G}" integrator="implicitfast" cone="elliptic"/><size memory="20M"/>
<default><geom solref=".01 1"/><joint armature="1e-5"/><default class="arm"><geom contype="8" conaffinity="1"/></default><default class="prop"><geom contype="4" conaffinity="15" friction=".2"/></default><default class="leg"><geom contype="0" conaffinity="1"/></default></default>
<worldbody><geom name="floor" type="plane" size="50 50 1" contype="1" conaffinity="0" friction=".7"/>
<body name="hub" pos="0 0 {foot}"><freejoint/><site name="imu"/><geom name="hub" type="box" size=".075 .055 .03" mass="{hub-.032}" contype="2" conaffinity="1"/>{f}{"".join(o)}</body></worldbody>
<contact>{"".join(f'<exclude body1="a{i}{"_"+str(NS-1) if soft else ""}" body2="a{i}{"_"+str(j) if j>=0 else ""}"/>' for i in range(4) for j in range(-1,NS-1)) if soft else ""}</contact>
<sensor><accelerometer site="imu"/><gyro site="imu"/></sensor></mujoco>'''
class Ob: pass
class Soft:
    SMIN,SMAX,EX=.1,.95,.65
    def __init__(s,soft=0.,seed=1,tw=3.,tau=.045,D=.254,sub=8,gust=.5,foot=.14,J=9e-5,**k):
        s.soft=soft; s.sub=sub; s.m=mj.MjModel.from_xml_string(xml(soft,dt=1/400/sub,foot=foot,**k)); s.d=mj.MjData(s.m); s.D=D; s.tau=tau; s.kT=.11*RHO*D**4; s.kQ=s.kT*D*.055; s.rmax=math.sqrt(tw*1.5*G/4/s.kT); s.rps=[0.]*4; s.c=[1,1,-1,-1]
        s.sid=[s.m.site(f'm{i}').id for i in range(4)]; s.bid=[s.m.site_bodyid[j] for j in s.sid]; s.pg=[s.m.geom(f'p{i}').id for i in range(4)]; s.J=J; s.rnd=random.Random(seed); s.w=[0.,0.,0.]; s.g=gust; s.B=Ob(); s.touch=0; s.live=0; s.T=[0.]*4; s.acc=np.zeros(3); s.gy=np.zeros(3)
        for _ in range(int(3*400*sub)): mj.mj_step(s.m,s.d)          # let it sag and settle before the clock starts
        s.acc=np.array([0,0,G]); s.gy=np.zeros(3); s.d.qvel[:]=0; s.out()
    def out(s):
        d=s.d; B=s.B; p=d.qpos; B.p=[p[0],-p[1],-p[2]]; B.q=(p[3],p[4],-p[5],-p[6]); v=d.qvel; B.v=[v[0],-v[1],-v[2]]; g=s.gy; a=s.acc; B.w=[g[0],-g[1],-g[2]]; B.a=(a[0],-a[1],-a[2])
    def step(s,pwm,dt,t,ev):
        if not s.live:
            if max(pwm[:4])<1020: s.shm[6]=t; return          # switched off on the ground: nothing moves
            s.live=1
        m,d=s.m,s.d; d.xfrc_applied[:]=0; v6=np.zeros(6)
        k=dt/1.5; s.w=[x*(1-k)+s.g*math.sqrt(2*k)*s.rnd.gauss(0,1)*(1 if i<2 else .4) for i,x in enumerate(s.w)]; W=np.array(s.w)
        for i in range(4):
            a=(pwm[i]-1000)/1000; u=min(1,max(0,(a-s.SMIN)/(s.SMAX-s.SMIN))); th=(1-s.EX)*u+s.EX*u*u; tg=s.rmax*math.sqrt(th) if a>.02 else 0
            if a>.02: tg=max(tg,.12*s.rmax)
            r=s.rps[i]=s.rps[i]+(tg-s.rps[i])*min(1,dt/s.tau); si=s.sid[i]; R=d.site_xmat[si].reshape(3,3); ax=R[:,2]; mj.mj_objectVelocity(m,d,mj.mjtObj.mjOBJ_SITE,si,v6,0); va=v6[3:]-W; vn=float(va@ax)
            T=s.kT*r*r*max(-.2,min(1.3,1-vn/(.62*max(r,5)*s.D))); s.T[i]=T; vp=va-vn*ax; mu=float(np.linalg.norm(vp))/(math.pi*max(r,5)*s.D)
            F=T*ax-max(T,0)*min(.5*mu,.3)*vp/(np.linalg.norm(vp)+1e-6)-.004*va*np.linalg.norm(va); M=-s.c[i]*-1*s.kQ*r*r*-1*ax if 0 else -s.c[i]*s.kQ*r*r*ax     # ccw blades (+1) push the body clockwise seen from above
            h=s.J*2*math.pi*r*s.c[i]*ax; M=M-np.cross(v6[:3],h); b=s.bid[i]; d.xfrc_applied[b,:3]+=F; d.xfrc_applied[b,3:]+=M+np.cross(d.site_xpos[si]-d.xipos[b],F)
        v=d.qvel[:3]-W; d.xfrc_applied[1,:3]+=-(.05+.02*np.linalg.norm(v))*v
        mj.mj_step(m,d); s.acc=s.acc*.0+d.sensordata[:3]; s.gy=d.sensordata[3:6].copy(); s.touch=0
        for c in d.contact[:d.ncon]:
            for i,g in enumerate(s.pg):
                if g in (c.geom1,c.geom2): s.touch|=1<<i
        s.out(); p=s.B.p; q=s.B.q; tl=math.degrees(math.acos(max(-1,min(1,1-2*(q[1]**2+q[2]**2)))))
        for i,x in enumerate((*p,*s.B.v,t,tl,s.touch)): s.shm[i]=x
    def tilt(s): return [math.degrees(math.acos(max(-1,min(1,float(s.d.site_xmat[j].reshape(3,3)[:,2]@s.d.xmat[1].reshape(3,3)[:,2]))))) for j in s.sid]
    def log(s): return (*s.rps,s.touch,*s.T,*s.tilt(),*(s.d.qpos[7:] if s.soft else [0]*60))
