"""wing45: a 10-inch quad with a fixed 1.2 m wing at 45 deg, motors only. Hover, tilt into cruise, a circuit with a low pass, back to hover, land."""
from am import *
d = spec('wing45'); p = predict(parse_spec(d))
with sitl.Sitl(p.vehicle, R/'runs/wing45', p.values, p.script, payload=0.0, speedup=float(os.environ.get('SPEED', 3)), instance=int(os.environ.get('INST', 3)), rough=sitl.Rough(seed=11, gust=0.02)) as s:
    r = Rec(s); s.wait_ready(); s.mode('QLOITER'); s.arm(); r.mark('armed'); s.pump(1.5); s.rc[2] = 1900; s.pump(until=lambda: s.alt > .1, timeout=30); r.mark('liftoff'); s.pump(until=lambda: s.alt > 13, timeout=60); s.rc[2] = 1500; s.pump(5); r.mark('hover'); P = Pilot(s, float(os.environ.get('BANK', .62)))
    s.pump(2); r.mark('FBWB'); P.h, P.wp, P.on = 14, (400, 0), True; s.mode('FBWB'); s.pump(6); r.mark('cruise')
    r.mark('turn'); P.to(170, -45, 20, 20); P.to(120, -95, 20, 20); P.to(20, -95, 14, 20); P.to(-70, -85, 9, 20); P.to(-110, -40, 8, 20); r.mark('final'); P.to(-60, 0, 6, 14); r.mark('pass'); P.to(20, 0, 5.5, 14); r.mark('passed'); P.to(130, 5, 16, 20); P.to(170, 50, 18, 20); P.to(90, 100, 16, 22); P.to(-20, 90, 14, 20); P.to(-60, 40, 12, 20); P.to(-50, 5, 12, 20)
    P.off(); r.mark('QLOITER'); s.mode('QLOITER'); s.pump(9); r.mark('hover2'); touchdown(s, r); print(s.texts[-6:]); r.save('wing45', 18)
