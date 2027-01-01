"""What happens if you grab a flying drone? 18.7 s, five openings. The flight comes out of ArduCopter 4.7.3's simulator (flight/). Things: ringside.py, the bear: bk.py
The film holds every opening (oA..oE) and the shared part. python grab.py still/sheet/make, then versions.py joins five films."""
import os,sys,math,cv2
from r21.film import *; from r21 import post,world
import bk,ringside as rs
from ringside import V,Quaternion,Matrix,D,cl,ease,lerp,show,Flight,spun,MOT,PZ,CX
F=Film('grab',exposure=-.1,spp=8); BT=14/30          # one beat of the song, 128.6 a minute
K=1.75; HZ=.29; GRAB,TIP,GO=58.490,60.998,64.380; FLY=Flight('fp',64.3,(0,0,HZ))
VIEW=[None]
def view(e,a,fov,t=0.,held=.12,**k): VIEW[0]=(V(e),V(a),fov,t,held); cam(e,a,fov,t=t,held=held,**k)
@F.scene('ring')
def ring(S):
    rs.hall(); S.d=rs.drone(); S.b=bk.Bear(K,gloves=True,belt=True); S.b.root.rotation_mode='XYZ'; [setattr(p,'scale',(.84,.84,.84)) for _,_,p in S.b.arm]; world.haze(26,3.,.80,skip=('bulb','bulbc','phone'),color=(.012,.015,.026))
def dpose(S,p,q,a): S.d.pose(p,q,a); [show(o,True) for o in S.d.disc]
GX=.050; GZ=-.060                                    # the gloves cup its belly, below the propellers
def holds(p,q,dx=GX,dz=GZ,y=.020): return [p+q@V((s*dx,y,dz)) for s in (-1,1)]
def bear(S,p,q,t,grip=1.,strain=0.,pos=(0,.29,0),free=None,yaw=-90,lean=5.,look=None,**k):
    """grip: 1 holds the drone at p, q. strain: how hard it has to work, 0..1. free: where the gloves go when they let go"""
    H=holds(p,q); u=q@V((0,0,1)); w=strain*(math.sin(t*37)+.7*math.sin(t*29+1))*.55; PA=[u.lerp(V((s*.8,0,.6)),1-grip).normalized() for s in (1,-1)]
    if free: H=[f.lerp(h,grip) for f,h in zip(map(V,free),H)]
    k.setdefault('tilt',0.); k['blink']=max(k.get('blink',0.),.42*cl(strain)); k['tilt']+=.8*w; show(S.b.root,True); S.b.pose(V(pos)+V((.0012*w,0,0)),yaw,lean=lean+.5*w,look=p+V((0,0,-.02)) if look is None else look,hands=H,palm=PA,cheeks=strain*.8,**k)
def fall(S,a,x=0.,y=.29):
    """the whole bear goes over backwards, a: degrees"""
    r=S.b.root; r.rotation_euler=(0,-a*D,-90*D); r.location=(x,y+.07*math.sin(a*D),.095*math.sin(a*D))
# ---------------------------------------------------------------- five openings, four beats each
HOOK=61.40; CA=((.24,-1.06,.41),(.0,.06,.372),43)
def hookcam(t,**k): u=ease(t,0,1.9); e,a,f=map(lambda x:V(x) if hasattr(x,'__len__') else x,CA); view(e.lerp(a,.10*u),a,f,t,.22,fstop=8,**k)
@F.shot(4*BT,'ring')
def oA(S,t): p,q=FLY(HOOK+t); dpose(S,p,q,spun(t)); bear(S,p,q,t,strain=ease(t,-.6,1.4),lean=5+3*ease(t,.3,1.8)); hookcam(t,focus=p)
B0=64.36; BR=.42
@F.shot(4*BT,'ring')
def oB(S,t):
    T=B0+BR*t; u=T-GO; p,q=FLY(T); dpose(S,p,q,spun(t)); g=1-ease(u,-.02,.06); k=ease(u,.0,.30)
    bear(S,p if g>0 else V((0,0,HZ)),q if g>0 else Quaternion(),t,grip=g,strain=0,free=((-.20,.06,.42),(.20,.06,.42)),look=p,lean=lerp(6,-14,k)); fall(S,46*ease(u,.10,.80)); view((1.55,-.50,.30),V((.12,.08,.30)).lerp(p,.35),52,t,.3,focus=p.lerp(V((0,0,HZ)),.3),fstop=11)
@F.shot(4*BT,'ring')
def oC(S,t): T=61.55+t*1.0; p,q=FLY(T); dpose(S,p,q,spun(t)); bear(S,p,q,t,strain=ease(t,-.5,1.5)); u=t/1.87; view((-.18+.05*u,-.70,.36),(.0,.02,.285),39,t,.14,focus=p,fstop=7)
@F.shot(4*BT,'ring')
def oD(S,t):
    p0=V((.42,-.0,.37)); p,q=FLY(57.0+t); p=p0+(p-V((0,0,HZ)))*.6+V((-.05*ease(t,.2,1.7),0,0)); q=Quaternion((0,0,1),180*D)@q; dpose(S,p,q,spun(t)); b=.012*abs(math.sin(math.pi*t/BT)); G=[V((.165,-.055,.30+b)),V((.150,.060,.31+b))]
    show(S.b.root,True); S.b.pose((-.03,0,0),0,lean=9+3*ease(t,.3,1.6),look=p,hands=G,palm=((.6,0,.8),(.6,0,.8)),bob=b-.01,nod=6); u=t/1.87; view((.16+.06*u,-1.50+.12*u,.36),(.185,.0,.335),45,t,.2,focus=(.25,-.03,.35),fstop=8)
@F.shot(4*BT,'ring')
def oE(S,t):
    p,q=FLY(59.2+t); dpose(S,p,q,spun(t)); k=ease(t,.55,.85); L_=V((.0,-1.2,.45)).lerp(p,1-k); bear(S,p,q,t,look=L_,tilt=10*ease(t,.75,1.1),blink=float(1.22<t<1.32),lean=2); u=t/1.87; view((-.42+.08*u,-1.10,.44),(-.0,.06,.325),42,t,.16,focus=p,fstop=7)
# ---------------------------------------------------------------- the part they share
@F.shot(6*BT,'ring')
def level(S,t):
    p,q=FLY(58.0+t); dpose(S,p,q,spun(t)); g=ease(t,.12,.46); a=ease(t,1.45,1.8)*(1-ease(t,2.45,2.75)); fr=((-.19,.06,.24),(.19,.06,.24)); lk=p.lerp(V((-1.0,-1.1,.52)),a); bear(S,p,q,t,grip=g,free=fr,look=lk,lean=4,blink=float(1.95<t<2.05),nod=5*math.sin(math.pi*t/BT)*a); u=t/2.8; view((.34-.14*u,-1.06,.42),(0,.06,.33),43,t,.2,focus=p,fstop=8)
def tiltT(t): return 60.80+t*.62
@F.shot(4*BT,'ring')
def tilt(S,t): T=tiltT(t); p,q=FLY(T); dpose(S,p,q,spun(t)); s=ease(T,61.05,61.5); bear(S,p,q,t,strain=.45*s,lean=4+3*s); view(*tiltcam(t),focus=p,fstop=8)
def tiltcam(t): u=t/1.87; return (-.46+.06*u,-.86,.25),(0,.03,.315),42,t,.18
@F.shot(6*BT,'ring')
def same(S,t): T=61.57+t; p,q=FLY(T); dpose(S,p,q,spun(t)); s=ease(t,.0,1.7); bear(S,p,q,t,strain=.4+.75*s,lean=6+4*s,bob=-.004*s); u=t/2.8; view((-.28+.10*u,-1.04+.13*u,.31),(0,.06,.335),44,t,.2,focus=p,fstop=8)
def whycam(t): u=t/1.87; return (.05-.05*u,-.62,.33),(0,.0,.315),36,t,.12
@F.shot(4*BT,'ring')
def why(S,t): p,q=FLY(63.2+t*.5); dpose(S,p,q,spun(t)); bear(S,p,q,t,strain=.9,lean=8); view(*whycam(t),focus=p,fstop=5.6)
def topcam(t): u=t/1.87; return (.0,-.47+.03*u,1.0-.03*u),(0,-.045,.29),38,t,.12
@F.shot(4*BT,'ring')
def motors(S,t): p,q=FLY(63.2+t*.5); dpose(S,p,q,spun(t)); bear(S,p,q,t,strain=.9,lean=6); view(*topcam(t),focus=p,fstop=9)
@F.shot(4*BT,'ring')
def letgo(S,t):
    p,q=FLY(62.5+t); p=p; dpose(S,p,q,spun(t)); a=ease(t,.45,.7)*(1-ease(t,1.25,1.45)); C=V((.10,-.9,.47)); bear(S,p,q,t,strain=1.,lean=8,look=p.lerp(C,a),blink=float(.95<t<1.03)); u=ease(t,0,1.87); view((.22-.05*u,-.74+.20*u,.36),(0,.08,.385+.03*u),40,t,.2,focus=(0,.12,.42),fstop=6)
D0=GO-.03
def dropcam(t):
    u=t+D0-GO; p=FLY(D0+t)[0]; z=ease(u,.35,1.4); y=ease(u,1.7,2.8); return V((2.42,-.50,.36)).lerp(V((2.42,-.56,.44)),y),V((.25,.20+.05*ease(u,.08,.4),.27)).lerp(V((1.1,.12,.30)),z*(1-y)).lerp(p,.25+.35*ease(u,.5,1.2)),lerp(lerp(lerp(29,38,ease(u,.08,.4)),60,ease(u,.6,1.35)),40,y),t,.4
@F.shot(6*BT,'ring')
def drop(S,t):
    T=D0+t; u=T-GO; p,q=FLY(T); dpose(S,p,q,spun(t)); g=1-ease(u,-.01,.07); k=ease(u,.0,.22); f=ease(u,.10,.62); a=88*f**1.5-5*math.sin(math.pi*cl((u-.62)/.22)); fr=(V((-.21,.06,.43)),V((.21,.06,.43)))
    bear(S,p if g>0 else V((0,0,HZ)),q if g>0 else Quaternion(),t,grip=g,free=fr,look=p,lean=lerp(8,-12,k)); fall(S,a); view(*dropcam(t),focus=p,fstop=11,hits=((GO-D0+.62,.10),))
@F.shot(2*BT,'ring')
def loop(S,t):
    w=2*BT; g=ease(t,.02,.30); T=lerp(59.5,60.9,cl(t/.30)) if t<.30 else 60.9+(t-.30)*(HOOK-60.9)/(w-.30); p,q=FLY(T); o=1-ease(t,-.3,.30); p=p+V((.10*o,-.02*o,.015*o)); dpose(S,p,q,spun(t)); bear(S,p,q,t-w,grip=g,free=((-.19,.06,.24),(.19,.06,.24)),strain=ease(t-w,-.6,1.4),lean=5); hookcam(t-w,focus=p)
OPEN=[x.name for x in F.shots[:5]]; SHARED=[x.name for x in F.shots[5:]]
f_=os.path.join(os.path.dirname(os.path.abspath(__file__)),'grabwords.py')
if os.path.exists(f_): exec(open(f_).read())
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in('sound','finish'): sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound'))); import kit,grab_song; kit.attach(F,grab_song)
    F.main()
