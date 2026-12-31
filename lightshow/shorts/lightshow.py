"""One Drone Dies in a Light Show.  45 drones over a harbour pier at night, flown three times with less and less room.
Openings A to E are shots oa..oe, all 80 frames, then the shared body. versions.py joins one opening with the body."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from r21.film import *; from r21 import fx,mats,world,geo,places; from r21.geo import Builder,mesh,obj,empty; from r21.mats import mat,T as Tr,new; from r21.craft import prop; import json
F=Film('lightshow',exposure=.9)
F.gr.update(vig=.18,contrast=.22,black=.012,glow=.085,sat=1.08,teal=.004)
ND=45; CW=np.array([1,1,-1,-1]); DATA=os.environ['LS_DATA']; _S=math.sqrt(.5)
def ned(p): return np.stack([p[...,1],p[...,0],-p[...,2]],-1)
def nq(q): w,x,y,z=np.moveaxis(q,-1,0); y=-y; z=-z; return np.stack([_S*(w-z),_S*(x-y),_S*(y+x),_S*(z+w)],-1)
class Fleet:
    """one logged flight of all 45"""
    def __init__(l,n):
        d=json.load(open(f'{DATA}/domino_{n}.json')); N=l.n=d['n']; l.dt=d['dt']; l.p=ned(np.array(d['p'],float).reshape(N,ND,3)); q=nq(np.array(d['q'],float).reshape(N,ND,4)); s=np.sign((q[1:]*q[:-1]).sum(-1)); s[s==0]=1; q[1:]*=np.cumprod(s,0)[...,None]; l.q=q; l.fix()
        l.r=np.array(d['rps'],float).reshape(N,ND,4); l.a=np.concatenate([np.zeros((1,ND,4)),np.cumsum((l.r[1:]+l.r[:-1])/2*l.dt*2*np.pi,0)])*CW; l.dead=np.frombuffer(d['dead'].encode(),np.uint8).reshape(N,ND,4)-48; l.h=[(q[0],int(q[1]),int(q[2]),q[3],V((q[5],q[4],-q[6]))) for q in sorted(d['hits'])]
        first=lambda A:l.dt*np.argmax(A) if A.any() else 99.
        l.td=np.array([first(l.p[:,i,2]<.25) for i in range(ND)]); l.bk=np.array([[first(l.dead[:,i,k]>0) for k in range(4)] for i in range(ND)]); l.bk[0]=[min([99.]+[q[0] for q in l.h if 0 in q[1:3]])]*4
        l.hurt=np.array([min([99.]+[q[0] for q in l.h if i in q[1:3]]) for i in range(ND)]); l.hurt[0]=1.5
        # touched but still flying and never on the ground: stays in the show
        l.lost=np.where(l.td<90,l.hurt,99.); l.lost[0]=1.5; l.lost=np.where((l.td<90)&(l.lost>l.td),l.td,l.lost)
    def fix(l):
        """the log's rows are up to 10 ms off the 20 ms grid (the same for all drones), which shows as jerks in slow motion. find each row's true time from all the moving drones, put the rows back on the grid, then one light smoothing"""
        from scipy.ndimage import gaussian_filter1d as gf
        N=l.n; i=np.arange(N); d=np.zeros(N); P=l.p; at=lambda A,x:np.stack([np.interp(i,x,c) for c in A.reshape(N,-1).T],1).reshape(A.shape)
        for k in range(12):
            S=gf(at(P,i+d),2.,axis=0,mode='nearest'); v=np.gradient(S,axis=0); x=i+d; Sx=np.stack([np.interp(x,i,c) for c in S.reshape(N,-1).T],1).reshape(P.shape); vx=np.stack([np.interp(x,i,c) for c in v.reshape(N,-1).T],1).reshape(P.shape); e=(P-Sx); sp=(vx**2).sum(-1); w=1/(1+(((e**2).sum(-1))/(.25*sp+1e-6)))
            num=(w*(e*vx).sum(-1)).sum(1); den=(w*sp).sum(1)+2e-3; d=np.clip(d+.8*num/den,-.8,.8); x=i+d; x=np.maximum.accumulate(x+1e-6*i); d=x-i
        l.off=d*l.dt; g=lambda A,s_:gf(at(A,i+d),s_,axis=0,mode='nearest'); l.p=g(P,1.); q=g(l.q,1.); l.q=q/np.linalg.norm(q,axis=-1,keepdims=True)
    def tip(l):
        """the simulator lets some drones come to rest leaning on two arm tips. a real one falls onto its legs, so the drawing does that once it has stopped moving"""
        dt=l.dt; v=np.linalg.norm(np.gradient(l.p,dt,axis=0),axis=-1); d=np.abs((l.q[1:]*l.q[:-1]).sum(-1)).clip(0,1); w=np.vstack([2*np.arccos(d)/dt,np.zeros((1,ND))])
        for i in range(ND):
            u=Quaternion(l.q[-1,i])@V((0,0,1))
            if l.td[i]>90 or abs(u.z)>.4: continue
            m=np.where((v[:,i]>.4)|(w[:,i]>1.5))[0]; n0=int(m[m<l.n-3].max())-4+i%5
            if n0>l.n-60: continue
            for n in range(n0,l.n):
                q=Quaternion(l.q[n,i]); p=V(l.p[n,i]); u=q@V((0,0,1)); f=min(1.,((n-n0)*dt/.46)**2); R=Quaternion().slerp(u.rotation_difference(V((0,0,1))),f); h=V((0,0,-1))+u*u.z; h.normalize(); c=p+h*.2; z=R@(p-c)+c; z.z=max(z.z,.0)*(1-f)+.115*f; l.q[n,i]=np.array(R@q); l.p[n,i]=np.array(z)
    def _(l,A,T): x=min(max(T/l.dt,0),l.n-1.001); i=int(x); f=x-i; return A[i]*(1-f)+A[i+1]*f
    def pos(l,i,T): return V(l._(l.p,T)[i])
    def down(l,T): return int((l.td<=T).sum())
L={n:Fleet(n) for n in ('far','mid','close')}; [l.tip() for l in L.values()]
TURN=Quaternion((0,0,1),math.pi/2); VM=[3,2,0,1]          # the model is turned a quarter so its side (and the number) faces the crowd. VM: which drawn motor is logged motor m
def _hull():
    S=[(-.150,.020,.018,.030),(-.110,.046,.046,.041),(-.060,.055,.053,.043),(.0,.057,.055,.044),(.050,.052,.050,.042),(.090,.043,.041,.036),(.122,.028,.024,.027)]; o=[]
    for x,w,h,z in S:
        for a in np.linspace(0,np.pi,9): o.append((x,w*np.sign(np.cos(a))*abs(np.cos(a))**.72,z+h*np.sin(a)**.8))
    o=[(-y,x,z) for x,y,z in o]; c=.25*np.sqrt(.5)
    for u in (-c,c):
        for v in (-c,c): o+=[(u,v,.040),(u,v,-.034)]
    return np.array(o+[(0,0,-.078)]).T
HULL=_hull()
def rest(p,q):
    """in the simulator a drone is a flat disc, so one on its back has its body in the ground. tip it onto a motor and lift it until it only touches"""
    q=Quaternion(q)
    if p[2]>.4: return p,q
    low=lambda q:float((np.array(q.to_matrix())@HULL)[2].min()); d=max(0.,-(p[2]+low(q))); a=math.atan2(p[1]*7.3,p[0]*5.1); q=Quaternion((math.cos(a),math.sin(a),0),min(.17,d*4.))@q; return V((p[0],p[1],max(p[2],-low(q)))),q
ROW=np.concatenate([[r]*(r+1) for r in range(9)])
def hue(r): 
    """top row icy white, then cyan, blue, violet at the bottom"""
    P=np.array([[.80,.95,1.],[.10,.80,1.],[.05,.30,1.],[.42,.10,1.]]); x=r/8*3; i=min(int(x),2); return P[i]*(1-x+i)+P[i+1]*(x-i)
COL=np.array([hue(r) for r in ROW])
# ---- materials
@mat
def dome():
    m,t=new('dome'); o=t('ObjectInfo'); e=t('Emission',Color=o.outputs['Color']); t.set(e.inputs['Strength'],t.m('MULTIPLY',o.outputs['Alpha'],1.)); p=t.bsdf(Base_Color=(.55,.56,.58),Roughness=.35); t.out(t('AddShader',i0=e.outputs[0],i1=p.outputs[0])); m.cycles.emission_sampling='NONE'; return m
@mat
def showw(): return mats.paint('showw',(.60,.61,.63),.34,coat=.3,wear=.10,dust=.10,scuff=.35,under=(.15,.15,.15),under_metal=0,size=.5,edge=0)
@mat
def bulb(): m=mats.tint('bulb',(1,.55,.20),30); m.cycles.emission_sampling='NONE'; return m
@mat
def city():
    """dark buildings with some windows lit, one random number per window"""
    m,t=new('city'); g=t('NewGeometry'); p=g.outputs['Position']; s=t('SeparateXYZ',Vector=p); u=t.m('DIVIDE',t.m('ADD',s.outputs[0],s.outputs[1]),3.1); v=t.m('DIVIDE',s.outputs[2],3.3); fu,fv=t.m('FRACT',u),t.m('FRACT',v); c=t('CombineXYZ',X=t.m('FLOOR',u),Y=t.m('FLOOR',v),Z=t.m('FLOOR',t.m('DIVIDE',s.outputs[1],40.))); w=t('WhiteNoise',Vector=c); r=w.outputs[0]
    k=t.m('MULTIPLY',t.m('MULTIPLY',t.m('GREATER_THAN',fu,.22),t.m('GREATER_THAN',fv,.35)),t.m('GREATER_THAN',r,t.m('ADD',.70,t.m('MULTIPLY',t.m('FRACT',t.m('MULTIPLY',t.m('FLOOR',t.m('DIVIDE',s.outputs[0],37.)),.618)),.24)))); r2=t.m('FRACT',t.m('MULTIPLY',r,37.)); col=t.mix((1,.50,.20,1),(.75,.85,1,1),t.m('GREATER_THAN',r2,.72)); e=t('Emission',Color=col); t.set(e.inputs['Strength'],t.m('MULTIPLY',k,t.m('ADD',.05,t.m('MULTIPLY',r2,.42)))); d=t('BsdfDiffuse',Color=(.020,.024,.036)); t.out(t('AddShader',i0=e.outputs[0],i1=d.outputs[0])); m.cycles.emission_sampling='NONE'; return m
def seawater():
    m,t=new('seaw'); p=t('NewGeometry').outputs['Position']; n1=t('Noise',{'noise_dimensions':'4D'},Vector=t.scale(p,(1,1,0)),Scale=.55,Detail=4.,Roughness=.55); cd=t('CameraData').outputs['View Distance']; b=t('Bump',Strength=t.ramp(cd,400,20,.25,.9),Distance=.22,Height=n1.outputs[0]); g=t.bsdf(Base_Color=(.004,.012,.020),Roughness=t.ramp(cd,10,500,.06,.20),IOR=1.33,Normal=b); t.out(g); return m,n1
# ---- the drones
def share(o,name,par): n=bpy.data.objects.new(name,o.data); n.location=o.location; n.rotation_euler=o.rotation_euler; n.parent=par; bpy.context.collection.objects.link(n); return n
def num47(C):
    B=Builder()
    for s in (1,-1): B.text('black','47',.074,(-.078,s*.0556,.026),(90,0,180 if s>0 else 0),h=.0012)
    B.build('n47',parent=C.root)
class Swarm:
    def __init__(s):
        a=craft.quad('q0',accent='steel',battery=False,prop_r=.13); craft.shell(a,'showw','black',None); num47(a); b=craft.quad('q1',accent='steel',battery=False,prop_r=.13); craft.shell(b,'showw','black'); s.D=[]
        B=Builder(); B.lathe('dome',[(.052,-.012),(.060,-.015),(.066,-.022)]+[(.069*math.cos(w*math.pi/36),-.034-.044*math.sin(w*math.pi/36)) for w in range(0,18)]+[(0,-.078)],seg=56); B.lathe('black',[(.0,-.010),(.056,-.010),(.058,-.016),(.052,-.018)],seg=28)
        for q in (-45,135,45,-135): x,y=.250*math.cos(math.radians(q)),.250*math.sin(math.radians(q)); B.lathe('dome',[(.011,-.014),(.014,-.017)]+[(.015*math.cos(w*math.pi/16),-.021-.011*math.sin(w*math.pi/16)) for w in range(0,8)]+[(0,-.032)],at=(x,y,0),seg=24)
        dm=B.build('domes'); st=[]
        for i in range(4):
            B=Builder(); 
            with B.at((0,0,.0245)): prop(B,.050,'prop_m',CW[i],2,None)
            st.append(B.build(f'stub{i}'))
        for i in range(ND):
            src=a if i==0 else b; root=empty(f'd{i}'); root.rotation_mode='QUATERNION'; sp=[None]*4
            for o in src.root.children:
                if o in src.spin: k=src.spin.index(o); sp[k]=share(o,f'd{i}_m{k+1}',root)
                else: share(o,f'd{i}_{o.name}',root)
            sb=[share(st[k],f'd{i}s_m{k+1}',root) for k in range(4)]
            for k in range(4): sb[k].location=sp[k].location
            s.D.append((root,sp,sb,share(dm,f'd{i}_led',root)))
        for c in (a,b):
            for o in [c.root,*c.root.children]: o.hide_render=True
        for o in (*st,dm): o.hide_render=True
    def at(s,l,T,ft=None,P=None,k=1.,off0=1.5,cal=0):
        """T log time, ft film time for the props, P places in stead of the logged ones, k how bright"""
        p=l._(l.p,T) if P is None else P; q=l._(l.q,T); a=l._(l.a,T); r=l._(l.r,T); q=q/np.linalg.norm(q,axis=1)[:,None]; ft=T if ft is None else ft
        for i,(root,sp,sb,D) in enumerate(s.D):
            p_,q_=rest(p[i],q[i]); root.location=p_; root.rotation_quaternion=q_@TURN; lost=T>=l.lost[i]
            if i==0: 
                u=T-off0; e=1. if u<0 else (1. if .05<u<.09 else 0.)          # one last blink
                c=(*COL[0],5.5*k*e)
            elif lost: u=T-l.lost[i]; bl=(int(u*6)%2==0) or T<l.td[i]; c=(1.,.025,.012,7.5*k*(1. if bl else .06)*(.55 if T>l.td[i] else 1.))
            else: c=(*COL[i],5.5*k)
            D.color=c
            for m in range(4):
                br=bool(T>=l.bk[i,m]); v=VM[m]; sp[v].hide_render=br; sb[v].hide_render=not br; g=a[i,m] if (r[i,m]<25 or br or (i==0 and T>off0)) else CW[m]*60*math.pi*ft+i*1.7+m; (sb if br else sp)[v].rotation_euler=(0,0,g)
# ---- the place
PX=17.; PY0,PY1=-46.,15.
def light(name,kind,e,col,at,to=None,**k):
    l=bpy.data.lights.new(name,kind); l.energy=e; l.color=col
    for a,b in k.items(): setattr(l,a,b)
    o=obj(name,l); o.location=at; o.rotation_mode='QUATERNION'
    if to is not None: o.rotation_quaternion=(V(to)-V(at)).to_track_quat('-Z','Y')
    o.visible_camera=False; return o
@mat
def wetpier(): return mats.ground('wetpier','concrete',wet=.42,tint=(.8,.82,.86),stains=.8)
@F.scene('pier')
def pier(S):
    places.nightsky(moon=(250,40),strength=1.,color=(.010,.026,.085),glow=(.20,.115,.085)); bpy.data.objects['sun'].data.energy=.30
    sw,S.wn=seawater(); mats.REG['seaw']=lambda:sw; world.plane('sea',-4000,4000,-4000,4000,'seaw',-2.2)
    world.plane('pier',-PX,PX,PY0,PY1,'wetpier'); B=Builder(); w=PX*2
    B.box('kerbn',(w+.6,.5,2.6),(0,PY1+.05,-1.1),bevel=.03); [B.box('kerbn',(.5,PY1-PY0,2.6),(s*(PX+.05),(PY0+PY1)/2,-1.1),bevel=.03) for s in (-1,1)]
    for x in np.arange(-PX+2,PX,5.):      # bollards along the edge
        with B.at((x,PY1-.7,0)): B.lathe('black',[(.17,0),(.13,.05),(.12,.30),(.20,.36),(.21,.44),(.12,.50),(0,.51)],seg=20)
    for s in (-1,1):
        for y in np.arange(-20,PY1+1,7.):       # low lamp posts on both sides
            B.cyl('steel',.045,3.4,(s*(PX-.5),y,1.7),seg=12); B.box('black',(.30,.14,.07),(s*(PX-.62),y,3.42),bevel=.02); B.box('bulb',(.22,.10,.012),(s*(PX-.62),y,3.375))
    for i in range(ND):        # the pads they took off from
        x=(i%9-4)*1.6; y=-3.2+(i//9)*1.6; 
        for a in (0,90): 
            with B.at((x,y,.003),(0,0,a+45)): B.box('paintline',(.44,.035,.002))
    for x,y,a,h in ((-12.5,9.5,12,.75),(-11.2,9.9,-6,.75),(-12.0,9.6,4,1.5),(12.6,10.3,-14,.75),(11.2,10.9,3,.6)):       # flight cases
        with B.at((x,y,h-.37),(0,0,a)):
            B.box('casem',(1.15,.72,.68),bevel=.015)
            for sx in (-.565,.565):
                for sy in (-.35,.35): B.box('alu',(.035,.035,.70),(sx,sy,0),bevel=.006)
            for sz in (-.335,.335): B.box('alu',(1.17,.74,.02),(0,0,sz),bevel=.006)
    B.build('pierstuff')
    r=np.random.default_rng(11); B=Builder(); x=-900.
    while x<900:
        c=math.exp(-((x-90)/190)**2)+.55*math.exp(-((x+330)/120)**2); W_=r.uniform(24,52); h=14+r.uniform(8,34)+c*r.uniform(30,170); y=r.uniform(620,760); B.box('city',(W_,34,h),(x+W_/2,y,h/2)); x+=W_*r.uniform(.72,1.1)
    x=-900.
    while x<900: W_=r.uniform(30,70); h=r.uniform(8,24); B.box('city',(W_,20,h),(x+W_/2,560+r.uniform(0,30),h/2)); x+=W_*r.uniform(.9,1.15)
    B.box('land',(2600,340,3.),(0,700,-1.)); v,f,_=fx.ball(1)
    for x in np.arange(-700,700,17.): B.add('bulb',[(q[0]*.55+x,q[1]*.55+528,q[2]*.55+4.5) for q in v],[tuple(q) for q in f])
    B.build('town'); world.haze(5200.,60.,.8,color=(.055,.052,.075))
    # light: a show crew's work lights low on the pier, and the glow of the swarm itself
    S.key=[light('kl','SPOT',5200,(1,.80,.58),(-14,-13,3.2),(0,0,8),spot_size=1.5,spot_blend=1.,shadow_soft_size=.5),light('kr','SPOT',3400,(.60,.76,1),(14,-9,3.2),(0,0,8),spot_size=1.6,spot_blend=1.,shadow_soft_size=.5)]
    S.glow=light('swarmglow','AREA',0,(1,1,1),(0,-.6,6),shape='RECTANGLE',size=7.,size_y=1.2); S.red=light('redglow','AREA',0,(1,.05,.03),(0,-1.4,1.2),shape='RECTANGLE',size=9.,size_y=5.)
    S.fill=light('fill','AREA',0,(.86,.92,1),(0,0,0),size=1.); S.s=Swarm(); S.db={}; S.sm={}
    for n,l in L.items():
        d=fx.Debris('bl_'+n,'prop_m',fx.chips(4,3,.12,6),floor=.02)
        d2=fx.Debris('bw_'+n,'showw',fx.chips(4,5,.15,6),floor=.02,seed=4); m=fx.sparks('sp_'+n); m.m='spark'
        for t,i,j,v,c in l.h:
            u=(l.pos(i,t+.02)-l.pos(i,t-.02))/.04; d.add(t,c,u*.5,2.6,14,(.012,.055)); d2.add(t,c,u*.5,2.6,4,(.010,.028)); m.add(t,c,u*.4,3.2,10,(.002,.005))
        for i in range(ND):
            if l.td[i]<90: c=l.pos(i,l.td[i]); c.z=.05; d.add(l.td[i],c,(0,0,1.6),1.6,8,(.012,.05)); d2.add(l.td[i],c,(0,0,1.8),1.5,5,(.012,.04)); m.add(l.td[i],c,(0,0,1.4),2.2,14,(.002,.005))
        S.db[n]=(d,d2,m)
@mat
def kerbn(): return mats.paint('kerbn',(.16,.16,.165),.75,wear=.5,dust=.3,scuff=.5,edge=.01,under=(.2,.2,.2),under_metal=0,size=1.)
@mat
def casem(): return mats.paint('casem',(.020,.022,.028),.5,wear=.4,dust=.25,scuff=.7,under=(.1,.1,.1),under_metal=0,size=.6)
@mat
def land(): return mats.flat('land',(.01,.011,.014),1.)
MAP=[]
def go(S,name,t,P=None,k=1.,off0=1.5):
    n,fn=next(q for q in MAP if q[0]==name)[1:]; l=L[n]; T=fn(t); ft=F.start(name)+t; S.s.at(l,T,ft,P,k,off0); S.wn.inputs['W'].default_value=ft*.35
    for a,b in S.db.items():
        for d in b: d.at(T if a==n else -9)
    p=l._(l.p,T) if P is None else P; al=np.array([T<l.lost[i] for i in range(ND)]); rd=np.array([(T>=l.lost[i]) and i>0 for i in range(ND)])
    def put(o,w,e):
        if not w.any(): o.data.energy=0; return
        c=p[w].mean(0); o.location=(c[0],-.6,max(3.2,c[2])); o.rotation_mode='QUATERNION'; o.rotation_quaternion=(1,0,0,0); o.data.energy=e*w.sum()
    put(S.glow,al,6.); S.glow.data.color=(.25,.50,1); put(S.red,rd,2.6); return T,l
lin=lambda a,q:(lambda t:a+q*t)
def sm(a,b,x): x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
def shot(name,n,ln,fn,**k):
    """n frames"""
    MAP.append((name,ln,fn))
    def w(f): f.__name__=name; return F.shot(n/30,'pier',**k)(f)
    return w
_cam=cam
def cam(S,eye,at,fov,e=1.,**k):
    """look, with a soft light next to the camera"""
    eye,at=V(eye),V(at); d=at-eye; D=d.length; f=d/D; r=f.cross(V((0,0,1))).normalized(); p=eye-r*D*.6+V((0,0,D*.30)); o=S.fill; o.location=p; o.data.energy=2.6*e*D*D; o.data.size=.35*D; o.rotation_quaternion=(at-p).to_track_quat('-Z','Y'); _cam(eye,at,fov,**k)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'lightshow_shots.py')).read())
if __name__=='__main__': F.main()
