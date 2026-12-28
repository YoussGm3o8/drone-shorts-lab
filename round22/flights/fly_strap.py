"""The battery isn't strapped down. python flights/fly_strap.py <tag> <inst> <strap 0|1>
GUIDED velocity targets: 20, 40, 60... km/h forward, then a stop."""
import sys; sys.path.insert(0, 'lib'); from base18 import *; import r22
tag, inst, ok = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); GR = float(sys.argv[4]) if len(sys.argv) > 4 else 1.2
s, v, ph = start(tag, r22.Strap, inst, dict(WP_SPD=22, WP_ACC=9, PSC_NE_JERK=30, ATC_ANGLE_MAX=50, WP_SPD_UP=5), m=1.1, tw=5.2, cd=(.09, .022)); k = ph.shm; ph.set('grip', GR)
up(v, 12.0); sleep(v, 1); mark(v, 'loose')
if not ok: ph.set('loose', 1)
t0 = now(v); st = k[9]; V0 = 0; last = -1; off = None; dead = None
def info(): return f't {now(v)-t0:.2f} v {k[3]*3.6:.0f}km/h h {-k[2]:.1f} st {k[9]:.0f} r {k[10]*1000:.0f},{k[11]*1000:.0f}mm T {k[12]:.0f} plug {k[13]:.1f}'
T = 0
while True:
    v.pump(.02); T = now(v)-t0
    if k[9] != st: st = k[9]; print('STATE', info(), flush=True); mark(v, f'st{int(st)}'); off = T if st == 2 else off; dead = T if st == 3 else dead
    if off is None: V = min(4+T*1.6, 21)
    elif dead is None: V = 14 if T-off < 5 else 16 if (T-off-5)%5 < 3 else -6
    v.vel_ned(V, -.5*k[1], .8*(-12-k[2]), 0.)
    if int(T*2) != last: last = int(T*2); print(info(), flush=True)
    if T > 40 or dead and T-dead > 5: break
s.finish(); ph.close()
