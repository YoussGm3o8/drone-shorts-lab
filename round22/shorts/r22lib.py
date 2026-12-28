"""Round 22 helpers on top of the round 21 kit: my own flight logs, cables that move with real blur, a road with trees."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from r21.film import *; from r21 import fx,places,old,mats; from r21.geo import Builder,mesh,obj,scatter; from r21.mats import mat; import json
def ned(p): p=np.asarray(p,float); return np.stack([p[...,1],p[...,0],-p[...,2]],-1)
_S=math.sqrt(.5)
def nq(q):
    """body to earth (north east down) into the kit's (nose +x left +y up, north = +y)"""
    w,x,y,z=np.moveaxis(np.asarray(q,float),-1,0); y=-y; z=-z; return np.stack([_S*(w-z),_S*(x-y),_S*(y+x),_S*(z+w)],-1)
def cont(q):
    q=q.copy(); d=np.sign((q[1:]*q[:-1]).sum(-1)); d[d==0]=1; q[1:]*=np.cumprod(d,0)[...,None]; return q
class Log(Track):
    def __init__(s,f):
        d=json.load(open(os.path.join(ROOT,'data',f+'.json'))); n=d['n']; s.d=d; s.dt=d['dt']; s.t0=0; s.n=n; s.p=ned(np.array(d['p']).reshape(n,3)); s.q=cont(nq(np.array(d['q']).reshape(n,4))); s.v=ned(np.array(d['v']).reshape(n,3)); r=np.array(d['rps'],float).reshape(n,4); s.rps=r; s.ch={k:np.array(v,float) for k,v in d['ch'].items()}; s.ch.update({f'm{i+1}':r[:,i] for i in range(4)}); s.ev=d['ev']; s.marks=[]
    def spins(s,t,cw): return [c*s.angle(f'm{i+1}',t) for i,c in enumerate(cw)]
    def r4(s,t): return s._a(s.rps,t)
class Cable:
    """a round cable through points you give, with real blur. at(points, speeds)"""
    def __init__(s,name,m,rad,n=22,seg=8):
        s.n=n; s.seg=seg; s.rad=rad; f=[(i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k) for i in range(n-1) for k in range(seg)]; me=mesh(name,np.zeros((n*seg,3)),f,m,smooth=1); me.attributes.new('velocity','FLOAT_VECTOR','POINT'); s.o=obj(name,me)
    def tube(s,P):
        P=np.asarray(P,float); D=np.gradient(P,axis=0); D/=np.linalg.norm(D,axis=1)[:,None]+1e-9; u=np.array([.31,.17,.93]); X=np.cross(D,u); X/=np.linalg.norm(X,axis=1)[:,None]+1e-9; Y=np.cross(D,X); a=np.arange(s.seg)/s.seg*2*np.pi; return (P[:,None]+s.rad*(np.cos(a)[None,:,None]*X[:,None]+np.sin(a)[None,:,None]*Y[:,None])).reshape(-1,3)
    def at(s,fn,t,h=1/60):
        """fn(t) -> n points"""
        if not NOW.main: return
        a,b,c=[s.tube(fn(t+k)) for k in (-h,0,h)]; me=s.o.data; me.vertices.foreach_set('co',b.astype(np.float32).ravel()); me.attributes['velocity'].data.foreach_set('vector',((c-a)/(2*h)).astype(np.float32).ravel()); me.update()
def bez(a,b,c,d,n): u=np.linspace(0,1,n)[:,None]; a,b,c,d=[np.asarray(x,float) for x in (a,b,c,d)]; return a*(1-u)**3+3*b*u*(1-u)**2+3*c*u*u*(1-u)+d*u**3
def avenue(sun=(35,24),clouds='fair',H=(9,12.5),x=10.,y=(-60,190),step=7.,**k):
    """a country road between two rows of trees"""
    from r21 import world; world.sky(sun,clouds=clouds,**k); w=3.2; world.plane('road',-w,w,-400,500,mats.ground('road','asphalt')); world.plane('soil',-1800,1800,-1800,1800,mats.ground('field','dirt',tint=(.72,.85,.42)),-.035)
    for s in (-1,1): world.plane('edge',s*(w-.25)-.05,s*(w-.25)+.05,-400,500,'paintline',.002)
    for q in range(-120,300,9): world.plane('dash',-.06,.06,q,q+3,'paintline',.002)
    g=world.grid; world.grass('gr',np.concatenate([g(s*(w+.4)-.6*(s<0)*0+(-7 if s<0 else 0),s*(w+.4)+(7 if s>0 else 0),-14,24,.42) for s in (-1,1)]),h=.13,n=420,dry=.15)
    r=np.random.default_rng(3); Y=np.arange(*y,step); P=np.concatenate([np.c_[s*(x+r.normal(0,.5,len(Y))),Y+r.normal(0,.9,len(Y)),np.zeros(len(Y))] for s in (-1,1)]); world.trees('row',P,H,kinds=5,seed=2,leaves=15000,leaf=.2)
    places.far(lo=130,hi=330,n=700,H=(7,12)); places.hills()
