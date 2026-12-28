"""Helpers for round 24: my own flight logs (north, east, down) into the kit's world (x east, y north, z up), painted hexas, the cake."""
from r21.film import *; from r21 import fx,places,old; from r21.geo import Builder,empty; from r21.mats import mat
import json
A=np.array([[0,1,0],[1,0,0],[0,0,-1.]]); B_=np.diag([1.,-1,-1])
def ned(p): p=np.asarray(p,float); return np.stack([p[...,1],p[...,0],-p[...,2]],-1)
def q2m(q): w,x,y,z=np.moveaxis(np.asarray(q,float),-1,0); return np.stack([1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y),2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)],-1).reshape(np.shape(q)[:-1]+(3,3))
def nedq(q):
    """quaternions north east down, body forward right down -> kit"""
    M=A@q2m(q)@B_; o=np.array([list(Matrix(m).to_quaternion()) for m in M])
    s=np.sign((o[1:]*o[:-1]).sum(1)); s[s==0]=1; o[1:]*=np.cumprod(s)[:,None]; return o
class Path:
    """position and attitude over time, already in the kit's world"""
    def __init__(s,t,p,q,w=None,**ch):
        s.t=np.asarray(t,float); s.p=np.asarray(p,float); s.q=np.asarray(q,float); s.dt=s.t[1]-s.t[0]; s.v=np.gradient(s.p,s.t,axis=0); s.ch={k:np.asarray(v,float) for k,v in ch.items()}; s.w=None if w is None else np.asarray(w,float)
        if w is not None: s.a=np.concatenate([np.zeros((1,s.w.shape[1])),np.cumsum((s.w[1:]+s.w[:-1])/2*np.diff(s.t)[:,None],0)])
    def _i(s,A,t): u=cl(np.interp(t,s.t,np.arange(len(s.t))),0,len(s.t)-1.0001); i=int(u); f=u-i; return A[i]*(1-f)+A[i+1]*f
    def pos(s,t): return V(s._i(s.p,t))
    def vel(s,t): return V(s._i(s.v,t))
    def kmh(s,t): return float(np.linalg.norm(s._i(s.v,t)))*3.6
    def quat(s,t): q=s._i(s.q,t); return Quaternion(q/np.linalg.norm(q))
    def rot(s,t): return s._i(s.w,t)
    def turns(s,t): return s._i(s.a,t)
    def get(s,k,t): return float(s._i(s.ch[k],t))
    def lean(s,t): return math.degrees(math.acos(cl((s.quat(t)@V((0,0,1))).z,-1,1)))
def recolor(o,**m):
    """swap materials of a finished part: recolor(craft.root, carbon='paintA')"""
    for c in [o,*o.children_recursive]:
        if c.type=='MESH':
            for sl in c.data.materials.keys() if False else range(len(c.data.materials)):
                n=c.data.materials[sl].name.split('.')[0]
                if n in m: c.data.materials[sl]=mats.get(m[n])
def P_(n,c,**k): mats.REG[n]=lambda:mats.paint(n,c,**{**dict(rough=.32,coat=.5,wear=.12,dust=.12,scuff=.25,under=(.5,.5,.5),under_metal=0,size=.35,edge=.0008),**k})
P_('p_orange',(.88,.20,.012)); P_('p_blue',(.015,.20,.75)); P_('p_yellow',(.92,.52,.01)); P_('p_red',(.72,.02,.015)); P_('p_green',(.05,.50,.06)); P_('p_white',(.80,.80,.78)); P_('p_grey',(.10,.11,.12)); P_('p_teal',(.01,.42,.42)); P_('p_pink',(.85,.10,.28))
def sawcut(m,t0,t1,g=.5,load=()):
    """a circular saw: whine, teeth on metal while it's in the cut. load: (a,b) times it bites"""
    from r21 import sound as so; n=int((t1-t0)*so.SR); t=np.arange(n)/so.SR; L=np.zeros(n)
    for a,b in load: L=np.maximum(L,np.clip((t+t0-a)/.03,0,1)*np.clip((b-t-t0)/.06,0,1))
    f=1180*(1-.24*L)*np.clip((t+.12)/.3,.3,1); ph=6.283*np.cumsum(f)/so.SR; w=sum(np.sin(ph*k+k)/k**.8 for k in (1,2,3,5))*.16; no=so.band(so.noise(n,3),1500,11000); gr=so.band(so.noise(n,4),500,4200)*(1+.9*np.sign(np.sin(ph/7)))
    x=(w*(.55+.5*L)+no*(.05+.32*L)+gr*.50*L)*np.minimum(1,t/.05)*np.clip((t1-t0-t)/.18,0,1); m.add(np.tanh(x*1.6),t0,g)
