"""Small modelling kit. B=Builder(); B.box('paint',(.1,.2,.05),at=(0,0,0),bevel=.004); ob=B.build('name'). Units are metres, z is up, x is forward."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector as V, Matrix, Euler, Quaternion
from . import mats
def rot(r): return r.to_matrix() if hasattr(r,'to_matrix') else Euler([math.radians(a) for a in r]).to_matrix()
AX={'x':Matrix(((0,0,1),(0,1,0),(-1,0,0))),'y':Matrix(((1,0,0),(0,0,1),(0,-1,0))),'z':Matrix.Identity(3)}   # turns +z into that axis
class Builder:
    def __init__(s): s.v=[];s.f=[];s.m=[];s.mats=[];s.stack=[Matrix.Identity(4)]
    def at(s,pos=(0,0,0),r=(0,0,0),k=1):
        """with B.at(pos, rot): everything inside is placed there"""
        b=s
        class C:
            def __enter__(c): b.stack.append(b.stack[-1]@Matrix.LocRotScale(V(pos),rot(r).to_quaternion(),V((k,k,k)) if not hasattr(k,'__len__') else V(k)))
            def __exit__(c,*a): b.stack.pop()
        return C()
    def add(s,mat,v,f,at=(0,0,0),r=(0,0,0)):
        if mat not in s.mats: s.mats.append(mat)
        k=s.mats.index(mat); M=s.stack[-1]@Matrix.Translation(V(at))@rot(r).to_4x4(); o=len(s.v); flip=M.determinant()<0
        s.v+= [tuple(M@V(p)) for p in v]; s.f+=[tuple(i+o for i in (q[::-1] if flip else q)) for q in f]; s.m+=[k]*len(f)
    def _bm(s,mat,bm,at,r):
        bm.verts.index_update(); s.add(mat,[v.co.copy() for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],at,r); bm.free()
    def box(s,mat,size,at=(0,0,0),r=(0,0,0),bevel=0,seg=2,taper=1):
        bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); 
        for v in bm.verts: t=taper if v.co.z>0 else 1; v.co=V((v.co.x*size[0]*t,v.co.y*size[1]*t,v.co.z*size[2]))
        if bevel: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bevel,min(size)*.49),segments=seg,affect='EDGES',profile=.5)
        s._bm(mat,bm,at,r)
    def lathe(s,mat,prof,at=(0,0,0),axis='z',seg=32,r=(0,0,0)):
        """prof: list of (radius, height), bottom to top"""
        v=[];f=[];n=len(prof);R=AX[axis]
        for i in range(seg):
            a=2*math.pi*i/seg; c,q=math.cos(a),math.sin(a)
            v+=[R@V((p[0]*c,p[0]*q,p[1])) for p in prof]
        for i in range(seg):
            j=(i+1)%seg
            for k in range(n-1):
                a,b,c,d=i*n+k,j*n+k,j*n+k+1,i*n+k+1
                if prof[k][0]<1e-7: f.append((a,c,d))
                elif prof[k+1][0]<1e-7: f.append((a,b,c))
                else: f.append((a,b,c,d))
        s.add(mat,v,f,at,r)
    def cyl(s,mat,rad,h,at=(0,0,0),axis='z',seg=24,bevel=0,r=(0,0,0),r2=None):
        b=min(bevel,rad*.6,h*.45); q=r2 if r2 is not None else rad
        p=[(0,-h/2),(rad-b,-h/2)]+([(rad-b*.3,-h/2+b*.3),(rad,-h/2+b),(q,h/2-b),(q-b*.3,h/2-b*.3)] if b else [(rad,-h/2),(q,h/2)][1 if False else 0:])+[(q-b,h/2),(0,h/2)]
        s.lathe(mat,p,at,axis,seg,r)
    def tube(s,mat,pts,rad,seg=8,close=False,cap=True):
        """a wire or pipe through the points, smoothed"""
        P=[V(p) for p in pts]; n=len(P)
        if n>2:
            Q=[]
            for i in range(n-1):
                a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,n-1)]
                for k in range(6): t=k/6; Q.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
            P=Q+[P[-1]]
        v=[];f=[];up=V((0,0,1)); prev=None
        for i,p in enumerate(P):
            d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); 
            if prev is None: x=d.cross(up if abs(d.z)<.9 else V((1,0,0))).normalized()
            else: x=(prev-d*prev.dot(d)).normalized()
            prev=x; y=d.cross(x); rr=rad[i*len(rad)//len(P)] if hasattr(rad,'__len__') else rad
            v+=[p+(x*math.cos(2*math.pi*k/seg)+y*math.sin(2*math.pi*k/seg))*rr for k in range(seg)]
        for i in range(len(P)-1):
            for k in range(seg): j=(k+1)%seg; f.append((i*seg+k,i*seg+j,(i+1)*seg+j,(i+1)*seg+k))
        if cap: f+=[tuple(range(seg))[::-1],tuple((len(P)-1)*seg+k for k in range(seg))]
        s.add(mat,v,f)
    def plate(s,mat,outline,h,at=(0,0,0),r=(0,0,0),bevel=0,holes=()):
        """flat shape cut out of a sheet. holes: (x,y,radius)"""
        cu=bpy.data.curves.new('p','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=max(h/2-bevel,1e-5); cu.bevel_depth=bevel; cu.bevel_resolution=1; cu.offset=-bevel
        for L in [outline]+[[(x+q*math.cos(2*math.pi*i/20),y+q*math.sin(2*math.pi*i/20)) for i in range(20)][::-1] for x,y,q in holes]:
            sp=cu.splines.new('POLY'); sp.points.add(len(L)-1); sp.use_cyclic_u=True
            for i,p in enumerate(L): sp.points[i].co=(p[0],p[1],0,1)
        s._curve(mat,cu,at,r)
    def text(s,mat,txt,size,at=(0,0,0),r=(0,0,0),h=.0002,font=None,align='CENTER'):
        cu=bpy.data.curves.new('t','FONT'); cu.body=txt; cu.size=size; cu.extrude=h; cu.align_x=align; cu.align_y='CENTER'
        if font: cu.font=bpy.data.fonts.load(font,check_existing=True)
        s._curve(mat,cu,at,r)
    def _curve(s,mat,cu,at,r):
        o=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(o); d=bpy.context.evaluated_depsgraph_get(); m=o.evaluated_get(d).to_mesh()
        s.add(mat,[v.co.copy() for v in m.vertices],[tuple(p.vertices) for p in m.polygons],at,r); o.evaluated_get(d).to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(cu) if cu.name in bpy.data.curves else None
    def loft(s,mat,rings,close=True,caps=True,at=(0,0,0),r=(0,0,0)):
        """skin through rings of points (same count each): bodies, hulls, wings"""
        n=len(rings[0]); v=[p for R in rings for p in R]; f=[]
        for i in range(len(rings)-1):
            for k in range(n if close else n-1): j=(k+1)%n; f.append((i*n+k,i*n+j,(i+1)*n+j,(i+1)*n+k))
        if caps: f+=[tuple(range(n))[::-1],tuple((len(rings)-1)*n+k for k in range(n))]
        s.add(mat,v,f,at,r)
    def build(s,name='part',smooth=35,parent=None,sub=0):
        me=bpy.data.meshes.new(name); me.from_pydata(s.v,[],s.f); me.polygons.foreach_set('material_index',s.m)
        for m in s.mats: me.materials.append(mats.get(m))
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces) if False else None; bm.to_mesh(me); bm.free()
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth)); me.update()
        o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
        if parent: o.parent=parent
        if sub: m=o.modifiers.new('s','SUBSURF'); m.levels=m.render_levels=sub
        return o
def mesh(name,v,f,mat=None,smooth=None):
    """fast mesh from numpy arrays. f: (n,3) or (n,4)"""
    v=np.asarray(v,np.float32); f=np.asarray(f,np.int32); me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); k=f.shape[1]; me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32)); me.update(calc_edges=True)
    if smooth is not None: me.shade_smooth()
    if mat: me.materials.append(mats.get(mat))
    return me
def obj(name,data,parent=None,link=True):
    o=bpy.data.objects.new(name,data)
    if link: bpy.context.scene.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def empty(name='e',parent=None): return obj(name,None,parent)
def scatter(name,protos,pos,yaw=None,scale=None,pick=None,tilt=None):
    """thousands of copies of a few objects, almost free in memory. protos: list of objects (they get hidden)"""
    n=len(pos); r=np.random.default_rng(1); c=bpy.data.collections.new(name+'_p')
    for i,p in enumerate(protos):
        for q in list(p.users_collection): q.objects.unlink(p)
        p.name=f'{i:03d}_{name}'; c.objects.link(p)
    me=bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co',np.asarray(pos,np.float32).ravel())
    ro=np.zeros((n,3),np.float32); ro[:,2]=r.random(n)*6.283 if yaw is None else yaw
    if tilt is not None: ro[:,:2]=r.normal(0,tilt,(n,2))
    for nm,ty,d in (('rt','FLOAT_VECTOR',ro),('sc','FLOAT',np.ones(n) if scale is None else np.broadcast_to(scale,n)),('pk','INT',r.integers(0,len(protos),n) if pick is None else pick)):
        a=me.attributes.new(nm,ty,'POINT'); a.data.foreach_set('vector' if ty=='FLOAT_VECTOR' else 'value',np.asarray(d,np.int32 if ty=='INT' else np.float32).ravel())
    o=obj(name,me); g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry'); N=g.nodes.new; L=g.links.new
    gi,go,ip,ci=N('NodeGroupInput'),N('NodeGroupOutput'),N('GeometryNodeInstanceOnPoints'),N('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=c; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True
    def at(nm,ty): a=N('GeometryNodeInputNamedAttribute'); a.data_type=ty; a.inputs['Name'].default_value=nm; return [x for x in a.outputs if x.enabled][0]
    L(gi.outputs[0],ip.inputs['Points']); L(ci.outputs[0],ip.inputs['Instance']); ip.inputs['Pick Instance'].default_value=True; L(at('pk','INT'),ip.inputs['Instance Index']); L(at('rt','FLOAT_VECTOR'),ip.inputs['Rotation']); L(at('sc','FLOAT'),ip.inputs['Scale']); L(ip.outputs[0],go.inputs[0])
    m=o.modifiers.new('i','NODES'); m.node_group=g; return o
