"""Which drone flies longest, 1 to 5 batteries? Five openings, one common part. Every flight comes out of ArduCopter's simulator. Things: bk.py
VER=all draws everything once, VER=A .. E is one finished version"""
import os,sys,math
from r21.film import *; from r21 import post,world
import bk,gk
from bk import V,Quaternion,cl,ease,lerp,show,D
from scipy.interpolate import PchipInterpolator
VER=os.environ.get('VER','all'); ALL=VER=='all'
F=Film('battery' if ALL else 'battery_'+VER,exposure=.7,spp=8); F.spp=6      # 6 samples a frame, averaged over 9 frames: shake stays at .1, a third of what the eye sees
XY=[(-.47,.25),(-.24,-.37),(0,.25),(.24,-.37),(.47,.25)]; SZ=[.86,.70,.86,.70,.86]; HV=[.52,.37,.52,.37,.52]        # stools, seat heights, how high they float
L=[bk.Log(f'b{n}') for n in range(1,6)]; TE=[l.touch for l in L]           # seconds in the air: 1955 2856 3225 2891 1253
@F.scene('roof')
def roof(S):
    S.ev=bk.Evening(); bk.city(S.ev); S.dk=bk.Deck(S.ev,XY,SZ); S.d=[bk.Drone(n) for n in range(1,6)]; S.x=bk.Drone(4,'drx',num='5'); B=bk.Builder(); bk.battery(B); S.loose=B.build('loose',smooth=40); S.loose.rotation_mode='QUATERNION'
    S.b=bk.Sitter(); S.ch=bk.chair((0,1.62,0),-90); S.bl=bk.blanket(S.ch); S.ev.haze(700)
LEAD=[4.5,4.5,11.,14.,15.]       # seconds before the end where the real way down takes over
def path(*p): f=PchipInterpolator(*zip(*p)); a,b=p[0][0],p[-1][0]; return lambda t:float(f(min(max(t,a),b)))
def pos(i,T,t,k=None):
    """where drone i is, T seconds after take-off. t is film time, it floats in real time while the evening races past"""
    l=L[i]; k=HV[i]/1.5 if k is None else k
    if T>=l.touch: p,q,r,s=l.at(l.touch); h=0.
    else:
        p,q,r,s=l.at(T); w=ease(T,l.T-260,l.T-LEAD[i]) if T>60 else 1.
        if w<1: P,Q,r,_=l.at(24+(t*1.0+i*7)%38); p,q1,_,_=l.at(l.T-LEAD[i]); p=P*(1-w)+p*w; q=Quaternion(Q).slerp(Quaternion(q1),w)
        h=max(0.,p[2])
    return V((XY[i][0]+p[0]*.8,XY[i][1]+p[1]*.8,SZ[i]+gk.FOOT+h*k)),q,r,s
def put(S,T,t,land={},only=None,k=None,up={}):
    """all five at T seconds. land: film time when this one touches down in this shot. The propellers run out after that"""
    show(S.x.root,False); show(S.loose,False); TT=T
    for i,d in enumerate(S.d):
        T=TT[min(i,len(TT)-1)] if isinstance(TT,tuple) else TT
        on=only is None or i in only; d.show(on)
        if not on: continue
        p,q,r,s=pos(i,min(T,TE[i]-300) if i in up else T,t,k)
        if i in up: h=ease(t,up[i],up[i]+.26); p=V((XY[i][0],XY[i][1],SZ[i]+gk.FOOT)).lerp(p,h); q=Quaternion((1,0,0,0)).slerp(Quaternion(q),h); T=0. if h>0 else T
        u=t-land.get(i,-9.) if T>=TE[i] else None; a=2*math.pi*r*(t if u is None else (t-u)+.22*(1-math.exp(-u/.22))) if u is None or i in land else .9+i; d.pose(p,q,[a*c+j for j,c in enumerate((1,1,-1,-1))],s)
def bear(S,mode='up',t=0.,look=(0,0,1.45),**k):
    show(S.b.root,True); show(S.ch,True); show(S.bl,mode!='up'); br=.004*math.sin(t*2.2)
    q=dict(yaw=-90,lean=-13,nod=17+1.2*math.sin(t*2.2),tilt=11,blink=1.) if mode=='sleep' else dict(yaw=-90,look=V(look)); S.b.sit((.0,1.64,.445+br),legs=(-84,-84),**{**q,**k})
EYE,AT_,FOV=V((0,-2.35,1.18)),V((0,0,1.19)),52
VIEW=[None]
def rel(e,a,fov,t,held=.0,**k): VIEW[0]=(V(e),V(a),fov,t,held); cam(e,a,fov,t=t,held=held,**k)
def main(z): rel(EYE.lerp(V((0,-2.10,1.20)),z),AT_.lerp(V((0,0,1.215)),z),FOV,0.)
def shot(dur,who='*',**k): return F.shot(dur,'roof',**k) if who=='*' or ALL or who==VER else (lambda f:f)
# ---------------------------------------------------------------- five ways in, 3 s each
UP=.18
@shot(3.,'A')
def openA(S,t):
    T=3.55+UP+t*.9; S.ev.set(.0); put(S,T,t); bear(S,t=t,look=(0,0,lerp(1.,1.5,ease(t,0,1.2)))); u=ease(t,0,3.); rel((0,lerp(-1.95,-2.35,u),lerp(1.02,1.18,u)),(0,0,lerp(1.10,1.19,u)),FOV,t)
# ---------------------------------------------------------------- the part that all versions share
@shot(2.2)
def row(S,t):
    S.ev.set(.5+t); put(S,30+t,t); bear(S,t=t,look=(lerp(-.4,.4,t/2.2),0,1.4)); x=lerp(-.60,.60,ease(t,-.5,2.6)); rel((x,-1.42,1.30),(x*1.0,.25,1.31),44,t,.05,focus=1.35,fstop=5.6)
C1=path((0,150),(.35,330),(1.35,TE[4]-14),(2.35,TE[4]),(2.8,TE[4]+9))
@shot(2.8)
def race1(S,t): T=C1(t); S.ev.set(T/60); put(S,T,t,{4:2.35}); bear(S,t=t,look=V((0,0,1.4)).lerp(V((.47,.25,1.05)),ease(t,1.5,1.9))); main(.0+.1*t/2.8)
@shot(1.8)
def five(S,t): T=TE[4]+9+t*12; S.ev.set(T/60); put(S,T,t); bear(S,t=t,look=(.47,.25,1.0)); u=t/1.8; rel((lerp(.80,.70,u),-.52,lerp(1.10,1.07,u)),(.47,.25,.992),31,t,.04,focus=.80,fstop=4.)
C2=path((0,TE[4]+60),(1.0,TE[0]-5),(1.7,TE[0]),(2.2,TE[0]+4))
@shot(2.2)
def race2(S,t): T=C2(t); S.ev.set(T/60); put(S,T,t,{0:1.7},only=(0,2,3,4)); bear(S,'awake',t,look=(-.47,.25,1.2)); u=t/2.2; rel((lerp(-1.05,-.98,u),-1.15,1.16),(-.30,.25,1.16),46,t,.03,focus=1.55,fstop=8)
C3=path((0,TE[0]+30),(1.8,45*60))
@shot(1.8)
def bet(S,t): T=C3(t); S.ev.set(T/60); put(S,T,t,only=(1,)); bear(S,'awake',t,look=(-.24,-.37,1.1),tilt=7*ease(t,.4,.8),blink=max(0,math.sin(math.pi*cl((t-1.15)/.35)))); u=t/1.8; rel((-.20,lerp(-1.36,-1.28,u),1.17),(-.10,1.0,lerp(1.045,1.04,u)),40,t,.04,focus=1.5,fstop=5.6)
C4=path((0,45.*60),(.55,TE[1]-4),(1.15,TE[1]),(1.40,TE[3]-14),(2.25,TE[3]),(2.7,TE[3]+5))
@shot(2.7)
def race3(S,t): T=C4(t); S.ev.set(T/60); put(S,T,t,{1:1.15,3:2.25}); bear(S,'sleep',t); main(.35+.15*t/2.7)
C5=path((0,TE[3]+20),(.75,TE[2]-10),(2.2,TE[2]),(3.,TE[2]+5))
@shot(3.)
def last(S,t): T=C5(t); S.ev.set(T/60); put(S,T,t,{2:2.2}); bear(S,'sleep',t); u=t/3.; rel((lerp(-.30,-.16,u),lerp(-1.42,-1.10,u),lerp(1.08,1.06,u)),(lerp(-.06,0,u),.25,lerp(1.33,1.09,ease(t,.7,2.2))),46,t,.03,focus=lerp(1.67,1.35,u),fstop=5.6)
@shot(1.5)
def why(S,t): T=TE[2]+10+t; S.ev.set(53.9); put(S,T,t); bear(S,'sleep',t); u=t/1.5; rel((lerp(.02,.12,u),-.75,1.02),(.40,.25,1.0),38,t,.04,focus=1.0,fstop=4.)
# ---------------------------------------------------------------- the other four ways in
@shot(3.,'B')
def openB(S,t):
    T=4.24+UP+t*.9; S.ev.set(.0); put(S,T,t,only=(0,2,4)); bear(S,t=t,look=(.47,.25,lerp(1.,1.6,ease(t,0,1.2)))); u=ease(t,0,3.); rel((lerp(.12,.24,u),lerp(-.62,-.78,u),.93),(.43,.25,lerp(1.0,1.37,ease(t,.1,1.7))),48,t,.05,focus=.98,fstop=5.6)
@shot(3.,'C')
def openC(S,t):
    S.ev.set(.3); put(S,(28+t,3.74+t*1.05),t,only=(0,1)); bear(S,t=t,look=(-.4,0,1.3)); u=ease(t,0,3.); rel((lerp(-.42,-.36,u),-1.55,1.24),(-.355,.0,1.215),40,t,.05,focus=1.5,fstop=5.6)
HX,HY=XY[4]
@shot(3.,'D')
def openD(S,t):
    S.ev.set(.0); put(S,0,t,only=(0,1,2,3)); show(S.x.root,True); show(S.loose,True); show(S.bl,False); show(S.ch,False); q=(1,0,0,0); S.x.pose((HX,HY,SZ[4]+gk.FOOT),q,(.7,1.7,2.7,3.7)); z0=SZ[4]+gk.FOOT+bk.BZ+bk.BH/2+4*bk.BG
    dz=.16*(1-ease(t,.15,1.05)); P=V((HX+.02*(1-ease(t,.15,1.05)),HY,z0+dz)); S.loose.location=P; S.loose.rotation_quaternion=Quaternion((1,0,0),.12*(1-ease(t,.3,1.05))); o=ease(t,1.35,1.9); h=[P+V((s*(.075+.10*o),.0+.05*o,.004-.02*o+.05*math.sin(3.14*o))) for s in (-1,1)]
    S.b.sit((HX,HY+.24,.98),legs=(0,0),yaw=-90,lean=8*(1-o),look=P.lerp(V((HX-.25,-1.4,1.3)),ease(t,1.7,2.1)),hands=(h[0],h[1]),cheeks=.0,blink=float(2.45<t<2.55)); u=ease(t,0,3.); rel((HX-lerp(.14,.24,u),lerp(-.70,-.82,u),1.13),(HX,HY,lerp(1.105,1.12,u)),36,t,.05,focus=1.0,fstop=6.3)
@shot(1.8,'E')
def openE(S,t): S.ev.set(53.); put(S,53*60+t,t); bear(S,'sleep',t); u=t/1.8; rel((lerp(.40,.34,u),lerp(.52,.60,u),1.02),(-.02,1.6,lerp(1.03,1.02,u)),44,t,.05,focus=1.0,fstop=5.6)
CE=path((0,46.),(.25,44.),(1.0,2.),(1.2,.3))
UPS={i:min((abs(CE(k/300)*60-TE[i]),k/300) for k in range(300))[1] for i in (0,4)}
@shot(1.2,'E')
def openE2(S,t): H=CE(t); T=max(61.,H*60); S.ev.set(H); put(S,T,t,up=UPS); bear(S,'sleep' if H>34 else 'up',t); main(.5*(1-ease(t,0,1.1)))
if not ALL: F.shots.sort(key=lambda x:not x.name.startswith('open'))      # the opening comes first in every version
# ---------------------------------------------------------------- words
a=F.start; RED,WHT,GRN=(255,86,62,255),(255,255,255,255),(96,235,120,255); CY=478
def has(n): return any(x.name==n for x in F.shots)
if has('openA'): b=a('openA'); F.text(b-.3,b+3.,'Which one\nlands *LAST?*',hook=True,y=345,size=128)
if has('openB'): b=a('openB'); F.text(b-.3,b+3.,'5 batteries.\n*GENIUS?*',hook=True,y=345,size=128)
if has('openC'): b=a('openC'); F.text(b-.3,b+3.,'Double the battery,\n*DOUBLE* the time?',hook=True,y=345,size=100)
if has('openD'): b=a('openD'); F.text(b-.3,b+1.95,'How many is\n*TOO* many?',hook=True,y=345,size=128)
if has('openE'): b=a('openE'); F.text(b-.3,b+1.8,'53 minutes later.\nWho is *STILL* up?',hook=True,y=345,size=104); F.text(b+1.8,b+3.,'*REWIND*',y=300,size=112)
b=a('row'); F.text(b,b+2.2,'Each one gets\n1 *MORE*',y=345,size=112)
b=a('race1'); F.text(b,b+1.5,'Now we *WAIT*',y=300,size=112); F.text(b+1.55,b+2.8,'5 is *SINKING*',y=300,size=112,key=RED)
b=a('five'); F.text(b,b+1.8,'Still 67% *FULL*',y=300,size=108,key=GRN)
b=a('race2'); F.text(b+.0,b+2.2,'1 is *EMPTY*',y=300,size=112,key=RED)
b=a('bet'); F.text(b,b+1.8,'So 2 lasts *66?*',y=300,size=112)
b=a('race3'); F.text(b+.75,b+2.7,'Not even *CLOSE*',y=300,size=112,key=RED)
b=a('last'); F.text(b,b+2.15,'Just the *3* left',y=300,size=108); F.text(b+2.2,b+3.,'3 *WINS*',y=300,size=150)
b=a('why'); F.text(b,b+1.5,'Every battery also\nhas to lift *ITSELF*',y=345,size=96)
def clock(t):
    for n,c in (('race1',C1),('race2',C2),('bet',C3),('race3',C4),('last',C5)):
        b=a(n)
        if b<=t<b+F.shots[[x.name for x in F.shots].index(n)].n/30: return str(round(c(t-b)/60))
    return '21' if a('five')<=t<a('race2') else '54'
F.number(a('race1'),a('race2'),clock,'min',y=CY,size=140); F.number(a('race2'),a('bet'),clock,'min',y=CY,x=612,size=140); F.number(a('bet'),a('last')+2.2,clock,'min',y=CY,size=140);   # in race2 it stands between the two drones
F.number(a('last')+2.2,a('last')+3.0,lambda t:'54','min',y=CY,size=140,key=post.YEL)
def seen(p):
    from r21.film import hand
    e,at,fov,t,held=VIEW[0]; d=at-e; n=d.length; d=d/n; r=d.cross(V((0,0,1))).normalized(); u=r.cross(d)
    if held: h=hand(t,held,0); e=e+r*h[0]+u*h[1]; at=at+r*(h[0]+n*math.radians(h[3]))+u*(h[1]+n*math.radians(h[4]))
    d=(at-e).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); q=V(p)-e; f=960/math.tan(math.radians(fov/2)); return 540+f*q.dot(r)/q.dot(d),960-f*q.dot(u)/q.dot(d)
def gauge(im,x,y,s,k=1.,al=1.):
    """little battery that empties"""
    import cv2; w,h=int(92*k),int(40*k); x0,y0=int(x-w/2),int(y-h/2); c=(1.,.30,.22) if s<.20 else (1.,.78,.12) if s<.45 else (.30,.92,.42); o=im.copy()
    if x0<4 or y0<4 or x0+w>1070 or y0+h>1900: return
    p=lambda *a:tuple(int(round(v*16)) for v in a); g=5*k; cv2.rectangle(o,p(x0-g,y0-g),p(x0+w+g,y0+h+g),(.03,.03,.035),-1,cv2.LINE_AA,4); cv2.rectangle(o,p(x0+w+g,y0+h*.28),p(x0+w+g+6*k,y0+h*.72),(1,1,1),-1,cv2.LINE_AA,4); cv2.rectangle(o,p(x0-g,y0-g),p(x0+w+g,y0+h+g),(1,1,1),max(1,int(3*k)),cv2.LINE_AA,4)
    if s>.012: cv2.rectangle(o,p(x0,y0),p(x0+max(3,w*s),y0+h),c,-1,cv2.LINE_AA,4)
    im[:]=im*(1-al)+o*al
import types
def film(t):
    i=min(F.n-1,max(0,int(t*30+.01))); x,j=F.at(i); return x,j/30
def tags(im,t):
    x,u=film(t); n=x.name; R={'race1':(C1,range(5)),'five':(lambda u:TE[4]+9+u*12,(4,)),'race2':(C2,(0,2)),'bet':(C3,(1,)),'race3':(C4,range(5)),'last':(C5,(2,))}
    if n in R:
        x.f(types.SimpleNamespace(**{k:DUM for k in ('ev','d','x','loose','b','ch','bl')}),u) if 0 else None; view(n,u); c,I=R[n]; T=c(u)
        for i in I:
            p,_,_,s=pos(i,T,u); X,Y=seen(p+V((0,0,bk.BZ+(i+1)*bk.BG+.0))); k={'five':1.35,'bet':1.35,'last':1.35,'race2':1.0}.get(n,.80 if i in (0,2,4) else .95); gauge(im,X,Y-46*k,s,k)
    if n=='openC':
        view(n,u)
        for i,(txt,col) in enumerate((('33 min',WHT),('? min',post.YEL))): p,_,_,_=pos(i,(28+u,3.74+u*1.05)[i],u); X,Y=seen(p-V((0,0,.07))); post.put(im,post._card((txt,None,84,col)),X,Y+60,1.,min(1,max(0,(u-(.0,.7)[i])/.12)))
    if n in('race3','last','why','openE'):
        view(n,u); tt=u+{'race3':0,'last':2.7,'why':5.7,'openE':1.}[n]
        for j in range(3):
            v=(tt*.45+j/3)%1; X,Y=seen((.07+.10*v+.02*math.sin(v*9),1.55,1.06+.26*v)); post.put(im,post._card(('z',None,int(34+30*v),WHT)),X,Y,1.,.9*math.sin(math.pi*v))
class _Q:
    def __getattr__(s,k): return _Q()
    def __call__(s,*a,**k): return _Q()
def view(n,u):
    """where the camera was, worked out again without the scene"""
    global cam,put,bear,show; k=(cam,put,bear,show); g=globals(); f=[x for x in F.shots if x.name==n][0].f
    for q in ('cam','put','bear','show'): g[q]=lambda *a,**k:None
    try: f(_Q(),u)
    finally: cam,put,bear,show=k
_d=F.ov.draw
def draw(im,t): tags(im,t); _d(im,t)
F.ov.draw=draw
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in('sound','finish'): sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound'))); import kit,battery_song; kit.attach(F,battery_song)
    F.main()
