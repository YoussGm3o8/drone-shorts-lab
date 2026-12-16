import numpy as np, math
def ground_obj(path, size=800, tile=10.0):
    h=size/2; u=size/tile
    open(path,'w').write(f"""mtllib ground.mtl
v {-h} {-h} 0
v {h} {-h} 0
v {h} {h} 0
v {-h} {h} 0
vt 0 0
vt {u} 0
vt {u} {u}
vt 0 {u}
vn 0 0 1
f 1/1/1 2/2/1 3/3/1
f 1/1/1 3/3/1 4/4/1
""")
def icosphere(sub=2):
    t=(1+5**.5)/2
    V=[(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
    V=[np.array(v)/np.linalg.norm(v) for v in V]
    F=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    for _ in range(sub):
        cache={}; NF=[]
        def mid(a,b):
            k=(min(a,b),max(a,b))
            if k not in cache:
                m=(V[a]+V[b]); V.append(m/np.linalg.norm(m)); cache[k]=len(V)-1
            return cache[k]
        for a,b,c in F:
            ab,bc,ca=mid(a,b),mid(b,c),mid(c,a); NF+= [(a,ab,ca),(b,bc,ab),(c,ca,bc),(ab,bc,ca)]
        F=NF
    return np.array(V),F
def tree_obj(path, seed, h=9.0, crown=3.0):
    rng=np.random.default_rng(seed); vs=[]; ns=[]; fs=[]; base=0
    Vs,Fs=icosphere(2)
    n=int(rng.integers(14,22))
    for i in range(n):
        # clumps distributed in an ellipsoid crown
        th=rng.uniform(0,2*math.pi); r=crown*0.75*math.sqrt(rng.uniform(0,1)); zc=h*0.55+rng.uniform(0,h*0.42)
        taper=1-(zc-h*0.55)/(h*0.5)
        cx,cy=r*taper*math.cos(th), r*taper*math.sin(th)
        rad=crown*rng.uniform(0.38,0.6)*(0.6+0.5*taper)
        noise=1+0.18*rng.standard_normal(len(Vs))
        P=Vs*rad*noise[:,None]*np.array([1,1,0.85])+np.array([cx,cy,zc])
        vs+=list(P); ns+=list(Vs*np.array([1,1,1.15])); fs+=[(a+base,b+base,c+base) for a,b,c in Fs]; base+=len(Vs)
    with open(path,'w') as f:
        for v in vs: f.write(f'v {v[0]:.3f} {v[1]:.3f} {v[2]:.3f}\n')
        for v in ns:
            v=v/np.linalg.norm(v); f.write(f'vn {v[0]:.3f} {v[1]:.3f} {v[2]:.3f}\n')
        for a,b,c in fs: f.write(f'f {a+1}//{a+1} {b+1}//{b+1} {c+1}//{c+1}\n')
for i in range(6): tree_obj(f'mesh/tree{i}.obj', 100+i, h=8+i%3, crown=2.6+0.3*(i%2))
print('ok')
