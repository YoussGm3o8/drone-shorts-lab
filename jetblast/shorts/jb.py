"""SURVIVAL CHANCE behind a jumbo jet. Openings A to D are shots oa..od (E is put together from A and B), then the shared body. versions.py joins them."""
import sys,os,json; _h=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[_h,os.path.expanduser("~/k21")]
from r21.film import *; from r21 import fx,mats,world,geo,places,post,core; from r21.geo import Builder,mesh,obj,empty,scatter; from r21.mats import mat,T as Tr,new
import craftj as C,bk
F=Film('jb',exposure=-.30)
F.gr.update(vig=.16,contrast=.26,black=.012,glow=.05,sat=1.10,teal=.0)
DATA=os.environ.get('JB_DATA',os.path.join(_h,'..','flights','data')); R90=Quaternion((0,0,1),math.pi/2); _S=math.sqrt(.5); FX=20.; HZ=1230
# ---- real flights. the jet is at -x, the sea at +x, metres from where the drone started. t counts from the moment the jet spools up
class Trk:
    def __init__(s,name):
        from scipy.ndimage import gaussian_filter1d as gf
        a=np.fromfile(f'{DATA}/trk/{name}.f32',np.float32).reshape(-1,25).astype(float); k=a[:,1]>-.5; a=a[k]; s.t0=a[0,1]; s.dt=.02; s.n=len(a); s.p=gf(np.stack([-a[:,2],a[:,3],-a[:,4]],-1),1.6,axis=0,mode='nearest')
        w,x,y,z=a[:,5:9].T; y=-y; z=-z; q=np.stack([_S*(w-z),_S*(x-y),_S*(y+x),_S*(z+w)],-1); q=np.array([tuple(R90@Quaternion(i)) for i in q]); g=np.sign((q[1:]*q[:-1]).sum(-1)); g[g==0]=1; q[1:]*=np.cumprod(g)[:,None]; q=gf(q,1.5,axis=0,mode='nearest'); s.q=q/np.linalg.norm(q,axis=1)[:,None]; s.w=a[:,17:21]; s.a=np.vstack([np.zeros(4),np.cumsum((s.w[1:]+s.w[:-1])/2*s.dt,0)]); s.U=gf(a[:,13],3.); s.end=s.t0+(s.n-1)*s.dt; s.G={}
    def _(s,A,t): x=min(max((t-s.t0)/s.dt,0),s.n-1.001); i=int(x); f=x-i; return A[i]*(1-f)+A[i+1]*f
    def pos(s,t): return V(s._(s.p,t))
    def vel(s,t): return (s.pos(t+.02)-s.pos(t-.02))/.04
    def quat(s,t): q=s._(s.q,t); return Quaternion(q/np.linalg.norm(q))
    def soft(s,t,sg):
        from scipy.ndimage import gaussian_filter1d as gf
        if sg not in s.G: s.G[sg]=gf(s.p,sg/s.dt,axis=0,mode='nearest')
        return V(s._(s.G[sg],t))
    def lean(s,t): return math.degrees((s.quat(t)@V((0,0,1))).angle(V((0,0,1))))
T_={}
def trk(n):
    if n not in T_: T_[n]=Trk(n)
    return T_[n]
def sm(a,b,x): x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
QUAD=[(.08,.08,1),(-.08,-.08,1),(.08,-.08,-1),(-.08,.08,-1)]; ORANGE=(.66,.060,.003,1.)
# ---- the place: the end of a runway, 20 m of grass, a wire fence, the beach
def yel(): 
    m,t=new('yline'); pos=t('NewGeometry').outputs['Position']; h=t.img('asphalt_h.png',t.scale(pos,1/3.),True).outputs[0]; w=t.img('scratch_c.png',t.scale(pos,1/2.3),True).outputs[0]; k=t.ramp(t.m('ADD',t.m('MULTIPLY',h,.9),t.m('MULTIPLY',w,.8)),.95,.72); p=t.bsdf(Base_Color=t.mix((.60,.36,.02,1),(.33,.22,.04,1),t.m('MULTIPLY',w,.8)),Roughness=.7); t.out(t('MixShader',i0=k,i1=t('BsdfTransparent'),i2=p)); return m
mats.REG['yline']=yel
@mat
def wire(): return mats.flat('wire',(.42,.43,.45),.42,.85)
@mat
def leafdry(): return world.leafm('leafdry',(.20,.16,.05),(.34,.20,.06),.5,.35)
@mat
def paper(): return mats.flat('paper',(.80,.79,.75),.8)
@mat
def grit(): return mats.flat('grit',(.60,.47,.31),.9)
@mat
def pipe(): return mats.paint('pipe',(.21,.13,.085),.30,1,wear=.5,dust=.0,scuff=.5,under=(.10,.12,.20),under_metal=1,edge=0,size=.5)
@mat
def hot(): return mats.tint('hot',(1,.30,.07),1.4)
def soft(n,c1,c2):
    m,t=new(n); r=t('ObjectInfo').outputs['Random']; a=t.mix(t.mix((*c1,1),(*c2,1),t('NewGeometry').outputs['Random Per Island']),(*[x*.55 for x in c1],1),t.m('MULTIPLY',r,.7)); t.out(t('MixShader',i0=.25,i1=t('BsdfDiffuse',Color=a),i2=t('BsdfTranslucent',Color=a))); return m
@mat
def straw(): return mats.paint('straw',(.55,.40,.17),.85,wear=.2,dust=.1,scuff=.2,under=(.4,.3,.15),under_metal=0,edge=0,size=.25)
@mat
def gg(): return soft('gg',(.060,.105,.018),(.13,.17,.036))
@mat
def gd(): return soft('gd',(.20,.19,.060),(.15,.17,.045))
def quad(B,m,P,z): B.add(m,[(x,y,z) for x,y in P],[(0,1,2,3)])
def hillm():
    m,t=new('hillm'); p=t('NewGeometry').outputs['Position']; a=t('TexNoise',Vector=p,Scale=.045,Detail=6).outputs[0]; b=t('TexNoise',Vector=p,Scale=.006,Detail=3).outputs[0]; c=t.mix(t.mix((.018,.040,.012,1),(.060,.095,.026,1),t.ramp(a,.38,.62)),(.11,.115,.045,1),t.m('MULTIPLY',t.ramp(b,.5,.66),.55)); t.out(t.bsdf(Base_Color=c,Roughness=1.)); return m
JY=-11.6
def ground(S):
    world.sky((36,43),.9,clouds='high',tone=(.94,1.,1.08)); m,S.w=C.beachm(); mats.REG['beach']=lambda:m; world.plane('sand',-3000,3000,-3000,3000,'beach',-.03)
    g=mats.ground('asph','asphalt',tint=(1.25,1.22,1.16)); world.plane('pad',-420,2.5,JY-30,JY+34,g,0); world.plane('soil',-900,20.6,-400,400,mats.ground('soil','dirt',tint=(.62,.66,.40)),-.012)
    B=Builder()
    for i in range(4): x0=-4-i*15; [quad(B,'yline',[(x0,JY),(x0-1.1,JY),(x0-1.1-22,JY+s*22),(x0-22,JY+s*22)][::s],.004) for s in (1,-1)]
    for s in range(-9,10): 
        if s: quad(B,'paintline',[(-70,JY+s*2.3-.75),(-98,JY+s*2.3-.75),(-98,JY+s*2.3+.75),(-70,JY+s*2.3+.75)],.004)
    for k in range(12): quad(B,'paintline',[(-125-k*50,JY-.45),(-155-k*50,JY-.45),(-155-k*50,JY+.45),(-125-k*50,JY+.45)],.004)
    for s in (1,-1): quad(B,'paintline',[(-66,JY+s*22.2-.45),(-420,JY+s*22.2-.45),(-420,JY+s*22.2+.45),(-66,JY+s*22.2+.45)],.004)
    B.build('lines'); r=np.random.default_rng(8)
    # grass pressed flat by the blast
    P=[]
    for k in range(4):
        v,f,mt=world.blades(430,.6,.15,50+k,.35,w=.0032); v[:,:2]-=.3; v[:,0]+=v[:,2]*1.5+v[:,2]**2*4; v[:,2]*=.62; me=mesh(f'gs{k}',v,f,'gg'); me.materials.append(mats.get('gd')); me.polygons.foreach_set('material_index',mt.astype(np.int32)); P.append(obj(f'gs{k}',me))
    n=9800; x=r.uniform(2.6,20.4,n); y=r.uniform(-34,34,n); k=r.random(n)<.93; a=np.c_[x,y][k]; n=2600; b=np.c_[r.uniform(20.6,30,n),r.uniform(-30,30,n)]; b=b[r.random(n)<np.exp(-(b[:,0]-20.6)/2.4)]; n=5200; c=np.c_[r.uniform(-130,3,n),r.choice([-1,1],n)*r.uniform(34.5,62,n)+JY+2]; p=np.r_[a,b,c]; scatter('grass',P,np.c_[p,np.zeros(len(p))],yaw=r.normal(0,.22,len(p)),scale=r.uniform(.7,1.5,len(p)))
    world.trees('treesN',np.c_[r.uniform(-900,-60,420),r.choice([-1,1],420)*r.uniform(95,260,420)+JY,np.zeros(420)],(6,13),seed=4); hm=hillm(); world.hill('h1',900,42,hm,3); world.hill('h2',2100,120,hm,4)
    # palms on the beach, leaning with the blast
    S.palm=[]; PP=[C.palm(f'pw{i}',6.3+i*.8,i,.85) for i in range(3)]
    for i,(x,y) in enumerate(((31,-13.5),(34.5,-8.6),(30.5,9.3),(36,14.5),(33,21),(35,-21),(32,-29),(37,30),(34,40),(33,-40))): o=bpy.data.objects.new(f'pl{i}',PP[i%3].data); bpy.context.collection.objects.link(o); k=(.85,1.1,1.)[i%3]; o.scale=(k,k,k); o.location=(x,y,-.1); S.palm.append(o)
    for o in PP: o.location=(0,0,-400)
class Fence:
    """chain link, real wires. bump() pushes it out where something hit"""
    def __init__(s,y0=-34.,y1=34.,H=3.,p=.078,r=.0019):
        B=Builder(); 
        for y in np.arange(y0,y1+.1,3.4): B.cyl('wire',.030,H+.12,(FX+.045,y,H/2+.03),seg=14); B.lathe('wire',[(.034,0),(.034,.03),(.018,.055),(0,.062)],(FX+.045,y,H+.09),seg=14)
        for z in (.10,H): B.cyl('wire',.021,y1-y0,(FX+.045,(y0+y1)/2,z),'y',12)
        s.posts=B.build('posts'); L=[];Fc=[]; K=30; o=0; z=np.linspace(.03,H,K+1); ang=np.array([.6,2.17,3.74,5.31]); off=0
        for d in (1,-1):
            b=np.arange(y0-H*(d>0),y1+H*(d<0),p*1.0); 
            yy=b[:,None]+d*(z-.03)[None]; ph=np.arange(K+1)
            P=np.stack([np.full(yy.shape,FX+.0022*d),yy,np.broadcast_to(z,yy.shape)],-1); ring=np.stack([np.cos(ang)*r,np.sin(ang)*r*d*-.7,np.sin(ang)*r*.7],-1); v=(P[:,:,None,:]+ring[None,None]).reshape(-1,3); n=len(b); i=np.arange(n*(K+1)).reshape(n,K+1)[:,:-1].ravel()
            for q in range(4): w=(q+1)%4; Fc.append(off+np.stack([i*4+q,i*4+w,(i+1)*4+w,(i+1)*4+q],-1))
            L.append(v); off+=len(v)
        v=np.concatenate(L); f=np.concatenate(Fc); ok=((v[f][:,:,1]>y0)&(v[f][:,:,1]<y1)).all(1); s.v=v; s.o=obj('mesh',mesh('mesh',v,f[ok],'wire',smooth=1)); s.last=0
    def bump(s,H=()):
        """H: (y,z,depth,width)"""
        if not NOW.main or (not H and not s.last): return
        v=s.v.copy(); d=np.zeros(len(v))
        for y,z,a,w in H: d+=a*np.exp(-np.sqrt(((v[:,1]-y)**2+(v[:,2]-z)**2)+.03**2)/w)
        v[:,0]+=d*np.clip(v[:,2]/.3,0,1)*np.clip((3.-v[:,2])/.3,0,1); s.o.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); s.o.data.update(); s.last=len(H)
class Wrap:
    """loose things the wind carries past the camera, for ever"""
    def __init__(s,name,n,box,size,mt,shapes,slow=1.,seed=1,low=0.,spin=0.): r=np.random.default_rng(seed); s.p=r.random((n,3)); s.box=np.array(box,float); s.sp=r.uniform(.65,1.1,n)*slow; s.v=r.normal(0,1,(n,2))*.05; s.ax=r.normal(size=(n,3)); s.w=r.uniform(.4,1.,n)*spin; s.z=low; s.near=.5+13*size[1]; s.ph=r.random(n)*6.28; z=size[0]*(size[1]/size[0])**(r.random(n)**2.2); s.b=fx.Bits(name,shapes,r.integers(0,len(shapes),n),z,(mt,),smooth=True)
    def at(s,t,U,ahead=1.5,on=None):
        if not NOW.main: return
        c=np.array(bpy.context.scene.camera.location); q=np.array(bpy.context.scene.camera.rotation_quaternion@V((0,0,-1))); c=c+q*s.box[0]*.5*0+np.array([q[0]*ahead,q[1]*ahead,0]); u=np.c_[U*s.sp,U*s.v[:,0],U*s.v[:,1]*.5]; p=s.p*s.box+u*t; p[:,2]+=.10*np.sin(s.ph+t*5); z0=p[:,2]%s.box[2]; p=(p-c+s.box/2)%s.box-s.box/2+c; p[:,2]=z0**1.0*(.3+.7*z0/s.box[2])+.01
        e=np.array(bpy.context.scene.camera.location); far=np.linalg.norm(p-e,axis=1)>s.near; s.b.set(p,fx.axq(s.ax,s.w*t) if s.w.any() else None,u,s.ax/np.linalg.norm(s.ax,axis=1)[:,None]*s.w[:,None],far if on is None else far&(s.p[:,0]<on))
def leafshape():
    o=[]
    for k in range(3): w=.28+.08*k; v=[(-.5,0,0),(-.2,w*.8,.05),(.15,w,.08),(.5,0,.02),(.15,-w,.10),(-.2,-w*.8,.06),(0,0,-.02)]; o.append((v,[(6,0,1),(6,1,2),(6,2,3),(6,3,4),(6,4,5),(6,5,0)],0))
    return o
@F.scene('run')
def run(S):
    ground(S); S.f=Fence(); S.jet=C.Jet('jet')
    B=Builder()
    for y,xx,zz in ((11.6,9.2,-3.3),(21.2,.2,-2.1)):
        for sg in (1,-1): B.lathe('hot',[(.34,0),(.80,0)],(xx-4.28,y*sg,zz),'x',28)
    S.hots=B.build('hots',parent=S.jet.root); B=Builder(); R=[(.800,-300.5),(.795,-300.2),(.770,-300.19),(.770,-300.0),(.760,-299.6),(.752,-299.59),(.752,-299.3),(.735,-298.9),(.730,-298.89),(.712,-298.35),(.735,-298.35),(.83,-300.5)]; B.lathe('pipe',[(r,x+1.9) for r,x in R],(0,0,3.2),'x',96)
    for k in range(18): a=k*math.tau/18; B.cyl('pipe',.012,.62,(-297.72,.752*math.cos(a),3.2+.752*math.sin(a)),'x',10)
    S.pipe=B.build('pipe'); L=bpy.data.lights.new('fire','POINT'); L.energy=260; L.color=(1,.36,.08); L.shadow_soft_size=.25; S.fire=bpy.data.objects.new('fire',L); bpy.context.collection.objects.link(S.fire); S.fire.location=(-298.35,0,3.2); S.P=C.Parts(); S.q=C.Drone(S.P,'q',QUAD,ORANGE)
    S.gr=Wrap('grits',7000,(9,7,2.8),(.0018,.0085),'grit',[fx.ball(1)],1.,2); S.lv=Wrap('leaves',60,(13,9,3.0),(.04,.11),'leafdry',leafshape(),.55,3,spin=26.); S.pa=Wrap('papers',5,(22,12,3.0),(.16,.24),'paper',leafshape()[:1],.5,7,spin=14.)
    S.du={}; W=[x for x in map(json.loads,open(f'{DATA}/counted_a.jsonl')) if x['dist']==150 and x['why']=='fence']; S.W=[(x['side'],x['fence_h']) for x in W]; r=np.random.default_rng(5); S.pin=[]; f=Quaternion((0,1,0),math.radians(88))
    for i,(y,z) in enumerate(S.W): d=C.Drone(S.P,f'p{i}',QUAD,ORANGE); d.pose((FX-.055-.03*(i%3)*.5,y,z),Quaternion((1,0,0),r.uniform(0,6.28))@Quaternion((0,1,0),r.normal(0,.10))@Quaternion((0,0,1),r.normal(0,.08))@f,r.uniform(0,6,4)); S.pin.append(d)
    S.b=bk.Bear(2.1); B=Builder(); B.lathe('straw',[(0,.088),(.040,.086),(.060,.070),(.066,.040),(.069,.004),(.10,-.002),(.135,-.006),(.168,-.001),(.170,.002),(.135,.000),(.10,.004),(.075,.008)],seg=72); B.lathe('hsred',[(.0705,.006),(.0695,.022),(.0675,.036),(.0655,.037),(.066,.006)],seg=72); S.hat=B.build('hat',smooth=50); S.hat.rotation_mode='QUATERNION'; world.haze(5200,60,.55,skip=('hot',))
# ---- helpers
JET=[0.]
def jet(S,d,t=0.):
    """d: metres from the drone's start to the inner engines"""
    b=.006*math.sin(41*t)+.005*math.sin(67*t+1); S.jet.pose((-d+4.8,JY,6.50+b),180,0,.05*math.sin(23*t)); JET[0]=d
def palms(S,t,k=1.):
    for i,o in enumerate(S.palm): o.rotation_mode='XYZ'; w=wob(t,i%6,i); o.rotation_euler=(.05*wob(t,(i+2)%6,i+9),(.20+.07*w)*k,.06*w+(.25 if i%2 else -.2))
SCREEN=os.path.join(F.out,'cam')
def note(S,t,p=None):
    """where the engines and the drone are on the screen, for the hot air in the finished picture"""
    if not NOW.main: return
    def q():
        c=bpy.context.scene.camera; M=np.array(c.rotation_quaternion.to_matrix()); e=np.array(c.location); f=960/math.tan(c.data.angle/2); J=np.array(S.jet.root.location)
        def pr(P): d=(np.array(P)-e)@M; z=-d[2]; return None if z<.3 else (540+f*d[0]/z,960-f*d[1]/z,f/z)
        o=dict(hot=[],drone=pr(p) if p is not None else None,t=t)
        for y,x,z in ((11.6,-4.8,-3.3),(-11.6,-4.8,-3.3),(21.2,4.2,-2.1),(-21.2,4.2,-2.1)):
            for k in (2,9,18,30,45): r=pr((J[0]+x+9.2*0+k,J[1]+y,J[2]+z+.01*k)); o['hot'].append([*r,1.+.09*k,math.exp(-k/28)] if r and J[0]+x+k<e[0]-3 else None)
        os.makedirs(SCREEN,exist_ok=True); json.dump(o,default=float,fp=open(f'{SCREEN}/{round(NOW.T*30):05d}.json','w'))
    NOW.late.append(q)
def dust(S,name,t,U=14.,a=.10,x=(-9,2),y=(-5,5),col=(.50,.41,.30),seed=3):
    """sand haze sliding over the ground. only behind the bear: round a fast drone its edges show"""
    if name!='doc': return
    if name not in S.du:
        d=fx.Dust(name,col,(U,0,.25),seed=seed); r=np.random.default_rng(seed)
        for i in range(60): d.add(-1.6+i*.085,(r.uniform(*x),r.uniform(*y),.06),(U,0,.3),3,.5,(.25,1.3),(.5,1.1),(1.,2.,.05),a=a)
        S.du[name]=d
    S.du[name].at(t)
def wind(S,t,U,dens=1.,leaves=True): S.gr.at(t,U,1.6,dens); S.lv.at(t,U,3.,1. if leaves else 0.); S.pa.at(t,U,5.,1. if leaves else 0.)
def fly(S,name,tt): k=trk(name); S.q.pose(k.pos(tt),k.quat(tt),k._(k.a,tt)); S.q.show(True); return k
def base(S,t,pins=False,bear=False,hat=False):
    [d.show(pins) for d in S.pin] if S.__dict__.get('ps')!=pins else 0; S.ps=pins; S.hots.hide_render=False; S.pipe.hide_render=True; S.fire.hide_render=True; show(S.b.root,bear); S.hat.hide_render=not hat; S.w.outputs[0].default_value=t+3; palms(S,t)
def rear(S,k,tt,t,dx=1.42,dz=-.16,yaw=-2.2,fov=50,sg=.30,side=.10,hits=(),held=.7,kz=.6,pitch=6.6):
    """low behind the drone, the jet ahead. the same picture every round"""
    c=k.soft(tt,sg); q=k.soft(tt,.13); eye=V((lerp(c.x,q.x,.75)+dx,q.y*.97+side,max(.24,1.62*(1-kz)+c.z*kz+dz))); v=k.soft(tt,.09)-eye; A=math.atan2(v.y,-v.x)-math.radians(yaw); E=math.atan2(v.z,math.hypot(v.x,v.y))-math.radians(pitch+2.6); L=math.radians(5.); M=math.radians(3.4 if E>0 else 6.3)
    yaw=math.radians(yaw)+A-L*math.tanh(A/L); pitch=math.radians(pitch)+E-M*math.tanh(E/M); d=V((-math.cos(yaw)*math.cos(pitch),math.sin(yaw)*math.cos(pitch),math.sin(pitch))); cam(eye,eye+d*10,fov,focus=max(.5,(eye-k.pos(tt)).length),fstop=9,t=t,held=held,hits=hits,amp=.6); return eye
# distance -> share that lived, from the counted flights
DS=[25,50,75,100,125,150,175,200,225,250,300]; PS=[0,1,1,2,3,5,51,89,99,100,100]
def pct(d): return float(np.interp(d,DS,PS))
exec(open(os.path.join(_h,'shots.py')).read())
from hud import Hud
F.ov=Hud(F,CAP,SCREEN)
if __name__=='__main__': F.main()
