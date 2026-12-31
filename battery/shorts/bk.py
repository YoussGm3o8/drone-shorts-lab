"""Things for the double battery short: the five drones with their battery towers, stools, roof terrace, city, the evening going by."""
import bpy, math, os, numpy as np, glob
from mathutils import Vector as V, Quaternion, Euler, Matrix
from r21 import mats, geo, world, fx, craft
from r21.film import NOW, cl, ease, lerp, show
from r21.geo import Builder, obj, empty, mesh, scatter
from r21.mats import mat, new, T
import gk
from gk import FONT, D
INTB='/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
# ---------------------------------------------------------------- materials
@mat
def baty(): return mats.paint('baty',(.86,.50,.012),.34,coat=.25,wear=.10,dust=.05,scuff=.30,under=(.2,.15,.05),under_metal=0,size=.25,edge=0)
@mat
def batk(): return mats.paint('batk',(.022,.022,.025),.45,wear=.12,dust=.06,scuff=.4,under=(.1,.1,.1),under_metal=0,size=.2,edge=0)
@mat
def ink(): return mats.flat('ink',(.012,.012,.013),.5)
@mat
def ledon(): return mats.tint('ledon',(.10,1.,.22),7)
@mat
def ledoff(): return mats.flat('ledoff',(.03,.035,.03),.35)
@mat
def bulb(): return mats.tint('bulb',(1.,.60,.24),1.)
@mat
def beac(): return mats.tint('beac',(1,.04,.02),3.)
@mat
def bulboff(): return mats.flat('bulboff',(.55,.50,.42),.15)
@mat
def stoolw():
    m,t=new('stoolw'); v=t('TexCoord').outputs['Object']; c=t.img('wood_c.png',t.scale(v,1/.55),box=True).outputs[0]; h=t.img('wood_h.png',t.scale(v,1/.55),True,True).outputs[0]; c=t.mix(c,(.78,.60,.42,1),.7,'MULTIPLY'); t.out(t.bsdf(Base_Color=c,Roughness=.5,Normal=t('Bump',Strength=.5,Distance=.001,Height=h))); return m
@mat
def deck():
    m,t=new('deck'); v=t('NewGeometry').outputs['Position']; i=t('NewGeometry').outputs['Random Per Island']; o=t('CombineXYZ',X=t.m('MULTIPLY',i,7.3),Y=t.m('MULTIPLY',i,3.1),Z=0.); a=t('VectorMath',{'operation':'ADD'}); t.set(a.inputs[0],v); t.set(a.inputs[1],o); s=t.scale(a.outputs[0],1/1.3,r=(0,0,math.pi/2)); c=t.img('wood_c.png',s).outputs[0]; h=t.img('wood_h.png',s,True).outputs[0]; c=t.mix(c,t.mix((.40,.31,.24,1),(.66,.55,.45,1),i),1,'MULTIPLY'); g=t.img('scratch_c.png',t.scale(v,.7),True).outputs[0]; c=t.mix(c,(.05,.04,.035,1),t.m('MULTIPLY',g,.4)); t.out(t.bsdf(Base_Color=c,Roughness=t.lerp(.48,.75,g),Normal=t('Bump',Strength=.6,Distance=.002,Height=h))); return m
@mat
def cloth(): return mats.flat('cloth',(.60,.10,.045),.95)
@mat
def cloth2(): return mats.flat('cloth2',(.74,.70,.60),.95)
def paraw():
    m,t=new('para'); P=t('NewGeometry').outputs['Position']; k=1/mats.SIZE['brick']; c=t.img('brick_c.png',t.scale(P,k),box=True).outputs[0]; h=t.img('brick_h.png',t.scale(P,k),True,True).outputs[0]; t.out(t.bsdf(Base_Color=t.mix(c,(1.0,.80,.66,1),1,'MULTIPLY'),Roughness=.9,Normal=t('Bump',Strength=.6,Distance=.006,Height=h))); return m
@mat
def blank():
    m,t=new('blank'); x=t('SeparateXYZ',Vector=t('TexCoord').outputs['Object']).outputs; f=lambda v,k,w:t.m('LESS_THAN',t.m('FRACT',t.m('MULTIPLY',v,k)),w); a=t.m('ADD',f(x[0],11.,.35),f(x[1],11.,.35)); c=t.mix((.035,.085,.24,1),(.42,.05,.04,1),t.m('MULTIPLY',a,.5)); c=t.mix(c,(.70,.62,.45,1),t.m('MAXIMUM',f(t.m('ADD',x[0],.03),11.,.05),f(t.m('ADD',x[1],.03),11.,.05))); n=t('Noise',Vector=t('TexCoord').outputs['Object'],Scale=260.,Detail=2.).outputs[0]; p=t.bsdf(Base_Color=c,Roughness=.97,Normal=t('Bump',Strength=.5,Distance=.002,Height=n)); p.inputs['Sheen Weight'].default_value=.35; p.inputs['Specular IOR Level'].default_value=.1; t.out(p); return m
@mat
def tankw(): return mats.paint('tankw',(.16,.085,.045),.85,wear=.3,dust=.2,scuff=.3,edge=0,size=2.)
@mat
def platew(): return mats.paint('platew',(.78,.77,.73),.4,wear=.12,dust=.05,scuff=.3,size=.3,edge=0)
# ---------------------------------------------------------------- the evening. H is minutes since take-off
SKY=[(4.,.070),(-.8,.125),(-3.5,.36),(-6.5,.80)]          # sun height and how strongly that sky is shown (the eye gets used to the dark)
AT=[0.,19.,35.,53.]                                        # minutes
SUNAZ=47.
def _haze(im):
    f=im.filepath[:-4]+'_haze.exr'
    if not os.path.exists(f):
        w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,4); row=a[int(h*.505):int(h*.545),:,:3].mean(0); n=w//40; row=np.stack([np.convolve(np.r_[row[-n:,c],row[:,c],row[:n,c]],np.hanning(2*n+1)/np.hanning(2*n+1).sum(),'valid') for c in range(3)],1)[::w//256]; b=np.ones((2,len(row),4),np.float32); b[...,:3]=row; q=bpy.data.images.new('hz',len(row),2,float_buffer=True); q.pixels.foreach_set(b.ravel()); q.filepath_raw=f[:-4]+f'_{os.getpid()}.exr'; q.file_format='OPEN_EXR'; q.save(); os.replace(q.filepath_raw,f)
    return bpy.data.images.load(f,check_existing=True)
TINT=[(1.42,1.05,.74),(1.30,.98,.92),(1,1,1),(1,1,1)]
class Evening:
    """one sky that goes from gold to night. set(minutes) moves the sun, the sky, the haze and the windows"""
    def __init__(s,clouds='golden'):
        s.im=[]; s.sun=None
        for el,k in SKY:
            world.sky((SUNAZ,el),1.5,1.,sun_e=0,clouds=clouds if el>-3 else None,rot=0); s.im.append([n for n in bpy.context.scene.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT'][0].image)
        s.g={k:s.group(k,I) for k,I in (('eve',s.im),('eveh',[_haze(i) for i in s.im]))}
        w=bpy.data.worlds.new('ev'); w.use_nodes=True; w.node_tree.nodes.clear(); bpy.context.scene.world=w; t=T(w.node_tree); n=w.node_tree.nodes.new('ShaderNodeGroup'); n.node_tree=s.g['eve']; mp=t('Mapping'); mp.name='turn'; t.set(mp.inputs[0],t('TexCoord').outputs['Generated']); t.set(n.inputs[0],mp.outputs[0]); s.w=w; t.set(t('OutputWorld').inputs[0],t('Background',Color=n.outputs[0],Strength=1.)); w['amb']=(.05,.05,.06)
        w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=512
        l=bpy.data.lights.new('sun','SUN'); l.angle=math.radians(.9); s.sun=obj('sun',l); s.val=bpy.data.node_groups.new('eveval','ShaderNodeTree'); s.val.interface.new_socket('W',in_out='OUTPUT',socket_type='NodeSocketFloat'); v=s.val.nodes.new('ShaderNodeValue'); v.name='win'; o=s.val.nodes.new('NodeGroupOutput'); s.val.links.new(v.outputs[0],o.inputs[0]); s.bulbs=[]; f=bpy.data.lights.new('fill','AREA'); f.size=3.5; s.fill=obj('fill',f); s.fill.location=(-2.6,-4.6,3.2); s.fill.rotation_euler=V((2.6,5.,-2.2)).to_track_quat('-Z','Y').to_euler(); s.fill.visible_camera=False; s.fill.visible_glossy=False; s.set(0)
    def group(s,name,I):
        g=bpy.data.node_groups.new(name,'ShaderNodeTree'); g.interface.new_socket('Vector',in_out='INPUT',socket_type='NodeSocketVector'); g.interface.new_socket('Color',in_out='OUTPUT',socket_type='NodeSocketColor'); i=g.nodes.new('NodeGroupInput'); o=g.nodes.new('NodeGroupOutput'); t=T(g); c=None
        for j,im in enumerate(I):
            e=t('Environment',{'image':im}); g.links.new(i.outputs[0],e.inputs[0]); k=t('Value'); k.name=f'k{j}'; v=t('VectorMath',{'operation':'SCALE'}); u=t('VectorMath',{'operation':'MULTIPLY'}); t.set(u.inputs[0],e.outputs[0]); u.inputs[1].default_value=TINT[j]; t.set(v.inputs[0],u.outputs[0]); t.set(v.inputs['Scale'],k.outputs[0])
            if c is None: c=v.outputs[0]
            else: a=t('VectorMath',{'operation':'ADD'}); t.set(a.inputs[0],c); t.set(a.inputs[1],v.outputs[0]); c=a.outputs[0]
        if name=='eve': st=t('Voronoi',Vector=i.outputs[0],Scale=210.).outputs[0]; k=t('Value'); k.name='star'; z=t('SeparateXYZ',Vector=i.outputs[0]).outputs[2]; a=t('VectorMath',{'operation':'ADD'}); t.set(a.inputs[0],c); t.set(a.inputs[1],t.m('MULTIPLY',t.m('MULTIPLY',t.ramp(st,.050,.015),t.ramp(z,.12,.40)),k.outputs[0])); c=a.outputs[0]
        g.links.new(c,o.inputs[0]); return g
    def set(s,H):
        """not called for the in-between moments of motion blur"""
        if not NOW.main: return
        s.H=H; w=np.zeros(len(SKY)); H=min(max(H,AT[0]),AT[-1]); i=min(np.searchsorted(AT,H,'right')-1,len(AT)-2); f=(H-AT[i])/(AT[i+1]-AT[i]); w[i]=1-f; w[i+1]=f
        for g in s.g.values():
            for j in range(len(SKY)): g.nodes[f'k{j}'].outputs[0].default_value=w[j]*SKY[j][1]
        s.w.node_tree.nodes['turn'].inputs['Rotation'].default_value=(0,0,math.radians(H*.25)); s.g['eve'].nodes['star'].outputs[0].default_value=.55*ease(H,40,52)
        el=lerp(4.,-.9,H/19.); a=math.radians(SUNAZ-H*.25); e=math.radians(max(el,-.5)); l=s.sun.data; q=cl(el/4.); k=ease(el,-.7,1.6); l.energy=11*k*(.35+.65*q); l.color=(1,.36+.22*q,.10+.20*q); s.sun.rotation_euler=V((-math.cos(a)*math.cos(e),-math.sin(a)*math.cos(e),-math.sin(e))).to_track_quat('-Z','Y').to_euler(); s.sun.hide_render=k<=0
        s.val.nodes['win'].outputs[0].default_value=.03+.50*ease(H,6,46)
        on=ease(H,15.2,16.6); mats.get('bulb').node_tree.nodes['Emission'].inputs[1].default_value=.35+7*on
        for b in s.bulbs: b.data.energy=b['e']*on*(1.0+.0*H); b.hide_render=on<=0
        if s.fill: s.fill.data.energy=lerp(230,0,ease(H,0,30)); s.fill.data.color=(1,lerp(.80,.66,H/30),lerp(.62,.75,H/30)); s.fill.hide_render=H>=30
        mats.get('glint').node_tree.nodes['Emission'].inputs[1].default_value=lerp(1.3,.35,ease(H,5,35))
    def node(s,t,name): n=t.t.nodes.new('ShaderNodeGroup'); n.node_tree=s.g[name] if name in s.g else s.val; return n
    def haze(s,far=900.,most=.97,skip=()):
        for m in list(bpy.data.materials):
            if m.name in skip or not m.node_tree or m.get('hz'): continue
            o=[n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL']
            if not o or not o[0].inputs[0].links: continue
            m['hz']=1; t=T(m.node_tree); sh=o[0].inputs[0].links[0].from_socket; cd=t('CameraData').outputs['View Distance']; lp=t('LightPath').outputs['Is Camera Ray']; f=t.m('MULTIPLY',t.m('MULTIPLY',t.m('SUBTRACT',1,t('Math',{'operation':'EXPONENT'},i0=t.m('MULTIPLY',cd,-1/far))),most),lp); e=s.node(t,'eveh'); v=t('VectorMath',{'operation':'SCALE'}); t.set(v.inputs[0],t('NewGeometry').outputs['Incoming']); v.inputs['Scale'].default_value=-1; t.set(e.inputs[0],v.outputs[0]); t.set(o[0].inputs[0],t('MixShader',i0=f,i1=sh,i2=t('Emission',Color=e.outputs[0],Strength=1.)))
# ---------------------------------------------------------------- city
def winmat(ev):
    """window panes. Each one goes on at its own minute"""
    m,t=new('citywin'); g=t('NewGeometry').outputs; r=t('ObjectInfo').outputs['Random']; i=t.m('FRACT',t.m('ADD',g['Random Per Island'],t.m('MULTIPLY',r,7.77))); w=ev.node(t,'win'); on=t.ramp(t.m('SUBTRACT',w.outputs[0],i),0,.012); j=t.m('FRACT',t.m('MULTIPLY',i,37.7)); c=t.mix((1,.52,.20,1),(1,.74,.44,1),j); c=t.mix(c,(.62,.80,1,1),t.m('GREATER_THAN',j,.86)); p=t.bsdf(Base_Color=(.018,.022,.028),Roughness=.10); p.inputs['Specular IOR Level'].default_value=.8; t.set(p.inputs['Emission Color'],c); nz=t('Noise',Vector=t('TexCoord').outputs['Object'],Scale=.9,Detail=3.).outputs[0]; t.set(p.inputs['Emission Strength'],t.m('MULTIPLY',t.m('MULTIPLY',on,t.ramp(nz,.34,.66,.25,1.25)),t.m('ADD',.25,t.m('MULTIPLY',j,.9)))); t.out(p); mats.REG['citywin']=lambda:m; return m
def tower(name,W,L,H,seed,wall):
    """house from the roof side: windows on all four faces. Its top is at z=0 so that it can be scaled down to its own height"""
    r=np.random.default_rng(seed); B=Builder(); B.box(wall,(W,L,H),(0,0,-H/2)); B.box('kerb',(W+.5,L+.5,.6),(0,0,-.1)); fh=3.3; pw=[2.3,2.9,1.7,2.5][seed%4]; ww=pw*[.55,.70,.62,.48][seed%4]; wh=[1.7,2.0,2.1,1.5][seed%4]
    for face,(a,b) in enumerate(((W,L),(W,L),(L,W),(L,W))):
        n=max(2,int((a-1.2)/pw)); 
        for q in range(int(H/fh)-1):
            z=-1.9-q*fh
            for i in range(n):
                x=(i-(n-1)/2)*pw; s=1 if face%2 else -1; c=(x,s*(b/2+.03),z) if face<2 else (s*(b/2+.03),x,z); B.box('citywin',(ww,.06,wh) if face<2 else (.06,ww,wh),c)
    k=seed%5; B.box(wall,(W*.35,L*.35,3.2),(W*.1,L*.12,1.6)); 
    if k in (0,3): tank(B,(-W*.24,-L*.2,0),1.5)
    if k in (1,2): B.cyl('batk',.09,9,(W*.1,L*.12,7.),seg=6); B.box('beac',(.40,.40,.40),(W*.1,L*.12,11.6))
    for i in range(4): B.box('steelg',(1.6,1.2,1.1),(r.uniform(-.38,.38)*W,r.uniform(-.38,.38)*L,.7))
    return B.build(name)
def tank(B,at,k=1.):
    """wooden water tank on legs"""
    with B.at(at,(0,0,20),k):
        for x in (-1,1):
            for y in (-1,1): B.box('steelg',(.14,.14,3.),(x*.95,y*.95,1.5))
            B.tube('steelg',[(x*.95,-.95,.2),(x*.95,.95,2.8)],.04,5); B.tube('steelg',[(-.95,x*.95,.2),(.95,x*.95,2.8)],.04,5)
        B.box('steelg',(2.5,2.5,.14),(0,0,3.05)); B.cyl('tankw',1.35,2.9,(0,0,4.55),seg=36); 
        for z in (3.5,4.2,4.9,5.6): B.lathe('steelg',[(1.355,z),(1.385,z+.02),(1.385,z+.07),(1.355,z+.09)],seg=36)
        B.lathe('steelg',[(1.55,5.95),(0,7.1)],seg=36)
def city(ev,z=-34.):
    from r21 import places; winmat(ev); W=[]
    for i,(k,tn) in enumerate((('brick',(1.05,.80,.70)),('plaster',(1.0,.86,.68)),('concrete',(.9,.92,.95)),('brick',(.8,.62,.55)),('plaster',(.80,.84,.88)))): w=places.wallm(f'cw{i}',k,tn); mats.REG[f'cw{i}']=(lambda w:lambda:w)(w); W.append(f'cw{i}')
    r=np.random.default_rng(12); dims=[(16,20,60),(22,15,60),(14,14,75),(26,18,60),(18,24,60),(12,16,90),(30,16,60),(20,20,80)]; P=[tower(f'tw{i}',a,b,h,i,W[i%5]) for i,(a,b,h) in enumerate(dims)]; pos=[];pk=[]
    for gx in range(-13,14):
        for gy in range(-13,14):
            x=gx*31+r.normal(0,2.); y=gy*34+r.normal(0,2.); d=math.hypot(x,y)
            if d<44 or d>430: continue
            tall=r.random(); top=-15+13*r.random()+(24*r.random()+6 if tall>.72 else 0)*min(1,max(0,(d-55)/80))+(38*r.random() if tall>.95 and d>150 else 0)
            if d<60: top=min(top,-6)
            if abs((math.degrees(math.atan2(y,x))-SUNAZ+180)%360-180)<20: top=min(top,-3)
            pos.append((x,y,top)); pk.append(int(r.integers(0,8)))
    scatter('city',P,pos,yaw=np.array([r.choice([0,math.pi])+.12 for _ in pos]),scale=1.,pick=np.array(pk)); world.plane('street',-900,900,-900,900,mats.ground('street','asphalt'),z)
    places.hills((.040,.050,.060),1500,95)
# ---------------------------------------------------------------- roof terrace
class Deck:
    """5 stools in a W: x, y of each, and how high the seats are"""
    def __init__(s,ev,xy,z):
        r=np.random.default_rng(3); B=Builder()
        for i in range(-34,35): 
            y0=-6.; 
            while y0<4.2: L=r.uniform(1.8,3.2); y1=min(y0+L,4.25); B.box('deck',(.136,y1-y0-.004,.03),(i*.142,(y0+y1)/2,-.015+r.normal(0,.0006)),bevel=.004); y0=y1
        B.build('deck_o',smooth=30); B=Builder(); B.box('batk',(9.8,10.4,.05),(0,-.9,-.09)); B.build('under')
        w=paraw(); mats.REG['para']=lambda:w; B=Builder(); B.box('para',(10.4,.28,.86),(0,4.42,.38)); B.box('kerb',(10.6,.42,.09),(0,4.42,.855),bevel=.02)
        for x in (-5.1,5.1): B.box('para',(.28,10.4,.86),(x,-.8,.38)); B.box('kerb',(.42,10.6,.09),(x,-.8,.855),bevel=.02)
        B.build('para_o'); B=Builder()                  # poles and the string of lights
        PO=[(-2.3,4.0),(2.3,4.0),(-4.6,.6),(4.6,.6)]
        for x,y in PO: B.cyl('batk',.028,3.0,(x,y,1.5),seg=16); B.cyl('batk',.09,.02,(x,y,.01),seg=24)
        s.bul=[]; n=13
        for a,b,sag,m in ((PO[2],PO[0],.35,9),(PO[0],PO[1],.42,13),(PO[1],PO[3],.35,9)):
            c=[(lerp(a[0],b[0],u),lerp(a[1],b[1],u),2.95-sag*4*u*(1-u)) for u in np.linspace(0,1,41)]; B.tube('batk',c,.0045,5)
            for j in range(m): u=(j+.5)/m; p=(lerp(a[0],b[0],u),lerp(a[1],b[1],u),2.95-sag*4*u*(1-u)); B.cyl('batk',.013,.035,(p[0],p[1],p[2]-.018),seg=10); s.bul.append((p[0],p[1],p[2]-.066))
        B.build('poles'); B=Builder()
        for p in s.bul: B.lathe('bulb',[(0,-.034),(.018,-.030),(.029,-.012),(.030,.004),(.018,.026),(.011,.036)],at=p,seg=14)
        o=B.build('bulbs',smooth=60)
        for x,y,z_,e in ((-1.15,3.85,2.5,62),(1.15,3.85,2.5,62),(-3.4,2.3,2.55,60),(3.4,2.3,2.55,60)): l=bpy.data.lights.new('bl','POINT'); l.color=(1,.60,.28); l.shadow_soft_size=.22; q=obj('bl',l); q.location=(x,y,z_); q['e']=e; q.visible_camera=False; ev.bulbs.append(q)
        l=bpy.data.lights.new('bl','AREA'); l.color=(1,.66,.36); l.size=2.2; q=obj('blf',l); q.location=(-1.6,-3.6,2.9); q.rotation_euler=(V((1.6,3.4,-1.7))).to_track_quat('-Z','Y').to_euler(); q['e']=95; q.visible_camera=False; ev.bulbs.append(q)
        s.xy=xy; s.z=z; s.st=[]
        for i,(x,y) in enumerate(xy): s.st.append(stool(i+1,(x,y,0),z[i]))
        B=Builder(); tank(B,(-15.,17.,-4.5),1.35); B.build('bigtank',smooth=20)
def stool(n,at,H):
    B=Builder(); B.cyl('stoolw',.135,.026,(0,0,H-.013),seg=64,bevel=.007); B.cyl('batk',.030,.05,(0,0,H-.05),seg=24)
    for a in (45,135,225,315): c,q=math.cos(a*D),math.sin(a*D); B.tube('batk',[(.092*c,.092*q,H-.026),(.150*c,.150*q,.006)],.0095,8)
    B.lathe('batk',[(.120,.225),(.128,.232),(.120,.239),(.112,.232),(.120,.225)],seg=40)
    B.box('platew',(.128,.006,.128),(0,-.122,H-.120),(-7,0,0),bevel=.004); 
    with B.at((0,-.122,H-.120),(-7,0,0)): B.text('ink',str(n),.130,(0,-.0034,0),(90,0,0),h=.0006,font=FONT); B.tube('batk',[(-.045,.002,.06),(-.045,.01,.085)],.0025,5); B.tube('batk',[(.045,.002,.06),(.045,.01,.085)],.0025,5)
    o=B.build(f'stool{n}',smooth=40); o.location=at; return o
# ---------------------------------------------------------------- drone with n batteries
BL,BW,BH,BG=.098,.060,.0210,.0222; BZ=.0262
def battery(B,at=(0,0,0),r=(0,0,0),k=1.):
    """0.08 kg pack: yellow case, black ends, little name plate that says No. 9001"""
    with B.at(at,r,k):
        B.box('baty',(BL-.026,BW,BH),(0,0,0),bevel=.0028,seg=3)
        for s in (-1,1): B.box('batk',(.0135,BW-.0006,BH-.0006),(s*(BL/2-.0068),0,0),bevel=.0026,seg=3)
        for s in (-1,1):
            B.text('ink','9001',.0098,(.0008 if s<0 else -.0008,s*(BW/2+.0001),.0002),(90,0,180 if s>0 else 0),h=.0003,font=INTB)
            for j in range(4): B.cyl('ledoff',.0019,.0010,(.0135+j*.0052 if s<0 else -.0135-j*.0052,s*(BW/2+.0002),-.0002),'y',12)
class Drone:
    def __init__(s,n,name=None,paint='body47',num=None):
        name=name or f'dr{n}'; s.n=n; s.c=gk.drone(name,str(n) if num is None else num,withbowl=False,paint=paint); s.root=s.c.root; B=Builder()
        for i in range(n): battery(B,(0,0,BZ+BH/2+i*BG))
        t=BZ+n*BG; w=BW/2+.0014; h=.0215
        for x in (-.024,):          # strap
            B.loft('strap',[[(x+dx,y,z) for y,z in ((-w,.004),(-w,t-.002),(-w+.004,t+.0012),(w-.004,t+.0012),(w,t-.002),(w,.004))] for dx in (0,.0135)],close=False,caps=False)
        s.pack=B.build(name+'_pk',parent=s.root,smooth=40); s.led=[]
        for j in range(4):
            B=Builder()
            for i in range(n):
                for sd in (-1,1): B.cyl('ledon',.0021,.0012,((.0135+j*.0052)*(1 if sd<0 else -1),sd*(BW/2+.0005),BZ+BH/2+i*BG-.0002),'y',12)
            s.led.append(B.build(f'{name}_l{j}',parent=s.root))
    def pose(s,p,q=(1,0,0,0),spin=(0,0,0,0),soc=1.):
        s.c.pose(p,q,spin); 
        if NOW.main: [show(o,soc>j*.25+.01) for j,o in enumerate(s.led)]
    def show(s,on): show(s.root,on)
# ---------------------------------------------------------------- bear in a folding chair
class Sitter(gk.Bear):
    def __init__(s,k=2.15,name='bear'):
        super().__init__(k,name,headset=False); s.leg=[]
        for j in (-1,1):
            e=empty(f'{name}lg{j}',s.root); e.location=(0,j*.031,s.HIP)
            for n in (f'{name}l{j}',f'{name}l{j}_f',f'{name}f{j}',f'{name}f{j}_f'): o=bpy.data.objects[n]; o.parent=e; o.location=(0,-j*.031,-s.HIP)
            s.leg.append(e)
    def sit(s,hip,legs=(-80,-80),**k):
        s.pose(V(hip)-V((0,0,s.HIP*s.k)),**k)
        for e,a in zip(s.leg,legs): e.rotation_euler=(0,a*D,0)
def chair(at,yaw):
    """striped folding chair, faces +x before turning"""
    root=empty('chair'); root.location=at; root.rotation_euler=(0,0,yaw*D); B=Builder(); w=.235
    for y in (-w,w): B.tube('stoolw',[(-.30,y,.0),(.0,y,.27),(.27,y,.44)],.014,8); B.tube('stoolw',[(.26,y*.93,.0),(-.05,y*.93,.30),(-.34,y*.93,.86)],.014,8); B.box('stoolw',(.46,.05,.018),(.0,y*1.06,.47),bevel=.006)
    for p in ((-.34,.86),(.27,.44),(-.30,.02),(.26,.02)): B.cyl('stoolw',.012,2*w,(p[0],0,p[1]),'y',12)
    pr=[(.27,.452),(.12,.375),(-.03,.335),(-.13,.375),(-.20,.52),(-.27,.69),(-.34,.872)]; n=9
    for j in range(n):
        y0=-w+.02+j*(2*w-.04)/n; y1=y0+(2*w-.04)/n; v=[(x,y,z) for x,z in pr for y in (y0,y1)]; f=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(pr)-1)]; B.add('cloth' if j%2==0 else 'cloth2',v,f)
    B.build('chair_b',parent=root,smooth=40); return root
def blanket(root):
    """over the bear's lap and legs, in the chair's own directions"""
    U=np.linspace(0,1,34); W_=np.linspace(-1,1,40); r=np.random.default_rng(2); v=[]
    for u in U:
        x=-.10+.50*u; top=.545-.10*u**2-.30*max(0,u-.80)**1.3*3
        for w in W_: a=abs(w); y=w*.30; z=top-.20*max(0,a-.62)**1.5*3+.010*math.sin(w*9+u*5)+.008*math.sin(u*17+w*4)+.05*math.exp(-((a-.28)/.16)**2)*(1-u*.3); v.append((x+.012*math.sin(w*7),y,z))
    n=len(W_); f=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(len(U)-1) for j in range(n-1)]; o=obj('blanket',mesh('blanket',v,f,'blank',smooth=180),root); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.012; return o
# ---------------------------------------------------------------- flights
class Log:
    """a whole flight. hover(s): how it floats, s seconds after it settled. end(s): the way down, s=0 at touchdown"""
    def __init__(s,f):
        z=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'data',f+'.npz')); s.t=z['t']; s.p=z['p']; s.q=z['q']; s.r=z['rps']; s.soc=z['soc']; s.P=z['P']; s.T=float(z['T']); s.touch=float(z['touch'])
    def at(s,t): 
        i=int(np.clip(np.searchsorted(s.t,t)-1,0,len(s.t)-2)); f=cl((t-s.t[i])/(s.t[i+1]-s.t[i])); m=lambda A:A[i]*(1-f)+A[i+1]*f; q=m(s.q); return V(m(s.p)),tuple(q/np.linalg.norm(q)),float(m(s.r).mean()),float(m(s.soc))
