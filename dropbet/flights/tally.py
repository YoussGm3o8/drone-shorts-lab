import json,numpy as np
R={}
for l in open('results.jsonl'): r=json.loads(l); R[r['tag']]=r
d=[]
for b in range(1,21):
    h,f=R.get(f'h{b:02d}'),R.get(f'f{b:02d}')
    if h and f: g=f['t']-h['t']; d.append(g); print(b,h['t'],f['t'],f"{g:+.2f}",'hover first' if g>0 else 'FAST first','| v',f['v0'],'vz',f['vz0'],h['vz0'],'h',f['h0'],h['h0'],'lean',h['lean_mean'],f['lean_mean'],f['lean_max'],'dist',h['dist'],f['dist'])
d=np.array(d); print(len(d),'pairs, hover first',(d>0).sum(),'median',np.round(np.median(d),3),'abs',np.round(np.median(abs(d)),3),'median among hover-first',np.round(np.median(d[d>0]),3))
for k in ('n1h','n1f','n2h','n2f'):
    if k in R: print(k,R[k]['t'],R[k]['dist'],R[k]['h0'],R[k]['lean_max'])
