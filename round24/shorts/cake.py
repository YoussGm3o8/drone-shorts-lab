"""Which drone drops the cake? Logs: data24/cake.json, cake_loop.json (ArduMorph tunes, ArduCopter, own physics for the cake)"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from r24 import *
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data24/')
F=Film('cake',exposure=-.45,spp=7)
HP=.16; ARM=.34; MAP=[0,1,4,5,2,3]
class Log:
    def __init__(s,f):
        d=json.load(open(D+f)); R=d['rows']; t=[r[0] for r in R]; s.c=[]
        for i in range(len(R[0])-1):
            X=[r[1+i] for r in R]; a=np.array([x[:16] for x in X]); on=np.array([x[16]>.5 for x in X]); w=np.zeros((len(X),6)); w[:,MAP]=a[:,7:13]; p=Path(t,ned(a[:,:3]),nedq(a[:,3:7]),w); p.on=on; M=q2m(p.q); C=np.zeros((len(X),3)); q=[]
            for j,x in enumerate(X):
                if on[j]: C[j]=p.p[j]+M[j]@np.array([x[17],-x[18],HP]); q.append(x[3:7])
                else: C[j]=ned(np.array(x[17:20])); q.append(x[20:24] if len(x)>=24 else x[-4:])
            p.cake=Path(t,C,nedq(np.array(q,float))); s.c.append(p)
def frost(n,c): mats.REG[n]=lambda:mats.flat(n,c,.38,Coat_Weight=.35,Coat_Roughness=.2,Subsurface_Weight=.25,Subsurface_Radius=(.012,.006,.004))
frost('pink',(.74,.035,.15)); frost('cream',(.74,.66,.54)); frost('sponge',(.80,.50,.16)); frost('cherry',(.55,.006,.012)); frost('choc',(.10,.032,.012))
for n,c in dict(s_r=(.8,.03,.03),s_y=(.95,.65,.02),s_b=(.03,.25,.85),s_g=(.08,.6,.10),s_w=(.85,.85,.85)).items(): mats.REG[n]=(lambda n,c:lambda:mats.flat(n,c,.35,Coat_Weight=.4))(n,c)
SP=('s_r','s_y','s_b','s_g','s_w')
def swirl(B,m,at,r,h): B.lathe(m,[(r,0),(r*1.02,h*.18),(r*.80,h*.40),(r*.78,h*.46),(r*.55,h*.66),(r*.50,h*.70),(r*.22,h*.9),(0,h)],at=at,seg=14)
def cake(name='cake',seed=1,k=1.):
    """a two layer birthday cake, .105 radius, .13 high without candles. Origin at its foot"""
    root=empty(name); root.rotation_mode='QUATERNION'; B=Builder(); r=np.random.default_rng(seed)
    with B.at(k=k):
        B.lathe('label',[(0,0),(.118,0),(.120,.002),(.118,.004),(0,.004)],seg=48)
        def tier(m,R,z,h): B.lathe(m,[(0,z),(R*.985,z),(R,z+.006),(R,z+h-.012),(R*.985,z+h-.004),(R*.94,z+h),(0,z+h)],seg=64)
        def drip(m,R,z,n):
            for i in range(n):
                a=6.283*i/n+r.uniform(-.06,.06); l=r.uniform(.014,.036); w=r.uniform(.006,.0085); x,y=(R+.0008)*math.cos(a),(R+.0008)*math.sin(a); B.tube(m,[(x*.90,y*.90,z+.0015),(x*.985,y*.985,z-.001),(x*1.012,y*1.012,z-.008),(x*1.012,y*1.012,z-l)],[w*.9,w,w*.95,w*1.1],10)
            B.lathe(m,[(0,z+.0035),(R*.93,z+.0035),(R*.995,z+.0005),(R*1.012,z-.006),(R*1.0,z-.011)],seg=64)
        tier('pink',.105,.004,.068); drip('cream',.105,.072,17); tier('cream',.066,.074,.054); drip('pink',.066,.128,12)
        for R,z,n,m,q in ((.108,.004,26,'cream',.0125),(.070,.0755,20,'pink',.0095)):
            for i in range(n): a=6.283*i/n; swirl(B,m,(R*math.cos(a),R*math.sin(a),z),q,q*1.5)
        for i in range(8):
            a=6.283*i/8; x,y=.052*math.cos(a),.052*math.sin(a); swirl(B,'cream',(x,y,.130),.0115,.014); B.lathe('cherry',[(.0001,0),(.006,.0015),(.0088,.006),(.0082,.011),(.004,.0145),(0,.0135)],at=(x,y,.140),seg=16)
        for i in range(5):
            a=6.283*i/5+.3; x,y=.024*math.cos(a),.024*math.sin(a); m=SP[i%4]; B.cyl('s_w',.0032,.060,(x,y,.160),seg=12)
            for j in range(5): B.cyl(m,.0034,.0055,(x,y,.137+j*.0115),seg=12)
            B.cyl('black',.0006,.008,(x,y,.194),seg=6)
        for i in range(170):
            a=r.uniform(0,6.283); m=SP[r.integers(5)]
            if i<110: z=r.uniform(.016,.050); B.cyl(m,.0014,.0085,(.1058*math.cos(a),.1058*math.sin(a),z),r=(r.uniform(0,180),0,math.degrees(a)),seg=6)
            else: z=r.uniform(.088,.108); B.cyl(m,.0012,.0075,(.0668*math.cos(a),.0668*math.sin(a),z),r=(r.uniform(0,180),0,math.degrees(a)),seg=6)
    B.build(name+'_c',parent=root); return root
def splat(name='splat',seed=3):
    """what is left of it"""
    root=empty(name); r=np.random.default_rng(seed); B=Builder(); n=72; a=np.linspace(0,6.283,n,endpoint=False)
    def blob(m,R,h,sd,k=1.):
        q=np.random.default_rng(sd); w=1+sum(np.sin(a*j+q.random()*6.28)*.20/j**.55 for j in (2,3,5,7,11,17)); B.loft(m,[[(R*f*w[i]**(1+.6*g)*math.cos(a[i]),R*f*w[i]**(1+.6*g)*math.sin(a[i]),h*z) for i in range(n)] for f,z,g in ((1,0,1),(1.03,.12,1),(.95,.35,.8),(.72,.6,.4),(.4,.85,.1),(.05,1,0))])
    blob('cream',.27,.018,1); blob('pink',.21,.042,2); 
    for i in range(26):
        q=r.uniform(0,6.283); d=.24*r.random()**.6; s=r.uniform(.018,.055); m='sponge' if i%5<3 else ('pink' if i%5==3 else 'cream'); B.box(m,(s,s*r.uniform(.6,1),s*r.uniform(.45,.9)),(d*math.cos(q),d*math.sin(q),.030+.05*(1-d/.24)*r.random()+s*.2),tuple(r.uniform(-40,40,3)),bevel=s*.17,seg=3)
    for i in range(5): q=r.uniform(0,6.283); d=r.uniform(.02,.24); B.cyl(SP[i%4],.0036,.06,(d*math.cos(q),d*math.sin(q),.055),r=(80,r.uniform(-15,15),r.uniform(0,360)),seg=12)
    for i in range(7): q=r.uniform(0,6.283); d=r.uniform(.08,.34); B.lathe('cherry',[(0,0),(.006,.0015),(.0088,.006),(.0082,.011),(.004,.0145),(0,.0135)],at=(d*math.cos(q),d*math.sin(q),.03*(1-d/.36)+.004),seg=16)
    for i in range(140): q=r.uniform(0,6.283); d=.05+abs(r.normal(0,.2)); B.cyl(SP[i%5],.0016,.009,(d*math.cos(q),d*math.sin(q),max(.0016,.040*(1-d/.27))),r=(88,0,r.uniform(0,360)),seg=6)
    B.build(name+'_c',parent=root,smooth=50); return root
class Hexa:
    def __init__(s,name,col,cant=0.):
        s.c=C=craft.quad(name,arm=ARM,prop_r=.14,accent='p_white',n=6,blades=3,gps=False); s.root=C.root; recolor(C.root,carbon=col,prop_o=col,prop_m='p_grey'); s.tilt=[]
        for i,o in enumerate(C.spin):
            if cant:
                e=empty(f'{name}_t{i}',C.root); a=[-90,90,-30,150,30,-150][i]; e.rotation_mode='QUATERNION'; e.location=o.location; o.location=(0,0,0); o.parent=e; e.rotation_quaternion=Quaternion((math.cos(math.radians(a)),math.sin(math.radians(a)),0),cant*(1 if i in(0,3,4) else -1))
        B=Builder()
        for a in (45,135,-45,-135): x,y=.05*math.cos(math.radians(a)),.047*math.sin(math.radians(a)); B.cyl('alu',.004,.118,(x*1.25,y*1.25,.098),seg=12)
        B.lathe('p_white',[(0,HP-.010),(.17,HP-.010),(.200,HP-.004),(.208,HP+.004),(.205,HP+.005),(.196,HP-.0005),(.17,HP-.0008),(0,HP-.0008)],seg=72); B.lathe(col,[(.2085,HP+.0035),(.2105,HP+.0055),(.2085,HP+.0075),(.2055,HP+.0055)],seg=72); B.build(name+'_plate',parent=C.root)
    def pose(s,P,t,d=(0,0,0),spin=True):
        C=s.c; C.pose(P.pos(t)+V(d),P.quat(t),[a*k for a,k in zip(P.turns(t),C.cw)])
def put(o,p,q): o.location=p; o.rotation_quaternion=q
L=Log('cake_loop.json').c[0]; O,B0=Log('cake.json').c
DO,DB=V((-.55-1.3,.10,0)),V((.55+1.3,-.10,0))       # staged: the two fly closer together than in the log
def air(S,loop=False):
    places.airstrip(sun=(212,30),clouds='fair',sun_e=21); bpy.data.objects['soil'].data.materials[0]=mats.ground('soilg','dirt',tint=(.42,.62,.20)); world.trees('tr',np.array([[x,y,0] for x,y in ((-13,2),(-15,14),(-12.5,27),(-16,40),(-13,55),(13,8),(15.5,20),(12.5,34),(14,48),(16,61),(-14,68),(12,74))],float),H=(5,9)); S.o=Hexa('o','p_orange'); S.ko=cake('ko')
@F.scene('two')
def two(S):
    air(S); S.b=Hexa('b','p_blue',math.radians(32)); S.kb=cake('kb'); S.sp=splat(); S.sp.location=(B0.cake.pos(16.72)+DB)*1.; S.sp.location.z=.0
    p=np.array(S.sp.location); S.d=[fx.Debris('dp','pink',floor=0.,seed=3).add(16.69,p+(0,0,.03),(.3,1.6,2.0),1.6,70,(.008,.035),(.12,.12,.04)),fx.Debris('ds','sponge',floor=0.,seed=4).add(16.69,p+(0,0,.03),(.3,1.5,2.4),1.7,60,(.008,.040),(.12,.12,.04)),fx.Debris('dc','cream',floor=0.,seed=5).add(16.69,p+(0,0,.03),(.2,1.3,1.8),1.9,90,(.004,.022),(.12,.12,.04))]
    world.haze(1400)
def pair(S,t,tb=None,o=True,b=True):
    S.o.pose(O,t,DO); put(S.ko,O.cake.pos(t)+DO,O.cake.quat(t)); tb=t if tb is None else tb; S.b.pose(B0,tb,DB); z=B0.cake.pos(tb); hit=tb>=16.69; put(S.kb,z+DB,B0.cake.quat(tb)); show(S.kb,b and not hit); show(S.b,b); show(S.o,o); show(S.ko,o); show(S.sp,hit); u=ease(tb,16.68,16.80,.35,1); S.sp.scale=(u,u,1/u**.7); [d.at(tb) for d in S.d]
@F.scene('solo')
def solo(S): air(S); world.haze(1400)
def hit(q): return q>=16.69
def one(S,P,t,d=V((0,0,0))): S.o.pose(P,t,d); put(S.ko,P.cake.pos(t)+d,P.cake.quat(t)); return P.pos(t)+d
def body(P,t,v,d=V((0,0,0))): return P.pos(t)+d+P.quat(t)@V(v)
LD=V((-1.3,0,0))
@F.shot(.9,'solo',exposure=.1)
def hook(S,t):
    q=lerp(16.47,16.88,t/.9); p=one(S,L,q,LD); a=body(L,q,(0,0,.17),LD); cam(p+V((-.62+.1*t,-.42,-.78)),a,46,focus=a,fstop=8,t=t,held=.6)
@F.shot(1.1,'two')
def both(S,t):
    q=lerp(14.6,15.15,t/1.1); pair(S,q); m=(O.pos(q)+DO+B0.pos(q)+DB)/2; cam(m+V((-1.45,1.75-.2*t,.80)),m+V((-.20,.12,.13)),50,focus=m+V((0,.1,.1)),fstop=8,t=t,held=.8)
@F.shot(1.2,'two')
def leans(S,t):
    q=lerp(15.12,15.95,t/1.2); pair(S,q,15.0,b=False); p=O.pos(q)+DO; cam(p+V((-1.35,.55-.35*t,.30)),p+V((0,.05,.10)),44,focus=p,fstop=6,t=t,held=.8)
@F.shot(1.0,'two')
def slide(S,t):
    q=lerp(15.12,15.99,t/1.0); pair(S,14.6,q,o=False); c=B0.cake.pos(q)+DB; p=B0.pos(q)+DB; k=ease(q,15.6,15.95); cam(p+V((-1.15,-.75,.42-.1*t)),p.lerp(c,.35+.4*k)+V((0,0,.05)),46,focus=c,fstop=6,t=t,held=.8)
@F.shot(1.1,'two')
def drop(S,t):
    q=16.46+.5*t; pair(S,14.6,q,o=False); e=V(S.sp.location); c=B0.cake.pos(q)+DB; cam(e+V((-.40,.95,.24)),V((e.x,e.y,max(.10,.9*c.z) if not hit(q) else .10)),lerp(36,52,ease(t,.1,.5)),focus=e+V((0,0,.05)),fstop=8,t=t,held=.5,hits=[(.46,.8)])
@F.shot(2.2,'solo')
def onboard(S,t):
    q=lerp(22.55,24.05,t/2.2); one(S,O,q,DO); e=body(O,q,(.25,1.02,.34),DO); a=body(O,q,(0,0,.16),DO); u=O.quat(q)@V((0,0,1)); d=(a-e).normalized(); r=d.cross(V((0,0,1))).normalized(); up=r.cross(d); cam(e,a,62,focus=body(O,q,(0,0,.22),DO),fstop=9,roll=ROLL*math.degrees(math.atan2(u.dot(r),u.dot(up)))*ease(t,.45,1.15),t=t,held=.3)
ROLL=-1
@F.shot(2.2,'solo')
def fast(S,t):
    q=lerp(23.75,25.55,t/2.2); p=one(S,O,q,DO); k=ease(t,0,2.2); cam(p+V((-1.45-.2*k,lerp(-1.6,1.1,k),-.02)),p+V((0,-.12,.02)),54,focus=p,fstop=7,t=t,held=1.2)
@F.shot(1.5,'solo')
def climb(S,t):
    q=lerp(14.3,15.75,t/1.5); p=one(S,L,q,LD); cam(p+V((-.95,.85,-.35+.35*t)),p+V((0,0,.08)),48,focus=p,fstop=7,t=t,held=.8)
@F.shot(1.3,'solo')
def loopa(S,t):
    q=lerp(15.72,16.45,t/1.3); p=one(S,L,q,LD); cam(p+V((-1.55,.25,.05)),p+V((0,0,.03)),46,focus=p,fstop=8,t=t,held=.8)
@F.shot(1.4,'solo')
def loopb(S,t):
    q=lerp(16.25,16.95,t/1.4); one(S,L,q,LD); e=body(L,q,(.22,1.02,.36),LD); a=body(L,q,(0,0,.17),LD); u=L.quat(q)@V((0,0,1)); d=(a-e).normalized(); r=d.cross(V((0,0,1))).normalized(); up=r.cross(d); cam(e,a,66,focus=body(L,q,(0,0,.22),LD),fstop=9,roll=ROLL*math.degrees(math.atan2(u.dot(r),u.dot(up))),t=t,held=.2)
@F.shot(1.2,'solo')
def loopc(S,t):
    q=lerp(16.8,17.75,t/1.2); p=one(S,L,q,LD); cam(p+V((-.8,1.05,-.75)),p+V((0,0,.05)),50,focus=p,fstop=7,t=t,held=.8)
EAVE=52.86; TA=math.tan(math.radians(24)); SHX=1.25
@mat
def redtin(): return mats.paint('redtin',(.55,.035,.02),.42,wear=.35,dust=.35,scuff=.4,under=(.30,.27,.25),size=1.2,edge=.002)
@mat
def boards(): return mats.paint('boards',(.16,.30,.33),.75,wear=.55,dust=.4,scuff=.6,under=(.42,.30,.18),under_metal=0,size=.8,edge=.003)
def shed():
    B=Builder(); h=lambda y:1.432+TA*(y-53.10); W=1.55
    for i in range(62):                      # corrugated roof
        pass
    n=248; xs=np.linspace(-W,W,n); z=.012*np.cos(xs*2*math.pi/.076); v=[]; f=[]
    for y in (EAVE,EAVE+2.4):
        for x,q in zip(xs,z): v.append((SHX+x,y,h(y)-.014+q))
    for y in (EAVE,EAVE+2.4):
        for x,q in zip(xs,z): v.append((SHX+x,y,h(y)-.017+q))
    f=[(i,i+1,n+i+1,n+i) for i in range(n-1)]+[(2*n+i+1,2*n+i,3*n+i,3*n+i+1) for i in range(n-1)]+[(i+1,i,2*n+i,2*n+i+1) for i in range(n-1)]; geo.obj('roof',geo.mesh('roof',v,f,'redtin',60))
    for i in range(18): w=.155; x=SHX-W+.12+w*i+w/2; B.box('boards',(w-.008,.022,h(EAVE)-.06),(x,EAVE+.18,(h(EAVE)-.06)/2),bevel=.003)
    for s in (-1,1):
        for i in range(13): y=EAVE+.2+.155*i+.07; B.box('boards',(.022,.147,h(y)-.04),(SHX+s*(W-.12),y,(h(y)-.04)/2),bevel=.003)
    B.box('p_white',(.70,.03,1.0),(SHX+.75,EAVE+.166,.52),bevel=.004); B.box('boards',(.62,.03,.92),(SHX+.75,EAVE+.158,.52),bevel=.004); B.cyl('steel',.018,.03,(SHX+.50,EAVE+.13,.52),'y',20,.004); B.box('p_white',(3.1,.02,.09),(SHX,EAVE+.02,h(EAVE)-.075),bevel=.003); B.build('shed')
@F.scene('roof')
def roof(S): air(S); shed(); world.haze(1400)
@F.shot(1.2,'roof')
def parked(S,t):
    q=lerp(28.75,29.42,t/1.2); p=one(S,L,q); cam(V((SHX-1.05,EAVE-1.75,1.55)),V((SHX,53.0,1.68)),50,focus=p,fstop=6,t=t,held=.7,hits=[(1.0,.5)])
@F.shot(1.1,'roof')
def slope(S,t):
    q=lerp(29.40,29.77,t/1.1); p=one(S,L,q); cam(V((SHX-1.55,EAVE-.35,1.72)),V((SHX,EAVE+.02,1.70)),44,focus=p,fstop=6,t=t,held=.7)
@F.shot(1.0,'roof')
def gone(S,t):
    q=lerp(29.60,29.98,t/1.0); one(S,L,q); c=L.cake.pos(q); n=c+L.cake.quat(q)@V((0,0,.07)); e=V((SHX+.10,EAVE-.54,1.02)); cam(e,n,56,focus=(n-e).length*.85,fstop=8,t=t,held=.5)
F.text(-.2,.9,"Don't drop\nthe *cake.*",hook=True); F.text(.9,2.0,'Which one\n*drops* it?'); s=F.start
F.text(s('leans'),s('slide'),'This one *leans.*'); F.text(s('slide'),s('slide')+1.0,'This one\nstays *flat.*'); F.text(s('onboard')+.1,s('fast'),'But *leaning*\nholds it on.'); F.text(s('fast'),s('climb'),'*Faster?*',y=330); F.number(s('fast')+.1,s('climb'),lambda t:f'{O.kmh(lerp(23.75,25.55,(t-F.start("fast"))/2.2)):.0f}','km/h',y=1270)
F.text(s('loopa'),s('loopa')+1.2,'*Upside down?!*'); F.text(s('parked'),s('slope'),'Then it *parked.*',y=315); F.text(s('slope'),s('gone'),'On a *slope.*',y=315)
MAPT=dict(hook=(L,16.47,16.88),both=(O,14.6,15.15),leans=(O,15.12,15.95),slide=(B0,15.12,15.99),drop=(B0,16.46,17.01),onboard=(O,22.55,24.05),fast=(O,23.75,25.55),climb=(L,14.3,15.75),loopa=(L,15.72,16.45),loopb=(L,16.25,16.95),loopc=(L,16.8,17.75),parked=(L,28.75,29.42),slope=(L,29.40,29.77),gone=(L,29.60,29.98))
def snd(m):
    ts=np.arange(0,F.dur,1/60.); R=[]; G=[]; SP=[]
    lev=dict(hook=.7,both=.55,leans=.5,slide=.5,drop=.10,onboard=.5,fast=.6,climb=.55,loopa=.55,loopb=.5,loopc=.5,parked=.45,slope=.3,gone=.05)
    for t in ts:
        x,_=F.at(int(t*30)); P,a,b=MAPT[x.name]; u=(t-F.start(x.name))/x.dur; q=lerp(a,b,u); k=max(.62,(b-a)/x.dur); R.append(P.rot(q)/6.283*k); G.append(lev[x.name]*(1-.0*u)); SP.append(P.kmh(q)/3.6)
    m.motors(ts,np.array(R),np.array(G),blades=3); m.air(ts,np.array(SP),.55); st=F.start
    for n in ('both','leans','slide','onboard','fast','loopb','loopc','parked'): m.whoosh(st(n),.28,.5)
    m.hit('thud',.02,.55,boomy=.7); m.whoosh(.42,.6,.9); m.hit('metal',.62,.18,boomy=0)
    h=st('drop')+.46; m.whoosh(h,.5,.9,peak=.9); m.hit('splash',h,.55,boomy=.0); m.hit('thud',h+.005,1.0,boomy=.8); m.pop(st('both')+.02,.2); m.tick(st('slide')+.62,.4)
    m.whoosh(st('fast')+1.0,.5,1.2); m.riser(st('loopa')+.05,1.45,.35); m.hit('thud',st('loopa')+.05,.5,boomy=.7); m.whoosh(st('loopb')+.5,.5,1.0)
    m.hit('metal',st('parked')+1.0,.35,boomy=.2); m.whoosh(st('gone')+.95,.6,.9,peak=.95); m.hit('splash',F.dur-.07,.4,boomy=0)
    m.music(st('leans'),hush=(st('climb')+.15,st('loopa')+.05),hits=[h],mood='sneaky')
F.sound=snd
if __name__=='__main__': F.main()
