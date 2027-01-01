import sys; sys.path.insert(0,'lib'); from soft import *; import time
for p in (.33,.67,1.):
    s=Soft(p,gust=0); s.shm=[0]*40; e=EI(p); tl0=s.tilt()[0]; z0=s.d.site_xpos[s.sid[0]][2]-s.d.qpos[2]
    f=math.sqrt(3*e/FL**3/(MT+.24*MA))/2/math.pi
    # push each tip with hover thrust, hub held: check against beam theory
    m=s.m; d=s.d; mj.mj_resetData(m,d); d.qpos[2]=5
    for k in range(3200*4):
        d.qpos[:7]=[0,0,5,1,0,0,0]; d.qvel[:6]=0; d.xfrc_applied[:]=0
        for i in range(4):
            b=s.bid[i]; F=np.array([0,0,1.5*G/4]); d.xfrc_applied[b,:3]=F; d.xfrc_applied[b,3:]=np.cross(d.site_xpos[s.sid[i]]-d.xipos[b],F)
        mj.mj_step(m,d)
    net=1.5*G/4-(MT+.3*MA)*G; lin=net*FL**3/3/e
    print(f'{p:.2f} EI {e:.3f} N m2, tip spring {3*e/FL**3:.0f} N/m, {f:.1f} Hz, rest tilt {tl0:.1f} deg, tip at rest {1000*(z0-TOP):.0f} mm, hover push: tip up {1000*(d.site_xpos[s.sid[0]][2]-5-TOP):.0f} mm (straight line sum {1000*lin:.0f}), tilt {s.tilt()[0]:.0f} deg')
s=Soft(1.,gust=0); s.shm=[0]*40; t=time.time()
for i in range(3200): s.step([1000]*16,1/3200,0,{})
print('1 s of flight takes',time.time()-t)
