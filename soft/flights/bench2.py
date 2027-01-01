import sys; sys.path.insert(0,'lib'); from soft import *; import time
for p in (.33,.67,1.):
  for sub in (4,8):
    s=Soft(p,gust=0,sub=sub); s.shm=[0]*40; t=time.time(); mx=0
    for i in range(400*sub*2): s.step([1360 if i>400 else 1000]*4,1/400/sub,0,{}); mx=max(mx,abs(s.B.w[0]))
    print(p,sub,round(time.time()-t,1),s.B.p,[round(x) for x in s.tilt()],round(mx,2),s.acc)
