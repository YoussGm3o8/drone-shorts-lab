import sys,subprocess,json,queue,concurrent.futures as cf
q=queue.Queue(); [q.put(i) for i in range(4)]; R={r['seed']:r for r in map(json.loads,open('data/counted_a.jsonl'))}
def go(a):
    s,k=a; i=q.get(); d=R[s]['dist']
    try: r=json.loads(subprocess.run(['./fly',str(i),f'w{i}',str(s),str(d),f'data/trk/{s}_{k}.f32'],capture_output=True,text=True,timeout=120).stdout)
    finally: q.put(i)
    return f"{d:.0f} {s}_{k} {r['why']:8s} counted {R[s]['why']} {R[s]['back_max']} tc {r['tcrash']:.2f} back {r['back_max']:.3f} side {r['side']} alt {r['alt']}"
S=[(s,k) for s in (509086,503003,504001,505002) for k in range(8)]
with cf.ThreadPoolExecutor(4) as ex:
    for x in ex.map(go,S): print(x)
