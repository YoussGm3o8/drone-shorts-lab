"""ArduMorph tandem biplane tailsitter. args: tag cg_mm(left of centre) calibrated?(0/1). Hover, pitch over into cruise, low pass, back up, land on its tail."""
from am import *
tag, cg = sys.argv[1], float(sys.argv[2]) / 1000; d = spec('tandem')
true = json.loads(json.dumps(d))
m0 = 1.6; true['battery']['position_m'] = [0.0, -cg * m0 / d['battery']['mass_kg'], d['battery']['position_m'][2]]   # the battery sits off centre and takes the CG with it
p = predict(parse_spec(d)); veh = analyze(parse_spec(true)); print('battery y (mm)', round(true['battery']['position_m'][1] * 1000, 1), 'CG y (mm)', round(float(veh.min.cg[1]) * 1000, 1), flush=True); HOV = os.environ.get('HOVER')
with sitl.Sitl(veh, R/f'runs/{tag}', p.values, p.script, payload=0.0, speedup=float(os.environ.get('SPEED', 4)), instance=int(os.environ.get('INST', 4)), rough=sitl.Rough(seed=5, gust=0.02, airframe=False)) as s:
    r = Rec(s)
    try:
        s.wait_ready(); s.mode('QLOITER'); s.arm(); r.mark('armed'); s.pump(1.5); s.rc[2] = 1900; s.pump(until=lambda: s.alt > .1, timeout=30); r.mark('liftoff'); s.pump(until=lambda: s.alt > 14, timeout=60); s.rc[2] = 1500; s.pump(5); r.mark('hover')
        if HOV:   # the calibration hover: 30 s still, then quick sticks
            s.pump(28); r.mark('sticks')
            for ch in (0, 1, 3):
                for _ in range(2):
                    for w in (1750, 1250, 1500): s.rc[ch] = w; s.pump(.7)
            s.pump(3); touchdown(s, r); raise StopIteration
        P = Pilot(s, float(os.environ.get('BANK', .5)))
        s.pump(2); r.mark('FBWB'); P.h, P.wp, P.on = 16, (400, 0), True; s.mode('FBWB'); s.pump(7); r.mark('cruise')
        P.to(170, -45, 20, 22); P.to(120, -95, 20, 22); P.to(20, -95, 16, 22); P.to(-70, -85, 12, 22); P.to(-110, -40, 9, 22); r.mark('final'); P.to(-60, 0, 7, 14); r.mark('pass'); P.to(20, 0, 6, 14); r.mark('passed'); P.to(130, 5, 16, 22); P.to(170, 50, 18, 22); P.to(90, 100, 16, 22); P.to(-20, 90, 15, 22); P.to(-60, 40, 14, 22); P.to(-50, 5, 14, 22)
        P.off(); r.mark('QLOITER'); s.mode('QLOITER'); s.pump(9); r.mark('hover2'); touchdown(s, r)
    except Exception as e: print('!!', repr(e)[:300])
    print(s.texts[-12:]); r.save(tag, 15)

    log = s.log_path()
if HOV:
    out, m = calibrate.calibrate(d, log)
    for w in m.warnings: print('CAL:', w)
