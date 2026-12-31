"""What if a drone propeller is upside down? 21.3 s, five openings. All flights come out of ArduCopter 4.7.3's simulator (flight/). Things: fk.py
The film holds every opening (oA..oE) and the shared part. python flip.py still/sheet/make, then versions.py joins five films."""
import os,sys,math,cv2
from r21.film import *; from r21 import post,world
import gk,fk
from fk import V,Quaternion,Matrix,D,cl,ease,lerp,show,Flight,spun,MOT,PZ,FOOT
F=Film('flip',exposure=-.45,spp=8); BT=16/30          # one beat of the song, 112.5 a minute
UP=Flight('low',45.42,48.2,-118); HOV=Flight('low',52.4,55.4,0); RGT=Flight('low',55.53,59.6,-140); FST=Flight('h_u3',67.5,73,90); LFT=Flight('show',63.9,69,-100); FL2=Flight('show',63.9,69,-62)
VIEW=[None]
def dpose(S,p,q,a,disc=True): S.d.pose(p,q,a); [show(o,disc) for o in S.d.disc]
def view(e,a,fov,t=0.,held=.12,**k): VIEW[0]=(V(e),V(a),fov,t,held); cam(e,a,fov,t=t,held=held,**k)
@F.scene('court')
def court(S):
    fk.court(); S.d=fk.drone(); S.b=gk.Bear(headset=True); S.x=fk.radio(); S.ball=fk.ball(); world.haze(900)
def ballat(S,p,roll=0.): S.ball.location=(p[0],p[1],p[2] if len(p)>2 else .12); S.ball.rotation_quaternion=Quaternion((.3,1,.2),.8+roll)
def hop(S,pos,bob):
    """a bounce higher than the legs can stretch lifts the feet too, so the body never leaves them"""
    b=min(bob,.010); return V(pos)+V((0,0,(bob-b)*S.b.k)),b
def pilot(S,pos,yaw,look=None,stick=0.,thr=0.,fwd=0.,out=.165,h=.285,face=.75,**k):
    """the bear with the transmitter in its paws"""
    show(S.x.root,True); c,s=math.cos(yaw*D),math.sin(yaw*D); f=V((c,s,0)); r=V((s,-c,0)); P=V(pos)+f*out+V((0,0,h)); n=(-f*face+V((0,0,1))).normalized(); fk.setradio(S.x,P,n,stick,thr,fwd,up=f); H=[P-r*.088*q-f*.012-V((0,0,.004)) for q in (-1,1)]
    show(S.b.head,True); pos,k['bob']=hop(S,pos,k.get('bob',0.)); S.b.pose(pos,yaw,look=look,hands=H,palm=(-r,r),**k); return P
def bearonly(S,pos,yaw,bob=0.,**k): show(S.x.root,False); show(S.b.head,True); p,b=hop(S,pos,bob); S.b.pose(p,yaw,bob=b,**k)
BP=(-.40,.78,0)
# ---------------------------------------------------------------- five openings, four beats each
G0=V((0,0,FOOT+.001)); Q0=Quaternion((0,0,1),-28*D)
def fix(S,t,z,turn,grip,sp=0.,look=None,lean=12):
    """the drone on the court, the bear behind it with the yellow propeller in one paw. z: how high it's held, turn: 0 is upside down"""
    dpose(S,G0,Q0,[.5,1.2,.9,2.0],False); m=S.d.spin[2]; m.location=MOT[2]+V((0,0,z)); m.rotation_euler=(turn*D,0,m.rotation_euler[2]) if z>0 else m.rotation_euler
    gp=V((0,.016,lerp(.030,.012,cl(z/.05,0,1)))); W=G0+Q0@(MOT[2]+V((0,0,PZ+z))); g=W+gp; A=G0+Q0@V((-.02,.0,.028))+V((-.10,.09,.05)); show(S.x.root,False); show(S.b.root,True)
    S.b.pose((.02,.285,0),-90,lean=lean,bob=-.085,look=look or W,hands=((A.lerp(V((-.24,.20,.25)),1-grip)),W.lerp(W,1)+gp if grip>=1 else g.lerp(V((.26,.17,.27)),1-grip)),palm=(None,(0,0,-1)),tilt=4*math.sin(t*4)); return W
FIXC=(V((.21,-.74,.47)),V((.030,.10,.215)),46)
@F.shot(4*BT,'court')
def oA(S,t):
    show(S.ball,True); ballat(S,(.55,1.35)); u=ease(t,.0,.62); z=lerp(.075,0,ease(t,.55,.88)); g=1-ease(t,.98,1.30); s=ease(t,1.12,1.9); W=fix(S,t,z,180*(1-u),g,sp=0,look=V((.08,-.16,.09)).lerp(V((.1,-.5,.40)),ease(t,.92,1.30)))
    if t>=1.12: dpose(S,G0,Q0,[c*(60*math.pi)*.5*max(0,t-1.12)**2/.5+x for c,x in zip(fk.CW,(.5,1.2,.9,2.0))],t>1.62)
    e,a,f=FIXC; view(e.lerp(e*1.18,ease(t,.9,2.1)),a,f,t,.2,focus=W,fstop=6.3)
B0=1.02; BR=.35
@F.shot(4*BT,'court')
def oB(S,t):
    show(S.ball,True); ballat(S,(-1.2,2.0)); p,q,r=FL2(64.03+B0+BR*t); p=p+V((.26,.05,0)); dpose(S,p,q,spun(t)); k=ease(t,.55,1.3); show(S.b.root,True); bearonly(S,(-.10-.34*k,.62+.22*k,0),-80,lean=lerp(-12,-20,k),look=p,hands=(V((-.30,.50,.50))+V((-.34*k,.22*k,.05)),V((.13,.45,.52))+V((-.34*k,.22*k,.05))),bob=.03*abs(math.sin(t*9))*k); z=ease(t,.2,2.0); view((.34,-1.15,.34),(.0,.12,lerp(1.22,.62,z)),62,t,.3,focus=p,fstop=11)
@F.shot(4*BT,'court')
def oC(S,t):
    show(S.ball,True); ballat(S,(1.3,4.6)); T=68.3+t; p,q,r=FST(T); p.y+=-13.4-(FST(68.3)[0].y); dpose(S,p,q,spun(t)); d=ease(t,1.10,1.42)*(1-ease(t,1.75,2.1)); pilot(S,(-.32,.6,0),-90,look=p if p.y<.4 else None,fwd=1,lean=20*d,nod=22*d); u=t/2.13; view(p+V((.26-.32*u,-.74,.44)),p+V((-.02,.35,-.16)),52,t,.35,focus=p,fstop=11)
@F.shot(4*BT,'court')
def oD(S,t):
    show(S.ball,True); ballat(S,(.7,1.2)); P=V((0,-.02+.012*math.sin(t*3),.33+.014*math.sin(t*4.3))); q=Quaternion((0,0,1),(-90+8*math.sin(t*2.1))*D)@Quaternion((1,0,0),.05*math.sin(t*3.7)); v=max(0,t-.25); dpose(S,P,q,[c*60*math.pi*min(v*v*.6,v)+x for c,x in zip(fk.CW,(.5,1.2,.9,2.0))],t>1.1); H=[P+V((s*.050,.035,-.030)) for s in (-1,1)]
    bearonly(S,(0,.30,0),-90,lean=6,look=V((.1,-1.,.55)).lerp(P,.0),hands=H,palm=((1,0,.2),(-1,0,.2)),tilt=8*math.sin(t*2.4),blink=float(1.1<t<1.2)); view((.14,-.98,.60),(0,.05,.42),43,t,.3,focus=P,fstop=7)
@F.shot(4*BT,'court')
def oE(S,t):
    show(S.ball,True); ballat(S,(.42,.75)); q=Quaternion((0,0,1),-14*D); dpose(S,G0,q,[.5,1.2,.9,2.0],False); show(S.x.root,False); show(S.b.root,False); e=V((.10,-.50,.225)).lerp(V((.088,-.455,.21)),ease(t,0,2.3)); view(e,V((.030,0,.070)).lerp(V((.038,0,.070)),ease(t,0,2.3)),46,t,.1,focus=(0,-.03,.05),fstop=9)
# ---------------------------------------------------------------- the part they share
@F.shot(4*BT,'court')
def takeoff(S,t):
    show(S.b.root,True); show(S.ball,True); ballat(S,(-1.45,2.1)); p,q,r=UP(45.42+t); dpose(S,p+V((.06,.0,0)),q,spun(t)); k=math.exp(-((t-.55)/.22)**2); pilot(S,BP,-68,look=p,lean=-9*k,thr=.5,bob=-.004*k); u=ease(t,.55,2.1); view((.34,lerp(-1.42,-1.80,u),.46),(-.02,.10,lerp(.36,1.10,u)),lerp(42,60,u),t,.4,focus=(0,0,.5),fstop=11)
def closeup(T):
    """the two front propellers in the air: where the drone is, the yellow one, the other one, and where its nose points"""
    p,q,r=HOV(T); q=Quaternion((0,0,1),-150*D)@q; o=V((0,0,p.z)); return o,q,o+q@(MOT[2]+V((0,0,PZ))),o+q@(MOT[0]+V((0,0,PZ))),q@V((1,0,0))
def samecam(t): o,q,Y,R,n=closeup(52.5+t); u=t/2.13; return Y,(Y+V((.12-.05*u,-.27,.080+.015*u)),Y+V((-.022,.0,.028)),44,t,.12)
def halfcam(t): o,q,Y,R,n=closeup(53.0+t); u=t/2.13; c=(Y+R)/2; return Y,R,(c+n*(.50-.03*u)+V((.03*u,0,.17)),c+V((0,0,.052)),44,t,.12)
def solo(S,T,t): o,q,Y,R,n=closeup(T); dpose(S,o,q,spun(t)); show(S.x.root,False); show(S.b.root,False); show(S.ball,False)
@F.shot(4*BT,'court')
def same(S,t): solo(S,52.5+t,t); Y,c=samecam(t); view(*c,focus=Y,fstop=5.6)
@F.shot(4*BT,'court')
def half(S,t): solo(S,53.+t,t); Y,R,c=halfcam(t); view(*c,focus=(Y+R)/2,fstop=9)
@F.shot(4*BT,'court')
def fast(S,t):
    show(S.ball,False); show(S.b.root,False); show(S.x.root,False); p,q,r=FST(69.+t); y=p.y-FST(69.)[0].y-10.5; p=V((p.x,y,p.z)); dpose(S,p,q,spun(t)); u=t/2.13; view((p.x-.95+.10*u,y+lerp(.42,-.10,u),p.z+.10),(p.x+.2,y+.03,p.z-.02),44,t,.35,focus=p,fstop=11)
@F.shot(4*BT,'court')
def right(S,t):
    show(S.ball,True); show(S.b.root,True); ballat(S,(1.15,2.3)); p,q,r=RGT(55.9+t); dpose(S,p,q,spun(t)); pilot(S,(-.36,.80,0),-68,look=p,stick=1,tilt=9*ease(t,.1,.6)); view((.35,-1.45,1.42),V((-.05,.25,.90)).lerp(p,.45),50,t,.4,focus=p,fstop=11)
def topq(t): p,q,r=HOV(53.+min(t,2.7)); return V((0,0,1.33)),Quaternion((0,0,1),90*D)@q
TOPA=(V((.0,-.30,2.02)),V((0,.022,1.33)),44)
def abovecam(t): p,q=topq(t); e,a,f=TOPA; return [p+q@(m+V((0,0,PZ))) for m in MOT],(e.lerp(e+V((0,0,-.05)),t/1.6),a,f,t,.10)
def maxedcam(t): p,q=topq(t+1.6); Y=p+q@(MOT[2]+V((0,0,PZ))); u=ease(t,0,.35); e,a,f=TOPA; e=e+V((0,0,-.05)); return Y,(e.lerp(Y+V((.0,-.17,.37)),u),a.lerp(Y+V((.0,.0,.0)),u),f,t,.10)
@F.shot(3*BT,'court')
def above(S,t): p,q=topq(t); solo(S,53.,t); dpose(S,p,q,spun(t)); view(*abovecam(t)[1],focus=p,fstop=9)
@F.shot(3*BT,'court')
def maxed(S,t): p,q=topq(t+1.6); solo(S,53.,t); dpose(S,p,q,spun(t)); view(*maxedcam(t)[1],focus=p,fstop=9)
@F.shot(2*BT,'court')
def stick(S,t):
    show(S.ball,False); show(S.b.root,True); p,q,r=LFT(63.6+.35*t); k=ease(t,.34,.50); p=p+V((0,.35,-1.55)); dpose(S,p,q,spun(t)); P=pilot(S,(.0,-.42,0),90,stick=-1.35*k,lean=2,face=.45); show(S.b.head,False); view(P+V((.0,-.10,.36)),P+V((.0,.035,.0)),52,t,.15,focus=P+V((0,0,.02)),fstop=5.6)
D0=64.03+.16
@F.shot(6*BT,'court')
def drop(S,t):
    show(S.b.root,True); show(S.ball,True); ballat(S,(1.05,2.2)); p,q,r=LFT(D0+t); hit=65.93-D0; w=max(0,t-hit); dpose(S,p,q,spun(t)); k=ease(t,.75,1.35); j=ease(t,2.35,2.75); pos=V((-.30,.60,0)).lerp(V((-.52,.88,0)),k)
    pilot(S,pos,lerp(-62,-52,k),look=p,stick=-1,lean=-13*k*(1-j)+11*j,tilt=6*j,bob=.035*max(0,math.sin(math.pi*cl((t-.75)/.5))));  z=ease(t,.55,1.95); view((.36,lerp(-2.2,-1.30,z),lerp(.60,.44,z)),(-.16,.10,lerp(1.38,.29,z)),lerp(58,46,z),t,.45,focus=(0,0,1.),fstop=11,hits=((hit,.22),))
@F.shot(2*BT,'court')
def loop(S,t):
    show(S.ball,True); ballat(S,(.55,1.35)); u=ease(t,.28,.98); W=fix(S,t,.075*u,180*ease(t,.62,1.10)*.999,ease(t,.0,.30),look=V((.08,-.16,.09))); e,a,f=FIXC; view(e*1.0,a,f,t-2*BT,.2,focus=W,fstop=6.3)
OPEN=[x.name for x in F.shots[:5]]; SHARED=[x.name for x in F.shots[5:]]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'flipwords.py')).read())
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in('sound','finish'): sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound'))); import kit,flip_song; kit.attach(F,flip_song)
    F.main()
