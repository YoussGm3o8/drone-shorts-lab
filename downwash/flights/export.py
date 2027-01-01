import sys; from fly import *
for tag in ('f1','f2','f3','b4'):
    T,L,U,J=load(tag); e=dict((x,t) for t,x in J['ev']); a=e['over']; i=np.arange(np.searchsorted(T,a-1),np.searchsorted(T,a+14),4); h0=-L[np.searchsorted(T,a-1.9):np.searchsorted(T,a),2].mean()
    c=lambda X:np.c_[X[i,0:3],X[i,3:7],X[i,7:10],X[i,13:17],X[i,17:21].sum(1),X[i,21]]; np.savez_compressed(os.path.expanduser(f'../data/{tag}.npz'),t=(T[i]-a).astype(np.float32),lo=c(L).astype(np.float32),up=c(U).astype(np.float32),h0=h0); h=-c(L)[:,2]; t=T[i]-a; w=(t>2)&(t<11); print(tag,'h0 %.2f'%h0,'lowest %.2f at %.2f'%(h[w].min(),t[w][h[w].argmin()]),'drop %.0f cm'%(100*(h0-h[w].min())))
    if tag[0]=='b':
        for q in np.arange(3,8.6,.5): k=np.searchsorted(t,q); print('   %.1f h %.2f vz %.1f air %.1f rps %.0f upn %.2f'%(q,h[k],-c(L)[k,9],c(L)[k,15],c(L)[k,10:14].mean(),c(U)[k,0]))
