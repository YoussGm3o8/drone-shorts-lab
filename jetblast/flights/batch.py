# batch.py OUT N SEED0 DIST... : N flights at each distance, four at a time
import sys,subprocess,json,concurrent.futures as cf,queue,collections
out,n,s0=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); ds=[float(x) for x in sys.argv[4:]]
q=queue.Queue(); [q.put(i) for i in range(4)]
def go(j):
    d,s=j; i=q.get()
    try: r=subprocess.run(['./fly',str(i),f'w{i}',str(s),str(d),'-'],capture_output=True,text=True,timeout=120).stdout; return json.loads(r)
    except Exception as e: return dict(dist=d,seed=s,lived=None,why=str(e)[:80])
    finally: q.put(i)
jobs=[(d,s0+k*1000+i) for k,d in enumerate(ds) for i in range(n)]
with cf.ThreadPoolExecutor(4) as ex: R=list(ex.map(go,jobs))
with open(out,'w') as f: [f.write(json.dumps(r)+'\n') for r in R]
for d in ds:
    L=[r for r in R if r['dist']==d]; ok=[r for r in L if r['why'] in('finished','crash','fence')]
    a=lambda k,f=lambda v:sum(v)/max(1,len(v)):f([r[k] for r in ok]) if ok else None
    print(f"{d:5.0f} m lived {sum(r['lived']==True for r in L):3d}/{len(L)} wind {a('wind'):.0f} gust {a('gust',max):.0f} back {a('back_max'):.1f} max {a('back_max',max):.0f} lean {a('maxlean'):.0f} {dict(collections.Counter(r['why'] for r in L))} over {sum(bool(r.get("over")) for r in L)} alt {a("alt",lambda v:max(x[1] for x in v))} tcrash {sorted(round(r['tcrash'],1) for r in ok if r['why'] in('crash','fence'))[:6]}")
