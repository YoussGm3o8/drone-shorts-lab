"""A glider dropped from 35 km that has to find its way back to a dot. Log: data24/space_92.json (2 kg, 2.2 m wings, flown by ArduPlane, seconds after the drop)"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from r24 import *
from r21 import world
H_=os.path.dirname(os.path.abspath(__file__)); TX=os.path.join(H_,'tex24/')
F=Film('space',exposure=-.7,spp=6)
_d=json.load(open(H_+'/data24/space_92.json')); _k={n:i for i,n in enumerate(_d['keys'].split())}; _R=np.array(_d['rows'],float); _R=_R[np.r_[True,np.diff(_R[:,0])>1e-6]]
L=Path(_R[:,0]-383.81,ned(_R[:,1:4]),nedq(_R[:,4:8]),None,**{k:_R[:,_k[k]] for k in ('tas','g','ail','ele','rud','brake')}); L.v=ned(_R[:,8:11])
P_('wing',(.62,.022,.004),rough=.28,wear=.03,dust=.03,scuff=.1); P_('wing2',(.85,.40,.003),wear=.03,dust=.03,scuff=.1); P_('hull',(.86,.86,.84),rough=.25,wear=.03,dust=.05,scuff=.1); P_('dk',(.02,.022,.026),rough=.5,wear=.05,dust=.05); P_('duck',(1.,.60,.004),rough=.22,wear=0,dust=.0,scuff=.05); P_('bill',(.95,.16,.004),rough=.25,wear=0,dust=0,scuff=.05); P_('cap',(.17,.055,.018),rough=.6,coat=.1,wear=.08,dust=.05); P_('sc',(.05,.20,.85),rough=.8,coat=0,wear=0,dust=0,scuff=0); P_('t_red',(.50,.006,.005),rough=.5,coat=0,wear=.12,dust=.12); P_('t_white',(.82,.82,.80),rough=.5,coat=0,wear=.12,dust=.12)
mats.REG['ew']=lambda:mats.flat('ew',(.9,.9,.9),.1,Coat_Weight=1.); mats.REG['eb']=lambda:mats.flat('eb',(.003,.003,.004),.04,Coat_Weight=1.); mats.REG['lens']=lambda:mats.flat('lens',(.02,.10,.16),.03,Coat_Weight=1.,Specular_IOR_Level=1.)
mats.REG['mk_r']=lambda:mats.tint('mk_r',(1.,.02,.015),11); mats.REG['mk_w']=lambda:mats.tint('mk_w',(1.,1.,1.),9)
HS=1.10; SEG=4; XQ=.052
def chord(y): return .215-.085*(abs(y)/HS)**1.6
def foil(c,a,b,n=9,t=.115):
    """slice of the wing between a and b of its depth, going round"""
    z=lambda u:5*t*c*(.2969*math.sqrt(u)-.126*u-.3516*u*u+.2843*u**3-.1036*u**4); U=[a+(b-a)*(.5-.5*math.cos(math.pi*i/n)) for i in range(n+1)]; cam=lambda u:.03*c*4*u*(1-u)
    return [(XQ-u*c,cam(u)+z(u)) for u in U]+[(XQ-u*c,cam(u)-z(u)*.75) for u in reversed(U)]
def ball(B,m,r,at,sq=(1,1,1),n=28):
    v=[];f=[]
    for i in range(n//2+1):
        for j in range(n): a,b=math.pi*i/(n//2),2*math.pi*j/n; v.append((at[0]+r*sq[0]*math.sin(a)*math.cos(b),at[1]+r*sq[1]*math.sin(a)*math.sin(b),at[2]+r*sq[2]*math.cos(a)))
    for i in range(n//2):
        for j in range(n): f.append((i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n))
    B.add(m,v,f)
class Glider:
    def __init__(s):
        s.root=empty('gl'); s.root.rotation_mode='QUATERNION'; B=Builder(); ell=lambda x,w,h,z:[(x,w*math.cos(a),z+h*math.sin(a)) for a in np.linspace(0,6.2832,36,endpoint=False)]
        B.loft('wing',[ell(x,w,h,z) for x,w,h,z in ((.470,.002,.002,-.012),(.466,.014,.014,-.012),(.452,.028,.028,-.011),(.430,.040,.040,-.009),(.405,.049,.049,-.006))]); B.loft('hull',[ell(x,w,h,z) for x,w,h,z in ((.405,.049,.049,-.006),(.36,.058,.059,-.002),(.30,.063,.066,.0),(.20,.064,.067,.0),(.10,.058,.062,.002),(.0,.046,.052,.004),(-.12,.031,.036,.008),(-.28,.021,.023,.012),(-.50,.016,.017,.016),(-.80,.013,.013,.020),(-.875,.010,.010,.021))]); B.loft('wing2',[ell(x,w*1.012,h*1.012,z) for x,w,h,z in ((-.50,.016,.017,.016),(-.56,.0155,.0164,.0168))])
        B.lathe('dk',[(.046,-.004),(.050,.000),(.050,.005),(.045,.008),(.038,.004),(.036,-.03)],at=(.235,0,.062),seg=36); B.box('dk',(.20,.012,.014),(.18,0,-.068),bevel=.004)
        B.loft('hull',[ell(x,w,h,z) for x,w,h,z in ((.175,.030,.030,.052),(.12,.030,.030,.050),(.04,.018,.018,.044),(-.04,.004,.004,.040))])       # headrest
        for y in (.0,): B.box('wing2',(.17,.004,.02),(-.30,y,.040),bevel=.001)
        c=.12; fin=[(-.76,.0),(-.80,.235),(-.862,.245),(-.862,.0)]; B.plate('hull',[(x,z) for x,z in fin],.011,(0,0,.018),(90,0,0),bevel=.003)
        for y in (1,-1): B.plate('wing',[(-.755,0),(-.785,y*.30),(-.845,y*.31),(-.845,0)][::y],.010,(0,0,.022),bevel=.003); B.plate('wing2',[(-.783,y*.265),(-.787,y*.312),(-.845,y*.312),(-.845,y*.265)][::y],.0112,(0,0,.022),bevel=.002)
        B.tube('steel',[(0,0,.05),(0,0,.075),(.012,0,.085),(.018,0,.075)],.003,8); B.build('hullo',parent=s.root)
        s.el=empty('el',s.root); s.el.location=(-.848,0,.022); B=Builder()
        for y in (1,-1): B.plate('wing2',[(0,y*.018),(0,y*.312),(-.042,y*.305),(-.055,y*.030)][::y],.008,bevel=.002)
        B.build('elev',parent=s.el); s.ru=empty('ru',s.root); s.ru.location=(-.866,0,.018); B=Builder(); B.plate('wing2',[(0,.012),(0,.245),(-.055,.235),(-.068,.03)],.008,(0,0,0),(90,0,0),bevel=.002); B.build('rudd',parent=s.ru)
        s.w={}; s.al={}; s.br={}
        for sd in (1,-1):
            par=s.root; s.w[sd]=[]; dy=HS/SEG
            for k in range(SEG):
                e=empty(f'w{sd}{k}',par); e.location=(0,0,.034) if k==0 else (0,sd*dy,0); y0,y1=k*dy,(k+1)*dy; ail=k>=2; end=.76 if ail else 1.; B=Builder(); ys=[y0-(.004 if k else 0),y0+dy*.5,y1]+([y1+.012,y1+.022] if k==SEG-1 else []); rings=[]
                for y in ys: q=1. if y<=HS else (.86 if y<HS+.015 else .45); rings.append([(XQ-(XQ-x)*q-(1-q)*.06,sd*(y-y0),z*q) for x,z in foil(chord(min(y,HS)),0,end)])
                B.loft('wing2' if k==SEG-1 else 'wing',rings)
                if k==1:
                    for a,b in ((.35,.46),): B.loft('hull',[[(x,sd*(y),z*1.03+(.0004 if z>0 else -.0004)) for x,z in foil(chord(y0+y),0,1.)] for y in (dy*a,dy*b)])
                B.build('wg',parent=e); par=e; s.w[sd].append(e)
                if ail:
                    h=empty('ah',e); c0,c1=chord(y0),chord(y1); xh=XQ-.77*(c0+c1)/2; h.location=(xh,0,.004); r=[[(x-xh,sd*(y-y0),z-.004) for x,z in foil(chord(y),.77,1.,5)] for y in (y0+.006,y1-.006)]; B=Builder(); B.loft('hull',r); B.build('ai',parent=h); s.al.setdefault(sd,[]).append(h)
            b=empty('bh',s.w[sd][1]); b.location=(-.022,sd*.16,.012); B=Builder(); B.box('t_red',(.004,.17,.050),(0,0,.022),bevel=.001); [B.cyl('dk',.007,.006,(0,y,.026),'x',12) for y in (-.06,-.02,.02,.06)]; B.build('brk',parent=b); s.br[sd]=b
        # the pilot
        s.dk=empty('dk',s.root); s.dk.location=(.232,0,.060); B=Builder(); ball(B,'duck',.040,(0,0,.006),(1.05,.88,.95)); B.build('db',parent=s.dk)
        s.hd=empty('hd',s.dk); s.hd.location=(.006,0,.046); B=Builder(); ball(B,'duck',.0335,(0,0,.022)); ball(B,'bill',.0165,(.036,0,.015),(1.15,1.15,.34)); ball(B,'bill',.0135,(.032,0,.0095),(1.1,1.1,.34))
        n=28; v=[];f=[]
        for i in range(9):
            for j in range(n): a,b=1.72*i/8,2*math.pi*j/n; v.append((-.0035+.0352*math.sin(a)*math.cos(b)*(1 if math.cos(b)<0 else .93),.0352*math.sin(a)*math.sin(b),.0245+.0352*math.cos(a*(1 if math.cos(b)<.35 else .62))))
        for i in range(8):
            for j in range(n): f.append((i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n))
        B.add('cap',v,f)
        for y in (1,-1):
            with B.at((.0245,y*.0135,.031),(0,0,y*22)): B.lathe('ew',[(0,-.004),(.0098,-.003),(.0105,.002),(.008,.0045),(0,.0052)],axis='x',seg=24); B.lathe('eb',[(0,.0040),(.0048,.0048),(.0035,.0066),(0,.0070)],at=(0,-y*.001,.0008),axis='x',seg=20)
            with B.at((.012,y*.0125,.0555),(0,-38,y*14)): B.lathe('steel',[(.0082,-.004),(.0112,-.003),(.0112,.003),(.0086,.004)],axis='x',seg=24); B.lathe('lens',[(0,.0015),(.0090,.0015),(.0085,-.002),(0,-.002)],axis='x',seg=24)
            ball(B,'cap',.0095,(-.004,y*.0345,.014),(1,.4,1.2))
        B.tube('dk',[(.0085*math.cos(a)-.0035+.0275*math.cos(a),.0362*math.sin(a),.047+.004*math.cos(a)) for a in np.linspace(.55,5.73,24)],.0024,6); B.build('dh',parent=s.hd)
        B=Builder(); B.tube('sc',[(.027*math.cos(a)+.003,.027*math.sin(a),.040+.003*math.cos(a*2)) for a in np.linspace(0,6.2832,28)],.0082,10); B.build('sr',parent=s.dk); s.sc=[]
        for q in (0,1):
            par=s.dk
            for k in range(6): e=empty('sc',par); e.location=(-.022,.008-.016*q,.043) if k==0 else (-.024,0,0); B=Builder(); w=.0085+.0012*k; B.loft('sc',[[(x,-w,.0014),(x,w,.0014),(x,w,-.0014),(x,-w,-.0014)] for x in (.002,-.012,-.026)]); B.build('sp',parent=e); s.sc.append((e,k,q)); par=e
    def pose(s,t,p=(0,0,0),q=None,wt=0.,look=(0,0),wind=1.,flex=None,shake=0.):
        """t log seconds, wt film seconds for what flutters. look: head turn left and up in degrees"""
        s.root.location=p; s.root.rotation_quaternion=L.quat(t) if q is None else q; a=math.radians(23)*L.get('ail',t); g=L.get('g',t) if flex is None else flex; r=math.radians
        for sd in (1,-1):
            for k,e in enumerate(s.w[sd]): e.rotation_euler=(sd*r((4.5 if k==0 else 0)+g*(.9+.7*k)+shake*math.sin(wt*47+k+sd)*(k+1)*.35),0,0)
            for h in s.al[sd]: h.rotation_euler=(0,-sd*a,0)
            s.br[sd].rotation_euler=(0,r(-88*(1-L.get('brake',t))),0); show(s.br[sd].children[0],L.get('brake',t)>.02)
        s.el.rotation_euler=(0,-r(24)*L.get('ele',t),0); s.ru.rotation_euler=(0,0,-r(24)*L.get('rud',t)); s.hd.rotation_euler=(0,r(-look[1]),r(look[0])); s.dk.rotation_euler=(r(3*math.sin(wt*21))*wind,r(-4*wind+1.5*math.sin(wt*27)*wind),0)
        for e,k,q_ in s.sc: e.rotation_euler=(r((14*math.sin(wt*15-k*.9+q_*2))*wind),r((1-wind)*(-34 if k<2 else -4)+(9+4*k)*math.sin(wt*31*max(wind,.3)-k*1.15+q_*1.7)*wind+(-3 if k else -14)*wind),r(11*math.sin(wt*23-k*1.0+q_)*wind))
        return V(p)
# ---- the ground from very high. one unit is 100 m, the curve is drawn six times too strong
RE=1060.; KM=10.; DOT=V((0,0,0)); HZ=(.22,.46,.95)
def cap_(name,h,rmax,m,nr=70,na=128):
    v=[(0,0,0)];f=[]
    for i in range(1,nr+1):
        a=rmax/(RE+h)*(i/nr)**1.5
        for j in range(na): b=2*math.pi*j/na; v.append(((RE+h)*math.sin(a)*math.cos(b),(RE+h)*math.sin(a)*math.sin(b),(RE+h)*math.cos(a)-RE))
    v[0]=(0,0,h)
    v+=[(0,0,h)]*na; k0=1+nr*na
    for j in range(na): f.append((k0+j,1+j,1+(j+1)%na,k0+(j+1)%na))
    for i in range(nr-1):
        for j in range(na): f.append((1+i*na+j,1+(i+1)*na+j,1+(i+1)*na+(j+1)%na,1+i*na+(j+1)%na))
    return geo.obj(name,geo.mesh(name,v,f,m,smooth=True))
def groundm(name,img,size,al=False,gain=4.4,far=2900.):
    m,t=mats.new(name); tc=t('TexCoord').outputs['Object']; mp=t('Mapping',Scale=(1/size,1/size,0)); t.set(mp.inputs[0],tc); im=t.img(TX+img,mp.outputs[0]); d=t('CameraData').outputs['View Distance']; hz=t.m('SUBTRACT',1,t.m('POWER',2.718,t.m('DIVIDE',d,-far)))
    col=t.mix(t('HueSaturation',Saturation=1. if al else 1.35,Value=1.,Color=im.outputs[0]) ,(*HZ,1),hz); e=t('Emission',Color=col,Strength=gain)
    if al: e=t('MixShader',i0=im.outputs[1],i1=t('BsdfTransparent'),i2=e)
    t.out(e); m['mp']=mp.name; return m,mp
def beam(size,h,alpha=.55):
    """the marker: red and white rings lying on the ground, and a thin light standing on it"""
    e=empty('mk'); e.rotation_mode='QUATERNION'; B=Builder(); z=.0
    for k,(a,b,m) in enumerate(((0,.30,'mk_r'),(.30,.62,'mk_w'),(.62,1.,'mk_r'))): n=48; v=[(size*r*math.cos(q),size*r*math.sin(q),0) for r in (max(a,.001),b) for q in np.linspace(0,6.2832,n,endpoint=False)]; B.add(m,v,[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)])
    B.build('mkr',parent=e); mats.REG['mk_b']=lambda:beamm(h,alpha); B=Builder(); B.cyl('mk_b',size*.07,h,(0,0,h/2),seg=16); o=B.build('mkb',parent=e); o.visible_shadow=False; o.visible_diffuse=False; return e
def beamm(h,alpha):
    m,t=mats.new('mk_b'); z=t('SeparateXYZ',Vector=t('TexCoord').outputs['Object']).outputs[2]; a=t.m('MULTIPLY',alpha,t.m('SUBTRACT',1,t.m('DIVIDE',z,h),clamp=True)); t.out(t('MixShader',i0=a,i1=t('BsdfTransparent'),i2=t('Emission',Color=(1.,.05,.03),Strength=12))); return m
SUN=(146,33)
def sunlamp(sun,e,c=(1,.95,.88)):
    az,el=map(math.radians,sun); l=bpy.data.lights.new('sun','SUN'); l.energy=e; l.color=c; l.angle=math.radians(.6); o=geo.obj('sun',l); o.rotation_euler=V((-math.cos(az)*math.cos(el),-math.sin(az)*math.cos(el),-math.sin(el))).to_track_quat('-Z','Y').to_euler()
from r21 import geo
@F.scene('hi')
def hi(S):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; w.node_tree.nodes.clear(); t=mats.T(w.node_tree); z=t('SeparateXYZ',Vector=t('TexCoord').outputs['Generated']).outputs[2]; el=t.m('MULTIPLY',t.m('ARCSINE',z),57.2958); S.dip=t('Value'); S.dip.outputs[0].default_value=-14; x=t.m('MAXIMUM',t.m('SUBTRACT',el,S.dip),0)
    g=lambda k:t.m('POWER',2.718,t.m('DIVIDE',x,-k)); a=t.mix((0,0,0,1),(.42,.70,1.,1),g(1.1)); b=t.mix((0,0,0,1),(.035,.15,.55,1),g(4.2)); c=t.mix((0,0,0,1),(.004,.014,.055,1),g(16.)); q=t('VectorMath',{'operation':'ADD'}); t.set(q.inputs[0],a); t.set(q.inputs[1],b); q2=t('VectorMath',{'operation':'ADD'}); t.set(q2.inputs[0],q.outputs[0]); t.set(q2.inputs[1],c); S.blue=t('Value'); S.blue.outputs[0].default_value=0; q3=t('VectorMath',{'operation':'ADD'}); t.set(q3.inputs[0],q2.outputs[0]); t.set(q3.inputs[1],t.mix((0,0,0,1),t.mix((.018,.060,.23,1),(.07,.20,.50,1),g(14.)),S.blue.outputs[0])); t.set(t('OutputWorld').inputs[0],t('Background',Color=q3.outputs[0],Strength=5.5))
    try: w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=256
    except Exception: pass
    sunlamp(SUN,25); S.g=empty('earth'); m1,S.m1=groundm('g_hi','land_hi.png',2050.); m2,S.m2=groundm('c_hi','cloud_hi.png',1230.,True,6.6); S.e1=cap_('land',0,900,m1); S.e2=cap_('cloud',26.,900,m2); S.e1.parent=S.g; S.e2.parent=S.g
    for o in (S.e1,S.e2): o.visible_shadow=False
    S.mk=beam(17,150); S.mk.parent=S.g; S.gl=Glider(); B=Builder(); B.tube('dk',[(0,0,0),(0,0,30)],.004,8); B.cyl('steel',.012,.05,(0,0,.02),seg=16,bevel=.003); S.line=B.build('line'); S.wh=fx.Dust('wisp',(.90,.94,1.),(0,0,0),1.); r=np.random.default_rng(4)
    for i in range(110): S.wh.add(i*.05-1.,(-15,float(r.uniform(-3.4,3.4)),float(r.uniform(-2.8,1.5))),(24,0,0),n=3,spread=.6,size=(.5,1.7),life=(1.4,1.6),box=(.8,.5,.3),k=.02,a=.17,rise=0)
def earth(S,t,h=None,mk=True,pulse=0.,blue=0.,zoom=1.,mks=1.):
    p=L.pos(t); h=(p.z/1000 if h is None else h)*KM; S.g.location=(0,0,-h); S.dip.outputs[0].default_value=-math.degrees(math.acos(RE/(RE+h)))
    for m in (S.m1,S.m2): s=zoom/(2050. if m is S.m1 else 1230.); m.inputs[3].default_value=(s,s,0); m.inputs[1].default_value=(p.x/1000*KM*s+.36,p.y/1000*KM*s+.42,0)
    d=V((-p.x,-p.y,0))*KM/1000; r=max(d.length,1e-3); a=r/RE; u=d/r; n=u*math.sin(a)+V((0,0,math.cos(a))); S.mk.location=n*RE-V((0,0,RE))+n*3; S.mk.rotation_quaternion=V((0,0,1)).rotation_difference(n); S.mk.scale=[mks*(1+.25*pulse)]*2+[mks]; S.blue.outputs[0].default_value=blue; show(S.mk,mk); return S.mk.location+S.g.location
def bod(t,o,p=V((0,0,0)),q=None): return p+(L.quat(t) if q is None else q)@V(o)
def cb(q_,e,a,fov,p=V((0,0,0)),q=None,**k):
    """a camera bolted to the plane, so the plane stays still and the world turns"""
    Q=L.quat(q_) if q is None else q; e=p+Q@V(e); a=p+Q@V(a); up=Q@V((0,0,1)); d=(a-e).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); cam(e,a,fov,roll=math.degrees(math.atan2(up.dot(r),up.dot(u)))*-1,**k)
def puls(t): return max(0,math.sin(t*9))
C=mats.T
def tint_(W,H): pass
# ---- the film
@F.shot(.95,'hi',exposure=-.88)
def drop(S,t):
    q=max(0,t*1.02+.03); p=L.pos(q)-L.pos(0); earth(S,0,mk=False); S.gl.pose(q,p,L.quat(0).slerp(L.quat(q),.6),wt=t,look=(-32-8*t,24),wind=.25+.5*cl(t),flex=.7*math.exp(-6*max(t,0))*math.cos(t*30)); show(S.line,True); S.line.location=(0,0,.088); S.line.rotation_euler=(.10*math.sin(t*9),.07*math.sin(t*12),0)
    cam((.50+.1*t,1.12,.62+.05*t),V((0,.05,.00)).lerp(p,.55),66,focus=p+V((0,.2,.05)),fstop=11,t=t,held=.6)
@F.shot(1.0,'hi',exposure=-.88)
def dot(S,t):
    q=lerp(4.9,6.6,t); show(S.line,False); d=earth(S,q,pulse=puls(t)).normalized(); S.gl.pose(q,wt=t,wind=.5,look=(20*math.sin(t*6),0)); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); cam(-d*lerp(2.0,1.7,t)+u*.72+r*.15,d*1.5+u*.62,60,focus=1.9,fstop=11,t=t,held=.8)
@F.shot(1.9,'hi',exposure=-.88)
def air(S,t):
    q=lerp(6.4,12.2,t/1.9); show(S.line,False); earth(S,q,mk=False); S.gl.pose(q,wt=t,wind=.6,look=(lerp(0,155,ease(t,.25,.55))+12*math.sin(t*19),12)); cb(q,(-1.20,.34,.30),(.05,.02,.03),58,focus=1.1,fstop=11,t=t,held=1.)
@F.shot(2.5,'hi',exposure=-.88)
def bite(S,t):
    q=lerp(14.5,28.,t/2.5); show(S.line,False); earth(S,q,mk=False); S.gl.pose(q,wt=t,wind=1.,shake=.35*ease(t,.4,1.6)); v=L.vel(q).normalized(); r=v.cross(V((0,0,1))).normalized(); u=r.cross(v); cam(-v*lerp(1.45,1.25,t/2.5)+r*lerp(.55,.15,t/2.5)+u*lerp(.70,.50,t/2.5),v*.25,64,focus=1.6,fstop=11,t=t,held=1.4)
@F.shot(1.8,'hi',exposure=-.88)
def back(S,t):
    q=lerp(412,432,t/1.8); show(S.line,False); d=earth(S,q,pulse=puls(t)).normalized(); S.gl.pose(q,wt=t,wind=.8,look=(20*math.sin(t*3)+30,62)); h=L.quat(q)@V((1,0,0)); h.z=0; h.normalize(); D=(d-h*.27).normalized(); r=D.cross(V((0,0,1))).normalized(); e=-D*1.55+h*.10; at=V((0,0,0))+h*.22; dd=(at-e).normalized(); r0=dd.cross(V((0,0,1))).normalized(); u0=r0.cross(dd); cam(e,at,64,focus=1.5,fstop=11,roll=-math.degrees(math.atan2(h.dot(r0),h.dot(u0))),t=t,held=.7)
# ---- 13 to 8 km up: a carpet of cloud far below, the wind blows from the nose
def drift(S,q,t): show(S.line,False); return earth(S,q,h=L.pos(q).z/1000,pulse=puls(t),blue=.8,zoom=2.6,mks=.62)
@F.shot(1.3,'hi',exposure=-.88)
def wind(S,t):
    drift(S,3420+60*t,t); S.wh.at(t); q=nedyaw(90,-3+2*math.sin(t*13),4*math.sin(t*9)); S.gl.pose(3420+t,(.05*t,0,.02*math.sin(t*17)),q,wt=t,wind=1.25,look=(-14+8*math.sin(t*23),4),flex=1.2,shake=.8); cam((-.93,.98,.36),(-.02,-.02,.03),54,focus=1.1,fstop=9,t=t,held=2.2)
@F.shot(1.9,'hi',exposure=-.88)
def blown(S,t):
    q=3600+(4640-3600)*ease(t,-.3,1.95); d=drift(S,q,t); S.wh.at(t+3.); Q=nedyaw(90,-3+2*math.sin(t*13),5*math.sin(t*8)); S.gl.pose(q,(.10*t,0,.02*math.sin(t*17)),Q,wt=t+1.3,wind=1.25,look=(8*math.sin(t*16),-12),flex=1.2,shake=.8); cam((1.28,.42,.66),(-.35,0,-.10),62,focus=1.2,fstop=11,t=t,held=2.)
@F.shot(1.7,'hi',exposure=-.88)
def lone(S,t):
    drift(S,4680,t); S.gl.pose(4700+t,(0,0,-.25*t),nedyaw(90,-5,3*math.sin(t*2)),wt=t,wind=.6,flex=1.); k=1-math.exp(-1.6*t); cam((-2.7-1.2*k,3.9+1.5*k,.35),(0,-.3-.25*k,-.75-.45*k),50,t=t,held=.5)
def nedyaw(west,pit,rol):
    """nose along -x, pitch and bank in degrees"""
    return Euler((math.radians(rol),math.radians(-pit),math.radians(90+west))).to_quaternion()
# ---- out of the cloud
@F.scene('low')
def low(S):
    world.sky((35,30),1.2,clouds='fair'); m,t=mats.new('lo'); tc=t('NewGeometry').outputs['Position']; im=t.img(TX+'land_lo.png',t.scale(tc,1/6200.,(.27,.61,0))); t.out(t.bsdf(Base_Color=t('HueSaturation',Saturation=1.3,Value=1.15,Color=im.outputs[0]),Roughness=1.,Specular_IOR_Level=.1)); world.plane('gl',-160000,160000,-160000,160000,m,-900); bpy.context.scene.camera.data.clip_end=4e5; S.gl=Glider(); S.mk=beam(52,420,.8); S.rw=world.plane('rw',-14,14,-450,500,'dk',-898)
    S.wh=fx.Dust('wisp',(.93,.95,.98),(0,0,0),1.); r=np.random.default_rng(4)
    for i in range(34): S.wh.add(i*.05-1.3,(float(r.uniform(-1.6,1.6)),13,float(r.uniform(-4.4,-1.2))),(0,-17,2.2),n=8,spread=.8,size=(1.3,2.6),life=(1.5,1.7),box=(1.6,.8,1.),k=.02,a=.55,rise=0)
    world.haze(5200.)
@F.shot(2.3,'low',exposure=-.5)
def through(S,t):
    q=8936+t; S.wh.at(t); S.gl.pose(q,(0,0,0),wt=t,wind=.9,look=(10*math.sin(t*4),-6),shake=.5*(1-ease(t,.6,1.2))); S.mk.location=(-330,1400-60*t,-896); S.rw.location=(-330,1400-60*t,0); cam((.44,-1.02,.52),(-.02,.45,-.14),60,focus=1.,fstop=11,t=t,held=1.6*(1-.6*ease(t,.6,1.3)))
# ---- the landing
@F.scene('land')
def land(S):
    bpy.context.scene.camera.data.clip_end=4e4
    places.airstrip((35,34),'fair',width=9,grassr=(84,140)); B=Builder()
    for k,m in enumerate(('t_red','t_white','t_red','t_white','t_red')): a,b=k*.5,(k+1)*.5; n=72; v=[(r_*math.cos(q),r_*math.sin(q),0) for r_ in (max(a,.001),b) for q in np.linspace(0,6.2832,n,endpoint=False)]; B.add(m,v,[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)])
    o=B.build('bull'); o.location=(0,Y0,.005); S.gl=Glider(); S.dust=fx.Dust('dust',(.22,.21,.19),(.3,0,0),1.); q=TD
    for i in range(26): p=gp(q+i*.05); S.dust.add(i*.05,(p.x,p.y-.05,.03),(0,float(L.vel(q+i*.05).y)*.25,.5),n=4 if i else 18,spread=.5,size=(.07,.45),life=(.5,1.1),box=(.10,.08,.02),k=2.5,a=.09)
    world.haze(900.)
TD=8966.93
Y0=60.
def gp(q): p=L.pos(q); p.y+=Y0; p.z=max(p.z+.0,.078); return p
@F.shot(1.25,'land',exposure=-.5)
def fin(S,t):
    q=8963.6+t*1.0; p=gp(q); S.gl.pose(q,p,wt=t,wind=.9,look=(0,-14)); cam(p+V((.62,-1.62,.62)),p+V((-.02,1.1,-.28)),58,focus=1.6,fstop=11,t=t,held=1.2)
@F.shot(1.15,'land',exposure=-.5)
def touch(S,t):
    q=TD-.42+t*.75; p=gp(q); S.gl.pose(q,p,wt=t,wind=.8,look=(-20,0),shake=1.2*math.exp(-4*max(q-TD,0)) if q>TD else 0); S.dust.at(q-TD); e=V((1.75,Y0-13.2,.20)); cam(e,p+V((0,.10,.05)),46,focus=p,fstop=6,t=t,held=.5,hits=[((TD-(TD-.42))/.75,1.6)])
@F.shot(1.35,'land',exposure=-.5)
def slide(S,t):
    q=TD+.62+t*1.15; p=gp(q); S.gl.pose(q,p,wt=t,wind=.7*(1-.7*ease(t,0,1.3)),look=(0,0)); S.dust.at(q-TD); cam((.95,Y0-.4,.26),p+V((.0,.15,.09)),40-7*t,focus=p+V((0,.25,.1)),fstop=5,t=t,held=.6)
@F.shot(1.45,'land',exposure=-.5)
def stop(S,t):
    q=8969.5+t*.7; p=gp(q); S.gl.pose(q,p,wt=t,wind=.18,look=(-55*ease(t,.15,.5),-10+4*math.sin(t*4))); cam(p+V((1.35-.15*t,-1.05,.95)),p+V((-.28,1.0,-.12)),58,focus=1.4,fstop=9,t=t,held=.5)
@F.shot(.75,'land',exposure=-.5)
def loop(S,t):
    q=8970.6+t*.4; p=gp(q); Q=L.quat(q); f=Q@V((1,0,0)); f.z=0; f.normalize(); r=V((f.y,-f.x,0)); u=ease(t,.0,.62); S.gl.pose(q,p,wt=t,wind=.18,look=(-32,lerp(-5,24,u))); o=lambda a:p+r*a[0]+f*a[1]+V((0,0,a[2])); cam(o((lerp(.62,.50,u),lerp(1.30,1.12,u),lerp(.42,.62,u))),o((0,.05,lerp(.06,0,u))),66,focus=1.2,fstop=11,t=t,held=.5)
# ---- words
T0=lambda n:F.start(n); km=lambda t:F.at(int(t*30))
def track(n,a,b,k='tas'):
    """a log value for the number box: time in the shot to time in the log"""
    x=[y for y in F.shots if y.name==n][0]; return lambda t:L.get(k,a+(b-a)*cl((t-T0(n))/x.dur))
F.text(-.2,.93,'Dropped from\n*35 km* up.',hook=True)
F.text(T0('dot')+.02,T0('air'),'Can it hit\nthat *dot?*',y=330)
F.text(T0('air')+.0,T0('bite'),'No air.\n*No steering.*',y=590); va=track('air',6.4,12.2); vb=track('bite',14.5,28.)
F.number(T0('air'),T0('bite')+2.5,lambda t:f'{(va if t<T0("bite") else vb)(t)*3.6:.0f}','km/h',y=300,size=190)
F.text(T0('back')+.1,T0('wind'),'Made it *back!*',y=330)
F.text(T0('wind')+.05,T0('blown'),'But the *wind*\nis faster.',y=330)
def dist(t): q=3600+(4640-3600)*ease(t-T0('blown'),-.3,1.95); p=L.pos(q); return math.hypot(p.x,p.y)/1000
F.number(T0('blown'),T0('lone')+.55,lambda t:f'{dist(min(t,T0("lone")-.01)):.0f}','km away',y=300,size=190); F.text(T0('blown')+.1,T0('lone'),"It's going\n*backward.*",y=590)
F.text(T0('lone')+.65,T0('through')+.3,'Lower down,\n*less wind.*',y=330)
F.text(T0('through')+1.0,T0('fin'),'*There* it is!',y=330)
F.number(T0('stop')+.3,T0('loop')+.5,lambda t:'3','m away',y=300,size=190)
def squeak(d=.16,f0=950,f1=1650,seed=0,rough=0.):
    """the rubber duck"""
    from r21 import sound as so; n=int(d*so.SR); u=np.arange(n)/n; f=(f0+(f1-f0)*np.sin(np.pi*np.minimum(1,u*1.25))**.8)*(1+.012*np.sin(u*d*6.283*38)); ph=6.283*np.cumsum(f)/so.SR; x=np.sin(ph+.9*np.sin(ph))+.35*np.sin(2*ph+.5)+.16*np.sin(3*ph); no=so.band(so.noise(n,seed+9),1800,7000)*.25; return (x*.5+no)*np.minimum(1,u*30)*np.clip((1-u)*7,0,1)*.6
def snd(m):
    s=T0; ts=np.arange(0,F.dur,.02); K=[('drop',2,7),('dot',10,15),('air',18,30),('bite',34,46),('back',9,9),('wind',42,47),('blown',44,50),('lone',5,4),('through',30,24),('fin',19,18),('touch',16,12),('slide',9,2),('stop',2.4,2.4),('loop',2.,1.5)]; v=[]
    for t in ts: n,a,b=[x for x in K if s(x[0])<=t+1e-6][-1]; d=[y for y in F.shots if y.name==n][0].dur; v.append(lerp(a,b,cl((t-s(n))/d)))
    m.air(ts,np.array(v)*(1+.12*np.sin(ts*9)+.08*np.sin(ts*23)),.62)
    m.hit('metal',.02,.75); m.hit('wood',.03,.35); m.hit('thud',.02,.6,boomy=.8); m.whoosh(.42,.8,.7); m.add(squeak(.22,900,1750,1),.20,.34); m.pop(s('dot')+.05,.45); m.pop(s('dot')+.40,.35); m.add(squeak(.11,1100,1500,2),s('air')+.62,.26); m.add(squeak(.15,1200,1900,3),s('air')+.80,.30); m.whoosh(s('air')+1.6,.9,.6); m.whoosh(s('bite')+1.0,1.4,1.1)
    for k in range(9): m.hit('wood',s('bite')+.5+.13*k,.07+.02*k)
    m.pop(s('back')+.1,.5); m.add(squeak(.13,950,1500,4),s('back')+.55,.24); m.add(squeak(.13,1050,1700,5),s('back')+.72,.24); m.whoosh(s('wind')+.12,.7,1.2); m.whoosh(s('wind')+.95,.6,.8); m.whoosh(s('blown')+.5,.7,.9); m.whoosh(s('blown')+1.3,.7,.9)
    for k in range(10): m.tick(s('blown')+.1+.17*k,.5)
    m.add(squeak(.30,1150,820,6),s('lone')+.35,.22); m.whoosh(s('through')+.25,.9,.9); m.whoosh(s('through')+.95,.8,.7); m.pop(s('through')+1.02,.55); m.add(squeak(.12,1100,1800,7),s('through')+1.25,.28); m.add(squeak(.12,1200,1950,8),s('through')+1.42,.28); H=s('touch')+.56
    m.hit('thud',H,1.,boomy=.8); m.hit('metal',H+.01,.4); m.hit('wood',H+.02,.6); m.add(squeak(.18,1000,2000,9),H+.10,.42); m.hit('thud',H+.33,.45,boomy=.4)
    from r21 import sound as so; n=int(2.*so.SR); u=np.arange(n)/so.SR; m.add(so.band(so.noise(n,12),350,3800)*np.exp(-u*1.25)*np.minimum(1,u*40)*.8,H+.02,.34)
    m.pop(s('stop')+.32,.6); m.add(squeak(.12,1050,1600,10),s('stop')+.75,.30); m.add(squeak(.20,1150,1900,11),s('stop')+.92,.32); m.riser(s('bite')+1.2,1.6,.35); m.riser(H,1.5,.4); m.riser(F.dur-.02,.8,.3)
    m.music(s('bite')+.05,hush=(s('lone')+.02,s('through')+.9),hits=[H],end=F.dur,mood='epic'); m.room='open'
F.sound=snd
if __name__=='__main__': F.main()
