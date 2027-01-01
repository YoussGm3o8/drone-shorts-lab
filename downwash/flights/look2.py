import sys; from fly import *
for tag in sys.argv[1:]:
    T,L,U,J=load(tag); e=dict((x,t) for t,x in J['ev']); print(tag,J['ev'])
    for t in np.arange(e['over']+3,e['over']+9,.25): i=np.searchsorted(T,t); print(f"{t:6.2f} {t-e['over']:5.2f} up n {U[i,0]:5.2f} e {U[i,1]:5.2f} h {-U[i,2]:.2f} | lo n {L[i,0]:5.2f} e {L[i,1]:5.2f} h {-L[i,2]:.3f} vz {-L[i,9]:.2f} air {L[i,21]:.1f} tilt {tilt(L[i:i+1])[0]:.0f} rps {L[i,13:17].mean():.0f}")
