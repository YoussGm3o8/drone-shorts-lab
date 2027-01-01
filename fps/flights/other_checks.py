import sys; from sweep import *
Ns=[13,15,20,25,30,40,50,60,100,0]; bv=float(sys.argv[1]); dirs=[0,45,90,135,180,225,270,315]; S=(1,2)
L=[(n,s,5,8,bv,d,12) for n in Ns for d in dirs for s in S]; R=run(L,{'TKO':'1.95'})
print('speed',bv,'dirs',dirs)
for n in Ns:
    print(n,end='  ')
    for d in dirs: print(''.join('.' if x['crash']<0 else 'X' for a,x in zip(L,R) if a[0]==n and a[5]==d),max(round(x['maxtilt']) for a,x in zip(L,R) if a[0]==n and a[5]==d),end='  ')
    print()
