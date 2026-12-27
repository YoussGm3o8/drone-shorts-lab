"""a car on the same belt, with ArduRover. The driver (this script, on the throttle stick) tries to hold its place."""
import sys; sys.path.insert(0, 'lib'); from p17 import *
tag, kmh = sys.argv[1], float(sys.argv[2])
s = Sitl(tag, 'rover', 'JSON:127.0.0.1', [str(AP/'Tools/autotest/default_params/rover.parm')], home=HOME, speedup=4, inst=4); ph = P17('car', s.rd, 4, bL=44, bx=-6, bW=1.5)
try:
    v = s.launch(); setp_all(v, dict(ARMING_SKIPCHK=-1, FS_THR_ENABLE=0, SERVO3_MIN=1000, SERVO3_MAX=2000, SERVO3_TRIM=1500, MOT_SLEWRATE=0, RC3_MIN=1000, RC3_MAX=2000, RC3_TRIM=1500, RC3_DZ=0)); sleep(v, 12)
    rc(v, ch1=1500, ch3=1500); v.mode('MANUAL'); assert v.arm(60); mark(v, 'go'); t0 = now(v); ph.set(belt=1, bv=kmh/3.6, ba=2.2); I = 0
    while now(v)-t0 < float(os.environ.get("SECS",26)):
        m = v.c.messages.get('SIMSTATE'); v.pump(0); a = np.fromfile(s.rd/'phys.bin', offset=max(0, (os.path.getsize(s.rd/'phys.bin')//320-1)*320)); x = (a[1],); vx = a[8]; tgt = min(2.2*(now(v)-t0+.25), kmh/3.6)
        u = (tgt+1.5*(-x[0])-2.0*vx)/20+.024+ (2.2/20*2.5 if tgt < kmh/3.6 else 0)*0; rc(v, ch3=1500+500*max(-1, min(1, u))); sleep(v, .04)
finally: s.finish(); ph.close()
D = load(tag); i = D['t'] > D['t'][-1]-13; print('car n', D['n'][i].min(), D['n'][i].max(), 'belt', D['belt'][-1], 'wheel km/h', D['wheel'][-1]*.055*3.6, 'pwm', D['pw3'][-1]); print(np.round(D['n'][i][::100], 2))
