"""Synchronized swimming: 12 four-thruster boats, 12 ArduRovers, one pool. python flights/ballet.py <tag> <stock|swan> <first inst> [boats]
stock: GUIDED position targets, all sent on the beat. swan: the same boats with flights/lua/swan.lua."""
import sys; sys.path[:0] = ['lib', 'flights']; from sim import *; from phys import Phys; from swanboat import Swan, table, N; import choreo as C, numpy as np
from concurrent.futures import ThreadPoolExecutor
tag, how, i0 = sys.argv[1], sys.argv[2], int(sys.argv[3]); NB = int(sys.argv[4]) if len(sys.argv) > 4 else N; T = table(tag, True)
T_, X, V = C.sample(); boats = []
def make(i):
    s = Sitl(f'{tag}/{i:02d}', 'rover', 'JSON:127.0.0.1', ['rover.parm', str(ROOT/'flights/swan.parm')], home=HOME, inst=i0+i, scripts=['flights/lua/swan.lua'] if how == 'swan' else ())
    if how == 'swan': np.savetxt(s.rd/'scripts/show.txt', np.concatenate([X[:, i], V[:, i]], 1), fmt='%.4f')
    ph = Phys(Swan, s.rd/'phys.npy', i0+i, i=i, pool=tag, start=tuple(X[0, i])); return s, ph
def ready(b):
    s, ph, v = b; setp_all(v, dict(SCR_USER2=0)); assert v.ready(200); assert v.mode('MANUAL'); assert v.arm(60); assert v.mode('HOLD' if how == 'swan' else 'GUIDED'); return 1
made = [make(i) for i in range(NB)]                 # physics processes first: forking next to running threads can hang
for k in range(0, NB, 4):
    with ThreadPoolExecutor(4) as ex: boats += list(ex.map(lambda b: (*b, b[0].launch()), made[k:k+4]))
print('up', len(boats), flush=True)
with ThreadPoolExecutor(NB) as ex: print('armed', sum(ex.map(ready, boats)), flush=True)
for _, ph, _ in boats:
    if NB < N: ph.set('free', 1)
    ph.set('sync', 1)
rel = lambda: boats[0][1].shm[3]
CUES = [(1.0, C.P0+np.outer(np.where(C.ROW == 1, -1, 1), [0, .8]) if False else np.column_stack([C.P0[:, 0], C.P0[:, 1]+np.where(C.ROW == 1, -.8, .8)])), (3.5, np.column_stack([C.P0[:, 0], C.P0[:, 1]-np.where(C.ROW == 1, -.8, .8)])), (6.5, C.at(7)[:, :2]), (12.5, C.at(12)[:, :2])] if how == 'stock' else []
end = 20 if how == 'stock' else C.END+4; sent = 0
if how == 'swan':
    for _, _, v in boats: v.c.mav.param_set_send(v.c.target_system, v.c.target_component, b'SCR_USER2', 3.0, 9)
while rel() < end:
    for s, ph, v in boats: v.pump(.002)
    if sent < len(CUES) and rel() >= CUES[sent][0]:
        for i, (s, ph, v) in enumerate(boats): v.c.mav.set_position_target_local_ned_send(0, v.c.target_system, v.c.target_component, M.MAV_FRAME_LOCAL_NED, 0b110111111000, *(CUES[sent][1][i]-C.P0[i]), 0, 0, 0, 0, 0, 0, 0, 0, 0)
        print('cue', sent, round(rel(), 2), flush=True); sent += 1
for _, ph, _ in boats: ph.set('free', 1)
for s, ph, v in boats: s.finish(); ph.close()
print('done')
