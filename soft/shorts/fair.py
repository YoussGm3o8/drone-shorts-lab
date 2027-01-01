"""Things for the noodle arm drone: drone number 88 with arms that bend as in the flight log, the play mat, the bouncy castle, the tube man, the funfair behind."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, craft, places
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh, scatter
from r21.mats import mat, new
import bk
from bk import uvball
HERE=os.path.dirname(os.path.realpath(__file__)); D=math.pi/180; ANG=[-45,135,45,-135]; CW=[1,1,-1,-1]; FOOT=.14; TOP=.055; PR=.127; NP=12; RN=.030; LP=.0245
COL=['carbon','ny','no','np_']
# ---------------------------------------------------------------- materials
def foam(name,c):
    m,t=new(name); v=t('TexCoord').outputs['Object']; n=t('Voronoi',Vector=v,Scale=420.).outputs[0]; k=t('Noise',Vector=v,Scale=60.,Detail=3.).outputs[0]; col=t.mix((*c,1),(*[x*.72 for x in c],1),t.ramp(k,.35,.75)); p=t.bsdf(Base_Color=col,Roughness=.62,Normal=t('Bump',Strength=.22,Distance=.0012,Height=n)); p.inputs['Specular IOR Level'].default_value=.35; p.inputs['Sheen Weight'].default_value=.15; t.out(p); return m
for _n,_c in (('ny',(.88,.50,.008)),('no',(.90,.13,.004)),('np_',(.86,.014,.15))): mats.REG[_n]=(lambda n,c:lambda:foam(n,c))(_n,_c)
@mat
def bodyw(): return mats.paint('bodyw',(.78,.77,.74),.26,coat=.7,wear=.08,dust=.04,scuff=.2,under=(.10,.10,.10),under_metal=0,size=.5,edge=0)
@mat
def digit(): return mats.flat('digit',(.012,.012,.016),.4)
@mat
def pod(): return mats.paint('pod',(.035,.036,.040),.40,wear=.12,dust=.05,scuff=.3,size=.3,edge=0)
def discm(name,color,al):
    m,t=new(name); p=t('TexCoord').outputs['Object']; r=t.m('DIVIDE',t('VectorMath',{'operation':'LENGTH'},i0=p).outputs[1],PR); a=t.m('MULTIPLY',t.ramp(r,.15,.9,.45,1.),al); a=t.m('MULTIPLY',a,t.ramp(r,1.,.97)); t.out(t('MixShader',i0=a,i1=t('BsdfTransparent'),i2=t.bsdf(Base_Color=color,Roughness=.5))); return m
@mat
def discb(): return discm('discb',(.02,.10,.42),.42)
@mat
def propb(): return mats.paint('propb',(.010,.07,.36),.30,wear=.05,dust=.0,scuff=.2,size=.3,edge=0,coat=.4)
def vinyl(name,c,r=.34):
    m,t=new(name); p=t('NewGeometry').outputs['Position']; n=t('Noise',Vector=p,Scale=2.2,Detail=2.).outputs[0]; q=t.bsdf(Base_Color=t.mix((*c,1),(*[x*.8 for x in c],1),t.ramp(n,.4,.7)),Roughness=r,Coat_Weight=.25,Coat_Roughness=.25,Normal=t('Bump',Strength=.35,Distance=.05,Height=n)); t.out(q); return m
for _n,_c in (('vr',(.55,.016,.012)),('vy',(.80,.42,.012)),('vb',(.012,.09,.46)),('vg',(.03,.30,.06)),('vw',(.66,.65,.62)),('vs',(.10,.36,.62)),('vp',(.20,.06,.42))): mats.REG[_n]=(lambda n,c:lambda:vinyl(n,c))(_n,_c)
@mat
def tubem():
    m,t=new('tubem'); c=(.72,.045,.008); d=t('BsdfDiffuse',Color=c); tr=t('BsdfTranslucent',Color=(1.,.22,.05)); g=t('BsdfGlossy',Color=(.6,.6,.6),Roughness=.35); t.out(t('MixShader',i0=.06,i1=t('MixShader',i0=.38,i1=d,i2=tr),i2=g)); return m
def matm(name,c):
    m,t=new(name); p=t('NewGeometry').outputs['Position']; n=t('Voronoi',Vector=p,Scale=160.).outputs[0]; g=t.img('scratch_c.png',t.scale(p,1/1.7),True).outputs[0]; k=t.mix((*c,1),(*[x*.55+.03 for x in c],1),t.m('MULTIPLY',g,.55)); q=t.bsdf(Base_Color=k,Roughness=.78,Normal=t('Bump',Strength=.3,Distance=.002,Height=n)); q.inputs['Specular IOR Level'].default_value=.25; t.out(q); return m
mats.REG['mata']=lambda:matm('mata',(.012,.080,.15)); mats.REG['matb']=lambda:matm('matb',(.022,.125,.20))
@mat
def steelw(): return mats.flat('steelw',(.75,.75,.76),.4)
@mat
def bulbw(): return mats.tint('bulbw',(1,.86,.55),6)
# ---------------------------------------------------------------- number 88
SEG={'8':'abcdefg'}
def digits(B,m,txt,h,at,r,th=.0009):
    w=h*.56; e=h*.155; H=h/2; pit=w+h*.30; x0=-(len(txt)-1)*pit/2
    with B.at(at,r):
        for i,c in enumerate(txt):
            x=x0+i*pit
            for s in SEG[c]:
                (cx,cy,ho)={'a':(0,H-e/2,1),'d':(0,-H+e/2,1),'g':(0,0,1),'b':(w/2-e/2,H/2,0),'c':(w/2-e/2,-H/2,0),'f':(-w/2+e/2,H/2,0),'e':(-w/2+e/2,-H/2,0)}[s]; l=(w if ho else H)-e*.45
                o=[(-l/2,0),(-l/2+e/2,e/2),(l/2-e/2,e/2),(l/2,0),(l/2-e/2,-e/2),(-l/2+e/2,-e/2)]; o=o if ho else [(-b,a) for a,b in o]; B.plate(m,[(x+cx+a,cy+b) for a,b in o],th)
def ring(name,r0,r1,m,n=96):
    a=np.linspace(0,2*math.pi,n+1); v=[(r*math.cos(q),r*math.sin(q),0) for r in (r0,r1) for q in a]; k=n+1; return obj(name,mesh(name,v,[(i,k+i,k+i+1,i+1) for i in range(n)],m))
class Drone:
    """kind 0 stiff tubes, 1 2 3 foam. pose(p,q,J): J = 60 joint angles of the log (4 arms x 5 joints x up, side, twist)"""
    def __init__(s,name='dr',kind=0):
        s.kind=kind; r=s.root=empty(name); r.rotation_mode='QUATERNION'; B=Builder()
        se=lambda w,h,z,x,p=.55:[(x,w*math.copysign(abs(math.cos(a))**p,math.cos(a)),z+h*math.copysign(abs(math.sin(a))**p,math.sin(a))) for a in np.linspace(0,2*math.pi,48,endpoint=False)]
        S=[(-.098,.030,.018,.004),(-.096,.042,.028,.004),(-.086,.052,.036,.004),(-.04,.062,.042,.004),(.04,.062,.042,.004),(.080,.052,.034,.002),(.100,.036,.024,.0),(.106,.020,.014,-.002)]; X=[q[0] for q in S]; B.loft('bodyw',[se(*[float(np.interp(x,X,[q[i] for q in S])) for i in (1,2,3)],x) for x in np.r_[X[0],X[1],np.linspace(X[2],X[-3],16),X[-2],X[-1]]])
        digits(B,'digit','88',.052,(-.0985,0,.005),(90,0,-90),.002)
        for k in (1,-1): digits(B,'digit','88',.046,(0,k*.0618,.005),(90,0,180) if k>0 else (90,0,0),.002)
        digits(B,'digit','88',.062,(-.01,0,.0458),(0,0,-90),.0016); B.cyl('pod',.018,.014,(.106,0,-.002),'x',30,.003); B.cyl('lens',.0135,.003,(.1135,0,-.002),'x',30,.001)
        for x,y in ((1,1),(1,-1),(-1,1),(-1,-1)): B.tube('pod',[(.05*x,.045*y,-.026),(.085*x,.080*y,-.080),(.11*x,.11*y,-FOOT+.008)],[.0085,.0070,.0062],10); B.lathe('rubber',[(0,-FOOT),(.0085,-FOOT),(.0105,-FOOT+.004),(.009,-FOOT+.018),(0,-FOOT+.020)],at=(.11*x,.11*y,0),seg=18)
        for a in ANG:
            with B.at(r=(0,0,a)): B.cyl('pod',.0135 if kind==0 else RN+.0045,.030,(.062,0,0),'x',32,.004)
        B.build(name+'_b',parent=r,smooth=40); s.seg=[]; s.tip=[]; s.spin=[]; s.disc=[]
        for i in range(4):
            if kind==0:
                B=Builder(); B.cyl('carbon',.0085,.25,(.175,0,0),'x',24,.001); o=B.build(f'{name}_a{i}',parent=r,smooth=60); o.rotation_euler=(0,0,ANG[i]*D); s.seg.append([])
            else:
                L=[]; B=Builder(); n=10; hs=[(RN*math.sin(math.pi/2*j/n),-RN*math.cos(math.pi/2*j/n)) for j in range(n)]+[(RN*math.cos(math.pi/2*j/n),LP+RN*math.sin(math.pi/2*j/n)) for j in range(n+1)]; hs[0]=(0,-RN); hs[-1]=(0,LP+RN); B.lathe(COL[kind],hs,axis='x',seg=40); o=B.build(f'{name}_s{i}',parent=r,smooth=180); me=o.data; L=[o]+[obj(f'{name}_s{i}_{j}',me,r) for j in range(1,NP)]
                for q in L: q.rotation_mode='QUATERNION'
                s.seg.append(L)
            t=empty(f'{name}_t{i}',r); t.rotation_mode='QUATERNION'; B=Builder(); R=.0125 if kind==0 else RN+.0035
            B.cyl('pod',R,.040 if kind else .034,(-.004,0,0),'x',36,.004); B.cyl('pod',.0150,TOP-.022,(0,0,(TOP-.022)/2),seg=30,bevel=.001); B.build(f'{name}_p{i}',parent=t,smooth=40); s.tip.append(t); B=Builder(); d=CW[i]
            B.lathe('alu',[(.0172,TOP-.0235),(.0180,TOP-.022),(.0180,TOP-.010),(.0155,TOP-.007),(0,TOP-.0065)],seg=40); B.cyl('steel',.0040,.012,(0,0,TOP+.004),seg=14,bevel=.0008)
            with B.at((0,0,TOP-.004)): craft.prop(B,PR,'propb',d,2,'bodyw',pitch=.45)
            o=B.build(f'{name}_m{i+1}',parent=t,smooth=40); s.spin.append(o); q=ring(f'{name}_d{i}',.014,PR+.001,'discb'); q.parent=t; q.location=(0,0,TOP+.001); s.disc.append(q)
    def frames(s,J):
        """where the arms go, in the drone's own frame: for each arm the points along it and the frame of its tip"""
        o=[]
        for i in range(4):
            M=Matrix.Rotation(ANG[i]*D,3,'Z'); p=M@V((.050,0,0)); P=[M@V((.022,0,0)),p]
            if J is None: o.append(([M@V((.3*k/NP,0,0)) for k in range(NP+1)],M@V((.3,0,0)),M)); continue
            p=M@V((.075,0,0)); P.append(p)
            for j in range(5):
                u,sd,tw=[float(x) for x in J[i*15+j*3:i*15+j*3+3]]; M=M@Matrix.Rotation(-u,3,'Y')@Matrix.Rotation(sd,3,'Z')@Matrix.Rotation(tw,3,'X'); p=p+M@V((.05 if j<4 else .025,0,0)); P.append(p)
            o.append((P,p,M))
        return o
    def pose(s,p,q,J=None,t=0.,spin=1.):
        """spin: 1 the propellers turn fast (blurred), 0 they stand still"""
        s.root.location=p; s.root.rotation_quaternion=q; F=s.frames(J if s.kind else None); s.F=F
        for i,(P,e,M) in enumerate(F):
            s.tip[i].location=e; s.tip[i].rotation_quaternion=M.to_quaternion()
            if s.kind:
                C=curve(P,NP+1); A=Matrix.Rotation(ANG[i]*D,3,'Z'); ax=A@V((1,0,0)); aq=A.to_quaternion()
                for k,o in enumerate(s.seg[i]): d=C[k+1]-C[k]; o.location=C[k]; o.rotation_quaternion=ax.rotation_difference(d)@aq
            s.spin[i].rotation_euler=(0,0,CW[i]*60*math.pi*t*spin+.5+i)
            if NOW.main: s.disc[i].hide_render=spin<.5 or s.root.hide_render
    def W(s,v): return s.root.location+s.root.rotation_quaternion@V(v)
    def motor(s,i): P,e,M=s.F[i]; u=M@V((0,0,1)); return s.W(e+u*TOP),s.root.rotation_quaternion@u
def curve(P,n):
    """n points evenly along a smooth line through P"""
    Q=[]
    for i in range(len(P)-1):
        a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,len(P)-1)]
        for k in range(5): t=k/5; Q.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    Q.append(P[-1]); A=np.array([tuple(q) for q in Q]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(A,axis=0),axis=1))]; u=np.linspace(0,s[-1],n); return [V([float(np.interp(x,s,A[:,c])) for c in range(3)]) for x in u]
# ---------------------------------------------------------------- the flights
class Flight:
    """a flight log: t from the moment the throttle goes up. World: x ahead, y left, z up"""
    def __init__(s,f):
        P=np.load(f'{HERE}/data/{f}.npz')['P'].astype(float); s.t=P[:,0]; q=P[:,4:8]*[1,1,-1,-1]; q/=np.linalg.norm(q,axis=1)[:,None]
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0: q[i]*=-1
        s.q=q; s.p=np.c_[P[:,1],-P[:,2],-P[:,3]]; s.T=P[:,12:16]; s.a=P[:,16:20]; s.J=P[:,20:80]
    def __call__(s,t):
        i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); f=cl((t-s.t[i])/(s.t[i+1]-s.t[i])); m=lambda A:A[i]*(1-f)+A[i+1]*f; q=m(s.q); return V(m(s.p)),Quaternion(q/np.linalg.norm(q)),m(s.J)
    def of(s,A,t,w=.0): q=(s.t>=t-w)&(s.t<=t+w); return A[q].mean(0) if q.sum() else A[min(np.searchsorted(s.t,t),len(A)-1)]
# ---------------------------------------------------------------- the place
class TubeMan:
    """a fan blown dancer: a chain of round pieces, pushed about by three slow waves"""
    def __init__(s,at,H=2.9,R=.19):
        s.at=V(at); s.H=H; s.n=15; s.R=R; s.o=[]; s.arm=[]; l=H/s.n
        def caps(name,r,l,m,n,taper=1.):
            B=Builder(); k=9; h=[(r*math.sin(math.pi/2*j/k),-r*math.cos(math.pi/2*j/k)) for j in range(k)]+[(r*math.cos(math.pi/2*j/k),l+r*math.sin(math.pi/2*j/k)) for j in range(k+1)]; h[0]=(0,-r); h[-1]=(0,l+r); B.lathe(m,h,axis='x',seg=36); o=B.build(name,smooth=180); L=[o]+[obj(f'{name}_{j}',o.data) for j in range(1,n)]
            for q in L: q.rotation_mode='QUATERNION'
            return L
        s.o=caps('tm',R,l,'tubem',s.n); s.al=.11; s.arm=[caps(f'tma{j}',.075,s.al,'tubem',8) for j in (0,1)]
        B=Builder(); hd=empty('tmh'); hd.rotation_mode='QUATERNION'; s.hd=hd        # x along the body, z to the front
        for j in (-1,1): v,f=uvball(.075,.055,.035,20,12); B.add('vw',v,f,at=(.02,j*.075,R-.010)); v,f=uvball(.032,.028,.02,16,10); B.add('digit',v,f,at=(.015,j*.07,R+.018))
        B.tube('digit',[(-.13,-.10,R-.030),(-.18,-.05,R-.012),(-.195,0,R-.004),(-.18,.05,R-.012),(-.13,.10,R-.030)],.014,10)
        for j in range(9): a=(j-4)*.32; B.tube('tubem',[(.14,.12*math.sin(a),.05*math.cos(a*2)),(.30,.20*math.sin(a),.07*math.cos(a*3)),(.38+.05*(j%2),.30*math.sin(a),.02)],[.022,.018,.010],8)
        B.build('tmf',parent=hd,smooth=60); B=Builder(); B.cyl('pod',.27,.30,(at[0],at[1],.15),seg=40,bevel=.03); B.build('tmfan',smooth=40)
    def pose(s,t):
        p=s.at+V((0,0,.28)); l=s.H/s.n; P=[p]; d=V((0,0,1)); w=2*math.pi*(128.6/60)/2     # one sway every two beats
        for k in range(s.n):
            u=k/s.n; a=u*(.55*math.sin(w*t-2.6*u)+.35*math.sin(w*1.53*t-4.1*u+1.)); b=u*(.40*math.sin(w*.77*t-3*u+2)); c=u**2*.9*max(0,math.sin(w*.5*t+.6))**4; d=V((-(b+c),a*1.15,1.)).normalized(); o=s.o[k]; o.location=p; o.rotation_quaternion=d.to_track_quat('X','Y'); p=p+d*l; P.append(p)
        s.hd.location=P[-3]; u=(P[-2]-P[-4]).normalized(); z=V((-1,0,0)); z=(z-u*z.dot(u)).normalized(); y=z.cross(u); M=Matrix((u,y,z)).transposed(); s.hd.rotation_quaternion=M.to_quaternion()
        for j,sd in enumerate((-1,1)):
            q=P[9]+V((0,sd*(s.R-.02),0)); 
            for k,o in enumerate(s.arm[j]): u=(k+1)/8; an=.9+1.3*math.sin(w*t*1.0+sd*1.1-2.2*u)*(.35+u); d=V((.25*math.sin(w*.9*t+k*.3),sd*math.cos(an),math.sin(an))).normalized(); o.location=q; o.rotation_quaternion=V((0,sd,0)).rotation_difference(d)@V((1,0,0)).rotation_difference(V((0,sd,0))); q=q+d*s.al
def castle(at=(8.2,.75,0),w=4.7,h=1.9,dep=3.2):
    """a bouncy castle, open to us: a fat step, a back wall and side walls of upright tubes, four towers"""
    B=Builder(); x0,y0,_=at; cap=lambda m,p,r,l:B.lathe(m,[(0,0),(r*.8,.0),(r,.10*r+.04),(r,l-r*.55),(r*.86,l-r*.2),(r*.5,l-.03*r),(0,l)],at=p,seg=28)
    for k in range(3): B.tube('vy' if k%2 else 'vr',[(x0-.5+.0*k,y0-w/2,.22+.0*k),(x0-.5,y0,.24),(x0-.5,y0+w/2,.22)],.24,18) if k==0 else None
    B.box('vb',(dep,w,.42),(x0+dep/2-.3,y0,.22),bevel=.18,seg=5); n=9
    for i in range(n): cap(('vs','vb')[i%2],(x0+dep-.2,y0-w/2+w*(i+.5)/n,.3),w/n*.56,h*.95)
    for s in (-1,1):
        for i in range(6): cap(('vs','vp')[i%2],(x0+dep*(i+.6)/6.5,y0+s*w/2,.3),.25,h*.62)
    for dx,hh in ((0,h*1.0),(dep-.2,h*1.28)):
        for s in (-1,1):
            p=(x0+dx,y0+s*(w/2+.05),0); cap('vr' if dx==0 else 'vb',p,.34,hh); 
            for z in (.28,.55,.82): B.lathe('vy',[(.34*1.0+.055*math.cos(a),hh*z+.055*math.sin(a)) for a in np.linspace(-1.9,1.9,9)],at=p,seg=28)
            B.lathe('vy' if dx==0 else 'vr',[(0,hh-.05),(.40,hh-.02),(.44,hh+.06),(.38,hh+.16),(.22,hh+.48),(.07,hh+.86),(0,hh+.92)],at=p,seg=28); v,f=uvball(.075,.075,.075,14,9); B.add('vw',v,f,at=(p[0],p[1],hh+.95))
    B.tube('vg',[(x0,y0-w/2,h*.80),(x0,y0-w/4,h*1.08),(x0,y0,h*1.20),(x0,y0+w/4,h*1.08),(x0,y0+w/2,h*.80)],.20,18); return B.build('castle',smooth=60)
def wheel(at=(95,-9,0),R=13):
    r=empty('wheel'); r.location=(at[0],at[1],R+3.5); B=Builder(); N=16
    for sx in (-1,1):
        for q in (R,R*.72): B.tube('steelw',[(sx,q*math.cos(a),q*math.sin(a)) for a in np.linspace(0,2*math.pi,41)],.16,6)
        for i in range(N): a=2*math.pi*i/N; B.tube('steelw',[(sx,0,0),(sx,R*math.cos(a),R*math.sin(a))],.09,5)
    for i in range(N): a=2*math.pi*i/N; B.cyl(('vr','vy','vb','vg')[i%4],1.05,1.7,(0,R*math.cos(a),R*math.sin(a)-1.1),seg=14,bevel=.3); B.lathe(('vw'),[(1.25,0),(.1,.8),(0,.8)],at=(0,R*math.cos(a),R*math.sin(a)+.1),seg=14)
    B.build('wheelm',parent=r,smooth=40); B=Builder()
    for sx in (-2,2):
        for s in (-1,1): B.tube('steelw',[(at[0]+sx,at[1]+s*7,0),(at[0]+sx*.6,at[1],R+3.5)],.3,8)
    B.build('wheels'); return r
def tent(B,at,R,H,a='vr',b='vw'):
    n=16
    for i in range(n):
        q0,q1=2*math.pi*i/n,2*math.pi*(i+1)/n; c=lambda q,r,z:(at[0]+r*math.cos(q),at[1]+r*math.sin(q),z); m=a if i%2 else b
        B.add(m,[c(q0,R,0),c(q1,R,0),c(q1,R,H*.42),c(q0,R,H*.42),c(q1,R*.45,H*.62),c(q0,R*.45,H*.62),c(q0,.05,H),c(q1,.05,H)],[(0,1,2,3),(3,2,4,5),(5,4,7,6)])
def place():
    """a sunny afternoon at the fair"""
    world.sky((214,34),1.5,clouds='fair',rot=2.2,sun_size=1.4); P=world.plane; P('soil',-900,900,-900,900,mats.ground('soil','dirt',tint=(.5,.8,.35)),-.03)
    T=.62; B=Builder(); X0=-4*T-2.76
    for i in range(14):
        for j in range(5): x=X0+T*(i+.5); y=(j-2)*T; B.box('mata' if (i+j)%2 else 'matb',(T-.006,T-.006,.03),(x,y,-.015),bevel=.005)
    B.build('mat',smooth=40); xa,xb,yy=X0-.02,X0+14*T+.02,2.5*T+.02; kp=lambda x,y:(x<xa)|(x>xb)|(np.abs(y)>yy); g=world.grid
    world.grass('gr',np.concatenate([g(-5.2,8.,-3.2,3.2,.26,keep=kp),g(8,26,-6,6,.5,.5,1)]),h=.075,size=.42,n=420,dry=.10,w=.0032); castle(); B=Builder()
    tent(B,(34,7.5),4.2,6.2); tent(B,(40,-9.5),4.8,7.2,'vb'); tent(B,(52,1.),3.6,5.6,'vy'); B.build('tents',smooth=30)
    B=Builder()                                                  # flags on a string
    for (a,b,z0,z1,n,sg) in (((6.5,-4.2),(6.0,4.2),3.55,3.9,26,.45),((12,-6),(11,6),4.7,4.3,30,.6)):
        for i in range(n):
            u=(i+.5)/n; x,y=lerp(a[0],b[0],u),lerp(a[1],b[1],u); z=lerp(z0,z1,u)-4*sg*u*(1-u); B.add(('vr','vy','vb','vw','vg')[i%5],[(x,y-.13,z),(x,y+.13,z),(x-.02,y,z-.30)],[(0,1,2)])
        B.tube('steelw',[(lerp(a[0],b[0],u),lerp(a[1],b[1],u),lerp(z0,z1,u)-4*sg*u*(1-u)) for u in np.linspace(0,1,9)],.008,5)
    r=np.random.default_rng(3)                                   # balloons tied to the corner of the castle
    for i in range(9): p=(7.0+r.normal(0,.16),-.95+r.normal(0,.22),1.75+r.normal(0,.22)); v,f=uvball(.15,.15,.18,18,12); B.add(('vr','vy','vb','vg','vw')[i%5],v,f,at=p); B.tube('steelw',[p,(7.25,-1.15,1.0),(7.35,-1.3,.3)],.003,4)
    B.build('flags',smooth=60); wh=wheel(); rr=np.random.default_rng(4); n=170; a=np.radians(rr.uniform(-28,28,n)); d=rr.uniform(75,135,n); world.trees('tr',np.c_[d*np.cos(a),d*np.sin(a),np.zeros(n)],(7,12),seed=4); places.hills((.06,.085,.05),700,45)
    return wh
