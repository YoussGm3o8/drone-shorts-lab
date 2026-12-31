import numpy as np,json,sys
for f in sys.argv[1:]:
    P=np.load(f'runs/{f}/phys.npy'); T=P[:,0]; mk=[json.loads(l) for l in open(f'runs/{f}/log.jsonl') if 'mark' in l][:8]
    txt=open(f'runs/{f}.txt').read(); m=[(l.split()[1:-1],float(l.split()[-1])) for l in txt.splitlines() if l.startswith('mark')]
    print(f,m, P.shape)
    a=[t for n,t in m if n==['left']][0]
    q=P[:,4:8]; yaw=np.unwrap(np.arctan2(2*(q[:,0]*q[:,3]+q[:,1]*q[:,2]),1-2*(q[:,2]**2+q[:,3]**2)))*57.3
    for t in np.arange(a-.2,a+9.5,.4 if f!='show_n' else 1): i=np.searchsorted(T,t); print(round(t-a,1),'h',round(-P[i,3]-.045,2),'xy',P[i,1:3].round(2),'yaw',round(yaw[i]-yaw[np.searchsorted(T,a)]),'rps',P[i,30:34].round(),'g',(P[i,34:38].sum()*102).round())
