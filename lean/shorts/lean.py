"""How far must a drone lean to beat a train?   V=A..E $PY lean.py ...    two opening shots per version, the rest is the same."""
import os,bpy; from bridge import *; from r21 import craft,post
VER=os.environ.get('V','A'); L={k:Log(f'lean_{k}') for k in (10,45,65,90)}; HIT={k:l.ev['hit'] for k,l in L.items() if l.ev['hit']}; DZ=.30; BASE={10:100,45:200,90:300}
F=Film('lean_'+VER,spp=8)
from r21 import film as _f; _s=_f.shake; _f.shake=lambda t,h: _s(t,h,f=6.5,decay=6.)      # 17 shakes a second is faster than 30 pictures a second can show, it rattles
_d=post.Overlay.draw
def draw(s,im,t):        # places that follow something
    K=[(o,o['x'],o['y']) for o in s.N+s.T]
    for o,x,y in K:
        if callable(x): o['x'],o['y']=x(t) if o['t0']<=t<o['t1'] else (540,800)
    _d(s,im,t)
    for o,x,y in K: o['x'],o['y']=x,y
post.Overlay.draw=draw
W=lambda r,f,u:V((r,f,u))
P=lambda k,T:L[k].pos(T)+V((0,0,DZ))
TY=lambda k,T:L[k].get('train',T)
@F.scene('b')
def b(S):
    S.q={}; 
    for k in L: S.q[k]=craft.quad(name=f'q{k}',armc='armo',accent='orange',battery=True,prop_r=.13)
    S.tr,S.hl=train(); [setattr(l,'energy',60) for l in S.hl]; S.sp={k:fx.sparks(f'sparks{k}',2) for k in HIT}; S.db={k:fx.Debris(f'bits{k}','carbon',k=.5) for k in HIT}      # each crash keeps its own mess
    for k,h in HIT.items(): p=P(k,h); S.sp[k].add(BASE[k]+h,p,(0,12,2),6,70,(.002,.006)); S.db[k].add(BASE[k]+h,p,(0,16,2),5,46,(.012,.06))
    setup(S); split_sun(S)
def split_sun(S):
    """at 100 km/h the shadows of the bridge blink over the train and the drone. they get a sun that does not see the bridge, the ground keeps its shadows"""
    mv=[o for o in bpy.data.objects if o.type=='MESH' and (o.name=='trn' or o.name.startswith(('q10_','q45_','q65_','q90_','bits','sparks')))]
    a=S.sun; b=a.copy(); b.data=a.data.copy(); b.data.energy*=.55; bpy.context.scene.collection.objects.link(b); M,N,T=[bpy.data.collections.new(n) for n in ('movers','not movers','no truss')]
    for o in mv: M.objects.link(o); N.objects.link(o)
    T.objects.link(bpy.data.objects['truss'])
    for c in (N,T):
        for q in c.collection_objects: q.light_linking.link_state='EXCLUDE'
    a.light_linking.receiver_collection=N; b.light_linking.receiver_collection=M; b.light_linking.blocker_collection=T
SL={10:(.44,.62),45:(-.44,.62),65:(.44,-.16),90:(-.44,-.16)}     # opening C: four of them
def go(S,t,k,a,rate,only=True,side=0,also=()):
    """film time to flight time. gives (flight time, drone place, train nose y)"""
    T=a+rate*t
    for j,q in S.q.items():
        on=j==k or j in also; x,z=SL[j] if also else (0,0)
        if on: q.pose(P(j,T)+V((x,0,z)),L[j].quat(T),[c*(60*math.pi*t+i*.7) if not(j in HIT and T>HIT[j]) else c*(i*.7+j) for i,c in enumerate(q.cw)])
        else: q.pose((0,-600-j,-40),L[j].quat(1.),[0]*4)
    y=TY(k,T); S.tr.location=(0,y,0); B=T+BASE.get(k,0); [d[j].at(B if j==k else 0) for d in (S.sp,S.db) for j in d]; S.w.at(T); return T,P(k,T),y
def ah(p,sx,sy,D,yaw,tilt,fov,t,held=1.,fstop=8,**k):
    """in front of the drone looking back down the track: the drone lands on pixel (sx,sy), D m away. yaw > 0 puts the train left of the middle, tilt > 0 looks up"""
    y,g=math.radians(yaw),math.radians(tilt); d=W(-math.sin(y)*math.cos(g),-math.cos(y)*math.cos(g),math.sin(g)); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); f=960/math.tan(math.radians(fov)/2)
    e=p-(d+r*((sx-540)/f)+u*((960-sy)/f))*D; cam(e,e+d*4,fov,focus=p,fstop=fstop,t=t,held=held,**k)
def carry(k,T):
    """after the hit the train takes the camera along, so nobody ends up inside it"""
    return V((0,max(0,TY(k,T)-TY(k,HIT[k])),0))
def yawfor(g,sx,nx,D,fov):
    """the camera angle that puts the train's nose, g m behind the drone, on column nx while the drone stays on column sx"""
    f=960/math.tan(math.radians(fov)/2); a,b=0.,80.
    for _ in range(30):
        m=(a+b)/2; r=math.radians(m); a,b=(m,b) if 540+f*((sx-540)/f*D-g*math.sin(r))/(D+g*math.cos(r))>nx else (a,m)
    return a
# ---- the openings, 1.5 + 1.5 s
if VER=='A':
    @F.shot(1.5,'b',exposure=-.7)
    def o1(S,t): T,p,y=go(S,t,10,1.72,.52); ah(p,590,1010,3.3-.55*t,-5,3,27,t)
    @F.shot(1.5,'b',exposure=-.7)
    def o2(S,t): T,p,y=go(S,t,10,2.55,.40); ah(p,470,1040,2.3-.25*t,6,6,38,t,hits=[(.7,0.3)])
    F.text(-.2,1.5,'How far must\nit *LEAN*',hook=True,y=400); F.text(1.5,2.95,'to *ESCAPE?*',hook=True,y=400)
if VER=='B':
    @F.shot(1.5,'b',exposure=-.7)
    def o1(S,t): T,p,y=go(S,t,10,1.70,.50); ah(p,470,930,.80-.03*t,-11,-10,46,t,held=.5,fstop=4)
    @F.shot(1.5,'b',exposure=-.7)
    def o2(S,t): T,p,y=go(S,t,10,2.52,.40); ah(p,560,980,1.9-.15*t,8,-2,42,t)
    F.text(-.2,1.5,'A drone has\nno *GAS PEDAL*',hook=True,y=400); F.text(1.5,2.95,'So how does\nit *ESCAPE?*',hook=True,size=112,y=400)
CZ=P(10,2.6).z+.23; CE,CA,CF=(0,3.3,CZ),(0,-.5,CZ+.21),55
if VER=='C':
    @F.shot(1.5,'b',exposure=-.7)
    def o1(S,t): T,p,y=go(S,t,10,2.50,.20,also=(45,65,90)); cam(CE,CA,CF,focus=3.6,fstop=11,t=t)
    @F.shot(1.5,'b',exposure=-.7)
    def o2(S,t): T,p,y=go(S,t,10,2.80,.10,also=(45,65,90)); cam(CE,CA,CF,focus=3.4,fstop=11,t=t)
    def lab(j):
        def f(t):
            T=2.5+.2*t if t<1.5 else 2.8+.1*(t-1.5); p=P(j,T)+V((SL[j][0],0,SL[j][1]+.30)); e=V(CE); d=(V(CA)-e).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); q=p-e; z=q.dot(d); s=960/math.tan(math.radians(CF)/2); return 540+q.dot(r)/z*s,960-q.dot(u)/z*s
        return f
    F.text(-.2,1.5,'Only *ONE*\nmakes it',hook=True,y=400); F.text(1.5,2.95,'*PICK* one',hook=True,y=400)
    for j in L: F.text(.0,2.95,f'{j}°',size=84,x=lab(j),pop=False)
if VER=='D':
    @F.shot(1.5,'b',exposure=-.7)
    def o1(S,t): T,p,y=go(S,t,45,3.604,.07); n=V((0,y,P(45,3.6).z)); cam(n+W(.70-.1*t,2.0,-.40),n+W(-.02,0,.02),52,focus=n,fstop=8,t=t,held=1.,hits=[(.16,0.76)])
    @F.shot(1.5,'b',exposure=-.7)
    def o2(S,t): T,p,y=go(S,t,10,2.45,.44); ah(p,540,1000,2.1-.2*t,9,6,42,t,hits=[(.9,0.3)])
    F.text(-.2,1.5,'45° was *NOT*\nenough',hook=True,y=400); F.text(1.5,2.95,'How far must\nit *LEAN?*',hook=True,y=400)
if VER=='E':
    @F.shot(1.5,'b',exposure=-.25)
    def o1(S,t): T,p,y=go(S,t,10,2.93,.31); cam(V((.30,y+.6,3.05)),p+W(0,0,.05),17+14*min(1,max(0,t)/1.2)**1.6,focus=p,fstop=11,t=t,held=.3,hits=[(.8,0.07)])
    @F.shot(1.5,'b',exposure=-.7)
    def o2(S,t): T,p,y=go(S,t,10,2.45,.44); ah(p,540,1000,2.1-.2*t,9,6,42,t,hits=[(.9,0.3)])      # the same shot as in D
    F.text(-.2,1.5,'It has *ONE*\nsecond',hook=True,y=400); F.text(1.5,2.95,'How far must\nit *LEAN?*',hook=True,y=400)
# ---- the same for everyone
@F.shot(2.25,'b',exposure=-.7)
def r10(S,t): T,p,y=go(S,t,10,2.47,.49); q=P(10,3.0)+carry(10,T); ah(q,520,960,1.75,9,0,50,t,held=.8,hits=[(1.35,0.21),(2.05,1.05)])
@F.shot(2.4,'b',exposure=-.7)
def r45(S,t): T,p,y=go(S,t,45,2.55,.485); T2=min(T,HIT[45]); q=P(45,T2)+carry(45,T); ah(q,560,930,1.7,-9,8,52,t,held=1.2,hits=[(2.19,1.05)])
@F.shot(1.5,'b',exposure=-.7)
def r90a(S,t): T,p,y=go(S,t,90,2.52,.40); cam(p+W(1.45,.10,.02),p+W(0,.02,-.02),46,focus=p,fstop=8,t=t,held=.8)
@F.shot(2.0,'b',exposure=-.7)
def r90b(S,t): T,p,y=go(S,t,90,3.10,.36); q=P(90,3.62)+carry(90,T); q.z=.36; ah(q,560,1240,1.75,8,4,54,t,held=.9,hits=[(1.05,0.34),(1.79,1.09)])
@F.shot(1.6,'b',exposure=-.7)
def r65a(S,t): T,p,y=go(S,t,65,2.50,.42); ah(p,540,950,1.8-.1*t,10,-6,50,t)
@F.shot(2.6,'b',exposure=-.7)
def r65b(S,t): T,p,y=go(S,t,65,3.172,.44); u=min(1,max(0,t-.9)/1.35); u=u*u*(3-2*u); ah(p,725,940,2.3,yawfor(p.y-y,725,250-270*u,2.3,48),0,48,t,held=1.)
@F.shot(1.7,'b',exposure=-.7)
def r65c(S,t): T,p,y=go(S,t,65,4.316,.55+.0*t); ah(p,540,930,1.6+.2*t,-7,5,52,t)
@F.shot(2.0,'b',exposure=-.7)
def why(S,t): T,p,y=go(S,t,65,5.0,.70); ah(p,500+40*t,930,1.75,-24+7*t,-3,50,t)
G=F.start; ang=lambda k,a,r,n:(lambda t:f"{round(k if k!=65 and L[k].get('lean',a+r*(t-G(n)))>k-1 or a+r*(t-G(n))>3.1 else min(k,L[k].get('lean',a+r*(t-G(n))))):d}°")
H10,H45,H90,DROP=G('r10')+(HIT[10]-2.47)/.49,G('r45')+(HIT[45]-2.55)/.485,G('r90b')+(HIT[90]-3.10)/.36,G('r65c')
F.text(G('r10')+.05,H10-.05,'Lean a *LITTLE*',y=400); F.number(G('r10')+.05,G('r10')+2.2,ang(10,2.47,.49,'r10'),'',y=640)
F.text(G('r45')+.05,H45-.05,'Lean *MORE*',y=400); F.number(G('r45')+.05,G('r45')+2.35,ang(45,2.55,.485,'r45'),'',y=640)
F.text(G('r90a')+.05,G('r90b'),'*ALL* the way?',y=400); F.number(G('r90a')+.05,G('r90b'),ang(90,2.52,.40,'r90a'),'',y=640,x=800)
F.text(G('r90b')+.15,G('r90b')+1.75,'Nothing holds\nit *UP*',y=400)
F.text(G('r65a')+.05,G('r65b'),'A bit *LESS?*',y=400); F.number(G('r65a')+.05,G('r65c'),ang(65,2.5,.42,'r65a'),'',y=640)
F.text(G('r65c')+.05,G('why'),'Missed by\n*55 CM*',y=400)
F.text(G('why')+.05,F.dur-.02,'Leaning is its\n*GAS PEDAL*',y=400)
if os.path.exists(os.path.join(ROOT,'lean_song.py')):
    sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(ROOT,'sound'))); import kit,lean_song; kit.attach(F,lean_song)
if os.environ.get('NOCAP'): F.ov.draw=lambda *k:None      # stills without words, for the covers
if __name__=='__main__': F.main()
