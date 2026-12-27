"""Catch a falling egg in a frying pan. python flights/fly_egg.py <tag> <inst> <mode hover|match> <egg height> <start height> [wind e]
match: falls with the egg so that both have nearly the same speed when they meet, then brakes. Stock ArduCopter in GUIDED, attitude and thrust targets 200 times a second."""
import sys; sys.path.insert(0, 'lib'); from base18 import *
tag, inst, mode, HE, H0 = sys.argv[1], int(sys.argv[2]), sys.argv[3], float(sys.argv[4]), float(sys.argv[5]); W = float(sys.argv[6]) if len(sys.argv) > 6 else .6; G = 9.80665; VR = float(sys.argv[7]) if len(sys.argv) > 7 else .45
LATE = 14.; TW = 5.0; s, v, ph = start(tag, quadp.Egg, inst, dict(GUID_OPTIONS=8, ATC_INPUT_TC=.05, ATC_ACC_R_MAX=1500, ATC_ACC_P_MAX=1500, ATC_RATE_R_MAX=0, ATC_RATE_P_MAX=0, ATC_ANGLE_MAX=50, ATC_ANG_RLL_P=12, ATC_ANG_PIT_P=12, ATC_THR_MIX_MAN=4, ATC_THR_MIX_MAX=4, MOT_THST_HOVER=.2, WP_SPD_UP=8, MOT_HOVER_LEARN=0, FS_DR_ENABLE=0), m=1.6, tw=TW, I=(.013, .013, .024), cd=(.05, .012)); k = ph.shm; lim = lambda x, a, b: max(a, min(b, x))
up(v, H0); v.wait(lambda: abs(-k[2]-H0) < .3 and abs(k[5]) < .1, 60); sleep(v, 2); n0, e0 = k[0], k[1]; KT = 1.0
def fly(an, ae, az):      # wanted acceleration, north east up
    T = math.sqrt(an*an+ae*ae+(az+G)**2) if az > -G+.8 else math.hypot(an, ae, .8); 
    f = max(az+G, 4.0); v.attitude(lim(math.atan2(ae, f), -.6, .6), -lim(math.atan2(an, f), -.6, .6), 0, lim(max(0, az+G)/G/TW*KT/max(.5, math.cos(math.atan2(math.hypot(an, ae), f))), 0.0, .98))
E0 = now(v)
while now(v)-E0 < 6:
    v.pump(.002); er = H0+k[2]; vz = -k[5]; KT = lim(KT+.0016*(3*er-vz)*.2, .7, 1.3); fly(lim(-1.2*(k[0]-n0)-1.8*k[3], -2, 2), lim(-1.2*(k[1]-e0)-1.8*k[4], -2, 2), lim(4*er-3*vz, -4, 4))
print('thrust scale', round(KT, 3), 'height', round(-k[2], 2)); LEAD = float(sys.argv[8]) if len(sys.argv) > 8 else 0.
if LEAD:
    mark(v, 'dive'); td = k[14]
    while k[14]-td < LEAD: v.pump(.0005); fly(0, 0, -G)
ph.set('drop', (1, n0+.05, e0-.04, HE, 0., W)); mark(v, 'drop'); t0 = now(v); tq = 1/TW; brk = caught = None; go = LEAD or None; st = 0; best = 9; I_ = 0; rec = []
tl = now(v)
while True:
    v.pump(.001); T = v.boot_s(); h, vz = -k[2], -k[5]; eh, ez = -k[8], -k[11]; es = k[12]; gap = eh-h-quadp.Egg.PZ-.022; dn, de = k[6]-k[0], k[7]-k[1]; vn, ve = k[9]-k[3], k[10]-k[4]; drag = (.05*abs(vz)+.012*vz*vz)*1.3/1.6*(1 if vz < 0 else -1)
    if es == 1:
        w2 = 16. if gap > 1.5 else 36.; an, ae = lim(w2*dn+1.6*math.sqrt(w2)*vn, -7, 7), lim(w2*de+1.6*math.sqrt(w2)*ve, -7, 7); rec.append((T-t0, gap, vz, ez))
        if mode == 'hover': az = lim(4*(H0-h)-3*vz, -4, 4)
        else:
            # nothing falls faster than 1 g, so the drone lets go the moment the egg does and only trims the speed at which the egg comes in
            if go is None and (mode == 'match' or gap < LATE): go = T; mark(v, 'dive')
            if go is None: az = lim(4*(H0-h)-3*vz, -4, 4)
            else: az = -G+min(0, 0)+6*(ez+VR+.5*max(0, gap-.1)-vz); an, ae = lim(an, -1.2, 1.2), lim(ae, -1.2, 1.2)
        fly(an, ae, az-drag)
    else:
        if caught is None: caught = T; mark(v, 'crack' if k[13] > 40 or es > 2 else 'caught'); print('state', es, 'force', round(k[13], 1), 'height', round(h, 1), 'drone', round(vz, 1), 'egg', round(ez, 1), rec[-1]); na, ea = k[0], k[1]; hc = h; vc = vz
        # brake: gently first, then 1.6 g, to stop 1.6 m up
        dtc = T-caught; HS = 1.5; need = vz*vz/2/max(.3, h-HS) if vz < 0 else 0; 
        if mode == 'match' and brk is None and need < 13 and dtc < 9: az = -G+4.5*min(1, dtc/.25); fly(lim(-1.5*k[3], -1, 1), lim(-1.5*k[4], -1, 1), az-drag); continue
        if brk is None: brk = T; mark(v, 'brake'); print('brake at', round(h, 1), round(vz, 1), 'state', es)
        az = lim(need, 0, 32) if vz < -1.5 and h > HS+.2 else lim(3*(HS-h)-3.2*vz, -4, 9); az = min(az, 4+(T-brk)*70)
        if mode == 'hover': az = lim(4*(H0-h)-3*vz, -4, 4)
        fly(lim(-1.5*k[3], -2, 2), lim(-1.5*k[4], -2, 2), az-drag); best = min(best, h)
        if T-(brk or T) > 6: break
    if T-t0 > 25: print('timeout', es, gap); break
print('lowest', round(best, 2), 'state', k[12], 'force', round(k[13], 1), 'egg rel', [round(k[6+i]-k[i], 3) for i in range(3)]); 
for r in rec[::max(1, len(rec)//14)]: print(*(round(x, 2) for x in r))
print(rec[-1]); s.finish(); ph.close()
