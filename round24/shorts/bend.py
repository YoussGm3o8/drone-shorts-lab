"""How far can you bend a drone? Log: data24/snap_0_3.json (1.3 kg quad, one arm folds down in flight, keeps the ArduMorph settings of the straight drone)"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from r24 import *
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data24/')
F=Film('bend',exposure=-.85,spp=6)
_d=json.load(open(D+'snap_0_3.json')); _n=len(_d['p'])//3; _q=np.array(_d['q']).reshape(-1,4)[:,[3,0,1,2]]
L=Path(_d['t0']+_d['dt']*np.arange(_n),np.array(_d['p']).reshape(-1,3)+np.array([0,0,.10]),_q,np.stack([_d['ch'][f'm{i}'] for i in (1,2,3,4)],1),bend=_d['ch']['bend'])
P_('bod',(.88,.17,.006),rough=.22,wear=.05,dust=.04,scuff=.1); P_('armc',(.012,.030,.05),wear=.10,dust=.05); P_('bel',(.95,.62,.006),rough=.4,wear=.03,dust=.05,scuff=.1); P_('bel2',(.03,.03,.03),rough=.5,wear=.02); P_('bprop',(.01,.42,.50),wear=.05,dust=.03); P_('btip',(.95,.62,.006),wear=.03); P_('hatb',(.012,.012,.014),rough=.7,coat=0,wear=.05); P_('scarf',(.62,.012,.02),rough=.85,coat=0,wear=.02); P_('scarf2',(.85,.85,.80),rough=.85,coat=0,wear=.02); P_('carrot',(.90,.24,.01),rough=.5,coat=.1,wear=.05); P_('coal',(.012,.012,.012),rough=.5,wear=.1); P_('stick',(.10,.055,.03),rough=.9,coat=0)
mats.REG['eyew']=lambda:mats.flat('eyew',(.85,.86,.88),.12,Coat_Weight=1.); mats.REG['eyeb']=lambda:mats.flat('eyeb',(.004,.004,.006),.03,Coat_Weight=1.); mats.REG['snowc']=lambda:mats.flat('snowc',(.84,.88,.94),.75,Subsurface_Weight=.25,Subsurface_Scale=.03)
HG,AL=.060,.19; from r21.craft import prop
class Bendy:
    def __init__(s):
        s.root=empty('dr'); s.root.rotation_mode='QUATERNION'; B=Builder(); s.pr=[]
        # body: a fat rounded shell with two camera eyes, battery on top
        B.loft('bod',[[(x+.0,(.046*k)*math.copysign(abs(math.cos(a))**.6,math.cos(a)),-.002+(.031*k)*math.copysign(abs(math.sin(a))**.7,math.sin(a))) for a in np.linspace(0,6.2832,40,endpoint=False)] for x,k in ((-.098,.35),(-.094,.62),(-.084,.82),(-.066,.95),(-.03,1.),(.03,1.),(.066,.96),(.084,.84),(.094,.66),(.098,.40))])
        B.box('lipo',(.098,.046,.034),(-.010,0,.044),bevel=.006); B.box('strap',(.018,.050,.0362),(-.010,0,.044),bevel=.004); B.box('bel',(.040,.0465,.0345),(-.040,0,.044),bevel=.006); B.tube('wirer',[(-.058,.008,.040),(-.078,.012,.044),(-.088,.012,.030),(-.080,.012,.018)],.0032,8); B.tube('wireb',[(-.058,-.006,.040),(-.080,-.006,.046),(-.092,-.008,.030),(-.082,-.010,.018)],.0032,8)
        for y in (.021,-.021): B.lathe('eyew',[(0,-.010),(.0165,-.008),(.0185,.0),(.0170,.006),(.0145,.0075)],at=(.094,y,.006),axis='x',seg=36); B.lathe('eyeb',[(.0145,.0070),(.0125,.0105),(.007,.0130),(0,.0138)],at=(.094,y,.006),axis='x',seg=36)
        for x in (.045,-.045):
            for y in (.040,-.040): B.tube('armc',[(x,y,-.022),(x*1.15,y*1.35,-.060)],.0045,8); 
        for y in (.054,-.054): B.tube('bel2',[(-.080,y,-.062),(.080,y,-.062)],.0060,10)
        s2=math.sqrt(.5); dirs=[(s2,-s2),(-s2,s2),(s2,s2),(-s2,-s2)]; cw=(1,1,-1,-1); sgn=[-1,-1,1,1]
        for i,(dx,dy) in enumerate(dirs):
            a=math.degrees(math.atan2(dy,dx))
            if i:
                with B.at(r=(0,0,a)): B.cyl('armc',.0092,.215,(.142,0,0),'x',20); B.cyl('bod',.0135,.030,(.060,0,0),'x',20,bevel=.003); s.motor(B,.25)
                P=(dx*.25,dy*.25,.030)
        B.build('body',parent=s.root); s.arm0=empty('a0',s.root); s.arm0.rotation_euler=(0,0,-math.pi/4)
        B=Builder(); B.cyl('bod',.0145,.030,(.030,0,0),'x',24,bevel=.003); B.build('stub',parent=s.arm0); s.arm=empty('arm',s.arm0); s.arm.location=(HG,0,0)
        B=Builder(); B.cyl('armc',.0092,.130,(.118,0,0),'x',20); B.cyl('bod',.0145,.022,(.045,0,0),'x',24,bevel=.003); s.motor(B,AL); B.build('arm1',parent=s.arm); s.rg=[]; NR=13
        for k in range(NR): B=Builder(); m='bel' if k%2==0 else 'bel2'; r=.0190 if k%2==0 else .0155; B.lathe(m,[(0,-.0045),(r*.8,-.0045),(r,-.0016),(r,.0016),(r*.8,.0045),(0,.0045)],axis='x',seg=36); o=B.build('ring',parent=s.arm0); s.rg.append(o)
        for i,(dx,dy) in enumerate(dirs):
            B=Builder(); prop(B,.0889,'bprop',cw[i]*-1,3,'btip'); B.lathe('steel',[(.006,.0),(.006,.006),(.003,.010),(0,.011)],seg=16); o=B.build('prop',parent=s.arm if i==0 else s.root); o.location=(AL,0,.034) if i==0 else (dx*.25,dy*.25,.034); s.pr.append((o,-cw[i]*-1))
    def motor(s,B,x): B.cyl('bel2',.0155,.007,(x,0,.007),seg=28,bevel=.001); B.cyl('copper',.0125,.010,(x,0,.014),seg=24); B.cyl('steel',.0150,.0125,(x,0,.0235),seg=32,bevel=.002); B.cyl('bod',.0152,.003,(x,0,.026),seg=32); B.cyl('steel',.0025,.012,(x,0,.034),seg=10)
    def pose(s,q):
        s.root.location=L.pos(q); s.root.rotation_quaternion=L.quat(q); b=math.radians(L.get('bend',q)); s.arm.rotation_euler=(0,b,0); w=L.turns(q); N=len(s.rg); A=V((.042,0,0)); C=V((HG,0,0)); E=C+V((math.cos(b),0,-math.sin(b)))*.036; H=C+(V((-1,0,0))+V((math.cos(b),0,-math.sin(b))))*.0
        for k,o in enumerate(s.rg): u=(k+.5)/N; o.location=A*(1-u)**2+C*(2*u*(1-u))+E*u*u; o.rotation_euler=(0,b*u,0)
        for i,(o,sg) in enumerate(s.pr): o.rotation_euler=(0,0,sg*float(w[i])+i)
        return s.root.location.copy()
    def joint(s,q): return L.pos(q)+L.quat(q)@V((.055,-.055,-.015))
    def tip(s,q): b=math.radians(L.get('bend',q)); r=(HG+AL*math.cos(b))*math.sqrt(.5); return L.pos(q)+L.quat(q)@V((r,-r,-AL*math.sin(b)))
SM=V((-5.86,13.72,0)); TH=77.695
def blob(B,mat,r,at,seed,n=40,sq=.9):
    rg=np.random.default_rng(seed); K=rg.normal(size=(7,3))*3; ph=rg.random(7)*6; v=[];f=[]
    for i in range(n+1):
        for j in range(2*n):
            a,b=math.pi*i/n,math.pi*j/n; d=np.array((math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a))); k=1+.018*sum(math.sin(x+p) for x,p in zip(K@d,ph)); v.append((at[0]+d[0]*r*k,at[1]+d[1]*r*k,at[2]+d[2]*r*k*sq))
    for i in range(n):
        for j in range(2*n): f.append((i*2*n+j,(i+1)*2*n+j,(i+1)*2*n+(j+1)%(2*n),i*2*n+(j+1)%(2*n)))
    B.add(mat,v,f)
class Snowman:
    """1.6 m, looks along the direction 'face' (degrees)"""
    def __init__(s,face=-62):
        s.f=face; s.base=empty('sb'); s.base.location=SM; s.base.rotation_euler=(0,0,math.radians(face)); B=Builder(); blob(B,'snowc',.44,(0,0,.34),1); B.build('b0',parent=s.base)
        s.mid=empty('sm',s.base); B=Builder(); blob(B,'snowc',.32,(0,0,.92),2)
        for z in (.80,.93,1.05): B.lathe('coal',[(0,-.03),(.026,-.01),(.022,.012),(0,.018)],at=(.318-abs(z-.92)*.25,0,z),axis='x',seg=10)
        for y in (1,-1): B.tube('stick',[(0,y*.26,1.00),(.05,y*.52,1.14),(.03,y*.74,1.30)],.014,8); B.tube('stick',[(.045,y*.60,1.19),(.12,y*.70,1.22)],.008,6); B.tube('stick',[(.04,y*.66,1.24),(-.03,y*.74,1.21)],.007,6)
        B.build('b1',parent=s.mid)
        s.sc=empty('ss',s.base); B=Builder(); n=48; 
        for k,m in ((0,'scarf'),): B.tube(m,[(.205*math.cos(a),.205*math.sin(a),1.165+.012*math.sin(2*a)) for a in np.linspace(0,6.2832,n)],.045,12)
        B.loft('scarf',[[(.215+dx,.10+w*.055,z),(.215+dx,.10-w*.055,z),(.245+dx,.10-w*.055,z),(.245+dx,.10+w*.055,z)] for z,dx,w in ((1.17,-.02,.8),(1.05,.06,1),(.92,.095,1.05),(.80,.10,1.1))]); [B.box('scarf2',(.036,.122,.022),(.228+dx,.10,z),bevel=.004) for z,dx in ((1.02,.068),(.86,.098))]
        B.build('b2',parent=s.sc)
        s.head=empty('sh'); s.head.rotation_mode='QUATERNION'; B=Builder(); blob(B,'snowc',.215,(0,0,0),3,sq=.95); B.lathe('carrot',[(0,-.03),(.036,-.02),(.034,.03),(.022,.12),(.010,.19),(0,.21)],at=(.19,0,-.01),axis='x',seg=18)
        for y in (.075,-.075): B.lathe('coal',[(0,-.03),(.027,-.01),(.022,.012),(0,.018)],at=(.196,y,.075),axis='x',seg=12)
        for a in np.linspace(-.62,.62,6): y=.125*math.sin(a); z=-.045-.055*math.cos(a)-.01; B.lathe('coal',[(0,-.02),(.015,-.005),(.012,.008),(0,.012)],at=(math.sqrt(max(.01,.212**2-y*y-z*z)),y,z),axis='x',seg=10)
        B.build('b3',parent=s.head)
        s.hat=empty('hat'); s.hat.rotation_mode='QUATERNION'; B=Builder(); B.lathe('hatb',[(0,-.006),(.200,-.006),(.206,0),(.200,.006),(.135,.010),(.130,.02),(.128,.20),(.120,.208),(0,.208)],seg=48); B.lathe('scarf',[(.1315,.016),(.1335,.018),(.1335,.052),(.1305,.054)],seg=48); B.build('b4',parent=s.hat)
    def at(s,q):
        R=Quaternion((0,0,1),math.radians(s.f)); h0=SM+V((0,0,1.36)); a=max(0.,q-TH-.03)
        show(s.mid,q<TH); show(s.sc,q<TH+.0)
        v=V((-1.0,-1.9,2.1)); w=V((1,.35,.2)).normalized(); fl=.17; tl=(2.1+math.sqrt(2.1**2+19.6*(h0.z-fl)))/9.8; b=min(a,tl); p=h0+v*b-V((0,0,4.9*b*b)); sl=.30*(1-math.exp(-(a-tl)*4)) if a>tl else 0; p+=V((-.4,-.8,0)).normalized()*sl; s.head.location=p; 
        c=L.pos(min(q,TH-.06))-h0; yaw=math.atan2(c.y,c.x); R=R.slerp(Quaternion((0,0,1),yaw)@Quaternion((0,1,0),-cl(math.atan2(c.z,math.hypot(c.x,c.y)),-.1,.35)),ease(q,63.,64.,0,1)); s.head.rotation_quaternion=Quaternion(w,2.4*b+sl/.2)@R if a>0 else R
        # the hat comes down on the drone
        g0=h0+V((0,0,.175)); T=.74; e=HAT; b=min(a/T,1); vz=(e.z-g0.z+4.9*T*T)/T; x=b*T; s.hat.location=V((lerp(g0.x,e.x,b),lerp(g0.y,e.y,b),g0.z+vz*x-4.9*x*x)); s.hat.rotation_quaternion=Quaternion(V((.6,-.7,.2)).normalized(),(6.2832)*b+.22*b)@Quaternion((0,1,0),.10*(1-b))
HAT=L.pos(78.6)+V((-.005,0,.082))
@F.scene('snow')
def snow(S):
    places.snowfield(sun=(8,24),clouds='fair'); S.d=Bendy(); S.s=Snowman(); S.fall=fx.Fall('snow',1500); S.p=fx.Dust('pow',(.80,.84,.92),wind=(.1,0,0),dens=1.); S.b=fx.Debris('chunk','snowc',floor=.02,k=.25,bounce=.12,seed=5); c=SM+V((0,0,.92)); vv=np.array((-3.,-3.6,.6))
    S.b.add(TH,c,vv,1.7,240,(.012,.10),(.5,.5,.5)); S.b.add(TH,c,(0,0,2.0),1.6,120,(.01,.06),(.5,.5,.5)); S.b.add(77.85,(-6.25,13.0,.04),(-.8,-1.6,1.6),1.1,120,(.006,.04),(.3,.3,.05))
    S.p.add(TH,c,vv*.6,26,1.2,(.12,.55),(.4,1.3),(.5,.5,.5),a=.16); S.p.add(77.85,(-6.25,13.0,.08),(-.4,-1.2,1.0),22,.9,(.08,.5),(.4,1.3),(.3,.3,.05),a=.16)
def pose(S,q): S.d.pose(q); S.s.at(q); S.fall.at(q); S.p.at(q); S.b.at(q); return L.pos(q)
def g(e,a,fov=50,**k): cam(V(e),V(a),fov,**{**dict(focus=(V(a)-V(e)).length,fstop=9),**k})
@F.shot(.95,'snow')
def hook(S,t):
    q=lerp(60.60,60.98,ease(t,0,.95)) if False else 60.60+.42*t; c=pose(S,q); g(c+V((.47-.03*t,.36,.10)),c+V((.05,.03,.02)),52,t=t,held=.5,fstop=7,hits=[(.35,.8)])
@F.shot(1.05,'snow')
def jerk(S,t):
    q=60.86+1.25*t; c=pose(S,q); g(c+V((.66,-.48,-.05)),c+V((0,0,.06)),52,t=t,held=.6,hits=[(.0,.6)])
@F.shot(1.6,'snow')
def a30(S,t):
    q=54.55+.95*t; c=pose(S,q); g(c+V((.62,.10+.03*t,.16)),c+V((0,.0,.06)),54,t=t,held=.5,hits=[(.25,.4)])
@F.shot(1.7,'snow')
def a60(S,t):
    q=57.55+1.05*t; c=pose(S,q); g(c+V((.60,.38,-.03)),c+V((.0,.0,.05)),54,t=t,held=.5,hits=[(.25,.5)])
@F.shot(2.1,'snow')
def a90(S,t):
    q=60.62+1.35*t; c=pose(S,q); g(c+V((.72,-.30,.0)),c+V((0,0,.07)),52,t=t,held=.5,hits=[(.14,.6)])
@F.shot(1.5,'snow')
def go(S,t):
    q=65.15+1.15*t; c=pose(S,q); g(c+V((.55,-.95+.1*t,.10)),c+V((-.10,.3,.05)),56,t=t,held=.9)
@F.shot(1.1,'snow')
def back(S,t):
    q=69.35+1.0*t; c=pose(S,q); g(V((.80,1.15,3.0)),c+V((0,0,.08)),46,t=t,held=.8)
@F.shot(1.25,'snow')
def j100(S,t):
    q=71.95+.55*t; c=pose(S,q); j=S.d.joint(q); g(j+V((.27,.17,.04)),j+V((-.01,-.01,-.03)),50,t=t,held=.35,fstop=8)
@F.shot(1.25,'snow')
def slide(S,t):
    q=73.75+1.12*t; c=pose(S,q); g(c+V((.45-.1*t,-.90,-.10)),c+V((-.05,0,.05)),54,t=t,held=1.0)
@F.shot(.55,'snow')
def j108(S,t):
    q=75.12+.5*t; c=pose(S,q); j=S.d.joint(q); g(j+V((.24,-.22,.02)),j+V((0,0,-.03)),52,t=t,held=.9,fstop=8,hits=[(.18,1.)])
@F.shot(1.45,'snow')
def spin(S,t):
    q=76.90+.72*t/1.45; c=pose(S,q); e=SM+V((-2.5,.10,1.60)); f_=(c-e).normalized(); h_=(SM+V((0,0,1.40))-e).normalized(); g(e,e+(f_*.5+h_*.5)*4,46,focus=4,fstop=9,t=t,held=.7)
@F.shot(1.5,'snow')
def hit(S,t):
    q=77.57+.22*t+.12*max(t-.6,0.)**1.5; c=pose(S,q); g(SM+V((2.15,-1.75,.62)),SM+V((-.05,-.1,.92)),58,t=t,held=.8,hits=[(.57,1.5)])
@F.shot(1.0,'snow')
def hit2(S,t):
    q=77.78+.80*t; c=pose(S,q); g(V((-5.0,11.35,.35)),V((-6.05,13.1,.60)),60,t=t,held=.8,hits=[(.08,1.)])
@F.shot(1.8,'snow')
def end(S,t):
    q=78.26+.22*t; c=pose(S,q); g(c+V((.52,-.62,.20)).lerp(V((.42,-.52,.15)),ease(t,0,1.6)),c+V((0,0,.10)),58,t=t,held=.4)
s=F.start
def snd(m):
    M=[('hook',60.60,.42),('jerk',60.86,1.25),('a30',54.55,.95),('a60',57.55,1.05),('a90',60.62,1.35),('go',65.15,1.15),('back',69.35,1.),('j100',71.95,.55),('slide',73.75,1.12),('j108',75.12,.5),('spin',76.90,.4966),('hit',77.57,.25),('hit2',77.78,.8),('end',78.26,.22)]
    ts=np.arange(0,F.dur,.02); r=[]; G=[]; P=[]
    for t in ts:
        n,a,k=[x for x in M if s(x[0])<=t+1e-6][-1]; q=a+k*(t-s(n)); f={'hit':.5,'hook':1.,'j100':.8}.get(n,1.); r.append(L.rot(q)/6.2832*f); G.append({'hook':.42,'jerk':.40,'spin':.30,'hit':.22,'hit2':.25,'end':.05,'back':.38,'go':.38,'j100':.22}.get(n,.36))
    m.motors(ts,np.array(r),np.array(G),0,blades=3)
    for n,d,g_ in (('hook',.10,.8),('a30',.15,.45),('a60',.15,.6),('a90',.08,.6),('j108',.16,1.)): m.hit('wood',s(n)+d,g_,boomy=.4); m.hit('metal',s(n)+d+.15,g_*.35)
    for k in range(5): m.hit('wood',s('j100')+.36+.11*k,.16+.04*k)
    m.whoosh(s('jerk')+.2,.4,.5); m.whoosh(s('go')+.5,.4,.8); m.whoosh(s('back')+.75,.8,.6); m.whoosh(s('slide')+.7,.4,.9); m.whoosh(s('spin')+1.25,.9,1.1); H=s('hit')+.57
    m.hit('thud',H,1.,boomy=.9); m.hit('box',H+.01,.8); m.hit('splash',H+.04,.35); m.hit('wood',H+.03,.4); m.hit('thud',s('hit2')+.08,.7,boomy=.6); m.hit('splash',s('hit2')+.1,.22); m.hit('thud',s('hit2')+.8,.25)
    m.pop(s('end')+.86,.55); m.hit('box',s('end')+.85,.4); m.riser(s('spin')+1.4,1.35,.35); m.riser(F.dur-.02,.8,.22)
    m.music(s('a90')+.08,hush=(s('j100')+.05,H-.02),hits=[H],end=F.dur,mood='sneaky'); m.room='open'
F.sound=snd
F.text(-.2,.93,'I *bent* its arm.',y=330,size=112); F.text(s('jerk')+.02,s('a30')-.02,'Can it still *fly?*',y=430)
deg=lambda n0:(lambda t:f'{L.get("bend",Q(t)):.0f}°')
def Q(t):
    nm=max((n for n in ('a30','a60','a90','j100','j108') if s(n)<=t+1e-6),key=lambda n:s(n)); u=t-s(nm); return {'a30':54.55+.95*u,'a60':57.55+1.05*u,'a90':60.62+1.35*u,'j100':71.95+.55*u,'j108':75.12+.5*u}[nm]
for a,b in (('a30','a60'),('a60','a90'),('a90','go'),('j100','slide')): F.number(s(a),s(b)-.02,deg(0),'bent',y=300,size=190)
F.text(s('a30')+.5,s('a60')-.02,'*Easy.*',y=590); F.text(s('a60')+.5,s('a90')-.02,'Now it *leans.*',y=590); F.text(s('a90')+.6,s('go')-.02,'This is it *hovering.*',y=590)
F.text(s('go')+.1,s('j100')-.1,'But it still\n*goes places.*',y=330); F.text(s('slide')+.35,s('j108')-.02,'Uh *oh.*',y=330); F.text(s('end')+.1,F.dur+.2,"*90* flies.\n108 doesn't.",y=330)
if __name__=='__main__': F.main()
