"""Two short shots that use most of the kit. Copy this file to start a short.
   python example.py still 0.7,2.8      look at single moments (about 12 s each)
   python example.py render && python example.py finish     the mp4"""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from r21.film import *; from r21 import fx,places,old
F=Film('example',exposure=1.3); T=Track('example/flight.json'); T0=66.0        # T0: moment of the flight log where shot 1 begins
@F.scene('storm')
def b(S):
    places.airstrip(sun=(150,40),clouds='storm',wet=.6,sun_e=.4); S.q=craft.quad(); S.c=old.load('models/car.json'); S.rain=fx.Fall('rain')
    tt=np.linspace(0,2,60); S.car=lambda t:(-9*t+3.4*t*t if t<1.32 else -5.95); P=[(S.car(t)+3.5,1.6,0) for t in tt]; S.m=[fx.Marks(f'm{i}',[(p[0]+.33,p[1]+y,0) for p in P if p][:40],tt[:40],width=.075,dark=.9) for i,y in enumerate((-.22,.22))]
    S.sp=fx.spray(); S.ms=fx.Dust('mist',(.75,.78,.82),dens=.6)
    for t in np.arange(0,1.2,.05):
        x=S.car(t)+3.5; v=9-6.8*t; [S.sp.add(t,(x+.3,1.6+y,.03),(-v*.45,np.sign(y)*1.6,1.5),1.0,14,(.003,.012)) for y in (-.25,.25)]; S.ms.add(t,(x+.35,1.6,.08),(-v*.4,0,.5),n=2,spread=.4,size=(.08,.45),life=(.3,.8),a=.25)
    world.haze(260)
@F.shot(1.2,'storm',exposure=2.6)
def skid(S,t):
    p=T.pos(T0+t)-T.pos(T0); S.q.pose((p.x*.25,3.4+p.y*.25,.95+p.z*.2),T.quat(T0+t),[c*55*2*math.pi*t for c in S.q.cw]); x=S.car(t)+3.5
    S.c.pose((x,1.6,.0),Euler((0,.05*(1-t/1.3),math.pi)).to_quaternion()); [m.at(t) for m in S.m]; S.sp.at(t); S.ms.at(t); cam((-3.2,-.9,.42),(x*.6-.9,1.8,.55),58,focus=(x,1.6,.2),fstop=4,t=t,held=1.2); S.rain.at(t)
@F.scene('sea')
def b2(S):
    S.w=places.sea(); S.b=old.load('models/workboat.json','boat'); S.sp=fx.spray(); S.ms=fx.Dust('mist',(.85,.88,.9),dens=.8)
    for t in np.arange(-.6,1.2,.04):
        for y in (-1,1): S.sp.add(t,(.9+3*t,3+y*.35,.12),(1.6,y*2.0,1.9),.8,18,(.004,.018)); S.ms.add(t,(.9+3*t,3+y*.4,.15),(1.2,y*1.6,1.0),n=2,spread=.5,size=(.12,.8),life=(.3,.9),a=.16)
    world.haze(2500)
@F.shot(1.2,'sea',exposure=.9)
def boat(S,t):
    S.w.at(t); x=3*t; z=S.w.h(x,3,t); pit=(S.w.h(x-1,3,t)-S.w.h(x+1,3,t))/2; S.b.pose((x,3,z+.18),Euler((.05*math.sin(5*t),pit*.7-.08,0)).to_quaternion()); S.sp.at(t); S.ms.at(t); cam((x+3.0,-.6,.75),(x,3,.6),50,focus=(x+.5,3,.5),fstop=4,t=t,held=1)
F.text(0,1.2,'Too *fast*\nfor the rain?',hook=True); F.text(1.3,2.4,'Now on *water*'); F.number(.1,1.2,lambda t:f'{max(0,9-6.8*t)*3.6:.0f}','km/h')
def snd(m):
    ts=np.linspace(0,2.4,240); m.rain(.2); m.motors(ts,np.tile(55+4*np.sin(ts*9),(4,1)).T,.4); m.hit('splash',.05,.5); m.hit('splash',1.25,.7); m.whoosh(1.2,.4); m.music(1.2,mood='tense',end=2.3)
F.sound=snd
if __name__=='__main__': F.main()
