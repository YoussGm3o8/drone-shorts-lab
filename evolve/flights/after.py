"""python after.py SEED FIRSTSLOT WHAT  (after evolution). WHAT: line | duel | four | minus"""
import sys,os,json,math,random,subprocess,queue
from concurrent.futures import ThreadPoolExecutor
import statistics as st
H=os.path.dirname(os.path.abspath(__file__)); seed=int(sys.argv[1]); S0=int(sys.argv[2]); what=sys.argv[3]; W=4
G=[json.load(open(f'{H}/runs/s{seed}/g{g:02d}.json')) for g in range(31)]; best=max(G[30],key=lambda p:p['r']['d'])
os.makedirs(f'{H}/after/s{seed}',exist_ok=True); slots=queue.Queue(); [slots.put(S0+i) for i in range(W)]
def fly(tag,ms,sd):
    s=slots.get()
    try:
        gf=f'/dev/shm/g{s}.txt'; open(gf,'w').write(''.join(f'{x:.5f} {y:.5f} {k}\n' for x,y,k in ms))
        for a in range(3):
            r=subprocess.run([H+'/fly',str(s),f'/dev/shm/evo{s}',gf,str(sd),'5.0',f'{H}/after/s{seed}/{tag}_{sd}.trk'],capture_output=True,text=True)
            try: d=json.loads(r.stdout)
            except Exception: d={'why':'sim stopped','d':0}
            if d['why'] not in('sim stopped','did not arm'): break
        return d
    finally: slots.put(s)
Q=[tuple(map(float,l.split())) for l in open(H+'/quad.g') if l.strip()]; Q=[(x,y,int(k)) for x,y,k in Q]
def many(tag,ms,n=20):
    with ThreadPoolExecutor(W) as ex: r=list(ex.map(lambda i: fly(tag,ms,900001+i),range(n)))
    d=[x['d'] for x in r]; return dict(tag=tag,mean=st.mean(d),sd=st.pstdev(d),min=min(d),max=max(d),why=sorted({x['why'] for x in r}),mass=r[0].get('mass'),vend=r[0].get('vend'),d=d)
if what=='line':
    by={}
    for g,p in enumerate(G):
        for q in p: by.setdefault(q['id'],(g,q))
    def anc(i):
        L=[]
        while i is not None: L.append(i); i=by[i][1]['par']
        return L[::-1]
    L=anc(best['id']); json.dump([dict(id=i,gen=by[i][0],note=by[i][1]['note'],m=by[i][1]['m'],d=by[i][1]['r']['d']) for i in L],open(f'{H}/after/line{seed}.json','w'))
    for i in L: g,q=by[i]; print(i,'gen',g,len(q['m']),'motors',q['note'],round(q['r']['d'],1))
    print('founders alive',[len({anc(q['id'])[0] for q in p}) for p in G]); print('best by gen',[round(max(q['r']['d'] for q in p),1) for p in G]); print('winner',best['m'])
elif what=='duel':
    for t,m in (('win',best['m']),('quad',Q)): r=many(t,m); json.dump(r,open(f'{H}/after/{t}{seed}.json','w')); print({k:v for k,v in r.items() if k!='d'})
elif what=='minus':
    for i in range(len(best['m'])): r=many(f'minus{i}',best['m'][:i]+best['m'][i+1:],2); print(i,{k:v for k,v in r.items() if k!='d'},flush=True)
elif what=='four':
    sys.argv=['x','999','0','0']; src=open(H+'/evolve.py').read(); src=src[:src.index('slots=queue')]; ns={'__file__':H+'/evolve.py','__name__':'e'}; exec(src,ns); L=[]
    while len(L)<100:
        m=ns['first']()
        if len(m)==4: L.append(m)
    with ThreadPoolExecutor(W) as ex: r=list(ex.map(lambda i: fly(f'four{i}',L[i],990000+i),range(100)))
    from collections import Counter
    print(Counter(x['why'] for x in r)); d=sorted((x['d'] for x in r),reverse=True); print([round(x) for x in d[:20]]); json.dump([dict(m=a,r=b) for a,b in zip(L,r)],open(f'{H}/after/four.json','w'))
