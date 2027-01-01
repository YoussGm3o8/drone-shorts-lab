"""Things for the "off and on again" short: a birthday table with a cake on a mown patch in a rapeseed field, a mast with the height painted on it, drone 0118, the bear with a party hat."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, fx, craft, places
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh, scatter
from r21.mats import mat, new
import gk, fk
from gk import Bear, uvball, FONT
HERE=os.path.dirname(os.path.abspath(__file__)); D=math.pi/180; FOOT=.045
TABLE=.340; CH=.125; CAKE=TABLE+CH+.012; CR=.150          # table top, cake height, top of the cake, cake radius
MAST=V((1.35,3.1,0))
# ---------------------------------------------------------------- materials
@mat
def bodyp(): return mats.paint('bodyp',(.80,.030,.20),.24,coat=.7,wear=.08,dust=.03,scuff=.2,under=(.10,.10,.10),under_metal=0,size=.25,edge=0)
@mat
def cream():
    m,t=new('cream'); v=t('TexCoord').outputs['Object']; n=t('Noise',Vector=v,Scale=38.,Detail=3.).outputs[0]; p=t.bsdf(Base_Color=(.76,.70,.60),Roughness=.42,Normal=t('Bump',Strength=.25,Distance=.003,Height=n)); p.inputs['Subsurface Weight'].default_value=.25; p.inputs['Subsurface Radius'].default_value=(1.,.7,.45); p.inputs['Subsurface Scale'].default_value=.006; t.out(p); return m
@mat
def creamp():
    p=mats.flat('creamp',(.74,.20,.29),.42); return p
@mat
def creamb(): return mats.flat('creamb',(.76,.70,.60),.45)
@mat
def sponge():
    m,t=new('sponge'); v=t('TexCoord').outputs['Object']; n=t('Noise',Vector=v,Scale=160.,Detail=4.).outputs[0]; c=t.mix((.36,.19,.06,1),(.70,.46,.19,1),t.ramp(n,.35,.65)); t.out(t.bsdf(Base_Color=c,Roughness=.95,Normal=t('Bump',Strength=.8,Distance=.004,Height=n))); return m
@mat
def berry():
    m,t=new('berry'); v=t('TexCoord').outputs['Object']; n=t('TexVoronoi',Vector=v,Scale=260.).outputs[0] if False else t('Noise',Vector=v,Scale=300.,Detail=1.).outputs[0]; t.out(t.bsdf(Base_Color=(.60,.022,.018),Roughness=.22,Normal=t('Bump',Strength=.4,Distance=.0015,Height=n))); return m
@mat
def seedy(): return mats.flat('seedy',(.62,.42,.10),.5)
@mat
def berryg(): return mats.flat('berryg',(.06,.19,.03),.6)
@mat
def wax(): return mats.flat('wax',(.16,.42,.78),.4)
@mat
def waxw(): return mats.flat('waxw',(.82,.80,.74),.4)
@mat
def flame():
    m,t=new('flame'); z=t('SeparateXYZ',Vector=t('TexCoord').outputs['Object']).outputs[2]; u=t.ramp(z,-.002,.026); c=t.mix((1.,.62,.20,1),(1.,.30,.03,1),u); t.out(t('Emission',Color=c,Strength=7.)); return m
@mat
def cloth():
    """red and white checked tablecloth"""
    m,t=new('cloth'); s=t('SeparateXYZ',Vector=t('TexCoord').outputs['Object']).outputs; w=.052; z=s[2]; dn=t.m('LESS_THAN',z,TABLE-.006); an=t.m('MULTIPLY',t.m('ARCTAN2',s[1],s[0]),24*.052/math.pi); s=[t.m('ADD',t.m('MULTIPLY',s[0],t.m('SUBTRACT',1,dn)),t.m('MULTIPLY',an,dn)),t.m('ADD',t.m('MULTIPLY',s[1],t.m('SUBTRACT',1,dn)),t.m('MULTIPLY',z,dn))]
    def st(a): return t.m('LESS_THAN',t.m('FRACT',t.m('ADD',t.m('DIVIDE',a,w),50.25)),.5)
    x,y=st(s[0]),st(s[1]); k=t.m('MULTIPLY',t.m('ADD',x,y),.5); c=t.mix((.80,.78,.73,1),(.56,.030,.030,1),k); n=t('Noise',Vector=t('TexCoord').outputs['Object'],Scale=900.,Detail=1.).outputs[0]; t.out(t.bsdf(Base_Color=c,Roughness=.9,Normal=t('Bump',Strength=.2,Distance=.001,Height=n))); return m
@mat
def mred(): return mats.paint('mred',(.66,.028,.020),.45,wear=.15,dust=.1,scuff=.3,edge=0,size=1.)
@mat
def mwhite(): return mats.paint('mwhite',(.80,.79,.76),.45,wear=.15,dust=.1,scuff=.3,edge=0,size=1.)
@mat
def signw(): return mats.flat('signw',(.84,.83,.80),.5)
@mat
def signk(): return mats.flat('signk',(.014,.014,.016),.5)
@mat
def hatm():
    m,t=new('hatm'); s=t('SeparateXYZ',Vector=t('TexCoord').outputs['Object']).outputs; a=t.m('ARCTAN2',s[1],s[0]); k=t.m('LESS_THAN',t.m('FRACT',t.m('ADD',t.m('MULTIPLY',a,3/(2*math.pi)*1.),t.m('MULTIPLY',s[2],22.))),.5); t.out(t.bsdf(Base_Color=t.mix((.03,.20,.62,1),(.92,.62,.03,1),k),Roughness=.45)); return m
@mat
def pom(): return mats.flat('pom',(.80,.05,.10),.8)
@mat
def flagr(): return mats.flat('flagr',(.72,.035,.05),.8)
@mat
def flagb(): return mats.flat('flagb',(.03,.25,.66),.8)
@mat
def flagw(): return mats.flat('flagw',(.82,.80,.75),.8)
@mat
def flagg(): return mats.flat('flagg',(.04,.42,.22),.8)
@mat
def rapey(): return world.leafm('rapey',(.86,.60,.010),(.92,.72,.030),.5,.45)
@mat
def rapeg(): return world.leafm('rapeg',(.085,.145,.030),(.16,.23,.055),.45,.35)
@mat
def rapein():
    """between the stems"""
    m,t=new('rapein'); p=t('NewGeometry').outputs['Position']; n=t('Noise',Vector=t.scale(p,(9.,9.,1.2)),Scale=3.,Detail=5.,Roughness=.7).outputs[0]; z=t('SeparateXYZ',Vector=p).outputs[2]; c=t.mix((.030,.050,.012,1),(.11,.16,.035,1),t.ramp(n,.35,.7)); c=t.mix(c,(.50,.40,.02,1),t.m('MULTIPLY',t.ramp(z,.70,1.0),t.ramp(n,.3,.6))); t.out(t('MixShader',i0=.35,i1=t.bsdf(Base_Color=c,Roughness=1.),i2=t('Emission',Color=c,Strength=.9))); return m
@mat
def rapefar():
    """the field from far away: yellow over green, tractor lines, other fields behind it"""
    m,t=new('rapefar'); k=t.m; p=t('NewGeometry').outputs['Position']; no=lambda sc,d=3.,r=.6:t('Noise',Vector=p,Scale=sc,Detail=d,Roughness=r).outputs[0]; n=no(5.5,3.,.8); n1=no(1.1,4.,.7); n2=no(.035); S_=t('SeparateXYZ',Vector=p).outputs; x,y=S_[0],S_[1]
    c=t.mix((.17,.17,.016,1),(.60,.385,.004,1),t.ramp(n,.36,.56)); c=t.mix(c,(.72,.50,.010,1),k('MULTIPLY',t.ramp(n1,.48,.72),.7)); c=t.mix(c,(.36,.29,.010,1),k('MULTIPLY',t.ramp(n2,.42,.62),.55))
    q=k('ABSOLUTE',k('SUBTRACT',k('FRACT',k('ADD',k('DIVIDE',x,18.),.27)),.5)); tr=k('MULTIPLY',k('GREATER_THAN',q,.040),k('LESS_THAN',q,.062)); c=t.mix(c,(.085,.115,.022,1),k('MULTIPLY',tr,.85))
    # strips of other crops from 90 m out
    d=k('MAXIMUM',k('ABSOLUTE',k('ADD',x,k('MULTIPLY',y,.18))),k('ABSOLUTE',k('SUBTRACT',y,k('MULTIPLY',x,.12)))); v=t('CombineXYZ',X=k('FLOOR',k('DIVIDE',k('ADD',x,k('MULTIPLY',y,.18)),92.)),Y=k('FLOOR',k('DIVIDE',k('SUBTRACT',y,k('MULTIPLY',x,.12)),130.)),Z=2.); w=t('TexWhiteNoise',Vector=v).outputs[0]; gr=t.mix((.060,.115,.022,1),(.155,.170,.045,1),k('FRACT',k('MULTIPLY',w,7.))); gr=t.mix(gr,(.22,.17,.085,1),k('GREATER_THAN',k('FRACT',k('MULTIPLY',w,13.)),.72)); gr=t.mix(gr,(.8,.8,.8,1),1,'MULTIPLY') if False else gr
    c=t.mix(c,gr,k('MULTIPLY',k('GREATER_THAN',d,92.),k('GREATER_THAN',w,.34))); e1=k('ABSOLUTE',k('SUBTRACT',k('FRACT',k('DIVIDE',k('ADD',x,k('MULTIPLY',y,.18)),92.)),.5)); e2=k('ABSOLUTE',k('SUBTRACT',k('FRACT',k('DIVIDE',k('SUBTRACT',y,k('MULTIPLY',x,.12)),130.)),.5)); hd=k('MULTIPLY',k('MAXIMUM',k('GREATER_THAN',e1,float(os.environ.get('HEDGE','.482'))),k('GREATER_THAN',e2,.487)),k('GREATER_THAN',d,89.)); c=t.mix(c,(.022,.040,.012,1),hd)
    t.out(t.bsdf(Base_Color=c,Roughness=1.,Specular_IOR_Level=.05,Normal=t('Bump',Strength=.9,Distance=.12,Height=n))); return m
def discm(name,color,al):
    return fk.discm(name,color,al)
@mat
def discp(): return discm('discp',(.06,.05,.055),.26)
@mat
def pring():
    return mats.paint('pring',(.030,.031,.034),.42,wear=.1,dust=.05,scuff=.3,edge=0,size=.2)
# ---------------------------------------------------------------- drone 0118
def drone(name='dr',num='0118'):
    C=gk.drone(name,num,withbowl=False,paint='bodyp'); C.disc=[]
    for i,(a) in enumerate((-45,135,45,-135)): q=fk.ring(f'{name}_d{i+1}',.006,.0605,'discp',.0175,72); q.parent=C.root; q.location=(.107*math.cos(a*D),.107*math.sin(a*D),0); C.disc.append(q)
    return C
# ---------------------------------------------------------------- cake
def lump(r,seed,sq=.8,n=20,am=.30):
    """a dollop: a ball pushed in and out at three sizes, with a little peak"""
    q=np.random.default_rng(seed); v,f=uvball(1,1,1,n,n*2//3); v=np.array(v); k=np.ones(len(v))
    for j,fr in enumerate((1.6,3.1,5.7)): a=q.normal(size=(2,3))*fr; p=q.uniform(0,6.3,2); k+=am/(1+j*.9)*np.sin(v@a.T+p).sum(1)/1.4
    u=q.normal(size=3); u[2]=abs(u[2])+.6; u/=np.linalg.norm(u); k+=.45*np.maximum(0,v@u)**9; return v*k[:,None]*np.array((1,1,sq))*r,f
def blob(B,m,at,r,seed,sq=.8,n=20): v,f=lump(r,seed,sq,n); B.add(m,[tuple(x) for x in v],f,at,(0,0,float(np.random.default_rng(seed).uniform(0,360))))
def melt(o,vox,it=6,f=.5):
    """run touching lumps together, as cream does"""
    m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox; m.use_smooth_shade=True; m=o.modifiers.new('s','SMOOTH'); m.iterations=it; m.factor=f; return o
def swirl(B,m,at,r):
    B.tube(m,[(at[0]+r*(1-u)*.62*math.cos(9*u),at[1]+r*(1-u)*.62*math.sin(9*u),at[2]+r*.35+r*1.25*u) for u in np.linspace(0,1,7)],[r*.52,r*.50,r*.44,r*.36,r*.26,r*.15,r*.05],8); v,f=uvball(r,r,r*.55,16,8); B.add(m,v,f,(at[0],at[1],at[2]+r*.25))
CAN=[(.062*math.cos(a),.062*math.sin(a)) for a in np.linspace(.35,.35+2*math.pi,6)[:-1]]
class Cake:
    """whole: with candles. broken: what's left with a drone in it"""
    def __init__(s):
        s.w=empty('cakew'); s.w.location=(0,0,TABLE); B=Builder(); B.lathe('waxw',[(0,0),(.185,0),(.198,.007),(.196,.010),(.180,.005),(0,.005)],seg=72); z=.006
        B.lathe('cream',[(0,z),(CR-.004,z),(CR,z+.004),(CR+.0015,z+CH*.5),(CR,z+CH-.010),(CR-.004,z+CH-.003),(CR-.011,z+CH),(0,z+CH+.0005)],seg=96)
        for i in range(19): a=i*2*math.pi/19; swirl(B,'creamp' if i%2 else 'cream',((CR-.017)*math.cos(a),(CR-.017)*math.sin(a),z+CH),.0125)
        for i in range(26): a=i*2*math.pi/26; blob(B,'creamp',((CR+.003)*math.cos(a),(CR+.003)*math.sin(a),z+.009),.0125,i,.85)
        for i in range(24):           # drips of pink icing down the side
            a=i*2*math.pi/24+.06*math.sin(i*5); h=.030+.022*(math.sin(i*2.7)+1); c,q=math.cos(a),math.sin(a); B.tube('creamp',[((CR-.012)*c,(CR-.012)*q,z+CH-.001),((CR+.001)*c,(CR+.001)*q,z+CH-.006),((CR+.0022)*c,(CR+.0022)*q,z+CH-h)],[.0088,.0080,.0072],8); v,f=uvball(.0078,.0078,.0092,12,8); B.add('creamp',v,f,((CR+.0022)*c,(CR+.0022)*q,z+CH-h))
        for i in range(5): a=.35+math.pi/5+i*2*math.pi/5; s.straw(B,(.096*math.cos(a),.096*math.sin(a),z+CH+.011),i)
        s.straw(B,(0,.0,z+CH+.011),9); B.build('cakeb',parent=s.w,smooth=50); s.fl=[]
        B=Builder()
        for i,(x,y) in enumerate(CAN):
            B.cyl('wax',.0042,.070,(x,y,z+CH+.033),seg=14,bevel=.0008); B.tube('waxw',[(x+.0044*math.cos(q),y+.0044*math.sin(q),z+CH+.002+.064*q/18) for q in np.linspace(0,18,40)],.0009,5); B.tube('signk',[(x,y,z+CH+.067),(x+.0008,y,z+CH+.076)],.0007,5)
        B.build('candles',parent=s.w,smooth=50); s.top=z+CH+.074; v,f=[],[]; pr=[(0,-.002),(.0036,.001),(.0056,.006),(.0052,.012),(.0033,.020),(.0014,.027),(0,.032)]
        for i,(x,y) in enumerate(CAN): B=Builder(); B.lathe('flame',pr,seg=16); o=B.build(f'flame{i}',parent=s.w,smooth=180); o.location=(x,y,s.top); o.visible_shadow=False; s.fl.append(o)
        # ---- broken
        s.b=empty('cakex'); s.b.location=(0,0,TABLE); B=Builder(); B.lathe('waxw',[(0,0),(.185,0),(.198,.007),(.196,.010),(.180,.005),(0,.005)],seg=72); r=np.random.default_rng(4); n=72; A=np.linspace(0,2*math.pi,n,endpoint=False); wob=lambda k,am,sd:am*sum(np.sin(A*j+np.random.default_rng(sd*50+j).random()*6.3)/j**.7 for j in (2,3,5,7))
        R0=CR*1.13+wob(1,.012,1); H1=.082+wob(1,.012,2); ring=lambda rr,zz:[(rr[i]*math.cos(A[i]),rr[i]*math.sin(A[i]),zz[i]) for i in range(n)]; one=np.ones(n)
        inn=[ring(R0*.97,.012*one),ring(R0*.95,H1*.86),ring(R0*.84,H1*.97),ring(R0*.76,H1*.90),ring(R0*.62,H1*.60+wob(1,.006,3)),ring(R0*.38,.034+wob(1,.004,5)),ring(R0*.10,.030*one)]; B.loft('sponge',inn,caps=False); B.add('sponge',[(0,0,.030)]+inn[-1],[(0,i+1,(i+1)%n+1) for i in range(n)])
        for i in range(26): a=r.random()*6.283; q=R0[int(a/6.284*n)]*r.uniform(.35,1.28); blob(B,'sponge',(q*math.cos(a),q*math.sin(a),.012 if q>CR*1.05 else .050),r.uniform(.006,.015),300+i,.8,12)
        for i in range(4): a=(-1.9,-.9,.6,2.6)[i]; s.straw(B,(CR*1.24*math.cos(a),CR*1.24*math.sin(a),.017),20+i,lie=True)
        s.straw(B,(-.105,-.045,H1.mean()+.012),31,lie=True); B.build('cakexb',parent=s.b,smooth=60)
        W=Builder(); K=Builder(); tw=np.random.default_rng(8)
        for j in range(46):       # what is left of the side, squeezed out
            a=j*2*math.pi/46; i=int(a/6.284*n); hh=H1[i]*(1+.10*math.sin(a*5)); 
            for u in np.linspace(.06,.95,5): q=R0[i]*(1.0+.05*math.sin(3.1*u)); W.add('cream',*(lambda v,f:([tuple(x) for x in v],f))(*lump(tw.uniform(.013,.019),j*7+int(u*9),.95,14,.16)),(q*math.cos(a),q*math.sin(a),.008+(hh-.004)*u))
        for j in range(34): a=tw.random()*6.283; i=int(a/6.284*n); q=R0[i]*tw.uniform(.55,.93); blob(W,'cream',(q*math.cos(a),q*math.sin(a),H1[i]*(1.0 if q>R0[i]*.72 else .72)),tw.uniform(.009,.021),400+j,.6)
        for j in range(22): a=tw.random()*6.283; q=CR*tw.uniform(1.14,1.36); blob(W,'cream',(q*math.cos(a),q*math.sin(a),.010),tw.uniform(.009,.022),500+j,.5)
        for j in range(40): a=tw.random()*6.283; i=int(a/6.284*n); u=tw.random(); q=R0[i]*(tw.uniform(.72,1.03) if u<.6 else tw.uniform(1.06,1.28)); blob(K,'creamp',(q*math.cos(a),q*math.sin(a),H1[i]*1.06 if u<.6 else .016),tw.uniform(.009,.018),600+j,.62)
        melt(W.build('cakexw',parent=s.b,smooth=180),.0026); melt(K.build('cakexk',parent=s.b,smooth=180),.0024)
    def straw(s,B,at,seed,lie=False):
        r=np.random.default_rng(seed); t=(r.uniform(70,105),0,r.uniform(0,360)) if lie else (r.uniform(-10,10),r.uniform(-10,10),r.uniform(0,360)); pr=[(0,-.0125),(.0075,-.0120),(.0122,-.0085),(.0138,-.003),(.0128,.004),(.0098,.0115),(.0058,.0180),(.0022,.0214),(0,.0220)]
        with B.at(at,t):
            B.lathe('berry',pr,seg=28)
            for k in range(46): u=r.uniform(-.0085,.018); a=k*2.39996; rr=float(np.interp(u,[p[1] for p in pr[1:-1]],[p[0] for p in pr[1:-1]])); v,f=uvball(.0006,.0006,.0010,6,5); B.add('seedy',v,f,(rr*math.cos(a),rr*math.sin(a),u))
            if lie:
                for k in range(7): a=k*2*math.pi/7; B.add('berryg',[(0,0,-.0128),(.007*math.cos(a-.35),.007*math.sin(a-.35),-.0135),(.0165*math.cos(a),.0165*math.sin(a),-.0110),(.007*math.cos(a+.35),.007*math.sin(a+.35),-.0135)],[(0,1,2,3)])
    def at(s,t,whole=True,wind=0.,lit=1.,broken=False):
        """wind: how hard the flames are pushed, lit: 1 burning, 0 out"""
        show(s.w,whole and not broken); show(s.b,broken)
        for i,o in enumerate(s.fl):
            show(o,whole and not broken and lit>.02); j=.10*math.sin(t*7+i*2.1)+.06*math.sin(t*11.3+i*4.); a=math.atan2(CAN[i][1],CAN[i][0]); w=min(1.25,wind)+.06*j; o.rotation_euler=(-w*math.sin(a)*1.0+.10*j,w*math.cos(a)*1.0,0); k=lit*(1-.25*min(1,wind)); o.scale=(k,k,k*(1+.12*j))
def table():
    B=Builder(); n=96; r=.40; A=np.linspace(0,2*math.pi,n,endpoint=False)
    def ring(rr,z,w): return [((rr+w*math.sin(a*14+.6*math.sin(3*a)))*math.cos(a),(rr+w*math.sin(a*14+.6*math.sin(3*a)))*math.sin(a),z) for a in A]
    B.loft('cloth',[ring(r,TABLE,0),ring(r+.006,TABLE-.004,.001),ring(r+.012,TABLE-.05,.006),ring(r+.020,TABLE-.12,.013),ring(r+.028,TABLE-.17,.017)],caps=False); B.add('cloth',[(0,0,TABLE)]+ring(r,TABLE,0),[(0,i+1,(i+1)%n+1) for i in range(n)])
    for a in (45,135,225,315): B.tube('wood67',[(.10*math.cos(a*D),.10*math.sin(a*D),TABLE-.02),(.31*math.cos(a*D),.31*math.sin(a*D),0)],.016,8)
    return B.build('table',smooth=60)
BP=V((-.17,.56,.20))
def party():
    """presents, bunting on two poles"""
    B=Builder(); G=[((-.80,.52),(.24,.20,.17),'flagb','flagw',18),((-.98,.20),(.15,.15,.13),'flagr','flagw',-25),((-.74,.55),(.13,.12,.09),'flagg','flagr',40,.17),((.92,.60),(.20,.20,.22),'flagr','flagw',12)]
    for g in G:
        (x,y),(a,b,c),m,q,w=g[:5]; z=g[5] if len(g)>5 else 0
        with B.at((x,y,z),(0,0,w)):
            B.box(m,(a,b,c),(0,0,c/2),bevel=.004); B.box(q,(.022,b+.003,c+.003),(0,0,c/2)); B.box(q,(a+.003,.022,c+.003),(0,0,c/2))
            for s in (-1,1): B.tube(q,[(0,0,c),(s*.035,.012,c+.035),(s*.055,0,c+.018),(s*.02,-.008,c+.004),(0,0,c)],.0065,6)
    w,h=.34,BP.z
    with B.at((BP.x,BP.y+.02,0),(0,0,8)):       # the box the bear stands on
        for i in range(3): B.box('wood67',(w,w/3-.006,.016),(0,(i-1)*w/3,h-.008),bevel=.002)
        for a in (-1,1):
            for i in range(2): B.box('wood67',(w-.02,.014,h/2-.018),(0,a*(w/2-.012),h/4-.004+i*h/2-.002),bevel=.002); B.box('wood67',(.014,w-.05,h/2-.018),(a*(w/2-.012),0,h/4-.004+i*h/2-.002),bevel=.002)
    P=[(-1.75,1.35),(1.75,1.35)]
    for x,y in P: B.cyl('mwhite',.018,1.75,(x,y,.87),seg=14); v,f=uvball(.032,.032,.032,16,10); B.add('mred',v,f,(x,y,1.76))
    n=14; pt=lambda u:V((lerp(P[0][0],P[1][0],u),1.35,1.70-.34*4*u*(1-u))); B.tube('flagw',[tuple(pt(u)) for u in np.linspace(0,1,12)],.004,6); C=['flagr','flagw','flagb','flagg']
    for i in range(n): a=pt((i+.2)/n); b=pt((i+.85)/n); m=(a+b)/2-V((0,-.012*math.sin(i*2.),.19)); B.add(C[i%4],[tuple(a),tuple(b),tuple(m)],[(0,1,2)])
    return B.build('party',smooth=40)
def mast(H=104):
    B=Builder(); x,y=MAST.x,MAST.y
    for i in range(H//2): B.cyl('mred' if i%2 else 'mwhite',.085,2.,(x,y,CAKE+1+2*i),seg=28)
    B.cyl('mwhite',.10,CAKE+.2,(x,y,CAKE/2),seg=28)
    for h in range(5,H,5):
        big=h%10==0; w,k=(1.10,.58) if big else (.62,.34)
        with B.at((x,y-.10,CAKE+h)): B.box('signw',(w,.03,k),bevel=.008); B.box('mred',(w,.032,.045),(0,0,-k/2+.022)); B.text('signk',str(h),k*1.02,(0,-.0165,.035),(90,0,0),h=.0006,font=FONT)
    return B.build('mast',smooth=40)
# ---------------------------------------------------------------- the field
def stems(name,n,size,h,seed,nf,fs,wd=.004):
    """a tile of flowering rape: stems, leaves, yellow heads"""
    r=np.random.default_rng(seed); V_=[];F=[];M=[]; o=0
    for i in range(n):
        x,y=r.uniform(-size/2,size/2,2); H=h*r.uniform(.80,1.08); l=r.normal(0,.05,2); P=np.array([[x,y,0],[x+l[0]*.4,y+l[1]*.4,H*.5],[x+l[0],y+l[1],H]]); a=r.random()*3.14; d=np.array([math.cos(a),math.sin(a),0])*wd
        V_+=[P[0]-d,P[0]+d,P[1]+d*.8,P[1]-d*.8,P[2]+d*.4,P[2]-d*.4]; F+=[(o,o+1,o+2,o+3),(o+3,o+2,o+4,o+5)]; M+=[1,1]; o+=6
        for j in range(5):       # leaves
            z=H*r.uniform(.15,.75); b=r.random()*6.28; L=r.uniform(.08,.17)*h; c=P[0]+(P[2]-P[0])*z/H; u=np.array([math.cos(b),math.sin(b),.35]); w=np.array([-math.sin(b),math.cos(b),0])*L*.22; V_+=[c,c+u*L*.5+w,c+u*L*np.array([1,1,.3]),c+u*L*.5-w]; F.append((o,o+1,o+2,o+3)); M.append(1); o+=4
        nb=r.integers(3,6)
        for b in range(nb):      # flowering side shoots
            aa=r.random()*6.28; rr=0 if b==0 else r.uniform(.04,.10)*h; c0=P[2]+np.array([math.cos(aa)*rr,math.sin(aa)*rr,-r.uniform(.02,.16)*h if b else 0]); k=max(2,nf//nb); u=r.normal(size=(k,3)); u/=np.linalg.norm(u,axis=1)[:,None]; c=c0+u*np.array([.030,.030,.045])*h*r.random((k,1))**.4; nrm=u+np.array([0,0,.7]); nrm/=np.linalg.norm(nrm,axis=1)[:,None]; t1=np.cross(nrm,r.normal(size=(k,3))); t1/=np.linalg.norm(t1,axis=1)[:,None]; t2=np.cross(nrm,t1); s=fs*r.uniform(.7,1.2,(k,1))
            for q in range(k): V_+=[c[q]-t1[q]*s[q],c[q]+t2[q]*s[q],c[q]+t1[q]*s[q],c[q]-t2[q]*s[q]]; F.append((o,o+1,o+2,o+3)); M.append(0); o+=4
    me=mesh(name,[tuple(v) for v in V_],F,'rapey'); me.materials.append(mats.get('rapeg')); me.polygons.foreach_set('material_index',np.array(M,np.int32)); return obj(name,me)
PATCH=4.3
def field(sun=(228,52),clouds='fairs'):
    world.sky(sun,1.1,clouds=clouds); g=world.grid; world.plane('turf',-60,60,-60,60,'turf'); R=lambda x,y:np.hypot(x,y+.3)
    # the far field is a flat sheet at the height of the flowers with a hole for the near part
    n=128; A=np.linspace(0,2*math.pi,n,endpoint=False); rr=[34,60,120,300,900,3500]; v=[(q*math.cos(a),q*math.sin(a),1.02) for q in rr for a in A]; f=[(i*n+k,(i+1)*n+k,(i+1)*n+(k+1)%n,i*n+(k+1)%n) for i in range(len(rr)-1) for k in range(n)]; obj('rfar',mesh('rfar',v,f,'rapefar'))
    q0=PATCH+1.7; v=[(q0*math.cos(a),q0*math.sin(a)-.3,z) for z in (0,.95) for a in A]; f=[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)]; o=obj('rwall',mesh('rwall',v,f,'rapein')); o.visible_shadow=False
    v=[(q*math.cos(a),q*math.sin(a)-.3*(q<9),z) for q,z in ((q0,.95),(12,.97),(34.5,1.0)) for a in A]; f=[(i*n+k,(i+1)*n+k,(i+1)*n+(k+1)%n,i*n+(k+1)%n) for i in range(2) for k in range(n)]; obj('rnear',mesh('rnear',v,f,'rapefar'))
    P=[stems(f'ra{i}',11,.50,1.12,i,70,.0125) for i in range(4)]; p=g(-13,13,-13,13,.40,.45,1); p=p[(R(p[:,0],p[:,1])>PATCH+.25*np.sin(np.arctan2(p[:,1],p[:,0])*7))&(R(p[:,0],p[:,1])<12.5)]; scatter('rapea',P,p,scale=np.random.default_rng(3).uniform(.85,1.1,len(p)))
    P=[stems(f'rb{i}',26,1.2,1.12,20+i,34,.028,.007) for i in range(3)]; p=g(-37,37,-37,37,.95,.5,2); q=R(p[:,0],p[:,1]); p=p[(q>12.)&(q<37)]; scatter('rapeb',P,p,scale=np.random.default_rng(5).uniform(.85,1.1,len(p)))
    p=g(-2.6,2.6,-2.6,3.0,.150,.35,1); gk.lawn('lw',p,.030,430,seed=1); p=g(-5.2,5.2,-5.4,5.0,.32,.5,2); q=R(p[:,0],p[:,1]); p=p[((np.abs(p[:,0])>2.5)|(p[:,1]>2.9)|(p[:,1]<-2.5))&(q<PATCH+.6)]; gk.lawn('lf',p,.045,300,.5,seed=2,w=.0028)
    places.far(lo=230,hi=330,n=230,H=(10,17),arc=(0,360)); places.hills((.055,.075,.045),900,95)
def scene(S,near=True):
    field(); table(); party(); mast(); S.c=Cake(); S.d=drone(); S.b=Bear(headset=False); S.x=fk.radio(); hat(S.b); S.cr=creamface(S.b)
    S.sp=[fx.Debris('sp1','creamb',[blobp(i) for i in range(4)],floor=TABLE+.003,k=.7,bounce=0,seed=2),fx.Debris('sp2','creamb',[blobp(i) for i in range(4)],floor=.012,k=.7,bounce=0,seed=5),fx.Debris('sp3','sponge',floor=.012,k=.6,bounce=.12,seed=7),fx.Debris('sp4','creamp',[blobp(i) for i in range(4)],floor=.012,k=.6,bounce=0,seed=9)]
    S.sm=fx.Dust('sm',(.75,.75,.78),(.05,0,0),.55,seed=3)
    world.haze(1500)
def blobp(i): v,f=lump(.5,900+i,(.75,.5,.9,.6)[i%4],12,.34); return ([tuple(x) for x in v],f,0)
def hat(b):
    e=empty('hat',b.head); e.location=(.004,.0,.098); e.rotation_euler=(8*D,-7*D,0); B=Builder(); B.lathe('hatm',[(.0340,0),(.0345,.0015),(.0010,.078),(0,.079)],seg=48); v,f=uvball(.0095,.0095,.0095,16,10); B.add('pom',v,f,(0,0,.080)); B.build('hatb',parent=e,smooth=60); return e
def creamface(b):
    """cream on the bear after it went wrong"""
    e=empty('cface',b.head); B=Builder(); K=Builder(); r=np.random.default_rng(6)
    for i,(y,z,x,q) in enumerate(((.030,.076,.052,.016),(-.034,.040,.052,.014),(.008,.093,.047,.013),(-.010,.026,.075,.010),(.046,.050,.044,.013),(-.046,.078,.036,.012),(-.020,.103,.030,.011),(.020,.022,.070,.008))): blob(B if i%3 else K,'cream' if i%3 else 'creamp',(x,y,z),q,40+i,.75)
    melt(B.build('cf',parent=e,smooth=180),.0016,4); melt(K.build('cfk',parent=e,smooth=180),.0016,4); h=empty('cbody',b.hip); B=Builder(); K=Builder()
    for i,(y,z,q) in enumerate(((.02,.085,.015),(-.025,.060,.017),(.000,.040,.012),(.036,.055,.012))): blob(B if i%2 else K,'cream' if i%2 else 'creamp',(.054,y,z),q,60+i,.8)
    melt(B.build('cb',parent=h,smooth=180),.0016,4); melt(K.build('cbk',parent=h,smooth=180),.0016,4); return (e,h)
# ---------------------------------------------------------------- flights
class Drop:
    """a fall out of the log. Time 0 is the moment the motors are switched on. x to the right, y away, z up over the ground, moved sideways so that it comes down over the cake. way: the direction it drifts in, degrees"""
    def __init__(s,f,way=0.,turn=0.,over=(0,0),ref=None):
        z=np.load(HERE+f'/data/{f}.npz'); P=z['P'].astype(float); s.on=float(z['on']); s.t=P[:,0]-s.on; p=np.c_[P[:,1],-P[:,2],-P[:,3]-FOOT]; w=(s.t>0)&(s.t<4); i=np.flatnonzero(w)[p[w,2].argmin()]; s.tl=s.t[i]; s.low=p[i,2]; j=np.searchsorted(s.t,-.3); d=p[i,:2]-p[j,:2]; r=way*D-math.atan2(d[1],d[0]); c,n=math.cos(r),math.sin(r); q0=p[:,:2]-p[i if ref is None else np.searchsorted(s.t,ref),:2]; s.h=p[:,2]; s.p=np.c_[q0[:,0]*c-q0[:,1]*n+over[0],q0[:,0]*n+q0[:,1]*c+over[1],p[:,2]+CAKE+FOOT]
        q=P[:,4:8]*[1,1,-1,-1]; q=q/np.linalg.norm(q,axis=1)[:,None]; R=Quaternion((0,0,1),r+turn*D); s.q=[]; 
        L=Quaternion((0,0,1),r); 
        for x in q: s.q.append(L@Quaternion(x)@Quaternion((0,0,1),0))
        s.q=np.array([tuple(x) for x in s.q]); s.turn=Quaternion((0,0,1),turn*D)
        for i in range(1,len(s.q)):
            if s.q[i]@s.q[i-1]<0: s.q[i]*=-1
        s.v=-np.gradient(s.p[:,2],s.t); s.rps=P[:,8:12]; dt=np.gradient(s.t)[:,None]; s.a=np.cumsum(s.rps*2*math.pi*dt,0)*np.array((1,1,-1,-1))
    def k(s,t,A): i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); f=cl((t-s.t[i])/(s.t[i+1]-s.t[i])); return A[i]*(1-f)+A[i+1]*f
    def __call__(s,t):
        q=s.k(t,s.q); r=s.k(t,s.rps); return V(s.k(t,s.p)),Quaternion(q/np.linalg.norm(q))@s.turn,r,s.k(t,s.a)
    def height(s,t): return float(s.k(t,s.h))
    def speed(s,t): return float(s.k(t,s.v))
