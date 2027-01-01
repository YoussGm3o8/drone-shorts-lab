"""python evolve.py SEED [GENS] [POP]  -> runs/sSEED/gNN.json (every drone, every result) and tracks"""
import sys, os, json, math, random, subprocess, time, threading, queue
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__)); seed=int(sys.argv[1]); GENS=int(sys.argv[2]) if len(sys.argv)>2 else 30; POP=int(sys.argv[3]) if len(sys.argv)>3 else 100
RACE=5.0; KEEP=10; D=.1295; SP=.136; R0=.30; RM=.35; JIT=.02; W=4
rnd=random.Random(1000+seed); out=f'{H}/runs/s{seed}'; os.makedirs(out+'/trk',exist_ok=True)
def okp(ms,p):
    x,y=p; dx=max(0,abs(x)-.05); dy=max(0,abs(y)-.025)
    return math.hypot(dx,dy)>=.067 and all(math.hypot(x-a,y-b)>=SP for a,b,_ in ms)
def newm(ms,R):
    for _ in range(500):
        r=R*math.sqrt(rnd.random()); a=rnd.random()*2*math.pi; p=(r*math.cos(a),r*math.sin(a))
        if okp(ms,p): return (*p,rnd.choice((-1,1)))
def first():
    while True:
        n=rnd.randint(3,8); ms=[]
        for _ in range(n):
            m=newm(ms,R0)
            if m is None: break
            ms.append(m)
        if len(ms)==n: return ms
def child(par):
    while True:
        ms=list(par); note=[]
        k=rnd.random()<.1; l=rnd.random()<.1; f=rnd.random()<.1
        if l and len(ms)>3: ms.pop(rnd.randrange(len(ms))); note.append('lost a motor')
        new=[]
        for x,y,s in ms: new.append((x+rnd.gauss(0,JIT),y+rnd.gauss(0,JIT),s))
        if f: i=rnd.randrange(len(new)); x,y,s=new[i]; new[i]=(x,y,-s); note.append('flipped a spin')
        if not all(okp(new[:i],(m[0],m[1])) and math.hypot(m[0],m[1])<=RM for i,m in enumerate(new)): continue
        if k and len(new)<8:
            m=newm(new,RM)
            if m is None: continue
            new.append(m); note.append('gained a motor')
        return new,note
slots=queue.Queue(); [slots.put((seed%50)*10+i) for i in range(W)]
def fly(g,i,ms):
    s=slots.get()
    try:
        gf=f'/dev/shm/g{s}.txt'; open(gf,'w').write(''.join(f'{x:.5f} {y:.5f} {k}\n' for x,y,k in ms)); tr=f'{out}/trk/g{g:02d}_{i:03d}.trk'
        for a in range(3):
            r=subprocess.run([H+'/fly',str(s),f'/dev/shm/evo{s}',gf,str(seed*1000000+g*1000+i+1),str(RACE),tr],capture_output=True,text=True)
            try: d=json.loads(r.stdout)
            except Exception: d={'why':'sim stopped','d':0,'err':r.stdout+r.stderr}
            if d['why'] not in('sim stopped','did not arm'): break
            print('retry',g,i,d['why'],flush=True)
        return d
    finally: slots.put(s)
pop=[dict(id=i,par=None,note=[],m=first()) for i in range(POP)]; nid=POP
for g in range(GENS+1):
    t=time.time()
    with ThreadPoolExecutor(W) as ex: res=list(ex.map(lambda k: fly(g,k,pop[k]['m']),range(POP)))
    for p,r in zip(pop,res): p['r']=r
    json.dump(pop,open(f'{out}/g{g:02d}.json','w')); order=sorted(range(POP),key=lambda k:-pop[k]['r']['d']); b=pop[order[0]]; ds=sorted(r['d'] for r in res)
    print(f"gen {g:2d} best {b['r']['d']:6.1f} m  #10 {pop[order[9]]['r']['d']:6.1f}  middle {ds[POP//2]:6.1f}  crashed {sum(r['why']=='crash' for r in res):3d} no takeoff {sum(r['why'] in('no mix','never took off') for r in res):3d}  motors {b['r'].get('n')}  counts {[sum(len(p['m'])==n for p in pop) for n in range(3,9)]}  {time.time()-t:.0f} s",flush=True)
    if g==GENS: break
    new=[]
    for k in order[:KEEP]:
        p=pop[k]; new.append(dict(id=p['id'],par=p['par'],note=['stayed'],m=p['m']))
    for k in order[:KEEP]:
        for _ in range(POP//KEEP-1):
            m,note=child(pop[k]['m']); new.append(dict(id=nid,par=pop[k]['id'],note=note,m=m)); nid+=1
    pop=new
