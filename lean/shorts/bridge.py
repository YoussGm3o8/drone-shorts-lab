"""A steel railway bridge over a river on a clear morning. The track runs along +y, rails at z about .2."""
from trainkit import *
import trainkit as tk
WX,TOP,PAN,Y0,Y1,WZ,RC=3.15,6.9,6.,-174,246,-13.,40.
@mat
def bsteel(): return mats.paint('bsteel',(.052,.135,.115),.5,wear=.55,dust=.35,scuff=.5,under=(.23,.085,.03),under_metal=0,edge=0,size=2.2)
@mat
def bsteel2(): return mats.paint('bsteel2',(.06,.15,.125),.5,wear=.75,dust=.5,scuff=.5,under=(.23,.085,.03),under_metal=0,edge=0,size=1.4)
@mat
def pierm(): return places.wallm('pierm','concrete',(.86,.80,.70))
def ibeam(B,m,a,b,w=.30,h=.34,t=.035,up=(1,0,0)):
    """an I beam from a to b. up = the way its web faces"""
    a,b,u=V(a),V(b),V(up); d=(b-a); L=d.length; d/=L; u=(u-d*u.dot(d)).normalized(); s=d.cross(u)
    def bx(cu,cs,du,ds):
        v=[a+d*(L*k)+u*(cu+i*du/2)+s*(cs+j*ds/2) for k in (0,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]; B.add(m,[tuple(q) for q in v],[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
    bx(0,h/2-t/2,w,t); bx(0,-h/2+t/2,w,t); bx(0,0,t*.7,h-2*t)
def truss(y0=Y0,y1=Y1):
    n=int((y1-y0)/PAN); lo,hi=-.35,TOP; B=Builder()
    for s in (-1,1):
        x=s*WX
        ibeam(B,'bsteel',(x,y0,lo),(x,y1,lo),.34,.60,.05); ibeam(B,'bsteel',(x,y0,hi),(x,y1,hi),.34,.46,.05)
        for i in range(n+1):
            y=y0+i*PAN; ibeam(B,'bsteel',(x,y,lo),(x,y,hi),.26,.26,.03)
            for z in (lo+.12,hi-.12): B.box('bsteel2',(.05,1.05,.80),(x-s*.19,y,z),bevel=0); [B.cyl('bsteel2',.022,.03,(x-s*.225,y+a,z+b),'x',8) for a in (-.42,-.21,0,.21,.42) for b in (-.28,.28)]
            if i<n:
                a,b=((lo,hi),(hi,lo))[i%2]; ibeam(B,'bsteel',(x,y,a),(x,y+PAN,b),.24,.28,.03)
        for z in (.75,1.25): B.tube('steelg',[(s*(WX-.32),y0,z),(s*(WX-.32),y1,z)],.022,6)          # hand rails
        for i in range(2*n): B.box('steelg',(.05,.05,1.3),(s*(WX-.32),y0+i*PAN/2+.8,.6))
    for i in range(n+1):
        y=y0+i*PAN; ibeam(B,'bsteel',(-WX,y,hi+.05),(WX,y,hi+.05),.2,.30,.03,(0,1,0)); ibeam(B,'bsteel',(-WX,y,-.75),(WX,y,-.75),.3,.7,.04,(0,1,0))
        for s in (-1,1): ibeam(B,'bsteel',(s*WX,y,hi-1.25),(s*(WX-1.35),y,hi-.05),.12,.14,.02,(0,1,0))
        if i<n and i%2==0: ibeam(B,'bsteel',(-WX,y,hi+.05),(WX,y+PAN*2,hi+.05),.12,.12,.02,(0,0,1))
    B.build('truss',smooth=20)
    B=Builder(); B.box('bsteel2',(2*WX-.5,y1-y0,.12),(0,(y0+y1)/2,-.42)); [B.box('bsteel2',(.10,y1-y0,.42),(s*2.36,(y0+y1)/2,-.16)) for s in (-1,1)]; [B.box('grate',(.42,y1-y0,.04),(s*(WX-.55),(y0+y1)/2,-.03)) for s in (-1,1)]
    for y in (-110,-50,10,70,130,190):
        zt=-1.12; zb=WZ-3; B.loft('pierm',[[(sx*(4.6+k*.5),y+sy*(1.25+k*.5),z) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))] for z,k in ((zb,1),(zt-1.,0))]); B.box('pierm',(10.2,3.3,.95),(0,y,zt-.5),bevel=.06)
    B.build('deck',smooth=20)
@mat
def grate(): return mats.paint('grate',(.13,.12,.11),.6,metal=.6,wear=.6,dust=.5,scuff=.6,edge=0,size=.6)
def hgt(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float); s=lambda v,a,b:(lambda u:u*u*(3-2*u))(np.clip((v-a)/(b-a),0,1)); r=RC+18*np.sin(x*.006)+6*np.sin(x*.021+1); d=np.abs(y-r)
    w=1.6*np.sin(x*.043+1.7)*np.sin(y*.037)+.8*np.sin(x*.11)*np.sin(y*.093+2); z=WZ-3+12.*s(d,82,150)+5*s(d,150,420)+w*s(d,95,150); em=-.55-np.maximum(np.abs(x)-4,0)*.62
    return np.where((y<Y0+30)|(y>Y1-30),np.maximum(z,em),z)
def land(near=False):
    X=np.unique(np.r_[-np.geomspace(70,1500,34),np.arange(-70,71,2.),np.geomspace(70,1500,34)]); Y=np.unique(np.r_[RC-np.geomspace(260,1500,26),np.arange(RC-260,RC+261,2.6),RC+np.geomspace(260,1500,26)]); GX,GY=np.meshgrid(X,Y); i=np.arange(X.size*Y.size).reshape(Y.size,X.size); f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
    obj('land',mesh('land',np.c_[GX.ravel(),GY.ravel(),hgt(GX,GY).ravel()],f,mats.ground('field','dirt',tint=(.30,.46,.17)),smooth=1))
    r=np.random.default_rng(8); m=5200; x=r.uniform(-420,420,m); y=RC+r.uniform(84,430,m)*r.choice([-1,1],m); k=(np.abs(x)>13)&(hgt(x,y)>WZ+1.2)&(r.random(m)<.55); P=np.c_[x,y,hgt(x,y)-.1][k]; world.trees('tr',P,(7,14),kinds=5,seed=3,leaves=5200,leaf=.42)
def setup(S,sun=(52,33),haze=2300):
    S.sun=world.sky(sun,clouds='fair'); truss(); rails(Y0,Y1); stones(Y0,Y1,46000,2.28); world.plane('bed',-2.32,2.32,Y0,Y1,mats.ground('tfl','rock',tint=(.66,.60,.53),scale=.25),-.05)
    S.w=places.Water(wave=.10,wind=35,size=1500,near=(0,RC),fine=.42,rad=90,color=(.012,.045,.045),n=36); S.w.o.location.z=WZ; land(); places.hills(color=(.05,.072,.045),R1=1500,h=120); world.haze(haze)
