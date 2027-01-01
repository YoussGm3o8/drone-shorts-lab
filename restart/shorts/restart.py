"""I turned my drone OFF and ON again, mid-air. 18 s, five openings. Every fall comes out of ArduCopter 4.7.3's simulator (flight/). Things: rk.py
The film holds every opening (oA..oE) and the shared part. python restart.py still/sheet/make, then versions.py joins five films."""
import os,sys,math,cv2,numpy as np
from r21.film import *; from r21 import post,world
import gk,fk,rk
from rk import V,Quaternion,Matrix,D,cl,ease,lerp,show,Drop,FOOT,CAKE,TABLE,CH,MAST
F=Film('restart',exposure=-.78,spp=4); BT=.5          # one beat of the song, 120 a minute
D50=Drop('d50',-90,30,over=(.12,1.15),ref=-.3); DA=Drop('d50',0,0,over=(0,.10),ref=-1.5); DB=Drop('d40',-90,30,over=(.41,1.3),ref=1.1); DC=Drop('d50',-90,30,over=(.41,1.35),ref=-1.6); D40=Drop('d40',20); DOK=Drop('d35',8); DNO=Drop('d34',8)
CW=(1,1,-1,-1); VIEW=[None]; HIT=1.0                        # seconds into the splat shot
def dpose(S,p,q,r,a):
    """slow propellers show their real angle, fast ones the blurred disc"""
    fast=[x>42 for x in r]; S.d.pose(p,q,[c*60*math.pi*S.t+.4 if f else x for c,f,x in zip(CW,fast,a)]); [show(o,f) for o,f in zip(S.d.disc,fast)]
def view(e,a,fov,t=0.,held=.12,**k): VIEW[0]=(V(e),V(a),fov,t,held); cam(e,a,fov,t=t,held=held,**k)
@F.scene('field')
def field(S):
    rk.scene(S)
    S.sp[0].add(0,(0,0,CAKE-.02),(0,0,1.0),(.55,.55,.55),70,(.008,.024),(.22,.22,.05)); S.sp[1].add(0,(0,0,CAKE),(0,0,2.2),(1.5,1.5,1.0),170,(.007,.026),(.20,.20,.05)); S.sp[2].add(0,(0,0,CAKE-.02),(0,0,2.0),(1.3,1.3,.9),110,(.006,.026),(.20,.20,.05)); S.sp[3].add(0,(0,0,CAKE),(0,0,2.4),(1.7,1.7,1.0),110,(.006,.020),(.22,.22,.05))
    for i,(x,y) in enumerate(rk.CAN): S.sm.add(.02*i,(x,y,CAKE+.085),(.25,.02,.05),10,.05,(.006,.035),(.5,.9),(.004,.004,.02),2.,.34,.45,.25)
def tx(S,pos,yaw,sw=0.,look=None,out=.150,h=.34,face=1.0,**k):
    """the bear with the transmitter. sw: 0 on, 1 off (the left stick is the switch here)"""
    show(S.x.root,True); c,s=math.cos(yaw*D),math.sin(yaw*D); f=V((c,s,0)); r=V((s,-c,0)); P=V(pos)+f*out+V((0,0,h)); n=(-f*face+V((0,0,1))).normalized(); fk.setradio(S.x,P,n,0,lerp(1,-1,sw),0,up=f); H=[P-r*.088*q-f*.012-V((0,0,.004)) for q in (-1,1)]
    S.b.pose(pos,yaw,look=look,hands=H,palm=(-r,r),**k); return P
def common(S,t,mess=False,lit=1.,wind=0.,bear=True):
    S.t=t; S.c.at(t,wind=wind,lit=lit,broken=mess); show(S.x.root,False); show(S.b.root,bear); [show(o,mess) for o in S.cr]; [q.at(-9) for q in S.sp]; S.sm.at(-9)
BP=rk.BP; FACE=-78            # the bear stands on a box behind the cake
HA=lambda z,w=.20,y=.36: ((BP.x-w,y,z),(BP.x+w,y,z))
# ---------------------------------------------------------------- five openings, four beats each
@F.shot(4*BT,'field')
def oA(S,t):
    """looking down past the falling drone at the cake"""
    common(S,t); T=-2.25+t*.9; p,q,r,a=DA(T); dpose(S,p,q,r,a); S.b.pose(BP,FACE,look=(0,0,CAKE)); u=t/2; e=p+V((.10-.03*u,-.30,.74-.05*u)); view(e,p+V((-.01,.02,-.40)),62,t,.5,focus=p,fstop=16)
@F.shot(4*BT,'field')
def oB(S,t):
    """the result first"""
    common(S,t,True); wreck(S,t+3); k=ease(t,.9,1.2); S.b.pose(BP,FACE,look=V((.05,-.05,CAKE)).lerp(V((.12,-1.6,.95)),k),lean=6-3*k,hands=HA(.42),blink=float(.55<t<.66 or 1.55<t<1.64)); view((.14-.05*t,-1.02,1.02),(-.05,.10,.545),50,t,.2,focus=(0,-.02,CAKE),fstop=9)
@F.shot(4*BT,'field')
def oC(S,t):
    """beside it, the height signs rushing up behind"""
    common(S,t); T=-2.3+t*.9; p,q,r,a=DC(T); dpose(S,p,q,r,a); u=t/2; e=p+V((-.30+.10*u,-.95,.10)); view(e,p+V((.10,.5,.02)),58,t,.5,focus=p,fstop=16)
@F.shot(4*BT,'field')
def oD(S,t):
    """the switch"""
    common(S,t); u=ease(t,.85,1.2); tx(S,BP,-84,sw=ease(t,.55,.70),look=V((.0,-.8,.60)).lerp(V((.10,-.9,2.0)),u),lean=lerp(4,-6,u),nod=6*math.exp(-((t-.62)/.10)**2)); dpose(S,V((0,0,60)),Quaternion(),[0]*4,[0]*4); view((.12-.03*t,-.92,1.00),(-.07,.20,.63),44,t,.25,focus=(BP.x,.40,.62),fstop=8)
@F.shot(4*BT,'field')
def oE(S,t):
    """a cake alone in a field"""
    common(S,t); u=ease(t,0,2); S.b.pose(BP,FACE,look=(0,0,CAKE+.05),lean=lerp(3,10,u),cheeks=ease(t,.3,1.2),hands=HA(.44)); dpose(S,V((0,0,60)),Quaternion(),[0]*4,[0]*4); view((.30-.12*u,-1.12+.12*u,.86),(-.06,.10,.575),48,t,.12,focus=(0,-.05,CAKE),fstop=7)
@F.shot(6*BT,'field')
def fifty(S,t):
    """0.4 s before the motors come on to the stop, camera beside it"""
    common(S,t); T=-.42+t; p,q,r,a=D50(T); dpose(S,p,q,r,a); S.b.pose(BP,FACE,look=(0,0,3)); u=ease(t,0,3); v=max(0,D50.speed(T))/20; e=p+V((-.26+.14*u,-.98+.10*u,.20+.06*v)); view(e,p+V((.09,.40,-.02)),58,t,.45,focus=p,fstop=16)
@F.shot(4*BT,'field')
def forty(S,t):
    """riding down behind it, the ground coming up"""
    common(S,t); T=.72+t; p,q,r,a=D40(T); dpose(S,p,q,r,a); S.b.pose(BP,FACE,look=p,lean=-10,hands=HA(.74)); u=ease(t,0,2); view(p+V((.24-.08*u,-.66,.60+.06*u)),p+V((-.02,.10,-.30-.12*u)),60,t,.4,focus=p,fstop=16)
@F.shot(3*BT,'field')
def up(S,t):
    """looking down past it, the cake straight below"""
    T=-.10+t; p,q,r,a=DOK(T); common(S,t); dpose(S,p,q,r,a); S.b.pose(BP,FACE,look=p,lean=-8,hands=HA(.5)); view(p+V((.06,-.36,.70)),p+V((.0,.0,-.45)),62,t,.45,focus=p,fstop=16)
def closeT(t): return 1.4+t if t<.7 else 2.1+(t-.7)*.5
@F.shot(5*BT,'field')
def close(S,t):
    """the camera waits at the cake"""
    T=closeT(t); low=DOK.tl; p,q,r,a=DOK(T); h=DOK.height(T); w=cl((2.4-h)/2.0)*(T>1)*(1 if T<low+.35 else math.exp(-(T-low-.35)*2)); lit=1-ease(T,low-.30,low-.14); common(S,t,wind=w*1.6,lit=lit); dpose(S,p,q,r,a); k=ease(T,low-.62,low-.25); j=ease(T,low+.03,low+.16)
    S.b.pose(BP,FACE,look=p if h<30 else (0,0,30),lean=-6-10*k+14*j,hands=HA(lerp(.44,.72,k)-.12*j),bob=-.025*k*(1-j))
    S.sm.at(T-low+.16); u=ease(T,1.4,low); e=V((-.12,-1.20,.84)).lerp(V((-.16,-1.08,.90)),u); view(e,V((-.05,.10,.78)).lerp(V((-.07,.10,.67)),u),52,t,.3,focus=(0,0,CAKE+.1),fstop=11,hits=((low+.1,.05),))
WP=V((.012,-.004,CAKE-.052)); WQ=Quaternion((0,0,1),-24*D)@Quaternion((1,0,0),9*D)@Quaternion((0,1,0),13*D)
def wreck(S,w):
    """w: seconds since it hit"""
    [q.at(w) for q in S.sp]
    if w>.4: dpose(S,WP,WQ,[0]*4,[.5,1.2,.9,2.0])
@F.shot(5*BT,'field')
def splat(S,t):
    """one metre lower. The motors are at full power when it lands"""
    h=DNO.tl; T=h-HIT+t; w=t-HIT; hi=DNO.height(T); p,q,r,a=DNO(min(T,h)); wind=cl((2.4-hi)/2.0)*1.2; common(S,t,w>0,wind=wind,lit=1-ease(T,h-.12,h-.02)); wreck(S,w)
    if w<=0: dpose(S,p,q,r,a)
    elif w<=.4: u=1-(1-min(1,w/.10))**2; g=max(0,1-w/.35)**1.5; dpose(S,p.lerp(WP,u),q.slerp(WQ,u),[x*g for x in r],[x+c*r[0]*2*math.pi*(w-w*w/.8) for c,x in zip(CW,(.5,1.2,.9,2.0))])
    k=ease(T,h-.55,h-.20); j=ease(w,.02,.14); m=ease(w,.75,1.05); S.b.pose(BP+V((0,.02*j,0)),FACE,look=p if w<.1 else V((0,0,CAKE)).lerp(V((.30,-1.2,.90)),m),lean=lerp(8,-9,k)-12*j*(1-ease(w,.3,.7))+6*m,hands=HA(lerp(.44,.70,k)-.26*m),blink=float(0<w<.22 or 1.18<w<1.27)); [show(o,w>.05) for o in S.cr]
    u=ease(t,.0,HIT); z=ease(w,.05,1.2); e=V((-.12,-1.16,.80)).lerp(V((-.10,-1.02,.96)),z); view(e,V((.0,.2,.92)).lerp(V((-.06,.10,.64)),u).lerp(V((-.06,.10,.57)),z),lerp(54,50,u),t,.3,focus=(0,0,CAKE+.05),fstop=11,hits=((HIT,.35),))
@F.shot(4*BT,'field',spp=6)
def wake(S,t):
    """close on the motors waking up while it keeps falling"""
    common(S,t,bear=False); T=-.45+t*.85; p,q,r,a=D50(T); p=p+V((0,0,18)); dpose(S,p,q,r,a); u=t/2; e=p+q@V((.30-.04*u,-.17,.10)); view(e,p+q@V((.015,.0,.004)),46,t,.4,focus=p+q@V((.08,-.05,.01)),fstop=9)
@F.shot(3*BT,'field')
def brake(S,t):
    """full power to stopped, beside the mast"""
    common(S,t); T=1.12+t; p,q,r,a=DB(T); dpose(S,p,q,r,a); S.b.pose(BP,FACE,look=p,lean=-10); u=t/1.5; view(p+V((.02-.10*u,-1.02,.34)),p+V((.12,.40,-.02)),58,t,.35,focus=p,fstop=16)
@F.shot(2*BT,'field')
def loop(S,t):
    """the creamed bear reaches for the switch again"""
    common(S,t,True); wreck(S,t+5); tx(S,BP,-84,sw=ease(t,.56,.68),look=(.12,-1.3,.72),lean=4,nod=6*math.exp(-((t-.62)/.10)**2),blink=float(.2<t<.3)); view((.10,-.92,1.00),(-.07,.20,.61),46,t,.25,focus=(BP.x,.30,.60),fstop=9)
OPEN=[x.name for x in F.shots[:5]]; SHARED=[x.name for x in F.shots[5:]]
W_=os.path.join(os.path.dirname(os.path.abspath(__file__)),'restartwords.py')
if os.path.exists(W_): exec(open(W_).read())
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in('sound','finish'): sys.path.insert(0,os.environ.get('SOUND_KIT','/mnt/project-files/shorts/sound_kit')); import kit,restart_song; kit.attach(F,restart_song)
    F.main()
