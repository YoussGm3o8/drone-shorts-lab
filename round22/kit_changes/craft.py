"""Vehicles. Each returns an object with .root (empty) and .pose(pos, quat, ...). Real sizes in metres, x forward, y left, z up (same as the exported tracks)."""
import bpy, math, numpy as np
from mathutils import Vector as V, Quaternion, Euler
from .geo import Builder, obj, empty, mesh
from . import mats
from .mats import mat, new
@mat
def prop_m(): return mats.paint('prop_m',(.030,.030,.032),.35,wear=.5,dust=.12,scuff=.8,under=(.22,.22,.22),under_metal=0,size=.3,edge=.0008)
@mat
def prop_o(): return mats.paint('prop_o',(.78,.20,.03),.35,wear=.5,dust=.12,scuff=.8,under=(.3,.12,.05),under_metal=0,size=.3,edge=.0008)
@mat
def lipo(): return mats.paint('lipo',(.03,.05,.16),.35,wear=.3,dust=.3,scuff=.7,under=(.3,.3,.3),under_metal=0,size=.25,edge=.001)
@mat
def armo(): return mats.paint('armo',(.80,.10,.012),.30,coat=.35,wear=.4,dust=.22,scuff=.5,under=(.14,.13,.12),under_metal=0,size=.35,edge=.0011)
@mat
def batyel(): return mats.paint('batyel',(.86,.50,.01),.34,coat=.2,wear=.3,dust=.18,scuff=.6,under=(.3,.3,.3),under_metal=0,size=.25,edge=.001)
@mat
def strap(): return mats.paint('strap',(.012,.012,.012),.9,wear=0,dust=.4,scuff=.1,edge=0)
@mat
def label(): return mats.paint('label',(.80,.79,.74),.55,wear=.3,dust=.25,scuff=.7,size=.2,edge=0)
@mat
def pcb(): return mats.flat('pcb',(.01,.05,.025),.4)
@mat
def xt60(): return mats.paint('xt60',(.80,.50,.02),.4,wear=.2,dust=.2,scuff=.4,size=.1,edge=0)
@mat
def wirer(): return mats.flat('wirer',(.35,.012,.01),.42)
@mat
def wireb(): return mats.flat('wireb',(.012,.012,.012),.42)
def prop(B,R,mat,cw=1,blades=2,tip=None,pitch=.55):
    """real twisted blades. pitch = metres per turn / diameter"""
    N=18
    for b in range(blades):
        a0=2*math.pi*b/blades; rings=[]
        for i in range(N+1):
            u=i/N; r=R*(.07+.93*u); ch=R*(.085+.19*math.sin(math.pi*min(1,u*1.05+.12)**.75)*(1-u*.42)); ch*= (1 if u<.93 else math.sqrt(max(0.02,1-((u-.93)/.07)**2))); th=ch*(.16-.09*u); be=min(1.0,math.atan2(pitch*2*R,2*math.pi*r)); sw=-.10*R*max(0,u-.5)**1.6; ring=[]
            for k in range(12):
                q=2*math.pi*k/12; x=ch*.5*math.cos(q); z=th*.5*math.sin(q)*(1.25 if math.sin(q)>0 else .6)*(1+.5*math.cos(q)); x2=x*math.cos(be)-z*math.sin(be); z2=x*math.sin(be)+z*math.cos(be); ring.append((r,cw*(x2+sw),z2+R*.02*u*u))
            rings.append(ring)
        c,s=math.cos(a0),math.sin(a0); T=lambda p:(p[0]*c-p[1]*s,p[0]*s+p[1]*c,p[2]); rings=[[T(p) for p in q] for q in rings]
        k=N-4 if tip else N; B.loft(mat,rings[:k+1]); 
        if tip: B.loft(tip,rings[k:])
    B.cyl(mat,R*.095,R*.075,seg=24,bevel=R*.012)
class Craft:
    def __init__(s,root): s.root=root; s.parts={}; root.rotation_mode='QUATERNION'; s.spin=[]
    def pose(s,pos,q,spins=None):
        s.root.location=pos; s.root.rotation_quaternion=q if isinstance(q,Quaternion) else Quaternion(q)
        if spins is not None:
            for o,a in zip(s.spin,spins): o.rotation_euler=(0,0,a)
def quad(name='quad',arm=.25,prop_r=.14,accent='orange',battery=True,cam=True,gps=True,n=4,cut=(),blades=2,armc='carbon',bat='lipo',straps=True,tip='prop_o',plates='carbon'):
    """carbon X quad, about 2 kg. arm = centre to motor. Motors numbered like ArduPilot (1 front right, 2 back left, 3 front left, 4 back right). cut: propeller numbers left out"""
    root=empty(name); C=Craft(root); B=Builder(); k=arm/.25
    ang=[-45,135,45,-135] if n==4 else [-90+0,90,-30+0,150,30,-150][:n]; cw=[1,1,-1,-1] if n==4 else [-1,1,-1,1,1,-1]
    with B.at(k=k):
        # body: two plates on standoffs
        o=[(.105,.030),(.085,.046),(.040,.040),(.0,.034),(-.040,.040),(-.085,.046),(-.105,.030)]; o=o+[(x,-y) for x,y in o[::-1]]
        B.plate('carbon',o,.0024,(0,0,.0),bevel=.0004,holes=[(.07,0,.008),(-.07,0,.008),(.03,.02,.004),(-.03,.02,.004),(.03,-.02,.004),(-.03,-.02,.004)]); B.plate('carbon',o,.0024,(0,0,-.0085),bevel=.0004); B.plate('carbon',[(x*.92,y*.86) for x,y in o],.002,(0,0,.034),bevel=.0004,holes=[(0,0,.012),(.05,0,.007),(-.05,0,.007)])
        for x in (.085,.036,-.036,-.085):
            for y in (.031,-.031):
                B.cyl(accent,.0028,.032,(x,y,.0175),seg=6,bevel=.0004); B.cyl('steel',.0028,.0022,(x,y,.0362),seg=12,bevel=.0006); B.cyl('black',.0014,.0004,(x,y,.0374),seg=6); B.cyl('steel',.0028,.002,(x,y,-.0106),seg=12,bevel=.0005)
        for i,(a,d) in enumerate(zip(ang,cw)):
            with B.at(r=(0,0,a)):
                L=.25; B.box(armc,(L-.03,.019 if armc!='carbon' else .017,.0066),(L/2+.018,0,-.0042),bevel=.0011); B.plate(armc,[(L+.023*math.cos(t),.023*math.sin(t)) for t in np.linspace(-2.6,2.6,22)]+[(L-.055,.0085),(L-.055,-.0085)],.0064,(0,0,-.0042),bevel=.0009)
                # speed controller, taped to the arm, and its three wires
                B.box('pcb',(.040,.015,.0045),(.135,0,.0018),bevel=.001); B.box('strap',(.012,.0186,.0146),(.135,0,-.003),bevel=.002); B.box('strap',(.006,.0184,.0124),(.19,0,-.0035),bevel=.002)
                for w in (-1,0,1): B.tube('wireb',[(.153,w*.0036,.0025),(.178,w*.0045,.0035),(.205,w*.0042,.0015),(L-.019,w*.0040,.0022)],.00105,6)
                B.tube('wirer',[(.116,.003,.002),(.09,.004,.004),(.06,.003,.0075),(.035,.002,.010)],.0015,6); B.tube('wireb',[(.116,-.003,.002),(.09,-.004,.004),(.06,-.003,.0075),(.035,-.002,.010)],.0015,6)
                # motor: mount, copper windings behind the slots, bell
                B.cyl('alu',.0152,.005,(L,0,.0016),seg=36,bevel=.0008)
                for t in range(12): q=t*math.pi/6; B.box('copper',(.0055,.0042,.0095),(L+.0092*math.cos(q),.0092*math.sin(q),.0092),(0,0,30*t),bevel=.0012)
                B.cyl('steel',.0145,.0006,(L,0,.0142),seg=36)
                for sx,sy in ((.011,.0),(-.011,0),(0,.011),(0,-.011)): B.cyl('steel',.0021,.0016,(L+sx,sy,-.0082),seg=10,bevel=.0004)
                B.box('ledg' if abs(a)>90 else 'ledr',(.004,.010,.0022),(L-.030,0,-.0088),bevel=.0006)
                # leg
                B.tube('carbon',[(L-.018,0,-.007),(L-.012,0,-.045),(L-.002,0,-.082)],.0036,8); B.tube('rubber',[(L-.006,0,-.070),(L-.002,0,-.084)],.0062,10)
        # flight controller, receiver, antennas
        B.box('black',(.050,.036,.012),(-.002,0,.0085),bevel=.002); B.text('label','CUBE',.009,(-.002,0,.0147),(0,0,-90)); B.box('pcb',(.026,.018,.004),(-.060,.0,.006),bevel=.0006)
        for y in (1,-1): B.tube('wireb',[(-.085,y*.012,.004),(-.115,y*.030,.004),(-.150,y*.052,.012)],.0011,6); B.tube('wirer',[(.02,y*.013,.008),(.035,y*.026,.012),(.055,y*.022,.006)],.0010,6); B.tube('wireb',[(.02,y*.009,.008),(.042,y*.020,.016),(.062,y*.010,.012)],.0010,6)
        if gps:
            B.cyl('carbon',.0035,.060,(-.080,0,.064),seg=12); B.cyl('black',.0285,.012,(-.080,0,.100),seg=40,bevel=.004); B.cyl('label',.0125,.0006,(-.080,0,.1062),seg=30); B.box(accent,(.012,.004,.0007),(-.066,0,.1064)); B.cyl('steel',.0062,.004,(-.080,0,.037),seg=16,bevel=.001)
        if cam:
            with B.at((.117,0,.016),(0,8,0)): B.box(accent,(.004,.044,.030),(-.010,0,0),bevel=.001); B.box('black',(.026,.028,.026),(.004,0,0),bevel=.003); B.cyl('black',.0105,.012,(.022,0,0),'x',28,.0012); B.cyl('lens',.0085,.002,(.0282,0,0),'x',28,.0009); B.cyl('alu',.0092,.0014,(.0277,0,0),'x',28,.0003)
    body=B.build(name+'_body',parent=root)
    if battery:
        B=Builder()
        with B.at(k=k): B.box(bat,(.128,.044,.034),bevel=.004); B.box('label',(.074,.0446,.022),(.004,0,.001),bevel=.0003); B.box('label',(.074,.030,.0346),(.004,0,0),bevel=.0003); B.text('wirer','6S 5000',.0135,(.004,.0,.01745),(0,0,0)); B.text('wirer','6S 5000',.013,(.004,-.0224,.001),(90,0,0)); B.tube('wirer',[(-.062,.008,.006),(-.080,.010,.008),(-.092,.012,-.006),(-.080,.011,-.022)],.0025,8); B.tube('wireb',[(-.062,-.004,.006),(-.080,-.002,.009),(-.093,.002,-.006),(-.081,.003,-.022)],.0025,8); B.box('xt60',(.018,.016,.008),(-.074,.007,-.026),bevel=.0015)
        o=B.build(name+'_bat',parent=root); o.location=V((.0,0,.0535))*k; C.parts['battery']=o
        B=Builder(); 
        with B.at((0,0,.0535),k=k):
            for x in (.036,-.036) if straps else ():
                w=.017; L=[(.0235,-.021),(.0235,.0155),(.0205,.0185),(-.0205,.0185),(-.0235,.0155),(-.0235,-.021)]; L2=[(y*1.05,z*1.05) for y,z in L]; B.loft('strap',[[(x-w/2,y,z) for y,z in L+L2[::-1]],[(x+w/2,y,z) for y,z in L+L2[::-1]]]); B.box('steel',(.020,.003,.010),(x,.0248,.004),bevel=.001)
        if straps: C.parts['straps']=B.build(name+'_str',parent=root)
    for i,(a,d) in enumerate(zip(ang,cw)):
        B=Builder(); L=.25*k; q=math.radians(a)
        with B.at(k=k):
            B.lathe('black',[(.0152,.0005),(.0156,.0008),(.0156,.0032),(.0150,.0036)],seg=36)    # flux ring
            for t in range(9): z=t*40; B.box('black',(.0022,.0042,.0085),(.01475*math.cos(math.radians(z)),.01475*math.sin(math.radians(z)),.0075),(0,0,z),bevel=.0006)
            B.lathe(accent if i%2 else 'alu',[(.0156,.0105),(.0158,.0115),(.0158,.0150),(.0145,.0168),(.006,.0176),(.0045,.0176),(0,.0176)],seg=36); B.cyl('alu',.0045,.0065,(0,0,.0205),seg=20,bevel=.0006); B.cyl('steel',.0062,.0050,(0,0,.0305),seg=6,bevel=.0006); B.cyl('steel',.0025,.012,(0,0,.031),seg=12,bevel=.0006)
        if i+1 not in cut:
            with B.at((0,0,.0245*k)): prop(B,prop_r,'prop_m',d,blades,tip)
        o=B.build(f'{name}_m{i+1}',parent=root); o.location=(L*math.cos(q),L*math.sin(q),.0015*k); C.spin.append(o); C.parts[f'm{i+1}']=o
    C.cw=cw; C.arm=arm; return C
def shell(C,color='shellc',stripe='white',number=None,k=None):
    """a bright moulded cover for quad(), with coloured arms, so that it reads on a phone. Call it right after quad(). color, stripe: names of materials"""
    k=k or C.arm/.25; B=Builder(); S=[(-.150,.020,.018,.030),(-.140,.034,.032,.036),(-.110,.046,.046,.041),(-.060,.055,.053,.043),(.0,.057,.055,.044),(.050,.052,.050,.042),(.090,.043,.041,.036),(.114,.034,.031,.030),(.122,.028,.024,.027)]
    ring=lambda x,w,h,z,o=0.:[(x,(w+o)*math.copysign(abs(math.cos(a))**.72,math.cos(a)),z+(h+o)*math.copysign(abs(math.sin(a))**.8,math.sin(a))) for a in np.linspace(0,2*math.pi,40,endpoint=False)]
    def at(x): X=[s[0] for s in S]; return (x,*[float(np.interp(x,X,[s[i] for s in S])) for i in (1,2,3)])
    from numpy import linspace as L; q=lambda a,b,n,o=0.:[ring(*at(x),o) for x in L(a,b,n)]
    with B.at(k=k):
        B.loft(color,q(-.150,.122,34)); B.loft(stripe,q(-.036,-.018,4,.0008)); B.loft(stripe,q(-.012,-.006,3,.0008)); v=[r[3:18] for r in q(.052,.108,9,.0010)]; B.loft('visor',v,close=False,caps=False)
        for a in (-45,135,45,-135):
            with B.at(r=(0,0,a)): B.box(color,(.105,.0245,.0125),(.158,0,-.0036),bevel=.003); B.box(stripe,(.012,.0250,.0130),(.190,0,-.0036),bevel=.003)
        if number:
            for s in (1,-1): B.text(stripe,number,.050,(-.085,s*.0548,.041),(90,0,180 if s>0 else 0),h=.0010)
    o=B.build('shell',parent=C.root); C.parts['shell']=o; return o
@mat
def shellc(): return mats.paint('shellc',(.80,.105,.003),.26,coat=.6,wear=.12,dust=.10,scuff=.35,under=(.10,.10,.10),under_metal=0,size=.5,edge=0)
@mat
def visor(): return mats.paint('visor',(.006,.007,.010),.08,coat=.8,wear=.05,dust=.08,scuff=.3,size=.4,edge=0)
