import sys; from sweep import *
L=[(n,s,5,8,3,d,14) for d in (45,135,225,315) for s in range(11,17) for n in (13,30,0)]; R=run(L,{'TKO':'1.95','AFTER':'9','BM':'.057','BR':'.0335','BK':'18000','BC':'6'})
for i in range(0,len(L),3):
    print(L[i][5],L[i][1],*[{k:(round(v,2) if isinstance(v,float) else v) for k,v in R[i+j].items()} for j in range(3)],sep='  ')
