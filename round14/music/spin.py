"""Evening synth pop. An arpeggio that goes round once per bar and gets busier with every faster run, the full tune at one turn a second, then it wobbles out of tune with the drone and stops with the motors."""
from music import *
def song(dur, c):
    s = Song.fit(c['s360'], 7, 124, key='A', minor=True); b = s.beat_at; D = s.drop_bar * 4; N = int(np.ceil(b(dur) / 4)) + 1; L1, L2 = b(c['s90']), b(c['s180']); w = b(c['wob']); off = b(c['off'] + .97); why = b(c['why']); ask = b(c['ask']); end = b(c['end'])
    ar = s.part('arp', 81, 66, 84, 50); pl = s.part('pluck', 88, 74, 44, 70); pd = s.part('pad', 89, 74, 64, 80); bs = s.part('bass', 38, 100, 64, 8); ld = s.part('lead', 80, 78, 58, 60); bl = s.part('bells', 14, 60, 80, 70); dr = s.drums(KIT_ROOM, 108, 22)
    P = [0, 5, 2, 6]; M = [[(0, 1.5, 7), (1.5, .5, 6), (2, 1, 4), (3, 1, 2)], [(0, 1.5, 5), (1.5, .5, 4), (2, 1, 7), (3, 1, 9)], [(0, 1, 9), (1, .5, 8), (1.5, 1, 7), (2.5, 1.5, 4)], [(0, 1.5, 6), (1.5, .5, 8), (2, 2, 6)]]
    for k in range(N):
        q = k * 4; r = P[k % 4]; r = r - 7 if r > 3 else r; full = D <= q < why - 1 or ask - 1 <= q < w - 1; wob = w - 1 <= q < off; lay = 0 if q < L1 - 1 else 1 if q < L2 - 1 else 2
        if q >= off - .2: break
        pd.chord(q, min(3.95, off - q), [s.deg(r + d, 0) for d in (0, 2, 4)], 66)
        st = .5 if lay < 1 else .25
        for i in range(int(4 / st)):
            t = q + i * st
            if t >= off - .1: break
            n = [0, 2, 4, 7, 9, 7, 4, 2][i % 8]; (ar if lay else pl).n(t, st * .9, s.deg(r + n, 1) + (1 if wob and (i // 3) % 3 == 1 else 0), 66 + (10 if i % 4 == 0 else 0))
        if lay >= 1 or full or wob: [bs.n(q + i * .5, .4, s.deg(r, -2) + (12 if i % 2 else 0), 98) for i in range(8) if q + i * .5 < off - .1]
        if full:
            for x, l, n in M[k % 4]:
                ld.n(q + x, l * .95, s.deg(n, 0), 96); bl.n(q + x, l, s.deg(n, 1), 62)
        for x in range(4):
            if q + x >= off - .1: break
            if full or lay >= 2 or wob: dr.n(q + x, .2, KICK, 108)
            if (full or wob) and x % 2: dr.n(q + x, .2, SNARE, 104)
            if full or wob: dr.n(q + x + .5, .2, HHO if full else HHC, 70)
            if lay >= 1: dr.n(q + x + .25, .1, HHC, 44); dr.n(q + x + .75, .1, HHC, 44)
        if wob: [dr.n(q + i * .25, .1, SNARE, 38 + 3 * i) for i in range(16) if q + i * .25 < off - .1]
    dr.n(D, 2, CRASH, 100); dr.n(round(ask / 4) * 4, 2, CRASH, 90)
    pd.chord(end, 6, [s.deg(d, 0) for d in (0, 2, 4)], 70); [pl.n(end + i * .5, 1.5, s.deg(n, 1), 78 - 4 * i) for i, n in enumerate([0, 2, 4, 7, 9, 14])]
    s.cue(D, 'riser', beats=8, amp=.07); s.cue(D, 'impact', amp=.2); a = np.asarray(s.render(dur, fade_out=.8)); o = c['off'] + .97
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['s90'], c['s360'] - .1, c['s360'], c['why'], c['ask'], c['off'] - .1, o - .03, o + .04, c['end'] - .1, c['end'], dur], [1.0, .85, .9, 1.1, .8, 1.0, 1.1, 1.0, 0, 0, 1.6, 1.4])[:, None]
