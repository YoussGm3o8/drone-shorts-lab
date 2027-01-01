"""Under the water: the surface seen from below, light patches, bubbles, the foot of an iceberg."""
from icesea import *; from r21.fx import Bits,ball
COL=(.006,.085,.115)
@mat
def bubblem():
    m,t=new('bubblem'); lw=t('LayerWeight',Blend=.35).outputs['Facing']; e=t('Emission',Color=(.55,.88,.92,1),Strength=.75); t.out(t('MixShader',i0=t.ramp(lw,.35,.95,.04,.9),i1=t('BsdfTransparent',Color=(1,1,1)),i2=e)); return m
class Top(places.Water):
    def mat(s,color,clear,foam):
        m,t=new('watertop'); p=t('NewGeometry'); q=t.scale(p.outputs['Position'],(1,1,0)); s.n1=t('Noise',{'noise_dimensions':'4D'},Vector=q,Scale=3.,Detail=4.,Roughness=.55); s.n2=t('Noise',{'noise_dimensions':'4D'},Vector=q,Scale=1.,Detail=3.); b=t('Bump',Strength=1.,Distance=.09,Height=t.m('ADD',s.n2.outputs[0],t.m('MULTIPLY',s.n1.outputs[0],.45)))
        d=t.m('ABSOLUTE',t('VectorMath',{'operation':'DOT_PRODUCT'},i0=p.outputs['Incoming'],i1=b).outputs[1]); w=t.ramp(d,.50,.80); c=t.mix((.008,.115,.15,1),(.42,.80,.86,1),w); e=t('Emission',Color=c,Strength=t.lerp(.9,1.55,w)); t.out(e); return m
def gobo():
    """bright lines of light through the waves, as a filter in front of the sun"""
    m,t=new('gobo'); p=t.scale(t('NewGeometry').outputs['Position'],(1,1,0)); wv=t('Noise',{'noise_dimensions':'4D'},Vector=p,Scale=1.6,Detail=2.); q=t('VectorMath',{'operation':'ADD'},i0=p,i1=t('VectorMath',{'operation':'SCALE'},i0=wv.outputs[1],Scale=.55).outputs[0]).outputs[0]; v=t('TexVoronoi',{'feature':'DISTANCE_TO_EDGE','voronoi_dimensions':'4D'},Vector=q,Scale=3.1); k=t.ramp(v.outputs[0],.16,.0,.10,1.); far=t.ramp(t.m('DIVIDE',t('VectorMath',{'operation':'LENGTH'},i0=p).outputs['Value'],30.),.17,.37,0.,1.); t.out(t('BsdfTransparent',Color=t.mix(t.mix((0,0,0,1),(1,1,1,1),k),(.5,.5,.5,1),far))); m.use_nodes=True; return m,(wv,v)   # far away the lines blur into even light
def ray():
    m,t=new('ray'); g=t('SeparateXYZ',Vector=t('TexCoord').outputs['UV']); x,y=g.outputs[0],g.outputs[1]; a=t.m('MULTIPLY',t.m('MULTIPLY',x,t.m('SUBTRACT',1.,x)),4.); a=t.m('MULTIPLY',a,a); a=t.m('MULTIPLY',a,t.m('MULTIPLY',y,y)); t.out(t('AddShader',i0=t('BsdfTransparent',Color=(1,1,1)),i1=t('Emission',Color=(.25,.75,.82,1),Strength=t.m('MULTIPLY',a,.085)))); return m
class Bubbles:
    """rise at their own speed, wobble. add(t0, place, n, spread, size)"""
    def __init__(s,seed=1): s.r=np.random.default_rng(seed); s.E=[]; s.b=None
    def add(s,t0,p,n=20,box=.1,size=(.004,.02),dt=.2): r=s.r; s.E.append(np.c_[t0+r.random(n)*dt,np.asarray(p,float)+r.normal(0,box,(n,3)),size[0]*(size[1]/size[0])**(r.random(n)**1.4),r.random((n,3))*6.28]); return s
    def at(s,t):
        if s.b is None: s.D=np.concatenate(s.E); s.b=Bits('bub',[ball(2)],np.zeros(len(s.D),int),s.D[:,4],('bubblem',),smooth=True)
        if not NOW.main: return
        D=s.D; a=np.maximum(t-D[:,0],0); u=.16+7.*D[:,4]; w=5+D[:,6]; k=.10*np.minimum(a,1)
        P=D[:,1:4]+np.c_[k*np.sin(w*a+D[:,5]),k*np.cos(w*a+D[:,7]),u*a]; U=np.c_[k*w*np.cos(w*a+D[:,5]),-k*w*np.sin(w*a+D[:,7]),u]; n=len(D); s.b.set(P,np.tile([1.,0,0,0],(n,1)),U,np.zeros((n,3)),(t>D[:,0])&(P[:,2]<-.12))
def build(S,sink):
    """sink(t): where the drone is, for the bubble trail"""
    w=bpy.data.worlds.new('deepw'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree; bg=[n for n in nt.nodes if n.type=='BACKGROUND'][0]; tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); mr=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'],sx.inputs[0]); ad=nt.nodes.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.5; ad.inputs[2].default_value=.5; nt.links.new(sx.outputs[2],ad.inputs[0]); nt.links.new(ad.outputs[0],mr.inputs[0]); mr.color_ramp.elements[0].position=.12; mr.color_ramp.elements[0].color=(.001,.012,.022,1); mr.color_ramp.elements[1].position=.62; mr.color_ramp.elements[1].color=(.012,.16,.20,1); nt.links.new(mr.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.; w['amb']=(.02,.16,.20)
    S.top=Top(wave=.15,wind=50,rad=9,fine=.09,size=150,n=40); S.top.o.visible_shadow=False; S.top.o.visible_diffuse=False
    L_=bpy.data.lights.new('sun','SUN'); L_.energy=16.; L_.color=(1.,.97,.85); L_.angle=.012; o=bpy.data.objects.new('sun',L_); bpy.context.collection.objects.link(o); o.rotation_euler=(math.radians(16),math.radians(-20),0); S.sun=o
    m,S.gn=gobo(); g=world.plane('gobo',-70,70,-70,70,m,.5); 
    for a in ('camera','diffuse','glossy','transmission'): setattr(g,f'visible_{a}',False)
    A=bpy.data.lights.new('sky','AREA'); A.shape='DISK'; A.size=7; A.energy=300; A.color=(.35,.85,.95); ao=bpy.data.objects.new('sky',A); bpy.context.collection.objects.link(ao); ao.location=(0,0,2.6); ao.visible_camera=False; ao.visible_glossy=False
    K=bpy.data.lights.new('key','AREA'); K.size=2; K.energy=55; K.color=(1.,.93,.80); S.key=bpy.data.objects.new('key',K); bpy.context.collection.objects.link(S.key); S.key.visible_camera=False; S.key.visible_glossy=False
    S.rays=[]; mr_=ray(); r=np.random.default_rng(7)
    for j in range(13):
        x,y=r.uniform(-3.5,5.5),r.uniform(-1,6.5); W=r.uniform(.10,.5); a=np.array([.29,-.24]); P=np.array([(-W/2,0,0),(W/2,0,0),(W*.5*1.7,0,0),(-W*.5*1.7,0,0)]); d=np.array([.70,-.71,0]); T_=np.array([x,y,-.05]); Bt=np.array([x+a[0]*5,y+a[1]*5,-5.]); v=np.array([T_-d*W/2,T_+d*W/2,Bt+d*W,Bt-d*W]); me=bpy.data.meshes.new(f'ray{j}'); me.from_pydata(v.tolist(),[],[(0,1,2,3)]); uv=me.uv_layers.new(); [setattr(uv.data[i],'uv',c) for i,c in enumerate(((0,1),(1,1),(1,0),(0,0)))]; me.materials.append(mr_); q=bpy.data.objects.new(f'ray{j}',me); bpy.context.collection.objects.link(q); q.visible_shadow=False; S.rays.append((q,r.uniform(0,6.28),v.mean(0)))
    b=berg('foot',26,20,15,seed=21,n=30); b.scale=(1,1,-1); b.location=(17,14,0); b2=berg('foot2',14,12,7,seed=24,n=26); b2.scale=(1,1,-1); b2.location=(9,-1.5,.2)
    S.bub=Bubbles(3); 
    for k in range(60): S.bub.add(k*.05-.6,sink(k*.05-.6),9 if k<14 else 5,.14,(.0035,.021),.05)
    S.bub.add(-1.2,(-.1,-.1,-.55),420,.42,(.003,.016),1.1)
    S.dr=door(); S.dr.location=(1.35,1.1,-.20)
