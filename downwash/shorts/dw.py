"""What if a drone flies over another drone? 20.0 s, five openings. Every flight comes out of ArduCopter 4.7.3's simulator, two drones in one world (flight/). Things: dk.py, the leaves: leafsim.py
The film holds every opening (oA..oE) and the shared part. python dw.py still/sheet/make, then versions.py joins five films."""
import os,sys,math,cv2,numpy as np
from r21.film import *; from r21 import post,world
import gk,dk
from dk import V,Quaternion,Matrix,D,cl,ease,lerp,show,Flight,spun,turning
F=Film('dw',exposure=-.15,spp=8); BT=.5          # one beat of the song, 120 a minute
F1,F2,F3,B4=[Flight(x) for x in ('f1','f2','f3','b4')]
VIEW=[None]
def view(e,a,fov,t=0.,held=.12,**k): VIEW[0]=(V(e),V(a),fov,t,held); cam(e,a,fov,t=t,held=held,**k)
def aim(e,p,fov,y,x=540.):
    """where to look from e so that the point p lands at height y (and side x) of the picture"""
    e,p=V(e),V(p); d=p-e; f=960/math.tan(math.radians(fov/2)); az=math.atan2(d.y,d.x)+math.atan((x-540)/f); el=math.atan2(d.z,math.hypot(d.x,d.y))+math.atan((y-960)/f); L=d.length; return e+V((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)))*L
@F.scene('park')
def park(S):
    dk.park(); S.lo=dk.small('lo','404','body35'); S.u1=dk.small('u1','200','body47'); S.u2=dk.mid('u2',.25,.127,'shy','301','disc1'); S.u3=dk.mid('u3',.447,.2665,'shg','503','disc2'); S.u4=dk.farm(); S.b=gk.Bear(headset=False); S.r=dk.rake(k=1.12); S.f=dk.Fall(); S.l=dk.Lens(); world.haze(900)
def put(C,p,q,a,on=True):
    show(C.root,on)
    if on: C.pose(p,q,a)
def fly(S,fl,T,t,top,rate=1.,eye=None,pile=True,tag=None,near=.35):
    """both drones of a log at log second T, and its leaves. top: which one is above"""
    S.l.at((0,0,0),(1,0,0),2,60); p,q=fl.at('lo',T); put(S.lo,p,q,spun(t)); P,Q=fl.at('up',T)
    for i,C in enumerate((S.u1,S.u2,S.u3,S.u4)): put(C,P,Q,turning(t) if i==3 else spun(t),i==top)
    S.f.at(tag or {id(F1):'f1',id(F2):'f2',id(F3):'f3',id(B4):'b4'}[id(fl)],T,rate,eye,near,pile,p); return p,P,q
def lens(S,u): e,a,fov,*_=VIEW[0]; S.l.at(e,a,u,fov)
clear=lambda S,t:lens(S,1.12+t/.26 if t<.24 else 2)          # the leaves that covered the lens blow away
def nobear(S): show(S.b.root,False); show(S.r,False)
BP=(-1.02,.10,0); BQ=(-.62,.74,0)
def bear(S,t,pos=BP,yaw=-14,sweep=0.,look=None,up=0.,**k):
    """the bear with its rake. sweep: -1..1 how far the rake is pushed out. up: 1 stands the rake upright next to it"""
    show(S.b.root,True); show(S.r,True); c,s=math.cos(yaw*D),math.sin(yaw*D); f=V((c,s,0)); l=V((-s,c,0)); P=V(pos); foot=P+f*(.50+.13*sweep)+V((0,0,.030+.05*max(0,-sweep*0)))-l*.02; top=P+f*(.02+.10*sweep)+V((0,0,.80))-l*.09; foot=foot.lerp(P+f*.20-l*.24+V((0,0,.02)),up); top=top.lerp(P+f*.17-l*.25+V((0,0,1.0)),up); dk.setrake(S.r,foot,top,l)
    z=(top-foot).normalized(); a,b=lerp(.40,.42,up),lerp(.62,.52,up); h=[foot+z*b*1.0,foot+z*a]; k.setdefault('lean',9+5*sweep); S.b.pose(pos,yaw,look=look,hands=h,**k)
# ---------------------------------------------------------------- five openings, four beats each
def stackcam(fl,T,t,e,fov,y,held=.25,x=540.,**k): p=V((0,0,fl.h0)); view(e,aim(e,p,fov,y,x),fov,t,held,**k)
@F.shot(4*BT,'park')
def oA(S,t):
    nobear(S); T=1.5+t; e=(.36,-.98+.05*t,2.70); p,P,q=fly(S,F1,T,t,0,eye=e); stackcam(F1,T,t,e,80,1190,focus=p,fstop=11); clear(S,t)
@F.shot(4*BT,'park')
def oB(S,t):
    T=6.12+t; p,P,q=B4.at('lo',T)[0],None,None; z=ease(t,0,1.9); e=(.40,-1.38,lerp(1.05,.62,z)); fly(S,B4,T,t,3,eye=e); bear(S,t,up=1,pos=BQ,yaw=-50,look=p,lean=-8+2*math.sin(t*9),blink=.0); view(e,aim(e,p.lerp(V((0,0,lerp(1.95,.75,z))),.5),66,900),66,t,.35,focus=p,fstop=9); clear(S,t)
@F.shot(4*BT,'park')
def oC(S,t):
    nobear(S); T=3.05+t; e=(.55,-1.55,1.55); p,P,q=fly(S,B4,T,t,3,eye=e); view(e,aim(e,V((0,0,3.05)),82,1010),82,t,.35,focus=p,fstop=16); clear(S,t)
@F.shot(4*BT,'park')
def oD(S,t):
    nobear(S); T=6.45+.5*t; e=(-.17,-1.05,2.76); p,P,q=fly(S,F1,T,t,0,.5,eye=e); stackcam(F1,T,t,e,80,1210,focus=p,fstop=11); clear(S,t)
@F.shot(4*BT,'park')
def oE(S,t):
    T=3.45+t; e=(.95,-2.35,.72); p,P,q=fly(S,B4,T,t,3,eye=e,tag='e'); k=ease(t,.95,1.35); sw=math.sin(t*2*math.pi/1.0); bear(S,t,sweep=sw*(1-k),look=V((0,0,.35)).lerp(V((.1,-.2,1.5)),k),lean=lerp(10+5*sw,-12,k),bob=.012*max(0,math.sin((t-1.1)*9))*k); view(e,(-.42,.05,.66),58,t,.3,focus=(-.6,0,.5),fstop=9); clear(S,t)
# ---------------------------------------------------------------- the part they share
@F.shot(4*BT,'park')
def same(S,t): nobear(S); T=3.95+t; e=(.36,-1.0+.03*t,2.70); p,P,q=fly(S,F1,T,t,0,eye=e); stackcam(F1,T,t,e,86,1090,focus=p,fstop=11)
@F.shot(3*BT,'park')
def top(S,t): nobear(S); T=4.6+t; P=F1.at('up',T)[0]; e=P+V((.36-.10*t,-.78,.10)); fly(S,F1,T,t,0,eye=e); view(e,aim(e,V((.03,0,4.56)),50,900),50,t,.2,focus=P,fstop=8)
@F.shot(5*BT,'park')
def why(S,t): nobear(S); T=4.25+t; u=t/2.5; e=(.62-.25*u,-1.62,3.62); p,P,q=fly(S,F1,T,t,0,eye=e,tag='w',near=.55); view(e,V((0,0,3.70)),72,t,.25,focus=(0,0,3.8),fstop=14)
@F.shot(4*BT,'park')
def six(S,t): nobear(S); T=3.55+t; e=(.36,-1.0+.03*t,2.68); p,P,q=fly(S,F2,T,t,1,eye=e); stackcam(F2,T,t,e,86,1080,focus=p,fstop=11)
@F.shot(4*BT,'park')
def big(S,t): nobear(S); T=1.75+t; e=(.42,-1.08,2.60); p,P,q=fly(S,F3,T,t,2,eye=e); stackcam(F3,T,t,e,88,1070,focus=p,fstop=14)
@F.shot(4*BT,'park')
def more(S,t): nobear(S); T=3.75+t; u=t/2.; e=(-.60+.3*u,-1.20,5.75); p,P,q=fly(S,F3,T,t,2,eye=e); view(e,(0,.05,4.32),68,t,.3,focus=P.lerp(p,.4),fstop=32)
@F.shot(4*BT,'park')
def farm(S,t):
    T=2.1+t; e=(.25,-2.25,.42); p,P,q=fly(S,B4,T,t,3,eye=e); k=ease(t,.10,.50); bear(S,t,up=k*.0,sweep=.5*math.sin(t*6)*(1-k),look=V((0,0,.3)).lerp(P.lerp(V((0,0,3)),.3),k),lean=lerp(12,-10,k),pos=BP); view(e,aim(e,V((-1.02,.1,.6)),84,1330,290),84,t,.25,focus=(-.9,.1,.6),fstop=16)
def sinkh(t): w=np.hanning(23)[1:-1]; return float(sum(k*B4.at('lo',4.1+t+u)[0].z for k,u in zip(w,np.linspace(-.55,.35,21)))/w.sum())      # the camera follows a little late
@F.shot(8*BT,'park')
def sink(S,t):
    T=4.1+t; p=B4.at('lo',T)[0]; z=ease(t,.55,2.9); e=V((.46,-2.10,.50)).lerp(V((.26,-1.16,.62)),z); fly(S,B4,T,t,3,eye=e); bear(S,t,up=ease(t,.6,1.2),pos=BQ,yaw=-50,look=p,lean=-9-3*math.sin(t*8),blink=.7*ease(t,1.4,1.8)*(1-ease(t,2.6,2.8)),tilt=5*math.sin(t*6),bob=.006*math.sin(t*13)**2); q0=V((.03,0,sinkh(t))); view(e,aim(e,q0,76,lerp(1040,1150,z)),76,t,.45,focus=p,fstop=14,hits=((.05,.10),)); lens(S,(t-3.46)/.46)
OPEN=[x.name for x in F.shots[:5]]; SHARED=[x.name for x in F.shots[5:]]
_w=os.path.join(os.path.dirname(os.path.abspath(__file__)),'dwwords.py')
if os.path.exists(_w): exec(open(_w).read())
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in('sound','finish'): sys.path.insert(0,os.environ.get('SOUND_KIT','/mnt/project-files/shorts/sound_kit')); import kit,dw_song; kit.attach(F,dw_song)
    F.main()
