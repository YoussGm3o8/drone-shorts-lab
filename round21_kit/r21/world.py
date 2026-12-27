"""Skies, light, ground, plants, places."""
import bpy, math, numpy as np, os
from mathutils import Vector as V, Euler
from . import mats, geo
from .mats import T, TEX, new, mat
from .geo import Builder, mesh, obj, scatter
def sky(sun=(-120,8),dust=1.5,strength=.055,sun_e=None,sun_size=.9,clouds=None,ozone=1.0,cover=1.0,tone=(1,1,1),night=0,rot=0):
    """sun=(direction it comes FROM in degrees, height in degrees). clouds: a name made by r21.clouds"""
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes.clear(); t=T(w.node_tree); az,el=[math.radians(a) for a in sun]
    sk=t('Sky',{'sky_type':'MULTIPLE_SCATTERING','sun_disc':False,'sun_elevation':el,'sun_rotation':math.pi/2-az,'air_density':1.0,'aerosol_density':dust,'ozone_density':ozone,'altitude':100}); g=t('TexCoord').outputs['Generated']; c=sk.outputs[0]
    if tone!=(1,1,1): c=t.mix(c,(*[x*.5 for x in tone],1),1,'MULTIPLY')
    if clouds:
        im=t('Environment',{'image':bpy.data.images.load(os.path.join(TEX,f'clouds_{clouds}.png'),check_existing=True)}); im.image.colorspace_settings.name='Non-Color'; t.set(im.inputs[0],t.scale(g,1,r=(0,0,rot))); r,al,gl=t('SeparateColor',Color=im.outputs[0]).outputs   # r how sunlit, g how thick, b edge glow
        lum=t.lerp(.35,1,0); hz=sk; warm=t.mix((1.0,.42,.16,1),(1.0,.93,.84,1),min(1,max(0,(sun[1]-2)/25))); k=7*(.25+min(1,sun[1]/22)); lit=t.mix((0,0,0,1),warm,1); amb=t.mix(c,(.30,.36,.48,1),.45)
        if clouds=='storm': c=t.mix(c,(1.1,1.25,1.4,1),.8); amb=t.rgb((.75,.86,1.0,1)); k=2.6; lit=t.rgb((1,.97,.92,1))
        
        cc=t('VectorMath',{'operation':'SCALE'}); t.set(cc.inputs[0],lit); t.set(cc.inputs['Scale'],t.m('MULTIPLY',t.m('ADD',r,t.m('MULTIPLY',gl,1.6)),k*cover)); am=t('VectorMath',{'operation':'SCALE'}); t.set(am.inputs[0],amb); am.inputs['Scale'].default_value=1.0; ad=t('VectorMath',{'operation':'ADD'}); t.set(ad.inputs[0],cc); t.set(ad.inputs[1],am); c=t.mix(c,ad.outputs[0],al)
    b=t('Background',Color=c,Strength=strength); o=t('OutputWorld'); t.set(o.inputs[0],b)
    try: w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=512
    except Exception: pass
    _bake(repr((sun,dust,clouds,ozone,cover,tone,rot)),strength)
    if sun_e!=0:
        l=bpy.data.lights.new('sun','SUN'); e=sun[1]; q=min(1,max(0,e/30)); l.energy=sun_e if sun_e is not None else 8+20*q**.6; l.color=(1,.52+.42*q**.6,.24+.62*q**.7); l.angle=math.radians(sun_size); o=obj('sun',l); o.rotation_euler=(V((-math.cos(az)*math.cos(el),-math.sin(az)*math.cos(el),-math.sin(el)))).to_track_quat('-Z','Y').to_euler(); return o
CACHE=os.environ.get('R21_CACHE','/tmp/r21cache')
def _bake(key,strength,W=4096):
    """the sky is slow to work out for every ray, so it's painted once into an image"""
    import hashlib; s=bpy.context.scene; f=os.path.join(CACHE,'sky_'+hashlib.md5(key.encode()).hexdigest()[:10]+'.exr'); w=s.world
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f),exist_ok=True); b=[n for n in w.node_tree.nodes if n.type=='BACKGROUND'][0]; b.inputs[1].default_value=1; sc=bpy.data.scenes.new('skybake'); sc.world=w; sc.render.engine='CYCLES'; c=sc.cycles; c.samples=1; c.use_denoising=False; c.use_adaptive_sampling=False; c.pixel_filter_type='BOX'; cam=bpy.data.cameras.new('pc'); cam.type='PANO'; cam.panorama_type='EQUIRECTANGULAR'; o=bpy.data.objects.new('pc',cam); sc.collection.objects.link(o); o.rotation_euler=(math.pi/2,0,-math.pi/2); sc.camera=o; r=sc.render; r.resolution_x,r.resolution_y=W,W//2; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='16'; r.filepath=f[:-4]+f'_{os.getpid()}.exr'; bpy.ops.render.render(write_still=True,scene=sc.name); os.replace(r.filepath,f); bpy.data.scenes.remove(sc); bpy.data.objects.remove(o)
    w2=bpy.data.worlds.new('w2'); w2.use_nodes=True; w2.node_tree.nodes.clear(); t=T(w2.node_tree); im=t('Environment',{'image':bpy.data.images.load(f)}); t.set(im.inputs[0],t('TexCoord').outputs['Generated']); t.set(t('OutputWorld').inputs[0],t('Background',Color=im.outputs[0],Strength=strength)); s.world=w2; q=t.t.nodes[im.name].image; W0,H0=q.size; a=np.empty(W0*H0*4,np.float32); q.pixels.foreach_get(a); a=np.minimum(a.reshape(H0,W0,4)[H0//2::16,::16,:3],20); c=np.cos(np.linspace(0,math.pi/2,len(a)))[:,None,None]; w2['amb']=[float(x)*strength*.8 for x in (a*c).sum((0,1))/(c.sum()*a.shape[1])]
    try: w2.cycles.sampling_method='MANUAL'; w2.cycles.sample_map_resolution=512
    except Exception: pass
def hdri(name,strength=1,rot=0):
    """light from one of the CC0 photo skies: city courtyard forest interior night studio sunrise sunset. They are small, so keep them out of focus or behind things"""
    f=os.path.join(os.path.dirname(bpy.__file__),f'{bpy.app.version[0]}.{bpy.app.version[1]}','datafiles','studiolights','world',name+'.exr'); s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes.clear(); t=T(w.node_tree); im=t('Environment',{'image':bpy.data.images.load(f,check_existing=True)}); t.set(im.inputs[0],t.scale(t('TexCoord').outputs['Generated'],1,r=(0,0,math.radians(rot)))); t.set(t('OutputWorld').inputs[0],t('Background',Color=im.outputs[0],Strength=strength))
def plane(name,x0,x1,y0,y1,m,z=0,n=1):
    X=np.linspace(x0,x1,n+1); Y=np.linspace(y0,y1,n+1); v=[(x,y,z) for y in Y for x in X]; f=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)]; return obj(name,mesh(name,v,f,m))
# ---- plants
def leafm(name,c1,c2,rough=.5,trans=.35):
    m,t=new(name); r=t('ObjectInfo').outputs['Random']; g=t('NewGeometry'); a=t.mix((*c1,1),(*c2,1),t('NewGeometry').outputs['Random Per Island']); a=t.mix(a,(*[x*.55 for x in c1],1),t.m('MULTIPLY',r,.7)); d=t('BsdfDiffuse',Color=a); tr=t('BsdfTranslucent',Color=t.mix(a,(.9,1.0,.25,1),.35,'MULTIPLY') if False else a); gl=t('BsdfGlossy',Color=(.5,.5,.5),Roughness=rough); m1=t('MixShader',i0=trans,i1=d,i2=tr); f=t('Fresnel',IOR=1.35); t.out(t('MixShader',i0=t.m('MULTIPLY',f.outputs[0],.6),i1=m1,i2=gl)); return m
@mat
def grassg(): return leafm('grassg',(.085,.125,.022),(.19,.20,.050))
@mat
def grassd(): return leafm('grassd',(.36,.27,.12),(.22,.19,.075))
@mat
def leafg(): return leafm('leafg',(.050,.085,.018),(.095,.135,.030),.45,.3)
@mat
def bark(): return mats.flat('bark',(.10,.075,.055),.95)
def blades(n,size,h,seed,dry=.3,lean=.45,w=.0028,nseg=3):
    """a square of real grass blades as arrays"""
    r=np.random.default_rng(seed); cl=r.random((max(4,n//14),2))*size; p=cl[r.integers(0,len(cl),n)]+r.normal(0,.022,(n,2)); a=r.random(n)*6.283; H=h*(.35+.9*r.random(n)**1.3); W=w*(.7+.7*r.random(n)); ln=lean*(.3+r.random(n))*H; bd=r.random(n)*6.283; V_=[]; F=[]
    dx=np.stack([np.cos(a),np.sin(a)],1); bx=np.stack([np.cos(bd),np.sin(bd)],1); K=nseg+1; P=[]
    for i in range(K):
        u=i/nseg; c=p+bx*(ln*u*u)[:,None]; z=H*(u-.18*u*u*lean); ww=W*(1-u)**.6
        P+= [np.c_[c-dx*ww[:,None],z]]+([np.c_[c+dx*ww[:,None],z]] if i<nseg else [])
    v=np.stack(P,1); q=v.shape[1]; o=np.arange(n)[:,None]*q; f=np.concatenate([o+np.array([[2*i,2*i+1,2*i+3 if i<nseg-1 else 2*i+2,2*i+2]]) for i in range(nseg)]); mt=(r.random(n)<dry); return v.reshape(-1,3),f,np.tile(mt,nseg)
def grass(name,pos,h=.09,size=.5,n=420,dry=.35,kinds=4,scale=(.75,1.3),seed=0,w=.0028):
    """grass tiles (size x size metres) copied to every point in pos"""
    P=[]
    for k in range(kinds):
        v,f,m=blades(n,size,h,seed*10+k,dry,w=w); v[:,:2]-=size/2; f3=f.copy(); me=mesh(f'{name}{k}',v,f3,'grassg'); me.materials.append(mats.get('grassd')); me.polygons.foreach_set('material_index',m.astype(np.int32)); P.append(obj(f'{name}{k}',me))
    r=np.random.default_rng(seed+5); return scatter(name,P,pos,yaw=r.random(len(pos))*6.283,scale=scale[0]+(scale[1]-scale[0])*r.random(len(pos)))
def grid(x0,x1,y0,y1,step,jitter=.5,seed=0,keep=None,z=None):
    X,Y=np.meshgrid(np.arange(x0,x1,step),np.arange(y0,y1,step)); r=np.random.default_rng(seed); p=np.stack([X.ravel(),Y.ravel()],1)+r.uniform(-jitter,jitter,(X.size,2))*step; 
    if keep is not None: p=p[keep(p[:,0],p[:,1])]
    return np.c_[p,np.zeros(len(p)) if z is None else z(p[:,0],p[:,1])]
def tree(name,H=8,seed=0,leaves=11000,leaf=.24,crown=.84,m='leafg',spread=.40):
    r=np.random.default_rng(seed); B=Builder(); B.tube('bark',[(0,0,-.3),(r.normal(0,.1),r.normal(0,.1),H*.3),(r.normal(0,.25),r.normal(0,.25),H*.62),(r.normal(0,.3),r.normal(0,.3),H*.88)],[H*.022,H*.019,H*.015,H*.005],8); cs=[]
    for i in range(15):
        z0=H*(1-crown)+H*crown*.78*r.random(); a=r.random()*6.283; L=H*spread*(1-.55*(z0/H-.38)/.6)*(.55+.6*r.random()); e=(math.cos(a)*L,math.sin(a)*L,z0+L*(.25+.4*r.random())); B.tube('bark',[(0,0,z0),(e[0]*.5,e[1]*.5,z0+(e[2]-z0)*.35),e],[H*.007,H*.005,H*.002],5); cs.append((e,L*.55+H*.03))
    cs.append(((0,0,H*.93),H*.10)); cs=[cs[i%len(cs)] for i in range(60)]; c=np.array([x[0] for x in cs])+r.normal(0,H*.035,(60,3)); rad=np.array([x[1] for x in cs])*(.5+.5*r.random(60)); k=r.integers(0,60,leaves); d=r.standard_normal((leaves,3)); d/=np.linalg.norm(d,axis=1)[:,None]; p=c[k]+d*(rad[k]*r.random(leaves)**.45)[:,None]*np.array([1,1,.72]); u=r.standard_normal((leaves,3)); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(u,d); w/=np.linalg.norm(w,axis=1)[:,None]+1e-6; s=(leaf*(.6+.7*r.random(leaves)))[:,None]
    v=np.stack([p-u*s*.5,p+w*s*.32,p+u*s*.5,p-w*s*.32],1).reshape(-1,3); f=np.arange(leaves*4).reshape(-1,4); o=B.build(name); n0=len(o.data.vertices); lf=obj(name+'l',mesh(name+'l',v,f,m)); 
    bpy.ops.object.select_all(action='DESELECT'); lf.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.join(); return o
def trees(name,pos,H=(6,11),kinds=4,seed=0,**k):
    P=[tree(f'{name}{i}',8,seed*7+i,**k) for i in range(kinds)]; r=np.random.default_rng(seed); return scatter(name,P,pos,scale=(H[0]+(H[1]-H[0])*r.random(len(pos)))/8)
def hill(name,R,h,m,seed=0,n=240,d=160,off=-2):
    """a far ridge all the way round"""
    r=np.random.default_rng(seed); a=np.linspace(0,2*math.pi,n+1)[:-1]; y=sum(np.sin(a*k+r.random()*6.28)*r.random()/k**.7 for k in (2,3,5,8,13,21)); y=(y-y.min())/(y.max()-y.min()); v=np.concatenate([np.c_[R*np.cos(a),R*np.sin(a),np.full(n,off)],np.c_[(R+d)*np.cos(a),(R+d)*np.sin(a),h*(.3+.7*y)]]); f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]; return obj(name,mesh(name,v,f,m))
def haze(far=900.,start=0.,most=.97,skip=(),color=None):
    """air: everything fades into the colour of the sky behind it. far = metres at which 63 % is gone. Call it last, after all materials exist"""
    s=bpy.context.scene; bg=[n for n in s.world.node_tree.nodes if n.type=='BACKGROUND'][0]; en=[n for n in s.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT'] if color is None else []; k=1. if color else bg.inputs[1].default_value
    if en:
        im=en[0].image; f=im.filepath[:-4]+'_haze.exr'
        if not os.path.exists(f):
            w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,4); row=a[int(h*.505):int(h*.545),:,:3].mean(0); n=w//40; row=np.stack([np.convolve(np.r_[row[-n:,c],row[:,c],row[:n,c]],np.hanning(2*n+1)/np.hanning(2*n+1).sum(),'valid') for c in range(3)],1)[::w//256]; b=np.ones((2,len(row),4),np.float32); b[...,:3]=row; q=bpy.data.images.new('hz',len(row),2,float_buffer=True); q.pixels.foreach_set(b.ravel()); q.filepath_raw=f[:-4]+f'_{os.getpid()}.exr'; q.file_format='OPEN_EXR'; q.save(); os.replace(q.filepath_raw,f)
        im=bpy.data.images.load(f,check_existing=True)
    for m in list(bpy.data.materials):
        if m.name in skip or not m.node_tree or m.get('hz'): continue
        o=[n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL']
        if not o or not o[0].inputs[0].links: continue
        m['hz']=1; t=T(m.node_tree); sh=o[0].inputs[0].links[0].from_socket; cd=t('CameraData').outputs['View Distance']; lp=t('LightPath').outputs['Is Camera Ray']; f=t.m('MULTIPLY',t.m('MULTIPLY',t.m('SUBTRACT',1,t('Math',{'operation':'EXPONENT'},i0=t.m('MULTIPLY',t.m('MAXIMUM',t.m('SUBTRACT',cd,start),0),-1/far))),most),lp)
        if en: e=t('Environment',{'image':im}); v=t('VectorMath',{'operation':'SCALE'}); t.set(v.inputs[0],t('NewGeometry').outputs['Incoming']); v.inputs['Scale'].default_value=-1; t.set(e.inputs[0],v.outputs[0]); c=e.outputs[0]
        else: c=t.rgb(color or (.02,.024,.034))
        t.set(o[0].inputs[0],t('MixShader',i0=f,i1=sh,i2=t('Emission',Color=c,Strength=k)))
