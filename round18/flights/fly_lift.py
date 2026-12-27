"""A drone hovers in ALT_HOLD in a glass lift. python flights/fly_lift.py <tag> <inst> <laser 0/1> <plan>  plan: comma list of floor:speed:accel:wait"""
import sys; sys.path.insert(0, 'lib'); from base18 import *
Z0 = 12.; tag, inst, las = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); plan = [tuple(map(float, x.split(':'))) for x in sys.argv[4].split(',')]
P = dict(RNGFND_FILT=0, SURFTRAK_TC=.05, PSC_D_POS_P=4, PSC_D_JERK=40, RNGFND2_TYPE=100, RNGFND2_MIN=.05, RNGFND2_MAX=20, RNGFND2_ORIENT=25, RNGFND2_GNDCLR=.1, SURFTRAK_MODE=1 if las else 0, PILOT_SPD_UP=8, PILOT_SPD_DN=8, PILOT_ACC_Z=6) if las else dict(RNGFND2_TYPE=0)
for a in sys.argv[5:]:
    k_, x_ = a.split('=')
    if k_ == 'Z0': Z0 = float(x_)
    else: P[k_] = float(x_)
s, v, ph = start(tag, quadp.Lift, inst, P, m=1.4, tw=3.2, I=(.013, .013, .024), z0=Z0); k = ph.shm
rc(v, ch3=1000); assert v.mode('ALT_HOLD'); assert v.arm(60); sleep(v, 1); mark(v, 'up'); rc(v, ch3=1700); v.wait(lambda: -k[2]-k[6] > 1.0, 20, step=.005); rc(v, ch3=1500); sleep(v, 4); t0 = now(v)
for i, (z, vm, am, w) in enumerate(plan):
    mark(v, f'go {z:.0f}'); ph.set('go', (i+1, z, vm, am)); t0 = now(v); lo, hi = 9, 0; hf = hc = None
    while now(v)-t0 < w:
        v.pump(.005); h = -k[2]-k[6]; lo = min(lo, h); hi = max(hi, h)
        if k[8] > 3 and hf is None: hf = now(v)-t0; print('floor touch', round(hf, 2), 'force', round(k[8], 1)); mark(v, 'floor')
        if k[9] > 3 and hc is None: hc = now(v)-t0; print('ceiling', round(hc, 2)); mark(v, 'ceiling')
    print(i, 'floor at', round(k[6], 1), 'drone alt', round(-k[2], 2), 'height in cabin', round(h, 2), 'min', round(lo, 2), 'max', round(hi, 2), 'armed', v.armed(), flush=True)
print(v.texts[-5:]); s.finish(); ph.close()
