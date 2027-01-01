"""python3 summ.py f1 f2 ..   what every flight said: how far the lower drone went down, how low it got, air on it, how far the upper one moved, turns a second"""
import sys; from fly import *
for tag in sys.argv[1:]:
    try:
        T,L,U,J=load(tag); e=dict((x,t) for t,x in J['ev']); a=e['over']; i0,i1=np.searchsorted(T,a-1.9),np.searchsorted(T,a); h0=-L[i0:i1,2].mean(); q=(T>a+2)&(T<a+11); h=-L[q,2]; u0=-U[i0:i1,2].mean() if 0 else -U[np.searchsorted(T,a+2),2]
        s=(T>a+5)&(T<a+9); print(f"{tag:8s} start {h0:.2f} m, lowest {h.min():.2f} m, down {100*(h0-h.min()):.0f} cm, at 5 to 9 s {100*(h0+L[s,2].mean()):.0f} cm, air {L[s,21].mean()*3.6:.0f} km/h, fastest motor {L[s,13:17].max():.0f}/s, upper moves {100*np.ptp(U[s,2]):.0f} cm up and down")
    except Exception as x: print(tag,'?',repr(x)[:120])
