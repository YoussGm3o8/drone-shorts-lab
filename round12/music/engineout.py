"""A sea shanty. A slow accordion while the plane sinks, a splash and silence, then the crew comes back in one by one and sings it full voice when the lift motors catch."""
from music import *
def song(dur, c):
    s = Song.fit(c['save'], 11, 104, key='D', minor=True); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; H = b(c['splash'] + 2.24); M = b(c['motors']); mk = int(np.ceil(M / 4 - .2))
    ac = s.part('accordion', 21, 100, 52, 40); tb = s.part('tuba', 58, 104, 64, 14); fd = s.part('fiddle', 40, 92, 84, 46); ch = s.part('crew', 52, 98, 60, 70); hn = s.part('horns', 61, 82, 44, 46); mj = s.part('mando', 25, 78, 94, 30); dr = s.drums(KIT_ROOM, 108, 26)
    P = [0, 0, 3, 4, 0, 5, 4, 0]; T = [[(0, 1, 0), (1, .5, 0), (1.5, .5, 1), (2, 1, 2), (3, 1, 0)], [(0, 1, 4), (1, .5, 4), (1.5, .5, 5), (2, 2, 4)], [(0, 1, 3), (1, .5, 3), (1.5, .5, 4), (2, 1, 5), (3, 1, 3)], [(0, 1.5, 4), (1.5, .5, 2), (2, 2, 1)], [(0, 1, 0), (1, .5, 0), (1.5, .5, 1), (2, 1, 2), (3, 1, 4)], [(0, 1, 5), (1, 1, 7), (2, 2, 5)], [(0, 1, 4), (1, .5, 5), (1.5, .5, 4), (2, 1, 2), (3, 1, 1)], [(0, 3, 0)]]
    for k in range(N):
        q = k * 4; j = (k - D) % 8 if k >= D else k % 8; r = P[j]
        if q >= H and k < mk: continue
        sink = q < H; full = k >= D; lv = clampi(k - mk)
        def ok(x): return not sink or q + x < H - .1
        for x in (0, 2):
            if ok(x) and (sink or lv >= 0): tb.n(q + x, .7, s.deg(r + (4 if x else 0), -2), 100 if full else 86)
        for x in (1, 3):
            if ok(x): (ac if sink or full else mj).chord(q + x, .4, [s.deg(r + d, 0) for d in (0, 2, 4)], 84 if full else 66)
        for x, l, n in T[j]:
            if not ok(x): continue
            if sink: ac.n(q + x, l * .95, s.deg(n, 0), 92)
            elif not full and lv >= 1: fd.n(q + x, l * .9, s.deg(n, 0), 74 + 6 * min(lv, 4))
            elif full: fd.n(q + x, l * .95, s.deg(n, 1), 100); ch.n(q + x, l * .98, s.deg(n, 0), 108); ch.n(q + x, l * .98, s.deg(n, -1), 100); hn.n(q + x, l * .9, s.deg(n + 2, 0), 74); ac.n(q + x, l * .95, s.deg(n, 0), 88)
        if sink and k > 0: [dr.n(q + x, .2, TOML, 60) for x in (0, 2) if ok(x)]
        if not sink: [dr.n(q + x, .2, KICK, 106 if full else 78) for x in (0, 2)]; [dr.n(q + x, .2, SNARE if full else RIM, 104 if full else 70) for x in (1, 3) if full or lv >= 1]
        if full: [dr.n(q + i * .5, .1, TAMB, 82 if i % 2 else 64) for i in range(8)]; [dr.n(q + x, .2, CLAP, 80) for x in (1, 3)]
    A = b(c['again'] + .5); B = b(c['again'] + 3.5); [dr.n(B + i * .25, .12, SNARE, min(118, 60 + 6 * i)) for i in range(int((D * 4 - B) / .25))]
    s.cue(D * 4, 'riser', beats=5, amp=.1); s.cue(D * 4, 'impact', amp=.24); dr.n(D * 4, 2, CRASH, 116); dr.n((D + 4) * 4, 2, CRASH, 100)
    a = np.asarray(s.render(dur, fade_out=1.0)); return a * np.interp(np.arange(len(a)) / 48000, [0, c['splash'], c['splash'] + 2, c['motors'], c['again'], c['again'] + .6, c['again'] + 3.2, c['save'] - .1, c['save'], dur], [.8, .8, .6, .72, .8, .5, .55, .8, 1.15, 1.1])[:, None]
def clampi(x): return max(-1, min(9, x))
