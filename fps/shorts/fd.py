"""Things for the FPS short: a gamer's bedroom at night, drone number 60, the bear on its gaming chair, a tennis ball.
Same place as the flights: x is forward, y left, z up, the drone takes off at (0,0). Walls where the simulator had them: front 1.9 m, back 1.6, left and right 1.7, ceiling 2.5."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world
from r21.film import cl, ease, lerp, show
from r21.geo import Builder, obj, empty
from r21.mats import mat, new
import gk, fk
HERE=os.path.dirname(os.path.abspath(__file__)); D=math.pi/180; X0,X1,Y0,Y1,H=-1.62,1.92,-1.72,1.72,2.5
flat=lambda n,c,r=.6,**k:mats.REG.__setitem__(n,lambda:mats.flat(n,c,r,**k))
glowm=lambda n,c,e:mats.REG.__setitem__(n,lambda:mats.tint(n,c,e))
for n,c,r in (('wallm',(.20,.19,.24),.9),('wallf',(.20,.19,.24),.9),('ceilm',(.30,.30,.32),.9),('skirt',(.30,.30,.32),.5),('desktopm',(.022,.022,.026),.35),('legm',(.05,.05,.055),.4),('caseb',(.018,.018,.022),.3),('chairb',(.020,.020,.024),.55),('chairr',(.42,.012,.10),.5),('keycap',(.05,.05,.058),.5),
    ('canm',(.05,.50,.12),.25),('rugd',(.035,.030,.060),1.),('rugl',(.26,.07,.36),1.),('rugc',(.05,.27,.36),1.),('posterb',(.012,.012,.016),.5),('posterw',(.80,.79,.74),.6),('postery',(.85,.55,.02),.6),('curt',(.055,.030,.10),.95),('rail',(.35,.35,.36),.35),('bin_',(.10,.10,.11),.5),('tenseam',(.80,.80,.76),.8),('padm',(.02,.02,.03),.9)): flat(n,c,r)
for n,c,e in (('strm',(1.,.04,.55),9.),('strc',(.03,.55,1.),9.),('strg',(.10,1.,.45),7.),('scrb',(.02,.10,.34),1.3),('scro',(.50,.17,.03),1.1),('scrw',(.9,.95,1.),1.8),('scry',(1.,.62,.03),2.2),('fanm',(1.,.05,.60),6.),('fanc',(.05,.60,1.),6.)): glowm(n,c,e)
mats.REG['propg']=lambda:mats.paint('propg',(.02,.62,.55),.30,wear=.05,dust=0.,scuff=.2,size=.2,edge=0,coat=.4)
mats.REG['propgt']=lambda:mats.paint('propgt',(.75,.72,.68),.30,wear=.05,dust=0.,scuff=.2,size=.2,edge=0,coat=.4)
mats.REG['discg']=lambda:fk.discm('discg',(.05,.85,.75),.36)
fk.SEG['6']='acdefg'
def digits(B,m,txt,h,at,r,th=.0009):
    "both sides and the top read 60 from behind and from the right"
    if at[1]<0: r=(90,0,0)
    if abs(at[1])<1e-6: r=(0,0,-90)
    _dg(B,m,txt,h*1.15,at,r,th)
_dg=fk.digits; fk.digits=digits
@mat
def floorm():
    m,t=new('floorm'); p=t('NewGeometry').outputs['Position']; c=t.img('wood_c.png',t.scale(p,(1/1.3,1/1.3,1/1.3)),True).outputs[0]; c=t.mix(c,(.42,.30,.22,1),.9,'MULTIPLY'); s=t('SeparateXYZ',Vector=p).outputs; q=t.m('FRACT',t.m('DIVIDE',t.m('ADD',s[0],20.),.14)); k=t.m('LESS_THAN',q,.025); c=t.mix(c,(.01,.008,.006,1),k); t.out(t.bsdf(Base_Color=c,Roughness=.34)); return m
@mat
def tennis():
    m,t=new('tennis'); v=t('TexCoord').outputs['Object']; n=t('Noise',Vector=v,Scale=900.,Detail=2.).outputs[0]; t.out(t.bsdf(Base_Color=(.62,.80,.03),Roughness=.9,Normal=t('Bump',Strength=.6,Distance=.0012,Height=n))); return m
def light(name,at,to,size,power,color=(1,1,1),seen=False):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=power; l.color=color; o=obj(name,l); o.location=at; o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
def rugring(name,r0,r1,m,z,at): return fk.ring(name,r0,r1,m,z,96,at=at)
def curtains():
    """closed, on the front wall"""
    n=150; y=np.linspace(-1.05,1.30,n); x=X1-.09+.035*np.sin(np.arange(n)*.62)+.012*np.sin(np.arange(n)*.23); v=[(float(a),float(b),z) for z in (.18,2.16) for a,b in zip(x,y)]; o=obj('curt',geo.mesh('curt',v,[(i,i+1,n+i+1,n+i) for i in range(n-1)],'curt',60)); B=Builder(); B.cyl('rail',.014,2.5,(X1-.09,.12,2.19),'y',16); B.build('rail',smooth=40); return o
def room():
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.3,.25,.5,1); b.inputs[1].default_value=.02
    P=world.plane; P('floor',X0,X1,Y0,Y1,'floorm',0.); B=Builder(); cx,cy=(X0+X1)/2,(Y0+Y1)/2; T=.1
    B.box('wallm',(X1-X0+.4,T,H),(cx,Y1+T/2,H/2)); B.box('wallf',(T,Y1-Y0+.4,H),(X1+T/2,cy,H/2)); B.box('wallm',(X1-X0+.4,T,H),(cx,Y0-T/2,H/2)); B.box('wallf',(T,Y1-Y0+.4,H),(X0-T/2,cy,H/2)); B.box('ceilm',(X1-X0+.4,Y1-Y0+.4,T),(cx,cy,H+T/2))
    B.box('skirt',(X1-X0,.014,.09),(cx,Y1-.007,.045),bevel=.003); B.box('skirt',(.014,Y1-Y0,.09),(X1-.007,cy,.045),bevel=.003); B.build('walls',smooth=20); curtains()
    c=(.12,.42); z=.006
    for r0,r1,m in ((0,.10,'rugc'),(.10,.30,'rugd'),(.30,.36,'rugl'),(.36,.56,'rugd'),(.56,.62,'rugc'),(.62,.80,'rugd'),(.80,.84,'rugl')): rugring('rug',r0,r1,m,z,c)
    B=Builder(); B.lathe('rugd',[(.84,0),(.845,.003),(.84,.006)],at=(*c,0),seg=96); B.build('ruge')
def strips():
    B=Builder(); B.box('strm',(X1-X0-.1,.012,.012),((X0+X1)/2,Y1-.010,H-.16)); B.box('strm',(.012,Y1-Y0-.1,.012),(X1-.010,0,H-.16)); B.build('strip1')
    B=Builder(); B.box('strc',(1.50,.010,.012),(.02,Y1-.012,.70)); B.build('strip2'); light('lm1',((X0+X1)/2,Y1-.06,H-.17),(0,Y1-.3,1.),(3.3,.04),15,(1.,.07,.60)); light('lm2',(X1-.06,0,H-.17),(X1-.3,0,1.),(.04,3.2),13,(1.,.07,.60)); light('lc',(.02,Y1-.05,.66),(.02,Y1-.12,0.),(1.5,.05),8,(.05,.55,1.)); light('lc2',(.02,Y1-.05,.80),(.02,Y1+.02,1.9),(1.5,.05),5,(.05,.55,1.))
def desk():
    B=Builder(); x0,x1=-.80,.84; B.box('desktopm',(x1-x0,.50,.03),((x0+x1)/2,Y1-.27,.735),bevel=.006)
    for x in (x0+.05,x1-.05): B.box('legm',(.05,.44,.71),(x,Y1-.27,.36),bevel=.006)
    B.box('padm',(.80,.27,.003),(.0,Y1-.37,.7515),bevel=.001); B.build('desk',smooth=30)
    B=Builder(); X=.0; Z=1.09; W,HH=.68,.36                                      # monitor with a drone's horizon on it
    with B.at((X,Y1-.17,Z)):
        B.box('caseb',(W+.02,.030,HH+.02),(0,.016,0),bevel=.005); B.box('caseb',(.05,.04,.26),(0,.05,-.24),bevel=.008); B.box('caseb',(.24,.17,.012),(0,.03,-.333),bevel=.004); B.box('scrb',(W,.001,HH),(0,0,0)); B.add('scro',[(-W/2,-.001,-HH/2),(W/2,-.001,-HH/2),(W/2,-.001,.045),(-W/2,-.001,-.035)],[(0,1,2,3)])
        B.add('scrw',[(-W/2,-.002,-.038),(W/2,-.002,.042),(W/2,-.002,.047),(-W/2,-.002,-.033)],[(0,1,2,3)]); B.box('scry',(.10,.001,.007),(-.075,-.003,0)); B.box('scry',(.10,.001,.007),(.075,-.003,0)); B.box('scry',(.012,.001,.012),(0,-.003,0))
        for k in range(-3,4):
            if k: B.box('scrw',(.05 if k%2 else .09,.001,.003),(0,-.003,k*.042))
    B.build('monitor',smooth=30); light('lscr',(X,Y1-.20,Z),(X,0,.9),(.66,.34),3.2,(.45,.55,1.))
    B=Builder()
    with B.at((.0,Y1-.40,.753),(0,0,2)):
        B.box('caseb',(.36,.125,.014),(0,0,.009),bevel=.004); B.box('strm',(.366,.130,.003),(0,0,.0035))
        for j in range(5):
            for i in range(15): B.box('keycap',(.0195,.019,.008),(-.158+i*.0226,-.044+j*.0222,.0195),bevel=.002,seg=1)
    v,f=gk.uvball(.033,.055,.022,20,12)
    with B.at((.27,Y1-.40,.757)): B.add('caseb',v,f); B.box('strc',(.006,.03,.003),(0,-.02,.0205))
    B.cyl('canm',.029,.135,(-.30,Y1-.30,.818),seg=40,bevel=.004); B.cyl('alu',.025,.139,(-.30,Y1-.30,.819),seg=40,bevel=.003); B.build('deskstuff',smooth=40)
    B=Builder()                                                                  # the computer, three fans
    with B.at((.40,Y1-.30,.0)):
        B.box('caseb',(.20,.42,.42),(0,0,.215),bevel=.006)
        for i in range(3): z=.085+i*.13; B.lathe('fanm' if i!=1 else 'fanc',[(.047,0),(.053,0),(.053,.004),(.047,.004)],at=(0,-.2105,z),r=(90,0,0),seg=48); [B.box('legm',(.040,.002,.014),(.022*math.cos(a),-.2115,z+.022*math.sin(a)),(0,-math.degrees(a)+18,0)) for a in np.arange(7)*2*math.pi/7]
    B.build('pc',smooth=30)
def poster(at,w=.40):
    """the one they argue about"""
    B=Builder(); h=w*1.38
    with B.at((at[0],Y1-.004,at[1])):
        B.box('posterb',(w,.004,h),(0,0,0)); R=(90,0,0); y=-.0026; k=w/.40
        v,f=gk.uvball(.085*k,.001,.050*k,40,20); B.add('posterw',v,f,at=(0,y,.145*k)); v,f=gk.uvball(.040*k,.001,.040*k,32,16); B.add('postery',v,f,at=(0,y-.0012,.145*k)); v,f=gk.uvball(.019*k,.001,.019*k,24,12); B.add('posterb',v,f,at=(0,y-.0024,.145*k))
        for t,s,z,m in (("THE EYE",.066,.032,'posterw'),("CAN'T SEE",.066,-.032,'posterw'),("PAST",.066,-.096,'posterw'),("30 FPS",.092,-.180,'postery')): B.text(m,t,s*k,at=(0,y,z*k),r=R,font=gk.FONT)
    return B.build('poster',smooth=40)
def chair(at,yaw,z=.44):
    """gaming chair, seat top at z"""
    root=empty('chair'); root.location=(*at,0); root.rotation_euler=(0,0,yaw*D); B=Builder()
    for i in range(5): a=i*72; B.box('legm',(.27,.045,.030),(.135*math.cos(a*D),.135*math.sin(a*D),.075),(0,0,a),bevel=.008); B.cyl('black',.028,.022,(.26*math.cos(a*D),.26*math.sin(a*D),.028),'y',20,.004,(0,0,a))
    B.cyl('steel',.024,z-.16,(0,0,(z-.08)/2+.02),seg=20); B.box('chairb',(.46,.46,.085),(0,0,z-.0425),bevel=.035,seg=4)
    for s in (-1,1): B.box('chairr',(.44,.075,.10),(.0,s*.205,z-.030),bevel=.030,seg=4); B.box('legm',(.05,.03,.20),(-.03,s*.26,z+.06),bevel=.008); B.box('chairb',(.26,.07,.03),(.0,s*.265,z+.17),bevel=.012)
    with B.at((-.235,0,z+.02),(0,-10,0)):
        B.box('chairb',(.085,.40,.74),(0,0,.36),bevel=.035,seg=4)
        for s in (-1,1): B.box('chairr',(.115,.075,.62),(.018,s*.200,.33),(0,0,0),bevel=.032,seg=4)
        B.box('chairr',(.05,.24,.11),(.045,0,.62),bevel=.022,seg=4)
    B.build('chairo',parent=root,smooth=45); return root
def tennisball(name='tb',r=.0335):
    B=Builder(); v,f=gk.uvball(r,r,r,32,20); B.add('tennis',v,f); k=r*1.002; a=np.linspace(0,2*math.pi,61); A,C=.44,.56
    B.tube('tenseam',[tuple(k*x for x in V((A*math.cos(q)+(1-A)*math.cos(3*q)*.55,A*math.sin(q)*1.3-(1-A)*math.sin(3*q)*.55,C*1.5*math.sin(2*q))).normalized()) for q in a],r*.045,6,close=False); o=B.build(name,smooth=70); o.rotation_mode='QUATERNION'; return o
FL=None
class Flight:
    """one flight out of data/flights.npz, t counted from a. off: moves it sideways"""
    def __init__(s,f,a=5.,off=(0,0)):
        global FL
        if FL is None: FL=np.load(HERE+'/data/flights.npz')
        P=FL[f].astype(float); s.a=a; s.t=P[:,0]; q=P[:,4:8]*[1,1,-1,-1]; q/=np.linalg.norm(q,axis=1)[:,None]
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0: q[i]*=-1
        o=np.array([*off,0.]); s.q=q; s.p=np.c_[P[:,1],-P[:,2],-P[:,3]+.005]+o; s.b=np.c_[P[:,18],-P[:,19],-P[:,20]]+o; s.on=P[:,21]; s.hit=P[:,22]
    def _i(s,t): i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); return i,cl((t-s.t[i])/(s.t[i+1]-s.t[i]))
    def __call__(s,t): t+=s.a; i,f=s._i(t); m=lambda A:A[i]*(1-f)+A[i+1]*f; q=m(s.q); return V(m(s.p)),Quaternion(q/np.linalg.norm(q))
    def ball(s,t):
        t+=s.a; i,f=s._i(t)
        if s.on[i]<.5: return None
        return V(s.b[i]*(1-f)+s.b[i+1]*f)
spun=fk.spun
BEAR=V((1.20,1.13,.44)); BYAW=222.
def things(S):
    room(); strips(); desk(); poster((1.02,1.17),.36); chair((BEAR.x+.03,BEAR.y+.03),BYAW-4,BEAR.z)
    S.d=fk.drone('dr','60',()); S.d2=fk.drone('ds','60',()); S.b=gk.Bear(headset=True); S.x=fk.radio(); S.t=tennisball('tb'); S.t2=tennisball('tc')
    light('key',(-1.1,-1.0,2.35),(.1,.2,.9),(.5,.5),34,(1.,.92,.86)); bpy.data.lights['key'].spread=75*D; light('bearl',(.25,.45,2.1),(1.20,1.13,.75),(.35,.35),9,(1.,.88,.80)); light('rim',(-.9,1.2,2.2),(0,0,1.1),(.5,.3),9,(.35,.60,1.)); light('fill',(1.5,-1.3,1.6),(.2,.4,.7),(.9,.9),7,(.75,.45,1.))
