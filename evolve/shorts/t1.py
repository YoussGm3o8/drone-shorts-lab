import sys,os; _h=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[_h,os.path.expanduser("~/k21")]
from evo import *; F.name='t1'; F.out=F.out.replace('evo','t1') if F.out.endswith('evo') else F.out
QUAD=[(.078,.078,1),(-.078,-.078,1),(.078,-.078,-1),(-.078,.078,-1)]
@F.scene('b')
def b(S):
    beach(S); P=Parts(); p=sorted(gen(11),key=lambda p:-p['r']['d'])[0]; S.a=Drone(P,'a',p['m'],founder_color(3)); S.q=Drone(P,'q',QUAD,(.85,.85,.85,1)); S.c=[Crab(f'c{i}') for i in range(3)]; world.haze(5200,60,.6)
@F.shot(1,'b')
def s0(S,t): S.w.outputs[0].default_value=t; S.a.pose((0,1.0,UP),Quaternion((0,0,1),1.2),2); S.q.pose((.75,1.3,UP),Quaternion((0,0,1),1.8),1); [c.at((.25+.16*i,.62-.1*i,0),1.2-.8*i,i,i*.5,t) for i,c in enumerate(S.c)]; cam((.15,-.25,.42),(.35,1.1,.06),44,focus=1.35,fstop=5.6)
@F.shot(1,'b')
def s1(S,t): S.w.outputs[0].default_value=t; S.a.pose((0,4,2.2),Quaternion((0,0,1),1.57),50*t); S.q.pose((1,4.5,2.),Quaternion((0,0,1),1.57),50*t); [c.at((.25+.16*i,.62-.1*i,0),1.2-.8*i,i,i*.5,t) for i,c in enumerate(S.c)]; cam((-1.5,-2,1.7),(2,14,1.6),60)
F.main()
