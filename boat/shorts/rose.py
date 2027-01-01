"""The fishing boat ROSE, 9.6 m long. x forward, y left, z up, z=0 is the water line, the deck is at 1.10 m. The drone starts at PAD."""
import sys, os; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))]
from r21.film import *; from r21 import mats,geo,world; from r21.geo import Builder,empty; from r21.mats import mat,paint,flat,tint,new
DECK=1.10; PAD=(-2.55,0.,DECK)
FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
@mat
def hullr(): return paint('hullr',(.30,.018,.012),.34,coat=.35,wear=.35,dust=.12,scuff=.6,under=(.16,.07,.035),under_metal=0,size=3.,edge=0,dustc=(.45,.46,.46))
@mat
def hullw(): return paint('hullw',(.66,.67,.65),.38,coat=.2,wear=.35,dust=.10,scuff=.5,under=(.20,.09,.04),under_metal=0,size=2.5,edge=.004,dustc=(.35,.36,.36))
@mat
def hullb(): return paint('hullb',(.010,.016,.028),.5,wear=.3,dust=.1,scuff=.5,under=(.16,.07,.035),under_metal=0,size=3.,edge=0)
@mat
def deckw():
    """worn wet planks along the boat"""
    m,t=new('deckw'); tc=t('TexCoord').outputs['Object']; b=t('Brick',{'offset':.5},Vector=tc,Scale=1.,Mortar_Size=.006,Brick_Width=2.4,Row_Height=.14); w=t.img('wood_c.png',t.scale(tc,(.5,1.4,1)),False).outputs[0]; g=t.img('macro_c.png',t.scale(tc,(.23,.31,1),(.3,.1,0)),False); wet=t.ramp(t('SeparateColor',Color=g.outputs[0]).outputs[1],.42,.58); c=t.mix(w,(.34,.32,.30,1),.55,'MULTIPLY'); c=t.mix(c,(.012,.011,.010,1),t.m('MULTIPLY',b.outputs[1],.9)); c=t.mix(c,(.40,.40,.42,1),t.m('MULTIPLY',wet,.8),'MULTIPLY'); t.out(t.bsdf(Base_Color=c,Roughness=t.lerp(.75,.16,wet),Normal=t('Bump',Strength=.6,Distance=.006,Height=t.m('SUBTRACT',1,b.outputs[1])))); return m
@mat
def matc():
    """coir door mat"""
    m,t=new('matc'); tc=t('TexCoord').outputs['Object']; n=t('Noise',Vector=tc,Scale=420.,Detail=3.).outputs[0]; n2=t('Noise',Vector=tc,Scale=9.,Detail=3.).outputs[0]; c=t.mix((.33,.19,.075,1),(.60,.39,.18,1),n); c=t.mix(c,(.16,.10,.05,1),t.m('MULTIPLY',n2,.45)); t.out(t.bsdf(Base_Color=c,Roughness=.95,Normal=t('Bump',Strength=1.,Distance=.004,Height=n))); return m
@mat
def matk():
    m,t=new('matk'); tc=t('TexCoord').outputs['Object']; n=t('Noise',Vector=tc,Scale=420.,Detail=3.).outputs[0]; t.out(t.bsdf(Base_Color=t.mix((.006,.005,.005,1),(.035,.028,.022,1),n),Roughness=.95,Normal=t('Bump',Strength=1.,Distance=.004,Height=n))); return m
@mat
def ropem(): return paint('ropem',(.42,.33,.20),.9,wear=0,dust=.3,scuff=0,edge=0,size=.3)
@mat
def netg(): return paint('netg',(.05,.16,.12),.85,wear=0,dust=.2,scuff=.2,edge=0,size=.4)
@mat
def buoyr(): return paint('buoyr',(.85,.13,.02),.35,coat=.3,wear=.2,dust=.15,scuff=.5,edge=0,size=.5,under=(.3,.1,.05),under_metal=0)
@mat
def wglass(): 
    m,t=new('wglass'); p=t.bsdf(Base_Color=(.012,.016,.020),Roughness=.04); p.inputs['Specular IOR Level'].default_value=.9; p.inputs['Emission Color'].default_value=(1,.55,.22,1); p.inputs['Emission Strength'].default_value=.22; t.out(p); return m
@mat
def lampy(): return tint('lampy',(1,.72,.38),30)
L0,L1=-4.6,5.0
def half(x):      # half width at the deck
    u=(x-L0)/(L1-L0); return 1.62*(1-max(0,(u-.42)/.58)**2.3)*(.90+.10*min(1,u/.25))
def sheer(x): return DECK+.42+.75*max(0,(x+.5)/5.5)**1.8     # top of the side
def ring(x,o=0.):
    """one cross section, from the keel up to the rail, left side"""
    u=(x-L0)/(L1-L0); b=half(x)-o; zt=sheer(x); k=max(0,(u-.55)/.45); zk=-.75+.95*k**2.2; f=1-.62*k; P=[(0,zk),(.35*f,zk+.10),(.70*f,zk+.30),(.90*f+.0,.0*(1-k)+.30*k),(.97*f+.03*k,.42+.25*k),(1.0*(1-.25*k),.95+.3*k),(1.,zt)]; return [(x,b*y,z) for y,z in P]
def build(name='rose'):
    R=empty(name); B=Builder(); X=np.linspace(L0,L1,46); X[-1]=L1-.02; r=[ring(x) for x in X]; n=len(r[0])
    full=[p+[(a,-b,c) for a,b,c in p[-2:0:-1]] if False else p for p in r]
    from bisect import bisect
    fine=[]                                                  # smoother sections
    for p in r:
        y=np.array(p); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(y,axis=0),axis=1))]; from scipy.interpolate import PchipInterpolator as PI; s=np.linspace(0,d[-1],26); q=np.c_[np.full(26,p[0][0]),PI(d,y[:,1])(s),PI(d,y[:,2])(s)]; fine.append(q)
    F=np.array(fine)                                         # (sections, points, 3)
    def cut(p,lo,hi,n=12):
        """the part of one section between two heights"""
        z=p[:,2]; lo,hi=max(lo,z[0]),min(hi,z[-1]); hi=max(hi,lo+1e-4); q=np.linspace(lo,hi,n); return np.c_[np.full(n,p[0,0]),np.interp(q,z,p[:,1]),q]
    def hw(x,z):
        """real half width of the hull at x and height z"""
        u=float(np.clip(np.interp(x,X,np.arange(len(X))),0,len(X)-1.001)); i=int(u); a,b=(float(np.interp(z,F[j][:,2],F[j][:,1])) for j in (i,i+1)); return a+(b-a)*(u-i)
    for sg in (1,-1):
        for m,lo,hi in (('hullb',-9,.16),('hullw',.16,.25),('hullr',.25,9)):
            G=np.array([cut(p,lo,hi) for p in F])*np.array([1,sg,1]); v=G.reshape(-1,3); fs=[]
            for i in range(len(G)-1):
                if G[i,-1,2]-G[i,0,2]<.001 or G[i+1,-1,2]-G[i+1,0,2]<.001: continue
                for k in range(11): a,b,c,d=i*12+k,(i+1)*12+k,(i+1)*12+k+1,i*12+k+1; fs.append((a,b,c,d) if sg<0 else (d,c,b,a))
            B.add(m,v.tolist(),fs)
        # inside of the side, and the rail on top
        K=8; inn=[(x,sg*max(.0,hw(x,z)-.07),z) for x in X for z in np.linspace(DECK-.02,sheer(x),K)]; fs=[(i*K+k,i*K+k+1,(i+1)*K+k+1,(i+1)*K+k) for i in range(len(X)-1) for k in range(K-1)]; B.add('hullw',inn,[f if sg<0 else f[::-1] for f in fs])
        rl=[[(x,sg*(half(x)+.035),sheer(x)-.02),(x,sg*(half(x)+.035),sheer(x)+.045),(x,sg*(max(0,half(x)-.10)),sheer(x)+.045),(x,sg*(max(0,half(x)-.10)),sheer(x)-.02)] for x in X]; B.loft('hullw',rl)
        rz=lambda x:.98+.35*max(0,(x+.5)/5.5)**1.8
        rl=[[(x,sg*(hw(x,rz(x)+dz)+dy),rz(x)+dz) for dy,dz in ((-.01,0),(.045,.02),(.045,.07),(-.01,.09))] for x in X[:-2]]; B.loft('black',rl)
    t=F[0]; prof=[(L0,y,z) for _,y,z in t]+[(L0,-y,z) for _,y,z in t[::-1]]; B.add('hullr',prof,[tuple(range(len(prof)))]); B.box('hullw',(.12,half(L0)*2+.07,.065),(L0+.03,0,sheer(L0)+.012),bevel=.02); B.box('hullw',(.06,half(L0)*2-.1,.44),(L0+.07,0,DECK+.2))
    dk=[(x,max(.001,hw(x,DECK)-.06),DECK) for x in X]+[(x,-max(.001,hw(x,DECK)-.06),DECK) for x in X[::-1]]; B.add('deckw',dk,[tuple(range(len(dk)))[::-1]])
    # names: on both bows and on the stern
    side=hw
    for sg in (1,-1):
        for j,ch in enumerate('ROSE'):
            x=3.0+(1 if sg<0 else -1)*(j-1.5)*.36; z=1.46; y=side(x,z); dx=(side(x+.25,z)-side(x-.25,z))/.5; dz=(side(x,z+.12)-side(x,z-.12))/.24; e=V((1,sg*dx,0)).normalized()*(1 if sg<0 else -1); up=V((0,sg*dz,1)).normalized(); nn=e.cross(up).normalized(); up=nn.cross(e); q=Matrix((e,up,nn)).transposed(); B.text("hullw",ch,.42,tuple(V((x,sg*y,z))+nn*.012),q.to_quaternion(),h=.006,font=FB)
    B.text('hullw','ROSE',.40,(L0-.012,0,.78),(90,0,-90),h=.008,font=FB); B.build(name+'_hull',parent=R,smooth=40)
    # wheel house
    B=Builder(); x0,x1,w,h=.30,2.55,1.05,2.05
    with B.at((0,0,DECK)):
        S=lambda z,q=0.:[(x0-q,-w-q,z),(x1+q-.18*(z-1.)*(z>1.),-w-q,z),(x1+.22+q-.18*(z-1.)*(z>1.),-w*.62,z),(x1+.22+q-.18*(z-1.)*(z>1.),w*.62,z),(x1+q-.18*(z-1.)*(z>1.),w+q,z),(x0-q,w+q,z)]
        B.loft('hullw',[S(0),S(1.05)]); B.loft('wglass',[S(1.05,-.035),S(1.72,-.035)],caps=False); B.loft('hullw',[S(1.72),S(h)]); B.loft('hullr',[S(h,.10),S(h+.09,.13)]); B.loft('hullr',[S(.98,.012),S(1.05,.012)])
        for y in (-w+.035,w-.035):
            for x in (x0+.04,x0+.78,x0+1.50,x1-.10): B.box('hullw',(.09,.08,.70),(x,y,1.385),bevel=.012)
        for y in (-.62*w,-.21*w,.21*w,.62*w): B.box('hullw',(.08,.07,.70),(x1+.13,y,1.385),(0,-10,0),bevel=.01)
        for y in (-.98,-.32,.36,.98): B.box('hullw',(.08,.10,.70),(x0+.03,y,1.385),bevel=.01)
        B.box('hullr',(.05,.62,1.62),(x0-.012,.02,.83),bevel=.012); B.box('wglass',(.02,.36,.42),(x0-.045,.02,1.30)); B.cyl('steel',.022,.10,(x0-.07,-.20,.85),'y',10,.004)
        # life ring next to the door
        c=[(x0-.07,-.70+.27*math.cos(a),1.02+.27*math.sin(a)) for a in np.linspace(0,6.283,25)]; B.tube('buoyr',c,.062,10); [B.tube('hullw',c[i*6+1:i*6+4],.066,10) for i in range(4)]
        # roof: mast, radar, lamps, aerials
        B.cyl('hullw',.055,1.9,(1.0,0,h+1.0),seg=14,r2=.035); B.cyl('hullw',.03,1.1,(1.0,0,h+1.45),'y',10); B.cyl('hullw',.24,.16,(1.55,0,h+.36),seg=30,bevel=.05); B.cyl('steel',.05,.25,(1.55,0,h+.18),seg=12); B.box('hullw',(.10,1.0,.09),(1.0,0,h+1.02),(0,0,24),bevel=.03)
        for y in (.5,-.5): B.cyl('black',.004,1.5,(1.0,y,h+2.2),seg=6)
        B.cyl('lampy',.05,.09,(1.0,0,h+1.99),seg=14); B.cyl('ledr',.04,.07,(1.3,w+.06,h-.16),seg=10); B.cyl('ledg',.04,.07,(1.3,-w-.06,h-.16),seg=10)
        for y in (.55,-.55): B.box('black',(.12,.22,.16),(x0-.10,y,h+.20),(0,28,0),bevel=.02); B.box('lampy',(.012,.17,.11),(x0-.165,y,h+.165),(0,28,0))
        for y in (.9,-.9): B.tube('steel',[(x0+.1,y,h+.09),(x0+.1,y,h+.34),(x1-.3,y,h+.34),(x1-.3,y,h+.09)],.014,8)
    B.build(name+'_house',parent=R,smooth=30)
    # things on deck: crates, rope, net, fenders, bow rail
    B=Builder()
    with B.at((0,0,DECK)):
        for x,y,z,a in ((-.35,1.02,.15,4),(-.35,1.02,.45,-5),(-1.0,1.10,.15,-3)): B.box('buoyr' if z>.3 else 'netg',(.58,.40,.28),(x,y,z),(0,0,a),bevel=.025); B.box('black',(.50,.32,.02),(x,y,z+.135),(0,0,a))
        for k in range(5): c=[(-.55+(.30-.012*k)*math.cos(a),-1.02+(.30-.012*k)*math.sin(a),.035+.05*k) for a in np.linspace(0,6.283,21)]; B.tube('ropem',c,.026,7)
        r=np.random.default_rng(3); 
        for i in range(3): B.lathe('buoyr',[(.0,-.17),(.11,-.13),(.165,0),(.12,.12),(.045,.18),(.04,.25),(0,.25)],(-4.15+.02*i,(-1.0,.95,.62)[i],.18),'z',20,r=(20*i,70,0))
        B.cyl('steel',.07,.30,(-4.2,-.55,.15),seg=16,bevel=.02); B.cyl('steel',.07,.30,(-4.2,.30,.15),seg=16,bevel=.02)
    for sg in (1,-1):
        P=[(x,sg*max(.02,half(x)-.05),sheer(x)+.55) for x in np.linspace(2.4,4.9,7)]; B.tube('steel',[(2.2,sg*(half(2.2)-.05),sheer(2.2))]+P,.018,8)
        for x in (3.0,3.7,4.4): B.tube('steel',[(x,sg*(half(x)-.05),sheer(x)),(x,sg*(half(x)-.05),sheer(x)+.55)],.014,8)
        for x in (-3.3,-1.2): B.lathe('black',[(0,-.27),(.10,-.22),(.12,0),(.10,.22),(0,.27)],(x,sg*(half(x)+.17),.80),'z',16); B.tube('ropem',[(x,sg*(half(x)+.17),1.05),(x,sg*(half(x)+.03),sheer(x)+.05)],.012,6)
    B.build(name+'_bits',parent=R,smooth=40)
    # the door mat
    B=Builder(); W,D=1.10,.72; B.box('matc',(D,W,.022),(0,0,.011),bevel=.006); B.box('matk',(D-.06,.025,.004),(0,W/2-.05,.0225)); B.box('matk',(D-.06,.025,.004),(0,-W/2+.05,.0225)); B.box('matk',(.025,W-.075,.004),(D/2-.045,0,.0225)); B.box('matk',(.025,W-.075,.004),(-D/2+.045,0,.0225)); B.text('matk','HOME',.335,(-.0,0,.0235),(0,0,-90),h=.002,font=FB); o=B.build(name+'_mat',parent=R); o.location=PAD
    return R
@mat
def doorw():
    m,t=new('doorw'); tc=t('TexCoord').outputs['Object']; w=t.img('wood_c.png',t.scale(tc,(.45,1.3,1.3)),box=True).outputs[0]; c=t.mix(w,(.42,.27,.15,1),.6,'MULTIPLY'); p=t.bsdf(Base_Color=c,Roughness=.22); p.inputs['Coat Weight'].default_value=.4; t.out(p); return m
def door(name='door'):
    """an old panelled wooden door, lying flat"""
    B=Builder(); L,W=2.05,.88; B.box('doorw',(L,W,.036),(0,0,0),bevel=.004)
    for y in (-W/2+.055,0,W/2-.055): B.box('doorw',(L,.11,.05),(0,y,0),bevel=.006)
    for x in (-L/2+.06,-.28,.46,L/2-.06): B.box('doorw',(.12,W,.0502),(x,0,0),bevel=.006)
    for x in (-.62,.10,.71):
        for y in (-.215,.215): B.box('doorw',(.42 if x<.6 else .22,.22,.046),(x,y,0),bevel=.012)
    B.cyl('copper',.028,.05,(-.05,-W/2+.055,.045),seg=20,bevel=.01); B.cyl('copper',.036,.008,(-.05,-W/2+.055,.028),seg=20); return B.build(name,smooth=30)
