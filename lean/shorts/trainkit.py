"""The train, rails, sleepers and ballast from round 22, with its new number."""
from r22lib import *
from r21 import world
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
    B.text('loco_k','67',.50,(0,.006,1.27),(90,0,180),h=.002); [B.text('loco_w','67',.42,(s*1.403,-1.6,1.45),(90,0,90*s),h=.002) for s in (-1,1)]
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
@mat
def loco_w(): return mats.paint('loco_w',(.78,.76,.70),.45,wear=.4,dust=.4,scuff=.6,size=.6,edge=0)
@mat
def white2(): return mats.paint('white2',(.7,.69,.65),.5,wear=.2,dust=.35,scuff=.5,size=.4,edge=0)
