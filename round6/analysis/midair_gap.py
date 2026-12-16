import numpy as np, sys, os
d={}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', sys.argv[1], 'poses.csv')):
    s=l.split()
    if s[1].endswith('base_link'): d.setdefault(s[1],[]).append([float(x) for x in [s[0]]+s[2:5]])
a=np.array(d['d0__base_link']); b=np.array(d['d1__base_link'])
n=min(len(a),len(b)); a=a[:n]; b=b[:n]
dist=np.linalg.norm(a[:,1:]-b[:,1:],axis=1); i=dist.argmin()
print('min dist', dist[i], 't', a[i,0]); 
for k in range(max(0,i-300), min(n,i+800), 50): print(round(a[k,0],2), a[k,1:].round(2), b[k,1:].round(2))
