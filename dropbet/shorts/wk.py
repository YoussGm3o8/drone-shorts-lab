"""Things for "which drone lands first": a white salt flat at noon, two drones with coloured smoke, the sheriff bear with a red button and a board, a bowl of petunias."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, fx, craft
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh
from r21.mats import mat, new
import gk, fk
from gk import Bear, uvball, FONT
HERE=os.path.dirname(os.path.abspath(__file__)); D=math.pi/180; FOOT=.045
BLUE=(.010,.085,.62); ORA=(.95,.16,.006)
@mat
def bodyh(): return mats.paint('bodyh',(.010,.17,.62),.24,coat=.7,wear=.08,dust=.03,scuff=.2,under=(.10,.10,.10),under_metal=0,size=.25,edge=0)
@mat
def bodyf(): return mats.paint('bodyf',(.82,.16,.006),.24,coat=.7,wear=.08,dust=.03,scuff=.2,under=(.10,.10,.10),under_metal=0,size=.25,edge=0)
@mat
def salt():
    """a dry salt lake: white crust, raised edges round plates of a metre or so, a bit of tan where the crust is thin"""
    m,t=new('salt'); k=t.m; p=t('NewGeometry').outputs['Position']; no=lambda sc,d=3.,r=.6:t('Noise',Vector=p,Scale=sc,Detail=d,Roughness=r).outputs[0]
    wv=t('VectorMath',{'operation':'ADD'}); t.set(wv.inputs[0],p); w0=t('VectorMath',{'operation':'SCALE'}); t.set(w0.inputs[0],t('Noise',Vector=p,Scale=1.3,Detail=4.).outputs[1]); w0.inputs['Scale'].default_value=.55; t.set(wv.inputs[1],w0.outputs[0])
    def cells(sc): n=t('TexVoronoi',{'feature':'DISTANCE_TO_EDGE','voronoi_dimensions':'2D'}); t.set(n.inputs['Vector'],wv.outputs[0]); n.inputs['Scale'].default_value=sc; return n.outputs[0]
    e=cells(.75); d=t('CameraData').outputs['View Distance']; near=t.ramp(k('DIVIDE',d,160.),.12,.9); rim=k('SUBTRACT',1.,t.ramp(e,.0,.075)); rim=k('MULTIPLY',rim,t.ramp(no(2.2),.25,.55)); n1=no(.9,5.,.65); n2=no(.03,4.); n3=no(38.,3.)
    c=t.mix((.37,.345,.305,1),(.52,.51,.49,1),t.ramp(n1,.32,.62)); c=t.mix(c,(.29,.245,.185,1),k('MULTIPLY',t.ramp(n2,.52,.72),.55)); far=t.ramp(k('DIVIDE',d,160.),.15,.6); c=t.mix(c,(.27,.215,.155,1),k('MULTIPLY',k('MULTIPLY',t.ramp(no(.011,5.,.62),.50,.66),.62),far)); c=t.mix(c,(.30,.32,.31,1),k('MULTIPLY',k('MULTIPLY',k('SUBTRACT',1.,t.ramp(t.m('ABSOLUTE',t.m('SUBTRACT',no(.018,3.,.5),.5)),.004,.022)),.55),far)); c=t.mix(c,(.70,.70,.69,1),k('MULTIPLY',rim,.9)); c=t.mix(c,(.20,.165,.125,1),k('MULTIPLY',k('SUBTRACT',1.,t.ramp(e,.0,.010)),.55))
    h=k('ADD',k('MULTIPLY',rim,1.),k('ADD',k('MULTIPLY',n1,.25),k('MULTIPLY',n3,.10))); b=t('Bump',Strength=.75,Distance=.05,Height=h); t.out(t.bsdf(Base_Color=c,Roughness=.82,Specular_IOR_Level=.3,Normal=b)); return m
@mat
def rocky(): return mats.flat('rocky',(.17,.115,.085),1)
@mat
def rocky2(): return mats.flat('rocky2',(.12,.10,.10),1)
@mat
def hatb(): return mats.paint('hatb',(.20,.095,.035),.75,wear=.15,dust=.3,scuff=.3,edge=0,size=.15)
@mat
def hatband(): return mats.flat('hatband',(.05,.018,.010),.6)
@mat
def gold(): return mats.flat('gold',(.85,.55,.13),.28,1)
@mat
def bandana(): return mats.flat('bandana',(.55,.018,.016),.85)
@mat
def redbtn(): return mats.flat('redbtn',(.72,.010,.008),.22,Coat_Weight=.8)
@mat
def yelbox(): return mats.paint('yelbox',(.80,.48,.012),.4,coat=.3,wear=.25,dust=.15,scuff=.4,under=(.10,.10,.10),under_metal=0,size=.2,edge=0)
@mat
def slate():
    m,t=new('slate'); p=t('TexCoord').outputs['Object']; n=t('Noise',Vector=p,Scale=5.,Detail=5.,Roughness=.7).outputs[0]; t.out(t.bsdf(Base_Color=t.mix((.016,.030,.024,1),(.050,.070,.060,1),t.ramp(n,.35,.75)),Roughness=.85)); return m
@mat
def chalk(): return mats.flat('chalk',(.82,.82,.78),.95)
@mat
def chalkb(): return mats.flat('chalkb',(.20,.52,.95),.95)
@mat
def chalko(): return mats.flat('chalko',(.98,.42,.06),.95)
@mat
def dial(): return mats.flat('dial',(.86,.85,.80),.35)
@mat
def dialk(): return mats.flat('dialk',(.012,.012,.014),.5)
@mat
def bowlw(): return mats.paint('bowlw',(.70,.68,.62),.3,coat=.5,wear=.1,dust=.1,scuff=.2,edge=0,size=.2)
@mat
def soil(): return mats.flat('soil',(.045,.028,.018),1)
@mat
def petal(): return world.leafm('petal',(.55,.030,.34),(.38,.035,.50),.5,.35)
@mat
def petalw(): return mats.flat('petalw',(.85,.80,.55),.6)
@mat
def petleaf(): return world.leafm('petleaf',(.055,.13,.025),(.09,.19,.04),.45,.3)
@mat
def discd(): return fk.discm('discd',(.06,.05,.055),.26)
def drone(name,num,paint):
    C=gk.drone(name,num,withbowl=False,paint=paint); C.disc=[]
    for i,a in enumerate((-45,135,45,-135)): q=fk.ring(f'{name}_d{i+1}',.006,.0605,'discd',.0175,72); q.parent=C.root; q.location=(.107*math.cos(a*D),.107*math.sin(a*D),0); C.disc.append(q)
    return C
def hat(b):
    """a cowboy hat: the brim curls up at the sides"""
    e=empty('hat',b.head); e.location=(-.012,0,.086); e.rotation_euler=(0,-13*D,0); n=64; A=np.linspace(0,2*math.pi,n,endpoint=False); B=Builder()
    def ring(rx,ry,z,curl=0.,pin=0.): return [(rx*math.cos(a),ry*math.sin(a),z+curl*abs(math.sin(a))**2.2-pin*abs(math.cos(a))**3) for a in A]
    B.loft('hatb',[ring(.048,.050,.004),ring(.066,.070,.003,.006),ring(.082,.088,.000,.024),ring(.090,.096,-.002,.038),ring(.0905,.0965,.0005,.039),ring(.082,.088,.0032,.0245),ring(.066,.070,.0062,.007),ring(.049,.051,.0075)],caps=False)
    B.loft('hatb',[ring(.049,.051,.005),ring(.0485,.0505,.020),ring(.0465,.047,.040),ring(.0435,.041,.055,0,.002),ring(.038,.033,.0625,0,.004),ring(.031,.022,.0625,0,.004),ring(.024,.011,.055,0,.001),ring(.014,.004,.050)],caps=True)
    B.loft('hatband',[ring(.0496,.0516,.007),ring(.0498,.0518,.010),ring(.0492,.0512,.018),ring(.0484,.0504,.0185)],caps=False); B.build('hatb_',parent=e,smooth=60); return e
def star(B,m,at,r,rot=(0,0,0),th=.003):
    with B.at(at,rot):
        o=[((r if i%2==0 else r*.45)*math.cos(math.pi/2+i*math.pi/5),(r if i%2==0 else r*.45)*math.sin(math.pi/2+i*math.pi/5)) for i in range(10)]; B.add(m,[(0,0,th*1.9)]+[(x,y,th*.6) for x,y in o]+[(x,y,0) for x,y in o],[(0,i+1,(i+1)%10+1) for i in range(10)]+[(i+1,i+11,(i+1)%10+11,(i+1)%10+1) for i in range(10)])
        for i in range(0,10,2): v,f=uvball(r*.10,r*.10,r*.10,10,7); B.add(m,v,f,(o[i][0],o[i][1],th*.4))
def sheriff(b):
    for o in b.head.children:                    # ears out to the sides, under the brim
        for j in (-1,1):
            if o.name.startswith((f'beare{j}',f'beari{j}')): o.location=(0,j*.017,-.039)
    hat(b); B=Builder(); star(B,'gold',(.0565,.027,.080),.0135,(90,0,90-25)); n=40; L=[]
    for z,r in ((.117,.049),(.112,.056),(.105,.058),(.099,.054)): L.append([(.006+r*math.cos(a)*.98,r*1.04*math.sin(a),z-.006*math.cos(a)+.0015*math.sin(a*9)) for a in np.linspace(0,2*math.pi,n,endpoint=False)])
    B.loft('bandana',L,caps=False); B.add('bandana',[(.060,-.032,.106),(.060,.032,.106),(.0685,0,.066),(.064,0,.103)],[(0,2,3),(3,2,1)]); B.build('star',parent=b.hip,smooth=40)
class Watch:
    """a stopwatch. hand: the needle"""
    def __init__(s,r=.046):
        s.root=empty('watch'); s.root.rotation_mode='QUATERNION'; B=Builder(); B.lathe('gold',[(0,-.007),(r*.9,-.007),(r,-.003),(r,.005),(r*.94,.0075),(r*.90,.0060)],seg=64); B.cyl('dial',r*.91,.002,(0,0,.0045),seg=64); B.cyl('gold',.006,.013,(0,r+.006,0),'y',20,.001); B.cyl('steel',.0085,.007,(0,r+.014,0),'y',20,.0015)
        for i in range(12): a=i*math.pi/6; L=.010 if i%3==0 else .006; q=r*.85-L/2; B.box('dialk',(.0026 if i%3==0 else .0014,L,.0004),(q*math.sin(a),q*math.cos(a),.0057),(0,0,-math.degrees(a)))
        B.build('watchb',parent=s.root,smooth=40); s.hand=empty('whand',s.root); B=Builder(); B.box('redbtn',(.0022,r*.86,.0008),(0,r*.30,.0070)); B.cyl('dialk',.0038,.0022,(0,0,.0068),seg=20); B.build('whandb',parent=s.hand)
class Button:
    """big red button on a yellow box on a crate"""
    def __init__(s,at,h=.20):
        s.root=empty('btn'); s.root.location=at; B=Builder(); w=.26
        for i in range(3): B.box('wood67',(w,w/3-.006,.016),(0,(i-1)*w/3,h-.008),bevel=.002)
        for a in (-1,1):
            for i in range(2): B.box('wood67',(w-.02,.014,h/2-.018),(0,a*(w/2-.012),h/4-.004+i*h/2-.002),bevel=.002); B.box('wood67',(.014,w-.05,h/2-.018),(a*(w/2-.012),0,h/4-.004+i*h/2-.002),bevel=.002)
        B.box('yelbox',(.13,.13,.055),(0,0,h+.0275),bevel=.008,seg=3); B.cyl('dialk',.050,.008,(0,0,h+.058),seg=64,bevel=.002); B.build('btnb',parent=s.root,smooth=40); s.top=h+.062; s.cap=empty('bcap',s.root); B=Builder(); B.lathe('redbtn',[(0,.026),(.018,.0245),(.034,.019),(.041,.010),(.042,0),(.0,-.004)],seg=64); B.build('bcapb',parent=s.cap,smooth=60)
    def at(s,press): s.cap.location=(0,0,s.top-.011*press)
def board(name,draw,at,yaw=0):
    """a school slate on two legs, in a wooden frame. draw(B) puts chalk on it: x right, z up, from its middle"""
    root=empty(name); root.location=at; root.rotation_euler=(0,0,yaw*D); B=Builder(); W,H,z=.64,.74,.72; B.box('slate',(W,.02,H),(0,0,z))
    for s in (-1,1): B.box('wood67',(.045,.036,H+.09),(s*(W/2+.018),0,z),bevel=.004); B.box('wood67',(.034,.030,z-H/2+.05),(s*(W/2-.06),.01,(z-H/2)/2+.01),(6,0,0),bevel=.003)
    for s in (-1,1): B.box('wood67',(W+.08,.036,.045),(0,0,z+s*(H/2+.018)),bevel=.004)
    B.build(name+'f',parent=root,smooth=40); e=empty(name+'c',root); e.location=(0,-.0112,z); B=Builder(); draw(B); B.build(name+'ck',parent=e); return root,e
def stroke(B,m,P,r=.0055):
    B.tube(m,[(x,0,z) for x,z in P],r,6)
def petunias():
    root=empty('pet'); root.rotation_mode='QUATERNION'; B=Builder(); r=np.random.default_rng(4); B.lathe('bowlw',[(0,-.055),(.045,-.055),(.050,-.050),(.082,-.010),(.100,.040),(.103,.046),(.098,.046),(.094,.038),(0,.030)],seg=56); B.lathe('soil',[(.094,.036),(.05,.042),(0,.044)],seg=30)
    for i in range(70):
        a=r.random()*6.283; q=.10*r.random()**.5; h=r.uniform(.05,.11); c=(q*math.cos(a)*1.1,q*math.sin(a)*1.1,.03+h); L=r.uniform(.022,.040); 
        with B.at(c,(r.uniform(-50,50),r.uniform(-50,50),r.uniform(0,360))): B.add('petleaf',[(0,0,0),(L*.5,L*.38,.004),(L*1.2,0,-.004),(L*.5,-L*.38,.004)],[(0,1,2,3)])
    for i in range(17):
        a=i*2.39996; q=.100*math.sqrt((i+.5)/17); c=(q*math.cos(a),q*math.sin(a),.125-.45*q+r.uniform(-.008,.008)); R=r.uniform(.026,.034)
        with B.at(c,(r.uniform(-20,20)+q*300*math.sin(a)*-1,q*300*math.cos(a),r.uniform(0,72))):
            n=40; rim=[(R*(1+.10*math.cos(5*t))*math.cos(t),R*(1+.10*math.cos(5*t))*math.sin(t),.004*math.cos(10*t)) for t in np.linspace(0,2*math.pi,n,endpoint=False)]; mid=[(.35*x,.35*y,-.007) for x,y,_ in rim]; lo=[(.12*x,.12*y,-.030) for x,y,_ in rim]; B.add('petal',rim+mid,[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)]); B.add('petalw',mid+lo,[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)])
    B.build('petb',parent=root,smooth=60); return root
def place(sun=(222,60)):
    world.sky(sun,1.3,strength=.085,sun_e=21,clouds='highs'); world.plane('salt',-14000,14000,-14000,14000,'salt'); world.hill('m1',5200,300,'rocky',3,300,900,-5); world.hill('m2',8800,900,'rocky2',8,300,1500,-5)
@mat
def truckw(): return mats.paint('truckw',(.62,.60,.55),.35,coat=.4,wear=.2,dust=.4,scuff=.3,edge=0,size=1.)
@mat
def track(): return mats.flat('track',(.21,.18,.145),1)
@mat
def mark(): return mats.flat('mark',(.55,.045,.03),.9)
def camp(at=(-7,44,0),yaw=24):
    """a pickup, its tracks and a painted ring: something to measure the height with"""
    B=Builder(); B.box('truckw',(5.1,1.85,.62),(0,0,.82),bevel=.10,seg=3); B.box('dialk',(1.75,1.62,.62),(.25,0,1.40),bevel=.16,seg=3); B.box('truckw',(1.35,1.50,.10),(.22,0,1.74),bevel=.04); B.box('dialk',(1.75,1.55,.10),(-1.55,0,1.12),bevel=.02)
    for x in (-1.6,1.6):
        for y in (-.82,.82): B.cyl('rubber',.40,.26,(x,y,.40),'y',28,.05)
    o=B.build('truck',smooth=40); o.location=at; o.rotation_euler=(0,0,yaw*D); B=Builder(); c,n=math.cos(yaw*D),math.sin(yaw*D)
    for y in (-.82,.82):
        P=[]; 
        for u in np.linspace(0,1,60): q=-1.6-260*u; w=y+30*u*u*3+2.2*math.sin(u*9); P.append((at[0]+q*c-w*n,at[1]+q*n+w*c))
        P=np.array(P); d=np.gradient(P,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; l=np.c_[-d[:,1],d[:,0]]*.14; a=P+l; b=P-l; v=[(x,y_,.006) for x,y_ in np.r_[a,b]]; B.add('track',v,[(i,i+60,i+61,i+1) for i in range(59)])
    for r0,r1 in ((3.6,4.0),(1.1,1.5)): A=np.linspace(0,2*math.pi,72,endpoint=False); B.add('mark',[(r0*math.cos(a),8+r0*math.sin(a),.007) for a in A]+[(r1*math.cos(a),8+r1*math.sin(a),.007) for a in A],[(i,i+72,(i+1)%72+72,(i+1)%72) for i in range(72)])
    B.build('camp',smooth=0)
# ---------------------------------------------------------------- flights
class Fall:
    """a fall out of the log. Time 0: the motors lose power. x to the right (the way the fast one goes), y away, z up. y: how far behind the other one it is put"""
    def __init__(s,f,y=0.):
        z=np.load(HERE+f'/data/{f}.npz'); P=z['P'].astype(float); s.t=P[:,0]; s.tg=float(z['tg']); s.free=float(z['free']); i=np.searchsorted(s.t,0); s.p=np.c_[P[:,1]-P[i,1],-(P[:,2]-P[i,2])+y,-P[:,3]]; q=P[:,4:8]*[1,1,-1,-1]; s.q=q/np.linalg.norm(q,axis=1)[:,None]
        for i in range(1,len(s.q)):
            if s.q[i]@s.q[i-1]<0: s.q[i]*=-1
        s.v=np.gradient(s.p,s.t,axis=0); dt=np.gradient(s.t)[:,None]; r=P[:,8:12].copy(); u=s.t[:,None]
        if s.free: r=np.where(u>0,np.maximum(r,0)-np.clip((u-.25)/1.,0,1)*np.array([5.3,6.1,5.7,4.9])*(u<s.tg),r)   # the way the air turns them, for looks
        r=np.where((u>0)&(u<.6),np.maximum(r,140*np.clip(1-u/.6,0,1)**2.2),r); s.rps=r; s.a=np.cumsum(r*2*math.pi*dt,0)*np.array((1,1,-1,-1))
    def k(s,t,A): i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); f=cl((t-s.t[i])/(s.t[i+1]-s.t[i])); return A[i]*(1-f)+A[i+1]*f
    def __call__(s,t): q=s.k(t,s.q); return V(s.k(t,s.p)),Quaternion(q/np.linalg.norm(q)),s.k(t,s.rps),s.k(t,s.a)
    def pos(s,t): return V(s.k(t,s.p))
    def height(s,t): return max(0.,float(s.k(t,s.p)[2])-FOOT)
    def smoke(s,name,color,t0=-2.5,seed=1,size=(.05,.55),step=.10,dens=1.,end=0.):
        u=fx.Dust(name,color,(.10,.05,.0),dens,seed=seed); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s.p,axis=0),axis=1))]; a=np.interp(t0,s.t,L); b=np.interp(s.tg-end,s.t,L)
        for l in np.arange(a,b,step): t=float(np.interp(l,L,s.t)); u.add(t,s.k(t,s.p)+np.array((0,0,.03)),s.k(t,s.v)*.06,1,.12,size,(14,22),(.03,.03,.03),2.,.85,0.,.02)
        return u
