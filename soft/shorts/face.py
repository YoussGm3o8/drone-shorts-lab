"""The little picture in the corner: the bear watches every round and reacts. Same lengths as the shared shots of soft.py, drawn small, pasted in by softwords.py"""
import os,sys,math
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from r21.film import *; from r21 import post,world
import bk,fair as fr
from fair import V,D
F=Film('face',size=(360,400),exposure=-.15,spp=12); BT=14/30
@F.scene('face')
def face(S):
    world.sky((28,40),1.5,clouds='fair',sun_size=2.); B=fr.Builder(); n=14
    for i in range(n): B.box(('vr','vw')[i%2],(.04,.16,1.6),(-.55,(i-n/2+.5)*.16,.8),(0,0,0),bevel=.02)
    for i in range(7): B.cyl('bulbw',.022,.03,(-.50,(i-3)*.16,.70),'x',14,.008)
    B.build('back',smooth=40); fr.world.plane('fl',-3,3,-3,3,'pod',0); S.b=bk.Bear(1.,headset=True); S.b.root.rotation_mode='XYZ'
def go(S,t,**k):
    k={**dict(lean=4),**k}; bl=max(0,1-abs((t%1.9)-1.2)/.07); k['blink']=max(k.get('blink',0),bl); S.b.pose((0,0,0),0,**k); cam((.80,.02,.30),(0,0,.262),23,t=t,held=.1)
L=lambda z,y=.07,x=.085:V((x,y,z)); R=lambda z,y=.07,x=.085:V((x,-y,z))
@F.shot(4*BT,'face')
def r0(S,t): go(S,t,nod=-4+3*math.sin(t*2*math.pi/BT/2),turn=6,tilt=0)
@F.shot(6*BT,'face')
def r33(S,t): u=ease(t,.5,1.2); go(S,t,tilt=17*u+2*math.sin(t*5)*u,turn=5,nod=-2,lean=4+6*u)
@F.shot(6*BT,'face')
def r67(S,t): u=ease(t,.15,.5); q=math.sin(2*math.pi*4.3*t); go(S,t,turn=13*q*u,tilt=5*q*u,nod=2,lean=8,bob=.002*math.sin(2*math.pi*8.6*t)*u)
@F.shot(4*BT,'face')
def fold(S,t): u=ease(t,.45,.9); go(S,t,lean=4+9*u,nod=-3,hands=(R(.205,.060,.10+.03*u),L(.205,.060,.10+.03*u)),palm=(V((0,1,0)),V((0,-1,0))),reach=u)
@F.shot(4*BT,'face')
def why(S,t): u=ease(t,.1,.6); go(S,t,lean=13-4*u,tilt=-14*u,nod=-2,hands=(R(.205,.060,.13),L(.205,.060,.13)),palm=(V((0,1,0)),V((0,-1,0))),reach=1)
@F.shot(9*BT,'face')
def drop(S,t):
    a=ease(t,.0,.22); q=math.sin(2*math.pi*3.2*t); e=ease(t,3.95,4.15); m=a*(1-e); go(S,t,lean=9-17*a+10*e,turn=8*q*m,nod=-6*a+10*e,tilt=3*q*m,bob=.014*abs(math.sin(2*math.pi*1.07*t))*m,hands=(R(.345-.02*q*m,.085,.02),L(.345+.02*q*m,.085,.02)),palm=(V((0,1,0)),V((0,-1,0))),reach=a)
if __name__=='__main__': F.main()
