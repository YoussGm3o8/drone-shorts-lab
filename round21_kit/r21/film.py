"""The driver. A short is one python file:

    from r21.film import *
    F = Film('walls', spp=8, exposure=.9)
    @F.scene('strip')
    def strip(S): S.q = craft.quad(); ...            # built once in each worker, S keeps what you make
    @F.shot(2.0, 'strip')
    def burst(S, t): S.q.pose(...); core.look(...)   # called for the exact time of every frame, t = seconds into this shot
    F.main()

    python shorts/walls.py still 3.2 [--k .5]     one picture at 3.2 s
    python shorts/walls.py sheet [n]              small pictures of the whole short
    python shorts/walls.py flicker 3.2 [n]        n frames in a row from 3.2 s, how much they shake, and a page to look at
    python shorts/walls.py make [shot shot ..]    draws shot by shot, each one ends as out/walls/parts/NN_shot.mkv and its frames are deleted (--keep keeps them)
    python shorts/walls.py finish                 joins the parts, adds the sound
    python shorts/walls.py render [workers]       all frames at once, carries on where it stopped. finish works on these too
Motion blur is real: the shot is asked for a moment before and after each frame, so everything you move smears, and never across a cut."""
import bpy, sys, os, time, math, subprocess, numpy as np, types
from mathutils import Vector as V, Quaternion, Matrix, Euler
from . import core, geo, mats, world, craft, post, steady
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class NOW: sprites=[]; late=[]; main=True; t=0.; shot=None; film=None; k=1.; dt=1/30
class Film:
    def __init__(s,name,size=None,spp=None,fps=30,exposure=0.,blur=.5,look='AgX - Medium High Contrast',calm=True,steady=None): s.name=name; s.calm=calm; s.steady=not os.environ.get('R21_OLD') if steady is None else steady; size=size or ((1080,1920) if s.steady else (576,1024)); spp=max(8,spp or 8) if s.steady else spp or 6; s.gr={}; s.ov=post.Overlay(); s.text=s.ov.text; s.number=s.ov.number; s.flashes=[]; s.sound=None; s.size=size; s.spp=spp; s.fps=fps; s.exposure=exposure; s.blur=blur; s.look=look; s.lut(); s.scenes={}; s.shots=[]; s.cur=None; s.out=os.path.join(os.environ.get('R21_OUT',os.path.join(ROOT,'out')),name); NOW.film=s
    def lut(s):
        s.lutf=os.path.join(world.CACHE,'lut_'+''.join(c for c in s.look if c.isalnum())+'.png'); os.makedirs(world.CACHE,exist_ok=True)
        if not os.path.exists(s.lutf): core.reset(8,8,1); core.bake_lut(s.look,s.lutf)
    def scene(s,name): return lambda f:(s.scenes.__setitem__(name,f),f)[1]
    def shot(s,dur,scene,**k): return lambda f:(s.shots.append(types.SimpleNamespace(f=f,dur=dur,scene=scene,name=f.__name__,n=round(dur*s.fps),**{**dict(spp=None,exposure=None,blur=None,grade=None),**k})),f)[1]
    @property
    def n(s): return sum(x.n for x in s.shots)
    @property
    def dur(s): return s.n/s.fps
    def at(s,i):
        for x in s.shots:
            if i<x.n: return x,i
            i-=x.n
        return s.shots[-1],s.shots[-1].n-1
    def start(s,name):
        """seconds at which a shot begins"""
        t=0
        for x in s.shots:
            if x.name==name: return t/s.fps
            t+=x.n
        raise KeyError(name)
    def open(s,sc,k=1.,threads=0,spp=None):
        if s.cur==(sc,k): return
        core.reset(max(16,round(s.size[0]*k/2)*2),max(16,round(s.size[1]*k/2)*2),spp or s.spp,s.exposure,s.look,s.blur,s.fps,threads); mats.HERO=True; s.S=types.SimpleNamespace(); s.scenes[sc](s.S); s.cur=(sc,k); s.keys={}
        s.obs=[o for o in bpy.context.scene.collection.all_objects if o.type in ('MESH','EMPTY','CAMERA','LIGHT','CURVE','FONT')]
    def _get(s):
        A=np.empty((len(s.obs),13),np.float64)
        for i,o in enumerate(s.obs): A[i,:3]=o.location; A[i,3:7]=o.rotation_quaternion; A[i,7:10]=o.rotation_euler; A[i,10:]=o.scale
        return A
    def frame(s,i,k=1.,path=None,spp=None,threads=0,save=True,motion=False):
        """motion=True: no blur, and the exact way every point goes to the frame before and after (needs use_pass_vector)"""
        x,j=s.at(i); s.open(x.scene,k,threads); sc=bpy.context.scene; bl=s.blur if x.blur is None else x.blur; sc.cycles.samples=spp or (max(s.spp,x.spp or 0) if s.steady else x.spp or s.spp); sc.render.use_motion_blur=bl>0; sc.render.motion_blur_shutter=max(bl,.01); t=j/s.fps; h=(1. if motion else .5)/s.fps; NOW.shot=x; NOW.k=k; NOW.T=i/s.fps; sc.cycles.seed=i
        K=[]
        NOW.main=False
        for u in (-h,h) if bl or motion else ():
            NOW.t=t+u; x.f(s.S,t+u); K.append(s._get())
        NOW.main=True; NOW.t=t; NOW.sprites=[]; NOW.late=[]; x.f(s.S,t); [q() for q in NOW.late]; M=s._get()
        if bl or motion:
            a,b=K
            for z in K: z[(z[:,3:7]*M[:,3:7]).sum(1)<0,3:7]*=-1          # q and -q are the same turn: without this the shutter sweeps a full circle for one frame
            d=np.abs(b-a).max(1)>1e-9
            for n,o in enumerate(s.obs):
                if not d[n] and n not in s.keys: continue
                if n not in s.keys: s.keys[n]=s._curves(o)
                for (c,fc) in s.keys[n]: fc.keyframe_points.foreach_set('co',(0 if motion else .5,a[n,c],1,M[n,c],2 if motion else 1.5,b[n,c])); fc.update()
        sc.frame_set(1)
        if motion: sc.render.use_motion_blur=False; sc.camera.data.dof.use_dof=False
        if path: sc.render.filepath=path
        t0=time.time(); bpy.ops.render.render(write_still=bool(path)); S=np.concatenate(NOW.sprites) if NOW.sprites else np.zeros((0,17)); path and np.save(path[:-4]+'.npy',S.astype(np.float32)); return time.time()-t0
    def _curves(s,o):
        o.animation_data_create(); ac=bpy.data.actions.new(o.name); o.animation_data.action=ac; q=o.rotation_mode=='QUATERNION'; ch=[('location',i,i) for i in range(3)]+([('rotation_quaternion',i,3+i) for i in range(4)] if q else [('rotation_euler',i,7+i) for i in range(3)])+[('scale',i,10+i) for i in range(3)]; r=[]
        for p,i,c in ch:
            fc=ac.fcurve_ensure_for_datablock(o,p,index=i); fc.keyframe_points.add(3); fc.keyframe_points.foreach_set('interpolation',[1]*3); r.append((c,fc))
        if hasattr(o,'cycles') and o.type!='CAMERA': o.cycles.motion_steps=3 if o.name.split('.')[0][-3:-1]=='_m' else 1
        return r
    def path(s,i): return os.path.join(s.out,'frames',f'{i:05d}.exr')
    def expo(s,i): x,j=s.at(i); e=s.exposure if x.exposure is None else x.exposure; return e(j/s.fps) if callable(e) else e
    def span(s,name):
        """first and last frame of a shot"""
        a=0
        for x in s.shots:
            if x.name==name: return a,a+x.n-1
            a+=x.n
        raise SystemExit(f'no shot {name}, there is '+' '.join(x.name for x in s.shots))
    def part(s,name): return os.path.join(s.out,'parts',f'{[x.name for x in s.shots].index(name):02d}_{name}.mkv')
    def draw(s,i,path,k=1.,spp=None,threads=0): return steady.draw(s,i,path,spp,threads,k) if s.steady else s.frame(i,k,path,spp,threads)
    def work(s,wid,threads,I=None):
        """take the next free block of frames until none is left"""
        L=os.path.join(s.out,'claim'); B=10; I=list(range(s.n)) if I is None else I
        for b in range(0,len(I),B):
            try: os.mkdir(os.path.join(L,str(b)))
            except FileExistsError: continue
            for i in I[b:b+B]:
                p=s.path(i)
                if os.path.exists(p): continue
                q=p[:-4]+'_part.exr'; dt=s.draw(i,q,threads=threads); [os.replace(q[:-4]+e,p[:-4]+e) for e in ('.npy','_v.exr') if os.path.exists(q[:-4]+e)]; os.replace(q,p); print('F',i,round(dt,2),flush=True)
    def frames(s,what):
        """frame numbers of a shot name, a range like 567-596 (last one included) or a slice like 3/14"""
        a,b=s.reach(what); return range(a,b+1)
    def reach(s,x):
        if '/' in x: j,n=map(int,x.split('/')); return s.n*(j-1)//n,s.n*j//n-1
        if x[0].isdigit() and '-' in x: a,b=map(int,x.split('-')); return max(0,a),min(s.n-1,b)
        return s.span(x)
    def around(s,a,b,R=4):
        """a..b and the neighbours the averaging needs, only out of the same shots"""
        i,j=s.at(a)[1],s.at(b); return max(a-i,a-R),min(b-j[1]+j[0].n-1,b+R)
    def tiles(s):
        """the files in parts/ that together are the whole short, in order, with their frame counts, or None"""
        d=os.path.join(s.out,'parts'); T={}
        for x in s.shots:
            if os.path.exists(s.part(x.name)): a,b=s.span(x.name); T[a]=(b,s.part(x.name))
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if len(f)==16 and f[0]=='f' and f[1:6].isdigit() and f[7:12].isdigit() and int(f[1:6]) not in T: T[int(f[1:6])]=(int(f[7:12]),os.path.join(d,f))
        i=0; o=[]
        while i<s.n:
            if i not in T: print('no part starts at frame',i) if T else None; return None
            o.append((T[i][1],T[i][0]-i+1)); i=T[i][0]+1
        return o
    def render(s,w=1,shots=None):
        import shutil; I=[i for x in shots for i in s.frames(x)] if shots else range(s.n); c=os.path.join(s.out,'claim'); shutil.rmtree(c,ignore_errors=True); os.makedirs(c); os.makedirs(os.path.join(s.out,'frames'),exist_ok=True); th=max(1,(os.cpu_count() or 4)//w); t0=time.time(); print('have',len([1 for i in I if os.path.exists(s.path(i))]),'of',len(I),flush=True)
        P=[subprocess.Popen([sys.executable,sys.argv[0],'worker',str(j),str(th),*(shots or ())],stdout=open(os.path.join(s.out,f'w{j}.log'),'a'),stderr=subprocess.STDOUT) for j in range(w)]; [p.wait() for p in P]
        miss=[i for i in I if not os.path.exists(s.path(i))]; print('RENDERED' if not miss else f'MISSING {len(miss)} frames, first {miss[0]}, look in w*.log',round(time.time()-t0),'s',flush=True); return not miss
    def make(s,what,keep=False):
        """draws shots, ranges or slices, each into its own file in parts/"""
        d=os.path.join(s.out,'parts'); os.makedirs(d,exist_ok=True)
        for x in what or [x.name for x in s.shots]:
            a,b=s.reach(x); f=s.part(x) if x in [q.name for q in s.shots] else os.path.join(d,f'f{a:05d}_{b:05d}.mkv'); p,q=s.around(a,b)
            if os.path.exists(f): print('has',f); continue
            if not s.render(1,[f'{p}-{q}']): raise SystemExit('stopped at '+x)
            post.video(s,f[:-4]+'_part.mkv',crf=10,a=a,b=b); n=post.count(f[:-4]+'_part.mkv')
            if n!=b-a+1: raise SystemExit(f'{f} has {n} frames, not {b-a+1}')
            os.replace(f[:-4]+'_part.mkv',f); print('MADE',f,n,'frames',round(os.path.getsize(f)/1e6),'MB',flush=True)
            if not keep: [os.remove(s.path(i)[:-4]+e) for i in range(p,q+1) for e in ('.exr','_v.exr','.npy') if os.path.exists(s.path(i)[:-4]+e)]
    def wav(s,f):
        from . import sound; m=sound.Mix(s.dur); s.sound(m); m.save(f); print(f)
    def main(s):
        a=sys.argv[1:] or ['info']; k=float(a[a.index('--k')+1]) if '--k' in a else None; spp=int(a[a.index('--spp')+1]) if '--spp' in a else None; os.makedirs(s.out,exist_ok=True)
        if a[0]=='info':
            t=0
            for x in s.shots: print(f'{t:6.2f} {x.dur:5.2f} {x.name}'); t+=x.n/s.fps
            print(f'{s.dur:6.2f} s, {s.n} frames, parts '+('all there' if s.tiles() else 'not all there'))
        elif a[0]=='still':
            for q in a[1].split(','): f=os.path.join(s.out,f'still_{float(q):05.2f}'); i=int(float(q)*s.fps); d=s.draw(i,f+'.exr',k or 1,spp); post.still(s,i,f+'.exr',f+'.jpg'); os.path.exists(f+'_v.exr') and os.remove(f+'_v.exr'); print(f+'.jpg',round(d,1),flush=True)
        elif a[0]=='sheet':
            from PIL import Image; n=int(a[1]) if len(a)>1 and a[1].isdigit() else 24; I=[int((j+.5)*s.n/n) for j in range(n)]; w=int(a[a.index('--part')+1].split('/')[0]) if '--part' in a else None
            if w is None:
                P=[subprocess.Popen([sys.executable,sys.argv[0],'sheet',str(n),'--k',str(k or .3),'--spp',str(spp or 6),'--part',f'{j}/3'],stderr=subprocess.DEVNULL) for j in range(3)]; [p.wait() for p in P]
                fs=[os.path.join(s.out,f'sh_{j:03d}.png') for j in range(n)]; im=[Image.open(f).convert('RGB') for f in fs if os.path.exists(f)]; W,H=im[0].size; c=min(8,n); o=Image.new('RGB',(W*c,H*math.ceil(n/c))); [o.paste(q,((j%c)*W,(j//c)*H)) for j,q in enumerate(im)]; o.save(os.path.join(s.out,'sheet.jpg'),quality=88); [os.remove(f) for f in fs if os.path.exists(f)]; print(os.path.join(s.out,'sheet.jpg'))
            else:
                m=math.ceil(n/3)
                for j in range(w*m,min(n,(w+1)*m)): f=os.path.join(s.out,f'sh_{j:03d}'); s.frame(I[j],k,f+'.exr',spp,2); post.still(s,I[j],f+'.exr',f+'.png',(360,640)); os.remove(f+'.exr'); os.remove(f+'.npy')
        elif a[0]=='look':
            import cv2
            for q in a[1].split(','): i=int(float(q)*s.fps); f=os.path.join(s.out,f'look_{float(q):05.2f}.jpg'); cv2.imwrite(f,post.frame(s,i)[...,::-1],[1,93]); print(f)
        elif a[0]=='finish':
            f=os.path.join(s.out,s.name); P=s.tiles(); post.concat(s,P,f+'_silent.mp4') if P else post.video(s,f+'_silent.mp4')
            if s.sound: s.wav(f+'.wav'); post.join(f+'_silent.mp4',f+'.wav',f+'.mp4')
            print(f+'.mp4')
        elif a[0]=='sound': s.wav(os.path.join(s.out,s.name)+'.wav')
        elif a[0]=='worker': s.work(int(a[1]),int(a[2]),[i for x in a[3:] for i in s.frames(x)] if a[3:] else None)
        elif a[0]=='make': s.make([x for x in a[1:] if x[0]!='-'],'--keep' in a)
        elif a[0]=='flicker': steady.check(s,float(a[1]),int(a[2]) if len(a)>2 else 8)
        elif a[0]=='jumps': steady.jumps(s,a[1:])
        elif a[0]=='render': s.render(int(a[1]) if len(a)>1 and a[1].isdigit() else 1,[x for x in a[1:] if not x.isdigit()])
# ---- small helpers for shots
cl=lambda x,a=0.,b=1.: a if x<a else b if x>b else x
def ease(x,a=0.,b=1.,lo=0.,hi=1.): u=cl((x-a)/(b-a)); u=u*u*u*(u*(6*u-15)+10); return lo+(hi-lo)*u
def lerp(a,b,u): return a+(b-a)*u
def show(o,on=True):
    for q in ([o] if hasattr(o,'hide_render') else [o.root]): 
        q.hide_render=not on
        for c in q.children_recursive: c.hide_render=not on
_W=np.random.default_rng(77).uniform(0,6.283,(64,6,6)); _Fq=np.array([.31,.73,1.37,2.6,4.7,8.3])
def wob(t,ch=0,seed=0,top=8.): f=_Fq; a=1/f**.85*(f<=top); return float((np.sin(2*np.pi*f*t+_W[seed%64,ch])*a).sum()/3.2)
def hand(t,amt=1.,seed=0):
    """a person holding the camera: (sideways, up, roll degrees, pan degrees, tilt degrees)"""
    return [wob(t,c,seed)*a*amt for c,a in ((0,.018),(1,.015),(2,.7),(3,.55),(4,.5))]
def shake(t,hits,f=17.,decay=7.):
    """hits: [(time, strength)], gives (x, y, roll) that die out after each"""
    o=np.zeros(3)
    for i,(h,a) in enumerate(hits):
        u=t-h
        if 0<=u<2: e=a*math.exp(-decay*u); o+=e*np.array([math.sin(f*6.28*u+i),math.sin(f*7.9*u+1.3+i),math.sin(f*5.1*u+2.1)*.6])
    return o
def cam(eye,at,fov=40,focus=None,fstop=None,roll=0,t=0.,held=0.,seed=0,hits=(),amp=1.):
    """look(), with a held camera and knocks. focus can be a point"""
    eye,at=V(eye),V(at); d=at-eye; L=d.length; d/=L; r=d.cross(V((0,0,1))).normalized(); u=r.cross(d)
    if held: h=hand(t,held,seed); eye=eye+r*h[0]+u*h[1]; at=at+r*(h[0]+L*math.radians(h[3]))+u*(h[1]+L*math.radians(h[4])); roll+=h[2]
    if hits: k=shake(t,hits); at=at+r*L*k[0]*.02*amp+u*L*k[1]*.02*amp; roll+=k[2]*1.2*amp
    if focus is not None and hasattr(focus,'__len__'): focus=max(.05,(V(focus)-eye).dot((at-eye).normalized()))
    core.look(eye,at,fov,focus,fstop,roll)
class Track:
    """a flight written by tools/export.py. x east, y north, z up in metres from home. Heading north = nose along +y"""
    def __init__(s,f,ch=()):
        import json; d=json.load(open(f if os.path.isabs(f) else os.path.join(ROOT,f))); s.d=d; s.dt=d['dt']; s.t0=d['t0']; p=np.array(d['p']).reshape(-1,3); q=np.array(d['q']).reshape(-1,4); s.n=len(p)
        q=q[:,[3,0,1,2]]
        for i in range(1,len(q)):
            if (q[i]*q[i-1]).sum()<0: q[i]*=-1
        s.p=p; s.q=q; s.v=np.gradient(p,s.dt,axis=0); s.ch={k:np.array(v,float) for k,v in d['ch'].items()}; s.marks=d.get('marks',[])
    def ix(s,t): u=cl((t-s.t0)/s.dt,0,s.n-1.001); i=int(u); return i,u-i
    def _a(s,A,t): i,f=s.ix(t); return A[i]*(1-f)+A[i+1]*f
    def pos(s,t): return V(s._a(s.p,t))
    def vel(s,t): return V(s._a(s.v,t))
    def quat(s,t): q=s._a(s.q,t); return Quaternion(q/np.linalg.norm(q))
    def get(s,k,t): return float(s._a(s.ch[k],t))
    def mark(s,txt,n=0): return [t for t,m in s.marks if txt in m][n]
    def angle(s,k,t,scale=1.):
        """turns of a rotor, added up from its logged revs per second, in radians"""
        c=s.ch.setdefault('_'+k,np.concatenate([[0],np.cumsum((s.ch[k][1:]+s.ch[k][:-1])/2*s.dt)])*2*np.pi); return float(s._a(c,t))*scale
