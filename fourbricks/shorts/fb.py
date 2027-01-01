"""Same drone, same brick, four spots. 22.7 s, five openings. The flights come out of ArduCopter 4.7.3's simulator (flight/). Things: stage.py, the bear: bk.py
The film holds every opening (oA..oE) and the shared part. python fb.py still/sheet/make, then versions.py joins five films."""
import os,sys,math,cv2
from r21.film import *; from r21 import post,world
import stage as st
from stage import V,Quaternion,Matrix,D,TOP,FL_,Flight,spun,MOT,PZ,CW
F=Film('fb',exposure=-.1,spp=8); BT=1/3; BAR=4*BT    # 180 beats a minute: one beat is ten frames
SP=['under','top','rope','arm']; FLY=[Flight(f,i) for i,f in enumerate(('under0','top0','rope0','arm2'))]
VIEW=[None]
def view(e,a,fov,t=0.,held=.12,**k): VIEW[0]=(V(e),V(a),fov,t,held); cam(e,a,fov,t=t,held=held,**k)
REST=44.0
HOSTP=(V((1.55,2.05,0)),-14.)                        # where the host stands: right of the runway, out of the way of number 4
@F.scene('show')
def show_(S):
    st.stage(); S.d=[st.Drone(i,s) for i,s in enumerate(SP)]; S.d[2].zf=TOP[2].z; S.h=st.Host(3.6); S.g=st.Goat(1.0); S.fx=[]
    S.drop=obj_('dropbrick',st.Drone.M['k']); S.drop.rotation_mode='QUATERNION'
    world.haze(34,6.,.72,skip=('bulbw','spotw','phone','numw'),color=(.030,.016,.055))
def obj_(n,d): return st.obj(n,d)
def fly(S,i,T,a=None):
    """drone i as it was at second T of its flight"""
    d=S.d[i]; f=FLY[i]; p,q=f(T); r=f.m(f.rps,T); d.hide(True); [show(o,False) for o in d.stub]; on=r.max()>20
    d.pose(p,q,a if a is not None else (spun(T) if on else None))
    if i==2:
        b=f.brick(T); w=(p-b); qb=V((0,0,1)).rotation_difference(w.normalized()) if f.m(f.T[:,None],T)[0]>1 or w.length>.95 else Quaternion(); d.rope(p,q,b,qb)
    if i==3:
        k=f.brk[min(np.searchsorted(f.t,T),len(f.t)-1)]
        for j in range(4): off=k[j]>.5; show(d.spin[j],not off); show(d.stub[j],off); show(d.disc[j],not off and r[j]>20); d.stub[j].rotation_euler=(0,0,spun(T)[j] if r[j]>20 else 1.+j); blades(S,d,j,T)
    return p,q
TB=None
def blades(S,d,j,T):
    """the two halves that fly off when a propeller hits the floor"""
    f=FLY[3]; i=int(np.argmax(f.brk[:,j]>.5)); t0=f.t[i]; u=T-t0
    for h,o in enumerate(d.bl[j]):
        show(o,u>0)
        if u<=0: continue
        r=np.random.default_rng(10*j+h); p0,q0=f(t0-.01); c=p0+q0@(MOT[j]+V((0,0,PZ))); a=math.pi*h+j; v=V((1.9*math.cos(a)+r.normal(0,.5),1.9*math.sin(a)+r.normal(0,.5),2.3+r.uniform(0,1.2))); g=9.81; zf=.008; ti=(v.z+math.sqrt(max(0,v.z**2+2*g*max(.0,c.z-zf))))/g
        if u<ti: p=c+v*u+V((0,0,-.5*g*u*u)); ang=u*14
        else: w=min(u-ti,.5); p=c+v*ti+V((v.x,v.y,0))*.45*(w-w*w)*1.; p.z=zf; ang=ti*14+3*w
        ax=V((r.normal(),r.normal(),1.6)).normalized(); k=ease(u,ti-.05,ti+.06); o.location=p; o.rotation_quaternion=Quaternion(ax,ang).slerp(Quaternion((0,0,1),ang),k)
def rest(S,*I):
    for i in I: fly(S,i,REST)
def host(S,t,pos=None,yaw=None,mic=True,**k):
    p,y=HOSTP; p=V(pos) if pos is not None else p; y=yaw if yaw is not None else y; c=Matrix.Rotation(y*D,3,'Z'); b=.03*abs(math.sin(math.pi*t/BT/2)); H=k.pop('hands',None) or [p+c@V((.27,-.10,.62+b)),None]; k.setdefault('bob',b*.3)
    show(S.h.root,True); S.h.pose(p,y,hands=H,**k); S.h.hold(mic,c@V((.25,.25,1)))
GOATP=(V((-2.92,-.58,FL_[1].z)),2.)
def common(S,t,skip=()):
    S.g.pose(GOATP[0],GOATP[1],t); show(S.drop,False)
HW=dict(pos=(1.75,-.62,0),yaw=4,look=V((6.,0,1.9)))
def widecam(u): return (6.3-.45*u,.04,2.55),(-1.4,0,2.06),38
def wide(t,u): view(*widecam(u),t,.10,focus=(-.6,0,1.7),fstop=11)
# ---------------------------------------------------------------- five openings, two bars each
@F.shot(2*BAR,'show')
def oA(S,t): common(S,t); rest(S,0,1,2,3); host(S,t,**HW); wide(t,t/2.67)
@F.shot(2*BAR,'show')
def oB(S,t):
    common(S,t); rest(S,0,1,2); S.d[3].hide(False); [show(x,False) for b in S.d[3].bl for x in b]; host(S,t); show(S.drop,True); z0=TOP[3].z+.0325; h=.95; t1=1/3
    if t<t1: q=max(t,0)/t1; z=h*(1-q**1.35); a=(1-q)*38
    else:
        u=t-t1; v=1.15; T=2*v/9.81; z=max(0,v*u-4.9*u*u) if u<T else 0; a=5*math.sin(math.pi*cl(u/T))
    S.drop.location=(TOP[3].x+.15,TOP[3].y-.05,z0+z); S.drop.rotation_quaternion=Quaternion((0,0,1),(62-8*ease(t,t1,t1+.3))*D)@Quaternion((0,1,0),a*D); u=ease(t,.75,2.67)
    view((1.75+1.5*u,.20-.3*u,1.42+.30*u),(0.,.60-.30*u,1.34+.14*u),42+2*u,t,.16,focus=TOP[3]+V((.1,0,.05)),fstop=5.6+3*u,hits=((t1,.10),))
@F.shot(2*BAR,'show')
def oC(S,t):
    common(S,t); rest(S,0,1,2,3); p=V((3.4,.10,0)); k=ease(t,.0,.25); host(S,t,pos=p,yaw=2,hands=[p+V((.26,-.14,.60)),p+V((.30+.22*k,.20,.62+.10*k+.02*math.sin(t*9.4)))],look=V((6.,.0,1.2)),lean=6,nod=3*math.sin(2*math.pi*t/BT/2),blink=float(1.55<t<1.65)); u=t/2.67; view((5.85-.25*u,-.10+.1*u,1.20),(3.0,.02,1.16),46,t,.18,focus=p+V((.2,0,.9)),fstop=5.6)
@F.shot(2*BAR,'show')
def oD(S,t):
    T=46.18+.16*ease(t,0,2.67); common(S,t); rest(S,0,1,2); p,q=fly(S,3,T,a=spun(T)); host(S,0); u=t/2.67; a=lerp(-30,-2,u)*D; r=1.8; view(p+V((r*math.cos(a),r*math.sin(a),.34)),p+V((0,0,.34)),43,t,.10,focus=p,fstop=7)
@F.shot(2*BAR,'show')
def oE(S,t):
    T=59.35+t*.80; common(S,t); rest(S,0,1,3); p,q=fly(S,2,T); host(S,t); ropecam(S,t,T)
# ---------------------------------------------------------------- the part they share
def upcam(S,i,T,t,p,s=1):
    b=TOP[i]; view(b+V((2.55,s*.62,.34)),b.lerp(p,.60)+V((0,0,.20)),42,t,.2,focus=p,fstop=7)
def dashcam(S,i,T,t,s=1,x0=13.5,fov=46):
    p=FLY[i](T)[0]; b=TOP[i]; k=ease(T,59.4,60.8); view(b+V((x0,s*.45,2.0)),p.lerp(b+V((6,0,2.3)),.25*(1-k))+V((0,0,.24*(1-k)+.24)),fov,t,.3,focus=p,fstop=7)
def up(S,i,t,T0,s): T=T0+t; common(S,t); rest(S,*[j for j in range(4) if j!=i]); p,q=fly(S,i,T); host(S,t); upcam(S,i,T,t,p,s)
def dash(S,i,t,T0,s): T=T0+t; common(S,t); rest(S,*[j for j in range(4) if j!=i]); p,q=fly(S,i,T); host(S,t); dashcam(S,i,T,t,s)
U_=3*BT; D_=5*BT
@F.shot(U_,'show')
def oneU(S,t): up(S,0,t,46.35,1)
@F.shot(D_,'show')
def oneD(S,t): dash(S,0,t,59.75,1)
@F.shot(U_,'show')
def twoU(S,t): up(S,1,t,46.42,-1)
@F.shot(D_,'show')
def twoD(S,t): dash(S,1,t,59.80,-1)
@F.shot(2*BAR,'show')
def switch(S,t):
    common(S,t); rest(S,0,1,2,3); p=V((1.25,-.28,0)); k=.5+.5*math.sin(2*math.pi*t/(4*BT)); u=t/2.67
    host(S,t,pos=p,yaw=0,hands=[p+V((.16,-.30-.06*(1-k),.58+.24*(1-k))),p+V((.16,.30+.06*k,.58+.24*k))],mic=False,look=V((5.,0,1.35)),tilt=9*math.sin(2*math.pi*t/(4*BT)),blink=float(1.2<t<1.3)); view((5.1-.35*u,-.04,1.72),(-.3,-.04,1.34),42,t,.12,focus=(.3,0,1.3),fstop=9)
def ropecam(S,t,T): p=FLY[2](T)[0]; b=TOP[2]; k=ease(T,59.4,60.8); c=p.lerp(FLY[2].brick(T),.45); view(b+V((13.45,.28,1.55)),c.lerp(b+V((7,0,2.0)),.25*(1-k))+V((0,0,.16)),50,t,.3,focus=c,fstop=8)
@F.shot(BAR,'show')
def threeU(S,t): common(S,t); rest(S,0,1,3); host(S,t); T=46.05+t; p,q=fly(S,2,T); b=TOP[2]; view(b+V((2.7,-.55,.75)),b.lerp(p,.5)+V((0,0,.25)),50,t,.2,focus=p,fstop=7)
@F.shot(2*BAR,'show')
def threeD(S,t): common(S,t); rest(S,0,1,3); host(S,t); T=59.20+t*.92; p,q=fly(S,2,T); ropecam(S,t,T)
def topcam(t,T): p=FLY[3](T)[0]; return p+V((.20,.02,1.80)),p+V((-.13,0,0)),46,t,.10
HB=(V((-.42,-.95,0)),2.)                           # by the crash: a step back, paws up
def scared(S,t,look,k):
    p,y=HB; c=Matrix.Rotation(y*D,3,'Z'); j=.006*math.sin(t*19)*k; H=[p+c@V((lerp(.24,.20,k),-lerp(.14,.245,k)+j,lerp(.55,.84,k))),p+c@V((lerp(.24,.20,k),lerp(.14,.245,k)+j,lerp(.55,.84,k)))]; host(S,0.,pos=p,yaw=y,hands=H,mic=False,look=look,lean=lerp(4,-7,k),cheeks=.4*k)
@F.shot(U_,'show')
def fourU(S,t): common(S,t); rest(S,0,1,2); T=45.02+t*.58; p,q=fly(S,3,T); scared(S,t,p,0); b=TOP[3]; view(b+V((1.95,-.80-.1*t,.36)),b+V((0,-.02,.24)),38,t,.15,focus=p,fstop=6)
@F.shot(D_,'show')
def fourT(S,t): common(S,t); rest(S,0,1,2); T=45.60+t*.24; p,q=fly(S,3,T); scared(S,t,p,0); view(*topcam(t,T),focus=p,fstop=9)
def dropT(t): return 45.98+.55*t if t<1.3 else 46.695+(t-1.3)*.80
WR=V((.91,-1.87,.10))
@F.shot(11*BT,'show')
def drop(S,t):
    T=dropT(t); common(S,t); rest(S,0,1,2); p,q=fly(S,3,T); z=ease(t,2.3,3.6); scared(S,t,p,ease(t,.35,.8)); b=TOP[3]; k=ease(t,.5,2.3); view(V((4.7,-.55,1.30)).lerp(V((4.1,-1.30,1.10)),z),V((0,.35,1.15)).lerp(WR+V((-.3,.34,.40)),k),lerp(44,39,z),t,.3,focus=p,fstop=8,hits=((1.43,.06),(2.15,.10)))
@F.shot(5*BT,'show')
def loop(S,t):
    common(S,t); rest(S,0,1,2,3); w=5*BT; u=ease(t,-.5,w); host(S,t-w,**HW); e,a,f=widecam(0); view(V((4.3,-.55,1.5)).lerp(V(e),u),V((-.5,-.4,1.3)).lerp(V(a),u),lerp(44,f,u),t-w,.10,focus=(-.6,0,1.7),fstop=11)
OPEN=[x.name for x in F.shots[:5]]; SHARED=[x.name for x in F.shots[5:]]
f_=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fbwords.py')
if os.path.exists(f_): exec(open(f_).read())
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in('sound','finish'): sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound'))); import kit,fb_song; kit.attach(F,fb_song)
    F.main()
