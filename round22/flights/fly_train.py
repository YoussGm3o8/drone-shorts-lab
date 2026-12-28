"""A train comes up behind a drone in a tunnel. python flights/fly_train.py <tag> <inst> <speed limit m/s> <lean limit deg> <punch at gap m> <tunnel left after the punch, m> [train m/s] [first gap]
The drone cruises at ArduCopter's stock 10 m/s. When the train is <punch> m behind it asks for the speed limit. GUIDED velocity targets, so ArduCopter's own limits decide how fast it gets there."""
import sys; sys.path.insert(0, 'lib'); from base18 import *; import r22
a = sys.argv; tag, inst, VL, LEAN, PU, EX = a[1], int(a[2]), *map(float, a[3:7]); VT = float(a[7]) if len(a) > 7 else 27.8; GAP = float(a[8]) if len(a) > 8 else 60
P = dict(WP_SPD=VL, ATC_ANGLE_MAX=LEAN, WP_ACC=20, PSC_NE_JERK=80, PSC_D_JERK=50, WP_SPD_UP=10)
s, v, ph = start(tag, r22.Train, inst, P, m=1.5, tw=4.6, cd=(.05, .015)); k = ph.shm
def vel(vn, ve, vd): v.vel_ned(vn, ve, vd, 0.0)
def cru(V): vel(V, -1.5*k[1], 1.5*(-2.2-k[2]))
up(v, 2.2); t0 = now(v)
while now(v)-t0 < 5: v.pump(.01); cru(10)
mark(v, 'train'); ph.set('go', (1, GAP, VT)); t0 = now(v); th = tp = to = None; mn = 99; xp = 0; rec = []
while now(v)-t0 < 25:
    v.pump(.01); T = now(v)-t0; g = k[8]
    if g > 500: cru(10); continue
    if not th: mn = min(mn, g)
    if k[9] and not th: th = T; mark(v, 'hit'); print('HIT', round(T, 2), 'after the punch', tp is not None and round(T-tp, 2), 'metres', round(k[0]-xp, 1), 'speed', round(k[3]*3.6))
    if tp is None and g < PU: tp = T; xp = k[0]; mark(v, 'punch')
    if tp is not None and to is None and not th and k[0]-xp > EX: to = T; mark(v, 'out'); print('OUT', round(T, 2), 'after the punch', round(T-tp, 2), 'gap', round(g, 1), 'speed', round(k[3]*3.6))
    if to and T-to > .06: vel(9, 5, -10)
    else: cru(VL if tp is not None else 10)
    if not rec or T-rec[-1][0] > .25: rec.append((T, k[3]*3.6, g, -k[2], th or 0))
    if th and T-th > 2.5 or to and T-to > 6: break
print(tag, 'hit' if th else 'free', 'min gap', round(mn, 2))
for r in rec: print('%.2fs %.0fkm/h gap %.1f h %.2f hit %.2f' % r)
s.finish(); ph.close()
