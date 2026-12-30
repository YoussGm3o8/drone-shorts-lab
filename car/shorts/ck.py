"""Things for the moving car short: a small cut open car, its cabin, the coast road, the pin, the bear in the driver's seat.
Car coordinates: x forward, y left, z up from the cabin floor. The flight logs use the same: the back window is 1.3 m behind the middle, the windscreen .9 m in front of it."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, fx, places
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh, scatter
from r21.mats import mat, new
import gk
D=math.pi/180; HERE=os.path.dirname(os.path.abspath(__file__)); FL=.32; WR=.29; XF,XB=1.36,-1.02; LANE=3.5
FONT=gk.FONT
# ---------------------------------------------------------------- materials
P=lambda n,c,r,**k: mats.REG.__setitem__(n,lambda:mats.paint(n,c,r,**{**dict(wear=.06,dust=.06,scuff=.2,edge=0,size=1.6),**k}))
P('sea1',(.030,.36,.33),.22,coat=1.,scuff=.12); P('cream',(.78,.74,.63),.25,coat=.9,scuff=.12); P('leather',(.40,.335,.235),.45,scuff=.5,size=.6,dust=.03); P('piping',(.030,.36,.33),.35,size=.6)
P('trimc',(.66,.60,.48),.62,size=.8,scuff=.3); P('carpet',(.060,.055,.052),.95,scuff=0,dust=.25,size=.7); P('liner',(.60,.57,.50),.9,scuff=0,dust=0); P('cutm',(.95,.56,.012),.45,size=.8,scuff=.1); P('dashp',(.030,.36,.33),.3,coat=.7,size=.8)
P('tyre',(.020,.020,.021),.85,dust=.35,size=.5); P('wwall',(.70,.69,.65),.6,dust=.2,size=.5); P('under',(.016,.016,.017),.9,dust=.3)
P('wallw',(.70,.68,.63),.8,wear=.5,dust=.35,scuff=.4,size=2.); P('pinred',(.80,.018,.012),.18,coat=1.,scuff=.05); P('pinw',(.86,.85,.82),.3,coat=.6)
P('boardy',(.85,.52,.05),.2,coat=1.); P('boardr',(.70,.06,.03),.2,coat=1.); P('boardw',(.80,.78,.72),.2,coat=1.); P('para1',(.75,.09,.05),.8,size=2.); P('para2',(.82,.80,.74),.8,size=2.)
@mat
def chrome(): return mats.paint('chrome',(.80,.80,.80),.09,1,wear=.03,dust=.05,scuff=.25,size=.5,edge=0)
@mat
def black67(): return mats.flat('black67',(.010,.010,.011),.5)
@mat
def tail(): return mats.flat('tail',(.50,.008,.006),.12,Coat_Weight=1.,Emission_Color=(1,.02,.01,1),Emission_Strength=.25)
@mat
def headl(): return mats.flat('headl',(.80,.81,.78),.08,Coat_Weight=1.)
@mat
def seal(): return mats.flat('seal',(.014,.014,.015),.55)
def pane(name,tint,k=1.,rough=.0):
    """window glass without bending the light: clear, and it shows more sky towards the edge. The sky in it is worked out, not traced: a traced one hits one ray in twenty and leaves a pattern of dots"""
    m,t=new(name); lw=t.m('SUBTRACT',1,t.m('ABSOLUTE',t('VectorMath',{'operation':'DOT_PRODUCT'},i0=t('NewGeometry').outputs['Normal'],i1=t('NewGeometry').outputs['Incoming']).outputs['Value'])); lp=t('LightPath'); i=t.m('MULTIPLY',t.m('MULTIPLY',t.m('ADD',.045,t.m('MULTIPLY',.9,t.m('POWER',lw,5.))),k),t.m('SUBTRACT',1,lp.outputs['Is Shadow Ray']))
    z=t('SeparateXYZ',Vector=t('TexCoord').outputs['Reflection']).outputs[2]; sky=t.mix((1.9,1.95,2.,1),(.55,.85,1.45,1),t.m('MINIMUM',1,t.m('MULTIPLY',t.m('MAXIMUM',z,0),1.6))); c=t.mix((.42,.42,.42,1),sky,t.m('MINIMUM',1,t.m('MAXIMUM',0,t.m('ADD',.5,t.m('MULTIPLY',z,14.)))))
    t.out(t('MixShader',i0=i,i1=t('BsdfTransparent',Color=(*tint,1)),i2=t('Emission',Color=c,Strength=1.))); return m
@mat
def win(): return pane('win',(.93,.97,.95))
@mat
def clear(): return pane('clear',(.985,.99,.99),.45)
@mat
def gleam():
    """light lying across the back window, so you see there's glass, and the ripple when something hits it. Numbers come from Gleam"""
    m,t=new('gleam'); s=t('SeparateXYZ',Vector=t('TexCoord').outputs['Object']).outputs; v={}
    for k in ('slide','rad','amp','smudge','hy','hz'): n=t('Value'); n.name=n.label=k; v[k]=n.outputs[0]
    d=t.m('ADD',t.m('ADD',s[1],t.m('MULTIPLY',s[2],-.62)),v['slide']); band=lambda c,w,e:t.m('SUBTRACT',1,t.ramp(t.m('ABSOLUTE',t.m('SUBTRACT',d,c)),w,w+e)); a=t.m('ADD',t.m('ADD',t.m('MULTIPLY',band(-.40,.085,.03),.26),t.m('MULTIPLY',band(-.235,.020,.018),.20)),t.m('MULTIPLY',band(.02,.035,.03),.12))
    a=t.m('MULTIPLY',a,t.ramp(s[2],.56,1.02,.35,1.)); y=t.m('SUBTRACT',s[1],v['hy']); z=t.m('SUBTRACT',s[2],v['hz']); r=t.m('SQRT',t.m('ADD',t.m('MULTIPLY',y,y),t.m('MULTIPLY',z,z)))
    ring=lambda c,w:t.m('SUBTRACT',1,t.ramp(t.m('ABSOLUTE',t.m('SUBTRACT',r,c)),0,w)); a=t.m('ADD',a,t.m('MULTIPLY',v['amp'],ring(v['rad'],.020))); a=t.m('ADD',a,t.m('MULTIPLY',v['smudge'],t.ramp(r,.12,.03)))
    lp=t('LightPath'); a=t.m('MULTIPLY',t.m('MINIMUM',a,.8),lp.outputs['Is Camera Ray']); t.out(t('MixShader',i0=a,i1=t('BsdfTransparent',Color=(1,1,1,1)),i2=t('Emission',Color=(1.25,1.36,1.45,1),Strength=1.))); return m
class Gleam:
    def __init__(s,car,name): B=Builder(); grid(B,'gleam',[[(RGL(z)-.012,y*lerp(.680,.636,(z-ZB)/(ZR-ZB)),z) for y in np.linspace(-1,1,5)] for z in np.linspace(ZB+.01,ZR-.008,5)]); s.o=B.build(name,parent=car.root); s.N=bpy.data.materials['gleam'].node_tree.nodes
    def set(s,**k):
        for a in ('slide','rad','amp','smudge','hy','hz'): s.N[a].outputs[0].default_value=k.get(a,0.)
@mat
def seam():
    m,t=new('seam'); p=t('NewGeometry').outputs['Position']; y=t('SeparateXYZ',Vector=p).outputs[1]; n1=t('Noise',Vector=t.scale(p,(.55,1.,1)),Scale=1.,Detail=6.,Roughness=.62).outputs[0]; n2=t('Noise',Vector=t.scale(p,(.05,.16,1)),Scale=1.,Detail=3.).outputs[0]; fz=t.m('ADD',y,t.m('MULTIPLY',n2,14.))
    deep=t.mix((.045,.30,.29,1),(.006,.085,.135,1),t.ramp(y,34,110)); w=t.m('MULTIPLY',t.ramp(n1,.54,.64),t.m('ADD',t.ramp(y,46,31),t.m('MULTIPLY',t.ramp(t.m('SINE',t.m('MULTIPLY',fz,.42)),.80,.98),t.ramp(y,95,45)),clamp=True)); c=t.mix(deep,(.80,.84,.84,1),w); b=t('Bump',Strength=.5,Distance=.12,Height=n1); s=t.bsdf(Base_Color=c,Roughness=t.lerp(.13,.8,w),Normal=b,IOR=1.33); t.out(s); return m
@mat
def palmg(): return world.leafm('palmg',(.060,.115,.018),(.150,.185,.035),.40,.32)
@mat
def palmb(): return mats.flat('palmb',(.17,.125,.085),.95)
# ---------------------------------------------------------------- shell helpers
def grid(B,m,P,skip=None,flip=False):
    """P[i][j] points, joined as a sheet"""
    n,k=len(P),len(P[0]); v=[p for r in P for p in r]; f=[]
    for i in range(n-1):
        for j in range(k-1):
            q=(i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1)
            if skip is None or not skip(sum((V(v[a]) for a in q),V())/4): f.append(q[::-1] if flip else q)
    B.add(m,v,f)
FX,RX,HW=1.95,-1.55,.745
def zlow(x):
    for w in (XF,XB):
        if abs(x-w)<.352: return max(.20,WR-FL+math.sqrt(.352**2-(x-w)**2)+FL)-FL
    return (.20 if -1.36<x<1.70 else .27)-FL
def ztop(x): return (.82 if x<1.0 else .82+.02*min(1,(x-1)/.1)-.10*max(0,(x-1.1)/.85)**1.6)-FL
def plan():
    """half of the outline from the middle of the back to the middle of the front, left side: (x, y, normal x, normal y)"""
    o=[]; rb,rf=.13,.24
    bow=lambda y,k:k*(1-(y/HW)**2)
    for y in np.linspace(0,HW-rb,9)[:-1]: o.append((RX-bow(y,.03),y,-1,0))
    for a in np.linspace(0,90,9): o.append((RX+rb-rb*math.cos(a*D),HW-rb+rb*math.sin(a*D),-math.cos(a*D),math.sin(a*D)))
    X=sorted(set([round(x,4) for x in list(np.linspace(RX+rb,FX-rf,36))+[w+.352*math.cos(a*D) for w in (XF,XB) for a in range(0,181,9)]+[-.63,.97] if RX+rb<x<FX-rf]))
    for x in X: o.append((x,HW,0,1))
    for a in np.linspace(90,0,11): o.append((FX-rf+rf*math.cos(a*D),HW-rf+rf*math.sin(a*D),math.cos(a*D),math.sin(a*D)))
    for y in np.linspace(HW-rf,0,9)[1:]: o.append((FX+bow(y,.05),y,1,0))
    return o
PLAN=plan(); DOOR=(-.63,.97)
def skin(B,s,near,off=0.,m='sea1'):
    rows=np.r_[np.linspace(0,.90,11),.93,.955,.975,.99,1.]
    P=[]
    for x,y,nx,ny in PLAN:
        a,b=zlow(x),ztop(x); r=[]
        lip=max(0,1-min(abs(math.hypot(x-w,0)-.352) for w in (XF,XB))/.05)*.0
        for u in rows:
            z=a+(b-a)*u; q=(z-(.55-FL))/.35; d=.040*min(1.6,q*q)+off; e=z-(b-.035)
            if e>0: d+=.035-math.sqrt(max(0,.035**2-e*e))
            c=min(math.hypot(x-w,z-(WR-FL)) for w in (XF,XB)); d-=.022*max(0,1-(c-.352)/.055)**2*(abs(ny)>.99)
            r.append((x-nx*d,s*(y-ny*d) if y else 0.,z))
        P.append(r)
    grid(B,m,P,skip=(lambda c:DOOR[0]<c.x<DOOR[1] and c.z>-.10) if near else None,flip=s>0)
    return P
RGL=lambda z:-1.258+(z-.80)*.364          # back window: where the glass is at height z
WSC=lambda z:.872-(z-.866)*.78            # windscreen
ZB,ZR=.505,1.150
def rail(B,m,pts,r,seg=10): B.tube(m,pts,r,seg)
def car(name='car',cut=True):
    root=empty(name); B=Builder(); C=type('Car',(),{})(); C.root=root
    for s in (1,-1): skin(B,s,cut and s<0)
    # bonnet, back deck
    W=lambda x:next(y for q,y,nx,ny in PLAN[::-1] if q<=x) if x<FX-.24 else HW-.24+math.sqrt(max(0,.24**2-(x-(FX-.24))**2))
    X=np.r_[np.linspace(1.10,FX-.24,14),FX-.24+.24*np.sin(np.linspace(8,86,10)*D)]; 
    grid(B,'sea1',[[(x+(.05*(1-v*v) if x>FX-.24 else 0)*(x-FX+.24)/.24,(W(x)-.055)*v,ztop(x)+(.058*(1-abs(v)**2.6)+.004-(.03 if abs(v)==1 else 0))*(1-.55*max(0,(x-1.5)/.45)**2)) for v in np.r_[-1,-.985,np.linspace(-.95,.95,21),.985,1]] for x in X])
    grid(B,'under',[[(x,(W(x)-.02)*v,ztop(x)-.02) for v in (-1,0,1)] for x in X]); B.tube('chrome',[(1.24,0,ztop(1.3)+.068),(1.6,0,ztop(1.6)+.060),(1.93,0,ztop(1.9)+.038)],.006,8)
    grid(B,'sea1',[[(x,(HW-.13+math.sqrt(max(0,.13**2-max(0,.13-(x-RX))**2))-.040)*v,ZB+.004+.012*(1-v**4)-(.03 if abs(v)==1 else 0)+(-.025*max(0,(-1.44-x)/.10)**2)) for v in np.r_[-1,-.98,np.linspace(-.9,.9,15),.98,1]] for x in np.linspace(RX+.012,-1.34,10)])
    # face
    for s in (-1,1):
        with B.at((FX-.035,s*.505,.305)): B.cyl('chrome',.108,.07,(0,0,0),'x',48,.012); B.lathe('headl',[(0,.030),(.05,.026),(.088,.010),(.09,0)][::-1],(.034,0,0),'x',48)
        B.cyl('boardy',.034,.05,(FX+.012,s*.505,.140),'x',28,.01)
        with B.at((RX+.004,s*.590,.330)): B.cyl('chrome',.070,.05,(0,0,0),'x',40,.01); B.lathe('tail',[(.056,0),(.054,-.012),(.035,-.024),(0,-.029)],(-.024,0,0),'x',40)
        with B.at((RX+.004,s*.590,.185)): B.cyl('chrome',.046,.05,(0,0,0),'x',36,.01); B.lathe('headl',[(.036,0),(.030,-.012),(0,-.018)],(-.024,0,0),'x',36)
    B.box('black67',(.05,.66,.125),(FX+.018,0,.305),bevel=.024,seg=4)
    for z in (.262,.290,.320,.348): B.box('chrome',(.03,.62,.010),(FX+.036,0,z),bevel=.004)
    # bumpers follow the outline
    for a,b,z in ((0,20,.115),(len(PLAN)-22,len(PLAN),.085)):
        q=PLAN[a:b]; q=[(x+nx*.045,y+ny*.045,z) for x,y,nx,ny in q if (x<-1.36 or x>1.76)]; o=[(x,-y,z) for x,y,z in q if y>1e-6]; L=(o[::-1]+q) if a==0 else (q+o[::-1]); 
        for dz,r in ((0,.034),(.030,.022),(-.030,.022)): B.tube('chrome',[(x,y,z+dz) for x,y,z in L],r,10)
    # plate
    with B.at((RX-.034,0,.305),(0,0,-90)): B.box('chrome',(.46,.012,.150),(0,0,0),bevel=.005); B.box('pinw',(.445,.012,.135),(0,-.003,0),bevel=.004); B.text('black67','67',.150,(0,-.0095,-.004),(90,0,0),h=.0012,font=FONT)
    B.box('chrome',(.02,.16,.02),(RX-.03,0,.425),bevel=.008)
    # trim strip
    for s in (1,-1):
        for a,b in (((-1.38,-.65),(.99,1.72)) if (cut and s<0) else ((-1.38,1.72),)): 
            Q=[x for x in np.linspace(a,b,14)]; B.tube('chrome',[(x,s*(HW-.007),.375) for x in Q],.0085,6)
    # pillars, headers, roof
    A=lambda s,z:(WSC(z),s*lerp(.705,.655,(z-ZB)/(ZR-ZB)),z); Cc=lambda s,z:(RGL(z),s*lerp(.700,.650,(z-ZB)/(ZR-ZB)),z)
    for s in (1,-1): rail(B,'cream',[A(s,ZB-.03),A(s,.8),A(s,ZR+.012)],.0265 if s<0 else .030); rail(B,'cream',[Cc(s,ZB-.03),Cc(s,.8),Cc(s,ZR+.012)],.0265 if s<0 else .040)
    rail(B,'cream',[A(-1,ZR+.012),(WSC(ZR)+.012,0,ZR+.026),A(1,ZR+.012)],.028); rail(B,'cream',[Cc(-1,ZR+.012),(RGL(ZR)-.012,0,ZR+.026),Cc(1,ZR+.012)],.028)
    x0,x1=RGL(ZR)-.004,WSC(ZR)+.004; ox=(x0+.075,x1-.075); oy=-.02; ys=np.r_[-1,-.985,np.linspace(-.95,.95,39),.985,1]*.672; xs=np.r_[x0,ox[0],np.linspace(ox[0]+.08,ox[1]-.08,8),ox[1],x1]; ys=np.sort(np.r_[ys,oy]); rz=lambda y:ZR+.018+.045*(1-abs(y/.672)**2.4)-(.02 if abs(y)>.67 else 0)
    sk=(lambda c:ox[0]<c.x<ox[1] and c.y<oy) if cut else None
    grid(B,'cream',[[(x,y,rz(y)) for y in ys] for x in xs],sk); grid(B,'liner',[[(x,y,min(ZR,rz(y)-.012)) for y in ys] for x in xs],sk,flip=True)
    if cut:
        for a,b in ((x0,ox[0]),(ox[1],x1)): grid(B,'cream',[[(x,-.6725,ZR-.0145),(x,-.6725,rz(.672)+.001),(x,-.6625,rz(.662)+.001)] for x in (a,(a+b)/2,b)])
        for a,b in (((ox[0],oy),(ox[1],oy)),((ox[0],-.665),(ox[0],oy)),((ox[1],-.665),(ox[1],oy))):
            q=[(lerp(a[0],b[0],u),lerp(a[1],b[1],u)) for u in np.linspace(0,1,9)]; grid(B,'cutm',[[(x,y,ZR-.004),(x,y,rz(y)+.003)] for x,y in q]); grid(B,'cutm',[[(x,y,rz(y)+.003),(x+(.012 if a[0]==b[0]==ox[1] else -.012 if a[0]==b[0] else 0),y+(.012 if a[1]==b[1] else 0),rz(y)+.0035)] for x,y in q])
        w=.012; z0=-.105
        zz=[q for q in (.20-FL+(ztop(0)-.20+FL)*np.r_[np.linspace(0,.90,11),.93,.955,.975,.99,1.]) if q>z0]; zz=[z0]+zz; yo=lambda z:-(HW-.040*min(1.6,((z-(.55-FL))/.35)**2)-(.035-math.sqrt(max(0,.035**2-max(0,z-(ZB-.035))**2))))-.001
        for x,d in ((DOOR[0],-1),(DOOR[1],1)): grid(B,'cutm',[[(x+d*-.001,lerp(yo(z),-.655,u),z) for u in (0,1)] for z in zz]); grid(B,'cutm',[[(x-d*.001,yo(z)-.0025,z),(x+d*.012,yo(z)-.0025,z)] for z in zz]); grid(B,'cutm',[[(x-d*.001,-.655,z),(x+d*.04,-.655,z)] for z in zz])
        B.box('cutm',(DOOR[1]-DOOR[0]+.03,.075,.105),((DOOR[0]+DOOR[1])/2,-.690,-.053),bevel=.003)
    else: pass
    vb,fb=gk.uvball(.0282,.0282,.0282,24,14)
    for s_ in (1,-1):
        for f_,o_ in ((WSC,.006),(RGL,-.006)):
            with B.at((f_(ZR)+o_,s_*.655,ZR+.014)): B.add('cream',vb,fb)
    # far side windows with a post between them, glass
    ys_=lambda z:lerp(.700,.652,(z-ZB)/(ZR-ZB)); BP=-.16
    for s in ((1,) if cut else (1,-1)):
        rail(B,'cream',[(BP,s*ys_(ZB-.02),ZB-.02),(BP+.01,s*ys_(ZR+.01),ZR+.01)],.026); grid(B,'win',[[(lerp(RGL(z),WSC(z),u),s*ys_(z),z) for z in np.linspace(ZB,ZR,4)] for u in np.linspace(0,1,8)]); rail(B,'cream',[(RGL(ZR),s*.655,ZR+.008),(WSC(ZR),s*.655,ZR+.008)],.030); rail(B,'chrome',[(RGL(ZB),s*.712,ZB+.004),(WSC(ZB),s*.712,ZB+.004)],.009,6)
    B.build(name+'_shell',parent=root,smooth=40); G=Builder()
    q=lambda f,z,o=0:[(f(z)+o,y*lerp(.690,.645,(z-ZB)/(ZR-ZB)),z) for y in np.linspace(-1,1,5)]
    for f,n in ((RGL,-1),(WSC,1)):
        grid(G,'win',[q(f,z) for z in np.linspace(ZB,ZR,5)]); E=[q(f,ZB+.004,.0)[0],q(f,ZR-.004)[0],q(f,ZR-.004)[-1],q(f,ZB+.004)[-1]]
        for i in range(4): G.tube('seal',[E[i],E[(i+1)%4]],.0085,8)
    G.build(name+'_glass',parent=root,smooth=30)
    if cut:
        G=Builder(); grid(G,'clear',[[(lerp(RGL(z)+.03,WSC(z)-.03,u),-lerp(.700,.655,(z-ZB)/(ZR-ZB)),z) for z in (ZB,ZR)] for u in np.linspace(0,1,3)]); grid(G,'clear',[[(x,-.705,z) for z in (0,ZB)] for x in DOOR]); C.clear=G.build(name+'_clear',parent=root)
    interior(name,root,C); wheels(name,root,C); return C
def soft(B,m,size,at,r=(0,0,0),bevel=.03): B.box(m,size,at,r,bevel=bevel,seg=5)
def interior(name,root,C):
    B=Builder(); B.box('carpet',(2.52,1.36,.05),(-.10,0,-.026),bevel=.004); B.box('under',(2.9,1.2,.03),(.2,0,-.10))
    for i in range(7): B.box('seal',(.62,.010,.010),(.40,-.55+i*.085,.004),bevel=.002)          # ribs of the rubber mat on the empty side
    B.box('seal',(.66,.60,.006),(.40,-.295,.001),bevel=.002)
    # far door inside
    B.box('trimc',(1.72,.03,ZB+.005),(.16,.665,ZB/2),bevel=.008); B.box('dashp',(.98,.02,.20),(.36,.648,.300),bevel=.009); B.box('dashp',(.56,.02,.20),(-.44,.648,.300),bevel=.009); soft(B,'leather',(.44,.050,.050),(.30,.628,.215),bevel=.02); B.cyl('chrome',.020,.02,(.56,.632,.33),'y',20,.004); B.tube('chrome',[(.56,.615,.33),(.60,.612,.29),(.63,.610,.27)],.007,8); B.cyl('black67',.013,.03,(.63,.600,.27),'y',16,.004)
    B.box('trimc',(.62,.03,ZB+.005),(-1.00,.665,ZB/2),bevel=.008); B.box('carpet',(.03,1.34,ZB),(1.19,0,ZB/2))
    # dashboard
    pr=[(1.20,.505),(1.06,.530),(.95,.532),(.885,.515),(.865,.480),(.880,.420),(.930,.375),(.98,.300),(1.20,.290)]; B.loft('dashp',[[(x,y,z) for x,z in pr] for y in np.linspace(-.66,.66,7)]); B.loft('leather',[[(x-.004,y,z+.010) for x,z in pr[:5]]+[(x+.01,y,z-.02) for x,z in pr[:5]][::-1] for y in np.linspace(-.66,.66,7)]); B.tube('chrome',[(.866,-.655,.455),(.866,.655,.455)],.006,8)
    with B.at((.868,-.02,.415),(0,12,0)): B.box('black67',(.02,.20,.052),(0,0,0),bevel=.006); B.box('chrome',(.012,.215,.066),(.003,0,0),bevel=.006); [B.cyl('chrome',.014,.03,(-.012,s*.125,0),'x',20,.004) for s in (-1,1)]
    B.box('chrome',(.02,.07,.014),(.874,-.42,.425),bevel=.004)
    # speedometer in a round hood
    with B.at((.875,.40,.555),(0,18,0)): B.cyl('dashp',.082,.10,(.03,0,0),'x',40,.012); B.cyl('chrome',.078,.012,(-.022,0,0),'x',40,.004); B.cyl('pinw',.070,.004,(-.0275,0,0),'x',40); [B.box('black67',(.002,.004,.014),(-.030,-.058*math.cos(a*D),.058*math.sin(a*D)),(-(90-a),0,0)) for a in range(-40,221,26)]
    C.needle=empty(name+'nd',root); C.needle.location=(.875-.031*math.cos(18*D),.40,.555-.031*-math.sin(18*D)); N=Builder(); N.box('pinred',(.002,.005,.056),(0,0,.022)); N.cyl('black67',.008,.004,(0,0,0),'x',16); N.build(name+'ndm',parent=C.needle)
    # driver's seat: pleats
    for i in range(5): soft(B,'leather',(.42,.096,.13),(.32,.40+(i-2)*.089,.190),(0,-4,0),.034)
    for i in range(5): soft(B,'leather',(.10,.096,.44),(.085,.40+(i-2)*.089,.405),(0,-10,0),.034)
    B.tube('piping',[(.075,.165,.24),(.035,.165,.60),(.030,.20,.632),(.030,.60,.632),(.035,.635,.60),(.075,.635,.24)],.009,8); B.tube('piping',[(.13,.172,.25),(.52,.172,.275),(.538,.20,.270),(.538,.60,.270),(.52,.628,.275)],.008,8); B.box('under',(.34,.38,.13),(.30,.40,.07),bevel=.01)
    # back bench
    for i in range(12): soft(B,'leather',(.40,.099,.15),(-.80,-.506+i*.092,.170),(0,-5,0),.036); soft(B,'leather',(.12,.099,.40),(-1.045,-.506+i*.092,.375),(0,-13,0),.036)
    B.tube('piping',[(-1.09,-.55,.575),(-1.09,.55,.575)],.010,8); B.box('under',(.40,1.08,.10),(-.82,0,.05)); grid(B,'carpet',[[(x,y,.515) for y in (-.66,0,.66)] for x in (-1.40,-1.24,-1.09)]); B.box('trimc',(.02,1.32,.03),(-1.085,0,.507),bevel=.006)
    # pedals: a long brake pedal, so that short legs reach it
    B.tube('chrome',[(1.05,.33,.12),(.85,.33,.12),(.665,.33,.20)],.010,8); 
    B.build(name+'_in',parent=root,smooth=40)
    C.pedal=empty(name+'pd',root); C.pedal.location=(.665,.33,.20); N=Builder(); N.box('pinred',(.018,.105,.115),(-.010,0,.010),(0,-12,0),bevel=.006); [N.box('black67',(.006,.09,.008),(-.021+.004*k,0,.010+k*.024),(0,-12,0)) for k in (-1,0,1)]; N.build(name+'pdm',parent=C.pedal)
    # steering wheel
    C.wh=empty(name+'wh',root); C.wh.rotation_mode='QUATERNION'; C.wh.location=(.655,.40,.475); C.wq=Euler((0,-62*D,0)).to_quaternion(); N=Builder(); R=.152; N.tube('cream',[(R*math.cos(a),R*math.sin(a),0) for a in np.linspace(0,2*math.pi,25)],.0125,12); N.cyl('chrome',.036,.02,(0,0,-.010),'z',28,.006); N.cyl('dashp',.026,.012,(0,0,.004),'z',28,.004)
    for a in (90,210,330): N.tube('chrome',[(.03*math.cos(a*D),.03*math.sin(a*D),-.008),(R*math.cos(a*D),R*math.sin(a*D),0)],.0065,8)
    N.build(name+'whm',parent=C.wh,smooth=50); C.wh.rotation_quaternion=C.wq; B=Builder(); B.tube('black67',[(.670,.40,.467),(.90,.40,.375)],.024,12); B.build(name+'col',parent=root)
    # mirror with a bunch of grapes hanging from it
    B=Builder(); z=1.10; B.tube('chrome',[(WSC(z)-.01,.12,z+.02),(WSC(z)-.07,.12,z-.005)],.006,8); soft(B,'chrome',(.018,.20,.050),(WSC(z)-.080,.12,z-.012),(0,-8,0),.010); B.build(name+'mir',parent=root)
    C.hang=empty(name+'hg',root); C.hang.rotation_mode='QUATERNION'; C.hang.location=(WSC(z)-.082,.12,z-.035); r=np.random.default_rng(2); pts=[]
    for k,(n,rad) in enumerate(((5,.020),(6,.024),(5,.020),(3,.012),(1,0))):
        for i in range(n): a=6.283*i/n+k*.7; pts.append((rad*math.cos(a),rad*math.sin(a),-.060-.0165*k+r.normal(0,.002)))
    g=fx.Bits(name+'hgb',[gk.grape()],[0]*len(pts),r.uniform(1.0,1.15,len(pts)),('grapem','scar'),smooth=True,blur=False); q=r.normal(size=(len(pts),4)); q/=np.linalg.norm(q,axis=1)[:,None]; NOW.main=True; g.set(np.array(pts),q); g.o.parent=C.hang; N=Builder(); N.tube('stem',[(0,0,0),(0,0,-.055)],.0016,6); gk.leaf(N,(0,.004,-.045),.4,.045,r); N.build(name+'hgl',parent=C.hang)
def wheels(name,root,C):
    C.w=[]
    for x in (XF,XB):
        for s in (1,-1):
            e=empty(f'{name}w{x}{s}',root); e.location=(x,s*.655,WR-FL); N=Builder(); k=s
            pf=[(.160,-.075),(.255,-.082),(.280,-.070),(.289,-.050),(.290,0),(.289,.050),(.280,.070),(.262,.081)]; N.lathe('tyre',pf,axis='y',seg=72); N.lathe('wwall' ,[(.262,.081*k),(.235,.0835*k),(.205,.0825*k)][::k],axis='y',seg=72); N.lathe('tyre',[(.205,.0825*k),(.178,.078*k)][::k],axis='y',seg=72)
            N.lathe('cream',[(.178,.078*k),(.172,.070*k),(.150,.060*k),(.120,.062*k)][::k],axis='y',seg=60); N.lathe('chrome',[(.122,.060*k),(.120,.074*k),(.095,.090*k),(.045,.099*k),(.040,.105*k),(.0,.108*k)][::k],axis='y',seg=60); N.cyl('under',.15,.10,(0,0,0),'y',40); N.box('steel',(.012,.006,.024),(.150,.066*k,0),bevel=.002)
            for q in range(30): a=q*12*D; [N.box('under',(.004,.020,.006),(.2895*math.cos(a),y,.2895*math.sin(a)),(0,-q*12,0)) for y in (-.05,-.018,.018,.05)]
            N.build(f'{name}wm{x}{s}',parent=e,smooth=40); C.w.append(e)
        B=Builder()
        for s in (1,-1):          # wheel housings, closed towards the cabin
            a=[(.357*math.cos(q*D),.357*math.sin(q*D)) for q in range(-10,191,8)]; grid(B,'under',[[(x+p,s*y,WR-FL+q) for y in (.562,.735)] for p,q in a]); grid(B,'under',[[(x+p*u,s*.563,WR-FL+q*u) for u in (0,.5,1)] for p,q in a]); grid(B,'carpet',[[(x+p*1.02,s*y,WR-FL+q*1.02) for y in (.553,.66)] for p,q in a]); grid(B,'carpet',[[(x+p*u*1.02,s*.553,WR-FL+q*u*1.02) for u in (0,.5,1)] for p,q in a])
        B.build(f'{name}wh{x}',parent=root,smooth=50)
def place(C,X,lane=0.,speed=1.,bob=0.,pitch=0.,steer=0.,kmh=50.,brake=0.,swing=0.):
    """X: how far down the road. pitch in degrees, nose down is positive"""
    C.root.location=(X,lane,FL+bob); C.root.rotation_euler=(0,pitch*D,0)
    for w in C.w: w.rotation_euler=(0,X/WR,0)
    C.wh.rotation_quaternion=C.wq@Quaternion((0,0,1),steer*D); C.needle.rotation_euler=((-130+kmh*1.55)*-D,18*D,0); C.pedal.location=(.665+.050*brake,.33,.20-.012*brake); C.hang.rotation_quaternion=Euler((0,-swing*D,0)).to_quaternion()
def board(at,r,name='board',m='boardy',L=2.05,parent=None):
    """surfboard"""
    B=Builder(); R=[]
    for u in np.linspace(-1,1,31): w=.255*(1-abs(u)**2.6)**.62*(1-.12*u); h=.030*(1-abs(u)**6)**.5+.002; z=.13*max(0,u)**3+.05*max(0,-u)**3; R.append([(u*L/2,w*math.copysign(abs(math.cos(a))**.8,math.cos(a)),z+h*math.sin(a)) for a in np.linspace(0,2*math.pi,24,endpoint=False)])
    B.loft(m,R); 
    for k,(a,b,c) in enumerate(((-.030,.030,'boardw'),(.045,.060,'boardr'),(-.060,-.045,'boardr'))): grid(B,c,[[(u*L/2,y,.13*max(0,u)**3+.05*max(0,-u)**3+.030*math.sqrt(max(0,1-(y/(.255*(1-abs(u)**2.6)**.62*(1-.12*u)+1e-6))**2))*(1-abs(u)**6)**.5+.0032) for y in np.linspace(a,b,4)] for u in np.linspace(-.93,.93,40)])
    o=B.build(name,parent=parent,smooth=60); o.location=at; o.rotation_euler=[a*D for a in r]; return o
def rack(C,name):
    B=Builder()
    for x in (-.62,.18): B.tube('chrome',[(x,.10,ZR+.055),(x,.10,ZR+.085),(x,.58,ZR+.085),(x,.60,ZR+.040)],.010,8); B.tube('black67',[(x+.0,.12,ZR+.092),(x,.14,ZR+.150),(x,.36,ZR+.170),(x,.56,ZR+.150),(x,.58,ZR+.092)],.007,6)
    B.build(name+'rk',parent=C.root); board((-.22,.35,ZR+.120),(0,0,0),name+'sb',parent=C.root)
# ---------------------------------------------------------------- pin, remote
def pin(name='pin',H=.74):
    root=empty(name); B=Builder(); R=.165; zc=H-R; a0=math.asin(R/zc)          # ball on a cone that just touches it
    pr=[(0,0)]+[(u*R*math.cos(a0),u*(zc-R*math.sin(a0))) for u in (.04,.3,.6,.9)]+[(R*math.cos(a),zc+R*math.sin(a)) for a in np.linspace(-a0,math.pi/2,18)]; pr[-1]=(0,H); B.lathe('pinred',pr,seg=64)
    for s in (0,180):
        with B.at((0,0,zc),(0,0,s)): B.lathe('pinw',[(.080,.142),(.078,.152),(.05,.162),(0,.168)],axis='x',seg=48)
    B.build(name+'m',parent=root,smooth=60); B=Builder()
    for a,b in ((.0,.05),(.22,.27),(.42,.45)): B.lathe('pinred',[(a,.004),(b,.004)],seg=80)
    B.build(name+'r',parent=root); return root
def remote(name='rem'):
    """little box with one big switch"""
    root=empty(name); root.rotation_mode='QUATERNION'; B=Builder(); B.box('pinw',(.115,.165,.034),(0,0,0),bevel=.012,seg=4); B.box('black67',(.095,.145,.004),(0,0,.0165),bevel=.0015); B.text('num47','GPS',.052,(-.018,0,.0190),(0,0,-90),h=.0006,font=FONT); B.cyl('chrome',.015,.008,(.026,-.030,.020),'z',28,.002); B.tube('steel',[(.045,.055,.010),(.115,.060,.012)],.0035,8)
    B.build(name+'b',parent=root,smooth=40); r=type('R',(),{})(); r.root=root; r.sw=empty(name+'s',root); r.sw.location=(.026,-.030,.022); N=Builder(); N.lathe('chrome',[(.0045,0),(.0055,.020),(.0085,.030),(.0085,.036),(0,.040)],seg=20); N.build(name+'sm',parent=r.sw,smooth=50); r.l=[]
    for m in ('ledr','ledg'): N=Builder(); N.cyl(m,.0085,.006,(.026,.034,.020),'z',20,.002); r.l.append(N.build(name+m,parent=root))
    return r
def setrem(r,pos,q,on): r.root.location=pos; r.root.rotation_quaternion=q; r.sw.rotation_euler=(0,lerp(28,-28,on)*D,0); show(r.l[0],on<.5); show(r.l[1],on>=.5)
# ---------------------------------------------------------------- the driver
class Driver(gk.Bear):
    """the bear with legs that can sit. seat: where the hips are in the car"""
    def __init__(s,k=2.15,name='bear',car=None):
        super().__init__(k,name,headset=False); s.leg=[]; s.car=car
        for j in (-1,1):
            e=empty(f'{name}lg{j}',s.root); e.location=(0,j*.031,s.HIP)
            for n in (f'{name}l{j}',f'{name}l{j}_f',f'{name}f{j}',f'{name}f{j}_f'): o=bpy.data.objects[n]; o.parent=e; o.location=(0,-j*.031,-s.HIP)
            s.leg.append(e)
        B=Builder()          # sunglasses pushed up on the forehead
        for j in (-1,1):
            with B.at((.034,j*.0255,.0985),(0,-46,0)): B.cyl('arm47',.0175,.0045,(0,0,0),'x',36,.0015); B.cyl('lens',.0155,.0030,(.0016,0,0),'x',36,.001)
            B.tube('arm47',[(.030,j*.0420,.0965),(.012,j*.0600,.0860),(-.014,j*.0675,.0700)],.0016,6)
        B.tube('arm47',[(.041,-.0085,.0985),(.044,0,.1005),(.041,.0085,.0985)],.0018,6); B.build(name+'sg',parent=s.head,smooth=50)
    def sit(s,X=(0,0,0),hip=(.33,.40,.285),legs=(-88,-88),kick=(0,0),**k):
        """X: where the car's floor is in the world. All other places are world places, as in Bear.pose"""
        p=V(X)+V(hip)-V((0,0,s.HIP*s.k)); s.pose(p,**k)
        for i,(e,a) in enumerate(zip(s.leg,legs)): e.rotation_euler=(0,a*D,0); j=(-1,1)[i]; e.location=(kick[i],j*.031,s.HIP)
# ---------------------------------------------------------------- dust in the air
class Motes:
    """bits hanging in the cabin air. They go with the car and only stir a little"""
    def __init__(s,n=330,box=((-1.15,.70),(-.60,.62),(.30,1.12)),size=(.0016,.0040),seed=3):
        r=np.random.default_rng(seed); b=np.array(box); s.p=b[:,0]+(b[:,1]-b[:,0])*r.random((n,3)); s.r=r.random((n,6)); s.b=fx.Bits('motes',[fx.ball(1)],[0]*n,r.uniform(*size,n),('mote',),smooth=True,blur=False)
    def at(s,X,t,d=None):
        r=s.r*6.283; p=s.p+np.c_[.014*np.sin(t*(.5+s.r[:,3])+r[:,0]),.014*np.sin(t*(.5+s.r[:,4])+r[:,1]),.012*np.sin(t*(.4+s.r[:,5])+r[:,2])-.006*t]; on=np.ones(len(p))
        if d is not None:          # under the drone the air goes down, so bits there would not hang
            q=p-np.array(d); on=((np.hypot(q[:,0],q[:,1])>.19)|(q[:,2]>.10)).astype(float)
        s.b.o.location=X; s.b.set(p,None,None,None,on)
@mat
def mote(): return mats.tint('mote',(1.,.90,.68),2.6)
# ---------------------------------------------------------------- coast road
def palm(name,H,seed):
    r=np.random.default_rng(seed); B=Builder(); lx,ly=r.normal(0,.6,2); pts=[(lx*(u**1.8),ly*(u**1.8),H*u-.1*(u==0)) for u in np.linspace(0,1,9)]; B.tube('palmb',pts,[.17,.13,.115,.105,.10,.095,.09,.085,.10],9); top=V(pts[-1])
    for i in range(19):
        a=6.283*i/19*2.4+r.normal(0,.12); e=r.uniform(-.35,1.05); L=r.uniform(1.7,2.3); n=26; p=top.copy(); d=V((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e))); c=[]
        for k in range(n): c.append((p.copy(),d.copy())); p+=d*L/n; d=(d+V((0,0,-.085))).normalized()
        B.tube('palmg',[q for q,_ in c[::5]]+[c[-1][0]],[.018,.013,.009,.006,.004,.003],5); v=[];f=[]
        for k in range(2,n):
            q,dd=c[k]; sd=dd.cross(V((0,0,1))).normalized(); w=.50*math.sin(math.pi*min(1,(k+2)/(n+1)))**.6*r.uniform(.85,1.1)
            for s in (-1,1): o=len(v); t=q+sd*s*w+dd*w*.55+V((0,0,-.35*w-.10*r.random())); v+=[tuple(q-dd*.020),tuple(q+dd*.020),tuple(q.lerp(t,.55)+dd*.018+V((0,0,.02))),tuple(t),tuple(q.lerp(t,.55)-dd*.018+V((0,0,.02)))]; f+=[(o,o+1,o+2,o+4),(o+4,o+2,o+3)]
        B.add('palmg',v,f)
    return B.build(name,smooth=60)
def parasol(name,m1,m2):
    B=Builder(); B.cyl('boardw',.022,2.2,(0,0,1.1),seg=10); n=8
    with B.at((0,0,2.05),(9,0,0)):
        for i in range(n):
            a,b=6.283*i/n,6.283*(i+1)/n; P=[[(1.15*u*math.cos(lerp(a,b,w)),1.15*u*math.sin(lerp(a,b,w)),.34*(1-u**1.7)-.02) for w in np.linspace(0,1,5)] for u in np.linspace(.01,1,7)]; grid(B,(m1,m2)[i%2],P); grid(B,(m1,m2)[i%2],P,flip=True)
    return B.build(name,smooth=25)
def coast(sun=(-62,40),X0=-170,X1=420,clouds='fair',**k):
    """two lanes along the sea. The car drives on y=0 towards +x, the other lane is on y=LANE, the sea is on the left"""
    world.sky(sun,1.0,clouds=clouds,**k); g=world.grid; r=np.random.default_rng(5); y0,y1=-1.95,LANE+1.95
    world.plane('road',-900,1500,y0,y1,mats.ground('road','asphalt',tint=(1.05,1.02,.98))); world.plane('edge1',-900,1500,y0+.18,y0+.30,'paintline',.002); world.plane('edge2',-900,1500,y1-.30,y1-.18,'paintline',.002); B=Builder()
    for x in np.arange(X0-60,X1+260,6.5): B.add('paintline',[(x,LANE/2-.07,.002),(x+3.,LANE/2-.07,.002),(x+3.,LANE/2+.07,.002),(x,LANE/2+.07,.002)],[(0,1,2,3)])
    B.build('dashes')
    # sea side: kerb, low white wall with gaps, beach
    B=Builder(); B.box('kerb',(X1-X0+300,.24,.16),((X0+X1)/2,y1+.12,.06)); B.build('kerb'); world.plane('prom',X0-150,X1+250,y1+.24,y1+2.6,mats.get('paving'),.135); W=y1+2.75; B=Builder()
    B.box('wallw',(X1-X0+300,.20,.10),((X0+X1)/2,W,.72)); B.box('wallw',(X1-X0+300,.24,.16),((X0+X1)/2,W,.20)); B.build('wall1'); B=Builder(); B.box('wallw',(.26,.26,.80),(0,0,.52),bevel=.02); B.box('wallw',(.32,.32,.06),(0,0,.93),bevel=.02); p=B.build('post'); B=Builder()
    B.lathe('wallw',[(.055,.28),(.075,.32),(.050,.37),(.085,.46),(.060,.57),(.048,.63),(.060,.68)],seg=14); b=B.build('bal'); X=np.arange(X0-100,X1+200,4.); scatter('posts',[p],np.c_[X,np.full(len(X),W),np.zeros(len(X))],yaw=0,scale=1.); X=np.array([x+q for x in np.arange(X0-60,X1+100,4.) for q in np.arange(.42,3.8,.35)]); scatter('bals',[b],np.c_[X,np.full(len(X),W),np.zeros(len(X))],yaw=0,scale=1.)
    n,m=150,30; Y=np.linspace(W,40,m); XX=np.linspace(-900,1500,n); v=np.array([(x,y,-.55-.95*((y-W)/(40-W))**1.3) for y in Y for x in XX]); f=np.array([(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(m-1) for i in range(n-1)]); obj('beach',mesh('beach',v,f,mats.ground('beach','sand',tint=(1.22,1.12,.98)),smooth=1)); world.plane('sea',-6000,6000,30,9000,'seam',-1.22)
    PM=[palm(f'palm{i}',h,i) for i,h in enumerate((5.2,6.2,7.0,5.7))]; X=np.arange(X0-60,X1+220,7.8); n=len(X); a=np.c_[X+r.normal(0,1.,n),np.full(n,y1+1.35)+r.normal(0,.15,n),np.full(n,.1)]; keep=r.random(n)<.8; a=a[keep]; m=150; b=np.c_[r.uniform(X0-100,X1+300,m),r.uniform(-34,-8.5,m),np.zeros(m)-.1]; q=np.concatenate([a,b]); scatter('palms',PM,q,scale=r.uniform(.8,1.12,len(q)),tilt=.05)
    U=[parasol('ps0','para1','para2'),parasol('ps1','boardy','para2'),parasol('ps2','sea1','para2')]; m=90; q=np.c_[r.uniform(X0-60,X1+250,m),r.uniform(W+5,26,m)]; scatter('parasols',U,np.c_[q,-.60-.95*((q[:,1]-W)/(40-W))**1.3],scale=r.uniform(.9,1.1,m),tilt=.05); S=[board((0,0,0),(0,0,0),f'bd{i}',c) for i,c in enumerate(('boardr','boardw','sea1'))]
    for o in S: o.data.transform(Matrix.Translation((0,0,.85))@Matrix.Rotation(-90*D,4,'Y')); o.rotation_euler=(0,0,0)
    m=46; q=np.c_[r.uniform(X0-60,X1+250,m),r.uniform(W+2.5,20,m)]; scatter('boards',S,np.c_[q,-.58-.95*((q[:,1]-W)/(40-W))**1.3],scale=1.,tilt=.12)
    # land side: sandy shoulder, grass, bushes, low hills
    world.plane('land',-3000,3500,-3000,y0+.02,mats.ground('land','sand',tint=(1.02,.94,.76)),-.02); kp=lambda x,y:r.random(len(x))<np.clip((y0-.5-y)/2.2,.10,1); world.grass('gr1',g(X0,X1+60,-9,y0-.35,.62,.5,1,keep=kp),h=.20,size=.34,n=170,dry=.62,seed=2,w=.0035); world.grass('gr2',g(X0-80,X1+160,-30,-9,1.6,.5,3),h=.42,size=.9,n=200,dry=.6,seed=4,w=.008); m=420; P_=[world.tree(f'bsh{i}',2.2,20+i,4200,.13,.97,'leafg',.60) for i in range(3)]; scatter('bushes',P_,np.c_[r.uniform(X0-100,X1+300,m),-12-28*r.random(m)**.7,np.zeros(m)-.1],scale=r.uniform(.5,1.4,m)); mh=mats.flat('hillc',(.115,.125,.065),1); mats.REG['hillc']=lambda:mh
    # hills only on the land side and far across the bay
    for nm,R0,h0,a0,a1,sd in (('hl1',420,60,150,390,1),('hl2',1500,210,120,420,2),('hl3',5200,330,-20,62,3),('hl4',5200,260,128,200,4)):
        q=np.random.default_rng(sd); n=200; a=np.radians(np.linspace(a0,a1,n)); y=sum(np.sin(a*k+q.random()*6.28)*q.random()/k**.7 for k in (3,5,8,13,21,34)); y=(y-y.min())/(y.max()-y.min()); e=np.sin(np.linspace(0,math.pi,n))**.35; w=np.concatenate([np.c_[R0*np.cos(a)+100,R0*np.sin(a),np.full(n,-3.)],np.c_[R0*1.35*np.cos(a)+100,R0*1.35*np.sin(a),h0*(.25+.75*y)*e]]); obj(nm,mesh(nm,w,[(i,i+1,n+i+1,n+i) for i in range(n-1)],'hillc',smooth=1))
# ---------------------------------------------------------------- flights
class Cabin:
    """one flight from the simulator, as seen from the car. Mirrored left to right, so that the drone keeps to the empty seat's side"""
    def __init__(s,f):
        A=np.load(f'{HERE}/data/{f}.npz')['P']; s.t=A[:,0]; x=np.clip(A[:,1]-A[:,34],-1.131,.736); s.p=np.c_[x,A[:,2],-A[:,3]]; q=A[:,4:8]*[1,-1,-1,1]; q/=np.linalg.norm(q,axis=1)[:,None]
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0: q[i]*=-1
        s.q=q; s.v=A[:,35]; s.X=np.r_[0,np.cumsum(np.diff(s.t)*(s.v[1:]+s.v[:-1])/2)]; s.a=np.cumsum(A[:,30:34]*2*math.pi*.01,0)*np.array([-1,-1,1,1]); s.rps=A[:,30:34]; s.acc=A[:,36]
    def __call__(s,t):
        i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); f=cl((t-s.t[i])/(s.t[i+1]-s.t[i])); m=lambda A:A[i]*(1-f)+A[i+1]*f; q=m(s.q); return V(m(s.p)),Quaternion(q/np.linalg.norm(q)),list(m(s.a))
    def x(s,t): return float(np.interp(t,s.t,s.X))
    def kmh(s,t): return float(np.interp(t,s.t,s.v))*3.6
