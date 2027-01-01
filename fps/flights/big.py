import sys; from sweep import *
k=sys.argv[1]
if k=='hover':
    for tsw in (5,0):
        Ns=[2,5,8,10,11,12,13,14,15,20,30,0]; L=[(n,s,tsw,0,0,0,20) for n in Ns for s in range(11,31 if tsw else 17)]; R=run(L,{'TKO':'1.95'})
        print('number set '+('in the hover' if tsw else 'before take-off'))
        for n in Ns:
            r=[x for a,x in zip(L,R) if a[0]==n]; f=[x['tumble']-tsw for x in r if x['tumble']>0]
            print(f"{n or 400:4d}  stays up {sum(x['tumble']<0 and x['crash']<0 for x in r)}/{len(r)}  tips over after {min(f):.2f} to {max(f):.2f} s" if f else f"{n or 400:4d}  stays up {sum(x['tumble']<0 and x['crash']<0 for x in r)}/{len(r)}",' biggest lean %.1f to %.1f'%(min(x['maxtilt'] for x in r),max(x['maxtilt'] for x in r)))
else:
    bv=float(sys.argv[2]); Ns=[int(x) for x in sys.argv[3].split(',')]; D=range(0,360,45); S=range(11,17)
    L=[(n,s,5,8,bv,d,12) for n in Ns for d in D for s in S]; R=run(L,{'TKO':'1.95','AFTER':'9','BM':'.057','BR':'.0335','BK':'18000','BC':'6'})
    for n in Ns:
        r=[(a,x) for a,x in zip(L,R) if a[0]==n]; print(f"{n or 400:4d}  stays up {sum(x['crash']<0 for a,x in r)}/{len(r)}  hits {sum(x['hit']>0 for a,x in r)}  by direction",{d:sum(x['crash']<0 for a,x in r if a[5]==d) for d in D},flush=True)
