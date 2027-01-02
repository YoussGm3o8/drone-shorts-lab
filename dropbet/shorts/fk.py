"""Things for the upside down propeller short: a street basketball court, drone number 07734 with one yellow propeller mounted upside down, the bear and its transmitter."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, fx, craft, places
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh, scatter
from r21.mats import mat, new
import gk
from gk import Bear, uvball
HERE=os.path.dirname(os.path.abspath(__file__)); D=math.pi/180; FOOT=.045; L=.107; ANG=[-45,135,45,-135]; CW=[1,1,-1,-1]
MOT=[V((L*math.cos(a*D),L*math.sin(a*D),0)) for a in ANG]; PZ=.0160          # motors, and how high the propeller sits over the arm
# ---------------------------------------------------------------- materials
@mat
def bodyw(): return mats.paint('bodyw',(.70,.69,.66),.26,coat=.7,wear=.10,dust=.05,scuff=.25,under=(.10,.10,.10),under_metal=0,size=.25,edge=0)
@mat
def digit(): return mats.flat('digit',(.012,.012,.014),.4)
@mat
def propy(): return mats.paint('propy',(.92,.52,.006),.30,wear=.05,dust=.0,scuff=.25,size=.2,edge=0,coat=.4)
@mat
def propyt(): return mats.paint('propyt',(.92,.52,.006),.30,wear=.05,dust=.0,scuff=.25,size=.2,edge=0,coat=.4)
def acrylic(name,color,wear=.5):
    """court paint rolled over asphalt: one flat colour, faded in patches, the stones showing through where people run"""
    m,t=new(name); p=t('NewGeometry').outputs['Position']; h=t.img('asphalt_h.png',t.scale(p,1/2.2),True).outputs[0]; g=t.img('scratch_c.png',t.scale(p,1/3.1),True).outputs[0]; mc=t('SeparateColor',Color=t.img('macro_c.png',t.scale(p,1/17.)).outputs[0]).outputs
    c=t.mix((*color,1),(*[x*.62+.05 for x in color],1),t.ramp(mc[0],.35,.70)); c=t.mix(c,(*[x*.80+.10 for x in color],1),t.m('MULTIPLY',g,.55)); k=t.m('MULTIPLY',t.ramp(h,.60,.80),t.ramp(mc[1],.42,.70,0,wear)); c=t.mix(c,(.16,.15,.145,1),k)
    t.out(t.bsdf(Base_Color=c,Roughness=t.lerp(.55,.8,g),Specular_IOR_Level=.35,Normal=t('Bump',Strength=.55,Distance=.0035,Height=h))); return m
@mat
def courtr(): return acrylic('courtr',(.42,.095,.045))
@mat
def courtb(): return acrylic('courtb',(.020,.105,.245))
@mat
def courtg(): return acrylic('courtg',(.045,.150,.085))
@mat
def courtl(): return acrylic('courtl',(.74,.73,.69),.35)
@mat
def chain():
    """green chain link, a sheet with holes"""
    m,t=new('chain'); s=t('SeparateXYZ',Vector=t('TexCoord').outputs['Object']).outputs; u=t.m('ADD',s[0],s[1]); w=.075
    def wire(sgn): q=t.m('FRACT',t.m('DIVIDE',t.m('ADD',t.m('MULTIPLY',u,sgn),s[2]),w)); return t.m('LESS_THAN',t.m('ABSOLUTE',t.m('SUBTRACT',q,.5)),.052)
    k=t.m('MAXIMUM',wire(1),wire(-1)); t.out(t('MixShader',i0=k,i1=t('BsdfTransparent'),i2=t.bsdf(Base_Color=(.030,.085,.055),Roughness=.45))); return m
@mat
def post_(): return mats.paint('post_',(.030,.085,.055),.45,wear=.3,dust=.3,scuff=.4,edge=0,size=.6)
@mat
def rimm(): return mats.paint('rimm',(.75,.12,.02),.4,wear=.3,dust=.1,scuff=.4,edge=0,size=.3)
@mat
def netm(): return mats.flat('netm',(.70,.69,.66),.8)
@mat
def ballm():
    m,t=new('ballm'); v=t('TexCoord').outputs['Object']; n=t('TexVoronoi',Vector=v,Scale=170.) if False else t('Noise',Vector=v,Scale=420.,Detail=1.).outputs[0]; t.out(t.bsdf(Base_Color=(.52,.17,.045),Roughness=.6,Normal=t('Bump',Strength=.35,Distance=.0012,Height=n))); return m
def discm(name,color,al):
    """what the eye makes of a fast propeller: a thin sheet of its colour, stronger towards the tips"""
    m,t=new(name); p=t('TexCoord').outputs['Object']; r=t.m('DIVIDE',t('VectorMath',{'operation':'LENGTH'},i0=p).outputs[1],.0595); a=t.m('MULTIPLY',t.ramp(r,.15,.9,.45,1.),al); a=t.m('MULTIPLY',a,t.ramp(r,1.,.965)); t.out(t('MixShader',i0=a,i1=t('BsdfTransparent'),i2=t.bsdf(Base_Color=color,Roughness=.5))); return m
@mat
def discy(): return discm('discy',(.95,.56,.008),.50)
@mat
def discg(): return discm('discg',(.05,.051,.055),.24)
@mat
def seam(): return mats.flat('seam',(.015,.012,.010),.7)
# ---------------------------------------------------------------- drone
SEG={'0':'abcdef','7':'abc','3':'abgcd','4':'fgbc'}
def digits(B,m,txt,h,at,r,th=.0009):
    """calculator digits. Turned half round, 07734 reads hELLO"""
    w=h*.52; e=h*.125; H=h/2; pit=w+h*.26; x0=-(len(txt)-1)*pit/2
    with B.at(at,r):
        for i,c in enumerate(txt):
            x=x0+i*pit
            for s in SEG[c]:
                (cx,cy,ho)={'a':(0,H-e/2,1),'d':(0,-H+e/2,1),'g':(0,0,1),'b':(w/2-e/2,H/2,0),'c':(w/2-e/2,-H/2,0),'f':(-w/2+e/2,H/2,0),'e':(-w/2+e/2,-H/2,0)}[s]; l=(w if ho else H)-e*.45
                o=[(-l/2,0),(-l/2+e/2,e/2),(l/2-e/2,e/2),(l/2,0),(l/2-e/2,-e/2),(-l/2+e/2,-e/2)]; o=o if ho else [(-b,a) for a,b in o]; B.plate(m,[(x+cx+a,cy+b) for a,b in o],th)
def propeller(name,d,flip=False,parent=None):
    """flip: the same propeller, turned over before it goes on the motor. It keeps its twist direction"""
    B=Builder(); m='propy' if flip else 'propg'
    with B.at((0,0,PZ),(180 if flip else 0,0,0)): craft.prop(B,.0595,m,d,2,'propyt' if flip else 'propgt',pitch=.62)
    B.lathe('alu',[(.0088,.0055),(.0092,.0060),(.0092,.0125),(.0080,.0140),(0,.0142)],seg=36) if parent else None; B.cyl('steel',.0022,.006,(0,0,.0185),seg=12,bevel=.0004) if parent else None
    return B.build(name,parent=parent,smooth=40)
def drone(name='dr',num='07734',flipped=(2,)):
    root=empty(name); C=craft.Craft(root); C.disc=[]; B=Builder(); se=lambda w,h,z,x,p=.62:[(x,w*math.copysign(abs(math.cos(a))**p,math.cos(a)),z+h*math.copysign(abs(math.sin(a))**p,math.sin(a))) for a in np.linspace(0,2*math.pi,44,endpoint=False)]
    S=[(-.078,.010,.007,-.003),(-.077,.017,.011,-.003),(-.070,.0235,.0155,-.0025),(-.055,.028,.0185,-.0025),(-.02,.0305,.0200,-.0025),(.02,.0305,.0200,-.0025),(.050,.0275,.0180,-.003),(.066,.022,.0145,-.004),(.074,.016,.010,-.005),(.0755,.009,.005,-.005)]; X=[q[0] for q in S]
    B.loft('bodyw',[se(*[float(np.interp(x,X,[q[i] for q in S])) for i in (1,2,3)],x) for x in np.r_[X[0],X[1],np.linspace(X[2],X[-3],20),X[-2],X[-1]]])
    for s in (1,-1): digits(B,'digit',num,.0215,(.0,s*.0304,-.0030),(90,0,180) if s>0 else (90,180,0))          # left side right way up, right side turned half round: hELLO
    digits(B,'digit',num,.0150,(-.0,0,.0257),(0,0,-90))
    B.cyl('arm47',.0315,.008,(0,0,.0205),seg=60,bevel=.0015); B.cyl('bodyw',.0325,.003,(0,0,.0240),seg=60,bevel=.001)
    with B.at((.0765,0,-.006)): B.box('arm47',(.012,.022,.016),(-.002,0,0),bevel=.004); B.cyl('arm47',.0072,.007,(.006,0,0),'x',28,.001); B.cyl('lens',.0058,.0012,(.0098,0,0),'x',28,.0005); B.cyl('alu',.0063,.0008,(.0096,0,0),'x',28,.0002)
    for i,(a,d) in enumerate(zip(ANG,CW)):
        with B.at(r=(0,0,a)):
            B.loft('arm47',[[(x,w*math.cos(q),z+h*math.sin(q)) for q in np.linspace(0,2*math.pi,16,endpoint=False)] for x,w,h,z in ((.018,.0105,.0070,.000),(.045,.0085,.0060,.001),(.080,.0066,.0050,.000),(.100,.0070,.0050,-.0005),(L,.0070,.0045,-.0005))]); B.cyl('arm47',.0112,.012,(L,0,-.0005),seg=36,bevel=.002); B.lathe('bodyw',[(.0114,-.0035),(.0117,-.003),(.0117,.000),(.0114,.0005)],at=(L,0,0),seg=36); B.tube('arm47',[(L,0,-.004),(L-.003,0,-.022),(L-.008,0,-.040)],[.0052,.0042,.0036],10); B.lathe('rubber',[(0,-FOOT),(.0040,-FOOT),(.0050,-FOOT+.002),(.0046,-FOOT+.008),(0,-FOOT+.009)],at=(L-.008,0,0),seg=16); B.box('ledg' if abs(a)>90 else 'ledr',(.003,.006,.002),(L+.0112,0,.001),bevel=.0006)
    B.build(name+'_body',parent=root,smooth=40)
    for i,d in enumerate(CW): o=propeller(f'{name}_m{i+1}',d,i in flipped,root); o.location=MOT[i]; C.spin.append(o); q=ring(f'{name}_d{i+1}',.006,.0605,'discy' if i in flipped else 'discg',PZ+.0015,72); q.parent=root; q.location=MOT[i]; C.disc.append(q)
    return C
def radio(name='tx'):
    """the transmitter. y is up its face, z out of it. The left stick turns the drone"""
    root=empty(name); root.rotation_mode='QUATERNION'; B=Builder(); B.box('arm47',(.150,.095,.030),(0,0,0),bevel=.012,seg=4); B.box('bodyw',(.060,.030,.004),(0,-.024,.0150),bevel=.0015); B.tube('arm47',[(0,.045,.0),(0,.075,.004),(0,.125,.010)],[.006,.005,.005],10); R=type('R',(),{})(); R.root=root; R.st=[]
    for s in (-1,1):
        B.cyl('steel',.021,.004,(s*.042,.014,.0150),seg=36,bevel=.001); B.cyl('black',.017,.004,(s*.042,.014,.0160),seg=36); e=empty(name+f's{s}',root); e.location=(s*.042,.014,.012); N=Builder(); N.lathe('alu',[(.0028,0),(.0030,.020),(.0062,.024),(.0066,.031),(.0050,.033),(0,.0335)],seg=20); N.build(name+f'sm{s}',parent=e,smooth=50); R.st.append(e)
    B.build(name+'b',parent=root,smooth=40); return R
def setradio(R,pos,n,yaw=0.,thr=0.,fwd=0.,up=(0,0,1)):
    """n: which way its face looks. yaw, thr, fwd: sticks -1..1"""
    z=V(n).normalized(); y=(V(up)-z*V(up).dot(z)).normalized(); x=y.cross(z); R.root.location=pos; R.root.rotation_quaternion=Matrix((x,y,z)).transposed().to_quaternion(); R.st[0].rotation_euler=(-.45*thr,.55*yaw,0); R.st[1].rotation_euler=(-.45*fwd,0,0)
# ---------------------------------------------------------------- the court
def ring(name,r0,r1,m,z,n=96,a0=0,a1=360,at=(0,0)):
    a=np.linspace(a0*D,a1*D,n+1); v=[(at[0]+r*math.cos(q),at[1]+r*math.sin(q),z) for r in (r0,r1) for q in a]; k=n+1; return obj(name,mesh(name,v,[(i,k+i,k+i+1,i+1) for i in range(n)],m))
def fence(name,x0,y0,x1,y1,H=3.6,step=2.6):
    B=Builder(); d=V((x1-x0,y1-y0,0)); n=max(1,round(d.length/step)); a=math.degrees(math.atan2(d.y,d.x))
    for i in range(n+1): p=V((x0,y0,0))+d*i/n; B.cyl('post_',.032,H,(p.x,p.y,H/2),seg=12)
    for z in (.10,H/2,H-.04): B.cyl('post_',.022,d.length,((x0+x1)/2,(y0+y1)/2,z),'x' if abs(d.y)<1e-6 else 'y',10)
    B.build(name,smooth=60); w=Builder(); w.add('chain',[(x0,y0,.05),(x1,y1,.05),(x1,y1,H),(x0,y0,H)],[(0,1,2,3)]); return w.build(name+'w')
def hoop(at,s=1):
    """s: 1 faces -y"""
    B=Builder(); x,y=at
    with B.at((x,y,0),(0,0,0 if s>0 else 180)):
        B.cyl('post_',.075,3.35,(0,1.30,1.67),seg=20); B.tube('post_',[(0,1.30,3.2),(0,.9,3.45),(0,.10,3.42)],.05,12); B.tube('post_',[(0,1.30,2.5),(0,.10,3.15)],.03,10); B.box('bodyw',(1.80,.035,1.05),(0,0,3.42),bevel=.008)
        for a,b,c,d in ((1.78,.045,0,3.92),(1.78,.045,0,2.92),(.60,.045,0,3.55),(.60,.045,0,3.10)): B.box('rimm',(a,.004,b),(c,-.0195,d))
        for q in (-1,1): B.box('rimm',(.045,.004,1.04),(q*.87,-.0195,3.42)); B.box('rimm',(.045,.004,.45),(q*.28,-.0195,3.325))
        B.tube('rimm',[(.225*math.cos(a),-.38+.225*math.sin(a),3.05) for a in np.linspace(0,2*math.pi,25)],.010,8); B.box('rimm',(.14,.16,.02),(0,-.10,3.045),bevel=.004)
        for i in range(12):
            a=i*math.pi/6
            for g in (-1,1): B.tube('netm',[((.222-.085*u)*math.cos(a+g*u*.9),-.38+(.222-.085*u)*math.sin(a+g*u*.9),3.04-.42*u) for u in np.linspace(0,1,5)],.0045,5)
    return B.build('hoop',smooth=40)
def ball(name='ball',r=.12):
    B=Builder(); v,f=uvball(r,r,r,40,26); B.add('ballm',v,f); a=np.linspace(0,2*math.pi,41); k=r*1.0005
    B.tube('seam',[(k*math.cos(q),k*math.sin(q),0) for q in a],r*.013,6); B.tube('seam',[(k*math.cos(q),0,k*math.sin(q)) for q in a],r*.013,6)
    for s in (-1,1): B.tube('seam',[tuple(k*x for x in V((s*(.62+.20*math.cos(2*q)),.0+.78*math.cos(q),.78*math.sin(q))).normalized()) for q in a],r*.013,6)
    o=B.build(name,smooth=60); o.rotation_mode='QUATERNION'; return o
HY=12.4
def court(sun=(218,31),clouds='soft'):
    world.sky(sun,1.3,clouds=clouds); P=world.plane; P('street',-400,400,-400,400,mats.ground('street','asphalt',tint=(.8,.8,.8)),-.02); P('red',-9.4,9.4,-15.6,15.6,'courtr',0.); e=.0016; w=.025
    for s in (1,-1): ys=sorted((s*14,s*8.2)); P('key',-2.45,2.45,*ys,'courtb',.0008); ring('fr',0,1.8,'courtb',.0012,at=(0,s*8.2))
    ring('mid',0,1.8,'courtb',.0008); ring('midl',1.8-w,1.8+w,'courtl',e)
    for a in ((-7.5,7.5,-w,w),(-7.5,7.5,14-w,14+w),(-7.5,7.5,-14-w,-14+w),(-7.5-w,-7.5+w,-14,14),(7.5-w,7.5+w,-14,14)): P('l',*a,'courtl',e)
    for s in (1,-1):
        P('l',-2.45,2.45,s*8.2-w,s*8.2+w,'courtl',e+.0002)
        for q in (-1,1): P('l',q*2.45-w,q*2.45+w,*sorted((s*8.2,s*14)),'courtl',e+.0002); P('l',q*6.6-w,q*6.6+w,*sorted((s*11,s*14)),'courtl',e)
        ring('frl',1.8-w,1.8+w,'courtl',e+.0004,at=(0,s*8.2)); b=math.degrees(math.acos(6.6/6.75)); ring('three',6.75-w,6.75+w,'courtl',e,a0=180+b if s>0 else b,a1=360-b if s>0 else 180-b,at=(0,s*HY))
    hoop((0,12.8),1); hoop((0,-12.8),-1); fence('fn',-9.4,15.6,9.4,15.6); fence('fe',9.4,-15.6,9.4,15.6); fence('fw',-9.4,-15.6,-9.4,15.6); B=Builder()
    B.box('kerb',(19.4,.16,.12),(0,15.75,.04),bevel=.01); [B.box('kerb',(.16,31.6,.12),(s*9.55,0,.04),bevel=.01) for s in (-1,1)]; B.build('edge',smooth=30)
    x=-46
    for i,(l,fl,sd) in enumerate(((15,3,5),(12,4,8),(17,3,1),(13,5,6),(16,4,3),(12,3,10),(15,4,4))): o=places.building(f'n{i}',(27+[0,.6,0,.4,0,.5,0][i],-(x+l/2)),l,9,fl,1,sd); o.rotation_euler=(0,0,math.pi/2); x+=l+.05
    for i,(y,l,fl,sd) in enumerate(((-14,16,4,3),(3,17,3,5),(19,14,5,8))): places.building(f'e{i}',(22,y),l,9,fl,1,sd)
    for i,(x,l,fl,sd) in enumerate(((-38,16,3,2),(-21,17,4,7),(-5,15,3,4),(11,16,4,1),(28,17,3,6))): o=places.building(f's{i}',(33,x),l,9,fl,1,sd); o.rotation_euler=(0,0,-math.pi/2)
    r=np.random.default_rng(5); X=np.r_[np.arange(-22,23,5.2)]; world.trees('tr',np.c_[X+r.normal(0,.5,len(X)),np.full(len(X),20.5)+r.normal(0,.4,len(X)),np.zeros(len(X))],(6,8.5),3,3); Y=np.arange(-12,16,6.5); world.trees('ts',np.r_[np.c_[np.full(len(Y),14.5),Y,np.zeros(len(Y))],np.c_[np.full(4,-14.5),[9.,15,21,27],np.zeros(4)],np.c_[X,np.full(len(X),-22.),np.zeros(len(X))]],(6,8),3,9)
# ---------------------------------------------------------------- flights
FL={}
class Flight:
    """a piece of a flight log, x forward, y left, z up, starting over the centre of the circle. turn: where the nose points at the start (degrees)"""
    def __init__(s,f,a,b,turn=0.,at=(0,0)):
        if f not in FL: FL[f]=np.load(HERE+f'/data/{f}.npz')['P'].astype(float)
        P=FL[f]; P=P[(P[:,0]>=a-1)&(P[:,0]<=b+1)]; s.t=P[:,0]; q=P[:,4:8]*[1,1,-1,-1]; q=q/np.linalg.norm(q,axis=1)[:,None]; R=Quaternion((0,0,1),turn*D); k=np.array([R.w,0,0,R.z]); w,x,y,z=q.T; q=np.c_[k[0]*w-k[3]*z,k[0]*x-k[3]*y,k[0]*y+k[3]*x,k[0]*z+k[3]*w]
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0: q[i]*=-1
        s.q=q; p=np.c_[P[:,1],-P[:,2],-P[:,3]+.005]; i=np.searchsorted(s.t,a); p[:,:2]-=p[i,:2]; c,n=math.cos(turn*D),math.sin(turn*D); s.p=np.c_[p[:,0]*c-p[:,1]*n+at[0],p[:,0]*n+p[:,1]*c+at[1],p[:,2]]; s.rps=P[:,30:34]; r=s.rps*2*math.pi*.01; s.a=np.cumsum(r,0)*np.array(CW); s.a-=s.a[0]
    def __call__(s,t):
        i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); f=cl((t-s.t[i])/(s.t[i+1]-s.t[i])); m=lambda A:A[i]*(1-f)+A[i+1]*f; q=m(s.q); return V(m(s.p)),Quaternion(q/np.linalg.norm(q)),m(s.rps)
def spun(t,k=1.): return [c*60*math.pi*t*k+.4 for c in CW]          # half a turn while the shutter is open: every frame shows the same disc
