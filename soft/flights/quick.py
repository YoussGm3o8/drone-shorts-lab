"""quick look without ArduPilot: a small copy of its rate + angle loop, only to find good step sizes and see the trend"""
import sys; sys.path.insert(0,'lib'); from soft import *; import soft as S, time
def run(p,sub,T=5,kp=.135,ki=.135,kd=.0036,ang=4.5,flt=20,hov=None,**k):
    s=Soft(p,gust=.3,sub=sub,**k); s.shm=[0]*40; dt=1/400; I=[0,0]; f=[0,0]; fd=[0,0]; al=dt/(dt+1/2/math.pi/flt); thr=0; z=[];mx=0; out=None; t0=time.time(); hi=[]
    for n in range(int(T*400)):
        t=n*dt; q=s.B.q; r=math.atan2(2*(q[0]*q[1]+q[2]*q[3]),1-2*(q[1]**2+q[2]**2)); pi=math.asin(max(-1,min(1,2*(q[0]*q[2]-q[3]*q[1])))); h=-s.B.p[2]-.14
        tgt=2; vz=-s.B.v[2]; thr=min(.9,t*.6) if h<.1 and t<2 else min(.9,max(.1,.37+.25*(max(-1,min(1,tgt-h))-vz)))
        u=[0,0]
        for i,a in enumerate((r,pi)):
            of=f[i]; f[i]+=(s.B.w[i]-f[i])*al; e=-ang*a-f[i]; d=-(f[i]-of)/dt; fd[i]+=(d-fd[i])*al; I[i]=max(-.3,min(.3,I[i]+ki*e*dt)); u[i]=kp*e+I[i]+kd*fd[i]
        x=.5; pw=[max(0,min(1,thr+c)) for c in (-x*u[0]+x*u[1],x*u[0]-x*u[1],x*u[0]+x*u[1],-x*u[0]-x*u[1])]
        from math import sqrt
        pwm=[1000+1000*(.1+.85*((sqrt((1-.65)**2+4*.65*y)-(1-.65))/(2*.65))) for y in pw]
        for j in range(sub): s.step(pwm,dt/sub,t,{})
        tl=math.degrees(math.acos(max(-1,min(1,1-2*(s.B.q[1]**2+s.B.q[2]**2))))); hi.append((t,h,tl,math.hypot(*s.B.w[:2]),max(s.tilt()),s.touch)); 
        if tl>80 or s.m.nv and s.d.warning[mj.mjtWarning.mjWARN_BADQACC].number: out=('bad numbers' if s.d.warning[mj.mjtWarning.mjWARN_BADQACC].number else 'flipped',round(t,2)); break
    H=np.array(hi); g=H[len(H)//2:]; print(p,'sub',sub,k,(kp,kd,flt),out,'height',H[:,1].max().round(2),'tilt max',H[:,2].max().round(1),'rate late',np.degrees(g[:,3].mean()).round(1),'arm',g[:,4].mean().round(0),g[:,4].max().round(0),'touch',int(H[:,5].max()),round(time.time()-t0),'s',flush=True)
if __name__=='__main__':
    a=sys.argv[1:]; run(float(a[0]),int(a[1]),**{k:float(v) for k,v in (x.split('=') for x in a[2:])})
