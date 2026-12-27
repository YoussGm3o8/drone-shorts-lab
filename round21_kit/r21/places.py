"""Ready places. Each builds ground, dressing and light, then call world.haze() at the very end. The action happens near (0,0), along +y (north)."""
import bpy, math, numpy as np
from mathutils import Vector as V, Euler
from . import mats, geo, world, fx
from .mats import T, new, mat
from .geo import Builder, mesh, obj, scatter
from .film import NOW
R=np.random.default_rng
def rough(name,x0,x1,y0,y1,n,m,h=1.,scale=20.,seed=0,flat=None,z=0.):
    """uneven land. flat(x,y) -> 0 where it must stay level, 1 where it may roll"""
    r=R(seed); X,Y=np.meshgrid(np.linspace(x0,x1,n),np.linspace(y0,y1,n)); Z=np.zeros_like(X)
    for i in range(26): k=2**(i/5.)/scale; a=r.random()*6.283; Z+=np.sin((X*np.cos(a)+Y*np.sin(a))*k*2.2+r.random()*6.283)/(1+i*.55)
    Z=Z*h*.3
    if flat is not None: Z=Z*flat(X,Y)
    i=np.arange(n*n).reshape(n,n); f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); return obj(name,mesh(name,np.c_[X.ravel(),Y.ravel(),Z.ravel()+z],f,m,smooth=1))
def far(name='tree line',lo=90,hi=170,n=420,H=(7,13),seed=4,arc=(0,360),kind='leafg',**k):
    r=R(seed); a=np.radians(r.uniform(*arc,n)); d=r.uniform(lo,hi,n); return world.trees(name.replace(' ','_'),np.c_[d*np.cos(a),d*np.sin(a),np.zeros(n)],H,seed=seed,m=kind,**k)
    P=[world.tree(f'{name[:4]}_b{i}',2.6,seed*3+i,5000,.16,.96,kind,.62) for i in range(3)]; m=n*2; a=np.radians(r.uniform(*arc,m)); d=r.uniform(lo*.95,hi,m); scatter('bushes',P,np.c_[d*np.cos(a),d*np.sin(a),np.zeros(m)],scale=r.uniform(.6,1.7,m))
def hills(color=(.05,.065,.045),R1=700,h=55,seed=0): m=mats.flat('hills',color,1); world.hill('h1',R1,h,m,seed); world.hill('h2',R1*2.2,h*2.6,m,seed+1)
def airstrip(sun=(75,10),clouds='golden',wet=0.,width=11.,kind='asphalt',green=True,line=True,grassr=(26,70),dust=1.6,**k):
    """an old runway with worn paint, long grass, a tree line and hills"""
    world.sky(sun,dust,clouds=clouds,**k); w=width/2; world.plane('road',-w,w,-300,300,mats.ground('road',kind,wet=wet)); world.plane('soil',-1500,1500,-1500,1500,mats.ground('soil','dirt',wet=wet*.6),-.035)
    if line:
        for x in (-w+.35,w-.35): world.plane('edge',x-.07,x+.07,-300,300,'paintline',.002)
        for y in range(-120,240,12): world.plane('dash',-.08,.08,y,y+5,'paintline',.002)
    kp=lambda x,y:np.abs(x)>w+.12; g=world.grid; a,b=grassr
    P=np.concatenate([g(-w-7,w+7,-14,a,.34,keep=kp),g(-w-26,w+26,-14,b,.9,.5,1,keep=lambda x,y:(np.abs(x)>w+.4)&((np.abs(x)>w+6.5)|(y>a-1)))]); world.grass('gr',P,h=.17,n=380,dry=.35 if green else .85)
    r=R(5); n=900; x=(w-.0+r.exponential(.10,n))*r.choice([-1,1],n); world.grass('tuft',np.c_[x,r.uniform(-10,40,n),np.zeros(n)],h=.10,size=.22,n=60,dry=.6,seed=3)
    far(); hills(); fx.mats.REG  # noqa
def desert(sun=(60,28),clouds=None,**k):
    """sand, rocks, dry tufts and red mesas"""
    world.sky(sun,2.2,clouds=clouds,**k); fl=lambda x,y:np.clip((np.hypot(x,y)-9)/40,0,1); rough('sand',-120,120,-60,240,200,mats.ground('sand','sand'),2.2,45,3,fl); world.plane('sand2',-3000,3000,-3000,3000,'sand',-1.6); rocks('rk',500,(.05,.5),(8,90),7,'desertrock'); rocks('pb',2600,(.012,.05),(0,16),8,'desertrock'); r=R(9); n=420; a=r.random(n)*6.283; d=r.uniform(6,60,n); world.grass('dry',np.c_[d*np.cos(a),d*np.sin(a),np.zeros(n)],h=.24,size=.3,n=110,dry=1.,w=.002)
    for i in range(9): mesa(f'mesa{i}',(r.uniform(-900,900),r.uniform(450,1300),-6),r.uniform(60,190),r.uniform(60,150),i)
def mesa(name,at,rad,h,seed=0):
    r=R(seed); n=96; a=np.linspace(0,2*np.pi,n,endpoint=False); w=1+sum(np.sin(a*k+r.random()*6.28)*.18/k**.6 for k in (2,3,5,9,17,31)); S=[]
    for z,q in ((0,1.75),(.35,1.22),(.42,1.06),(.62,1.03),(.66,.98),(.97,.95),(1,.90),(1.0,.0)): j=1+.02*r.normal(size=n); S.append(np.c_[np.cos(a)*rad*w*q*j,np.sin(a)*rad*w*q*j*.8,np.full(n,h*z)])
    v=np.concatenate(S); m=len(S); i=np.arange(m*n).reshape(m,n); k=np.roll(i,-1,1); f=np.stack([i[:-1],k[:-1],k[1:],i[1:]],-1).reshape(-1,4); o=obj(name,mesh(name,v,f,'redrock')); o.location=at; return o
@mat
def redrock():
    m,t=new('redrock'); p=t('NewGeometry').outputs['Position']; z=t('SeparateXYZ',Vector=p).outputs[2]; n=t('Noise',Vector=t.scale(p,(.02,.02,.16)),Scale=1.,Detail=6.).outputs[0]; c=t.mix((.36,.13,.06,1),(.55,.29,.16,1),t.ramp(n,.35,.65)); b=t('Bump',Strength=1.,Distance=9.,Height=n); t.out(t.bsdf(Base_Color=c,Roughness=.95,Normal=b)); return m
@mat
def desertrock(): return mats.paint('desertrock',(.30,.19,.12),.9,wear=.2,dust=.8,scuff=.1,edge=0,size=.6,dustc=(.50,.36,.22))
@mat
def greyrock(): return mats.paint('greyrock',(.20,.19,.18),.9,wear=.2,dust=.5,scuff=.1,edge=0,size=.6)
def rocks(name,n,size,ring,seed=1,m='greyrock',z=None):
    r=R(seed); P=[]
    for i,(v,f,_) in enumerate(fx.chips(6,seed,.6,16)):
        b=Builder(); b.add(m,v,f); o=b.build(f'{name}{i}',smooth=180); s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=1; P.append(o)
    a=r.random(n)*6.283; d=ring[0]+(ring[1]-ring[0])*r.random(n)**.7; p=np.c_[d*np.cos(a),d*np.sin(a),np.zeros(n)]; return scatter(name,P,p,scale=size[0]*(size[1]/size[0])**(r.random(n)**2),tilt=.3)
def snowfield(sun=(110,9),clouds='golden',road=False,forest=True,**k):
    """snow with a white forest"""
    world.sky(sun,1.2,clouds=clouds,**k); rough('snow',-150,150,-80,260,220,mats.ground('snow','snow'),1.5,40,2,lambda x,y:np.clip((np.abs(x)-5)/30,0,1)); world.plane('snow2',-3000,3000,-3000,3000,'snow',-1.2)
    if forest:
        r=R(6); n=520; a=np.radians(r.uniform(0,360,n)); d=r.uniform(38,190,n); P=[fir(f'fir{i}',10,i) for i in range(4)]; scatter('firs',P,np.c_[d*np.cos(a),d*np.sin(a),np.zeros(n)-.2],scale=r.uniform(.6,1.4,n))
    world.hill('h1',900,130,mats.flat('hills',(.42,.46,.52),1),3)
@mat
def firg():
    m,t=new('firg'); up=t('SeparateXYZ',Vector=t('NewGeometry').outputs['Normal']).outputs[2]; g=t('NewGeometry').outputs['Random Per Island']; k=t.ramp(t.m('ADD',up,t.m('MULTIPLY',g,.5)),.45,.85); t.out(t.bsdf(Base_Color=t.mix((.018,.034,.016,1),(.80,.83,.88,1),k),Roughness=.85)); return m
def fir(name,H=10,seed=0):
    r=R(seed); B=Builder(); B.lathe('bark',[(H*.018,-.3),(H*.014,H*.4),(.01,H*.97)],seg=8); V_=[];F=[];o=0
    for i in range(46):
        u=(i+.5)/46; z=H*(.10+.88*u); L=H*.23*(1-u)**.85+.10; nb=int(11-5*u)
        for b in range(nb):
            a=6.283*(b+r.random())/nb; dx,dy=math.cos(a),math.sin(a); w=L*.34; dr=L*(.42+.12*r.random()); P=[(0,0,0),(dx*L*.55-dy*w*.5,dy*L*.55+dx*w*.5,-dr*.45),(dx*L,dy*L,-dr),(dx*L*.55+dy*w*.5,dy*L*.55-dx*w*.5,-dr*.45)]; V_+=[(p[0],p[1],p[2]+z) for p in P]; F.append((o,o+1,o+2)); F.append((o,o+2,o+3)); o+=4
    B.add('firg',V_,F); return B.build(name,smooth=10)
def street(sun=(80,16),clouds='golden',night=False,wet=.0,length=240,width=13.,seed=2,**k):
    """a city street running north, buildings both sides"""
    if night: nightsky(**k)
    else: world.sky(sun,1.8,clouds=clouds,**k)
    w=width/2; world.plane('road',-w,w,-60,length,mats.ground('road','asphalt',wet=wet)); world.plane('soil',-900,900,-900,900,mats.ground('soil','concrete',wet=wet*.6),-.02); r=R(seed)
    for s in (-1,1):
        B=Builder(); B.box('kerb',(.22,length+60,.15),(s*(w+.11),length/2-30,.055),bevel=.03); B.build('kerb'); world.plane('walk',min(s*(w+.2),s*(w+3.4)),max(s*(w+.2),s*(w+3.4)),-60,length,mats.get('paving') ,.125); y=-60
        while y<length: L=r.uniform(12,24); building(f'b{s}{int(y)}',(s*(w+3.4),y+L/2,0),L-.3,r.uniform(9,16),int(r.integers(3,9)),s,int(r.integers(0,99)),night); y+=L
        for y in range(-40,int(length),24): lamp((s*(w+.7),y,.12),s,night)
    for y in range(-60,int(length),9): world.plane('dash',-.07,.07,y,y+3,'paintline',.002)
@mat
def kerb(): return mats.paint('kerb',(.44,.43,.41),.85,wear=.4,dust=.4,scuff=.5,edge=.01,under=(.55,.54,.52),under_metal=0,size=1.)
@mat
def paving():
    m,t=new('paving'); p=t('NewGeometry').outputs['Position']; b=t('Brick',{'offset':.5},Vector=p,Scale=1.,Mortar_Size=.012,Brick_Width=.6,Row_Height=.4); g=t.img('macro_c.png',t.scale(p,1/7.)).outputs[0]; c=t.mix(t.img('concrete_c.png',t.scale(p,1/4.)).outputs[0],(.06,.06,.055,1),t.m('MULTIPLY',b.outputs[1],.85)); c=t.mix(c,g,.35,'MULTIPLY'); t.out(t.bsdf(Base_Color=c,Roughness=.85,Normal=t('Bump',Strength=.7,Distance=.008,Height=t.m('SUBTRACT',1,b.outputs[1])))); return m
def lamp(at,s,on):
    B=Builder(); 
    with B.at(at): B.cyl('steel',.07,6.4,(0,0,3.2),seg=12,r2=.045); B.tube('steel',[(0,0,6.3),(-s*.5,0,6.75),(-s*1.6,0,6.9)],.04,8); B.box('black',(.62,.22,.10),(-s*1.75,0,6.88),bevel=.03); B.box('lampglow' if on else 'white',(.5,.16,.01),(-s*1.75,0,6.825))
    B.build('lamp')
    if on: l=bpy.data.lights.new('l','SPOT'); l.energy=1500; l.color=(1,.62,.28); l.spot_size=2.5; l.spot_blend=.8; l.shadow_soft_size=.15; o=obj('l',l); o.location=(at[0]-s*1.75,at[1],6.8)
@mat
def lampglow(): return mats.tint('lampglow',(1,.62,.28),40)
@mat
def window():
    m,t=new('window'); i=t('NewGeometry').outputs['Random Per Island']; p=t.bsdf(Base_Color=t.mix((.012,.016,.020,1),(.05,.05,.05,1),i),Roughness=.06); p.inputs['Specular IOR Level'].default_value=.9; t.out(p); return m
@mat
def windowlit():
    m,t=new('windowlit'); i=t('NewGeometry').outputs['Random Per Island']; z=t('Noise',Vector=t('NewGeometry').outputs['Position'],Scale=1.7,Detail=2.).outputs[0]; p=t.bsdf(Base_Color=(.012,.016,.02),Roughness=.06); p.inputs['Emission Color'].default_value=(1,.68,.36,1); t.set(p.inputs['Emission Color'],t.mix((1,.55,.24,1),(.80,.88,1,1),t.m('GREATER_THAN',t.m('FRACT',t.m('MULTIPLY',i,7.)),.75))); t.set(p.inputs['Emission Strength'],t.m('MULTIPLY',t.m('GREATER_THAN',i,.58),t.m('MULTIPLY',z,.42))); t.out(p); return m
def wallm(name,kind,tint):
    m,t=new(name); p=t('NewGeometry').outputs['Position']; k=1/mats.SIZE[kind]; c=t.img(kind+'_c.png',t.scale(p,k),box=True).outputs[0]; h=t.img(kind+'_h.png',t.scale(p,k),True,True).outputs[0]; g=t.img('macro_c.png',t.scale(p,(1/9.,1/9.,1/30.)),box=True).outputs[0]; c=t.mix(c,(*[x*.5 for x in tint],1),1,'MULTIPLY'); c=t.mix(c,g,.4,'MULTIPLY'); t.out(t.bsdf(Base_Color=c,Roughness=.9,Normal=t('Bump',Strength=.6,Distance=.006,Height=h))); return m
def building(name,at,L,D,fl,s,seed,night=False):
    """front along y, facing the street"""
    r=R(seed); H=4.0+fl*3.1; k=['brick','plaster','concrete','plaster'][seed%4]; tn=[(1,1,1),(1.0,.86,.68),(.9,.92,.95),(.95,.72,.6),(.75,.80,.84)][seed%5]; w=wallm(name+'w',k,tn); mats.REG[name+'w']=lambda:w; B=Builder(); W=name+'w'; gl='windowlit' if night else 'window'; x0=at[0]; f=lambda d:x0+s*d
    B.box(W,(D,L,H),(f(D/2+.25),at[1],H/2)); n=max(2,int(L/2.6)); p=L/n; pr=.25
    for i in range(n+1): B.box(W,(pr+.02,.55,H-4.0),(f(.13),at[1]-L/2+min(max(i*p,.28),L-.28),4+(H-4)/2),bevel=.01)
    for q in range(fl+1): z=4.0+q*3.1; B.box('kerb',(pr+.12,L,.32 if q else .5),(f(.10),at[1],z),bevel=.02)
    for q in range(fl):
        for i in range(n): B.box(gl,(.05,p-.60,1.9),(f(.22),at[1]-L/2+(i+.5)*p,4.0+q*3.1+1.42)); B.box('white',(.07,.05,1.9),(f(.19),at[1]-L/2+(i+.5)*p,4.0+q*3.1+1.42)); B.box(W,(pr,p-.5,.62),(f(.14),at[1]-L/2+(i+.5)*p,4.0+q*3.1+2.75)); B.box('kerb',(.34,p-.5,.08),(f(.12),at[1]-L/2+(i+.5)*p,4.0+q*3.1+.43),bevel=.01)
    m=max(1,int(L/5)); p=L/m
    for i in range(m): y=at[1]-L/2+(i+.5)*p; B.box(gl,(.05,p-.9,2.7),(f(.2),y,1.75)); B.box('black',(.10,p-.8,.12),(f(.16),y,3.15)); B.box('black',(.09,.07,2.7),(f(.17),y+.6,1.75)); B.box(W,(.25,.8,3.9),(f(.13),y-p/2+(.4 if i==0 else 0),1.95))
    B.box('kerb',(.5,L+.1,.35),(f(.15),at[1],H+.1),bevel=.03); return B.build(name,smooth=20)
def nightsky(moon=(200,38),strength=1.,color=(.018,.026,.050),glow=(.10,.065,.035)):
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes.clear(); t=T(w.node_tree); g=t('TexCoord').outputs['Generated']; z=t('SeparateXYZ',Vector=g).outputs[2]; st=t('Voronoi',Vector=g,Scale=260.).outputs[0]; c=t.mix((*glow,1),(*color,1),t.ramp(z,-.02,.35)); c=t.mix(c,(1.6,1.6,1.7,1),t.m('MULTIPLY',t.ramp(st,.045,.015),t.ramp(z,.1,.4))); t.set(t('OutputWorld').inputs[0],t('Background',Color=c,Strength=strength)); w['amb']=(.05,.042,.04); l=bpy.data.lights.new('sun','SUN'); l.energy=.22; l.color=(.62,.75,1); l.angle=.01; o=obj('sun',l); a,e=map(math.radians,moon); o.rotation_euler=V((-math.cos(a)*math.cos(e),-math.sin(a)*math.cos(e),-math.sin(e))).to_track_quat('-Z','Y').to_euler()
def hall(L=60,W=26,H=10,sun=(20,32),wet=.15,lights=True):
    """a big empty works hall: concrete floor, steel frames, dusty windows on both sides"""
    world.sky(sun,1.5,strength=.11,clouds=None); bpy.context.scene.world['amb']=(.10,.105,.11); world.plane('floor',-W/2,W/2,-12,L,mats.ground('floor','concrete',wet=wet)); w=wallm('hallw','plaster',(.9,.95,.92)); mats.REG['hallw']=lambda:w; B=Builder(); n=int((L+12)/6)
    for s in (-1,1):
        x=s*W/2; B.box('hallw',(.3,L+12,2.2),(x+s*.15,L/2-6,1.1)); B.box('hallw',(.3,L+12,H-7.2),(x+s*.15,L/2-6,7.2+(H-7.2)/2))
        for i in range(n+1):
            y=-12+i*6; B.box('steelg',(.30,.02,H),(x-s*.2,y-.1,H/2)); B.box('steelg',(.30,.02,H),(x-s*.2,y+.1,H/2)); B.box('steelg',(.02,.2,H),(x-s*.2,y,H/2)); B.box('hallw',(.3,.5,5),(x+s*.15,y,4.7))
            for j in range(1,6): B.box('steelg',(.05,.04,5.),(x+s*.1,y+j,4.7))
        for z in (3.2,4.2,5.2,6.2): B.box('steelg',(.05,L+12,.04),(x+s*.1,L/2-6,z))
    for y in (L,-12): B.box('hallw',(W,.3,H+3),(0,y,(H+3)/2))
    for i in range(n+1):
        y=-12+i*6; k=8
        for a in (-1,1): B.tube('steelg',[(a*W/2,y,H-.3),(0,y,H+1.6)],.07,6)
        B.tube('steelg',[(-W/2,y,H-.4),(W/2,y,H-.4)],.06,6)
        for j in range(-k,k): x=j*W/2/k; zz=lambda x:H-.3+1.9*(1-abs(x)/(W/2)); B.tube('steelg',[(x,y,H-.4),(x+W/4/k,y,zz(x+W/4/k)),(x+W/2/k,y,H-.4)][::1] if False else [(x,y,H-.4),(x+W/4/k,y,zz(x+W/4/k))],.03,5); B.tube('steelg',[(x+W/4/k,y,zz(x+W/4/k)),(x+W/2/k,y,H-.4)],.03,5)
    for a in (-1,1): B.add('roofm',[(a*W/2,-12,H-.1),(a*W/2,L,H-.1),(0,L,H+1.9),(0,-12,H+1.9)],[(0,1,2,3)])
    B.build('hall',smooth=20)
    if lights:
        for y in range(-6,L,12): l=bpy.data.lights.new('l','AREA'); l.shape='RECTANGLE'; l.size=2.4; l.size_y=.5; l.energy=260; l.color=(1,.95,.86); o=obj('l',l); o.location=(0,y,H-.7); b=Builder(); b.box('lampw',(2.4,.5,.04),(0,y,H-.66)); b.build('lw')
@mat
def lampw(): return mats.tint('lampw',(1,.95,.86),9)
@mat
def steelg(): return mats.paint('steelg',(.17,.22,.20),.55,wear=.5,dust=.5,scuff=.4,under=(.20,.09,.04),under_metal=0,edge=0,size=1.)
@mat
def roofm(): return mats.flat('roofm',(.20,.19,.17),.9)
class Water:
    """a patch of sea or lake that is fixed in place, so it never swims. at(t) moves it, h(x,y,t) gives the level for floating things"""
    def __init__(s,wave=.18,wind=60,size=400,near=(0,0),fine=.09,rad=30,color=(.010,.040,.045),n=46,seed=1,clear=.0,foam=.0):
        r=R(seed); s.t=0; L=np.geomspace(.55,max(3,wave*40),n); s.k=2*np.pi/L; a=np.radians(wind)+r.normal(0,.55,n); s.d=np.c_[np.cos(a),np.sin(a)]; A=L**1.15*np.exp(-(L/(max(3,wave*40)*.6))**2); s.A=A/np.sqrt((A*A).sum()/2)*wave/2.2; s.w=np.sqrt(9.81*s.k); s.p=r.random(n)*6.283
        g=np.arange(-rad,rad+fine,fine); e=[]; x=rad; st=fine
        while x<size: st*=1.16; x+=st; e.append(x)
        e=np.array(e); g=np.r_[-e[::-1],g,e]; X,Y=np.meshgrid(g+near[0],g+near[1]); s.xy=np.c_[X.ravel(),Y.ravel()].astype(np.float32); m=len(g); i=np.arange(m*m).reshape(m,m); f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); s.cell=np.maximum(np.abs(X-near[0]),np.abs(Y-near[1])).ravel(); s.o=obj('water',mesh('water',np.c_[s.xy,np.zeros(len(s.xy))],f,s.mat(color,clear,foam),smooth=1)); s.sp=np.maximum(fine,(s.cell-rad)*.16); s.o.cycles.use_motion_blur=False
    def mat(s,color,clear,foam):
        m,t=new('water'); p=t('NewGeometry').outputs['Position']; s.n1=t('Noise',{'noise_dimensions':'4D'},Vector=t.scale(p,(1,1,0)),Scale=5.,Detail=5.,Roughness=.6); s.n2=t('Noise',{'noise_dimensions':'4D'},Vector=t.scale(p,(1,1,0)),Scale=1.3,Detail=3.); cd=t('CameraData').outputs['View Distance']; h=t.m('ADD',t.m('MULTIPLY',s.n1.outputs[0],.35),s.n2.outputs[0]); b=t('Bump',Strength=t.ramp(cd,120,4,.25,.8),Distance=.05,Height=h); g=t.bsdf(Base_Color=color,Roughness=t.ramp(cd,3,200,.03,.22),IOR=1.33,Normal=b); g.inputs['Specular IOR Level'].default_value=.5
        if clear: g.inputs['Transmission Weight'].default_value=clear
        z=t('SeparateXYZ',Vector=p).outputs[2]
        if foam: fo=t.m('MULTIPLY',t.ramp(z,foam*.55,foam),t.ramp(s.n1.outputs[0],.45,.62)); g=t('MixShader',i0=fo,i1=g,i2=t('BsdfDiffuse',Color=(.75,.8,.82)))
        t.out(g); return m
    def h(s,x,y,t): return float((s.A*np.cos(s.k*(s.d[:,0]*x+s.d[:,1]*y)-s.w*t+s.p)).sum())
    def at(s,t):
        if not NOW.main: return
        z=np.zeros(len(s.xy),np.float32); dx=np.zeros_like(z); dy=np.zeros_like(z)
        for a,k,d,w,p in zip(s.A,s.k,s.d,s.w,s.p):
            lam=6.283/k; q=np.nonzero(s.sp<lam*.35)[0] if lam*.35<s.sp.max() else slice(None); f=(s.xy[q]@(d*k).astype(np.float32))-np.float32(w*t-p); c=np.cos(f)*np.float32(a); z[q]+=c; sn=np.sin(f)*np.float32(a*.8); dx[q]-=sn*d[0]; dy[q]-=sn*d[1]
        me=s.o.data; me.vertices.foreach_set('co',np.c_[s.xy[:,0]+dx,s.xy[:,1]+dy,z].astype(np.float32).ravel()); me.update()
        for n in (s.n1,s.n2): n.inputs['W'].default_value=t*.55
def sea(sun=(80,9),clouds='golden',wave=.25,land=True,**k):
    world.sky(sun,1.6,clouds=clouds); w=Water(wave=wave,**k); world.plane('deep',-9000,9000,-9000,9000,mats.flat('deep',(.012,.035,.045),.12),-1.2)
    if land: hills((.045,.055,.05),2600,130,5)
    return w
