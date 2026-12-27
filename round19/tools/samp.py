import json,sys,math
import numpy as np
n,a,b,s=sys.argv[1],*map(float,sys.argv[2:5]); d=json.load(open(f'data/{n}.json')); P=np.array(d['p']).reshape(-1,3); Q=np.array(d['q']).reshape(-1,4)
for t in np.arange(a,b+1e-6,s):
    i=min(len(P)-2,max(0,int(round((t-d['t0'])/d['dt'])))); p=P[i]; v=(P[min(i+5,len(P)-1)]-P[max(i-5,0)])/(10*d['dt']); x,y,z,w=Q[i]; up=1-2*(x*x+y*y); fx=1-2*(y*y+z*z); fy=2*(x*y+w*z); fz=2*(x*z-w*y)
    print(f"{t:7.1f} scene({p[1]:7.1f},{-p[0]:7.1f},{p[2]:6.1f}) v({v[1]:6.1f},{-v[0]:6.1f},{v[2]:6.1f}) up {up:5.2f} fwd({fy:.2f},{-fx:.2f},{fz:.2f})", *[f"{k}={d['ch'][k][i]:.0f}" for k in sys.argv[5:]])
