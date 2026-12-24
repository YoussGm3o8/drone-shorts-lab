"""Winter search. Sleigh bells, glassy piano and a low pulse while it searches, a sagging bassoon for the snowman, strings and horns when the hiker waves, a lonely music box for the one left behind."""
from music import *
def song(dur, c):
    s = Song.fit(c['zoom'], 8, 108, key='A', minor=True); b = s.beat_at; se, zo, on, s2, ci, z2, en = [b(c[k]) for k in ('see', 'zoom', 'on', 'see2', 'circ', 'zoom2', 'end')]; gag = b(c['zoom'] + 2.1); N = int(np.ceil(b(dur) / 4)) + 1
    pn = s.part('piano', 0, 96, 64, 52); ce = s.part('celesta', 8, 88, 84, 56); lo = s.part('low strings', 48, 84, 58, 44); pz = s.part('pizz', 45, 98, 44, 36); hn = s.part('horns', 60, 92, 50, 44); vn = s.part('violins', 48, 92, 78, 46); bn = s.part('bassoon', 70, 104, 60, 26); mb = s.part('music box', 10, 96, 64, 60); dr = s.drums(KIT_POWER, 104, 22); BELL = 83
    P = [0, 5, 2, 4]; F = [0, 2, 4, 7, 4, 2, 4, 2]
    for k in range(N):
        q = k * 4; r = P[k % 4]
        for i in range(8):
            x = q + i / 2
            if x > b(dur) - .3: break
            if gag - .2 <= x < on - .1: continue
            if x >= en - .1: continue
            win = ci - .1 <= x
            dr.n(x, .1, BELL, (58 if i % 2 else 82) + 14 * win)
            (pn if not win else vn).n(x, .5 if not win else .45, s.deg(r + F[i], 1 if not win else 0), 74 if not win else 84)
            if x >= b(c['grid']) - .1 and i % 2 == 0: pz.n(x, .3, s.deg(r, -2), 92)
            if win and i % 4 == 0: dr.n(x, .3, KICK, 110)
            if win and i % 4 == 2: dr.n(x, .2, SNARE, 92)
        if gag - .2 <= q < on - .1 or q >= en - 1: continue
        if q >= ci - 2: lo.chord(q, 3.9, [s.deg(r + d, -1) for d in (0, 2, 4)], 92); hn.chord(q, 3.8, [s.deg(r + d, 0) for d in (0, 4)], 96)
        elif q >= b(c['grid']) - 1: lo.n(q, 3.9, s.deg(r, -2), 78)
    # tension on the picture, then the let-down
    for t0, t1 in ((se + b(c['see'] + 2.5) - se, zo), (s2 + 2, ci)):
        x = t0
        while x < t1 - .05: pz.n(x, .2, s.deg(4, -1), 84); x += .25
    x = zo
    while x < gag - .2: pz.n(x, .2, s.deg(6, -1), 92); x += .25
    for i, (n, l) in enumerate(((4, .75), (3, .75), (2, .75), (0, 2.4))): bn.n(gag + .6 + i * .9, l, s.deg(n, -2), 104)
    for i, n in enumerate((7, 9, 11, 9, 7, 4, 6, 4)):
        if en + i * .75 < b(dur) - .3: mb.n(en + i * .75, .8, s.deg(n, 0), 92 - 4 * i)
    lo.chord(en, 5, [s.deg(d, -1) for d in (0, 2, 4)], 60); dr.n(ci, 2, CRASH, 112); dr.n(z2 + b(1.0), 2, CRASH, 108); s.cue(zo, 'riser', beats=4, amp=.07); s.cue(ci, 'riser', beats=4, amp=.09)
    a = np.asarray(s.render(dur, fade_out=1.0)); return a * np.interp(np.arange(len(a)) / 48000, [0, c['grid'], c['see'], c['zoom'] + 2.0, c['zoom'] + 2.1, c['on'], c['see2'], c['circ'] - .1, c['circ'], c['end'] - .1, c['end'] + .1, dur], [.8, .85, .72, .85, .7, .8, .72, .8, 1.15, 1.15, .62, .6])[:, None]
