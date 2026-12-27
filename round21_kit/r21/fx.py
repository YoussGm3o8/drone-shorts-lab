"""Things that fly, puff, splash and leave marks. All are worked out straight from the time, so any frame can be drawn on its own."""
import bpy, math, numpy as np, os
from mathutils import Vector as V, Quaternion
from . import mats, geo
from .mats import T, new, mat, TEX
from .geo import mesh, obj, Builder
from .film import NOW
def qmat(q): w,x,y,z=q.T; return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
def axq(ax,an): ax=ax/(np.linalg.norm(ax,axis=1)[:,None]+1e-9); s=np.sin(an/2)[:,None]; return np.c_[np.cos(an/2),ax*s]
class Bits:
    """many loose pieces in one mesh with real motion blur. protos: list of (verts, faces, material number). which: proto of each piece, scale: size of each"""
    def __init__(s,name,protos,which,scale=None,materials=('black',),smooth=False,blur=True):
        s.n=len(which); s.blur=blur; L=[];F=[];M=[];I=[];o=0; sc=np.ones(s.n) if scale is None else np.asarray(scale,float); K=max(len(f) for p in protos for f in p[1])
        for i,w in enumerate(which):
            v,f,m=protos[w]; v=np.asarray(v,float)*(sc[i] if np.ndim(sc[i])==0 else sc[i][None]); L.append(v); I.append(np.full(len(v),i)); F+=[tuple(j+o for j in q) for q in f]; M+=list(m) if hasattr(m,'__len__') else [m]*len(f); o+=len(v)
        s.L=np.concatenate(L); s.I=np.concatenate(I); me=bpy.data.meshes.new(name); me.from_pydata(s.L.tolist(),[],F); me.polygons.foreach_set('material_index',M); [me.materials.append(mats.get(m)) for m in materials]
        if smooth: me.shade_smooth()
        else: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(30))
        r=np.random.default_rng(3).random(s.n)[s.I]; a=me.attributes.new('rnd','FLOAT','POINT'); a.data.foreach_set('value',r.astype(np.float32)); a=me.attributes.new('loc','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',s.L.astype(np.float32).ravel()); s.vel=me.attributes.new('velocity','FLOAT_VECTOR','POINT').name if blur else None; s.o=obj(name,me)
    def set(s,P,Q=None,U=None,W=None,on=None):
        """P places (n,3), Q turns (n,4) w first, U speeds m/s, W spins rad/s, on: which ones show"""
        if not NOW.main: return
        P=np.asarray(P,float); X=s.L if Q is None else np.einsum('nij,nj->ni',qmat(np.asarray(Q,float))[s.I],s.L)
        if on is not None: X=X*np.asarray(on,float)[s.I][:,None]; P=np.where(np.asarray(on)[:,None]>0,P,(0,0,-500.))
        me=s.o.data; me.vertices.foreach_set('co',(P[s.I]+X).astype(np.float32).ravel())
        if s.blur:
            u=np.zeros_like(X) if U is None else np.asarray(U,float)[s.I]
            if W is not None: u=u+np.cross(np.asarray(W,float)[s.I],X)
            me.attributes['velocity'].data.foreach_set('vector',u.astype(np.float32).ravel())
        me.update()
def fly(p0,v0,t,k=.6,g=9.81,wind=(0,0,0),floor=None,bounce=.3,slide=.5,rest=.0):
    """place and speed of thrown things after t seconds each (arrays), with drag k (1/s), landing and a few bounces"""
    p0,v0=np.asarray(p0,float),np.asarray(v0,float); t=np.maximum(np.broadcast_to(np.asarray(t,float),(len(p0),)),0); k=np.broadcast_to(np.asarray(k,float),t.shape); w=np.asarray(wind,float); a=np.array([0,0,-g]); vt=w+a/k[:,None]
    def f(p,v,t): e=np.exp(-k*t)[:,None]; return p+vt*t[:,None]+(v-vt)*((1-e)/k[:,None]),vt+(v-vt)*e
    if floor is None: return f(p0,v0,t)
    P,U=p0.copy(),v0.copy(); left=t.copy(); fl=np.broadcast_to(np.asarray(floor,float),t.shape)+rest; done=np.zeros(len(t),bool); oP,oU=P.copy(),U.copy()
    for b in range(4):
        # moment of touchdown, by halving
        lo=np.zeros(len(t)); hi=left.copy(); p,v=f(P,U,left); hit=(p[:,2]<fl)&~done
        for _ in range(26): m=(lo+hi)/2; q=f(P,U,m)[0][:,2]; ab=(q>=fl); lo=np.where(ab,m,lo); hi=np.where(ab,hi,m)
        n=~hit&~done; oP[n],oU[n]=p[n],v[n]; done|=n
        if done.all(): break
        q,u=f(P,U,hi); h=hit; P[h]=q[h]; P[h,2]=fl[h]; u=u*np.array([slide,slide,-bounce]); u[:,2]=np.where(u[:,2]<.35,0,u[:,2]); U[h]=u[h]; left=np.where(h,left-hi,left)
        st=h&(U[:,2]==0)
        if b==3: st=h
        if st.any():      # slides to a stop
            sp=np.linalg.norm(U[st,:2],axis=1)+1e-6; ts=np.minimum(left[st],sp/6.); d=(sp*ts-3*ts*ts)/sp; oP[st]=P[st]; oP[st,:2]+=U[st,:2]*d[:,None]; oU[st]=0; oU[st,:2]=U[st,:2]*np.maximum(0,1-6*ts/sp)[:,None]; done|=st
    return oP,oU
def chips(n=5,seed=0,flat=.35,k=7):
    """odd shaped lumps, about 1 m across, for debris"""
    import bmesh; r=np.random.default_rng(seed); out=[]
    for i in range(n):
        bm=bmesh.new(); [bm.verts.new(p) for p in r.uniform(-.5,.5,(k,3))*np.array([1,1,flat])]; bmesh.ops.convex_hull(bm,input=bm.verts); [bm.verts.remove(v) for v in [v for v in bm.verts if not v.link_faces]]; bm.verts.index_update(); out.append(([tuple(v.co) for v in bm.verts],[tuple(v.index for v in f.verts) for f in bm.faces],0)); bm.free()
    return out
def ball(sub=1):
    import bmesh; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=.5); bm.verts.index_update(); r=([tuple(v.co) for v in bm.verts],[tuple(v.index for v in f.verts) for f in bm.faces],0); bm.free(); return r
class Debris:
    """a burst of loose pieces. at: function or fixed point, one burst per event: add(t0, place, speed, spread, n, size)"""
    def __init__(s,name,material='concrete_bit',shapes=None,floor=0.,k=.35,bounce=.3,seed=1): s.name=name; s.m=material; s.sh=shapes or chips(seed=seed); s.floor=floor; s.k=k; s.bn=bounce; s.r=np.random.default_rng(seed); s.E=[]; s.b=None
    def add(s,t0,p,v,spread=3.,n=60,size=(.01,.05),box=(.1,.1,.1),dt=.03):
        r=s.r; z=size[0]*(size[1]/size[0])**(r.random(n)**1.7); s.E.append(dict(t0=t0+r.random(n)*dt,p=np.asarray(p,float)+r.uniform(-.5,.5,(n,3))*np.asarray(box),v=np.asarray(v,float)*(.35+.9*r.random((n,1)))+r.normal(0,spread,(n,3)),z=z,ax=r.normal(size=(n,3)),w=r.uniform(3,28,n)*np.minimum(2,.03/z)**.5)); return s
    def build(s): 
        E=s.E; s.t0,s.p,s.v,s.z,s.ax,s.w=[np.concatenate([e[k] for e in E]) for k in ('t0','p','v','z','ax','w')]; n=len(s.z); s.kk=s.k*np.clip(.03/s.z,.5,5); s.b=Bits(s.name,s.sh,s.r.integers(0,len(s.sh),n),s.z,(s.m,)); return s
    def at(s,t,wind=(0,0,0)):
        if s.b is None: s.build()
        if not NOW.main: return
        a=t-s.t0; P,U=fly(s.p,s.v,a,s.kk,wind=wind,floor=s.floor,rest=s.z*.18,bounce=s.bn); mv=np.linalg.norm(U,axis=1)>.05; L=np.where(mv,a,np.minimum(a,1.2)); s.b.set(P,axq(s.ax,s.w*L),U,s.ax/np.linalg.norm(s.ax,axis=1)[:,None]*(s.w*mv)[:,None],a>0)
class Dust:
    """smoke, dust, mist, snow spray. add() puffs, then at(t). Every puff swells, slows, drifts with the wind and thins out.
    The puffs are not in the 3D scene: at() writes down where they are and post.py paints them in with the depth of the picture, so they cost almost nothing"""
    def __init__(s,name='dust',color=(.42,.36,.28),wind=(.4,0,.0),dens=1.,glow=0.,seed=1): s.name=name; s.color=color; s.wind=wind; s.dens=dens; s.glow=glow; s.r=np.random.default_rng(seed); s.E=[]; s.D=None
    def add(s,t0,p,v=(0,0,.5),n=20,spread=1.,size=(.15,.9),life=(1.,3.),box=(.1,.1,.05),k=2.2,a=.5,dt=.1,rise=.15):
        r=s.r; P=np.asarray(p,float); P=P+r.uniform(-.5,.5,(n,3))*np.asarray(box); s.E.append(np.c_[t0+r.random(n)*dt,P,np.asarray(v,float)*(.3+.9*r.random((n,1)))+r.normal(0,spread,(n,3))*np.array([1,1,.6]),size[0]*r.uniform(.7,1.3,n),size[1]*r.uniform(.7,1.3,n),r.uniform(*life,n),np.full(n,k)*r.uniform(.7,1.4,n),np.full(n,a)*r.uniform(.6,1.2,n),r.random(n)*6.283,r.normal(0,.35,n),r.integers(0,8,n),np.full(n,rise)]); s.D=None; return s
    def at(s,t):
        if NOW.main and s.E: NOW.late.append(lambda:s.go(t))
    def go(s,t):
        if s.D is None: s.D=np.concatenate(s.E)
        D=s.D[(t>s.D[:,0])&(t<s.D[:,0]+s.D[:,9])]
        if not len(D): return
        a=t-D[:,0]; k=D[:,10][:,None]; e=np.exp(-k*a[:,None]); w=np.array(s.wind); P=D[:,1:4]+w*a[:,None]+(D[:,4:7]-w)*(1-e)/k; P[:,2]+=D[:,15]*a; r=D[:,7]+(D[:,8]-D[:,7])*(1-np.exp(-2.2*a)); P[:,2]=np.maximum(P[:,2],r*.18); al=np.clip(D[:,11]*np.minimum(1,a/.05)*(1-a/D[:,9])**1.4*s.dens,0,3)
        sc=bpy.context.scene; c=sc.camera; q=np.array(c.rotation_quaternion.to_matrix()); d=(P-np.array(c.location))@q; z=-d[:,2]; H=sc.render.resolution_y; W=sc.render.resolution_x; f=H/2/math.tan(c.data.angle/2); al*=np.clip((z-r*.3)/(r*.8),0,1); v=(z>.05)&(al>.004); z=np.maximum(z,.05); x=W/2+f*d[:,0]/z; y=H/2-f*d[:,1]/z; R=f*r/z; v&=(x>-R)&(x<W+R)&(y>-R)&(y<H+R)
        sd,E,amb=sunlight(); li=s.light(P,r,al,sd); cs=(d/np.linalg.norm(d,axis=1)[:,None])@(sd@q); ph=.62+1.3*np.clip(cs,0,1)**5; C=np.array(s.color)*(amb*.95+E/math.pi*(li*ph)[:,None]*1.15+s.glow); A=np.array(s.color)*(amb*.95+s.glow); S=np.broadcast_to(sd@q,(len(P),3)); NOW.sprites.append(np.c_[x,y,R,z,r,D[:,12]+D[:,13]*a,D[:,14],al,C,np.broadcast_to(A,C.shape),S][v])
    def light(s,P,r,al,d):
        """how much sun reaches each puff through the others"""
        d=d+np.array((0,0,.25)); d=d/np.linalg.norm(d); q=P[None]-P[:,None]; z=q@d; h=np.sqrt(np.maximum((q*q).sum(-1)-z*z,0))/(r*.7+1e-6); w=al*np.exp(-h*h)/(1+np.exp(-z/(r*.3+1e-6)*1.)); np.fill_diagonal(w,0); return np.exp(-.42*np.maximum(0,w.sum(1)-.2))
def sunlight():
    """direction to the sun, its light, and the average light of the sky"""
    S=bpy.data.objects.get('sun'); w=bpy.context.scene.world; amb=np.array(w.get('amb',(.4,.45,.55)))
    if not S: return np.array((0,0,1.)),np.zeros(3),amb
    return np.array(S.rotation_euler.to_matrix()@V((0,0,1))),np.array(S.data.color)*S.data.energy,amb
class Fall:
    """rain or snow around the camera. kind 'rain' or 'snow'"""
    def __init__(s,kind='rain',n=5000,box=(14,14,9),wind=(2,0),seed=1):
        s.kind=kind; r=np.random.default_rng(seed); s.p=r.random((n,3)); s.box=np.array(box,float); s.u=np.array([*wind,-8.5 if kind=='rain' else -1.3]); s.r=r; s.ph=r.random((n,2))*6.28; s.sp=r.uniform(.8,1.2,n)
        s.b=Bits(kind,[ball(1)],np.zeros(n,int),(r.uniform(.0016,.0034,n) if kind=='rain' else r.uniform(.005,.013,n)),('raindrop' if kind=='rain' else 'flake',),smooth=True)
    def at(s,t):
        if not NOW.main: return
        c=np.array(bpy.context.scene.camera.location); u=s.u*s.sp[:,None]; p=s.p*s.box+u*t
        if s.kind=='snow': p[:,:2]+=np.sin(s.ph+t*1.7)*.25
        p=(p-c+s.box/2)%s.box-s.box/2+c; s.b.set(p,None,u,None,p[:,2]>.0)
class Marks:
    """a rubber or scrape mark that grows with time. pts: (n,3) along the ground, times: when each was reached, dark 0..1 per point"""
    def __init__(s,name,pts,times,width=.12,dark=1.,z=.003,color=(.012,.012,.012)):
        P=np.asarray(pts,float); n=len(P); d=np.gradient(P,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]+1e-9; sd=np.c_[-d[:,1],d[:,0],np.zeros(n)]*width/2; v=np.concatenate([P+sd,P-sd]); v[:,2]+=z; f=[(i,i+1,n+i+1,n+i) for i in range(n-1)]
        m,t=new(name); tm=t('Attribute',{'attribute_name':'tm'}).outputs['Fac']; dk=t('Attribute',{'attribute_name':'dk'}).outputs['Fac']; e=t('Attribute',{'attribute_name':'e'}).outputs['Fac']; s.v=t('Value'); pos=t('NewGeometry').outputs['Position']; h=t.img('asphalt_h.png',t.scale(pos,1/3.),True).outputs[0]; g=t.img('scratch_c.png',t.scale(pos,(1.5,1.5,1.5)),True).outputs[0]
        a=t.m('MULTIPLY',t.m('MULTIPLY',dk,t.ramp(t.m('ABSOLUTE',e),1.0,.7)),t.m('MULTIPLY',t.ramp(h,.25,.6),t.m('SUBTRACT',1,t.m('MULTIPLY',g,.5)))); a=t.m('MULTIPLY',a,t.m('LESS_THAN',tm,s.v.outputs[0])); t.out(t('MixShader',i0=a,i1=t('BsdfTransparent'),i2=t.bsdf(Base_Color=color,Roughness=.7))); me=mesh(name,v,f,m)
        for nm,x in (('tm',np.r_[times,times]),('dk',np.r_[np.broadcast_to(dark,n),np.broadcast_to(dark,n)]),('e',np.r_[np.ones(n),-np.ones(n)])): q=me.attributes.new(nm,'FLOAT','POINT'); q.data.foreach_set('value',np.asarray(x,np.float32))
        s.o=obj(name,me); s.o.visible_shadow=False
    def at(s,t): s.v.outputs[0].default_value=t
@mat
def concrete_bit(): return mats.paint('concrete_bit',(.42,.40,.37),.9,wear=.2,dust=.2,scuff=.2,edge=0,size=.5)
@mat
def brick_bit(): return mats.paint('brick_bit',(.36,.11,.06),.9,wear=.3,dust=.3,scuff=.2,edge=0,size=.3)
@mat
def splinter(): return mats.paint('splinter',(.55,.38,.20),.8,wear=.2,dust=.1,scuff=.2,edge=0,size=.3)
@mat
def clod(): return mats.paint('clod',(.13,.085,.05),.95,wear=0,dust=0,scuff=0,edge=0,size=.3)
@mat
def spark(): return mats.tint('spark',(1,.36,.07),45)
@mat
def raindrop(): return mats.tint('raindrop',(.75,.82,.9),1.6)
@mat
def flake(): 
    m,t=new('flake'); t.out(t('MixShader',i0=.4,i1=t('BsdfDiffuse',Color=(.9,.9,.92)),i2=t('BsdfTranslucent',Color=(.9,.9,.95)))); return m
@mat
def drop(): 
    m,t=new('drop'); a=t('BsdfGlossy',Color=(.9,.95,1),Roughness=.08); b=t('BsdfTransparent',Color=(.85,.9,.92)); f=t('Fresnel',IOR=1.33); t.out(t('MixShader',i0=t.m('ADD',f.outputs[0],.22),i1=b,i2=a)); return m
def sparks(name='sparks',seed=1): return Debris(name,'spark',[ball(1)],k=1.2,bounce=.45,seed=seed)     # add(..., size=(.002,.005))
def spray(name='spray',floor=0.,seed=1): return Debris(name,'drop',[ball(1)],k=.7,floor=floor-.2,bounce=0,seed=seed)     # add(..., size=(.006,.03)), and white Dust for the mist
