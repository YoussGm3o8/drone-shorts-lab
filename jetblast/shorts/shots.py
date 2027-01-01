import r21.film as _f; _f.shake.__defaults__=(4.2,5.)       # a slower shake than the kit's, 17 a second is a rattle at 30 frames
# ---- shots. one beat is 12 frames, a bar 48
# what is written on the picture: percent and metres as functions of the shot's own time, then the captions (from, to, words, size, height)
CAP={}
CAP['oa']=dict(p=lambda t:100,d=lambda t:300,c=[(0,2.4,'Behind a *jumbo jet*',104,1345)],t0=0)
CAP['r300']=dict(p=lambda t:100,d=lambda t:300,c=[(0,1.6,'*100* test flights each',92,1345)])
CAP['r200']=dict(p=lambda t:pct(300-100*sm(0,.55,t)),d=lambda t:300-100*sm(0,.55,t),c=[(.6,2.4,'*80 mph* wind',100,1345)])
CAP['r175']=dict(p=lambda t:pct(200-25*sm(0,.5,t)),d=lambda t:200-25*sm(0,.5,t),c=[(.3,1.5,'Now a *coin flip*',100,1345),(1.7,3.2,'So close',100,1345)])
CAP['lean']=dict(p=lambda t:pct(175-25*sm(0,.5,t)),d=lambda t:175-25*sm(0,.5,t),c=[(.1,1.2,'Leaning *all the way* in',90,1345),(1.25,2.4,'Still going *backwards*',92,1345)])
CAP['slam']=dict(p=lambda t:5,d=lambda t:150,c=[])
CAP['wall']=dict(p=lambda t:5,d=lambda t:150,c=[(0,1.6,'*81* hit the fence',104,1345)])
CAP['r50']=dict(p=lambda t:pct(50),d=lambda t:50,c=[(.0,1.6,'Over *100 mph* wind',104,1345)])
CAP['over']=dict(p=lambda t:pct(50),d=lambda t:50,c=[(0,1.0,'The *1* that lived',104,1345),(1.05,2.4,'got blown *over*|the fence',104,1330)])
CAP['ob']=dict(p=lambda t:pct(50),d=lambda t:50,c=[(0,2.4,'Behind a *jumbo jet*',104,1345)],t0=0)
CAP['oc']=dict(p=None,d=None,c=[(0,2.4,'Would a *drone*|survive this?',112,420)],t0=0)
CAP['od']=dict(p=lambda t:pct(300*sm(.35,2.05,t)),d=lambda t:300*sm(.35,2.05,t),c=[(0,2.4,'Behind a *jumbo jet*',104,1345)],t0=0)
def shot(name,n,scene,**k):
    def g(f): f.__name__=name; F.shot(n/30,scene,**k)(f); return f
    return g
# openings
@shot('oa',72,'run')
def _oa(S,t): base(S,t); jet(S,300,t); tt=3.3+t; k=fly(S,'500000',tt); rear(S,k,tt,tt); wind(S,t,26,.5); dust(S,'d300',t,13,.05); note(S,t,k.pos(tt)); S.f.bump()
@shot('r300',48,'run')
def _r300(S,t): base(S,t+2.4); jet(S,300,t); tt=5.7+t; k=fly(S,'500000',tt); rear(S,k,tt,tt); wind(S,t+2.4,27,.6); dust(S,'d300',t+2.4,13,.05); note(S,t,k.pos(tt)); S.f.bump()
@shot('r200',72,'run')
def _r200(S,t):
    base(S,t); d=300-100*sm(0,.55,t); jet(S,d,t); tt=4.15+t; k=fly(S,'503000',tt); rear(S,k,tt,tt,yaw=-2.6,kz=.8); wind(S,t,36,.8); dust(S,'d200',t,18,.08,(-4,9)); note(S,t,k.pos(tt)); S.f.bump()
@shot('r175',96,'run')
def _r175(S,t):
    base(S,t); d=200-25*sm(0,.5,t); jet(S,d,t); tt=8.35+t; k=fly(S,'504009',tt); rear(S,k,tt,tt,yaw=-3.,kz=.8,dz=-.10); wind(S,t,39,1.); dust(S,'d175',t,20,.10,(0,13)); note(S,t,k.pos(tt)); S.f.bump()
@shot('lean',72,'run')
def _lean(S,t):
    base(S,t); d=150; jet(S,d,t); tt=2.72+t; k=fly(S,'505002',tt); c=k.soft(tt,.05); p=k.pos(tt); eye=c+V((.14,-1.12,-.08)); cam(eye,c+V((-.02,.6,.10)),50,focus=(eye-p).length,fstop=8,t=t,held=.8); wind(S,t,42,1.); dust(S,'dlean',t,20,.08,(-3,12),(-2,8)); S.f.bump()
HIT=trk('505002').end; HP=trk('505002').pos(HIT); HQ=trk('505002').quat(HIT)
def stuck(u,p,q,seed=0):
    """after the flight ends in the wire it is pinned there by the wind. drawn, not flown"""
    f=Quaternion((0,1,0),math.radians(88)); w=.05*math.exp(-3*u)*math.sin(38*u)+.012*math.sin(31*u+seed); x=FX-.075+.10*(1-math.exp(-u*30))*math.exp(-2.2*u)+.02*w; qq=q.slerp(Quaternion((1,0,0),.6+.3*seed)@f,1-math.exp(-9*u))@Quaternion((0,0,1),w); return V((x,p.y,p.z-.10*(1-math.exp(-1.5*u)))),qq
@shot('slam',72,'run')
def _slam(S,t):
    base(S,t); jet(S,150,t); tt=HIT-.8+t; u=t-.8; k=trk('505002')
    if u<0: k=fly(S,'505002',tt); p=k.pos(tt)
    else: p,q=stuck(u,HP,HQ); S.q.show(True); S.q.pose(p,q,k._(k.a,HIT)+(k._(k.w,HIT)*(1-math.exp(-u*5))/5+u*3))
    cam((FX+1.06+.25*sm(.8,2.4,t),HP.y-.08,1.34),(FX-3,HP.y-.10,1.80),54,focus=1.25,fstop=10,t=t,held=.8,hits=((.8,1.3),),amp=.8); S.f.bump([(HP.y,p.z,.16*(1-math.exp(-u*40))*(.55+.45*math.exp(-3*u)*math.cos(26*u)),.16)] if u>=0 else ()); wind(S,t,42,1.); dust(S,'dslam',t,22,.10,(6,20),(-3,6)); note(S,t,p)
def flag(S,t,h,turn=60,nod=-25):
    """the bear holds on to the top rail and streams out like a flag"""
    w=math.sin(t*23); b=S.b.root; b.rotation_mode='XYZ'; e=(.10*w,math.radians(84+5*w),math.pi+.05*math.sin(t*13)); R=Euler(e,'XYZ').to_matrix(); P=V(h)+V((.63,0,.05+.02*w)); Z=Matrix.Rotation(math.pi,3,'Z')
    f=lambda q: P+Z@(R.inverted()@(V(q)-P)); S.b.pose(P,180,hands=(f(V(h)+V((0,.07,.02))),f(V(h)+V((0,-.07,.02)))),nod=nod,turn=turn,cheeks=.9); b.rotation_euler=e
@shot('wall',48,'run')
def _wall(S,t):
    """the 81 that hit the wire at 150 m, each at the place and height where its flight ended"""
    base(S,t,pins=True,bear=True); jet(S,150,t); S.q.show(False); e=sm(-.3,1.9,t); eye=(FX-3.9-.3*e,13.0-1.5*e,1.62); cam(eye,(FX-.1,4.9-1.5*e,2.27),56,focus=6.5,fstop=11,t=t,held=.8)
    S.f.bump([(a,z,.05,.09) for a,z in S.W]); flag(S,t,(FX+.045,6.5,3.10))
    wind(S,t,42,1.); dust(S,'dwall',t,22,.07,(12,20),(-3,10)); note(S,t)
@shot('r50',48,'run')
def _r50(S,t):
    base(S,t); jet(S,50,t); tt=2.05+t; k=fly(S,'509086_7',tt); rear(S,k,tt,tt,kz=.85,yaw=-4,sg=.22,pitch=5.); wind(S,t,62,1.); dust(S,'d50',t,26,.13,(0,24)); note(S,t,k.pos(tt)); S.f.bump()
@shot('over',72,'run')
def _over(S,t):
    base(S,t); jet(S,50,t); tt=5.6+t; k=fly(S,'509086_7',tt); rear(S,k,tt,tt,dx=1.5,kz=.8,yaw=3.,pitch=5.); wind(S,t,38,.6,False); note(S,t,k.pos(tt)); S.f.bump()
@shot('ob',72,'run')
def _ob(S,t):
    base(S,t); jet(S,50,t); tt=1.02+t; k=fly(S,'509000',tt); rear(S,k,tt,tt,kz=.6,yaw=-4,sg=.16,pitch=6.); wind(S,t,62,1.); dust(S,'dob',t,26,.13,(0,14)); note(S,t,k.pos(tt)); S.f.bump()
@shot('od',72,'run')
def _od(S,t):
    base(S,t); jet(S,300,t); S.hots.hide_render=True; S.pipe.hide_render=False; S.fire.hide_render=False; S.fire.data.energy=260*(1+.25*math.sin(t*61)*math.sin(t*23)); tt=3.3+t; k=fly(S,'500000',tt); p=k.pos(tt); e=sm(.35,2.05,t); x=lerp(-297.9,p.x-1.05,e); z=lerp(3.2,p.z+.05,sm(.5,1.9,t)); y=lerp(0,p.y+.06,e); cam((x,y,z),(x+10,y+.0,z-lerp(.25,-.2,e)),lerp(74,56,e),focus=max(1.,p.x-x),fstop=9,t=t,held=.6); wind(S,t,26,.5); S.f.bump()
@shot('oc',72,'run')
def _oc(S,t):
    """a toy bear with its back to the blast, holding its hat. it loses the hat"""
    base(S,t,bear=True,hat=True); jet(S,100,t); S.q.show(False); S.f.bump(); w=math.sin(t*27)*.6+math.sin(t*41)*.4; g=.8+.2*math.sin(t*5); S.b.root.rotation_mode='XYZ'; T0=1.62; u=t-T0
    k=S.b.k; hp=lambda: S.b.H((-.006,0,.100)); S.b.pose((0,0,0),8,lean=-20*g+1.2*w,nod=10+2*w,tilt=3*w,cheeks=.9,blink=.45); q0=S.b.hip.matrix_basis.to_quaternion() if 0 else Quaternion((0,0,1),math.radians(8))@Quaternion((0,1,0),math.radians(-20*g+1.2*w+10+2*w-4)); H=hp(); r=q0@V((0,.145,-.004)); n=sm(0,.28,u)
    HA=[H-r+V((.01,0,.0)),H+r+V((.01,0,.0))]; UP=[H+V((.25,-.17,.16)),H+V((.25,.17,.16))]; S.b.pose((0,0,0),8,lean=-20*g+1.2*w+14*n,nod=10+2*w-16*n,tilt=3*w,cheeks=.9*(1-n),blink=.45*(1-n),hands=[HA[i].lerp(UP[i],n) for i in (0,1)])
    if u<0: S.hat.location=H+V((.0,0,.004*w)); S.hat.rotation_quaternion=q0
    else: S.hat.location=H+V((5.5*u*u+1.0*u,.16*u-.55*u*u,.75*u-.6*u*u)); S.hat.rotation_quaternion=q0@Quaternion((0,1,0),-9*u)@Quaternion((1,0,0),2.5*u)
    cam((2.05-.25*sm(0,2.4,t),-.52,.50),(0,-.21,.60),46,focus=1.9,fstop=7,t=t,held=.8); wind(S,t,52,1.); dust(S,'doc',t,24,.10,(-9,2)); note(S,t)
