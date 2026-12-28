"""How small can you cut it? Logs: data24/cut_one.json, cut_many.json (16 motors as four 2x2 pieces, ArduCopter and an ArduMorph tune in each)"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from r24 import *
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data24/')
F=Film('cut',exposure=.25,spp=7)
S_=.30; LEG=.135; PCN=[(S_,S_),(S_,-S_),(-S_,S_),(-S_,-S_)]; MON=[(.15,.15,1),(-.15,-.15,1),(.15,-.15,-1),(-.15,.15,-1)]; SH={'whole':(0,1,2,3),'R':(0,2),'L':(1,3),**{str(i):(i,) for i in range(4)}}
cen=lambda s:np.mean([PCN[i] for i in SH[s]],0)
class Log:
    """one Path for each of 0a, 0b (the two halves of piece 0), 1, 2, 3. Origin = middle of the piece"""
    def __init__(s,f):
        R=json.load(open(D+f))['rows']; t=[r[0] for r in R]; s.p={}
        for k in ('0a','0b','1','2','3'):
            i=int(k[0]); P=[];Q=[];W=[]
            for _,g in R:
                if k in g and k[-1] in 'ab': x=g[k]; r=np.array([-(.15 if k[-1]=='a' else -.15),0,0.]); w=x[7:11] 
                else: n=next(n for n in g if n[-1] not in 'ab' and i in SH[n]); x=g[n]; r=np.array([*(np.array(PCN[i])-cen(n)),0.]); j=SH[n].index(i); w=x[7+4*j:11+4*j]
                P.append(np.array(x[:3])+q2m(np.array(x[3:7]))@r); Q.append(x[3:7]); W.append(w)
            pos=ned(np.array(P)); pos[:,2]+=LEG; s.p[k]=Path(t,pos,nedq(np.array(Q)),np.array(W))
        s.t=s.p['1'].t
    def mid(s,q): return sum((s.p[k].pos(q) for k in ('0a','1','2','3')),V())/4
ONE=Log('cut_one.json'); MANY=Log('cut_many.json')
# ---------------------------------------------------------------- models
P_('body',(.93,.50,.008),dust=.06,wear=.08); P_('blade3',(.75,.76,.76)); P_('tray',(.03,.035,.04)); P_('sawred',(.65,.015,.012),dust=.05); P_('hubteal',(.01,.36,.42),dust=.05)
mats.REG['brain']=lambda:mats.flat('brain',(.86,.20,.26),.30,Coat_Weight=.55,Coat_Roughness=.12,Subsurface_Weight=.30,Subsurface_Radius=(.012,.005,.004))
mats.REG['raw']=lambda:mats.flat('raw',(.80,.80,.80),.22,1)
def hotmat(n):
    m,t=mats.new(n); e=t('Emission',Color=(1,.22,.025),Strength=0.); t.out(e); return m
def lobe(name,side,k=1.):
    """half a brain. side +1 is x>0. Folds are cut into the shape"""
    n,m=240,140; u=np.linspace(-math.pi/2,math.pi/2,m); w=np.linspace(0,math.pi*2,n,endpoint=False); U,W=np.meshgrid(u,w,indexing='ij'); X=np.stack([np.cos(U)*np.cos(W),np.cos(U)*np.sin(W),np.sin(U)],-1)
    r=np.random.default_rng(5); p=X*np.array([1.0,1.35,1.0]); q=p.copy()
    for j in range(5): f=r.normal(size=(3,3))*(1.5+j*.55); q=q+.22/(1+j*.35)*np.sin(p@f.T+r.uniform(0,6.28,3))
    g=np.abs(np.sin(q@np.array([5.3,1.6,3.1])*1.9+1.5*np.sin(q@np.array([-1.4,4.2,2.3])+.7))); g=np.clip(g*2.1,0,1)**.7; g2=np.abs(np.sin(q@np.array([2.1,-5.1,4.4])*1.7)); g=g*np.clip(.35+g2*2.4,0,1)**.35; gb=np.abs(np.sin(q@np.array([1.0,6.2,-7.0])*1.15+1.6*np.sin(q@np.array([2.2,-3.1,-3.6])))); gb=np.clip(gb*2.1,0,1)**.7; kx=np.clip((np.abs(X[...,0])-.55)/.2,0,1); g=g*(1-kx)+gb*kx
    R=.74+.26*g; P=X*R[...,None]*np.array([.060,.074,.052]); P[...,0]=np.where(P[...,0]*side>.0012,P[...,0],side*.0012+0*P[...,0]); P[...,2]=np.where(P[...,2]<-.030,-.030+(P[...,2]+.030)*.25,P[...,2]); P=P*k; P[...,2]+=.034*k
    v=P.reshape(-1,3); f=[(a*n+b,a*n+(b+1)%n,(a+1)*n+(b+1)%n,(a+1)*n+b) for a in range(m-1) for b in range(n)]
    return geo.obj(name,geo.mesh(name,v,f,'brain',60))
def beam(B,a,b,m='body',w=.024): a,b=V(a),V(b); c=(a+b)/2; d=b-a; B.box(m,(abs(d.x)+w if abs(d.x)>1e-6 else w,abs(d.y)+w if abs(d.y)>1e-6 else w,w),c,bevel=.003)
class Piece:
    """a 2x2 quad of the grid, or one half of it (half='a' front, 'b' back)"""
    def __init__(s,name,i,half=None,brain=True,tray=True,hot=None):
        s.root=empty(name); s.root.rotation_mode='QUATERNION'; s.half=half; cx,cy=PCN[i][0],-PCN[i][1]; ix,iy=-np.sign(cx),-np.sign(cy); B=Builder(); s.spin=[]; W=.024; s.hot=None
        ok=lambda x:half is None or (x>0)==(half=='a'); H=Builder(); E=.30-.0015
        for y in (-.15,.15):               # beams along x, ending in a saw cut on the inner side
            x0,x1=sorted((-ix*.165,ix*E)); 
            if half=='a': x0=.0008
            if half=='b': x1=-.0008
            B.box('body',(x1-x0,W,W),((x0+x1)/2,y,0),bevel=.0012)
            for x in ([ix*E] if ok(ix) else [])+([0.] if half else []):
                sg=ix if x else (-1 if half=='a' else 1); xx=x if x else (.0008 if half=='a' else -.0008); B.box('raw',(.0006,W*.9,W*.9),(xx+sg*.0002,y,0)); (H if x==0 else H).box('hot_'+('x' if x else 'h'),(.004,W*1.03,W*1.03),(xx-sg*.0015,y,0),bevel=.0004)
        for x in (-.15,.15):
            if not ok(x): continue
            y0,y1=sorted((-iy*.165,iy*E)); B.box('body',(W,y1-y0,W),(x,(y0+y1)/2,0),bevel=.0012); B.box('raw',(W*.9,.0006,W*.9),(x,iy*(E+.0002),0)); H.box('hot_y',(W*1.03,.004,W*1.03),(x,iy*(E-.0015),0),bevel=.0004)
        for j,(x,y,sp) in enumerate(MON):
            y=-y
            if not ok(x): continue
            B.cyl('tray',.026,.030,(x,y,.004),seg=32,bevel=.002); B.cyl('alu',.0235,.006,(x,y,.022),seg=32,bevel=.001); B.tube('body',[(x,y,-.01),(x*1.12,y*1.12,-.07),(x*1.18,y*1.18,-LEG+.006)],.0055,8); B.cyl('rubber',.010,.012,(x*1.18,y*1.18,-LEG+.006),seg=16,bevel=.003); a=math.atan2(y,x); B.tube('wirer',[(x*.85,y*.85,.012),(x*.62,y*.62,.020),(x*.42,y*.42,.022)],.0028,6); B.tube('black',[(x*.85+.008,y*.85,.012),(x*.62+.008,y*.62,.020),(x*.42+.008,y*.42,.022)],.0028,6)
            C=Builder(); C.cyl('hubteal',.0245,.018,(0,0,.035),seg=32,bevel=.003)
            with C.at((0,0,.050)):
                from r21.craft import prop
                prop(C,.114,'blade3',sp,3,'sawred')
            C.cyl('steel',.007,.010,(0,0,.060),seg=6,bevel=.001); o=C.build(f'{name}_m{j}',parent=s.root); o.location=(x,y,0); s.spin.append((o,j,sp))
        if tray:                               # battery below, tray on top
            for sx in ((1,) if half=='a' else (-1,) if half=='b' else (1,-1)):
                B.box('lipo',(.058,.050,.036),(sx*.031,0,-.004),bevel=.004); th=np.linspace(-math.pi/2,math.pi/2,28); o=[(sx*(.0008+.084*math.cos(q)),.084*math.sin(q)) for q in (th if sx>0 else -th)]; B.plate('tray',o,.006,(0,0,.040),bevel=.0012)
                for q in np.linspace(-1.45,1.45,22): pass
                B.tube('hubteal',[(sx*(.0008+.082*math.cos(q)),.082*math.sin(q),.048) for q in np.linspace(-1.55,1.55,24)],.0048,8); [B.cyl('alu',.004,.034,(sx*.045,yy,.022),seg=10) for yy in (-.045,.045)]
            for yy in (-.034,.034):
                for sx in ((1,) if half=='a' else (-1,) if half=='b' else (1,-1)): B.box('body',(.15,.012,.010),(sx*.075,yy,-.008),bevel=.002) if False else B.tube('body',[(sx*.150,math.copysign(.150,yy),-.004),(sx*.03,yy*.9,-.012)],.0075,8)
        B.build(name+'_b',parent=s.root); h=H.build(name+'_hot',parent=s.root) if True else None; s.brain=[]
        if brain:
            for sx in ((1,) if half=='a' else (-1,) if half=='b' else (1,-1)): o=lobe(f'{name}_br{sx}',sx,1.12); o.parent=s.root; o.location=(0,0,.044); s.brain.append(o)
    def pose(s,p,q):
        s.root.location=p.pos(q); s.root.rotation_quaternion=p.quat(q); a=p.turns(q)
        for o,j,sp in s.spin: o.rotation_euler=(0,0,sp*a[j]+j)
def bridge_tray(name,parent,y,brain):
    """cut_one: one tray in the middle of each half, the brain on the right one"""
    B=Builder(); r=empty(name,parent); r.location=(-.30,0,0); B.box('lipo',(.12,.06,.036),(0,0,-.004),bevel=.004); B.cyl('tray',.084,.006,(0,0,.040),seg=48,bevel=.0012); B.tube('hubteal',[(.082*math.cos(q),.082*math.sin(q),.048) for q in np.linspace(0,6.283,49)],.0048,8); [B.cyl('alu',.004,.034,(x,yy,.022),seg=10) for x in (-.045,.045) for yy in (-.045,.045)]
    for sx in (-1,1):
        for sy in (-1,1): B.tube('body',[(sx*.150,sy*.150,-.004),(sx*.05,sy*.03,-.012)],.0075,8); B.tube('wirer',[(sx*.13,sy*.13,.014),(sx*.09,sy*.10,.022),(sx*.06,sy*.055,.024)],.0028,6); B.tube('black',[(sx*.13+.008,sy*.13,.014),(sx*.09+.008,sy*.10,.022),(sx*.06+.008,sy*.055,.024)],.0028,6)
    if not brain:
        B.cyl('label',.030,.0008,(0,0,.0436),seg=32); B.text('black','?',.045,(0,0,.0442),(0,0,90))
    B.build(name+'_b',parent=r)
    if brain:
        for sx in (1,-1): o=lobe(f'{name}_br{sx}',sx,1.12); o.parent=r; o.location=(0,0,.044)
class Saw:
    """a big circular saw on an arm. .set(centre, travel direction, angle)"""
    def __init__(s,name='saw',R=.40):
        s.root=empty(name); s.root.rotation_mode='QUATERNION'; s.wh=empty(name+'w',s.root); s.R=R; B=Builder(); n=36; o=[]
        for i in range(n):
            a=6.283*i/n; st=6.283/n
            for f,r in ((0,R),(.22,R*.985),(.55,R*.925),(.72,R*.915),(.95,R*.955)): o.append((r*math.cos(a+f*st),r*math.sin(a+f*st)))
        hl=[(R*.62*math.cos(q),R*.62*math.sin(q),R*.055) for q in np.linspace(0,6.283,6)[:-1]]
        with B.at((0,0,0),(90,0,0)):
            B.plate('sawst',o,.0035,(0,0,0),bevel=.0004,holes=hl); B.cyl('sawred',R*.44,.0052,(0,0,0),seg=64,bevel=.0006); B.cyl('p_white',R*.36,.0058,(0,0,0),seg=64,bevel=.0004); B.cyl('sawred',R*.30,.0064,(0,0,0),seg=64,bevel=.0004); B.cyl('steel',R*.12,.030,(0,0,0),seg=32,bevel=.003); B.cyl('steel',R*.05,.056,(0,0,0),seg=6,bevel=.003)
        B.build(name+'_w',parent=s.wh); s.wh.rotation_mode='XYZ'
        C=Builder(); C.cyl('sawred',.075,.16,(0,-.12,0),'y',32,.01); C.cyl('black',.05,.05,(0,-.21,0),'y',32,.008); C.box('p_grey',(.09,.05,2.6),(0,-.10,1.35),bevel=.008); C.box('body',(.10,.012,.35),(0,-.071,.62),bevel=.003)
        for i in range(4): C.box('black',(.10,.013,.030),(0,-.0645,.50+i*.085),(0,35,0),bevel=.001)
        C.build(name+'_a',parent=s.root)
    def set(s,c,d,ang): s.root.location=c; d=V(d); s.root.rotation_quaternion=Quaternion((0,0,1),math.atan2(d.y,d.x)); s.wh.rotation_euler=(0,ang,0)
@mat
def sawst(): return mats.paint('sawst',(.70,.71,.72),.24,1,wear=.15,dust=.05,scuff=.7,size=.4,edge=0)
P_('wall2',(.46,.50,.50),rough=.85,coat=0,size=2.5,dust=.35,wear=.25); P_('roof2',(.34,.35,.35),rough=.8,coat=0,size=2.5)
HOT={}
def hot(n,v):
    for i in HOT.get(n,[]): i.default_value=v
def place(S):
    for n in ('hot_x','hot_y','hot_h'):
        mats.REG[n]=(lambda n:lambda:hotmat(n))(n); HOT.clear()
    places.hall(L=24,W=15,H=8,sun=(58,23),wet=.35)
    a,b=mats.get('wall2'),mats.get('roof2')
    for o in bpy.data.objects:
        if o.type=='MESH':
            for i,m in enumerate(o.data.materials):
                if m and m.name.split('.')[0]=='hallw': o.data.materials[i]=a
                if m and m.name.split('.')[0]=='roofm': o.data.materials[i]=b
def grab():
    HOT.clear()
    for m in bpy.data.materials:
        b=m.name.split('.')[0]
        if b in ('hot_x','hot_y','hot_h'): HOT.setdefault(b,[]).append(next(n for n in m.node_tree.nodes if n.type=='EMISSION').inputs['Strength'])
def body(p,q,v): return p.pos(q)+p.quat(q)@V(v)
CUT1=8.2225; C1=10.2138; C2=13.0212; C3=33.376
@F.scene('one')
def one(S):
    place(S); S.pc={k:Piece('o'+k,int(k[0]),k[1:] or None,False,False) for k in ('0a','0b','1','2','3')}
    bridge_tray('tr',S.pc['0a'].root,0,True); bridge_tray('tl',S.pc['1'].root,0,False); S.saw=Saw(); S.sp=fx.sparks(); S.d=fx.Dust('dust',(.26,.24,.22),dens=1.); S.deb=fx.Debris('bits','body',size_,floor=.0,k=.4,seed=4) if False else fx.Debris('bits','tray',floor=0.,k=.3,bounce=.35,seed=4)
    P=ONE.p; c=(P['0a'].pos(CUT1)+P['1'].pos(CUT1)+P['2'].pos(CUT1)+P['3'].pos(CUT1))/4; S.c=c
    for x in (.45,.15,-.15,-.45): S.sp.add(CUT1-.02+(-x)*.16-.02,c+V((0,x,0)),V((0,-3.4,1.7)),3.2,170,(.0016,.0042),(.012,.02,.02),dt=.05)
    l=P['1'].pos(9.02); S.ih=9.0
    b=(P['1'].pos(9.1)+P['3'].pos(9.1))/2; S.b=b; S.d.add(9.0,(b.x,b.y,.05),(0,0,.4),40,1.9,(.10,.55),(.6,1.6),(.25,.45,.03),a=.16); S.deb.add(9.0,(b.x,b.y,.05),V((0,0,2.4)),2.2,60,(.004,.016),(.25,.4,.04)); S.sp.add(9.0,(b.x,b.y,.04),V((0,0,1.6)),2.6,90,(.0014,.003),(.25,.4,.03)); grab()
def pone(S,q,saw=True,h=0.):
    for k,p in S.pc.items(): p.pose(ONE.p[k],q)
    S.sp.at(q); S.d.at(q); S.deb.at(q); show(S.saw,saw); u=(q-CUT1)
    if saw: S.saw.set(S.c+V((0,-u*6.2-.02,.10)),(0,-1,0),q*38)
    g=6*math.exp(-max(0,u)*1.1) if u>-.02 else 0; hot('hot_y',g); hot('hot_x',0); hot('hot_h',0)
def one_(S,q,**k): pone(S,q,**k); return ONE.p
@F.shot(.9,'one')
def hook(S,t):
    q=8.205+.075*t+.10*ease(t,.35,.9); one_(S,q); cam(S.c+V((.98-.15*t,1.08,.66)),S.c+V((-.02,.02,.10)),52,focus=1.6,fstop=7,t=t,held=1.2,hits=[(0,.6)])
@F.shot(1.0,'one')
def still(S,t):
    q=lerp(8.355,8.47,t/1.); one_(S,q,saw=False); cam(S.c+V((-.15,1.75-.12*t,-.50)),S.c+V((0,0,-.08)),50,focus=1.6,fstop=7,t=t,held=.9)
@F.shot(.8,'one')
def fallone(S,t):
    q=lerp(8.52,9.04,t/.8); P=one_(S,q,saw=False); cam(V((S.b.x-.55,S.b.y+1.25,.22)),V((S.b.x+.12,S.b.y,max(.35,P['1'].pos(q).z*.62+.42))),58,focus=1.4,fstop=9,t=t,held=.7,hits=[(.75,1.2)])
@F.shot(1.1,'one')
def thud(S,t):
    q=lerp(8.985,9.65,t/1.1); P=one_(S,q,saw=False); cam(V((S.b.x-.95,S.b.y+1.5,.26)),V((S.b.x+.16,S.b.y,1.02)),66,focus=1.7,fstop=11,t=t,held=.7,hits=[(.03,1.)])
@F.shot(.95,'one')
def brainy(S,t):
    q=lerp(9.6,10.4,t/.95); P=one_(S,q,saw=False); c=body(P['0a'],q,(-.30,0,.075)); a=2.1-.35*t; cam(c+V((.50*math.cos(a),.50*math.sin(a),.24-.05*t)),c+V((0,0,-.02)),50,focus=c,fstop=5,t=t,held=.4)
@F.shot(.75,'one')
def none(S,t):
    q=lerp(10.2,10.7,t/.75); P=one_(S,q,saw=False); c=body(P['1'],q,(-.30,0,.04)); cam(c+V((-.16,.36-.05*t,.44)),c+V((0,0,-.0)),52,focus=c,fstop=5,t=t,held=.4)
# ---------------------------------------------------------------- four brains
@F.scene('many')
def many(S):
    place(S); S.pc={k:Piece('m'+k,int(k[0]),k[1:] or None) for k in ('0a','0b','1','2','3')}; S.saw=Saw(); S.saw2=Saw('sawb',.34); S.sp=fx.sparks(); S.d=fx.Dust('dust',(.26,.24,.22),dens=1.); S.deb=fx.Debris('bits','brain',floor=0.,k=.3,bounce=.25,seed=4); P=MANY.p
    c=S.c1=MANY.mid(C1)
    for x in (.45,.15,-.15,-.45): S.sp.add(C1-.02+(-x)*.16-.02,c+V((0,x,0)),V((0,-3.4,1.7)),3.2,150,(.0016,.0042),(.012,.02,.02),dt=.05)
    S.cR=(P['0a'].pos(C2)+P['2'].pos(C2))/2; S.cL=(P['1'].pos(C2)+P['3'].pos(C2))/2
    for c in (S.cR,S.cL):
        for x in (.15,-.15): S.sp.add(C2-.02+(-x)*.16-.02,c+V((x,0,0)),V((-3.4,0,1.7)),3.2,140,(.0016,.0042),(.02,.012,.02),dt=.05)
    c=S.c3=P['0a'].pos(C3)
    for x in (.15,0,-.15): S.sp.add(C3-.02+(-x)*.16-.02,c+V((x,0,0)),V((-3.4,0,1.7)),3.2,150,(.0016,.0042),(.02,.012,.02),dt=.05)
    S.deb.add(C3-.02,c+V((0,0,.08)),V((-1.2,0,1.8)),1.3,46,(.003,.010),(.05,.01,.03))
    for k,t0 in (('0b',34.30),('0a',36.06)):
        b=P[k].pos(t0+.05); S.d.add(t0,(b.x,b.y,.05),(0,0,.4),34,1.7,(.08,.45),(.6,1.6),(.15,.15,.03),a=.16); S.sp.add(t0,(b.x,b.y,.04),V((0,0,1.6)),2.4,80,(.0014,.003),(.15,.15,.03)); S.deb.add(t0,(b.x,b.y,.06),V((0,0,1.6)),1.4,26,(.003,.010),(.1,.1,.04))
    grab()
def pm(S,q,saw=0):
    for k,p in S.pc.items(): p.pose(MANY.p[k],q)
    S.sp.at(q); S.d.at(q); S.deb.at(q); show(S.saw,saw>0); show(S.saw2,saw==2); f=lambda u:7*math.exp(-u*1.1) if u>-.02 else 0
    if saw==1: S.saw.set(S.c1+V((0,-(q-C1)*6.2-.02,.10)),(0,-1,0),q*38)
    if saw==2: S.saw.set(S.cR+V((-(q-C2)*6.2,0,.10)),(-1,0,0),q*38); S.saw2.set(S.cL+V((-(q-C2)*6.2,0,.10)),(-1,0,0),q*38)
    if saw==3: S.saw.set(S.c3+V((-(q-C3)*(6.2 if q>C3-.2 else 1.2)+(0 if q>C3-.2 else 1.),0,.12)),(-1,0,0),q*38)
    hot('hot_y',f(q-C1) if q<20 else 0); hot('hot_x',f(q-C2) if q<20 else 0); hot('hot_h',f(q-C3)); return MANY.p
@F.shot(.8,'many')
def four(S,t):
    q=lerp(9.2,9.9,t/.8); pm(S,q); c=MANY.mid(q); a=1.05+.5*t; cam(c+V((1.0*math.cos(a),1.0*math.sin(a),.72)),c+V((0,0,.02)),52,focus=1.05,fstop=6,t=t,held=.6)
@F.shot(1.2,'many')
def halves(S,t):
    q=C1-.03+.16*min(t,.35)/.35+ease(t,.35,1.2)*1.15; pm(S,q,1 if q<C1+.4 else 0); cam(S.c1+V((.30,1.95,.62+.12*t)),S.c1+V((.02,0,-.04)),52,focus=1.9,fstop=8,t=t,held=.8,hits=[(.1,.7)])
@F.shot(2.0,'many',exposure=.60)
def quarters(S,t):
    q=C2-.035+.16*min(t,.45)/.45+ease(t,.45,2.0)*.80; pm(S,q,2 if q<C2+.4 else 0); c=(S.cR+S.cL)/2; k=ease(t,.3,2.); cam(c+V((2.75-.45*k,.22,1.50+.45*k)),c+V((.25-.15*k,-.02,-.12)),60,focus=2.6,fstop=11,t=t,held=.7,hits=[(.15,.8)])
@F.shot(1.9,'many')
def inside(S,t):
    q=lerp(19.0,21.1,t/1.9); P=pm(S,q); p=P['3'].pos(q); c=V((p.x*.38,p.y*.38,3.55)); cam(c,p+V((0,0,.02)),58,focus=p,fstop=7,t=t,held=.6)
@F.shot(1.6,'many')
def click(S,t):
    q=lerp(23.6,26.17,ease(t,0,1.05)**.8) if t<1.05 else 26.17+.55*(t-1.05); pm(S,q); c=MANY.mid(q); a=2.2-.25*t; e=lerp(2.35,1.85,ease(t,0,1.1)); cam(c+V((.62*e*math.cos(a),.62*e*math.sin(a),.62*e)),c+V((0,0,-.02)),54,focus=e,fstop=9,t=t,held=.4,hits=[(1.05,.9)])
@F.shot(1.0,'many')
def smaller(S,t):
    q=lerp(32.7,33.16,t/1.); P=pm(S,q,3); p=P['0a'].pos(q); cam(p+V((-.62+.05*t,.78,.42)),p+V((.10,0,.05)),54,focus=p,fstop=6,t=t,held=.6)
@F.shot(1.1,'many')
def last(S,t):
    q=lerp(C3-.035,C3+.17,t/1.1); P=pm(S,q,3); p=S.c3; cam(p+V((.90-.05*t,-.34,.40)),p+V((0,0,.0)),50,focus=p,fstop=7,t=t,held=1.1,hits=[(.15,.8)])
@F.shot(1.0,'many')
def stone(S,t):
    q=lerp(33.68,34.46,t/1.); P=pm(S,q); b=P['0b'].pos(34.35); z=P['0b'].pos(q).z; cam(V((b.x+.55,b.y+.85,.22)),V((b.x+.03,b.y,max(.22,z*.80+.12))),56,focus=1.1,fstop=9,t=t,held=.7,hits=[(.80,1.1)])
@F.shot(1.1,'many')
def spin(S,t):
    q=lerp(35.05,36.16,t/1.1); P=pm(S,q); p=P['0a'].pos(q); b=P['0a'].pos(36.1); e=p+V((.42,.92,.22)); e.z=max(.26,e.z); cam(e,p+V((0,0,-.03)),54,focus=p,fstop=7,t=t,held=.7,hits=[(1.0,1.)])
@F.shot(1.3,'many')
def end(S,t):
    q=lerp(36.14,36.37,cl(t/1.3,0,1)); P=pm(S,q); b=P['0b'].pos(q); e=V((b.x+.50,b.y+.62,.20)); cam(e,b+V((-.10,-.12,.40)),80,focus=.85,fstop=9,t=t,held=.5)
    u=ease(t,1.0,1.3); show(S.saw,t>1.0)
    if t>1.0: S.saw.set(e+V((-1.3+1.05*u,-.35,.25)),(1,.35,0),t*70)
s=F.start
F.text(-.2,.9,'I cut it\nin *half.*',hook=True); F.text(s('still'),s('fallone'),'Does it\n*still* fly?'); F.text(s('thud')+.12,s('brainy'),'*One* half does.',y=330); F.text(s('brainy'),s('none')+.6,'Only one got\nthe *brain.*')
F.text(s('four'),s('halves')+.9,'So each piece\ngets *one.*',y=330); F.number(s('quarters')+.45,s('inside'),lambda t:'4','pieces',y=930); F.text(s('inside'),s('click')-.4,'Still *flying.*',y=330); F.text(s('click')+1.05,s('smaller'),'Good as *new.*',y=330); F.text(s('smaller'),s('last'),'*Smaller?*',y=330); F.text(s('end'),s('end')+1.1,'*Four* motors.\nNot two.',y=330)
MAPT=dict(hook=(0,8.205,8.38),still=(0,8.355,8.47),fallone=(0,8.52,9.04),thud=(0,8.985,9.65),brainy=(0,9.6,10.4),none=(0,10.2,10.7),four=(1,9.2,9.9),halves=(1,C1-.03,C1+1.28),quarters=(1,C2,C2+1.2),inside=(1,19.0,21.1),click=(1,23.6,26.5),smaller=(1,32.7,33.16),last=(1,C3-.035,C3+.17),stone=(1,33.68,34.46),spin=(1,35.05,36.16),end=(1,36.14,36.37))
def snd(m):
    ts=np.arange(0,F.dur,1/60.); st=F.start; m.room='hall'; R=[]; G=[]; W=(('0a',0),('2',0),('2',3),('1',0),('3',1),('0b',1))
    lev=dict(hook=.45,still=.34,fallone=.34,thud=.22,brainy=.5,none=.10,four=.5,halves=.45,quarters=.45,inside=.55,click=.40,smaller=.42,last=.40,stone=.22,spin=.42,end=.16)
    for t in ts:
        x,_=F.at(int(t*30)); L,a,b=MAPT[x.name]; u=(t-st(x.name))/x.dur; P=(ONE,MANY)[L].p; q=lerp(a,b,u); R.append([P[k].rot(q)[j]/6.283 for k,j in W]); G.append(lev[x.name])
    m.motors(ts,np.array(R)*.8,np.array(G),blades=3)
    sawcut(m,-.3,1.0,.55,[(-.2,.42)]); sawcut(m,st('halves')-.05,st('halves')+.9,.42,[(st('halves')+.03,st('halves')+.40)]); sawcut(m,st('quarters')-.05,st('quarters')+1.0,.45,[(st('quarters')+.03,st('quarters')+.5)]); sawcut(m,st('smaller')+.05,st('last')+.95,.6,[(st('last'),st('last')+.42)]); sawcut(m,st('end')+.95,F.dur,.6)
    for t,g in ((.03,.5),(st('halves')+.12,.4),(st('quarters')+.14,.45),(st('last')+.12,.55)): m.hit('metal',t,g,boomy=.2)
    m.whoosh(st('fallone')+.62,.5,.8); h=st('thud')+.02; m.hit('crash',h,.75,boomy=.8); m.hit('metal',h+.02,.6); m.hit('metal',h+.33,.22,boomy=0)
    m.pop(st('brainy')+.03,.25); m.pop(st('none')+.03,.18); [m.pop(st('four')+.05+i*.10,.2) for i in range(4)]; [m.whoosh(st('inside')+x,.32,.5) for x in (.1,1.0)]
    c=st('click')+1.05; m.riser(c,1.0,.28); m.hit('metal',c,.55,boomy=.6); m.tick(c+.03,.5)
    h=st('stone')+.80; m.whoosh(h-.1,.5,.8); m.hit('splash',h,.35); m.hit('metal',h,.6); m.hit('thud',h,.9,boomy=.9); h=st('spin')+1.0; m.whoosh(h-.05,.4,.7); m.hit('crash',h,.6); m.hit('splash',h+.01,.3); m.tick(st('end')+.05,.3)
    m.music(st('thud'),hush=(st('smaller')+.1,st('last')+.05),hits=[c],end=None,mood='sneaky')
F.sound=snd
F.flashes+=[(s('click')+1.05,.35)]
if __name__=='__main__': F.main()
