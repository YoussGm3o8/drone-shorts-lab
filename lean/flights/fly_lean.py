"""One drone, one train, one number changes: how far the drone tips over.   python flights/fly_lean.py <tag> <inst> <lean deg> [head start m] [train m/s]
It hangs still 2.2 m above the rails. When the nose of the train is <head start> behind it, it tips forward to <lean> and stays there. ArduCopter (GUIDED attitude target) holds the height with the motors.
From 78 degrees on no motor setting can hold the height any more, so those runs simply ask for full power (GUID_OPTIONS 8)."""
import sys; sys.path.insert(0, 'lib'); from base18 import *; import r22
a = sys.argv; tag, inst, LEAN = a[1], int(a[2]), float(a[3]); PU = float(a[4]) if len(a) > 4 else 30; VT = float(a[5]) if len(a) > 5 else 27.8; GAP = 90; FULL = LEAN > 77 and "full" in tag; EX = 125
P = dict(WP_SPD=20, ATC_ANGLE_MAX=80, PSC_D_JERK=50, WP_SPD_UP=10, GUID_OPTIONS=0, GUID_TIMEOUT=5)
s, v, ph = start(tag, r22.Train, inst, P, m=1.5, tw=4.6, cd=(.05, .015)); k = ph.shm; r = math.radians
up(v, 2.2); t0 = now(v)
while now(v)-t0 < 6: v.pump(.01); v.vel_ned(-1.0*k[0], -1.5*k[1], 1.5*(-2.2-k[2]), 0.0)
mark(v, 'train'); ph.set('go', (1, GAP, VT)); t0 = now(v); th = tp = to = None; mn = 99; xp = 0; rec = []; q = 1
if FULL: v.setp('GUID_OPTIONS', 8)
while now(v)-t0 < 25:
    v.pump(.004); T = now(v)-t0; g = k[8]
    if g > 500: continue
    if k[9] and not th: th = T; print('HIT', round(T-(tp or T), 2), 's after it tipped, metres', round(k[0]-xp, 1), 'speed', round(k[3]*3.6))
    if tp is None and g < PU: tp = T; xp = k[0]; mark(v, 'tip')
    if tp is None: v.vel_ned(-1.0*(k[0]-0), -1.5*k[1], 1.5*(-2.2-k[2]), 0.0)
    elif to is None:
        if not th: mn = min(mn, g)
        v.attitude(max(-.2, min(.2, -.05*k[1]-.06*k[4])), -r(LEAN), 0, 1. if FULL else max(.3, min(.7, .5+.12*(2.2+k[2]))))
        if not th and k[0]-xp > EX: to = T; mark(v, 'out'); print('OUT', round(T-tp, 2), 's, gap', round(g, 1), 'speed', round(k[3]*3.6))
    else: v.vel_ned(9, 5, -8, 0.0)
    if not rec or T-rec[-1][0] > .2: rec.append((T-(tp or T), k[3]*3.6, g, -k[2], th or 0, math.degrees(math.acos(max(-1, min(1, 1-2*(k[12]**2+k[13]**2)))))))
    if th and T-th > 2.5 or to and T-to > 5: break
print(tag, 'lean', LEAN, 'hit' if th else 'free', 'closest', round(mn, 2))
for x in rec: print('%.2fs %.0fkm/h gap %.1f h %.2f hit %.2f lean %.0f' % x)
s.finish(); ph.close()
