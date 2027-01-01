"""This Drone's Home Is a Moving Boat.  One simulated flight, five openings oa..oe (90 frames each) and one shared body of 450 frames. versions.py joins them."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from icesea import *; from r21 import craft,fx,post; import icesea,rose,under
F=Film('boat',exposure=.95); F.gr.update(vig=.16,contrast=.18,black=.008,glow=.05,sat=1.10,teal=.0)
DATA=os.environ.get('BOAT_DATA','data'); CW=np.array([1,1,-1,-1])
class Flight:
    """t, place, turn, motors and boat out of the simulator's log. film axes: x north, y west, z up from the water"""
    def __init__(l,n):
        a=np.load(f'{DATA}/{n}.npz')['a'].astype(float); l.t=a[:,0]; l.p=np.c_[a[:,1],-a[:,2],-a[:,3]+DECK+.008]; q=a[:,4:8]*np.array([1,1,-1,-1]); s=np.sign((q[1:]*q[:-1]).sum(1)); s[s==0]=1; q[1:]*=np.cumprod(s)[:,None]; l.q=q; l.r=a[:,8:12]; l.a=np.concatenate([np.zeros((1,4)),np.cumsum((l.r[1:]+l.r[:-1])/2*.02*2*np.pi,0)]); l.b=a[:,12]; l.bv=a[:,13]; l.wet=a[:,14]
        from scipy.ndimage import gaussian_filter1d as gf; l.p=gf(l.p,2.,axis=0,mode='nearest')
    def _(l,A,T): u=min(max((T-l.t[0])/.02,0),len(l.t)-1.001); i=int(u); f=u-i; return A[i]*(1-f)+A[i+1]*f
    def pos(l,T): return l._(l.p,T)
    def boat(l,T): return float(l._(l.b,T))
    def apart(l,T): p=l.pos(T); return float(np.hypot(p[0]-l.boat(T),p[1]))
L=Flight('stock'); WET=234.13
# ---- the place
class Mist(fx.Dust):
    """puffs that live in the moving boat's frame, off = where the boat is"""
    def at(s,t,off): 
        if NOW.main and s.E: NOW.late.append(lambda:s.go2(t,off))
    def go2(s,t,off):
        if s.D is None: s.D=np.concatenate(s.E); s.D0=s.D.copy()
        s.D[:,1:4]=s.D0[:,1:4]+np.array(off); s.go(t)
BG=[('bg0',64,40,21,3,0.),('bg1',34,25,24,8,.10),('bg2',17,13,8.5,5,.0),('bg3',7,5.5,3.2,12,-.08)]
@F.scene('sea')
def sea(S):
    world.sky((62,11),1.5,clouds='high'); S.w=Sea(wave=.17,wind=50,near=(0,0),rad=15,fine=.10,size=7000,color=(.007,.040,.047),n=44); world.plane('deep',-9000,9000,-9000,9000,mats.flat('deep',(.010,.030,.038),.12),-1.0)
    S.A0=S.w.A.copy(); calm(S.w); S.b=rose.build(); S.b.rotation_mode='QUATERNION'; S.q=craft.quad(); craft.shell(S.q,number='JACK'); S.d=rose.door(); S.d.rotation_mode='QUATERNION'
    A=bpy.data.lights.new('fill','AREA'); A.size=2.5; A.energy=150; A.color=(1.,.90,.78); S.fill=bpy.data.objects.new('fill',A); bpy.context.collection.objects.link(S.fill); S.fill.visible_camera=False; S.fill.visible_glossy=False
    S.bg=[berg(*b[:4],seed=b[4],tilt=b[5]) for b in BG]; S.ins=[]; S.fk=floes('fl',2); S.fl=[]
    for o in (*S.bg,*S.fk): o.hide_render=True
    for k in range(4):
        for j in range(5): n=bpy.data.objects.new(f'berg{k}_{j}',S.bg[k].data); bpy.context.collection.objects.link(n); S.ins.append((k,n))
    for j in range(70): n=bpy.data.objects.new(f'floe{j}',S.fk[j%7].data); bpy.context.collection.objects.link(n); n.rotation_mode='QUATERNION'; S.fl.append(n)
    S.sp=fx.spray('spray',0.,3); S.ms=fx.Dust('mist',(.86,.90,.93),wind=(.3,.5,0),dens=.55); S.pw=fx.Dust('wash',(.86,.90,.93),wind=(.3,.5,0),dens=.13); S.bw=Mist('bow',(.86,.90,.93),wind=(-7.2,.4,0),dens=.45); S.bs=fx.spray('bowspray',0.,5); SPL(S); world.haze(3000)
def SPL(S):
    """the splash: a crown, then what the four propellers throw out"""
    p=L.pos(WET); c=(0,0,.05)
    S.sp.add(0,c,(0,0,1.5),.75,420,(.003,.013),(.45,.45,.04),.05).add(.12,c,(0,0,2.3),.40,140,(.003,.014),(.2,.2,.04),.08)
    for k,a in enumerate((-45,135,45,-135)):
        x,y=.25*math.cos(math.radians(a)),.25*math.sin(math.radians(a)); 
        for j in range(10): b=math.radians(a+j*36+k*13); S.sp.add(.02+.02*j,(x+.13*math.cos(b),y+.13*math.sin(b),.05),(2.6*math.cos(b),2.6*math.sin(b),1.3),.5,26,(.002,.009),(.05,.05,.03),.04)
    S.ms.add(.02,(0,0,.15),(0,0,1.2),12,.7,(.06,.40),(.4,1.0),(.5,.5,.1)); S.ms.add(.12,(0,0,.1),(0,0,.6),9,.9,(.06,.42),(.4,1.0),(.6,.6,.1))
    r=np.random.default_rng(4)
    for i in range(60): a=r.uniform(0,6.283); S.pw.add(i*.05,(.45*math.cos(a),.45*math.sin(a),.08),(1.3*math.cos(a),1.3*math.sin(a),.25),1,.25,(.05,.42),(.4,.9),(.1,.1,.03))
    for i in range(170):
        for sg in (1,-1): S.bw.add(i*.045,(0,sg*.9,.25),(-1.5,sg*1.5,1.1),1,.5,(.10,.75),(.5,1.3),(.4,.3,.1)); S.bs.add(i*.045,(0,sg*.85,.2),(-1.2,sg*1.7,2.0),.55,16,(.004,.016),(.4,.3,.1),.045)
UT=lambda t:236.15+t*1.15
@F.scene('under')
def und(S):
    S.q=craft.quad(); craft.shell(S.q,number='JACK'); under.build(S,lambda t:L.pos(UT(t))+np.array((0,0,.05))); world.haze(8.5,color=(.006,.085,.115),skip=('ray','gobo','bubblem'))
WT0=None
def calm(w):
    """a moment when the sea at the landing spot is level, so it touches the water where the log says"""
    global WT0; p=L.pos(WET)[:2]; c=np.arange(40,160,.05); H=np.array([[w.h(p[0],p[1],x+u) for u in (-1.2,-.6,-.2,0,.2,.6)] for x in c]); WT0=float(c[np.argmin(np.abs(H[:,3])*3+np.abs(H[:,2:5]).max(1)*2+np.clip(H[:,:3],0,9).max(1)+np.abs(H[:,5]))]); print('calm',WT0,[round(w.h(p[0],p[1],WT0+u),3) for u in (-1,-.5,0,.5,1)])
LAY=dict(
 od=[(0,-260,-175,1.,130),(1,-120,55,1.1,200),(1,150,40,1.,0),(2,-70,-20,.9,120),(2,-38,-34,.7,300),(3,-30,15,1.1,77)],
 oc=[(0,700,-150,1.3,20),(1,420,75,1.4,70),(0,1300,190,2.,130),(1,900,-60,1.6,10)],
)
#      # shot: list of icebergs (kind, x, y, size, turn), and the seed and spread of the floes
STD=[(0,150,60,1.,20),(1,95,-48,1.,70),(1,230,30,1.3,10),(0,-160,-90,1.1,130),(1,-120,55,1.1,200),(2,60,22,1.,40),(2,-55,-26,.9,120),(2,20,-70,1.1,300),(3,28,-13,1.,10),(3,-30,15,1.1,77),(3,45,34,.9,150)]
def air(far):
    """how clear the air is"""
    for m in bpy.data.materials:
        if m.get('hz') and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type=='MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked and (n.get('air') or abs(n.inputs[1].default_value+1/3000)<1e-7): n['air']=1; n.inputs[1].default_value=-1/far
WIDE={'away':(3.6,58.),'empty':(1.8,-13.,7.)}          # shots from high up: waves reach further
def put(S,name,t,T,ref,bob=1.,floe=(1,60,3.),clear=(),pre=None):
    """everything in its place for this moment. ref: which spot along the way is x=0 in this shot"""
    ft=F.start(name)+t; w=S.w; w.reach(*WIDE.get(name,(1.,0.))); air(3000); w.o.visible_shadow=name not in WIDE and name!='oc'; pre and pre(w); w.A=S.A0*(.62 if T>200 else 1.); bx=L.boat(T)-ref; v=float(L._(L.bv,T)); w.boat=(bx+2.55,v); p=L.pos(T); r=L._(L.r,T); wt=WT0+(T-WET) if T>200 and name!='oc' else ft+40.
    P=V((p[0]-ref,p[1],p[2])); q=Quaternion(L._(L.q,T)).normalized(); up=p[2]-1.24; on=1-float(sm(.02,.35,up)) if T<101 else 0.
    h=w.h(bx+2.55,0,wt)*.30*bob; pt=bob*(.9*math.sin(wt*1.9)+.5*math.sin(wt*3.1+1))*math.pi/180+(.020*v/7 if v>.5 else 0); ro=bob*(1.1*math.sin(wt*1.35+2))*math.pi/180; bq=Quaternion((0,1,0),-pt)@Quaternion((1,0,0),ro); O=V((bx+2.55,0,h)); S.b.location=O; S.b.rotation_quaternion=bq
    S.bow=O+V((4.0,0,0)); S.mat=O+bq@V(PAD); S.fill.location=O+V((-5.2,1.6,4.4)); S.fill.rotation_euler=(S.mat-S.fill.location).to_track_quat('-Z','Y').to_euler(); S.fill.hide_render=v>3 and name not in('od',)
    if on>0: g=O+bq@(P-V((bx+2.55,0,0))); P=P.lerp(g,on); q=Quaternion().slerp(bq,on)@q
    a=[CW[k]*60*math.pi*ft+k*1.7 for k in range(4)] if r.mean()>25 and T<WET+.05 else [CW[k]*(L._(L.a,T)[k]) for k in range(4)]; S.q.pose(P,q,a); S.P=P; S.Q=q; land=V((L.pos(WET)[0]-ref,L.pos(WET)[1],0))
    w.drone=(P.x,P.y,P.z,min(1.,r.mean()/70)) if T<WET else None; w.hit=(land.x,land.y,WET*0+wt-(T-WET)) if T>WET-.2 else None; w.at(wt)
    S.sp.at(-9) ; u=T-WET; S.offs=land
    for o,on_ in ((S.sp,abs(land.x)<60),): o.at(u if on_ else -9)
    if S.sp.b is not None: 
        for o in [x for x in bpy.data.objects if x.name.startswith('spray')]: o.location=land
    if abs(land.x)<60: 
        if u>0: S.ms.at(u)
        if -3<u<.1 and P.z<.8: S.pw.at(u+3)
    if v>5: S.bw.at(3.+t,S.bow); S.bs.at(3.+t,wind=(-7.2,.4,0))
    else: S.bs.at(-9)
    for o in [x for x in bpy.data.objects if x.name.startswith('bowspray')]: o.location=S.bow
    d=V((land.x+1.75,land.y+.10,0)); hh=[w.h(d.x+x,d.y+y,wt) for x,y in ((0,0),(.8,0),(0,.4))]; S.d.location=(d.x,d.y,hh[0]+.012); S.d.rotation_quaternion=Quaternion((0,0,1),.62)@Quaternion((0,1,0),-(hh[1]-hh[0])/.8*.7)@Quaternion((1,0,0),(hh[2]-hh[0])/.4*.5); S.d.hide_render=abs(land.x)>60
    E=LAY.get(name,STD); used={k:0 for k in range(4)}; by={k:[o for kk,o in S.ins if kk==k] for k in range(4)}
    for _,o in S.ins: o.hide_render=True
    for k,x,y,s,a_ in E: o=by[k][used[k]]; used[k]+=1; o.hide_render=False; o.location=(x,y,0); o.scale=(s,)*3; o.rotation_euler=(0,0,math.radians(a_))
    rr=np.random.default_rng(floe[0]); n=0
    for j,o in enumerate(S.fl):
        a_=rr.uniform(0,6.283); R=floe[2]+(75-floe[2])*rr.random()**.9; s=.35*(9.**rr.random()); y0=rr.random()*6.28; x,y=R*math.cos(a_),R*math.sin(a_); hid=j>=floe[1] or (abs(y)<2.6+s and x>-30) or math.hypot(x-land.x,y-land.y)<2.6+s or any(math.hypot(x-c[0],y-c[1])<c[2]+s for c in clear); o.hide_render=hid
        if hid: continue
        h0=w.h(x,y,wt); hx=w.h(x+.6*s,y,wt); hy=w.h(x,y+.6*s,wt); k=.8/(1+s*.6); o.location=(x,y,h0*k); o.scale=(s,s,.55+.45*s if s<1.4 else 1.1); o.rotation_quaternion=Quaternion((1,-(hy-h0)*-.6*k/max(.6*s,.4),-(hx-h0)*.6*k/max(.6*s,.4),0)).normalized()@Quaternion((0,0,1),y0)
    return ft
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'boat_shots.py')).read())
if __name__=='__main__': F.main()
