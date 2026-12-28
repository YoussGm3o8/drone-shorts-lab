"""Which wall stops a drone? python walls.py still 3.2 / sheet / render / finish"""
import sys, os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE if os.path.isdir(HERE+'/r21') else os.path.dirname(HERE))
from r21.film import *; from r21 import fx,places,sound
from r21.mats import mat,new; from r21.geo import Builder,mesh,obj; from scipy.interpolate import PchipInterpolator
FL=os.path.join(HERE,'flight','runs'); XW=70.
F=Film('walls',exposure=-.7)
Rz=np.array([math.sqrt(.5),0,0,math.sqrt(.5)])          # Bullet's north west up to east north up
def qmul(a,b): a,b=np.asarray(a),np.asarray(b); w,x,y,z=[a[...,i] for i in range(4)]; W,X,Y,Z=[b[...,i] for i in range(4)]; return np.stack([w*W-x*X-y*Y-z*Z,w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W],-1)
class Fly:
    """one flight into one wall. s = seconds since the hit"""
    def __init__(s,tag,t0=None):
        s.P=np.load(f'{FL}/{tag}/phys.npy'); s.b=np.load(f'{FL}/{tag}/bits.npz',allow_pickle=True) if t0 is None else None; s.t0=float(s.b['t0']) if t0 is None else t0; s.T=s.P[:,0]-s.t0; s.ang=np.cumsum(s.P[:,30:34],0)*(s.T[1]-s.T[0])*2*math.pi; s.ang-=s.ang[np.searchsorted(s.T,0)]
        if s.b is not None: s.bt=s.b['t']-s.t0; s.x=s.b['x']; s.v=s.b['v']; s.geo=s.b['geo']
    def at(s,t):
        i=min(max(np.searchsorted(s.T,t)-1,0),len(s.T)-2); f=cl((t-s.T[i])/(s.T[i+1]-s.T[i])); return s.P[i]*(1-f)+s.P[i+1]*f,s.ang[i]*(1-f)+s.ang[i+1]*f
    def pos(s,t): p=s.at(t)[0]; return V((p[2],p[1]-XW,-p[3]))
    def kmh(s,t): p=s.at(t)[0]; return max(0,np.linalg.norm(p[8:11])*3.6)
    def pose(s,q,t):
        p,a=s.at(t); b=np.array([p[4],p[5],-p[6],-p[7]]); q.pose(V((p[2],p[1]-XW,-p[3])),Quaternion(qmul(Rz,b/np.linalg.norm(b))),[a[i]*c for i,c in enumerate(q.cw)])
    def bits(s,t,rate):
        """places, turns, speeds and spins of every piece, smooth between the steps of the physics"""
        if t<=s.bt[0]: X=s.x[0]; P,Q,U,W=X[:,:3],X[:,3:],np.zeros((len(X),3)),np.zeros((len(X),3))
        else:
            i=min(np.searchsorted(s.bt,t)-1,len(s.bt)-2); h=s.bt[i+1]-s.bt[i]; f=min(1,(t-s.bt[i])/h); A,B,a,b=s.x[i],s.x[i+1],s.v[i],s.v[i+1]; P=A[:,:3]*(1-f)+B[:,:3]*f; U=a[:,:3]*(1-f)+b[:,:3]*f; W=a[:,3:]*(1-f)+b[:,3:]*f; q=np.where((A[:,3:]*B[:,3:]).sum(1,keepdims=True)<0,-B[:,3:],B[:,3:]); Q=A[:,3:]*(1-f)+q*f
        Q=Q/np.linalg.norm(Q,axis=1,keepdims=True); r=lambda v:np.c_[-v[:,1],v[:,0],v[:,2]]; return r(P-(XW,0,0)),qmul(Rz[None],Q[:,[3,0,1,2]]),r(U)*rate,r(W)*rate
Z=np.load(f'{FL}/paper.npz'); GL,BX,BR=[Fly(k) for k in ('glass','boxes','bricks')]; PA=Fly('none',float(Z['t0'])); KIND=dict(paper=PA,glass=GL,boxes=BX,bricks=BR)
def clock(*pts): a=np.array(pts,float); f=PchipInterpolator(a[:,0],a[:,1],extrapolate=True); d=f.derivative(); return (lambda t:float(f(t))),(lambda t:float(d(t)))
# ---------------------------------------------------------------- materials
@mat
def paperm():
    m,t=new('paperm'); uv=t('Attribute',{'attribute_name':'loc'}).outputs[1]; n=t('Noise',Vector=uv,Scale=60.,Detail=4.).outputs[0]; n2=t('Noise',Vector=uv,Scale=3.,Detail=3.).outputs[0]; c=t.mix((.80,.78,.73,1),(.88,.87,.83,1),n2); b=t('Bump',Strength=.25,Distance=.001,Height=n); t.out(t('MixShader',i0=.32,i1=t('BsdfDiffuse',Color=c,Normal=b),i2=t('BsdfTranslucent',Color=(.92,.86,.74),Normal=b))); return m
def crazed(name,on):
    """toughened glass after it lets go: thousands of little cracks that catch the light"""
    m,t=new(name); g=t('BsdfPrincipled',Base_Color=(.90,.98,.94),Roughness=.0,IOR=1.5); g.inputs['Transmission Weight'].default_value=1; tr=t('BsdfTransparent',Color=(.88,.95,.91)); lp=t('LightPath'); s=t('MixShader',i0=lp.outputs['Is Shadow Ray'],i1=g,i2=tr)
    if on:
        v=t('Attribute',{'attribute_name':'loc'}).outputs[1]; e=t('Voronoi',{'feature':'DISTANCE_TO_EDGE'},Vector=v,Scale=95.).outputs[0]; k=t.ramp(e,.055,.015); w=t('MixShader',i0=.55,i1=t('BsdfDiffuse',Color=(.86,.93,.90)),i2=t('BsdfTranslucent',Color=(.86,.95,.91))); c=t('Voronoi',Vector=v,Scale=95.).outputs[1]; t.set(g.inputs['Normal'],t('Bump',Strength=.5,Distance=.003,Height=c)); g.inputs['Roughness'].default_value=.04; s=t('MixShader',i0=t.m('ADD',t.m('MULTIPLY',k,.55),.035),i1=s,i2=w)
    t.out(s); return m
@mat
def shard(): return crazed('shard',True)
@mat
def pane(): return crazed('pane',False)
@mat
def dice():
    m,t=new('dice'); t.out(t('MixShader',i0=.45,i1=t('BsdfGlossy',Color=(.95,1,.97),Roughness=.05),i2=t('BsdfDiffuse',Color=(.62,.72,.68)))); return m
@mat
def card():
    m,t=new('card'); l=t('Attribute',{'attribute_name':'loc'}).outputs[1]; r=t('Attribute',{'attribute_name':'rnd'}).outputs[2]; o=t('CombineXYZ',X=t.m('MULTIPLY',r,7.3),Y=t.m('MULTIPLY',r,3.1),Z=t.m('MULTIPLY',r,5.7)); a=t('VectorMath',{'operation':'ADD'}); t.set(a.inputs[0],l); t.set(a.inputs[1],o); a=a.outputs[0]; c=t.img('cardboard_c.png',a,box=True).outputs[0]; h=t.img('cardboard_h.png',a,True,True).outputs[0]; g=t.img('scratch_c.png',t.scale(a,.9),True,True).outputs[0]
    c=t.mix(c,t.mix((.40,.36,.34,1),(.62,.56,.52,1),r),1,'MULTIPLY'); c=t.mix(c,(.30,.185,.105,1),.62); c=t.mix(c,(.82,.80,.78,1),t.m('MULTIPLY',r,.7),'MULTIPLY'); c=t.mix(c,(.16,.10,.05,1),t.m('MULTIPLY',g,.28)); t.out(t.bsdf(Base_Color=c,Roughness=.85,Normal=t('Bump',Strength=.5,Distance=.002,Height=h))); return m
@mat
def cardin(): return mats.flat('cardin',(.20,.125,.065),.9)
@mat
def tape(): return mats.paint('tape',(.50,.33,.15),.22,coat=.3,wear=.1,dust=.2,scuff=.4,size=.4,edge=0)
@mat
def ink(): return mats.flat('ink',(.05,.04,.035),.8)
@mat
def brickm():
    m,t=new('brickm'); l=t('Attribute',{'attribute_name':'loc'}).outputs[1]; r=t('Attribute',{'attribute_name':'rnd'}).outputs[2]; o=t('CombineXYZ',X=t.m('MULTIPLY',r,17.),Y=t.m('MULTIPLY',r,9.),Z=t.m('MULTIPLY',r,13.)); a=t('VectorMath',{'operation':'ADD'}); t.set(a.inputs[0],l); t.set(a.inputs[1],o); a=a.outputs[0]
    n=t('Noise',Vector=a,Scale=34.,Detail=8.,Roughness=.7).outputs[0]; n2=t('Noise',Vector=a,Scale=6.,Detail=3.).outputs[0]; sp=t('Noise',Vector=a,Scale=210.,Detail=2.).outputs[0]; r2=t.m('FRACT',t.m('MULTIPLY',r,37.7)); c=t.mix((.145,.040,.026,1),(.25,.080,.050,1),r2); c=t.mix(c,(.055,.026,.024,1),t.m('MULTIPLY',t.m('GREATER_THAN',t.m('FRACT',t.m('MULTIPLY',r,91.3)),.82),.8)); c=t.mix(c,(.34,.25,.20,1),t.ramp(n2,.50,.78,0,.5)); c=t.mix(c,(.05,.02,.015,1),t.ramp(n,.60,.76,0,.7)); c=t.mix(c,(.50,.44,.38,1),t.ramp(sp,.64,.72,0,.4)); h=t.m('ADD',t.m('MULTIPLY',n,1.),t.m('MULTIPLY',sp,.25)); t.out(t.bsdf(Base_Color=c,Roughness=.93,Normal=t('Bump',Strength=.8,Distance=.005,Height=h))); return m
@mat
def pine():
    m,t=new('pine'); v=t('TexCoord').outputs['Object']; c=t.img('wood_c.png',t.scale(v,1/1.5),box=True).outputs[0]; h=t.img('wood_h.png',t.scale(v,1/1.5),True,True).outputs[0]; t.out(t.bsdf(Base_Color=t.mix(c,(.92,.74,.52,1),.35,'MULTIPLY'),Roughness=.7,Normal=t('Bump',Strength=.5,Distance=.002,Height=h))); return m
@mat
def propc(): return mats.paint('propc',(.88,.17,.012),.3,coat=.3,wear=.2,dust=.05,scuff=.5,under=(.3,.3,.3),under_metal=0,size=.3,edge=0)
@mat
def propt(): return mats.paint('propt',(.85,.84,.80),.35,wear=.2,dust=.05,scuff=.4,size=.3,edge=0)
# ---------------------------------------------------------------- things
def drone(name,cut=()):
    q=craft.quad(name,cut=cut); craft.shell(q,number='07')
    for o in q.spin:
        for i,m in enumerate(o.data.materials):
            if m.name=='prop_m': o.data.materials[i]=mats.get('propc')
            if m.name=='prop_o': o.data.materials[i]=mats.get('propt')
    return q
def frame(name,W,z0,H,t=.07,d=.07,y=0.):
    B=Builder(); 
    for s in (-1,1): B.box('pine',(t,d,H+z0+t),(s*(W/2+t/2),y,(H+z0+t)/2),bevel=.004); B.box('pine',(t*.7,1.3,.05),(s*(W/2+t/2),y,.03),bevel=.004); B.tube('steel',[(s*(W/2+t/2),y-.55,.06),(s*(W/2+t/2),y-.03,.62)],.012,8); B.tube('steel',[(s*(W/2+t/2),y+.55,.06),(s*(W/2+t/2),y+.03,.62)],.012,8)
    B.box('pine',(W+2*t,d,t),(0,y,z0+H+t/2),bevel=.004); B.box('pine',(W,d,t),(0,y,z0-t/2),bevel=.004)
    for sx in (-1,1):
        for z in (z0-t/2,z0+H+t/2): B.box('steel',(t*.9,.004,t*.9),(sx*(W/2+t/2),y-d/2-.003,z),bevel=.001); B.box('steel',(t*.9,.004,t*.9),(sx*(W/2+t/2),y+d/2+.003,z),bevel=.001)
    return B.build(name)
def proto(B): return B.v,B.f,B.m
def cartons(n=4):
    """empty moving boxes, 40 x 30 x 30 cm, taped shut. local x is the depth"""
    out=[]; names=['card','tape','ink','cardin']; r=np.random.default_rng(3)
    for i in range(n):
        B=Builder(); B.mats=list(names); D,L,H=.297,.397,.298; B.box('card',(D,L,H),bevel=.004,seg=2)
        for s in (-1,1): 
            for k in (-1,1): B.box('card',(D/2-.002,L-.004,.0032),(k*D/4,0,s*(H/2+.0005)),bevel=.0006)
            B.box('cardin',(.0022,L-.01,.0036),(0,0,s*(H/2+.0006))); B.box('tape',(.05,L+.0012,.0004),(0,0,s*(H/2+.0025)))
            for k in (-1,1): B.box('tape',(.05,.0004,.075),(0,k*(L/2+.0005),s*(H/2-.037))); B.box('tape',(.0004,.05,.075),(k*(D/2+.0005),0,s*(H/2-.037)))
        for s in (-1,1):
            y=(.09 if i%2 else -.09); w='FRAGILE' if i%3==0 else ('THIS WAY UP' if i%3==1 else 'BOOKS'); rr=(90,0,90) if s>0 else (90,0,-90)
            B.text('ink',w,.042 if len(w)<9 else .030,(s*(D/2+.0004),0,-.06),rr,h=.0002)
            if i%3==1:
                for q in (-.05,.05): B.add('ink',[(s*(D/2+.0006),q-.006,.0),(s*(D/2+.0006),q+.006,.0),(s*(D/2+.0006),q+.006,.05),(s*(D/2+.0006),q-.006,.05),(s*(D/2+.0006),q-.018,.05),(s*(D/2+.0006),q+.018,.05),(s*(D/2+.0006),q,.08)],[(0,1,2,3),(4,5,6)])
        out.append(proto(B))
    return out,names
def bricks(half,n=5):
    import bmesh; out=[]; r=np.random.default_rng(11+half)
    for i in range(n):
        bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); D,L,H=.1025,(.1075 if half else .215)-.003,.0635
        for v in bm.verts: v.co=V((v.co.x*D,v.co.y*L,v.co.z*H))
        bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=3,use_grid_fill=True); bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.calc_face_angle(0)>1],offset=.0035,segments=2,affect='EDGES',profile=.5)
        for v in bm.verts:
            k=sum(abs(abs(c)-h/2)<.005 for c,h in zip(v.co,(D,L,H))); v.co+=V(r.normal(0,.00035*(1+2.2*(k>1)),3)); 
            if k>1 and r.random()<.05: v.co*=.985
        bm.verts.index_update(); out.append(([tuple(v.co) for v in bm.verts],[tuple(v.index for v in f.verts) for f in bm.faces],0)); bm.free()
    return out
class Sheet:
    def __init__(s,name,Z,m): s.X=Z['x']; s.t=Z['t']; s.n=s.X.shape[1]; me=mesh(name,np.zeros((s.n,3)),Z['f'],m,1); a=me.attributes.new('loc','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.c_[Z['uv'],np.zeros(s.n)].astype(np.float32).ravel()); me.attributes.new('velocity','FLOAT_VECTOR','POINT'); s.o=obj(name,me)
    def set(s,t,rate):
        if not NOW.main: return
        i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); h=s.t[i+1]-s.t[i]; f=cl((t-s.t[i])/h); x=s.X[i]*(1-f)+s.X[i+1]*f; v=(s.X[i+1]-s.X[i])/h*rate*(0<f<1); r=lambda v:np.c_[-v[:,1],v[:,0],v[:,2]].astype(np.float32).ravel(); me=s.o.data; me.vertices.foreach_set('co',r(x)); me.attributes['velocity'].data.foreach_set('vector',r(v)); me.update()
# ---------------------------------------------------------------- the place
@F.scene('yard')
def yard(S): build(S,(28,17))
@F.scene('south')
def south(S): build(S,(-32,19))
@F.scene('west')
def west(S): build(S,(128,21))
def build(S,sun):
    places.airstrip(sun=sun,clouds='golden',wet=.12,grassr=(9,40)); S.q=drone('quad'); S.w=drone('broken',cut=(1,3)); S.on=None
    # paper
    S.pf=frame('pframe',1.64,float(Z['z'])-.82,1.64); S.paper=Sheet('paper',Z,'paperm')
    # glass
    S.gf=frame('gframe',1.80,.25,1.70); B=Builder(); B.box('pane',(1.80,.004,1.70),(0,.0,1.10)); S.pane=B.build('pane'); pr=[]; C=np.stack([-GL.x[0][:,1],GL.x[0][:,2]],1)
    for q in GL.b['poly']:
        n=len(q); q=np.asarray(q,float)*.985; v=[(sx*.002,a,b) for sx in (-1,1) for a,b in q]; ar=np.dot(q[:,0],np.roll(q[:,1],-1))-np.dot(q[:,1],np.roll(q[:,0],-1)); o=list(range(n)) if ar>0 else list(range(n))[::-1]; pr.append((v,[tuple(o[::-1]),tuple(n+i for i in o)]+[(o[i],o[(i+1)%n],n+o[(i+1)%n],n+o[i]) for i in range(n)],0))
    S.gl=fx.Bits('shards',pr,range(len(pr)),None,('shard',)); a=S.gl.o.data.attributes['loc']; L=S.gl.L+GL.x[0][:,:3][S.gl.I]; a.data.foreach_set('vector',L.astype(np.float32).ravel())
    S.di=fx.Debris('dice','dice',floor=0.,k=.5,seed=4); r=np.random.default_rng(2); x0=GL.pos(0); [S.di.add(0,(x0.x,.02,x0.z),(0,9.5*k,.6),2.2,n,(.004,.011),box=(b,.02,b*.5),dt=.012) for k,n,b in ((1.,420,.5),(.45,420,.9),(.12,420,1.5))]; S.di.add(0,(x0.x,-.02,x0.z),(0,-2.5,.4),1.2,160,(.003,.008),box=(.5,.02,.3),dt=.008)
    # boxes
    pr,nm=cartons(); n=len(BX.x[0]); S.bx=fx.Bits('cartons',pr,np.random.default_rng(8).integers(0,4,n),None,nm); S.bxd=fx.Dust('bxd',(.60,.50,.38),dens=.6,glow=.4); [S.bxd.add(.0+.03*i,(0,.1,1.0),(0,2.5,.6),n=5,spread=1.5,size=(.15,.6),life=(.5,1.3),box=(.7,.5,.6),a=.10) for i in range(4)]
    # bricks
    k=BR.geo[:,0]==ord('h'); pr=bricks(False)+bricks(True); w=np.random.default_rng(6).integers(0,5,len(k))+5*k; S.br=fx.Bits('bricks',pr,w,None,('brickm',)); h=BR.pos(0); f=(h.x,-.03,h.z)
    S.brd=fx.Dust('brd',(.60,.37,.28),wind=(.25,-.15,0),dens=.8,glow=.35); S.brd.add(0,f,(0,-3.2,.8),n=20,spread=1.6,size=(.07,.6),life=(.5,1.6),box=(.55,.03,.12),a=.22,dt=.012); S.brd.add(.0,(h.x,.12,h.z),(0,2.4,.5),n=26,spread=1.2,size=(.05,.6),life=(.6,1.6),box=(.6,.03,.25),a=.2,dt=.03); [S.brd.add(.25+.12*i,(h.x+.1*i,.35,.1),(0,.6,.7),n=8,spread=1.,size=(.1,.8),life=(.8,1.9),box=(.8,.4,.05),a=.16) for i in range(4)]
    S.brk=fx.Debris('chips','brick_bit',k=.4,seed=5); S.brk.add(0,f,(0,-4.5,1.2),1.9,220,(.002,.016),box=(.55,.02,.09),dt=.006); S.crb=fx.Debris('carbon','black',shapes=fx.chips(6,3,.12,6),k=.9,seed=9); S.crb.add(.003,(h.x,-.05,h.z+.03),(0,-3.2,2.),2.6,46,(.008,.05),box=(.5,.03,.03),dt=.004); S.orb=fx.Debris('orbits','propc',shapes=fx.chips(6,7,.10,6),k=1.1,seed=12); S.orb.add(.003,(h.x,-.05,h.z+.03),(0,-3.4,2.4),2.8,40,(.012,.06),box=(.5,.03,.03),dt=.004); S.spk=fx.sparks(); S.spk.add(.002,(h.x,-.03,h.z),(0,-5,1.5),3.,34,(.0015,.004),box=(.05,.02,.03),dt=.004)
    # cones by the runway
    B=Builder()
    for x,y in ((-2.6,.2),(2.6,.2),(-2.6,4.2),(2.6,4.2),(-2.6,-4),(2.6,-4),(-2.6,8.4),(2.6,8.4)):
        with B.at((x,y,0)): B.box('black',(.30,.30,.03),(0,0,.015),bevel=.006); B.lathe('cone',[(.115,.03),(.075,.21)],seg=28); B.lathe('white',[(.0752,.21),(.052,.31)],seg=28); B.lathe('cone',[(.052,.31),(.022,.46),(.016,.465)],seg=28)
    B.build('cones'); B=Builder(); B.box('paperm',(1.2,1.2,.001),(0,0,0)); S.sheet=B.build('sheet'); S.sheet.hide_render=True; world.haze(900)
@mat
def cone(): return mats.paint('cone',(.80,.13,.02),.55,wear=.3,dust=.4,scuff=.5,size=.6,edge=0)
def stage(S,kind,s,rate):
    """put the right wall up and everything where it was s seconds after the hit"""
    if NOW.main:
        for k,O in dict(paper=[S.pf,S.paper.o],glass=[S.gf,S.pane,S.gl.o],boxes=[S.bx.o],bricks=[S.br.o]).items(): [setattr(o,'hide_render',k!=kind) for o in O]
        for D,k in ((S.di,'glass'),(S.brk,'bricks'),(S.crb,'bricks'),(S.orb,'bricks'),(S.spk,'bricks')):
            if D.b: D.b.o.hide_render=k!=kind or s<=0
    f=KIND[kind]; f.pose(S.q,s); f.pose(S.w,s)
    if not NOW.main: return
    br=kind=='bricks' and s>.004; show(S.q,not br); show(S.w,br)
    if kind=='paper': S.paper.set(s,rate)
    if kind=='glass':
        S.pane.hide_render=s>0; S.gl.o.hide_render=s<=0
        if s>0: S.gl.set(*f.bits(s,rate))
    if kind=='boxes': S.bx.set(*f.bits(s,rate)); S.bxd.at(s)
    if kind=='bricks': S.br.set(*f.bits(s,rate)); S.brd.at(s)
    for D,k in ((S.di,'glass'),(S.brk,'bricks'),(S.crb,'bricks'),(S.orb,'bricks'),(S.spk,'bricks')):
        if k==kind and s>0: slow(D,s,rate); D.b.o.hide_render=False
def slow(D,s,rate):
    D.at(s); a=D.b.o.data.attributes['velocity'].data; v=np.empty(len(a)*3,np.float32); a.foreach_get('vector',v); a.foreach_set('vector',v*rate); D.b.o.data.update()
SHOTS=[]
def shot(dur,kind,*pts,sc='yard',**k):
    c,d=clock(*pts)
    def deco(f):
        def g(S,t): stage(S,kind,c(t),d(t)); f(S,t,c(t),KIND[kind].pos(c(t)))
        g.__name__=f.__name__; F.shot(dur,sc,**k)(g); SHOTS.append((f.__name__,kind,dur,c,d)); return f
    return deco
@shot(1.7,'paper',(0,-.012),(.22,.006),(.8,.030),(1.7,.074))
def burst(S,t,s,p): cam((.42-.10*t,1.62+.10*t,.86),(.02+.10*ease(t,.5,1.7),min(.35,p.y+.1),1.05+.10*ease(t,.4,1.7)),44,focus=(p.x,p.y+.12,p.z),fstop=5,t=t,held=.5)
@shot(1.0,'bricks',(0,-.115),(1.0,-.006),sc='south')
def tease(S,t,s,p): cam((1.32,p.y-.50,.84),(0,p.y+.13,p.z-.03),44,focus=(p.x+.2,p.y,p.z),fstop=5,t=t,held=.6)
@shot(2.4,'glass',(0,-.27),(.5,-.075),(.75,-.016),(1.0,.0),(2.4,.052))
def glass1(S,t,s,p): cam((.78-.06*t,1.80,.86),(.02,cl(p.y+.2,-.6,.75),.95),40,focus=(p.x,p.y+.12,p.z),fstop=5.6,t=t,held=.6,hits=[(1.0,.5)])
@shot(1.8,'glass',(0,.0007),(1.8,.080))
def glass2(S,t,s,p): y=min(p.y+.55,.62); cam((1.60-.05*t,y+.12,.88),(.0,y-.36+.10*t,.95),46,focus=(p.x+.15,p.y,p.z),fstop=5.6,t=t,held=.6,hits=[(.03,.4)])
@shot(2.0,'boxes',(0,-.045),(.45,.0),(2.0,.095),sc='south')
def box1(S,t,s,p): cam((1.75,-1.05,1.22),(0,-.10+.05*t,1.0),46,focus=(p.x+.2,p.y,p.z),fstop=5.6,t=t,held=.6,hits=[(.45,.8)])
@shot(1.9,'boxes',(0,.05),(.5,.24),(1.9,.93),sc='west')
def box2(S,t,s,p): cam((-1.5,4.45,1.30),(p.x*.85,p.y+.05,p.z*.8+.20),48,focus=(p.x,p.y,p.z),fstop=8,t=t,held=1.,hits=[(.0,.4)])
@shot(1.5,'bricks',(0,-.34),(1.5,-.13))
def breath(S,t,s,p): cam((p.x+.42-.06*t,p.y+.92-.08*t,p.z-.10),(p.x+.01,p.y,p.z+.02),42,focus=(p.x,p.y+.14,p.z),fstop=4,t=t,held=.3)
@shot(1.8,'bricks',(0,-.010),(.35,.0),(1.8,.045),sc='south')
def brick1(S,t,s,p): cam((1.22,-1.05,1.05),(.0,-.33,.93),46,focus=(p.x+.1,p.y+.1,p.z),fstop=5.6,t=t,held=.4,hits=[(.35,1.)])
@shot(1.0,'bricks',(0,.0),(.6,.06),(1.0,.2))
def brick2(S,t,s,p): cam((-1.0,2.3,.75),(.0,.05,.92),46,focus=(0,.05,.95),fstop=6,t=t,held=.6,hits=[(.0,.9)])
@shot(2.4,'bricks',(0,.12),(1.5,1.2),(2.4,2.4),sc='south')
def end(S,t,s,p):
    k=ease(t,0,1.9); cam((1.0-.10*k,-1.62+.26*k,.95),(-.03,-.14,.93),46,focus=(p.x+.05,p.y,p.z),fstop=5.6,t=t,held=.8); u=cl((t-1.98)/.30); show(S.sheet,u>0)
    if u>0: C=bpy.context.scene.camera; q=C.rotation_quaternion; S.sheet.location=C.location+q@V((.02,-1.02*(1-u)**1.6,-.62)); S.sheet.rotation_mode='QUATERNION'; S.sheet.rotation_quaternion=q@Euler((0,0,.10*(1-u))).to_quaternion()
A=F.start; HIT=dict(burst=0,glass=A('glass1')+1.0,box=A('box1')+.45,brick=A('brick1')+.35)
F.text(0,1.62,'Paper? *Easy.*',hook=True); F.text(1.72,2.66,'Which wall\n*stops* it?',hook=True)
F.text(2.85,HIT['glass']-.05,'Glass?'); F.text(HIT['glass']+.25,A('box1')-.1,'It *barely* slowed')
F.text(A('box1')+.03,HIT['box']-.02,'Empty boxes?'); F.text(HIT['box']+.45,A('box2')+.95,'Slower...'); F.text(A('box2')+1.0,A('breath')-.05,'*Still going!*')
F.text(A('breath')+.25,A('brick1')-.06,'*Bricks.*'); F.text(A('end')+.15,A('end')+1.95,'Nope.\n*Bricks win.*'); F.text(A('end')+2.12,F.dur,'Again?')
def speed(t):
    x=0
    for n,k,d,c,_ in SHOTS:
        if x<=t<x+d+1e-6: q=max(c(t-x),dict(glass2=.055,box2=.095,brick2=.045).get(n,-9)); return KIND[k].kmh(q),q,k
        x+=d
    return 0,0,k
def num(t): v,s,k=speed(t); return f'{0 if k=="bricks" and s>.03 else v:.0f}'
F.number(A('glass1')+.1,A('box1')-.1,num,'km/h',y=1265,bump=(HIT['glass'],)); F.number(A('box1')+.1,A('breath')-.1,num,'km/h',y=1265,bump=(HIT['box'],)); F.number(A('brick1'),A('end')+1.0,num,'km/h',y=1265,bump=(HIT['brick'],))
def snd(m):
    ts=np.arange(0,F.dur,1/60); R=[]; G=[]; U=[]; x=0
    for n,k,d,c,dc in SHOTS:
        for t in ts[(ts>=x)&(ts<x+d)]:
            s=c(t-x); r=dc(t-x); f=KIND[k]; p=f.at(s)[0]; q=p[30:34]*max(min(r,1),.05)**.30
            if k=='bricks' and s>0: q=q*np.array([.25,1,.25,1])
            R.append(q); G.append(dict(burst=1.6,tease=1.9,breath=.75,glass1=1.5 if s<0 else .5,box1=1.1 if s<0 else .4).get(n,.38)*(.55 if n=='end' else 1)); U.append(np.linalg.norm(p[8:11])*min(1,r*1.5+.1))
        x+=d
    ts=ts[:len(R)]; m.motors(ts,np.array(R),np.array(G)); m.air(ts,np.array(U),.5)
    m.hit('paper',.0,1.,boomy=.6); m.hit('paper',.45,.35,boomy=0); m.whoosh(1.7,.6,.6); m.whoosh(2.7,.55,.5)
    g=HIT['glass']; m.hit('glass',g,1.,boomy=.8); m.hit('glass',g+.18,.45,boomy=0,seed=4); m.hit('glass',A('glass2')+.05,.35,boomy=0,seed=8); m.whoosh(A('glass2'),.4,.5)
    b=HIT['box']; m.hit('box',b,1.,boomy=.7); m.hit('box',b+.3,.5,.3,boomy=0,seed=3); m.hit('box',A('box2')+.1,.7,-.2,boomy=.3,seed=9); [m.hit('box',A('box2')+.5+.31*i,.4-.05*i,(-1)**i*.4,boomy=0,seed=20+i) for i in range(4)]
    k=HIT['brick']; m.riser(A('breath'),1.2,.25); m.whoosh(k,.5,.6); m.hit('crash',k,1.,boomy=1.); m.hit('brick',k,.9,boomy=.6); m.hit('brick',A('brick2')+.02,.7,boomy=.4,seed=5); m.hit('metal',k+.08,.25,boomy=0); [m.hit('brick',A('end')+t,g,p,boomy=0,seed=30+i) for i,(t,g,p) in enumerate(((.05,.4,.3),(.33,.3,-.2),(.62,.18,.4)))]
    m.tick(A('end')+1.1,.25); m.whoosh(A('end')+2.2,.5,.4); m.music(g,hush=(A('breath')+.05,k),hits=[b],mood='tense',end=A('end')+2.25)
F.sound=snd
if __name__=='__main__': F.main()
