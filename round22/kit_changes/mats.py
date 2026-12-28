"""Materials. get('name') builds it once. Add your own with @mat. Every solid one has wear, scuffs and dust built in through paint()."""
import bpy, os
TEX=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tex'); REG={}; HERO=True
SIZE=dict(asphalt=3.0,concrete=4.0,dirt=3.0,macro=40.0,cardboard=1.0,plaster=2.0,snow=4.0,sand=4.0,scratch=1.0,rock=4.0,wood=1.5,brick=.25)
class T:
    """short way to wire nodes. t('Bump',Height=x,Strength=.5) returns the node, t.o(node) its first output"""
    def __init__(s,tree): s.t=tree; s.y=0
    def __call__(s,ty,_=None,**k):
        for p in ('ShaderNode','ShaderNodeTex',''):
            try: n=s.t.nodes.new(p+ty); break
            except RuntimeError: n=None
        if n is None: raise KeyError(ty)
        for a,b in (_ or {}).items(): setattr(n,a,b)
        for a,b in k.items():
            i=n.inputs[int(a[1:])] if a[0]=='i' and a[1:].isdigit() else n.inputs[a.replace('_',' ')]; s.set(i,b)
        return n
    def set(s,i,b):
        if hasattr(b,'outputs'): b=next(o for o in b.outputs if o.enabled)
        if isinstance(b,bpy.types.NodeSocket): s.t.links.new(b,i)
        elif i.type=='RGBA' and len(b)==3: i.default_value=(*b,1)
        else: i.default_value=b
    def m(s,op,a,b=0,c=0,clamp=False): n=s('Math',{'operation':op,'use_clamp':clamp}); [s.set(n.inputs[i],x) for i,x in enumerate((a,b,c))]; return n.outputs[0]
    def mix(s,a,b,f,mode='MIX'):
        n=s('Mix',{'data_type':'RGBA','blend_type':mode}); s.set(n.inputs[0],f); s.set(n.inputs[6],a); s.set(n.inputs[7],b); return n.outputs[2]
    def lerp(s,a,b,f): n=s('Mix',{'data_type':'FLOAT'}); s.set(n.inputs[0],f); s.set(n.inputs[2],a); s.set(n.inputs[3],b); return n.outputs[0]
    def ramp(s,x,a,b,lo=0,hi=1): n=s('MapRange',{'interpolation_type':'SMOOTHSTEP'}); [s.set(n.inputs[i],v) for i,v in enumerate((x,a,b,lo,hi))]; return n.outputs[0]
    def img(s,f,vec,data=False,box=False,ext='REPEAT'):
        im=bpy.data.images.load(os.path.join(TEX,f),check_existing=True) if not os.path.isabs(f) else bpy.data.images.load(f,check_existing=True)
        if data: im.colorspace_settings.name='Non-Color'
        n=s('Image',{'image':im,'extension':ext}); 
        if box: n.projection='BOX'; n.projection_blend=.25
        s.set(n.inputs[0],vec); return n
    def rgb(s,c): n=s('RGB'); n.outputs[0].default_value=(*c[:3],1); return n.outputs[0]
    def scale(s,vec,k,off=(0,0,0),r=(0,0,0)): n=s('Mapping',Location=off,Rotation=r,Scale=(k,k,k) if not hasattr(k,'__len__') else k); s.set(n.inputs[0],vec); return n.outputs[0]
    def bsdf(s,**k): return s('BsdfPrincipled',**k)
    def out(s,sh,disp=None):
        o=s('OutputMaterial'); s.set(o.inputs[0],sh)
        if disp is not None: s.set(o.inputs[2],disp)
def new(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.node_tree.nodes.clear(); return m,T(m.node_tree)
def mat(f): REG[f.__name__]=f; return f
def get(name):
    if not isinstance(name,str): return name
    if name in bpy.data.materials: return bpy.data.materials[name]
    f=REG[name]; r=f(); r.name=name; return r
def paint(name,color,rough=.45,metal=0,coat=0,wear=.4,dust=.35,scuff=.5,under=(.33,.33,.34),under_metal=1,size=1.0,bump=0,edge=.0035,dustc=(.36,.30,.22),spec=.5,src=None):
    """a used surface: chipped edges showing what's under, hairline scratches, grime patches, dust lying on top. size = metres of one texture tile, use about 3x the object"""
    m,t=new(name); g=t('NewGeometry'); tc=t('TexCoord').outputs['Object']; v=t.scale(tc,1/size); s=t.img('scratch_r.png',v,True,True).outputs[0]; gr=t.img('scratch_c.png',t.scale(tc,.8/size,(.37,.11,.7)),True,True).outputs[0]
    c=color if not isinstance(color,tuple) else (*color,1)
    if src:    # colour from a picture on the uv map, or from vertex colours (old three.js models)
        if src[0]=='uv': (f,rep,off)=src[1]; c=t.mix(t.img(f,t.scale(t('UVMap').outputs[0],(*rep,1),(*off,0))).outputs[0],(*src[2],1),1,'MULTIPLY')
        else: c=t('Attribute',{'attribute_name':'col'}).outputs[0]; mk=t('Attribute',{'attribute_name':'mt'}).outputs[2]; me=t.m('COMPARE',mk,2,.4); metal=t.m('MAXIMUM',metal,me); rough=t.lerp(rough,.34,me)
    c=t.mix(c,(.045,.040,.034,1),t.m('MULTIPLY',gr,.55*wear)); r=t.m('ADD',rough,t.m('MULTIPLY',gr,.25)); r=t.m('ADD',r,t.m('MULTIPLY',s,.25*scuff)); mt=metal
    c=t.mix(c,t.mix(c,(.7,.7,.7,1),.25) if src else tuple(min(1,x*1.7+.05) for x in color)+(1,) if isinstance(color,tuple) else (.5,.5,.5,1),t.m('MULTIPLY',s,.45*scuff))
    if wear and edge and HERO:
        b=t('Bevel',{'samples':3},Radius=edge); d=t('VectorMath',{'operation':'DOT_PRODUCT'}); t.set(d.inputs[0],b.outputs[0]); t.set(d.inputs[1],g.outputs['Normal']); e=t.m('SUBTRACT',1,d.outputs['Value']); k=t.ramp(t.m('ADD',t.m('MULTIPLY',e,2.2),t.m('MULTIPLY',t.m('SUBTRACT',s,.35),.55)),.62-.35*wear,.72-.35*wear)
        c=t.mix(c,(*under,1),k); mt=t.lerp(metal,under_metal,k); r=t.lerp(r,.42,k); nrm=b.outputs[0]
    else: nrm=None
    up=t('SeparateXYZ',Vector=g.outputs['Normal']).outputs[2]; du=t.m('MULTIPLY',t.ramp(up,.35,.95),t.ramp(gr,.05,.75),clamp=True); du=t.m('MULTIPLY',du,dust); c=t.mix(c,(*dustc,1),du); r=t.lerp(r,.95,du); mt=t.m('MULTIPLY',mt,t.m('SUBTRACT',1,du))
    if bump: b2=t('Bump',Strength=bump,Distance=.0006,Height=s); nrm=b2 if nrm is None else (t.set(b2.inputs['Normal'],nrm),b2)[1]
    p=t.bsdf(Base_Color=c,Roughness=r,Metallic=mt); p.inputs['Specular IOR Level'].default_value=spec
    if coat: p.inputs['Coat Weight'].default_value=coat; p.inputs['Coat Roughness'].default_value=.08
    if nrm is not None: t.set(p.inputs['Normal'],nrm)
    t.out(p); return m
def ground(name,kind='asphalt',wet=0.,bump=1.,tint=(1,1,1),macro=1.,scale=1.,stains=.6,tracks=.0):
    """kind: asphalt concrete dirt sand snow rock plaster. wet 0..1: 0.3 damp, 0.6 puddles, 1 standing water nearly everywhere"""
    m,t=new(name); pos=t('NewGeometry').outputs['Position']; k=1/(SIZE[kind]*scale); v=t.scale(pos,k); v2=t.scale(pos,k*.77,(.31,.17,0),(0,0,.9)); mc=t('SeparateColor',Color=t.img('macro_c.png',t.scale(pos,1/40.),False).outputs[0]).outputs; mc2=t('SeparateColor',Color=t.img('macro_c.png',t.scale(pos,1/11.,(.2,.6,0),(0,0,.5)),False).outputs[0]).outputs
    a=t.ramp(mc2[1],.35,.65); c=t.mix(t.img(kind+'_c.png',v).outputs[0],t.img(kind+'_c.png',v2).outputs[0],a); r=t.lerp(t.img(kind+'_r.png',v,True).outputs[0],t.img(kind+'_r.png',v2,True).outputs[0],a); h=t.lerp(t.img(kind+'_h.png',v,True).outputs[0],t.img(kind+'_h.png',v2,True).outputs[0],a)
    c=t.mix(c,(*[x*.5 for x in tint],1),1,'MULTIPLY') if tint!=(1,1,1) else c
    var=t.m('ADD',t.m('MULTIPLY',mc[0],-.42*macro*stains),t.m('ADD',1.0,t.m('MULTIPLY',mc[1],.34*macro))); var=t.m('SUBTRACT',var,t.m('MULTIPLY',mc2[0],.30*stains*macro)); c=t.mix(c,t('CombineColor',Red=var,Green=var,Blue=var),1,'MULTIPLY')
    if tracks: c=t.mix(c,(.02,.02,.02,1),t.m('MULTIPLY',mc[2],tracks))
    dist={'asphalt':.006,'concrete':.005,'dirt':.014,'sand':.03,'snow':.05,'rock':.12,'plaster':.004}[kind]*scale; nr=t('Bump',Strength=.85*bump if bump<=1 else 1,Distance=dist*max(1,bump),Height=h)
    if wet:
        f=t.m('ADD',t.m('MULTIPLY',mc2[1],.55),t.m('ADD',t.m('MULTIPLY',mc[1],.45),t.m('MULTIPLY',h,.22))); pu=t.ramp(f,.95-.55*(1-wet),.86-.55*(1-wet)); damp=t.ramp(f,1.35-.55*(1-wet),.85-.55*(1-wet)); c=t.mix(c,(.36,.35,.34,1),t.m('MULTIPLY',damp,1.0),'MULTIPLY'); r=t.lerp(t.m('MULTIPLY',r,t.lerp(1,.45,damp)),.025,pu); nr.inputs['Strength'].default_value=1; t.set(nr.inputs['Strength'],t.m('MULTIPLY',t.m('SUBTRACT',1,pu),.85*bump))
    p=t.bsdf(Base_Color=c,Roughness=r,Normal=nr); p.inputs['Specular IOR Level'].default_value=.10 if not wet else .5
    if kind=='snow': p.inputs['Subsurface Weight'].default_value=0; p.inputs['Sheen Weight'].default_value=.15
    t.out(p); return m
def flat(name,color,rough=.6,metal=0,emit=0,**k):
    m,t=new(name); p=t.bsdf(Base_Color=color,Roughness=rough,Metallic=metal)
    if emit: p.inputs['Emission Color'].default_value=(*color,1); p.inputs['Emission Strength'].default_value=emit
    for a,b in k.items(): t.set(p.inputs[a.replace('_',' ')],b)
    t.out(p); return m
def tint(name,color,emit): 
    m,t=new(name); t.out(t('Emission',Color=color,Strength=emit)); return m
# ---- ready ones
@mat
def carbon():
    m,t=new('carbon'); tc=t('TexCoord').outputs['Object']; s=t('SeparateXYZ',Vector=t.scale(tc,(1/.004,1/.004,1/.004))).outputs
    fx,fy=[t.m('FRACT',s[i]) for i in (0,1)]; tw=t.m('GREATER_THAN',t.m('FRACT',t.m('ADD',t.m('MULTIPLY',t.m('FLOOR',s[0]),.5),t.m('MULTIPLY',t.m('FLOOR',s[1]),.5))),.25); c=t.mix((.018,.018,.020,1),(.052,.052,.056,1),tw); sc=t.img('scratch_r.png',t.scale(tc,2.5),True,True).outputs[0]; gr=t.img('scratch_c.png',t.scale(tc,2),True,True).outputs[0]; up=t('SeparateXYZ',Vector=t('NewGeometry').outputs['Normal']).outputs[2]
    c=t.mix(c,(.16,.16,.16,1),t.m('MULTIPLY',sc,.35)); du=t.m('MULTIPLY',t.m('MULTIPLY',t.ramp(up,.3,.9),t.ramp(gr,.1,.8)),.14); c=t.mix(c,(.36,.30,.22,1),du); p=t.bsdf(Base_Color=c,Roughness=t.lerp(t.lerp(.34,.22,tw),.9,du)); p.inputs['Coat Weight'].default_value=.35; p.inputs['Coat Roughness'].default_value=.18; t.out(p); return m
@mat
def rubber(): return paint('rubber',(.022,.022,.022),.82,wear=.25,dust=.55,scuff=.6,edge=0,size=.6)
@mat
def black(): return paint('black',(.022,.022,.024),.42,wear=.35,dust=.4,scuff=.7,under=(.10,.10,.10),under_metal=0,size=.35,edge=.0012)
@mat
def alu(): return paint('alu',(.62,.62,.63),.32,1,wear=.2,dust=.2,scuff=.7,size=.3,edge=0)
@mat
def steel(): return paint('steel',(.42,.42,.43),.38,1,wear=.4,dust=.25,scuff=.8,size=.4,edge=0)
@mat
def orange(): return paint('orange',(.72,.16,.02),.38,coat=.15,wear=.45,dust=.35,scuff=.6,under=(.12,.12,.12),under_metal=0,size=.35,edge=.0012)
@mat
def copper(): return flat('copper',(.72,.27,.10),.3,1)
@mat
def white(): return paint('white',(.72,.72,.70),.45,wear=.4,dust=.35,scuff=.5,size=.5,edge=.0015)
@mat
def lens(): return flat('lens',(.004,.004,.008),.03,Coat_Weight=1.0)
@mat
def glass():
    m,t=new('glass'); g=t('BsdfPrincipled',Base_Color=(.93,.98,.95),Roughness=.0,IOR=1.5); g.inputs['Transmission Weight'].default_value=1; tr=t('BsdfTransparent',Color=(.90,.95,.92)); lp=t('LightPath'); t.out(t('MixShader',i0=lp.outputs['Is Shadow Ray'],i1=g,i2=tr)); return m
@mat
def ledr(): return tint('ledr',(1,.05,.02),30)
@mat
def ledg(): return tint('ledg',(.05,1,.15),20)
@mat
def paintline():
    """worn road paint, put it on a sheet 2 mm above the ground"""
    m,t=new('paintline'); pos=t('NewGeometry').outputs['Position']; h=t.img('asphalt_h.png',t.scale(pos,1/3.),True).outputs[0]; w=t.img('scratch_c.png',t.scale(pos,1/2.3),True).outputs[0]; k=t.ramp(t.m('ADD',t.m('MULTIPLY',h,.9),t.m('MULTIPLY',w,.8)),.86,.66); p=t.bsdf(Base_Color=t.mix((.62,.61,.57,1),(.30,.28,.25,1),t.m('MULTIPLY',w,.8)),Roughness=.7); t.out(t('MixShader',i0=k,i1=t('BsdfTransparent'),i2=p)); return m
