"""Can a drone hover in a moving car? 22 s. Both flights come out of ArduCopter's simulator, tools: ck.py"""
import os,sys,math
from r21.film import *; from r21 import post,world
import gk,ck
from ck import V,Quaternion,Matrix,cl,ease,lerp,show,Cabin,place,FL,LANE,D
F=Film('car',exposure=-.95,spp=8); VC=13.89; G=Cabin('d_drive_gps'); N=Cabin('d_drive_nogps'); CLICK=67.45; HIT=68.27
XT=20.          # where the two cars are on frame one
@F.scene('coast')
def coast(S):
    ck.coast(); S.r=[]
    for i,n in enumerate('ab'):
        q=type('Q',(),{})(); q.c=ck.car('c'+n); ck.rack(q.c,'c'+n); q.d=gk.drone('d'+n,' ',withbowl=False); q.b=ck.Driver(name='bear'+n); S.r.append(q)
    S.pin=ck.pin(); S.rem=ck.remote(); S.m=ck.Motes(); S.gl=ck.Gleam(S.r[0].c,'gleam'); world.haze(1500)
def only(S,two=False,motes=False,rem=False,pin=False,glass=False):
    q=S.r[1]; show(S.gl.o,glass); [show(o,two) for o in (q.c.root,q.d.root,q.b.root)]; show(S.m.b.o,motes); show(S.rem.root,rem); show(S.pin,pin)
def rig(S,i,X,lane=0.,p=None,q=(1,0,0,0),sp=(0,0,0,0),t=0.,bear=True,**k):
    """one car with its drone. p: the drone in the cabin. The rest goes to place()"""
    r=S.r[i]; bob=.0035*math.sin(t*9.1+i*2)+.002*math.sin(t*14.3+i); place(r.c,X,lane,bob=bob,**{**dict(swing=6*math.sin(t*5+i)),**k}); C=V((X,lane,FL)); 
    if p is not None: r.d.pose(C+V(p),q,sp)
    return C+V((0,0,bob))
WH=lambda s,a=90:V((.655+.071*math.sin((a-90)*D)*-1-.02,.40+s*.152*math.sin(a*D),.480))          # where the paws hold the wheel
def drive(S,i,C,t,look=None,**k):
    st=k.pop('steer',4*math.sin(t*2.1+i)); a=st*D; h=[C+V((.632-.071*math.sin(a)*s,.40+s*.150*math.cos(a),.478+.13*math.sin(a)*s)) for s in (-1,1)]; S.r[i].b.sit(C,**{**dict(hip=(.345,.40,.285),lean=5,look=look or C+V((3,.40,.75)),hands=(h[0],h[1]),cheeks=.9*(i==0),blink=float((t*.37+i*.4)%1<.03)),**k}); return st
def rel(C,e,a,fov,t,held=.12,**k): VIEW[0]=(C+V(e),C+V(a),fov,t,held); cam(C+V(e),C+V(a),fov,t=t,held=held,**k)
VIEW=[None]
def knock(t,v,tau=.055): u=max(0.,t)/tau; k=u*math.exp(1-u); return V(v)*k          # one push of the camera that settles, no shaking back and forth
# ---------------------------------------------------------------- where things are, also for the tags
def duo(t): return XT+VC*t,N(80+t),G(62+t)
DUO=((.0,-7.0,5.0),(-.10,1.72,.80),28.5)
def pair(S,t,T,z=0.,**k):
    X,n,g=duo(T); only(S,two=True); C=rig(S,0,X,0,*n,t=T); E=rig(S,1,X+.0,LANE,*g,t=T+3); drive(S,0,C,T,**k); drive(S,1,E,T+1.3); O=V((X,0,FL)); rel(O,V(DUO[0]).lerp(V((.02,-6.2,4.45)),z),DUO[1],DUO[2],t,0)
@F.shot(.8,'coast')
def two(S,t): pair(S,t,t,.25*t)
LUR=lambda t:67.62+t
@F.shot(.6,'coast')
def lurch(S,t):
    """close on one of them. Does not show which car it is"""
    T=LUR(t); only(S); X=XT+60+VC*(T-CLICK); p,q,a=G(T); C=rig(S,0,X,0,p,q,a,t=t); drive(S,0,C,t); u=ease(t,0,.6); rel(C,(lerp(-.05,-.62,u),-1.85,1.12),(lerp(-.10,-.80,u),.0,.84),44,t,.1)
@F.shot(1.6,'coast')
def which(S,t): pair(S,t,t+1.4,.28+.10*t)
@F.shot(2.5,'coast')
def floats(S,t):
    only(S); X=95+VC*t; p,q,a=N(80+t); C=rig(S,0,X,0,p,q,a,t=t); g=ease(t,.75,1.05)*(1-ease(t,1.95,2.25)); drive(S,0,C,t,look=C+V((3,.4,.8)).lerp(p+V((0,0,.02)),g),twist=-34*g,lean=5-4*g,hands=(C+V((.60,.27,.49)),C+V((.632,.55,.478))),legs=(-88,-88)); u=t/2.5; rel(C,(lerp(.95,.70,u),lerp(-2.65,-2.30,u),1.36),(lerp(.14,.15,u),.08,.78),44,t,.10)
@F.shot(2.5,'coast')
def dust(S,t):
    only(S,motes=True); X=140+VC*t; p,q,a=N(84+t); C=rig(S,0,X,0,p,q,a,t=t); drive(S,0,C,t); S.m.at(C,t,p); u=t/2.5; rel(C,(lerp(.90,.76,u),-.98,lerp(.99,.95,u)),(lerp(.12,.13,u),-.04,.87),42,t,.07)
BR=lambda t:95.90+t
@F.shot(2.5,'coast')
def brake(S,t):
    T=BR(t); only(S); X=180+N.x(T)-N.x(95.9); p,q,a=N(T); b=ease(t,.02,.20); f=np.interp(t,(0,.2,.45,2.5),(0,1,1.25,1.)); C=rig(S,0,X,0,p,q,a,t=t*.5,pitch=2.3*f,kmh=N.kmh(T),brake=b,swing=-34*f+7*math.sin(t*9)*math.exp(-t)); h=ease(t,.03,.22)
    st=(ease(t,-.22,.0)-h); lk=C+V((3,.4,.8)).lerp(p,ease(t,.55,.72)*(1-.0*t)); drive(S,0,C,t*.3,hip=(lerp(.345,.395,h),.40,.285),lean=lerp(5,-9,h)+16*math.exp(-((t-.42)/.16)**2),look=lk,legs=(lerp(-88,-84,h)-26*st,-88),kick=(.004-.022*st+.026*h,0),blink=float(.70<t<.82)); u=ease(t,0,2.5)
    k=knock(t-.70,(.022,0,-.008)); rel(C,V((.10,-2.75,1.36))+k,V((lerp(.28,.42,u),.10,.76))+k,45,t,.10)
def basis(n,up): z=V(n).normalized(); x=(V(up)-z*V(up).dot(z)).normalized(); y=z.cross(x); return Matrix((x,y,z)).transposed().to_quaternion()
@F.shot(2.5,'coast')
def pick(S,t):
    only(S,rem=True); X=215+VC*t; u=ease(t,.0,.55); w=ease(t,.55,1.0); P=V((.115,.135,lerp(.40,.635,u)+.006*math.sin(t*5))); Q=Quaternion((0,0,1),-.9)@Quaternion((1,0,0),.10*math.sin(t*4)); C=rig(S,0,X,0,P+V((.0,-.01,.075)),Q,(.4,.5,.9,1.3),t=t); R=V((.62,.20,lerp(.45,.655,w))); E=V((.60,-1.6,1.0)); n=(E-R).normalized(); q=basis(n+V((.12,.0,.05)),(0,0,1)); ck.setrem(S.rem,C+R+n*.052,q,0)
    lk=C+(P.lerp(R,w)).lerp(E,ease(t,1.55,1.8)); S.r[0].b.sit(C,hip=(.345,.40,.285),lean=2,twist=-68,look=lk,hands=(C+P,C+R),palm=((0,0,1),None),cheeks=.9,blink=float(1.95<t<2.05),tilt=7*ease(t,1.55,1.9)); rel(C,(.62,-1.75,1.02),(.36,.20,lerp(.70,.72,t/2.5)),40,t,.09)
ONC=.3; RATE=(HIT-CLICK)/(3.-ONC); ONT=lambda t:CLICK+(t-ONC)*(1. if t<ONC else RATE)
@F.shot(3.,'coast')
def on(S,t):
    T=ONT(t); only(S,rem=True); X=262+VC*(T-CLICK); p,q,a=G(T); C=rig(S,0,X,0,p,q,a,t=T*1.5,swing=3*math.sin(T*5)); R=V((.50,.13,.62)); E=V((.0,-3.,1.3)); n=(E-R).normalized(); ck.setrem(S.rem,C+R+n*.052,basis(n+V((.1,0,.1)),(0,0,1)),ease(t,ONC-.05,ONC+.03)); k=ease(t,ONC-.18,ONC)-ease(t,ONC+.1,ONC+.5)
    L=R+n*.095+V((.030,-.0,.055)); S.r[0].b.sit(C,hip=(.345,.40,.285),lean=2,twist=-48,look=C+R.lerp(p,ease(t,.5,.9)),hands=(C+R,C+V((.62,.45,.56)).lerp(L,k)),cheeks=.9); u=ease(t,.45,2.9); rel(C,(lerp(-.05,-.90,u),lerp(-2.75,-2.0,u),lerp(1.40,1.16,u)),(lerp(.02,-.99,u),.10,lerp(.76,.80,u)),lerp(50,44,u),t,.08)
@F.shot(1.5,'coast',exposure=-.55)
def nope(S,t):
    T=HIT-.005+t; only(S,glass=True); X=300+VC*t; p,q,a=G(T); S.gl.set(slide=.05*t,rad=.05+.75*t,amp=.42*cl(t/.03)*math.exp(-t/.13),smudge=.10*cl(t/.05),hy=-.05,hz=.88); C=rig(S,0,X,0,p,q,a,t=t); g=ease(t,.05,.25); S.r[0].b.sit(C,hip=(.31,.40,lerp(.30,.41,g)),legs=(-88+80*g,-88+80*g),lean=0,twist=-62*g,look=C+p,hands=(C+V((.13,.33,.66)),C+V((.62,.52,.48))),cheeks=.9,blink=float(t<.08),bob=.004*g); u=t/1.5; k=knock(t,(-.03,0,.013)); rel(C,V((lerp(-2.95,-2.65,u),lerp(-.70,-.50,u),1.12))+k,V((-1.2,.0,.70))+k,46,t,.08)
PX=-60.          # the pin
@F.shot(1.2,'coast')
def pin(S,t):
    T=CLICK+.17+.42*t; only(S,pin=True); X=PX+VC*(T-CLICK); p,q,a=G(T); C=rig(S,0,X,0,p,q,a,t=T); drive(S,0,C,T); S.pin.location=(PX,-.05,0); S.pin.scale=(1,1,1); O=V((PX,0,0)); u=t/1.2; rel(O,(lerp(-2.5,-2.3,u),-.90,1.25),(1.2,-.09,.78),44,t,.08)
IN=lambda t:69.75+.33*t; PS=2.1
BCAM=lambda t:((lerp(.05,-.03,t/1.8),-.16,1.00),(-1.13,-.08,.80))
@F.shot(1.8,'coast')
def back(S,t):
    """from the front seat through the back window: the pin gets smaller"""
    T=IN(t); only(S,pin=True); X=PX+VC*(T-CLICK); p,q,a=G(T); C=rig(S,0,X,0,p,q,a,t=T); drive(S,0,C,T); S.pin.location=(PX,-.30,0); S.pin.scale=(PS,)*3; rel(C,*BCAM(t),50,t,.07)
@F.shot(.8,'coast')
def peel(S,t):
    only(S); X=XT-VC*(1.5-t); p,q,a=G(73.4+.05*t); u=ease(t,.18,.62); w=ease(t,.12,.18); Q=q.slerp(Quaternion((1,0,0,0)),u); P=p.lerp(V((-.83,-.03,.90)),u); P.z+=.05*math.sin(math.pi*u); C=rig(S,0,X,0,P,Q,a,t=t); h=[C+P+Q@V((.035,s*.055,-.012)) for s in (1,-1)]
    S.r[0].b.sit(C,hip=(lerp(-.80,-.67,u),.10,.42),legs=(0,0),yaw=180,lean=lerp(16,-10,u),look=C+P,hands=h,cheeks=.9); rel(C,(-.35,-2.05,1.22),(-.80,.05,.74),46,t,.08)
@F.shot(.7,'coast')
def loop(S,t):
    T=t-.7; b=math.exp(-t*5); u=ease(t,0,.7); pair(S,t,T,.35*(1-u),bob=.012*abs(math.sin(t*14))*b)
# ---------------------------------------------------------------- words
a=F.start; b=0; F.text(-.3,1.4,'One hits the\nback *WINDOW*',hook=True,y=385,size=116)
b=a('which'); F.text(b,b+1.6,'Which *ONE?*',y=350,size=128)
b=a('floats'); F.text(b,b+2.5,'GPS off?\nIt *FLOATS*',y=400,size=112)
b=a('dust'); F.text(b,b+2.5,'The air rides\n*ALONG*',y=400,size=108)
b=a('brake'); F.text(b,b+2.5,'But then\nyou *BRAKE*',y=400,size=112)
b=a('pick'); F.text(b,b+2.5,'So GPS will\n*SAVE* it?',y=400,size=112)
b=a('on')+ONC; F.text(b,b+2.7,'GPS *ON*',y=380,size=136)
b=a('nope'); F.text(b,b+1.5,'*NOPE*',y=400,size=190,key=(255,66,48,255))
b=a('pin'); F.text(b,b+3.,'GPS holds a spot\non the *ROAD*',y=400,size=100)
def seen(p):
    from r21.film import hand
    e,at,fov,t,held=VIEW[0]; d=at-e; L=d.length; d=d/L; r=d.cross(V((0,0,1))).normalized(); u=r.cross(d)
    if held: h=hand(t,held,0); e=e+r*h[0]+u*h[1]; at=at+r*(h[0]+L*math.radians(h[3]))+u*(h[1]+L*math.radians(h[4]))
    d=(at-e).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); q=V(p)-e; f=960/math.tan(math.radians(fov/2)); return 540+f*q.dot(r)/q.dot(d),960-f*q.dot(u)/q.dot(d)
GRN,RED_,WHT=(96,235,120,255),(255,96,72,255),(255,255,255,255)
def tag(im,p,txt,size,col,dy,al=1.,sub=None):
    """words over a point, with a short line down to it"""
    import cv2; x,y=seen(p); X,Y=x,y+dy
    if al<=0: return
    L=im.copy(); cv2.line(L,(int(x*16),int((y-26)*16)),(int(X*16),int((Y+size*.52)*16)),(1.,1.,1.),5,cv2.LINE_AA,4); im[:]=im*(1-al)+L*al; post.put(im,post._card((txt,None,size,col)),X,Y,1.,al)
def tags(im,t):
    i=0 if t<a('lurch') else 2 if a('which')<=t<a('floats') else 12 if t>=a('loop') else -1
    if i>=0:
        T=t if i<12 else t-22.; X,n,g=duo(T); z={0:.25*t,2:.28+.10*(t-a('which')),12:.35*(1-ease(t-a('loop'),0,.7))}[i]; O=V((X,0,FL)); VIEW[0]=(O+V(DUO[0]).lerp(V((.02,-6.2,4.45)),z),O+V(DUO[1]),DUO[2],t,0)
        if i==2:
            k=min(1,(t-a('which'))/.1); tag(im,O+n[0],'GPS OFF',64,WHT,-150,k); tag(im,V((X,LANE,FL))+g[0],'GPS ON',64,GRN,-150,k)
        for y in (0,LANE): x,h=seen((X-.80,y-.1,FL+.42)); post.put(im,post._card(('50 km/h',None,50,WHT)),max(150,x),min(h,1405),1.,.95)
    u=t-a('back')
    if 0<=u<1.8:
        import cv2; T=IN(u); X=PX+VC*(T-CLICK); C=V((X,0,FL)); e,q=BCAM(u); VIEW[0]=(C+V(e),C+V(q),50,u,.07); A=seen(C+G(T)[0]); B=seen((PX,-.30,1.25)); L=im.copy(); n=9; k=min(1,u/.15)
        for j in range(n): f=[(A[c]+(B[c]-A[c])*(j+w)/n) for w in (.15,.7) for c in (0,1)]; cv2.line(L,(int(f[0]*16),int(f[1]*16)),(int(f[2]*16),int(f[3]*16)),(1.,.80,.12),7,cv2.LINE_AA,4)
        im[:]=im*(1-k)+L*k; post.put(im,post._card((f'{X-PX:.0f} m',None,84,Y)),B[0]+10,B[1]+165,1.,k)
    for b,c in ((a('on')+ONC+.25,a('nope')),(a('pin'),a('peel'))):
        if b<=t<c: post.put(im,post._card(('slow motion',None,44,WHT)),540,1380,1.,.9*min(1,(t-b)/.2))
Y=post.YEL; _d=F.ov.draw
def draw(im,t): tags(im,t); _d(im,t)
F.ov.draw=draw
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in('sound','finish'): sys.path.insert(0,os.environ.get('SOUND_KIT','sound')); import kit,car_song; kit.attach(F,car_song)
    F.main()
