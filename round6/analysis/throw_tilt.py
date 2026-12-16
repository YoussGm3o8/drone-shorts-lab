import numpy as np, sys, os, math
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', sys.argv[1], 'poses.csv')):
    s=l.split()
    if s[1]!='d0__base_link': continue
    t=float(s[0]); 
    if t<61.9 or t>75: continue
    if int(round(t*1000))%100: continue
    w,x,y,z=map(float,s[5:9]); tilt=math.degrees(math.acos(max(-1,min(1,1-2*(x*x+y*y)))))
    print(f'{t:6.2f} pos={float(s[2]):6.2f} {float(s[3]):6.2f} {float(s[4]):6.2f} tilt={tilt:5.0f}')
