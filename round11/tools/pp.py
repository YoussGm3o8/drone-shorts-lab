import json,sys,numpy as np
tag,a,b,st=sys.argv[1],*map(float,sys.argv[2:5]); d=json.load(open(f'data/{tag}.json')); P=np.array(d['p']).reshape(-1,3); q=np.array(d['q']).reshape(-1,4); dt=d['dt']; t0=d['t0']
for t in np.arange(a,b,st):
    i=min(int(round((t-t0)/dt)),len(P)-2); p=P[i]; v=(P[min(i+5,len(P)-1)]-P[max(i-5,0)])/(10*dt); x,y,z,w=q[i]; up=1-2*(x*x+y*y); fz=2*(x*z-w*y); lz=2*(y*z+w*x)
    print('%.1f p %.1f %.1f %.1f v %.1f %.1f %.1f roll %.0f pitch %.0f'%(t,*p,*v,np.degrees(np.arctan2(lz,up)),np.degrees(np.arcsin(np.clip(fz,-1,1)))), *['%s %.3g'%(k,d['ch'][k][i]) for k in sys.argv[5:]])
if len(sys.argv)<6: print([m for m in d['marks'] if a-5<=m[0]<=b+5])
