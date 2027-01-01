"""The toy bear, and the drone's dark plastic. Taken from the grapes short, with boxing gloves and a champion's belt."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, fx, craft
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh, scatter
from r21.mats import mat, new
HERE=os.path.dirname(os.path.abspath(__file__)); D=np.pi/180
# ---------------------------------------------------------------- materials
@mat
def arm47(): return mats.paint('arm47',(.030,.031,.034),.42,wear=.15,dust=.06,scuff=.4,under=(.1,.1,.1),under_metal=0,size=.2,edge=0)
@mat
def propg(): return mats.paint('propg',(.045,.046,.05),.32,wear=.1,dust=.03,scuff=.4,size=.2,edge=0)
@mat
def propgt(): return mats.paint('propgt',(.80,.20,.02),.35,wear=.1,dust=.03,scuff=.3,size=.2,edge=0)
def furm(name,c1,c2,shine=.18):
    m,t=new(name); r=t('Attribute',{'attribute_name':'hr'}).outputs[2]; h=t('HairInfo').outputs['Intercept']; c=t.mix((*c1,1),(*c2,1),r); c=t.mix(t.mix(c,(.25,.25,.25,1),1,'MULTIPLY'),c,t.ramp(h,.0,.55)); a=t('MixShader',i0=.30,i1=t('BsdfDiffuse',Color=c),i2=t('BsdfTranslucent',Color=c)); t.out(t('MixShader',i0=shine*.35,i1=a,i2=t('BsdfGlossy',Color=(.9,.8,.7),Roughness=.45))); return m
FUR=dict(furb=((.40,.185,.066),(.52,.265,.105)),furl=((.70,.49,.28),(.80,.61,.39)),furw=((.80,.78,.72),(.90,.88,.84)))
for _n,(_a,_b) in FUR.items():
    mats.REG[_n]=(lambda n,a,b:lambda:furm(n,a,b))(_n,_a,_b); mats.REG[_n+'s']=(lambda n,a:lambda:mats.flat(n+'s',tuple(x*.55 for x in a),.95))(_n,_a)
@mat
def glovem():
    m,t=new('glovem'); v=t('TexCoord').outputs['Object']; n=t('Noise',Vector=v,Scale=55.,Detail=4.).outputs[0]; k=t('Noise',Vector=v,Scale=420.,Detail=2.).outputs[0]; t.out(t.bsdf(Base_Color=t.mix((.50,.012,.010,1),(.36,.008,.008,1),t.ramp(n,.4,.7)),Roughness=t.lerp(.26,.42,n),Coat_Weight=.5,Coat_Roughness=.18,Normal=t('Bump',Strength=.25,Distance=.0012,Height=t.m('ADD',t.m('MULTIPLY',n,1.6),t.m('MULTIPLY',k,.4))))); return m
@mat
def cuffm(): return mats.flat('cuffm',(.72,.70,.66),.75)
@mat
def goldm(): return mats.flat('goldm',(.95,.62,.18),.26,1.)
@mat
def beltm(): return mats.flat('beltm',(.018,.016,.018),.45,Coat_Weight=.4)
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
def uvball(a,b,c,nu=18,nv=11):
    v=[(0,0,-c)]+[(a*math.sin(math.pi*j/nv)*math.cos(2*math.pi*i/nu),b*math.sin(math.pi*j/nv)*math.sin(2*math.pi*i/nu),-c*math.cos(math.pi*j/nv)) for j in range(1,nv) for i in range(nu)]+[(0,0,c)]; f=[(0,1+(i+1)%nu,1+i) for i in range(nu)]; n=len(v)-1
    for j in range(nv-2): f+=[(1+j*nu+i,1+j*nu+(i+1)%nu,1+(j+1)*nu+(i+1)%nu,1+(j+1)*nu+i) for i in range(nu)]
    o=1+(nv-2)*nu; f+=[(o+i,o+(i+1)%nu,n) for i in range(nu)]; return v,f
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
def glove(name,l,p,j,L2):
    """a boxing glove on the paw, its laced cuff on the forearm. x points out of the palm side"""
    B=Builder()
    with B.at((.003,0,0)): v,f=uvball(.0275,.0245,.0265,30,20); B.add('glovem',v,f)
    with B.at((-.002,-j*.0215,.004),(0,14,-j*22)): v,f=uvball(.0185,.0095,.0100,20,14); B.add('glovem',v,f)
    B.build(name,parent=p,smooth=180); B=Builder(); B.lathe('glovem',[(.0195,L2-.034),(.0212,L2-.030),(.0214,L2-.016),(.0220,L2-.008)],axis='x',seg=40); B.lathe('cuffm',[(.0195,L2-.0350),(.0220,L2-.0345),(.0224,L2-.0320),(.0222,L2-.0290),(.0214,L2-.0285)],axis='x',seg=40); return B.build(name+'c',parent=l,smooth=60)
class Bear:
    """the toy bear, standing. Everything is in its own size (31 cm tall), k makes it bigger. pose() is worked out fresh every time.
    x is forward, y left. hands: where the middle of each paw should be, in world metres (or None to let it hang)"""
    HIP=.080; NECK=V((.006,0,.128)); SH=.046; L1=.066; L2=.066
    def __init__(s,k=1.9,name='bear',headset=False,gloves=False,belt=False):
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
            egg(f'{name}ua{j}',u,[((s.L1/2,0,0),(s.L1/2+.018,.0190,.0190),None)],'furb',20+j); egg(f'{name}la{j}',l,[((s.L2/2,0,0),(s.L2/2+.012,.0172,.0172),None)],'furb',22+j); s.arm.append((u,l,p))
            if gloves: glove(f'{name}g{j}',l,p,j,s.L2)
            else: egg(f'{name}pw{j}',p,[((0,0,0),(.0200,.0195,.0205),None)],'furb',24+j); egg(f'{name}pp{j}',p,[((.0145,0,0),(.0075,.0125,.0128),None)],'furl',26+j,L=.0022)
        if belt: s.belt()
    def belt(s):
        """champion's belt: black leather round the belly, a big gold plate in front and two small ones"""
        B=Builder(); z=.040; a0,b0=.0615,.0645; P=lambda q,o=0.:((a0+o)*math.cos(q)+.002,(b0+o)*math.sin(q)); n=60; r=[]
        for i in range(n): q=2*math.pi*i/n; k=.0105+.0065*math.exp(-((math.remainder(q,2*math.pi))/.45)**2); r.append([(*P(q,o),z+h) for o,h in ((-.004,-k),(.0016,-k),(.0024,-k+.002),(.0024,k-.002),(.0016,k),(-.004,k))])
        v=[p for x in r for p in x]; B.add('beltm',v,[(6*i+j,6*((i+1)%n)+j,6*((i+1)%n)+(j+1)%6,6*i+(j+1)%6) for i in range(n) for j in range(6)])
        for q,w,h in ((0,.0200,.0150),(.62,.0095,.0095),(-.62,.0095,.0095)):
            x,y=P(q,.0022)
            with B.at((x,y,z),(0,90,math.degrees(q))): B.plate('goldm',[(h*math.cos(c)*(1+.06*math.cos(8*c)),w*math.sin(c)*(1+.06*math.cos(8*c))) for c in np.linspace(0,6.2832,65)[:-1]],.0026,bevel=.0008); B.lathe('goldm',[(h*.62,.0014),(h*.66,.0030),(h*.72,.0014)],seg=40); B.lathe('hsred',[(0,.0042),(h*.22,.0036),(h*.34,.0014)],seg=28)
        return B.build('belt',parent=s.hip,smooth=40)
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
