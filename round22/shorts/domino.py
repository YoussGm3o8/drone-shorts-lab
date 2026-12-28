"""I Turned Off 1 of 45 Drones.  A pyramid of drones over snow, flown three times with less and less room."""
from r22lib import *
from r21 import world
from r21.craft import prop
F=Film('domino',exposure=1.6)
ND=45; CW=np.array([1,1,-1,-1])
class Fleet:
    def __init__(l,n):
        d=json.load(open(os.path.join(ROOT,'data',f'domino_{n}.json'))); l.n=N=d['n']; l.dt=d['dt']; l.p=ned(np.array(d['p'],float).reshape(N,ND,3)); q=nq(np.array(d['q'],float).reshape(N,ND,4)); s=np.sign((q[1:]*q[:-1]).sum(-1)); s[s==0]=1; q[1:]*=np.cumprod(s,0)[...,None]; l.q=q
        l.r=np.array(d['rps'],float).reshape(N,ND,4); l.a=np.concatenate([np.zeros((1,ND,4)),np.cumsum((l.r[1:]+l.r[:-1])/2*l.dt*2*np.pi,0)])*CW; l.dead=np.frombuffer(d['dead'].encode(),np.uint8).reshape(N,ND,4)-48; l.h=[(q[0],int(q[1]),int(q[2]),q[3],V((q[5],q[4],-q[6]))) for q in sorted(d['hits'])]
        l.td=np.array([l.dt*np.argmax(l.p[:,i,2]<.25) if (l.p[:,i,2]<.25).any() else 99 for i in range(ND)]); l.bk=np.array([[l.dt*np.argmax(l.dead[:,i,k]>0) if l.dead[:,i,k].any() else 99 for k in range(4)] for i in range(ND)]); l.bk[0]=[min([99]+[q[0] for q in l.h if 0 in q[1:3]])]*4
        l.hurt=np.array([min([99]+[q[0] for q in l.h if i in q[1:3]]) for i in range(ND)]); l.hurt[0]=1.5
    def _(l,A,T): x=min(max(T/l.dt,0),l.n-1.001); i=int(x); f=x-i; return A[i]*(1-f)+A[i+1]*f
    def P(l,T): return l._(l.p,T)
    def pos(l,i,T): return V(l.P(T)[i])
    def down(l,T): return int((l.td<=T).sum())
L={n:Fleet(n) for n in ('far','mid','close')}
@mat
def lg(): m=mats.tint('lg',(.08,1,.28),30); m.cycles.emission_sampling='NONE'; return m
@mat
def lr(): m=mats.tint('lr',(1,.035,.02),38); m.cycles.emission_sampling='NONE'; return m
def led(name,m):
    B=Builder(); v,f,_=fx.ball(2)
    for a in (-45,135,45,-135): x,y=.225*math.cos(math.radians(a)),.225*math.sin(math.radians(a)); B.add(m,[(q[0]*.014+x,q[1]*.014+y,q[2]*.010-.0135) for q in v],[tuple(q) for q in f])
    B.lathe(m,[(.046,-.011),(.046,-.022),(.032,-.034),(0,-.038)],seg=20); return B.build(name)
class Swarm:
    def __init__(s):
        a=craft.quad('q0',armc='batyel',accent='black',battery=True,prop_r=.13); b=craft.quad('q1',armc='armo',accent='orange',battery=True,prop_r=.13); s.D=[]; st=[]; g=led('ledG','lg'); r=led('ledR','lr')
        for i in range(4):
            B=Builder(); 
            with B.at((0,0,.0245)): prop(B,.052,'prop_m',CW[i],2,None)
            o=B.build(f'stub{i}'); st.append(o)
        for i in range(ND):
            src=a if i==0 else b; root=bpy.data.objects.new(f'd{i}',None); bpy.context.collection.objects.link(root); root.rotation_mode='QUATERNION'; sp=[];sb=[]
            def cp(o,par): n=bpy.data.objects.new(o.name+f'_{i}',o.data); n.location=o.location; n.parent=par; bpy.context.collection.objects.link(n); return n
            for o in src.root.children: 
                n=cp(o,root)
                if o in src.spin: sp.append((src.spin.index(o),n))
            sp=[n for _,n in sorted(sp,key=lambda q:q[0])]; 
            for k in range(4): n=cp(st[k],root); n.location=sp[k].location; sb.append(n)
            s.D.append((root,sp,sb,cp(g,root),cp(r,root)))
        for c in (a,b):
            for o in [c.root,*c.root.children]: o.hide_render=True
        for o in (*st,g,r): o.hide_render=True
    k=1.
    def at(s,l,T):
        p=l._(l.p,T); q=l._(l.q,T); a=l._(l.a,T); q/=np.linalg.norm(q,axis=1)[:,None]
        for i,(root,sp,sb,G,R) in enumerate(s.D):
            G.scale=R.scale=(s.k,)*3; root.location=p[i]; root.rotation_quaternion=Quaternion(q[i]); red=T>=l.hurt[i]; bl=red and i!=0 and (int((T-l.hurt[i])*7)%2==1) and T>l.td[i]; G.hide_render=bool(red); R.hide_render=bool(not red or bl or i==0)
            for k in range(4): br=bool(T>=l.bk[i,k]); sp[k].hide_render=br; sb[k].hide_render=not br; (sb if br else sp)[k].rotation_euler=(0,0,a[i,k])
SUN=(276,1.5)
UPL=[(-8.,3.6,1.),(-2.8,4.6,1.),(2.8,4.6,1.),(8.,3.6,1.),(-5.,-4.5,.7),(5.,-4.5,.7)]
@mat
def lampf(): m=mats.tint('lampf',(1,.93,.82),26); m.cycles.emission_sampling='NONE'; return m
UE=5200.; GLOW=.05
def stage():
    B=Builder()
    for x,y,k in UPL:
        l=bpy.data.lights.new('up','SPOT'); l.energy=UE*k; l.color=(1,.90,.78) if y>0 else (.62,.78,1); l.spot_size=1.9; l.spot_blend=.8; l.shadow_soft_size=.16; o=obj('up',l); o.location=(x,y,.55); d=(V((x*.45,0,7.5))-V((x,y,.4))).normalized(); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
        with B.at((x,y,.36),(math.degrees(math.atan2(-d.y,d.z)),0,0)): B.box('black',(.42,.55,.16),bevel=.02); B.box('lampf',(.34,.47,.01),(0,0,.083)); 
        for q in (-.3,.3): B.box('steel',(.05,.03,.4),(x,y+q,.20)); B.box('steel',(.5,.05,.04),(x,y+q,.03))
    B.build('uplights')
@F.scene('snow')
def sc(S):
    places.snowfield(sun=SUN,clouds='golden',strength=.015,sun_e=0.); stage(); l=bpy.data.lights.new('fill','AREA'); l.color=(1,.94,.86); obj('fill',l).visible_camera=False; S.s=Swarm(); S.db={};S.sn={}
    for n,l in L.items():
        d=fx.Debris('bl_'+n,'prop_m',fx.chips(4,3,.12,6),floor=.02); d2=fx.Debris('bo_'+n,'prop_o',fx.chips(4,5,.15,6),floor=.02,seed=4); m=fx.Dust('sn_'+n,(.88,.92,1.),(.3,.2,0),dens=1.15,seed=6,glow=GLOW)
        for t,i,j,v,c in l.h:
            u=(l.pos(i,t+.02)-l.pos(i,t-.02))/.04; d.add(t,c,u*.5,2.6,14,(.012,.055)); d2.add(t,c,u*.5,2.6,5,(.012,.035))
        for i in range(ND):
            if l.td[i]<90: c=l.pos(i,l.td[i]); c.z=.05; m.add(l.td[i],c,(0,0,1.9),13,.8,(.07,.40),(.5,1.2),(.4,.4,.05),k=2.6,a=.36,dt=.04,rise=-.15)
        S.db[n]=(d,d2); S.sn[n]=m
MAP=[]
def go(S,name,t):
    n,fn=next(q for q in MAP if q[0]==name)[1:]; l=L[n]; T=fn(t); S.s.at(l,T)
    for k,(a,b) in S.db.items(): a.at(T if k==n else -9); b.at(T if k==n else -9)
    S.sn[n].at(T); return T,l
lin=lambda a,q:(lambda t:a+q*t)
def shot(name,d,n,fn,**k):
    MAP.append((name,n,fn))
    def w(f): f.__name__=name; return F.shot(d,'snow',**k)(f)
    return w
def sm(a,b,x): x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
W=lambda a,b,c:V((-b,a,c))
_cam=cam
def cam(eye,at,fov,e=1.,**k):
    eye,at=V(eye),V(at); d=at-eye; L_=d.length; f=d/L_; r=f.cross(V((0,0,1))).normalized(); o=bpy.data.objects['fill']; o.rotation_mode='QUATERNION'; p=eye+r*L_*.55+V((0,0,L_*.35)); o.location=p; o.data.energy=9*e*L_*L_; o.data.size=.25*L_; o.rotation_quaternion=(at-p).to_track_quat('-Z','Y'); _cam(eye,at,fov,**k)
@shot('hook',1.4,'close',lin(3.62,.36))
def _a(S,t): S.s.k=1.; T,l=go(S,'hook',t); cam(V((4.62-.1*t,.12,4.98)),V((2.3,.10,5.30-.25*t)),62,e=.5,focus=1.6,fstop=9,t=t,held=.8)
@shot('pyr',1.9,'far',lin(.1,.72))
def _b(S,t): T=.1+.72*t; l=L['far']; u=sm(.30,1.75,t); p=l.pos(0,T); d=1.35+35.5*u**1.7; S.s.k=1+d/14; go(S,'pyr',t); cam(V((p.x,p.y,0))+W(d*.985,d*.16,p.z-.25-(p.z-2.3)*u),V((0,0,p.z-.02-7.3*u)),40+5*u,e=1-.88*u,focus=d,fstop=8,t=t,held=.6)
@shot('far1',1.7,'far',lin(1.40,1.0))
def _c(S,t): S.s.k=1.1; T,l=go(S,'far1',t); p=l.pos(0,T-.05); cam(W(3.3,.9,p.z-1.5),p+W(0,.1,.25),52,focus=p,fstop=8,t=t,held=1.)
@shot('far2',1.5,'far',lin(3.45,1.0))
def _d(S,t): S.s.k=1.2; T,l=go(S,'far2',t); cam(W(7.6,-1.2,.55),W(0,.3,2.6),50,e=.10,focus=7.5,fstop=9,t=t,held=.8)
@shot('mid1',1.6,'mid',lin(2.0,.95))
def _e(S,t): S.s.k=1.; T,l=go(S,'mid1',t); p=l.pos(4,T-.04); cam(W(3.3,-.7,p.z-1.3),p+W(0,.15,.35),60,focus=p,fstop=8,t=t,held=1.2)
@shot('mid2',1.4,'mid',lin(3.55,1.45))
def _f(S,t): S.s.k=1.1; T,l=go(S,'mid2',t); cam(W(5.6,1.6,.45),W(0,-.1,2.1),54,e=.10,focus=5.3,fstop=9,t=t,held=1.)
@shot('gap',1.9,'close',lin(.6,.22))
def _g(S,t): S.s.k=.8; T,l=go(S,'gap',t); a,b=l.pos(17,T),l.pos(18,T); m=(a+b)/2; cam(m+W(3.2-.35*t,-.12+.1*t,-.45),m+W(0,0,-.02),42,focus=m,fstop=5,t=t,held=.4)
@shot('off',1.1,'close',lin(1.18,.62))
def _h(S,t): S.s.k=.9; T,l=go(S,'off',t); p=l.pos(0,1.3); cam(p+W(1.45,.35,-.55),p+W(0,0,-.03-.25*sm(.6,1.1,t)),44,focus=p,fstop=5,t=t,held=.5)
@shot('side',1.5,'close',lin(1.95,.95))
def _i(S,t): S.s.k=1.3; T,l=go(S,'side',t); cam(W(9.6,1.2,7.0-1.4*t),W(0,0,11.2-2.8*t),46,e=.6,focus=9.6,fstop=9,t=t,held=1.)
@shot('inn',1.3,'close',lin(2.45,.72))
def _j(S,t): S.s.k=1.; T,l=go(S,'inn',t); p=l.pos(4,T-.05); cam(W(2.6,-1.1,p.z-1.2),p+W(0,.35,.1),62,focus=p,fstop=7,t=t,held=1.6)
@shot('und',1.2,'close',lin(3.15,.75))
def _k(S,t): S.s.k=1.; T,l=go(S,'und',t); cam(W(3.3,-2.6,.4),W(0,.1,4.4-1.4*t),66,e=.2,focus=4.,fstop=9,t=t,held=1.4)
@shot('grd',1.6,'close',lin(3.95,.9))
def _l(S,t): S.s.k=1.1; T,l=go(S,'grd',t); cam(W(6.6,2.2,.7),W(0,.1,2.0),54,e=.08,focus=6.5,fstop=9,t=t,held=1.4)
@shot('left',2.0,'close',lin(6.5,.95))
def _m(S,t): S.s.k=1.8; T,l=go(S,'left',t); cam(W(17.-.5*t,2.6,1.3),W(0,.2,6.),44,e=.06,focus=16.,fstop=9,t=t,held=.6)
@shot('last',1.7,'close',lin(8.345,.80))
def _n(S,t): S.s.k=1.; T,l=go(S,'last',t); u=sm(.42,1.6,t); p=l.pos(43,T-.03); q=V((3.05,0,5.05)); at=q.lerp(p,sm(.3,.9,t))+V((-.12,0,.12*(1-u))); d=3.1-1.65*u; cam(at+W(d,-.25*d,-.30*d*(1-u)-.02),at,58,e=1.,focus=d,fstop=8,t=t,held=1.)
st=F.start
def num(n): l,fn=next(q for q in MAP if q[0]==n)[1:]; return lambda t:str(L[l].down(fn(t-st(n))))
F.text(-.2,1.05,'I turned\noff *ONE*',hook=True,y=1290); F.text(1.6,3.1,'How many\n*FALL?*',y=1290)
F.text(3.45,4.8,'*Far* apart',y=1290); F.number(5.15,6.78,num('far2'),'down',y=400)
F.text(6.6,7.9,'*Closer*',y=1290); F.number(8.2,9.98,num('mid2'),'down',y=400)
F.text(9.65,11.3,'20 cm\n*CLOSER*',y=1270); F.number(16.55,18.02,num('grd'),'down',y=400)
F.text(18.3,19.9,'33 down.\n*12 LEFT*',y=800); F.text(20.75,21.5,'No...\n*36*',y=640)
def snd(m):
    from r21 import sound as so
    m.room='open'; ts=[];r_=[];g=[];r0=[];g0=[]; rg=np.random.default_rng(5)
    for k,(n,ln,fn) in enumerate(MAP):
        l=L[ln]; t0=st(n); d=(st(MAP[k+1][0]) if k+1<len(MAP) else F.dur)-t0; q=(fn(.1)-fn(0))/.1; f=lambda T:t0+(T-fn(0))/q
        for u in np.arange(0,d,.01):
            T=fn(u); R=l._(l.r,T); al=(l._(l.p,T)[:,2]>.4); R4=R[al].mean(0) if al.any() else R[0]; ts.append(t0+u); r_.append(R4*q**.45); g.append((.35+.65*al.mean())*{'gap':.45,'left':.45,'pyr':.8,'hook':1.7,'off':.5,'last':.7}.get(n,1.)); r0.append(R[0]*max(q,.3)**.45); g0.append({'off':1.,'far1':.6,'pyr':.55}.get(n,0.)*min(1,R[0].mean()/40))
        big={'far1':1.,'mid1':.9,'side':.8,'inn':.8,'und':.6,'hook':1.2,'last':1.}.get(n,.45); last=-9
        for T,i,j,v,c in l.h:
            a=f(T)
            if t0<=a<t0+d-.02 and a-last>.035: last=a; w=big*min(1.2,v/6+.25); pan=float(np.clip(c.x/4,-.7,.7)); m.hit(('metal','box','wood')[int(rg.integers(3))],a,.42*w,pan=pan,boomy=.15); m.hit('box',a,.55*w,pan=pan,boomy=.35)
            if t0<=a<t0+d-.02 and v>4: m.hit('glass',a+.01,.10*big,boomy=0)
        for i in range(ND):
            a=f(l.td[i])
            if l.td[i]<90 and t0<=a<t0+d: m.hit('thud',a,.5 if n in('far2','mid2','grd') else .22,pan=float(np.clip(l.pos(i,l.td[i]).x/5,-.7,.7)),boomy=.4)
        for T in (1.5,):
            if t0<f(T)<t0+d and n in('off','far1'): m.tick(f(T),.6); m.pop(f(T)+.02,.3)
    m.motors(np.array(ts),np.array(r_),np.array(g)*.62); m.motors(np.array(ts),np.array(r0),np.array(g0)*.45)
    m.whoosh(st('pyr')+1.0,.6,1.5,lo=120,hi=1600); m.whoosh(st('far1')+1.0,.5,.8); m.whoosh(st('mid1')+.5,.5,.7); m.riser(st('off')+.5,1.6,.25); m.whoosh(st('side')+.05,.9,.8,lo=80,hi=1800); m.hit('crash',st('side')+.12,.7,boomy=1.); m.whoosh(st('und')+.8,.7,.8); m.hit('crash',st('grd')+.06,.6,boomy=1.); m.whoosh(F.dur-.03,.5,.6,lo=150,hi=2600)
    m.music(st('pyr'),hush=(st('gap')+.02,st('side')),hits=[st('far1')+.1,st('mid1'),st('und')],end=st('left')+.15,mood='tense')
F.sound=snd
if __name__=='__main__': F.main()
