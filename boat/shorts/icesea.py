"""The icy sea: water with a wake, splash rings and prop wash worked out per point, icebergs and floes."""
from rose import *
from r21 import places; from r21.geo import obj,mesh
from bpy_extras import mesh_utils as _mu
@mat
def ice():
    """old glacier ice: chalky white on top, blue in the cracks, wet and green at the water line"""
    m,t=new('ice'); g=t('NewGeometry'); tc=t('TexCoord').outputs['Object']; z=t('SeparateXYZ',Vector=g.outputs['Position']).outputs[2]; n1=t('Noise',Vector=tc,Scale=.55,Detail=7.,Roughness=.62); n2=t('Noise',Vector=t.scale(tc,(.35,.35,2.2),r=(.2,.15,0)),Scale=.5,Detail=5.,Distortion=1.2); n3=t('Noise',Vector=tc,Scale=9.,Detail=6.,Roughness=.7)
    band=t.ramp(t('Math',{'operation':'ABSOLUTE'},i0=t.m('SUBTRACT',n2.outputs[0],.5)),.045,.0); nz=t('SeparateXYZ',Vector=g.outputs['Normal']).outputs[2]; c=t.mix((.24,.46,.58,1),(.62,.68,.71,1),t.ramp(n1.outputs[0],.34,.58)); c=t.mix(c,(.10,.42,.60,1),t.m('MULTIPLY',band,.75)); c=t.mix(c,(.72,.75,.77,1),t.ramp(nz,.35,.75)); wet=t.ramp(t.m('ADD',z,t.m('MULTIPLY',n1.outputs[0],.8)),1.15,.45); c=t.mix(c,(.05,.36,.42,1),t.m('MULTIPLY',wet,.85)); h=t.m('ADD',n1.outputs[0],t.m('MULTIPLY',n3.outputs[0],.22))
    p=t.bsdf(Base_Color=c,Roughness=t.lerp(.55,.12,wet),Normal=t('Bump',Strength=.9,Distance=.30,Height=h)); p.inputs['Emission Color'].default_value=(.10,.30,.40,1); p.inputs['Emission Strength'].default_value=.035; t.out(p); return m
def berg(name,L,W,H,seed=0,n=26,tilt=.0):
    """cut by planes like a real one, with gullies"""
    from mathutils import noise as N
    r=np.random.default_rng(seed); A,Bn=170,80; a=np.linspace(0,2*np.pi,A,endpoint=False); e=np.linspace(-.35,np.pi/2,Bn); d=np.stack([np.cos(e)[:,None]*np.cos(a),np.cos(e)[:,None]*np.sin(a),np.repeat(np.sin(e)[:,None],A,1)],-1).reshape(-1,3)
    q=r.normal(size=(n,3)); q[:,2]=np.abs(q[:,2])*.75; q/=np.linalg.norm(q,axis=1)[:,None]; h=r.uniform(.62,1.05,n); R=np.full(len(d),1.35)
    for k in range(n): u=d@q[k]; R=np.where(u>.05,np.minimum(R,h[k]/np.maximum(u,.05)),R)
    o=r.uniform(0,90,3); f=np.array([N.fractal(V(p*3.1*rr+o),.9,2.1,6) for p,rr in zip(d,R)]); g=np.array([N.noise(V((p[0]*7+o[0],p[1]*7,p[2]*1.2+o[2]))) for p in d]); R=R*(1+.075*f+.035*g); P=d*R[:,None]*np.array([L/2,W/2,H]); P[:,2]+=tilt*P[:,0]
    lo=P[:,2]; cutin=1-.055*np.exp(-((lo-.35)/.35)**2); P[:,0]*=cutin; P[:,1]*=cutin                        # the sea eats a groove at the water line
    i=np.arange(A*Bn).reshape(Bn,A); F=np.stack([i[:-1],np.roll(i,-1,1)[:-1],np.roll(i,-1,1)[1:],i[1:]],-1).reshape(-1,4); ob=obj(name,mesh(name,P,F,'ice',smooth=1)); return ob
def floes(name,seed=0,kinds=7):
    """flat pieces of ice, some rough blocks"""
    r=np.random.default_rng(seed); O=[]
    for k in range(kinds):
        n=r.integers(7,12); a=np.sort(r.uniform(0,6.283,n)); a=np.linspace(0,6.283,n,endpoint=False)+r.uniform(-.25,.25,n); R=r.uniform(.72,1.1,n); pr=[(x*math.cos(q),x*math.sin(q)) for x,q in zip(R,a)]; bm=__import__('bmesh').new(); th=.34 if k<5 else .8; B=Builder()
        L=lambda s,z,j=.0:[(x*s+r.normal(0,j),y*s+r.normal(0,j),z+r.normal(0,j)) for x,y in pr]
        B.loft('ice',[L(.86,-th),L(1.04,-.05,.02),L(1.,.10*(1+2*(k>=5)),.02),L(.88,.17*(1+2.2*(k>=5)),.03)]); O.append(B.build(f'{name}{k}',smooth=25))
    return O
def sm(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def lace():
    """red: the threads of foam, green and blue: the slope of small ripples. a 16 m square that repeats, from lace.py"""
    im=bpy.data.images.get('lace')
    if not im:
        a=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'lace.npy')).astype(np.float32); n=len(a); im=bpy.data.images.new('lace',n,n,float_buffer=True,is_data=True); q=np.ones((n*n,4),np.float32); q[:,0]=a.ravel(); q[:,1:3]=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ripple.npy')).astype(np.float32).reshape(-1,2); im.pixels.foreach_set(q.ravel()); im.update(); im.pack()
    return im
class NoNoise: inputs={'W':type('x',(),{})()}
class Sea(places.Water):
    """extra: a white mask and extra height on every point, set in at()"""
    def __init__(s,**k): s.boat=None; s.drone=None; s.hit=None; s.mv=[]; super().__init__(**k); s.o.data.attributes.new('foam','FLOAT','POINT'); s.o.data.materials.append(s.calm); n=len(s.o.data.polygons); s.quad=np.empty(n*4,np.int32); s.o.data.loops.foreach_get('vertex_index',s.quad); s.quad=s.quad.reshape(n,4)
    def mat(s,color,clear,foam): s.calm=s.one(color,0); return s.one(color,1)
    def one(s,color,foamy):
        m,t=new('water' if foamy else 'waterc'); p=t('NewGeometry').outputs['Position']; L=lace(); cd=t('CameraData').outputs['View Distance']
        # small ripples: two copies of one picture of slopes sliding against each other. the kit's moving noises look the same but take twice as long
        rp=[]
        for a,b in ((1,1),(-1,1)):
            u=t('Mapping',Vector=t.scale(p,(a/16.,b/16.,0))); s.mv.append(u); c=t('SeparateColor',Color=t('TexImage',{'image':L,'extension':'REPEAT'},Vector=u).outputs[0]); rp.append(t('CombineXYZ',X=t.m('MULTIPLY',c.outputs[1],a),Y=c.outputs[2],Z=0.).outputs[0])
        k=t.m('MULTIPLY',t.ramp(cd,120,4,.25,.8),-.05*.72); sl=t('VectorMath',{'operation':'ADD'},i0=rp[0],i1=rp[1]).outputs[0]; sc=t('VectorMath',{'operation':'SCALE'},i0=sl,Scale=k).outputs[0]; nr=t('VectorMath',{'operation':'NORMALIZE'},i0=t('VectorMath',{'operation':'ADD'},i0=t('NewGeometry').outputs['Normal'],i1=sc).outputs[0]).outputs[0]
        if not foamy:
            b=nr; g=t.bsdf(Base_Color=(*color,1),Roughness=t.ramp(cd,3,200,.03,.22),IOR=1.33,Normal=b); g.inputs['Emission Color'].default_value=(.10,.62,.66,1); g.inputs['Emission Strength'].default_value=.022; t.out(g); return m
        mk=t('Attribute',{'attribute_name':'foam'}).outputs['Fac']; lace_=t('SeparateColor',Color=t('TexImage',{'image':L,'extension':'REPEAT'},Vector=t.scale(p,(1/16.,1/16.,0))).outputs[0]).outputs[0]     # baked by lace.py: as nodes it made every frame four times as slow
        th=t.m('SUBTRACT',.74,t.m('MULTIPLY',mk,1.05)); fo=t.m('MULTIPLY',t.ramp(lace_,th,t.m('ADD',th,.16)),t.ramp(mk,.02,.12),clamp=True)
        b=t('Bump',Strength=t.ramp(cd,120,4,.25,.8),Distance=.05,Height=t.m('MULTIPLY',fo,.35),Normal=nr); under=t.mix((*color,1),(.05,.17,.18,1),t.m('MULTIPLY',t.m('MULTIPLY',mk,.8,clamp=True),.9)); g=t.bsdf(Base_Color=under,Roughness=t.ramp(cd,3,200,.03,.22),IOR=1.33,Normal=b); g.inputs['Emission Color'].default_value=(.10,.62,.66,1); g.inputs['Emission Strength'].default_value=.022; fb=t.bsdf(Base_Color=(.70,.76,.78),Roughness=.8,Normal=b); t.out(t('MixShader',i0=fo,i1=g,i2=fb)); return m
    def reach(s,k=1.,x=0.,y=0.):
        """how far the waves go. seen from high up the fine middle part has to be wider and coarser, or the sea goes flat in view"""
        if not hasattr(s,'xy0'): s.xy0,s.sp0=s.xy.copy(),s.sp.copy()
        s.soft=False
        s.xy=(s.xy0*k+np.array((x,y))).astype(np.float32); s.sp=s.sp0 if k==1 else np.maximum(.60 if k>3 else .25,s.sp0*k)
    soft=False
    def far(s,k,x):
        """like reach, but may change from frame to frame: every wave fades in and out with the spacing of the points"""
        s.reach(1.); s.xy=(s.xy0*k+np.array((x,0.))).astype(np.float32); s.sp=s.sp0*(k*.75 if k>1.34 else 1.); s.soft=True
    def smooth(s,t):
        z=np.zeros(len(s.xy),np.float32); dx=np.zeros_like(z); dy=np.zeros_like(z)
        for a,k,d,w,p in zip(s.A,s.k,s.d,s.w,s.p):
            g=np.clip((6.283/k*.40-s.sp)/(6.283/k*.16),0,1).astype(np.float32); q=np.nonzero(g>0)[0]
            if len(q): f=(s.xy[q]@(d*k).astype(np.float32))-np.float32(w*t-p); z[q]+=np.cos(f)*np.float32(a)*g[q]; sn=np.sin(f)*np.float32(a*.8)*g[q]; dx[q]-=sn*d[0]; dy[q]-=sn*d[1]
        me=s.o.data; me.vertices.foreach_set('co',np.c_[s.xy[:,0]+dx,s.xy[:,1]+dy,z].astype(np.float32).ravel()); me.update()
    def extra(s,t):
        """(height, white) that boat, drone and splash add"""
        X,Y=s.xy[:,0],s.xy[:,1]; z=np.zeros(len(X),np.float32); w=np.zeros_like(z)
        if s.boat:
            bx,sp=s.boat; x=X-bx; y=np.abs(Y); k=np.clip(sp/7,0,1); q=np.nonzero((x<6)&(x>-160)&(y<70))[0]; x,y=x[q],y[q]; st=np.maximum(0,-4.3-x); wd=1.25+.075*st; trail=(1-sm(.25,1.2,y/wd+.18*np.sin(x*.9+3*np.sin(x*.31))*np.sign(Y[q])))*(.30+.70*np.exp(-st/16))*np.exp(-st/75)*(x<-4.2); sd=np.maximum(0,4.3-x); arm=.35+.36*sd; aw=.30+.045*sd; V1=np.exp(-((y-arm)/aw)**2)*np.exp(-sd/22)*(x<4.4); bow=np.exp(-((x-3.9)/1.1)**2-((y-.75)/.6)**2); hf=np.interp(x,np.linspace(-4.6,5,40),[half(u) for u in np.linspace(-4.6,5,40)]); side=np.exp(-np.maximum(0,y-hf*.93)/.35)*(np.abs(x)<4.6)*.75
            w[q]=k*np.maximum.reduce([trail*1.05,V1*.95,bow*1.1,side]); z[q]=k*(.26*np.exp(-((y-arm)/(aw*1.3))**2)*np.exp(-sd/26)*(x<4.4)+.30*bow+.10*np.exp(-((st-2.2)/1.4)**2-(y/1.0)**2)*(x<-4.2)-.10*np.exp(-(st/1.)**2-(y/1.2)**2)*(x<-4.2))
        if s.drone:                                             # prop wash: a dish, small rings running out, streaks
            dx,dy,h,p=s.drone; r=np.hypot(X-dx,Y-dy); f=p*float(1-sm(.3,3.2,h)); q=np.nonzero(r<5)[0]; r=r[q]
            if f>0: a=np.arctan2(Y[q]-dy,X[q]-dx); str_=.55+.45*np.sin(a*9+2*np.sin(a*4+t*3))*np.cos(a*5-t*2); z[q]+=f*(-.05*np.exp(-(r/.38)**2)+.014*np.sin(13*(r-2.3*t))*np.exp(-r/1.1)*sm(.15,.5,r)); w[q]=np.maximum(w[q],f*.62*str_*sm(.12,.45,r)*np.exp(-(r/1.15)**2))
        if s.hit:
            hx,hy,t0=s.hit; a=t-t0; r=np.hypot(X-hx,Y-hy)
            if a>0: q=np.nonzero(r<9)[0]; r=r[q]; c=1.5*a; z[q]+=.042*np.exp(-a/1.1)*np.cos(6.5*(r-c))*np.exp(-((r-c)/.55)**2)+(-.12*np.exp(-a/.18)+.10*np.exp(-((a-.38)/.16)**2))*np.exp(-(r/.33)**2); w[q]=np.maximum(w[q],(.80*np.exp(-a/1.5)*(1-sm(.22+.40*min(a,1.2),.55+.65*min(a,1.6),r)))*float(sm(0,.12,a)))
        return z,w
    def at(s,t):
        if not NOW.main: return
        s.n1=s.n2=NoNoise
        if s.soft: s.smooth(t)
        else: super().at(t)
        for j,m in enumerate(s.mv): v=((.10,.045),(.075,-.09))[j%2]; m.inputs['Location'].default_value=(v[0]*t/16,v[1]*t/16+.37*(j%2),0)
        z,w=s.extra(t); me=s.o.data; co=np.empty(len(z)*3,np.float32); me.vertices.foreach_get('co',co); co[2::3]+=z; me.vertices.foreach_set('co',co); me.attributes['foam'].data.foreach_set('value',w.astype(np.float32)); me.polygons.foreach_set('material_index',(w[s.quad].max(1)<1e-3).astype(np.int32)); me.update()
