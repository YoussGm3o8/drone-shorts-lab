"""The drone (same small parts as the evolving drones short), the palms, the sea and a made up four engined airliner."""
import math,numpy as np,bpy
from mathutils import Vector as V, Quaternion as Q, Quaternion
from r21 import mats,fx,world
from r21.mats import mat,T as Tr,new
from r21.geo import Builder,empty
from r21.craft import prop
NP=13; PR=.0648
def foil(c,th,n=NP,x0=0.,x1=1.,camber=.018):
    """a closed ring of points (x back from the front edge, z), top first from the rear"""
    u=(1-np.cos(np.linspace(0,math.pi,n)))/2; u=x0+(x1-x0)*u; t=5*th*(.2969*np.sqrt(u)-.1260*u-.3516*u**2+.2843*u**3-.1015*u**4)+.0025*u; m=camber*4*u*(1-u)
    return np.r_[np.c_[u[::-1],(m+t)[::-1]],np.c_[u[1:],(m-t)[1:]]]*c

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
        B.text('jw','GOOSE',.0270,(.0,0,-.0054),(180,0,0),h=.0002)
        for x in (.049,-.049): B.cyl('steel',.0022,.0010,(x,.010,-.0054),seg=12,bevel=.0003); B.cyl('steel',.0022,.0010,(x,-.010,-.0054),seg=12,bevel=.0003)
        s.body=B.build('p_body')
        B=Builder(); B.box('skin',(1.,.0185,.0085),(.5,0,.0),bevel=.0012); s.arm=B.build('p_arm')
        B=Builder(); B.cyl('skin',.0192,.0088,(0,0,0),seg=32,bevel=.0010); B.cyl('black',.0052,.0006,(0,0,-.0045),seg=24,bevel=.0002); B.cyl('alu',.0135,.004,(0,0,.005),seg=32,bevel=.0006)
        for t in range(12): q=t*math.pi/6; B.box('copper',(.0050,.0040,.0085),(.0082*math.cos(q),.0082*math.sin(q),.0112),(0,0,30*t),bevel=.0010)
        for sx,sy in ((.0092,.0092),(-.0092,.0092),(.0092,-.0092),(-.0092,-.0092)): B.cyl('black',.0027,.0006,(sx,sy,-.0045),seg=16,bevel=.0002); B.cyl('steel',.0021,.0012,(sx,sy,-.0050),seg=12,bevel=.0003)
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
SEA=42.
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
def palm(name,H,seed,wind=0.):
    r=np.random.default_rng(seed); B=Builder(); lean=r.uniform(.10,.30); top=V((lean*H,0,H)); pts=[(lean*H*(u**1.8),0,H*u-.2) for u in np.linspace(0,1,9)]; B.tube('trunk',pts,[.17,.15,.135,.125,.12,.115,.11,.105,.10],10); V_=[];F_=[]
    for i in range(24):
        a=6.283*(i/24*2.6+r.uniform(-.08,.08)); el=r.uniform(-.35,1.05); L=r.uniform(2.5,3.3)*(H/7)**.3; P=[]; p=V(top); d=V((math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el))); d=(d+V((1.25*wind,0,-.1*wind))).normalized()
        for j in range(15): P.append(p.copy()); p=p+d*L/14; d=(d+V((.16*wind,0,(-.115-.02*j*.5)*(1-.62*wind)))).normalized()
        side=V((-math.sin(a),math.cos(a),0)) if not wind else V((0,0,1)).cross(V((math.cos(a)+1.25*wind,math.sin(a),0))).normalized()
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
def jw(): return mats.paint('jw',(.74,.74,.73),.32,coat=.3,wear=.05,dust=.12,scuff=.2,edge=0,size=9.,spec=.5)
@mat
def jb(): return mats.paint('jb',(.010,.045,.20),.30,coat=.3,wear=.05,dust=.10,scuff=.2,edge=0,size=9.,spec=.5)
@mat
def jr(): return mats.paint('jr',(.62,.035,.012),.30,coat=.3,wear=.05,dust=.1,scuff=.2,edge=0,size=9.,spec=.5)
@mat
def jg(): return mats.paint('jg',(.42,.43,.45),.35,.3,wear=.1,dust=.2,scuff=.4,edge=0,size=9.)
@mat
def jm(): return mats.flat('jm',(.70,.71,.73),.20,1)
@mat
def jk(): return mats.flat('jk',(.012,.013,.016),.35)
@mat
def jl(): return mats.tint('jl',(1,.93,.80),60)
def sec(c,th): return foil(c,th,n=13)
class Jet:
    """nose along +x, 70 m long, 64 m span"""
    def __init__(s,name='jet',gear=True):
        s.root=empty(name); s.root.rotation_mode='QUATERNION'; B=Builder(); n=48
        X=np.array([35.,34.6,33.6,32,29.5,26,21,14,6,-4,-14,-22,-29,-34.5]); A=np.array([.15,.75,1.45,2.05,2.65,3.05,3.25,3.25,3.25,3.25,3.0,2.25,1.25,.35]); Zt=np.array([-.45,.35,1.4,2.7,4.3,5.1,5.25,4.7,3.5,3.35,3.3,3.15,2.75,2.3]); Zb=np.array([-.75,-1.3,-1.95,-2.55,-3.05,-3.3,-3.35,-3.35,-3.35,-3.35,-2.7,-1.1,.5,1.6])
        from scipy.interpolate import PchipInterpolator as P; x=np.r_[np.linspace(35,30,10),np.linspace(29.5,-34.5,70)]; f=lambda a:P(X[::-1],a[::-1])(x); a,zt,zb=f(A),f(Zt),f(Zb); R=[]
        for i in range(len(x)):
            q=np.linspace(0,2*math.pi,n,endpoint=False)+math.pi/2; c,z=np.cos(q),np.sin(q); hw=a[i]*np.where(z>0,1-.36*np.clip((zt[i]-3.4)/1.9,0,1)*z**2,1); R.append(np.c_[np.full(n,x[i]),hw*c,np.where(z>0,zt[i],-zb[i])*z])
        for i in range(len(x)-1):
            g={}
            for j in range(n):
                u=min(j,n-1-j)/(n/2); X_=x[i]; m='jw' if u<.56 else 'jr' if u<.60 else 'jb'
                if X_<-21: m='jb' if u>.5-(-21-X_)*.05 else m
                if X_>31.2 and X_<33.2 and .16<u<.33: m='jk'
                g.setdefault(m,[]).append(j)
            v=[tuple(p) for p in np.r_[R[i],R[i+1]]]
            for m,J in g.items(): B.add(m,v,[(j,(j+1)%n,n+(j+1)%n,n+j) for j in J])
        B.add('jw',[tuple(p) for p in R[0]],[tuple(range(n))[::-1]]); B.add('jk',[tuple(p) for p in R[-1]],[tuple(range(n))])
        def lift(st,m,mirror=True,vert=False):
            for sg in ((1,-1) if mirror else (1,)):
                L=[]
                for (y,xle,z,c,th) in st: k=sec(c,th); L.append(np.c_[xle-k[:,0],np.full(len(k),0. if vert else y*sg),k[:,1]+z] if not vert else np.c_[xle-k[:,0],k[:,1],np.full(len(k),z)])
                N=len(L[0]); 
                for a_,b_ in zip(L,L[1:]): B.add(m,[tuple(p) for p in np.r_[a_,b_]],[(j,j+1,N+j+1,N+j) if sg>0 else (j+1,j,N+j,N+j+1) for j in range(N-1)])
                B.add(m,[tuple(p) for p in L[-1]],[tuple(range(N))])
        lift([(2.,14.5,-1.9,15.5,.13),(11.,6.6,-1.0,10.2,.115),(21,-2.2,.1,6.9,.10),(31.5,-11.4,1.4,3.9,.09)],'jg'); lift([(31.5,-11.4,1.4,3.9,.09),(32.4,-13.2,3.3,2.0,.08)],'jr')
        lift([(.8,-25.5,2.1,8.2,.10),(11,-32.8,3.0,3.0,.09)],'jg'); lift([(0,-20.5,2.8,12.5,.11),(0,-24.3,6.,10.2,.11)],'jb',False,True); lift([(0,-24.3,6.,10.2,.11),(0,-27.,8.6,8.4,.11)],'jr',False,True); lift([(0,-27.,8.6,8.4,.11),(0,-31.4,13.2,5.2,.10)],'jb',False,True)
        for y,xx,zz in ((11.6,9.2,-3.3),(21.2,.2,-2.1)):
            for sg in (1,-1):
                pr=[(0,1.42),(-.35,1.62),(-1.4,1.70),(-3.2,1.58),(-4.4,1.25)]; pi=[(0,1.42),(-.5,1.30),(-1.5,1.28)]; m=28
                def rev(pr,mt,fl): 
                    for (a1,r1),(a2,r2) in zip(pr,pr[1:]): t=np.linspace(0,6.2832,m,endpoint=False); v=[(xx+a1,y*sg+r1*math.cos(q),zz+r1*math.sin(q)) for q in t]+[(xx+a2,y*sg+r2*math.cos(q),zz+r2*math.sin(q)) for q in t]; B.add(mt if mt!='x' else ('jm' if a1>-.3 else 'jb'),v,[(j,(j+1)%m,m+(j+1)%m,m+j) if fl else (j,m+j,m+(j+1)%m,(j+1)%m) for j in range(m)])
                rev(pr,'x',1); rev(pi,'jk',0); rev([(-1.5,1.28),(-1.51,.02)],'jk',0); rev([(-.9,.02),(-1.5,.42)],'jm',1); rev([(-4.4,1.25),(-4.3,.8)],'jk',1); rev([(-4.2,.8),(-5.8,.12)],'jk',1)
                h=.5; B.add('jg',[(xx-1,y*sg-.16,zz+1.5),(xx-5.5,y*sg-.16,zz+1.0),(xx-8.,y*sg-.16,zz+3.1),(xx-3.5,y*sg-.16,zz+2.9),(xx-1,y*sg+.16,zz+1.5),(xx-5.5,y*sg+.16,zz+1.0),(xx-8.,y*sg+.16,zz+3.1),(xx-3.5,y*sg+.16,zz+2.9)],[(0,1,2,3),(7,6,5,4),(0,4,5,1),(2,6,7,3),(0,3,7,4)])
        for z0,x0,x1,w in ((.85,-23,27.8,.5),(3.75,16.,28.,.42)):      # windows
            for xw in np.arange(x0,x1,1.05):
                for sg in (1,-1): yw=float(np.interp(xw,x[::-1],a[::-1]))*(.985 if z0<2 else .86)*sg; B.add('jk',[(xw-.14,yw,z0-.2),(xw+.14,yw,z0-.2),(xw+.14,yw*.995,z0+.2),(xw-.14,yw*.995,z0+.2),(xw-.14,yw*1.02,z0-.2),(xw+.14,yw*1.02,z0-.2),(xw+.14,yw*1.012,z0+.2),(xw-.14,yw*1.012,z0+.2)],[(4,5,6,7),(7,6,5,4)])
        B.text('jw','815',2.9,(-28.6,-.60,8.1),(90,0,0),h=.02); B.text('jw','815',2.9,(-28.6,.60,8.1),(90,0,180),h=.02)
        if gear:
            def leg(xg,yg,L): 
                t=np.linspace(0,6.2832,20,endpoint=False); B.add('jg',[(xg+dx,yg+dy,z) for z in (-2.6,-L) for dx,dy in ((.18,.18),(-.18,.18),(-.18,-.18),(.18,-.18))],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
                for ax in ((-.85,.85) if abs(yg)>0 else (0,)):
                    for dy in (-.6,.6): c=[(xg+ax+.62*math.cos(q),yg+dy+w,-L+.62*math.sin(q)) for w in (-.22,.22) for q in t]; B.add('jk',c,[(j,(j+1)%20,20+(j+1)%20,20+j) for j in range(20)]+[tuple(range(20))[::-1],tuple(range(20,40))])
            leg(26,0,5.6)
            for xg,yg in ((-1,5.6),(-1,-5.6),(-4.4,1.9),(-4.4,-1.9)): leg(xg,yg,5.9)
        for yg in (3.6,-3.6): B.add('jl',[(13.6,yg+.35*math.cos(q),-1.6+.35*math.sin(q)) for q in np.linspace(0,6.2832,14,endpoint=False)],[tuple(range(14))])
        s.o=B.build(name+'_b',smooth=35,parent=s.root)
        import bmesh; bm=bmesh.new(); bm.from_mesh(s.o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4); bm.to_mesh(s.o.data); bm.free()
    def pose(s,p,yaw=90,pitch=4,roll=0): s.root.location=p; s.root.rotation_quaternion=Q((0,0,1),math.radians(yaw))@Q((0,1,0),-math.radians(pitch))@Q((1,0,0),math.radians(roll))
    def hide(s): s.root.location=(0,0,-3000)
