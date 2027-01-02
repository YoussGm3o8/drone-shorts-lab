"""draws the film like 'make' does, only ten frames of light first and then their ten frames of motion: switching back and forth costs 8 s a frame.   python batch.py [shot ...]   goes on where it stopped"""
import sys,os,time,numpy as np
W=sys.argv[1:]; sys.argv=['dropbet.py']
import dropbet as G, bpy
from r21 import steady,post
from r21.steady import chans,clean,save
F=G.F; F.spp=int(os.environ.get('SP',F.spp))          # SP=5: as steady as 8 here (.115 against .109), a third faster
def clean(c,alb,nor):
    """steady.clean, with the two helper pictures at the medium setting: 3 s less a frame"""
    import ctypes as C; L=steady._oidn(); D=steady._D; h,w=c.shape[:2]; L.oidnSetFilterInt.argtypes=[C.c_void_p,C.c_char_p,C.c_int]; L.oidnSetFilterInt.restype=None
    def run(out,imgs,q=0,**b):
        f=L.oidnNewFilter(D,b'RT')
        for n,x in {**imgs,'output':out}.items(): L.oidnSetSharedFilterImage(f,n.encode(),x.ctypes.data,3,w,h,0,0,0)
        for n,v in b.items(): L.oidnSetFilterBool(f,n.encode(),v)
        q and L.oidnSetFilterInt(f,b'quality',q); L.oidnCommitFilter(f); L.oidnExecuteFilter(f); e=C.c_char_p()
        if L.oidnGetDeviceError(D,C.byref(e)): raise RuntimeError(e.value)
        L.oidnReleaseFilter(f); return out
    c,alb,nor=[np.ascontiguousarray(x,np.float32) for x in (c,alb,nor)]; t=time.time(); alb=run(np.empty_like(alb),dict(albedo=alb),QA); nor=run(np.empty_like(nor),dict(normal=nor),QA); t1=time.time(); o=run(np.empty_like(c),dict(color=c,albedo=alb,normal=nor),QC,hdr=True,cleanAux=True); print(f'clean {t1-t:.1f} {time.time()-t1:.1f}',flush=True); return o
QA,QC=5,0
def light(i):
    p=F.path(i)[:-4]
    if os.path.exists(p+'_lit.exr') or os.path.exists(p+'.exr'): return
    x,_=F.at(i); F.open(x.scene,1.,0); s=bpy.context.scene; c=s.cycles; v=s.view_layers[0]; g=s.render.image_settings; q=p+'_raw.exr'
    c.use_denoising=False; c.use_adaptive_sampling=False; v.cycles.denoising_store_passes=True; v.use_pass_vector=False; g.color_depth='16'; g.exr_codec='DWAA'; F.frame(i,1.,q,None,0); os.replace(q[:-4]+'.npy',p+'.npy'); r=chans(q)
    o=np.maximum(clean(r['Combined'][...,:3],r['Denoising Albedo'],np.dstack([r['Denoising Normal.'+k] for k in 'XYZ'])),0); z=r['Depth.Z']; os.remove(q)
    save(p+'_tmp.exr',{**{'V.Combined.'+k:np.minimum(o[...,j],6e4).astype(np.float16) for j,k in enumerate('RGB')},'V.Depth.Z':z}); os.replace(p+'_tmp.exr',p+'_lit.exr')
def motion(i):
    p=F.path(i)[:-4]
    if os.path.exists(p+'.exr'): return
    x,_=F.at(i); F.open(x.scene,1.,0); s=bpy.context.scene; c=s.cycles; v=s.view_layers[0]; g=s.render.image_settings; q=p+'_raw.exr'; keep=(c.max_bounces,s.camera.data.dof.use_dof)
    c.use_denoising=False; c.use_adaptive_sampling=False; v.cycles.denoising_store_passes=False; v.use_pass_vector=True; c.max_bounces=0; g.color_depth='32'; g.exr_codec='ZIP'
    try: F.frame(i,1.,q,1,0,motion=True); m=chans(q)
    finally: v.use_pass_vector=False; c.max_bounces=keep[0]; g.color_depth='16'; g.exr_codec='DWAA'
    os.remove(q); os.remove(q[:-4]+'.npy'); save(p+'_v_t.exr',{**{'V.Vector.'+k:m['Vector.'+k].astype(np.float16) for k in 'XYZW'},'V.Depth.Z':m['Depth.Z']}); os.replace(p+'_v_t.exr',p+'_v.exr'); os.replace(p+'_lit.exr',p+'.exr')
d=os.path.join(F.out,'parts'); os.makedirs(d,exist_ok=True); os.makedirs(os.path.join(F.out,'frames'),exist_ok=True)
def patch(n,c,e):
    """draws frames c to e of a shot again (and 4 on each side, for the steadying) and puts them into its finished part"""
    f=F.part(n); a,b=F.reach(n); I=range(max(a,a+c-4),min(b,a+e+4)+1); [light(i) for i in I]; [motion(i) for i in I]; import subprocess as sp
    new={i-a:post.frame(F,i) for i in range(a+c,a+e+1)}; W_,H_=1080,1920; N=W_*H_*3; r=sp.Popen(['ffmpeg','-v','error','-i',f,'-vf','scale=in_color_matrix=bt709:in_range=tv,format=rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
    o=f[:-4]+'_new.mkv'; w=sp.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W_}x{H_}','-r',str(F.fps),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','fast','-crf','8','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',o],stdin=sp.PIPE); k=0
    while True:
        q=r.stdout.read(N)
        if len(q)<N: break
        w.stdin.write(new[k].tobytes() if k in new else q); k+=1
    w.stdin.close(); w.wait(); assert k==b-a+1==post.count(o),k; os.replace(o,f); print('PATCHED',n,c,e,flush=True)
if os.environ.get('PATCH'): n,c,e=os.environ['PATCH'].split(':'); patch(n,int(c),int(e)); sys.exit()
for n in W or [x.name for x in F.shots]:
    f=F.part(n)
    if os.path.exists(f): print('has',n,flush=True); continue
    a,b=F.reach(n); I=list(range(a,b+1))
    for j in range(0,len(I),15):
        t=time.time(); B=I[j:j+15]; todo=[i for i in B if not os.path.exists(F.path(i))]
        [light(i) for i in todo]; [motion(i) for i in todo]; print(f'F {n} {B[0]}-{B[-1]} {(time.time()-t)/max(1,len(todo)):.1f} s each',flush=True)
    post.video(F,f[:-4]+'_part.mkv',crf=10,a=a,b=b); k=post.count(f[:-4]+'_part.mkv')
    if k!=len(I): raise SystemExit(f'{f} has {k} frames, not {len(I)}')
    os.replace(f[:-4]+'_part.mkv',f); print('MADE',n,k,flush=True)
    if os.environ.get('KEEP'): continue          # pictures without words stay, so words can change later
    for i in I: [os.remove(F.path(i)[:-4]+e) for e in ('.exr','_v.exr','.npy') if os.path.exists(F.path(i)[:-4]+e)]
