"""How many FPS does a drone need to fly? Every flight comes out of ArduCopter 4.7.3's simulator (flight/). The place: fd.py"""
import os,sys,math,numpy as np
from r21.film import *; from r21 import post,steady,core
import fd,fk,region
from fd import V,Quaternion,D,cl,ease,lerp,show,Flight,spun,BEAR,BYAW
F=Film('fps',exposure=.15,spp=10); BT=.4          # one beat, 150 a minute
Z=lambda q:Quaternion((0,0,1),q*D)
CA=65*D; EYE=V((-1.6*math.cos(CA),-1.6*math.sin(CA),1.32)); AT=V((.19,.41,.97)); FOV=55; RIGHT=V((math.sin(CA),-math.cos(CA),0))
BOX=[None]; CAM={}                                     # BOX: what moves in a shot with a still camera, [(place, size)]. CAM: the camera of each shot
@F.scene('room')
def room(S): fd.things(S); fd.light('face',(-1.25,-1.15,.95),(-.50,-.56,.85),(.5,.5),0,(1.,.93,.88))
def put(d,p,q,t,sp=None): show(d.root,True); d.pose(p,q,sp or spun(t))
def hide(*o): [show(x,False) for x in o]
def look(n,eye=EYE,at=AT,fov=FOV,focus=None,fstop=8): CAM[n]=(V(eye),V(at),fov); cam(eye,at,fov,held=0.,focus=focus or V((.05,.1,1.1)),fstop=fstop)
def face(k): bpy.data.lights['face'].energy=7*k if 'face' in bpy.data.lights else 0
BF=V((math.cos(BYAW*D),math.sin(BYAW*D),0)); BR=V((BF.y,-BF.x,0))         # the bear's front and right
def pilot(S,look,stick=0.,thr=0.,pos=BEAR,yaw=BYAW,**k):
    """the bear on its chair, transmitter in its paws"""
    show(S.b.root,True); show(S.x.root,True); c,s=math.cos(yaw*D),math.sin(yaw*D); f=V((c,s,0)); r=V((s,-c,0)); P=V(pos)+f*.165+V((0,0,.285)); n=(-f*.75+V((0,0,1))).normalized(); fk.setradio(S.x,P,n,stick,thr,0,up=f); H=[P-r*.088*q-f*.012-V((0,0,.004)) for q in (-1,1)]; S.b.pose(pos,yaw,look=look,hands=H,palm=(-r,r),**k)
L0=V((1.01,1.03,.93))                                   # where the simulator lets go of the ball
def thrower(S,T,look,two=False):
    """the bear throws. T: seconds to the moment the ball leaves its paw. Gives the ball's place while it holds it"""
    show(S.b.root,True); show(S.x.root,False); up=V((0,0,1)); S_=BEAR+V((0,0,.35)); back=S_+BR*.13-BF*.10+up*.17; low=S_+BR*.10+BF*.16-up*.14; end=S_+BF*.20+BR*.02-up*.05
    b=low.lerp(back,ease(T,-.42,-.16)).lerp(L0,ease(T,-.15,0.)) if T<0 else L0.lerp(end,ease(T,0,.22)); g=S_+BF*.17-BR*.09-up*.10; e=ease(T,-.42,-.16)*(1-ease(T,-.12,.06)); S.b.pose(BEAR,BYAW,look=look,hands=(b,g-BF*.05*e),lean=-8*e+12*ease(T,-.12,.06)*(1-ease(T,.3,.8)),twist=-16*e+14*ease(T,-.12,.06)*(1-ease(T,.3,.8)),bob=.006*ease(T,-.1,.05)*(1-ease(T,.1,.3))); return b+BF*.03+up*.03
SHADOW=lambda p:(V((p.x+.05,p.y+.06,0)),.28)
BB=(BEAR+V((-.06,-.06,.32)),.40)
def one(S,n,fl,t,T=None,stick=0.,**k):
    """one drone, the bear watching. T: seconds on the flight"""
    face(0.); hide(S.d2.root,S.t,S.t2); p,q=fl(t if T is None else T); put(S.d,p,q,t); pilot(S,p,stick,**k); look(n); BOX[0]=[(p,.21),SHADOW(p),BB]; return p
def toss(S,n,fl,t,T):
    """the same throw every time: T is the flight's own clock, the ball leaves at 7.55 and hits at 7.99"""
    face(0.); hide(S.d2.root,S.t2); p,q=fl(T-fl.a); put(S.d,p,q,t); b=fl.ball(T-fl.a); h=thrower(S,T-7.56,p if T>7.75 else V((.02,.04,1.13))); b=b or h; show(S.t,True); S.t.location=b; S.t.rotation_quaternion=Quaternion((.4,1,.3),T*14); look(n); BOX[0]=[(p,.21),SHADOW(p),BB,(b,.06)]; return p
N2=Flight('n2b'); N5=Flight('n5'); N10=Flight('n10'); N12=Flight('n12_18',11.2); N13=Flight('b13',5.2); B13=Flight('b13',7.2); B30=Flight('b30',7.2); N400=Flight('n400',5.5); N50=Flight('n50',5.5)
# ---------------------------------------------------------------- openings, six beats each
@F.shot(6*BT,'room')
def oA(S,t): one(S,'oA',N2,t,t+14/30,lean=-10*ease(t,.8-14/30,1.1-14/30))
SB=lambda t:7.60+t/2.4*.37                              # slow motion: the ball is on its way
@F.shot(6*BT,'room')
def oB(S,t):
    face(0.); hide(S.d2.root,S.t2); T=SB(t); p,q=B30(T-7.2); put(S.d,p,q,t); b=B30.ball(T-7.2); show(S.t,True); S.t.location=b; S.t.rotation_quaternion=Quaternion((.4,1,.3),T*14); thrower(S,T-7.56,p); look('oB',(-.60,-.98,1.42),(.30,.36,1.09),50,focus=b,fstop=5.6); BOX[0]=[(p,.21),(b,.06),SHADOW(p),BB]
@F.shot(6*BT,'room')
def h50(S,t): one(S,'h50',N50,t)
DB=V((-.50,-.56,.66))
@F.shot(6*BT,'room')
def oD(S,t):
    face(1.); hide(S.d2.root,S.t,S.t2); p,q=N5(max(0,t-.5)*1.0); put(S.d,p,q,t); yaw=252; e=V((-.68,-1.45,1.22)); u=ease(t,1.62,1.95); pilot(S,e.lerp(V((1.2,-.2,.9)),0),.0,0,pos=DB,yaw=yaw,tilt=7*math.sin(t*2.2),blink=float(.9<t<1.0 or 2.05<t<2.14),turn=0,bob=-.012*ease(t,1.62,1.72)*(1-ease(t,1.9,2.2)),lean=3); look('oD',e,(-.16,-.06,1.04),52,focus=DB+V((0,-.1,.45)),fstop=7); BOX[0]=[(p,.21),SHADOW(p),(DB+V((0,0,.33)),.40)]
@F.shot(6*BT,'room',blur=0)
def oE(S,t):
    """what the drone's own camera sees, two looks a second"""
    face(0.); k=math.floor(t*2+1e-6)/2; hide(S.d.root,S.d2.root,S.t,S.t2); p,q=N2(k); pilot(S,p); f=q@V((.77,.60,-.20)).normalized(); u=q@V((0,0,1)); e=p+f*.08+u*.01; d=f@Quaternion() if False else f; r0=d.cross(V((0,0,1))); r0=r0.normalized() if r0.length>1e-3 else V((0,-1,0)); u0=r0.cross(d); roll=math.degrees(math.atan2(u.dot(r0),u.dot(u0))); e.z=max(e.z,.06); cam(e,e+d,100,roll=roll); BOX[0]=None
# ---------------------------------------------------------------- the part they share
@F.shot(4*BT,'room')
def r5(S,t): one(S,'r5',N5,t,lean=-10*ease(t,.55,.85))
@F.shot(5*BT,'room')
def r10(S,t): one(S,'r10',N10,t,tilt=6*ease(t,1.2,1.6))
@F.shot(5*BT,'room')
def r12(S,t): one(S,'r12',N12,t,tilt=7*math.sin(t*3.4))
@F.shot(5*BT,'room')
def r13(S,t): one(S,'r13',N13,t,tilt=-6*ease(t,.5,.9),cheeks=.6*ease(t,.5,.9))
@F.shot(5*BT,'room')
def b13(S,t): toss(S,'b13',B13,t,7.2+t)
def TS(t):
    """real time up to the hit, then slow, then real time again"""
    return 7.2+t if t<.8 else 8.0+(t-.8)*.4 if t<1.6 else 8.32+(t-1.6)
@F.shot(7*BT,'room')
def b30(S,t): toss(S,'b30',B30,t,TS(t))
V30=Flight('b30',7.62,tuple(-.33*RIGHT)[:2]); V400=Flight('b400',7.62,tuple(.20*RIGHT)[:2])
@F.shot(6*BT,'room')
def vs(S,t):
    face(0.); L=[]; thrower(S,t+.06,V((.1,.1,1.1)))
    for fl,d,b in ((V30,S.d,S.t),(V400,S.d2,S.t2)): p,q=fl(t); put(d,p,q,t); B=fl.ball(t); show(b,True); b.location=B; b.rotation_quaternion=Quaternion((.4,1,.3),(7.62+t)*14); L+=[(p,.21),SHADOW(p),(B,.06)]
    look('vs'); BOX[0]=L+[BB]
@F.shot(6*BT,'room')
def why(S,t): one(S,'why',Flight400,t)
Flight400=Flight('n400',5.0)
F.empty=lambda S:hide(S.d.root,S.d2.root,S.b.root,S.x.root,S.t,S.t2)
region.on(F,lambda:BOX[0],{**{x:'main' for x in ('oA','h50','r5','r10','r12','r13','b13','b30','vs','why')},'oB':'side','oD':'face'},same={'oE':lambda t:math.floor(t*2+1e-6)})
OPEN=['oA','oB','h50','oD','oE']; SHARED=['r5','r10','r12','r13','b13','b30','vs','why']
if os.path.exists('fpswords.py'): exec(open('fpswords.py').read())
if __name__=='__main__': F.main()
