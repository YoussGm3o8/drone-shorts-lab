"""Things for the grapes short: the small drone with the bowl, grapes, kitchen scale, crate, bear, lawn with a vineyard behind it."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, fx, craft
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh, scatter
from r21.mats import mat, new
HERE=os.path.dirname(os.path.abspath(__file__)); D=np.pi/180
PILE=np.load(HERE+'/data/pile.npz'); PT,PP,PQ,PT0=[PILE[k] for k in ('t','P','Q','T0')]
BOWLZ=.027; FOOT=.045
# ---------------------------------------------------------------- materials
@mat
def body47(): return mats.paint('body47',(.80,.13,.006),.24,coat=.7,wear=.10,dust=.05,scuff=.25,under=(.10,.10,.10),under_metal=0,size=.25,edge=0)
@mat
def body35(): return mats.paint('body35',(.012,.16,.52),.24,coat=.7,wear=.10,dust=.05,scuff=.25,under=(.10,.10,.10),under_metal=0,size=.25,edge=0)
@mat
def arm47(): return mats.paint('arm47',(.030,.031,.034),.42,wear=.15,dust=.06,scuff=.4,under=(.1,.1,.1),under_metal=0,size=.2,edge=0)
@mat
def num47(): return mats.flat('num47',(.80,.79,.76),.4)
@mat
def propg(): return mats.paint('propg',(.045,.046,.05),.32,wear=.1,dust=.03,scuff=.4,size=.2,edge=0)
@mat
def propgt(): return mats.paint('propgt',(.80,.20,.02),.35,wear=.1,dust=.03,scuff=.3,size=.2,edge=0)
@mat
def bowlm():
    m,t=new('bowlm'); f=t('Fresnel',IOR=1.5); lp=t('LightPath'); lw=t('LayerWeight',Blend=.28).outputs['Facing']; tr=t('BsdfTransparent',Color=t.mix((.975,.985,.985,1),(.62,.74,.78,1),t.m('POWER',lw,3.))); gl=t('BsdfGlossy',Color=(1,1,1),Roughness=.035); k=t.m('MULTIPLY',t.m('ADD',t.m('MULTIPLY',f.outputs[0],.95),.012),t.m('SUBTRACT',1,lp.outputs['Is Shadow Ray'])); t.out(t('MixShader',i0=k,i1=tr,i2=gl)); return m
@mat
def bowlrim():
    m,t=new('bowlrim'); t.out(t('MixShader',i0=.45,i1=t('BsdfTransparent',Color=(.80,.90,.93)),i2=t.bsdf(Base_Color=(.36,.44,.47),Roughness=.06))); return m
@mat
def grapem():
    """red grape: thin skin, wet flesh behind it, a bit of white bloom on top"""
    m,t=new('grapem'); r=t('Attribute',{'attribute_name':'rnd'}).outputs[2]; l=t('Attribute',{'attribute_name':'loc'}).outputs[1]; o=t('CombineXYZ',X=t.m('MULTIPLY',r,3.7),Y=t.m('MULTIPLY',r,1.9),Z=t.m('MULTIPLY',r,5.1)); a=t('VectorMath',{'operation':'ADD'}); t.set(a.inputs[0],l); t.set(a.inputs[1],o); a=a.outputs[0]
    n=t('Noise',Vector=a,Scale=120.,Detail=5.,Roughness=.65).outputs[0]; n2=t('Noise',Vector=a,Scale=45.,Detail=2.).outputs[0]; r2=t.m('FRACT',t.m('MULTIPLY',r,17.3))
    c=t.mix((.105,.006,.030,1),(.23,.014,.040,1),r2); c=t.mix(c,(.36,.075,.035,1),t.m('MULTIPLY',t.ramp(n2,.46,.70),t.m('MULTIPLY',r,.95))); bl=t.m('MULTIPLY',t.ramp(n,.40,.70),t.ramp(n2,.30,.62,.05,.34)); c=t.mix(c,(.50,.44,.55,1),bl)
    p=t.bsdf(Base_Color=c,Roughness=t.lerp(.13,.50,t.m('MULTIPLY',bl,2.4,clamp=True)),IOR=1.42); p.inputs['Subsurface Weight'].default_value=.55; p.inputs['Subsurface Radius'].default_value=(1.,.12,.14); p.inputs['Subsurface Scale'].default_value=.007; t.out(p); return m
@mat
def scar(): return mats.flat('scar',(.17,.085,.030),.8)
@mat
def stem(): return mats.flat('stem',(.16,.17,.045),.7)
def furm(name,c1,c2,shine=.18):
    m,t=new(name); r=t('Attribute',{'attribute_name':'hr'}).outputs[2]; h=t('HairInfo').outputs['Intercept']; c=t.mix((*c1,1),(*c2,1),r); c=t.mix(t.mix(c,(.25,.25,.25,1),1,'MULTIPLY'),c,t.ramp(h,.0,.55)); a=t('MixShader',i0=.30,i1=t('BsdfDiffuse',Color=c),i2=t('BsdfTranslucent',Color=c)); t.out(t('MixShader',i0=shine*.35,i1=a,i2=t('BsdfGlossy',Color=(.9,.8,.7),Roughness=.45))); return m
FUR=dict(furb=((.40,.185,.066),(.52,.265,.105)),furl=((.70,.49,.28),(.80,.61,.39)))
for _n,(_a,_b) in FUR.items():
    mats.REG[_n]=(lambda n,a,b:lambda:furm(n,a,b))(_n,_a,_b); mats.REG[_n+'s']=(lambda n,a:lambda:mats.flat(n+'s',tuple(x*.55 for x in a),.95))(_n,_a)
@mat
def mouthm(): return mats.flat('mouthm',(.014,.011,.010),.95,Coat_Weight=0.,Specular_IOR_Level=.05)
@mat
def nosem(): return mats.flat('nosem',(.014,.011,.010),.22,Coat_Weight=.6)
@mat
def eyem(): return mats.flat('eyem',(.006,.004,.003),.06,Coat_Weight=1.)
@mat
def glint(): return mats.tint('glint',(1,1,1),1.6)
@mat
def hsred(): return mats.paint('hsred',(.55,.022,.016),.3,coat=.4,wear=.08,dust=.05,scuff=.3,size=.3,edge=0)
@mat
def wood67():
    m,t=new('wood67'); v=t('TexCoord').outputs['Object']; c=t.img('wood_c.png',t.scale(v,1/.7),box=True).outputs[0]; h=t.img('wood_h.png',t.scale(v,1/.7),True,True).outputs[0]; i=t('NewGeometry').outputs['Random Per Island']; c=t.mix(c,(.95,.76,.54,1),.45,'MULTIPLY'); c=t.mix(c,t.mix((.62,.52,.42,1),(1,.95,.88,1),i),1,'MULTIPLY'); g=t.img('scratch_c.png',t.scale(v,1.6),True,True).outputs[0]; c=t.mix(c,(.10,.065,.04,1),t.m('MULTIPLY',g,.4)); t.out(t.bsdf(Base_Color=c,Roughness=.75,Normal=t('Bump',Strength=.6,Distance=.0015,Height=h))); return m
@mat
def board():
    m,t=new('board'); v=t('TexCoord').outputs['Object']; c=t.img('wood_c.png',t.scale(v,1/1.1),box=True).outputs[0]; h=t.img('wood_h.png',t.scale(v,1/1.1),True,True).outputs[0]; i=t('NewGeometry').outputs['Random Per Island']; c=t.mix(c,t.mix((.62,.44,.30,1),(.86,.66,.47,1),i),.8,'MULTIPLY'); t.out(t.bsdf(Base_Color=c,Roughness=.6,Normal=t('Bump',Strength=.6,Distance=.0015,Height=h))); return m
@mat
def ink67(): return mats.flat('ink67',(.030,.016,.045),.75)
@mat
def scalew(): return mats.paint('scalew',(.62,.63,.62),.22,coat=.5,wear=.05,dust=.04,scuff=.25,size=.4,edge=0)
@mat
def lcd(): return mats.flat('lcd',(.42,.52,.40),.35,emit=.10)
@mat
def lcdt(): return mats.flat('lcdt',(.012,.016,.012),.5)
@mat
def vineleaf(): return world.leafm('vineleaf',(.095,.165,.022),(.20,.265,.040),.45,.55)
@mat
def leafy(): return world.leafm('leafy',(.20,.19,.025),(.10,.17,.025),.45,.4)
@mat
def lawng(): return world.leafm('lawng',(.050,.105,.014),(.120,.180,.030),.42,.38)
@mat
def lawnd(): return world.leafm('lawnd',(.26,.22,.085),(.17,.18,.05),.5,.35)
# ---------------------------------------------------------------- grapes
def uvball(a,b,c,nu=18,nv=11):
    v=[(0,0,-c)]+[(a*math.sin(math.pi*j/nv)*math.cos(2*math.pi*i/nu),b*math.sin(math.pi*j/nv)*math.sin(2*math.pi*i/nu),-c*math.cos(math.pi*j/nv)) for j in range(1,nv) for i in range(nu)]+[(0,0,c)]; f=[(0,1+(i+1)%nu,1+i) for i in range(nu)]; n=len(v)-1
    for j in range(nv-2): f+=[(1+j*nu+i,1+j*nu+(i+1)%nu,1+(j+1)*nu+(i+1)%nu,1+(j+1)*nu+i) for i in range(nu)]
    o=1+(nv-2)*nu; f+=[(o+i,o+(i+1)%nu,n) for i in range(nu)]; return v,f
def grape():
    """2 cm red grape, a little longer than wide, with the mark where the stem was"""
    v,f=uvball(.0095,.0095,.0124); v=[(x,y,z-(.0009*math.exp(-((x*x+y*y)/.0022**2)) if z>0 else 0)) for x,y,z in v]; m=[0]*len(f); k=len(v); v+=[(.0021*math.cos(a),.0021*math.sin(a),.0120) for a in np.linspace(0,6.283,9)[:-1]]+[(0,0,.0113)]; f+=[(k+i,k+(i+1)%8,k+8) for i in range(8)]; m+=[1]*8; return v,f,m
class Grapes:
    """the grapes in one bowl. at(s): how the pile looked s seconds into the drop. n: how many of them"""
    def __init__(s,name,n=56,parent=None): s.n=n; s.b=fx.Bits(name,[grape()],[0]*n,np.random.default_rng(4).uniform(.95,1.05,n),('grapem','scar'),smooth=True); s.b.o.location=(0,0,BOWLZ if parent else 0); s.b.o.parent=parent
    def at(s,t,n=None,rate=1.,over={}):
        n=s.n if n is None else n; i=min(max(np.searchsorted(PT,t)-1,0),len(PT)-2); f=cl((t-PT[i])/(PT[i+1]-PT[i])); P=PP[i]*(1-f)+PP[i+1]*f; Q0,Q1=PQ[i],PQ[i+1]; Q1=np.where((Q0*Q1).sum(1,keepdims=True)<0,-Q1,Q1); Q=Q0*(1-f)+Q1*f; Q/=np.linalg.norm(Q,axis=1,keepdims=True); U=(PP[i+1]-PP[i])/(PT[i+1]-PT[i])*rate; on=(np.arange(56)<n)&(PT0<=t); U=np.where(np.abs(U)<20,U,0)
        for k,(p,v) in over.items(): P[k]=p; U[k]=v; on[k]=True
        s.b.set(P[:s.n],Q[:s.n],U[:s.n],None,on[:s.n].astype(float))
    def rest(s,n=None): n=s.n if n is None else n; s.at(PT0[n]-.02 if n<56 else PT[-1],n)
# ---------------------------------------------------------------- drone, 249 g
def bowl(name='bowl',parent=None,z=BOWLZ):
    from pile import PROF
    B=Builder(); pr=[(r,h) for r,h in PROF]; xs=np.linspace(0,1,26); s=np.r_[0,np.cumsum(np.hypot(*np.diff(np.array(pr),axis=0).T))]; s/=s[-1]; from scipy.interpolate import PchipInterpolator as PI; a=np.array(pr); q=np.c_[PI(s,a[:,0])(xs),PI(s,a[:,1])(xs)]; q[0,0]=0; B.lathe('bowlm',[(r+(.0004 if r>0 else 0),h-.0004) for r,h in q],seg=72); r,h=q[-1]; B.lathe('bowlrim',[(r-.0004,h-.0008),(r-.0004,h+.0010),(r+.0010,h+.0017),(r+.0034,h+.0012),(r+.0036,h-.0004),(r+.0012,h-.0008),(r-.0004,h-.0008)],seg=72); B.lathe('bowlrim',[(.0315,-.0022),(.0335,-.0022),(.0338,-.0002),(.0315,-.0002)],seg=60)
    o=B.build(name,parent=parent,smooth=60); o.location=(0,0,z); return o
def drone(name='d47',num='47',withbowl=True,grapes=56,paint='body47'):
    """small quad: 21 cm between motors, 12 cm propellers, feet 4.5 cm under the centre"""
    root=empty(name); C=craft.Craft(root); B=Builder(); se=lambda w,h,z,x,p=.62:[(x,w*math.copysign(abs(math.cos(a))**p,math.cos(a)),z+h*math.copysign(abs(math.sin(a))**p,math.sin(a))) for a in np.linspace(0,2*math.pi,44,endpoint=False)]
    S=[(-.078,.010,.007,-.003),(-.077,.017,.011,-.003),(-.070,.0235,.0155,-.0025),(-.055,.028,.0185,-.0025),(-.02,.0305,.0200,-.0025),(.02,.0305,.0200,-.0025),(.050,.0275,.0180,-.003),(.066,.022,.0145,-.004),(.074,.016,.010,-.005),(.0755,.009,.005,-.005)]; X=[q[0] for q in S]
    B.loft(paint,[se(*[float(np.interp(x,X,[q[i] for q in S])) for i in (1,2,3)],x) for x in np.r_[X[0],X[1],np.linspace(X[2],X[-3],20),X[-2],X[-1]]])
    B.loft('num47',[se(*[float(np.interp(x,X,[q[i] for q in S]))+(.0004 if i<3 else 0) for i in (1,2,3)],x) for x in (-.060,-.0565,-.053)]); 
    for s in (1,-1): B.text('num47',num,.033,(.002,s*.0303,-.0035),(90,0,180 if s>0 else 0),h=.0008,font=FONT)
    B.cyl('arm47',.0315,.008,(0,0,.0205),seg=60,bevel=.0015); B.cyl('arm47',.0345,.003,(0,0,.0240),seg=60,bevel=.001)
    with B.at((.0765,0,-.006)): B.box('arm47',(.012,.022,.016),(-.002,0,0),bevel=.004); B.cyl('arm47',.0072,.007,(.006,0,0),'x',28,.001); B.cyl('lens',.0058,.0012,(.0098,0,0),'x',28,.0005); B.cyl('alu',.0063,.0008,(.0096,0,0),'x',28,.0002)
    ang=[-45,135,45,-135]; cw=[1,1,-1,-1]; L=.107
    for i,(a,d) in enumerate(zip(ang,cw)):
        with B.at(r=(0,0,a)):
            B.loft('arm47',[[(x,w*math.cos(q),z+h*math.sin(q)) for q in np.linspace(0,2*math.pi,16,endpoint=False)] for x,w,h,z in ((.018,.0105,.0070,.000),(.045,.0085,.0060,.001),(.080,.0066,.0050,.000),(.100,.0070,.0050,-.0005),(L,.0070,.0045,-.0005))]); B.cyl('arm47',.0112,.012,(L,0,-.0005),seg=36,bevel=.002); B.lathe(paint,[(.0114,-.0035),(.0117,-.003),(.0117,.000),(.0114,.0005)],at=(L,0,0),seg=36); B.tube('arm47',[(L,0,-.004),(L-.003,0,-.022),(L-.008,0,-.040)],[.0052,.0042,.0036],10); B.lathe('rubber',[(0,-FOOT),(.0040,-FOOT),(.0050,-FOOT+.002),(.0046,-FOOT+.008),(0,-FOOT+.009)],at=(L-.008,0,0),seg=16); B.box('ledg' if abs(a)>90 else 'ledr',(.003,.006,.002),(L+.0112,0,.001),bevel=.0006)
    B.build(name+'_body',parent=root,smooth=40)
    for i,(a,d) in enumerate(zip(ang,cw)):
        B=Builder(); B.lathe('alu',[(.0088,.0055),(.0092,.0060),(.0092,.0125),(.0080,.0140),(0,.0142)],seg=36); B.cyl('steel',.0022,.006,(0,0,.017),seg=12,bevel=.0004)
        with B.at((0,0,.0160)): craft.prop(B,.0595,'propg',d,2,'propgt',pitch=.5)
        o=B.build(f'{name}_m{i+1}',parent=root,smooth=40); q=math.radians(a); o.location=(L*math.cos(q),L*math.sin(q),0); C.spin.append(o)
    C.cw=cw; C.bowl=bowl(name+'_bowl',root) if withbowl else None; C.g=Grapes(name+'_g',grapes,root) if withbowl else None; return C
FONT='/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
# ---------------------------------------------------------------- scale and crate
def scale(txt,at,yaw=0,name='scale'):
    """flat kitchen scale, 4.2 cm high to the top of the plate. The screen faces -y before turning"""
    root=empty(name); root.location=at; root.rotation_euler=(0,0,yaw); B=Builder(); B.box('scalew',(.245,.285,.026),(0,-.022,.017),bevel=.009,seg=3); B.cyl('arm47',.018,.010,(0,.012,.032),seg=24); B.cyl('steel',.110,.006,(0,.012,.039),seg=80,bevel=.0025)
    for x in (-.10,.10):
        for y in (-.14,.10): B.cyl('rubber',.010,.006,(x,y,.003),seg=16)
    with B.at((0,-.160,.030),(50,0,0)): B.box('scalew',(.215,.072,.020),(0,0,-.004),bevel=.006,seg=3); B.box('arm47',(.195,.060,.003),(0,0,.0062),bevel=.001); B.box('lcd',(.182,.050,.002),(0,0,.0074),bevel=.0006); B.text('lcdt',txt,.060,(.0,-.0004,.0086),h=.0002,font='/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf')
    B.build(name+'b',parent=root,smooth=40); return root
SCALETOP=.042
def crate(at,yaw=0,name='crate'):
    root=empty(name); root.location=at; root.rotation_euler=(0,0,yaw); B=Builder(); W,L,H=.30,.44,.23; r=np.random.default_rng(3)
    for i in range(3):
        z=.036+i*.074
        for s in (-1,1): B.box('wood67',(L,.010,.066),(0,s*W/2,z),(0,r.normal(0,.4),0),bevel=.0015); B.box('wood67',(.010,W-.012,.066),(s*(L/2-.006),0,z),(r.normal(0,.4),0,0),bevel=.0015)
    for x in (-1,1):
        for y in (-1,1): B.box('wood67',(.024,.024,H-.004),(x*(L/2-.024),y*(W/2-.017),H/2),bevel=.002)
    B.box('wood67',(L-.02,W-.02,.008),(0,0,.012)); B.text('ink67','67',.178,(0,-W/2-.0054,.110),(90,0,0),h=.0003,font=FONT); B.build(name+'b',parent=root,smooth=30)
    n=520; g=fx.Bits(name+'g',[grape()],[0]*n,r.uniform(.95,1.15,n),('grapem','scar'),smooth=True,blur=False); x=r.uniform(-L/2+.025,L/2-.025,n); y=r.uniform(-W/2+.025,W/2-.025,n); P=np.c_[x,y,H-.045+.045*np.cos(x/L*2.6)*np.cos(y/W*2.6)+r.normal(0,.007,n)]; Q=r.normal(size=(n,4)); Q/=np.linalg.norm(Q,axis=1)[:,None]; NOW.main=True; g.set(P,Q); g.o.parent=root; B=Builder()
    for i in range(9): a=r.random()*6.283; c=(r.uniform(-.15,.15),r.uniform(-.09,.09),H+.006); B.tube('stem',[c,(c[0]+.02*math.cos(a),c[1]+.02*math.sin(a),c[2]+.016),(c[0]+.05*math.cos(a),c[1]+.05*math.sin(a),c[2]+.012)],.0014,5); leaf(B,(c[0]+.05*math.cos(a),c[1]+.05*math.sin(a),c[2]+.012),a,.075,r)
    B.build(name+'l',parent=root); return root
def leaf(B,at,a,k,r):
    """vine leaf with five points"""
    o=[(0,0)]; 
    for q,d in ((-150,.45),(-118,.62),(-95,.38),(-62,.88),(-34,.52),(0,1.),(34,.52),(62,.88),(95,.38),(118,.62),(150,.45)): o.append((d*math.cos(q*D),d*math.sin(q*D)))
    t=r.uniform(-25,25,3); v=[(.5,0,0)]+[(x+.35,y,-.22*y*y+.06*math.sin(5*y)-.12*x*x) for x,y in o[1:]]; f=[(0,i,i%11+1) for i in range(1,12)]
    with B.at(at,(t[0],t[1],math.degrees(a)),k): B.add('vineleaf',v,f)
# ---------------------------------------------------------------- the bear
def fur(name,parent,parts,dens,L,m,seed=0,droop=.5):
    """short plush hair on egg shapes. parts: [(centre, half sizes, turn)] , dens hairs per square metre, L length"""
    r=np.random.default_rng(seed); A=[]; 
    for c,h,R in parts:
        h=np.array(h); a=4*math.pi*(((h[0]*h[1])**1.6+(h[0]*h[2])**1.6+(h[1]*h[2])**1.6)/3)**(1/1.6); n=int(a*dens); u=r.normal(size=(n*3,3)); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.linalg.norm(u/h,axis=1); u=u[r.random(n*3)<w/w.max()][:n]; p=u*h; nn=u/h; nn/=np.linalg.norm(nn,axis=1)[:,None]; g=np.array([0,0,-1.]); M=np.array(R.to_matrix()) if R else np.eye(3); g=M.T@g; d=nn+droop*(g-nn*(nn@g)[:,None])*.6+r.normal(0,.28,(len(p),3)); d/=np.linalg.norm(d,axis=1)[:,None]; l=L*r.uniform(.6,1.2,len(p))[:,None]
        P=np.stack([p-nn*L*.1,p+nn*l*.25+d*l*.25,p+nn*l*.30+d*l*.70+g*l*.10],1); A.append(P@M.T+np.array(c))
    P=np.concatenate(A); n=len(P); cu=bpy.data.hair_curves.new(name); cu.add_curves([3]*n); cu.position_data.foreach_set('vector',P.astype(np.float32).ravel()); ra=np.tile(np.array([L*.037,L*.032,L*.010],np.float32),n); a=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',ra); a=cu.attributes.new('hr','FLOAT','CURVE'); a.data.foreach_set('value',r.random(n).astype(np.float32)); cu.materials.append(mats.get(m)); o=obj(name,cu,parent); return o
def egg(name,parent,parts,m,seed=0,dens=None,L=.0042,skin=True):
    B=Builder()
    for c,h,R in parts:
        with B.at(c,R or (0,0,0)): v,f=uvball(*h,28,18); B.add(m+'s',v,f)
    o=B.build(name,parent=parent,smooth=180); fur(name+'_f',parent,parts,dens or DENS,L,m,seed); return o
DENS=640000
class Bear:
    """the toy bear, standing. Everything is in its own size (31 cm tall), k makes it bigger. pose() is worked out fresh every time.
    x is forward, y left. hands: where the middle of each paw should be, in world metres (or None to let it hang)"""
    HIP=.080; NECK=V((.006,0,.128)); SH=.046; L1=.066; L2=.066
    def __init__(s,k=1.9,name='bear',headset=True):
        s.k=k; s.root=empty(name); s.root.scale=(k,k,k); s.hip=empty(name+'h',s.root); s.hip.rotation_mode='QUATERNION'; s.head=empty(name+'n',s.hip); s.head.rotation_mode='QUATERNION'; s.head.location=s.NECK
        egg(name+'b1',s.hip,[((0,0,.062),(.056,.062,.072),None)],'furb',1); egg(name+'b2',s.hip,[((.0225,0,.060),(.040,.044,.050),None)],'furl',2)
        for j in (-1,1): egg(f'{name}l{j}',s.root,[((-.002,j*.031,.052),(.0255,.0255,.052),None)],'furb',3+j); egg(f'{name}f{j}',s.root,[((.014,j*.033,.0165),(.036,.0245,.0165),None)],'furb',5+j)
        h=s.head; egg(name+'hd',h,[((0,0,.048),(.062,.068,.060),None)],'furb',10); egg(name+'mz',h,[((.046,0,.034),(.030,.034,.026),None)],'furl',11)
        for j in (-1,1): egg(f'{name}e{j}',h,[((-.006,j*.052,.098),(.012,.024,.024),None)],'furb',12+j); egg(f'{name}i{j}',h,[((.004,j*.052,.098),(.006,.015,.015),None)],'furl',14+j,L=.0025)
        B=Builder(); v,f=uvball(.010,.014,.009,20,12)
        with B.at((.0745,0,.047)): B.add('nosem',v,f)
        B.tube('mouthm',[(.0772,0,.040),(.0785,0,.033)],.0011,6); B.tube('mouthm',[(.0785,0,.033),(.0775,.0055,.0290),(.0735,.0125,.0285)],.0011,6); B.tube('mouthm',[(.0785,0,.033),(.0775,-.0055,.0290),(.0735,-.0125,.0285)],.0011,6)
        if headset:
            B.tube('arm47',[(-.004,.0735*math.cos(a),.044+.0690*math.sin(a)) for a in np.linspace(0,math.pi,15)],.0050,10)
            for j in (-1,1): B.cyl('arm47',.0200,.010,(-.004,j*.0680,.044),'y',36,.003); B.cyl('hsred',.0185,.008,(-.004,j*.0765,.044),'y',36,.003)
        B.build(name+'face',parent=h,smooth=60); s.eyes=[]
        for j in (-1,1):
            e=empty(f'{name}ey{j}',h); e.location=(.0555,j*.0245,.0645); B=Builder(); v,f=uvball(.0100,.0108,.0112,24,16); B.add('eyem',v,f)
            with B.at((.0088,.0035,.0046)): v,f=uvball(.0024,.0026,.0028,12,8); B.add('glint',v,f)
            B.build(f'{name}eb{j}',parent=e,smooth=180); s.eyes.append(e)
        s.ch=[]
        for j in (-1,1): c=empty(f'{name}ck{j}',h); c.location=(.022,j*.034,.026); egg(f'{name}c{j}',c,[((.004,j*.006,.0),(.030,.030,.028),None),((.020,j*.014,.008),(.013,.013,.013),None),((.012,j*.024,-.008),(.013,.012,.013),None),((.024,j*.004,-.012),(.012,.012,.012),None)],'furb',16+j); s.ch.append(c)
        s.arm=[]
        for j in (-1,1):
            u=empty(f'{name}u{j}',s.hip); u.rotation_mode='QUATERNION'; l=empty(f'{name}w{j}',s.hip); l.rotation_mode='QUATERNION'; p=empty(f'{name}p{j}',s.hip); p.rotation_mode='QUATERNION'
            egg(f'{name}ua{j}',u,[((s.L1/2,0,0),(s.L1/2+.018,.0190,.0190),None)],'furb',20+j); egg(f'{name}la{j}',l,[((s.L2/2,0,0),(s.L2/2+.012,.0172,.0172),None)],'furb',22+j); egg(f'{name}pw{j}',p,[((0,0,0),(.0200,.0195,.0205),None)],'furb',24+j); egg(f'{name}pp{j}',p,[((.0145,0,0),(.0075,.0125,.0128),None)],'furl',26+j,L=.0022); s.arm.append((u,l,p))
    def pose(s,pos=(0,0,0),yaw=0.,lean=0.,twist=0.,look=None,nod=0.,tilt=0.,turn=0.,hands=(None,None),palm=(None,None),cheeks=0.,blink=0.,bob=0.,reach=1.):
        """lean, nod, tilt, turn in degrees. look: a point in the world for the face to follow. reach: 0 leaves the arms hanging, 1 puts the paws at hands, in between on the way. palm: which way each palm faces in the world. hands are (right, left)"""
        k=s.k; s.root.location=pos; s.root.rotation_euler=(0,0,yaw*D); Rr=Matrix.Rotation(yaw*D,3,'Z'); Rh=Rr@Matrix.Rotation(twist*D,3,'Z')@Matrix.Rotation(lean*D,3,'Y'); hl=V((0,0,s.HIP+bob)); s.hip.location=hl; s.hip.rotation_quaternion=(Rr.inverted()@Rh).to_quaternion(); W=lambda p:V(pos)+Rr@(k*hl)+Rh@(k*V(p)); inv=lambda p:(Rh.inverted()@(V(p)-V(pos)-Rr@(k*hl)))/k
        q=Euler((tilt*D,nod*D,turn*D)).to_quaternion()
        if look is not None:
            d=inv(look)-(s.NECK+V((0,0,.055))); y=math.atan2(d.y,d.x); p=-math.atan2(d.z,math.hypot(d.x,d.y)); y=cl(y,-1.1,1.1); p=cl(p,-1.0,.8); q=Euler((0,0,y)).to_quaternion()@Euler((0,p,0)).to_quaternion()@Euler((tilt*D,nod*D,turn*D)).to_quaternion()
        s.head.rotation_quaternion=q
        for e in s.eyes: e.scale=(1,1,1-.9*blink)
        for i,c in enumerate(s.ch): z=.55+.75*cheeks if cheeks>0 else .30; c.scale=(z,z,z)
        for i,j in enumerate((-1,1)):
            S=V((.010,j*s.SH,.106)); T=S+V((.030,j*.030,-.092)); T=T.lerp(inv(hands[i]),reach) if hands[i] is not None else T; d=T-S; L=min(d.length,(s.L1+s.L2)*.995); d.normalize(); T=S+d*L; a=(s.L1**2-s.L2**2+L*L)/(2*L); h=math.sqrt(max(0,s.L1**2-a*a)); po=V((-.35,j*1.,-.8)); po=(po-d*po.dot(d)).normalized(); E=S+d*a+po*h; u,l,p=s.arm[i]; u.location=S; u.rotation_quaternion=(E-S).to_track_quat('X','Z'); l.location=E; l.rotation_quaternion=(T-E).to_track_quat('X','Z'); p.location=T; dd=Rh.inverted()@V(palm[i]) if palm[i] is not None else (T-E); p.rotation_quaternion=dd.to_track_quat('X','Z')
        s.W=W; s.H=lambda p:W(s.NECK+q@V(p))
# ---------------------------------------------------------------- the place
LEAF=[(.35,0,0)]+[(d*math.cos(q*D)+.0,d*math.sin(q*D),-.20*d*d*math.sin(q*D)**2-.10*(d*math.cos(q*D))**2+.05*math.sin(q*.08)) for q,d in ((-150,.52),(-118,.62),(-90,.66),(-62,.88),(-32,.74),(0,1.),(32,.74),(62,.88),(90,.66),(118,.62),(150,.52))]
class Leaves:
    """vine leaves carried by the wind along +x, so that you can see it blow"""
    def __init__(s,n=70,box=((-3,3),(-.6,2.4),(.05,2.9)),seed=0):
        r=np.random.default_rng(seed); s.n=n; s.box=box; s.r=r.random((n,8)); T=[(0,i,i%11+1) for i in range(1,12)]; s.b=fx.Bits('leaves',[([tuple(q) for q in LEAF],T,[0]*11)],[0]*n,r.uniform(.035,.06,n),('leafy',)); 
    def at(s,t,wind=10.,on=1.,eye=None):
        """eye: where the camera is, leaves closer than 1 m to it are left out, they would flash over the whole picture"""
        (a,b),(c,d),(e,f)=s.box; r=s.r; sp=wind*(.55+.4*r[:,3]); x=a+np.mod(r[:,0]*(b-a)+sp*t,b-a); y=c+r[:,1]*(d-c)+.12*np.sin(t*5+r[:,4]*6.3); z=e+r[:,2]*(f-e)+.16*np.sin(t*6*(.6+r[:,5])+r[:,6]*6.3); w=9+9*r[:,5]; A=t*w+r[:,6]*6.3; B_=t*w*.6+r[:,7]*6.3; Q=np.c_[np.cos(A/2)*np.cos(B_/2),np.sin(A/2)*np.cos(B_/2),np.cos(A/2)*np.sin(B_/2),np.sin(A/2)*np.sin(B_/2)]; s.b.set(np.c_[x,y,z],Q,.6*np.c_[sp,0*sp,.96*np.cos(t*6*(.6+r[:,5])+r[:,6]*6.3)*(.6+r[:,5])],None,((r[:,4]<on)&(eye is None or np.linalg.norm(np.c_[x,y,z]-np.array(eye if eye else (0,0,0)),axis=1)>1.)).astype(float))
def vine(name,seed):
    r=np.random.default_rng(seed); B=Builder(); B.tube('bark',[(0,0,-.05),(.03,.02,.35),(-.02,.0,.75),(.02,.01,1.05)],[.035,.028,.024,.018],7)
    for s in (-1,1): B.tube('bark',[(0,0,.85),(.02,s*.35,.95),(.0,s*.75,.98)],[.018,.013,.008],6)
    B.build(name+'t'); n=2300; p=np.c_[r.normal(0,.15,n),r.uniform(-.75,.75,n),.60+1.2*r.random(n)**.85]; p[:,0]*=1.25-.35*np.abs(p[:,2]-1.1); k=int(n*.03); p[:k,2]+=r.uniform(.0,.25,k); w=np.c_[np.sign(p[:,0])*.7+r.normal(0,.5,n),r.normal(0,.5,n),r.normal(.35,.4,n)]; w/=np.linalg.norm(w,axis=1)[:,None]; d=np.c_[r.normal(0,.4,n),r.normal(0,.6,n),-.5-r.random(n)]; d-=w*(d*w).sum(1,keepdims=True); d/=np.linalg.norm(d,axis=1)[:,None]; e=np.cross(w,d); z=(.115*r.uniform(.65,1.25,n))[:,None,None]; L=np.array(LEAF); v=(p[:,None]+z*(L[None,:,0:1]*d[:,None]+L[None,:,1:2]*e[:,None]+L[None,:,2:3]*w[:,None])).reshape(-1,3); T=np.array([(0,i,i%11+1) for i in range(1,12)]); T=(T[None]+np.arange(n)[:,None,None]*12).reshape(-1,3); o=obj(name,mesh(name,v,T,'vineleaf')); t=bpy.data.objects[name+'t']; bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.join(); return o
def lawn(name,pos,h,n,size=.32,seed=0,scale_=(.8,1.2),w=.0016,kinds=4):
    P=[]
    for k in range(kinds):
        v,f,m=world.blades(n,size,h,seed*10+k,.10,lean=.55,w=w,nseg=3); v[:,:2]-=size/2; me=mesh(f'{name}{k}',v,f,'lawng'); me.materials.append(mats.get('lawnd')); me.polygons.foreach_set('material_index',m.astype(np.int32)); P.append(obj(f'{name}{k}',me))
    r=np.random.default_rng(seed+5); return scatter(name,P,pos,yaw=r.random(len(pos))*6.283,scale=scale_[0]+(scale_[1]-scale_[0])*r.random(len(pos)))
@mat
def turf():
    m,t=new('turf'); p=t('NewGeometry').outputs['Position']; n=t('Noise',Vector=p,Scale=2.2,Detail=6.,Roughness=.7).outputs[0]; n2=t('Noise',Vector=p,Scale=60.,Detail=3.).outputs[0]; c=t.mix((.028,.050,.010,1),(.085,.115,.024,1),t.ramp(n,.35,.65)); c=t.mix(c,(.045,.032,.016,1),t.ramp(n2,.55,.7,0,.6)); t.out(t.bsdf(Base_Color=c,Roughness=.95)); return m
def field(sun=(212,36),clouds='soft',rows=True,near=2.6,bare=None,**k):
    """short lawn in front of a vineyard. The rows run along y and start 6 m north"""
    world.sky(sun,1.3,clouds=clouds,**k); world.plane('turf',-1500,1500,-1500,1500,'turf'); kp=(lambda x,y:~bare(x,y)) if bare else None; g=world.grid
    lawn('lw',g(-near,near,-near*.8,near+1.4,.150,.35,1,keep=kp),.030,430,seed=1); far=lambda x,y:(np.abs(x)>near-.1)|(y>near+1.3)|(y<-near*.8+.1)
    lawn('lf',np.concatenate([g(-9,9,-6,14,.34,.5,2,keep=far)]),.045,300,.5,seed=2,w=.0028); lawn('lg',g(-40,40,14,60,1.0,.5,3),.07,240,1.1,seed=3,w=.006)
    if rows:
        r=np.random.default_rng(8); V_=[vine(f'vine{i}',i) for i in range(4)]; P=[]
        for x in np.arange(-34,35,2.3): y=np.arange(6.0,62,1.35); P.append(np.c_[np.full(len(y),x)+r.normal(0,.05,len(y)),y,np.zeros(len(y))])
        P=np.concatenate(P); scatter('vines',V_,P,yaw=r.choice([0,math.pi],len(P))+r.normal(0,.06,len(P)),scale=r.uniform(.92,1.12,len(P))); B=Builder()
        for x in np.arange(-34,35,2.3): B.cyl('wood67',.045,1.95,(x,5.2,.95),seg=8); B.tube('steel',[(x,5.2,1.8),(x,4.3,.0)],.004,4); B.tube('steel',[(x,5.2,1.25),(x,62,1.25)],.0025,4)
        B.build('posts')
    from r21 import places; places.far(lo=85,hi=150,n=200,H=(8,14),arc=(0,180)); places.hills((.055,.075,.045),700,85)

# ---------------------------------------------------------------- flights
FL={}
class Flight:
    """one take-off out of a flight log, turned so that the nose and the wind point along +x"""
    def __init__(s,f,a,b,cw=(1,1,-1,-1)):
        if f not in FL: FL[f]=np.load(HERE+f'/data/{f}.npz')['P']
        P=FL[f]; P=P[(P[:,0]>=a-1)&(P[:,0]<=b+1)]; s.t=P[:,0]; q=P[:,4:8]*[1,1,-1,-1]; q=q/np.linalg.norm(q,axis=1)[:,None]
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0: q[i]*=-1
        s.q=q; s.p=np.c_[P[:,1],-P[:,2],-P[:,3]]; s.p[:,:2]-=s.p[0,:2]; r=P[:,18:22]*2*math.pi*.01; s.a=np.cumsum(r,0)*np.array(cw); s.a-=s.a[0]; s.rps=P[:,18:22]; s.w=P[:,23]
    def __call__(s,t):
        i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); f=cl((t-s.t[i])/(s.t[i+1]-s.t[i])); m=lambda A:A[i]*(1-f)+A[i+1]*f; q=m(s.q); return V(m(s.p)),tuple(q/np.linalg.norm(q)),list(m(s.a))
    def at(s,A,t): return np.interp(t,s.t,A if A.ndim==1 else A.mean(1))
