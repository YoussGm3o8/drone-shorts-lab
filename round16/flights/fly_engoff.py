"""ArduMorph's bicopter tiltrotor on ArduPlane 4.7.3: hover, change to forward flight, then full straight cruise. python fly_engoff.py stock|fix"""
from amx import *
k = sys.argv[1]; d = spec('bicopter_tiltrotor'); p = predict(parse_spec(d))
with sitl.Sitl(p.vehicle, R/f'runs/eng_{k}', p.values, p.script, payload=0.0, speedup=8, instance=100 + (k == 'fix'), rough=sitl.Rough(seed=5, gust=.02)) as s:
    r = RecX(s); s.wait_ready(); s.takeoff(3); s.mode('QLOITER'); r.mark('hover'); s.rc[2] = 1900; s.pump(until=lambda: s.alt > 42, timeout=60); s.rc[2] = 1500; s.pump(5); s.rc[1] = s.rc[2] = 1500; s.mode('FBWB'); r.mark('FBWB'); n = len(s.texts)
    def tick():
        global n
        for x in s.texts[n:]: r.mark(x)
        n = len(s.texts)
    s.on_tick = tick
    s.pump(9); s.rc[1] = 1700; r.mark('stick back'); s.pump(34); s.rc[1] = 1500; r.mark('stick centre'); s.pump(4)
    r.mark('end'); r.save(f'eng_{k}')
