"""Vehicles from the older rounds, brought into Blender with real wear. Save one first with tools/getmodel.mjs, then
   P=old.load('models/plane.json','plane'); P.pose(pos,quat,[spin angles in rad]); P.move(ail=.2,ele=-.1); P.part['name'] is the empty of a named part."""
import bpy, gzip, json, base64, os, numpy as np, math
from mathutils import Quaternion as Q, Vector as V
from .geo import empty
from . import mats
def _a(s,t=np.float32): return np.frombuffer(base64.b64decode(s),t)
class Old:
    def __init__(s,root): s.root=root; s.spin=[]; s.part={}; s.ch={}; s.nodes=[]; s.rest=[]; s.dirs=[]; root.rotation_mode='QUATERNION'
    def pose(s,pos,q,spins=None):
        s.root.location=pos; s.root.rotation_quaternion=q if isinstance(q,Q) else Q(q)
        if spins is not None:
            for o,a in zip(s.spin,spins): o.rotation_quaternion=Q((0,0,1),a)
    def move(s,**k):
        """same numbers as the old set() call the probe used, scaled in between"""
        acc={}
        for n,v in k.items():
            f0,L=s.ch[n]; f=v/f0
            for i,dp,ax,an in L: p,q=acc.get(i,(V((0,0,0)),Q())); acc[i]=(p+dp*f,q@Q(ax,an*f))
        for i,(p,q) in acc.items(): o=s.nodes[i]; o.location=s.rest[i][0]+p; o.rotation_quaternion=s.rest[i][1]@q
def _mat(name,m,imgs,wear,dust,size):
    c=[min(.80,max(.018,x)) for x in m['col']]; e=m['emi']
    if e and max(e)>.3: k=max(e); return mats.tint(name,tuple(x/k for x in e),min(30,8*k))
    if m['op']<.95: g=mats.flat(name,tuple(c),.05); g.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=max(.25,m['op']); return g
    kw=dict(rough=max(.18,m['rough']),metal=m['metal'],wear=wear,dust=dust,size=size,edge=.004*size,under=(.25,.25,.25),under_metal=0)
    if m['map']>=0: kw['src']=('uv',imgs[m['map']],tuple(c))
    elif m['vc']: kw['src']=('vc',None,None)
    return mats.paint(name,tuple(c),**kw)
def load(f,name=None,wear=.35,dust=.14,size=None,hide=()):
    f=f if os.path.exists(f) else f+'.gz' if os.path.exists(f+'.gz') else f.removesuffix('.gz'); J=json.load(gzip.open(f) if f.endswith('.gz') else open(f)); name=name or os.path.basename(f).split('.')[0]; root=empty(name); C=Old(root); C.dirs=J['dirs']; C.extra=J['extra']; d=os.path.join(os.environ.get('R21_CACHE','/tmp/r21cache'),'old'); os.makedirs(d,exist_ok=True); imgs=[]
    for i,m in enumerate(J['imgs']):
        p=f'{d}/{name}_{i}.png'; open(p,'wb').write(base64.b64decode(m['url'].split(',')[1])); imgs.append((p,m['rep'],m['off']))
    if size is None:
        r=[np.linalg.norm(_a(n['pos']).reshape(-1,3),axis=1).max() for n in J['nodes'] if 'pos' in n]; size=float(np.clip(max(r)*1.2,.2,8))
    M=[_mat(f'{name}_m{i}',m,imgs,wear,dust,size) for i,m in enumerate(J['mats'])]
    for i,n in enumerate(J['nodes']):
        nm=n['name'] or f'{name}_{i}'; me=None
        if 'pos' in n and nm not in hide:
            P=_a(n['pos']).reshape(-1,3); I=_a(n['idx'],np.uint32).astype(np.int64) if 'idx' in n else np.arange(len(P)); I=I.reshape(-1,3)
            # join points that sit together so shading and chipped edges work
            key=np.round(P/ (1e-5*size)).astype(np.int64); _,u,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1); T=inv[I]; ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]); I=I[ok]; T=T[ok]
            me=bpy.data.meshes.new(nm); me.vertices.add(len(u)); me.vertices.foreach_set('co',P[u].ravel()); me.loops.add(T.size); me.loops.foreach_set('vertex_index',T.ravel().astype(np.int32)); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start',np.arange(0,T.size,3,dtype=np.int32)); L=I.ravel()
            if 'uv' in n: uv=me.uv_layers.new(name='uv'); uv.data.foreach_set('uv',_a(n['uv']).reshape(-1,2)[L].ravel())
            if 'col' in n:
                c=_a(n['col']).reshape(-1,n['cn'])[L][:,:3].copy(); c=np.clip(c,.015,.80); a=me.color_attributes.new('col','FLOAT_COLOR','CORNER'); a.data.foreach_set('color',np.c_[c,np.ones(len(c))].astype(np.float32).ravel())
            if 'mt' in n: a=me.attributes.new('mt','FLOAT','CORNER'); a.data.foreach_set('value',_a(n['mt'])[L].astype(np.float32))
            for m in n['mats']: me.materials.append(M[m])
            if 'groups' in n:
                mi=np.zeros(len(ok),np.int32)
                for g in n['groups']: mi[g['start']//3:(g['start']+g['count'])//3 if g['count'] else None]=g['materialIndex'] or 0
                me.polygons.foreach_set('material_index',mi[ok])
            me.polygons.foreach_set('use_smooth',np.ones(len(T),bool)); me.update(); me.validate()
            if 'nor' in n and me.loops and len(me.loops)==len(L): N=_a(n['nor']).reshape(-1,3)[L]; me.normals_split_custom_set(N.tolist())
        o=root if i==0 else bpy.data.objects.new(nm,me)
        if i:
            bpy.context.scene.collection.objects.link(o); o.parent=C.nodes[n['par']] if n['par']>=0 else root; o.rotation_mode='QUATERNION'; p,q,sc=n['trs']; o.location=p; o.rotation_quaternion=Q((q[3],*q[:3])); o.scale=sc
        elif me: x=bpy.data.objects.new(nm+'_0',me); bpy.context.scene.collection.objects.link(x); x.parent=root
        C.nodes.append(o); C.rest.append((o.location.copy(),o.rotation_quaternion.copy()))
        if n['name']: C.part[n['name']]=o
    C.spin=[C.part[f'spin{i}'] for i in range(len(J['dirs'])) if f'spin{i}' in C.part]
    for k,v in J['probes'].items():
        import re; f0=[float(x) for x in re.findall(r'-?\d*\.\d+|-?\d+',v['call'].split('(',1)[1]) if float(x)][0]; L=[]
        for i,(p,q,sc) in v['moved']:
            dq=C.rest[i][1].inverted()@Q((q[3],*q[:3])); ax,an=dq.to_axis_angle(); an=(an+math.pi)%(2*math.pi)-math.pi; L.append((i,V(p)-C.rest[i][0],ax,an))
        C.ch[k]=(f0,L)
    return C
