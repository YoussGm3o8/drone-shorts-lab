"""A drone with 0 to 100% soft arms. 18.7 s, five openings. The flights come out of ArduCopter 4.7.3's simulator (flight/). Things: fair.py, the bear: bk.py
The film holds every opening (oA..oE) and the shared part. python soft.py still/sheet/make, then versions.py joins five films."""
import os,sys,math,cv2
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from r21.film import *; from r21 import post,world
import bk,fair as fr
from fair import V,Quaternion,Matrix,D,cl,ease,lerp,show,Flight,Drone
F=Film('soft',exposure=-.3,spp=4); F.spp=int(os.environ.get('SPP','5')); BT=14/30          # one beat of the song, 128.6 a minute
FL=[Flight(x) for x in ('t0','t33','t67','t100')]; VIEW=[None]; KB=2.5
def view(e,a,fov,t=0.,held=.12,**k): VIEW[0]=(V(e),V(a),fov,t,held); cam(e,a,fov,t=t,held=held,**k)
@F.scene('fair')
def fair(S):
    S.wh=fr.place(); S.tm=fr.TubeMan((6.6,1.72,0),H=2.7); S.d=[Drone(f'd{k}',k) for k in range(4)]; S.b=bk.Bear(KB); S.b.root.rotation_mode='XYZ'; world.haze(420,12.,.8)
def only(S,*K,bear=False):
    if not NOW.main and False: return
    for k,d in enumerate(S.d): show(d.root,k in K)
    show(S.b.root,bear)
def back(S,t): S.tm.pose(t); S.wh.rotation_euler=(.10*t,0,0)
def fly(S,k,T,t,spin=1.,lift=True,off=(0,0,0)):
    p,q,J=FL[k](T); up=(q@V((0,0,1))).z; p=p+V(off)
    if k==3 and up<.3: p.z=max(p.z,.030+.045*ease(-up,-.3,.7))        # on its back it rests on the propeller nuts
    S.d[k].pose(p,q,J,t,spin); return p
# ---------------------------------------------------------------- the one camera all rounds share
def main(t,z=.5,x=0.,y=0.,fov=21,e=(-6.3,-.55,.95),**k):
    """looks along +x. z: how high the picture is centred"""
    E=V(e)+V((0,0,.35*(z-.5))); view(E,(x,y,z),fov,t,.10,**k)
def start(S,t,k=0): only(S,k); back(S,t)
T0A=.42
def acam(t): u=ease(t,0,1.9); return dict(z=.40+.10*u,e=(-5.6,-.5,.62),fov=17.5)
@F.shot(4*BT,'fair')
def oA(S,t): start(S,t); T=T0A+t*1.0; p=fly(S,0,T,t); main(t,**acam(t),focus=(0,0,.3),fstop=1.6)
@F.shot(4*BT,'fair')
def oB(S,t):
    start(S,t,3); T=4.50+t; p=fly(S,3,T,t); m=FL[3].of(FL[3].p,T,.25); view((-5.2,-2.1,.50),V((m[0],m[1],.50+.55*(m[2]-.3))),25,t,.25,focus=p,fstop=4)
def hang(a,w=0.,n=5): 
    """joint angles of four arms hanging by a radians at the tip"""
    J=np.zeros(60)
    for i in range(4):
        for j in range(5): J[i*15+j*3]=-a/5*(1.25-.1*j)+w*math.sin(i)*.1
    return J
@F.shot(4*BT,'fair')
def oC(S,t):
    only(S,3,bear=True); back(S,t); d=S.d[3]; b=.55+.55*math.sin(2*math.pi*t/(2*BT)-.9); J=hang(.12); 
    for j in range(5): J[15+j*3]=b/5*1.5*(1.2-.1*j)                # the back left arm, in its paws
    p=V((-.1,0,fr.FOOT)); q=Quaternion((0,0,1),20*D); d.pose(p,q,J,t,0.); P,e,M=d.F[1]; c=d.W(P[-2]); u=q@(M@V((1,0,0))); up=q@(M@V((0,0,1))); sd=u.cross(up)
    S.b.pose((c.x+.12,c.y+.42,0),-106,lean=18,look=c+V((0,0,.02)),hands=(c-up*.045-sd*.02,c-u*.10+up*.03),palm=(up,-up),nod=4); u_=t/1.87; view((-2.15+.1*u_,-.70,.66),(c.x+.08,c.y+.02,.33),41,t,.16,focus=c,fstop=5)
OD=[(2.5,.56,0),(2.5,-.60,0),(-.35,.50,0),(-.35,-.50,0)]; ODE=(-7.2,0,3.0)
@F.shot(4*BT,'fair')
def oD(S,t):
    only(S,0,1,2,3); back(S,t); T=.95+t*.85
    for k in range(4): fly(S,k,T,t,off=OD[k])
    view(ODE,(.6,0,.72+.40*ease(t,.4,1.9)),25,t,.12,focus=(.4,0,.4),fstop=8)
@F.shot(4*BT,'fair')
def oE(S,t):
    start(S,t,3); d=S.d[3]; w=sum(.62*math.exp(-1.6*(t-h))*math.sin(2*math.pi*3.*(t-h)) for h in (-.10,2*BT-.02) if t>h); J=hang(.42+w*.55); q=Quaternion((0,0,1),-8*D); d.pose(V((0,0,fr.FOOT)),q,J,t,0.); c=d.W((-.14,.085,.045)); u=t/1.87; view((-1.45+.10*u,-.12,.36),c,35,t,.16,focus=c,fstop=4.5)
# ---------------------------------------------------------------- the part they share
@F.shot(4*BT,'fair')
def r0(S,t): start(S,t); T=2.15+t; p=fly(S,0,T,t); main(t,z=p.z+.17,focus=p,fstop=1.6)
@F.shot(6*BT,'fair')
def r33(S,t): start(S,t,1); T=t33(t); p=fly(S,1,T,t); m=FL[1].of(FL[1].p,T,.2); main(t,z=.47+1.*max(0,m[2]-.30),focus=p,fstop=1.6)
def t33(t): return 1.45+min(t,3*BT)+.25*max(0,t-3*BT)
def t67(t): return 2.95+min(t,3*BT)+.25*max(0,t-3*BT)
@F.shot(6*BT,'fair')
def r67(S,t):
    start(S,t,2); T=t67(t); p=fly(S,2,T,t); m=FL[2].of(FL[2].p,T,.25); k=ease(t,3*BT-.1,3*BT+.35); E=V((-6.3,-.55,1.45)).lerp(V((-5.2,-.7,1.35)),k); view(E,(0,m[1]*.7,m[2]+.23),lerp(21.5,18,k),t,.10,focus=p,fstop=1.6)
@F.shot(4*BT,'fair')
def fold(S,t): start(S,t,3); T=.80+t*1.05; p=fly(S,3,T,t); main(t,z=.47,e=(-6.0,-.55,.80),fov=15.5,focus=p,fstop=1.6)
def whyT(t): return 2.32+t*.34
@F.shot(4*BT,'fair')
def why(S,t): start(S,t,3); p=fly(S,3,whyT(t),t); u=t/1.87; view((-2.75+.12*u,-.62,.62),(0,0,.34),26,t,.10,focus=(0,0,.3),fstop=5.6)
@F.shot(9*BT,'fair')
def drop(S,t):
    start(S,t,3); T=3.03+t; p=fly(S,3,T,t); m=V(FL[3].of(FL[3].p,T,.35)); g=ease(t,.2,3.6); view(V((-6.2,-.55,.85)).lerp(V((-7.5,-.30,1.15)),g),V((m.x,m.y*.9,.46+.45*(m.z-.14))),lerp(19,24,ease(t,0,1.))+3*ease(t,2.6,3.9),t,.16,focus=m,fstop=4,hits=((3.98,.10),))
@F.shot(3*BT,'fair')
def loop(S,t):
    """staged: the bear blows the limp arms up like balloons, 100 to 67 to 33 to 0"""
    n=min(3,int(t/(BT*.66))); k=3-n; only(S,k,bear=True); back(S,t-3*BT); d=S.d[k]; u=(t/(BT*.66))%1 if n<3 else 1.; a=[.05,.28,.55,.95][k]; a2=[.0,.0,.28,.55][k]; a=lerp(a,a2,ease(u,.1,.8)); w=.10*math.sin(t*38)*ease(u,0,.2)*(1-ease(u,.6,1.))*(k>0); p=V((0,0,fr.FOOT))
    d.pose(p,Quaternion(),hang(a+w) if k else None,t,0. if t<3*BT-.16 else 1.); P,e,M=d.F[0]; c=d.W(P[-1]); g=ease(t,3*BT*.66,3*BT-.01); mo=c+V((.10,-.07,.0))
    S.b.pose((.40,-.56,0),142,lean=13,look=c,hands=(c+V((.03,-.03,-.035)),c+V((-.03,.03,-.035))),cheeks=(1-ease(u,.25,.9))*(1-g),nod=3); A=acam(0.); main(t-3*BT,z=lerp(.44,A['z'],g),y=lerp(-.14,0,g),e=V((-5.0,-.75,.80)).lerp(V(A['e']),g),fov=lerp(21,A['fov'],g),focus=(0,0,.3),fstop=lerp(3.5,1.6,g))
OPEN=[x.name for x in F.shots[:5]]; SHARED=[x.name for x in F.shots[5:]]
f_=os.path.join(HERE,'softwords.py')
if os.path.exists(f_): exec(open(f_).read())
if __name__=='__main__': F.main()
