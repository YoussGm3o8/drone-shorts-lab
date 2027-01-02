import sys; sys.path.insert(0,'lib'); from fall4 import *; from multiprocessing import Pool
def job(a):
    name,h,v,ti,k=a; n=300; p=draw(n,np.random.default_rng(5),**k); H=fall(h,0,0,p,1); f=fall(h,v,ti,p,2); d=f-H; return f"{name:34s} h{h} v{v} tilt{ti} | hover {np.median(H):.2f} ({np.percentile(H,5):.2f}-{np.percentile(H,95):.2f}) fast {np.median(f):.2f} ({np.percentile(f,5):.2f}-{np.percentile(f,95):.2f}) | fast later {np.median(d):+.2f} ({np.percentile(d,5):+.2f} {np.percentile(d,95):+.2f}) hover first {100*(d>0).mean():.0f}%"
J=[]
for v,ti in ((12,20),(18,40),(22,50)):
    for nm,k in (('all drawn',{}),('free .75 axial',dict(free=.75,axial=1)),('free .75 along wind',dict(free=.75,axial=0)),('props still',dict(free=0)),('free, rotors 12mm up',dict(free=.75,zr=.012,zb=0)),('free, no offset',dict(free=.75,zr=0,zb=0)),('still, 12mm',dict(free=0,zr=.012,zb=0))): J.append((nm,100,v,ti,k))
J+=[('all drawn',40,18,40,{}),('all drawn',60,22,50,{})]
if __name__=='__main__':
    with Pool(4) as P:
        for l in P.imap(job,J): print(l,flush=True)
