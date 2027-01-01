"""The camera stands still, so the room is drawn once, well, and after that only the part of the picture where something moves.
Use: region.on(F,boxes) where boxes() gives [(place,radius)] in the world for the frame just set up, or None for the whole picture."""
import os,types,shutil,numpy as np,cv2
from r21 import steady
from r21.film import NOW
_clean=steady.clean; _R=[None]
def clean(c,alb,nor):
    if _R[0] is None: return _clean(c,alb,nor)
    x0,y0,x1,y1=_R[0]; o=np.zeros_like(c); q=[a[y0:y1,x0:x1] for a in (c,alb,nor)]; o[y0:y1,x0:x1]=_clean(*q); return o
steady.clean=clean
def load(p):
    a=steady.chans(p); b=steady.chans(p[:-4]+'_v.exr'); c=np.dstack([a['Combined.'+k] for k in 'RGB']) if 'Combined.R' in a else a['Combined'][...,:3]; return c,a['Depth.Z'],np.dstack([b['Vector.'+k] for k in 'XYZW']),b['Depth.Z']
def store(p,c,z,v,z1):
    steady.save(p[:-4]+'_v.exr',{**{'V.Vector.'+k:v[...,j].astype(np.float16) for j,k in enumerate('XYZW')},'V.Depth.Z':z1}); steady.save(p,{**{'V.Combined.'+k:np.minimum(c[...,j],6e4).astype(np.float16) for j,k in enumerate('RGB')},'V.Depth.Z':z})
def rects(pts,W,H,pad=26):
    from bpy_extras.object_utils import world_to_camera_view as P; import bpy; s=bpy.context.scene; L=[]; cam=s.camera; r_=cam.matrix_world.to_3x3()
    for p,r in pts:
        q=[P(s,cam,p+r_@type(p)((a*r,b*r,0))) for a,b in ((1,0),(-1,0),(0,1),(0,-1))]
        if min(k.z for k in q)<.05: return [(0,0,W,H)]
        x=[k.x*W for k in q]; y=[(1-k.y)*H for k in q]; a=[max(0,int(min(x)-pad)),max(0,int(min(y)-pad)),min(W,int(max(x)+pad)),min(H,int(max(y)+pad))]
        if a[2]-a[0]>8 and a[3]-a[1]>8: L.append(a)
    go=True
    while go:                                          # join those that touch
        go=False
        for i in range(len(L)):
            for j in range(i+1,len(L)):
                a,b=L[i],L[j]
                if a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]: L[i]=[min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3])]; L.pop(j); go=True; break
            if go: break
    return L
def on(F,boxes,plates,pspp=48,same={}):
    """plates: {shot name: the name of its empty room}, F.empty(shot) hides what moves"""
    base=steady.draw; _P={}; _S={}
    def draw(s,i,path,k=1.,spp=None,threads=0):
        import bpy; x,j=s.at(i); key=plates.get(x.name)
        if key is None:
            q=(x.name,same[x.name](j/s.fps)) if x.name in same else None
            if q in _S and os.path.exists(_S[q]): [shutil.copy(_S[q][:-4]+e,path[:-4]+e) for e in ('.exr','_v.exr','.npy')]; return 0.
            dt=base(s,i,path,spp,threads,k)
            if q: c,z,v,z1=load(path); store(path,c,z,v*0,z1); d=os.path.join(s.out,'plates',f'{q[0]}{q[1]}.exr'); os.makedirs(os.path.dirname(d),exist_ok=True); [shutil.copy(path[:-4]+e,d[:-4]+e) for e in ('.exr','_v.exr','.npy')]; _S[q]=d
            return dt
        W,H=max(16,round(s.size[0]*k/2)*2),max(16,round(s.size[1]*k/2)*2); pf=os.path.join(s.out,'plates',f'{key}_{W}.exr'); t=0.
        if key not in _P:
            if not os.path.exists(pf):
                os.makedirs(os.path.dirname(pf),exist_ok=True); f=x.f; x.f=lambda S,t,f=f:(f(S,0.),s.empty(S)); b=x.blur; x.blur=0
                try: t+=base(s,i,pf[:-4]+'_new.exr',pspp,threads,k)
                finally: x.f=f; x.blur=b
                c,z,v,z1=load(pf[:-4]+'_new.exr'); store(pf,c,z,v*0,z1); [os.remove(pf[:-4]+e) for e in ('_new.exr','_new_v.exr','_new.npy')]
            _P[key]=load(pf)
        s.open(x.scene,k,threads); NOW.main=True; NOW.late=[]; NOW.sprites=[]; x.f(s.S,j/s.fps); bpy.context.view_layer.update(); B=boxes(); C,Z,VV,Z1=[a.copy() for a in _P[key]]; r=bpy.context.scene.render
        for n,(x0,y0,x1,y1) in enumerate(rects(B,W,H)):
            r.use_border=True; r.use_crop_to_border=False; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x0/W,x1/W,1-y1/H,1-y0/H; _R[0]=(x0,y0,x1,y1); q=path[:-4]+f'_b{n}.exr'
            try: t+=base(s,i,q,spp,threads,k)
            finally: _R[0]=None; r.use_border=False
            c,z,v,z1=[a[y0:y1,x0:x1] for a in load(q)]; P,Pz,_,_=[a[y0:y1,x0:x1] for a in _P[key]]; h,w=z.shape; yy,xx=np.mgrid[0:h,0:w]; e=np.minimum.reduce([xx+(0 if x0>0 else 99),yy+(0 if y0>0 else 99),w-1-xx+(0 if x1<W else 99),h-1-yy+(0 if y1<H else 99)]); m=np.clip((e-3)/22,0,1)
            d=np.abs(cv2.GaussianBlur(c,(0,0),4)-cv2.GaussianBlur(P,(0,0),4)).max(2)/(cv2.GaussianBlur(P,(0,0),4).max(2)+.02); g=np.clip((d-.03)/.07,0,1); mv=((np.abs(z1-_P[key][3][y0:y1,x0:x1])>.01*Pz)|(np.abs(v).max(2)>.05)).astype(np.float32); g=np.maximum(g,cv2.dilate(mv,np.ones((9,9),np.uint8))); g=cv2.GaussianBlur(cv2.dilate(g.astype(np.float32),np.ones((7,7),np.uint8)),(0,0),4)*m; g=g[...,None]
            C[y0:y1,x0:x1]=P*(1-g)+c*g; Z[y0:y1,x0:x1]=z; VV[y0:y1,x0:x1]=v; Z1[y0:y1,x0:x1]=z1; [os.remove(q[:-4]+a) for a in ('.exr','_v.exr') ]; os.replace(q[:-4]+'.npy',path[:-4]+'.npy')
        if not B: np.save(path[:-4]+'.npy',np.zeros((0,17),np.float32))
        store(path,C,Z,VV,Z1); return t
    F.draw=types.MethodType(draw,F)
