"""Motors off: which drone lands first? Five openings and a shared part. Both falls come out of ArduCopter 4.7.3's simulator (flight/). Things: wk.py
python dropbet.py still/sheet/make, then versions.py joins the five films."""
import os,sys,math,json,cv2,numpy as np
from r21.film import *; from r21 import post,world,fx
import gk,fk,wk,soft
from wk import V,Quaternion,Euler,Matrix,D,cl,ease,lerp,show,Fall,FOOT,BLUE,ORA
HERE=os.path.dirname(os.path.abspath(__file__)); F=Film('dropbet',exposure=-1.15,spp=4); BT=.5          # one beat of the song, 120 a minute
H_=Fall('h'); F_=Fall('f',.85); CW=(1,1,-1,-1); VIEW=[None]
LH=V((-.62,0,0)); LF=V((.72,.25,0))                     # where the two come down in the last shot: put next to each other, they are far apart really
def land(f,at): p=f.k(f.tg,f.p); return at-V((p[0],p[1],0))
def dpose(S,C,p,q,r,a):
    """slow propellers show their real angle, fast ones the blurred disc"""
    fast=[x>42 for x in r]; C.pose(p,q,[c*60*math.pi*S.t+.4 if f else x for c,f,x in zip(CW,fast,a)]); [show(o,f) for o,f in zip(C.disc,fast)]
def away(S,C): dpose(S,C,V((0,0,-60)),Quaternion(),[0]*4,[0]*4)
def both(S,T,oh=V((0,0,0)),of=V((0,0,0)),smoke=True,k=0):
    ph,q,r,a=H_(T); ph=ph+oh; dpose(S,S.h,ph,q,r,a); pf,q,r,a=F_(T); pf=pf+of; dpose(S,S.f,pf,q,r,a)
    if smoke: [x.at(T) for x in S.sm[k]]
    return ph,pf
def view(e,a,fov,t=0.,held=.12,**k): VIEW[0]=(V(e),V(a),fov,t,held); cam(e,a,fov,t=t,held=held,**k)
@F.scene('flat')
def flat(S):
    wk.place(); S.h=wk.drone('dh','42','bodyh'); S.f=wk.drone('df','42','bodyf'); S.b=gk.Bear(headset=False); wk.sheriff(S.b); S.w=wk.Watch(); S.btn=wk.Button((0,0,0)); S.pet=wk.petunias()
    S.bd,S.bc=wk.board('board',chalk,(0,0,0)); S.dot=[]
    for m in ('chalkb','chalko'): B=wk.Builder(); v,f=wk.uvball(.024,.010,.024,18,12); B.add(m,v,f); S.dot.append(B.build('dot'+m,parent=S.bc,smooth=180))
    S.sm=[(H_.smoke('s1',BLUE,0,1),F_.smoke('s2',ORA,-2.5,2)),(H_.smoke('s3',BLUE,0,1,(.3,1.7),.45),F_.smoke('s4',ORA,-3,2,(.3,1.7),.45))]
    oh,of=land(H_,LH),land(F_,LF); g=[]
    for f,o,c,s in ((H_,oh,BLUE,5),(F_,of,ORA,6)):
        g.append(shifted(f,o).smoke('l%d'%s,c,f.tg-1.6,s,(.05,.45),.12,end=.07))
    S.sm.append(tuple(g)); S.ds=fx.Dust('salt',(.80,.79,.76),(.25,.1,0),.6,seed=8); S.ch=fx.Debris('chips','chalk',floor=.004,k=.8,bounce=.15,seed=5)
    for f,at in ((H_,LH),(F_,LF)):
        S.ds.add(f.tg,at+V((0,0,.03)),(0,0,.9),46,1.5,(.08,.62),(1.,2.6),(.25,.25,.05),2.6,.55,.05); S.ch.add(f.tg,at+V((0,0,.02)),(0,0,2.3),(1.3,1.3,1.1),90,(.005,.030),(.22,.22,.03))
    S.puff=fx.Dust('foot',(.80,.79,.76),(.5,.1,0),.5,seed=3)
    wk.camp(); world.haze(4200)
def shifted(f,o):
    import copy; g=copy.copy(f); g.p=f.p+np.array(o); return g
ARC=[(-.30,.27),(.34,-.24)]
def chalk(B):
    wk.stroke(B,'chalk',[(-.28,-.265),(.28,-.265)],.0045); wk.stroke(B,'chalkb',[(-.22,.16),(-.22,-.245)],.0042)
    wk.stroke(B,'chalko',[(-.22+.44*u,.16-.405*u*u) for u in np.linspace(0,1,24)],.0042)
    with B.at((0,0,0),(90,0,0)): B.text('chalk','TIE?',.13,(.10,.235,0),h=.002,font=gk.FONT)
def common(S,t,bear=True,board=False,btn=False,watch=False,pet=False):
    S.t=t; show(S.b.root,bear); show(S.bd,board); show(S.btn.root,btn); show(S.w.root,watch); show(S.pet,pet); S.btn.at(0); S.ch.at(-9)
    if not pet: S.pet.location=(0,0,-50)
# ---------------------------------------------------------------- five openings, four beats each
@F.shot(5*BT,'flat',spp=6)
def oA(S,t):
    """time nearly stands still as the motors stop"""
    common(S,t,False); T=-.050+t*.050; a,b=both(S,T); u=t/2.5; e=V((.20-.20*u,-.98,100.34)); view(e,(.06+.16*u,.55,99.87),62,t,.2,focus=(0,0,100),fstop=14)
@F.shot(5*BT,'flat')
def oB(S,t):
    """the fast one comes past the camera"""
    common(S,t,False); T=-.46+t*.37 if t<1.1 else -.053+(t-1.1)*.06; a,b=both(S,T); u=t/2.5; view((2.0-.15*u,-.30,100.34),(-1.4,.62,99.98),60,t,.3,focus=(0,0,100),fstop=14)
@F.shot(5*BT,'flat')
def oC(S,t):
    """the bear with the stopwatch and the button"""
    common(S,t,True,btn=True,watch=True); away(S,S.h); away(S,S.f); bearbtn(S,t,1.35); view((.50-.05*t,-1.12,.50),(-.02,.02,.43),46,t,.2,focus=(0,-.1,.45),fstop=6)
def bearbtn(S,t,hit,y=-74):
    c,s=math.cos(y*D),math.sin(y*D); f=V((c,s,0)); r=V((s,-c,0)); B0=V((0,.10,0)); S.btn.root.location=B0+f*.235-r*.0; S.btn.root.rotation_euler=(0,0,y*D); p=ease(t,hit-.16,hit)*(1-ease(t,hit+.35,hit+.6)); S.btn.at(ease(t,hit-.04,hit)*(1-ease(t,hit+.3,hit+.4))); top=B0+f*.235+V((0,0,S.btn.top+.030))
    L=top+V((0,0,lerp(.075,.022,p)))-f*.005; R=B0+f*.16+r*.165+V((0,0,.40)); S.b.pose(B0,y,look=V((.3,-1.4,1.9)) if t>hit+.35 else R.lerp(top,ease(t,hit-.5,hit-.25)),hands=(R,L),palm=(f,V((0,0,-1))),lean=4,cheeks=.4)
    n=(f*.75+V((0,0,.5))-r*.25).normalized(); S.w.root.location=R+f*.036+V((0,0,.050)); up=V((0,0,1)); x=up.cross(n).normalized(); yy=n.cross(x); S.w.root.rotation_quaternion=Matrix((x,yy,n)).transposed().to_quaternion(); S.w.hand.rotation_euler=(0,0,-max(0,t-hit)*2*math.pi/10)
@F.shot(5*BT,'flat')
def oD(S,t):
    """both already down, the dust still hanging, and nobody says who was first"""
    common(S,t,True,watch=True); T=F_.tg+1.45+t*.55; a,b=both(S,T,land(H_,LH+V((.46,-.75,0))),land(F_,LF+V((-.36,-.85,0))),k=2); S.ds.at(T); S.ch.at(T); u=t/2.5; B0=V((.05,.62,0)); g=.5-.5*math.cos(max(0,t-.25)*2*math.pi/1.5)
    R=B0+V((-.20,-.12,.47)); S.b.pose(B0,-90,look=V(a).lerp(V(b),g)+V((0,-.1,.1)),lean=8,hands=(R,V((.30,.50,.20))),cheeks=.3)
    n=V((0,-.97,.25)).normalized(); S.w.root.location=R+V((0,-.036,.05)); x=V((0,0,1)).cross(n).normalized(); S.w.root.rotation_quaternion=Matrix((x,n.cross(x),n)).transposed().to_quaternion(); S.w.hand.rotation_euler=(0,0,-2.1)
    view((.05+.08*u,-2.95+.22*u,.95),(.05,.25,.34),50,t,.2,focus=(0,.2,.3),fstop=12)
@F.shot(5*BT,'flat')
def oE(S,t):
    """the teacher at the board"""
    common(S,t,True,board=True); teach(S,t,.5); view((.30-.05*t,-1.85,.80),(.05,.05,.66),52,t,.2,focus=(0,0,.65),fstop=8)
def turnto(c,A,B,u):
    """a point to look at that swings round from A to B at arm's length, so the head never snaps"""
    p,q=[((v.x-c.x,v.y-c.y),v.z) for v in (A,B)]; a,b=[math.atan2(x[0][1],x[0][0]) for x in (p,q)]; b-=2*math.pi*round((b-a)/(2*math.pi)); w=lerp(a,b,u); L=lerp(math.hypot(*p[0]),max(.35,math.hypot(*q[0])),u); return V((c.x+L*math.cos(w),c.y+L*math.sin(w),lerp(p[1],q[1],u)))
def teach(S,t,go,slow=1.):
    away(S,S.h); away(S,S.f); S.bd.location=(-.16,.20,0); S.bd.rotation_euler=(0,0,-4*D); u=cl((t-go)/(1.05*slow))**1.0; z=.16-.405*u*u
    for o,x in zip(S.dot,(-.22,-.22+.44*u)): o.location=(x,-.006,z)
    P=S.bd.matrix_basis@V((.22,-.10,.72-.245)); c=V((.40,-.06,0)); hit=ease(t,go+1.05*slow,go+1.05*slow+.14); R=c+V((-.16,-.06,.46)); S.b.pose(c,-104,look=turnto(c,V((.15,-1.5,.95)),P,ease(t,.05,.55)*(1-ease(t,go+1.25*slow,go+1.75*slow))),hands=(R.lerp(P+V((.05,-.03,.16-.0*hit)),ease(t,.2,.5)),None),lean=2+3*hit,cheeks=.5*hit)
# ---------------------------------------------------------------- the shared part
@F.shot(4*BT,'flat')
def go(S,t):
    """both falling, the fast one leaves to the right"""
    common(S,t,False,pet=True); T=.03+t*.30; a,b=both(S,T); u=t/2; e=a+V((-1.02+.1*u,-.62,.34-.10*u)); q=a+V((1.2,.22,-.10)); view(e,q,62,t,.35,focus=a,fstop=16); S.pet.location=a+V((5.2,2.6,-.55+1.3*u)); S.pet.rotation_quaternion=Euler((.35+.5*t,.2+.3*t,t*.6)).to_quaternion()
WIDE=lambda t: .55+t*1.15
@F.shot(4*BT,'flat')
def wide(S,t):
    """far away: a straight line and a curve"""
    common(S,t,False); T=WIDE(t); a,b=both(S,T,k=1); view((20,-88,70),(20,0,81),56,t,.1,focus=(20,0,80),fstop=16)
@F.shot(6*BT,'flat')
def board(S,t):
    """what school says"""
    common(S,t,True,board=True); teach(S,t,.35,1.25); view((.06+.05*t,-1.75,.80),(.05,.05,.66),52,t,.2,focus=(0,0,.65),fstop=8)
@F.shot(6*BT,'flat')
def air(S,t):
    """beside the fast one, the air pushing at it"""
    common(S,t,False); T=.55+t*.45; a,b=both(S,T); away(S,S.h); u=t/3; d=V(F_.k(T,F_.v)).normalized(); e=b+V((.42-.25*u,-1.5,.20)); view(e,b+d*.13+V((0,0,.05)),50,t,.4,focus=b,fstop=14)
GAP=F_.tg-H_.tg; LEAD=.25
def landT(t):
    """real time until they are close, then a quarter of it"""
    s=.50; t0=H_.tg-LEAD; e=LEAD+max(GAP,0)+.12; return t0+(t-s) if t<s else t0+(t-s)*.25 if t<s+e*4 else t0+e+(t-s-e*4)
@F.shot(7*BT,'flat')
def hit(S,t):
    """the last metres, side by side"""
    common(S,t,True); T=landT(t); a,b=both(S,T,land(H_,LH),land(F_,LF),k=2); S.ds.at(T); S.ch.at(T); k=ease(T,H_.tg-.02,H_.tg+.06); j=ease(T,F_.tg-.02,F_.tg+.06); S.b.pose((.10,2.1,0),-90,look=V((0,0,3)) if T<H_.tg-.1 else V(a).lerp(V(b),ease(T,H_.tg+.05,H_.tg+.12)),lean=-6-5*k*(1-j)+8*j,hands=(V((-.10,1.98,.34+.30*k)),V((.30,1.98,.34+.30*j))))
    u=ease(T,H_.tg-.2,F_.tg+.5); view((.05,-4.7+1.2*u,1.35-.2*u),(.05,0,1.95-.95*u),54,t,.25,focus=(0,0,1),fstop=16,hits=((.5+LEAD*4,.10),(.5+(LEAD+GAP)*4,.10)))
WT=.75            # the moment the two are compared at, seconds after the motors stopped
def whyof(T): return V(H_.pos(T))-V(F_.pos(T))+V((.60,.10,0))
@F.shot(5*BT,'flat')
def why(S,t):
    """the same moment of both falls put side by side, with the push of the air drawn on them"""
    common(S,t,False); T=WT+t*.03; a,b=both(S,T,of=whyof(WT+t*.03),smoke=False); u=t/2.5; m=V((a.x+.30,a.y,a.z+.10)); view(m+V((.10-.1*u,-1.75,.16)),m+V((0,.15,.04)),54,t,.15,focus=a,fstop=16)
@F.shot(3*BT,'flat')
def loop(S,t):
    """the bear's paw over the button again"""
    common(S,t,True,btn=True,watch=True); away(S,S.h); away(S,S.f); bearbtn(S,t,1.10); view((.46-.05*t,-1.08,.50),(-.02,.02,.43),46,t,.2,focus=(0,-.1,.45),fstop=6)
OPEN=[x.name for x in F.shots[:5]]; SHARED=[x.name for x in F.shots[5:]]
W_=os.path.join(os.path.dirname(os.path.abspath(__file__)),'words.py')
if os.path.exists(W_): exec(open(W_).read())
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in('sound','finish'): sys.path.insert(0,os.environ.get('SOUND_KIT','/mnt/project-files/shorts/sound_kit')); import kit,song; kit.attach(F,song)
    F.main()
