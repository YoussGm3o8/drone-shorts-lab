"""Full size frames that hold still. Every frame is drawn at 1080x1920 with few samples, cleaned on its own, and then averaged with its neighbours along the exact motion the renderer knows.
A neighbour only counts where it shows the same spot: the way there and back must meet, the distance must match, the colour must be close, and it may not leave the colours found right around the pixel.
draw(F,i,path) is used by the render, mix(F,i,lo,hi) by the finish."""
import os,sys,glob,math,ctypes as C,numpy as np,cv2
P=C.c_void_p; _L=None
def _oidn():
    global _L,_D
    if _L is None:
        import bpy; _L=C.CDLL([f for d in sys.path for f in glob.glob(os.path.join(d,'bpy','lib','libOpenImageDenoise.so*'))][0])
        for n,r,t in (('oidnNewDevice',P,[C.c_int]),('oidnCommitDevice',None,[P]),('oidnNewFilter',P,[P,C.c_char_p]),('oidnSetSharedFilterImage',None,[P,C.c_char_p,P,C.c_int]+[C.c_size_t]*5),('oidnSetFilterBool',None,[P,C.c_char_p,C.c_bool]),('oidnCommitFilter',None,[P]),('oidnExecuteFilter',None,[P]),('oidnReleaseFilter',None,[P]),('oidnGetDeviceError',C.c_int,[P,C.POINTER(C.c_char_p)])): f=getattr(_L,n); f.restype=r; f.argtypes=t
        _D=_L.oidnNewDevice(0); _L.oidnCommitDevice(_D)
    return _L
def clean(c,alb,nor):
    L=_oidn(); h,w=c.shape[:2]
    def run(out,imgs,**b):
        f=L.oidnNewFilter(_D,b'RT')
        for n,x in {**imgs,'output':out}.items(): L.oidnSetSharedFilterImage(f,n.encode(),x.ctypes.data,3,w,h,0,0,0)
        for n,v in b.items(): L.oidnSetFilterBool(f,n.encode(),v)
        L.oidnCommitFilter(f); L.oidnExecuteFilter(f); e=C.c_char_p()
        if L.oidnGetDeviceError(_D,C.byref(e)): raise RuntimeError(e.value)
        L.oidnReleaseFilter(f); return out
    c,alb,nor=[np.ascontiguousarray(x,np.float32) for x in (c,alb,nor)]; alb=run(np.empty_like(alb),dict(albedo=alb)); nor=run(np.empty_like(nor),dict(normal=nor)); return run(np.empty_like(c),dict(color=c,albedo=alb,normal=nor),hdr=True,cleanAux=True)
def chans(p):
    import OpenEXR; o={}
    for q in OpenEXR.File(p).parts:
        for k,v in q.channels.items(): o[k.split('.',1)[1] if '.' in k else k]=v.pixels.astype(np.float32)
    return o
def save(p,d):
    import OpenEXR; OpenEXR.File({'type':OpenEXR.scanlineimage,'compression':OpenEXR.ZIP_COMPRESSION},d).write(p)
def draw(F,i,path,spp=None,threads=0,k=1.):
    """path gets the cleaned light + depth, path_v.exr the exact motion, path.npy the puffs. gives the seconds of drawing"""
    import bpy; x,_=F.at(i); F.open(x.scene,k,threads); s=bpy.context.scene; c=s.cycles; v=s.view_layers[0]; g=s.render.image_settings; q=path[:-4]+'_raw.exr'; keep=(c.use_denoising,c.use_adaptive_sampling,c.max_bounces,s.camera.data.dof.use_dof)
    c.use_denoising=False; c.use_adaptive_sampling=False; v.cycles.denoising_store_passes=True; v.use_pass_vector=False; g.color_depth='16'; g.exr_codec='DWAA'; dt=F.frame(i,k,q,spp,threads); os.replace(q[:-4]+'.npy',path[:-4]+'.npy'); r=chans(q); o=np.maximum(clean(r['Combined'][...,:3],r['Denoising Albedo'],np.dstack([r['Denoising Normal.'+k] for k in 'XYZ'])),0); z=r['Depth.Z']
    v.cycles.denoising_store_passes=False; v.use_pass_vector=True; c.max_bounces=0; g.color_depth='32'; g.exr_codec='ZIP'
    try: dt+=F.frame(i,k,q,1,threads,motion=True); m=chans(q)
    finally: v.use_pass_vector=False; c.use_denoising,c.use_adaptive_sampling,c.max_bounces=keep[:3]; v.cycles.denoising_store_passes=False; g.color_depth='16'; g.exr_codec='DWAA'
    os.remove(q); os.remove(q[:-4]+'.npy'); save(path[:-4]+'_v.exr',{**{'V.Vector.'+k:m['Vector.'+k].astype(np.float16) for k in 'XYZW'},'V.Depth.Z':m['Depth.Z']}); save(path,{**{'V.Combined.'+k:np.minimum(o[...,j],6e4).astype(np.float16) for j,k in enumerate('RGB')},'V.Depth.Z':z}); return dt
_C={}; _V={}
def _col(F,i):
    if i not in _C: q=chans(F.path(i)); o=np.dstack([q['Combined.'+k] for k in 'RGB']) if 'Combined.R' in q else q['Combined'][...,:3]; _C[i]=(o/(o+.35),q['Depth.Z'])
    return _C[i]
def _vec(F,i):
    if i not in _V: q=chans(F.path(i)[:-4]+'_v.exr'); far=lambda k:np.clip(np.nan_to_num(q['Vector.'+k],nan=4e3),-4e3,4e3); _V[i]=(q['Depth.Z'],{-1:(far('X'),-far('Y')),1:(-far('Z'),far('W'))}) # a thing right at the lens can move further than the file can hold (inf)
    return _V[i]
def calmzone(v):
    """1 where nothing fast is near. The soft edge a fast thing leaves in the picture belongs to this frame alone, so nothing is averaged there"""
    h,w=v[1][0].shape; g=np.zeros((h//2,w//2),np.float32)
    for d in (-1,1):
        q=[np.clip(np.nan_to_num(x[:h//2*2:2,:w//2*2:2]),-400,400).astype(np.float32) for x in v[d]]
        for r in (1,2,5,12,24):
            K=np.ones((2*r+1,)*2,np.uint8); a=np.hypot(*[cv2.dilate(x,K)-cv2.erode(x,K) for x in q])*.25; g=np.maximum(g,np.clip(a/(2*r)*1.4-.7,0,1))
    return 1-np.clip(cv2.resize(cv2.GaussianBlur(cv2.dilate(g,np.ones((5,5),np.uint8)),(0,0),1.5),(w,h)),0,1)
def mix(F,i,lo,hi,R=4,tol=.2,sky=1e5):
    """lo..hi = first and last frame of this shot. gives (light, depth)"""
    for D in (_C,_V): [D.pop(k) for k in list(D) if abs(k-i)>R+1]
    c,z1=_col(F,i); z=_vec(F,i)[0]; h,w=z.shape; Y,X=np.mgrid[0:h,0:w].astype(np.float32); sm=lambda x,mx,my:cv2.remap(x,mx,my,cv2.INTER_NEAREST,borderMode=cv2.BORDER_REFLECT); bl=lambda x:cv2.GaussianBlur(x,(0,0),1.5); cb=bl(c); K=np.ones((3,3),np.uint8); a=cv2.erode(c,K); b=cv2.dilate(c,K); pad=.15*(b-a)+.004; a=a-pad; b=b+pad
    S=c.copy(); W=np.ones((h,w,1),np.float32); base=(z<sky)*calmzone(_vec(F,i)[1]); T=tol*(.25+cb.mean(2))
    for d in (-1,1):
        mx,my=X,Y; ok=base; zc=z
        for k in range(1,R+1):
            j=i+d*k
            if j<lo or j>hi or not os.path.exists(F.path(j)): break
            vx,vy=_vec(F,j-d)[1][d]; nx=mx+sm(vx,mx,my); ny=my+sm(vy,mx,my); zj,bk=_vec(F,j); bx,by=bk[-d]; ex=nx+sm(bx,nx,ny)-mx; ey=ny+sm(by,nx,ny)-my; zz=sm(zj,nx,ny)
            ok=ok*np.exp(-(ex*ex+ey*ey)/.5)*(np.abs(np.log(np.maximum(zz,1e-3)/np.maximum(zc,1e-3)))<.05)*(nx>=0)*(nx<=w-1)*(ny>=0)*(ny<=h-1); zc=zz; mx,my=nx,ny
            n=np.clip(cv2.remap(_col(F,j)[0],mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT),a,b); e=np.abs(bl(n)-cb).max(2); q=(cv2.GaussianBlur(ok,(0,0),.7)*np.exp(-(e/T)**2))[...,None]; S+=n*q; W+=q
    o=np.clip(S/W,0,.9995); return .35*o/(1-o),z1
def shake(A):
    """pictures in a row (uint8 RGB). For every 120 px tile with texture: what changes between frames once the movement is taken out, against the detail there"""
    G=[cv2.cvtColor(a,cv2.COLOR_RGB2GRAY) for a in A]; D=cv2.DISOpticalFlow_create(1); g=lambda f:cv2.GaussianBlur(f,(0,0),2); hp=lambda f:(lambda h:h-cv2.GaussianBlur(h,(0,0),6))(f.astype(np.float32)); yy,xx=np.indices(G[0].shape).astype(np.float32); T=lambda e:cv2.resize(e*e,(e.shape[1]//120,e.shape[0]//120),interpolation=cv2.INTER_AREA); E=S=0
    for a,b in zip(G,G[1:]): f=D.calc(g(a),g(b),None); h=hp(a); E=E+T(h-cv2.remap(hp(b),xx+f[...,0],yy+f[...,1],cv2.INTER_LINEAR)); S=S+T(h)
    n=len(G)-1; E,S=np.sqrt(E/n),np.sqrt(S/n); return np.where(S>6,E/np.maximum(S,1e-3),np.nan)
def check(F,t,n=8):
    """draws n frames in a row (they count for the render), finishes them and says how much they shake"""
    from . import post; i=int(t*F.fps); x,j=F.at(i); a=min(i,i-j+x.n-n); os.makedirs(os.path.join(F.out,'frames'),exist_ok=True)
    for q in range(a,a+n):
        p=F.path(q); r=p[:-4]+'_part.exr'
        if not os.path.exists(p): F.draw(q,r); [os.replace(r[:-4]+e,p[:-4]+e) for e in ('.npy','_v.exr','.exr') if os.path.exists(r[:-4]+e)]
    d=F.ov.draw; F.ov.draw=lambda im,t:None; A=[post.frame(F,q) for q in range(a,a+n)]; F.ov.draw=d; m=A[2:-2] if n>=8 else A; s=shake(m); f=os.path.join(F.out,f'flicker_{t:05.2f}.png'); y,x0=[int(v)*120 for v in np.unravel_index(np.nanargmax(s),s.shape)]; y=min(max(0,y-180),1920-480); x0=min(max(0,x0-180),1080-480); cv2.imwrite(f,np.hstack([q[y:y+480,x0:x0+480] for q in m[:4]])[...,::-1])
    print(f'shake {np.nanmedian(s):.2f} for most of the picture, {np.nanpercentile(s,90):.2f} in the worst tenth. {f} shows the worst spot in 4 frames in a row. Up to .3 is steady, from .45 on it flickers (first number)',flush=True)
def jumps(F,names=()):
    """how much each thing jerks back and forth on the picture from frame to frame, in pixels at 1080 wide. No drawing, seconds a shot. Catches a rattle that is written into a scene, which no renderer can make smooth. First number: up to 3 is fine"""
    import bpy; from bpy_extras.object_utils import world_to_camera_view as W; from .film import NOW
    for x in F.shots:
        if names and x.name not in names: continue
        P={}; F.open(x.scene,.25); sc=bpy.context.scene; a=F.span(x.name)[0]
        for j in range(x.n):
            NOW.shot=x; NOW.k=.25; NOW.T=(a+j)/F.fps; NOW.main=True; NOW.t=j/F.fps; NOW.sprites=[]; NOW.late=[]; x.f(F.S,j/F.fps); [q() for q in NOW.late]; bpy.context.view_layer.update()
            for o in F.obs:
                if o.type not in ('MESH','EMPTY') or o.hide_render: continue
                q=W(sc,sc.camera,o.matrix_world.translation)
                if q.z>0 and -.1<q.x<1.1 and -.1<q.y<1.1: P.setdefault(o.name,{})[j]=(q.x*1080,q.y*1920)
        R=[]
        for n,d in P.items():
            c={j:(d[j+1][0]-2*d[j][0]+d[j-1][0],d[j+1][1]-2*d[j][1]+d[j-1][1]) for j in d if j-1 in d and j+1 in d}
            r=[(min(math.hypot(*c[j]),math.hypot(*c[j+1])) if c[j][0]*c[j+1][0]+c[j][1]*c[j+1][1]<0 else 0.,j) for j in c if j+1 in c]     # speeding up and slowing down in turn = a rattle, a quick hand is not
            if len(r)>5: v=sorted(q for q,_ in r); R.append((v[int(len(v)*.9)],max(r),n))
        R.sort(reverse=True); print(f'{x.name:8}'+'   '.join(f'{n} {p:.0f} (once {m[0]:.0f}, {m[1]/F.fps:.1f} s)' for p,m,n in R[:5]),flush=True)
