"""How many grapes can a drone lift? python grapes.py still 3.2 / sheet / render / finish / sound
Every flight here is a real ArduCopter 4.7.3 SITL log, every grape is counted: the number on screen is the number in the bowl."""
from r21.film import *; from r21 import post,world
import gk,cv2
from gk import V,cl,ease,lerp,show,Flight,PT0,PP,BOWLZ
F=Film('grapes',exposure=-.25,spp=4)
F47=Flight('x3',76,90); F55=Flight('x3',138,150); F56=Flight('x3',169,190); W35=Flight('x1',184,206); W47=Flight('x2',226,246); ON35,ON47=188.36,230.36
REST=V((0,0,.045)); ID=(1,0,0,0); SP=[.35,1.0,1.45,2.05]; BW=REST+V((0,0,BOWLZ))
PAW=.054                       # middle of the paw to the middle of the grape under it
def spawn(k): return V(PP[min(np.searchsorted(gk.PT,PT0[k]+.004),len(PP)-1)][k])
SPAWN=[spawn(k) for k in range(56)]
def dropping(D,t,first,times,rate=1.,hands=None,side=((-.19,.13,.25),(.19,.13,.25)),only=None,ready=.0):
    """grapes first..first+len(times)-1 leave the paws at the given times. Gives (how many are in, paw places)"""
    n=first+sum(t>=x for x in times); k=n-1
    if t>=times[0]: g=times[1:]+[1e9]; i=n-1-first; nx=PT0[n]-.004 if n<56 else gk.PT[-1]; pt=min(PT0[k]+.004+(t-times[i])*rate,nx)
    else: pt=PT0[first]-.004; k=None
    ov={}; H=[]
    for h in (0,1):
        mine=[(i,x) for i,x in enumerate(times) if (i%2 if only is None else only)==h]; S=V(side[h]); nxt=[q for q in mine if q[1]>t]; last=[q for q in mine if q[1]<=t]; R=lambda i:BW+SPAWN[first+i]+V((0,0,PAW))
        a=(last[-1][1],R(last[-1][0])) if last else (-9,S); out=.20 if rate>1.3 else .30
        if nxt:
            i,x=nxt[0]; b=R(i); arr=x-(.04 if rate>1.3 else .10); u=0 if t<x-9 else ease(t,max(a[0]+out,arr-out),arr); 
            if not last and ready: u=ease(t,x-ready-out,x-ready)
            p=a[1].lerp(S,ease(t,a[0]+.02,a[0]+out)) if last else S; p=p.lerp(b,u)+V((0,0,.05*math.sin(math.pi*u))); H.append(p)
            if u>0.02 or not last: ov[first+i]=(p-BW-V((0,0,PAW)),(0,0,0))
        else: H.append(a[1].lerp(S,ease(t,a[0]+.02,a[0]+out+.1)))
    D.g.at(pt,max(n,first+len(times)),rate=rate,over=ov); return n,H
DN=(0,0,-1)
# ---------------------------------------------------------------- places
@F.scene('lawn')
def lawn(S):
    gk.field(); S.d=gk.drone(); S.b=gk.Bear(); S.c=gk.crate((-.50,.62,0),.22); world.haze(1400)
@F.scene('scales')
def scales(S):
    gk.field(bare=lambda x,y:(np.abs(x)<.50)&(np.abs(y-.02)<.30)); B=gk.Builder()
    for i in range(4): B.box('board',(.98,.142,.028),(0,-.205+i*.147,.020),bevel=.003)
    B.build('plank',smooth=30); z=.034; S.s1=gk.scale('240 g',(-.136,0,z),name='sa'); S.s2=gk.scale('249 g',(.136,0,z),name='sb'); S.r=gk.empty('br'); S.r.location=(-.136,.012,z+gk.SCALETOP+.003); gk.bowl('bs',S.r,0); S.g=gk.Grapes('gs',47,S.r); S.g.b.o.location=(0,0,0); S.d=gk.drone(withbowl=False); S.b=gk.Bear(); S.c=gk.crate((-.62,1.0,0),.22); world.haze(1400)
@F.scene('wind')
def wind(S):
    gk.field(); S.d=gk.drone(grapes=47); S.e=gk.drone('d35','35',grapes=35,paint='body35'); S.b=gk.Bear(); S.c=gk.crate((-.50,.62,0),.22); S.l=gk.Leaves(60,((-3.4,3.4),(-.5,2.6),(.1,3.0))); world.haze(1400)
# ---------------------------------------------------------------- shots
HB=dict(pos=(0,.31,0),yaw=-90)
def hookcam(t,u=1.): cam(V((.20,-.86,.40)).lerp(V((.12,-.74,.34)),u),V((.0,.06,.300)),lerp(49,50,u),focus=(0,-.02,.13),fstop=6.3,t=t,held=.35)
HT=[.32,.90,1.45]
SIDE=(V((-.23,.15,.20)),V((.23,.15,.20)))
@F.shot(34/30,'lawn')
def ask(S,t):
    """56 grapes, the first second of the climb that fails later. Cut before it shows"""
    p,q,a=F56(171.28+.85*t); S.d.g.rest(56); j=V((.012*math.sin(t*6.5),0,.006*math.sin(t*5+1)))*ease(t,.0,.35); S.d.pose(p+j,q,[x/1.7 for x in a])
    u=ease(t,.05,.5); S.b.pose(**HB,lean=lerp(27,2,u),look=V((.02,-.30,.20)).lerp(p+V((0,-.05,.10)),u),tilt=5*math.sin(t*4)*u,hands=[h.lerp(V((math.copysign(.27,h.x),.27,.38)),u) for h in SIDE])
    v=ease(t,.0,1.1); cam(V((.20,-.86,.40)).lerp(V((.24,-.68,.17)),v),V((.0,.06,.300)).lerp(V((.03,.0,.285)),v),lerp(49,47,v),focus=V((0,-.02,.13)).lerp(p+V((0,-.05,.05)),v),fstop=6.3,t=t+1.9,held=.35+.15*u)
H0=.2                          # the shot comes in when the first paw is on its way
@F.shot(51/30,'lawn')
def hook(S,t):
    t+=H0; S.d.pose(REST,ID,SP); n,H=dropping(S.d,t,44,HT,ready=.1); S.b.pose(**HB,lean=27+1.5*math.sin(t*5),look=(.02,-.30,.20),tilt=4*math.sin(t*3.2),hands=H,palm=(DN,DN)); hookcam(t,ease(t,0,2.))
@F.shot(53/30,'scales')
def weigh(S,t):
    show(S.s1,True); S.g.rest(47); S.d.pose((.136,.012,.034+gk.SCALETOP+.045),ID,SP); x=lerp(-.17,.17,ease(t,.55,.95)); S.b.pose((0,.46,0),-90,lean=14,look=(x,-.05,.12),tilt=7*(ease(t,.55,.95)-.5),hands=((-.21,.27,.13),(.21,.27,.13)))
    cam((0,-1.02+.03*t,.50),(0,.02,.225),56,focus=(0,-.10,.10),fstop=9,t=t,held=.3)
@F.shot(66/30,'lawn')
def fly47(S,t):
    p,q,a=F47(78.75+t); S.d.g.rest(47); S.d.pose(p+V((.05,-.02,0)),q,a); S.b.pose((-.12,.46,0),-90,look=p+V((0,-.35,.05)),tilt=3*math.sin(t*3),lean=-6*ease(t,.5,2),hands=((-.30,.30,.26+.10*ease(t,.4,.8)),(.10,.28,.26+.10*ease(t,.4,.8))))
    cam((.42,-2.05,.42),(.0,.0,lerp(.60,1.16,ease(t,.3,2.2))),lerp(38,60,ease(t,.2,2.0)),focus=(0,.1,.6),fstop=11,t=t,held=.6)
WS=1.55; WT=.75
def pair(t):
    a=ON35+(t-WT)*WS; b=ON47+(t-WT)*WS; return W35(a),W47(b)
@F.shot(3.9,'wind',spp=5)
def gust(S,t):
    (p,q,a),(P,Q,A)=pair(t); g=ease(t,WT-.35,WT+.1); S.e.g.rest(35); S.d.g.rest(47); S.e.pose(p+V((-.40,0,-.45)),q,a); S.d.pose(P+V((.17,0,-.45)),Q,A); S.l.at(t+3,10*1.0,g); S.b.pose((-.02,.35,0),lerp(-90,-150,ease(t,WT,WT+.4)),lean=16*g,look=V((-.6,-1.,.7)).lerp(P+V((.26,0,-.3)),ease(t,1.45,1.85)),tilt=4*g*math.sin(t*9),hands=((-.10,.20,.52),None),reach=ease(t,WT-.25,WT+.05))
    cam((.0,-2.05,.70),(.0,.0,1.13),52,focus=(0,0,1.5),fstop=11,t=t,held=.7+.5*g)
@F.shot(2.2,'wind',spp=5)
def gone(S,t):
    p,q,a=W35(ON35+6+t); P,Q,A=W47(ON47+3.6+3.0*t); S.e.g.rest(35); S.d.g.rest(47); S.e.pose(p+V((.05,-.42,-.92)),q,a); S.d.pose(P+V((.26,.10,0)),Q,A); S.l.at(t+9,10.,1.,eye=(-1.75,-.16,.66)); u=ease(t,.5,.8); S.b.pose((-.30,.10,0),4,look=P,lean=-7,tilt=5*math.sin(t*3),hands=((-.21,-.14+.05*math.sin(t*12)*u,.58),(-.12,.24,.19)),palm=((1,0,.3),None)); cam((-1.75,-.16,.66),(3.,.06,1.30),54,focus=(1,.1,1.),fstop=11,t=t,held=.6)
AT=[.12+.235*i for i in range(8)]
@F.shot(2.1,'lawn')
def add(S,t):
    S.d.pose(REST,ID,SP); n,H=dropping(S.d,t,47,AT,rate=1.75,side=((-.13,.13,.24),(.13,.13,.24))); S.b.pose(**HB,lean=30,look=(0,-.10,.10),tilt=5*math.sin(t*13),hands=H,palm=(DN,DN)); cam((.27,-.46,.50),(0,.06,.150),47,focus=(0,0,.12),fstop=6.3,t=t,held=.4)
@F.shot(66/30,'lawn')
def fly55(S,t):
    p,q,a=F55(141.1+1.8*t); S.d.g.rest(55); j=.0016*math.sin(t*61)+.0012*math.sin(t*97+1); S.d.pose(p+V((.06,-.04,0)),q,a); S.b.pose((-.17,.42,0),-90,look=p+V((0,-.3,.05)),lean=8-12*ease(t,0,2.2),tilt=4,hands=((-.24,.24,.36),(-.08,.22,.36)))
    cam((.30,-1.42,.30),(.0,.0,lerp(.44,.74,ease(t,.2,2.4))),50,focus=(0,0,.5),fstop=9,t=t,held=.5,hits=())
@F.shot(1.7,'lawn')
def one(S,t):
    S.d.pose(REST,ID,SP); T=1.22; k=ease(t,.55,1.05); up=V((-.035,.055,.355)); R=BW+SPAWN[55]+V((0,0,PAW)); h=up.lerp(R,k) if t<T else R.lerp(V((-.06,.10,.30)),ease(t,T+.03,T+.35)); d=V((0,-.8,.25)).lerp(V(DN),ease(t,.5,.95)).normalized(); g=h+d*PAW-BW
    if t<T: S.d.g.at(PT0[55]-.004,56,over={55:(g,(0,0,0))})
    else: S.d.g.at(PT0[55]+.004+(t-T),56)
    S.b.pose(**HB,lean=20+8*k,look=(BW+g) if t<T else BW+V((0,-.02,.04)),tilt=6*ease(t,0,.5),hands=(h,(.17,.17,.20)),palm=(d,None)); cam(V((-.10,-.60,.29)).lerp(V((-.05,-.52,.27)),ease(t,0,1.6)),(0,.08,.265),46,focus=BW+g if t<T else BW+V((0,0,.05)),fstop=5.6,t=t,held=.25)
T56=171.35; R56=3.0
@F.shot(3.9,'lawn')
def fly56(S,t):
    u=T56+R56*t; u=min(u,181.5)+max(0,u-181.5)/6     # slow once it's down, or it would already be hopping up again
    p,q,a=F56(u); S.d.g.rest(56); S.d.pose(p+V((.05,-.05,0)),q,[x/1.7 for x in a]); no=ease(t,2.0,2.4)*(1-ease(t,3.3,3.6)); S.b.pose((-.16,.42,0),-90,look=p+V((0,-.25,.05)),lean=6,turn=13*no*math.sin((t-2)*11),tilt=5,hands=((-.27,.27,.17+.13*ease(t,.2,1.1)),(-.02,.27,.17+.13*ease(t,.2,1.1))))
    cam((.36,-1.30,.24),(.0,.02,.40),40,focus=(0,0,.35),fstop=9,t=t,held=.5,hits=[((181.45-T56)/R56,.35)])
@F.shot(2.0,'lawn')
def motors(S,t):
    p,q,a=F56(175.+.8*t); S.d.g.rest(56); j=V((.004*math.sin(t*5),0,.003*math.sin(t*4+1))); S.d.pose(p+j,q,[k*60*math.pi*t for k in (1,1,-1,-1)]); S.b.pose((-.20,.50,0),-90,look=p,lean=4,tilt=-6); c=p+V((.035,-.05,.012)); cam(p+V((.23-.03*t,-.300,-.030)),c,38,focus=p+j+V((.0757,-.0757,.01)),fstop=4.,t=t,held=.14)          # propellers: half a turn while the shutter is open, so every frame shows the same disc
PO=.95; LA=1.42
@F.shot(1.9,'lawn')
def me(S,t):
    w=max(0,t-LA); S.d.pose(REST,ID,[x+k*1450*w*w for x,k in zip(SP,(1,1,-1,-1))]); k=ease(t,1.10,1.60); c=1.-.22*ease(t,PO-.03,PO+.05)+.10*math.sin(t*16)*(t<PO); H=[V((math.copysign(.142,h.x),.19,.17)).lerp(h,k) for h in SIDE]
    S.b.pose(**HB,lean=lerp(10,27,k),look=(.03,-.6,.36) if t<PO-.25 else V((.03,-.6,.36)).lerp(V((.02,-.30,.20)),ease(t,PO-.25,PO+.1)),tilt=5*math.sin(t*5)*(1-k),nod=-7*math.exp(-((t-PO)/.07)**2),hands=H,cheeks=c*(1-ease(t,1.45,1.85)*.999)); E=BW+SPAWN[55]; ov={}
    if PO<=t<LA:
        T=LA-PO; s=t-PO; m0=V((.010,.080,.380)); v=V(((E.x-m0.x)/T,(E.y-m0.y)/T,(E.z-m0.z)/T+4.905*T)); 
        p=m0+v*s+V((0,0,-4.905*s*s)); ov[55]=(p-BW,v+V((0,0,-9.81*s))); S.d.g.at(PT0[55]-.004,56,over=ov)
    else: S.d.g.at(PT0[55]-.004,55) if t<PO else S.d.g.at(PT0[55]+.004+(t-LA),56)
    hookcam(t,0) if t>1.75 else cam(V((.05,-.62,.40)).lerp(V((.20,-.86,.40)),ease(t,.75,1.75)),V((0,.10,.335)).lerp(V((0,.06,.300)),ease(t,.75,1.75)),lerp(40,49,ease(t,.75,1.75)),focus=V((0,.08,.33)).lerp(V((0,-.02,.13)),ease(t,.9,1.5)),fstop=6.3,t=t,held=.35)
# ---------------------------------------------------------------- words
CX,CY=165,700
a=F.start; Y=post.YEL
F.text(-.3,34/30,'How many grapes\nuntil it *CAN\'T* fly?',hook=True,y=400,size=104)
b=a('hook'); F.text(b,b+1.7,'47 grapes on\na tiny *DRONE*',y=400,size=118)
F.number(b,b+1.7,lambda t,b=b:str(44+sum(t-b+H0>=x+.12 for x in HT)),'grapes',y=CY,x=CX,size=150,bump=[b-H0+x+.12 for x in HT])
b=a('weigh'); F.text(b,b+53/30,'They weigh as\nmuch as *IT* does',y=400)
b=a('fly47'); F.text(b,b+1.9,'47? It *FLIES*',y=460,size=110)
b=a('add'); F.text(b,b+2.1,'No wind? *MORE* grapes',y=1400,size=92)
b=a('fly55'); F.text(b,b+1.85,'*Barely*',y=380,size=130)
# the counter stays in one spot from 47 to 56, and goes red on 56
A,O=a('add'),a('one')+1.22+.06; F.number(A,O,lambda t:str(47+sum(t-A>=x+.07 for x in AT)),'grapes',y=CY,x=CX,size=150,bump=[A+x+.07 for x in AT]); F.number(O,a('motors'),lambda t:'*56*','grapes',y=CY,x=CX,size=150,key=(255,66,48,255),bump=[O])
b=a('one'); F.text(b,b+.9,'*ONE* more grape',y=1160,size=104)
b=a('fly56'); F.text(b+.3,b+1.9,'*FULL* power...',y=1400,size=104); F.text(b+1.95,b+3.05,'but it *SINKS*',y=1400,size=104); F.text(b+3.3,b+3.9,'*Nope*',y=400,size=150)
b=a('motors'); F.text(b,b+2.0,'The motors have\nnothing *LEFT*',y=400)
b=a('gust'); F.text(b,b+1.5,'Now add *WIND*',y=960,size=110); F.text(b+1.5,b+3.9,'35 stays.\n47 is *GONE*',y=960,size=110)
b=a('gone'); F.text(b,b+2.2,"Lifting it\nisn't *FLYING* it",y=385)
b=a('me'); F.text(b,b+1.25,'me is *47*',y=1330,size=120)
_f={}
def font(n):
    from PIL import ImageFont; return _f.setdefault(n,ImageFont.truetype(gk.FONT,n))
def bar(im,t,B=a('motors')):
    """how hard the motors work, from the log: 15 W to hover empty, 41.5 W with 47 grapes, 46.9 W is all they have"""
    u=t-B
    if not 0<=u<2.0: return
    from PIL import Image,ImageDraw
    v=.32*ease(u,.05,.40)+(.88-.32)*ease(u,.70,1.05)+(1-.88)*ease(u,1.35,1.55); w,lab=((0,'empty') if u<.70 else (1,'47 grapes') if u<1.35 else (2,'56 grapes')); W,H=760,250; q=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(q); red=w==2 and u>1.5; c=(255,66,48,255) if red else (255,214,40,255)
    d.rounded_rectangle((0,110,W-1,220),26,fill=(12,14,18,235)); d.rounded_rectangle((12,122,max(40,12+(W-24)*v),208),16,fill=c); f=font(84)
    d.text((6,0),lab,font=f,fill='white',stroke_width=8,stroke_fill=(10,10,12,255)); s=f'{round(v*100)}%'; d.text((W-8-d.textlength(s,font=f),0),s,font=f,fill=c,stroke_width=8,stroke_fill=(10,10,12,255)); j=(3*math.sin(t*90),2*math.sin(t*120)) if red else (0,0); A=np.asarray(q,np.float32)/255; post.put(im,np.dstack([A[...,:3]*A[...,3:],A[...,3:]]),500+j[0],1290+j[1],1.,min(1,u/.07))
def seen(p,eye,at,fov,t,held):
    """where a point of the scene is on the 1080x1920 picture, with the same shaky hand as the shot"""
    eye,at=V(eye),V(at); d=at-eye; L=d.length; d/=L; r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); h=hand(t,held,0); eye=eye+r*h[0]+u*h[1]; at=at+r*(h[0]+L*math.radians(h[3]))+u*(h[1]+L*math.radians(h[4]))
    d=(at-eye).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); q=V(p)-eye; f=960/math.tan(math.radians(fov/2)); return 540+f*q.dot(r)/q.dot(d),960-f*q.dot(u)/q.dot(d)
def tags(im,t):
    """35 and 47 float over the two drones in the wind"""
    u=t-a('gust'); w=t-a('gone')
    if 0<=u<3.9: (p,_,_),(P,_,_)=pair(u); C=((.0,-2.05,.70),(.0,.0,1.13),52,u,.7+.5*ease(u,WT-.35,WT+.1)); k=min(1,u/.07); A,B=p+V((-.40,0,-.45)),P+V((.17,0,-.45)); up=.19; S=100
    elif 0<=w<2.2: A,B=W35(ON35+6+w)[0]+V((.05,-.42,-.92)),W47(ON47+3.6+3.0*w)[0]+V((.26,.10,0)); C=((-1.75,-.16,.66),(3.,.06,1.30),54,w,.6); k=min(1,(2.2-w)/.07); up=.15; S=100
    else: return
    for q,n,c in ((A,'35',(120,205,255,255)),(B,'47',(255,150,60,255))):
        x,y=seen(q,*C); d=(q-V(C[0])).length; y-=60+up*960/math.tan(math.radians(C[2]/2))/d
        if -80<x<1160: post.put(im,post._card((n,None,S,c)),x,y,1.,k)
_d=F.ov.draw
def draw(im,t): tags(im,t); _d(im,t); bar(im,t)
F.ov.draw=draw
import os,sys; sys.path.insert(0,os.environ.get('SOUND_KIT','/mnt/project-files/shorts/sound_kit')); import kit,grape_song; kit.attach(F,grape_song)
if __name__=='__main__': F.main()
