"""Things for the drone above a drone short: an autumn park, drone 404 and the ones that fly over it, a farm drone, the bear and its rake, the leaves."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, fx, craft, places
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh, scatter
from r21.mats import mat, new
import gk
from gk import Bear, LEAF, FONT
HERE=os.path.dirname(os.path.abspath(__file__)); D=math.pi/180; CW=[1,1,-1,-1]
# ---------------------------------------------------------------- materials
def autumn(name,cs,trans=.45):
    """fallen leaves in several colours, every leaf its own, with a paler middle vein"""
    m,t=new(name); r=t('Attribute',{'attribute_name':'rnd'}).outputs[2]; c=t.rgb(cs[0])
    for i,q in enumerate(cs[1:]): c=t.mix(c,(*q,1),t.m('GREATER_THAN',r,(i+1)/len(cs)))
    l=t('SeparateXYZ',Vector=t('Attribute',{'attribute_name':'loc'}).outputs[1]).outputs; n=t('Noise',Vector=t('Attribute',{'attribute_name':'loc'}).outputs[1],Scale=70.,Detail=3.).outputs[0]; c=t.mix(c,(.16,.07,.022,1),t.ramp(n,.50,.72,0,.75)); c=t.mix(c,(.62,.40,.12,1),t.m('MULTIPLY',t.m('LESS_THAN',t.m('ABSOLUTE',l[1]),.0011),.6))
    t.out(t('MixShader',i0=.06,i1=t('MixShader',i0=trans,i1=t('BsdfDiffuse',Color=c),i2=t('BsdfTranslucent',Color=c)),i2=t('BsdfGlossy',Color=(.8,.8,.8,1),Roughness=.45))); return m
COL=((.62,.19,.018),(.70,.33,.030),(.47,.085,.018),(.76,.47,.055),(.36,.15,.035),(.66,.24,.02),(.55,.12,.02))
@mat
def fallen(): return autumn('fallen',COL)
@mat
def treeo(): return world.leafm('treeo',(.62,.20,.020),(.76,.38,.035),.5,.5)
@mat
def treey(): return world.leafm('treey',(.70,.42,.04),(.60,.28,.03),.5,.5)
@mat
def treer(): return world.leafm('treer',(.44,.085,.018),(.58,.17,.022),.5,.5)
@mat
def trunk(): return mats.flat('trunk',(.075,.052,.040),.95)
def discm(name,color,al,R):
    m,t=new(name); p=t('TexCoord').outputs['Object']; r=t.m('DIVIDE',t('VectorMath',{'operation':'LENGTH'},i0=p).outputs[1],R); a=t.m('MULTIPLY',t.ramp(r,.15,.9,.45,1.),al); a=t.m('MULTIPLY',a,t.ramp(r,1.,.965)); t.out(t('MixShader',i0=a,i1=t('BsdfTransparent'),i2=t.bsdf(Base_Color=color,Roughness=.5))); return m
@mat
def disc0(): return discm('disc0',(.05,.051,.055),.24,.0595)
@mat
def disc1(): return discm('disc1',(.05,.051,.055),.22,.127)
@mat
def disc2(): return discm('disc2',(.05,.051,.055),.22,.2665)
@mat
def disc3(): return discm('disc3',(.045,.046,.050),.20,.685)
@mat
def shg(): return mats.paint('shg',(.035,.30,.115),.26,coat=.6,wear=.10,dust=.06,scuff=.3,under=(.10,.10,.10),under_metal=0,size=.5,edge=0)
@mat
def shy(): return mats.paint('shy',(.86,.46,.008),.26,coat=.6,wear=.10,dust=.06,scuff=.3,under=(.10,.10,.10),under_metal=0,size=.5,edge=0)
@mat
def farmw(): return mats.paint('farmw',(.62,.62,.60),.35,coat=.3,wear=.12,dust=.12,scuff=.4,size=.8,edge=0)
@mat
def farmg(): return mats.paint('farmg',(.040,.043,.048),.42,wear=.15,dust=.10,scuff=.4,under=(.12,.12,.12),under_metal=0,size=.8,edge=0)
@mat
def farmr(): return mats.paint('farmr',(.62,.035,.015),.30,coat=.5,wear=.1,dust=.08,scuff=.35,under=(.1,.1,.1),under_metal=0,size=.8,edge=0)
@mat
def tankm():
    m,t=new('tankm'); p=t.bsdf(Base_Color=(.74,.76,.72,1),Roughness=.35); p.inputs['Subsurface Weight'].default_value=.4; p.inputs['Subsurface Radius'].default_value=(.1,.1,.1); p.inputs['Subsurface Scale'].default_value=.1; t.out(p); return m
@mat
def tine(): return mats.paint('tine',(.10,.30,.12),.4,wear=.3,dust=.1,scuff=.4,edge=0,size=.4)
# ---------------------------------------------------------------- drones
def ring(name,r0,r1,m,z,n=96):
    a=np.linspace(0,2*math.pi,n+1); v=[(r*math.cos(q),r*math.sin(q),z) for r in (r0,r1) for q in a]; k=n+1; return obj(name,mesh(name,v,[(i,k+i,k+i+1,i+1) for i in range(n)],m))
def discs(C,name,m,R,z):
    C.disc=[]
    for i,o in enumerate(C.spin): q=ring(f'{name}_d{i+1}',.08*R,1.012*R,m,z); q.parent=C.root; q.location=(o.location.x,o.location.y,0) ; C.disc.append(q)
    return C
def small(name,num,paint): return discs(gk.drone(name,num,False,paint=paint),name,'disc0',.0595,.0175)
def mid(name,arm,R,color,num,m):
    C=craft.quad(name,arm,R,'orange',battery=False,gps=True,cam=True); craft.shell(C,color,'white',num); k=arm/.25; return discs(C,name,m,R,.0265*k)
def farm(name='farm',num='500'):
    """92 kg spraying drone, 2.2 m between motors, eight 1.37 m propellers in four pairs, feet .46 m under the centre"""
    root=empty(name); C=craft.Craft(root); B=Builder(); L=1.1
    se=lambda x,w,h,z,p=.55:[(x,w*math.copysign(abs(math.cos(a))**p,math.cos(a)),z+h*math.copysign(abs(math.sin(a))**p,math.sin(a))) for a in np.linspace(0,2*math.pi,40,endpoint=False)]
    B.loft('farmg',[se(*q) for q in ((-.44,.10,.05,.02),(-.42,.16,.08,.02),(-.30,.20,.10,.02),(.10,.20,.10,.02),(.34,.18,.09,.015),(.46,.12,.06,.005),(.48,.07,.035,0))]); B.loft('farmr',[se(*q) for q in ((.13,.202,.102,.02),(.20,.196,.099,.018),(.27,.188,.094,.016))]); B.box('farmw',(.34,.26,.12),(-.18,0,.16),bevel=.025,seg=3); B.box('farmr',(.10,.262,.03),(-.18,0,.17),bevel=.004); B.tube('farmg',[(-.28,0,.21),(-.24,0,.27),(-.12,0,.27),(-.08,0,.21)],.014,8)
    for s in (1,-1): B.text('farmw',num,.13,(-.12,s*.2015,.005),(90,0,180 if s>0 else 0),h=.002,font=FONT)
    B.cyl('farmw',.07,.05,(.38,0,.10),seg=30,bevel=.012); B.cyl('lens',.030,.02,(.485,0,-.01),'x',24,.004); B.cyl('farmg',.055,.10,(.34,0,-.13),seg=30,bevel=.02); B.cyl('farmg',.055,.10,(-.36,0,-.13),seg=30,bevel=.02)
    # tank under the middle
    B.loft('tankm',[[(x*.31,y*.24,z) for x,y in [(math.copysign(abs(math.cos(a))**.6,math.cos(a))*k,math.copysign(abs(math.sin(a))**.6,math.sin(a))*k) for a in np.linspace(0,2*math.pi,40,endpoint=False)]] for z,k in ((-.40,.70),(-.385,.86),(-.33,.97),(-.12,1.),(-.08,.93))]); B.cyl('farmr',.085,.03,(.0,0,-.41),seg=30,bevel=.008)
    for a,dw in zip((-45,135,45,-135),CW):
        with B.at(r=(0,0,a)):
            B.cyl('carbon',.034,L-.12,(.16+(L-.12)/2-.04,0,.02),'x',24); B.cyl('farmr',.044,.10,(.30,0,.02),'x',24,.006); B.cyl('farmg',.040,.06,(L-.13,0,.02),'x',24,.006); B.cyl('farmg',.066,.14,(L,0,.02),seg=36,bevel=.012); B.cyl('alu',.060,.040,(L,0,.115),seg=36,bevel=.008); B.cyl('alu',.060,.040,(L,0,-.075),seg=36,bevel=.008); B.box('ledg' if abs(a)>90 else 'ledr',(.012,.05,.018),(L+.066,0,.02),bevel=.004)
            if abs(a)>90: B.cyl('farmg',.022,.26,(L-.02,0,-.23),seg=16); B.cyl('farmw',.040,.05,(L-.02,0,-.37),seg=24,bevel=.008); B.lathe('steel',[(0,-.41),(.055,-.405),(.058,-.40),(.02,-.392)],at=(L-.02,0,0),seg=30); B.tube('black',[(.30,.03,-.10),(.6,.04,-.05),(L-.10,.03,-.08),(L-.03,.02,-.20)],.010,8)
    for s in (1,-1):
        B.tube('farmg',[(-.52,s*.52,-.447),(-.46,s*.52,-.45),(.46,s*.52,-.45),(.52,s*.52,-.44)],.018,10)
        for x in (-.28,.28): B.tube('farmg',[(x,s*.12,-.02),(x*1.1,s*.36,-.20),(x*1.1,s*.52,-.45)],[.022,.020,.018],10)
    B.build(name+'_body',parent=root,smooth=40); k=0
    for z,f in ((.145,1),(-.105,-1)):
        for i,(a,d) in enumerate(zip((-45,135,45,-135),CW)):
            B=Builder(); B.cyl('farmr' if f>0 else 'farmg',.050,.026,(0,0,0),seg=30,bevel=.006); craft.prop(B,.685,'prop_m',d*f,2,'farmr',pitch=.40); k+=1; o=B.build(f'{name}_m{k}',parent=root,smooth=40); o.location=(L*math.cos(a*D),L*math.sin(a*D),z); C.spin.append(o)
    C.cw=CW+[-c for c in CW]; C.disc=[]
    for i,o in enumerate(C.spin): q=ring(f'{name}_d{i+1}',.06,.692,'disc3',o.location.z+.004); q.parent=root; q.location=(o.location.x,o.location.y,0); C.disc.append(q)
    return C
def spun(t,n=4,k=1.): return [c*60*math.pi*t*k+.4+.7*i for i,c in enumerate((CW+[-c for c in CW])[:n])]
def turning(t,n=8,rev=6.6): return [c*2*math.pi*rev*t+.4+.7*i for i,c in enumerate((CW+[-c for c in CW])[:n])]          # the farm drone's big propellers are slow enough to see
# ---------------------------------------------------------------- rake
def rake(name='rake',k=1.):
    """a leaf rake. Its handle runs along +z, the fan of tines is at the bottom, spreading along x"""
    root=empty(name); root.rotation_mode='QUATERNION'; B=Builder(); B.cyl('wood67',.0095*k,.70*k,(0,0,.47*k),seg=16,bevel=.003); B.cyl('steel',.013*k,.07*k,(0,0,.13*k),seg=16)
    for i in range(13): a=(i-6)/6; B.tube('tine',[(.012*a*k,0,.10*k),(.10*a*k,.004*k,.045*k),(.175*a*k,.0,.008*k),(.186*a*k,-.022*k,-.012*k)],.0030*k,6)
    B.tube('tine',[(-.108*k,.004*k,.040*k),(0,.004*k,.052*k),(.108*k,.004*k,.040*k)],.0035*k,6); B.build(name+'b',parent=root,smooth=40); return root
def setrake(R,foot,top,side=(1,0,0)):
    z=(V(top)-V(foot)).normalized(); x=(V(side)-z*V(side).dot(z)).normalized(); y=z.cross(x); R.location=foot; R.rotation_quaternion=Matrix((x,y,z)).transposed().to_quaternion()
# ---------------------------------------------------------------- leaves that move
T_=[(0,i,i%11+1) for i in range(1,12)]
def qmul(a,b): w,x,y,z=a.T; W,X,Y,Z=b.T; return np.c_[w*W-x*X-y*Y-z*Z,w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W]
_L={}
class Fall:
    """the leaves out of leafsim.py"""
    def __init__(s,n=9000): s.n=n; r=np.random.default_rng(7); v=[(x-.35,y,z) for x,y,z in LEAF]; s.sc=r.uniform(.030,.050,n); s.b=fx.Bits('falls',[(v,T_,[0]*11)],[0]*n,s.sc,('fallen',)); a=r.random(n)*6.283; t=r.normal(0,.26,(n,2)); q=np.c_[np.cos(a/2),t[:,0]/2,t[:,1]/2,np.sin(a/2)]; s.q0=q/np.linalg.norm(q,axis=1)[:,None]; b=r.random(n)*6.283; s.ax=np.c_[np.cos(b),np.sin(b),r.normal(0,.35,n)]; s.ax/=np.linalg.norm(s.ax,axis=1)[:,None]; s.last=None
    def at(s,tag,t,rate=1.,eye=None,near=.35,pile=True,clear=None):
        """eye: leaves closer to the camera than near metres are left out"""
        if not NOW.main: return
        if tag not in _L: _L.clear(); d=np.load(f'{HERE}/data/leaves_{tag}.npz'); _L[tag]={k:d[k] for k in ('t','P','V','kind','ph')}
        d=_L[tag]; T=d['t']; i=int(min(max(np.searchsorted(T,t)-1,0),len(T)-2)); f=cl((t-T[i])/(T[i+1]-T[i])); P0,P1=d['P'][i],d['P'][i+1]; jump=np.abs(P1-P0).max(1)>.6; P=np.where(jump[:,None],P1,P0*(1-f)+P1*f); U=d['V'][i]*(1-f)+d['V'][i+1]*f; h=(d['ph'][i]*(1-f)+d['ph'][i+1]*f); w=(d['ph'][i+1]-d['ph'][i])/(T[i+1]-T[i]); n=len(P); on=np.ones(n)
        if eye is not None: on[np.linalg.norm(P-np.array(eye),axis=1)<near]=0
        if not pile: on[d['kind']==0]=0
        if clear is not None and eye is not None:          # none in front of the drone the film is about: leaves on that line are drawn smaller
            e=np.array(eye); c=np.array(clear)-e; L=np.linalg.norm(c); c/=L; r=P-e; z=r@c; h=np.linalg.norm(r-np.outer(z,c),axis=1)/np.maximum(z/L,.05); on*=np.where((z>0)&(z<L-.12),np.clip((h-.13)/.16,0,1),1)
        A=s.ax[:n]; q=qmul(np.c_[np.cos(h/2),A*np.sin(h/2)[:,None]],s.q0[:n]); o=np.zeros(s.n); o[:n]=on; g=lambda X,k:np.r_[X,np.zeros((s.n-n,k))] if n<s.n else X; Q=g(q,4); Q[n:,0]=1; s.b.set(g(P,3),Q,g(U*rate,3),g(A*(w*rate)[:,None],3),o)
class Lens:
    """a few leaves right at the lens: they cover it at the end and fly off on the first frames"""
    def __init__(s,n=46): r=np.random.default_rng(12); s.n=n; s.r=r.random((n,8)); v=[(x-.35,y,z) for x,y,z in LEAF]; s.b=fx.Bits('lensl',[(v,T_,[0]*11)],[0]*n,r.uniform(.044,.062,n),('fallen',))
    def at(s,e,a,u,fov):
        """u: 0 none yet, 1 all over the picture, 2 gone again"""
        if not NOW.main: return
        if u<=0 or u>=2: s.b.set(np.zeros((s.n,3)),on=np.zeros(s.n)); return
        e,a=V(e),V(a); d=(a-e).normalized(); x=d.cross(V((0,0,1))).normalized(); y=x.cross(d); r=s.r; k=np.arange(s.n); gx=((k%6)+.5+.7*(r[:,0]-.5))/6-.5; gy=((k//6)+.5+.7*(r[:,1]-.5))/8-.5; z=.20+.10*r[:,2]; H=2*z*math.tan(fov*D/2); late=.55*r[:,3]; p=np.clip((u-late)/(1-.55),0,None) if u<=1 else 1+np.clip((u-1-late)/(1-.55),0,None); sg=np.where(r[:,4]<.5,-1,1); off=(p-1); X=gx*H*.62+off*H*1.1*(.5+r[:,5])*sg*np.sign(1.2-p+1e-6)*np.where(p<1,1,-1); Y=gy*H*1.08+off*H*(1.0+r[:,6])+0*z; P=np.array(e)+np.outer(X,x)+np.outer(Y,y)+np.outer(z,d)
        t=p*2.4+r[:,7]*6.28; ax=np.c_[r[:,1]-.5,r[:,2]-.5,r[:,3]-.5]+1e-3; ax/=np.linalg.norm(ax,axis=1)[:,None]; B=Matrix((x,y,-d)).transposed().to_quaternion(); qb=np.tile(np.array([B.w,B.x,B.y,B.z]),(s.n,1)); w=.5*(p-1)*2.; Q=qmul(qb,qmul(np.c_[np.cos(w/2),ax*np.sin(w/2)[:,None]],np.c_[np.cos(t/2),0*t,0*t,np.sin(t/2)])); vel=(np.outer(H*1.1*(.5+r[:,5])*sg*np.where(p<1,1,-1),x)+np.outer(H*(1+r[:,6]),y))*2.2/.45*(.0 if False else .25); s.b.set(P,Q,vel,None,np.ones(s.n))
# ---------------------------------------------------------------- the park
@mat
def gravel(): return mats.ground('gravel','asphalt',tint=(1.0,.90,.76),macro=1.)
def carpet(name,pos,n=230,size=.7,seed=0,kinds=3,leaf=(.030,.050)):
    """patches of fallen leaves copied over the lawn"""
    P=[]
    for k in range(kinds):
        r=np.random.default_rng(seed*7+k); v=np.array([(x-.35,y,z) for x,y,z in LEAF]); m=len(v); a=r.random(n)*6.283; t=r.normal(0,.22,(n,2)); s=r.uniform(*leaf,n); c,q=np.cos(a),np.sin(a); X=v[None]*s[:,None,None]; Y=np.stack([X[...,0]*c[:,None]-X[...,1]*q[:,None],X[...,0]*q[:,None]+X[...,1]*c[:,None],X[...,2]+X[...,0]*t[:,:1]+X[...,1]*t[:,1:]],-1); o=np.c_[r.random((n,2))*size-size/2,r.uniform(.012,.034,n)]; Y=Y+o[:,None]; f=(np.array(T_)[None]+np.arange(n)[:,None,None]*m).reshape(-1,3); me=mesh(f'{name}{k}',Y.reshape(-1,3),f,'fallen'); rr=np.repeat(r.random(n),m).astype(np.float32); at=me.attributes.new('rnd','FLOAT','POINT'); at.data.foreach_set('value',rr); at=me.attributes.new('loc','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',X.astype(np.float32).ravel()); P.append(obj(f'{name}{k}',me))
    r=np.random.default_rng(seed+5); return scatter(name,P,pos,yaw=r.random(len(pos))*6.283,scale=r.uniform(.9,1.15,len(pos)))
def bench(at,yaw):
    B=Builder()
    with B.at(at,(0,0,yaw)):
        for i in range(4): B.box('wood67',(1.7,.085,.032),(0,-.17+i*.115,.44),bevel=.006)
        for i in range(3): B.box('wood67',(1.7,.030,.085),(0,.25+.03*i,.57+i*.125),(-12,0,0),bevel=.006)
        for x in (-.68,.68): B.tube('farmg',[(x,-.20,0),(x,-.20,.42),(x,.20,.42),(x,.34,.90)],.022,8); B.tube('farmg',[(x,.22,.42),(x,.34,0)],.022,8)
    B.build('bench',smooth=30)
def park(sun=(212,27),clouds='fairs'):
    world.sky(sun,1.4,clouds=clouds); world.plane('turf',-1500,1500,-1500,1500,'turf'); g=world.grid; path=lambda x,y:np.abs(y-6.2-1.1*np.sin(x*.16))<1.25; clear=lambda x,y:~path(x,y)
    X=np.linspace(-60,60,121); v=[(x,6.2+1.1*math.sin(x*.16)+s*1.25,.006) for s in (-1,1) for x in X]; obj('path',mesh('path',v,[(i,i+1,i+122,i+121) for i in range(120)],'gravel'))
    near=3.0; gk.lawn('lw',g(-near,near,-3.6,near+1.6,.150,.35,1),.026,430,seed=1); far=lambda x,y:((np.abs(x)>near-.1)|(y>near+1.5)|(y<-3.5))&clear(x,y); gk.lawn('lf',g(-10,10,-7,14,.34,.5,2,keep=far),.045,300,.5,seed=2,w=.0028); gk.lawn('lg',g(-40,40,14,55,1.0,.5,3),.07,240,1.1,seed=3,w=.006)
    r=np.random.default_rng(4); thin=lambda x,y:((np.abs(x)>4.1)|(y>4.3)|(y<-3.1))&(r.random(len(x))<np.where(path(x,y),.16,.34)); carpet('cp',g(-12,12,-7,16,.62,.5,5,keep=thin),70,.75,1); carpet('cq',g(-40,40,15,50,1.5,.5,6,keep=lambda x,y:r.random(len(x))<.6),60,1.7,2,leaf=(.05,.09))
    TR=[((-7.5,10.5),'treeo'),((-1.8,12.5),'treey'),((5.2,10.8),'treer'),((10.5,14.),'treeo'),((-13.,15.),'treer'),((2.4,18.),'treeo'),((-6.4,20.),'treey'),((8.,21.),'treey'),((-19,20),'treeo'),((17,19),'treer'),((13,27),'treeo'),((-12,29),'treeo'),((0,28),'treer'),((-24,31),'treey'),((24,30),'treeo'),((-3.5,-14),'treeo'),((9,-10),'treer'),((0,-15),'treey')]
    for m in ('treeo','treey','treer'): P=np.array([(*p,0) for p,q in TR if q==m],float); world.trees('t_'+m,P,(8.5,11.5),2,{'treeo':3,'treey':8,'treer':14}[m],m=m,leaf=.21,leaves=15000)
    places.far(lo=48,hi=130,n=150,H=(9,14),arc=(0,360),kind='treeo',leaves=5000,leaf=.42); places.hills((.075,.060,.045),700,70); bench((-3.4,8.0,0),0); places.lamp((3.7,8.2,0),1,False)
# ---------------------------------------------------------------- flights
FL={}
class Flight:
    """both drones of one log: where each one is, how it leans, what its propellers do"""
    def __init__(s,f):
        d=np.load(HERE+f'/data/{f}.npz'); s.t=d['t'].astype(float); s.h0=float(d['h0']); s.X={}
        for k in ('lo','up'):
            P=d[k].astype(float); q=P[:,3:7]*[1,1,-1,-1]; q/=np.linalg.norm(q,axis=1)[:,None]
            for i in range(1,len(q)):
                if q[i]@q[i-1]<0: q[i]*=-1
            s.X[k]=(P[:,:3]*[1,-1,-1],q,P[:,10:14].mean(1),P[:,15])
    def at(s,k,t):
        i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); f=cl((t-s.t[i])/(s.t[i+1]-s.t[i])); m=lambda A:A[i]*(1-f)+A[i+1]*f; p,q,r,u=s.X[k]; q=m(q); return V(m(p)),Quaternion(q/np.linalg.norm(q))
    def drop(s,t): return 100*(s.h0-s.at('lo',t)[0].z)
    def rps(s,t): return np.interp(t,s.t,s.X['lo'][2])
    def air(s,t): return np.interp(t,s.t,s.X['lo'][3])
