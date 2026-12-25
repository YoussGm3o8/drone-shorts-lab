import sys; sys.path.insert(0, sys.path[0] + '/../../round9/lib9')
import logtrack as L, numpy as np
D = L.read(f'{sys.path[1]}/../runs/{sys.argv[1]}/flight.BIN', extra=tuple({c.split(".")[0] for c in sys.argv[3:]})); T = L.track(D); st = float(sys.argv[2])
for t, x in D['MSG']: 
    if t > 5: print(f'{t:7.1f} {x}')
for t, x in D['MODE']: print(f'{t:7.1f} MODE {x}')
c = sys.argv[3:]; print('t n e u | gs |', *c)
for t in np.arange(T.t[0], T.t[-1], st):
    p = T.pos(t); q = T.pos(t + .5); f = T.rot(t).as_matrix()[:, 0]; print(f'{t:6.1f} {p[1]:7.1f} {p[0]:6.1f} {p[2]:5.1f} | {np.hypot(*(q-p)[:2])*2:5.1f} | pitch {np.degrees(np.arcsin(f[2])):5.1f} |', *[f'{np.interp(t, D[x.split(".")[0]]["t"], D[x.split(".")[0]][x.split(".")[1]]):.2f}' for x in c])
