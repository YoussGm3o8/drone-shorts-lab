import sys,subprocess,json,queue,concurrent.futures as cf
q=queue.Queue(); [q.put(i) for i in range(4)]; R={r['seed']:r for r in map(json.loads,open('data/counted_a.jsonl'))}
def go(s):
    i=q.get(); d=R[s]['dist']
    try: r=json.loads(subprocess.run(['./fly',str(i),f'w{i}',str(s),str(d),f'data/trk/{s}.f32'],capture_output=True,text=True,timeout=120).stdout)
    finally: q.put(i)
    a=R[s]; return f"{d:.0f} {s} {r['why']:8s} same={r['why']==a['why'] and abs(r['back_max']-a['back_max'])<.01} tc {r['tcrash']:.2f} back {r['back_max']:.1f} side {r['side']} alt {r['alt']} lean {r['maxlean']} gust {r['gust']:.0f}"
S=list(range(500000,500008))+list(range(503000,503010))+list(range(504000,504014))+list(range(505000,505014))+list(range(509000,509008))+[509086,508034,506020]
with cf.ThreadPoolExecutor(4) as ex:
    for x in ex.map(go,S): print(x)
