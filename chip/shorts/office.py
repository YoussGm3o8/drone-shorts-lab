"""An office with straight lines everywhere: blinds, shelves, a cutting mat. The drone, a propeller with a bit missing, cutters, rice, a phone, a stapler stuck in jelly. Desk top is z=0, the window is at y=+3."""
import bpy, math, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, fx, craft
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh
from r21.mats import mat, new
import gk
D=math.pi/180; R=np.random.default_rng; PR=.0595
flat=lambda n,c,r=.6,**k:mats.REG.__setitem__(n,lambda:mats.flat(n,c,r,**k))
for n,c,r in (('wallp',(.50,.52,.52),.9),('slat',(.74,.74,.72),.5),('framew',(.66,.67,.67),.4),('desk',(.56,.40,.25),.42),('deskleg',(.10,.10,.11),.4),('carpet',(.10,.12,.15),1.),('shelfw',(.70,.70,.68),.5),('paperw',(.80,.80,.77),.8),('mug',(.70,.055,.03),.22),('coffee',(.03,.012,.005),.15),('key',(.045,.047,.05),.5),('keyb',(.12,.125,.13),.5),('chairm',(.035,.04,.05),.75),('tie',(.03,.10,.34),.7),('collar',(.78,.78,.76),.85),('rice',(.80,.77,.68),.35),('grip',(.02,.13,.55),.38),('matg',(.012,.12,.075),.62),('matl',(.40,.52,.42),.6),('scrblk',(.004,.004,.005),.06),('bez',(.012,.012,.013),.25),('stap',(.05,.052,.058),.32),('platew',(.78,.79,.80),.18),('leafp',(.05,.16,.03),.5),('pot',(.55,.26,.14),.8)): flat(n,c,r)
BIND=[(.45,.03,.025),(.03,.12,.38),(.62,.42,.05),(.05,.24,.13),(.50,.51,.50),(.06,.06,.07),(.34,.08,.20)]
for i,c in enumerate(BIND): flat(f'bind{i}',c,.55)
@mat
def desk():
    m,t=new('desk'); p=t('NewGeometry').outputs['Position']; c=t.img('wood_c.png',t.scale(p,(1/.9,1/.9,1/.9),(0,0,0),(0,0,math.pi/2)),box=True).outputs[0]; c=t.mix(c,(.93,.72,.50,1),.75,'MULTIPLY'); c=t.mix(c,(.60,.42,.26,1),.45); t.out(t.bsdf(Base_Color=c,Roughness=.40)); return m
@mat
def skyw(): return mats.tint('skyw',(.80,.91,1.),5.)
@mat
def jelly():
    """lemon jelly: clear, yellow where it is thick"""
    m,t=new('jelly'); g=t('BsdfPrincipled',Base_Color=(1.,.74,.10),Roughness=.04,IOR=1.34); g.inputs['Transmission Weight'].default_value=1; tr=t('BsdfTransparent',Color=(1.,.80,.30)); lp=t('LightPath'); em=t('Emission',Color=(1.,.55,.03),Strength=.10); a=t('AddShader'); t.set(a.inputs[0],g); t.set(a.inputs[1],em); t.out(t('MixShader',i0=lp.outputs['Is Shadow Ray'],i1=a,i2=tr)); return m
def light(name,at,to,size,power,color=(1,1,1)):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=power; l.color=color; o=obj(name,l); o.location=at; o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler(); return o
def room():
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.75,.85,1,1); b.inputs[1].default_value=.32
    world.plane('floor',-5,5,-5,3,'carpet',-.75); B=Builder(); Y=3.; x0,x1,z0,z1=-1.75,.42,.10,1.72
    B.box('wallp',(3.4,.2,3.2),(x0-1.7,Y+.1,.8)); B.box('wallp',(4.,.2,3.2),(x1+2.,Y+.1,.8)); B.box('wallp',(x1-x0,.2,.85),((x0+x1)/2,Y+.1,z0-.425)); B.box('wallp',(x1-x0,.2,.75),((x0+x1)/2,Y+.1,z1+.375))
    for x in (x0+.02,(x0+x1)/2,x1-.02): B.box('framew',(.05,.06,z1-z0),(x,Y+.09,(z0+z1)/2),bevel=.005)
    B.box('framew',(x1-x0+.12,.16,.04),((x0+x1)/2,Y-.03,z0-.02),bevel=.006); B.box('framew',(x1-x0,.06,.05),((x0+x1)/2,Y-.05,z1-.025),bevel=.005)
    for i in range(int((z1-z0-.06)/.042)): B.box('slat',(x1-x0-.03,.048,.0022),((x0+x1)/2,Y-.05,z0+.03+i*.042),(38,0,0))
    for x in (x0+.35,x1-.35,(x0+x1)/2): B.box('slat',(.012,.001,z1-z0-.04),(x,Y-.078,(z0+z1)/2))
    B.build('wall',smooth=20); world.plane('skyq',0,1,0,1,'skyw'); q=bpy.data.objects['skyq']; q.rotation_euler=(math.pi/2,0,0); q.scale=(x1-x0+.6,z1-z0+.5,1); q.location=(x0-.3,Y+.5,z0-.25)
    shelf(1.22,Y-.17,1.35); 
    light('key',(-2.6,-2.4,2.3),(.0,.0,.1),(2.2,1.6),92,(1.,.955,.89)); light('fill',(2.8,-1.6,1.9),(0,.3,.2),(1.8,1.8),26,(.86,.93,1.)); light('win',((x0+x1)/2,Y-.25,1.0),(0,0,.1),(2.,1.5),34,(.86,.94,1.))
def shelf(x,y,W,name='shelf'):
    B=Builder(); r=R(3); H=2.35; z0=-.75; dp=.32
    for s in (-1,1): B.box('shelfw',(.025,dp,H),(x+s*W/2,y,z0+H/2),bevel=.002)
    B.box('shelfw',(W,.01,H),(x,y+dp/2,z0+H/2)); Z=[-.70,-.36,-.02,.32,.66,1.0,1.34,1.59]
    for z in Z: B.box('shelfw',(W,dp,.022),(x,y,z),bevel=.002)
    for k,z in enumerate(Z[:-1]):
        q=x-W/2+.03
        while q<x+W/2-.07:
            g=r.random()
            if k>=2 and g<.12: q+=r.uniform(.05,.14); continue
            w=r.uniform(.035,.075); h=r.uniform(.24,.295) if k<6 else .19; m=f'bind{int(r.integers(0,7))}'; B.box(m,(w-.003,.24,h),(q+w/2,y-.02,z+.011+h/2),bevel=.003); B.box('paperw',(w*.62,.002,h*.32),(q+w/2,y-.141,z+.011+h*.66)); B.lathe('alu',[(.006,0),(.011,0),(.011,.002),(.006,.002)],at=(q+w/2,y-.140,z+.045),r=(90,0,0),seg=16); q+=w
    B.build(name,smooth=20)
def desktop():
    B=Builder(); B.box('desk',(1.9,.95,.035),(0,.05,-.0175),bevel=.004)
    for x in (-.88,.88):
        for y in (-.36,.46): B.box('deskleg',(.05,.05,.715),(x,y,-.39),bevel=.004)
    B.build('desko',smooth=30)
def jello(at=(.20,-.17,0),yaw=-25,k=1.):
    """a stapler stuck in lemon jelly, on a plate"""
    root=empty('jello'); root.location=at; root.rotation_euler=(0,0,yaw*D); root.scale=(k,)*3; B=Builder(); B.lathe('platew',[(0,.003),(.060,.003),(.066,.004),(.098,.013),(.101,.014),(.0995,.0155),(.066,.0068),(0,.006)],seg=72); B.build('plate',parent=root,smooth=60)
    n=144; P=[(.0790,.0062),(.0800,.0085),(.0775,.030),(.0735,.050),(.0700,.0600),(.0650,.0655),(.055,.0680),(.028,.0690),(0.,.0692)]; v=[];f=[]
    for j,(r,z) in enumerate(P[:-1]):
        for i in range(n): a=2*math.pi*i/n; q=r*(1+.045*abs(math.cos(a*8))**1.5*(1 if j<4 else (.7,.4,.15,0)[j-4])*(1 if j else .8)); v.append((q*math.cos(a),q*math.sin(a)*.80,z))
    v.append((0,0,P[-1][1])); m=len(P)-1
    for j in range(m-1): f+=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n)]
    f+=[((m-1)*n+i,(m-1)*n+(i+1)%n,m*n) for i in range(n)]; f.append(tuple(range(n))[::-1]); B=Builder(); B.add('jelly',v,f); o=B.build('jellyb',parent=root,smooth=70)
    B=Builder()
    with B.at((-.002,0,.030),(0,-9,4),.80): B.box('stap',(.128,.026,.007),(0,0,-.012),bevel=.003); B.box('alu',(.110,.012,.008),(.002,0,.005),bevel=.001); B.box('mug',(.118,.022,.013),(-.001,0,.0165),(0,3,0),bevel=.0055,seg=4); B.cyl('steel',.007,.024,(-.052,0,.004),'y',20,.001); B.box('steel',(.020,.014,.0012),(.050,0,-.008))
    B.build('stapler',parent=root,smooth=40); return root
def things():
    """what lies about on the desk"""
    B=Builder()
    with B.at((-.16,.02,0),(0,0,3)):
        B.box('keyb',(.36,.125,.012),(0,0,.009),bevel=.004)
        for j in range(5):
            for i in range(15): B.box('key',(.0195,.0190,.006),(-.158+i*.0226,-.044+j*.0222,.0175),bevel=.002,seg=1)
    with B.at((-.34,-.13,0)): B.lathe('mug',[(0,.002),(.036,.002),(.040,.006),(.041,.09),(.0405,.093),(.0385,.093),(.0375,.088),(.037,.012),(0,.010)],seg=48); B.lathe('coffee',[(0,.078),(.0372,.078)],seg=40); B.tube('mug',[(-.040,0,.075),(-.063,0,.072),(-.068,0,.048),(-.058,0,.026),(-.040,0,.022)],.0052,10)
    B.build('stuff',smooth=40); B=Builder(); r=R(5)
    for i in range(7): B.box('paperw',(.21,.297,.0008),(.47+r.normal(0,.004),.0+r.normal(0,.004),.0006+i*.0009),(0,0,8+r.normal(0,2.5)))
    B.box('bind1',(.23,.31,.03),(.62,.30,.016),(0,0,-6),bevel=.003); B.box('bind0',(.22,.30,.035),(.62,.30,.049),(0,0,4),bevel=.003); B.build('paper')
def suit(b):
    """collar and tie for the bear"""
    B=Builder(); k=[(.036*math.cos(a)*1.10+.004,.040*math.sin(a)*1.10,.128) for a in np.linspace(-math.pi*.97,math.pi*.97,40)]
    B.loft('tie',[[(.0555,-.007,.120),(.0555,.007,.120),(.052,.006,.106),(.052,-.006,.106)],[(.0615,-.008,.121),(.0615,.008,.121),(.060,.006,.106),(.060,-.006,.106)]]); 
    P=[(.0600,.0045,.107),(.0705,.0085,.075),(.0745,.0110,.045),(.0715,0,.030)]
    B.add('tie',[(x,y*s,z) for s in (1,-1) for x,y,z in P]+[(x+.003,y*s*.98,z) for s in (1,-1) for x,y,z in P],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(8,12,13,9),(9,13,14,10),(10,14,15,11)]); B.build('tieo',parent=b.hip,smooth=40)
    n=40; v=[];f=[]
    for i in range(n): a=2*math.pi*i/n; c,s=math.cos(a),math.sin(a); v+=[(.046*c+.004,.052*s,.131+.004*c),(.058*c+.004,.062*s,.117-.006*c)]
    f=[(2*i,2*i+1,(2*i+3)%(2*n),(2*i+2)%(2*n)) for i in range(n) if not i in (0,n-1)]; B=Builder(); B.add('collar',v,f); o=B.build('collaro',parent=b.hip,smooth=60); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.002
def chair():
    B=Builder(); B.box('chairm',(.44,.07,.50),(0,.0,.16),bevel=.03,seg=4); B.box('deskleg',(.06,.03,.5),(0,.05,-.25)); B.box('chairm',(.44,.42,.07),(0,-.22,-.20),bevel=.03); o=B.build('chair',smooth=40); o.location=(0,.90,.10); return o
# ---------------------------------------------------------------- propeller with a bit missing
def blade(B,R_,mat_,cw,a0,cut=0.,tip='propgt',pitch=.5,seed=0):
    """like craft.prop, but it stops cut metres early with a rough edge"""
    U=1-cut/(R_*.93); N=26; rings=[]; us=np.r_[np.linspace(0,.78,15),np.linspace(.78,U,12)[1:]] if U>.79 else np.linspace(0,U,N); r0=R(seed+7); jag=r0.normal(0,1,12)
    for q_,u in enumerate(us):
        r=R_*(.07+.93*u); ch=R_*(.085+.19*math.sin(math.pi*min(1,u*1.05+.12)**.75)*(1-u*.42)); ch*=(1 if u<.93 else math.sqrt(max(0.02,1-((u-.93)/.07)**2))); th=ch*(.16-.09*u); be=min(1.0,math.atan2(pitch*2*R_,2*math.pi*r)); sw=-.10*R_*max(0,u-.5)**1.6; ring=[]
        for k in range(12):
            q=2*math.pi*k/12; x=ch*.5*math.cos(q); z=th*.5*math.sin(q)*(1.25 if math.sin(q)>0 else .6)*(1+.5*math.cos(q)); x2=x*math.cos(be)-z*math.sin(be); z2=x*math.sin(be)+z*math.cos(be); e=0
            if cut and q_==len(us)-1: e=.0011*math.sin(3.1*math.cos(q)+seed)+.0004*jag[min(k,11-k)]
            ring.append((r+e,cw*(x2+sw),z2+R_*.02*u*u))
        rings.append(ring)
    c,s=math.cos(a0),math.sin(a0); T=lambda p:(p[0]*c-p[1]*s,p[0]*s+p[1]*c,p[2]); rings=[[T(p) for p in q] for q in rings]; k=14
    if U>.79: B.loft(mat_,rings[:k+1]); B.loft(tip,rings[k:])
    else: B.loft(mat_,rings)
def propeller(B,cut=0.,cw=1): blade(B,PR,'propg',cw,0.,cut); blade(B,PR,'propg',cw,math.pi,0.); B.cyl('propg',PR*.095,PR*.075,seg=24,bevel=PR*.012)
def piece(name,a,b,parent=None):
    """the bit between a and b metres from the tip"""
    B=Builder(); R_=PR; U1,U0=1-a/(R_*.93),1-b/(R_*.93); rings=[]; pitch=.5
    for u in np.linspace(U0,U1,9):
        r=R_*(.07+.93*u); ch=R_*(.085+.19*math.sin(math.pi*min(1,u*1.05+.12)**.75)*(1-u*.42)); ch*=(1 if u<.93 else math.sqrt(max(0.02,1-((u-.93)/.07)**2))); th=ch*(.16-.09*u); rings.append([(r-R_*(.07+.93*(U0+U1)/2),ch*.5*math.cos(q),th*.5*math.sin(q)*(1.25 if math.sin(q)>0 else .6)*(1+.5*math.cos(q))) for q in np.linspace(0,2*math.pi,12,endpoint=False)])
    B.loft('propgt',rings); o=B.build(name,parent=parent,smooth=40); o.rotation_mode='QUATERNION'; return o
def drone(name='d',num='249'):
    d=gk.drone(name,num,withbowl=False); o=d.spin[0]; d.alt=[]
    B=Builder(); B.lathe('alu',[(.0088,.0055),(.0092,.0060),(.0092,.0125),(.0080,.0140),(0,.0142)],seg=36); B.cyl('steel',.0022,.006,(0,0,.017),seg=12,bevel=.0004); q=B.build(name+'_bell',parent=d.root,smooth=40); q.location=o.location
    for j,c in enumerate((0.,.004,.010)):
        B=Builder()
        with B.at((0,0,.0160)): propeller(B,c,1)
        q=B.build(f'{name}{j}_m1',parent=d.root,smooth=40); q.location=o.location; d.alt.append(q)
    bpy.data.objects.remove(o); d.spin[0]=d.alt[0]; return d
def use(d,j):
    """which propeller sits on motor 1: 0 whole, 1 small chip, 2 big one"""
    d.spin[0]=d.alt[j]
    for i,o in enumerate(d.alt): o.hide_render=i!=j
class Loose:
    """a propeller lying on the mat, its two bits and the cutters"""
    def __init__(s,at=(-.52,-.20,0),yaw=0):
        s.root=empty('loose'); s.root.location=at; s.root.rotation_euler=(0,0,yaw*D); B=Builder(); B.box('matg',(.30,.22,.003),(0,0,.0015),bevel=.001)
        for i in range(-14,15): B.box('matl',(.0006 if i%5 else .0011,.20,.0002),(i*.01,0,.00305))
        for i in range(-10,11): B.box('matl',(.28,.0006 if i%5 else .0011,.0002),(0,i*.01,.00305))
        B.cyl('black',.011,.0185,(-.030,0,.0125),seg=40,bevel=.0015); B.cyl('steel',.0021,.007,(-.030,0,.0255),seg=16,bevel=.0004); B.build('mat',parent=s.root,smooth=30); s.p=[]
        for j,c in enumerate((0.,.004,.010)):
            B=Builder(); propeller(B,c); B.lathe('propg',[(.0022,-.0026),(.0052,-.0026),(.0052,.0028),(.0022,.0028)],seg=24); o=B.build(f'lp{j}',parent=s.root,smooth=40); o.location=(-.030,0,LIFT); s.p.append(o)
        s.bit=[piece('bit0',0,.004,s.root),piece('bit1',.004,.010,s.root)]; v,f=gk.uvball(.0034,.00105,.0010,24,12); B=Builder(); B.add('rice',v,f); s.rice=B.build('riceo',parent=s.root,smooth=180); s.cut=Cutters(s.root)
    def prop(s,j): [setattr(o,'hide_render',i!=j) for i,o in enumerate(s.p)]
TIP=lambda cut:V((-.030+PR-cut,0,LIFT+.0008))
LIFT=.0245
class Cutters:
    """side cutters, jaws above and below the blade. at(place of the bite, open degrees, heading of the handles, how far they rise)"""
    X=.021
    def __init__(s,parent):
        s.root=empty('cutters',parent); s.root.rotation_mode='QUATERNION'; s.h=[]; X=s.X
        for j in (-1,1):
            B=Builder(); q0=lambda x,a,b,z:[(x,j*a,z),(x,j*b,z*.55),(x,j*b,-z*.55),(x,j*a,-z)][::j]
            B.loft('steel',[q0(*k) for k in ((-.0005,.0,.0008,.0010),(.003,.0,.0024,.0020),(.009,.0,.0052,.0036),(.0135,.0002,.0074,.0046),(.017,.0004,.0080,.0048))]); B.cyl('steel',.0088,.0046,(X,0,j*.0024),seg=40,bevel=.0007)
            B.tube('steel',[(X+.004,-j*.003,j*.0016),(X+.012,-j*.0062,0),(X+.020,-j*.0085,0)],[.0040,.0036,.0032],14); B.tube('grip',[(X+.014,-j*.0068,0),(X+.018,-j*.0080,0),(X+.034,-j*.0125,0),(X+.060,-j*.0160,0),(X+.092,-j*.0140,0),(X+.098,-j*.0125,0)],[.0046,.0056,.0060,.0062,.0056,.0030],18); o=B.build(f'cj{j}',parent=s.root,smooth=40); s.h.append((o,j))
        B=Builder(); B.cyl('alu',.0040,.0118,(0,0,0),seg=28,bevel=.0009); o=B.build('pivot',parent=s.root,smooth=40); o.location=(X,0,0)
    def at(s,p,op,yaw,pitch=-18,roll=90):
        s.root.location=p; s.root.rotation_quaternion=Quaternion((0,0,1),yaw*D)@Quaternion((0,1,0),pitch*D)@Quaternion((1,0,0),roll*D)
        for o,j in s.h: a=-j*op*D; o.rotation_euler=(0,0,a); o.location=(s.X-s.X*math.cos(a),-s.X*math.sin(a),0)
class Phone:
    """phone on a little stand. W x H is the lit part, corners() gives it in the world for the picture that goes on it"""
    W,H=.0745,.1325
    def __init__(s,k=1.):
        s.k=k; s.root=empty('phone'); s.root.scale=(k,)*3; s.root.rotation_mode='QUATERNION'; B=Builder(); W,H=s.W,s.H; B.box('bez',(W+.007,.0085,H+.014),(0,.0044,0),bevel=.004,seg=3); B.box('scrblk',(W,.0004,H),(0,.00005,0)); B.build('phoneb',parent=s.root,smooth=40)
        B=Builder(); B.box('black',(.030,.018,.026),(0,.016,-.052),bevel=.004); B.tube('deskleg',[(0,.018,-.055),(0,.030,-.085),(0,.034,-.12)],.0045,10); B.build('phones',parent=s.root,smooth=40); s.root.location=(0,0,0)
    def pose(s,p,yaw=0.,tilt=0.): s.root.location=p; s.root.rotation_quaternion=Quaternion((0,0,1),yaw*D)@Quaternion((1,0,0),tilt*D)
    @staticmethod
    def corners(p,yaw=0.,tilt=0.,k=1.): q=Quaternion((0,0,1),yaw*D)@Quaternion((1,0,0),tilt*D); W,H=Phone.W/2,Phone.H/2; return [V(p)+q@V((x*W*k,-.0003*k,z*H*k)) for x,z in ((-1,1),(1,1),(1,-1),(-1,-1))]
def everything(S):
    room(); desktop(); things(); S.jel=jello(); S.d=drone(); S.b=gk.Bear(1.9,'bear',headset=False); suit(S.b); S.ch=chair(); S.L=Loose(); S.ph=Phone(1.32); S.arrow=Arrow()
class Arrow:
    """red arrow, starts at a point and lies along a flat direction, L metres long"""
    def __init__(s,w=.0023):
        s.w=w; s.root=empty('arrow'); s.root.rotation_mode='QUATERNION'; B=Builder(); B.cyl('arr',1.,1.,(0,0,.5),seg=28); s.a=B.build('arrs',parent=s.root,smooth=40); B=Builder(); B.lathe('arr',[(0,0),(2.7,0),(0,5.6)],seg=40); s.b=B.build('arrh',parent=s.root,smooth=30)
        for o in (s.a,s.b): o.rotation_mode='QUATERNION'; o.rotation_quaternion=Quaternion((0,1,0),math.pi/2)
    def at(s,p,yaw,L,w=1.):
        w*=s.w; h=5.6*w; s.root.location=p; s.root.rotation_quaternion=Quaternion((0,0,1),yaw); s.a.scale=(w,w,max(1e-4,L-h*.98)); s.b.scale=(w,w,w); s.b.location=(max(0,L-h),0,0)
@mat
def arr():
    m,t=new('arr'); g=t('BsdfPrincipled',Base_Color=(.80,.012,.008),Roughness=.4); em=t('Emission',Color=(1.,.012,.006),Strength=.22); a=t('AddShader'); t.set(a.inputs[0],g); t.set(a.inputs[1],em); t.out(a); return m
