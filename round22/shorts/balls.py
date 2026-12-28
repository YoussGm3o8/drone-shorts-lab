"""Can a Drone Dodge 100 Tennis Balls?  A tennis court with a ring of ball machines round the drone."""
from bl import *
from r21 import world
from contextlib import nullcontext as nul
F=Film('balls',exposure=.55); F.gr.update(contrast=.98,sat=1.08,glow=.12)
B_={n:Balls(n) for n in (5,20,100)}; NM=20; MR=8.75; MZ=1.42; MA=np.arange(NM)/NM*2*np.pi+.11; MUZ=np.c_[MR*np.cos(MA),MR*np.sin(MA),np.full(NM,MZ)]; FE=9.95
for l in B_.values(): l.s=np.array([l.b[l.a[i],i] for i in range(l.N)]); l.m=np.array([np.argmin(np.linalg.norm(MUZ[:,:2]-s[:2],axis=1)) for s in l.s]); l.off=MUZ[l.m]-l.s; r=np.zeros((l.n,l.N)); r[1:]=np.linalg.norm(np.diff(l.b,axis=0),axis=2); r[l.lv==0]=0; l.w=np.cumsum(np.where(l.lv==1,.35,1.)*r/.033*(r<.5),0)
B_[100].off[100]*=0
rr=np.random.default_rng(9); AX=rr.normal(size=(101,3)); AX[:,2]*=.4; AX/=np.linalg.norm(AX,axis=1)[:,None]
def ballat(l,T):
    x=np.clip(T/l.dt,0,l.n-1.001); i=int(x); f=x-i; p=l.b[i]*(1-f)+l.b[i+1]*f; w=l.w[i]*(1-f)+l.w[i+1]*f; u=np.clip((T-l.a*l.dt)/.30,0,1); p=p+l.off*(1-u*u*(3-2*u))[:,None]; return p,w,T>=l.a*l.dt
@mat
def felt():
    m=mats.paint('felt',(.56,.78,.02),.95,wear=.10,dust=.05,scuff=.12,edge=0,size=.25); p=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]; p.inputs['Emission Color'].default_value=(.52,.85,.01,1); p.inputs['Emission Strength'].default_value=.55; m.cycles.emission_sampling='NONE'; return m
@mat
def seam(): return mats.paint('seam',(.86,.86,.80),.7,wear=0,dust=.05,scuff=0,edge=0,size=.2)
@mat
def court(): return mats.ground('court','asphalt',tint=(.16,.62,1.75),scale=.6,stains=.45)
@mat
def court2(): return mats.ground('court2','asphalt',tint=(.34,.95,.42),scale=.6,stains=.45)
@mat
def screen(): return mats.paint('screen',(.012,.075,.035),.8,wear=.15,dust=.35,scuff=.35,edge=0,size=2.,bump=.3)
@mat
def mbody(): return mats.paint('mbody',(.03,.032,.036),.45,wear=.5,dust=.35,scuff=.8,under=(.3,.3,.3),size=.6)
@mat
def mred(): return mats.paint('mred',(.70,.03,.012),.4,coat=.3,wear=.4,dust=.3,scuff=.7,size=.6)
def tennis(sub=3,seg=40):
    """a ball of radius 1 with its seam"""
    v,f,_=fx.ball(sub); v=list(map(tuple,np.asarray(v,float)/np.linalg.norm(np.asarray(v,float),axis=1)[:,None])); F_=[tuple(q) for q in f]; M=[0]*len(F_); a=np.arange(seg)/seg*2*np.pi; P=np.c_[.75*np.cos(a)+.25*np.cos(3*a),.75*np.sin(a)-.25*np.sin(3*a),2*math.sqrt(.75*.25)*np.sin(2*a)]; P/=np.linalg.norm(P,axis=1)[:,None]; D=np.roll(P,-1,0)-np.roll(P,1,0); D/=np.linalg.norm(D,axis=1)[:,None]; S=np.cross(P,D); o=len(v)
    for k,(h,z) in enumerate(((-.055,1.0),(0,1.022),(.055,1.0))): v+=list(map(tuple,(P+S*h)*z))
    for k in range(2):
        for i in range(seg): j=(i+1)%seg; F_.append((o+k*seg+i,o+k*seg+j,o+(k+1)*seg+j,o+(k+1)*seg+i))
    return v,F_,[0]*len(f)+[1]*(2*seg)
class TB:
    """all the balls in one mesh, felt and seam"""
    def __init__(s,n=101):
        v,f,m=tennis(); s.b=fx.Bits('balls',[(v,f,0)],np.zeros(n,int),np.full(n,.0335),('felt','seam'),smooth=True); s.b.o.data.polygons.foreach_set('material_index',np.tile(m,n)); s.b.o.data.update()
    def at(s,l,T,rate):
        p,w,on=ballat(l,T); h=.004; a,_,_=ballat(l,T-h); b,_,_=ballat(l,T+h); U=(b-a)/(2*h)*rate; n=l.N; P=np.zeros((101,3)); V_=np.zeros((101,3)); o=np.zeros(101); P[:n]=p; V_[:n]=U; o[:n]=on; ang=np.zeros(101); ang[:n]=w; Q=np.c_[np.cos(ang/2),AX*np.sin(ang/2)[:,None]]; s.b.set(P,Q,V_,None,o)
def machine():
    B=Builder()
    for a in (30,150,270): B.tube('steel',[(0,0,1.02),(.42*math.cos(math.radians(a)),.42*math.sin(math.radians(a)),.02)],.016,8)
    B.box('mbody',(.52,.42,.46),(-.1,0,1.26),bevel=.04); B.box('mred',(.525,.425,.07),(-.1,0,1.14),bevel=.01); B.cyl('mbody',.085,.34,(.27,0,1.42),'x',28,.01,r2=.075); B.cyl('black',.062,.02,(.435,0,1.42),'x',24)
    B.cyl('mred',.10,.05,(.18,0,1.42),'x',28,.01); H=[[(-.1+q*sx,q*sy,z) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))] for q,z in ((.17,1.48),(.30,1.80),(.31,1.80),(.18,1.47))]; B.loft('mbody',H,caps=False); B.box('ledr',(.012,.03,.03),(.162,.14,1.30)); B.box('ledg',(.012,.03,.03),(.162,.08,1.30))
    v,f,_=fx.ball(2); r=np.random.default_rng(1)
    for i in range(34): x,y=r.uniform(-.22,.22,2); c=(x-.1,y,1.74+r.uniform(0,.06)); B.add('felt',[tuple(np.array(q)*.0335+c) for q in np.asarray(v)],[tuple(q) for q in f])
    return B.build('machine')
@mat
def floodg(): m=mats.tint('floodg',(1,.96,.88),60); m.cycles.emission_sampling='NONE'; return m
LE=16000
def place():
    places.nightsky(strength=.8); world.plane('surr',-FE,FE,-FE,FE,'court2'); world.plane('crt',-6.4,6.4,-FE,FE,'court',.004)
    for x in (-5.485,-4.115,4.115,5.485): world.plane('ln',x-.03,x+.03,-FE,7.6,'paintline',.007)
    for y,a in ((7.6,5.485),(1.2,4.115)): world.plane('ln',-a,a,y-.03,y+.03,'paintline',.0075)
    world.plane('ln',-.03,.03,-FE,1.2,'paintline',.007); world.plane('ap',-14,14,-14,14,mats.ground('ap','asphalt'),-.02); world.plane('soil',-1800,1800,-1800,1800,mats.ground('field','dirt',tint=(.34,.52,.20)),-.05)
    B=Builder(); B2=Builder()
    for sx,sy,r in ((0,1,0),(0,-1,180),(1,0,-90),(-1,0,90)):
        C=B2 if sy==-1 else B
        with C.at((sx*(FE+.03),sy*(FE+.03),0),(0,0,r)):
            for i in range(-4,5): C.cyl('steelg',.038,4.2,(i*2.49,.06,2.1),'z',14)
            for z in (4.18,3.02,.12): C.cyl('steelg',.024,2*FE,(0,.06,z),'x',12)
            n=60; X=np.linspace(-FE,FE,n); w=.025*np.sin(X*5.05+sx+2*sy); v=[(x,q,.06) for x,q in zip(X,w)]+[(x,q,3.0) for x,q in zip(X,w*.6)]; C.add('screen',v,[(i,i+1,n+i+1,n+i) for i in range(n-1)])
            for k in range(3): C.cyl('steelg',.006,2*FE,(0,.05,3.3+k*.3),'x',6)
    B.box('white',(2.05,.012,.44),(.36,FE-.05,1.12),bevel=.004); B.text('mred','NO DRONES',.28,(.36,FE-.06,1.12),(90,0,0),h=.002); B.text('white','NO DRONES',.50,(-FE+.04,0,1.5),(90,0,90),h=.002)
    for x,y in ((-11,-11),(11,-11),(11,11),(-11,11)):
        l=bpy.data.lights.new('fl','SPOT'); l.energy=LE*(1.5 if (x>0 and y>0) else 1.); l.color=(1,.96,.90) if x*y>0 else (.86,.93,1); l.spot_size=1.5; l.spot_blend=.6; l.shadow_soft_size=.28; o=obj('fl',l); o.location=(x*.965,y*.965,9.0); o.rotation_euler=(V((0,0,1.5))-V(o.location)).to_track_quat('-Z','Y').to_euler()
        B.box('floodg',(1.15,.02,.34),(x*.985-x*.0125,y*.985-y*.0125,8.97),(0,0,math.degrees(math.atan2(y,x))+90))
    for x,y in ((-11,-11),(11,-11),(11,11),(-11,11)): B.cyl('steelg',.09,9,(x,y,4.5),'z',16,r2=.06); B.box('mbody',(1.3,.25,.45),(x*.985,y*.985,9),(0,0,math.degrees(math.atan2(y,x))+90))
    B.build('fence',smooth=60); B2.build('gate',smooth=60); scatter('mach',[machine()],np.c_[MR*1.045*np.cos(MA),MR*1.045*np.sin(MA),np.zeros(NM)],yaw=MA+np.pi)
    r=np.random.default_rng(3); a=r.uniform(0,6.283,46); q=r.uniform(15,30,46); world.trees('tr',np.c_[q*np.cos(a),q*np.sin(a),np.zeros(46)],(8,13),kinds=3,seed=2,leaves=9000,leaf=.2); places.hills()
@F.scene('court')
def sc(S): place(); S.q=craft.quad(armc='armo',accent='orange',battery=True,prop_r=.13); S.tb=TB(); l=bpy.data.lights.new('fill','AREA'); l.size=.9; l.color=(1,.95,.88); S.fill=obj('fill',l); S.fill.visible_camera=False; S.d=fx.Dust('puff',(.75,.75,.72),(.2,.1,0),dens=.5)
def go(S,name,t,f=(1,1,-.3),e=26):
    n,fn=MAP[name]; l=B_[n]; T=fn(t); q=(fn(t+.002)-fn(t-.002))/.004; p=l.pos(T); S.q.pose(p,l.quat(T),l.spins(T,S.q.cw)); S.tb.at(l,T,q); bpy.data.objects['gate'].hide_render=(name=='land'); at=p+V(f).normalized()*1.7; S.fill.data.energy=e; S.fill.location=at; S.fill.rotation_euler=(p-at).to_track_quat('-Z','Y').to_euler(); return T,p,l
lin=lambda a,q:(lambda t:a+q*t)
HB=1.25
MAP=dict(hook=(100,lin(6.70,.24)),five=(5,lin(.72,.82)),twenty=(20,lin(1.05,1.)),start=(100,lin(.62,.84)),a=(100,lin(2.15,1.)),b=(100,lin(4.45,1.)),c=(100,lin(5.75,.95)),near=(100,lin(2.50,.145)),flip=(100,lin(6.85,.85)),land=(100,lin(11.75,1.)),last=(100,lambda t:15.85+(t-HB)*(1. if t<HB else .36)))
HK=((312,35,1.35),(.4,-1,.5))
def W(r,f,u): return V((r,f,u))
def orb(a,e,r): a,e=math.radians(a),math.radians(e); return V((r*math.cos(a)*math.cos(e),r*math.sin(a)*math.cos(e),r*math.sin(e)))
@F.shot(1.9,'court')
def hook(S,t): T,p,l=go(S,'hook',t,HK[1],14); a=math.radians(HK[0][0]+4*t); e=math.radians(HK[0][1]); cam(p+W(math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e))*HK[0][2],p,48,focus=p,fstop=7,t=t,held=.8)
@F.shot(1.7,'court')
def five(S,t): T,p,l=go(S,'five',t,(.8,.6,.9),16); cam(p+orb(14+8*t,17,1.3),p+W(0,0,-.08),56,focus=p,fstop=8,t=t,held=1.)
@F.shot(1.9,'court')
def twenty(S,t): T,p,l=go(S,'twenty',t,(.3,-.8,1.),16); cam(p+W(.35-.1*t,-.75,1.75),p+W(0,.02,0),52,focus=p,fstop=9,t=t,held=1.)
@F.shot(1.3,'court')
def start(S,t):
    T,p,l=go(S,'start',t,(.4,-1,.7),16); cam(p+W(.30-.12*t,-1.30,.42),p+W(0,.6,-.14),56,focus=p,fstop=11,t=t,held=.8)
@F.shot(1.5,'court')
def a(S,t): T,p,l=go(S,'a',t,(-1,1,-.5)); cam(p+orb(284+10*t,8,1.2),p+W(0,.05,-.06),58,focus=p,fstop=8,t=t,held=1.4)
@F.shot(1.4,'court')
def b(S,t): T,p,l=go(S,'b',t,(1,-1,-.5)); cam(p+orb(215-8*t,12,1.25),p+W(0,0,-.06),58,focus=p,fstop=9,t=t,held=1.3)
@F.shot(1.2,'court')
def c(S,t): T,p,l=go(S,'c',t,(1,-1,.3),14); cam(p+orb(118+12*t,7,1.25),p+W(0,0,-.05),58,focus=p,fstop=7,t=t,held=1.6)
@F.shot(2.4,'court')
def near(S,t): T,p,l=go(S,'near',t,(.3,1,.5),14); cam(p+W(-.42+.10*t,1.42,.20-.03*t),p+W(-.135,0,-.03),48,focus=p+W(-.3,.1,0),fstop=8,t=t,held=.35)
@F.shot(2.0,'court')
def flip(S,t): T,p,l=go(S,'flip',t,(.3,-1,.6),16); cam(p+orb(280+14*t,20-7*t,1.3),p+W(0,0,-.05),56,focus=p,fstop=8,t=t,held=1.5)
@F.shot(1.9,'court')
def land(S,t): T,p,l=go(S,'land',t,(0,-1,.4),18); cam(V((-.40+.05*t,-11.3,.10)),lerp(p,V((0,0,.50)),.6),11,focus=10.,fstop=11,t=t,held=.5)
@F.shot(2.5,'court')
def last(S,t): T,p,l=go(S,'last',t,(-.6,-1,.5),12); cam(V((-1.60,-2.93,.45)),p+V((0,0,.20)),25,focus=p if t<HB else p+(V((-1.55,-2.84,.45))-p)*cl((t-HB)/1.2)*.8,fstop=4,t=t,held=.5,hits=[(HB,.5)])
st=F.start; CN=('a','b','c','flip')
def cnt(t):
    n=next(k for k in reversed(list(MAP)) if st(k)<=t+1e-6); T=MAP[n][1](t-st(n)); T=max(T,5.85) if n=='c' else T; return f"{int((B_[100].a[:100]*B_[100].dt<=T).sum())}"
F.text(-.2,1.1,'100 balls.\n1 *DRONE*',hook=True,y=1290); F.text(1.15,1.9,'How many\n*HIT* it?',y=1290)
F.text(1.95,3.3,'*5* at once',y=1250); F.text(3.65,5.2,'*20.* Easy',y=1250); F.text(5.55,6.75,'So...\n*100*',y=1250)
F.number(6.85,10.85,cnt,'balls',y=1230)
F.text(12.32,13.25,'Missed by\n*12 CM*',y=1270)
F.number(13.35,15.2,cnt,'balls',y=1290)
F.text(15.5,17.6,'100 thrown.\n*0 HIT*',y=1260); F.text(18.75,19.6,'...*101*',y=1290)
HT=st('last')+HB; BT=HT+(16.29-15.85)/.36
def snd(m):
    from r21 import sound as so
    m.room='open'; ts=[];r=[];g=[];w=[]; K=list(MAP)
    for k,n in enumerate(K):
        N,fn=MAP[n]; l=B_[N]; t0=st(n); d=(st(K[k+1]) if k+1<len(K) else F.dur)-t0
        for u in np.arange(0,d,.01): T=fn(u); q=(fn(u+.002)-fn(u-.002))/.004; ts.append(t0+u); r.append(l.r4(T)*max(q,.05)**.45); g.append({'near':.55,'hook':.9,'start':.45,'land':.6}.get(n,1.)*(1 if l.r4(T).mean()>8 else 0)); w.append(l.vel(T).length*q**.3)
        rg=np.random.default_rng(k); last=-1
        for i in range(l.N):
            f=lambda T_: t0+np.interp(T_,[fn(v) for v in np.linspace(0,d,200)],np.linspace(0,d,200),left=-99,right=-99)
            a=f(l.a[i]*l.dt)
            if a>0 and i<100: m.hit('thud',a,.16*(1.5 if n in('start','five','twenty') else 1),boomy=.1); m.pop(a,.05)
            seg=np.arange(max(l.a[i],0),l.n); dd=np.linalg.norm(l.b[seg,i]-np.array([l.pos(q*l.dt) for q in seg[::1]]) ,axis=1) if n!='last' and len(seg) and l.a[i]*l.dt<fn(d) else None
            if dd is not None:
                c=int(np.argmin(dd)); a=f(seg[c]*l.dt)
                if a>0 and dd[c]<1.3 and a-last>.06: last=a; m.whoosh(a,.34*(1.3-dd[c]*.6),.22 if n not in('near','hook') else .5,pan=float(rg.uniform(-.7,.7)))
            z=l.b[seg,i,2]; j=np.where((z[1:-1]<=z[:-2])&(z[1:-1]<z[2:])&(z[1:-1]<.06)&(z[:-2]-z[1:-1]>.004))[0][:3]
            for q in j:
                a=f(seg[q+1]*l.dt)
                if a>0: m.hit('box',a,.10,pan=float(rg.uniform(-.6,.6)),boomy=0)
    m.motors(np.array(ts),np.array(r),np.array(g)*.62); m.air(np.array(ts),np.array(w)*1.3,.4)
    m.hit('thud',st('near')+1.38,.5,boomy=1.); m.whoosh(st('near')+1.40,.8,1.1,lo=90,hi=1500)
    m.hit('box',HT,.95,boomy=.5); m.hit('wood',HT,.7,boomy=.2); m.hit('metal',HT+.01,.12,boomy=0); m.hit('box',BT,.5,boomy=.4)
    m.riser(st('start')+1.2,1.3,.3); m.whoosh(F.dur-.03,.8,.5,lo=150,hi=2600)
    m.music(st('five'),hush=(st('near')+.02,st('flip')),hits=[st('a'),st('land')+.2],end=st('land')+1.6,mood='tense')
F.sound=snd
if __name__=='__main__': F.main()
