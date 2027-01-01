"""Things for the grabbed drone short: drone number 2319, a small boxing ring in a dark hall, a crowd of bears, the ropes, and the flight log."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, craft
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh, scatter
from r21.mats import mat, new
import bk
from bk import Bear, uvball
HERE=os.path.dirname(os.path.abspath(__file__)); D=math.pi/180; FOOT=.045; L=.107; ANG=[-45,135,45,-135]; CW=[1,1,-1,-1]
MOT=[V((L*math.cos(a*D),L*math.sin(a*D),0)) for a in ANG]; PZ=.0160          # motors (front right, back left, front left, back right), and how high the propeller sits
# ---------------------------------------------------------------- materials
@mat
def bodyw(): return mats.paint('bodyw',(.74,.73,.70),.26,coat=.7,wear=.10,dust=.05,scuff=.25,under=(.10,.10,.10),under_metal=0,size=.25,edge=0)
@mat
def digit(): return mats.flat('digit',(.012,.012,.014),.4)
@mat
def canvas():
    """the floor of the ring: painted cloth, scuffed by shoes, a big faded blue ring in the middle"""
    m,t=new('canvas'); p=t('NewGeometry').outputs['Position']; g=t.img('scratch_c.png',t.scale(p,1/1.9),True).outputs[0]; mc=t('SeparateColor',Color=t.img('macro_c.png',t.scale(p,1/5.)).outputs[0]).outputs; w=t('Noise',Vector=t.scale(p,(900,900,1)),Scale=1.,Detail=1.).outputs[0]
    q=t('VectorMath',{'operation':'SUBTRACT'}); t.set(q.inputs[0],p); q.inputs[1].default_value=(CX,0,0); r=t('VectorMath',{'operation':'LENGTH'},i0=q.outputs[0]).outputs[1]; ed=lambda a,b:t.m('MULTIPLY',t.ramp(r,a-.004,a+.004),t.ramp(r,b+.004,b-.004))
    c=t.mix((.25,.28,.33,1),(.185,.21,.26,1),t.ramp(mc[0],.35,.7)); k=t.m('MAXIMUM',ed(1.12,1.40),ed(1.46,1.50)); c=t.mix(c,(.030,.085,.24,1),t.m('MULTIPLY',k,t.lerp(.95,.55,g))); c=t.mix(c,(.10,.10,.11,1),t.m('MULTIPLY',t.ramp(g,.45,.85),.40)); c=t.mix(c,(.17,.13,.11,1),t.m('MULTIPLY',t.ramp(mc[1],.60,.80),.35))
    t.out(t.bsdf(Base_Color=c,Roughness=.82,Specular_IOR_Level=.25,Normal=t('Bump',Strength=.25,Distance=.0006,Height=w))); return m
@mat
def apron(): return mats.flat('apron',(.012,.020,.075),.8)
@mat
def ropew(): return mats.flat('ropew',(.80,.78,.74),.45,Coat_Weight=.2)
@mat
def roper(): return mats.flat('roper',(.58,.015,.012),.45,Coat_Weight=.2)
@mat
def ropeb(): return mats.flat('ropeb',(.012,.055,.42),.45,Coat_Weight=.2)
@mat
def hallf(): return mats.flat('hallf',(.012,.012,.014),.55)
@mat
def crowdm(): return mats.flat('crowdm',(.20,.115,.07),.95)
@mat
def crowd2(): return mats.flat('crowd2',(.12,.12,.165),.95)
@mat
def phone(): return mats.tint('phone',(.75,.86,1.),14)
@mat
def bulb(): return mats.tint('bulb',(1,.96,.88),26)
@mat
def bulbc(): return mats.tint('bulbc',(.25,.45,1.),16)
@mat
def steelg2(): return mats.paint('steelg2',(.05,.05,.055),.5,wear=.3,dust=.2,scuff=.4,edge=0,size=.6)
def discm(name,color,al):
    """what the eye makes of a fast propeller: a thin sheet of its colour, stronger towards the tips"""
    m,t=new(name); p=t('TexCoord').outputs['Object']; r=t.m('DIVIDE',t('VectorMath',{'operation':'LENGTH'},i0=p).outputs[1],.0595); a=t.m('MULTIPLY',t.ramp(r,.15,.9,.45,1.),al); a=t.m('MULTIPLY',a,t.ramp(r,1.,.965)); t.out(t('MixShader',i0=a,i1=t('BsdfTransparent'),i2=t.bsdf(Base_Color=color,Roughness=.5))); return m
@mat
def discg(): return discm('discg',(.03,.42,.95),.50)
@mat
def propb(): return mats.paint('propb',(.012,.26,.78),.30,wear=.05,dust=.0,scuff=.25,size=.2,edge=0,coat=.4)
@mat
def armw(): return mats.paint('armw',(.42,.43,.45),.35,wear=.12,dust=.04,scuff=.3,under=(.1,.1,.1),under_metal=0,size=.2,edge=0,coat=.3)
# ---------------------------------------------------------------- drone
SEG={'2':'abged','3':'abgcd','1':'bc','9':'abcdfg'}
def digits(B,m,txt,h,at,r,th=.0009):
    """calculator digits"""
    w=h*.52; e=h*.135; H=h/2; pit=w+h*.26; x0=-(len(txt)-1)*pit/2
    with B.at(at,r):
        for i,c in enumerate(txt):
            x=x0+i*pit
            for s in SEG[c]:
                (cx,cy,ho)={'a':(0,H-e/2,1),'d':(0,-H+e/2,1),'g':(0,0,1),'b':(w/2-e/2,H/2,0),'c':(w/2-e/2,-H/2,0),'f':(-w/2+e/2,H/2,0),'e':(-w/2+e/2,-H/2,0)}[s]; l=(w if ho else H)-e*.45
                o=[(-l/2,0),(-l/2+e/2,e/2),(l/2-e/2,e/2),(l/2,0),(l/2-e/2,-e/2),(-l/2+e/2,-e/2)]; o=o if ho else [(-b,a) for a,b in o]; B.plate(m,[(x+cx+a,cy+b) for a,b in o],th)
def ring(name,r0,r1,m,z,n=96,at=(0,0)):
    a=np.linspace(0,2*math.pi,n+1); v=[(at[0]+r*math.cos(q),at[1]+r*math.sin(q),z) for r in (r0,r1) for q in a]; k=n+1; return obj(name,mesh(name,v,[(i,k+i,k+i+1,i+1) for i in range(n)],m))
def drone(name='dr',num='2319'):
    root=empty(name); C=craft.Craft(root); C.disc=[]; B=Builder(); se=lambda w,h,z,x,p=.62:[(x,w*math.copysign(abs(math.cos(a))**p,math.cos(a)),z+h*math.copysign(abs(math.sin(a))**p,math.sin(a))) for a in np.linspace(0,2*math.pi,44,endpoint=False)]
    S=[(-.078,.010,.007,-.003),(-.077,.017,.011,-.003),(-.070,.0235,.0155,-.0025),(-.055,.028,.0185,-.0025),(-.02,.0305,.0200,-.0025),(.02,.0305,.0200,-.0025),(.050,.0275,.0180,-.003),(.066,.022,.0145,-.004),(.074,.016,.010,-.005),(.0755,.009,.005,-.005)]; X=[q[0] for q in S]
    B.loft('bodyw',[se(*[float(np.interp(x,X,[q[i] for q in S])) for i in (1,2,3)],x) for x in np.r_[X[0],X[1],np.linspace(X[2],X[-3],20),X[-2],X[-1]]])
    for s in (1,-1): B.box('bodyw',(.044,.004,.0185),(-.0,s*.0300,-.0040),bevel=.0018,seg=3); digits(B,'digit',num,.0126,(-.0,s*.0319,-.0040),(90,0,180) if s>0 else (90,0,0),.0006)
    digits(B,'digit',num,.0150,(-.0,0,.0257),(0,0,-90)); B.cyl('arm47',.0315,.008,(0,0,.0205),seg=60,bevel=.0015); B.cyl('bodyw',.0325,.003,(0,0,.0240),seg=60,bevel=.001)
    with B.at((.0765,0,-.006)): B.box('arm47',(.012,.022,.016),(-.002,0,0),bevel=.004); B.cyl('arm47',.0072,.007,(.006,0,0),'x',28,.001); B.cyl('lens',.0058,.0012,(.0098,0,0),'x',28,.0005); B.cyl('alu',.0063,.0008,(.0096,0,0),'x',28,.0002)
    for i,(a,d) in enumerate(zip(ANG,CW)):
        with B.at(r=(0,0,a)):
            B.loft('armw',[[(x,w*math.cos(q),z+h*math.sin(q)) for q in np.linspace(0,2*math.pi,16,endpoint=False)] for x,w,h,z in ((.018,.0105,.0070,.000),(.045,.0085,.0060,.001),(.080,.0066,.0050,.000),(.100,.0070,.0050,-.0005),(L,.0070,.0045,-.0005))]); B.cyl('arm47',.0112,.012,(L,0,-.0005),seg=36,bevel=.002); B.lathe('bodyw',[(.0114,-.0035),(.0117,-.003),(.0117,.000),(.0114,.0005)],at=(L,0,0),seg=36); B.tube('armw',[(L,0,-.004),(L-.003,0,-.022),(L-.008,0,-.040)],[.0052,.0042,.0036],10); B.lathe('rubber',[(0,-FOOT),(.0040,-FOOT),(.0050,-FOOT+.002),(.0046,-FOOT+.008),(0,-FOOT+.009)],at=(L-.008,0,0),seg=16); B.box('ledg' if abs(a)>90 else 'ledr',(.003,.006,.002),(L+.0112,0,.001),bevel=.0006)
    B.build(name+'_body',parent=root,smooth=40)
    for i,d in enumerate(CW):
        B=Builder()
        with B.at((0,0,PZ)): craft.prop(B,.0595,'propb',d,2,'bodyw',pitch=.62)
        B.lathe('alu',[(.0088,.0055),(.0092,.0060),(.0092,.0125),(.0080,.0140),(0,.0142)],seg=36); B.cyl('steel',.0022,.006,(0,0,.0185),seg=12,bevel=.0004); o=B.build(f'{name}_m{i+1}',parent=root,smooth=40)
        o.location=MOT[i]; C.spin.append(o); q=ring(f'{name}_d{i+1}',.006,.0605,'discg',PZ+.0015,72); q.parent=root; q.location=MOT[i]; C.disc.append(q)
    return C
def spun(t,k=1.): return [c*60*math.pi*t*k+.4 for c in CW]          # half a turn while the shutter is open: every frame shows the same disc
# ---------------------------------------------------------------- the ring. Its middle is at x=CX so that the drone has 2 m in front of its nose
CX=.50; HW=2.45; PW=HW+.16; ROPES=((.24,'ropeb'),(.47,'ropew'),(.70,'roper'))
def corner(sx,sy,m):
    B=Builder(); x,y=CX+sx*PW,sy*PW; B.cyl('steelg2',.035,1.02,(x,y,.51),seg=24,bevel=.005); B.lathe('steelg2',[(0,1.02),(.045,1.02),(.05,1.05),(.03,1.08),(0,1.085)],at=(x,y,0),seg=24)
    a=math.degrees(math.atan2(-sy,-sx))
    with B.at((x-sx*.075,y-sy*.075,.47),(0,0,a)): B.box(m,(.085,.17,.74),bevel=.035,seg=5)
    return B.build(f'corner{sx}{sy}',smooth=50)
def sock():
    """a child's white sock on the top rope"""
    r=empty('sock'); f=lambda x,z:(x,0,z); P=[(f(0,-.012),(.0165,.010,.030),None),(f(0,-.055),(.0160,.0095,.030),None),(f(.003,-.092),(.0165,.0105,.018),None),(f(.022,-.104),(.026,.0100,.0145),None),(f(.044,-.107),(.016,.0100,.0130),None)]
    bk.egg('sockw',r,P,'furw',41,dens=500000,L=.0050); B=Builder(); B.lathe('roper',[(.0172,.004),(.0178,.007),(.0172,.010)],seg=30); B.build('sockb',parent=r,smooth=60); r.scale=(1,.85,1); return r
def lamp(name,at,to,e,color,sx,sy=None):
    l=bpy.data.lights.new(name,'AREA'); l.energy=e; l.color=color; l.size=sx; l.shape='RECTANGLE'; l.size_y=sy or sx; o=obj(name,l); o.location=at; o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler(); return o
def hall():
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes.clear(); t=mats.T(w.node_tree); t.set(t('OutputWorld').inputs[0],t('Background',Color=(.030,.036,.055,1),Strength=.35)); w['amb']=(.03,.034,.045)
    P=world.plane; e=PW+.18; P('canvas',CX-e,CX+e,-e,e,'canvas',0.); P('floor',-30,30,-30,30,'hallf',-.95); B=Builder()
    for q in range(4):
        with B.at((CX,0,0),(0,0,90*q)): B.box('apron',(.04,2*e+.04,.95),(e+.01,0,-.485)); B.tube('ropew',[(e+.012,-e,-.004),(e+.012,e,-.004)],.014,8)
    B.build('apron',smooth=40)
    for sx,sy,m in ((-1,1,'ropew'),(1,1,'ropeb'),(-1,-1,'roper'),(1,-1,'ropew')): corner(sx,sy,m)
    B=Builder()
    for z,m in ROPES:
        for q in range(4):
            with B.at((CX,0,0),(0,0,90*q)): B.tube(m,[(HW,-PW+.06,z),(HW-.012,-PW*.5,z-.008),(HW-.016,0,z-.012),(HW-.012,PW*.5,z-.008),(HW,PW-.06,z)],.0155,14); [B.cyl('steelg2',.006,.12,(HW+.04,y,z),r=(0,60,0),seg=8) for y in (-PW+.05,PW-.05)]; [B.box('ropew',(.036,.030,.05),(HW-.0125,y,z-.008),bevel=.006) for y in (-.85,.85)]
        
    B.build('ropes',smooth=60); so=sock(); so.location=(.42,HW-.016,.705)
    # the crowd: toy bears in the dark, some with their phones up
    r=np.random.default_rng(7); pr=[]
    for i,m in enumerate(('crowdm','crowd2')):
        B=Builder()
        for c,h in (((0,0,.17),(.12,.14,.18)),((.01,0,.42),(.125,.135,.12)),((0,.10,.52),(.025,.05,.05)),((0,-.10,.52),(.025,.05,.05)),((.10,0,.395),(.055,.065,.05))): v,f=uvball(*h,14,9); B.add(m,v,f,at=c)
        pr.append(B.build(f'cr{i}',smooth=180))
    pos=[];yaw=[];ph=Builder()
    for k in range(13):
        R=4.1+.62*k; n=int(2*math.pi*R/.42); z=-.86+.235*k
        for i in range(n):
            a=2*math.pi*(i+.5*(k%2)+r.normal(0,.12))/n; p=(CX+R*math.cos(a),R*math.sin(a),z+r.normal(0,.03)); pos.append(p); yaw.append(a+math.pi+r.normal(0,.2))
            if r.random()<.09: q=V((CX+(R-.18)*math.cos(a+.03),(R-.18)*math.sin(a+.03),z+.60+r.normal(0,.04))); 
            else: continue
            with ph.at(q,(0,0,a/D)): ph.box('phone',(.006,.045,.085),(0,0,0),(0,0,0),bevel=.002)
    scatter('crowd',pr,pos,yaw,r.uniform(.85,1.15,len(pos))); ph.build('phones')
    # lights over the ring: four white softboxes, a cold and a warm one from behind, and the far rows of the hall
    B=Builder(); H=3.3
    for sx in (-1,1):
        for sy in (-1,1): x,y=CX+sx*.95,sy*.95; lamp(f'k{sx}{sy}',(x,y,H-.05),(CX+sx*.4,sy*.4,0),34,(1,.965,.90),.75); B.box('bulb',(.75,.75,.02),(x,y,H)); B.box('steelg2',(.85,.85,.10),(x,y,H+.07))
    for a in (-1,1): B.tube('steelg2',[(CX-3.4,a*.95,H+.22),(CX+3.4,a*.95,H+.22)],.03,8); B.tube('steelg2',[(CX+a*.95,-3.4,H+.22),(CX+a*.95,3.4,H+.22)],.03,8)
    lamp('cold',(CX-3.6,4.2,2.6),(CX-.3,0,.4),150,(.30,.50,1.),.7); lamp('warm',(CX+4.0,3.6,2.6),(CX,0,.4),110,(1.,.50,.28),.7); lamp('front',(CX-.6,-4.4,2.3),(CX-.3,0,.4),46,(1.,.95,.90),1.6)
    for i in range(16): a=2*math.pi*(i+.5)/16; x,y=CX+10.6*math.cos(a),10.6*math.sin(a); B.cyl('bulbc' if i%2 else 'bulb',.13,.05,(x,y,3.3+.5*(i%3)),r=(0,90,a/D),seg=20)
    for k in range(26): a=math.pi*(k+.5)/13; x,y=CX+12.5*math.cos(a),12.5*math.sin(a); B.box('bulb',(.10,.34,.10),(x,y,4.4+.35*(k%2)),(0,0,a/D)); B.box('bulbc',(.08,.20,.20),(x*1.02,y*1.02,2.75),(0,0,a/D))
    B.build('rig',smooth=40)
# ---------------------------------------------------------------- the flight
FL={}
class Flight:
    """the flight log, x forward, y left, z up. The spot it is held at becomes at"""
    def __init__(s,f,ref,at):
        P=np.load(HERE+f'/data/{f}.npz')['P'].astype(float); s.t=P[:,0]; q=P[:,4:8]*[1,1,-1,-1]; q/=np.linalg.norm(q,axis=1)[:,None]
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0: q[i]*=-1
        s.q=q; p=np.c_[P[:,1],-P[:,2],-P[:,3]]; p-=p[np.searchsorted(s.t,ref)]; s.p=p+np.array(at); s.rps=P[:,30:34]; s.g=P[:,34:38]/9.81*1000; s.m=np.linalg.norm(P[:,43:46],axis=1)*1000
    def __call__(s,t):
        i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); f=cl((t-s.t[i])/(s.t[i+1]-s.t[i])); m=lambda A:A[i]*(1-f)+A[i+1]*f; q=m(s.q); return V(m(s.p)),Quaternion(q/np.linalg.norm(q))
    def of(s,A,t,w=.0): 
        """a value of the log, averaged over w seconds each way"""
        q=(s.t>=t-w)&(s.t<=t+w); return A[q].mean(0) if q.sum() else A[np.searchsorted(s.t,t)]
