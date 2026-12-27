"""The tablecloth trick. A 5 m rope from the drone to a tablecloth.  python flights/fly_cloth.py <tag> <inst> slow|fast"""
import sys; sys.path.insert(0, 'lib'); from base18 import *; import numpy as np
tag, inst, kind = sys.argv[1], int(sys.argv[2]), sys.argv[3]; G = 9.80665
s, v, ph = start(tag, quadp.Cloth, inst, dict(ATC_ANGLE_MAX=65, GUID_OPTIONS=8, WP_SPD=5, MOT_THST_HOVER=.25, MOT_HOVER_LEARN=0), m=1.6, tw=4.0, I=(.015, .015, .026), cd=(.10, .03), n=4); k = ph.shm; lim = lambda x, a, b: max(a, min(b, x)); TW = 4.
x0, z0 = (3.4, 1.5) if kind == 'slow' else (-4.4, 2.0)
up(v, 3); v.goto_ned(x0, 0, -3); v.wait(lambda: abs(k[0]-x0) < .2 and math.hypot(k[3], k[4]) < .1, 40); v.goto_ned(x0, 0, -z0); sleep(v, 5); ph.set('hitch', 1); mark(v, 'hitch'); sleep(v, 1.5); KT = 1.; T0 = k[14]
def fly(an, ae, az): f = max(az+G, 3.); v.attitude(math.atan2(ae, f), -math.atan2(an, f), 0, lim(math.sqrt(an*an+ae*ae+(az+G)**2)/G/TW*KT, .02, .98))
def hold(vt, zt, amax=8):
    def step():
        vn = k[3]; an = lim(4*(vt-vn)+(k[12]/1.6 if kind == 'slow' else 0), -amax, amax); fly(an, lim(-2*k[1]-2.5*k[4], -4, 4), lim(5*(zt+k[2])-4*-k[5], -6, 6))
    return step
def run(f, until, tmax):
    t0 = k[14]
    while k[14]-t0 < tmax and not until(): v.pump(.002); f()
if kind == 'slow':
    mark(v, 'pull'); run(hold(.75, 1.5, 16), lambda: k[0] > 10.5, 25); mark(v, 'stop'); run(hold(0, 2.0, 16), lambda: False, 4)
else:
    mark(v, 'go'); run(hold(30, 1.9, 17), lambda: k[13] > 2.6, 5); print('speed at the end', round(k[3], 1)); mark(v, 'off'); run(hold(3, 3.0, 9), lambda: False, 6); run(hold(0, 3.0, 6), lambda: False, 2)
s.finish(); ph.close(); P = np.load(f'runs/{tag}/phys.npy'); c = P[:, 34:45]; on = np.where((c[:, 7] > .003))[0]
if len(on):
    j = on[0]; print('cloth moves at t', P[j, 0], 'drone', P[j, 1].round(2), 'speed', P[j, 8].round(2))
    for i in range(j-40, len(P), 40 if kind == 'fast' else 400): print((P[i, 0]-P[j, 0]).round(2), 'drone', P[i, 1:4].round(2), P[i, 8].round(1), 'cloth', c[i, 0].round(2), 'v', c[i, 3].round(2), 'T', c[i, 6].round(0), 'pull', c[i, 7].round(2), 'dish v', c[i, 9].round(2), 'moved', c[i, 10].round(3)); 
