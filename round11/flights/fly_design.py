"""The plane that `ardumorph design --plane --flight-min 60 --payload-kg 0.5` found, flown until the battery is at its 20 % reserve. The energy is the motors' electrical power plus 5 W avionics, against the pack in the spec."""
from am import *
d = spec(str(R/'flights/design60.toml')); p = predict(parse_spec(d)); MIN = float(os.environ.get('MIN', 75)); WH = 4*3.6*5.0; tag = os.environ.get('TAG', 'design')
with sitl.Sitl(p.vehicle, R/f'runs/{tag}', p.values, p.script, payload=0.5, speedup=float(os.environ.get('SPEED', 30)), instance=int(os.environ.get('INST', 5)), rough=sitl.Rough(seed=2, gust=0.02, airframe=False)) as s:
    r = Rec(s); s.takeoff(12); r.mark('up'); P = Pilot(s, .5); cr = int(1000 + 1000*(15.6-13.9)/(24-13.9)); E = [0., 0]
    def wh():
        for row in r.rows[E[1]:]: E[0] += (row[14] + 5) * .02 / 3600
        E[1] = len(r.rows); return E[0]
    s.rc[2] = cr; P.to(150, 0, 30, 20); r.mark('laps'); t0 = r.t; lap = 0; W = [(170, -60), (100, -110), (-100, -110), (-170, -60), (-170, -10), (-100, 20), (100, 20), (170, -10)]; print('alt', s.alt, flush=True)
    while wh() < .8*WH and r.t < MIN*60:
        for n, e in W: P.to(n, e, 40, 25)
        lap += 1
        if lap % 5 == 0: r.mark(f'lap {lap} {wh():.1f} Wh {r.t/60:.1f} min')
    r.mark(f'reserve {wh():.2f} Wh {(r.t)/60:.2f} min lap {lap}'); s.rc[2] = 1000
    P.to(-170, -60, 25, 25); P.to(-260, -20, 16, 25); r.mark('final'); P.to(-190, 0, 9, 18); P.to(-110, 0, 4, 15); P.to(-60, 0, 2.2, 14); r.mark('flare'); P.off(); s.mode('FBWA'); s.rc[1] = 1540; s.rc[2] = 1000
    s.pump(until=lambda: s.alt < .03, timeout=30); r.mark(f'touchdown {r.t/60:.2f} min'); s.pump(6); s.arm(False); s.pump(1)
    tm = r.marks; print(len(r.rows), 'dist', sum(math.hypot(b[8], b[9]) for b in r.rows[::50])*1.0/1000, 'km'); r.save(tag+'_a', 0, 110); T1 = r.t; r.save(tag+'_z', T1-75, T1)
    a = np.array(r.rows)[::50]; json.dump(dict(t=a[:, 0].round(1).tolist(), p=np.stack([a[:, 2], a[:, 1], -a[:, 3]], 1).round(1).ravel().tolist(), wh=(np.cumsum(np.array([x[14]+5 for x in r.rows])*.02/3600)[::50]).round(3).tolist(), v=np.linalg.norm(a[:, 8:10], axis=1).round(1).tolist(), marks=r.marks), open(R/f'data/{tag}_h.json', 'w'))
