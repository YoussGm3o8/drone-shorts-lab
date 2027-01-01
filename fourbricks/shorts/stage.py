"""The game show: four podiums on a stair, a runway towards the camera, a crowd, the drones, the bricks, the rope, a host and a goat. x towards the camera, y to the right of the picture, z up, metres."""
import bpy, math, os, numpy as np
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, craft, fx
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh, scatter
from r21.mats import mat, new
import bk
from bk import Bear, uvball, egg
HERE=os.path.dirname(os.path.abspath(__file__)); D=math.pi/180
DX,DY,DZ=1.6,.62,.62; PH,PR=1.0,.75                 # the stair, and the podium as it was in the flights
FL_=[V((-DX*(3-i),(-DY,DY)[i%2],DZ*(3-i))) for i in range(4)]; TOP=[p+V((0,0,PH)) for p in FL_]      # floor and top of podium 1 to 4
COL=[(.05,.35,1.),(1.,.62,.03),(.06,.85,.22),(1.,.08,.42)]
MOT=[V((.2298*a,.2298*b,0)) for a,b in ((1,-1),(-1,1),(1,1),(-1,-1))]; CW=[1,1,-1,-1]; PZ=.05; R_=.19    # front right, back left, front left, back right
# ---------------------------------------------------------------- materials
@mat
def shellw(): return mats.paint('shellw',(.80,.80,.78),.24,coat=.8,wear=.08,dust=.03,scuff=.2,under=(.1,.1,.1),under_metal=0,size=.5,edge=0)
@mat
def tealm(): return mats.paint('tealm',(.0,.30,.42),.28,coat=.7,wear=.08,dust=.03,scuff=.2,under=(.1,.1,.1),under_metal=0,size=.5,edge=0)
@mat
def propk(): return mats.paint('propk',(.04,.042,.046),.3,coat=.3,wear=.1,dust=.02,scuff=.3,size=.4,edge=0)
@mat
def proptip(): return mats.paint('proptip',(.0,.42,.60),.3,coat=.3,wear=.1,dust=.02,scuff=.3,size=.4,edge=0)
@mat
def strapy(): return mats.paint('strapy',(.86,.60,.02),.75,wear=0,dust=.05,scuff=.2,edge=0,size=.3)
@mat
def ropem():
    m,t=new('ropem'); p=t('TexCoord').outputs['Object']; w=t('TexWave' if 0 else 'Wave',Vector=p,Scale=40.,Distortion=1.); t.out(t.bsdf(Base_Color=t.mix((.62,.47,.27,1),(.34,.23,.11,1),w.outputs[1]),Roughness=.9)); return m
@mat
def brickm():
    """a red clay facing brick: rough, sandy, darker burnt patches"""
    m,t=new('brickm'); p=t('TexCoord').outputs['Object']; a=t('Noise',Vector=p,Scale=9.,Detail=4.).outputs[0]; b=t('Noise',Vector=p,Scale=70.,Detail=5.).outputs[0]; c=t('Noise',Vector=p,Scale=420.,Detail=2.).outputs[0]
    k=t.mix((.56,.135,.055,1),(.36,.070,.032,1),t.ramp(a,.35,.68)); k=t.mix(k,(.66,.26,.13,1),t.m('MULTIPLY',t.ramp(b,.52,.72),.55)); k=t.mix(k,(.14,.045,.03,1),t.m('MULTIPLY',t.ramp(b,.42,.30),.6))
    t.out(t.bsdf(Base_Color=k,Roughness=.93,Specular_IOR_Level=.2,Normal=t('Bump',Strength=.8,Distance=.0022,Height=t.m('ADD',b,t.m('MULTIPLY',c,.5))))); return m
@mat
def floorg():
    m,t=new('floorg'); p=t('NewGeometry').outputs['Position']; g=t.img('scratch_c.png',t.scale(p,1/2.7),True).outputs[0]; t.out(t.bsdf(Base_Color=(.020,.022,.050,1),Roughness=t.lerp(.13,.34,g),Specular_IOR_Level=.6)); return m
@mat
def podm(): return mats.flat('podm',(.030,.032,.050),.22,Coat_Weight=.6)
@mat
def podtop(): return mats.paint('podtop',(.085,.085,.115),.42,wear=.1,dust=.05,scuff=.5,edge=0,size=1.4)
@mat
def chrome(): return mats.flat('chrome',(.80,.80,.84),.14,1.)
for i,c in enumerate(COL):
    mats.REG[f'glow{i}']=(lambda n,c:lambda:mats.tint(n,c,4.))(f'glow{i}',c)
    mats.REG[f'sign{i}']=(lambda n,c:lambda:mats.tint(n,tuple(.75*x+.01 for x in c),1.1))(f'sign{i}',c)
@mat
def numw(): return mats.tint('numw',(1,1,1),1.5)
@mat
def bulbw(): return mats.tint('bulbw',(1.,.74,.36),16)
@mat
def ledp(): return mats.tint('ledp',(.30,.02,1.),1.25)
@mat
def ledb(): return mats.tint('ledb',(.015,.10,1.),1.5)
@mat
def ledpd(): return mats.tint('ledpd',(.16,.02,.60),.35)
@mat
def qm(): return mats.tint('qm',(.30,.10,.95),.75)
@mat
def spotw(): return mats.tint('spotw',(1,.95,.85),30)
@mat
def curtain(): return mats.flat('curtain',(.30,.010,.060),.72,Sheen_Weight=.5)
@mat
def hallf(): return mats.flat('hallf',(.010,.010,.014),.6)
@mat
def trussm(): return mats.flat('trussm',(.06,.06,.07),.45)
@mat
def crowdm(): return mats.flat('crowdm',(.20,.115,.07),.95)
@mat
def crowd2(): return mats.flat('crowd2',(.12,.12,.165),.95)
@mat
def phone(): return mats.tint('phone',(.75,.86,1.),9)
@mat
def bowm(): return mats.flat('bowm',(.62,.010,.022),.45,Sheen_Weight=.4)
@mat
def hornm(): return mats.paint('hornm',(.22,.16,.10),.5,wear=.1,dust=.2,scuff=.6,edge=0,size=.2)
@mat
def discp():
    m,t=new('discp'); p=t('TexCoord').outputs['Object']; r=t.m('DIVIDE',t('VectorMath',{'operation':'LENGTH'},i0=p).outputs[1],R_); a=t.m('MULTIPLY',t.ramp(r,.10,.9,.50,1.),.34); a=t.m('MULTIPLY',a,t.ramp(r,1.,.985)); c=t.mix((.10,.11,.12,1),(.02,.62,.85,1),t.ramp(r,.80,.84)); t.out(t('MixShader',i0=a,i1=t('BsdfTransparent'),i2=t.bsdf(Base_Color=c,Roughness=.5))); return m
# ---------------------------------------------------------------- the drone: a Holybro X650 in its real size, feet .27 under the middle
def ring(name,r0,r1,m,z,n=96):
    a=np.linspace(0,2*math.pi,n+1); v=[(r*math.cos(q),r*math.sin(q),z) for r in (r0,r1) for q in a]; k=n+1; return mesh(name,v,[(i,k+i,k+i+1,i+1) for i in range(n)],m)
def body():
    B=Builder(); se=lambda w,h,z,x,p=.6:[(x,w*math.copysign(abs(math.cos(a))**p,math.cos(a)),z+h*math.copysign(abs(math.sin(a))**p,math.sin(a))) for a in np.linspace(0,2*math.pi,48,endpoint=False)]
    S=[(-.150,.030,.018,.006),(-.146,.048,.030,.006),(-.125,.064,.041,.008),(-.08,.074,.049,.010),(.0,.078,.052,.011),(.07,.074,.050,.010),(.115,.060,.041,.006),(.140,.042,.029,.002),(.147,.026,.016,.000)]; X=[q[0] for q in S]; at=lambda x,i:float(np.interp(x,X,[q[i] for q in S]))
    L=lambda a,b,n,o=0.:[se(at(x,1)+o,at(x,2)+o,at(x,3),x) for x in np.linspace(a,b,n)]
    B.loft('shellw',L(X[0],X[-1],36)); B.loft('tealm',L(-.070,-.030,5,.0011)); B.loft('tealm',L(-.018,-.008,3,.0011)); B.box('black',(.21,.10,.016),(0,0,-.050),bevel=.004)
    with B.at((.146,0,.0)): B.box('black',(.022,.052,.036),(-.004,0,0),bevel=.008); B.cyl('black',.0155,.016,(.012,0,0),'x',32,.002); B.cyl('lens',.0128,.003,(.0205,0,0),'x',32,.001); B.cyl('chrome',.0138,.002,(.0198,0,0),'x',32,.0004)
    for i,(p,d) in enumerate(zip(MOT,CW)):
        a=math.degrees(math.atan2(p.y,p.x))
        with B.at(r=(0,0,a)):
            B.cyl('carbon',.0125,.262,(.190,0,.0),'x',28); B.cyl('chrome',.0155,.026,(.078,0,0),'x',28,.002); B.box('tealm',(.030,.030,.030),(.296,0,0),bevel=.006); B.cyl('black',.030,.014,(.325,0,.010),seg=44,bevel=.003); B.cyl('alu',.0255,.006,(.325,0,.020),seg=44,bevel=.001); B.box('ledg' if abs(a)>90 else 'ledr',(.006,.014,.007),(.358,0,.006),bevel=.002)
            for t in range(12): q=t*math.pi/6; B.box('copper',(.009,.007,.012),(.325+.017*math.cos(q),.017*math.sin(q),.027),(0,0,30*t),bevel=.002)
    for s in (1,-1):
        B.tube('carbon',[(0,s*.060,-.045),(0,s*.095,-.110),(0,s*.168,-.258)],.0095,12); B.cyl('tealm',.0135,.036,(0,s*.0655,-.056),r=(s*28,0,0),seg=20,bevel=.003); B.cyl('carbon',.0085,.36,(0,s*.17,-.2615),'x',20); B.cyl('black',.0145,.032,(0,s*.168,-.257),'x',20,.003)
        for x in (.172,-.172): B.cyl('rubber',.0118,.050,(x,s*.17,-.2590),'x',20,.004)
    B.cyl('carbon',.004,.060,(-.105,0,.075),seg=12); B.cyl('shellw',.030,.013,(-.105,0,.0),seg=10) if 0 else None
    return B.build('x6body',smooth=40)
def motor(d):
    B=Builder(); B.lathe('black',[(.0235,.020),(.0245,.021),(.0245,.030),(.0235,.031)],seg=44); B.lathe('tealm',[(.0235,.031),(.0245,.032),(.0245,.037),(.021,.0405),(.008,.042),(0,.042)],seg=44); B.cyl('alu',.009,.010,(0,0,.045),seg=24,bevel=.001)
    return B
def props(d,cut=False):
    B=motor(d)
    with B.at((0,0,PZ)): craft.prop(B,R_ if not cut else R_*.34,'propk',d,2,None if cut else 'proptip',pitch=.36)
    B.cyl('chrome',.0085,.012,(0,0,PZ+.006),seg=6,bevel=.001); return B.build(f'x6p{d}{int(cut)}',smooth=40)
def blade(d):
    """what breaks off: the outer two thirds of one blade"""
    N=12; B=Builder(); rings=[]
    for i in range(N+1):
        u=.34+.66*i/N; r=R_*(.07+.93*u)-R_*.6; ch=R_*(.085+.19*math.sin(math.pi*min(1,u*1.05+.12)**.75)*(1-u*.42))*(1 if u<.93 else math.sqrt(max(.02,1-((u-.93)/.07)**2))); th=ch*.10; rings.append([(r,d*ch*.5*math.cos(q),th*math.sin(q)) for q in np.linspace(0,2*math.pi,12,endpoint=False)])
    B.loft('propk',rings[:N-3]); B.loft('proptip',rings[N-4:]); return B.build(f'bl{d}',smooth=40)
def brickmesh():
    """215 x 102 x 65 mm with its frog, edges a bit knocked about"""
    import bmesh; bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); [setattr(v,'co',V((v.co.x*.215,v.co.y*.102,v.co.z*.065))) for v in bm.verts]; bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.0035,segments=2,affect='EDGES',profile=.5); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=6,use_grid_fill=True); from mathutils import noise
    for v in bm.verts: e=sum(abs(abs(c)-h)<.006 for c,h in zip(v.co,(.1075,.051,.0325))); n=noise.noise(v.co*60); v.co*=1-(.010 if e>=2 else .002)*max(0,n+.2)
    bm.normal_update(); me=bpy.data.meshes.new('brick'); bm.to_mesh(me); bm.free(); me.materials.append(mats.get('brickm')); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35)); return me
def band(B,w,h,x,o=.0022,wd=.030,z0=None):
    """a strap right round a w x h section, at x, in the yz plane"""
    P=[(w/2+o,-h/2-o),(w/2+o,h/2+o),(-w/2-o,h/2+o),(-w/2-o,-h/2-o)]; n=[]; r=.006
    for (y,z) in P:
        sy,sz=math.copysign(1,y),math.copysign(1,z); cy,cz=y-sy*r,z-sz*r; a0=math.atan2(sz,sy)
        for a in np.linspace(a0-math.pi/4,a0+math.pi/4,5): n.append((cy+r*math.cos(a),cz+r*math.sin(a)))
    return n
def strapring(name,sec,x,wd=.030,th=.0022,m='strapy',cz=0.):
    n=len(sec); c=(0,cz); out=[(y+th*math.copysign(min(1,abs(y)*60),y),z+th*math.copysign(min(1,abs(z-cz)*60),z-cz)) for y,z in sec]; v=[]
    for X,S in ((x-wd/2,sec),(x-wd/2,out),(x+wd/2,out),(x+wd/2,sec)): v+=[(X,y,z) for y,z in S]
    f=[(a*n+i,a*n+(i+1)%n,((a+1)%4)*n+(i+1)%n,((a+1)%4)*n+i) for a in range(4) for i in range(n)]; return v,f
def sec(w,z0,z1,r=.007):
    P=[(w/2,z0),(w/2,z1),(-w/2,z1),(-w/2,z0)]; o=[]
    for y,z in P:
        sy=math.copysign(1,y); sz=-1 if z==z0 else 1; a0=math.atan2(sz,sy); S=[(y-sy*r+r*math.cos(a),z-sz*r+r*math.sin(a)) for a in np.linspace(a0-math.pi/4,a0+math.pi/4,5)]; o+=S
    return o
AP=V((.1768,-.1768,-.065))                          # where the brick sits on the arm, straight from the flights
class Drone:
    M={}
    def __init__(s,i,spot):
        M=Drone.M
        if 'b' not in M or M['b'].name not in bpy.data.objects:
            M.clear(); M['b']=body(); M['p']={d:props(d) for d in (1,-1)}; M['c']={d:props(d,True) for d in (1,-1)}; M['d']=ring('x6disc',.02,R_,'discp',PZ+.004); M['bl']={d:blade(d) for d in (1,-1)}; M['k']=brickmesh()
            for o in [M['b'],*M['p'].values(),*M['c'].values(),*M['bl'].values()]: o.hide_render=True
        s.i=i; s.spot=spot; s.root=empty(f'dr{i}'); s.root.rotation_mode='QUATERNION'; o=obj(f'dr{i}_b',M['b'].data,s.root); s.spin=[]; s.stub=[]; s.disc=[]; s.bl=[]
        for j,d in enumerate(CW):
            p=obj(f'dr{i}_m{j+1}',M['p'][d].data,s.root); p.location=MOT[j]; s.spin.append(p); c=obj(f'dr{i}_c{j}',M['c'][d].data,s.root); c.location=MOT[j]; s.stub.append(c); q=obj(f'dr{i}_d{j}',M['d'],s.root); q.location=MOT[j]; s.disc.append(q); show(c,False)
            if spot=='arm': s.bl.append([obj(f'dr{i}_bl{j}{h}',M['bl'][d].data) for h in (0,1)]); [setattr(x,'rotation_mode','QUATERNION') or show(x,False) for x in s.bl[-1]]
        s.brick=obj(f'dr{i}_brick',M['k'],None if spot=='rope' else s.root); s.brick.rotation_mode='QUATERNION'; B=Builder()
        if spot=='under':
            s.brick.location=(0,0,-.100)
            for x in (.055,-.055): v,f=strapring('s',sec(.168,-.1345,.0655),x); B.add('strapy',v,f); B.box('chrome',(.040,.004,.018),(x,.0875,-.03),bevel=.0015)
        elif spot=='top':
            s.brick.location=(0,0,.100)
            for x in (.055,-.055): v,f=strapring('s',sec(.168,-.0600,.1345),x); B.add('strapy',v,f); B.box('chrome',(.040,.004,.018),(x,.0875,.03),bevel=.0015)
        elif spot=='arm':
            s.brick.location=AP; s.brick.rotation_quaternion=Quaternion((0,0,1),-45*D)
            with B.at((0,0,0),(0,0,-45)):
                for x in (.20,.29): v,f=strapring('s',sec(.1045,-.0995,.0140),x,.026); B.add('strapy',v,f); B.box('chrome',(.034,.018,.004),(x,.0,.0178),bevel=.0015)
                B.box('rubber',(.150,.040,.019),(.245,0,-.0225),bevel=.004)
        else: B.cyl('chrome',.012,.010,(0,0,-.062),seg=20,bevel=.002); B.tube('chrome',[(0,-.012,-.066),(0,-.010,-.080),(0,.010,-.080),(0,.012,-.066)],.0025,8)
        B.build(f'dr{i}_str',parent=s.root,smooth=40)
        if spot=='rope':
            s.N=26; B=Builder(); B.cyl('ropem',.0085,1.,(0,0,.5),seg=10); c=B.build('ropeseg',smooth=60); c.hide_render=True; s.seg=[obj(f'rp{j}',c.data) for j in range(s.N)]; [setattr(x,'rotation_mode','QUATERNION') for x in s.seg]
            B=Builder(); v,f=strapring('s',sec(.1045,-.0345,.0345),0,.022); B.add('ropem',v,f); B.tube('ropem',[(0,-.02,.034),(0,-.012,.060),(0,0,.068),(0,.012,.060),(0,.02,.034)],.007,10); B.build('ropetie',parent=s.brick,smooth=50)
    def pose(s,p,q,a=None,on=True):
        s.root.location=p; s.root.rotation_quaternion=q
        for j,o in enumerate(s.spin): o.rotation_euler=(0,0,a[j] if a else .3+.9*j)
        for o in s.disc: show(o,bool(a) and on)
    def rope(s,p,q,b,qb=None,L=1.0):
        """from the belly to the brick. Slack, it lies in a loop on the podium"""
        a=p+q@V((0,0,-.080)); s.brick.location=b; qb=qb or Quaternion(); s.brick.rotation_quaternion=qb; e=b+qb@V((0,0,.064)); d=(e-a).length; n=s.N
        def pts(A):
            P=[]
            for j in range(n+1):
                u=j/n; x=a.lerp(e,u)+V((math.sin(math.pi*u)**1.2*A,-.55*A*math.sin(2*math.pi*u),-.12*A*math.sin(math.pi*u))); x.z=max(x.z,s.zf+.009+.02*u*(1-u)); P.append(x)
            return P
        ln=lambda P:sum((P[j+1]-P[j]).length for j in range(n)); lo,hi=0.,.9; LT=L-.075
        if d>=LT-.012: P=pts(0.)                 # a rope that bounces half a centimetre stays straight
        else:
            for _ in range(18): m=(lo+hi)/2; lo,hi=(m,hi) if ln(pts(m))<LT else (lo,m)
            P=pts(lo)
        for j,o in enumerate(s.seg): w=P[j+1]-P[j]; o.location=P[j]; o.rotation_quaternion=w.to_track_quat('Z','Y'); o.scale=(1,1,w.length*1.06)
    def hide(s,on): [show(o,on) for o in [*s.root.children,s.brick,*(s.seg if s.spot=='rope' else ())]]
def spun(t,k=1.): return [c*60*math.pi*t*k+.4 for c in CW]
# ---------------------------------------------------------------- the stage
def lamp(name,at,to,e,color,sx,sy=None):
    l=bpy.data.lights.new(name,'AREA'); l.energy=e; l.color=color; l.size=sx; l.shape='RECTANGLE'; l.size_y=sy or sx; o=obj(name,l); o.location=at; o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler(); return o
def podium(B,i):
    p=FL_[i]
    with B.at(p):
        B.cyl('podm',PR-.02,PH-.06,(0,0,(PH-.06)/2),seg=96,bevel=.01); B.cyl('podtop',PR,.05,(0,0,PH-.025),seg=96,bevel=.012); B.cyl(f'glow{i}',PR-.006,.030,(0,0,PH-.072),seg=96); B.cyl('chrome',PR+.004,.014,(0,0,PH-.096),seg=96,bevel=.004); B.cyl(f'glow{i}',PR-.006,.030,(0,0,.050),seg=96); B.cyl('chrome',PR+.01,.030,(0,0,.016),seg=96,bevel=.006)
        with B.at((PR-.012,0,.47)):
            B.cyl('chrome',.375,.050,(0,0,0),'x',72,.012); B.cyl(f'sign{i}',.345,.006,(.027,0,0),'x',72); B.text('numw',str(i+1),.66,(.034,0,-.005),(90,0,90),h=.004,font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
            for k in range(20): a=2*math.pi*k/20; B.lathe('bulbw',[(0,.012),(.010,.008),(.012,0)],at=(.026,.361*math.cos(a),.361*math.sin(a)),axis='x',seg=10)
def stage(crowd=True):
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes.clear(); t=mats.T(w.node_tree); t.set(t('OutputWorld').inputs[0],t('Background',Color=(.05,.035,.085,1),Strength=.35)); w['amb']=(.05,.04,.08)
    P=world.plane; W=2.9; P('hall',-40,40,-40,40,'hallf',-1.1); B=Builder(); B.box('floorg',(16.5+.95,2*W,.2),(16.5/2-.475,0,-.1),bevel=.02); B.box('hallf',(17,2*W-.2,.9),(8,0,-.65))
    for i in range(3):                                            # the stair
        x1=FL_[i].x+.86; z=FL_[i].z; B.box('floorg',(x1+9.,2*W,.12),((x1-9.)/2,0,z-.06),bevel=.02); B.box('hallf',(x1+8.9,2*W-.1,DZ),((x1-9.)/2-.06,0,z-DZ/2-.05))
        for k in range(24): y=-W+.12+(2*W-.24)*(k+.5)/24; B.box('ledp' if k%2 else 'ledb',(.02,.17,.50),(x1-.03,y,z-DZ/2-.03),bevel=.006)
        for k in range(30): B.lathe('bulbw',[(0,.030),(.018,.024),(.024,.008),(.024,0)],at=(x1+.004,-W+.1+(2*W-.2)*k/29,z-.06),axis='x',seg=12)
    for sy in (-1,1):                                             # bulbs along the runway and up the sides
        for k in range(56): x=-.9+17.1*k/55; B.lathe('bulbw',[(0,.034),(.020,.027),(.027,.008),(.027,0)],at=(x,sy*(W-.10),0),seg=12)
        B.box('ledp',(17.,.02,.10),(7.6,sy*(W+.005),-.10))
    for i in range(4): podium(B,i)
    # the back wall: a sunburst of light strips round a ring of bulbs, curtains at the sides
    X=-8.6; C=V((X,0,4.2)); B.box('hallf',(.2,17,12),(X-.25,0,4.))
    for k in range(40):
        a=2*math.pi*(k+.5)/40; c,q=math.cos(a),math.sin(a); r0,r1=2.05,6.6
        with B.at(C,(a/D,0,0)): B.box(('ledp','ledb')[k%2],(.04,(r1-r0),.13),(0,(r0+r1)/2,0),bevel=.01)
    for k in range(36): a=2*math.pi*k/36; B.lathe('bulbw',[(0,.08),(.045,.06),(.06,.02),(.06,0)],at=C+V((.06,1.80*math.cos(a),1.80*math.sin(a))),axis='x',seg=12)
    B.cyl('ledpd',1.62,.04,C,'x',96); B.text('qm','?',2.5,C+V((.05,0,0)),(90,0,90),h=.02,font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
    for sy in (-1,1):
        n=150; R=[]
        for z in (2.5-4.2,8.8): R.append([(X+.7+.16*math.sin(i*.62)+.06*math.sin(i*1.7),sy*(3.5+4.6*i/n),z) for i in range(n)])
        B.loft('curtain',R if sy>0 else R[::-1],close=False,caps=False)
    for x in (-2.5,2.5,7.5):                                      # trusses with lamps
        for z in (8.6,8.95): B.tube('trussm',[(x,-6,z),(x,6,z)],.03,8)
        for k in range(24): y=-6+.5*k; B.tube('trussm',[(x,y,8.6),(x,y+.5,8.95)],.012,6)
        for k in range(7): y=-4.5+1.5*k; B.cyl('trussm',.16,.34,(x,y,8.35),seg=24); B.cyl('spotw' if k%2 else 'bulbw',.13,.01,(x,y,8.175),seg=24)
    B.build('stage',smooth=40)
    for i in range(4): p=TOP[i]; lamp(f'k{i}',p+V((2.0,(-1 if i%2 else 1)*.9,3.6)),p+V((0,0,.1)),150,(1.,.95,.88),.9); lamp(f'r{i}',p+V((-1.5,(1 if i%2 else -1)*1.6,2.2)),p+V((0,0,.1)),60,((.35,.45,1.),(1.,.45,.75))[i%2],.6)
    lamp('front',(9,0,6.5),(0,0,1.2),520,(1.,.94,.88),3.0); lamp('fly',(13.8,0,5.2),(6.5,0,4.6),900,(1.,.95,.9),2.4); lamp('run',(6,0,8.2),(6,0,0),420,(1.,.93,.86),5.,2.); lamp('pur',(-5,5.5,6.5),(0,0,1.),260,(.55,.25,1.),1.6); lamp('blu',(-5,-5.5,6.5),(0,0,1.),260,(.2,.4,1.),1.6); lamp('wall',(-5.5,0,8.2),(-8.6,0,3.),160,(.8,.3,1.),3.,.5)
    if not crowd: return
    r=np.random.default_rng(7); pr=[]
    for i,m in enumerate(('crowdm','crowd2')):
        b=Builder()
        for c,h in (((0,0,.17),(.12,.14,.18)),((.01,0,.42),(.125,.135,.12)),((0,.10,.52),(.025,.05,.05)),((0,-.10,.52),(.025,.05,.05)),((.10,0,.395),(.055,.065,.05))): v,f=uvball(*h,14,9); b.add(m,v,f,at=c)
        pr.append(b.build(f'cr{i}',smooth=180))
    pos=[];yaw=[];sc=[];ph=Builder()
    for sy in (-1,1):
        for k in range(13):
            for j in range(36):
                x=-.6+.52*j+.26*(k%2)+r.normal(0,.05); y=sy*(W+.55+.62*k); z=-1.05+.20*k+r.normal(0,.03); pos.append((x,y,z)); a=math.atan2(-y*.9,-1.5-x*.6); yaw.append(a+r.normal(0,.2)); sc.append(r.uniform(1.25,1.6))
                if r.random()<.07: ph.box('phone',(.008,.06,.11),(x+.25*math.cos(a),y+.25*math.sin(a),z+.95),(0,0,a/D),bevel=.002)
    for k in range(8):
        for j in range(20): y=-5.4+.56*j+.28*(k%2); pos.append((17.2+.62*k,y,-1.05+.2*k)); yaw.append(math.pi+r.normal(0,.2)); sc.append(r.uniform(1.25,1.6))
    scatter('crowd',pr,pos,yaw,np.array(sc)); ph.build('phones')
# ---------------------------------------------------------------- the host and the goat
class Host(Bear):
    def __init__(s,k=3.6):
        super().__init__(k,'host'); B=Builder()
        for j in (-1,1):
            R=[]
            for u in np.linspace(0,1,9): h=.0045+.0115*u**.8; y=j*(.002+.026*u); R.append([(.0052*math.cos(a)*(1-.3*u),y,h*math.sin(a)) for a in np.linspace(0,2*math.pi,16,endpoint=False)])
            with B.at((.0560,0,.119),(0,-16,0)): B.loft('bowm',R if j<0 else R[::-1])
        with B.at((.0585,0,.119),(0,-16,0)): B.box('bowm',(.010,.010,.011),bevel=.003)
        B.build('bow',parent=s.hip,smooth=60); B=Builder(); B.cyl('black',.0062,.055,(0,0,-.018),seg=20,bevel=.001); B.cyl('chrome',.0085,.004,(0,0,.011),seg=24,bevel=.001); v,f=uvball(.0125,.0125,.0135,20,14); B.add('chrome',v,f,at=(0,0,.022)); s.mic=B.build('mic',smooth=60); s.mic.rotation_mode='QUATERNION'; s.mic.scale=(k,k,k)
    def hold(s,on=True,d=(.1,0,1)):
        """the microphone sits in the right paw"""
        bpy.context.view_layer.update(); p=s.arm[0][2].matrix_world.translation; s.mic.location=p+V((0,0,.02)); s.mic.rotation_quaternion=V(d).to_track_quat('Z','Y'); show(s.mic,on)
class Goat:
    """white, a beard, short horns, sideways eyes, always chewing. Its feet stand at pos, it looks along +x"""
    def __init__(s,k=1.):
        s.root=empty('goat'); s.root.scale=(k,k,k); s.neck=empty('gn',s.root); s.neck.location=(.20,0,.50); s.jaw=empty('gj',s.neck); E=egg; d=30000; L=.020
        E('gb',s.root,[((0,0,.44),(.30,.135,.155),None)],'furw',51,d,L); [E(f'gl{i}',s.root,[((x,y,.17),(.042,.040,.19),None)],'furw',52+i,d,L*.8) for i,(x,y) in enumerate(((.19,.07),(.19,-.07),(-.19,.07),(-.19,-.07)))]
        n=s.neck; E('gk',n,[((.05,0,.10),(.085,.075,.19),Euler((0,.45,0)).to_quaternion())],'furw',56,d,L); E('gh',n,[((.16,0,.27),(.105,.070,.078),Euler((0,.35,0)).to_quaternion()),((.235,0,.225),(.070,.048,.050),Euler((0,.45,0)).to_quaternion())],'furw',57,d*2,L*.5)
        E('gja',s.jaw,[((.215,0,.190),(.060,.036,.026),Euler((0,.45,0)).to_quaternion())],'furw',58,d*2,L*.5); E('gbe',s.jaw,[((.205,0,.135),(.016,.018,.050),None)],'furw',59,d*3,L*1.2)
        for j in (-1,1): E(f'ge{j}',n,[((.115,j*.110,.295),(.022,.058,.018),Euler((j*-.35,0,j*.2)).to_quaternion())],'furw',60+j,d*2,L*.5)
        B=Builder()
        for j in (-1,1):
            B.tube('hornm',[(.125,j*.030,.335),(.105,j*.040,.395),(.065,j*.052,.440),(.015,j*.066,.455)],[.016,.014,.011,.007,.004],12)
            with B.at((.200,j*.058,.300),(0,0,j*68)): v,f=uvball(.008,.017,.015,20,12); B.add('goldm',v,f); B.box('eyem',(.003,.019,.0055),(.0078,0,0),bevel=.0012)
            B.cyl('mouthm',.0045,.004,(.298,j*.014,.205),'x',10)
        B.build('gface',parent=n,smooth=60)
    def pose(s,pos,yaw,t): s.root.location=pos; s.root.rotation_euler=(0,0,yaw*D); a=t*2*math.pi*1.5; s.jaw.location=(0,.011*math.sin(a),-.008-.008*math.cos(2*a)); s.neck.rotation_euler=(0,.03*math.sin(a*.5),.06*math.sin(a*.25))
# ---------------------------------------------------------------- the flights
class Flight:
    def __init__(s,f,i):
        P=np.load(HERE+f'/data/{f}.npz')['P'].astype(float); s.P=P; s.i=i; s.t=P[:,0]; q=P[:,4:8]*[1,1,-1,-1]; q/=np.linalg.norm(q,axis=1)[:,None]
        for k in range(1,len(q)):
            if q[k]@q[k-1]<0: q[k]*=-1
        s.q=q; s.o=np.array(TOP[i]); s.p=np.c_[P[:,1],-P[:,2],-P[:,3]]+s.o; s.rps=P[:,14:18]; s.b=np.c_[P[:,18],-P[:,19],-P[:,20]]+s.o; s.T=P[:,21]; s.brk=P[:,22:26]
    def m(s,A,t): i=min(max(np.searchsorted(s.t,t)-1,0),len(s.t)-2); f=cl((t-s.t[i])/(s.t[i+1]-s.t[i])); return A[i]*(1-f)+A[i+1]*f
    def __call__(s,t): q=s.m(s.q,t); return V(s.m(s.p,t)),Quaternion(q/np.linalg.norm(q))
    def brick(s,t): return V(s.m(s.b,t))
