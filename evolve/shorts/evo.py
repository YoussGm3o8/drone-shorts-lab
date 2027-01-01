"""I let 100 random drones evolve. Openings A to E are shots oa..oe, then the shared body. versions.py joins one opening with the body."""
import sys,os; _h=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[_h,os.path.expanduser("~/k21")]
from r21.film import *; from r21 import fx,mats,world,geo,places; from r21.geo import Builder,mesh,obj,empty,scatter; from r21.mats import mat,T as Tr,new; from r21.craft import prop; import json,colorsys
F=Film('evo',exposure=-.25)
F.gr.update(vig=.16,contrast=.24,black=.012,glow=.05,sat=1.08,teal=.0)
DATA=os.environ.get('EVO_DATA',os.path.expanduser('~/evo')); PR=.0648; _S=math.sqrt(.5)
def ned(p): return np.stack([p[...,1],p[...,0],-p[...,2]],-1)
def nq(q): w,x,y,z=np.moveaxis(q,-1,0); y=-y; z=-z; return np.stack([_S*(w-z),_S*(x-y),_S*(y+x),_S*(z+w)],-1)
class Trk:
    """one logged flight, 50 Hz. t counts from arming, the race starts at 6.0"""
    def __init__(s,f):
        from scipy.ndimage import gaussian_filter1d as gf
        a=np.fromfile(f,np.float32).reshape(-1,21).astype(float); s.t0=a[0,0]; s.n=len(a); s.dt=.02; s.p=gf(ned(a[:,2:5]),1.,axis=0,mode='nearest'); q=nq(a[:,5:9]); g=np.sign((q[1:]*q[:-1]).sum(-1)); g[g==0]=1; q[1:]*=np.cumprod(g)[:,None]; q=gf(q,1.,axis=0,mode='nearest'); s.q=q/np.linalg.norm(q,axis=1)[:,None]; s.w=a[:,13:21]; s.a=np.vstack([np.zeros(8),np.cumsum((s.w[1:]+s.w[:-1])/2*s.dt,0)])
    def _(s,A,t): x=min(max((t-s.t0)/s.dt,0),s.n-1.001); i=int(x); f=x-i; return A[i]*(1-f)+A[i+1]*f
    def pos(s,t): return V(s._(s.p,t))
    def quat(s,t): q=s._(s.q,t); return Quaternion(q/np.linalg.norm(q))
GEN={}
def gen(g,seed=1):
    if (g,seed) not in GEN: GEN[g,seed]=json.load(open(f'{DATA}/runs/s{seed}/g{g:02d}.json'))
    return GEN[g,seed]
def trk(g,i,seed=1): return Trk(f'{DATA}/runs/s{seed}/trk/g{g:02d}_{i:03d}.trk')
def founder_color(i): return (*colorsys.hsv_to_rgb((i*.61803+.655)%1.,.90+.08*((i*7)%3)/2,.20+.28*((i*5)%4)/3),1.)
# ---- drone parts. every drone is made of the same few meshes, only the places differ
@mat
def skin():
    """printed plastic in the drone's own colour"""
    m,t=new('skin'); c=t('ObjectInfo').outputs['Color']; tc=t('TexCoord').outputs['Object']; s=t.img('scratch_r.png',t.scale(tc,3.),True,True).outputs[0]; c=t.mix(c,(.7,.68,.62,1),t.m('MULTIPLY',s,.07)); p=t.bsdf(Base_Color=c,Roughness=t.m('ADD',.48,t.m('MULTIPLY',s,.2))); p.inputs['Specular IOR Level'].default_value=.3; t.out(p); return m
@mat
def blade():
    m,t=new('blade'); c=t('ObjectInfo').outputs['Color']; p=t.bsdf(Base_Color=c,Roughness=.45); p.inputs['Specular IOR Level'].default_value=.3; t.out(p); return m
@mat
def lipol(): return mats.paint('lipol',(.02,.03,.05),.35,wear=.2,dust=.15,scuff=.5,under=(.3,.3,.3),under_metal=0,size=.2,edge=0)
class Parts:
    def __init__(s):
        B=Builder(); o=[(.056,.012),(.050,.022),(.030,.025),(-.030,.025),(-.050,.022),(-.056,.012)]; o=o+[(x,-y) for x,y in o[::-1]]
        B.plate('carbon',o,.0022,(0,0,-.004),bevel=.0004); B.plate('carbon',o,.0020,(0,0,.024),bevel=.0004)
        for x in (.044,.015,-.015,-.044):
            for y in (.018,-.018): B.cyl('skin',.0026,.026,(x,y,.010),seg=8,bevel=.0004); B.cyl('steel',.0026,.0018,(x,y,.0258),seg=12,bevel=.0005)
        B.box('pcb',(.036,.036,.0022),(-.002,0,.004)); B.box('pcb',(.034,.034,.0022),(-.002,0,.013)); B.box('black',(.010,.010,.002),(-.002,.004,.0052)); B.box('black',(.008,.008,.002),(.004,-.004,.0142),bevel=.0004)
        # nose with the camera, a coloured cover each side
        with B.at((.058,0,.012),(0,-22,0)): B.box('black',(.018,.019,.019),bevel=.002); B.cyl('black',.0075,.010,(.012,0,0),'x',24,.001); B.cyl('lens',.0062,.0015,(.0172,0,0),'x',24,.0006)
        for y in (1,-1): B.box('skin',(.040,.0035,.030),(.050,y*.0135,.012),(0,0,-y*8),bevel=.0015); B.box('skin',(.060,.0035,.016),(-.012,y*.0265,.010),bevel=.0015)
        B.box('skin',(.018,.040,.024),(-.056,0,.010),bevel=.004)
        # battery on top, strapped
        B.box('lipol',(.075,.038,.036),(0,0,.0440),bevel=.004); B.box('label',(.044,.0384,.020),(.004,0,.0440),bevel=.0003); B.box('label',(.044,.026,.0364),(.004,0,.0440),bevel=.0003); B.text('wirer','6S 1300',.0105,(.004,0,.06245),(0,0,-90)); 
        for x in (.022,-.020): B.box('strap',(.013,.0400,.0382),(x,0,.0438),bevel=.004)
        for y in (.003,-.003): B.tube('wirer' if y>0 else 'wireb',[(-.036,y,.050),(-.052,y*1.6,.052),(-.062,y*2,.040),(-.058,y*2,.024)],.0017,8)
        B.box('xt60',(.014,.016,.008),(-.062,0,.040),(0,60,0),bevel=.001)
        s.body=B.build('p_body')
        B=Builder(); B.box('skin',(1.,.0185,.0085),(.5,0,.0),bevel=.0012); s.arm=B.build('p_arm')
        B=Builder(); B.cyl('skin',.0225,.0088,(0,0,0),seg=32,bevel=.0014); B.cyl('alu',.0135,.004,(0,0,.005),seg=32,bevel=.0006)
        for t in range(12): q=t*math.pi/6; B.box('copper',(.0050,.0040,.0085),(.0082*math.cos(q),.0082*math.sin(q),.0112),(0,0,30*t),bevel=.0010)
        for sx,sy in ((.013,0),(-.013,0),(0,.013),(0,-.013)): B.cyl('steel',.0016,.0014,(sx,sy,-.0038),seg=8,bevel=.0003)
        s.mot=B.build('p_mot'); s.pr={}
        for d in (1,-1):
            B=Builder(); B.lathe('black',[(.0136,.0075),(.0141,.0080),(.0141,.0145),(.0132,.0158)],seg=32); B.lathe('steel',[(.0141,.0150),(.0135,.0166),(.005,.0174),(.0042,.0174),(.0042,.0235),(0,.0235)],seg=32); B.cyl('steel',.0040,.0050,(0,0,.0262),seg=6,bevel=.0006)
            for t in range(6): z=t*60; B.box('copper',(.0060,.0022,.0010),(.0092*math.cos(math.radians(z)),.0092*math.sin(math.radians(z)),.0168),(0,0,z),bevel=.0003)
            with B.at((0,0,.0205)): prop(B,PR,'blade',d,3,None,pitch=.92)
            s.pr[d]=B.build(f'p_prop{d}')
        for o in (s.body,s.arm,s.mot,*s.pr.values()): o.hide_render=True
def share(o,name,par): n=bpy.data.objects.new(name,o.data); n.parent=par; bpy.context.collection.objects.link(n); return n
class Drone:
    """layout: list of (x forward, y right, spin). set() can move the motors at any time"""
    def __init__(s,P,name,m,color,slots=None):
        s.root=empty(name); s.root.rotation_mode='QUATERNION'; s.body=share(P.body,name+'_b',s.root); s.P=P; s.S=[]; s.name=name; n=slots or len(m)
        for i in range(n):
            a=share(P.arm,f'{name}_a{i}',s.root); o=share(P.mot,f'{name}_o{i}',s.root); pr=empty(f'{name}_q{i}',s.root); L={d:share(P.pr[d],f'{name}_{"c" if d>0 else "w"}_m{i}',s.root) for d in ((1,-1) if slots else (m[i][2],))}; bpy.data.objects.remove(pr); s.S.append((a,o,L))
        s.paint(color); s.set(m); s.on=True
    def paint(s,c):
        k=(*[min(1,.012+.80*x) for x in c[:3]],1.)
        for o in [s.body]+[q for a,b,_ in s.S for q in (a,b)]: o.color=c
        for _,_,L in s.S:
            for o in L.values(): o.color=k
    def set(s,m,grow=None):
        """grow: how far out each arm is, 0 to 1"""
        s.m=m
        for i,(a,o,L) in enumerate(s.S):
            on=i<len(m) and m[i] is not None and (grow is None or grow[i]>.02); [setattr(q,'hide_render',not on) for q in (a,o,*L.values())]
            if not on: continue
            x,y,d=m[i]; y=-y; g=1. if grow is None else grow[i]; r=math.hypot(x,y); x*=g; y*=g; a.rotation_euler=(0,0,math.atan2(y,x)); a.scale=(max(.001,r*g),1,1); a.location=(0,0,.000+.0004*i); k=min(1.,.25+.75*g); o.location=(x,y,0); o.scale=(k,k,k)
            for e,q in L.items(): q.location=(x,y,0); q.scale=(k,k,k); q.hide_render=(e!=d)
    def show(s,on=True):
        s.on=on
        for o in s.root.children: o.hide_render=not on
        if on: s.set(s.m)
    def pose(s,p,q=(1,0,0,0),ang=None):
        """ang: one angle for all propellers, or a list"""
        s.root.location=p; s.root.rotation_quaternion=q if isinstance(q,Quaternion) else Quaternion(q)
        for i,(_,_,L) in enumerate(s.S):
            if ang is None or i>=len(s.m) or s.m[i] is None: continue
            for d,o in L.items(): o.rotation_euler=(0,0,d*(ang[i] if hasattr(ang,'__len__') else ang)+i*1.3)
UP=.0052          # how high the middle of the drone sits when it lies on its belly
def rest(p,q): return p
# ---- the beach. the sea is on the right (+x), the race goes along the water (+y)
SEA=7.5
def beachm():
    """dry sand, a wet band that mirrors the sky, thin water with a foam edge that comes and goes, then turquoise sea"""
    m,t=new('beach'); P=t('NewGeometry').outputs['Position']; S=t('SeparateXYZ',Vector=P).outputs; W=t('Value'); W.name='time'; w=W.outputs[0]; cd=t('CameraData').outputs['View Distance']
    k=1/4.; h=t.img('sand_h.png',t.scale(P,k),True).outputs[0]; h2=t.img('sand_h.png',t.scale(P,k*3.1,(.3,.1,0),(0,0,.8)),True).outputs[0]; big=t('Noise',Vector=t.scale(P,(1,.35,0)),Scale=.35,Detail=2.).outputs[0]; fine=t('Noise',Vector=P,Scale=420.,Detail=2.).outputs[0]
    # where the water ends right now
    n=t('Noise',Vector=t.scale(P,(0,1,0)),Scale=.16,Detail=3.,Roughness=.5).outputs[0]; sw=t.m('SINE',t.m('ADD',t.m('MULTIPLY',w,.75),t.m('MULTIPLY',S[1],.05))); e=t.m('ADD',SEA,t.m('ADD',t.m('MULTIPLY',t.m('SUBTRACT',n,.5),5.0),t.m('MULTIPLY',sw,.55))); d=t.m('SUBTRACT',S[0],e)      # metres into the water
    wet=t.ramp(t.m('ADD',d,t.m('MULTIPLY',t.m('SUBTRACT',big,.5),3.)),-4.8,-2.6); film=t.ramp(d,-2.2,-.6)
    dry=t.mix((.235,.160,.092,1),(.300,.212,.128,1),big); dry=t.mix(dry,(.135,.090,.050,1),t.m('MULTIPLY',t.ramp(h,.62,.30),.45)); dry=t.mix(dry,(.150,.108,.068,1),t.m('MULTIPLY',t.ramp(fine,.52,.72),.35)); damp=t.mix((.100,.068,.040,1),(.125,.088,.053,1),fine); c=t.mix(dry,damp,wet)
    b=t('Bump',Strength=t.lerp(.75,.10,wet),Distance=.05,Height=t.m('ADD',h,t.m('MULTIPLY',h2,.4))); sand=t.bsdf(Base_Color=c,Roughness=t.lerp(t.lerp(.95,.42,wet),.07,film),Normal=b); t.set(sand.inputs['Specular IOR Level'],t.lerp(.15,.5,wet))
    dp=t.ramp(d,.0,16.); col=t.mix((.16,.36,.32,1),(.012,.215,.245,1),dp); col=t.mix(col,(.006,.090,.170,1),t.ramp(d,14.,90.)); sh=t.mix(col,damp,t.ramp(d,1.4,.0))
    q=t('Noise',{'noise_dimensions':'4D'},Vector=t.scale(P,(1,.45,0)),Scale=1.5,Detail=4.,Roughness=.55); t.set(q.inputs['W'],t.m('MULTIPLY',w,.45)); wb=t('Bump',Strength=t.ramp(cd,200,8,.25,.7),Distance=t.lerp(.02,.16,t.ramp(d,.3,6.)),Height=q.outputs[0]); water=t.bsdf(Base_Color=sh,Roughness=t.ramp(cd,10,300,.05,.22),IOR=1.33,Normal=wb)
    # foam: the edge itself, and a few broken lines behind it that roll in
    fn=t('Noise',{'noise_dimensions':'4D'},Vector=P,Scale=3.2,Detail=5.,Roughness=.65); t.set(fn.inputs['W'],t.m('MULTIPLY',w,.25)); f0=t.m('MULTIPLY',t.ramp(d,-.02,.05),t.ramp(d,.75,.05)); fo=t.m('GREATER_THAN',t.m('ADD',f0,t.m('MULTIPLY',fn.outputs[0],.9)),1.02)
    fo=t.ramp(t.m('ADD',f0,t.m('MULTIPLY',fn.outputs[0],.9)),.92,1.12); ph=t.m('FRACT',t.m('ADD',t.m('DIVIDE',d,7.),t.m('ADD',t.m('MULTIPLY',w,.10),t.m('MULTIPLY',n,1.6)))); ln=t.m('MULTIPLY',t.ramp(ph,.0,.05),t.ramp(ph,.22,.05)); fl=t.m('MULTIPLY',t.ramp(t.m('ADD',ln,t.m('MULTIPLY',fn.outputs[0],1.1)),1.18,1.42),t.m('MULTIPLY',t.ramp(d,2.,4.),t.ramp(d,60.,20.))); foam=t.bsdf(Base_Color=(.86,.88,.87),Roughness=.8)
    g=t('MixShader',i0=t.ramp(d,-.01,.05),i1=sand,i2=water); g=t('MixShader',i0=t.m('MAXIMUM',fo,fl),i1=g,i2=foam); t.out(g); return m,W
def palm(name,H,seed):
    r=np.random.default_rng(seed); B=Builder(); lean=r.uniform(.10,.30); top=V((lean*H,0,H)); pts=[(lean*H*(u**1.8),0,H*u-.2) for u in np.linspace(0,1,9)]; B.tube('trunk',pts,[.17,.15,.135,.125,.12,.115,.11,.105,.10],10); V_=[];F_=[]
    for i in range(24):
        a=6.283*(i/24*2.6+r.uniform(-.08,.08)); el=r.uniform(-.35,1.05); L=r.uniform(2.5,3.3)*(H/7)**.3; P=[]; p=V(top); d=V((math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el)))
        for j in range(15): P.append(p.copy()); p=p+d*L/14; d=(d+V((0,0,-.115-.02*j*.5))).normalized()
        side=V((-math.sin(a),math.cos(a),0))
        for j in range(1,14):
            u=j/14; ln=L*.34*math.sin(math.pi*min(1,u*.92+.12))**.7
            for q in (0,.5):
                c=P[j].lerp(P[j+1],q); f=(P[j+1]-P[j]).normalized()
                for s in (1,-1):
                    e=(side*s*.86+f*.52+V((0,0,-.38-.2*r.random()))).normalized(); w=f*.030; o=len(V_); V_+=[c-w,c+w,c+e*ln*.6+w*.8,c+e*ln+V((0,0,-.05*ln)),c+e*ln*.6-w*.8]; F_.append((o,o+1,o+2,o+3,o+4))
    B.add('palmleaf',V_,F_); v,f,_=fx.ball(1); [B.add('coco',[(x*.12+top.x+math.cos(k)*.2,y*.12+math.sin(k)*.2,z*.13+H-.28) for x,y,z in v],[tuple(q) for q in f]) for k in (0.3,2.1,4.4)]; return B.build(name,smooth=30)
@mat
def palmleaf(): return world.leafm('palmleaf',(.050,.120,.020),(.130,.200,.035),.35,.35)
@mat
def trunk(): return mats.paint('trunk',(.23,.17,.12),.9,wear=.3,dust=.4,scuff=.2,under=(.3,.24,.18),under_metal=0,edge=0,size=.6)
@mat
def coco(): return mats.flat('coco',(.12,.16,.03),.5)
@mat
def crabm(): return mats.paint('crabm',(.50,.030,.004),.34,coat=.4,wear=.0,dust=.12,scuff=.15,edge=0,size=.2,dustc=(.7,.55,.36))
@mat
def crabw(): return mats.flat('crabw',(.86,.62,.42),.4)
@mat
def eyeb(): return mats.flat('eyeb',(.004,.004,.004),.05)
def ball1(k): v,f,_=fx.ball(k); return [(2*a,2*b,2*c) for a,b,c in v],f,0
class Crab:
    """about 9 cm wide. walks sideways, legs and claws move"""
    def __init__(s,name,k=1.):
        s.root=empty(name); s.root.scale=(k,k,k); s.root.rotation_mode='QUATERNION'; B=Builder(); v,f,_=ball1(3); v=np.array(v)
        B.add('crabm',[(x*.030*(1-.10*abs(y)),y*.043,(z*.018 if z>0 else z*.012)+.026) for x,y,z in v],[tuple(q) for q in f])
        for y in (1,-1):
            B.tube('crabm',[(.024,y*.013,.036),(.028,y*.015,.052)],.0022,8); w,g,_=ball1(2); B.add('eyeb',[(a*.0058+.0285,b*.0058+y*.0155,c*.0068+.056) for a,b,c in w],[tuple(q) for q in g])
        s.b=B.build(name+'_b',parent=s.root); s.L=[]; s.C=[]
        for y in (1,-1):
            for j,a in enumerate((28,2,-24,-48)):
                B=Builder(); B.tube('crabm',[(0,0,0),(0,.026,.016),(0,.034,.013)],[.0042,.0038,.0036],8); B.tube('crabm',[(0,.034,.013),(0,.046,-.006),(0,.052,-.0225)],[.0034,.0026,.0010],8); o=B.build(f'{name}_l{y}{j}',parent=s.root); o.location=(.014-.012*j,y*.034,.022); o.scale=(1,y,1); s.L.append((o,math.radians(-a*y),y,j))
            B=Builder(); B.tube('crabm',[(0,0,0),(.016,.012,.006),(.030,.010,.008)],.0052,8); B.add('crabm',[(a*.017+.044,b*.0085+.006,c*.0115+.012) for a,b,c in v],[tuple(q) for q in f]); B.tube('crabw',[(.052,.008,.020),(.064,.004,.022),(.072,-.002,.016)],[.0052,.0042,.0014],8); B.tube('crabw',[(.054,.008,.005),(.064,.004,.004),(.071,-.001,.010)],[.0044,.0034,.0012],8)
            o=B.build(f'{name}_c{y}',parent=s.root); o.location=(.024,y*.026,.024); o.scale=(1,y,1); s.C.append((o,y))
    def at(s,p,yaw,walk,wave=0.,t=0.):
        """walk: phase of the steps, wave 0..1: claws up and down (the dance)"""
        s.root.location=(p[0],p[1],(p[2] if len(p)>2 else 0)+.0035*abs(math.sin(walk))+.012*wave*abs(math.sin(t*2*math.pi*120/60/2))); s.root.rotation_quaternion=Quaternion((0,0,1),yaw)
        for o,a,y,j in s.L: q=walk+math.pi*(j%2)+(0 if y>0 else math.pi/2); o.rotation_euler=(y*.22*max(0,math.sin(q)),0,a+.20*math.cos(q))
        for o,y in s.C: o.rotation_euler=(0,-.15-.85*wave*(.5+.5*y*math.sin(t*2*math.pi*120/60/2)),y*.12)
    def show(s,on):
        for o in s.root.children: o.hide_render=not on
def beach(S,sun=(208,44),back=True):
    world.sky(sun,.8,clouds='high',tone=(.92,1.,1.10)); m,S.w=beachm(); mats.REG['beach']=lambda:m; world.plane('sand',-3000,3000,-3000,4000,'beach'); r=np.random.default_rng(3)
    P=[palm(f'palm{i}',7+i*.9,i) for i in range(4)]; n=150; x=-13-r.exponential(9,n); y=r.uniform(-60,520,n); scatter('palms',P,np.c_[x,y,np.zeros(n)],yaw=r.normal(0,.9,n),scale=r.uniform(.75,1.25,n))
    n=1500; world.grass('dune',np.c_[-10.5-r.exponential(5,n),r.uniform(-40,260,n),np.zeros(n)],h=.38,size=.8,n=130,dry=.45,w=.005); n=260
    world.trees('scrub',np.c_[-28-r.exponential(25,n),r.uniform(-80,700,n),np.zeros(n)],(3,7),seed=5)
    B=Builder(); v,f,_=fx.ball(2)
    for i in range(120): k=r.uniform(.006,.022); a,b=r.uniform(-8,3),r.uniform(-6,26); B.add('shellw' if i%3 else 'coco',[(p[0]*k+a,p[1]*k*.8+b,p[2]*k*.45) for p in v],[tuple(q) for q in f])
    B.build('shells'); pass
@mat
def shellw(): return mats.flat('shellw',(.80,.70,.60),.4)
# ---- everybody on the sand
def sm(a,b,x): x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
def bk(a,b,x): x=min(1,max(0,(x-a)/(b-a)))-1; return 1+2.4*x**3+1.4*x**2
QUAD=[(.078,.078,1),(-.078,-.078,1),(.078,-.078,-1),(-.078,.078,-1)]
AF=lambda f:json.load(open(f'{DATA}/after/{f}'))
FA={int(k):v for k,v in AF('founder1.json').items()}; LINE=AF('line1.json'); WIN=LINE[-1]['m']; WC=(.66,.060,.003,1.); BEST0=sorted(range(100),key=lambda k:-gen(0)[k]['r']['d'])[:10]
def fcol(i): return {54:WC,46:(.010,.060,.50,1.),71:(.25,.010,.42,1.)}.get(FA[i]) or founder_color(FA[i])
C0=np.array((-1.,7.)); SPC=.76
def cell(k):
    """8 in a row, the last 4 in the middle"""
    r,c=divmod(k,8); c+=2*(r==12); return np.array((C0[0]+(c-3.5)*SPC,C0[1]+(6-r)*SPC))
_r=np.random.default_rng(7); YAW=1.5708+_r.normal(0,.10,100); LATE=_r.uniform(0,.42,100); ONS=60*math.pi
def yq(a): return Quaternion((0,0,1),a)
@F.scene('grid')
def grid(S):
    beach(S); P=Parts(); S.D=[Drone(P,f'd{i:02d}',gen(0)[i]['m'],fcol(i),slots=8) for i in range(100)]; S.T=[trk(0,i) if os.path.exists(f'{DATA}/runs/s1/trk/g00_{i:03d}.trk') else None for i in range(100)]
    S.C=[Crab(f'c{i}',1.15) for i in range(6)]; world.haze(5200,60,.6)
@F.scene('solo')
def solo(S):
    beach(S); P=Parts(); S.h=Drone(P,'h',WIN,WC,slots=8); S.k=[Drone(P,f'k{i}',WIN,WC,slots=8) for i in range(9)]; S.q=Drone(P,'q',QUAD,(.62,.64,.66,1)); S.C=[Crab(f'c{i}',1.15) for i in range(24)]
    B=Builder(); B.box('mark',(.05,1,.05),(0,.5,0)); S.bar=B.build('bar'); B=Builder(); B.box('mark',(.05,.05,.7),(0,0,0)); S.e=[B.build(f'be{i}') for i in range(2)]
    world.haze(5200,60,.6)
@mat
def mark(): return mats.flat('mark',(.85,.012,.010),.6)
def water(S,name,t): S.w.outputs[0].default_value=F.start(name)+t if name[0]!='o' else t+3
def lift(S,i,t,h=None):
    """drone i of the first hundred, t seconds after its motors start. they lift off 1.9 s after arming in the log"""
    d=S.D[i]; c=cell(i); T=S.T[i]; yq0=yq(YAW[i]-1.5708)
    if T is None: d.pose((*c,UP),yq(YAW[i]),0); return
    x=t+1.72-LATE[i]; e=(T.n-1)*.02+T.t0; x1=min(x,e); p=T.pos(x1); q=T.quat(x1); sp=max(0,min(x,e)-1.2)*ONS
    p=yq0@p; z=max(UP,p.z+UP)
    if x>e-.12 and e<4:                   # flipped over: it comes to lie on its back
        u=sm(0,.25,x-e+.12); yaw=(q@V((1,0,0))); f=yq(math.atan2(yaw.y,yaw.x))@Quaternion((1,0,0),math.pi*.965); q=q.slerp(f,u); z=z*(1-u)+(.052)*u
    d.pose((c[0]+p.x,c[1]+p.y,z),yq0@q,sp)
def crabs(S,L,t):
    """L: (x,y,yaw,how it walks,dance)"""
    for i,c in enumerate(S.C):
        if i<len(L): x,y,a,w,dn=L[i]; c.show(True); c.at((x,y,0),a,w,dn,t+i*.02)
        else: c.show(False)
def ring(n,r0,c=(0,0),t=0,dance=1.,face=True,seed=1,a0=0,a1=6.2832,out=.35):
    r=np.random.default_rng(seed); L=[]
    for i in range(n): a=a0+(a1-a0)*(i+.5+r.uniform(-.25,.25))/n; R=r0+r.uniform(0,out); L.append((c[0]+R*math.cos(a),c[1]+R*math.sin(a),a+math.pi+r.uniform(-.3,.3),i*2.+t*9*(1-dance),dance))
    return L
def match(a,b):
    """which motor of the parent became which motor of the child: b in the parent's order, None = lost"""
    L=[None]*8; left=list(b)
    for i,m in enumerate(a):
        if not left: break
        j=min(range(len(left)),key=lambda j:math.hypot(left[j][0]-m[0],left[j][1]-m[1]))
        if math.hypot(left[j][0]-m[0],left[j][1]-m[1])<.075: L[i]=left.pop(j)
    for m in left: L[L.index(None)]=m
    return L
def mix(a,b,u): return [(p[0]*(1-u)+q[0]*u,p[1]*(1-u)+q[1]*u,q[2] if u>.5 else p[2]) if p and q else (p or q) for p,q in zip(a,b)]
MAP=[]
def shot(name,n,scene,**k):
    MAP.append((name,n))
    def w(f): f.__name__=name; return F.shot(n/30,scene,**k)(f)
    return w
exec(open(os.path.join(_h,'evo_shots.py')).read())
if __name__=='__main__': F.main()
