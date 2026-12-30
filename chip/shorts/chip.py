"""The chipped propeller. Every shot is drawn once without words. cut.py puts the camera picture on the phone, the words and the numbers on, and joins the five versions."""
import os,sys,math; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.expanduser('~/k21')]
from r21.film import *; import office as O, jelly
F=Film('chip',exposure=0.,spp=8); D=math.pi/180; SLOW=.6                       # flight shots run at 60% speed, like the camera's 50 pictures a second shown at 30
@F.scene('o')
def o(S): O.everything(S)
LOOP=3.
def bear(S,t):
    """a 3 second loop: he waves, tips his head and blinks once"""
    u=2*math.pi*t/LOOP; w=math.sin(3*u); S.b.pose((0,.62,-.23),-90,lean=4,look=(0,-1.05,.42),tilt=5*math.sin(u),nod=2*math.sin(2*u),hands=((-.205+.030*w,.40,.285+.008*math.cos(3*u)),(.13,.21,.045)),palm=((.25*w,-1,.1),None),cheeks=.6,blink=max(0,1-abs((t%LOOP)-2.1)/.09))
def parts(S,drone=False,loose=False,phone=False,arrow=False,j=0):
    show(S.d.root,drone); show(S.L.root,loose); show(S.ph.root,phone); show(S.arrow.root,arrow)
    if drone: O.use(S.d,j)
# ---- flights: position and turn straight out of the simulator, 60 s in = hovering
_L={}
A_=Matrix(((0,1,0),(1,0,0),(0,0,-1))); B_=Matrix(((1,0,0),(0,-1,0),(0,0,-1)))
CASE={0:'none',1:'small',2:'big'}; HOV=V((0,-1.05,.42))
def fly(S,j,t,T0=60.,at=HOV):
    L=_L.setdefault(j,jelly.Log(CASE[j])); T=T0+t*SLOW; p=[np.interp(T,L.t,L.p[:,k]) for k in range(3)]; m=[L.p[(L.t>58)&(L.t<66),k].mean() for k in range(3)]; q=np.array([np.interp(T,L.t,L.q[:,k]) for k in range(4)]); R=A_@Quaternion(q/np.linalg.norm(q)).to_matrix()@B_
    O.use(S.d,j); S.d.pose(at+A_@(V(p)-V(m)),R.to_quaternion(),[t*37+i for i in range(4)])
# ---- camera picture: full screen and for the phone, drawn a bit wide so the wobble never shows an edge
FEED=(V((0,-1.05+.09,.415)),V((.045,.62,.165)),52.4)
@F.shot(LOOP,'o')
def feed(S,t): parts(S); bear(S,t); cam(*FEED)
DESK=(V((-.36,-1.84,.52)),V((-.035,-.95,.345)),54.); PH=dict(p=(-.268,-1.475,.355),yaw=-20,tilt=-9)
PHASE={0:56/30}      # the last shot's bear is timed so that its end runs into the first picture of version A
def desk(S,t,j): parts(S,drone=True,phone=True,j=j); bear(S,t+PHASE.get(j,0.)); fly(S,j,t); S.ph.pose(**PH); cam(DESK[0],DESK[1],DESK[2])
@F.shot(3.6,'o')
def desk1(S,t): desk(S,t,1)
@F.shot(2.8,'o')
def desk2(S,t): desk(S,t,2)
@F.shot(2.8,'o')
def desk0(S,t): desk(S,t,0)
# ---- cutting
MAT=V((-.52,-.20,0)); BITE=.85
LAND=[V((.040,-.030,.0044)),V((.052,-.017,.0044))]; RICE=V((.0405,-.0215,.0042))
def fall(b,t,p0,p1,q0,q1):
    """a bit drops, hops once and lies still"""
    h=p0.z-p1.z; t1=math.sqrt(2*h/9.81)*4; t2=t1*.75         # falls four times slower than real, so you can see it
    if t<=0: z=p0.z; u=0.
    elif t<t1: z=p0.z-h*(t/t1)**2; u=t/t1*.55
    elif t<t1+t2: k=(t-t1)/t2; z=p1.z+h*.16*4*k*(1-k); u=.55+.45*k
    else: z=p1.z; u=1.
    b.location=(p0.x+(p1.x-p0.x)*u,p0.y+(p1.y-p0.y)*u,z); b.rotation_quaternion=q0.slerp(q1,u)@Quaternion((1,0,0),2*math.pi*(1-u) if 0<u else 0.)
def cutting(S,t,n):
    parts(S,loose=True); bear(S,0); L=S.L; c=(.004,.010)[n]; L.prop(n+(1 if t>=BITE else 0)); T=O.TIP(c); a=ease(t,.0,.62); o=1-a; bite=ease(t,.62,BITE); back=ease(t,BITE+.12,BITE+.75)
    k=o+back; L.cut.at(T+V((.0,.0025+.055*k,.012*k)),lerp(15,0.6,bite)+13*ease(t,BITE+.05,BITE+.3),90+7*k,-24)
    q0=Quaternion((1,0,0),24*D); L.rice.location=RICE; L.rice.rotation_euler=(0,0,.5)
    Q=(Quaternion((0,0,1),-.6),Quaternion((0,0,1),1.0))
    for i,b in enumerate(L.bit):
        if i>n: b.hide_render=True; continue
        if i<n: b.location=LAND[i]; b.rotation_quaternion=Q[i]; b.hide_render=False; continue
        b.hide_render=t<BITE; w=(.002,.007)[n]; fall(b,t-BITE,V((-.030+O.PR-w,0,O.LIFT+.001)),LAND[i],q0,Q[i])
MCAM=(MAT+V((.092,-.128,.082)),MAT+V((.026,-.002,.013)),35.)
@F.shot(2.6,'o')
def cut1(S,t): cutting(S,t,0); cam(*MCAM,focus=MAT+O.TIP(.004),fstop=9)
@F.shot(2.1,'o')
def cut2(S,t): cutting(S,t,1); cam(*MCAM,focus=MAT+O.TIP(.007),fstop=9)
@F.shot(2.2,'o')
def rice(S,t):
    cutting(S,9.,0); c=MAT+(LAND[0]+RICE)/2+V((0,0,-.001)); a=(-62+9*t)*D; cam(c+V((.062*math.cos(a),.062*math.sin(a),.040)),c+V((-.001,.001,0)),24,focus=c,fstop=10)
# ---- slow motion of the propeller, with the pull on it
def spinup(t,n=1.35,up=1.5): """angle of the slowed down propeller, and how far the speed is up 0..1"""; k=cl(t/up); s=k*k*(3-2*k); return 2*math.pi*n*((up*(k**3-k**4/2)) if t<up else up/2+t-up),s
ARM=V((.0757,.0757,0))
def spin(S,t,j,T0=0.):
    parts(S,drone=True,arrow=True,j=j); bear(S,t); a,s=spinup(t); a+=2.2; S.d.pose(HOV,Quaternion((0,0,1),math.pi/2),[a,20*t,20*t+1,20*t+2]); P=HOV+V((.0757,.0757,.0225))      # nose to +y: motor 1, front right
    w=S.d.spin[0].matrix_world if False else None; g=(0,111.9,363.1)[j]*s*s; h=a+math.pi/2+math.pi; S.arrow.at(P+V((0,0,.004)),h,.024+.00023*g,1.+.9*(g/363)); cam(P+V((.155,-.215,.19)),P+V((-.012,.006,-.006)),42,focus=P,fstop=6)
@F.shot(3.4,'o')
def spin1(S,t): spin(S,t,1)
@F.shot(3.2,'o')
def spin2(S,t): spin(S,t,2)
# ---- on the desk
PARK=V((-.50,-.17,.0455)); YAW=-70*D
def parked(S,j,a): parts(S,drone=True,j=j); bear(S,0); S.d.pose(PARK,Quaternion((0,0,1),YAW),[a,.6,1.9,2.5]); return PARK+Quaternion((0,0,1),YAW)@V((.0757,-.0757,.016))
@F.shot(2.2,'o')
def ask(S,t): P=parked(S,1,-.35); h=YAW-.35; T=P+V((math.cos(h),math.sin(h),0))*.052; u=t/2.2; cam(T+V((.06,-.145,.085))*(1.16-.22*u),T.lerp(P,.35),32,focus=T,fstop=8)
@F.shot(1.2,'o')
def new(S,t):
    P=parked(S,0,-.35); o=S.d.spin[0]; k=1-ease(t,.05,.55); o.location.z=.075*k; o.rotation_euler=(0,0,-.35+2.6*k); 
    cam(P+V((.13,-.20,.13)),P+V((0,0,.012)),36,focus=P,fstop=8)
@F.shot(1/30,'o')
def solid(S,t): parts(S); bear(S,0); c=V((.20,-.17,.028)); cam(c+V((-.06,-.50,.19)),c+V((0,0,-.004)),50,focus=c+V((0,-.05,0)),fstop=11)
if __name__=='__main__': F.main()
