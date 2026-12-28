"""Can a Drone Outrun a Train?  y=0 is the end of the tunnel, the train and the drone go towards +y"""
from r22lib import *
from r21 import world
F=Film('train',exposure=0.); F.gr.update(contrast=1.0,sat=1.08,glow=.10)
EXIT=dict(train_stock=129.7,train_speed=129.8,train_lean=134.2); L={k:Log(k) for k in EXIT}; HIT={'train_stock':5.362,'train_speed':7.392}
def ty(k,T): c=L[k].ch['x']; return (c[110]+(T/L[k].dt-110)*27.8*L[k].dt)-EXIT[k]          # front of the train: 100 km/h, all the way
def vis(o): return o
@mat
def tsoot(): return places.wallm('tsoot','brick',(.62,.50,.44))
@mat
def tconc(): return places.wallm('tconc','concrete',(.80,.78,.72))
@mat
def stone2(): return places.wallm('stone2','concrete',(1.0,.94,.84))
@mat
def railm(): return mats.paint('railm',(.42,.40,.38),.22,metal=1,wear=.2,dust=.12,scuff=.4,edge=0,size=.6)
@mat
def rusty(): return mats.paint('rusty',(.16,.07,.035),.8,wear=.3,dust=.4,scuff=.5,edge=0,size=.4)
@mat
def loco_y(): return mats.paint('loco_y',(.75,.42,.008),.32,coat=.3,wear=.5,dust=.55,scuff=.9,under=(.10,.06,.04),under_metal=0,size=1.1,edge=.01)
@mat
def loco_b(): return mats.paint('loco_b',(.012,.055,.16),.3,coat=.3,wear=.4,dust=.5,scuff=.8,under=(.2,.12,.08),under_metal=0,size=1.2,edge=.01)
@mat
def loco_k(): return mats.paint('loco_k',(.014,.014,.016),.4,wear=.4,dust=.5,scuff=.8,under=(.2,.12,.08),under_metal=0,size=1.,edge=.01)
@mat
def wagon(): return mats.paint('wagon',(.40,.05,.025),.5,wear=.6,dust=.5,scuff=.9,under=(.15,.07,.04),under_metal=0,size=1.5,edge=.015)
@mat
def wagon2(): return mats.paint('wagon2',(.05,.18,.12),.5,wear=.6,dust=.5,scuff=.9,under=(.15,.07,.04),under_metal=0,size=1.5,edge=.015)
def quiet(m): m.cycles.emission_sampling='NONE'; return m
@mat
def headl(): return quiet(mats.tint('headl',(1,.93,.80),220))
@mat
def wlamp(): return quiet(mats.tint('wlamp',(1,.60,.26),22))
@mat
def cabl(): return quiet(mats.tint('cabl',(1,.75,.45),.5))
# ---- the train, its nose at (0,0), pointing to +y
def prof(k=1.,z0=.95):
    """half outline, bottom to top: (half width, height)"""
    P=[(1.30,z0),(1.40,1.25),(1.40,2.05),(1.40,2.15),(1.385,2.95),(1.36,3.05),(1.22,3.42),(.80,3.72),(.0,3.85)]; c=2.2; return [(x*k,c+(z-c)*k) for x,z in P]
def rake(z): return -max(0,z-2.1)*.30
def train():
    r=empty('train'); B=Builder(); Y=[(0,.90),(-.04,.965),(-.13,.995),(-.30,1.)]; R=[]
    for y,k in Y: p=prof(k); R.append([(-x,y+rake(z),z) for x,z in p]+[(x,y+rake(z),z) for x,z in p[::-1][1:]])
    n=len(R[0]); h=len(prof())
    for a in range(len(R)-1):        # the rounded edge round the nose
        for i in range(n-1): z=(R[a][i][2]+R[a][i+1][2])/2; m='loco_y' if z<2.1 or a<1 else 'loco_b'; B.add(m,[R[a][i],R[a][i+1],R[a+1][i+1],R[a+1][i]],[(3,2,1,0)])
    p=R[0]
    for i in range(h-1): j=n-1-i; q=[p[i],p[j],p[j-1],p[i+1]] if i<h-2 else [p[i],p[j],p[i+1]]; B.add('loco_k' if 3<=i<=4 else 'loco_y',q,[tuple(range(len(q)))])
    b=prof(1.); Lb=17.; q0=[(-x,-.30+rake(z),z) for x,z in b]+[(x,-.30+rake(z),z) for x,z in b[::-1][1:]]; q1=[(x,-Lb,z) for x,_,z in q0]
    for i in range(n-1): z=(q0[i][2]+q0[i+1][2])/2; B.add('loco_y' if 2.05<z<2.15 else 'loco_b',[q0[i],q0[i+1],q1[i+1],q1[i]],[(3,2,1,0)])
    an=math.degrees(math.atan(.30))
    for s in (-1,1):
        with B.at((s*.60,rake(2.62)+.012,2.62),(an,0,0)): B.box('glass',(1.0,.03,.70),bevel=.012); B.box('loco_k',(1.08,.02,.78),(0,-.008,0),bevel=.01)
        with B.at((s*.60,rake(2.45)+.045,2.42),(an,0,0)): B.box('black',(.03,.02,.62),(s*.1,0,.05),r=(0,s*28,0))                    # wiper
        B.box('loco_k',(.50,.05,.30),(s*.92,.012,1.42),bevel=.05)
        for q in (-.115,.115): B.cyl('alu',.105,.05,(s*.92+q,.035,1.42),'y',28,.01); B.cyl('headl',.082,.012,(s*.92+q,.063,1.42),'y',28)
        B.cyl('steel',.085,.34,(s*.87,.10,1.06),'y',20); B.cyl('steel',.20,.05,(s*.87,.28,1.06),'y',30,.015)                               # buffers
        for y in np.arange(-3,-16,-2.4): B.box('loco_k',(.02,1.5,.75),(s*1.402,y,2.65),bevel=.005)
        for y in (-3.2,-5.6,-11.8,-14.2): B.cyl('rusty',.46,.13,(s*.72,y,.46+.18),'x',32,.02); B.box('loco_k',(.2,.6,.35),(s*1.0,y,.62),bevel=.03)
        B.tube('alu',[(s*1.30,.06,1.75),(s*1.30,.10,1.78),(s*1.30,.10,2.02),(s*1.30,.06,2.05)],.014,8)
        B.tube('black',[(s*.30,.06,1.10),(s*.33,.16,.85),(s*.25,.12,.70),(s*.18,.05,.95)],.024,8)
    B.box('loco_k',(.34,.06,.16),(0,rake(3.42)+.01,3.42),(an,0,0),bevel=.03); [B.cyl('headl',.06,.02,(q,rake(3.42)+.045,3.42),'y',24) for q in (-.075,.075)]
    B.box('steel',(.22,.25,.20),(0,.08,1.06),bevel=.04); B.box('loco_k',(2.5,.06,.55),(0,-.12,.60),(-14,0,0),bevel=.02); B.box('loco_k',(2.5,Lb-1,.3),(0,-Lb/2,.82))
    B.text('loco_k','66 022',.17,(0,.004,1.42),(90,0,180),h=.001)
    for k in range(3):
        y=-Lb-.8-k*13.4; B.box('loco_k',(2.3,12.6,.25),(0,y-6.3,.95)); B.box(('wagon','wagon2')[k%2],(2.44,12.2,2.6),(0,y-6.3,2.40),bevel=.03)
        for q in np.arange(-5.9,6,.30): 
            for s in (-1,1): B.box(('wagon','wagon2')[k%2],(.05,.13,2.3),(s*1.23,y-6.3+q,2.40))
        for s in (-1,1):
            for w in (-2,-3.8,-9,-10.8): B.cyl('rusty',.46,.13,(s*.72,y+w,.64),'x',28,.02)
    o=B.build('trn',parent=r)
    r2=[]
    for x,z,e,sz in ((-.92,1.42,1.,1.7),(.92,1.42,1.,1.7),(0,3.42,.7,1.7)): l=bpy.data.lights.new('hl','SPOT'); l.energy=1100*e; l.color=(1,.92,.80); l.spot_size=sz; l.spot_blend=1.; l.shadow_soft_size=.09; q=obj('hl',l); q.parent=r; q.location=(x,.10+rake(z),z); q.rotation_euler=(math.pi/2-.02,0,0); r2.append(l)
    r['e']=1; return r,r2
def empty(n): o=bpy.data.objects.new(n,None); bpy.context.scene.collection.objects.link(o); return o
# ---- the tunnel
HW,SP=2.75,2.7
def arch(n=20,g=0.):
    a=np.linspace(0,math.pi,n); return [(-HW-g,0.)]+[(-(HW+g)*math.cos(q),SP+(HW+g)*math.sin(q)*.98) for q in a]+[(HW+g,0.)]
def rails(y0,y1,sl=True):
    B=Builder()
    for s in (-1,1):
        x=s*.7525; B.box('railm',(.072,y1-y0,.03),(x,(y0+y1)/2,.165),bevel=.008); B.box('rusty',(.02,y1-y0,.12),(x,(y0+y1)/2,.09)); B.box('rusty',(.14,y1-y0,.02),(x,(y0+y1)/2,.02))
    B.build('rails'); b=Builder(); b.box('stone2',(2.5,.25,.12),(0,0,-.035),bevel=.02); [b.box('rusty',(.30,.16,.03),(s*.7525,0,.03),bevel=.005) for s in (-1,1)]; n=int((y1-y0)/.65); scatter('slp',[b.build('slp')],np.c_[np.zeros(n),y0+.65*np.arange(n),np.zeros(n)],yaw=0)
def stones(y0,y1,n,x=2.6):
    P=[]
    for i,(v,f,m) in enumerate(fx.chips(4,3,flat=.7,k=9)): P.append(obj(f'st{i}',mesh(f'st{i}',np.array(v)*.055,f,'bal')))
    r=np.random.default_rng(5); q=np.c_[r.uniform(-x,x,n),r.uniform(y0,y1,n),r.uniform(-.03,.02,n)]; scatter('bal',P,q,scale=r.uniform(.6,1.4,n),tilt=1.)
@mat
def bal(): return mats.paint('bal',(.20,.175,.15),.9,wear=.2,dust=.4,scuff=.3,edge=0,size=.5)
def tunnel(y0=-290,lamps=True,near=None):
    B=Builder(); A=arch(); n=len(A); B.add('tsoot',[(x,y0,z) for x,z in A]+[(x,0,z) for x,z in A],[(i,i+1,n+i+1,n+i) for i in range(n-1)]); O=arch(g=0); I=arch(g=-.16)
    for y in np.arange(-3,y0,-6.):
        v=[(x,y+d,z) for d,Q in ((-.18,O),(-.18,I),(.18,I),(.18,O)) for x,z in Q]; f=[(k*n+i,k*n+i+1,(k+1)*n+i+1,(k+1)*n+i) for k in range(3) for i in range(n-1)]; B.add('tconc',v,f)
    for z in (1.55,1.70,1.85): B.tube('black',[(-HW+.05,y0,z),(-HW+.05,-1,z)],.028,6); 
    for y in np.arange(-6,y0,-6.): B.box('steelg',(.09,.05,.45),(-HW+.05,y+.6,1.70))
    for y in np.arange(-15,y0,-24): B.box('white2',(.02,.42,.30),(HW-.03,y,2.0)); B.box('loco_k',(.03,1.0,2.0),(HW-.012,y-9,1.0))
    if lamps:
        for i,y in enumerate(np.arange(-6,y0,-6.)):
            s=1 if i%2 else -1; B.box('steelg',(.10,.16,.34),(s*(HW-.06),y,2.95),bevel=.02); B.box('wlamp',(.05,.11,.26),(s*(HW-.13),y,2.95),bevel=.02); B.tube('black',[(s*(HW-.03),y,2.8),(s*(HW-.03),y,1.9)],.012,6)
    B.build('tun',smooth=50); world.plane('tfloor',-HW,HW,y0,0,mats.ground('tfl','rock',tint=(.55,.50,.45),scale=.25)); B=Builder(); B.box('tsoot',(8,.3,7),(0,y0,3)); B.build('end')
@mat
def white2(): return mats.paint('white2',(.7,.69,.65),.5,wear=.2,dust=.35,scuff=.5,size=.4,edge=0)
class Lamps:
    """the wall lamps nearest the drone give real light, the others only glow"""
    def __init__(s,n=7,e=150.):
        s.o=[]
        for i in range(n): l=bpy.data.lights.new('wl','POINT'); l.energy=e; l.color=(1,.60,.27); l.shadow_soft_size=.11; s.o.append(obj('wl',l))
    def at(s,y):
        k0=int(math.floor((-6-NOW_Y(y))/6)); 
        for j,o in enumerate(s.o): k=k0+j-len(s.o)//2; sd=1 if k%2 else -1; o.location=(sd*(HW-.20),-6-6*k,2.95) if k>=0 else (0,-500,-50)
def NOW_Y(y): return y
# ---- outside
def hgt(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float); s=lambda v,a,b:(lambda u:u*u*(3-2*u))(np.clip((v-a)/(b-a),0,1)); top=7.7+.5*np.sin(x*.21+1)+.6*np.sin(y*.13); k=np.interp(np.maximum(y,0),[0,18,55,120],[1.,.72,.42,.30]); out=s(np.abs(x),4.6,15)*top*k; ins=np.where(np.abs(x)<8,top,np.maximum(out,top*s(-y,-.5,5))); return np.where(y>=-.01,out,ins)-.03
def land(gr=False,sun=(60,40)):
    n=.8; X=np.arange(-60,60+n,n); Y=np.arange(-48,150+n,n); GX,GY=np.meshgrid(X,Y); Z=hgt(GX,GY); i=np.arange(X.size*Y.size).reshape(Y.size,X.size); f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1); cx=(GX[:-1,:-1]+n/2); bad=(np.abs(cx)<9)&(Y[:-1,None]<-.05)&(Y[1:,None]>-.05); f=f[~bad]; obj('land',mesh('land',np.c_[GX.ravel(),GY.ravel(),Z.ravel()],f,mats.ground('field','dirt',tint=(.34,.52,.20)),smooth=1))
    world.plane('soil',-1800,1800,-1800,-47.9,'field',7.2); world.plane('soil3',-1800,-59.9,-48,1800,'field',2.); world.plane('soil4',59.9,1800,-48,1800,'field',2.); world.plane('soil5',-60,60,149.9,1800,'field',.8)
    world.plane('bed',-4.4,4.4,0,260,mats.ground('tfl2','rock',tint=(.80,.74,.66),scale=.25),-.02); B=Builder(); A=arch(); n=len(A)
    # headwall with the arch cut out, and a ring of stones round it
    T=[(max(-8.4,min(8.4,x*4)),8.1) if z>SP else (-8.4 if x<0 else 8.4,z*3) for x,z in A]; T[0]=(-8.4,0); T[-1]=(8.4,0); B.add('stone2',[(x,0,z) for x,z in A]+[(x,0,z) for x,z in T],[(i,i+1,n+i+1,n+i) for i in range(n-1)])
    R=arch(g=.45); B.add('stone2',[(x,.14,z) for x,z in A]+[(x,.14,z) for x,z in R]+[(x,0,z) for x,z in R]+[(x,-.4,z) for x,z in A],[(i,i+1,n+i+1,n+i) for i in range(n-1)]+[(n+i,n+i+1,2*n+i+1,2*n+i) for i in range(n-1)]+[(3*n+i,3*n+i+1,i+1,i) for i in range(n-1)])
    B.box('stone2',(17.2,.7,.45),(0,-.1,8.2),bevel=.05); [B.box('stone2',(.9,.6,8.6),(s*7.4,0,4.3),bevel=.05) for s in (-1,1)]; B.build('portal',smooth=20)
    r=np.random.default_rng(4); m=900; x=np.r_[r.uniform(-58,-13,m),r.uniform(13,58,m)]; y=r.uniform(-40,148,2*m); k=r.random(2*m)<.16; k&=~((np.abs(x)<17)&(y<12)); P=np.c_[x,y,hgt(x,y)][k]; q=r.uniform(-30,30,16); P=np.r_[P,np.c_[q,r.uniform(-40,-9,16),np.full(16,7.4)]]; world.trees('tr',P,(5,11),kinds=4,seed=3,leaves=9000 if gr else 4000,leaf=.22)
    if gr:
        g=world.grid; a=np.concatenate([g(-15,-4.4,0.3,75,.42),g(4.4,15,.3,75,.42),g(-9,9,-6,-.6,.42)]); a[:,2]=hgt(a[:,0],a[:,1]); world.grass('gr',a,h=.24,n=230,dry=.12)
    places.far(lo=150,hi=330,n=500,H=(7,12)); places.hills()
BASE={'train_stock':100,'train_speed':200}
def rig(S):
    S.q=craft.quad(armc='armo',accent='orange',battery=True,prop_r=.13); S.tr,S.hl=train(); S.sp=fx.sparks('sparks',2); S.db=fx.Debris('bits','carbon',k=.5)
    for k,h in HIT.items():
        p=L[k].pos(h)-V((0,EXIT[k],0)); S.sp.add(BASE[k]+h,p,(0,12,2),6,90,(.002,.006)); S.db.add(BASE[k]+h,p,(0,14,2),5,40,(.01,.06))
@F.scene('tunnel')
def tun(S):
    sun=world.sky((60,40),clouds='fair'); sun.data.energy*=.5; w=bpy.context.scene.world
    try: w.cycles.sampling_method='NONE'
    except Exception as e: print(e)
    rig(S); tunnel(); rails(-290,150); stones(-150,3,30000); land(); S.la=Lamps(); l=bpy.data.lights.new('day','AREA'); l.shape='RECTANGLE'; l.size,l.size_y=5.3,5; l.energy=900; l.color=(.80,.90,1); o=obj('day',l); o.location=(0,.4,2.7); o.rotation_euler=(-math.pi/2,0,0); o.visible_camera=False; o.visible_glossy=False
    l=bpy.data.lights.new('fill','AREA'); l.size=1.1; l.energy=0; l.color=(1,.72,.45); S.fill=obj('fill',l); S.fill.visible_camera=False; S.fill.visible_glossy=True
@F.scene('out')
def out(S): world.sky((62,40),clouds='fair'); rig(S); tunnel(-60); rails(-60,190); stones(-6,80,42000,4.3); land(True); S.la=Lamps(3); world.haze(1000)
def go(S,t,k,a,rate,hl=1.):
    """film time to flight time. gives (flight time, drone place, train nose y)"""
    T=a+rate*t; p=L[k].pos(T)-V((0,EXIT[k],0)); S.q.pose(p,L[k].quat(T),L[k].spins(T,S.q.cw)); y=ty(k,T); S.tr.location=(0,y,0); S.la.at(p.y); [setattr(l,'energy',1100*hl*(.7 if i==2 else 1)) for i,l in enumerate(S.hl)]; b=T+BASE.get(k,0); S.sp.at(b); S.db.at(b); return T,p,y
def fill(S,p,at,e): S.fill.data.energy=e; S.fill.location=p; S.fill.rotation_euler=(V(at)-V(p)).to_track_quat('-Z','Y').to_euler()
def W(r,f,u): return V((r,f,u))
# ---- shots
@F.shot(2.0,'tunnel',exposure=1.2)
def hook(S,t):
    T,p,y=go(S,t,'train_lean',5.62,.27); e=p+W(.80-.08*t,1.0,-.28); cam(e,p+W(-.10,-.25,.08),58,focus=p,fstop=6,t=t,held=1.); fill(S,p+W(1.6,1.2,.9),p,22)
@F.shot(2.3,'tunnel',exposure=lambda t:1.45 if t<2.17 else -14)
def r1(S,t):
    T,p,y=go(S,t,'train_stock',3.19,1.); cam(p+W(.42,1.12,-.18),p+W(-.13,-.42,.03),54,focus=p,fstop=5,t=t,held=.9,hits=[(2.17,2)]); fill(S,p+W(1.2,1.5,.8),p,18)
@F.shot(1.5,'tunnel',exposure=1.7)
def r2a(S,t):
    T,p,y=go(S,t,'train_speed',2.10,1.); cam(p+W(1.05,.42-.3*t,-.32),p+W(0,.05,.02),52,focus=p,fstop=6,t=t,held=1.); fill(S,p+W(1.6,.9,.6),p,44)
@F.shot(1.4,'tunnel',exposure=1.)
def r2b(S,t):
    T,p,y=go(S,t,'train_speed',5.45,1.); cam(p+W(-.30,-.98,.34),p+W(.0,.42,.05),58,focus=p,fstop=6,t=t,held=1.2); fill(S,p+W(1.4,-.6,.8),p,20)
@F.shot(1.0,'tunnel',exposure=lambda t:.9 if t<.80 else -14)
def r2c(S,t):
    T,p,y=go(S,t,'train_speed',6.592,1.); cam(p+W(-.55,1.3,-.35),p+W(.02,-.4,.10),54,focus=p,fstop=6,t=t,held=1.1,hits=[(.80,2)]); fill(S,p+W(1.2,1.5,.8),p,18)
@F.shot(1.9,'tunnel',exposure=1.3)
def tip(S,t):
    T,p,y=go(S,t,'train_lean',4.50,.32); cam(p+W(1.02,.30,.05),p+W(0,.02,.0),42,focus=p,fstop=5,t=t,held=.4); fill(S,p+W(1.5,.9,.9),p,26)
@F.shot(1.0,'tunnel',exposure=1.2)
def r3a(S,t):
    T,p,y=go(S,t,'train_lean',5.18,.72); cam(p+W(-1.15,.42,-.50),p+W(.05,-.20,.06),62,focus=p,fstop=7,t=t,held=1.4); fill(S,p+W(-1.7,.6,.6),p,20)
@F.shot(1.2,'tunnel',exposure=1.1)
def r3b(S,t):
    T,p,y=go(S,t,'train_lean',5.60,.42); cam(p+W(.12,1.45,-.62),p+W(0,-.3,.16),62,focus=p,fstop=7,t=t,held=1.5); fill(S,p+W(1.2,1.5,.7),p,20)
@F.shot(1.0,'tunnel',exposure=1.3)
def r3c(S,t):
    T,p,y=go(S,t,'train_lean',5.88,.24); cam(p+W(1.30,.25,.05),p+W(0,-.13,.02),46,focus=p+W(.1,-.2,0),fstop=5,t=t,held=.8); fill(S,p+W(1.7,.4,.9),p,24)
@F.shot(1.7,'tunnel',exposure=lambda t:.9-1.1*ease(t,.7,1.7,0,1))
def gapo(S,t):
    T,p,y=go(S,t,'train_lean',6.42,.42,.12); cam(p+W(.40-.1*t,-1.12,.10),p+W(-.02,1.,.08),60,focus=p,fstop=6,t=t,held=1.5); fill(S,p+W(1.4,-.5,.8),p,8)
@F.shot(1.4,'out',exposure=lambda t:.9-1.75*ease(t,.12,.6,0,1))
def exitt(S,t):
    T,p,y=go(S,t,'train_lean',7.02,.72); cam(p+W(1.0,1.75+.5*t,-.42+.1*t),p+W(-.05,-.5,.05),56,focus=p,fstop=7,t=t,held=1.2,hits=[(.28,.9)])
@F.shot(1.6,'out',exposure=-.9)
def burst(S,t):
    T,p,y=go(S,t,'train_lean',8.25,.85); cam(p+W(1.15,2.35-.35*t,.42),p+W(-.2,-1.2,-.85),62,focus=p,fstop=8,t=t,held=1.2,hits=[(1.1,.8),(1.3,1.)])
@F.shot(1.3,'out',exposure=-.9)
def made(S,t):
    T,p,y=go(S,t,'train_lean',9.45,.8); cam(p+W(1.15,1.9,-.55),p+W(-.12,-.4,-.10),52,focus=p,fstop=7,t=t,held=1.)
@F.shot(.8,'tunnel',exposure=1.1)
def face(S,t):
    T,p,y=go(S,t,'train_lean',5.05,1.); S.q.pose((0,-400,0),L['train_lean'].quat(5),[0]*4); cam(V((.25,ty('train_lean',5.05)+22.5,1.1)),V((0,ty('train_lean',5.05)+10,1.7)),58,focus=6,fstop=8,t=t,held=1.,hits=[(.3,1.),(.6,2.)]); fill(S,V((0,-300,0)),V((0,-301,0)),0)
MAP=[('hook','train_lean',5.62,.27),('r1','train_stock',3.19,1.),('r2a','train_speed',2.10,1.),('r2b','train_speed',5.45,1.),('r2c','train_speed',6.592,1.),('tip','train_lean',4.50,.32),('r3a','train_lean',5.18,.72),('r3b','train_lean',5.60,.42),('r3c','train_lean',5.88,.24),('gapo','train_lean',6.42,.42),('exitt','train_lean',7.02,.72),('burst','train_lean',8.25,.85),('made','train_lean',9.45,.8),('face','train_lean',5.05,1.)]
H1=F.start('r1')+2.17; H2=F.start('r2c')+.80; OUTT=F.start('exitt')+.28; UNDER=F.start('burst')+1.3
def sp(t):
    for n,k,a,q in MAP[::-1]:
        if t>=F.start(n)-1e-6: return L[k].vel(a+q*(t-F.start(n))).length*3.6
F.text(-.2,1.1,'20 cm from\na *TRAIN*',hook=True,y=1390)
F.text(1.15,2.0,'Can it\nget *AWAY?*',y=1390)
F.text(2.1,3.5,'*Normal*\nspeed',y=400); F.number(2.5,H1,lambda t:f"{sp(t):.0f}",'km/h',y=1230)
F.text(4.4,5.7,'No speed\n*LIMIT*',y=400); F.number(5.85,H2,lambda t:f"{sp(t):.0f}",'km/h',y=400)
F.text(8.35,10.0,'It has to\n*LEAN* more',y=400)
F.number(13.35,15.0,lambda t:f"{sp(t):.0f}",'km/h',y=400)
F.text(18.05,19.3,'Made it.\nBy *20 CM*',y=1240)
def snd(m):
    from r21 import sound as so
    m.room='cave'; ts=[];r=[];g=[];w=[];tr=[];hz=[]
    for k,(n,l,a,q) in enumerate(MAP):
        t0=F.start(n); d=F.start(MAP[k+1][0])-t0 if k+1<len(MAP) else F.dur-t0
        for u in np.arange(0,d,.01):
            T=a+q*u; t=t0+u; dead=(l in HIT and T>HIT[l]); p=L[l].pos(T); gap=abs(p.y-EXIT[l]-ty(l,T)); ts.append(t); r.append(L[l].r4(T)*q**.45); g.append(0 if dead or n=='face' else {'tip':.7,'hook':1.5}.get(n,1.)); w.append(0 if dead else L[l].vel(T).length*q**.3)
            tr.append(0 if dead else (min(1.5,2.2/(1+gap*.22)) if n!='face' else 1.6)*({'tip':.25,'hook':1.9}.get(n,1.)*(.9 if n in('exitt','made') else 1.))); hz.append(34*q**.4)
    ts=np.array(ts); tr=np.array(tr); m.motors(ts,np.array(r),np.array(g)*.62); m.air(ts,np.array(w)*.9,.4); m.engine(ts,np.array(hz),tr*.5,rough=.7)
    x=so.band(so.noise(m.n,21),35,420)*1.2; c=m.curve(ts,tr); u=np.arange(m.n)/so.SR; x*=c*(.55+.45*np.abs(np.sin(6.283*u*2.6))**6); m.add(x,0,.55)
    def horn(d,f=1.): 
        t=so.T(d); y=sum(np.tanh(2.2*np.sin(6.283*f*q*t*(1+.004*np.sin(6.283*5*t))+i))*.25 for i,q in enumerate((311,370,466,622))); return so.band(y,180,4200)*np.minimum(1,t/.05)*np.minimum(1,(d-t)/.12)
    m.add(horn(1.1),.02,.36); m.add(horn(.9),H1-1.15,.34); m.add(horn(.55),UNDER-1.0,.30); m.add(horn(.6,.97),F.start('face')+.05,.34)
    for h in (H1,H2): m.whoosh(h-.02,.7,.6); m.hit('crash',h,1.1,boomy=1.); m.hit('metal',h,.6,boomy=.3); m.hit('glass',h+.03,.25,boomy=0)
    m.whoosh(F.start('tip')+.25,.45,.6); m.riser(F.start('r3a')+.05,1.7,.3); m.whoosh(F.start('r3a')+.02,.6,.5)
    for t in (11.1,12.3): m.whoosh(t,.35,.4)
    m.whoosh(OUTT,.9,.9); m.hit('thud',OUTT,.35,boomy=1); m.whoosh(UNDER,1.,1.1,lo=90,hi=1800,peak=.5); m.whoosh(F.dur-.02,.6,.5)
    m.music(F.start('r1'),hush=(H2+.02,F.start('r3a')),hits=[F.start('r2a'),OUTT],end=F.dur-.05,mood='tense')
F.sound=snd
if __name__=='__main__': F.main()
