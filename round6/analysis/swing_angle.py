import numpy as np, sys, os, math
d={}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', sys.argv[1], 'poses.csv')):
    s=l.split(); d.setdefault(s[1],[]).append([float(x) for x in [s[0]]+s[2:]])
b=np.array(d['d0__base_link']); L=np.array(d['d0__load'])
n=min(len(b),len(L))
for k in range(0,n,int(sys.argv[2]) if len(sys.argv)>2 else 100):
    if b[k,3]<0.5 and k<n-300: continue
    rel=L[k,1:4]-b[k,1:4]; ang=math.degrees(math.atan2(math.hypot(rel[0],rel[1]), -rel[2]))
    print(f'{b[k,0]:6.2f} drone x={b[k,1]:6.2f} z={b[k,3]:5.2f}  load x={L[k,1]:6.2f} z={L[k,3]:5.2f} swing={ang:5.1f}')
