"""How many drones lift a car? Logs: data24/car_4, car_8, car_12, car_16_q5 (big octocopters, ArduCopter, ArduMorph tune, ropes and car springs in my own physics)"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from r24 import *
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data24/')
F=Film('car',exposure=-.62,spp=6)
class Log:
    def __init__(s,f):
        d=json.load(open(D+f)); R=d['rows']; t=[r[0] for r in R]; a=np.array([r[1] for r in R]); s.car=Path(t,ned(a[:,:3]),nedq(a[:,3:7])); s.hook=[V((h[0],-h[1],-h[2])) for h in d['hook']]; s.L=d['L']; s.dr=[]; s.w=[]
        for i in range(len(R[0])-2): b=np.array([r[2+i] for r in R]); s.dr.append(Path(t,ned(b[:,:3])+np.array([0,0,.22]),nedq(b[:,3:7]),b[:,7:8]))
LG={4:Log('car_4.json'),8:Log('car_8.json'),12:Log('car_12.json'),16:Log('car_16_q5.json')}
P_('red',(.36,.004,.006),rough=.18,coat=1.,wear=.02,dust=.05,scuff=.10); P_('cream',(.80,.76,.64),rough=.2,coat=1.,wear=.02,dust=.05,scuff=.1); P_('frame',(.85,.36,.004),wear=.25,dust=.1); P_('arm8',(.85,.36,.004),wear=.06,dust=.05); P_('bl8',(.80,.80,.80),wear=.05,dust=.05); P_('tip8',(.70,.02,.015),dust=.05); P_('hub8',(.012,.30,.38),dust=.05,wear=.06)
mats.REG['cglass']=lambda:mats.flat('cglass',(.012,.018,.022),.03,Coat_Weight=1.); mats.REG['chrome']=lambda:mats.flat('chrome',(.78,.78,.80),.10,1); mats.REG['lampg']=lambda:mats.flat('lampg',(.75,.75,.70),.08,Coat_Weight=1.); mats.REG['tail']=lambda:mats.flat('tail',(.45,.006,.006),.08,emit=.25,Coat_Weight=1.) if True else None; mats.REG['inner']=lambda:mats.flat('inner',(.008,.008,.008),.9); mats.REG['rope']=lambda:mats.flat('rope',(.90,.87,.75),.6); mats.REG['strapo']=lambda:mats.flat('strapo',(.012,.16,.55),.6)
Z0=-.55
def sw(x): return .80*max(0.,1-(abs(x)/1.93)**6)**.42
def top(x):
    return float(np.interp(x,[-1.86,-1.80,-1.66,-1.35,-.9,.6,.85,1.2,1.5,1.68,1.80,1.86],[.60,.70,.80,.89,.94,.95,.94,.90,.85,.78,.68,.58]))
def bot(x): return float(np.interp(abs(x),[0,1.3,1.6,1.8,1.86],[.24,.24,.27,.34,.42]))
def ring(x,n=88):
    w,t,b=sw(x),top(x),bot(x); o=[]
    for i in range(n):
        a=6.2832*i/n; c,s=math.cos(a),math.sin(a); e=.40 if s>0 else .30; y=math.copysign(abs(c)**e,c); z=math.copysign(abs(s)**(.62 if s>0 else .45),s); m=.56
        zz=m+(t-m)*z if z>0 else m+(m-b)*z; tuck=1-.10*max(0,-z)**2-.07*max(0,z)**2; o.append((x,w*y*tuck,zz+Z0))
    return o
def side(x,z):
    r=[p for p in ring(x,360) if p[1]>0]; r.sort(key=lambda p:p[2]); return float(np.interp(z,[p[2] for p in r],[p[1] for p in r]))
def retro(name='car'):
    """a small red city car from the sixties, my own shape. Origin at its centre of mass, ground .55 below"""
    root=empty(name); root.rotation_mode='QUATERNION'
    xs=np.r_[-1.86,-1.845,-1.82,-1.78,np.linspace(-1.72,1.72,87),1.78,1.82,1.845,1.86]; n=88; v=[p for x in xs for p in ring(x,n)]; f=[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(len(xs)-1) for j in range(n)]
    f=[q[::-1] for q in f]; k=len(v); 
    for i,s in ((0,1),(len(xs)-1,-1)):
        c=np.mean(v[i*n:i*n+n],0); v.append(tuple(c)); f+=[((i*n+j,i*n+(j+1)%n,k,k) if s>0 else (i*n+(j+1)%n,i*n+j,k,k)) for j in range(n)]; k+=1
    me=bpy.data.meshes.new('body'); me.from_pydata([tuple(p) for p in v],[],[tuple(dict.fromkeys(q)) for q in f]); [me.materials.append(mats.get(m)) for m in ('red','cream','inner')]
    for p in me.polygons:
        c=p.center; p.material_index=1 if (.07<abs(c.y)<.215 and p.normal.z>.35 and c.x>.2) else 0
    me.shade_smooth(); o=geo.obj('body',me,root)
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    for x in (1.25,-1.25):       # wheel arches
        C=Builder(); C.cyl('inner',.375,2.4,(x,0,.33+Z0),'y',64); c=C.build('cut'); m=o.modifiers.new('b','BOOLEAN'); m.object=c; m.operation='DIFFERENCE'; m.solver='EXACT'; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); nm=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=nm; bpy.data.objects.remove(c)
    for m_ in range(len(o.data.materials)):
        pass
    o.data.set_sharp_from_angle(angle=.7) if hasattr(o.data,'set_sharp_from_angle') else None
    # cabin: glass with painted pillars and roof
    B=Builder(); H=np.r_[0,.05,.10,np.linspace(.13,.84,16),.87,.92,.96,1.0]; NS=160; v=[]; mt=[]
    def out(h,s,grow=0.):
        xf=.86-.50*h-.06*h*h; xr=-1.32+.36*h+.10*h*h; wy=.695-.145*h; a=6.2832*s/NS; c,q=math.cos(a),math.sin(a); e=2/5.5; return ((xf+xr)/2+(xf-xr)/2*math.copysign(abs(c)**e,c)+0,wy*math.copysign(abs(q)**e,q),.90+Z0+.46*h)
    for h in H: v+=[out(h,s) for s in range(NS)]
    for k,(sc,dz) in enumerate(((.985,.016),(.94,.032),(.80,.050),(.5,.064),(.2,.069))):
        for s in range(NS): p=out(1,s); cx=(.30-.86)/2; v.append((cx+(p[0]-cx)*sc,p[1]*sc,p[2]+dz))
    nr=len(H)+5; f=[]; m=[]
    for i in range(nr-1):
        for s in range(NS):
            f.append((i*NS+s,i*NS+(s+1)%NS,(i+1)*NS+(s+1)%NS,(i+1)*NS+s)); w='cream'
            if i<len(H)-1:
                h=(H[i]+H[i+1])/2; p=out(h,s+.5); xf=.86-.50*h-.06*h*h; xr=-1.32+.36*h+.10*h*h; wy=.695-.145*h; front=xf-p[0]<.10; rear=p[0]-xr<.10; w='red'
                if .115<h<.855:
                    if (front or rear) and abs(p[1])<wy-.085: w='cglass'
                    elif not front and not rear and abs(p[1])>wy*.9 and xr+.17<p[0]<xf-.13 and abs(p[0]+.36)>.035: w='cglass'
                elif h>.9: w='cream'
            m.append(w)
    f.append(tuple(range((nr-1)*NS,nr*NS))); m.append('cream'); me=bpy.data.meshes.new('cab'); me.from_pydata(v,[],f); N=('red','cream','cglass'); [me.materials.append(mats.get(x)) for x in N]; me.polygons.foreach_set('material_index',[N.index(x) for x in m]); me.shade_smooth(); geo.obj('cab',me,root)
    B=Builder(); g=lambda x,z,o=.0015:(x,side(x,z+Z0)+o,z+Z0)
    for sy in (1,-1):
        S=lambda p:(p[0],p[1]*sy,p[2])
        for x in (.60,-.40): B.tube('inner',[S(g(x,z)) for z in np.linspace(.30,.905,14)],.0045,6)
        B.tube('inner',[S(g(x,.30)) for x in np.linspace(-.40,.60,12)],.0045,6); B.tube('chrome',[S(g(x,.66,.004)) for x in np.linspace(-1.55,1.5,40)],.010,8); B.tube('chrome',[S(g(x,.27,.0)) for x in np.linspace(-.80,.80,16)],.022,8)
        p=g(-.27,.76,.012); B.box('chrome',(.13,.022,.022),S((p[0],p[1]+.012,p[2])),bevel=.009)
        for x in (1.25,-1.25): B.tube('red',[S((x+.383*math.cos(a),side(x+.383*math.cos(a),.33+.383*math.sin(a)+Z0)-.004,.33+.383*math.sin(a)+Z0)) for a in np.linspace(-.12,math.pi+.12,26)],.016,8)
        # headlight, small light, tail light
        x=1.70; B.lathe('red',[(.0,-.24),(.115,-.20),(.128,.02),(.120,.045)],at=(x-.02,sy*.50,.70+Z0),axis='x',seg=48); B.lathe('chrome',[(.095,.030),(.124,.040),(.126,.055),(.108,.066),(.098,.058)],at=(x-.02,sy*.50,.70+Z0),axis='x',seg=48); B.lathe('lampg',[(.100,.050),(.075,.075),(.035,.088),(0,.091)],at=(x-.02,sy*.50,.70+Z0),axis='x',seg=48)
        B.lathe('chrome',[(0,-.05),(.050,-.03),(.052,.0),(.044,.006)],at=(-1.775,sy*.52,.64+Z0),axis='x',seg=32,r=(0,180,0)); B.lathe('tail',[(.044,.002),(.030,.024),(0,.030)],at=(-1.775,sy*.52,.64+Z0),axis='x',seg=32,r=(0,180,0))
        B.tube('chrome',[(.50,sy*.68,.93+Z0),(.54,sy*.78,.97+Z0),(.56,sy*.83,1.02+Z0)],.009,8); B.lathe('chrome',[(0,-.035),(.035,-.028),(.058,-.004),(.060,.008),(.05,.010)],at=(.56,sy*.845,1.04+Z0),axis='x',seg=28,r=(0,180,0))
        for q in (.0,): B.tube('black',[(.80,sy*.12+.0,.955+Z0),(.62,sy*.33,1.10+Z0)],.006,6)
    for z in (.50,.545,.59,.635): B.box('chrome',(.05,.56-abs(z-.57)*1.2,.014),(1.862,0,z+Z0),bevel=.005)
    B.box('inner',(.05,.55,.17),(1.845,0,.567+Z0),bevel=.02)
    for sx in (1,-1): B.tube('chrome',[(sx*(1.95-.26*abs(y/.74)**3.2),y,.415+Z0) for y in np.linspace(-.76,.76,25)],.036,12); [B.box('chrome',(.05,.05,.15),(sx*1.94,y,.43+Z0),bevel=.02) for y in (.28,-.28)]
    B.box('label',(.012,.44,.10),(1.985,0,.415+Z0),bevel=.004); B.text('black','HELP',.085,(1.993,0,.413+Z0),(90,0,90)); B.box('label',(.012,.44,.10),(-1.985,0,.415+Z0),bevel=.004); B.text('black','HELP',.085,(-1.993,0,.413+Z0),(90,0,-90))
    B.box('inner',(3.0,1.0,.16),(0,0,.24+Z0),bevel=.03); B.tube('steel',[(-.9,.25,.17+Z0),(-1.4,.28,.17+Z0),(-1.92,.30,.22+Z0)],.026,10); [B.cyl('inner',.05,1.36,(x,0,.33+Z0),'y',16) for x in (1.25,-1.25)]
    # lifting frame and straps
    zf=.85; [B.tube('frame',[(-.93,y,zf),(.93,y,zf)],.034,12) for y in (.6,-.6)]; [B.tube('frame',[(x,-.68,zf),(x,.68,zf)],.034,12) for x in (.85,0,-.85)]
    for x in (.85,-.85):
        for y in (1,-1):
            B.cyl('chrome',.030,.05,(x,y*.6,zf+.05),seg=16,bevel=.006); B.tube('chrome',[(x+.045*math.cos(a),y*.6,zf+.10+.045*math.sin(a)) for a in np.linspace(0,6.283,20)],.011,8); xs_=x*.80; pts=[(x*.98,y*.66,zf-.02),(xs_,y*.80,.72+Z0),(xs_,y*(side(xs_,.5+Z0)+.012),.50+Z0),(xs_,y*(side(xs_,.30+Z0)+.012),.30+Z0),(xs_,y*.5,.19+Z0)]; w=.028
            B.loft('strapo',[[(p[0]-w,p[1],p[2]),(p[0]+w,p[1],p[2]),(p[0]+w,p[1]+y*.004,p[2]+.003),(p[0]-w,p[1]+y*.004,p[2]+.003)] for p in pts])
    B.build('trim',parent=root); W=[]
    for x in (1.25,-1.25):
        for y in (.70,-.70):
            B=Builder(); s=1 if y>0 else -1
            with B.at((0,0,0),(0,0,0 if s>0 else 180)):
                B.lathe('rubber',[(.215,-.085),(.270,-.092),(.305,-.080),(.318,-.055),(.320,0),(.318,.055),(.305,.080),(.270,.092),(.215,.085),(.205,0)],axis='y',seg=64); B.lathe('cream',[(.226,.0895),(.262,.0935)],axis='y',seg=64); B.lathe('cream',[(.0,.02),(.12,.035),(.185,.045),(.205,.080),(.216,.084),(.218,.070),(.205,-.07)],axis='y',seg=64); B.lathe('chrome',[(.115,.040),(.112,.070),(.085,.094),(.04,.106),(0,.109)],axis='y',seg=48)
                for i in range(12): a=6.283*i/12; B.cyl('inner',.016,.004,(.155*math.cos(a),.0425,.155*math.sin(a)),'y',14)
                for i in range(60): a=6.283*i/60; B.box('rubber',(.006,.13,.016),(.3185*math.cos(a),0,.3185*math.sin(a)),(0,-math.degrees(a),0))
            o=B.build('wheel',parent=root); o.location=(x,y,.32+Z0); W.append(o)
    return root,W
def octa(name):
    """body and one propeller of the lifter: arm 1.15 m, 32 inch props. Returns the objects to copy"""
    B=Builder(); root=empty(name); root.rotation_mode='QUATERNION'
    B.lathe('hub8',[(0,-.10),(.20,-.10),(.26,-.07),(.27,0),(.25,.07),(.16,.12),(0,.13)],seg=8); B.box('lipo',(.30,.16,.12),(.0,.09,.18),bevel=.012); B.box('lipo',(.30,.16,.12),(.0,-.09,.18),bevel=.012); B.box('strap',(.05,.36,.126),(.07,0,.18),bevel=.006); B.box('strap',(.05,.36,.126),(-.07,0,.18),bevel=.006); B.cyl('chrome',.03,.16,(0,0,-.17),seg=16); B.cyl('tip8',.06,.03,(0,0,-.115),seg=24,bevel=.006)
    M=[]
    for i,a in enumerate((0,180,45,135,-45,-135,-90,90)):
        with B.at(r=(0,0,-a)):
            B.cyl('arm8',.030,.98,(.68,0,0),'x',20); B.cyl('black',.036,.10,(.30,0,0),'x',20); B.cyl('black',.085,.05,(1.15,0,.03),seg=28,bevel=.006); B.cyl('chrome',.078,.05,(1.15,0,.075),seg=28,bevel=.008)
        q=math.radians(-a); M.append((1.15*math.cos(q),1.15*math.sin(q),.125))
    for sx in (.5,-.5): B.tube('arm8',[(sx*.45,.18,-.06),(sx*.62,.42,-.40)],.018,10); B.tube('arm8',[(sx*.45,-.18,-.06),(sx*.62,-.42,-.40)],.018,10); B.tube('black',[(sx*.62-.35,.42,-.41),(sx*.62+.35,.42,-.41)],.022,10); B.tube('black',[(sx*.62-.35,-.42,-.41),(sx*.62+.35,-.42,-.41)],.022,10)
    b=B.build(name+'_b',parent=root); pr=[]
    from r21.craft import prop
    for sp in (1,-1): C=Builder(); prop(C,.406,'bl8',sp,2,'tip8',.35); pr.append(C.build(name+f'_p{sp}'))
    return root,b,pr,M
class Fleet24:
    def __init__(s,L):
        s.L=L; n=len(L.dr); _,b,pr,M=octa('o0'); s.d=[]; bl=b.data
        for i in range(n):
            r=empty(f'd{i}'); r.rotation_mode='QUATERNION'; geo.obj('b',bl,r); sp=[]
            for j,m in enumerate(M): o=geo.obj('p',pr[j in (1,3,4,7) if False else j%2].data,r); o.location=m; sp.append((o,1 if j%2==0 else -1))
            s.d.append((r,sp))
        for o in (b,*pr): bpy.data.objects.remove(o)
        B=Builder(); B.cyl('rope',1,1,(0,0,.5),seg=8); g=B.build('seg'); s.NS=60 if n==16 else 10; s.seg=[]
        for i in range(n):
            for k in range(s.NS): o=geo.obj('r',g.data); o.rotation_mode='QUATERNION'; s.seg.append(o)
        bpy.data.objects.remove(g)
    def pose(s,q,gone=()):
        L=s.L; cp,cq=L.car.pos(q),L.car.quat(q)
        for i,((r,sp),p) in enumerate(zip(s.d,L.dr)):
            r.location=p.pos(q); r.rotation_quaternion=p.quat(q); a=p.turns(q)[0]
            for j,(o,k) in enumerate(sp): o.rotation_euler=(0,0,k*a+j*1.3)
            A=p.pos(q)+p.quat(q)@V((0,0,-.25)); H=cp+cq@(L.hook[i]+V((0,0,.10))); d=(A-H).length; sag=max(0.,L.L[i]-d); h=math.sqrt(max(0.,.375*(L.L[i]**2-d*d))) if sag>.02 else 0.; P=[]
            if h: P=loose(np.array(H),np.array(A),min(h,14),i,s.NS)
            else: P=[H.lerp(A,k/s.NS) for k in range(s.NS+1)]
            for k in range(s.NS): o=s.seg[i*s.NS+k]; e=P[k+1]-P[k]; o.location=P[k]; o.rotation_quaternion=V((0,0,1)).rotation_difference(e); w_=.0085 if h else .011; o.scale=(w_,w_,max(e.length,.001)*1.004)
def loose(H,A,h,i,n):
    'a loose rope: droops, rounds off where it meets the ground, and lies there in slow waves'
    u=np.linspace(0,1,500)**1.5; X=H+(A-H)*u[:,None]; y=(X[:,2]-h*4*u*(1-u)-.012)/.12; lie=1/(1+np.exp(np.clip(y*.6+1.5,-40,40))); X[:,2]=.012+.12*np.logaddexp(0,y); X[0]=H
    r=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; d=A-H; f=np.array([d[1],-d[0],0]); f/=max(np.linalg.norm(f),1e-6); g=np.array([d[0],d[1],0])/max(np.linalg.norm(d[:2]),1e-6); e=np.clip((r[-1]-r)/1.,0,1)
    on=np.cumsum(lie*np.gradient(r)); a=lie*np.clip(on/1.2,0,1)*e; X+=np.outer(a*(.30*np.sin(on*2.6+i)-.30*math.sin(i)+.12*np.sin(on*4.3+2*i)),f)+np.outer(a*.10*np.sin(on*3.4+i*1.3),g)
    T=np.gradient(X,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; bend=np.linalg.norm(np.gradient(T,axis=0),axis=1); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; W=np.cumsum(np.gradient(L)/L[-1]+1.6*bend/max(bend.sum(),1e-6)); W=(W-W[0])/(W[-1]-W[0]); q=np.linspace(0,1,n+1)
    return [V(p) for p in np.stack([np.interp(q,W,X[:,k]) for k in range(3)],1)]
def make(S,n):
    air(S); S.car,S.wh=retro(); S.L=LG[n]; S.f=Fleet24(S.L)
def air(S):
    places.airstrip(sun=(40,38),clouds='fair',width=16)
def pose(S,q):
    L=S.L; p,Q_=L.car.pos(q),L.car.quat(q); S.car.location=p; S.car.rotation_quaternion=Q_; S.f.pose(q)
    for o,(x,y) in zip(S.wh,((1.25,.70),(1.25,-.70),(-1.25,.70),(-1.25,-.70))): z=(p+Q_@V((x,y,.32+Z0))).z; o.location=(x,y,.32+Z0+cl(.32-z,-.125,.09))
    if hasattr(S,'du'): S.du.at(q); S.db.at(q)
    return p
for n_ in (4,8,12): F.scene(f'c{n_}')((lambda n:lambda S:make(S,n))(n_))
@F.scene('c16')
def c16(S):
    make(S,16); S.du=fx.Dust('dust',(.22,.20,.17),dens=1.); S.db=fx.Debris('grit','concrete_bit',floor=0.,k=.3,bounce=.3,seed=2); c=S.L.car.pos(41.45)
    for x in (.70,-.70):
        for y in (1.25,-1.25): S.du.add(41.42,(c.x+x,c.y+y,.06),(0,0,.4),30,2.2,(.10,.7),(.7,1.9),(.2,.2,.03),a=.13); S.db.add(41.42,(c.x+x,c.y+y,.04),V((0,0,2.2)),2.0,26,(.004,.018),(.2,.2,.02))
    S.du.add(18.7,(0,0,.05),(0,0,.3),40,1.6,(.10,.6),(.8,2.),(1.,1.6,.03),a=.14)
g=lambda S,q,e,a,fov=58,**k:cam(V(e),V(a),fov,**{**dict(focus=(V(a)-V(e)).length*.8,fstop=11),**k})
@F.shot(1.5,'c16')
def hook(S,t):
    q=lerp(39.15,40.62,t/1.5); c=pose(S,q); g(S,q,c+V((3.0-.15*t,2.7,-1.35)),c+V((0,.1,.25)),68,t=t,held=1.1,hits=[(1.13,1.)])
@F.shot(1.6,'c4')
def four(S,t):
    q=lerp(16.3,18.6,t/1.6); pose(S,q); g(S,q,(2.2,3.6-.15*t,.75),(0,.1,1.35),62,t=t,held=.7,hits=[(1.05,.5)])
@F.shot(1.4,'c8')
def eight(S,t):
    q=lerp(16.9,20.0,t/1.4); pose(S,q); g(S,q,(3.0,-2.7+.1*t,.45),(.1,-.1,1.15),60,t=t,held=.7)
@F.shot(1.4,'c12')
def twelve(S,t):
    q=lerp(17.2,20.2,t/1.4); pose(S,q); g(S,q,(2.3-.1*t,2.15,.26),(.6,1.2,.52),56,focus=1.8,fstop=8,t=t,held=.6)
@F.shot(1.0,'c16')
def wheel(S,t):
    q=lerp(18.9,20.6,t/1.); pose(S,q); g(S,q,(2.3,2.35,.13),(.6,1.1,.55),56,focus=1.9,fstop=8,t=t,held=.8)
@F.shot(1.5,'c16')
def up(S,t):
    q=lerp(20.6,23.4,t/1.5); c=pose(S,q); g(S,q,(2.7,3.9,.45),(0,0,c.z+1.15),74,t=t,held=.6)
@F.shot(1.3,'c16')
def quit1(S,t):
    q=lerp(31.45,32.42,t/1.3); c=pose(S,q); p=S.L.dr[5].pos(q); p0=S.L.dr[5].pos(31.6); g(S,q,p0+V((2.0,1.9,1.15)),V((p0.x-.5,p0.y-.5,lerp(p0.z-.4,p.z,.75))),66,focus=2.8,t=t,held=.6)
@F.shot(1.2,'c16')
def past(S,t):
    q=lerp(33.38,34.05,t/1.2); c=pose(S,q); g(S,q,c+V((9.6,8.6,.3)),c+V((0,0,.8)),56,focus=11,t=t,held=.7)
@F.shot(1.2,'c16')
def two(S,t):
    q=lerp(35.05,35.95,t/1.2); c=pose(S,q); p=S.L.dr[6].pos(q); p0=S.L.dr[6].pos(35.2); g(S,q,p0+V((2.3,1.2,1.0)),V((p0.x-.5,p0.y-.2,lerp(p0.z-.4,p.z,.75))),66,focus=2.8,t=t,held=.5)
@F.shot(1.1,'c16')
def falla(S,t):
    q=lerp(40.2,40.95,t/1.1); c=pose(S,q); g(S,q,(c.x+3.0,c.y-3.0,1.1),c+V((0,0,.7)),66,t=t,held=.9)
@F.shot(1.2,'c16')
def fallb(S,t):
    q=lerp(40.75,41.55,t/1.2); c=pose(S,q); g(S,q,(1.0,1.9,.40),V((c.x,c.y,max(.75,c.z*.85))),66,t=t,held=.8,hits=[(1.0,1.6)])
@F.shot(1.3,'c16')
def bounce(S,t):
    q=lerp(41.38,42.5,t/1.3); c=pose(S,q); g(S,q,(c.x+2.5,c.y+2.5-.1*t,.28),(c.x+.2,c.y+.5,.75),62,t=t,held=.9,hits=[(.05,1.2)])
@F.shot(1.5,'c16')
def end(S,t):
    q=lerp(43.0,45.2,t/1.5); c=pose(S,q); g(S,q,(c.x+1.9,c.y+4.0-.35*t,.6),(c.x,c.y,1.25),66,t=t,held=.6)
s=F.start
F.text(-.2,1.45,'How many drones\nlift a *car?*',hook=True,y=500)
def box(a,b,n,w,d): F.number(s(a),s(b)-.02,lambda t:str(n),'drones',y=300,size=190); F.text(s(a)+d,s(b)-.02,w,y=590)
box('four','eight',4,'*Nope.*',.6); box('eight','twelve',8,'*Nope.*',.5); box('twelve','wheel',12,'So *close.*',.4); box('wheel','quit1',16,"It's *up!*",.4)
F.text(s('quit1')+.25,s('past')-.02,'*One* quit.',y=330); F.text(s('past')+.1,s('two')-.02,'Still *up.*',y=330); F.text(s('two')+.15,s('falla')-.02,'*Two?*',y=330); F.text(s('end')+.1,F.dur+.2,"16 lift it.\n*11* don't.",y=330)
def snd(m):
    ts=np.arange(0,F.dur,.02); st=[F.at(min(int(t*30),int(F.dur*30)-1)) for t in ts]
    W={'four':(4,16.3,18.6,1.6,.10),'eight':(8,16.9,20.0,1.4,.12),'twelve':(12,17.2,20.2,1.4,.13),'wheel':(16,18.9,20.6,1.,.14),'up':(16,20.6,23.4,1.5,.16),'hook':(16,39.15,40.62,1.5,.42),'quit1':(16,31.45,32.42,1.3,.30),'past':(16,33.38,34.05,1.2,.16),'two':(16,35.05,35.95,1.2,.24),'falla':(16,40.2,40.95,1.1,.14),'fallb':(16,40.75,41.55,1.2,.14),'bounce':(16,41.38,42.5,1.3,.12),'end':(16,43.0,45.2,1.5,.12)}
    r=[];g_=[]
    for t in ts:
        nm=[n for n in W if s(n)<=t+1e-6][-1] if any(s(n)<=t+1e-6 for n in W) else 'hook'; nm=max((n for n in W if s(n)<=t+1e-6),key=lambda n:s(n)); n,a,b,d,gg=W[nm]; q=lerp(a,b,cl((t-s(nm))/d,0,1)); L=LG[n]; i=5 if nm=='quit1' else 6 if nm=='two' else 1 if nm=='hook' else 0; w=L.dr[i].rot(q)[0]; r.append([w/6.2832*(1+.012*k) for k in (0,1,2)]); g_.append(gg)
    m.motors(ts,np.array(r),np.array(g_),0,blades=2)
    m.hit('metal',.02,.5,boomy=.8); m.whoosh(.35,.5,.8); [m.hit('wood',.45+.16*k,.10+.02*k,boomy=0) for k in range(4)]
    m.hit('metal',s('hook')+1.13,.35); m.whoosh(s('hook')+1.35,.35,.4); m.riser(s('hook')+.1,1.0,.25)
    for a,k in (('four',1.05),('eight',.25),('twelve',.15),('wheel',.05)): m.hit('thud',s(a)+k,.35); m.hit('metal',s(a)+k,.12)
    for a in ('four','eight','twelve'): m.pop(s(a)+.55,.3)
    m.riser(s('wheel')-1.0,1.0,.3); m.whoosh(s('up')+.1,.4,.6); m.tick(s('quit1')+.35,.5); m.whoosh(s('quit1')+.9,.5,.7); m.whoosh(s('past')+.6,.8,.6); m.tick(s('two')+.3,.6); m.whoosh(s('two')+.9,.4,.6)
    m.whoosh(s('fallb')+.7,.6,.9); H=s('fallb')+1.0
    for k,t in (('crash',H),('thud',H+.02),('metal',H+.05),('glass',H+.10)): m.hit(k,t,{'crash':1.,'thud':1.,'metal':.6,'glass':.3}[k],boomy=.8)
    m.hit('crash',s('bounce')+.05,.7,boomy=.6); m.hit('thud',s('bounce')+.75,.5,boomy=.4); m.hit('metal',s('bounce')+.8,.25); m.hit('metal',s('end')+1.2,.2)
    m.riser(F.dur-1.1,1.05,.28); m.music(s('wheel')+.05,hush=(s('two')+.3,H-.02),hits=[s('up'),H],end=F.dur,mood='tense'); m.room='open'
F.sound=snd
if __name__=='__main__': F.main()
